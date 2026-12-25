"""Apply typed events to a working copy and commit only complete changes."""
from copy import deepcopy
from dataclasses import replace

from .errors import CapTableError, InvalidInputError, InsufficientSharesError, OrderingError
from .models import CCPSSeries, Convertible, Holder, Position, RoundResult, TermSheet
from .money import floor_int
from .register import fd_shares
from .rules import antidilution, convertibles, prorata, transfers, vesting
from .rules.circularity import solve_pre_money

ROUND_STEPS = (
    "founder_buyback", "pool_top_up", "convert_convertibles",
    "prorata_scale_back", "issue_new_investor", "anti_dilution",
)


def _required(module, name):
    fn = getattr(module, name, None)
    if not callable(fn):
        raise InvalidInputError(f"Missing integration: {module.__name__}.{name}")
    return fn


def _shares(params):
    value = params.get("shares")
    if type(value) is not int or value <= 0:
        raise InvalidInputError("Shares must be a positive integer")
    return value


def _holder(state, key, kind="investor"):
    if not key:
        raise InvalidInputError("Missing holder ID")
    state.holders.setdefault(key, Holder(key, key, kind))


def handle_incorporation(state, event):
    if state.incorporated_on or state.event_count:
        raise OrderingError("Incorporation must be first")
    state.incorporated_on = event.date


def handle_share_issue(state, event):
    p = event.params
    count = _shares(p)
    key, price = p["holder_id"], p["price"]
    if not price.is_finite() or price <= 0:
        raise InvalidInputError("Issue price must be positive")
    _holder(state, key)
    if p["security"] == "equity":
        state.positions.append(Position(key, equity=count))
    elif p["security"] == "ccps" and p.get("series"):
        series = next((r.series for r in state.positions
                       if r.series and r.series.name == p["series"]), None)
        if series and series.original_price != price:
            raise InvalidInputError("Series issue price mismatch")
        series = series or CCPSSeries(p["series"], price, price)
        state.positions.append(Position(key, ccps=count, series=series))
    else:
        raise InvalidInputError("Expected equity or CCPS with a series")


def handle_pool_top_up(state, event):
    state.positions.append(Position("pool", ungranted=_shares(event.params)))


def handle_esop_grant(state, event):
    count = _shares(event.params)
    if count > sum(p.ungranted for p in state.positions):
        raise InsufficientSharesError("Insufficient ungranted options")
    key = event.params["holder_id"]
    _holder(state, key, "employee")
    remaining = count
    for row in state.positions:
        used = min(remaining, row.ungranted)
        row.ungranted -= used
        remaining -= used
    state.positions.append(Position(key, granted=count))


def handle_convertible_issue(state, event):
    item = Convertible(issue_date=event.date, **event.params)
    if item.convertible_type not in ("safe", "ccd") or not item.amount.is_finite() or item.amount <= 0:
        raise InvalidInputError("Expected a SAFE or CCD with positive amount")
    if item.cap is not None and (not item.cap.is_finite() or item.cap <= 0):
        raise InvalidInputError("Valuation cap must be finite and positive")
    if item.discount is not None and (not item.discount.is_finite() or not 0 <= item.discount < 1):
        raise InvalidInputError("Conversion discount must be in [0, 1)")
    if item.cap is None and item.discount is None:
        raise InvalidInputError("Missing cap or discount")
    if item.convertible_type == "ccd" and not item.maturity_date:
        raise InvalidInputError("Missing CCD maturity date")
    if item.convertible_type == "ccd" and item.maturity_date < item.issue_date:
        raise InvalidInputError("CCD maturity cannot precede its issue date")
    _holder(state, item.holder_id)
    state.convertibles.append(item)


def handle_transfer(state, event):
    seller = event.params["holder_id"]
    count = _shares(event.params)
    if sum(p.equity for p in state.positions if p.holder_id == seller) < count:
        raise InvalidInputError("Seller has insufficient shares")
    apply = _required(transfers, "apply_transfer")
    holder = state.holders.get(seller)
    if holder and holder.kind == "founder":
        allocations = _required(transfers, "offer_rofr")(state, event)
        for buyer, qty in allocations.items():
            if type(qty) is not int or not 0 <= qty <= count:
                raise InvalidInputError("Invalid first refusal allocation")
            if qty:
                apply(state, replace(event, params=dict(event.params, counterparty_id=buyer, shares=qty)))
            count -= qty
    if count:
        apply(state, replace(event, params=dict(event.params, shares=count)))


