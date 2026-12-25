# AI-060-PS-141
Build the back-end engine a startup's finance team or a cap-table platform uses to maintain the shareholding register across founders, ESOP pool and investors, model priced rounds, convert SAFEs and CCDs with valuation caps and discounts, top up the ESOP pool and honour pro-rata rights. Command-file driven; no UI.

## Run the synthetic round

Use Python 3.10 or later from the repository root. No third-party packages are required for the demo.

```sh
cd src
python -m cap_table.main --demo
cd ..
```

The fixture starts with 950,000 ordinary shares and 50,000 reserved options. A Rs 10 million investment at a Rs 90 million pre-money valuation targets a 10% ungranted pool. Expect 68,750 extra options, 118,750 new investor shares at Rs 84.2105 and 1,187,500 fully diluted shares.

## Verify the build

```sh
python -m pip install -r requirements.txt
python -m pytest -q
```

This development build covers the register, price calculation, pool and conversion iteration, and event orchestration. The demo uses in-memory events. File input, reports and specialist rules depend on pending team modules. A missing integration stops the affected operation. See [architecture](docs/architecture.md) and [open questions](docs/open_questions.md).
