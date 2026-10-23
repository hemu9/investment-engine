# Q2 Share-Count Evidence Study: Stage 1 Completion Report

**Status: STAGE 1 COMPLETE. Stage 2 is not authorized and was not started.**

**Scope.** This report covers collection and mechanical results only. It does not interpret filing narratives, assign causes, assess suitability, propose thresholds or synthesize Stage 3. It authorizes nothing.

**References:**
- **Authority:** [`docs/Q2_SHARE_COUNT_SUITABILITY_DECISION_BRIEF.md`](../../docs/Q2_SHARE_COUNT_SUITABILITY_DECISION_BRIEF.md) §10.
- **Preregistration:** [`PREREGISTRATION.md`](PREREGISTRATION.md); `preregistration.json` is unchanged (sha256 `43369aa7…`).
- **Deviations:** three are recorded in the preregistration's §7.
  1. A tooling defect, fixed before any request.
  2. An analysis-stage completion and an idempotence fix, made offline after results were seen.
  3. CSV line endings changed to LF; format only.

## 1. Execution and resources

**Stage 1 timing:** started 2026-10-23T01:15:31Z; collection finished 2026-10-23T01:16:05Z.

**Usage against the limits:**

| Measure | Used | Limit |
|---|---|---|
| HTTP requests (every attempt) | 78 | 600 |
| Downloaded body bytes | 112,107,580 | 2,000,000,000 |
| Collection elapsed time | 33.4 s | 14,400 s |
| Request rate | at most 4 per second (0.25 s interval) | 5 per second |

**The 78 requests:**
- 13 submissions documents;
- 1 older submissions page, for the WMT 8-K listing;
- 32 filing indexes;
- 32 XBRL instances.

**Outcome:** every request succeeded on its first attempt. There were no retries, no access denials and no fetch failures. The stopping condition was "completed within limits".

**Raw data:** 78 raw files (107 MB on disk) are stored under the git-ignored `data/q2_share_count_study/raw/`. Their SHA-256 values and retrieval metadata are in `retrieval_manifest.json`, and the analysis re-verifies every raw file's hash before using it.

**Sources:** SEC EDGAR only. No prices or other sources were used.

**Nothing was created in production:** no production observations, claims, evaluations or canonical records. **V3 was not computed.**

## 2. Case selection (rule applied; selection unchanged)

**Arm A.** All 13 cases were selected by the frozen rule. For 11 of them, the selected original 10-K matches the provisional accession frozen from the S0B3 extract.
- **HD and WMT** resolved to later fiscal years (E = 2026-02-01 and 2026-01-31), outside the extract's period window, as the preregistration anticipated. Both are logged in `discovery_log.jsonl`.
- **Visibility:** every original was visible at d₂.
- **Filings in scope:** each case has one in-scope 10-Q in (E, d₂]. No 10-K/A or 10-Q/A was in scope.
- **8-K filings:** 89 Arm A 8-K/8-K/A filings in (E, d₂] are listed for semantic review and were not fetched.

**Arm B.** All six frozen accessions were collected. The 29 WMT 8-K/8-K/A filings between 2022-03-18 and 2024-03-15 are listed and were not fetched.

## 3. Arm A results (census)

**Views.**
- **V1** is the original 10-K's own entity-level claims.
- **V2** holds all visible claims at d₁ and d₂. In-scope 10-Qs can report the E-instant count as a comparative.
- **V3** was not computed.

**Computed versus unavailable:**
- **Q-1, Q-2 and diluted EPS:** available in all 13 originals.
- **S_E (Q-4):** available in 8. It is absent in 4 (DOW, JNJ, MCD, MRK), and present only as dimensional facts in 1 (WMT, on an equity-component axis). This is the frozen rule operating, not a classification.
- **Consequence:** M-1, M-3 and M-8 are computed for 8 cases and are not computable for 5.
- **Precision:** every extracted fact carries `decimals`; there were no `MISSING_DECIMALS` limitations.

### Arm A: V1 quantities (original 10-K)

