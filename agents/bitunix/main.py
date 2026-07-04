import json
import os
import sys
from collections import defaultdict
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

BRUCEOS_ROOT = Path(__file__).resolve().parents[2]
if str(BRUCEOS_ROOT) not in sys.path:
    sys.path.insert(0, str(BRUCEOS_ROOT))

from bitunix_client import BitunixClient, extract_records
from config import load_config
from database import (
    DailySummary,
    daily_summary,
    decimal_value,
    insert_new_trades,
    insert_settled_position_ledger,
    ledger_records_for_day,
    recent_trade_fills_for_day,
)
from core.formatting import format_money
from core.logging import log
from core.time_utils import local_day_bounds_ms, milliseconds_to_local, milliseconds_to_utc, today_local


BITUNIX_TAX_BASE_URL = "https://openapi.bitunix.com"
BITUNIX_TAX_FILING_PATH = "/api/spot/v1/tax/filing/page"
DEFAULT_TAX_DATA_TYPE_CODES = (
    "PNL",
    "FUNDING_COST",
    "DEPOSIT",
    "WITHDRAWAL",
    "TRANSFER",
    "INTERNAL_TRANSFER",
    "MAIN_SUB_ACCOUNT_TRANSFER",
    "TRANSFER_COPY_TRADING",
    "TRANSFER_BOT",
    "CONVERT_EXCHANGE",
)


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


def report_date_from_env() -> date:
    value = os.getenv("BITUNIX_REPORT_DATE", "").strip()
    if not value:
        return today_local()
    try:
        return date.fromisoformat(value)
    except ValueError:
        log(f"WARNING: Invalid BITUNIX_REPORT_DATE={value!r}; using today's Central date.")
        return today_local()


def tax_base_url_from_env() -> str:
    return os.getenv("BITUNIX_TAX_BASE_URL", "").strip() or BITUNIX_TAX_BASE_URL


def tax_data_type_codes_from_env() -> list[str]:
    value = os.getenv("BITUNIX_TAX_DATA_TYPE_CODES", "").strip()
    if not value:
        return list(DEFAULT_TAX_DATA_TYPE_CODES)
    return [code.strip() for code in value.split(",") if code.strip()]


def iso8601_utc_from_ms(milliseconds: int) -> str:
    return (
        datetime.fromtimestamp(milliseconds / 1000, tz=timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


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

    log(f"Recent trade fill records returned: {len(records)}")
    log("Most recent trade fills (diagnostic; not authoritative daily P&L):")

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


def persist_settled_position_ledger(response: dict[str, Any]) -> None:
    records = extract_records(response)
    summary = insert_settled_position_ledger(records)
    log("Settled ledger storage summary:")
    log(f"History positions returned by API: {summary['api_returned']}")
    log(f"Ledger records derived: {summary['derived_records']}")
    log(f"New ledger records inserted: {summary['inserted']}")
    log(f"Existing ledger records updated: {summary['updated']}")
    log(f"Ledger duplicates skipped: {summary['duplicates']}")
    log(f"Total ledger records in database: {summary['total']}")


def summarize_today(summary: DailySummary) -> None:
    log("Reconciled daily Bitunix summary:")
    log(f"Report date: {summary.report_date.isoformat()} {summary.timezone_name}")
    log(f"Starting balance: {format_money(summary.starting_balance)}")
    log(f"Ending balance: {format_money(summary.ending_balance)}")
    log(f"Realized trading P&L: {format_money(summary.realized_pnl_total)}")
    log(f"Fees: {format_money(summary.fees_total)}")
    log(f"Funding: {format_money(summary.funding_total)}")
    log(f"Deposits: {format_money(summary.deposits_total)}")
    log(f"Withdrawals: {format_money(summary.withdrawals_total)}")
    log(f"Transfers/adjustments: {format_money(summary.transfers_adjustments_total)}")
    log(f"Net after fees: {format_money(summary.net_after_fees)}")
    log(f"Net account movement: {format_money(summary.net_account_movement)}")
    log(f"Ledger records used: {summary.ledger_record_count}")
    for limitation in summary.limitations:
        log(f"Reconciliation note: {limitation}")


def compact_raw_fields(raw_json: str, keys: tuple[str, ...]) -> str:
    try:
        record = json.loads(raw_json)
    except json.JSONDecodeError:
        return "raw_json=unparseable"

    parts: list[str] = []
    for key in keys:
        value = record.get(key)
        if value not in (None, ""):
            parts.append(f"{key}={value}")
    return " ".join(parts) if parts else "no key raw fields"


def summarize_reconciliation_diagnostics(summary: DailySummary) -> None:
    ledger_records = ledger_records_for_day(summary.report_date)
    excluded_fills = recent_trade_fills_for_day(summary.report_date)
    category_totals: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
    symbol_totals: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))

    for record in ledger_records:
        amount = decimal_value(record["amount"])
        category_totals[record["category"]] += amount
        symbol_totals[record["symbol"] or "unknown"] += amount

    log("Reconciliation diagnostic:")
    log(f"Diagnostic date: {summary.report_date.isoformat()} {summary.timezone_name}")
    log("Included ledger records used by reconciled daily report:")
    if not ledger_records:
        log("  none")
    for index, record in enumerate(ledger_records, start=1):
        raw_fields = compact_raw_fields(
            record["raw_json"],
            (
                "positionId",
                "symbol",
                "side",
                "maxQty",
                "entryPrice",
                "closePrice",
                "fee",
                "funding",
                "realizedPNL",
                "ctime",
                "mtime",
            ),
        )
        log(
            f"  {index}. local={record['local_time']} utc={record['utc_time']} "
            f"category={record['category']} symbol={record['symbol'] or '-'} "
            f"amount={format_money(amount)} amount_field={record['amount_field'] or '-'} "
            f"source_id={record['source_id']} "
            f"transaction_id={record['transaction_id']} raw={raw_fields}"
        )

    log("Ledger totals by category:")
    if not category_totals:
        log("  none")
    for category in sorted(category_totals):
        log(f"  {category}: {format_money(category_totals[category])}")

    log("Ledger totals by symbol:")
    if not symbol_totals:
        log("  none")
    for symbol in sorted(symbol_totals):
        log(f"  {symbol}: {format_money(symbol_totals[symbol])}")

    log("Excluded recent trade fills (diagnostic only; not authoritative daily P&L):")
    if not excluded_fills:
        log("  none")
    for index, fill in enumerate(excluded_fills, start=1):
        raw_fields = compact_raw_fields(
            fill["raw_json"],
            (
                "tradeId",
                "id",
                "orderId",
                "symbol",
                "side",
                "qty",
                "price",
                "fee",
                "realizedPNL",
                "pnl",
                "ctime",
                "createTime",
                "timestamp",
            ),
        )
        log(
            f"  {index}. local={fill['local_time']} utc={fill['utc_time']} "
            f"symbol={fill['symbol'] or '-'} side={fill['side'] or '-'} "
            f"qty={fill['qty'] or '-'} price={fill['price'] or '-'} "
            f"fee={format_money(fill['fee'])} pnl={format_money(fill['pnl'])} "
            f"trade_id={fill['trade_id']} raw={raw_fields}"
        )

    log("Unavailable ledger categories:")
    log("  starting_balance, ending_balance, deposits, withdrawals, transfers, adjustments, bonuses")


