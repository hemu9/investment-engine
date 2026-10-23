# Q2 Share-Count Evidence Study: Stage 0 Preregistration

**Status: FROZEN** at 2026-10-23 UTC, before any SEC request. This is a measurement exercise only.
- **Authority:** [`docs/Q2_SHARE_COUNT_SUITABILITY_DECISION_BRIEF.md`](../../docs/Q2_SHARE_COUNT_SUITABILITY_DECISION_BRIEF.md) §10, the owner's authorization of Stage 0 and Stage 1.
- **Design:** §9 of that brief at commit `206bbf06279240121180779754749a9b7da75dc4` (design Revision 4).
- **Out of scope:** this study approves no Q2 operational rule, threshold, S0d, U6 amendment, production implementation or activation.
- **Stage 2 is not authorized.** No human or model participation, no interpretation of filing narratives, no causes, no suitability assessment, and no threshold.

## 1. Frozen artifacts

**The machine-readable record** is `preregistration.json`, with sha256 `43369aa7d8e55eadfb237f786526632f5fe60224025fd04d8e9985d459cf13c2`. It freezes:
- the design revision;
- the source-extract path and hash;
- the issuer set;
- the Arm A selection rule and the provisional accessions;
- Arm B's six frozen accessions;
- the temporal rules, element list and extraction rules;
- the measurements and output formats;
- the limits and the limitation taxonomy.

`study.py` refuses to collect or analyse if any frozen parameter in its source differs from this file.

**Source extract:** `diagnostics/s0b3_restatement_incidence/in_scope_facts.csv`, with sha256 `394678c567626c86340c2b3dac93dd5de732dd965f131e5481a49b08af28b322`. It is identical to `master`.

**Tooling at freeze:**
- `study.py`, sha256 `aa63d051381a610560be550893eab56859b0b3c1d7646fc9aded4b9111dd2b65`;
- `test_study.py`, sha256 `8034c8eed44103303ae20f27b9286e82c4b1971cf18d7871528cecf31a6259ac`.

Both use the standard library only and import nothing from `src/`.

## 2. Cases

**Arm A, census:** one case per issuer in the frozen DEVELOPMENT set: AAPL, AMGN, DOW, HD, HON, JNJ, JPM, MCD, MRK, SMG, TRV, UNH and WMT.
- **The rule:** among the issuer's EDGAR submissions with form exactly `10-K`, the filing with the latest `reportDate` whose availability bound B is at or before T₀ = `2026-10-01T00:00:00Z`. E is that `reportDate`.
- **Provisional accessions.** These were frozen from the extract for issuers whose latest annual period falls in the extract's period window. Stage 1 confirms them against submissions metadata.
- **When the rule differs from a provisional accession,** the rule governs and the difference is logged. Case selection itself never changes, and missing cases are never replaced.
- **Expected differences.** For WMT (provisional E = 2025-01-31) and HD (provisional E = 2025-02-02), a later fiscal year outside the extract's window is expected. That is the rule operating, not a selection change.

**Arm B, retrospective:** exactly two groups, each with three frozen 10-K accessions.

| Group | Accessions (filing date, reported value) |
|---|---|
| WMT diluted weighted average, 2021-02-01..2022-01-31 | `0000104169-22-000012` (2022-03-18, 2,805,000,000); `0000104169-23-000020` (2023-03-17, 2,805,000,000); `0000104169-24-000056` (2024-03-15, 8,415,000,000) |
| MCD diluted weighted average, 2021-01-01..2021-12-31 | `0000063908-22-000011` (2022-02-24, 751,800,000); `0000063908-23-000012` (2023-02-24, 751,800,000); `0000063908-24-000072` (2024-02-22, 751.8) |

The cutoff is T_B = `2026-10-01T00:00:00Z`.
- **MCD** is a previously flagged scale discrepancy, not an established economic share change.
- **Causes** are not investigated in Stage 1.

## 3. Temporal and claim rules

**Availability bound.** B = 23:59:59 at UTC−05:00 on the EDGAR `filingDate`. Instance-document facts carry no separate `filed` field. The acceptance instant is recorded beside B.

**Arm A cutoffs:**
- d₁ = B(original 10-K);
- d₂ = 23:59:59−05:00 on the calendar date E + 180 days.

If B(original) is later than d₂, the result is `ORIGINAL_NOT_VISIBLE_AT_CUTOFF`. No cutoff is moved.

**Arm B views.** There is one view per accession, at its B. Later evidence never enters an earlier view.

**Claim views:**
- **V1:** the original filing's own claims.
- **V2:** every competing claim visible at the cutoff. Amendments and later comparatives are separate claims, and conflicts are reported, never resolved.
- **V3:** "not computed". It is never simulated.

**In-scope filings for Arm A:**
- the original 10-K;
- any 10-K/A with the same `reportDate` and B ≤ d₂;
- any 10-Q or 10-Q/A with `reportDate` after E and B ≤ d₂.

8-K and 8-K/A filings in (E, d₂] are listed for semantic review, not fetched.

