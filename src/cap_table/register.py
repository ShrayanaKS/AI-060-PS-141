"""BR-01. Calculate share counts without modifying the register."""
from .errors import InvalidInputError
from .models import CompanyState, Position
from .money import floor_int


def _count(value: int, label: str) -> int:
    if type(value) is not int or value < 0:
        raise InvalidInputError(f"{label} must be a non-negative whole number")
    return value


def basic_shares(state: CompanyState) -> int:
    """Count issued equity only."""
    return sum(_count(row.equity, "Equity") for row in state.positions)


def _converted_ccps(row: Position) -> int:
    if _count(row.ccps, "CCPS") == 0:
        return 0
    series = row.series
    if series is None:
        raise InvalidInputError(f"Missing CCPS series for {row.holder_id}")
    for price in (series.original_price, series.conversion_price):
        if not price.is_finite() or price <= 0:
            raise InvalidInputError("CCPS prices must be finite and positive")
    # ASSUMPTION: floor fractional equity separately for each position.
    return floor_int(row.ccps * series.original_price / series.conversion_price)


def fd_shares(state: CompanyState) -> int:
    """Include potential equity from preference shares, options and conversions."""
    total = basic_shares(state)
    for row in state.positions:
        total += _converted_ccps(row)
        total += _count(row.granted, "Granted options")
        total += _count(row.ungranted, "Ungranted options")
    total += _count(state.top_up, "Pool top-up")
    pending = _count(state.conversion_shares, "Conversion shares")
    if state.safe_in_premoney:
        total += pending
    return total
