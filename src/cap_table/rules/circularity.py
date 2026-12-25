"""BR-03 and BR-07 share one fixed-point calculation."""
from decimal import Decimal

from ..errors import ConvergenceError, InvalidInputError
from ..money import ceil_int, floor_int
from ..register import fd_shares
from .pricing import round_price

MAX_PASSES = 50
PERCENT = Decimal("100")


def solve_pre_money(state, term, update_fn=None):
    """update_fn(pricing_fd, price) returns total converted shares for one pass."""
    if state.top_up or state.conversion_shares:
        raise InvalidInputError("Post pending shares before starting another round")
    if not term.investment.is_finite() or term.investment <= 0:
        raise InvalidInputError("Investment must be positive")
    target = term.pool_target_pct
    if not target.is_finite() or not 0 <= target < PERCENT:
        raise InvalidInputError("Pool target must be at least zero and below 100%")
    if state.convertibles and update_fn is None:
        raise InvalidInputError("This round needs a conversion callback")
    fraction = target / PERCENT
    base = fd_shares(state)
    available = sum(row.ungranted for row in state.positions)
    top = converted = 0
    for iteration in range(1, MAX_PASSES + 1):
        fd = base + top + (converted if term.safe_in_premoney else 0)
        price = round_price(term.pre_money, fd)
        new_count = update_fn(fd, price) if update_fn else 0
        if type(new_count) is not int or new_count < 0:
            raise InvalidInputError("Invalid conversion count")
        issued = floor_int(term.investment / price)
        post = base + top + new_count + issued
        required = max(0, ceil_int(fraction * post - available))
        if required == top and (not term.safe_in_premoney or converted == new_count):
            return top, new_count, price, iteration
        top, converted = required, new_count
    raise ConvergenceError(f"Round did not settle in {MAX_PASSES} passes")