def summarize_tax_record_sample(records: list[dict[str, Any]]) -> None:
    if not records:
        log("  sample: no tax filing records returned for this query")
        return

    first_record = records[0]
    keys = ", ".join(sorted(first_record.keys()))
    label = first_present(first_record, ("labelEn", "typeId", "account"))
    date_value = first_present(first_record, ("date",))
    outgoing = f"{first_record.get('outgoingAmount', '-')} {first_record.get('outgoingAsset', '-')}"
    incoming = f"{first_record.get('incomingAmount', '-')} {first_record.get('incomingAsset', '-')}"
    fee = f"{first_record.get('feeAmount', '-')} {first_record.get('feeAsset', '-')}"

    log(f"  sample record keys: {keys}")
    log(
        f"  sample record summary: date={date_value} label={label} "
        f"outgoing={outgoing or '-'} incoming={incoming or '-'} fee={fee or '-'}"
    )


def summarize_tax_filing_endpoint_probe(client: BitunixClient, report_date: date) -> None:
    start_ms, end_ms = local_day_bounds_ms(report_date)
    data_type_codes = tax_data_type_codes_from_env()
    body = {
        "startTime": iso8601_utc_from_ms(start_ms),
        "endTime": iso8601_utc_from_ms(end_ms),
        "dataTypeCodes": data_type_codes,
        "page": 1,
        "pageSize": 10,
    }
    base_url = tax_base_url_from_env()

    log("Tax/account activity endpoint probe (diagnostic only):")
    log(f"  endpoint: POST {base_url}{BITUNIX_TAX_FILING_PATH}")
    log("  docs: official Bitunix Spot Tax Filing Interface")
    log(f"  query UTC range: {body['startTime']} to {body['endTime']}")
    log(f"  data type codes: {', '.join(data_type_codes)}")

    try:
        probe = client.probe_private_post(BITUNIX_TAX_FILING_PATH, body, base_url=base_url)
    except Exception as exc:
        log(f"  probe failed before response: {exc}")
        return

    response = probe.get("response")
    log(f"  HTTP status: {probe.get('http_status')}")
    if not isinstance(response, dict):
        log(f"  response type: {type(response).__name__}")
        return

    code = response.get("code", "-")
    msg = response.get("msg", "")
    log(f"  Bitunix response: {code} {msg}".strip())

    data = response.get("data")
    if isinstance(data, dict):
        total = data.get("total", "-")
        current = data.get("current", "-")
        size = data.get("size", "-")
        pages = data.get("pages", "-")
        records = data.get("records")
        record_count = len(records) if isinstance(records, list) else 0
        log(f"  pagination: page={current} size={size} pages={pages} total={total}")
        log(f"  records returned on probe page: {record_count}")
        summarize_tax_record_sample([record for record in records or [] if isinstance(record, dict)])
        return

    log("  response data did not include a paginated tax filing object")
    log("  response keys: " + ", ".join(sorted(response.keys())))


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
    except Exception as exc:
        log(f"WARNING: Bitunix trade history request failed: {exc}")

    try:
        report_date = report_date_from_env()
        log("Requesting Bitunix settled history positions for reconciliation...")
        positions_response = client.get_history_positions(limit=100)
        persist_settled_position_ledger(positions_response)
        summary = daily_summary(report_date)
        summarize_today(summary)
        summarize_reconciliation_diagnostics(summary)
        summarize_tax_filing_endpoint_probe(client, report_date)
    except Exception as exc:
        log(f"WARNING: Bitunix settled position reconciliation failed: {exc}")

    log("Status: ready")


if __name__ == "__main__":
    main()
