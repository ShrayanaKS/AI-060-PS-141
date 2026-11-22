# AI-060 PS-141: 14-Day Recovery Plan (v3)

**Team:** Shrayana (M1, lead), Sreedev (M2), Sreya (M3)  
**Language:** Python 3.10+, standard library and pytest only, `Decimal` only (never float).  

Save this file as `docs/recovery_plan.md` in the repo. Give it to your AI together with the official problem statement (PS-141 "Startup Cap Table and Dilution Engine").

**Budget per member:** about 3 to 4 hours on weekdays and 6 hours on weekends. Days below are relative (Day 1 start date is still to be agreed and confirmed on the thread).

| I want to... | Read |
| :--- | :--- |
| know what to build, in which file, who owns it | B, C, D |
| see today's task | E (day table, my column only) |
| know the input, event and output formats | L, M, N |
| know the rules every AI must follow | O |
| start a session with an AI | P |
| use Git, pull requests, reviews | Q |
| do Day 1 as a Git beginner | Day 1 checklist |

### What changed from v1
- BR split is now M1 = 5, M2 = 4, M3 = 4.
- BR-07 (circularity) moved to M1 because it is one fixed-point solve with the pool top-up (BR-03).
- M2 and M3 each have 4 BRs plus one support module of similar size (M2: loader and input validation; M3: reporting).
- Added a module "done" gate per member, and the standalone `pool_top_up` event type.

### What changed from v2
- Added sections L (input schema), M (event behaviour), N (output schema), O (shared rules for any AI), P (AI prompts), Q (Git workflow and "When you finish a part" checklist).
- Every function in the interface table now has an owner and a day in the day table. Helper functions that the day table already used are now in the interface table (marked ASSUMPTION).
- The gates table now points to the finish checklist (Q.9). Day 1 now includes a practice pull request. Duplicate text was removed (old Section G commands now live in Q).

---

## A. Scope

**Input:** Opening cap table (CSV/JSON), event file (15 to 30 events: incorporation, share issue, transfer, ESOP grant, convertible issue, priced round, pool top-up), term-sheet flags (`SAFE_IN_PREMONEY`, `FULL_RATCHET`, CCD interest rate). Formats: Section L. Official samples arrive in Week 2; until then use files named `data/sample/synthetic_*`.

**Output:** After every event: basic and FD cap table, per-holder ownership before and after (4 dp, sum 100.0000), conversion price and shares per convertible, pool top-up size, cash-outs, circularity iteration count, Console plus JSON/CSV report. Formats: Section N.

| Item | Status |
| :--- | :--- |
| 13 business rules, 7 edge cases, tests, README, design PDF, decision log, 5-minute demo, GitHub repo | Compulsory |
| Liquidation waterfall, secondary sale with stamp duty | Stretch, only after Section K is fully ticked |
| UI, web app, database | Do not build |

---

## B. Architecture

Four layers, one-way dependencies: `models` ← `rules` (pure maths) ← `engine` ← `reporting/CLI`. Rules take numbers in and return numbers out, so each member can test alone.

```
AI-060-PS-141/
├── README.md
├── .gitignore
├── requirements.txt (pytest)
├── pytest.ini
├── docs/
│   ├── design_document.md
│   ├── glossary.md
│   ├── business_rules.md
│   ├── module_ownership.md
│   ├── architecture.md
│   ├── decision_log.md
│   ├── open_questions.md
│   └── diagrams/
├── src/cap_table/    # every folder here also has an empty __init__.py (M1)
│   ├── models.py      # M1 (named constants live in models.py)
│   ├── money.py       # M1
│   ├── errors.py      # M1
│   ├── register.py    # M1 BR-01
│   ├── loader.py      # M2 CSV/JSON -> state + events, validation
│   ├── rules/
│   │   ├── __init__.py
│   │   ├── pricing.py      # M1 BR-02, BR-03
│   │   ├── circularity.py  # M1 BR-07
│   │   ├── convertibles.py # M2 BR-04, BR-05, BR-06
│   │   ├── antidilution.py # M2 BR-09
│   │   ├── prorata.py      # M3 BR-08
│   │   ├── vesting.py      # M3 BR-10
│   │   ├── transfers.py    # M3 BR-11
│   │   └── rounding.py     # M3 BR-13
│   ├── reporting.py   # M3 tables, before/after, export
│   ├── engine.py      # M1 BR-12 pipeline, event dispatcher
│   └── main.py        # M1 CLI
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── edge_cases/
│   └── conftest.py
├── data/sample/       # (synthetic_* only)
└── demo/
    └── demo_script.md
```

*(Empty folders need a `.gitkeep` file or Git will not store them.)*

### Main classes (`models.py`)
`Holder`, `Position` (equity, CCPS, ESOP granted/ungranted), `Convertible` (SAFE or CCD), `CCPSSeries` (name, original_price, conversion_price, full_ratchet), `CompanyState`, `Event` (date, type, params), `TermSheet` (pre_money, investment, pool_target_pct, safe_in_premoney, lead_investor_id, prorata_cap_pct=30, full_ratchet=False, ccd_interest_rate=None), `RoundResult`. (The last two `TermSheet` fields are an ASSUMPTION: they are optional, so older calls still work. Confirm on Day 2.)

### Data flow
`loader` → `CompanyState` + `events` → `engine` sorts by date (stable), deep-copies BEFORE snapshot → handler mutates state (a priced round runs the pipeline) → `reporting` builds AFTER snapshot, applies BR-13, prints and exports.

### Round pipeline (BR-12), an explicit ordered list in `engine.py`
```python
ROUND_STEPS = [
    founder_buyback,
    pool_top_up,
    convert_convertibles,
    prorata_scale_back,
    issue_new_investor,
    anti_dilution
]
```
Steps 2 and 3 and the price depend on each other (top-up changes the price; with SAFEs in pre-money, conversion shares change the cap price). They are solved together in one fixed-point loop in `rules/circularity.py`; the BR-12 order is still logged. Record this in the decision log.

### Interface contracts (agree on Day 2; change only after telling the others)
*"Day" = day the function is first delivered (see Section E).*

| Function | Owner / module | Returns | Day |
| :--- | :--- | :--- | :--- |
| `fd_shares(state)`, `basic_shares(state)` | M1 register | `int` | 3 |
| `floor4`, `ceil_int`, `floor_int` | M1 money | `Decimal` / `int` | 3 |
| `round_price(pre_money, pre_fd)` | M1 pricing | `Decimal`, floor 4 dp | 4 |
| `pool_top_up(state, term)` | M1 pricing | shares to add | 6 (algebraic), 7 (iterative) |
| `solve_pre_money(state, term, update_fn)` | M1 circularity | top-up, S, price, iterations (`update_fn` is injectable for E7 tests) | 8 |
| `load_company(path)`, `load_events(path)` | M2 loader | `CompanyState`, `[Event]` | 4 |
| `conversion_price(conv, fd, round_price)`, `apply_mfn(convs)` | M2 convertibles | `Decimal` | 3, 6 |
| `convert_pass(convs, fd, round_price, round_date)` | M2 convertibles | one pass: price, shares, cash-out per convertible | 7 |
| `adjust_conversion_price(series, A, B, C)` | M2 antidilution | `CP2` | 9 |
| `prorata_allocations(state, term)` | M3 prorata | `dict holder -> int` | 6 (unscaled), 8 (scale-back) |
| `buyback_unvested(state, founder_id, exit_date)` | M3 vesting | shares cancelled | 7 |
| `offer_rofr(state, transfer)` | M3 transfers | per-holder allocation | 9 |
| `largest_remainder(values, decimals=4)` | M3 rounding | `dict`, sums to 100.0000 | 3 |