| Case | E | Q-1 diluted WA | Q-2 basic WA | Q-4 S_E |
|---|---|---|---|---|
| AAPL | 2025-09-27 | 15,004,697,000 (dec -3) | 14,948,500,000 (dec -3) | 14,773,260,000 (dec -3) |
| AMGN | 2025-12-31 | 542,000,000 (dec -6) | 538,000,000 (dec -6) | 538,800,000 (dec -5) |
| DOW | 2025-12-31 | 711,600,000 (dec -5) | 711,600,000 (dec -5) | ELEMENT_ABSENT |
| HD | 2026-02-01 | 995,000,000 (dec -6) | 993,000,000 (dec -6) | 996,000,000 (dec -6) |
| HON | 2025-12-31 | 642,800,000 (dec -5) | 639,000,000 (dec -5) | 635,300,000 (dec -5) |
| JNJ | 2025-12-28 | 2,429,400,000 (dec -5) | 2,407,400,000 (dec -5) | ELEMENT_ABSENT |
| JPM | 2025-12-31 | 2,781,500,000 (dec -5) | 2,776,500,000 (dec -5) | 2,696,200,000 (dec -5) |
| MCD | 2025-12-31 | 716.4 (dec 1) | 713.4 (dec 1) | ELEMENT_ABSENT |
| MRK | 2025-12-31 | 2,507,000,000 (dec -6) | 2,502,000,000 (dec -6) | ELEMENT_ABSENT |
| SMG | 2025-09-30 | 58,700,000 (dec -5) | 57,600,000 (dec -5) | 57,800,000 (dec -5) |
| TRV | 2025-12-31 | 227,600,000 (dec -5) | 224,200,000 (dec -5) | 217,500,000 (dec -5) |
| UNH | 2025-12-31 | 911,000,000 (dec -6) | 908,000,000 (dec -6) | 906,000,000 (dec -6) |
| WMT | 2026-01-31 | 8,022,000,000 (dec -6) | 7,983,000,000 (dec -6) | DIMENSIONAL_ONLY |

### Arm A: reconciliation (M-1 to M-4)

| Case | M-1 timing drift | M-2 historical dilution | M-3 total proxy error | Offsetting | Tagged increment minus derived |
|---|---|---|---|---|---|
| AAPL | 175,240,000 (+1.186%) | 56,197,000 (+0.380%) | 231,437,000 (+1.567%) | no | 0 |
| AMGN | -800,000 (-0.148%) | 4,000,000 (+0.742%) | 3,200,000 (+0.594%) | yes | 0 |
| DOW | not computable | 0, within reported precision | not computable | — | 0 |
| HD | -3,000,000 (-0.301%) | 2,000,000 (+0.201%) | -1,000,000 (-0.100%), within reported precision | yes | 0 |
| HON | 3,700,000 (+0.582%) | 3,800,000 (+0.598%) | 7,500,000 (+1.181%) | no | 0 |
| JNJ | not computable | 22,000,000 | not computable | — | 102,100,000 |
| JPM | 80,300,000 (+2.978%) | 5,000,000 (+0.185%) | 85,300,000 (+3.164%) | no | 0 |
| MCD | not computable | 3 | not computable | — | 2,999,997 |
| MRK | not computable | 5,000,000 | not computable | — | 0 |
| SMG | -200,000 (-0.346%) | 1,100,000 (+1.903%) | 900,000 (+1.557%) | yes | 0 |
| TRV | 6,700,000 (+3.080%) | 3,400,000 (+1.563%) | 10,100,000 (+4.644%) | no | 0 |
| UNH | 2,000,000 (+0.221%) | 3,000,000 (+0.331%) | 5,000,000 (+0.552%) | no | 0 |
| WMT | not computable | 39,000,000 | not computable | — | 0 |

### Arm A: V2 competing claims, M-5, M-7

