# ServiceTitan (TTAN): underwriting results

**Plan:** `TTAN_PLAN.md`, frozen at 3e16d77 before any ServiceTitan data was fetched. `SHADOW_ONLY`. This is not a recommendation, and not a `VALIDATED_ASYMMETRY` classification: validation evidence was not researched. All numbers below come from `ttan_output.json`.

## Data

Manifest entries 534–537:
- **SEC:** submissions, companyfacts, and the 10-K for the fiscal year ended 2026-01-31 (accession 0001638826-26-000028, filed 2026-03-25).
- **Yahoo:** one chart request.

**Price:** $82.22, the live price at 15:41 New York on 2026-11-10, fetched before the close. Under the plan this is labelled with its time and is not a closing price. Market value $7.88B on 95.86M shares.

## Six questions (SQ-3 `compute3`, unchanged)

| Question | Label |
|---|---|
| Q1 / Q6 | Can't be priced on today's cash, on both the strict and upkeep bases. TTM owner cash is −$82.4M: operating cash flow $140.8M, less capex $4.0M, less stock-based compensation $219.2M |
| Q2 | Negative. Flag: "unexplained share change: 2025→2026 +119%". The plan expected "too new to tell" here, but the label came out "Negative". The page states that per-share history before the December 2024 listing cannot be read |
| Q3 | Variable margins |
| Q4 | Unknown. Interest is reported but there is no usable debt concept. INFERENCE: six-month interest expense was $0.4M and interest paid was $0, against $479.5M of cash, which suggests little or no debt |
| Q5 | The owner's |

## Underwriting (UW-1 `underwrite`, unchanged)

**History** (fiscal years ending 31 January):

| Fiscal year ending | Revenue | Gross margin | Operating margin | Owner cash |
|---|---|---|---|---|
| 2023 | $467.7M | 56.9% | −47.4% | −$258.9M |
| 2024 | $614.3M | 61.3% | −29.8% | −$170.5M |
| 2025 | $771.9M | 64.9% | −29.8% | −$130.5M |
| 2026 | $961.0M | 70.1% | −17.6% | −$91.7M |

- Remaining performance obligations: $527.4M.
- No buybacks or dividends tagged.
- Scenarios: not computed ("no owner cash"). Not lopsided on price.
- "AI" or "artificial intelligence" appears 128 times in the 10-K.

## POST HOC illustration (not in the plan)

`ttan_illustration.py`, added after the results were seen. It is arithmetic only, with no new data:
- The owner cash needed in year 10 is $1,022.2M. That is the amount that gives a 10% yearly return from today's market value, at 20× exit, ignoring interim cash.
- The table shows that amount as a share of year-10 revenue in each case.

| Revenue growth case | Growth a year | Year-10 revenue | Owner-cash margin needed |
|---|---|---|---|
| UW-1 base growth | 8.48% | $2,402.9M | 42.5% |
| UW-1 bull growth | 12.47% | $3,448.3M | 29.6% |
| Latest fiscal-year growth (24.5%) kept up | 24.5% | $9,525.0M | 10.7% |

For comparison, over the TTM:
- owner-cash margin is −7.7%;
- cash before stock pay is 12.85% of revenue;
- stock-based compensation is 20.6% of revenue.

## Page

`ttan_page.py` builds the owner page from `ttan_output.json` using UW-1's `card()`. These are display-only adjustments; the stored output is unchanged:
- the empty scenario boxes are replaced with a "not computed" line;
- the risk-section quote, cut off mid-word by the extraction, is marked "…";
- a note on pre-listing share counts is added;
- negative money is shown as −$.

Published privately as "ServiceTitan Underwriting".

## Reproduce

    python3 -I diagnostics/six_q/ttan/ttan.py && python3 -I diagnostics/six_q/ttan/ttan_illustration.py
    python3 -I diagnostics/six_q/ttan/ttan_page.py OUT.html
