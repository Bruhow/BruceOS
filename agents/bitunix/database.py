import hashlib
import json
import sqlite3
from dataclasses import dataclass
from datetime import date
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from core.time_utils import DEFAULT_LOCAL_TIMEZONE, local_day_bounds_ms, timestamp_to_datetimes, today_local


REPO_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = REPO_ROOT / "runtime" / "data" / "bitunix.db"


TRADE_ID_KEYS = (
    "tradeId",
    "tradeID",
    "id",
    "dealId",
    "dealID",
)

TIMESTAMP_KEYS = ("ctime", "createTime", "time", "timestamp")


@dataclass(frozen=True)
class DailySummary:
    report_date: date
    timezone_name: str
    ledger_record_count: int
    starting_balance: Decimal | None
    ending_balance: Decimal | None
    realized_pnl_total: Decimal
    fees_total: Decimal
    funding_total: Decimal
    deposits_total: Decimal
    withdrawals_total: Decimal
    transfers_adjustments_total: Decimal
    unknown_total: Decimal
    limitations: tuple[str, ...]

    @property
    def net_after_fees(self) -> Decimal:
        return self.realized_pnl_total + self.funding_total - self.fees_total

    @property
    def net_account_movement(self) -> Decimal:
        return (
            self.realized_pnl_total
            + self.funding_total
            - self.fees_total
            + self.deposits_total
            - self.withdrawals_total
            + self.transfers_adjustments_total
            + self.unknown_total
        )


def first_present(record: dict[str, Any], keys: tuple[str, ...], default: Any = None) -> Any:
    for key in keys:
        value = record.get(key)
        if value not in (None, ""):
            return value
    return default