| Case | V2 conflicts at d1 / d2 (Q-1, Q-2, Q-4) | EPS-implied interval (M-5) | M-7 tagged changes / later counts at d1; d2 |
|---|---|---|---|
| AAPL | none / none | inputs unavailable | 0 / 1; 1 / 3 |
| AMGN | none / none | inputs unavailable | 0 / 1; 1 / 4 |
| DOW | none / none | inputs unavailable | 0 / 2; 0 / 4 |
| HD | none / none | inputs unavailable | 0 / 1; 1 / 4 |
| HON | none / none | inputs unavailable | 0 / 1; 1 / 5 |
| JNJ | none / none | inputs unavailable | 0 / 1; 0 / 2 |
| JPM | none / none | [2,780,574,282.1, 2,781,963,527.4]; Q-1 inside: yes | 0 / 1; 0 / 2 |
| MCD | none / none | inputs unavailable | 0 / 1; 2 / 2 |
| MRK | none / none | [2,505,696,636.9, 2,509,140,893.5]; Q-1 inside: yes | 0 / 1; 1 / 2 |
| SMG | none / none | inputs unavailable | 0 / 1; 0 / 3 |
| TRV | none / none | [227,519,591.8, 227,602,552.4]; Q-1 inside: yes | 0 / 1; 3 / 4 |
| UNH | none / none | inputs unavailable | 0 / 1; 2 / 4 |
| WMT | none / none | inputs unavailable | 0 / 1; 1 / 3 |

### Arm A: M-8 denominator-only sensitivity (total proxy error ε; Δm*/m* = ε·w)

| Case | ε (total) | w = 0.50 | w = 1.00 | w = 2.00 |
|---|---|---|---|---|
| AAPL | +1.567% | +0.783% | +1.567% | +3.133% |
| AMGN | +0.594% | +0.297% | +0.594% | +1.188% |
| DOW | not computable | — | — | — |
| HD | -0.100% | -0.050% | -0.100% | -0.201% |
| HON | +1.181% | +0.590% | +1.181% | +2.361% |
| JNJ | not computable | — | — | — |
| JPM | +3.164% | +1.582% | +3.164% | +6.327% |
| MCD | not computable | — | — | — |
| MRK | not computable | — | — | — |
| SMG | +1.557% | +0.779% | +1.557% | +3.114% |
| TRV | +4.644% | +2.322% | +4.644% | +9.287% |
| UNH | +0.552% | +0.276% | +0.552% | +1.104% |
| WMT | not computable | — | — | — |

**Reading the tables.** Every number above is a mechanical difference between tagged values.
- **The M-3 column is the measured total.**
- **Offsetting** means |M-1| + |M-2| > |M-3|.
- **M-8** is the denominator-only sensitivity of §9.6 on the fixed illustrative w grid. It is not the effect of any intervening transaction, and it uses no prices.
- **The EPS-implied interval** assumes an exact numerator. It is computable only where the frozen numerator element (`NetIncomeLossAvailableToCommonStockholdersDiluted`) is tagged, which is 3 of 13 cases.
- **M-6:** no tagged split-ratio facts occur in the Arm A filings.
- **M-7:** every tagged change is listed in `arm_a_measurements.json`. Where none appears, the statement is "none found in the named sources", never "none occurred".

## 4. Arm B results (retrospective)

**Views.** There is one view per accession, at its availability bound. Later claims never enter earlier views. No cause is examined or assigned.

**What the views show:**
- **MCD:** a *previously flagged scale discrepancy*. The third view holds both reported values as conflicting claims.
- **WMT:** the third view also holds both values. The 2024 filing carries a tagged split-ratio fact of 3. That fact is listed for semantic review, not treated as an established cause.

