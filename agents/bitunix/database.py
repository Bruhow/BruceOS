import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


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


def timestamp_to_datetimes(value: Any) -> tuple[int | None, str, str]:
    if value in (None, ""):
        return None, "-", "-"

    try:
        timestamp_ms = int(float(str(value)))
    except (OSError, OverflowError, ValueError):
        return None, "-", "-"

    utc_dt = datetime.fromtimestamp(timestamp_ms / 1000, tz=timezone.utc)
    local_dt = utc_dt.astimezone()
    return (
        timestamp_ms,
        utc_dt.strftime("%Y-%m-%d %H:%M:%S UTC"),
        local_dt.strftime("%Y-%m-%d %H:%M:%S %Z"),
    )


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
    with connect(db_path) as connection:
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

    return {
        "api_returned": len(records),
        "inserted": inserted,
        "duplicates": duplicates,
        "total": total,
    }
