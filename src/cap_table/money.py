"""Shared rounding rules for prices and whole shares."""
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR, getcontext

DECIMAL_PRECISION = 28
PRICE_DP = 4
getcontext().prec = DECIMAL_PRECISION
PRICE_UNIT = Decimal("1").scaleb(-PRICE_DP)


def floor4(value: Decimal) -> Decimal:
    """Round a price down to the nearest 0.0001 rupee."""
    return value.quantize(PRICE_UNIT, rounding=ROUND_FLOOR)


def floor_int(value: Decimal) -> int:
    return int(value.to_integral_value(rounding=ROUND_FLOOR))


def ceil_int(value: Decimal) -> int:
    return int(value.to_integral_value(rounding=ROUND_CEILING))