| Group | View at (B) | Accession | Own claim (decimals) | Ratio to original | Visible distinct values | Tagged split-ratio facts |
|---|---|---|---|---|---|---|
| MCD-FY2021-DILUTED | 2022-02-24T23:59:59-05:00 | `0000063908-22-000011` | 751,800,000 (-5) | 1 | 751,800,000 | none |
| MCD-FY2021-DILUTED | 2023-02-24T23:59:59-05:00 | `0000063908-23-000012` | 751,800,000 (-5) | 1 | 751,800,000 | none |
| MCD-FY2021-DILUTED | 2024-02-22T23:59:59-05:00 | `0000063908-24-000072` | 751.8 (1) | 0.000001 | 751.8, 751,800,000 | none |
| WMT-FY2022-DILUTED | 2022-03-18T23:59:59-05:00 | `0000104169-22-000012` | 2,805,000,000 (-6) | 1 | 2,805,000,000 | none |
| WMT-FY2022-DILUTED | 2023-03-17T23:59:59-05:00 | `0000104169-23-000020` | 2,805,000,000 (-6) | 1 | 2,805,000,000 | none |
| WMT-FY2022-DILUTED | 2024-03-15T23:59:59-05:00 | `0000104169-24-000056` | 8,415,000,000 (-6) | 3 | 2,805,000,000, 8,415,000,000 | 3 |

## 5. Extraction limitations, kept separate from mechanical findings

**Extraction limitations.** These concern the data's form, not its economic meaning:
1. **JPM:** one `AMBIGUOUS_CONTEXT`. Two different values of `CommonStockSharesIssued` (4,104,900,000 and 4,104,933,895) appear at the prior-year instant 2024-12-31 in the original 10-K. Neither is used, and E is unaffected.
2. **S_E absent:** the period-end count is `ELEMENT_ABSENT` in 4 originals and `DIMENSIONAL_ONLY` in 1.
3. **Frozen EPS numerator element absent:** in 10 of 13 originals, so the EPS-implied interval could not be computed there. The element list was not extended.
4. **Q-7 absent:** `AntidilutiveSecuritiesExcludedFromComputationOfEarningsPerShareAmount` is `ELEMENT_ABSENT` as an entity-level fact in 5 originals.

**Mechanical findings.** These are values as tagged, with no interpretation:
1. **MCD 2025 10-K:** the diluted and basic weighted averages are tagged as 716.4 and 713.4 (`decimals=1`), while the tagged increment is 3,000,000 and the cover-page count is 710,398,642. The quantities therefore differ by about six orders of magnitude within one filing.
2. **JNJ 2025 10-K:** the tagged increment (124,100,000) differs from diluted minus basic (22,000,000) by 102,100,000.
3. **Arm A V2:** no competing claim differs from V1 for Q-1, Q-2 or Q-4 at d₁ or d₂.
4. **Offsetting components:** AMGN, HD and SMG.
5. **Within reported precision:** HD's total proxy error (−1,000,000 with `decimals=-6`) and DOW's zero dilution difference.
6. **Arm B, MCD:** the third view's value is 10⁻⁶ of the original.
7. **Arm B, WMT:** the third view's value is exactly 3 times the original, and the same filing tags a split-ratio fact of 3.

## 6. Items requiring semantic review (Stage 2; none classified)

**Where they are listed:** `semantic_review_items.csv`, 153 items. None has been classified.

**By category:**
- **89** Arm A 8-K/8-K/A filings in (E, d₂]: possible share or financing events.
- **29** WMT 8-K/8-K/A filings in the Arm B window: possible split announcements.
- **13** Arm A cases: the original 10-K's EPS and equity notes, to explain the M-1 and M-2 components.
- **13** Arm A cases: untagged repurchase or issuance disclosures in (E, d₂], which are M-7 text findings.
- **2** cases with quantities only in dimensional form:
  - WMT's S_E, on the equity-component axis;
  - HON's treasury shares.
- **2** differences between the tagged increment and diluted minus basic (JNJ, MCD).
- **1** in-filing order-of-magnitude difference between totals (MCD).
- **2** Arm B cause hypotheses (MCD, WMT).
- **1** Arm B tagged split-ratio fact (WMT, 2024 10-K).
- **1** ambiguous context (JPM).

## 7. Not done (not authorized)

- Stage 2 human or model review.
- Interpretation of any filing narrative or tagged ratio.
- Causes, suitability, thresholds or tolerances.
- V3 (production resolution).
- The Stage 3 synthesis.

Q2 remains unresolved, and every gate is unchanged.

## 8. Reproduction

**From the repository root:**

