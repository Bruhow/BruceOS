from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
import sys
from typing import Any

BITUNIX_DIR = Path(__file__).resolve().parent
if str(BITUNIX_DIR) not in sys.path:
    sys.path.insert(0, str(BITUNIX_DIR))

from core.time_utils import local_day_bounds_ms, today_local
from database import DB_PATH, all_ledger_bounds, decimal_value, ledger_records_between


LEDGER_PNL_CATEGORY = "realized_closed_position_pnl"
LEDGER_FEE_CATEGORY = "trading_fee"
LEDGER_FUNDING_CATEGORY = "funding"
LEDGER_DEPOSIT_CATEGORY = "deposit"
LEDGER_WITHDRAWAL_CATEGORY = "withdrawal"
LEDGER_TRANSFER_CATEGORY = "transfer_adjustment"


@dataclass(frozen=True)
class ReportPeriod:
    name: str
    start_ms: int | None
    end_ms: int | None


@dataclass(frozen=True)
class AccountingReport:
    name: str
    start_ms: int | None
    end_ms: int | None
    starting_balance: Decimal
    ending_balance: Decimal
    cumulative_realized_pnl: Decimal
    cumulative_fees: Decimal
    cumulative_funding: Decimal
    cumulative_deposits: Decimal
    cumulative_withdrawals: Decimal
    cumulative_transfers: Decimal
    realized_pnl: Decimal
    fees: Decimal
    funding: Decimal
    deposits: Decimal
    withdrawals: Decimal
    transfers: Decimal
    net: Decimal
    trade_count: int
    winning_trades: int
    losing_trades: int
    largest_win: Decimal
    largest_loss: Decimal
    best_symbol: str
    best_symbol_net: Decimal
    worst_symbol: str
    worst_symbol_net: Decimal


def ledger_amount_to_account_movement(category: str, amount: Decimal) -> Decimal:
    if category == LEDGER_FEE_CATEGORY:
        return -abs(amount)
    if category == LEDGER_WITHDRAWAL_CATEGORY:
        return -abs(amount)
    if category == LEDGER_DEPOSIT_CATEGORY:
        return abs(amount)
    return amount


def build_standard_periods(reference_date: date | None = None, db_path: Path = DB_PATH) -> list[ReportPeriod]:
    today = reference_date or today_local()
    yesterday = today - timedelta(days=1)
    month_start = today.replace(day=1)
    year_start = today.replace(month=1, day=1)
    oldest_ms, newest_ms = all_ledger_bounds(db_path)

    return [
        day_period("Today", today),
        day_period("Yesterday", yesterday),
        day_range_period("Last 7 Days", today - timedelta(days=6), today),
        day_range_period("Last 30 Days", today - timedelta(days=29), today),
        day_range_period("Month-to-Date", month_start, today),
        day_range_period("Year-to-Date", year_start, today),
        ReportPeriod("Lifetime", oldest_ms, newest_ms),
    ]


def day_period(name: str, day: date) -> ReportPeriod:
    start_ms, end_ms = local_day_bounds_ms(day)
    return ReportPeriod(name, start_ms, end_ms)


def day_range_period(name: str, start_day: date, end_day: date) -> ReportPeriod:
    start_ms, _ = local_day_bounds_ms(start_day)
    _, end_ms = local_day_bounds_ms(end_day)
    return ReportPeriod(name, start_ms, end_ms)


def build_accounting_reports(reference_date: date | None = None, db_path: Path = DB_PATH) -> list[AccountingReport]:
    return [build_accounting_report(period, db_path) for period in build_standard_periods(reference_date, db_path)]


