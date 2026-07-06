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

from accounting import AccountingReport, build_accounting_reports
from bitunix_client import BitunixClient, extract_records
from config import BitunixConfig, load_config, load_tax_config
from database import (
    DailySummary,
    account_activity_records_for_day,
    clear_settled_position_ledger,
    daily_summary,
    decimal_value,
    insert_account_activity_records,
    insert_new_trades,
    insert_settled_position_ledger,
    insert_tax_records,
    ledger_records_for_day,
    newest_settlement_ms,
    recent_trade_fills_for_day,
    tax_records_for_day,
)
from core.formatting import format_money
from core.logging import log
from core.time_utils import local_day_bounds_ms, milliseconds_to_local, milliseconds_to_utc, today_local


BITUNIX_TAX_BASE_URL = "https://openapi.bitunix.com"
BITUNIX_TAX_FILING_PATH = "/api/spot/v1/tax/filing/page"
BITUNIX_SPOT_ACCOUNT_PATH = "/api/spot/v1/user/account"
DEFAULT_TAX_DATA_TYPE_CODES = (
    "PNL",
    "FUNDING_COST",
    "GURANTEED_SL_FEE",
    "CONVERT",
    "CONVERT_SMALL_BALANCE",
    "FIAT_EXCHANGE",
    "FIAT_DEPOSIT",
    "FIAT_WITHDRAWAL",
    "BANK_TRANSFER_BUY",
    "CARD_DEPOSIT",
    "DEPOSIT",
    "WITHDRAWAL",
    "TRANSFER",
    "INTERNAL_TRANSFER",
    "MAIN_SUB_ACCOUNT_TRANSFER",
    "TRANSFER_COPY_TRADING",
    "TRANSFER_BOT",
    "CARD_TRANSFER_IN",
    "CARD_TRANSFER_OUT",
    "CFD_TRANSFER",
    "CONVERT_EXCHANGE",
    "REFERRAL_COMMISSION",
    "REFERRAL_CASHBACK",
    "GIFTS_REWARDS",
    "OTHER_REWARDS",
    "TRADING_BONUS",
    "REWARD_TOKENS",
    "BONUS_REDEMPTION",
    "FORTUNE_BONUS_WITHDRAWAL",
    "FORTUNE_FUND_WITHDRAWAL",
    "GIFT_FUND_WITHDRAWAL",
    "COUPON_MARGIN_TRANSFER",
    "CARD_PAYMENT",
    "CARD_REFUND",
    "CARD_REVERSAL",
    "CARD_CASHBACK",
    "CARD_FX_FEE",
    "CARD_SMALL_VALUE_FEE",
    "CARD_CREDIT",
    "CARD_SETTLEMENT_ADVANCE",
    "CARD_ADVANCE_REPAYMENT",
    "CARD_REWARD",
    "CARD_MANUAL_ADJUSTMENT_IN",
    "CARD_MANUAL_ADJUSTMENT_OUT",
    "CFD_SWAP_FEE",
    "CFD_DIVIDEND",
    "CFD_COMPENSATION",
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


def bool_env(name: str) -> bool:
    return os.getenv(name, "").strip().lower() in ("1", "true", "yes", "y", "on")


def history_page_limit_from_env() -> int:
    value = os.getenv("BITUNIX_HISTORY_PAGE_LIMIT", "").strip()
    if not value:
        return 100
    try:
        limit = int(value)
    except ValueError:
        log(f"WARNING: Invalid BITUNIX_HISTORY_PAGE_LIMIT={value!r}; using 100.")
        return 100
    return max(1, min(limit, 100))


def history_max_pages_from_env() -> int:
    value = os.getenv("BITUNIX_HISTORY_MAX_PAGES", "").strip()
    if not value:
        return 1000
    try:
        pages = int(value)
    except ValueError:
        log(f"WARNING: Invalid BITUNIX_HISTORY_MAX_PAGES={value!r}; using 1000.")
        return 1000
    return max(1, pages)


def tax_base_url_from_env() -> str:
    return (
        os.getenv("BITUNIX_TAX_BASE_URL", "").strip()
        or os.getenv("BITUNIX_SPOT_BASE_URL", "").strip()
        or BITUNIX_TAX_BASE_URL
    )


def tax_diagnostics_enabled() -> bool:
    return os.getenv("BITUNIX_TAX_AUTH_DIAGNOSTICS", "").strip().lower() not in ("0", "false", "no", "off")


def tax_data_type_codes_from_env() -> list[str]:
    value = os.getenv("BITUNIX_TAX_DATA_TYPE_CODES", "").strip()
    if not value:
        return list(DEFAULT_TAX_DATA_TYPE_CODES)
    return [code.strip() for code in value.split(",") if code.strip()]


def tax_page_size_from_env() -> int:
    value = os.getenv("BITUNIX_TAX_PAGE_SIZE", "").strip()
    if not value:
        return 1000
    try:
        page_size = int(value)
    except ValueError:
        log(f"WARNING: Invalid BITUNIX_TAX_PAGE_SIZE={value!r}; using 1000.")
        return 1000
    return max(1, min(page_size, 1000))


def iso8601_utc_from_ms(milliseconds: int) -> str:
    return (
        datetime.fromtimestamp(milliseconds / 1000, tz=timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def safe_source_name(value: str) -> str:
    return value or "missing"


def summarize_credential_context(futures_config: BitunixConfig, tax_config: BitunixConfig) -> None:
    log("Bitunix credential context:")
    log(
        f"  futures/account key: {futures_config.masked_api_key} "
        f"source={safe_source_name(futures_config.api_key_source)} "
        f"family={futures_config.credential_family}"
    )
    log(
        f"  spot/tax key: {tax_config.masked_api_key} "
        f"source={safe_source_name(tax_config.api_key_source)} "
        f"family={tax_config.credential_family}"
    )
    log(f"  futures base URL: {futures_config.base_url}")
    log(f"  spot/tax base URL: {tax_config.base_url}")
    if tax_config.api_key == futures_config.api_key:
        log("  spot/tax credential selection: using same API key as futures/account client")
    else:
        log("  spot/tax credential selection: using separate Spot/Tax API key")


def log_probe_response(prefix: str, probe: dict[str, Any]) -> None:
    response = probe.get("response")
    log(f"  {prefix} HTTP status: {probe.get('http_status')}")
    log(f"  {prefix} signing mode: {probe.get('signing_mode', '-')}")
    if not isinstance(response, dict):
        log(f"  {prefix} response type: {type(response).__name__}")
        return

    code = response.get("code", "-")
    msg = response.get("msg", "")
    log(f"  {prefix} Bitunix response: {code} {msg}".strip())
    data = response.get("data")
    if isinstance(data, dict):
        log(f"  {prefix} data keys: " + ", ".join(sorted(data.keys())))
    elif isinstance(data, list):
        log(f"  {prefix} data rows: {len(data)}")


def tax_field(record: dict[str, Any], key: str, default: str = "-") -> str:
    value = record.get(key)
    if value in (None, "", "-"):
        return default
    return str(value)


def tax_category(record: dict[str, Any]) -> str:
    type_id = tax_field(record, "typeId", "").upper()
    label = tax_field(record, "labelEn", "").upper()
    text = f"{type_id} {label}"
    if "PNL" in text:
        return "realized_pnl"
    if "FUNDING" in text:
        return "funding"
    if "WITHDRAW" in text:
        return "withdrawal"
    if "DEPOSIT" in text:
        return "deposit"
    if "TRANSFER" in text or "CONVERT" in text:
        return "transfer"
    if "FEE" in text:
        return "fee"
    if any(token in text for token in ("BONUS", "REWARD", "REBATE", "CASHBACK", "COMMISSION")):
        return "bonus_rebate"
    return "unknown"


def tax_net_amount(record: dict[str, Any]) -> Decimal:
    incoming = decimal_value(record.get("incomingAmount"))
    outgoing = decimal_value(record.get("outgoingAmount"))
    fee = abs(decimal_value(record.get("feeAmount")))
    return incoming - outgoing - fee


def account_activity_amount(value: Any, asset: Any) -> str:
    normalized_asset = str(asset).strip() if asset not in (None, "", "-") else "-"
    return f"{decimal_value(value)} {normalized_asset}"


def tax_record_from_db_row(row: dict[str, Any]) -> dict[str, Any]:
    try:
        raw = json.loads(row["raw_json"])
    except (KeyError, TypeError, json.JSONDecodeError):
        raw = {}

    return {
        **raw,
        "date": row.get("record_date_utc"),
        "typeId": row.get("type_id"),
        "labelEn": row.get("label"),
        "account": row.get("account"),
        "outgoingAsset": row.get("outgoing_asset"),
        "outgoingAmount": row.get("outgoing_amount"),
        "incomingAsset": row.get("incoming_asset"),
        "incomingAmount": row.get("incoming_amount"),
        "feeAsset": row.get("fee_asset"),
        "feeAmount": row.get("fee_amount"),
    }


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


def fetch_all_history_positions(client: BitunixClient, start_time: int | None = None) -> list[dict[str, Any]]:
    limit = history_page_limit_from_env()
    max_pages = history_max_pages_from_env()
    records: list[dict[str, Any]] = []
    seen_page_fingerprints: set[str] = set()

    log("Requesting Bitunix settled history positions for reconciliation...")
    if start_time is None:
        log("History position sync mode: full range")
    else:
        log(f"History position sync mode: incremental from timestamp_ms>{start_time - 1}")
    log(f"History position pagination: limit={limit} max_pages={max_pages}")

    for page_index in range(max_pages):
        skip = page_index * limit
        response = client.get_history_positions(start_time=start_time, limit=limit, skip=skip)
        page_records = extract_records(response)
        fingerprint = json.dumps(page_records, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        if fingerprint in seen_page_fingerprints:
            log("WARNING: History position pagination returned a repeated page; stopping to avoid a loop.")
            break
        seen_page_fingerprints.add(fingerprint)
        records.extend(page_records)
        log(f"History position page {page_index + 1}: returned={len(page_records)} skip={skip}")
        if len(page_records) < limit:
            break
    else:
        log("WARNING: Reached BITUNIX_HISTORY_MAX_PAGES before the API returned a short page.")

    log(f"History position records returned across pages: {len(records)}")
    return records


def sync_settled_position_ledger(client: BitunixClient) -> None:
    full_rebuild = bool_env("BITUNIX_FULL_REBUILD")
    if full_rebuild:
        deleted = clear_settled_position_ledger()
        log(f"Full rebuild requested: deleted {deleted} existing history-position ledger rows.")
        start_time = None
    else:
        newest_ms = newest_settlement_ms()
        start_time = newest_ms + 1 if newest_ms is not None else None
        if newest_ms is not None:
            log(f"Newest stored settlement timestamp_ms: {newest_ms}")

    records = fetch_all_history_positions(client, start_time=start_time)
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
        amount = decimal_value(record["amount"])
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


def summarize_accounting_reports(reference_date: date) -> None:
    log("Accounting engine reports:")
    reports = build_accounting_reports(reference_date)
    for report in reports:
        summarize_accounting_report(report)


def summarize_accounting_report(report: AccountingReport) -> None:
    log(f"  {report.name}:")
    log(f"    Starting balance: {format_money(report.starting_balance)}")
    log(f"    Ending balance: {format_money(report.ending_balance)}")
    log(f"    Realized P&L: {format_money(report.realized_pnl)}")
    log(f"    Fees: {format_money(report.fees)}")
    log(f"    Funding: {format_money(report.funding)}")
    log(f"    Net: {format_money(report.net)}")
    log(f"    Trade Count: {report.trade_count}")
    log(f"    Winning Trades: {report.winning_trades}")
    log(f"    Losing Trades: {report.losing_trades}")
    log(f"    Largest Win: {format_money(report.largest_win)}")
    log(f"    Largest Loss: {format_money(report.largest_loss)}")
    log(f"    Best Symbol: {report.best_symbol} ({format_money(report.best_symbol_net)})")
    log(f"    Worst Symbol: {report.worst_symbol} ({format_money(report.worst_symbol_net)})")
    log(f"    Cumulative realized P&L: {format_money(report.cumulative_realized_pnl)}")
    log(f"    Cumulative fees: {format_money(report.cumulative_fees)}")
    log(f"    Cumulative funding: {format_money(report.cumulative_funding)}")
    log(f"    Cumulative deposits: {format_money(report.cumulative_deposits)}")
    log(f"    Cumulative withdrawals: {format_money(report.cumulative_withdrawals)}")
    log(f"    Cumulative transfers: {format_money(report.cumulative_transfers)}")


def summarize_tax_record_sample(records: list[dict[str, Any]]) -> None:
    if not records:
        log("  sample: no tax filing records returned for this query")
        return

    all_keys = sorted({key for record in records for key in record.keys()})
    log("  available fields: " + ", ".join(all_keys))
    log("  sample records:")
    for index, record in enumerate(records[:10], start=1):
        category = tax_category(record)
        net_amount = tax_net_amount(record)
        incoming = f"{tax_field(record, 'incomingAmount')} {tax_field(record, 'incomingAsset')}"
        outgoing = f"{tax_field(record, 'outgoingAmount')} {tax_field(record, 'outgoingAsset')}"
        fee = f"{tax_field(record, 'feeAmount')} {tax_field(record, 'feeAsset')}"
        pnl = format_money(net_amount) if category == "realized_pnl" else "-"
        funding = format_money(net_amount) if category == "funding" else "-"
        movement = "yes" if category in ("deposit", "withdrawal", "transfer") else "no"
        log(
            f"    {index}. utc={tax_field(record, 'date')} type={tax_field(record, 'typeId')} "
            f"label={tax_field(record, 'labelEn')} account={tax_field(record, 'account')} "
            f"category={category} incoming={incoming} outgoing={outgoing} fee={fee} "
            f"net={format_money(net_amount)} realized_pnl={pnl} funding={funding} "
            f"deposit_withdrawal_transfer={movement}"
        )


def summarize_tax_category_coverage(records: list[dict[str, Any]]) -> dict[str, Decimal]:
    category_totals: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
    categories_present: set[str] = set()
    type_labels: set[str] = set()
    fee_records = 0

    for record in records:
        category = tax_category(record)
        categories_present.add(category)
        type_labels.add(f"{tax_field(record, 'typeId')} / {tax_field(record, 'labelEn')}")
        category_totals[category] += tax_net_amount(record)
        if decimal_value(record.get("feeAmount")) != 0:
            fee_records += 1

    log("  detected type labels:")
    if not type_labels:
        log("    none")
    for label in sorted(type_labels):
        log(f"    {label}")

    expected_categories = (
        ("realized P&L", "realized_pnl"),
        ("trading fee type labels", "fee"),
        ("funding", "funding"),
        ("deposits", "deposit"),
        ("withdrawals", "withdrawal"),
        ("transfers", "transfer"),
        ("account adjustments", "unknown"),
        ("bonuses/rebates", "bonus_rebate"),
    )
    log("  category coverage:")
    for label, category in expected_categories:
        present = "yes" if category in categories_present else "no"
        log(f"    {label}: {present}")
    log(f"    fee amount fields present: {'yes' if fee_records else 'no'}")

    log("  inferred tax totals by category:")
    if not category_totals:
        log("    none")
    for category in sorted(category_totals):
        log(f"    {category}: {format_money(category_totals[category])}")
    return category_totals


def summarize_tax_vs_existing_diagnostics(report_date: date, tax_records: list[dict[str, Any]]) -> None:
    ledger_records = ledger_records_for_day(report_date)
    trade_fills = recent_trade_fills_for_day(report_date)
    tax_totals: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
    ledger_totals: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
    tax_fee_amount_total = Decimal("0")
    trade_fee_total = Decimal("0")
    trade_pnl_total = Decimal("0")

    for record in tax_records:
        tax_totals[tax_category(record)] += tax_net_amount(record)
        tax_fee_amount_total += abs(decimal_value(record.get("feeAmount")))

    for record in ledger_records:
        ledger_totals[record["category"]] += decimal_value(record["amount"])

    for fill in trade_fills:
        trade_fee_total += abs(decimal_value(fill["fee"]))
        trade_pnl_total += decimal_value(fill["pnl"])

    ledger_fee_total = abs(ledger_totals["trading_fee"])
    log("  comparison against existing diagnostics for selected Central day:")
    log(f"    tax records: {len(tax_records)}")
    log(f"    history-position ledger records: {len(ledger_records)}")
    log(f"    recent trade fills stored: {len(trade_fills)}")
    log(f"    tax realized P&L: {format_money(tax_totals['realized_pnl'])}")
    log(f"    history-position realized P&L: {format_money(ledger_totals['realized_closed_position_pnl'])}")
    log(f"    recent fill realized P&L: {format_money(trade_pnl_total)}")
    log(f"    tax fee category net: {format_money(tax_totals['fee'])}")
    log(f"    tax feeAmount fields total: {format_money(tax_fee_amount_total)}")
    log(f"    history-position fees: {format_money(ledger_fee_total)}")
    log(f"    recent fill fees: {format_money(trade_fee_total)}")
    log(f"    tax funding: {format_money(tax_totals['funding'])}")
    log(f"    history-position funding: {format_money(ledger_totals['funding'])}")
    log(f"    tax deposits: {format_money(tax_totals['deposit'])}")
    log(f"    tax withdrawals: {format_money(abs(tax_totals['withdrawal']))}")
    log(f"    tax transfers: {format_money(tax_totals['transfer'])}")


def summarize_account_activity_diagnostic_import(
    report_date: date,
    storage_summary: dict[str, int],
) -> None:
    activity_records = account_activity_records_for_day(report_date)
    category_totals: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
    category_counts: dict[str, int] = defaultdict(int)
    type_labels: set[str] = set()

    for record in activity_records:
        category = record["activity_category"]
        category_counts[category] += 1
        category_totals[category] += decimal_value(record["net_amount"])
        type_labels.add(f"{record['type_id'] or '-'} / {record['label'] or '-'}")

    log("  account activity diagnostic import:")
    log("    source: Tax Filing records only; not promoted into the authoritative History Positions ledger")
    log(f"    records returned by Tax API: {storage_summary['api_returned']}")
    log(f"    account activity records identified: {storage_summary['derived_records']}")
    log(f"    new activity records inserted: {storage_summary['inserted']}")
    log(f"    existing activity records updated: {storage_summary['updated']}")
    log(f"    activity duplicates skipped: {storage_summary['duplicates']}")
    log(f"    total account activity records in database: {storage_summary['total']}")
    log("    activity type labels for selected Central day:")
    if not type_labels:
        log("      none")
    for label in sorted(type_labels):
        log(f"      {label}")

    log("    activity totals by category for selected Central day:")
    if not category_counts:
        log("      none")
    for category in sorted(category_counts):
        log(f"      {category}: count={category_counts[category]} net={category_totals[category]}")

    log("    sample account activity records:")
    if not activity_records:
        log("      none")
    for index, record in enumerate(activity_records[:10], start=1):
        log(
            f"      {index}. local={record['local_time']} utc={record['utc_time']} "
            f"category={record['activity_category']} direction={record['direction']} "
            f"type={record['type_id'] or '-'} label={record['label'] or '-'} "
            f"account={record['account'] or '-'} amount={account_activity_amount(record['amount'], record['asset'])} "
            f"fee={account_activity_amount(record['fee_amount'], record['fee_asset'])} "
            f"net={record['net_amount']} tax_record_id={record['tax_record_id']}"
        )


def extract_tax_records(response: dict[str, Any]) -> list[dict[str, Any]]:
    data = response.get("data")
    if not isinstance(data, dict):
        return []
    records = data.get("records")
    if not isinstance(records, list):
        return []
    return [record for record in records if isinstance(record, dict)]


def summarize_spot_account_authority_probe(client: BitunixClient, base_url: str) -> None:
    log("Spot private account authority probe (diagnostic only):")
    log(f"  endpoint: GET {base_url}{BITUNIX_SPOT_ACCOUNT_PATH}")
    log("  docs: official Bitunix Spot User Interface")
    log("  request params excluding secrets: {}")

    try:
        probe = client.probe_private_get(BITUNIX_SPOT_ACCOUNT_PATH, base_url=base_url)
    except Exception as exc:
        log(f"  probe failed before response: {exc}")
        return

    log_probe_response("spot account", probe)


def summarize_tax_filing_endpoint_probe(client: BitunixClient, report_date: date) -> None:
    start_ms, end_ms = local_day_bounds_ms(report_date)
    data_type_codes = tax_data_type_codes_from_env()
    body = {
        "startTime": iso8601_utc_from_ms(start_ms),
        "endTime": iso8601_utc_from_ms(end_ms),
        "dataTypeCodes": data_type_codes,
        "page": 1,
        "pageSize": tax_page_size_from_env(),
    }
    base_url = client.config.base_url or tax_base_url_from_env()

    log("Tax/account activity endpoint probe (diagnostic only):")
    log(f"  endpoint: POST {base_url}{BITUNIX_TAX_FILING_PATH}")
    log("  docs: official Bitunix Spot Tax Filing Interface")
    log("  account context: Tax docs say records are for the main account and subaccounts associated with the current API key")
    log("  request body excluding secrets: " + json.dumps(body, sort_keys=True, separators=(",", ":")))

    try:
        probe = client.probe_private_post(BITUNIX_TAX_FILING_PATH, body, base_url=base_url)
    except Exception as exc:
        log(f"  probe failed before response: {exc}")
        return

    response = probe.get("response")
    log(f"  HTTP status: {probe.get('http_status')}")
    log(f"  signing mode: {probe.get('signing_mode', '-')}")
    log(f"  body serialization: {probe.get('body_serialization', '-')}")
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
        records = extract_tax_records(response)
        log(f"  pagination: page={current} size={size} pages={pages} total={total}")
        log(f"  records returned on probe page: {len(records)}")
        storage_summary = insert_tax_records(records, body["startTime"], body["endTime"])
        log("  raw tax record audit storage:")
        log(f"    records returned by API: {storage_summary['api_returned']}")
        log(f"    new records inserted: {storage_summary['inserted']}")
        log(f"    existing records updated: {storage_summary['updated']}")
        log(f"    duplicates skipped: {storage_summary['duplicates']}")
        log(f"    total tax records in database: {storage_summary['total']}")
        activity_summary = insert_account_activity_records(records, body["startTime"], body["endTime"])
        summarize_account_activity_diagnostic_import(report_date, activity_summary)
        summarize_tax_record_sample(records)
        summarize_tax_category_coverage(records)
        persisted_day_records = [tax_record_from_db_row(row) for row in tax_records_for_day(report_date)]
        summarize_tax_vs_existing_diagnostics(report_date, persisted_day_records)
        return

    log("  response data did not include a paginated tax filing object")
    log("  response keys: " + ", ".join(sorted(response.keys())))


def main() -> None:
    log("BruceOS - Bitunix Agent starting")

    config = load_config()
    tax_config = load_tax_config(config)
    log(f"API key: {config.masked_api_key}")
    log(f"Base URL: {config.base_url}")
    log(f"Margin coin: {config.margin_coin}")
    summarize_credential_context(config, tax_config)

    if not config.is_configured:
        log("ERROR: Bitunix API credentials are missing from agents/bitunix/.env")
        log("Expected BITUNIX_API_KEY and BITUNIX_SECRET_KEY")
        return

    client = BitunixClient(config)
    tax_client = BitunixClient(tax_config)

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
        sync_settled_position_ledger(client)
        summary = daily_summary(report_date)
        summarize_today(summary)
        summarize_reconciliation_diagnostics(summary)
        summarize_accounting_reports(report_date)
        if tax_diagnostics_enabled():
            summarize_spot_account_authority_probe(tax_client, tax_config.base_url)
        summarize_tax_filing_endpoint_probe(tax_client, report_date)
    except Exception as exc:
        log(f"WARNING: Bitunix settled position reconciliation failed: {exc}")

    log("Status: ready")


if __name__ == "__main__":
    main()
