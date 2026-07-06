import sys
import types
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

BITUNIX_DIR = Path(__file__).resolve().parent
BRUCEOS_ROOT = Path(__file__).resolve().parents[2]
for path in (BRUCEOS_ROOT, BITUNIX_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

sys.modules.setdefault("requests", types.SimpleNamespace(post=lambda *args, **kwargs: None))

from accounting import AccountingReport
from telegram_report import format_pnl_report, pnl_line_from_report


def sample_report(name: str, realized_pnl: str) -> AccountingReport:
    return AccountingReport(
        name=name,
        start_ms=0,
        end_ms=1,
        starting_balance=Decimal("1000"),
        ending_balance=Decimal("1100"),
        cumulative_realized_pnl=Decimal("0"),
        cumulative_fees=Decimal("0"),
        cumulative_funding=Decimal("0"),
        cumulative_deposits=Decimal("0"),
        cumulative_withdrawals=Decimal("0"),
        cumulative_transfers=Decimal("0"),
        realized_pnl=Decimal(realized_pnl),
        fees=Decimal("10"),
        funding=Decimal("5"),
        deposits=Decimal("0"),
        withdrawals=Decimal("0"),
        transfers=Decimal("0"),
        net=Decimal("0"),
        trade_count=0,
        winning_trades=0,
        losing_trades=0,
        largest_win=Decimal("0"),
        largest_loss=Decimal("0"),
        best_symbol="-",
        best_symbol_net=Decimal("0"),
        worst_symbol="-",
        worst_symbol_net=Decimal("0"),
    )


def test_pnl_report_format() -> None:
    today = pnl_line_from_report(sample_report("Today", "205"))
    yesterday = pnl_line_from_report(sample_report("Yesterday", "-50"))
    message = format_pnl_report([today, yesterday], timestamp="Updated 3:00 PM CT")

    assert "BruceOS P&L Report" in message
    assert "Updated 3:00 PM CT" in message
    assert "Today\nOpen: $1,000.00\nP/L: $200.00" in message
    assert "Withdrawn: unavailable" in message
    assert "Net After Withdrawals: unavailable" in message
    assert "Yesterday\nOpen: $1,000.00\nP/L: -$55.00" in message
    assert "50% Share" not in message
    assert "Difference" not in message
    assert "Partner Share" not in message
    assert "Still Owed" not in message
    assert "Withdrawals unavailable until Bitunix account activity access is resolved." in message


def test_pnl_report_with_available_withdrawal() -> None:
    report = sample_report("Today", "205")
    report = replace(report, withdrawals=Decimal("80"))
    line = pnl_line_from_report(report, include_withdrawals=True)
    message = format_pnl_report([line], timestamp="Updated 3:00 PM CT")

    assert "Withdrawn: $80.00" in message
    assert "Net After Withdrawals: $120.00" in message
    assert "Withdrawals unavailable" not in message


if __name__ == "__main__":
    test_pnl_report_format()
    test_pnl_report_with_available_withdrawal()
    print("telegram report formatting tests passed")
