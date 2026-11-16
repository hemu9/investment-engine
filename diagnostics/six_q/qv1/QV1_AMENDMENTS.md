# QV-1 amendments (dated; QV1_PLAN.md is not edited)

## QV1-AM-1 (2026-11-16, before any QV-1 data or result): which framework version Part B uses

BT-1's stored rows (`bt1_screen.json`) were computed before two fixes:
- D23 (BT-1's size classes used the deflator the wrong way round; fixed in `bt1.run_one`, and BT-1 was not rerun at the owner's request);
- FX-2 (D5, D6, D13–D17 in `sixq4`).

Those rows also lack the size class and revenue that G1–G3 need. The plan's "inputs unchanged" is therefore read as follows:
- the **data** inputs are unchanged: point-in-time companyfacts (filed ≤ T), BT-1's tickers, prices and outcome rows;
- G1–G3 are **computed** on today's fixed framework, as §1 already requires for the strength score (`bt1.run_one`'s steps, fixed deflator, `compute4` with FX-2).

**G4 stays as the plan states:** BT-1's stored survivors. Check 3 compares it with BT-1's reported survivor list.

**Robustness:** "G4-fixed" (lopsided and S2 > 0 under today's framework) is reported beside it, labelled, and is never used as a criterion.

**Why:** this choice was made from the code's history, before any QV-1 number existed. It changes no criterion.

## QV1-AM-2 (2026-11-16, before any result): inflation data for 2007–2015

M3 and Part A's outcome are in real terms. The stored CPI starts in 2015, so one BLS request fetches CUSR0000SA0 for 2006–2015, in the same form as BT-1's.

## QV1-AM-3 (2026-11-16, before any result): implementation choices the plan left open

All of these were decided when the code was written, before any QV-1 measure, tier or outcome was computed.

1. **Per-measure minimums:**
   - M1, M2 and M4 need at least 4 fiscal years in FY−4..FY0;
   - M3 needs at least 3 year-over-year changes between fiscal years 330–400 days apart;
   - M5 needs diluted shares at FY0 and at a year at least 3 years earlier.
2. **Ranks:** percentile ranks with tied values sharing the mid rank. Thirds are taken by score order, with ties broken by CIK.
3. **Look-ahead guard for Part B:** Δ for date T uses Part A outcomes **as reported by T** (facts filed on or before T), and only windows with S + 5 years ≤ T. Part A's own descriptive table uses outcomes as reported today.
4. **Outcome window:**
   - The FY+5 end is the annual end within 25 days of FY0 + 5 years.
   - A change of revenue concept between adjacent years with a jump outside 0.5–2× is a "revenue concept break", reported as unknown (as QR1-AM-2).
   - Real terms use the average CPI of the 12 months ending in the fiscal year's last month.
5. **Strong companies with owner cash not positive:** g\* is undefined for them, so they are in neither G1 nor G2. They are counted and reported.
6. **"Date's median":** the median 5-year return of BT-1's evaluated rows at that T (`bt1_output.json`). "Each company once" means the first date the company is in the group, as BT-1.
7. **Financials** (SIC 6000–6999) are not scored, in either part.

## QV1-AM-4 (2026-11-16, owner decision, before any return was joined): two labelled variants of the strength score

The owner pointed out that the strength score is subjective and approved two variants ("let's make these changes"). They are **robustness only**: they are reported beside the result and can never change the verdict.

- **(a) sector:** percentile ranks within SIC divisions. A division with fewer than 15 scored companies at a date is ranked in one pooled "small divisions" group. This removes the tilt toward asset-light industries.
- **(b) upkeep_score:** M1 and M2 use upkeep owner cash (operating cash − min(capex, D&A) − stock pay, the framework's upkeep basis) in place of strict owner cash. This removes the penalty on reinvestment.

Each variant gets its own Part A tiers, its own Δ (same timing rule) and its own G1–G3, scored on the same three criteria. The result is shown as "would read".

**Disclosure.** Part B's progress lines had already printed the primary definition's Δ values for 2017–2020 when this was decided:
- Strong: +1.3 to +1.5 points a year;
- Weak: −2.2 to −2.7 points a year.

Those are Part A growth spreads. **No stock return had been joined or seen.** Part B was stopped and both parts are rerun with the variant fields.

## QV1-AM-5 (2026-11-16, during the rerun; no effect on QV-1): CPI 2023 added to the loader

QD-1 found that the stored CPI skips 2023 (noted earlier in QR-2), so M3 was missing for every company scored on today's figures. One BLS request fetched 2023 and `qv1_fetch.cpi_months` now includes it.

QV-1's own dates use fiscal years ending no later than early 2022, so no QV-1 measure or outcome uses a 2023 month. Part A was already running on the old loader; Part B starts on the new one. The results are identical either way.
