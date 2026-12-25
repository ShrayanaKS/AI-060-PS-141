# Contributing to Financial Engine

Start by [running the synthetic round](README.md#run-the-synthetic-round). If a result is surprising, open a calculation issue with the smallest example that reproduces it. For setup problems, use the demo template. Keep all examples synthetic. Never post company registers, personal details, access tokens or confidential documents.

## Develop locally

From the repository root, use Python 3.10 or later.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
```

On Windows PowerShell, use `.venv\Scripts\Activate.ps1` for activation. Work in a fork or a short-lived feature branch. Check [module responsibilities and contracts](docs/recovery_plan.md) before editing shared code. Discuss changes to the event format, interfaces or financial assumptions with the owners first.

## Check a calculation

1. Write a failing test with synthetic values and a hand-calculated answer. Include a boundary such as an exact share count or a zero discount.
2. Use integer share counts and Decimal values created from strings. Use the shared rounding functions in `money.py`.
3. For rejected events, verify the previous register remains unchanged. For valid events, check the affected balances and fully diluted total.
4. Run the full suite and the demo. Explain any difference from the documented output.

Open a focused pull request with the evidence. Request a teammate's review before merging. Keep unrelated formatting and generated files out of the change.
