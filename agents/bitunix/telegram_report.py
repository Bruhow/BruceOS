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
PARTNER_PERIOD_NAMES = ("Today", "Yesterday", "Last 7 Days", "Last 30 Days")


@dataclass(frozen=True)
class PartnerReportLine:
    name: str
    opening_balance: Decimal
    profit_loss: Decimal
    withdrawn: Decimal | None
    share: Decimal
    difference: Decimal | None


def env_value(name: str) -> str:
    return os.getenv(name, "").strip()


def telegram_bot_token() -> str:
    return env_value("TELEGRAM_BOT_TOKEN")


def telegram_chat_id() -> str:
    return env_value("TELEGRAM_CHAT_ID")


def partner_profit_loss(report: AccountingReport) -> Decimal:
    return report.realized_pnl + report.funding - report.fees


def partner_share(profit_loss: Decimal) -> Decimal:
    if profit_loss <= 0:
        return Decimal("0")
    return profit_loss * Decimal("0.5")


def withdrawals_available() -> bool:
    return env_value("BRUCEOS_WITHDRAWALS_AVAILABLE").lower() in ("1", "true", "yes", "y", "on")


def partner_line_from_report(report: AccountingReport, include_withdrawals: bool = False) -> PartnerReportLine:
    profit_loss = partner_profit_loss(report)
    share = partner_share(profit_loss)
    withdrawn = report.withdrawals if include_withdrawals else None
    difference = share - withdrawn if withdrawn is not None else None
    return PartnerReportLine(
        name=report.name,
        opening_balance=report.starting_balance,
        profit_loss=profit_loss,
        withdrawn=withdrawn,
        share=share,
        difference=difference,
    )


def build_partner_report_lines(reference_date: Any = None) -> list[PartnerReportLine]:
    reports = build_accounting_reports(reference_date or today_local())
    report_by_name = {report.name: report for report in reports}
    include_withdrawals = withdrawals_available()
    return [
        partner_line_from_report(report_by_name[name], include_withdrawals)
        for name in PARTNER_PERIOD_NAMES
        if name in report_by_name
    ]


def report_timestamp() -> str:
    local_dt = datetime.now(ZoneInfo(DEFAULT_LOCAL_TIMEZONE))
    return local_dt.strftime("%Y-%m-%d %-I:%M %p CT") if os.name != "nt" else local_dt.strftime("%Y-%m-%d %#I:%M %p CT")


def period_display_name(name: str) -> str:
    if name == "Last 7 Days":
        return "7 Days"
    if name == "Last 30 Days":
        return "30 Days"
    return name


def format_withdrawn(value: Decimal | None) -> str:
    return "unavailable" if value is None else format_money(value)


def format_difference(value: Decimal | None) -> str:
    return "unavailable" if value is None else format_money(value)


def format_partner_report(lines: list[PartnerReportLine], timestamp: str | None = None) -> str:
    parts = [
        "BruceOS Partner Report",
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
                f"50% Share: {format_money(line.share)}",
                f"Difference: {format_difference(line.difference)}",
            ]
        )

    if withdrawals_missing:
        parts.extend(
            [
                "",
                "Withdrawals unavailable until Bitunix Tax/account activity access is resolved.",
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
    message = format_partner_report(build_partner_report_lines())

    if not token or not chat_id:
        log("ERROR: Telegram credentials are missing.")
        log("Expected TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in agents/bitunix/.env or environment.")
        log("Report preview:")
        print(message)
        return

    send_telegram_message(token, chat_id, message)
    log("Telegram partner report sent.")


if __name__ == "__main__":
    main()