#### Added helpers (ASSUMPTION, confirm Day 2):
| Function | Owner / module | Returns | Day |
| :--- | :--- | :--- | :--- |
| `convert_one(conv, fd, round_price, round_date)` | M2 convertibles | price, shares, cash-out for one convertible (BR-06; used by `convert_pass`) | 4 |
| `ccd_amount(ccd, round_date)` | M2 convertibles | `Decimal`, principal + interest (BR-05) | 5 |
| `apply_transfer(state, transfer)` | M3 transfers | `None` (plain move of shares, mutates state) | 5 |
| `print_cap_table(state, fully_diluted=False)` | M3 reporting | `None` (prints) | 4 |
| `print_before_after(before, after)` | M3 reporting | `None` (prints) | 5 |
| `build_report(before, after, result)` | M3 reporting | `dict` (the JSON structure in Section N) | 10 |
| `export_report(report, path)` | M3 reporting | `None` (writes JSON and CSV) | 10 |
| `process_event(state, event)` | M1 engine | `None` (mutates state) | 5 |
| `handle_incorporation`, `handle_share_issue`, `handle_esop_grant`, `handle_convertible_issue`, `handle_pool_top_up (state, event)` | M1 engine | `None` | 5 |
| `handle_transfer(state, event)`, `handle_priced_round(state, event)` | M1 engine | `None` | 6 |
| `run_round(state, term)` | M1 engine | `RoundResult` | 6 |

### Precision and errors
`Decimal` only, created from strings, `getcontext().prec = 28`. Helpers in `money.py`: `floor4`, `ceil_int`, `floor_int`. Any `/` on money goes through a helper. One base `CapTableError` with `InvalidInputError`, `ConvergenceError`, `InsufficientSharesError`, `OrderingError`. The loader validates first; the CLI prints a clear message with the event number and exits non-zero, never a traceback.

### Open interpretation points (log each assumption; each stays pending until the mentor answers)
- Whether conversion shares count in post-money FD for the pool target.
- `SAFE_IN_PREMONEY` iteration converges on share counts, and a pass counts when computed.
- Whether pro-rata % is measured on pre-round FD.
- CCD day count (assume actual/365).
- SAFE with neither cap nor discount (assume reject at load).
- Founder vesting basis (assume monthly over 48 months, floored).
- MFN "best terms", CCD maturing on the round date, cash-out rounding mode, largest-remainder tie-break.

---

## C. Work allocation

| | M1 Shrayana (5 BRs + integration) | M2 Sreedev (4 BRs + loader) | M3 Sreya (4 BRs + reporting) |
| :--- | :--- | :--- | :--- |
| **BRs** | BR-01, 02, 03, 07, 12 | BR-04, 05, 06, 09 | BR-08, 10, 11, 13 |
| **Files** | `models`, `money`, `errors`, `register`, `rules/pricing`, `rules/circularity`, `engine`, `main` | `loader`, `rules/convertibles`, `rules/antidilution` | `rules/prorata`, `rules/vesting`, `rules/transfers`, `rounding`, `reporting`; also `data/sample/synthetic_*` |
| **Tests** | register, pricing, circularity (T07a, E7a, E7b), engine order (T12a), E2 | T04, T05, T06, T09, E1, E3, E5, E6, the 10 invalid-input tests | T08, E4, T10, T11, T13, output-diff harness, integration files |
| **Docs** | `architecture.md`, class diagram, README run section, `decision_log` (Sreya drafts it on Day 1; Shrayana owns it from Day 2) | `glossary.md`, register entries BR-04/05/06/09, `open_questions.md` | state diagram, `module_ownership.md`, demo script, sample-data README, design PDF assembly |
| **Integration duty** | Pulls `main` and runs the full suite after every merge and daily | Delivers `loader` by Day 4 and `convert_pass` by Day 7 | Delivers printable `reporting` by Day 6 |
| **Viva explainer** | Option-pool shuffle and circularity | SAFE/CCD conversion, MFN, anti-dilution | Pro-rata scale-back, vesting, ROFR, rounding |

Effort is balanced on purpose: M2 and M3 each have two medium rules (BR-04 and BR-05 for M2; BR-08 and BR-11 for M3), two small rules, and one support module of medium size (loader or reporting).

### Module "done" gates (so M2 and M3 finish on time)
A module is done only when its file is merged, its listed tests pass, and its register entry is written. A gate counts as passed only when all 9 steps of the "When you finish a part" checklist (Section Q.9) are done for that part. Tick the last column in Q.9 step 7.

| Member | Gate | By day | Done (Q.9) |
| :--- | :--- | :--- | :--- |
| M2 | `conversion_price` and T04a to d | 3 | [ ] |
| M2 | `loader.py` with validation, T06, `ccd_amount` and T05 | 5 | [ ] |
| M2 | `apply_mfn`, `convert_pass`, E1, E3, E6 | 8 | [ ] |
| M2 | `adjust_conversion_price`, T09, E5, invalid-input tests | 10 | [ ] |
| M3 | `largest_remainder` and T13 | 3 | [ ] |
| M3 | `print_cap_table`, `print_before_after` | 6 | [ ] |
| M3 | `prorata_allocations`, E4, T08c, `buyback_unvested` | 8 | [ ] |
| M3 | `offer_rofr`, `export_report`, T10, T11 | 10 | [ ] |

If a gate is missed: pair with the PR reviewer for 30 minutes the same day. The owner still writes the code (everyone is asked about their own modules in the viva). Two missed gates: tell the team chat and cut in this order: pro-rata remainder polish, ROFR detail, CLI niceties. Never drop a BR or an edge case.

**Bottleneck rules.** M1 commits `models.py` and `money.py` right after design approval (Day 3 morning); they are drafted in the design document on Day 2. Rules are pure functions with `Decimal` / `int` arguments so M2 and M3 can test without the engine. Each member reviews one PR from another every day (rotation: Q.5).

---

## D. Business rule register

Copy into `docs/business_rules.md` and the design PDF (each person edits only their own BR entries). Unspecified points are assumptions pending mentor confirmation.

| ID and name | Logic | Output | Validation and edge cases | Owner / tests |
| :--- | :--- | :--- | :--- | :--- |
| **BR-01 Fully diluted count** | FD = equity + CCPS × (original price / conversion price) + granted + ungranted + top-up. SAFEs/CCDs are added (as conversion shares) only if `SAFE_IN_PREMONEY` is true | FD and basic, integers | Flag false: convertibles never counted. Negative shares rejected | M1 • T01a to c |
| **BR-02 Price per share** | price = floor4(pre_money / pre_FD); investor shares = floor(investment / price) | Price (4 dp), shares, leftover cash | Reject pre_FD ≤ 0 or valuation ≤ 0 | M1 • T02a, b |
| **BR-03 Pool shuffle** | Smallest T with (U+T) / (F+T+S+N) ≥ p, N depends on T through price. Iterate T ← max(0, ceil(p × postFD(T) − U)) from 0 until stable; algebraic seed when S = 0 | Top-up T, post-money pool % | **E2**: if already met, T = 0. Reject p outside 0 to 100 | M1 • T03a, b, E2 |
| **BR-04 SAFE conversion** | cap_price = floor4(cap / pre-money FD); disc_price = floor4(round_price × (1 − d)); price = min of those present. MFN adopts best terms (lowest cap, highest discount) among later SAFEs before the round | Conversion price per SAFE | **E1**: equal prices, no error. **E3**: MFN adopts later lower cap. Neither cap nor discount: reject (assumption). Discount in [0, 1) | M2 • T04a to e, E1, E3 |
| **BR-05 CCD conversion** | amount = principal × (1 + rate × days/365); accrual stops at min(round date, issue + 10 years); then BR-04 formula | Conversion amount, price | **E6**: maturity = round date converts once, interest to that date. Rate 0 or unset: principal only | M2 • T05a, b, E6 |
| **BR-06 Conversion shares** | shares = floor(amount / conv price); fractional = amount / conv price − shares; cash-out = fractional × round price, to paise | Shares, cash-out in Rs | Fractional in [0, 1). Reported per convertible | M2 • T06a, b |
| **BR-07 Circularity** | S₀ = 0; price from cap / (F + T + S_k); S_{k+1} = floor shares; stop when S_{k+1} = S_k. Max 50 passes | Final counts, iteration count | **E7**: converges on pass 50 succeeds with count 50; needs pass 51 raises `ConvergenceError`, state unchanged | M1 • T07a, E7a, E7b |
| **BR-08 Pro-rata** | Rights_i = FD%_i × round size. If sum ≤ 30% of round, all exercise in full. If above: allocation_i = 30% × round × Rights_i / sum. Lead = round − total pro-rata | Allocation per investor, reduced lead | **E4**: exactly 30% means no scale-back (Decimal compare). Floor shares; remainders to largest rights | M3 • T08a, T08c, E4 |
| **BR-09 Anti-dilution** | Only if round price < CP1. Broad WA: CP2 = floor4(CP1 × (A+B) / (A+C)). `FULL_RATCHET`: CP2 = round price | New CP, as-converted count | **E5**: round price = CP1, no change. Never raise CP | M2 • T09a, b, E5 |
| **BR-10 Founder vesting** | vested = shares × min(months, 48) / 48 (monthly, floored, assumption); unvested bought at Rs 10 and cancelled; FD reduced | Cancelled shares, cash paid, new FD | Exit after 4 years: nothing. Exit before grant: reject | M3 • T10a, b |
| **BR-11 Transfers and ROFR** | Offer founder shares to investors pro-rata by holding at the offered price; unpurchased go to the third party | Final holdings, ROFR report | Seller must hold enough. Only founder transfers trigger ROFR. Zero acceptances ok | M3 • T11a, b |
| **BR-12 Event precedence** | Six fixed steps in `ROUND_STEPS`; steps 2 and 3 share one solve | State after round | Order asserted via recorded step log | M1 • T12a |
| **BR-13 Rounding** | pct = shares / total × 100; floor each to 4 dp; give missing 0.0001 units to largest remainders until sum = 100.0000 | Percent per holder | Ties break by holder ID (assumption). Empty table rejected | M3 • T13a, b |

