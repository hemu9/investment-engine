# Nvidia (NVDA): six-question valuation at today's price (SHADOW_ONLY; not a recommendation)

**Basis.** `NVDA_PLAN.md`, frozen at `4f9436b` before today's price was fetched. Values are from `nvda_manual.json` (`nvda_manual.py`). USD.

**Corrections to SQ-1/SQ-2's NVDA rows** (review 1, F1 and F2, applied here):
- After adjusting for the 4-for-1 (2021) and 10-for-1 (2024) splits, the diluted share count **fell** 0.5–1.2% a year. SQ-1/SQ-2's `DILUTING` was an artefact.
- The through-cycle average is not used: the reviewer's revenue-fall test finds no fall of 10% or more in FY2022–FY2026.

**Correction made while computing (post-fetch).** Nvidia tags its $46.9B of debt securities only as `AvailableForSaleSecuritiesDebtSecurities`. With them, cash and securities are $69.3B, so net cash is +$36.0B, not −$10.9B. SQ-1/SQ-2 omitted them (`no_securities_tag`).

## Prices

| Price | Market value (24,285M diluted shares) |
|---|---|
| **$167.98**, intraday 2026-11-10 15:11 ET (Yahoo) | **$4,079B** |
| $178.67, 2026-11-09 close | $4,339B |

Today's price is 6.0% below Monday's close. The chart response's `chartPreviousClose` is $216.00, the close before the 15-day window, about two weeks earlier.

## Trailing twelve months to 2026-07-26 (SOURCE and DERIVED)

- **Flows:** revenue $303.0B; operating cash flow $134.4B; capex $7.4B; SBC $7.2B; D&A $3.7B.
- **Owner cash:** $119.8B strict (OCF − capex − SBC) and $123.4B on the upkeep basis. That is a 2.9% yield on today's market value.
- **Concepts (G2):** one concept per item across FY0 and year-to-date: Revenues, NetCashProvidedByUsedInOperatingActivities, PaymentsToAcquireProductiveAssets, ShareBasedCompensation, DepreciationDepletionAndAmortization.

## The six questions

| Question | Result |
|---|---|
| **Q1, what the price assumes** | At today's price, owner cash must grow **10.7% a year** for 10 years (strict basis) to return 10% a year at a 5% exit yield (10.4% on the upkeep basis). About **11%** of companies with sales above $50B (2015 dollars) grew sales that fast over 10 years (Base Rate Book): `DEMANDING`. At Monday's close the figures were 11.5% and 8% |
| **Q2, cash per share** | **Growing strongly.** Owner cash per split-adjusted share went from $0.24 (FY2022) to $3.68 (FY2026); TTM is $4.93. The share count is shrinking |
| **Q3, durable advantage** | **Variable margins.** Gross margin was 56.9%–75.0% (FY2023 low) and operating margin 15.7%–62.4%. The mechanism is not assessed from the filings |
| **Q4, survival** | **Strong.** Net cash is $36.0B on owner cash of $120B a year. Debt rose from $8.5B (2026-01-25) to $33.4B (2026-07-26) |
| **Q5, do you understand it?** | Yours |
| **Q6, against an index fund** | For companies of its size, upper-quartile real growth is 4.48% a year (median 1.17%). If Nvidia matches that, the return at today's price is **6.1% a year** (strict) or 6.5% (upkeep). Monday's figures were 5.3% and 5.7%. That is below the 10% hurdle: `BELOW` |

## Context and news

**INFERENCE.**
- Much of Nvidia's revenue comes from AI data-centre spending.
- In SQ-2's data, three hyperscalers' trailing capex alone is $479B: GOOGL $159.8B, AMZN $215.2B, META $104.4B.
- If that spending slows, Nvidia's owner cash could fall sharply. FY2023 shows the pattern: revenue was flat and operating margin fell from 37.3% to 15.7%.

**News, 2026-11-09 and 10 (reported, not verified here).**
- Nvidia's board opened an investigation into CEO Jensen Huang's relationship with a woman intelligence agencies say is a Chinese spy.
- A proposed class action alleges concealment. These are allegations.
- Citi cut its price target, citing gross-margin pressure from higher high-bandwidth memory (HBM) prices.
- Results are due 2026-11-17.

The screen does not measure governance or national-security risk.
