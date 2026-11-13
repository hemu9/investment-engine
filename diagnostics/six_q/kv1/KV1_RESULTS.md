# KV-1 results: Klaviyo (KVYO)

**Plan:** `KV1_PLAN.md`, frozen at 4924066 before any Klaviyo data. `SHADOW_ONLY`. This is not a buy or sell call and not a `VALIDATED_ASYMMETRY` classification. All figures come from `kv1_output.json` and `kv1_metrics.json`.

## Data

**SEC requests 1850–1854:**
- submissions;
- companyfacts;
- the 10-K for FY2025 (filed 2026-02-10);
- the index of the 2026-11-04 results 8-K;
- its release.

**Deviation.** The plan's exhibit-name pattern found no "ex99" file. The release is the 8-K's only exhibit document, `confidentialfiscalq32026ea.htm`, and was fetched as exhibit 99.1. Recorded here.

**Yahoo request 999:** the chart since September 2023.

**Insiders:** Form 3/4/5 data sets already on disk.

## Answer: not asymmetric

**Path A.** `compute4` returned "included" on the 12 months to 2026-09-30.

**Price and scenarios:**
- Price $21.34 (2026-11-12 close; SQ-4 `price_for_run`). Market value $6.11B.
- **Owner cash** over 12 months is $72.15M: operating cash $274.0M, less capex $28.7M, less stock pay $173.2M. That is 84.7× owner cash.
- **UW-1 scenarios** (10-year yearly return):

| Scenario | Return |
|---|---|
| Bear | -16.3% |
| Base | -2.9% (growth 8.5%) |
| Bull | +3.0% (growth 12.5%) |

- **Lopsided on price:** False.
- **UW-2:**
  - S1 breakeven owner-cash growth is 14.3% a year.
  - S2 is not computable: the three-year mean owner cash is negative ([-225.1, 24.8, 46.5]).
  - Survives stress: False.

**Six questions:**

| Question | Label |
|---|---|
| Q1 | Price needs rare growth |
| Q2 | Diluting |
| Q3 | Variable margins |
| Q4 | Net cash ($705.4M, no debt evident) |
| Q6 | Below index if it does well (+1.0% at upper-quartile growth) |

**Recheck:** independent-code 12-month owner cash $72.2M, matching the stored $72.15M.

**D15:** no separately tagged current debt.

## History ($M)

| FY | Revenue | Gross margin | Operating margin | Owner cash | Diluted shares (M) |
|---|---|---|---|---|---|
| 2021 | 290.6 | 70.9% | -27.3% | -71.0 | 220.9 |
| 2022 | 472.7 | 72.9% | -11.6% | -46.2 | 229.9 |
| 2023 | 698.1 | 74.5% | -47.4% | -225.1 | 242.9 |
| 2024 | 937.5 | 76.4% | -9.0% | 24.8 | 266.3 |
| 2025 | 1,234.0 | 74.7% | -5.5% | 46.5 | 290.9 |

- **Backing:** RPO $352.1M at 2026-09-30, up 63% in a year.
- **C1:** customer prepayments rose $37.9M, 52% of 12-month owner cash.

## Context the card misses

**Buybacks.** UW-1 shows "none", which is a tag gap. `PaymentsForRepurchaseOfCommonStock` is $484.4M for 9M 2026. The release says the $500M authorisation was completed in October and a new $300M one approved.

**Share count.** Weighted diluted shares:

| Quarter ended | Shares (M) |
|---|---|
| 2025-09-30 | 300.8 |
| 2026-03-31 | 305.8 |
| 2026-06-30 | 296.9 |
| 2026-09-30 | 286.5 |

Q2's "Diluting" reflects 2021–2025, which includes the IPO.

**Insiders** (Forms 4 filed 2025-10 to 2026-09):
- 1 purchase ($300,311);
- 96 sales ($204,119,176), by founders, officers and Summit Partners entities.

**Price history:**
- price ÷ owner cash per share at each 10-K filing date: 2024: 504×, 2025: 132×; today 84.7×;
- first close $32.76 (2023-09-20), high $49.19 (2025-02-10), low $12.86 (2026-06-22).

## What the price requires (pre-specified)

Owner cash needed in year 10: $792.8M (10% a year, 20× exit).

| Case | Growth | Year-10 revenue | Owner-cash margin needed |
|---|---|---|---|
| UW-1 base growth | 8.5% | $3.31B | 24.0% |
| UW-1 bull growth | 12.5% | $4.75B | 16.7% |
| fiscal 2025 growth kept up | 31.6% | $22.89B | 3.5% |

**For comparison, over 12 months:** owner-cash margin 4.9%; before stock pay 16.7%; stock pay 11.8% of revenue.

**Post hoc (not in the plan):** at the guided ~25% kept up for ten years, the margin needed is about 5.8%.

## Release quotes

`kv1_check.py`: 8 of 8 found word for word.

## Page

`kv1_page.py`: https://claude.ai/artifact/HWTomMWDeTm89UiqB4cecE.

**Not independently reviewed. BT-1 caveat:** screen groups showed no consistent edge.
