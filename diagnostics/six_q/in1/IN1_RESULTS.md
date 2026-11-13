# IN-1 results

**Plan:** `IN1_PLAN.md` (8c97491). `SHADOW_ONLY`. **Not independently reviewed.**

## Part A: broad screen today
`in1_screen.json`. 680 BT-1 universe companies at the 2026-11-10 close: 380 evaluated, 224 green on both bases, 158 with no price (no ticker today).

## Part B: insider buying since 2026-07-01
`in1_recent.json`. 77 companies had open-market purchases dated 2026-07-01 or later in Forms 4 filed to 2026-09-30. At 22 of them, two or more officers or directors bought. Several of the largest totals are 10%-owner purchases (for example RSG and LEN), shown separately on the page.

## Part C: point-in-time test (`in1_test.json`)
Data: 20 Form 3/4/5 data sets, 2016q4–2021q3 (SEC count 1792 of 2,400). The 2021 date lacks filings from 2021-10-01 to 2021-11-10. Universe: BT-1's, priced within 7 days after T.

| Group vs G0 | All rows | Each company once | Without 2018 | Relative to each date's median | Share beating the index |
|---|---|---|---|---|---|
| G1: at least one officer or director bought | -36.7% (n=915) vs -32.0% (n=1306) | -32.1% vs -28.3% | -36.5% vs -32.1% | -2.6% vs +1.4% | +35.1% vs +36.0% |
| G2: two or more | -38.4% (n=453) vs -32.0% (n=1306) | -36.7% vs -28.3% | -36.0% vs -32.1% | -2.6% vs +1.4% | +34.9% vs +36.0% |

By date (5-year median excess, G1 vs G0): 2017-11-10: -22.2% vs -15.2%; 2018-11-09: -40.8% vs -31.1%; 2019-11-08: -54.2% vs -45.1%; 2020-11-10: -31.9% vs -43.9%; 2021-11-10: -45.4% vs -31.8%.

**Reading.** In this sample, companies with officer or director open-market buying in the prior 12 months did **not** do better over five years. They did slightly worse on every robustness cut, and better on only 1 of 5 dates (G1). This is evidence against using insider buying alone as a signal for large companies. It is not proof.

**Limits.** The same as BT-1: survivorship (no ticker means unknown), overlapping windows, and large companies only. There is no size weighting of purchases. The analysis has not been independently reviewed.

## Correction after review 4 (2026-11-12)

The "Reading" paragraph above says insider-bought companies "did slightly worse on every robustness cut". That overstates it.
- The middle values are as reported: −36.7% (n=915) against −32.0% (n=1,306).
- **The averages point the other way:** +1.9% against −3.4% (recomputed from `in1_test.json`).
- The share beating the index is level: 35.1% against 36.0%.
- The robustness cuts reuse the same rows, so they are not independent confirmations.
- Review 4 resampled companies 2,000 times. The middle gap's 95% range was −16.4 to +4.5 points.

**Supportable reading:** no evidence that insider buying alone helped large companies. The page now says this.

Also corrected on the page: 512 companies were measured (402–466 per date), not "about 680".

## After BT1-AM-3 (2026-11-12, owner-approved ticker fix)

Preferred shares and notes are now skipped when choosing a ticker. Part C:
- middle 5-year result −36.2% vs −31.3% (n 915 vs 1,303);
- averages +2.4% vs −2.7%.

Same reading. Details: `bt1/BT1_AM3_EFFECT.md`.
