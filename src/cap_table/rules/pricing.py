"""BR-02 price precision and BR-03 option reserve."""
from decimal import Decimal

from ..errors import InvalidInputError
from ..money import floor4


def round_price(pre_money: Decimal, pre_fd: int) -> Decimal:
    if not pre_money.is_finite() or pre_money <= 0 or pre_fd <= 0:
        raise InvalidInputError("Valuation and fully diluted shares must be positive")
    price = floor4(pre_money / pre_fd)
    if not price:
        raise InvalidInputError("Price is below the minimum price unit")
    return price


def pool_top_up(state, term):
    from .circularity import solve_pre_money
    return solve_pre_money(state, term)[0]