def build_accounting_report(period: ReportPeriod, db_path: Path = DB_PATH) -> AccountingReport:
    period_records = ledger_records_between(period.start_ms, period.end_ms, db_path)
    through_period_records = ledger_records_between(None, period.end_ms, db_path)
    if period.start_ms is None:
        before_period_records: list[dict[str, Any]] = []
    else:
        before_period_records = ledger_records_between(None, period.start_ms - 1, db_path)

    period_totals = ledger_totals(period_records)
    cumulative_totals = ledger_totals(through_period_records)
    starting_balance = account_movement_total(before_period_records)
    ending_balance = account_movement_total(through_period_records)
    trade_stats = closed_position_trade_stats(period_records)

    return AccountingReport(
        name=period.name,
        start_ms=period.start_ms,
        end_ms=period.end_ms,
        starting_balance=starting_balance,
        ending_balance=ending_balance,
        cumulative_realized_pnl=cumulative_totals[LEDGER_PNL_CATEGORY],
        cumulative_fees=abs(cumulative_totals[LEDGER_FEE_CATEGORY]),
        cumulative_funding=cumulative_totals[LEDGER_FUNDING_CATEGORY],
        cumulative_deposits=cumulative_totals[LEDGER_DEPOSIT_CATEGORY],
        cumulative_withdrawals=abs(cumulative_totals[LEDGER_WITHDRAWAL_CATEGORY]),
        cumulative_transfers=cumulative_totals[LEDGER_TRANSFER_CATEGORY],
        realized_pnl=period_totals[LEDGER_PNL_CATEGORY],
        fees=abs(period_totals[LEDGER_FEE_CATEGORY]),
        funding=period_totals[LEDGER_FUNDING_CATEGORY],
        deposits=period_totals[LEDGER_DEPOSIT_CATEGORY],
        withdrawals=abs(period_totals[LEDGER_WITHDRAWAL_CATEGORY]),
        transfers=period_totals[LEDGER_TRANSFER_CATEGORY],
        net=account_movement_total(period_records),
        trade_count=trade_stats["trade_count"],
        winning_trades=trade_stats["winning_trades"],
        losing_trades=trade_stats["losing_trades"],
        largest_win=trade_stats["largest_win"],
        largest_loss=trade_stats["largest_loss"],
        best_symbol=trade_stats["best_symbol"],
        best_symbol_net=trade_stats["best_symbol_net"],
        worst_symbol=trade_stats["worst_symbol"],
        worst_symbol_net=trade_stats["worst_symbol_net"],
    )


def ledger_totals(records: list[dict[str, Any]]) -> dict[str, Decimal]:
    totals = {
        LEDGER_PNL_CATEGORY: Decimal("0"),
        LEDGER_FEE_CATEGORY: Decimal("0"),
        LEDGER_FUNDING_CATEGORY: Decimal("0"),
        LEDGER_DEPOSIT_CATEGORY: Decimal("0"),
        LEDGER_WITHDRAWAL_CATEGORY: Decimal("0"),
        LEDGER_TRANSFER_CATEGORY: Decimal("0"),
    }
    for record in records:
        category = record["category"]
        if category in totals:
            amount = decimal_value(record["amount"])
            if category == LEDGER_FEE_CATEGORY:
                amount = -abs(amount)
            totals[category] += amount
    return totals


def account_movement_total(records: list[dict[str, Any]]) -> Decimal:
    total = Decimal("0")
    for record in records:
        total += ledger_amount_to_account_movement(record["category"], decimal_value(record["amount"]))
    return total


def closed_position_trade_stats(records: list[dict[str, Any]]) -> dict[str, Any]:
    trades: dict[str, dict[str, Any]] = {}
    for record in records:
        source_id = record["source_id"]
        trade = trades.setdefault(
            source_id,
            {
                "symbol": record["symbol"] or "unknown",
                "realized_pnl": Decimal("0"),
                "net": Decimal("0"),
                "has_pnl": False,
            },
        )
        amount = decimal_value(record["amount"])
        if record["category"] == LEDGER_PNL_CATEGORY:
            trade["realized_pnl"] += amount
            trade["has_pnl"] = True
        trade["net"] += ledger_amount_to_account_movement(record["category"], amount)

    closed_trades = [trade for trade in trades.values() if trade["has_pnl"]]
    wins = [trade["realized_pnl"] for trade in closed_trades if trade["realized_pnl"] > 0]
    losses = [trade["realized_pnl"] for trade in closed_trades if trade["realized_pnl"] < 0]
    symbol_totals: dict[str, Decimal] = {}
    for trade in closed_trades:
        symbol = trade["symbol"] or "unknown"
        symbol_totals[symbol] = symbol_totals.get(symbol, Decimal("0")) + trade["net"]

    best_symbol, best_symbol_net = best_symbol_result(symbol_totals)
    worst_symbol, worst_symbol_net = worst_symbol_result(symbol_totals)

    return {
        "trade_count": len(closed_trades),
        "winning_trades": len(wins),
        "losing_trades": len(losses),
        "largest_win": max(wins) if wins else Decimal("0"),
        "largest_loss": min(losses) if losses else Decimal("0"),
        "best_symbol": best_symbol,
        "best_symbol_net": best_symbol_net,
        "worst_symbol": worst_symbol,
        "worst_symbol_net": worst_symbol_net,
    }


def best_symbol_result(symbol_totals: dict[str, Decimal]) -> tuple[str, Decimal]:
    if not symbol_totals:
        return "-", Decimal("0")
    symbol, amount = max(symbol_totals.items(), key=lambda item: item[1])
    return symbol, amount


def worst_symbol_result(symbol_totals: dict[str, Decimal]) -> tuple[str, Decimal]:
    if not symbol_totals:
        return "-", Decimal("0")
    symbol, amount = min(symbol_totals.items(), key=lambda item: item[1])
    return symbol, amount
