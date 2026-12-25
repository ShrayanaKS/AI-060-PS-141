# Financial Engine · AI-060-PS-141

A Python cap table engine for modeling how a funding round changes ownership. The working demo calculates the share price, expands the employee option pool and issues investor shares. It uses synthetic data and requires no external services.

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

## License

Released under the [MIT License](LICENSE). Include the copyright and permission notice when distributing copies or substantial portions of the software.

## Follow the numbers

The option pool includes shares reserved for future grants. In this example the target is **10% of all fully diluted shares after the investment**. Expanding the reserve also changes the price, so the engine recalculates the issue until the counts settle.

| Synthetic holding | Before | After |
|---|---:|---:|
| Founder equity | 950,000 | 950,000 |
| Ungranted options | 50,000 | 118,750 |
| New investor, equity equivalent | 0 | 118,750 |
| **Fully diluted total** | **1,000,000** | **1,187,500** |

The reserve reaches 118,750 / 1,187,500 = **10%**. The founder still has 950,000 shares, with ownership falling from 95% to 80% on a fully diluted basis.

```mermaid
flowchart LR
    A[Starting register] --> B[Propose pool increase]
    B --> C[Calculate share price]
    C --> D[Count new shares]
    D --> E{Counts stable?}
    E -->|Recalculate| B
    E -->|Yes| F[Validate and commit]
    E -->|Pass limit reached| G[Keep previous register]
```

To check the price, divide Rs 90,000,000 by 1,068,750 pre-investment shares including the extra options. Rounding down to four decimal places gives Rs 84.2105. At that price, Rs 10,000,000 buys 118,750 whole shares and leaves Rs 3.1250 unspent.

See the [worked examples](docs/synthetic_m1_examples.md), [register walkthrough](docs/register_walkthrough.md) and [architecture diagram](docs/architecture.md). Use synthetic inputs for evaluation. The current build has pending integrations and has not been validated for live financial decisions.

## Contribute

[Run the checks and report a discrepancy](CONTRIBUTING.md) or read the [release notes](CHANGELOG.md). The [GitHub Actions workflow](.github/workflows/core.yml) runs the suite and demo on Python 3.10, 3.12 and 3.13 for pull requests to main and updates to main.
