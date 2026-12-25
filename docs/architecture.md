# Round processing

```mermaid
flowchart LR
  Demo[Synthetic events] --> CLI
  Loader[Team loader] --> CLI
  CLI --> Event[Event dispatch]
  Event --> Copy[Working copy]
  Copy --> Round[Round steps]
  Round --> Solver[Price and share iteration]
  Solver --> Round
  Round --> Check[Validate register]
  Check --> Commit[Replace state on success]
```

The CLI keeps input order for events on the same date. Each event runs on a copy. A failed event leaves earlier successful events intact. Direct calls to run_round also work on a copy. RoundResult records the price, counts, unspent cash, iteration count and step log.

## Model relationships

```mermaid
classDiagram
  CompanyState "1" *-- "*" Position
  Position "*" --> "0..1" CCPSSeries
  CompanyState "1" *-- "*" Holder
  CompanyState "1" *-- "*" Convertible
  CompanyState --> RoundResult
  Event --> TermSheet : priced round
```

## Pending integrations

The loader must supply typed Event parameters, including dates, Decimal prices and integer counts. The CLI calls print_before_after for file input. Neither file module is implemented in this branch.

The solver accepts update_fn(pricing_fd, price) returning a total conversion share count. The round adapter expects convert_pass to return one mapping per instrument, in order, with integer shares. The adapter posts those shares in the new series. Instrument cash-out, MFN and interest handling require confirmation with the conversion module owner.

Pro-rata and first refusal adapters expect holder IDs mapped to whole shares. Vesting and transfer handlers mutate the supplied copy. Anti-dilution returns a new conversion price. These integrations require team testing before use with real data.
