from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any


def decimal_value(value: Any) -> Decimal | None:
    if value in (None, ""):
        return None
    try:
        return Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        return None


def format_decimal(value: Any, places: int = 2) -> str:
    decimal = decimal_value(value)
    if decimal is None:
        return "-"

    quantizer = Decimal("1").scaleb(-places)
    rounded = decimal.quantize(quantizer, rounding=ROUND_HALF_UP)
    return f"{rounded:,.{places}f}"


def format_money(value: Any) -> str:
    decimal = decimal_value(value)
    if decimal is None:
        return "-"

    sign = "-" if decimal < 0 else ""
    amount = abs(decimal).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{sign}${amount:,.2f}"
