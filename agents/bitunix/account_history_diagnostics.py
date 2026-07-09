import json
import os
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

BRUCEOS_ROOT = Path(__file__).resolve().parents[2]
if str(BRUCEOS_ROOT) not in sys.path:
    sys.path.insert(0, str(BRUCEOS_ROOT))

from account_history_normalizer import normalize_account_history_records
from bitunix_client import SIGNING_MODE, BitunixClient
from config import BitunixConfig, load_config, load_tax_config
from core.logging import log
from core.time_utils import DEFAULT_LOCAL_TIMEZONE, local_day_bounds_ms, milliseconds_to_local, today_local
from database import insert_normalized_account_history_records


SPOT_ACCOUNT_PATH = "/api/spot/v1/user/account"
SPOT_USER_INFO_PATH = "/api/spot/v1/user/info"
SPOT_WITHDRAW_TRANSFER_PAGE_PATH = "/api/spot/v1/withdraw_transfer/page"
SPOT_DEPOSIT_PAGE_PATH = "/api/spot/v1/deposit/page"
SPOT_TAX_FILING_PAGE_PATH = "/api/spot/v1/tax/filing/page"

READONLY_DOCS = {
    "openapi_root": "https://www.bitunix.com/api-docs/",
    "spot_docs": "https://www.bitunix.com/api-docs/spots/en_us/",
    "spot_user_docs": "https://www.bitunix.com/api-docs/spots/en_us/user/",
    "tax_filing_docs": "https://www.bitunix.com/api-docs/spots/en_us/tax-filing/",
    "github_demo": "https://github.com/BitunixOfficial/open-api/tree/main/Demo/Python",
}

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
    "CARD_TRANSFER_IN",
    "CARD_TRANSFER_OUT",
    "CONVERT",
    "CONVERT_EXCHANGE",
    "REFERRAL_COMMISSION",
    "REFERRAL_CASHBACK",
    "GIFTS_REWARDS",
    "OTHER_REWARDS",
    "TRADING_BONUS",
    "REWARD_TOKENS",
    "BONUS_REDEMPTION",
    "CARD_PAYMENT",
    "CARD_REFUND",
    "CARD_CASHBACK",
    "CARD_FX_FEE",
    "CARD_MANUAL_ADJUSTMENT_IN",
    "CARD_MANUAL_ADJUSTMENT_OUT",
)

RECORD_LIST_KEYS = (
    "records",
    "items",
    "list",
    "rows",
    "result",
    "data",
    "depositList",
    "withdrawList",
    "withdrawTransferList",
)
COUNT_FIELD_NAMES = (
    "type",
    "status",
    "state",
    "coin",
    "account",
    "labelEn",
    "typeId",
    "bizType",
)


@dataclass(frozen=True)
class QueryWindow:
    report_date: date
    start_ms: int
    end_ms: int
    start_iso_utc: str
    end_iso_utc: str


@dataclass(frozen=True)
class DiagnosticEndpoint:
    name: str
    method: str
    path: str
    docs: str
    request_factory: Callable[[QueryWindow], dict[str, Any]]


def report_date_from_env() -> date:
    value = (
        os.getenv("BITUNIX_ACCOUNT_HISTORY_DATE", "").strip()
        or os.getenv("BITUNIX_REPORT_DATE", "").strip()
    )
    if not value:
        return today_local()
    try:
        return date.fromisoformat(value)
    except ValueError:
        log(f"WARNING: Invalid account history date {value!r}; using today's Central date.")
        return today_local()


def date_from_env(name: str) -> date | None:
    value = os.getenv(name, "").strip()
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        log(f"WARNING: Invalid {name}={value!r}; ignoring this date.")
        return None


def lookback_days_from_env() -> int:
    value = os.getenv("BITUNIX_ACCOUNT_HISTORY_LOOKBACK_DAYS", "").strip()
    if not value:
        return 1
    try:
        days = int(value)
    except ValueError:
        log(f"WARNING: Invalid BITUNIX_ACCOUNT_HISTORY_LOOKBACK_DAYS={value!r}; using 1.")
        return 1
    return max(1, min(days, 31))


