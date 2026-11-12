# BS-1 results: AI-demand blind spots at the 2026-11-10 close

**Basis:**
- Plan: `BS1_PLAN.md`, frozen at 2c68822.
- Amendments: `BS1_AMENDMENTS.md` (AM-1 price date, AM-2 Nutanix withheld, and the text-reader code fix).
- `SHADOW_ONLY`. Not a buy or sell call, and no ranking.
- All numbers come from `bs1_sq3.json`, `bs1_output.json` and `bs1_share_check.json`.

## Data

- **SEC:** 124 submissions and companyfacts files, plus 20 10-Ks; all returned HTTP 200. The SEC count is now 487 of the 500 cap.
- **Yahoo:** 66 370-day charts, all HTTP 200; 335 of 350.

## Outcome

| Step | Count |
|---|---|
| Companies | 66 |
| Evaluable by SQ-3 | 54 |
| Withheld under AM-2 (Nutanix) | 1 |
| Shown as evaluable | 53 |
| Not evaluable: a required concept missing | 8 (AAON, BKR, D, ETR, GLW, KMI, SCCO, URI) |
| Not checked: SIC 6199 | 4 (CIFR, CORZ, IREN, WULF) |
| Q1 "Price needs common growth" on both bases | 19 (after removing Nutanix) |
| Lopsided on price | 6 |

**Valuation reset (descriptive).** The median close is 46.7% below the 370-day high close. Many companies peaked between 2026-06-18 and 2026-06-30.

**Labels changed between the 2026-11-09 and 2026-11-10 closes (AM-1):**
- CAT moved into the UW-1 set.
- TTMI changed on the generous basis only.

## The six lopsided on price (alphabetical)

| Company | Bear | S1 break-even shrink | S2 bear from the 3-year mean | TTM ÷ 3-year mean | C1 prepayments ÷ TTM owner cash | "Data center" mentions in 10-K |
|---|---|---|---|---|---|---|
| ACM | +2.8% | −5.5% | +2.4% | 1.03 | −5.7% | 1 |
| EQT | +0.8% | −3.7% | −2.5% | 1.30 | −1.0% | 3 |
| EXE | +12.5% | −13.2% | −4.4% | 3.35 | not reported | 0 |
| IESC | +1.8% | −4.6% | −0.9% | 1.23 | **+94.9%** | 28 |
| SANM | +1.3% | −4.1% | −10.0% | 2.64 | not reported | 14 |
| SNDK | +13.0% | −13.6% | −8.4% | 4.96 | not reported | 4 |

**Reading:**
- **AECOM (ACM)** is the only company positive in both tests. Its 10-K mentions "data center" once, so on its own evidence its link to AI demand is thin. Its debt label is "Unknown" under SQ-3's rules.
- **EXE, SNDK and SANM** have TTM owner cash 2.6 to 5.0 times their three-year mean. That is consistent with gas-price, memory-price or order peaks: INFERENCE, not verified.
- **IESC's** customer-prepayment build equals 95% of its TTM owner cash, the same pattern found in FIX (UW-2).

## Not covered

- Backing (validation) evidence.
- How much of each business depends on AI.
- Company-specific bear cases. Commodity and memory cycles are larger than −3% a year.
- Independent review.
- The Nutanix-type share-count defect has not been checked for in earlier passes.

> **Correction (2026-11-10, `5f929c8`; confirmed by review 3).** AECOM passed both tests only on fiscal-2025 figures (D10). On its latest 12 months its bear case is about −12.3% to −12.7%. It is not a survivor, and under SQ-4 it is "rare growth". BS-1 therefore has **no** survivor on current figures.
