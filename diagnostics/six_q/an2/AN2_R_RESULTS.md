# AN-2 Part R results: what the filings say about the 12 multi-flag companies

`SHADOW_ONLY`. These are research leads, not buy or sell calls; no validation state is assigned. Plan: `AN2_PLAN.md` (frozen at eaa64b3, before any data).

**Data:** 13 SEC documents, SEC requests 1,833–1,845 (cap 2,400): each company's latest 10-Q (Penguin's is a 10-K), plus Gold.com's 8-K item 4.01. Extraction: `an2_read.py` (`an2_extract.json`).

**Recording:** `an2_metrics.json`, one category per company with exact quotes. `an2_check.py` checks every quote word for word against the rendered filing. **All 34 quotes were found; none is unresolved.**

## Result

| Category | Count | Companies |
|---|---|---|
| Explained by a deal | 3 | Belden (Ruckus), Constellation (Calpine), Dauch (Dowlais) |
| Demand signal | 2 | JFrog, Powell Industries |
| Financing-heavy growth | 3 | Applied Digital, CoreWeave, NuScale (no sales growth: its spending is what is growing) |
| Earnings-quality question | 2 | NVIDIA (longer payment terms for large customers, supply commitments up from $119B to $279B in a quarter), Penguin Solutions (growth tying up cash in inventory and receivables) |
| Distress | 1 | Glucotrack (the company's own going-concern doubt; Nasdaq delisting determination) |
| Governance | 1 | Gold.com (auditor dismissed and KPMG engaged; no disagreements disclosed; clean prior opinions; reason not stated) |

## What this says about the flags

1. **Flags are prompts, not verdicts.** 5 of 12 (three deals, two demand signals) are explained in benign terms by the filing itself. Only Glucotrack is distress on the company's own words.
2. **The dilution flag (B8) is noisy (new defect D18).** In 3 of 9 B8 cases the figure is inflated by mechanics: a switch from loss to profit (JFrog, Penguin) or share-class exchanges (NuScale).
3. **Acquisitions trigger several flags at once (new defect D19).** There is no deal marker, so a large deal looks like a multi-flag anomaly.
4. **The "earnings-quality question" cases need a later check, not a conclusion now.** NVIDIA's and Penguin's receivables and commitments are bets on continued demand. The quarterly re-scan (Part Q) will show whether these flags persist.

These are post-hoc observations from 12 companies, chosen because they had the most flags. They are not a measure of the flags' accuracy; Part T tests that.

## Per company

The verified quotes for each company are in `an2_metrics.json` under `quotes`; the flag-mechanics notes are under `flag_notes`.

## After review 4 (2026-11-12)

Review 4 (C1) found that some B1–B4 flags compared the latest balance sheet with a revenue quarter from years earlier. Re-checked with the current quarter (`an2_c1_current.json`):
- **NVIDIA:** B1, B2, B3 and B4 are not raised. Only B7 stands, so NVIDIA would not have three flags. Its filing still says what the quotes show: longer payment terms for some large customers, and supply commitments up from $119B to $279B. With current revenue, receivables grew about 21 points faster than sales, under the 30-point cut-off.
- **Belden:** B1 and B2 are not raised. Only the debt flag (B9) stands, and the Ruckus deal explains it.

The categories describe what the filings say, and they stand. Two of the twelve companies were on the list only because of the fault.
