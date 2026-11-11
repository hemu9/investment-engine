# Review 2, Stage 1 (blind): ServiceTitan (TTAN)

Written 2026-11-11T01:20Z (UTC), before opening `ttan/ttan_output.json`, `ttan/TTAN_RESULTS.md`, `ttan_illustration.py`, `ttan.py`, `ttan_page.py` or any generated page.

**Scope note.** The brief was narrowed to TTAN mid-run. Before that message arrived I had dumped raw companyfacts for ADBE, GDDY, FIX, IBM and INTU with my own parser (no outputs opened). That work is abandoned and not reported on.

**Read before this stage:** CLAUDE.md, SQ1/SQ3/UW1/UW2 rules and amendments, TTAN_PLAN.md, Review 1 and its response, `base_rates_sales_growth.json`, the manifest, raw TTAN companyfacts, submissions, 10-K text and price file. Scripts: `s1lib.py`, `s1dump.py`, `s1ttan_a..d.py` in this folder.

All figures USD millions unless stated. Source: companyfacts CIK0001638826, each period's value as last filed.

## TTM to 2026-07-31 (FY ended 2026-01-31 + six months to 2026-07-31 − six months to 2025-07-31)

| Item | Concept | FY2026 | H1 FY27 | H1 FY26 | TTM |
|---|---|---|---|---|---|
| Revenue | RevenueFromContractWithCustomerExcludingAssessedTax | 960.965 | 561.580 | 457.815 | **1,064.730** |
| OCF | NetCashProvidedByUsedInOperatingActivities | 110.131 | 56.424 | 25.770 | **140.785** |
| Capex (PP&E) | PaymentsToAcquirePropertyPlantAndEquipment | 4.704 | 1.704 | 2.402 | **4.006** |
| SBC | ShareBasedCompensation | 197.115 | 115.149 | 93.056 | **219.208** |
| D&A | DepreciationDepletionAndAmortization | 83.195 | 39.448 | 39.990 | **82.653** |
| Capitalised software (not deducted by the rules) | PaymentsToDevelopSoftware | 19.877 | 11.424 | 11.402 | 19.899 |
| Gross profit | GrossProfit | 673.739 | 402.860 | 319.745 | 756.854 (71.1%) |
| Operating income | OperatingIncomeLoss | −169.205 | −53.314 | −84.308 | −138.211 (−13.0%) |
| Interest expense | InterestExpenseNonoperating | 7.227 | 0.371 | 4.092 | 3.506 |

- **Owner cash, strict (OCF − capex − SBC): −82.429.** Upkeep basis is identical (capex < D&A).
- If capitalised software were also deducted: −102.3.
- Both half-year windows are 180 days and come from the 10-Q filed 2026-09-08.

## Fiscal years (as last reported)

| FY ended | Revenue | Growth | Gross margin | Operating margin | Owner cash | Diluted shares (m) | Owner cash / share |
|---|---|---|---|---|---|---|---|
| 2023-01-31 | 467.734 | n/a | 56.9% | −47.4% | −258.857 | 30.410 | −8.51 |
| 2024-01-31 | 614.341 | 31.3% | 61.3% | −29.8% | −170.510 | 33.267 | −5.13 |
| 2025-01-31 | 771.878 | 25.6% | 64.9% | −29.8% | −130.476 | 42.149 | −3.10 |
| 2026-01-31 | 960.965 | **24.5%** | 70.1% | −17.6% | −91.688 | 92.379 | −0.99 |

TTM revenue over the prior TTM is not computable from one 10-Q; H1 FY27 over H1 FY26 is 22.7%.

## Shares and market value

- No split is tagged, and none found in the 10-K text.
- Weighted diluted shares: 95.863m (quarter to 2026-07-31), 95.441m (six months), 92.379m (FY2026). Diluted equals basic because the company reports losses.
- **The jump from 42.1m (FY2025) to 92.4m (FY2026), +119%, is the December 2024 IPO:** 42.47m preferred shares converted (TemporaryEquitySharesOutstanding, ConversionOfStockSharesIssued1 44.26m at 2024-12-12) plus new shares, weighted for about seven weeks of FY2025. It is not a split and not an error.
- Pre-IPO per-share figures (FY2023–FY2025) therefore use a share count that omits the preferred stock; they are not comparable with FY2026.
- 10-K cover: 82,610,069 Class A + 12,651,154 Class B = 95.261m outstanding at 2026-03-16. Companyfacts has no `EntityCommonStockSharesOutstanding` for TTAN.
- 10-K EPS note: 9.30m potentially dilutive securities excluded at 2026-01-31 (options 3.76m, RSUs 4.77m, performance options 0.69m, other 0.08m), about 10% of the count.
- Price file `prices/ttan/TTAN.json`: `meta.regularMarketPrice` **82.22**, `regularMarketTime` 2026-11-10T20:41:33Z (15:41 New York, session still open; fetched 20:41:50Z). Last completed close is 82.52 (2026-11-09).
- **Market value at 82.22: 7,881.9** on 95.863m; 7,847.1 on 95.441m; about 8,646 if all excluded securities are added (an upper bound).

