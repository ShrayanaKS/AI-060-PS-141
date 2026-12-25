# Day 1 design review • Share counts and pricing

Synthetic examples from the [recovery plan](recovery_plan.md). Each case stands alone. These are hand calculations for review before implementation.

## T01a • Which shares count?

Basic equity is 900,000 shares. Fully diluted (FD) ownership also counts 100,000 preference shares converting one-for-one and both portions of the employee option pool.

900,000 + 100,000 + 20,000 granted + 80,000 ungranted = **1,100,000 FD shares**. The ungranted pool is already included. Add only new options when expanding it.

## T02a • What does one share cost?

Rs 100,000,000 divided by 1,100,000 gives 90.909090… per share. Keeping four decimal places by rounding down gives **Rs 90.9090**. Rounding to nearest would incorrectly give 90.9091.

## T03a • Why add 68,750 options?

Start with 1,000,000 FD shares including 50,000 ungranted options. An investor puts Rs 10 million into a company valued at Rs 90 million before investment. The target is 10% ungranted after investment.

Adding T options lowers the price, so the investor receives approximately (1,000,000 + T) / 9 shares. Solving 50,000 + T = (1,000,000 + T) / 9 gives T = 68,750. Check the boundary using the four-place price and whole investor shares.

| Added options | Price (Rs) | Investor shares | Post-round FD | Ungranted | Required at 10% |
|---:|---:|---:|---:|---:|---:|
| 68,749 | 84.2106 | 118,749 | 1,187,498 | 118,749 | 118,749.8 |
| 68,750 | 84.2105 | 118,750 | 1,187,500 | 118,750 | 118,750 |

The smaller top-up misses the target by 0.8 of an option. Compare exact counts before formatting percentages.

## T07a • Why seven passes?

A Rs 5 million SAFE converts at a Rs 50 million cap. Start with 1,000,000 FD shares and zero conversion shares. Divide the cap by the base plus the previous conversion count, floor the price to four decimals, then divide the SAFE amount by that price and floor to whole shares.

| Pass | Price (Rs) | New conversion count |
|---:|---:|---:|
| 1 | 50.0000 | 100,000 |
| 2 | 45.4545 | 110,000 |
| 3 | 45.0450 | 111,000 |
| 4 | 45.0045 | 111,100 |
| 5 | 45.0004 | 111,110 |
| 6 | 45.0000 | 111,111 |
| 7 | 45.0000 | 111,111 |

Pass 6 reaches the final count. Pass 7 confirms it stayed the same. Under the proposed 50-pass limit, a match on pass 50 succeeds. Without a match, report a convergence error and preserve the previous register.