**Mapping to the official assignment.** The assignment has 12 rules. BR-01 to BR-11 map one-to-one. Official rule 12 holds two requirements (round precedence, and 4-decimal largest-remainder rounding), registered here as BR-12 and BR-13. Nothing is removed.

*Note.* BR-03 lists T03b but the test table (Section H) has no T03b row. Shrayana hand-works one T03b case on Day 2 (ASSUMPTION); nobody invents expected values.

---

## E. 14-day execution plan

This is our own recovery schedule. Confirm the official checkpoints and final deadline on the thread on Day 1.

**Design-approval gate.** The brief says coding starts after the design is reviewed. On Day 1 reply on the original thread saying you are behind; send the package on Day 2 and ask for review within 24 hours and permission to code. Until approval, do only design docs, hand-worked examples (these become test expectations), synthetic data and empty scaffolding. No reply by Day 3 midday: one polite follow-up on the same thread, logged in the decision log.

| Day | Goal | M1 Shrayana | M2 Sreedev | M3 Sreya | Shared |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **1** | Unblock design | Repo, scaffold (no logic), thread reply, hand examples BR-01, 02, 03, 07 | `glossary.md` (practice PR), hand examples BR-04, 05, 06, 09 | Draft `module_ownership.md` (practice PR), hand examples BR-08, 10, 11, 13 | 90-min read-through of all 13 rules; practice PRs (Day 1 checklist) |
| **2** | Submit design | Class diagram, architecture, register BR-01, 02, 03, 07, 12, interface table | Register BR-04, 05, 06, 09 | State diagram, register BR-08, 10, 11, 13 | Merge docs, export PDF, send to mentor, ask for go-ahead |
| **3** | Core models (after approval) | `models`, `money` (`floor4`, `ceil_int`, `floor_int`), `errors`, `register` (`fd_shares`, `basic_shares`), T01 | `conversion_price` (cap, discount), T04a to d | `largest_remainder`, T13a, b | First PR merged. If no approval: keep hand examples |
| **4** | Load and print | `round_price`, T02, engine skeleton | `loader.py` (`load_company`, `load_events`, CSV/JSON, validation), `convert_one` (BR-06), T06 | `print_cap_table` basic and FD | Print a cap table from a synthetic file |
| **5** | Event dispatcher | `process_event` and handlers: incorporation, issue, grant, convertible issue, `pool_top_up event`, date ordering | `ccd_amount` (BR-05), T05, first invalid-input tests | `print_before_after`, `apply_transfer` (plain transfer) | Synthetic file → printed cap tables end to end |
| **6** | Simple priced round | `run_round` and `handle_priced_round` without convertibles (new investor gets CCPS series), `handle_transfer`, algebraic `pool_top_up` | `apply_mfn`, T04e, E1, E3 | `prorata_allocations` unscaled, T08a | Seed round on synthetic data |
| **7** | Pool shuffle | Iterative `pool_top_up`, T03, E2 | `convert_pass` delivered; SAFE conversion in round (SAFE not in pre-money) | `buyback_unvested`, T10a, b | PR review swap |
| **8** | Circularity | `rules/circularity.py` (`solve_pre_money`), joint solve, T07a, E7a, E7b | E6 and CCD edge tests; pair 30 min with M1 on the solve | Scale-back at 30%, E4, T08c | Gate check |
| **9** | Down round | Hook anti-dilution (step 6), down-round flow | `adjust_conversion_price`, `FULL_RATCHET`, T09, E5 | `offer_rofr`, T11a, b | Gate check |
| **10** | Pipeline and rounding | Explicit `ROUND_STEPS`, T12a | Review convertibles against register, remaining invalid-input tests | Rounding on all output, `build_report`, `export_report` | Full pipeline: seed, Series A, down round. Feature freeze |
| **11** | Integration | Full suite, fix engine bugs | Edge-case sweep E1, E3, E6, E7 | 15 to 30 event integration files, golden JSON, `docs/test_matrix.md` | Run official samples if arrived |
| **12** | Clean-env and viva | Fresh clone, `pytest -q`, README run section | Pair-explain M1's module | Pair-explain M2's module | Everyone also explains pool shuffle and circularity on paper |
| **13** | Docs | Architecture, decision log (10 to 20 lines) | Register and glossary final | Design PDF, README, demo script | Docs match code |
| **14** | Demo and submit | Record 5-minute demo | Mock viva (domain) | Mock viva (code changes) | Section K, reply "AI-060 – Final Submission" |

*Anything not complete by Day 10 is a warning sign: stop adding features and fix only failing rules and edge cases. Stretch goals start only after Day 12 and only if Section K is fully ticked.*

---

## F. Documentation

`design_document.md` order: scope and assumptions, glossary, business rule register, class diagram, state diagram, architecture and data flow, module ownership, test strategy, open questions. Export to PDF with any Markdown-to-PDF tool. Write the glossary (about 21 terms) in your own words.

### Class diagram (Mermaid)
*Names are conceptual: Shareholder = `Holder`, CapTable = `CompanyState`. The code uses the `models.py` names.*

```mermaid
classDiagram
    direction TB
    CapTableEngine ..> Event : consumes
    CapTableEngine ..> CapTable : mutates

    class CapTableEngine {
        +process_event(event)
        +run_round(term)
    }

    class Shareholder {
        +str id
        +str kind
        +bool has_prorata
    }

    class Event {
        +date date
        +str type
        +dict params
    }

    class CapTable {
        +fd_shares() int
        +basic_shares() int
        +ownership() dict
    }

    Shareholder "1" o-- "*" Security : holds

    class Security {
        <<abstract>>
        +str holder_id
    }

    Security <|-- EquityShare
    Security <|-- CCPS
    Security <|-- ESOPPool
    Security <|-- Convertible

    class EquityShare {
        +int shares
    }

    class CCPS {
        +str series
        +int shares
        +Decimal conversion_price
        +bool full_ratchet
    }

    class ESOPPool {
        +int granted
        +int ungranted
    }

    class Convertible {
        <<abstract>>
        +Decimal amount
        +date issue_date
        +Decimal cap
        +Decimal discount
    }

    Convertible <|-- SAFE
    Convertible <|-- CCD

    class SAFE {
        +bool mfn
    }

    class CCD {
        +Decimal interest_rate
        +date maturity_date
    }
```

### State diagram (Mermaid)
*A failure rolls back to the pre-round snapshot.*

