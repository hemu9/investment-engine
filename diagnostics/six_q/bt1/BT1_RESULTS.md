# BT-1 results: does the screen pick better outcomes? (reviewed)

**Status:** results after independent review 3 (`review/SQ_REVIEW_3_BT1.md`) and amendments BT1-AM-1 and AM-2. The earlier draft is kept unedited as `BT1_RESULTS_DRAFT.md`.
- Plan: `BT1_PLAN.md`. Every row is in `bt1_output.json`.
- `SHADOW_ONLY`: this evaluates the filter, not any company.

## Finding

**In this point-in-time sample of large US-GAAP companies (2017–2021), none of the screen's groups (price needs ordinary growth, lopsided on price, survived both stress tests, not screened out) showed a consistent edge over five years against the S&P 500 total-return index.** The direction of every comparison changes with reasonable cuts of the data.

- This is evidence that **the test found no edge**, not proof that none exists.
- There is **no evidence that the stress tests (S2) picked better outcomes**.

## Pooled medians and robustness (5-year excess return vs ^SP500TR)

| Group | Compared with | All rows | Each company once (n) | Without 2018 | Relative to each date's median |
|---|---|---|---|---|---|
| Green on both bases | the rest | -32.0% vs -32.1% | -27.7% vs -24.4% (320/231) | -34.5% vs -33.0% | +0.5% vs -2.2% |
| Lopsided on price | green, not lopsided | -31.5% vs -32.1% | -28.9% vs -20.6% (229/200) | -31.5% vs -39.4% | +0.5% vs +0.5% |
| Survivor of both stress tests | lopsided, not survivor | -34.0% vs -23.6% | -28.3% vs -33.0% (150/144) | -31.9% vs -30.6% | -4.9% vs +7.9% |
| Not screened out | the rest | -31.5% vs -32.1% | -33.9% vs -27.7% (148/369) | -37.1% vs -33.8% | +2.8% vs -0.8% |

**Universe:** threshold $5B (2015 dollars), 680 companies. **Unknown** (no price at T, including the 13 late-price rows under AM-1), by date: 2017-11-10: 126; 2018-11-09: 123; 2019-11-08: 111; 2020-11-10: 87; 2021-11-10: 71.

## Limitations that matter

- **Survivorship:** 13% to 23% of each date's universe has no ticker today. Those companies cannot be screened or measured. Companies that later failed or were acquired are therefore largely missing, and nobody can say which groups they would have joined.
- **Stale inputs:** about a third of evaluated rows (61% at 2018) were screened on fiscal-year figures even though a later 10-Q had been filed by T. This happens when one item's quarterly figure can't be read (the SQ-3 all-or-nothing rule). It blurs any real difference between groups.
- **Coverage:** fewer than half of each date's universe is evaluated. The rest are financials, foreign filers, companies without readable revenue or stock-pay tags (more at 2017–2018), and share-scale exclusions.
- **Overlapping windows:** the five dates overlap, so they are not independent. No statistical significance is claimed. Means and medians disagree because a few very large winners dominate the means.
- **Inference, not tested:** the whole sample trails the index by about 30 points at the median. That is consistent with a concentrated index, but it is an inference.
- **Known screen defects included:** the test measures SQ-4 as it is, defects and all (E-6). "No edge" may partly reflect input quality, not only the idea behind the screen.
