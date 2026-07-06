import os
import sys
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import requests

BRUCEOS_ROOT = Path(__file__).resolve().parents[2]
BITUNIX_DIR = Path(__file__).resolve().parent
for path in (BRUCEOS_ROOT, BITUNIX_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from accounting import AccountingReport, build_accounting_reports
from config import load_env_file
from core.formatting import format_money
from core.logging import log
from core.time_utils import DEFAULT_LOCAL_TIMEZONE, today_local


TELEGRAM_API_BASE = "https://api.telegram.org"
REPORT_PERIOD_NAMES = ("Today", "Yesterday", "Last 7 Days", "Last 30 Days")


@dataclass(frozen=True)
class PnlReportLine:
    name: str
    opening_balance: Decimal
    profit_loss: Decimal
    withdrawn: Decimal | None
    net_after_withdrawals: Decimal | None


def env_value(name: str) -> str:
    return os.getenv(name, "").strip()


def telegram_bot_token() -> str:
    return env_value("TELEGRAM_BOT_TOKEN")


def telegram_chat_id() -> str:
    return env_value("TELEGRAM_CHAT_ID")


def report_profit_loss(report: AccountingReport) -> Decimal:
    return report.realized_pnl + report.funding - report.fees


def withdrawals_available() -> bool:
    return env_value("BRUCEOS_WITHDRAWALS_AVAILABLE").lower() in ("1", "true", "yes", "y", "on")


def pnl_line_from_report(report: AccountingReport, include_withdrawals: bool = False) -> PnlReportLine:
    profit_loss = report_profit_loss(report)
    withdrawn = report.withdrawals if include_withdrawals else None
    net_after_withdrawals = profit_loss - withdrawn if withdrawn is not None else None
    return PnlReportLine(
        name=report.name,
        opening_balance=report.starting_balance,
        profit_loss=profit_loss,
        withdrawn=withdrawn,
        net_after_withdrawals=net_after_withdrawals,
    )


def build_pnl_report_lines(reference_date: Any = None) -> list[PnlReportLine]:
    reports = build_accounting_reports(reference_date or today_local())
    report_by_name = {report.name: report for report in reports}
    include_withdrawals = withdrawals_available()
    return [
        pnl_line_from_report(report_by_name[name], include_withdrawals)
        for name in REPORT_PERIOD_NAMES
        if name in report_by_name
    ]


def report_timestamp() -> str:
    local_dt = datetime.now(ZoneInfo(DEFAULT_LOCAL_TIMEZONE))
    time_format = "%-I:%M %p CT" if os.name != "nt" else "%#I:%M %p CT"
    return f"Updated {local_dt.strftime(time_format)}"


def period_display_name(name: str) -> str:
    if name == "Last 7 Days":
        return "7 Days"
    if name == "Last 30 Days":
        return "30 Days"
    return name


def format_withdrawn(value: Decimal | None) -> str:
    return "unavailable" if value is None else format_money(value)


def format_net_after_withdrawals(value: Decimal | None) -> str:
    return "unavailable" if value is None else format_money(value)


def format_pnl_report(lines: list[PnlReportLine], timestamp: str | None = None) -> str:
    parts = [
        "BruceOS P&L Report",
        timestamp or report_timestamp(),
    ]

    withdrawals_missing = any(line.withdrawn is None for line in lines)
    for line in lines:
        parts.extend(
            [
                "",
                period_display_name(line.name),
                f"Open: {format_money(line.opening_balance)}",
                f"P/L: {format_money(line.profit_loss)}",
                f"Withdrawn: {format_withdrawn(line.withdrawn)}",
                f"Net After Withdrawals: {format_net_after_withdrawals(line.net_after_withdrawals)}",
            ]
        )

    if withdrawals_missing:
        parts.extend(
            [
                "",
                "Withdrawals unavailable until Bitunix account activity access is resolved.",
            ]
        )

    return "\n".join(parts)


def send_telegram_message(token: str, chat_id: str, text: str) -> dict[str, Any]:
    response = requests.post(
        f"{TELEGRAM_API_BASE}/bot{token}/sendMessage",
        json={
            "chat_id": chat_id,
            "text": text,
            "disable_web_page_preview": True,
        },
        timeout=20,
    )
    try:
        payload: dict[str, Any] = response.json()
    except ValueError:
        payload = {"raw_text": response.text[:500]}
    if not response.ok:
        raise RuntimeError(f"Telegram send failed: HTTP {response.status_code} {payload}")
    return payload


def main() -> None:
    load_env_file()
    token = telegram_bot_token()
    chat_id = telegram_chat_id()
    message = format_pnl_report(build_pnl_report_lines())

    if not token or not chat_id:
        log("ERROR: Telegram credentials are missing.")
        log("Expected TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in agents/bitunix/.env or environment.")
        log("Report preview:")
        print(message)
        return

    send_telegram_message(token, chat_id, message)
    log("Telegram P&L report sent.")


if __name__ == "__main__":
    main()