```mermaid
stateDiagram-v2
    [*] --> Incorporated
    Incorporated --> Operating : issue, grant, transfer,\nconvertible, pool top-up
    Operating --> Operating : issue, grant, transfer,\nconvertible, pool top-up
    Operating --> RoundProcessing : priced round
    
    state RoundProcessing {
        [*] --> FounderBuyback
        FounderBuyback --> PoolTopUp
        PoolTopUp --> Conversion
        Conversion --> ProRataScaleBack
        ProRataScaleBack --> NewInvestorIssue
        NewInvestorIssue --> AntiDilution
        AntiDilution --> [*]
    }

    RoundProcessing --> Operating : round closed
    RoundProcessing --> RolledBack : ConvergenceError or\nInvalidInput
    RolledBack --> Operating : snapshot restored
```

### Decision log (10 to 20 one-liners)
*Entries marked ASSUMPTION are not in the official assignment; record a mentor answer only when it actually arrives.*
1. Python 3.10, `Decimal` only.
2. Pool top-up solved by iteration, seeded algebraically.
3. ASSUMPTION: pool top-up and SAFE conversion solved in one fixed-point loop; BR-12 order still reported.
4. ASSUMPTION: pass n counts when computed; 50 passes allowed, fail on 51.
5. ASSUMPTION: CCD simple interest, actual/365, to min(round date, 10-year maturity).
6. ASSUMPTION: CCD maturing on the round date converts once.
7. ASSUMPTION: MFN adopts lowest cap and highest discount among later SAFEs before the round.
8. Pro-rata of exactly 30% is not scaled back; only strictly above.
9. ASSUMPTION: vesting monthly over 48 months, floored.
10. ASSUMPTION: largest-remainder ties break by holder ID.
11. ASSUMPTION: SAFE with no cap and no discount is rejected at load.
12. Synthetic data is labelled and never presented as official.

---

## G. GitHub (rules only; commands are in Section Q)

**Branches:** `main` always works; short-lived `feature/<name>-<topic>` branches; merge by PR after one teammate reviews (squash and merge). Edit only your own files; changes to `models.py`, `money.py` go through M1.
1. Week 2: reply on the original 4 November thread with the repo link only.
2. Do not commit `.venv`, `__pycache__` or videos (put the demo link in the README).

---

## H. Testing

**One command:** `pytest -q` (`pytest.ini`: `pythonpath = src`, `testpaths = tests`). The expected values below are hand-derived and not yet run against code; if code and hand calculation disagree, find which is wrong before changing either, and log it. All are synthetic.

| ID | BR | Scenario | Expected |
| :--- | :--- | :--- | :--- |
| **T01a** | 01 | Equity 900,000; CCPS 100,000 at ratio 1; ESOP granted 20,000, ungranted 80,000 | FD 1,100,000; basic 900,000 |
| **T01b** | 01 | Same plus Rs 5,000,000 SAFE, flag false | FD stays 1,100,000 |
| **T01c** | 01 | Same, flag true | FD includes SAFE conversion shares |
| **T02a** | 02 | Pre-money Rs 100,000,000; FD 1,100,000 | 90.9090 (floored) |
| **T02b** | 02 | Rs 20,000,000 at 90.9090 | 220,000 shares |
| **T03a** | 03 | FD 1,000,000, ungranted 50,000, pre-money 90,000,000, invest 10,000,000, target 10% | Top-up 68,750; price 84.2105; investor 118,750; post FD 1,187,500; pool 10.0000% |
| **E2** | 03 | Same, ungranted 150,000 | Top-up 0 |
| **T04a** | 04 | SAFE 5,000,000, cap 50,000,000, discount 20%, FD 1,100,000, round price 90.9090 | Cap price 45.4545 wins over 72.7272; 110,000 shares |
| **T04b** | 04 | Same, cap 200,000,000 | Discount price 72.7272; 68,750 shares |
| **T04c/d**| 04 | Discount only / cap only | Uses the one present |
| **T04e** | 04 | MFN SAFE, later better SAFE | MFN adopts it |
| **E1** | 04 | FD 1,000,000, round price 100.0000, discount 20%, cap 80,000,000 | Both 80.0000; no error |
| **E3** | 04 | SAFE-1 MFN cap 100,000,000, SAFE-2 cap 60,000,000, FD 1,000,000, amount 5,000,000, round price 100.0000 | Price 60.0000; 83,333 shares; cash-out Rs 33.33 |
| **T05a** | 05 | CCD 10,000,000, 8%, 2025-01-01 to 2026-01-01 | Amount 10,800,000 |
| **T05b** | 05 | Issued 2010-01-01, round 2022-01-01 | Interest stops 2020-01-01 (3,652 days): about 18,004,383.56 |
| **E6** | 05 | Issued 2016-03-01, maturity and round 2026-03-01 | Converts once |
| **T06a** | 06 | 5,000,000 at 45.4545; round price 90.9090 | 110,000 shares; fractional about 0.11000011; cash-out Rs 10.00 |
| **T06b** | 06 | Exact division | Cash-out Rs 0.00 |
| **T07a** | 07 | SAFE 5,000,000, cap 50,000,000, F = 1,000,000, pre-money | Passes 100,000; 110,000; 111,000; 111,100; 111,110; 111,111; 111,111. 7 passes, S = 111,111 |
| **E7a** | 07 | Update function stabilising on pass 50 | Success, iterations 50 |
| **E7b** | 07 | Needs pass 51 | `ConvergenceError`, state unchanged |
| **T08a** | 08 | Round 20,000,000; X 10%, Y 5% | Both in full |
| **E4** | 08 | X 20%, Y 10% (exactly 30%) | No scale-back; lead 14,000,000 |
| **T08c** | 08 | X 25%, Y 15% | X 3,750,000; Y 2,250,000; lead 14,000,000 |
| **T09a** | 09 | CP1 100, A 1,000,000, money 10,000,000, round price 50 | CP2 91.6666 |
| **T09b** | 09 | Same, `FULL_RATCHET` | CP2 50.0000 |
| **E5** | 09 | Round price = CP1 | No change |
| **T10a** | 10 | Founder 400,000, start 2024-01-01, exit 2025-07-01 | Vested 150,000; buyback 250,000 for Rs 2,500,000 |
| **T10b** | 10 | Exit after 4 years | Nothing bought back |
| **T11a** | 11 | Founder sells 100,000 at Rs 50; X and Y hold 2:1 | Offered X 66,666; Y 33,333; rest to buyer |
| **T11b** | 11 | Y declines | Y's share and remainder go to buyer |
| **T12a** | 12 | Round with step log | Buyback, top-up, conversion, scale-back, new issue, anti-dilution |
| **T13a** | 13 | Three holders of 1 share | 33.3334, 33.3333, 33.3333; sum 100.0000 |
| **T13b** | 13 | 1,000 seeded random tables | Sum always 100.0000 |

**Invalid-input tests (10, all raise `InvalidInputError` with the event number):** Negative shares; unknown holder; discount above 1 or negative; cap 0; SAFE with neither cap nor discount; transfer of more than held; round before incorporation; pro-rata holder not in register; pool target above 100%; CCD maturity before issue.

**Integration:**
- `I01`: seed with SAFE and pool top-up.
- `I02`: Series A with CCD, pre-money SAFE and scale-back.
- `I03`: down round with anti-dilution.
- `I04`: founder buyback in a round.
- `E2E01`: synthetic 20-event file against a golden JSON reviewed by hand.
- `E2E02`: official sample company, created only when real files arrive.

---

## I. Demo and viva

### Demo (5 minutes, run only after the suite really passes; label data synthetic)
| Time | Show |
| :--- | :--- |
| 0:00 to 0:30 | Repo, README, one run command |
| 0:30 to 1:15 | Opening cap table (basic and FD) |
| 1:15 to 2:30 | Seed round: price, top-up, SAFE price/shares, cash-out, before/after |
| 2:30 to 3:30 | Series A with pre-money SAFE: iteration count, pro-rata scale-back |
| 3:30 to 4:15 | Down round: CP1 to CP2, full-ratchet variant |
| 4:15 to 5:00 | `pytest -q` output as it really is; who owns which module |