**WMT 8-K metadata** between the first and last Arm B filing dates is also listed and not fetched.

## 4. Extraction rules and measurements

**Instance file.**
1. Exactly one `_htm.xml` item in the filing index.
2. Otherwise, exactly one other `.xml` item, excluding `FilingSummary.xml` and the `_cal`, `_def`, `_lab` and `_pre` files.
3. Otherwise `INSTANCE_NOT_IDENTIFIED`. No inline-XBRL transformation is attempted.

**What is extracted:** only the listed elements. Their exact decimal strings, context, entity, period, dimensions, unit measures, `decimals` and `precision` are kept.

**Which facts are used:**
- Measurements use entity-level facts only (no dimensions, entity = case CIK), with compatible units (shares; USD; USD/shares).
- Dimensional facts are recorded and never summed.
- Differing values within one filing are `AMBIGUOUS_CONTEXT`.

**The measurements are M-1 to M-9, as defined in brief §9.6:**
- M-6 and M-7 use tagged facts only.
- M-8 uses the grid w ∈ {0.25, 0.50, 0.75, 1.00, 1.25, 2.00}, for denominator-only perturbations.
- No threshold is defined.

## 5. Limits and stop rule

**Requests and bytes:**
- at most 600 HTTP requests, counting every attempt, retry and metadata request;
- at most 2,000,000,000 downloaded body bytes, counted while streaming.

**Time:**
- at most 4 hours elapsed, from the start of Stage 1;
- at most 4 requests per second (a minimum interval of 0.25 s), which is stricter than the authorized 5 and than SEC's published 10;
- a 30 s timeout;
- at most 3 attempts for HTTP 429/5xx and network errors, with backoffs of 2 s and 4 s.

**Sources:** SEC EDGAR only (submissions metadata, filing indexes, XBRL instances), with production's user agent. No prices or other sources.

**Stop rule:**
- Stop at the first limit, or at any HTTP 403, which is treated as an access denial and never bypassed.
- Keep completed results and report the stopping condition.
- Never extend a limit.

## 6. Outputs

**Committed:**
- `retrieval_manifest.json` (hashes and retrieval metadata);
- `collection_plan.json`;
- `discovery_log.jsonl`;
- `limitation_log.csv`;
- `resource_usage.json`;
- `facts.csv`;
- `arm_a_cases.csv`;
- `arm_a_measurements.json`;
- `arm_b_measurements.json`;
- `availability.csv`;
- `semantic_review_items.csv`;
- `STAGE1_REPORT.md`.

**Not committed:** raw downloads, which stay under the git-ignored `data/q2_share_count_study/raw/`.

**Never created:** production observations, claims, evaluations or canonical records.

## 7. Deviations (append-only)

### Deviation 1: tooling defect in the freeze-integrity check (2026-10-23 UTC, before any SEC request)

**What happened.** The first Stage 1 invocation refused to run, with "frozen parameter 'arm_a' differs from preregistration.json". The check compared the whole `arm_a` and `arm_b` objects. The frozen file correctly adds sub-keys to those objects at freeze time (`provisional_from_extract` and `frozen_accessions`), which the source constants do not contain.

**What was not affected.**
- **No request was made.** The check runs before the collector is created, and no `data/q2_share_count_study/` directory existed afterwards.
- **No frozen parameter changed.** `preregistration.json` is unchanged (sha256 `43369aa7d8e55eadfb237f786526632f5fe60224025fd04d8e9985d459cf13c2`).

**The correction.**
- `load_frozen` now compares every sub-key derived from the source constants exactly, and permits only the additional frozen sub-keys.
- Two checks were added:
  - the committed preregistration passes;
  - a changed limit is refused.

**Tooling after the correction:**
- `study.py`, sha256 `5fd90a3b263c3ba252f7858eac3a4a7eb250b28ee9c9e65b4640eb0bd9676691`;
- `test_study.py`, sha256 `dce54aefdabc9c1cbb7d88e399077866cec9d94baedb1972ed7490a13ccd59d3` (21 checks pass).

### Deviation 2: analysis-stage completion and an idempotence fix (2026-10-23 UTC, after collection, offline)

**This was prompted after observed results were seen.** Inspecting the first analysis output showed in-filing scale differences: MCD's 2025 10-K tags both weighted averages in millions (716.4 and 713.4), while its increment and cover-page count are in units. The first implementation of M-5 compared the magnitudes of Q-1, Q-2 and Q-4 only, so it did not cover the cover-page count named in the frozen M-5 definition ("the orders of magnitude of the quantities").

**Changes**, made in `analyze` only, with no network access:
1. **M-5 magnitude coverage.** M-5 now lists the magnitudes of the tagged increments (Q-3) and of entity-level cover-page counts (Q-5) as well. A review item is listed when the *totals* (Q-1, Q-2, Q-4, Q-5) differ in order of magnitude; increments are components and are excluded from that trigger.
2. **Review-item listing.** Mechanical triggers now list, *without classifying*:
   - a non-zero difference between the tagged dilutive increment and diluted minus basic;
   - V1 quantities available only as dimensional facts;
   - Arm B's tagged split-ratio facts.
