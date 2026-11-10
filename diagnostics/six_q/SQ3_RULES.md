# SQ-3: six-question check, third version, run on the AI set at today's close (frozen before new data)

**Status: frozen when first pushed**, before:
- the 34 added companies' SEC data is fetched (AMRC's was fetched earlier for its own plan);
- the 2026-11-10 closing prices are fetched.

**It is not blind for the 43 companies already in the brief's universe.** Their SQ-1 and SQ-2 results, and review 1, were seen. SQ-1 and SQ-2 and their results stay unchanged.

**Authority.**
- 2026-11-10, the owner asked "what stocks that are ai related not in our list and in our list are assymetric pricing today?".
- The author proposed four steps: build SQ-3 with review 1's fixes; add AI names; rerun at today's close; then research the backing. The owner replied: "do ai beneficieries like amrc as well. give me an easy to read link".
- The rules are Claude's, revisable by the owner (Phase 0 §11).

**What SQ-3 answers, and what it does not.** SQ-3 covers the **price side** only. The engine's approved meaning of "asymmetric" (methodology v2.1, `VALIDATED_ASYMMETRY`) also needs:
- survival;
- independent, de-duplicated external validation (real commitments by customers, partners or investors);
- an expectations gap.

The validation evidence has not been researched for any company. **No SQ-3 result is a `VALIDATED_ASYMMETRY` classification**, and none is labelled "asymmetric".

## Universe

`ai_universe.json`: 78 tickers.
- **43 from the brief's universe**, chosen by the author's judgment of AI exposure.
- **35 added:** 15 in chips, hardware and cloud, and 20 AI beneficiaries in power, grid, cooling and construction, including AMRC.

Exclusions:
- **MSFT** stays excluded (Corpus V2 draw) and is never requested.
- **20-F and 40-F filers** stay not checked.
- **REITs** (SIC 6798) and other **SIC 6000–6999 issuers** are not checked, consistent with the owner's financial-firm exclusion.

## Data

- **SEC:** submissions and companyfacts for each added ticker not yet fetched. The SQ-3 SEC cap is **400** requests in total in `manifest_sixq.json` (252 used before SQ-3).
- **Yahoo:** one chart request per AI-set ticker, fetched at or after 16:30 New York time on 2026-11-10. The Yahoo cap is **250** in total (112 used).
- **Inflation adjustment:** the BLS deflator, as in AM-2.

**Price rule (replaces B-4).** The close of the latest **completed** session at fetch time. A session counts as completed if its New York date is before the fetch date, or equals it with the fetch at or after 16:30 New York time.

## Fixes from review 1 (each names the finding it answers)

| Fix | Rule |
|---|---|
| **F1, F2: splits** | Per-share history uses, for each fiscal year, the diluted share count **as last reported** in any 10-K. It is then multiplied by every tagged split ratio (`StockholdersEquityNoteStockSplitConversionRatio1`) dated after that report's filing date. The ratio's date is the latest fact end-date in a cluster of facts with the same ratio within 90 days. Any remaining year-on-year change above 50% makes Q2 and the through-cycle figure `INSUFFICIENT_HISTORY` ("unexplained share change") |
| **F4: one concept per item** | For each item, the concept is the first in its list with a FY0 value, and that same concept is used for FY0, year-to-date and history |
| **F4: history** | Flows use each fiscal year's value **as last reported** in a 10-K. This picks up restatements and recasts for discontinued operations |
| **F4, AMRC, NVDA: concept lists** | See the table below |
| **F3: cyclical test** | `CYCLICAL` if, within FY−5 to FY0, a year's revenue fell 10% or more from the year before **and** a later year in the window regained at least the pre-fall level. The margin-range trigger is dropped |
| **F3: through-cycle owner cash** | For `CYCLICAL` companies: the mean over FY−4 to FY0 (at least 4 years) of annual owner cash per split-adjusted share, × the current shares, on each basis |
| **F6: debt** | First group that yields a value: LongTermDebt; then noncurrent (the SQ-2 list + ConvertibleLongTermNotesPayable) + current (the SQ-2 list); then convertibles (ConvertibleDebtNoncurrent, ConvertibleNotesPayable, ConvertibleLongTermNotesPayable + current parts). ShortTermBorrowings and CommercialPaper are added **even with no long-term group** |
| **F6: zero debt** | Inferred only if **no** balance-sheet concept containing "Debt", "Notes", "Borrowing" or "LineOfCredit" has a positive value at the balance-sheet date (excluding fair-value and fee concepts), **and** no interest concept (InterestExpense, InterestExpenseDebt, InterestExpenseNonoperating, InterestPaidNet) is positive for FY0 |
| **F6: cash** | CashAndCashEquivalentsAtCarryingValue, otherwise CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents (flagged) |
| **F6: securities** | The first of MarketableSecuritiesCurrent, AvailableForSaleSecuritiesDebtSecuritiesCurrent, ShortTermInvestments; otherwise AvailableForSaleSecuritiesDebtSecurities (flagged "total; may include non-current") |
| **F5: both cash bases** | Q1 and Q6 are computed on strict owner cash (OCF − capex − SBC) and upkeep owner cash (OCF − min(capex, D&A) − SBC). A company is **"not screened out" only if both bases clear** |
| **F7: survival** | Q4 adds interest cover: TTM operating income ÷ TTM interest expense (the first of InterestExpense, InterestExpenseNonoperating, InterestExpenseDebt), where available. Leverage uses upkeep owner cash |
| **F9 and F10: windows, shares, "turned positive"** | YTD windows are 80–100, 160–190 and 245–280 days. Shares for market value come from the 10-Q only when flows are on the TTM basis. "GROWING (turned positive)" counts as growing |
| **AMRC: missing XBRL** | A company whose latest 10-K has no XBRL (`isXBRL` 0) is `NOT_CHECKED: latest 10-K has no machine-readable data`. For AMRC, the separate manual record (`amrc/AMRC_VALUATION.md`) is cited instead |
| **SQ2-4: shares** | Kept: the cover-page share count when diluted shares are implausible |