def iso8601_utc_from_ms(milliseconds: int) -> str:
    return (
        datetime.fromtimestamp(milliseconds / 1000, tz=timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def build_query_window(report_date: date) -> QueryWindow:
    start_ms, end_ms = local_day_bounds_ms(report_date)
    return QueryWindow(
        report_date=report_date,
        start_ms=start_ms,
        end_ms=end_ms,
        start_iso_utc=iso8601_utc_from_ms(start_ms),
        end_iso_utc=iso8601_utc_from_ms(end_ms),
    )


def build_query_windows(start_date: date, end_date: date) -> list[QueryWindow]:
    if start_date > end_date:
        start_date, end_date = end_date, start_date

    days = (end_date - start_date).days + 1
    if days > 31:
        start_date = end_date - timedelta(days=30)
        days = 31
        log("WARNING: Account history diagnostic range capped at 31 Central days.")

    return [build_query_window(start_date + timedelta(days=offset)) for offset in range(days)]


def query_windows_from_env() -> list[QueryWindow]:
    explicit_start = date_from_env("BITUNIX_ACCOUNT_HISTORY_START_DATE")
    explicit_end = date_from_env("BITUNIX_ACCOUNT_HISTORY_END_DATE")

    if explicit_start or explicit_end:
        end_date = explicit_end or explicit_start or report_date_from_env()
        start_date = explicit_start or end_date
        return build_query_windows(start_date, end_date)

    end_date = report_date_from_env()
    start_date = end_date - timedelta(days=lookback_days_from_env() - 1)
    return build_query_windows(start_date, end_date)


def page_limit_from_env() -> int:
    value = os.getenv("BITUNIX_ACCOUNT_HISTORY_LIMIT", "").strip()
    if not value:
        return 100
    try:
        return max(1, min(int(value), 100))
    except ValueError:
        log(f"WARNING: Invalid BITUNIX_ACCOUNT_HISTORY_LIMIT={value!r}; using 100.")
        return 100


def tax_page_size_from_env() -> int:
    value = os.getenv("BITUNIX_ACCOUNT_HISTORY_TAX_PAGE_SIZE", "").strip()
    if not value:
        return 1000
    try:
        return max(1, min(int(value), 1000))
    except ValueError:
        log(f"WARNING: Invalid BITUNIX_ACCOUNT_HISTORY_TAX_PAGE_SIZE={value!r}; using 1000.")
        return 1000


def tax_data_type_codes_from_env() -> list[str]:
    value = os.getenv("BITUNIX_TAX_DATA_TYPE_CODES", "").strip()
    if not value:
        return list(DEFAULT_TAX_DATA_TYPE_CODES)
    return [code.strip() for code in value.split(",") if code.strip()]


def normalized_counts_enabled() -> bool:
    return os.getenv("BITUNIX_ACCOUNT_HISTORY_NORMALIZED_COUNTS", "").strip().lower() in (
        "1",
        "true",
        "yes",
        "y",
        "on",
    )


def empty_request(_window: QueryWindow) -> dict[str, Any]:
    return {}


def transfer_history_request(window: QueryWindow) -> dict[str, Any]:
    return {
        "startTime": window.start_ms,
        "endTime": window.end_ms,
        "limit": page_limit_from_env(),
    }


def tax_filing_request(window: QueryWindow) -> dict[str, Any]:
    return {
        "startTime": window.start_iso_utc,
        "endTime": window.end_iso_utc,
        "dataTypeCodes": tax_data_type_codes_from_env(),
        "page": 1,
        "pageSize": tax_page_size_from_env(),
    }


def diagnostic_endpoints() -> tuple[DiagnosticEndpoint, ...]:
    return (
        DiagnosticEndpoint(
            name="Spot account balance",
            method="GET",
            path=SPOT_ACCOUNT_PATH,
            docs=READONLY_DOCS["spot_user_docs"],
            request_factory=empty_request,
        ),
        DiagnosticEndpoint(
            name="Spot user info",
            method="GET",
            path=SPOT_USER_INFO_PATH,
            docs=READONLY_DOCS["spot_user_docs"],
            request_factory=empty_request,
        ),
        DiagnosticEndpoint(
            name="Spot withdrawal/internal-transfer history",
            method="POST",
            path=SPOT_WITHDRAW_TRANSFER_PAGE_PATH,
            docs=READONLY_DOCS["spot_user_docs"],
            request_factory=transfer_history_request,
        ),
        DiagnosticEndpoint(
            name="Spot deposit/internal-transfer history",
            method="POST",
            path=SPOT_DEPOSIT_PAGE_PATH,
            docs=READONLY_DOCS["spot_user_docs"],
            request_factory=transfer_history_request,
        ),
        DiagnosticEndpoint(
            name="Spot Tax Filing export",
            method="POST",
            path=SPOT_TAX_FILING_PAGE_PATH,
            docs=READONLY_DOCS["tax_filing_docs"],
            request_factory=tax_filing_request,
        ),
    )


def response_code_and_message(response: Any) -> tuple[Any, Any]:
    if not isinstance(response, dict):
        return "-", "-"
    return response.get("code", "-"), response.get("msg", response.get("message", ""))


def response_data_keys(response: Any) -> list[str]:
    if not isinstance(response, dict):
        return []
    data = response.get("data")
    if isinstance(data, dict):
        return sorted(str(key) for key in data.keys())
    if isinstance(data, list):
        return ["<list>"]
    if data is None:
        return []
    return [f"<{type(data).__name__}>"]


def extract_diagnostic_records(response: Any) -> list[dict[str, Any]]:
    if not isinstance(response, dict):
        return []

    data = response.get("data")
    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]
    if not isinstance(data, dict):
        return []

    for key in RECORD_LIST_KEYS:
        value = data.get(key)
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]

    pagination_keys = {"current", "page", "pages", "size", "total"}
    if pagination_keys.intersection(data.keys()):
        return []

    return [data] if data else []


