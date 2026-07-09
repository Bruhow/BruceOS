import os
import sys
import types
from datetime import date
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
    build_query_windows,
    extract_diagnostic_records,
    normalized_counts_enabled,
    query_windows_from_env,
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


def test_build_query_windows_is_inclusive_and_ordered() -> None:
    windows = build_query_windows(date(2026, 7, 6), date(2026, 7, 8))

    assert [window.report_date for window in windows] == [
        date(2026, 7, 6),
        date(2026, 7, 7),
        date(2026, 7, 8),
    ]


def test_query_windows_from_lookback_env() -> None:
    previous_date = os.environ.get("BITUNIX_ACCOUNT_HISTORY_DATE")
    previous_report_date = os.environ.get("BITUNIX_REPORT_DATE")
    previous_lookback = os.environ.get("BITUNIX_ACCOUNT_HISTORY_LOOKBACK_DAYS")
    previous_start = os.environ.get("BITUNIX_ACCOUNT_HISTORY_START_DATE")
    previous_end = os.environ.get("BITUNIX_ACCOUNT_HISTORY_END_DATE")
    try:
        os.environ["BITUNIX_ACCOUNT_HISTORY_DATE"] = "2026-07-08"
        os.environ["BITUNIX_ACCOUNT_HISTORY_LOOKBACK_DAYS"] = "3"
        os.environ.pop("BITUNIX_REPORT_DATE", None)
        os.environ.pop("BITUNIX_ACCOUNT_HISTORY_START_DATE", None)
        os.environ.pop("BITUNIX_ACCOUNT_HISTORY_END_DATE", None)

        windows = query_windows_from_env()
    finally:
        restore_env("BITUNIX_ACCOUNT_HISTORY_DATE", previous_date)
        restore_env("BITUNIX_REPORT_DATE", previous_report_date)
        restore_env("BITUNIX_ACCOUNT_HISTORY_LOOKBACK_DAYS", previous_lookback)
        restore_env("BITUNIX_ACCOUNT_HISTORY_START_DATE", previous_start)
        restore_env("BITUNIX_ACCOUNT_HISTORY_END_DATE", previous_end)

    assert [window.report_date for window in windows] == [
        date(2026, 7, 6),
        date(2026, 7, 7),
        date(2026, 7, 8),
    ]


def test_query_windows_explicit_start_end_override_lookback() -> None:
    previous_date = os.environ.get("BITUNIX_ACCOUNT_HISTORY_DATE")
    previous_lookback = os.environ.get("BITUNIX_ACCOUNT_HISTORY_LOOKBACK_DAYS")
    previous_start = os.environ.get("BITUNIX_ACCOUNT_HISTORY_START_DATE")
    previous_end = os.environ.get("BITUNIX_ACCOUNT_HISTORY_END_DATE")
    try:
        os.environ["BITUNIX_ACCOUNT_HISTORY_DATE"] = "2026-07-08"
        os.environ["BITUNIX_ACCOUNT_HISTORY_LOOKBACK_DAYS"] = "10"
        os.environ["BITUNIX_ACCOUNT_HISTORY_START_DATE"] = "2026-07-03"
        os.environ["BITUNIX_ACCOUNT_HISTORY_END_DATE"] = "2026-07-04"

        windows = query_windows_from_env()
    finally:
        restore_env("BITUNIX_ACCOUNT_HISTORY_DATE", previous_date)
        restore_env("BITUNIX_ACCOUNT_HISTORY_LOOKBACK_DAYS", previous_lookback)
        restore_env("BITUNIX_ACCOUNT_HISTORY_START_DATE", previous_start)
        restore_env("BITUNIX_ACCOUNT_HISTORY_END_DATE", previous_end)

    assert [window.report_date for window in windows] == [date(2026, 7, 3), date(2026, 7, 4)]


def test_normalized_counts_env_flag() -> None:
    previous = os.environ.get("BITUNIX_ACCOUNT_HISTORY_NORMALIZED_COUNTS")
    try:
        os.environ.pop("BITUNIX_ACCOUNT_HISTORY_NORMALIZED_COUNTS", None)
        assert normalized_counts_enabled() is False
        os.environ["BITUNIX_ACCOUNT_HISTORY_NORMALIZED_COUNTS"] = "1"
        assert normalized_counts_enabled() is True
    finally:
        restore_env("BITUNIX_ACCOUNT_HISTORY_NORMALIZED_COUNTS", previous)


def restore_env(name: str, value: str | None) -> None:
    if value is None:
        os.environ.pop(name, None)
    else:
        os.environ[name] = value


if __name__ == "__main__":
    test_extracts_tax_filing_records()
    test_extracts_spot_account_list_records()
    test_empty_paginated_response_is_not_treated_as_record()
    test_build_query_windows_is_inclusive_and_ordered()
    test_query_windows_from_lookback_env()
    test_query_windows_explicit_start_end_override_lookback()
    test_normalized_counts_env_flag()
    print("account history diagnostics tests passed")
