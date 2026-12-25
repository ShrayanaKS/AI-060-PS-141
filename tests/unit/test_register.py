from decimal import Decimal

import pytest

from cap_table.errors import InvalidInputError
from cap_table.models import CCPSSeries, CompanyState, Position
from cap_table.register import basic_shares, fd_shares


@pytest.fixture
def company():
    series = CCPSSeries("A", Decimal("10"), Decimal("10"))
    return CompanyState(positions=[
        Position("founder", equity=900_000),
        Position("investor", ccps=100_000, series=series),
        Position("pool", granted=20_000, ungranted=80_000),
    ])


def test_T01a_basic_and_fully_diluted(company):
    assert basic_shares(company) == 900_000
    assert fd_shares(company) == 1_100_000


def test_T01b_exclude_conversion_shares(company):
    company.conversion_shares = 100_000
    assert fd_shares(company) == 1_100_000


def test_T01c_include_conversion_shares(company):
    company.conversion_shares = 100_000
    company.safe_in_premoney = True
    assert fd_shares(company) == 1_200_000
    assert basic_shares(company) == 900_000


def test_conversion_ratio_and_top_up(company):
    company.positions[1].series.conversion_price = Decimal("5")
    company.top_up = 50
    assert fd_shares(company) == 1_200_050


def test_invalid_shares(company):
    company.positions[0].equity = -1
    with pytest.raises(InvalidInputError):
        fd_shares(company)


def test_missing_series():
    with pytest.raises(InvalidInputError):
        fd_shares(CompanyState(positions=[Position("investor", ccps=1)]))


def test_fractional_ccps_per_position():
    series = CCPSSeries("B", Decimal("3"), Decimal("2"))
    rows = [Position(name, ccps=1, series=series) for name in ("A", "B")]
    assert fd_shares(CompanyState(positions=rows)) == 2


def test_zero_conversion_price(company):
    company.positions[1].series.conversion_price = Decimal("0")
    with pytest.raises(InvalidInputError):
        fd_shares(company)
