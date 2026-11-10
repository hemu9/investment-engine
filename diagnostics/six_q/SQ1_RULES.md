# SQ-1: six-question check, frozen rules

**Status: frozen when first pushed, before any company data for this pass is downloaded.** GitHub's server-side push record is the evidence of time. Changes after the freeze go in `SQ1_AMENDMENTS.md`, labelled post-freeze; this file is never edited.

**Authority.** On 2026-11-10 the owner asked to "do valuation based on the 6 questions for all companies". Asked how the exact rules should be set, the owner chose "You set them, frozen first". That option stated: "I publish the rules before any new data is downloaded, then run everything. You review results and can change the rules for a second run. This also settles the open question about whether I may choose the valuation method." The rules below are Claude's, revisable by the owner.

**What this is.** A `SHADOW_ONLY` research screen.
- It is not P1 (`QualityAssessment`) or P2 (`ForwardReturnUnderwriting`), and it assigns no P1 state.
- It sets no review zone, lane or action, and nothing in it is a recommendation.
- Companies are listed **alphabetically**. There is no composite score and no ranking.

**The six questions.** These are the owner-facing questions from the 2026-11-10 conversation. Q1, Q2, Q4 and Q6 are computed. Q3 is computed only in part, and Q5 is left to the owner.
1. What does the price assume, and how often do companies of this size achieve that?
2. Does the company make real cash per share, after stock pay?
3. Why can't competitors take the profits away, and is there evidence?
4. Can it survive a bad few years?
5. Do you understand how it makes money?
6. Does it beat simply buying an index fund?

## A. Universe and identity

**A-0. Universe.** The universe is the 144 tickers of the owner's brief, Part VI Phase 8 (`universe.json`). Two groups are excluded before any request is made, by the owner's choice of 2026-11-10:
- **Corpus V2 evaluation draw** (Phase 0 B-10): MSFT, V, AXP and CRM. No request of any kind is made for these four.
- **Financial firms** (Phase 0 B-2): PGR, CB, KNSL, AJG, BRO, AON, ICE, CME, CBOE, NDAQ and IBKR.

**A-1. Identity.** Each ticker is matched exactly, case-insensitively, against SEC `company_tickers.json` as fetched in this run. A ticker with no match is `NOT_CHECKED: no SEC filer`. This covers the exchange-suffixed listings.

**A-2. Accounting.** A company is included only if both hold:
- its most recent annual report in the submissions index (`recent` block; forms 10-K, 20-F or 40-F) is a **10-K**;
- companyfacts holds a USD `us-gaap` revenue fact (B-3 list) from that 10-K's accession.

Otherwise it is `NOT_CHECKED: non-US accounting or no usable US GAAP facts`, by the owner's choice of 2026-11-10.

**A-3. Freshness.** A latest 10-K filed more than 15 months before the run is `NOT_CHECKED: stale`.

## B. Data

**B-1. Sources and caps.** Each source has its own request cap. Each response is stored git-ignored under `data/six_q/raw/` and recorded in `manifest_sixq.json` with its URL, time, HTTP status, size and sha256.

