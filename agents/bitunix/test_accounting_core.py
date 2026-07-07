import os
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

BITUNIX_DIR = Path(__file__).resolve().parent
BRUCEOS_ROOT = Path(__file__).resolve().parents[2]
for path in (BRUCEOS_ROOT, BITUNIX_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import main as bitunix_main
from accounting import build_accounting_report, build_standard_periods, ReportPeriod
from core.time_utils import local_day_bounds_ms
from database import connect, initialize_database, insert_settled_position_ledger


class FakeHistoryClient:
    def __init__(self, pages: list[list[dict[str, Any]]]) -> None:
        self.pages = pages
        self.calls: list[dict[str, int | None]] = []

    def get_history_positions(
        self,
        start_time: int | None = None,
        end_time: int | None = None,
        limit: int = 100,
        skip: int = 0,
    ) -> dict[str, Any]:
        self.calls.append(
            {
                "start_time": start_time,
                "end_time": end_time,
                "limit": limit,
                "skip": skip,
            }
        )
        page_index = skip // limit
        page = self.pages[page_index] if page_index < len(self.pages) else []
        return {"code": 0, "data": {"positionList": page}}


def with_temp_db() -> Path:
    temp_dir = TemporaryDirectory()
    db_path = Path(temp_dir.name) / "bitunix-test.db"
    # Keep the TemporaryDirectory alive for the life of the Path object used by the test.
    setattr(db_path, "_temp_dir", temp_dir)  # type: ignore[attr-defined]
    return db_path


def ms_on_day(local_date: date, offset_ms: int) -> int:
    start_ms, _ = local_day_bounds_ms(local_date)
    return start_ms + offset_ms


def position(
    position_id: str,
    local_date: date,
    pnl: str,
    fee: str = "0",
    funding: str = "0",
    symbol: str = "BTCUSDT",
) -> dict[str, Any]:
    return {
        "positionId": position_id,
        "symbol": symbol,
        "side": "LONG",
        "maxQty": "1",
        "entryPrice": "100",
        "closePrice": "110",
        "realizedPNL": pnl,
        "fee": fee,
        "funding": funding,
        "mtime": ms_on_day(local_date, 60 * 60 * 1000),
    }


def insert_ledger_row(
    db_path: Path,
    transaction_id: str,
    category: str,
    amount: str,
    timestamp_ms: int,
    source_id: str | None = None,
    symbol: str = "BTCUSDT",
) -> None:
    connection = connect(db_path)
    try:
        initialize_database(connection)
        connection.execute(
            """
            INSERT INTO ledger_transactions (
                transaction_id, source, source_id, category, symbol, amount, amount_field,
                timestamp_ms, utc_time, local_time, raw_json, inserted_at_utc
            )
            VALUES (?, 'test', ?, ?, ?, ?, 'test_amount', ?, '-', '-', '{}', '-')
            """,
            (transaction_id, source_id or transaction_id, category, symbol, amount, timestamp_ms),
        )
        connection.commit()
    finally:
        connection.close()


def test_history_position_pagination_stops_on_short_page() -> None:
    previous_limit = os.environ.get("BITUNIX_HISTORY_PAGE_LIMIT")
    previous_max_pages = os.environ.get("BITUNIX_HISTORY_MAX_PAGES")
    os.environ["BITUNIX_HISTORY_PAGE_LIMIT"] = "2"
    os.environ["BITUNIX_HISTORY_MAX_PAGES"] = "10"
    try:
        client = FakeHistoryClient(
            [
                [position("p1", date(2026, 7, 5), "10"), position("p2", date(2026, 7, 5), "20")],
                [position("p3", date(2026, 7, 5), "30")],
            ]
        )
        records = bitunix_main.fetch_all_history_positions(client, start_time=12345)  # type: ignore[arg-type]
    finally:
        if previous_limit is None:
            os.environ.pop("BITUNIX_HISTORY_PAGE_LIMIT", None)
        else:
            os.environ["BITUNIX_HISTORY_PAGE_LIMIT"] = previous_limit
        if previous_max_pages is None:
            os.environ.pop("BITUNIX_HISTORY_MAX_PAGES", None)
        else:
            os.environ["BITUNIX_HISTORY_MAX_PAGES"] = previous_max_pages

    assert [call["skip"] for call in client.calls] == [0, 2]
    assert all(call["limit"] == 2 for call in client.calls)
    assert all(call["start_time"] == 12345 for call in client.calls)
    assert [record["positionId"] for record in records] == ["p1", "p2", "p3"]


def test_history_position_pagination_stops_on_repeated_page() -> None:
    previous_limit = os.environ.get("BITUNIX_HISTORY_PAGE_LIMIT")
    previous_max_pages = os.environ.get("BITUNIX_HISTORY_MAX_PAGES")
    os.environ["BITUNIX_HISTORY_PAGE_LIMIT"] = "2"
    os.environ["BITUNIX_HISTORY_MAX_PAGES"] = "10"
    repeated = [position("p1", date(2026, 7, 5), "10"), position("p2", date(2026, 7, 5), "20")]
    try:
        client = FakeHistoryClient([repeated, repeated])
        records = bitunix_main.fetch_all_history_positions(client)  # type: ignore[arg-type]
    finally:
        if previous_limit is None:
            os.environ.pop("BITUNIX_HISTORY_PAGE_LIMIT", None)
        else:
            os.environ["BITUNIX_HISTORY_PAGE_LIMIT"] = previous_limit
        if previous_max_pages is None:
            os.environ.pop("BITUNIX_HISTORY_MAX_PAGES", None)
        else:
            os.environ["BITUNIX_HISTORY_MAX_PAGES"] = previous_max_pages

    assert [call["skip"] for call in client.calls] == [0, 2]
    assert [record["positionId"] for record in records] == ["p1", "p2"]


def test_settled_position_ledger_deduplicates_history_positions() -> None:
    db_path = with_temp_db()
    records = [position("p1", date(2026, 7, 5), "100", fee="5", funding="-2")]

    first = insert_settled_position_ledger(records, db_path)
    second = insert_settled_position_ledger(records, db_path)

    assert first["api_returned"] == 1
    assert first["derived_records"] == 3
    assert first["inserted"] == 3
    assert first["duplicates"] == 0
    assert first["total"] == 3
    assert second["inserted"] == 0
    assert second["duplicates"] == 3
    assert second["total"] == 3


def test_accounting_report_uses_ledger_math_and_balance_movements() -> None:
    db_path = with_temp_db()
    report_day = date(2026, 7, 5)
    prior_day = date(2026, 7, 4)
    start_ms, end_ms = local_day_bounds_ms(report_day)

    insert_ledger_row(db_path, "before-deposit", "deposit", "1000", ms_on_day(prior_day, 1))
    insert_ledger_row(db_path, "before-pnl", "realized_closed_position_pnl", "100", ms_on_day(prior_day, 2))
    insert_ledger_row(db_path, "before-fee", "trading_fee", "10", ms_on_day(prior_day, 3))
    insert_ledger_row(db_path, "before-funding", "funding", "2", ms_on_day(prior_day, 4))

    insert_ledger_row(db_path, "today-pnl", "realized_closed_position_pnl", "200", start_ms + 1, source_id="trade-1")
    insert_ledger_row(db_path, "today-fee", "trading_fee", "20", start_ms + 2, source_id="trade-1")
    insert_ledger_row(db_path, "today-funding", "funding", "-5", start_ms + 3, source_id="trade-1")
    insert_ledger_row(db_path, "today-withdrawal", "withdrawal", "50", start_ms + 4, source_id="withdrawal-1")
    insert_ledger_row(db_path, "today-transfer", "transfer_adjustment", "25", start_ms + 5, source_id="transfer-1")

    report = build_accounting_report(ReportPeriod("Test Day", start_ms, end_ms), db_path)

    assert report.starting_balance == Decimal("1092")
    assert report.realized_pnl == Decimal("200")
    assert report.fees == Decimal("20")
    assert report.funding == Decimal("-5")
    assert report.withdrawals == Decimal("50")
    assert report.transfers == Decimal("25")
    assert report.net == Decimal("150")
    assert report.ending_balance == Decimal("1242")
    assert report.trade_count == 1
    assert report.winning_trades == 1
    assert report.best_symbol == "BTCUSDT"
    assert report.best_symbol_net == Decimal("175")


def test_standard_periods_use_central_time_boundaries() -> None:
    db_path = with_temp_db()
    reference_date = date(2026, 7, 6)
    periods = {period.name: period for period in build_standard_periods(reference_date, db_path)}

    assert (periods["Today"].start_ms, periods["Today"].end_ms) == local_day_bounds_ms(date(2026, 7, 6))
    assert (periods["Yesterday"].start_ms, periods["Yesterday"].end_ms) == local_day_bounds_ms(date(2026, 7, 5))
    assert periods["Last 7 Days"].start_ms == local_day_bounds_ms(date(2026, 6, 30))[0]
    assert periods["Last 7 Days"].end_ms == local_day_bounds_ms(date(2026, 7, 6))[1]
    assert periods["Last 30 Days"].start_ms == local_day_bounds_ms(date(2026, 6, 7))[0]
    assert periods["Last 30 Days"].end_ms == local_day_bounds_ms(date(2026, 7, 6))[1]


if __name__ == "__main__":
    test_history_position_pagination_stops_on_short_page()
    test_history_position_pagination_stops_on_repeated_page()
    test_settled_position_ledger_deduplicates_history_positions()
    test_accounting_report_uses_ledger_math_and_balance_movements()
    test_standard_periods_use_central_time_boundaries()
    print("accounting core tests passed")