3. **Idempotence.** `analyze` now re-reads only the collection-stage rows of `limitation_log.csv`. A repeated run had duplicated extraction rows; two consecutive runs now produce identical outputs.

**What did not change:** no frozen parameter, case, collected file, extraction rule, measured value or limit (`preregistration.json` is unchanged), and no threshold was introduced. These triggers only add items to the semantic-review list.

**Tooling after the deviation:**
- `study.py`, sha256 `756e846381ec6e999d7f0b4785b468a62db9616d19c067a21b7169a220eec725`;
- `test_study.py`, sha256 `dce54aefdabc9c1cbb7d88e399077866cec9d94baedb1972ed7490a13ccd59d3` (21 checks pass).

### Deviation 3: CSV line endings (2026-10-23 UTC, offline, format only)

**What changed.** The CSV writers used the `csv` module's default CRLF line ending, which `git diff --check` reports as trailing whitespace. They now write LF.

**How the outputs were regenerated:**
- `limitation_log.csv` was re-saved with LF. Collection recorded no limitations, so only its header and the regenerated extraction rows exist.
- `analyze` was re-run.

**What did not change:** no value, row, case, rule or frozen parameter.

**Tooling after the deviation:** `study.py`, sha256 `4cf193ed9b33c6012b459974514f1496a037ae17976f7e3074d4ea168b5662d1`.

### Deviation 4: diagnostic corrections after owner review (2026-10-23T01:38:42Z, offline, existing downloads only)

**Authority.** The owner authorized diagnostic corrections and reanalysis of existing downloads only. That excludes further collection and Stage 2. No network request, model call, interpretation of filing text, production record or production-code change was made.

**The defects, reproduced first.** `repro_stage1_defects.py` runs them against the exact Stage 1 code (commit `b661ab9`); the output is in `corrected/reproduction_stage1_defects.txt`.
1. **V2 dropped conflicting claims within a filing.** When one filing had two eligible values, `pick()` returned `AMBIGUOUS_CONTEXT`, and `claims()` omitted both. The result was claims=[], distinct_values=[], conflict=False.
2. **Equal numbers looked like a conflict.** "100" and "100.0" from separate filings gave conflict=True, because distinct values were compared as stringified Decimals.
3. **Precision depended on document order.** For equal values with decimals "0" and "-2", `pick()` used whichever came first.
4. **Increment concepts were summed.** Every tagged increment concept went into one `tagged_sum`, although no rule establishes that the concepts are mutually exclusive and additive.

**The corrections,** in `study.py`:
- **Enumeration is separate from eligibility.** Evidence enumeration (`enumerate_claims`, `enumerate_visible`) is now separate from measurement eligibility (`measure`). Every record keeps its provenance: accession, form, context, original token and declared decimals.
- **Disagreement uses exact numbers.** Disagreement is judged on exact numeric values. Tokens are preserved, records are never merged, and numerical equality is not treated as corroboration.
- **Differing precision is reported, not resolved.** Differing precision declarations are kept (`decimals_declared`), the dependent precision result is left unavailable, and a new limitation label, `DIFFERING_PRECISION_DECLARATIONS`, is reported. No reconciliation policy is introduced.
- **Increment concepts are compared one by one.** Each tagged concept is compared separately with diluted minus basic, and they are never summed. The corresponding post-result review trigger is now per concept and keeps its post-result label.
- **Original outputs are protected.** The analysis writes only to a separate directory and refuses to overwrite the original Stage 1 outputs. Each review item records its origin: preregistered, post-result trigger or extraction limitation.

**Checks:** five focused synthetic checks were added (26 in total). They cover:
- within-filing disagreement;
- equal numeric spellings across filings;
- reversed precision order;
- overlapping increment concepts;
- refusal to overwrite the originals.

**What is preserved:** `preregistration.json`, the raw files, `retrieval_manifest.json`, `collection_plan.json`, the logs and every original Stage 1 output are unchanged.

**Reanalysis:**
- **Inputs:** the hash-verified local raw files only. All 78 raw files listed in the manifest were re-verified.
- **Outputs:** written to `corrected/`, with `comparison.json` from `compare_corrected.py`.
- **Reproducibility:** a second run into a separate directory produced byte-identical outputs.

**Tooling after the deviation:**
- `study.py`, sha256 `82628fbb789b107087f71714fabcd0c3a3820e8a2d761879ac46e236fd9214a6`;
- `test_study.py`, sha256 `877e40872ca0c08eb785c517292b4c82052680a5c8e1fa76c011802f329948fa`;
- `repro_stage1_defects.py`, sha256 `a6a7df7137f0d84798ffb4b6817cd1444bca35dafccc9fd799916b060067b51e`;
- `compare_corrected.py`, sha256 `9c355a71eb69379d862833e80fc6f629b86d76914134912c1ee4944b5f9b6af5`.
