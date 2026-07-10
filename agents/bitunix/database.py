import hashlib
import json
import sqlite3
from dataclasses import dataclass
from datetime import date
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from account_history_normalizer import NormalizedAccountHistoryRecord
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


def tax_record_identifier(record: dict[str, Any]) -> str:
    exchange_id = first_present(record, ("referenceId", "txId", "id"))
    if exchange_id not in (None, "", "-"):
        return normalize_value(exchange_id)

    values = [
        first_present(record, ("date",)),
        first_present(record, ("typeId",)),
        first_present(record, ("labelEn",)),
        first_present(record, ("account",)),
        first_present(record, ("outgoingAsset",)),
        first_present(record, ("outgoingAmount",)),
        first_present(record, ("incomingAsset",)),
        first_present(record, ("incomingAmount",)),
        first_present(record, ("feeAsset",)),
        first_present(record, ("feeAmount",)),
    ]
    fingerprint = "|".join(normalize_value(value) for value in values)
    return hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()


def tax_account_activity_category(record: dict[str, Any]) -> str:
    type_id = normalize_value(first_present(record, ("typeId",))).upper()
    label = normalize_value(first_present(record, ("labelEn",))).upper()
    text = f"{type_id} {label}"
    incoming = decimal_value(record.get("incomingAmount"))
    outgoing = decimal_value(record.get("outgoingAmount"))
    fee = decimal_value(record.get("feeAmount"))

    if "PNL" in text or "FUNDING" in text:
        return ""
    if "WITHDRAW" in text:
        return "withdrawal"
    if "DEPOSIT" in text:
        return "deposit"
    if "TRANSFER" in text or "CONVERT" in text or "EXCHANGE" in text:
        return "transfer"
    if any(token in text for token in ("BONUS", "REWARD", "REBATE", "CASHBACK", "COMMISSION")):
        return "bonus_rebate"
    if any(token in text for token in ("ADJUST", "COMPENSATION", "DIVIDEND", "SETTLEMENT", "REFUND")):
        return "adjustment"
    if "FEE" in text:
        return "fee"
    if incoming != 0 or outgoing != 0 or fee != 0:
        return "balance_movement"
    return ""


