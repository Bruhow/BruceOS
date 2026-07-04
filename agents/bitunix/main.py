import sys
from pathlib import Path
from typing import Any

BRUCEOS_ROOT = Path(__file__).resolve().parents[2]
if str(BRUCEOS_ROOT) not in sys.path:
    sys.path.insert(0, str(BRUCEOS_ROOT))

from bitunix_client import BitunixClient, extract_records
from config import load_config
from database import DailySummary, daily_summary, insert_new_trades
from core.formatting import format_money
from core.logging import log
from core.time_utils import milliseconds_to_local, milliseconds_to_utc


def summarize_account(response: dict[str, Any]) -> None:
    code = response.get("code")
    msg = response.get("msg", "")
    log(f"Bitunix account response: {code} {msg}".strip())

    data = response.get("data")
    if not data:
        log("No account data returned.")
        return

    account = data[0] if isinstance(data, list) else data
    margin_coin = account.get("marginCoin", "unknown")
    available = account.get("available", "unknown")
    frozen = account.get("frozen", "unknown")
    margin = account.get("margin", "unknown")
    transfer = account.get("transfer", "unknown")
    position_mode = account.get("positionMode", "unknown")
    cross_pnl = account.get("crossUnrealizedPNL", "unknown")
    isolated_pnl = account.get("isolationUnrealizedPNL", "unknown")

    log(f"Margin coin: {margin_coin}")
    log(f"Available: {format_money(available)}")
    log(f"Frozen: {format_money(frozen)}")
    log(f"Position margin: {format_money(margin)}")
    log(f"Transferable: {format_money(transfer)}")
    log(f"Position mode: {position_mode}")
    log(f"Cross unrealized P&L: {format_money(cross_pnl)}")
    log(f"Isolated unrealized P&L: {format_money(isolated_pnl)}")


def first_present(record: dict[str, Any], keys: tuple[str, ...], default: str = "-") -> Any:
    for key in keys:
        value = record.get(key)
        if value not in (None, ""):
            return value
    return default


def summarize_trade_history(response: dict[str, Any]) -> None:
    code = response.get("code")
    msg = response.get("msg", "")
    log(f"Bitunix trade history response: {code} {msg}".strip())

    records = extract_records(response)
    if not records:
        log("No recent trade records returned.")
        log("Raw response keys: " + ", ".join(sorted(response.keys())))
        data = response.get("data")
        if isinstance(data, dict):
            log("Data keys: " + ", ".join(sorted(data.keys())))
        return

    log(f"Recent trade records returned: {len(records)}")
    log("Most recent trades:")

    for index, record in enumerate(records[:10], start=1):
        symbol = first_present(record, ("symbol", "pair"))
        side = first_present(record, ("side", "tradeSide", "positionSide"))
        qty = first_present(record, ("qty", "volume", "amount", "baseVolume"))
        price = first_present(record, ("price", "avgPrice", "dealPrice"))
        fee = first_present(record, ("fee", "tradeFee"))
        pnl = first_present(record, ("realizedPNL", "realizedPnl", "profit", "pnl"))
        created_time = first_present(record, ("ctime", "createTime", "time", "timestamp"))
        utc_time = milliseconds_to_utc(created_time)
        local_time = milliseconds_to_local(created_time)

        log(
            f"{index}. symbol={symbol} side={side} qty={qty} "
            f"price={price} fee={format_money(fee)} pnl={format_money(pnl)} "
            f"time_utc={utc_time} time_local={local_time}"
        )


def persist_trade_history(response: dict[str, Any]) -> None:
    records = extract_records(response)
    summary = insert_new_trades(records)
    log("Trade storage summary:")
    log(f"Trades returned by API: {summary['api_returned']}")
    log(f"New trades inserted: {summary['inserted']}")
    log(f"Duplicates skipped: {summary['duplicates']}")
    log(f"Total trades in database: {summary['total']}")


def summarize_today(summary: DailySummary) -> None:
    log("Daily Bitunix summary:")
    log(f"Report date: {summary.report_date.isoformat()} {summary.timezone_name}")
    log(f"Trade count: {summary.trade_count}")
    log(f"Realized P&L total: {format_money(summary.realized_pnl_total)}")
    log(f"Fees total: {format_money(summary.fees_total)}")
    log(f"Net after fees: {format_money(summary.net_after_fees)}")


def main() -> None:
    log("BruceOS - Bitunix Agent starting")

    config = load_config()
    log(f"API key: {config.masked_api_key}")
    log(f"Base URL: {config.base_url}")
    log(f"Margin coin: {config.margin_coin}")

    if not config.is_configured:
        log("ERROR: Bitunix API credentials are missing from agents/bitunix/.env")
        log("Expected BITUNIX_API_KEY and BITUNIX_SECRET_KEY")
        return

    client = BitunixClient(config)

    try:
        log("Connecting to Bitunix futures account endpoint...")
        account_response = client.get_single_account()
        log("Connected to Bitunix successfully.")
        summarize_account(account_response)
    except Exception as exc:
        log(f"ERROR: Bitunix account connection failed: {exc}")
        return

    try:
        log("Requesting recent Bitunix trade history...")
        trade_response = client.get_history_trades(limit=10)
        summarize_trade_history(trade_response)
        persist_trade_history(trade_response)
        summarize_today(daily_summary())
    except Exception as exc:
        log(f"WARNING: Bitunix trade history request failed: {exc}")

    log("Status: ready")


if __name__ == "__main__":
    main()
