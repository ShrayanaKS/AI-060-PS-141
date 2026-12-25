# Lesson 1 • Count shares before an investment

A founder owns 900,000 ordinary shares. Would they still own 100% if preference shares converted and all reserved employee options became shares?

## Run the example

From the project root, install the test dependency with `python -m pip install -r requirements.txt` and run `python -m pytest -q`. Then open Python with `python` and paste this block.

```python
import sys
sys.path.insert(0, "src")
from decimal import Decimal
from cap_table.models import CCPSSeries, CompanyState, Position
from cap_table.register import basic_shares, fd_shares

series = CCPSSeries("A", Decimal("10"), Decimal("10"))
founder = Position("founder", equity=900_000)
investor = Position("investor", ccps=100_000, series=series)
pool = Position("pool", granted=20_000, ungranted=80_000)
company = CompanyState(positions=[founder, investor, pool])
print(basic_shares(company))
print(fd_shares(company))
```

## Trace the lines

1. The first two lines tell Python where to find the package. The imports bring in the price type, data records and counting functions.
2. The two prices in the series are the original price and conversion price. Their ratio is 10 / 10, so one compulsorily convertible preference share (CCPS) represents one equity share.
3. Each Position holds one row of the register. The underscore in 900_000 makes the number easier to read. Missing counts default to zero.
4. CompanyState groups the rows. The counting functions read them without changing them.
5. The first print gives 900000. Only the founder holds ordinary equity.
6. The second gives 1100000. Start with equity, add 100000 for the investor and 20000 + 80000 for the employee stock option pool. The founder has 900000 / 1100000, about 81.82% on a fully diluted basis.

## Change one thing

Predict both counts before typing each pair of lines.

```python
pool.granted, pool.ungranted = 30_000, 70_000
print(basic_shares(company), fd_shares(company))
series.conversion_price = Decimal("5")
print(basic_shares(company), fd_shares(company))
```

Moving options between buckets leaves the total unchanged. Halving the conversion price doubles the investor's equivalent shares. The outputs are 900000 1100000 and 900000 1200000.

## Follow the code

- In models.py, @dataclass generates the constructor. default_factory=list gives each company its own list.
- In register.py, _count rejects invalid counts. basic_shares sums equity. _converted_ccps skips empty rows, checks the prices and converts preference shares. fd_shares adds both option buckets, any pending top-up and, when enabled, pending conversion shares.
- In money.py, Decimal reads text exactly. PRICE_DP controls price precision. floor4 keeps four places by rounding down, so 90.909090… becomes 90.9090. floor_int gives whole shares within a budget. ceil_int rounds up to meet a minimum.
- In errors.py, InvalidInputError belongs to the CapTableError family so future command handling can catch related mistakes together.

For a live change, try setting the conversion price to zero. Explain why the register rejects it before division. See [the worked cases](synthetic_m1_examples.md) for the next lesson.
