# SW-1: the stress tests with capitalised software deducted (sensitivity; frozen before computing)

**Status: frozen when first pushed**, before any SW-1 number is computed. **It is not blind:** the UW-2 and BS-1 stress results for these companies have been seen. No new data is fetched.

**Why.** Review 2 (TTAN, F3) found that SQ-3's owner cash leaves out capitalised software spending (SQ3_RULES: "Capitalized software is still excluded"). For ServiceTitan that spending was five times its equipment capex. Software companies dominate the "lopsided on price" list. The rules are Claude's, revisable by the owner (Phase 0 §11). `SHADOW_ONLY`.

**What this is not.** It is not a change to SQ-3, UW-1 or UW-2. Those rules stand. SW-1 is a labelled sensitivity shown beside them.

## Companies

All 13 "lopsided on price" companies on the candidates page (UW-1 at the close, plus BS-1, excluding NTNX).

## Computation

1. **Capitalised software, TTM.** UW-1's `ttm_flow` (the last fiscal year plus the current year-to-date minus the prior year-to-date, from the latest 10-Q) is applied to the first tagged of these concepts:
   - `PaymentsToDevelopSoftware`
   - `PaymentsForSoftware`
   - `PaymentsToAcquireSoftware`

   If none is tagged for the fiscal year in use, the company is reported as "none tagged" and left unchanged.
2. **Adjusted owner cash** = the strict owner cash UW-2 used, minus the TTM figure from step 1.
3. **Adjusted three-year mean** = UW-2's three-year mean minus the mean of the same concept's annual values over the same three fiscal years. Where any of those years is missing, the TTM figure from step 1 is used for that year.
4. **Rerun** of UW-2's S1 and S2 and the UW-1 bear case (−3% a year, 7% exit yield) on the adjusted figures, with the same `solve_r` / `solve_g` code.

## Report

- Each company: the concept used, the TTM amount, its share of strict owner cash, and the unadjusted and adjusted results side by side.
- Alphabetical. No thresholds or labels, and nothing is reclassified.