### Viva (15 minutes)
- **Minutes 0 to 4:** each member explains their topic end to end (see Section C); everyone must also be able to explain the pool shuffle and circularity on paper, since the brief asks for both.
- **Minutes 4 to 11:** questions on your own modules and the register.
- **Minutes 11 to 15:** one live code change, under two minutes. If you do not know, say what you would check; never bluff.

**Likely questions:** Why `Decimal` not `float`? Why is the pool top-up circular (0.8T = 0.1F − 0.9U in T03a)? Why take the minimum of cap and discount price? Why does the SAFE loop stop? What happens at exactly 30%, and at 30.0001%? Weighted average vs full ratchet? Why do unvested founder shares reduce FD? How do you guarantee the sum is 100.0000? Which assumptions did you make and where are they logged?

**Likely live changes:** Pro-rata threshold 30% to 25%; CCD rate configurable or compound; iteration cap 50 to 20; full ratchet for one series; vesting monthly to daily or 4 years to 3; cash-out floor to round-half-up; add post-money valuation to the report. Keep every such number a named constant (table in Section O) so each change is one line.

---

## J. Risks

| Risk | Prevention | Backup |
| :--- | :--- | :--- |
| Design approval arrives late | Send Day 2, follow up on the same thread | Keep doing worked examples, synthetic data, test specs |
| Rule ambiguity gives wrong numbers vs hidden outputs (40 marks) | Ask mentor Day 2, log assumptions | Make assumptions switchable constants |
| Circularity or pool shuffle overruns | Start Day 7, pair M1 and M2, injected update functions | Ship simple iteration with pass report |
| A member loses 1 to 2 days | Gates in Section C, daily PR swap, shared contracts | PR reviewer pairs for 30 minutes; owner still writes the code |
| Float or rounding bugs | `Decimal` rule; search for `float(` and bare `/` in review | |
| Cannot explain or change own code in viva (fail) | Day 12 pair-explaining, constants, mock viva Day 14 | |
| Similarity above 40% or unexplained generated code | Write your own code and names; use this plan for structure only | Refactor anything you cannot explain line by line |
| Docs drift from code | Day 13 cross-check | Cut docs scope, never correctness |

---

## K. Final checklist

*Tick only after checking on a fresh clone.*

- [ ] Checkpoint dates, deadline and language (Python) confirmed on the thread; design approved; open questions sent and answers logged
- [ ] Repo `AI-060-PS-141`, all members and mentor added, link sent on the thread, commits from all three
- [ ] BR-01 to BR-13 implemented and tested (BR-03 rounded up; BR-07 with 50-pass limit and failure report; BR-12 order test)
- [ ] E1 to E7 each have a named test
- [ ] All seven event types, including standalone pool top-up; events processed in date order
- [ ] Basic and FD cap tables and before/after ownership printed; CSV or JSON input; clear errors on bad input; no `float`
- [ ] Official sample data run against official expected output once released
- [ ] README (install, run, test), design PDF with register and ownership, diagrams and docs match code, decision log
- [ ] `pytest -q` passes from a clean clone; 5-minute demo link in README
- [ ] Final reply on the original thread, subject "AI-060 – Final Submission"
- [ ] All three attend viva; each explains and modifies own modules live; mock viva done
- [ ] Optional: liquidation waterfall, secondary sale with stamp duty

---

## L. Input schema

**Rules.** The loader (`loader.py`, Sreedev) is the only module that reads files. It returns `CompanyState` and `[Event]`; no other module opens a file. The official file formats arrive in Week 2, so every column or field name is kept in ONE mapping at the top of `loader.py` (ASSUMPTION: a dict named `COLUMN_MAP`); changing format means editing that mapping only. All values are read as text and converted: money and ratios with `Decimal(text)`, share counts with `int`, dates as ISO `YYYY-MM-DD`, booleans as `true` / `false`. JSON is read with `json.loads(text, parse_float=Decimal)` so no float is ever created. Event number in error messages = 1-based position in the file (ASSUMPTION). Sample files (synthetic, Sreya): `data/sample/synthetic_cap_table.csv`, `synthetic_events.csv`, `synthetic_events.json`.

### 1. Opening cap table (CSV)
One row per position. A JSON version is a list under the key `"positions"` with the same names as keys (ASSUMPTION). Convertibles are never in this file; they arrive as `convertible_issue` events (ASSUMPTION).

| Column | Meaning |
| :--- | :--- |
| `holder_id` | Unique ID, e.g. `F1` |
| `holder_name` | Display name |
| `holder_kind` | `founder`, `investor`, `employee` or `pool` |
| `security` | `equity`, `ccps`, `esop_granted` or `esop_ungranted` |
| `series` | CCPS series name; blank otherwise |
| `shares` | Whole number |
| `original_price` | Rs per share (CCPS only) |
| `conversion_price` | Rs, 4 dp (CCPS only) |
| `full_ratchet` | `true` / `false` (CCPS only) |
| `has_prorata` | `true` / `false` |
| `vesting_start` | ISO date (founders only) |

```csv
holder_id,holder_name,holder_kind,security,series,shares,original_price,conversion_price,full_ratchet,has_prorata,vesting_start
F1,Asha Rao (synthetic),founder,equity,,,900000,,,,false,2024-01-01
```

### 2. Event file
Events are sorted by date (stable) by the engine. Only the columns needed by an event type are filled (Section M lists them); the rest stay blank.

CSV columns (one header row):
```csv
date,type,holder_id,counterparty_id,security,series,shares,price,amount,convertible_type,cap,discount,mfn,interest_rate,maturity_date,pre_money,investment,pool_target_pct,safe_in_premoney,full_ratchet,ccd_interest_rate,lead_investor_id,prorata_cap_pct,founder_exit_id,founder_exit_date,rofr_declines
2026-03-01,priced_round,,,A,,,,,,,,,90000000,10000000,10,false,false,,INV1,30,,,
```

JSON: `{"events": [ {"date": ..., "type": ..., "params": {...}} ]}`. The `params` keys are the same names as the CSV columns, so the same event looks like this (values as strings; unused keys left out):
```json
{
  "events": [
    {
      "date": "2026-03-01",
      "type": "priced_round",
      "params": {
        "series": "A",
        "pre_money": "90000000",
        "investment": "10000000",
        "pool_target_pct": "10",
        "safe_in_premoney": "false",
        "full_ratchet": "false",
        "lead_investor_id": "INV1",
        "prorata_cap_pct": "30"
      }
    }
  ]
}
```

**Event type names (exactly 7, lower case):** `incorporation`, `share_issue`, `transfer`, `esop_grant`, `convertible_issue`, `priced_round`, `pool_top_up`. Any other name raises `InvalidInputError`.

### 3. Term-sheet fields (inside a `priced_round` event; loaded into `TermSheet`)

| Field | Type and unit | If blank | Example (synthetic) |
| :--- | :--- | :--- | :--- |
| `pre_money` | `Decimal`, Rs | required | `90000000` |
| `investment` | `Decimal`, Rs (the round size) | required | `10000000` |
| `pool_target_pct` | `Decimal`, percent 0 to 100 | no top-up (ASSUMPTION) | `10` |
| `safe_in_premoney` | `bool` | `false` | `false` |
| `full_ratchet` | `bool`; applies to anti-dilution in this round | `false` | `false` |
| `ccd_interest_rate` | `Decimal` fraction (0.08 = 8%); used for a CCD whose own `interest_rate` is blank (ASSUMPTION) | each CCD's own rate; if both blank, principal only (BR-05) | `0.08` |
| `lead_investor_id` | holder ID; gets round minus pro-rata (BR-08) | required | `INV1` |
| `prorata_cap_pct` | `Decimal`, percent | 30 (constant `PRORATA_CAP_PCT`) | `30` |

Units follow the BR register: percent fields in percent (10 means 10%), discounts and interest rates as fractions (0.2 means 20%).

---

## M. Event behaviour

`process_event(state, event)` (`engine.py`, M1) looks up the handler for `event.type`. A round is wrapped in the BEFORE snapshot; any `CapTableError` restores the snapshot and is re-raised with the event number.