```text
.venv/bin/python -m unittest diagnostics/q2_share_count_study/test_study.py    # 21 synthetic checks, no network
.venv/bin/python diagnostics/q2_share_count_study/study.py analyze              # offline; re-verifies raw-file hashes
```

**Notes:**
- `analyze` needs the git-ignored raw files listed in `retrieval_manifest.json`. They can be re-collected only under a new authorization.
- `fetch` must not be re-run under this authorization.

## 9. Correction (2026-10-23 UTC): diagnostic defects, measured impact

**What happened.** The owner reproduced four defects in the Stage 1 analysis code. They were fixed offline, using only the existing hash-verified downloads, and recorded as deviation 4 in [`PREREGISTRATION.md`](PREREGISTRATION.md).

**The original outputs** in this directory, and §1–§8 above, are preserved unchanged.

**The corrected outputs** are in [`corrected/`](corrected/):
- the measurement tables;
- `availability.csv`;
- `semantic_review_items.csv`, which now carries an `origin` column;
- `limitation_log.csv`;
- `analysis_run.json`;
- `comparison.json`.

Each defect was first reproduced against the exact Stage 1 code (`corrected/reproduction_stage1_defects.txt`).

### 9.1 The defects

1. **Within-filing disagreement vanished from V2.** A filing with two different eligible values contributed no claims.
2. **Equal numbers were reported as a conflict.** Numerically equal values spelled differently ("100" and "100.0") were reported as conflicting.
3. **Precision depended on document order.** With equal values declaring different `decimals`, the precision used depended on which fact came first.
4. **Increment concepts were summed.** The tagged increment concepts were added into one sum, with no composition rule.

### 9.2 Measured impact on the observed sample

**Unchanged.** These were measured, not assumed:
- all 182 Arm A V1 entries (13 cases × 14 quantities): status, value and declared precision;
- all 78 Arm A V2 entries: conflict, distinct numeric values and contributing filings;
- all 39 reconciliations (M-1 to M-3): difference, half-width, within-precision flag and relative size;
- the offsetting flags, EPS intervals and M-8 grids;
- all six Arm B views: own claim, visible conflict, distinct values, ratio to the original and per-filing reconciliation;
- the limitation log and `availability.csv`;
- `facts.csv`, which is byte-identical.

**What the sample contained:**
- no within-filing disagreement for any measured key. The one `AMBIGUOUS_CONTEXT`, JPM's shares issued at 2024-12-31, is not a measured key;
- no numerically equal values with different spellings;
- no differing precision declarations: all 89 available V1 measurements carry a single declaration;
- exactly one of the listed increment concepts per case.

**Defects 2–4 therefore did not alter any reported number here.** Defect 1 could not have affected the measured keys in this sample.

**Changed:**
1. **V2 records are listed individually.** V2 now enumerates every record with its provenance. In 42 of the 78 Arm A V2 entries, and in the Arm B views, the corrected output lists more records than the original listed claims.
   - The additional records are the same facts repeated within one instance document, with the same context and value.
   - They are listed individually and are **not** independent corroboration.
   - Conflicts and distinct values are unchanged.
2. **The increment column is now per concept.** The report's "Tagged increment minus derived" column (§3) came from a sum. It is now a per-concept comparison. Because each case tagged exactly one listed concept, every value in that column is unchanged, including JNJ (102,100,000) and MCD (2,999,997).
3. **Two review items are reworded, and none is added or removed.** The JNJ and MCD items now name their single concept. The total stays at 153:
   - 146 preregistered;
   - 6 post-result triggers, labelled as such;
   - 1 extraction limitation.

### 9.3 Statements in §3–§6 that this correction qualifies

- **"V2 holds all visible claims"** (§3) was not guaranteed by the original code, which would have omitted within-filing disagreements. For this sample it is now verified: no measured key had one.
- **"No competing claim differs from V1"** (§5, item 3) is confirmed on exact numeric comparison.
- **"Within reported precision"** (§5, item 5) for HD and DOW rests on single precision declarations. It is confirmed.

**What has not changed:** V3 remains uncomputed, no Stage 2 work was done, and no cause, suitability judgment or threshold was produced.