## Cash, debt, interest, RPO

- Cash 479.538 at 2026-07-31 (CashAndCashEquivalentsAtCarryingValue). No short-term securities tagged.
- Debt: `LongTermDebt` = 0 and `ShortTermBorrowings` = 0, both tagged at 2026-01-31 in the 10-K. **No debt concept is tagged at 2026-07-31.** FY2026 `RepaymentsOfDebt` 107.032. H1 FY27 `InterestPaidNet` 0; interest expense 0.371.
- 10-K text: "As of January 31, 2026, we did not have any outstanding indebtedness."
- My reading: net cash about 480 with negative owner cash. Under the SQ-3 table that is "Cash cushion, no cash generation", **if** the debt can be established as zero at the balance-sheet date. The FY0 interest expense is positive (7.227), so I expect the SQ-3 zero-debt inference to be blocked and the code to say "Unknown".
- Operating lease liabilities 47.8 (not debt under the rules).
- RPO: 527.4 at 2026-07-31 (one tagged fact only; no year-earlier tag). The 10-K text gives 492.4 at 2026-01-31.

## Size class and scenario growth

- Deflator (BLS, 2015 mean ÷ latest 12 published months): 0.717847.
- TTM revenue in 2015 dollars: 764.3 → "Sales: $700–1,250 Mn". **On FY0 revenue it would be 689.8, the class below**; the class depends on the TTM basis.
- That class's 10-year real sales growth, from counts with uniform spread in bins: median 5.83%, upper quartile 9.73%.
- UW-1 base growth: 8.33% (additive "+2.5%") or 8.48% (compounded). Bull: 12.23% or 12.48%. The rule text says "+ 2.5%"; SQ-1 C-6 compounds. I do not know which the code uses.
- Share of that class's 10-year observations with real growth ≥ 21.5% (24.5% nominal): about 3%.

## Six-question expectations (before seeing the output)

- Q1 "Can't be priced on today's cash"; Q6 not solvable; UW-1 scenarios not computable (owner cash ≤ 0), so "lopsided on price" cannot be true.
- Q2: owner cash ≤ 0 → "Negative" by the SQ-1 rule, before any share test.
- Q3: operating margin negative every year → not persistent.
- Q4: as above.

## Illustration rebuilt (post hoc by the author; rebuilt blind here)

Year-10 owner cash needed for 10% a year with a 20× exit, ignoring interim cash = MV × 1.1^10 ÷ 20.

- MV 7,881.9 → **1,022.2** (1,017.7 on the six-month share count).

| Revenue growth | Year-10 revenue from TTM 1,064.7 | Needed owner cash ÷ revenue | From FY0 revenue 961.0 |
|---|---|---|---|
| Base 8.33% (8.48%) | 2,371 (2,403) | 43.1% (42.5%) | 47.8% |
| Bull 12.23% (12.48%) | 3,376 (3,450) | 30.3% (29.6%) | 33.5% |
| Latest FY 24.5% | 9,524 | 10.7% | 11.9% |

For scale: TTM owner cash is −7.7% of revenue; TTM OCF is 13.2% of revenue; SBC is 20.6% of revenue.

## Things to check in Stage 2

1. Which share count and which price the code uses.
2. Whether Q4 is "Unknown" and how the page words it, given the 10-K's explicit zero-debt statement.
3. Whether the +119% share change is called "unexplained" and whether the page explains it is the IPO.
4. A 10-K/A and a 10-Q/A were filed 2026-09-08 (accessions …-000095, …-000096). Companyfacts carries only `EntityPublicFloat` from the 10-K/A. The downloaded document is the original 10-K (…-000028). What the amendments changed is not on disk.
5. A mis-dated fact: basic and diluted shares 42,148,552 tagged for 2024-08-01 to 2024-10-31 in the FY2025 10-K (the true quarter value is 35,094,547).
6. Additive or compounded inflation in the scenario growth.
7. Whether the page notes that diluted = basic and that 9.3m securities are left out.