| Event | Required fields | What changes in the company state | Handler (file → function) |
| :--- | :--- | :--- | :--- |
| `incorporation` | `date` | Sets `state.incorporated_on = date`. Must be the first event; any event dated earlier raises `InvalidInputError` | `engine.py` → `handle_incorporation` |
| `share_issue` | `date`, `holder_id`, `security` (`equity` or `ccps`), `shares`, `price`; `series` if `ccps` | Adds `shares` to the holder's position (new holder gets kind `investor`, name = ID; ASSUMPTION). CCPS: original and conversion price = `price`. `shares` must be a positive integer | `engine.py` → `handle_share_issue` |
| `transfer` | `date`, `holder_id` (seller), `counterparty_id` (buyer), `shares`, `price`; optional `rofr_declines` (holder IDs separated by `;`, default: everyone accepts; ASSUMPTION) | Moves equity shares seller → buyer. **Founder seller:** `offer_rofr` first; investors buy their allocation at `price`, unpurchased go to the buyer (BR-11). Other sellers: plain move. Seller holding less than `shares` raises `InvalidInputError` | `engine.py` → `handle_transfer` → `rules/transfers.py` → `offer_rofr`, `apply_transfer` |
| `esop_grant` | `date`, `holder_id` (employee), `shares` | `ungranted -= shares`; employee's `granted += shares`. FD unchanged. More than ungranted raises `InsufficientSharesError` | `engine.py` → `handle_esop_grant` |
| `convertible_issue` | `date`, `holder_id`, `convertible_type` (`safe` or `ccd`), `amount`, and `cap` and/or `discount`. SAFE: optional `mfn` (default `false`). CCD: `maturity_date`, optional `interest_rate` | Appends a `Convertible` (issue date = event date) to `state.convertibles`. No shares yet; FD unchanged (BR-01) until a round converts it | `engine.py` → `handle_convertible_issue` (validation in `loader.py`) |
| `priced_round` | `date`, `series`, `pre_money`, `investment`, `lead_investor_id`; optional: `pool_target_pct`, `safe_in_premoney`, `full_ratchet`, `ccd_interest_rate`, `prorata_cap_pct`, `founder_exit_id` + `founder_exit_date` | Runs the BR-12 pipeline (below). Creates CCPS series `series`. Returns a `RoundResult` | `engine.py` → `handle_priced_round` → `run_round` |
| `pool_top_up` | `date`, `shares` | `ungranted += shares` (explicit number, no price involved; ASSUMPTION). Must be positive | `engine.py` → `handle_pool_top_up` |

### `run_round` steps (the `ROUND_STEPS` list, each step written to the step log):
| # | Step | Does | Function |
| :-: | :--- | :--- | :--- |
| 1 | `founder_buyback` | If `founder_exit_id` is given: cancel unvested founder shares at Rs 10 | `buyback_unvested` (M3) |
| 2+3 | `pool_top_up` + `convert_convertibles` | One fixed-point loop: top-up, price and conversion shares until stable (max 50 passes) | `pool_top_up` (M1), `solve_pre_money` (M1), `convert_pass` (M2) |
| 4 | `prorata_scale_back` | Pro-rata rights, scale back above 30% of round | `prorata_allocations` (M3) |
| 5 | `issue_new_investor` | Issues the new CCPS series to the lead and pro-rata holders at the round price | `round_price` (M1) |
| 6 | `anti_dilution` | For each earlier series with round price < CP1: new CP (broad WA, or round price if full ratchet) | `adjust_conversion_price` (M2) |

---

## N. Output schema (owner: Sreya, `reporting.py`)

### Console rules
One block per event. Header line: `=== Event <n> | <date> | <type> ===` and, for sample files, `(SYNTHETIC DATA)`. Rows sorted by `holder_id`. Shares: thousands separators, right-aligned. Percent: exactly 4 decimals, right-aligned, made with `largest_remainder` (BR-13), so each percent column ends with a TOTAL row of `100.0000`. Money: `Rs 1,234.56` (2 dp). Basic % = equity shares only (T01a: basic 900,000). The example is synthetic and uses the numbers of test T03a.

```
=== Event 3 | 2026-03-01 | priced_round (SYNTHETIC DATA) ===
BASIC CAP TABLE (after)
Holder    Security          Shares       Basic %
F1        equity           900,000      100.0000
TOTAL                      900,000      100.0000

FULLY DILUTED CAP TABLE (after)
Holder    Security          Shares          FD %
E1        esop_granted      50,000        4.2105
F1        equity           900,000       75.7895
INV1      ccps A           118,750       10.0000
POOL      esop_ungranted   118,750       10.0000
TOTAL                    1,187,500      100.0000

OWNERSHIP BEFORE / AFTER (FD %)
Holder    Before %     After %      Change
E1          5.0000      4.2105     -0.7895
F1         90.0000     75.7895    -14.2105
INV1        0.0000     10.0000    +10.0000
POOL        5.0000     10.0000     +5.0000
TOTAL     100.0000    100.0000      0.0000
```

After the tables the round summary prints one line each: price per share; pool top-up; circularity passes; per convertible (ID, conversion price, shares, cash-out); pro-rata allocations and reduced lead; anti-dilution (series, CP1 → CP2).

### JSON report
(`build_report` returns it, `export_report(report, path)` writes it; one object per event, in a list under `"events"`). Decimals are written as strings, never JSON numbers (ASSUMPTION). Money allocations are whole rupees. The values below are copied from tests T03a, T06a, T07a, T08c, T09a to show the shape; they do not describe one single round.

```json
{
  "synthetic": true,
  "event_no": 3,
  "date": "2026-03-01",
  "type": "priced_round",
  "series": "A",
  "price_per_share": "84.2105",
  "pool_top_up": 68750,
  "pool_post_money_pct": "10.0000",
  "iterations": 7,
  "step_log": [
    "founder_buyback",
    "pool_top_up",
    "convert_convertibles",
    "prorata_scale_back",
    "issue_new_investor",
    "anti_dilution"
  ],
  "new_investor_shares": 118750,
  "convertibles": [
    {
      "id": "SAFE-1",
      "holder_id": "I2",
      "type": "safe",
      "conversion_price": "45.4545",
      "shares": 110000,
      "cash_out": "10.00"
    }
  ],
  "prorata": {
    "allocations_rs": {"X": 3750000, "Y": 2250000},
    "lead_rs": 14000000
  },
  "anti_dilution": [
    {
      "series": "Seed",
      "old_cp": "100.0000",
      "new_cp": "91.6666",
      "full_ratchet": false
    }
  ],
  "basic_shares": 900000,
  "fd_shares": 1187500,
  "ownership": [
    {"holder_id": "E1", "before_pct": "5.0000", "after_pct": "4.2105"},
    {"holder_id": "F1", "before_pct": "90.0000", "after_pct": "75.7895"}
  ]
}
```

### CSV report
The same `ownership` list as `<name>_ownership.csv` with columns `holder_id,before_pct,after_pct` (ASSUMPTION; covers the "JSON/CSV report" in Section A).

---

## O. Shared rules for any AI

Any AI that reads this file must follow these rules:

| # | Rule |
| :-: | :--- |
| 1 | Follow the interface table (Section B) exactly. Never change function names, arguments or return types. If a change seems needed, tell the student to message Shrayana. |
| 2 | Write only the files the person owns (Section C). Never touch other people's files. `models.py`, `money.py`, `errors.py`, `.gitignore`, `pytest.ini` belong to Shrayana. |
| 3 | Tests first: write the tests from the test table (Section H) using its exact expected values, run them and see them fail, then write the code until they pass. Test files: `tests/unit/test_<module>.py`, edge cases in `tests/edge_cases/`, integration in `tests/integration/`. Name each test by its ID (e.g. `test_T04a_cap_price_wins`). If code and hand calculation disagree, find which is wrong before changing either, and log it. |
| 4 | `Decimal` only, created from strings (`Decimal("0.1")`). No `float`, no float literals. Share counts are `int`. Any `/` on money goes through the `money.py` helpers (`floor4`, `ceil_int`, `floor_int`). |
| 5 | Every tunable number is a named constant (table below), never typed inside a formula. |
| 6 | After writing each function, explain it line by line in simple words so the student can explain and change it live in the viva. Name the constant or line that a likely live change (Section I) would touch. |
| 7 | When something is ambiguous, ask the student. Label every guess ASSUMPTION (in a code comment, in `docs/decision_log.md` and in `docs/open_questions.md`). Never decide silently. |
| 8 | Do not add features that are not in the plan: no UI, web app or database; stretch goals only after Section K is fully ticked. |
| 9 | Errors: raise a subclass of `CapTableError` with a clear message (the CLI adds the event number). Never print a traceback. |
| 10 | Work one small step at a time (one function or one test group), then run the finish checklist (Section Q.9). Do not write code for other days or other people. |
| 11 | Sample data is labelled synthetic and named `synthetic_*`. Never invent official data or official expected outputs. |
| 12 | Keep the code simple enough that the student can explain every line (risk "unexplained generated code", Section J). If the student cannot explain a line, simplify it. |
| 13 | Do not write the engine or any code the person is not asked for today. |

### Named constants (all in `models.py`, owner M1; ASSUMPTION for the exact names)

| Constant | Value | Used by |
| :--- | :--- | :--- |
| `PRORATA_CAP_PCT` | `Decimal("30")` | BR-08 threshold; default of `TermSheet.prorata_cap_pct` |
| `DEFAULT_CCD_RATE` | `Decimal("0.08")` | Rate used in synthetic samples and T05a only. A blank rate is NOT replaced by it (BR-05: unset means principal only) |
| `MAX_PASSES` | `50` | BR-07 iteration limit |
| `VESTING_MONTHS` | `48` | BR-10 |
| `FACE_VALUE` | `Decimal("10")` | BR-10 buyback price, Rs 10 |
| `DAYS_IN_YEAR` | `365` | BR-05 day count |
| `CCD_MAX_YEARS` | `10` | BR-05 accrual cap |
| `PRICE_DP`, `PCT_DP` | `4`, `4` | BR-02, BR-04, BR-09, BR-13 |
| `DECIMAL_PRECISION` | `28` | `getcontext().prec` |

---

## P. How to use this file with an AI

Each person pastes ONE prompt below into a new AI chat and attaches (1) this file and (2) the official problem statement.

### Shrayana (M1, lead)
```
You are my coding mentor for team project AI-060 PS-141 (Startup Cap Table and Dilution Engine). I am Shrayana, M1 and team lead.
1. First read the attached plan (docs/recovery_plan.md) and the attached official problem statement completely. If either is missing, tell me and wait.
2. Ask me which day (1 to 14) we are on.
3. Then tell me what to do TODAY from the day-by-day table (Section E), my column only (M1 Shrayana).
4. Work one small step at a time: one function or one test group. Wait for me to say "done" before the next step.
My BRs: BR-01, 02, 03, 07, 12.
My files (src/cap_table/): models.py, money.py, errors.py, register.py, rules/pricing.py, rules/circularity.py, engine.py, main.py.
My tests: register (T01a-c), pricing (T02a-b), pool/circularity (T03a, T03b, E2, T07a, E7a, E7b), engine order (T12a).
My docs: architecture.md, class diagram, README run section, decision_log.md.
5. Follow Section O (shared rules: tests first, Decimal only, named constants, explain line by line, label ASSUMPTION, ask me when unsure) and Section Q (Git workflow). I do the lead duties in Q.8.
6. When I finish a part, walk me through the checklist in Q.9 one step at a time and give the exact Git commands.
Do not write other people's files and do not add features that are not in the plan.
```

### Sreedev (M2)
```
You are my coding mentor for team project AI-060 PS-141 (Startup Cap Table and Dilution Engine). I am Sreedev, M2. I am new to Git: explain every Git command in one line.
1. First read the attached plan (docs/recovery_plan.md) and the attached official problem statement completely. If either is missing, tell me and wait.
2. Ask me which day (1 to 14) we are on.
3. Then tell me what to do TODAY from the day-by-day table (Section E), my column only (M2 Sreedev).
4. Work one small step at a time: one function or one test group. Wait for me to say "done" before the next step.
My BRs: BR-04, 05, 06, 09.
My files (src/cap_table/): loader.py, rules/convertibles.py, rules/antidilution.py.
My tests: T04a-e, T05a-b, T06a-b, T09a-b, E1, E3, E5, E6, the 10 invalid-input tests.
My docs: glossary.md, register entries BR-04/05/06/09, open_questions.md.
5. Follow Section O (shared rules: tests first, Decimal only, named constants, explain line by line, label ASSUMPTION, ask me when unsure) and Section Q (Git workflow, my branches look like feature/sreedev-<topic>; my PRs are reviewed by Shrayana).
6. When I finish a part, walk me through the checklist in Q.9 one step at a time and give the exact Git commands.
Do not write other people's files and do not add features that are not in the plan.
```

### Sreya (M3)
```
You are my coding mentor for team project AI-060 PS-141 (Startup Cap Table and Dilution Engine). I am Sreya, M3. I am new to Git: explain every Git command in one line.
1. First read the attached plan (docs/recovery_plan.md) and the attached official problem statement completely. If either is missing, tell me and wait.
2. Ask me which day (1 to 14) we are on.
3. Then tell me what to do TODAY from the day-by-day table (Section E), my column only (M3 Sreya).
4. Work one small step at a time: one function or one test group. Wait for me to say "done" before the next step.
My BRs: BR-08, 10, 11, 13.
My files (src/cap_table/): rules/prorata.py, rules/vesting.py, rules/transfers.py, rounding.py, reporting.py; also data/sample/synthetic_* files.
My tests: T08a, T08c, E4, T10a-b, T11a-b, T13a-b, the output-diff harness, and the integration files.
My docs: state diagram, module_ownership.md, demo script, sample-data README, design PDF assembly.
5. Follow Section O (shared rules: tests first, Decimal only, named constants, explain line by line, label ASSUMPTION, ask me when unsure) and Section Q (Git workflow, my branches look like feature/sreya-<topic>; my PRs are reviewed by Sreedev).
6. When I finish a part, walk me through the checklist in Q.9 one step at a time and give the exact Git commands.
Do not write other people's files and do not add features that are not in the plan.
```

---

## Q. Git workflow and "When you finish a part" checklist

Everyone already has a GitHub account and Git installed. Run commands in a terminal inside the project folder. Replace `<...>` with your own text.

### Q.1 One-time setup (everyone)
```bash
git config --global user.name "Your Name"
git config --global user.email "your-github-email@example.com"
git clone https://github.com/<shrayana-username>/AI-060-PS-141.git
cd AI-060-PS-141
python -m venv .venv
```

Activate the virtual environment, then install pytest:
- **Windows:** `.venv\Scripts\activate`
- **Mac / Linux:** `source .venv/bin/activate`

```bash
pip install pytest
```

*You must accept the GitHub invitation (email or GitHub notifications) before you can clone or push to the private repo.*

### Q.2 Shrayana's one-time setup
| # | Step |
| :-: | :--- |
| 1 | On github.com: New repository, name exactly `AI-060-PS-141`, Private, add a README and the Python `.gitignore` template |
| 2 | Settings → Collaborators → Add people: Sreedev, Sreya and the mentor (ask on the thread if no username was given) |
| 3 | Clone it (Q.1), create the folders of the Section B tree. Put an empty file named `.gitkeep` in every empty folder, and an empty `__init__.py` in `src/cap_table` and `src/cap_table/rules`. Add `requirements.txt` (the single line `pytest`), `pytest.ini` (`pythonpath = src`, `testpaths = tests`) and this plan as `docs/recovery_plan.md` |
| 4 | Check `.gitignore` contains `.venv/` , `__pycache__/` and `.pytest_cache/` |
| 5 | `git status`, then `git add README.md .gitignore requirements.txt pytest.ini docs src tests data demo`, then `git commit -m "Add folder scaffold, no logic"`, then `git push origin main` (the one time a push goes straight to main) |
| 6 | Message the group: "Repo is ready, link: ..., please accept the invite and do setup Q.1" |