def returned_field_names(records: list[dict[str, Any]]) -> list[str]:
    return sorted({str(key) for record in records for key in record.keys()})


def simple_value_counts(records: list[dict[str, Any]]) -> dict[str, Counter[str]]:
    counts: dict[str, Counter[str]] = {}
    for field in COUNT_FIELD_NAMES:
        counter: Counter[str] = Counter()
        for record in records:
            value = record.get(field)
            if value not in (None, ""):
                counter[str(value)] += 1
        if counter:
            counts[field] = counter
    return counts


def compact_json(value: dict[str, Any]) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def safe_source_name(value: str) -> str:
    return value or "missing"


def summarize_credential_context(futures_config: BitunixConfig, account_history_config: BitunixConfig) -> None:
    log("Bitunix account-history credential context:")
    log(
        f"  futures key: {futures_config.masked_api_key} "
        f"source={safe_source_name(futures_config.api_key_source)} "
        f"family={futures_config.credential_family}"
    )
    log(
        f"  spot/tax key: {account_history_config.masked_api_key} "
        f"source={safe_source_name(account_history_config.api_key_source)} "
        f"family={account_history_config.credential_family}"
    )
    log(f"  futures base URL: {futures_config.base_url}")
    log(f"  account-history base URL: {account_history_config.base_url}")
    if account_history_config.api_key == futures_config.api_key:
        log("  account-history credential selection: using same API key as futures client")
    else:
        log("  account-history credential selection: using separate Spot/Tax API key")


def log_official_sources_reviewed() -> None:
    log("Official sources reviewed for this diagnostic:")
    for label, url in READONLY_DOCS.items():
        log(f"  {label}: {url}")
    log(f"  signing mode reused: {SIGNING_MODE}")
    log("  official Demo/Python signing model: sorted query params plus exact compact JSON body")


def log_query_window(window: QueryWindow, index: int | None = None, total: int | None = None) -> None:
    log("Bounded account-history query window:")
    if index is not None and total is not None:
        log(f"  window: {index} of {total}")
    log(f"  Central date: {window.report_date.isoformat()} {DEFAULT_LOCAL_TIMEZONE}")
    log(f"  start_ms: {window.start_ms} local={milliseconds_to_local(window.start_ms)} utc={window.start_iso_utc}")
    log(f"  end_ms: {window.end_ms} local={milliseconds_to_local(window.end_ms)} utc={window.end_iso_utc}")


