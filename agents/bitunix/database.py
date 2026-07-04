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
    trade_count: int
    realized_pnl_total: Decimal
    fees_total: Decimal

    @property
    def net_after_fees(self) -> Decimal:
        return self.realized_pnl_total - self.fees_total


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
    connection.commit()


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


def daily_summary(report_date: date | None = None, db_path: Path = DB_PATH) -> DailySummary:
    summary_date = report_date or today_local()
    start_ms, end_ms = local_day_bounds_ms(summary_date)
    connection = connect(db_path)
    try:
        initialize_database(connection)
        rows = connection.execute(
            """
            SELECT pnl, fee
            FROM trades
            WHERE timestamp_ms BETWEEN ? AND ?
            """,
            (start_ms, end_ms),
        ).fetchall()
    finally:
        connection.close()

    realized_pnl_total = sum((decimal_value(row["pnl"]) for row in rows), Decimal("0"))
    fees_total = sum((decimal_value(row["fee"]) for row in rows), Decimal("0"))
    return DailySummary(
        report_date=summary_date,
        timezone_name=DEFAULT_LOCAL_TIMEZONE,
        trade_count=len(rows),
        realized_pnl_total=realized_pnl_total,
        fees_total=fees_total,
    )