### Q.3 Every session (before and while you code)
```bash
git checkout main
git pull
git checkout -b feature/<name>-<topic>
```

Branch example: `feature/sreedev-safe-conversion`. Edit ONLY your own files. If your branch lives longer than a day, bring in new work with `git checkout main`, `git pull`, `git checkout feature/<name>-<topic>`, `git merge main`. When a part is ready:
```bash
pytest -q
git status
git add <file1> <file2>
git commit -m "<what> (BR-xx)"
git push -u origin feature/<name>-<topic>
```
*Never use `git add .`. Always name the files. Example commit message: `Add SAFE conversion price (BR-04)`.*

### Q.4 Open a pull request (on the GitHub website)
1. Open the repo on github.com, Click the yellow banner **Compare & pull request** (or Pull requests → New pull request: base `main`, compare your branch)
2. Title: what you did with the BR ID, e.g. `Add SAFE conversion price (BR-04)`
3. Description: paste the template below and fill it in:
```
What: <one line>
BR IDs: BR-04
Tests covered: T04a, T04b, T04c/d (pytest -q: all pass)
Files changed: <list>
Assumptions: <none or list>
```
4. Reviewers (right side): choose your reviewer from the rotation in Q.5
5. Click **Create pull request**

### Q.5 Review
| Author | Reviewer |
| :--- | :--- |
| Sreya | Sreedev |
| Sreedev | Shrayana |
| Shrayana | Sreya |

Reviewer checks:
1. Only the owner's files changed (Files changed tab)
2. Tests pass (run them: `git fetch origin`, `git checkout feature/<name>-<topic>`, `pytest -q`, then `git checkout main`)
3. `Decimal` is used
4. No `float` anywhere
5. Matches the interface table (names, arguments, returns)

Then on GitHub: **Review changes** → **Approve** → **Submit review**. Or choose **Request changes** and write a comment on the line (hover the line, click the blue +). The author fixes it locally, then `git add <file>`, `git commit -m "fix"`, `git push`: the PR updates by itself. You cannot approve your own PR.

### Q.6 After approval: merge
1. On the PR page, the author clicks **Squash and merge**, then **Confirm squash and merge**
2. Click **Delete branch**
3. Locally:
```bash
git checkout main
git pull
```

### Q.7 Fix a merge conflict
1. Open the file named in the message. Find the markers `<<<<<<<`, `=======`, `>>>>>>>`.
2. Keep the correct lines (sometimes both) and delete the three marker lines.
3. `git add <file>`
4. `git commit` (accept the default message)
5. `pytest -q`
6. `git push`

### Q.8 Shrayana's lead duties
| # | Duty |
| :-: | :--- |
| 1 | Commit `models.py`, `money.py`, `errors.py` first (Day 3 morning), through a PR reviewed by Sreya |
| 2 | After every merge: `git checkout main`, `git pull`, `pytest -q`. If red, tell the group at once |
| 3 | Check that all three commit regularly (GitHub → Insights → Contributors, or `git log --oneline`) |
| 4 | Changes to shared files (`models.py`, `money.py`, `errors.py`, `.gitignore`, `pytest.ini`) go through her; others ask in the chat |

### Q.9 When you finish a part
*A "part" = one gate row in Section C, or one function/test group of your day's task.*

| # | Step | Done when |
| :-: | :--- | :--- |
| 1 | All tests for that part pass | `pytest -q` shows 0 failed and every test ID of the part exists |
| 2 | No float and no hard-coded numbers | No `float(`, no bare `/` on money; every tunable number is a constant (Section O) |
| 3 | The BR register entry is written | Your BR entry is in `docs/business_rules.md` (only your own BRs) |
| 4 | Commit and push | `git add <files>`, `git commit -m "<what> (BR-xx)"`, `git push -u origin feature/<name>-<topic>` |
| 5 | Open the PR with the BR IDs | Q.4 |
| 6 | The reviewer approves and merges | Q.5 and Q.6 |
| 7 | Tick the boxes | Your gate row in Section C; a Section K item only if it is now true on a fresh clone. Make the tick on your next branch so it goes in with your next PR |
| 8 | Post a one-line message in the group chat | "Merged: (BR-xx). Next person can now use from ." |
| 9 | Pull `main` before the next task | `git checkout main`, `git pull` |

### Q.10 Common problems
*Never delete the project folder and never use force push (`git push --force`). When unsure, stop and ask the group.*

| Problem | What to do |
| :--- | :--- |
| Push rejected ("fetch first" / "non-fast-forward") | Someone changed the branch. `git pull`, fix conflicts if any (Q.7), `pytest -q`, `git push` |
| Permission denied / 403 on clone or push | You have not accepted the collaborator invitation, or the URL is wrong. Ask Shrayana |
| Committed on `main` by mistake (not pushed) | `git status` first (commit or save other edits). Then `git checkout -b feature/<name>-<topic>` (keeps your commit on the new branch), `git checkout main`, `git reset --hard origin/main`. If it was already pushed: stop and tell the group |
| Wrong file added | Before commit: `git restore --staged <file>`. After commit, before push: `git reset --soft HEAD~1`, `git restore --staged <file>`, commit again. After push: tell your reviewer; remove it with `git rm --cached <file>` and a new commit |
| `.venv` or `__pycache__` shows in `git status` | Do not add it. Ask Shrayana to fix `.gitignore`. If staged: `git restore --staged .venv` |
| `ModuleNotFoundError: cap_table` | The venv is not active or you are not in the repo folder. Activate it (Q.1) and run `pytest -q` from `AI-060-PS-141/` |
| Stuck or confusing Git message | Do not delete the folder, do not force push, do not run commands you do not understand. Copy the exact message into the group chat (and to your AI) |

---

## Day 1 checklist (for beginners)

1. All three (15 min): confirm free hours, confirm the Section C split, pick standup time and chat.
2. Shrayana (15 min): reply on the original thread, not a new email. Text: "We are Team AI-060 (PS-141). We started late and will send our design package by tomorrow evening. Could you confirm (a) checkpoint dates and final deadline, (b) when sample data arrives, (c) that we may start coding as soon as you approve the design, ideally within 24 hours, and (d) that Python is accepted as our language? We assumed: pool target uses post-money FD including conversion shares; `SAFE_IN_PREMONEY` passes count when computed, limit 50; pro-rata % on pre-round FD; vesting monthly over 48 months; CCD interest actual/365; a SAFE with neither cap nor discount is rejected. Please correct any of these."
3. Shrayana (20 min): create the repo and push the scaffold (Q.2), message the group. Everyone then does the one-time setup (Q.1).
4. All three (90 min): read BR-01 to BR-13 aloud, three each, and work each worked example by hand. Do not skip BR-03 and BR-07. Doubts go in `docs/open_questions.md`.
5. Split writing: Shrayana scaffolds folders (no logic), `.gitignore`, `requirements.txt`, `pytest.ini`, README stub, architecture outline. Sreedev writes `glossary.md` and register entries BR-04/05/06/09. Sreya writes `module_ownership.md`, `decision_log.md` (12 entries above), register entries BR-08/10/11/13 and `data/sample/README.md` (all synthetic).
6. Practice pull request (the real workflow, with docs instead of code). Each person makes a branch (Q.3), adds one file, opens a PR (Q.4), gets it reviewed (Q.5) and merged (Q.6). On Day 1 `pytest -q` prints "no tests ran": that is fine.

| Author | Branch | File | Reviewer |
| :--- | :--- | :--- | :--- |
| Sreedev | `feature/sreedev-glossary` | `docs/glossary.md` | Shrayana |
| Sreya | `feature/sreya-module-ownership` | `docs/module_ownership.md` | Sreedev |
| Shrayana (optional) | `feature/shrayana-architecture-outline` | `docs/architecture.md` | Sreya |

The other Day 1 files in step 5 go in later PRs the same way (one small PR per file group). Everyone reviews one PR and has one PR reviewed.
7. End check: every BR has an owner, everyone knows Day 2, `open_questions.md` is queued, three practice PRs are merged and everyone has done one review.

*Do not on Day 1: write rule code, build a UI, start stretch goals.*
