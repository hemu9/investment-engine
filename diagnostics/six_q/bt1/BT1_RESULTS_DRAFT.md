# BT-1 results: DRAFT, UNREVIEWED

**Status: DRAFT. Not a finding until the independent review (E-7) reports.** Plan: `BT1_PLAN.md` (007bdaa). Data: `BT1_STATUS.md`. Every company row is in `bt1_output.json`. `SHADOW_ONLY`: this evaluates the filter, not any company.

**Universe.** The frozen rule set the threshold at $5B (2015 dollars): 680 companies across the five dates.
Per date:

| Date | Universe | Evaluated | No price history (unknown) | Green | Lopsided | Survivors |
|---|---|---|---|---|---|---|
| 2017-11-10 | 539 | 238 | 122 | 150 | 70 | 45 |
| 2018-11-09 | 572 | 251 | 119 | 156 | 75 | 59 |
| 2019-11-08 | 583 | 319 | 108 | 214 | 119 | 77 |
| 2020-11-10 | 564 | 334 | 85 | 222 | 154 | 87 |
| 2021-11-10 | 527 | 325 | 71 | 190 | 116 | 67 |

## Pooled across the five dates: 5-year return minus the S&P 500 total-return index

| Group | n | Median | 25th–75th percentile | Share beating the index | Median, 3-year | Compared with | n | Median | 25th–75th | Beat | Median, 3-year |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Green on both bases | 932 | -31.3% | -82.2% to +41.9% | 37% | -7.2% | evaluated, not green | 535 | -32.0% | -79.1% to +38.6% | 36% | -10.4% |
| Lopsided on price | 534 | -28.8% | -91.3% to +55.5% | 39% | -5.7% | green, not lopsided | 398 | -32.0% | -79.2% to +30.4% | 35% | -8.4% |
| Survivor (both stress tests) | 335 | -32.4% | -93.3% to +46.5% | 38% | -10.8% | lopsided, not survivor | 199 | -23.6% | -83.5% to +88.5% | 41% | -0.3% |
| Not screened out (all SQ-3 checks) | 305 | -31.5% | -80.4% to +34.6% | 37% | -10.2% | everything else evaluated | 1162 | -31.9% | -81.4% to +44.1% | 37% | -8.1% |

## By date (median 5-year excess return: group vs comparison)

| Date | Green vs not | Lopsided vs green-not-lopsided | Survivor vs lopsided-not-survivor | Not screened out vs rest |
|---|---|---|---|---|
| 2017-11-10 | -11.2% (n=150) vs -16.0% (n=88) | -18.4% (n=70) vs +0.9% (n=80) | -15.3% (n=45) vs -30.6% (n=25) | -12.3% (n=51) vs -12.2% (n=187) |
| 2018-11-09 | -14.0% (n=156) vs -29.2% (n=95) | -28.9% (n=75) vs -8.9% (n=81) | -41.4% (n=59) vs +14.8% (n=16) | -5.5% (n=49) vs -24.6% (n=202) |
| 2019-11-08 | -51.0% (n=214) vs -24.4% (n=105) | -40.5% (n=119) vs -54.4% (n=95) | -40.9% (n=77) vs -40.0% (n=42) | -56.2% (n=65) vs -36.3% (n=254) |
| 2020-11-10 | -41.8% (n=222) vs -52.2% (n=112) | -28.8% (n=154) vs -55.3% (n=68) | -28.5% (n=87) vs -35.4% (n=67) | -40.4% (n=74) vs -45.2% (n=260) |
| 2021-11-10 | -40.6% (n=190) vs -31.6% (n=135) | -33.8% (n=116) vs -41.8% (n=74) | -48.2% (n=67) vs -15.0% (n=49) | -29.4% (n=66) vs -37.2% (n=259) |

## Reading (draft)

- **No group shows a consistent edge.** Pooled medians differ by a few points, and the sign flips between dates.
  - Green against not green: −31.3% against −32.0%.
  - Lopsided against green but not lopsided: −28.8% against −32.0%, but worse on 2 of 5 dates.
  - Not screened out against the rest: −31.5% against −31.9%.
- **The stress-test survivors did worse than the lopsided companies that failed the stress tests:** −32.4% against −23.6% pooled, and worse on 3 of 5 dates. On this evidence, S2 did not pick better outcomes.
- **Almost every group trailed the index by about 30 points over five years** (the median large company against a concentrated index). That says nothing about the screen.

## Limitations that matter for these numbers

- **Outcomes cover still-listed companies only.** Every priced company has a full 5-year history. The 71–122 per date with no price history (acquired, delisted or renamed) cannot be screened or measured. If the screen's groups differ in how often their companies were later acquired or failed, these comparisons are biased.
- **Coverage is thinner at the early dates.** At 2017 and 2018, 42 and 60 companies are excluded because their latest 10-K uses a revenue concept outside the frozen list (pre-2018 names other than SalesRevenueNet). This is applied identically, not tuned.
- **The five 5-year windows overlap**, so the dates are not independent. No statistical significance is claimed.
- **SIC is today's;** tickers are today's; prices are Yahoo's.
- **The bulk revenue files include all filers**, among them the four excluded evaluation-draw companies. Those were dropped at the first step, and nothing else was fetched or analysed for them.
- **Not checked here:** whether any single company's point-in-time inputs are right, beyond the spot checks (AAPL 2019, NVDA 2020) and the §6.1 check. That is for the independent review.
