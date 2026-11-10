# Ameresco (AMRC): six-question valuation record (SHADOW_ONLY; not a recommendation)

**Basis.** `AMRC_PLAN.md`, frozen at `76c5106` before any Ameresco data, with amendments AMRC-AM-1 and AM-2. Values are from `amrc_manual.json`, produced by `amrc_manual.py`. USD millions unless stated.

**Labels.** SOURCE = filing fact. SOURCE (company, non-GAAP) = a figure from the Q3 2026 earnings release. DERIVED = arithmetic. INFERENCE = the author's reading.

**Price.** $22.45, the 2026-11-09 close (Yahoo, D14), before the Q3 results came out after that session. 53.67M diluted shares give a market value of **$1,205.0M** (DERIVED).

## Manual guards

| Guard | Result |
|---|---|
| **G1, splits** | None. Annual diluted shares changed between +6.7% (2021) and −0.2% (2024) |
| **G2, concepts** | SQ-2's lists would misread capex and depreciation (AM-2), so both are computed by hand |
| **G3, debt** | **$2,010.5M** at 2026-09-30: LongTermDebtAndCapitalLeaseObligations 1,833.6 + LongTermDebtCurrent 176.9. This reconciles exactly with the release's corporate debt 380.4 + energy-asset debt 1,600.2 + European facilities 29.9. Cash is 128.5 |
| **G4, both cash bases** | Negative in both nine-month periods (below) |
| **G5, cyclical** | Revenue fell 24.7% in 2023 (1,824.4 → 1,374.6) and recovered (1,769.9 in 2024): lumpy project revenue. It does not matter here, because owner cash is negative throughout |
| **G6, business model** | GAAP operating cash flow is affected by how federal ESPC project financing is classified. The 8-quarter averages: **GAAP $1.3M a quarter; the company's adjusted figure $25.7M a quarter** (SOURCE, company, non-GAAP) |

## Owner cash (SOURCE and DERIVED)

| Period | OCF | Capex (energy assets + PP&E) | D&A | SBC | Owner cash, strict | Owner cash, upkeep |
|---|---|---|---|---|---|---|
| 9M 2026 | −60.3 | 337.0 | 91.0 | 11.6 | **−408.9** | **−162.9** |
| 9M 2025 | 33.3 | 283.6 | 82.5 | 10.3 | −260.6 | −59.5 |
| FY 2024 | 117.6 | 421.3 | 89.2 | — | −317.8 | 14.3 |
| FY 2023 | −70.0 | 544.1 | 64.1 | — | −624.4 | −144.4 |
| FY 2022 | −338.3 | 309.9 | 52.4 | — | −663.2 | −405.8 |
| FY 2021 | −172.3 | 183.8 | 44.8 | — | −364.8 | −225.8 |
| FY 2020 | −102.6 | 182.8 | 40.1 | — | −287.3 | −144.7 |

**With the company's own adjusted cash flow** (DERIVED from SOURCE, company, non-GAAP): about $103M a year (4 × $25.7M), less FY2026 D&A guidance of $115–116M, less SBC of about $15M, is **still below zero**.

## The six questions

| Question | Result |
|---|---|
| **Q1, what the price assumes** | `NOT_SOLVABLE`: owner cash is ≤ 0 on every basis, including the company's adjusted one |
| **Q2, cash per share** | Negative. Share count stable (no dilution problem) |
| **Q3, durable advantage** | No margin persistence: gross margin 14.5%–19.0% (2020–2024), and revenue fell 24.7% in 2023. The mechanism is not assessed. Backlog of $7,154M is SOURCE (company) |
| **Q4, survival** | Debt $2,010.5M against cash $128.5M. Most of it, $1,600.2M, is energy-asset debt against an energy-asset book value of $2,567.7M (SOURCE, company). Company-defined corporate leverage is 2.9x. **Interest cover is thin:** 9M2026 cash interest paid was 95.9 against operating income of 110.0. FY2026 guidance has interest expense of $105–110M against adjusted EBITDA of $295–305M |
| **Q5, do you understand it?** | Yours. SEC industry: "Construction - Special Trade Contractors" |
| **Q6, against an index fund** | `NOT_SOLVABLE` |

## Context ratios (DERIVED; company non-GAAP inputs; not verdicts)

- **Enterprise value** = 1,205.0 + 2,010.5 − 128.5 = **$3,087M**. That is about **10.3x** FY2026 adjusted EBITDA guidance (midpoint $300M).
- **Price to earnings:** $22.45 is about **11.8x** the FY2026 non-GAAP EPS guidance midpoint ($1.90). Guidance assumes an effective tax rate of about −50%, which reflects transferable tax credits.

## Data cautions (SOURCE)

- The FY2025 10-K was filed without XBRL.
- In 2026 the company adopted a new joint-venture accounting method and a tax-based policy for transferable tax credits, applied retrospectively. Its guidance was reset "to reflect only these changes".

## Reading (INFERENCE)

- **The owner-cash method cannot value Ameresco.** The company invests more than it generates every year, and funds the gap with project debt.
- **Its value rests on two things this screen does not measure:**
  - the cash its owned energy assets will produce after servicing their debt;
  - the conversion of its $7.2B backlog into cash profits.
- **Against the quality-compounder profile** of Hohn, Ackman and Armitage, it does not fit: thin margins, negative owner cash, high debt and thin interest cover, lumpy revenue and recent accounting changes.
- **It is not a sell call.** "Not solvable" means today's cash does not explain the price. It does not say the price will fall.
