# Review 3 — Stage 2 (comparison with the stored outputs)

Written 2026-11-11T20:05Z, after `stage1.md` (2026-11-11T07:41Z). Frozen copy: `tree/` at b13285c. Scripts: `review3/scripts/`.

## 1. Stage 1 against the stored numbers

| Item | Mine (Stage 1) | Stored | Difference |
|---|---|---|---|
| ADBE TTM revenue / OCF / capex / SBC ($M) | 25,970 / 10,806 / 214 / 2,071 | same (`sixq3_output.json`) | none |
| ADBE TTM owner cash | 8,521.0 | 8,521.0 | none |
| ADBE FY owner cash 2023 / 2024 / 2025 | 5,224 / 6,040 / 7,910 | same (`uw2_output.json`) | none |
| ADBE diluted shares | 395.5M (latest quarter) | 395.5M | none. The code uses the latest quarter's weighted diluted count. Cover page is 389.2M |
| ADBE market value | $93,615M | $93,614.8M | none |
| ADBE bear / from 3-year mean / break-even | +7.37% / +3.23% / −9.27% | +7.37% / +3.23% / −9.27% | none |
| GDDY TTM revenue / OCF / capex / SBC | 5,180.6 / 1,772.3 / 28.5 / 289.6 | same | none |
| GDDY TTM owner cash | 1,454.2 | 1,454.2 | none |
| GDDY FY owner cash 2023 / 2024 / 2025 | 709.3 / 961.2 / 1,257.7 | same | none |
| GDDY diluted shares / market value | 125.696M / $14,220M | 125.696M / $14,220M | none |
| GDDY bear / from 3-year mean / break-even | +9.17% / +3.31% / −10.69% | +9.17% / +3.31% / −10.69% | none |
| ACM TTM revenue / OCF / capex / SBC | 15,393.5 / 365.4 / 161.9 / 41.9 | 16,139.6 / 821.6 / 136.7 / 61.4 (fiscal 2025, flagged `ttm_basis: FY0`) | the D10 defect; `recheck_survivors.json` has my figures |
| ACM TTM owner cash | 161.6 | 623.5 stored; 161.6 in the recheck | recheck agrees with mine |
| ACM shares / market value | 128.564M / $9,080M | 133.311M / $9,415.8M (fiscal-2025 weighted count) | stored uses year-old share count |
| ACM bear on latest 12 months | −12.3% (at $9,080M) | −12.7% ("at stored market value" $9,416M); −12.3% at the cover count | explained by the share count; the page shows −12.7% |
| ACM bear from 3-year mean | +2.9% (at $9,080M) | +2.4% (at $9,416M) | same cause |
| ACM break-even change | +9.6% a year (needs growth) | −5.5% stored (stale) | stale figures |
| TTD code-P purchases | 4 rows, 6,000,000 sh, $148.10M, $23.49–25.08, 2026-03-02..04, CEO | same | none |
| UBER code-P purchases | $16.91M; CEO 141,000 sh × $70.96 = $10.005M on 2026-09-10 | same | none |
| ADBE code-P purchases | 1 row, director, 10,000 × $194.51 = $1.945M, 2026-06-25 | same | none |
| GDDY code-P purchases | none | none | none |

Insider prices fall inside each day's stored low–high range (ADBE 191.80–199.30; TTD 22.88–25.59; UBER 69.24–73.48).

## 2. Per pass

**UW-2 / close refresh.** Code matches `UW2_RULES.md`. `uw2_checks.py:48` uses `dt.date.today()`, so C1 is not reproducible on a later date. `UW2_RESULTS.md` still shows the live-price table; the close figures are only in `CLOSE_REFRESH_2026-11-10.md`. C1/C2 are labelled post hoc for UW-2.

**BS-1.** 54 included, 20 underwritten, 7 lopsided including NTNX (withheld). `bs1.py:82` compares the price label as a string; all 54 sessions are 16:00–16:03 New York, so it works here. `BS1_RESULTS.md` still lists ACM as "the only company positive in both tests" with no pointer to the later correction.

**BK-1.** All four priority claims reproduce. Gap files: I parsed all 11 XML documents, both tables, all codes. ADBE: only M and F (vesting and tax withholding). GDDY: 5 code-S rows, 10b5-1 flag set. `bk1.py:141` and `bk1_gap.py:26` count only form type "4": ACM has a Form 3 filed after 2026-09-30, and GDDY has five Forms 144, so "no newer insider filings" (ACM) is loose. `cand_page.py:235` says purchases "between" the window dates; the window is by filing date, and three rows are older trades (CDNS 2025-03-28, FTNT 2023-12-15, NVT 2025-08-13). The UBER 4/A in 2026q2 holds only a code-F row, so nothing is double counted.

**DD-1.** All 16 quotes found verbatim (my own run). The check (`dd1_check.py:24`) confirms that the strings in `numbers` are in the quote; it does not check the structured fields (`value_usd_b`, `yoy`, `arpu`, …) that the page prints. I checked those by hand: all agree. Ex-Semrush growth: (27.10 − 0.48)/24.08 − 1 = 10.5%; (27.50 − 0.48)/24.74 − 1 = 9.2%. Hosting rows are the quarter columns: 14, 16, 22 points of total changes of 10%, 16%, 24%.

**GD-1.** All 10 quotes found verbatim. Semrush is not mentioned in the Adobe release. No results file.

**VH-1.** ADBE and GDDY multiples reproduce (table in the report). GDDY 2020–2022 have no multiple because the diluted share count is not tagged, not because spare cash was absent.

**SW-1.** Matches plan. Only INTU and TTD tag one of the three concepts.

**TF-1.** Matches plan. 17 of 19 stay on fiscal-year figures. My own date-matched 12-month figures for those 17 are in `scripts/stale17.py`.

**cand/.** Survivor rule (`cand_page.py:95-97`): bear > 0, S2 > 0, not stale. Applied to the 13 as coded. `recheck_survivors.py` calls itself "independent-code"; it is the same author's second implementation, labelled post hoc.

**Snapshot.** All 11 input hashes match the files in the tree. One commit (1baea87).

**textify.** 300,000 random strings with collapsed spaces: no difference between the two patterns. Without collapsing they differ, as the comment says. 14 survivor documents render identically. GNRC was never compared (stated).

**Freeze order.** Plan commits precede the first manifest fetch for BS-1, BK-1, DD1-AM-1, BK1-AM-1, TF-1, VH-1 and GD-1 (by 2 to 200 seconds). Push times not checkable.

## 3. Things found (details in REVIEW_3.md)

- Adobe debt: `LongTermDebt` 4,766 is the non-current part; `DebtCurrent` 1,597 is separate. Net position −$724M, not +$873M.
- GoDaddy "no spare cash" 2020–2022 on the page is wrong: $506.6M, $570.3M, $655.6M.
- GEV on 12-month figures is lopsided by the page's own rule; CMI sits at +0.01%.
- SQ-4 proposal: CEG, JCI and WMB have no facts at all from their latest 10-Q in companyfacts; TT tags a different cash concept.
- GoDaddy paid $16M cash tax on $1,020M pre-tax income in 2025; federal NOLs $2.43B.
- Adobe's own FY2026 ARR target implies about 8.3% ex-Semrush.