| Source | Use | Cap |
|---|---|---|
| SEC `company_tickers.json`, submissions and companyfacts | Identity, filings, financial facts | 300 requests. The User-Agent is the owner-supplied contact, as in the NET pilot |
| Yahoo chart endpoint (the shipped producer's) | Last close only | 150 requests. D14 limits apply: not authoritative, and the provider can revise |
| FRED `CPIAUCSL` CSV | Inflation adjustment for the base-rate size class | 2 requests |

No 10-K or 10-Q documents are downloaded, and only the first submissions page is fetched.

**B-2. Periods.**
- **FY0** is the fiscal year of the latest 10-K. Annual values are durations of 350–380 days, each taken **as first reported** in a 10-K: the earliest-filed 10-K accession reporting that period end.
- **TTM** applies if the latest 10-Q in the submissions index reports a period after FY0's end. Then TTM = FY0 + YTD(current) − YTD(prior year).
  - Both YTD values come from that 10-Q's own accession.
  - Durations are 80–100, 170–190 or 260–280 days, matching each other.
  - The prior year's end is 355–375 days before the current one.
- The TTM basis is used only if revenue, OCF, capex and SBC **all** have both YTD values. Otherwise every flow uses FY0, flagged `ttm_basis: FY0`.
- **Balance-sheet values** come from the latest filing (that 10-Q, or the 10-K) at its report date, from that accession.
- **Diluted shares (DIL):** the latest quarter's 80–100-day value from that 10-Q, or FY0's annual value on the FY0 basis.

**B-3. Concepts.** The concepts are `us-gaap`, in USD (`shares` for share counts). For each period, the value comes from the first concept in the list that has one. A concept not found is **UNKNOWN**, never zero, except where a rule below says otherwise.

| Item | Concepts, in order |
|---|---|
| REV | RevenueFromContractWithCustomerExcludingAssessedTax, Revenues, RevenueFromContractWithCustomerIncludingAssessedTax, SalesRevenueNet |
| OCF | NetCashProvidedByUsedInOperatingActivities, NetCashProvidedByUsedInOperatingActivitiesContinuingOperations |
| CAPEX | PaymentsToAcquirePropertyPlantAndEquipment, PaymentsToAcquireProductiveAssets |
| SBC | ShareBasedCompensation, AllocatedShareBasedCompensationExpense |
| DIL | WeightedAverageNumberOfDilutedSharesOutstanding |
| GP | GrossProfit; otherwise REV − (CostOfRevenue, CostOfGoodsAndServicesSold) |
| OPINC | OperatingIncomeLoss |
| CASH | CashAndCashEquivalentsAtCarryingValue |
| STSEC | MarketableSecuritiesCurrent, AvailableForSaleSecuritiesDebtSecuritiesCurrent, ShortTermInvestments. **Absent counts as 0**, flagged `no_securities_tag` |
| DEBT | LongTermDebt; otherwise LongTermDebtNoncurrent + (LongTermDebtCurrent, DebtCurrent; absent counts as 0); otherwise ConvertibleDebtNoncurrent + ConvertibleDebtCurrent (absent counts as 0). Then add ShortTermBorrowings and CommercialPaper where tagged. **If no long-term debt concept is found, DEBT is UNKNOWN** |

**B-4. Price.** The price is the close of the last completed New York session before the fetch date, from a 15-day chart request. No close means `NOT_EVALUABLE: price`.

**B-5. Inflation adjustment.** D = (mean of CPIAUCSL's monthly values for 2015) ÷ (mean of its latest 12 monthly values). TTM revenue in 2015 dollars = TTM REV × D.

## C. Derived values

**C-1. Owner cash (OC)** = OCF − CAPEX − SBC (TTM).
- SBC is charged at its **expense**, not its grant value. Where grants exceed expense (Cloudflare: grants of 25–31% of revenue against expense of about 21%), this understates the cost.
- Interest is inside OCF, so this is an equity-basis measure.
- Capitalized software is not deducted.

**C-2. Market value (MV)** = price × DIL.

**C-3. Size class.**
- TTM revenue in 2015 dollars above $50,000M uses the "> $50,000 Mn" range.
- Otherwise it uses the Base Rate Book decile containing it, including "> $25,000 Mn" for $25,000–50,000M.

**C-4. Base rates.** Each size class uses the **10-year** observation counts ÷ total from the book's appendix, in `base_rates_sales_growth.json` (real sales CAGR, 1950–2015).
- **Why counts and not the printed percentages:** for the $325–700M range, Exhibit 4's printed percentages sum to only 89.2%. The counts sum exactly to their printed totals, and for every other range they agree with the printed percentages within rounding. The disagreement is kept in the file.
- **Tail(g)** is the share of observations at or above g, assuming a uniform spread within each 5-point bin.
  - For g at or below 45, the ">45" bin counts in full.
  - For g above 45, Tail is reported as "at most" the ">45" share.
- **Percentile p_q** is the g at which Tail(g) = q.

**C-5. What the price implies (g\*).** The constant yearly growth in owner cash such that PV(g) = MV:

> PV(g) = OC · [ Σ_{t=1..10} ((1+g)/(1+r))^t + (1+g)^11 / (y · (1+r)^10) ]

- **Base case:** r = 10% a year and exit yield y = 5% (20x owner cash), solved by bisection on g in [−50%, +200%]. **Generous case:** r = 8% and y = 4%.
- g\* is converted to real terms with 2.5% inflation: g\*_real = (1+g\*)/1.025 − 1.
- If OC ≤ 0, the result is `NOT_SOLVABLE`.

**C-6. Index comparison.** The yearly return r such that PV(g; r) = MV, with y = 5% and 10 years.
- g is the size class's p25 point, nominal: (1 + p25)·1.025 − 1, where p25 is the growth exceeded by 25% of companies of its size, i.e. the upper quartile.
- The same return at the median, p50, is also reported.
- Solved by bisection on r in [−50%, +100%].

## D. Verdicts, one per question

There is no overall score and no ranking.

| Question | Rule |
|---|---|
| **Q1: what the price assumes** | Tail(g\*_real) ≥ 25%: `PLAUSIBLE`. 5–25%: `DEMANDING`. 1–5%: `RARE`. Under 1%: `VERY_RARE`. OC ≤ 0: `NOT_SOLVABLE` |
| **Q2: cash per share after stock pay** | OC (TTM) ≤ 0: `NEGATIVE`. Otherwise, over FY0 against FY−5 (FY−3 at least, if FY−5 is missing): DIL CAGR above 2% a year: `DILUTING`. Annual OC per diluted share lower: `SHRINKING`. Otherwise `GROWING`, or `GROWING (turned positive)` if the earlier OC was ≤ 0. Too little history: `INSUFFICIENT_HISTORY` |
| **Q3: evidence of a durable advantage** | **Only margin persistence is computed.** Over FY0 to FY−4 (3 years at least): gross margin range ≤ 5 points, and operating margin above 0 in every year: `PERSISTENT_MARGINS`. Otherwise `VARIABLE_MARGINS`, or `INSUFFICIENT_HISTORY` (fewer than 3 years of operating margin). If gross margin is available for fewer than 3 years, the operating-margin test applies alone (`gross_margin_used: false`). The mechanism (switching costs, network effects, pricing) is `NOT_ASSESSED`. P1 forbids inferring an advantage from numbers alone |
| **Q4: survival** | Net cash = CASH + STSEC − DEBT. DEBT unknown: `UNKNOWN`. OC > 0 and net cash ≥ 0: `STRONG`. OC > 0 and net debt ≤ 3 × OC: `ADEQUATE`. OC > 0 and net debt > 3 × OC: `STRETCHED`. OC ≤ 0 and net cash ≥ 0: `CASH_BUFFER`. OC ≤ 0 and net cash < 0: `AT_RISK` |
| **Q5: do you understand it?** | `YOURS`. The SEC's industry description (`sicDescription`) is shown as a starting point only |
| **Q6: beats an index fund?** | Return at upper-quartile growth ≥ 10%: `BEATS_HURDLE`. 7–10%: `INDEX_LIKE`. Under 7%: `BELOW`. OC ≤ 0: `NOT_SOLVABLE` |

**"Passes the automated checks"** means Q1 = `PLAUSIBLE`, Q2 = `GROWING`, Q4 ∈ {`STRONG`, `ADEQUATE`} and Q6 = `BEATS_HURDLE`. It is a list for further research, shown alphabetically. It is **not** a buy list. Q3's mechanism and Q5 remain open for every company.

## E. Outputs

- `sixq_output.json`: per company, every input with its concept and accession, every derived value, every verdict and every flag. Reruns are byte-identical.
- `SIXQ_RESULTS.md`: the alphabetical table, the count of each verdict per question, and every `NOT_CHECKED` or `NOT_EVALUABLE` company with its reason.

## F. Known limits, stated before any result

- Owner-cash growth is compared with base rates of **sales** growth. Margin expansion can make owner cash grow faster than sales, so Q1 is harsher on companies with thin margins today.
- The base rates run from 1950 to 2015, cover all sectors and count overlapping periods. Their survivorship bias is modest, and they predate most of the cloud-software era.
- The hurdles (10%, 8%), exit yields (5%, 4%), the 2.5% inflation rate and the verdict cut-offs are judgment. They are not calibrated.
- DIL equals basic shares for loss-making companies, which understates dilution.
- Using expense for SBC understates the cost of stock pay for heavy granters (C-1).
- Market value excludes net cash and debt. Interest is inside OC, and the balance sheet is judged separately in Q4.
- Only US GAAP 10-K filers are checked. Financial firms and the four evaluation-draw companies are excluded.
- `SHADOW_ONLY`. These are research prompts, not investment conclusions.
