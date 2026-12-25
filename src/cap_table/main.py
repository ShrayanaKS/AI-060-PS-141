"""Command-line entry point. The synthetic demo needs no external files."""
import argparse
import sys
from copy import deepcopy
from datetime import date
from decimal import Decimal

from . import loader, reporting
from .engine import process_numbered_event, _required
from .errors import CapTableError
from .models import CompanyState, Event
from .register import fd_shares


def synthetic_demo():
    day = date(2026, 1, 1)
    return CompanyState(), [
        Event(day, "incorporation"),
        Event(day, "share_issue", dict(holder_id="Founder", security="equity",
                                       shares=950000, price=Decimal("10"))),
        Event(day, "pool_top_up", dict(shares=50000)),
        Event(day, "priced_round", dict(series="A", lead_investor_id="Lead",
                                        pre_money=Decimal("90000000"),
                                        investment=Decimal("10000000"),
                                        pool_target_pct=Decimal("10"))),
    ]


def main(argv=None):
    parser = argparse.ArgumentParser(description="Process a company share register")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--company")
    parser.add_argument("--events")
    args = parser.parse_args(argv)
    if bool(args.company) != bool(args.events):
        parser.error("Use --company and --events together")
    try:
        if args.demo:
            print("SYNTHETIC DATA")
            state, events = synthetic_demo()
        else:
            state = _required(loader, "load_company")(args.company)
            events = _required(loader, "load_events")(args.events)
        numbered = enumerate(events, start=1)
        for number, event in sorted(numbered, key=lambda pair: pair[1].date):
            before = deepcopy(state)
            process_numbered_event(state, event, number)
            if not args.demo:
                _required(reporting, "print_before_after")(before, state)
            print(f"{event.type}: {fd_shares(state):,} fully diluted shares")
            if event.type == "priced_round":
                result = state.last_round
                print(f"Pool increase: {result.top_up:,} | Price: Rs {result.price:.4f}")
                print(f"Investor shares: {result.investor_shares:,} | Unspent: Rs {result.leftover}")
        return 0
    except (CapTableError, OSError) as exc:
        print(exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
