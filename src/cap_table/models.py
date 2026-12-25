"""Records needed to count shares before a round."""
from __future__ import annotations

from datetime import date
from dataclasses import dataclass, field
from decimal import Decimal


@dataclass
class CCPSSeries:
    name: str
    original_price: Decimal
    conversion_price: Decimal
    full_ratchet: bool = False


@dataclass
class Position:
    """One holder can have separate positions for different series."""
    holder_id: str
    equity: int = 0
    ccps: int = 0
    series: CCPSSeries | None = None
    granted: int = 0
    ungranted: int = 0


@dataclass
class CompanyState:
    positions: list[Position] = field(default_factory=list)
    safe_in_premoney: bool = False
    # Pending shares only. Never include shares already recorded in positions.
    conversion_shares: int = 0
    top_up: int = 0
    holders: dict[str, Holder] = field(default_factory=dict)
    convertibles: list[Convertible] = field(default_factory=list)
    incorporated_on: date | None = None
    last_date: date | None = None
    event_count: int = 0
    last_round: RoundResult | None = None


@dataclass
class Holder:
    holder_id: str
    name: str
    kind: str = "investor"
    has_prorata: bool = False
    vesting_start: date | None = None


@dataclass
class Convertible:
    holder_id: str
    convertible_type: str
    amount: Decimal
    issue_date: date
    cap: Decimal | None = None
    discount: Decimal | None = None
    mfn: bool = False
    maturity_date: date | None = None
    interest_rate: Decimal | None = None


@dataclass
class Event:
    date: date
    type: str
    params: dict = field(default_factory=dict)


PRORATA_CAP_PCT = Decimal("30")


@dataclass
class TermSheet:
    pre_money: Decimal
    investment: Decimal
    pool_target_pct: Decimal = Decimal("0")
    safe_in_premoney: bool = False
    lead_investor_id: str = ""
    prorata_cap_pct: Decimal = PRORATA_CAP_PCT
    full_ratchet: bool = False
    ccd_interest_rate: Decimal | None = None
    series: str = ""
    round_date: date | None = None
    founder_exit_id: str | None = None
    founder_exit_date: date | None = None


@dataclass
class RoundResult:
    top_up: int
    conversion_shares: int
    price: Decimal
    iterations: int
    investor_shares: int
    leftover: Decimal
    step_log: list[str] = field(default_factory=list)