def tax_account_activity_direction(record: dict[str, Any]) -> str:
    incoming = decimal_value(record.get("incomingAmount"))
    outgoing = decimal_value(record.get("outgoingAmount"))
    fee = decimal_value(record.get("feeAmount"))
    if incoming != 0 and outgoing != 0:
        return "mixed"
    if incoming != 0:
        return "in"
    if outgoing != 0:
        return "out"
    if fee != 0:
        return "fee"
    return "neutral"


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
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS tax_records (
            tax_record_id TEXT PRIMARY KEY,
            source TEXT NOT NULL,
            query_start_utc TEXT NOT NULL,
            query_end_utc TEXT NOT NULL,
            record_date_utc TEXT,
            timestamp_ms INTEGER,
            utc_time TEXT,
            local_time TEXT,
            type_id TEXT,
            label TEXT,
            account TEXT,
            outgoing_asset TEXT,
            outgoing_amount TEXT,
            incoming_asset TEXT,
            incoming_amount TEXT,
            fee_asset TEXT,
            fee_amount TEXT,
            raw_json TEXT NOT NULL,
            inserted_at_utc TEXT NOT NULL
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS account_activity_records (
            activity_id TEXT PRIMARY KEY,
            source TEXT NOT NULL,
            tax_record_id TEXT NOT NULL,
            query_start_utc TEXT NOT NULL,
            query_end_utc TEXT NOT NULL,
            activity_category TEXT NOT NULL,
            direction TEXT NOT NULL,
            record_date_utc TEXT,
            timestamp_ms INTEGER,
            utc_time TEXT,
            local_time TEXT,
            type_id TEXT,
            label TEXT,
            account TEXT,
            asset TEXT,
            amount TEXT NOT NULL,
            fee_asset TEXT,
            fee_amount TEXT NOT NULL,
            net_amount TEXT NOT NULL,
            raw_json TEXT NOT NULL,
            inserted_at_utc TEXT NOT NULL
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS normalized_account_history_records (
            source TEXT NOT NULL,
            source_record_id TEXT NOT NULL,
            category TEXT NOT NULL,
            asset TEXT,
            amount TEXT,
            timestamp_value TEXT,
            timestamp_ms INTEGER,
            utc_time TEXT,
            local_time TEXT,
            status TEXT,
            reference TEXT,
            query_start_utc TEXT NOT NULL,
            query_end_utc TEXT NOT NULL,
            raw_json TEXT NOT NULL,
            inserted_at_utc TEXT NOT NULL,
            PRIMARY KEY (source, source_record_id)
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


def tax_timestamp_to_datetimes(value: Any) -> tuple[int | None, str, str]:
    if value in (None, "", "-"):
        return None, "-", "-"
    try:
        text = str(value).strip()
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        dt = datetime.fromisoformat(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        milliseconds = int(dt.astimezone(timezone.utc).timestamp() * 1000)
    except (TypeError, ValueError):
        return timestamp_to_datetimes(value)

    return timestamp_to_datetimes(milliseconds)


def normalized_account_history_row(
    record: NormalizedAccountHistoryRecord,
    query_start_utc: str,
    query_end_utc: str,
) -> dict[str, Any]:
    timestamp_ms, utc_time, local_time = tax_timestamp_to_datetimes(record.timestamp)
    return {
        "source": normalize_value(record.source),
        "source_record_id": normalize_value(record.source_record_id),
        "category": normalize_value(record.category),
        "asset": normalize_value(record.asset),
        "amount": normalize_value(record.amount),
        "timestamp_value": normalize_value(record.timestamp),
        "timestamp_ms": timestamp_ms,
        "utc_time": utc_time,
        "local_time": local_time,
        "status": normalize_value(record.status),
        "reference": normalize_value(record.reference),
        "query_start_utc": query_start_utc,
        "query_end_utc": query_end_utc,
        "raw_json": json.dumps(record.raw_record, sort_keys=True, separators=(",", ":"), ensure_ascii=False),
        "inserted_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    }


def tax_record_row(record: dict[str, Any], query_start_utc: str, query_end_utc: str) -> dict[str, Any]:
    timestamp_ms, utc_time, local_time = tax_timestamp_to_datetimes(first_present(record, ("date",)))
    return {
        "tax_record_id": tax_record_identifier(record),
        "source": "bitunix_tax_filing",
        "query_start_utc": query_start_utc,
        "query_end_utc": query_end_utc,
        "record_date_utc": normalize_value(first_present(record, ("date",))),
        "timestamp_ms": timestamp_ms,
        "utc_time": utc_time,
        "local_time": local_time,
        "type_id": normalize_value(first_present(record, ("typeId",))),
        "label": normalize_value(first_present(record, ("labelEn",))),
        "account": normalize_value(first_present(record, ("account",))),
        "outgoing_asset": normalize_value(first_present(record, ("outgoingAsset",))),
        "outgoing_amount": normalize_value(first_present(record, ("outgoingAmount",))),
        "incoming_asset": normalize_value(first_present(record, ("incomingAsset",))),
        "incoming_amount": normalize_value(first_present(record, ("incomingAmount",))),
        "fee_asset": normalize_value(first_present(record, ("feeAsset",))),
        "fee_amount": normalize_value(first_present(record, ("feeAmount",))),
        "raw_json": json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False),
        "inserted_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    }


def tax_account_activity_row(record: dict[str, Any], query_start_utc: str, query_end_utc: str) -> dict[str, Any] | None:
    category = tax_account_activity_category(record)
    if not category:
        return None

    tax_record_id = tax_record_identifier(record)
    timestamp_ms, utc_time, local_time = tax_timestamp_to_datetimes(first_present(record, ("date",)))
    incoming = decimal_value(record.get("incomingAmount"))
    outgoing = decimal_value(record.get("outgoingAmount"))
    fee = abs(decimal_value(record.get("feeAmount")))
    net_amount = incoming - outgoing - fee
    direction = tax_account_activity_direction(record)
    incoming_asset = normalize_value(first_present(record, ("incomingAsset",)))
    outgoing_asset = normalize_value(first_present(record, ("outgoingAsset",)))
    fee_asset = normalize_value(first_present(record, ("feeAsset",)))
    asset = incoming_asset if incoming != 0 else outgoing_asset if outgoing != 0 else fee_asset

    return {
        "activity_id": hashlib.sha256(f"{tax_record_id}|account_activity".encode("utf-8")).hexdigest(),
        "source": "bitunix_tax_filing",
        "tax_record_id": tax_record_id,
        "query_start_utc": query_start_utc,
        "query_end_utc": query_end_utc,
        "activity_category": category,
        "direction": direction,
        "record_date_utc": normalize_value(first_present(record, ("date",))),
        "timestamp_ms": timestamp_ms,
        "utc_time": utc_time,
        "local_time": local_time,
        "type_id": normalize_value(first_present(record, ("typeId",))),
        "label": normalize_value(first_present(record, ("labelEn",))),
        "account": normalize_value(first_present(record, ("account",))),
        "asset": asset,
        "amount": str(incoming if incoming != 0 else outgoing),
        "fee_asset": fee_asset,
        "fee_amount": str(fee),
        "net_amount": str(net_amount),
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


def insert_account_activity_records(
    records: list[dict[str, Any]],
    query_start_utc: str,
    query_end_utc: str,
    db_path: Path = DB_PATH,
) -> dict[str, int]:
    connection = connect(db_path)
    try:
        initialize_database(connection)
        inserted = 0
        duplicates = 0
        updated = 0
        derived_rows = 0

        for record in records:
            row = tax_account_activity_row(record, query_start_utc, query_end_utc)
            if row is None:
                continue
            derived_rows += 1
            existing = connection.execute(
                """
                SELECT activity_category, direction, amount, fee_amount, net_amount, raw_json
                FROM account_activity_records
                WHERE activity_id = ?
                """,
                (row["activity_id"],),
            ).fetchone()
            cursor = connection.execute(
                """
                INSERT OR IGNORE INTO account_activity_records (
                    activity_id, source, tax_record_id, query_start_utc, query_end_utc,
                    activity_category, direction, record_date_utc, timestamp_ms, utc_time,
                    local_time, type_id, label, account, asset, amount, fee_asset,
                    fee_amount, net_amount, raw_json, inserted_at_utc
                )
                VALUES (
                    :activity_id, :source, :tax_record_id, :query_start_utc, :query_end_utc,
                    :activity_category, :direction, :record_date_utc, :timestamp_ms, :utc_time,
                    :local_time, :type_id, :label, :account, :asset, :amount, :fee_asset,
                    :fee_amount, :net_amount, :raw_json, :inserted_at_utc
                )
                """,
                row,
            )
            if cursor.rowcount == 1:
                inserted += 1
                continue

            connection.execute(
                """
                UPDATE account_activity_records
                SET source = :source,
                    tax_record_id = :tax_record_id,
                    query_start_utc = :query_start_utc,
                    query_end_utc = :query_end_utc,
                    activity_category = :activity_category,
                    direction = :direction,
                    record_date_utc = :record_date_utc,
                    timestamp_ms = :timestamp_ms,
                    utc_time = :utc_time,
                    local_time = :local_time,
                    type_id = :type_id,
                    label = :label,
                    account = :account,
                    asset = :asset,
                    amount = :amount,
                    fee_asset = :fee_asset,
                    fee_amount = :fee_amount,
                    net_amount = :net_amount,
                    raw_json = :raw_json
                WHERE activity_id = :activity_id
                """,
                row,
            )
            if (
                existing is not None
                and existing["activity_category"] == row["activity_category"]
                and existing["direction"] == row["direction"]
                and existing["amount"] == row["amount"]
                and existing["fee_amount"] == row["fee_amount"]
                and existing["net_amount"] == row["net_amount"]
                and existing["raw_json"] == row["raw_json"]
            ):
                duplicates += 1
            else:
                updated += 1

        total = connection.execute("SELECT COUNT(*) FROM account_activity_records").fetchone()[0]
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


def insert_tax_records(
    records: list[dict[str, Any]],
    query_start_utc: str,
    query_end_utc: str,
    db_path: Path = DB_PATH,
) -> dict[str, int]:
    connection = connect(db_path)
    try:
        initialize_database(connection)
        inserted = 0
        duplicates = 0
        updated = 0

        for record in records:
            row = tax_record_row(record, query_start_utc, query_end_utc)
            existing = connection.execute(
                """
                SELECT raw_json
                FROM tax_records
                WHERE tax_record_id = ?
                """,
                (row["tax_record_id"],),
            ).fetchone()
            cursor = connection.execute(
                """
                INSERT OR IGNORE INTO tax_records (
                    tax_record_id, source, query_start_utc, query_end_utc, record_date_utc,
                    timestamp_ms, utc_time, local_time, type_id, label, account,
                    outgoing_asset, outgoing_amount, incoming_asset, incoming_amount,
                    fee_asset, fee_amount, raw_json, inserted_at_utc
                )
                VALUES (
                    :tax_record_id, :source, :query_start_utc, :query_end_utc, :record_date_utc,
                    :timestamp_ms, :utc_time, :local_time, :type_id, :label, :account,
                    :outgoing_asset, :outgoing_amount, :incoming_asset, :incoming_amount,
                    :fee_asset, :fee_amount, :raw_json, :inserted_at_utc
                )
                """,
                row,
            )
            if cursor.rowcount == 1:
                inserted += 1
                continue

            connection.execute(
                """
                UPDATE tax_records
                SET source = :source,
                    query_start_utc = :query_start_utc,
                    query_end_utc = :query_end_utc,
                    record_date_utc = :record_date_utc,
                    timestamp_ms = :timestamp_ms,
                    utc_time = :utc_time,
                    local_time = :local_time,
                    type_id = :type_id,
                    label = :label,
                    account = :account,
                    outgoing_asset = :outgoing_asset,
                    outgoing_amount = :outgoing_amount,
                    incoming_asset = :incoming_asset,
                    incoming_amount = :incoming_amount,
                    fee_asset = :fee_asset,
                    fee_amount = :fee_amount,
                    raw_json = :raw_json
                WHERE tax_record_id = :tax_record_id
                """,
                row,
            )
            if existing is not None and existing["raw_json"] == row["raw_json"]:
                duplicates += 1
            else:
                updated += 1

        total = connection.execute("SELECT COUNT(*) FROM tax_records").fetchone()[0]
        connection.commit()
    finally:
        connection.close()

    return {
        "api_returned": len(records),
        "inserted": inserted,
        "updated": updated,
        "duplicates": duplicates,
        "total": total,
    }


def insert_normalized_account_history_records(
    records: list[NormalizedAccountHistoryRecord],
    query_start_utc: str,
    query_end_utc: str,
    db_path: Path = DB_PATH,
) -> dict[str, int]:
    connection = connect(db_path)
    try:
        initialize_database(connection)
        inserted = 0
        duplicates = 0
        updated = 0

        for record in records:
            row = normalized_account_history_row(record, query_start_utc, query_end_utc)
            existing = connection.execute(
                """
                SELECT category, asset, amount, timestamp_value, status, reference, raw_json
                FROM normalized_account_history_records
                WHERE source = ?
                  AND source_record_id = ?
                """,
                (row["source"], row["source_record_id"]),
            ).fetchone()
            cursor = connection.execute(
                """
                INSERT OR IGNORE INTO normalized_account_history_records (
                    source, source_record_id, category, asset, amount, timestamp_value,
                    timestamp_ms, utc_time, local_time, status, reference, query_start_utc,
                    query_end_utc, raw_json, inserted_at_utc
                )
                VALUES (
                    :source, :source_record_id, :category, :asset, :amount, :timestamp_value,
                    :timestamp_ms, :utc_time, :local_time, :status, :reference, :query_start_utc,
                    :query_end_utc, :raw_json, :inserted_at_utc
                )
                """,
                row,
            )
            if cursor.rowcount == 1:
                inserted += 1
                continue

            connection.execute(
                """
                UPDATE normalized_account_history_records
                SET category = :category,
                    asset = :asset,
                    amount = :amount,
                    timestamp_value = :timestamp_value,
                    timestamp_ms = :timestamp_ms,
                    utc_time = :utc_time,
                    local_time = :local_time,
                    status = :status,
                    reference = :reference,
                    query_start_utc = :query_start_utc,
                    query_end_utc = :query_end_utc,
                    raw_json = :raw_json
                WHERE source = :source
                  AND source_record_id = :source_record_id
                """,
                row,
            )
            if (
                existing is not None
                and existing["category"] == row["category"]
                and existing["asset"] == row["asset"]
                and existing["amount"] == row["amount"]
                and existing["timestamp_value"] == row["timestamp_value"]
                and existing["status"] == row["status"]
                and existing["reference"] == row["reference"]
                and existing["raw_json"] == row["raw_json"]
            ):
                duplicates += 1
            else:
                updated += 1

        total = connection.execute("SELECT COUNT(*) FROM normalized_account_history_records").fetchone()[0]
        connection.commit()
    finally:
        connection.close()

    return {
        "api_returned": len(records),
        "inserted": inserted,
        "updated": updated,
        "duplicates": duplicates,
        "total": total,
    }


def normalized_account_history_category_counts(db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    connection = connect(db_path)
    try:
        initialize_database(connection)
        rows = connection.execute(
            """
            SELECT source, category, COUNT(*) AS count
            FROM normalized_account_history_records
            GROUP BY source, category
            ORDER BY source ASC, category ASC
            """
        ).fetchall()
    finally:
        connection.close()

    return [dict(row) for row in rows]


def normalized_account_history_storage_summary(db_path: Path = DB_PATH) -> dict[str, Any]:
    connection = connect(db_path)
    try:
        initialize_database(connection)
        total = connection.execute("SELECT COUNT(*) AS count FROM normalized_account_history_records").fetchone()["count"]
        source_counts = connection.execute(
            """
            SELECT source, COUNT(*) AS count
            FROM normalized_account_history_records
            GROUP BY source
            ORDER BY count DESC, source ASC
            """
        ).fetchall()
        category_counts = connection.execute(
            """
            SELECT category, COUNT(*) AS count
            FROM normalized_account_history_records
            GROUP BY category
            ORDER BY count DESC, category ASC
            """
        ).fetchall()
        asset_counts = connection.execute(
            """
            SELECT asset, COUNT(*) AS count
            FROM normalized_account_history_records
            WHERE asset IS NOT NULL
              AND asset NOT IN ('', '-')
            GROUP BY asset
            ORDER BY count DESC, asset ASC
            """
        ).fetchall()
        bounds = connection.execute(
            """
            SELECT
                MIN(timestamp_ms) AS earliest_timestamp_ms,
                MAX(timestamp_ms) AS latest_timestamp_ms
            FROM normalized_account_history_records
            WHERE timestamp_ms IS NOT NULL
            """
        ).fetchone()
    finally:
        connection.close()

    return {
        "total": total,
        "source_counts": [dict(row) for row in source_counts],
        "category_counts": [dict(row) for row in category_counts],
        "asset_counts": [dict(row) for row in asset_counts],
        "earliest_timestamp_ms": bounds["earliest_timestamp_ms"],
        "latest_timestamp_ms": bounds["latest_timestamp_ms"],
    }


def recent_normalized_account_history_records(
    limit: int = 10,
    db_path: Path = DB_PATH,
) -> list[dict[str, Any]]:
    safe_limit = max(1, min(int(limit), 100))
    connection = connect(db_path)
    try:
        initialize_database(connection)
        rows = connection.execute(
            """
            SELECT
                source, source_record_id, category, asset, amount, timestamp_value,
                timestamp_ms, utc_time, local_time, status, reference, query_start_utc,
                query_end_utc
            FROM normalized_account_history_records
            WHERE category != 'unknown'
            ORDER BY timestamp_ms IS NULL ASC, timestamp_ms DESC, inserted_at_utc DESC,
                source ASC, source_record_id ASC
            LIMIT ?
            """,
            (safe_limit,),
        ).fetchall()
    finally:
        connection.close()

    return [dict(row) for row in rows]


def normalized_account_history_records_for_day(report_date: date, db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    start_ms, end_ms = local_day_bounds_ms(report_date)
    connection = connect(db_path)
    try:
        initialize_database(connection)
        rows = connection.execute(
            """
            SELECT
                source, source_record_id, category, asset, amount, timestamp_value,
                timestamp_ms, utc_time, local_time, status, reference, query_start_utc,
                query_end_utc, raw_json
            FROM normalized_account_history_records
            WHERE timestamp_ms BETWEEN ? AND ?
            ORDER BY timestamp_ms ASC, source ASC, category ASC
            """,
            (start_ms, end_ms),
        ).fetchall()
    finally:
        connection.close()

    return [dict(row) for row in rows]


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


def clear_settled_position_ledger(db_path: Path = DB_PATH) -> int:
    connection = connect(db_path)
    try:
        initialize_database(connection)
        cursor = connection.execute(
            """
            DELETE FROM ledger_transactions
            WHERE source = 'bitunix_history_positions'
            """
        )
        connection.commit()
        return cursor.rowcount
    finally:
        connection.close()


def newest_settlement_ms(db_path: Path = DB_PATH) -> int | None:
    connection = connect(db_path)
    try:
        initialize_database(connection)
        row = connection.execute(
            """
            SELECT MAX(timestamp_ms) AS newest
            FROM ledger_transactions
            WHERE source = 'bitunix_history_positions'
              AND timestamp_ms IS NOT NULL
            """
        ).fetchone()
    finally:
        connection.close()

    if row is None or row["newest"] is None:
        return None
    return int(row["newest"])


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


def ledger_records_between(
    start_ms: int | None = None,
    end_ms: int | None = None,
    db_path: Path = DB_PATH,
) -> list[dict[str, Any]]:
    clauses = ["timestamp_ms IS NOT NULL"]
    params: list[Any] = []
    if start_ms is not None:
        clauses.append("timestamp_ms >= ?")
        params.append(start_ms)
    if end_ms is not None:
        clauses.append("timestamp_ms <= ?")
        params.append(end_ms)

    connection = connect(db_path)
    try:
        initialize_database(connection)
        rows = connection.execute(
            f"""
            SELECT
                transaction_id, source, source_id, category, symbol, amount, amount_field,
                timestamp_ms, utc_time, local_time, raw_json
            FROM ledger_transactions
            WHERE {' AND '.join(clauses)}
            ORDER BY timestamp_ms ASC, source_id ASC, category ASC
            """,
            params,
        ).fetchall()
    finally:
        connection.close()

    return [dict(row) for row in rows]


def all_ledger_bounds(db_path: Path = DB_PATH) -> tuple[int | None, int | None]:
    connection = connect(db_path)
    try:
        initialize_database(connection)
        row = connection.execute(
            """
            SELECT MIN(timestamp_ms) AS oldest, MAX(timestamp_ms) AS newest
            FROM ledger_transactions
            WHERE timestamp_ms IS NOT NULL
            """
        ).fetchone()
    finally:
        connection.close()

    if row is None:
        return None, None
    oldest = int(row["oldest"]) if row["oldest"] is not None else None
    newest = int(row["newest"]) if row["newest"] is not None else None
    return oldest, newest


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


def tax_records_for_day(report_date: date, db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    start_ms, end_ms = local_day_bounds_ms(report_date)
    connection = connect(db_path)
    try:
        initialize_database(connection)
        rows = connection.execute(
            """
            SELECT
                tax_record_id, source, query_start_utc, query_end_utc, record_date_utc,
                timestamp_ms, utc_time, local_time, type_id, label, account,
                outgoing_asset, outgoing_amount, incoming_asset, incoming_amount,
                fee_asset, fee_amount, raw_json
            FROM tax_records
            WHERE timestamp_ms BETWEEN ? AND ?
            ORDER BY timestamp_ms ASC, type_id ASC, label ASC
            """,
            (start_ms, end_ms),
        ).fetchall()
    finally:
        connection.close()

    return [dict(row) for row in rows]


def account_activity_records_for_day(report_date: date, db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    start_ms, end_ms = local_day_bounds_ms(report_date)
    connection = connect(db_path)
    try:
        initialize_database(connection)
        rows = connection.execute(
            """
            SELECT
                activity_id, source, tax_record_id, query_start_utc, query_end_utc,
                activity_category, direction, record_date_utc, timestamp_ms, utc_time,
                local_time, type_id, label, account, asset, amount, fee_asset,
                fee_amount, net_amount, raw_json
            FROM account_activity_records
            WHERE timestamp_ms BETWEEN ? AND ?
            ORDER BY timestamp_ms ASC, activity_category ASC, type_id ASC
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
            "History position import paginates and syncs incrementally after the newest stored settlement by default.",
            "Deposits, withdrawals, transfers, and adjustments remain unavailable in the authoritative ledger unless a richer ledger endpoint is promoted.",
        ),
    )
