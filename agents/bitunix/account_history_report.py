import os
import sys
from pathlib import Path
from typing import Any


BRUCEOS_ROOT = Path(__file__).resolve().parents[2]
if str(BRUCEOS_ROOT) not in sys.path:
    sys.path.insert(0, str(BRUCEOS_ROOT))

from core.logging import log
from core.time_utils import timestamp_to_datetimes
from database import DB_PATH, normalized_account_history_storage_summary, recent_normalized_account_history_records


DEFAULT_REPORT_LIMIT = 10
MAX_REPORT_LIMIT = 100


def report_limit_from_env() -> int:
    value = os.getenv("BITUNIX_ACCOUNT_HISTORY_REPORT_LIMIT", "").strip()
    if not value:
        return DEFAULT_REPORT_LIMIT
    try:
        return max(1, min(int(value), MAX_REPORT_LIMIT))
    except ValueError:
        return DEFAULT_REPORT_LIMIT


def display_value(value: Any) -> str:
    if value in (None, ""):
        return "-"
    return str(value)


def count_section(title: str, rows: list[dict[str, Any]], key: str) -> list[str]:
    lines = [f"{title}:"]
    if not rows:
        lines.append("  none")
        return lines

    for row in rows:
        lines.append(f"  {display_value(row.get(key))}: {row.get('count', 0)}")
    return lines


def timestamp_line(label: str, timestamp_ms: int | None) -> str:
    if timestamp_ms is None:
        return f"{label}: none"
    normalized_ms, utc_time, local_time = timestamp_to_datetimes(timestamp_ms)
    return f"{label}: timestamp_ms={normalized_ms} utc={utc_time} local={local_time}"


def format_recent_record(index: int, record: dict[str, Any]) -> str:
    return (
        f"  {index}. "
        f"local={display_value(record.get('local_time'))} "
        f"utc={display_value(record.get('utc_time'))} "
        f"source={display_value(record.get('source'))} "
        f"category={display_value(record.get('category'))} "
        f"asset={display_value(record.get('asset'))} "
        f"amount={display_value(record.get('amount'))} "
        f"status={display_value(record.get('status'))} "
        f"reference={display_value(record.get('reference'))} "
        f"source_record_id={display_value(record.get('source_record_id'))}"
    )


def build_report_lines(db_path: Path = DB_PATH, limit: int = DEFAULT_REPORT_LIMIT) -> list[str]:
    summary = normalized_account_history_storage_summary(db_path)
    recent_records = recent_normalized_account_history_records(limit, db_path)

    lines = [
        "BruceOS - Bitunix normalized account-history storage report",
        "Database: runtime/data/bitunix.db",
        f"Total stored normalized records: {summary['total']}",
    ]
    if summary["total"] == 0:
        lines.append("No normalized account-history records stored yet. Run bohistory first.")

    lines.extend(count_section("Counts by source", summary["source_counts"], "source"))
    lines.extend(count_section("Counts by category", summary["category_counts"], "category"))
    lines.extend(count_section("Counts by asset", summary["asset_counts"], "asset"))
    lines.append(timestamp_line("Earliest stored timestamp", summary["earliest_timestamp_ms"]))
    lines.append(timestamp_line("Latest stored timestamp", summary["latest_timestamp_ms"]))
    lines.append("Recent non-unknown records:")
    if not recent_records:
        lines.append("  none")
    else:
        for index, record in enumerate(recent_records, start=1):
            lines.append(format_recent_record(index, record))
    return lines


def main() -> None:
    for line in build_report_lines(limit=report_limit_from_env()):
        log(line)


if __name__ == "__main__":
    main()