def run_endpoint(client: BitunixClient, endpoint: DiagnosticEndpoint, window: QueryWindow) -> None:
    request = endpoint.request_factory(window)
    log(f"{endpoint.name}:")
    log(f"  endpoint: {endpoint.method} {client.config.base_url}{endpoint.path}")
    log(f"  docs: {endpoint.docs}")
    log(f"  request excluding secrets: {compact_json(request)}")

    try:
        if endpoint.method == "GET":
            probe = client.probe_private_get(endpoint.path, params=request, base_url=client.config.base_url)
        else:
            probe = client.probe_private_post(endpoint.path, request, base_url=client.config.base_url)
    except Exception as exc:
        log(f"  diagnostic result: request failed before response: {exc}")
        return

    response = probe.get("response")
    code, message = response_code_and_message(response)
    records = extract_diagnostic_records(response)
    data_keys = response_data_keys(response)
    fields = returned_field_names(records)
    counts = simple_value_counts(records)

    log(f"  HTTP status: {probe.get('http_status')}")
    log(f"  transport ok: {probe.get('ok')}")
    log(f"  signing mode: {probe.get('signing_mode', '-')}")
    if endpoint.method == "POST":
        log(f"  body serialization: {probe.get('body_serialization', '-')}")
    log(f"  Bitunix response: {code} {message}".strip())
    log("  data keys: " + (", ".join(data_keys) if data_keys else "none"))
    log(f"  records returned: {len(records)}")
    if not records:
        log("  diagnostic note: empty response is useful evidence")
    log("  returned field names: " + (", ".join(fields) if fields else "none"))
    if counts:
        log("  simple type/status counts:")
        for field in sorted(counts):
            rendered = ", ".join(f"{key}={value}" for key, value in counts[field].most_common(12))
            log(f"    {field}: {rendered}")
    else:
        log("  simple type/status counts: none")

    normalized_records = normalize_account_history_records(endpoint.name, records)
    storage_summary = insert_normalized_account_history_records(
        normalized_records,
        window.start_iso_utc,
        window.end_iso_utc,
    )
    log("  normalized diagnostic storage:")
    log(f"    records normalized: {storage_summary['api_returned']}")
    log(f"    new records inserted: {storage_summary['inserted']}")
    log(f"    existing records updated: {storage_summary['updated']}")
    log(f"    duplicates skipped: {storage_summary['duplicates']}")
    log(f"    total normalized records in database: {storage_summary['total']}")

    if normalized_counts_enabled():
        category_counts = Counter(record.category for record in normalized_records)
        asset_counts = Counter(str(record.asset) for record in normalized_records if record.asset not in (None, "", "-"))
        log("  normalized diagnostic category counts:")
        if category_counts:
            for category in sorted(category_counts):
                log(f"    {category}: {category_counts[category]}")
        else:
            log("    none")
        log("  normalized diagnostic asset counts:")
        if asset_counts:
            for asset in sorted(asset_counts):
                log(f"    {asset}: {asset_counts[asset]}")
        else:
            log("    none")


def log_skipped_action_endpoints() -> None:
    log("Skipped action endpoints by design:")
    log("  POST /api/spot/v1/funds_transfer")
    log("  POST /api/spot/v1/withdraw")
    log("  POST /api/spot/v1/inside_transfer")
    log("  deposit address creation endpoints")


def main() -> None:
    log("BruceOS - Bitunix read-only account history diagnostics starting")
    futures_config = load_config()
    account_history_config = load_tax_config(futures_config)

    summarize_credential_context(futures_config, account_history_config)
    log_official_sources_reviewed()
    log_skipped_action_endpoints()

    if not account_history_config.is_configured:
        log("ERROR: Bitunix API credentials are missing from agents/bitunix/.env")
        log("Expected BITUNIX_API_KEY/BITUNIX_SECRET_KEY or Spot/Tax-specific equivalents.")
        return

    windows = query_windows_from_env()
    log(f"Account-history diagnostic windows to probe: {len(windows)}")
    log("Raw record dumps are disabled by default; this command logs metadata and counts only.")
    log(
        "Normalized diagnostic category counts: "
        + ("enabled" if normalized_counts_enabled() else "disabled; set BITUNIX_ACCOUNT_HISTORY_NORMALIZED_COUNTS=1 to enable")
    )

    client = BitunixClient(account_history_config)
    for index, window in enumerate(windows, start=1):
        log_query_window(window, index=index, total=len(windows))
        for endpoint in diagnostic_endpoints():
            run_endpoint(client, endpoint, window)

    log("Diagnostic status: complete")
    log("Accounting behavior changed: no")


if __name__ == "__main__":
    main()
