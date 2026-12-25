from copy import deepcopy
from datetime import date
from decimal import Decimal as D

import pytest

from cap_table.engine import process_event, run_round
from cap_table.errors import ConvergenceError, InvalidInputError, InsufficientSharesError
from cap_table.models import CompanyState, Position, TermSheet, Event
from cap_table.money import floor4, floor_int
from cap_table.register import fd_shares
from cap_table.rules.circularity import solve_pre_money
from cap_table.rules.pricing import round_price, pool_top_up

DAY = date(2026, 1, 1)


@pytest.fixture
def state():
    return CompanyState([Position("F", equity=950000), Position("pool", ungranted=50000)])


@pytest.fixture
def term():
    return TermSheet(D("90000000"), D("10000000"), D("10"), False, "L", series="A")


def test_T02a_price():
    assert round_price(D("100000000"), 1100000) == D("90.9090")


def test_T02b_issue():
    assert floor_int(D("20000000") / round_price(D("100000000"), 1100000)) == 220000


@pytest.mark.parametrize("amount,count", [("0", 1), ("1", 0), ("1", 100000)])
def test_invalid_price(amount, count):
    with pytest.raises(InvalidInputError):
        round_price(D(amount), count)


def test_T03a_round(state, term):
    result = run_round(state, term)
    assert (result.top_up, result.price, result.investor_shares) == (68750, D("84.2105"), 118750)
    assert fd_shares(state) == 1187500
    assert sum(p.ungranted for p in state.positions) == 118750
    assert result.leftover == D("3.125")


def test_E2_already_met(state, term):
    state.positions[0].equity -= 100000
    state.positions[1].ungranted += 100000
    assert pool_top_up(state, term) == 0


def test_T07a_safe(state, term):
    term.pool_target_pct = D("0")
    term.safe_in_premoney = True

    def update(fd, price):
        return floor_int(D("5000000") / floor4(D("50000000") / fd))

    top, shares, _, passes = solve_pre_money(state, term, update)
    assert (top, shares, passes) == (0, 111111, 7)


def test_E7a_last_pass(state, term):
    term.pool_target_pct = D("0")
    term.safe_in_premoney = True
    result = solve_pre_money(state, term, lambda fd, price: min(fd - 999999, 49))
    assert result[3] == 50


def test_E7b_rollback(state, term):
    term.pool_target_pct = D("0")
    term.safe_in_premoney = True
    before = deepcopy(state)
    with pytest.raises(ConvergenceError):
        solve_pre_money(state, term, lambda fd, price: min(fd - 999999, 50))
    assert state == before


def test_T12a_order(state, term):
    assert run_round(state, term).step_log == [
        "founder_buyback", "pool_top_up", "convert_convertibles",
        "prorata_scale_back", "issue_new_investor", "anti_dilution",
    ]


def test_grant_and_rollback(state):
    process_event(state, Event(DAY, "incorporation"))
    process_event(state, Event(DAY, "esop_grant", dict(holder_id="E", shares=100)))
    assert fd_shares(state) == 1000000
    before = deepcopy(state)
    with pytest.raises(InsufficientSharesError, match="Event 3"):
        process_event(state, Event(DAY, "esop_grant", dict(holder_id="E", shares=50000)))
    assert state == before


def test_demo(capsys):
    from cap_table.main import main
    assert main(["--demo"]) == 0
    assert "1,187,500" in capsys.readouterr().out


def test_missing_conversion_module_preserves_state(state, term, monkeypatch):
    from cap_table.rules import convertibles
    monkeypatch.delattr(convertibles, "convert_pass", raising=False)
    process_event(state, Event(DAY, "convertible_issue", dict(
        holder_id="X", convertible_type="safe", amount=D("5000000"), cap=D("50000000"))))
    before = deepcopy(state)
    with pytest.raises(InvalidInputError, match="convert_pass"):
        run_round(state, term)
    assert state == before


def test_conversion_adapter(state, term, monkeypatch):
    from cap_table.rules import convertibles
    process_event(state, Event(DAY, "convertible_issue", dict(
        holder_id="X", convertible_type="safe", amount=D("5000000"), cap=D("50000000"))))
    term.pool_target_pct = D("0")
    monkeypatch.setattr(convertibles, "convert_pass",
                        lambda items, fd, price, day: [{"shares": 100000}], raising=False)
    result = run_round(state, term)
    assert result.price == D("90")
    assert not state.convertibles
    assert fd_shares(state) == 1100000 + result.investor_shares


def test_late_failure_rolls_back(state, term, monkeypatch):
    from cap_table.rules import antidilution
    monkeypatch.delattr(antidilution, "adjust_conversion_price", raising=False)
    run_round(state, term)
    before = deepcopy(state)
    term.series = "B"
    term.pre_money = D("50000000")
    with pytest.raises(InvalidInputError, match="adjust_conversion_price"):
        run_round(state, term)
    assert state == before


def test_ccd_fallback_rate_preserves_explicit_zero(state, term, monkeypatch):
    from cap_table.rules import convertibles

    term.ccd_interest_rate = D("0.08")
    term.round_date = DAY
    for key, rate in [("A", None), ("B", D("0"))]:
        process_event(state, Event(DAY, "convertible_issue", dict(
            holder_id=key, convertible_type="ccd", amount=D("1000"),
            cap=D("50000000"), maturity_date=DAY, interest_rate=rate)))

    def convert(items, fd, price, day):
        assert [i.interest_rate for i in items] == [D("0.08"), D("0")]
        return [{"shares": 20}, {"shares": 20}]

    monkeypatch.setattr(convertibles, "convert_pass", convert, raising=False)
    assert run_round(state, term).conversion_shares == 40


def test_ratchet_override_is_only_for_this_round(state, term, monkeypatch):
    from cap_table.rules import antidilution

    run_round(state, term)
    term.series = "B"
    term.full_ratchet = True
    term.pre_money = D("50000000")

    def adjust(series, a, b, c):
        assert series.full_ratchet
        return D("40")

    monkeypatch.setattr(antidilution, "adjust_conversion_price", adjust, raising=False)
    run_round(state, term)
    assert all(not row.series.full_ratchet for row in state.positions if row.series)