def normalize_value(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def decimal_value(value: Any) -> Decimal:
    if value in (None, ""):
        return Decimal("0")
    try:
        return Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        return Decimal("0")


def signed_fee(value: Any) -> Decimal:
    return -abs(decimal_value(value))


def first_present_with_key(record: dict[str, Any], keys: tuple[str, ...]) -> tuple[str, Any]:
    for key in keys:
        value = record.get(key)
        if value not in (None, ""):
            return key, value
    return "", None


def trade_identifier(record: dict[str, Any]) -> str:
    exchange_id = first_present(record, TRADE_ID_KEYS)
    if exchange_id not in (None, ""):
        return normalize_value(exchange_id)

    values = [
        first_present(record, ("symbol", "pair")),
        first_present(record, ("side", "tradeSide", "positionSide")),
        first_present(record, ("qty", "volume", "amount", "baseVolume")),
        first_present(record, ("price", "avgPrice", "dealPrice")),
        first_present(record, ("fee", "tradeFee")),
        first_present(record, ("realizedPNL", "realizedPnl", "profit", "pnl")),
        first_present(record, TIMESTAMP_KEYS),
    ]
    fingerprint = "|".join(normalize_value(value) for value in values)
    return hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()


def position_identifier(record: dict[str, Any]) -> str:
    exchange_id = first_present(record, ("positionId", "id"))
    if exchange_id not in (None, ""):
        return normalize_value(exchange_id)

    values = [
        first_present(record, ("symbol",)),
        first_present(record, ("side",)),
        first_present(record, ("maxQty", "qty", "amount")),
        first_present(record, ("entryPrice",)),
        first_present(record, ("closePrice",)),
        first_present(record, ("realizedPNL", "realizedPnl")),
        first_present(record, ("mtime", "ctime")),
    ]
    fingerprint = "|".join(normalize_value(value) for value in values)
    return hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()


def connect(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS trades (
            trade_id TEXT PRIMARY KEY,
            symbol TEXT,
            side TEXT,
            qty TEXT,
            price TEXT,
            fee TEXT,
            pnl TEXT,
            timestamp_ms INTEGER,
            utc_time TEXT,
            local_time TEXT,
            raw_json TEXT NOT NULL,
            inserted_at_utc TEXT NOT NULL
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS ledger_transactions (
            transaction_id TEXT PRIMARY KEY,
            source TEXT NOT NULL,
            source_id TEXT NOT NULL,
            category TEXT NOT NULL,
            symbol TEXT,
            amount TEXT NOT NULL,
            amount_field TEXT,
            timestamp_ms INTEGER,
            utc_time TEXT,
            local_time TEXT,
            raw_json TEXT NOT NULL,
            inserted_at_utc TEXT NOT NULL
        )
        """
    )
    ensure_column(connection, "ledger_transactions", "amount_field", "TEXT")
    connection.commit()


def ensure_column(connection: sqlite3.Connection, table_name: str, column_name: str, definition: str) -> None:
    columns = connection.execute(f"PRAGMA table_info({table_name})").fetchall()
    if any(column["name"] == column_name for column in columns):
        return
    connection.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {definition}")


def trade_row(record: dict[str, Any]) -> dict[str, Any]:
    timestamp_ms, utc_time, local_time = timestamp_to_datetimes(first_present(record, TIMESTAMP_KEYS))
    return {
        "trade_id": trade_identifier(record),
        "symbol": normalize_value(first_present(record, ("symbol", "pair"))),
        "side": normalize_value(first_present(record, ("side", "tradeSide", "positionSide"))),
        "qty": normalize_value(first_present(record, ("qty", "volume", "amount", "baseVolume"))),
        "price": normalize_value(first_present(record, ("price", "avgPrice", "dealPrice"))),
        "fee": normalize_value(first_present(record, ("fee", "tradeFee"))),
        "pnl": normalize_value(first_present(record, ("realizedPNL", "realizedPnl", "profit", "pnl"))),
        "timestamp_ms": timestamp_ms,
        "utc_time": utc_time,
        "local_time": local_time,
        "raw_json": json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False),
        "inserted_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    }


def insert_new_trades(records: list[dict[str, Any]], db_path: Path = DB_PATH) -> dict[str, int]:
    connection = connect(db_path)
    try:
        initialize_database(connection)
        inserted = 0
        duplicates = 0

        for record in records:
            row = trade_row(record)
            cursor = connection.execute(
                """
                INSERT OR IGNORE INTO trades (
                    trade_id, symbol, side, qty, price, fee, pnl,
                    timestamp_ms, utc_time, local_time, raw_json, inserted_at_utc
                )
                VALUES (
                    :trade_id, :symbol, :side, :qty, :price, :fee, :pnl,
                    :timestamp_ms, :utc_time, :local_time, :raw_json, :inserted_at_utc
                )
                """,
                row,
            )
            if cursor.rowcount == 1:
                inserted += 1
            else:
                duplicates += 1

        total = connection.execute("SELECT COUNT(*) FROM trades").fetchone()[0]
        connection.commit()
    finally:
        connection.close()

    return {
        "api_returned": len(records),
        "inserted": inserted,
        "duplicates": duplicates,
        "total": total,
    }


def ledger_rows_from_position(record: dict[str, Any]) -> list[dict[str, Any]]:
    source_id = position_identifier(record)
    timestamp_ms, utc_time, local_time = timestamp_to_datetimes(first_present(record, ("mtime", "ctime")))
    raw_json = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    inserted_at_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    symbol = normalize_value(first_present(record, ("symbol",)))
    pnl_field, pnl_value = first_present_with_key(record, ("realizedPNL", "realizedPnl", "pnl"))
    fee_field, fee_value = first_present_with_key(record, ("fee", "tradeFee"))
    funding_field, funding_value = first_present_with_key(record, ("funding", "fundingFee"))
    entries = [
        ("realized_closed_position_pnl", pnl_field, decimal_value(pnl_value)),
        ("trading_fee", fee_field, signed_fee(fee_value)),
        ("funding", funding_field, decimal_value(funding_value)),
    ]

    rows: list[dict[str, Any]] = []
    for category, amount_field, amount in entries:
        if amount == 0:
            continue
        transaction_id = hashlib.sha256(f"{source_id}|{category}".encode("utf-8")).hexdigest()
        rows.append(
            {
                "transaction_id": transaction_id,
                "source": "bitunix_history_positions",
                "source_id": source_id,
                "category": category,
                "symbol": symbol,
                "amount": str(amount),
                "amount_field": amount_field,
                "timestamp_ms": timestamp_ms,
                "utc_time": utc_time,
                "local_time": local_time,
                "raw_json": raw_json,
                "inserted_at_utc": inserted_at_utc,
            }
        )
    return rows


def insert_settled_position_ledger(records: list[dict[str, Any]], db_path: Path = DB_PATH) -> dict[str, int]:
    connection = connect(db_path)
    try:
        initialize_database(connection)
        inserted = 0
        duplicates = 0
        updated = 0
        derived_rows = 0

        for record in records:
            for row in ledger_rows_from_position(record):
                derived_rows += 1
                existing = connection.execute(
                    """
                    SELECT amount, amount_field, timestamp_ms, raw_json
                    FROM ledger_transactions
                    WHERE transaction_id = ?
                    """,
                    (row["transaction_id"],),
                ).fetchone()
                connection.execute(
                    """
                    DELETE FROM ledger_transactions
                    WHERE source = :source
                      AND source_id = :source_id
                      AND category = :category
                      AND transaction_id <> :transaction_id
                    """,
                    row,
                )
                cursor = connection.execute(
                    """
                    INSERT OR IGNORE INTO ledger_transactions (
                        transaction_id, source, source_id, category, symbol, amount, amount_field,
                        timestamp_ms, utc_time, local_time, raw_json, inserted_at_utc
                    )
                    VALUES (
                        :transaction_id, :source, :source_id, :category, :symbol, :amount, :amount_field,
                        :timestamp_ms, :utc_time, :local_time, :raw_json, :inserted_at_utc
                    )
                    """,
                    row,
                )
                if cursor.rowcount == 1:
                    inserted += 1
                else:
                    connection.execute(
                        """
                        UPDATE ledger_transactions
                        SET source = :source,
                            source_id = :source_id,
                            category = :category,
                            symbol = :symbol,
                            amount = :amount,
                            amount_field = :amount_field,
                            timestamp_ms = :timestamp_ms,
                            utc_time = :utc_time,
                            local_time = :local_time,
                            raw_json = :raw_json
                        WHERE transaction_id = :transaction_id
                        """,
                        row,
                    )
                    if (
                        existing is not None
                        and existing["amount"] == row["amount"]
                        and existing["amount_field"] == row["amount_field"]
                        and existing["timestamp_ms"] == row["timestamp_ms"]
                        and existing["raw_json"] == row["raw_json"]
                    ):
                        duplicates += 1
                    else:
                        updated += 1

        total = connection.execute("SELECT COUNT(*) FROM ledger_transactions").fetchone()[0]
        connection.commit()
    finally:
        connection.close()

    return {
        "api_returned": len(records),
        "derived_records": derived_rows,
        "inserted": inserted,
        "updated": updated,
        "duplicates": duplicates,
        "total": total,
    }


def ledger_records_for_day(report_date: date, db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    start_ms, end_ms = local_day_bounds_ms(report_date)
    connection = connect(db_path)
    try:
        initialize_database(connection)
        rows = connection.execute(
            """
            SELECT
                transaction_id, source, source_id, category, symbol, amount, amount_field,
                timestamp_ms, utc_time, local_time, raw_json
            FROM ledger_transactions
            WHERE timestamp_ms BETWEEN ? AND ?
            ORDER BY timestamp_ms ASC, category ASC
            """,
            (start_ms, end_ms),
        ).fetchall()
    finally:
        connection.close()

    return [dict(row) for row in rows]


def recent_trade_fills_for_day(report_date: date, db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    start_ms, end_ms = local_day_bounds_ms(report_date)
    connection = connect(db_path)
    try:
        initialize_database(connection)
        rows = connection.execute(
            """
            SELECT
                trade_id, symbol, side, qty, price, fee, pnl,
                timestamp_ms, utc_time, local_time, raw_json
            FROM trades
            WHERE timestamp_ms BETWEEN ? AND ?
            ORDER BY timestamp_ms ASC
            """,
            (start_ms, end_ms),
        ).fetchall()
    finally:
        connection.close()

    return [dict(row) for row in rows]


def daily_summary(report_date: date | None = None, db_path: Path = DB_PATH) -> DailySummary:
    summary_date = report_date or today_local()
    start_ms, end_ms = local_day_bounds_ms(summary_date)
    connection = connect(db_path)
    try:
        initialize_database(connection)
        rows = connection.execute(
            """
            SELECT category, amount
            FROM ledger_transactions
            WHERE timestamp_ms BETWEEN ? AND ?
            """,
            (start_ms, end_ms),
        ).fetchall()
    finally:
        connection.close()

    totals = {
        "realized_closed_position_pnl": Decimal("0"),
        "trading_fee": Decimal("0"),
        "funding": Decimal("0"),
        "deposit": Decimal("0"),
        "withdrawal": Decimal("0"),
        "transfer_adjustment": Decimal("0"),
        "unknown": Decimal("0"),
    }
    fee_cost_total = Decimal("0")
    for row in rows:
        category = row["category"] if row["category"] in totals else "unknown"
        amount = decimal_value(row["amount"])
        totals[category] += amount
        if category == "trading_fee":
            fee_cost_total += abs(amount)

    return DailySummary(
        report_date=summary_date,
        timezone_name=DEFAULT_LOCAL_TIMEZONE,
        ledger_record_count=len(rows),
        starting_balance=None,
        ending_balance=None,
        realized_pnl_total=totals["realized_closed_position_pnl"],
        fees_total=fee_cost_total,
        funding_total=totals["funding"],
        deposits_total=totals["deposit"],
        withdrawals_total=totals["withdrawal"],
        transfers_adjustments_total=totals["transfer_adjustment"],
        unknown_total=totals["unknown"],
        limitations=(
            "Bitunix futures docs did not expose a general settled account transaction ledger endpoint.",
            "Report uses history positions records for realized closed-position P&L, trading fees, and funding.",
            "History position timestamps are treated as settlement time using mtime when present.",
            "Current import fetches the most recent 100 history positions per run; pagination/backfill is still needed for heavy trading days.",
            "Starting balance, ending balance, deposits, withdrawals, transfers, and adjustments are unavailable unless a richer ledger endpoint is added.",
        ),
    )
