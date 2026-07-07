import sys
import types
from pathlib import Path

BITUNIX_DIR = Path(__file__).resolve().parent
BRUCEOS_ROOT = Path(__file__).resolve().parents[2]
for path in (BRUCEOS_ROOT, BITUNIX_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

sys.modules.setdefault(
    "requests",
    types.SimpleNamespace(
        Session=lambda: types.SimpleNamespace(get=lambda *args, **kwargs: None, post=lambda *args, **kwargs: None)
    ),
)

from account_history_diagnostics import (
    extract_diagnostic_records,
    response_data_keys,
    returned_field_names,
    simple_value_counts,
)


def test_extracts_tax_filing_records() -> None:
    response = {
        "code": 0,
        "data": {
            "current": 1,
            "pages": 1,
            "total": 2,
            "records": [
                {"typeId": "DEPOSIT", "labelEn": "Deposit", "incomingAmount": "100"},
                {"typeId": "WITHDRAWAL", "labelEn": "Withdrawal", "outgoingAmount": "25"},
            ],
        },
    }

    records = extract_diagnostic_records(response)

    assert len(records) == 2
    assert returned_field_names(records) == ["incomingAmount", "labelEn", "outgoingAmount", "typeId"]
    assert simple_value_counts(records)["typeId"]["DEPOSIT"] == 1
    assert simple_value_counts(records)["typeId"]["WITHDRAWAL"] == 1


def test_extracts_spot_account_list_records() -> None:
    response = {
        "code": 0,
        "data": [
            {"coin": "USDT", "balance": "12.34", "balanceLocked": "0"},
            {"coin": "BTC", "balance": "0.01", "balanceLocked": "0"},
        ],
    }

    records = extract_diagnostic_records(response)

    assert len(records) == 2
    assert response_data_keys(response) == ["<list>"]
    assert simple_value_counts(records)["coin"]["USDT"] == 1


def test_empty_paginated_response_is_not_treated_as_record() -> None:
    response = {"code": 0, "data": {"current": 1, "pages": 0, "total": 0, "records": []}}

    assert extract_diagnostic_records(response) == []
    assert response_data_keys(response) == ["current", "pages", "records", "total"]
    assert returned_field_names([]) == []


if __name__ == "__main__":
    test_extracts_tax_filing_records()
    test_extracts_spot_account_list_records()
    test_empty_paginated_response_is_not_treated_as_record()
    print("account history diagnostics tests passed")
