import sys
from pathlib import Path

BITUNIX_DIR = Path(__file__).resolve().parent
if str(BITUNIX_DIR) not in sys.path:
    sys.path.insert(0, str(BITUNIX_DIR))

from account_history_normalizer import (
    classify_category,
    normalize_account_history_record,
    source_record_id,
)


def test_normalizes_successful_usdt_deposit_sample() -> None:
    record = {
        "amount": "250.00",
        "coin": "USDT",
        "ctime": 1720483200000,
        "id": "deposit-123",
        "network": "TRC20",
        "status": "SUCCESS",
        "type": "deposit",
        "transactionHash": "0xabc123",
    }

    normalized = normalize_account_history_record("Spot deposit/internal-transfer history", record)

    assert normalized.source == "Spot deposit/internal-transfer history"
    assert normalized.source_record_id == "deposit-123"
    assert normalized.category == "inbound"
    assert normalized.asset == "USDT"
    assert normalized.amount == "250.00"
    assert normalized.timestamp == 1720483200000
    assert normalized.status == "SUCCESS"
    assert normalized.reference == "0xabc123"
    assert normalized.raw_record == record


def test_classifies_withdrawal_and_internal_transfer_samples() -> None:
    withdrawal = {"id": "w1", "coin": "USDT", "amount": "10", "type": "withdraw"}
    internal = {"id": "t1", "coin": "USDT", "amount": "10", "type": "inside_transfer_out"}

    assert classify_category("Spot withdrawal/internal-transfer history", withdrawal) == "outbound"
    assert classify_category("Spot withdrawal/internal-transfer history", internal) == "internal_movement"


def test_classifies_tax_fee_bonus_rebate_adjustment_samples() -> None:
    assert classify_category("Spot Tax Filing export", {"typeId": "CARD_FX_FEE"}) == "fee"
    assert classify_category("Spot Tax Filing export", {"labelEn": "Referral Cashback"}) == "rebate"
    assert classify_category("Spot Tax Filing export", {"labelEn": "Trading Bonus"}) == "bonus"
    assert classify_category("Spot Tax Filing export", {"labelEn": "Manual Adjustment In"}) == "adjustment"


def test_source_record_id_hashes_when_exchange_id_missing() -> None:
    first = source_record_id("source", {"coin": "USDT", "amount": "1"})
    second = source_record_id("source", {"amount": "1", "coin": "USDT"})

    assert first == second
    assert len(first) == 64


if __name__ == "__main__":
    test_normalizes_successful_usdt_deposit_sample()
    test_classifies_withdrawal_and_internal_transfer_samples()
    test_classifies_tax_fee_bonus_rebate_adjustment_samples()
    test_source_record_id_hashes_when_exchange_id_missing()
    print("account history normalizer tests passed")
