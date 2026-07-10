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
from account_history_report import build_report_lines, report_limit_from_env
from core.time_utils import local_day_bounds_ms
from database import insert_normalized_account_history_records


def with_temp_db() -> Path:
    return Path(tempfile.mkdtemp(prefix="bruceos-bitunix-history-report-test-")) / "bitunix-test.db"


def ms_on_day(local_date: date, offset_ms: int) -> int:
    start_ms, _ = local_day_bounds_ms(local_date)
    return start_ms + offset_ms


def report_text(db_path: Path, limit: int = 10) -> str:
    return "\n".join(build_report_lines(db_path, limit))


def test_empty_report_is_readable_and_sanitized() -> None:
    text = report_text(with_temp_db())

    assert "Total stored normalized records: 0" in text
    assert "No normalized account-history records stored yet. Run bohistory first." in text
    assert "Counts by source:\n  none" in text
    assert "Recent non-unknown records:\n  none" in text
    assert "raw_json" not in text


def test_report_summarizes_counts_bounds_and_recent_non_unknown_records() -> None:
    db_path = with_temp_db()
    deposit = normalize_account_history_record(
        "Spot deposit/internal-transfer history",
        {
            "amount": "250.00",
            "coin": "USDT",
            "ctime": ms_on_day(date(2026, 7, 7), 60 * 60 * 1000),
            "id": "deposit-123",
            "status": "SUCCESS",
            "type": "deposit",
            "transactionHash": "0xabc123",
        },
    )
    unknown = normalize_account_history_record(
        "Spot account balance",
        {
            "coin": "BTC",
            "balance": "0.5",
            "ctime": ms_on_day(date(2026, 7, 7), 2 * 60 * 60 * 1000),
            "id": "balance-123",
        },
    )

    insert_normalized_account_history_records([deposit, unknown], "2026-07-07T05:00:00Z", "2026-07-08T04:59:59Z", db_path)
    text = report_text(db_path)

    assert "Total stored normalized records: 2" in text
    assert "Spot deposit/internal-transfer history: 1" in text
    assert "Spot account balance: 1" in text
    assert "inbound: 1" in text
    assert "unknown: 1" in text
    assert "USDT: 1" in text
    assert "BTC: 1" in text
    assert "Earliest stored timestamp: timestamp_ms=" in text
    assert "Latest stored timestamp: timestamp_ms=" in text
    assert "category=inbound" in text
    assert "deposit-123" in text
    assert "balance-123" not in text
    assert "raw_json" not in text


def test_report_limit_from_env_uses_default_for_invalid_values() -> None:
    previous = None
    import os

    previous = os.environ.get("BITUNIX_ACCOUNT_HISTORY_REPORT_LIMIT")
    os.environ["BITUNIX_ACCOUNT_HISTORY_REPORT_LIMIT"] = "not-a-number"
    try:
        assert report_limit_from_env() == 10
    finally:
        if previous is None:
            os.environ.pop("BITUNIX_ACCOUNT_HISTORY_REPORT_LIMIT", None)
        else:
            os.environ["BITUNIX_ACCOUNT_HISTORY_REPORT_LIMIT"] = previous


if __name__ == "__main__":
    test_empty_report_is_readable_and_sanitized()
    test_report_summarizes_counts_bounds_and_recent_non_unknown_records()
    test_report_limit_from_env_uses_default_for_invalid_values()
    print("account history report tests passed")