def run_round(state, term):
    work = deepcopy(state)
    if not term.lead_investor_id or not term.series:
        raise InvalidInputError("Lead investor and series are required")
    earlier = {p.series.name: p.series for p in work.positions if p.series}
    if term.series in earlier:
        raise InvalidInputError("Round series already exists")
    log = []
    if term.founder_exit_id:
        if not term.founder_exit_date:
            raise InvalidInputError("Missing exit date")
        _required(vesting, "buyback_unvested")(work, term.founder_exit_id, term.founder_exit_date)
    log.append("founder_buyback")
    before = deepcopy(work)
    conversions = []
    for item in work.convertibles:
        if item.convertible_type == "ccd" and item.interest_rate is None:
            item.interest_rate = term.ccd_interest_rate

    def update(fd, price):
        rows = _required(convertibles, "convert_pass")(
            deepcopy(work.convertibles), fd, price, term.round_date)
        conversions[:] = rows
        if len(conversions) != len(work.convertibles):
            raise InvalidInputError("Expected one result per convertible")
        return sum(row["shares"] for row in conversions)

    top, converted, price, passes = solve_pre_money(work, term, update if work.convertibles else None)
    if top:
        work.positions.append(Position("pool", ungranted=top))
    log.append("pool_top_up")
    series = CCPSSeries(term.series, price, price)
    for item, row in zip(work.convertibles, conversions):
        work.positions.append(Position(item.holder_id, ccps=row["shares"], series=series))
    work.convertibles.clear()
    log.append("convert_convertibles")

    issued = floor_int(term.investment / price)
    if not issued:
        raise InvalidInputError("Investment cannot buy a share")
    allocations = {}
    if any(h.has_prorata for h in before.holders.values()):
        allocations = dict(_required(prorata, "prorata_allocations")(before, term))
    if any(type(q) is not int or q < 0 for q in allocations.values()) or sum(allocations.values()) > issued:
        raise InvalidInputError("Invalid pro-rata shares")
    log.append("prorata_scale_back")
    lead = term.lead_investor_id
    allocations[lead] = allocations.get(lead, 0) + issued - sum(allocations.values())
    pre_issue = fd_shares(work)
    for key, count in allocations.items():
        if count:
            _holder(work, key)
            work.positions.append(Position(key, ccps=count, series=series))
    log.append("issue_new_investor")
    for old in earlier.values():
        if price < old.conversion_price:
            terms = replace(old, full_ratchet=old.full_ratchet or term.full_ratchet)
            equivalent = floor_int(term.investment / old.conversion_price)
            old.conversion_price = _required(antidilution, "adjust_conversion_price")(
                terms, pre_issue, equivalent, issued)
    log.append("anti_dilution")
    if tuple(log) != ROUND_STEPS:
        raise OrderingError("Round step order changed")
    fd_shares(work)
    work.last_round = RoundResult(top, converted, price, passes, issued,
                                  term.investment - price * issued, log)
    state.__dict__.update(work.__dict__)
    return work.last_round


def handle_priced_round(state, event):
    return run_round(state, TermSheet(round_date=event.date, **event.params))


HANDLERS = {
    "incorporation": handle_incorporation,
    "share_issue": handle_share_issue,
    "esop_grant": handle_esop_grant,
    "pool_top_up": handle_pool_top_up,
    "convertible_issue": handle_convertible_issue,
    "priced_round": handle_priced_round,
    "transfer": handle_transfer,
}


def process_event(state, event):
    return process_numbered_event(state, event, state.event_count + 1)


def process_numbered_event(state, event, number):
    """Keep the source row for errors even when processing in date order."""
    work = deepcopy(state)
    try:
        if event.type not in HANDLERS:
            raise InvalidInputError(f"Unknown event {event.type}")
        if work.incorporated_on and event.date < work.incorporated_on:
            raise InvalidInputError("Event precedes incorporation")
        if work.last_date and event.date < work.last_date:
            raise OrderingError("Events must be chronological")
        HANDLERS[event.type](work, event)
        fd_shares(work)
    except CapTableError as exc:
        raise type(exc)(f"Event {number}: {exc}") from exc
    except (KeyError, TypeError, ValueError, AttributeError, ArithmeticError) as exc:
        raise InvalidInputError(f"Event {number}: invalid parameters ({exc})") from exc
    work.last_date = event.date
    work.event_count += 1
    state.__dict__.update(work.__dict__)
