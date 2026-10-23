# Q2 Stage 2 pilot: owner disposition (2026-10-23)

**Recorded at:** branch head `1e77873`.

**What is preserved unchanged:**
- the frozen requests, responses, ledger, checks, comparisons and `PILOT_REPORT.md`;
- `REPORTING_CORRECTIONS.md`;
- `SOURCE_CHECK_MEMO.md`.

## Disposition of the decision list in `SOURCE_CHECK_MEMO.md`

**What D-1 to D-5 are.** They are **accepted as narrow, cited documentation observations**: owner-reviewed source descriptions of one filing each.

**What they are not:**
- blinded adjudications;
- canonical claims;
- normalization rules;
- approvals to change any Stage 1 measurement.

| Item | Accepted | Limits |
|---|---|---|
| **D-1, MCD** | The 2025 weighted averages are displayed in millions, while their literal tags carry unscaled values (713.4 and 716.4 shares); the increment tag has `scale="6"`. | No inference of the filer's intent. No value is corrected. |
| **D-2, MCD execution** | The reader supplied no answers. The verifier's surviving readings (MCD-1, MCD-3) stand alone. | No reconstruction of the missing answers. No claim of agreement. |
| **D-3, WMT** | The single fact `f-367`: value 7969000000 shares (displayed 7,969 in millions), instant 2026-01-31, `StatementEquityComponentsAxis=CommonStockMember`, and its demonstrated placement in the "Common Stock / Shares" balance cell. | Whole-component semantics and the taxonomy associations remain **qualified**. |
| **D-4, WMT narrative** | The coarse Note 3 count ("8.0 billion") is itself tagged (`SharesIssued`/`SharesOutstanding`, `decimals="-8"`) and dimensional on `StatementClassOfStockAxis=CommonStockMember`. The correction to the reader's overstatement is preserved. | The two counts are not reconciled, and neither substitutes for the other. |
| **D-5, JNJ** | The displayed row and period associations; the separately tagged positive deduction (`jnj:SharesWhichCouldBeRepurchasedUnderTreasuryStockMethod`, `102100000`); the displayed arithmetic (2,407.4 + 124.1 − 102.1 = 2,429.4; displayed net 22.0). | No general concept interpretation is adopted. The tagging is not characterized as erroneous without the missing evidence. |

**D-6, deferred.**
- No instrument proposal is commissioned: no schema redesign, broader extraction coverage, metadata redesign or further pilot.

**D-7, authorized.**
- **The item:** one additional pending, post-result review item, **PILOT-POST-1**, for the JNJ antidilutive-row observations. It is recorded in [`post_result_review_items.json`](post_result_review_items.json).
- **Its status:** it was outside the pilot questions. It links citations J-2, J-13 to J-18, and it assigns no cause and no resolution.
- **Kept separate:** it is outside the frozen 153-item Stage 1 queue, which is not rewritten.

## Current status

- **Pilot:** **closed**.
  - Execution: 6 of 6 Messages calls and 6 of 6 token counts; ledger charge US$1.494896.
  - No further calls, collection, retries or participants are authorized. Unspent budget authorizes nothing.
- **Review items:**
  - **Stage 1:** 153, all pending, unchanged.
  - **Post-result:** 1, PILOT-POST-1, pending.
- **Readings:** none adopted. D-1 to D-5 are documentation observations only.
- **Q2 is unresolved.** Nothing is approved in any of these areas:
  - a suitability criterion;
  - a standalone consumer policy;
  - a U6 amendment;
  - a data-normalization implementation;
  - activation.
- **Gates:** all existing gates are unchanged. Outputs remain `SHADOW_ONLY`, TTM valuation is disabled, `methodology_v2.5` is inactive, and the S0 gate is not passed.
