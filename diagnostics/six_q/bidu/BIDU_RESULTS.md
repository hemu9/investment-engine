# BIDU-1 results: underwriting Baidu (BIDU)

**Plan:** `BIDU_PLAN.md`, frozen at d2824ae before any request.
- **BIDU-AM-1** (79135e8), before any request: how the results release is selected.
- **BIDU-AM-2**, after the first run, **post hoc**: net cash taken from the company's balance-sheet lines. It does not affect the verdict.

**Code and outputs:** `bidu_fetch.py`, `bidu_files.json`, `bidu.py`, `bidu_output.json` and `bidu_page.py`.

**Requests:** 7 SEC (20-F; two 6-K indexes and exhibits; one 6-K primary document) and 1 Yahoo. Submissions and companyfacts came from the 2026-11-16 bulk archives. `SHADOW_ONLY`: not a buy or sell call.

## Verdict: **can't be priced on today's cash** (not lopsided; fails stress)

Basis: FY2025 (year to 2025-12-31, 20-F). Every year is converted at RMB 6.9931 per US$, the 20-F's tagged convenience rate, which matches its revenue pair. Market value is **$25.46B**: $73.94 close (2026-11-16) × 2,755M diluted shares (Q2 2026 release) ÷ 8 shares per ADS. The 20-F cover count is 1.2% lower.

| | FY2025 |
|---|---|
| Revenue | $18.46B |
| Operating cash flow | **−$0.43B** |
| Capex | $1.73B |
| Stock pay | $0.52B |
| **Owner cash** | **−$2.67B** (−14.5% of revenue) |

- **Scenarios:** none computable (no owner cash). A lower price would not make it pass (FX-3 D27).
- **S2:** the three-year mean (FY2023–25) is $415M, giving a bear return of **−13.2%** a year.
- **D6:** no contract-liability tag; not applied.

**For scale:** at today's market value, the lopsided test (bear > 0, bull ≥ 15%) needs about **$1.36B** of owner cash a year.
- Baidu made more than that in 2022 ($1.59B) and 2023 ($2.73B).
- It made less in 2021 ($0.31B), 2024 ($1.19B) and 2025 (−$2.67B).

## Five years at constant currency

| Year | Revenue | Owner cash | % of revenue | Gross margin | Operating margin |
|---|---|---|---|---|---|
| 2021 | $17.80B | $0.31B | 1.7% | 48% | +8.5% |
| 2022 | $17.69B | $1.59B | 9.0% | 48% | +12.9% |
| 2023 | $19.25B | $2.73B | 14.2% | 52% | +16.2% |
| 2024 | $19.04B | $1.19B | 6.2% | 50% | +16.0% |
| 2025 | $18.46B | −$2.67B | −14.5% | 44% | −4.5% |

## 2026 so far (release, context only, quoted word for word)

These are the Baidu, Inc. columns for Q1 and Q2 2026:
- operating cash flow RMB 6.1B;
- capex RMB 17.3B;
- the company's free cash flow **−RMB 11.2B (about −$1.6B)**, before stock pay.

Q2 2026 revenue was RMB 31.3B, −4% on a year earlier. The general business also fell 4%, while GPU cloud revenue rose 283%.

## What the market is paying for (context; the framework gives no credit for cash)

From the release's balance sheet (BIDU-AM-2), converted at the same rate:

| | 2025-12-31 | 2026-06-30 |
|---|---|---|
| Cash and short-term investments | $16.52B | $23.80B |
| Loans, notes and convertibles | −$12.80B | −$14.85B |
| Net cash | $3.72B | $8.95B |
| Long-term deposits, held-to-maturity investments and long-term investments (book) | $24.14B | $16.75B |
| **Net cash plus long-term holdings** | **$27.85B** | **$25.70B** |

At about $25.5B, the market value is close to net cash plus long-term holdings at book. Caveats:
- the figures are consolidated, including iQIYI, which has outside shareholders;
- redeemable noncontrolling interests are RMB 13.7B;
- long-term investments are at book;
- the pile is being spent: borrowings rose from RMB 89.5B to 103.9B in the half-year, and free cash flow was negative;
- buybacks since the start of 2026 were $259M;
- the cash is in China, behind the VIE structure.

## Answer to the owner's question

The framework gives **no price** at which Baidu passes. That is because it has no positive owner cash to value, not because the price is high. The figures point to two questions that decide it, and neither is answered here:
1. **Does the AI spending turn back into cash, and when?** On the 2022–23 level of owner cash, today's price would pass the lopsided test.
2. **How much of the cash and investments will reach ADS holders,** and at what value?

This is not a sell call, and not a buy call.

## Limits

- The FY2025 basis is 10½ months old. Third-quarter results look imminent: the board-meeting notice is dated 2026-10-27, but the date itself was not read.
- Yuan moves are not modelled. The release's June rate was about 3% stronger than the rate used.
- The page was built by hand and has not been independently reviewed.
