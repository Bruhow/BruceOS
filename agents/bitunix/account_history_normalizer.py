import hashlib
import json
from dataclasses import dataclass
from typing import Any


CATEGORIES = (
    "inbound",
    "outbound",
    "internal_movement",
    "fee",
    "bonus",
    "rebate",
    "adjustment",
    "unknown",
)


@dataclass(frozen=True)
class NormalizedAccountHistoryRecord:
    source: str
    source_record_id: str
    category: str
    asset: str
    amount: str
    timestamp: Any
    status: str
    reference: str
    raw_record: dict[str, Any]


def normalize_account_history_record(source: str, record: dict[str, Any]) -> NormalizedAccountHistoryRecord:
    return NormalizedAccountHistoryRecord(
        source=source,
        source_record_id=source_record_id(source, record),
        category=classify_category(source, record),
        asset=first_present(record, ("coin", "asset", "incomingAsset", "outgoingAsset", "feeAsset")),
        amount=first_present(record, ("amount", "incomingAmount", "outgoingAmount", "feeAmount", "balance")),
        timestamp=first_present(record, ("ctime", "time", "timestamp", "createTime", "date"), default=""),
        status=first_present(record, ("status", "state"), default=""),
        reference=first_present(
            record,
            ("transactionHash", "txId", "txid", "outBizId", "id", "orderId", "typeId", "labelEn"),
            default="",
        ),
        raw_record=dict(record),
    )


def normalize_account_history_records(
    source: str,
    records: list[dict[str, Any]],
) -> list[NormalizedAccountHistoryRecord]:
    return [normalize_account_history_record(source, record) for record in records]


def classify_category(source: str, record: dict[str, Any]) -> str:
    record_text = " ".join(
        str(value).lower()
        for value in (
            record.get("type"),
            record.get("typeId"),
            record.get("labelEn"),
            record.get("bizType"),
            record.get("remark"),
        )
        if value not in (None, "")
    )
    source_text = source.lower()
    text = f"{record_text} {source_text}".strip()

    if any(token in record_text for token in ("deposit", "inbound", "incoming")):
        return "inbound"
    if any(token in record_text for token in ("withdraw", "outbound", "outgoing")):
        return "outbound"
    if any(token in record_text for token in ("inside_transfer", "internal_transfer", "transfer", "convert")):
        return "internal_movement"
    if any(token in record_text for token in ("fee", "funding_cost", "card_fx_fee")):
        return "fee"
    if any(token in record_text for token in ("rebate", "cashback", "commission")):
        return "rebate"
    if any(token in record_text for token in ("bonus", "reward", "gift")):
        return "bonus"
    if any(token in record_text for token in ("adjustment", "compensation", "settlement_advance", "repayment")):
        return "adjustment"

    if any(token in text for token in ("fee", "funding_cost", "card_fx_fee")):
        return "fee"
    if any(token in text for token in ("rebate", "cashback", "commission")):
        return "rebate"
    if any(token in text for token in ("bonus", "reward", "gift")):
        return "bonus"
    if any(token in text for token in ("adjustment", "compensation", "settlement_advance", "repayment")):
        return "adjustment"
    if any(token in text for token in ("inside_transfer", "internal_transfer", "transfer", "convert")):
        return "internal_movement"
    if any(token in text for token in ("withdraw", "outbound", "outgoing")):
        return "outbound"
    if any(token in text for token in ("deposit", "inbound", "incoming")):
        return "inbound"
    return "unknown"


def source_record_id(source: str, record: dict[str, Any]) -> str:
    identifier = first_present(
        record,
        ("id", "orderId", "transactionHash", "txId", "txid", "outBizId", "typeId"),
        default="",
    )
    if identifier:
        return str(identifier)

    digest_input = json.dumps(
        {"source": source, "record": record},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(digest_input.encode("utf-8")).hexdigest()


def first_present(record: dict[str, Any], keys: tuple[str, ...], default: Any = "-") -> Any:
    for key in keys:
        value = record.get(key)
        if value not in (None, ""):
            return value
    return default
