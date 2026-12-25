from decimal import Decimal

from cap_table.money import ceil_int, floor4, floor_int


def test_price_is_floored_to_four_places():
    price = floor4(Decimal("100000000") / Decimal("1100000"))
    assert str(price) == "90.9090"


def test_whole_shares():
    assert floor_int(Decimal("7.9")) == 7
    assert ceil_int(Decimal("7.1")) == 8
    assert ceil_int(Decimal("7")) == 7
    assert floor_int(Decimal("-0.1")) == -1
