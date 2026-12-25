"""Synthetic invalid inputs must leave the last good register intact."""
from copy import deepcopy
from datetime import date
from decimal import Decimal

import pytest

from cap_table.engine import process_event
from cap_table.errors import InvalidInputError
from cap_table.models import CompanyState, Event

DAY = date(2026, 1, 1)


@pytest.mark.parametrize("changes, message", [
    ({"cap": Decimal("0")}, "cap"),
    ({"cap": Decimal("-1")}, "cap"),
    ({"cap": Decimal("Infinity")}, "cap"),
    ({"discount": Decimal("-0.01")}, "discount"),
    ({"discount": Decimal("1")}, "discount"),
    ({"discount": Decimal("1.01")}, "discount"),
    ({"discount": Decimal("NaN")}, "discount"),
    ({"amount": Decimal("Infinity")}, "amount"),
    ({"convertible_type": "ccd", "maturity_date": date(2025, 12, 31)}, "maturity"),
])
def test_invalid_instrument_rolls_back(changes, message):
    company = CompanyState()
    process_event(company, Event(DAY, "incorporation"))
    before = deepcopy(company)
    terms = dict(holder_id="H", convertible_type="safe",
                 amount=Decimal("500"), cap=Decimal("10000"))
    terms.update(changes)
    with pytest.raises(InvalidInputError, match=f"Event 2: .*{message}"):
        process_event(company, Event(DAY, "convertible_issue", terms))
    assert company == before


def test_zero_discount_and_same_day_maturity_allowed():
    company = CompanyState()
    terms = dict(holder_id="H", convertible_type="ccd", amount=Decimal("500"),
                 discount=Decimal("0"), maturity_date=DAY)
    process_event(company, Event(DAY, "convertible_issue", terms))
    assert company.convertibles[0].discount == 0
