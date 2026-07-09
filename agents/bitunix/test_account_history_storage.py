import sys
import tempfile
from datetime import date
from pathlib import Path

BITUNIX_DIR = Path(__file__).resolve().parent
BRUCEOS_ROOT = Path(__file__).resolve().parents[2]
for path in (BRUCEOS_ROOT, BITUNIX_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from account_history_normalizer import normalize_account_history_record
from core.time_utils import local_day_bounds_ms
from database import (
    connect,
    daily_summary,
    initialize_database,
    insert_normalized_account_history_records,
    normalized_account_history_category_counts,
    normalized_account_history_records_for_day,
)


def with_temp_db() -> Path:
    return Path(tempfile.mkdtemp(prefix="bruceos-bitunix-history-test-")) / "bitunix-test.db"


def ms_on_day(local_date: date, offset_ms: int) -> int:
    start_ms, _ = local_day_bounds_ms(local_date)
    return start_ms + offset_ms


def test_normalized_account_history_storage_deduplicates_by_source_and_record_id() -> None:
    db_path = with_temp_db()
    record = normalize_account_history_record(
        "Spot deposit/internal-transfer history",
        {
            "amount": "250.00",
            "coin": "USDT",
            "ctime": ms_on_day(date(2026, 7, 7), 60 * 60 * 1000),
            "id": "deposit-123",
            "network": "TRC20",
            "status": "SUCCESS",
            "type": "deposit",
            "transactionHash": "0xabc123",
        },
    )

    first = insert_normalized_account_history_records([record], "2026-07-07T05:00:00Z", "2026-07-08T04:59:59Z", db_path)
    second = insert_normalized_account_history_records([record], "2026-07-07T05:00:00Z", "2026-07-08T04:59:59Z", db_path)

    assert first["api_returned"] == 1
    assert first["inserted"] == 1
    assert first["duplicates"] == 0
    assert first["total"] == 1
    assert second["inserted"] == 0
    assert second["duplicates"] == 1
    assert second["total"] == 1


def test_normalized_account_history_storage_updates_preserved_evidence() -> None:
    db_path = with_temp_db()
    original = normalize_account_history_record("Spot deposit/internal-transfer history", {"id": "d1", "amount": "1", "coin": "USDT", "type": "deposit"})
    changed = normalize_account_history_record("Spot deposit/internal-transfer history", {"id": "d1", "amount": "2", "coin": "USDT", "type": "deposit"})

    insert_normalized_account_history_records([original], "2026-07-07T05:00:00Z", "2026-07-08T04:59:59Z", db_path)
    summary = insert_normalized_account_history_records([changed], "2026-07-07T05:00:00Z", "2026-07-08T04:59:59Z", db_path)

    rows = normalized_account_history_category_counts(db_path)

    assert summary["updated"] == 1
    assert summary["total"] == 1
    assert rows == [{"source": "Spot deposit/internal-transfer history", "category": "inbound", "count": 1}]


def test_normalized_account_history_records_are_queryable_and_do_not_affect_accounting() -> None:
    db_path = with_temp_db()
    record = normalize_account_history_record(
        "Spot withdrawal/internal-transfer history",
        {
            "id": "w1",
            "amount": "10",
            "coin": "USDT",
            "ctime": ms_on_day(date(2026, 7, 7), 60 * 60 * 1000),
            "type": "withdraw",
            "status": "SUCCESS",
        },
    )

    insert_normalized_account_history_records([record], "2026-07-07T05:00:00Z", "2026-07-08T04:59:59Z", db_path)
    rows = normalized_account_history_records_for_day(date(2026, 7, 7), db_path)
    summary = daily_summary(date(2026, 7, 7), db_path)

    assert len(rows) == 1
    assert rows[0]["category"] == "outbound"
    assert rows[0]["asset"] == "USDT"
    assert summary.ledger_record_count == 0
    assert summary.net_account_movement == 0


def test_normalized_account_history_table_is_separate_from_ledger_transactions() -> None:
    db_path = with_temp_db()
    connection = connect(db_path)
    try:
        initialize_database(connection)
        normalized_columns = {row["name"] for row in connection.execute("PRAGMA table_info(normalized_account_history_records)").fetchall()}
        ledger_rows = connection.execute("SELECT COUNT(*) AS count FROM ledger_transactions").fetchone()["count"]
    finally:
        connection.close()

    assert "source_record_id" in normalized_columns
    assert "raw_json" in normalized_columns
    assert ledger_rows == 0


if __name__ == "__main__":
    test_normalized_account_history_storage_deduplicates_by_source_and_record_id()
    test_normalized_account_history_storage_updates_preserved_evidence()
    test_normalized_account_history_records_are_queryable_and_do_not_affect_accounting()
    test_normalized_account_history_table_is_separate_from_ledger_transactions()
    print("account history storage tests passed")