**Concept lists, in order:**

| Item | Concepts |
|---|---|
| Revenue | RevenueFromContractWithCustomerExcludingAssessedTax, Revenues, RevenueFromContractWithCustomerIncludingAssessedTax, SalesRevenueNet |
| Capex | PaymentsToAcquireProductiveAssets if tagged for FY0. Otherwise the **sum** of whichever of PaymentsToAcquirePropertyPlantAndEquipment, PaymentsToAcquireOtherPropertyPlantAndEquipment and PaymentsToAcquireOtherProductiveAssets are tagged for FY0, with the same parts in every period. Capitalized software is still excluded |
| D&A (most inclusive first) | DepreciationDepletionAndAmortization, DepreciationAndAmortization, DepreciationAmortizationAndAccretionNet, Depreciation |

## Plain labels (review fix 6)

| Question | Label | Meaning |
|---|---|---|
| Q1 | "Price needs common growth" | At least 25% of companies of its size grew sales that fast |
| Q1 | "Price needs above-average growth" | 5–25% did |
| Q1 | "Price needs rare growth" | 1–5% did |
| Q1 | "Price needs exceptional growth" | Under 1% did |
| Q1 | "Can't be priced on today's cash" | Owner cash is zero or negative |
| Q6 | "Beats 10% if it does well" | The return at upper-quartile growth is 10% or more |
| Q6 | "Index-like if it does well" | 7–10% |
| Q6 | "Below index if it does well" | Under 7% |
| Q4 | "Net cash" | Net cash and positive owner cash |
| Q4 | "Manageable debt" | Net debt ≤ 3× owner cash, and interest cover ≥ 3 or unknown |
| Q4 | "Heavy debt" | Otherwise |
| Q4 | "Cash cushion, no cash generation" | Owner cash ≤ 0 and net cash |
| Q4 | "Debt and no cash generation" | Owner cash ≤ 0 and net debt |
| Q4 | "Unknown" | Not determinable |

**"Not screened out"** means:
- Q1 "common growth" on **both** bases;
- Q6 "Beats 10%" on **both** bases;
- Q2 growing;
- Q4 "Net cash" or "Manageable debt".

## Unchanged from SQ-1 and SQ-2

- The base rates and size classes.
- r 10%, exit yield 5%, 10 years, 2.5% inflation.
- Q3 margin persistence, and the mechanism not assessed.
- Q5 left to the owner.
- `SHADOW_ONLY`; alphabetical within groups; no score; no ranking.

## Known limits, stated before any SQ-3 result

- The price side only, as above. Owner-cash growth is still compared with base rates of sales growth.
- **SBC** is charged at expense.
- **The upkeep basis** is generous to heavy investors. That is why both bases are now required.
- **Split dates** come from tagged facts, so a company that does not tag its split relies on the "as last reported" comparatives and the 50% check.
- **Utilities and power producers** (CEG, VST, NRG, TLN, NEE) and project developers routinely spend more than they generate, funded by debt. Owner cash may be negative by design.
- **The AI set** is a judgment.
