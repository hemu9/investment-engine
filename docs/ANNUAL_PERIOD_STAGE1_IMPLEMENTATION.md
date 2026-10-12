# Annual-Period Recognition, Stage 1: Implementation Note

**Status:** **merged to `master` on 2026-10-12** (PR #26, merge commit `27b5175`, after #25 merged as `19c3eb4`; §9). Before then it was branch work in draft PR #26, stacked on #25. Repaired on 2026-10-11 under the owner's decisions and clarifications in §7; the comparison after the repairs is in §8. It implements stage 1 of `docs/METHOD_CHANGE_RFC_ANNUAL_PERIOD_RECOGNITION_52_53_WEEK.md`, approved by the owner on 2026-10-10 at Revision 6 (`aa431bc`): D2–D7, with today's annual classifier unchanged (364–366 elapsed days).

What this note does not do:
- **Stage 2 is not implemented or activated.** That covers D1's 363- and 370-day recognition and D9's revision of the two 363-day tests.
- **It does not establish correctness** and does not pass the S0 gate.
- **No other decision is reopened.** Q1 stays closed; Q2–Q6 and the remaining Q7 items stay open. TTM valuation stays disabled; S0c, S0d and S1–S8 stay gated. No influence state changes, and outputs remain `SHADOW_ONLY`.

## 1. What is implemented

| Decision | Where | What |
|---|---|---|
| D2a | `point_in_time/period_identity.py` (`JsonNumberToken`, `JsonNonNumericConstant`, `fact_value_token`); `market_data.decode_sec_json`, used by `fetch_xbrl_concept` | Numeric tokens keep their exact text. For covered facts, strings, `bool` and non-finite values are refused (`STRING_VALUE`, `NON_NUMERIC_VALUE`, `NON_FINITE_VALUE`), never coerced. Already-parsed numbers are `PARSED_VALUE_CANONICALIZED`. |
| D2b | `canonical_fact_text`, `fact_chunk_id` | One `SourceChunk` per covered fact: twelve fields, sorted keys, `frame` excluded. |
| D2c | `fact_variant_key`, `fact_observation_id` | Ids name the variant (unit and value), so colliding variants are separate claims in either order and either run. |
| D3 | `ReportedPeriodIdentity`, `InMemoryReportedPeriodIdentityRepository` | FACT_DURATION and DERIVED_TTM records, append-only and immutable, at most one per observation. `add()` runs S1–S7 and V1–V6, or T1–T12, and writes nothing on failure. |
| D4 | `requires_period_identity`, `assess_group_period_identity`; `ChangeDiscoveryEngine`, `ReverseDCFEngine` | Both engines resolve identity themselves. There is no lookup or constructor bypass, and value conflicts keep their precedence. Within- and cross-period identity rules apply, with revenue/share period coherence. TTMs are never compared. |
| D5 | `annual_length_class`, `annual_classes_comparable`, `annual_base_policy` | Neutral classes; the owner-adopted matrix (every comparison involving 366 is NOT_COMPARABLE); 364/365- and 366-day bases consumable. The 363 and 370 entries are implemented but unreachable for ANNUAL records in stage 1. |
| D6 | `discover_ttm_input_group`, `validate_derived_ttm_record`; `market_data` TTM construction | The 363–366 derived-length guard; fail-closed discovery and agreement in all three input groups, including stored variants; input-derived TTM ids (rule `S0B_TTM_CONSTRUCTION/2`). |
| D7 | `market_data._ingest_covered_fact`, `_replay_existing_variant` | Document, chunk, observation and record are built in memory and validated by the repositories' pure validators. Only then are they written, in that order. Verified attach requires an identical retrieval of a chunk-bound observation. Legacy observations are never attached. |
| Wiring | `orchestration/daily_engine.py`, `daily_input_acquisition.py` | `DailyEngineRepositories.chunks` and `.period_identities` reach acquisition and Change Discovery. Without them, acquisition fails visibly (`INVALID_INPUT`) and fetches nothing. |

**Point-in-time semantics:**
- **Records:** visible under RESEARCH_AS_OF by their `publicly_available_at`, which always equals the observation's, and under OPERATIONAL_REPLAY_AS_OF by their own `recorded_at`.
- **TTM construction and T11 validation:** RESEARCH_AS_OF at the current filing's availability, which is the TTM's availability.
- **Change Discovery and the reverse DCF:** RESEARCH_AS_OF at the evaluation's `as_of`, the only mode either engine reads.
- **Shared discovery:** supports both modes; tests exercise OPERATIONAL_REPLAY_AS_OF.

The shared temporal resolver is unchanged.

## 2. Implementation readings for owner review

The RFC leaves each of these open. Each is implemented fail-closed and can be changed on request.

1. **Producer API.** `metric_observations_from_xbrl_facts` now requires `chunks` and `period_identities`, the stores the metric repository validates against. In orchestration they are optional `DailyEngineRepositories` fields, so Corpus V2's document-only repositories are untouched. A missing store fails each company's acquisition.
2. **Reverse DCF without `documents`.** Without a documents repository, a covered-metric FACT cannot be shown to be non-governed. Every such FACT is therefore treated as governed and refused. The test fixture now passes documents. The engine has no production construction.
3. **`parse_constant`.** `NaN`, `Infinity` and `-Infinity` decode to a `JsonNonNumericConstant` marker, refused per fact as `NON_FINITE_VALUE`, rather than failing the whole response. For instants, which are outside coverage, the marker converts to the same float the plain decoder produced.
4. **Precedence.** A value disagreement is reported before identity checks, in both engines. Case 14 requires this.
5. **Mixed groups in the reverse DCF.** A group mixing governed and non-governed members is INSUFFICIENT_EVIDENCE (`MISSING_PERIOD_IDENTITY`). The RFC states the mixed rule only for Change Discovery.
6. **One-sided identity across periods.** A governed period compared with a non-governed period is UNKNOWN (`PERIOD_IDENTITY_MISSING`), never a comparison.
7. **Reason names.** The RFC names `PERIOD_IDENTITY_MISSING`, `INCONSISTENT_PERIOD_IDENTITY_WITHIN_PERIOD`, `MISSING_PERIOD_IDENTITY`, `REPORTED_IDENTITY_CONFLICT` and `TTM_INPUT_MEMBER_WITHOUT_USABLE_IDENTITY`. This implementation adds names for outcomes the RFC states without naming:
   - `MIXED_PERIOD_IDENTITY_GOVERNANCE`;
   - `GOVERNED_OBSERVATION_LOOKUP_SEMANTICS` (removed on 2026-10-11 under the D4 clarification, §7);
   - `TTM_COMPARISON_NOT_APPROVED`;
   - `PERIOD_KIND_MISMATCH`;
   - `UNIT_MISMATCH`;
   - `ANNUAL_LENGTH_CLASS_NOT_COMPARABLE`.
8. **Rule identifiers.** Duration records name `XBRL_ELAPSED_DAYS_PERIOD_KIND/1` (today's windows). TTM records name `S0B_TTM_CONSTRUCTION/2`; version 1 is S0b-6 as merged, whose ids carried no version.
9. **V5 and T12.** Records carry no CIK, so the variant or input-derived hash is recomputed and compared as the id's suffix. Ids are never parsed for meaning.
10. **The prior comparable period's end.** It is determined from usable identities only (same kind, starting with the fiscal year), because an observation without one has no known start. That period's group is then discovered fail-closed. Unresolved observations at other period ends are outside the check (case 63). *Superseded on 2026-10-11 by the D6 clarification (§7): the end itself is now chosen fail-closed.*
11. **A TTM observation without a record** (an interrupted TTM write) is not attached: D7 permits attach only for chunk-bound observations. The refusal is recorded.
12. **Unencodable metadata.** A covered fact whose `form`, `filed`, `fy` or `fp` cannot be encoded canonically takes the existing malformed-fact skip. Nothing is written.
13. **New result field.** `MetricIngestionResult.attached_observation_ids` is additive and not persisted.
14. **No JSONL repository.** The new repository is in-memory only; no persisted metric store exists.
15. **S0b-7 freshness disclosure is unchanged.** Its approved rule (version 2) still reads quarter-only interim period ends without identity enforcement. This is metadata only, and the valuation never reads it. It is pinned by a test so that any change is deliberate.

## 3. An interaction the RFC did not discuss: which agreeing claim is cited

When several claims agree on a period's value, both engines cite one representative, chosen by sorting `observation_id` (`_sorted_by_observation_id` in Change Discovery, the representative in `_resolve_group` in the reverse DCF). That rule is unchanged. Variant ids order differently from the old ids, so a different agreeing claim can be cited, with the same value but a different availability.

On the #24 data (§4), no status or magnitude changes. However:
- **Change Discovery:** 177 of 988 evaluations cite a different representative.
  - 174 differ in the prior period only.
  - 3 differ in the current period: HON `REVENUE` on 2024-07-01, 2024-10-01 and 2025-01-01, where FY2023 revenue of 36.662B appears in two filings. In those 3, the candidate's `publicly_available_at` moves from 2024-02-16 to 2024-04-25. A later availability is conservative, never a leak.
- **Reverse DCF:** 3 HON rows cite the other agreeing claim as evidence. The status is INSUFFICIENT_EVIDENCE in both versions.

Neither order is principled; the old one followed the accession-number text. Replacing it with an explicit rule, such as earliest public availability with ties broken by id, would change candidate timing, so it is a methodology decision. **It is not made here.** *Decided by the owner on 2026-10-11 (§7): the existing id-based selector is retained, and the effects are accepted.*

## 4. Behaviour compared with the pinned baseline

`diagnostics/annual_period_52_53_week/stage1_comparison.py` and `.json` are appended; v1–v6 are unchanged. The comparison runs the v1 R0 protocol on #24's DEVELOPMENT raw data, re-verified against #24's manifest:
- 13 issuers × 19 grid dates;
- one reverse-DCF evaluation and four Change Discovery evaluations per row;
- RESEARCH_AS_OF throughout.

It runs once against `ebce582` and once against the stage-1 code, and is reproduced byte for byte. The v1–v6 scripts call the pre-stage-1 producer API, so they reproduce against the code at their own commits (PR #25), not against this branch; their outputs are unchanged. "Calendar-length" means the ten issuers whose annual spans are 364/365 days (SMG included); AAPL, HD and JNJ are the 52/53-week filers.

| Measure | Baseline | Stage 1 | Cause |
|---|---|---|---|
| Covered FACT observations (metric, end, value, availability) | 4,358 | 4,358, identical | — (ids change by design) |
| Value refusals; 366-day annual facts | — | none; none | — |
| Period-identity records | — | 4,358 FACT_DURATION (949 ANNUAL 364/365, 2,754 QUARTER, 336 YTD_HALF, 319 YTD_THREE_QUARTER) and 329 DERIVED_TTM (12 at 363 days, all SMG; 317 at 364/365 days) | — |
| TTMs | 330 | 329 | D6: JPM's Q1 2012 current group disagrees. The 10-Q reported 26.712B and the 10-Q/A 26.052B; both are visible at the amendment's bound. The baseline built 98.065B from the later filing. |
| Reverse-DCF statuses (247 rows) | 22 CONFLICTING / 198 INSUFFICIENT / 27 SOLVED | identical | — |
| Snapshot anchors present | 190 | 190 | — |
| Rows with any difference | — | 177 Change Discovery and 3 reverse-DCF rows, all calendar-length | §3 (representative order) |
| AAPL, HD, JNJ | — | no difference | Their annual facts are OTHER in both versions |

Every difference is classified; none is unexplained. Stage-1 effects absent from this sample:
- the length guard (all derived spans are 363–365 days);
- unresolved members;
- unit or period-identity conflicts;
- 366-day comparisons;
- refusals of legacy stores (the comparison uses fresh, bound stores).

## 5. Test changes caused by the contract

- **Wiring only (no assertion changes).** Fresh, bound stores are added in `tests/expectations/fixtures.py`, `tests/change_discovery/fixtures.py`, `tests/orchestration/fixtures.py` and `tests/point_in_time/test_market_data.py`. Every producer call passes `chunks` and `period_identities`.
- **Synthetic baselines are now governed (assertions unchanged).** Three fixtures compared a hand-seeded, press-release FY2024 baseline with a real, governed XBRL FY2025 fact:
  - orchestration Case 10;
  - Benchmark A's MERCK-PIT;
  - corpus CASE-MERCK-SUCCESS.

  Under D4 that comparison is UNKNOWN. The same synthetic value, period and availability are now written through the XBRL producer (`seed_synthetic_xbrl_annual_revenue`). The old shape's new outcome is pinned by `test_a_hand_seeded_baseline_is_not_compared_with_a_governed_xbrl_period`.
- **Assertions that read meaning from ids now read typed record fields, asserting the same facts:**
  - the revenue-family concept;
  - the TTM's prior-input accession and each TTM's current filing;
  - the SMG case's concept, accession and period.
- **One contract-caused behaviour change.** In `test_an_inconsistent_current_figure_blocks_the_ttm`, a second current value in the same filing was an "inconsistent duplicate" of one id. It is now its own claim, so the current group disagrees and both attempts are refused (D2c, D6).

The new acceptance tests cover stage-1 cases 3–26, 28 (stage-1 part), 30–32, 34–64, the matrix and the base policy. They are in:
- `tests/point_in_time/test_period_identity.py`;
- `test_market_data_period_identity.py`;
- `tests/change_discovery/test_period_identity_enforcement.py`;
- `tests/expectations/test_period_identity_enforcement.py`;
- `tests/orchestration/test_daily_input_acquisition.py`.

As a one-off check (not committed), ten mutations of the critical rules were each applied to a scratch copy of `src/`, and each was caught by at least one test. They included restoring Revision 5's records-only discovery rule, removing the length guard and ignoring missing identity.

## 6. Limitations

- **Legacy stores.** Legacy governed observations are refused, and the same store cannot be repaired: migration means a new, bound repository, and not every legacy period is recoverable. No persisted store was migrated or replaced.
- **Representative order** (§3) is an open owner decision. *Decided on 2026-10-11 (§7): retained; the citation and timing effects remain a documented limitation of this slice.*
- **Units.** Units are compared for equality only. No currency or unit policy and no conversion exist.
- **Instants.** Debt and cash instants still flatten unit arrays (RFC §14).
- **Accession binding.** The filing document has no typed accession field, so document ownership of an accession rests on producer construction (RFC §6.2 residuals).
- **No cross-repository transaction.** An interrupted write leaves an observation without its record, which every governed consumer refuses. The guarantee concerns consumption, not storage atomicity.
- **Not implemented:** stage 2, TTM comparison, TTM valuation, a general provenance framework, currency conversion, instant normalization and restatement continuity.

## 7. Owner decisions and clarifications (2026-10-11)

Recorded as given. The RFC's proposal and its approval record of 2026-10-10 are not rewritten.

- **Status.** At that date, #25 and #26 stayed draft and unmerged; both were merged on 2026-10-12 (§9). Stage 2 remains unauthorized for implementation.
- **Representative selection (decision).** The existing id-based selector is retained for this stage-1, `SHADOW_ONLY` slice. The documented citation changes and the three availability shifts (§3, §8) are accepted as consequences of the approved id change. No earliest-public, latest-public or source-quality preference is introduced. The limitation is retained (§6).
- **Correction.** A summary of this work given on 2026-10-10, outside this note, called the TTM refusal "the only real behaviour change". That was incorrect: the TTM refusal and the citation and timing changes are distinct observed effects (§8).
- **D6 clarification: the prior comparable period's end is chosen fail-closed.** Fail-closed discovery also governs that choice: a potentially eligible candidate without usable identity cannot disappear before the end is chosen. It is implemented as `discover_prior_comparable_periods`, used by construction and by T11, and supersedes §2 item 10.
  - **Scope:** the role metric's visible, governed FACT observations for the company, read through the existing point-in-time query of the mode (the shared resolver).
  - **Eligible:** a usable identity with the TTM's concept and the fiscal-year start. Its end is a candidate end.
  - **Ruled out:** a usable identity, or else a verified bound chunk, showing another concept or another start. With neither, a period end outside every end the approved duration window for the metric's kind allows after the fiscal-year start.
  - **Incomplete:** anything else. Any incomplete candidate refuses (`TTM_INPUT_MEMBER_WITHOUT_USABLE_IDENTITY`, role `prior_comparable`), naming the ids.
  - Start and concept are never read from identifiers. Truly unrelated periods, companies, metrics and concepts stay outside the check.
- **T5 clarification.** Input identities must have been recorded no later than the TTM observation's own `recorded_at`; T5 previously compared them with the companion record's time. The companion record keeps its own timing checks and may be written later.
- **D4 clarification: governed observations use the engine-resolved period identity exclusively.** The caller's lookup is never invoked for a governed observation, in the identity check or in the semantics-consistency checks. Non-governed observations keep the lookup. This replaces the earlier reading that a lookup returning semantics for a governed observation made the comparison UNKNOWN. `GOVERNED_OBSERVATION_LOOKUP_SEMANTICS` is removed.
- **Producer documentation** no longer says that readable ids name concepts or that agreement corroborates. The dead concept branch of the legacy instant-id helper is removed; instant ids are unchanged.
- **Tests.** Each gap was reproduced first by a regression that failed on `e439e79`. There are 12 regressions on real repositories, covering:
  - interrupted writes;
  - verified repair;
  - unchanged history;
  - the T5 boundaries, including a later companion record;
  - both point-in-time modes.

  Case 25's lookup check follows the D4 clarification. The full suite passes: 2585 tests. As a one-off check (not committed), five mutations of the repaired rules were each caught.
- **Still not authorized:** additional persisted schema, a currency policy, instant normalization, restatement continuity, or any `ENGINE_SPEC.md` edit. Q1 stays closed; Q2–Q6 and the remaining Q7 items stay open. TTM valuation stays disabled; S0c, S0d and S1–S8 stay gated; the S0 gate is not passed.

## 8. Comparison after the repairs

`diagnostics/annual_period_52_53_week/stage1_comparison_repaired.py` and `.json` are appended; `stage1_comparison.json` and v1–v6 are unchanged. The script reruns the same protocol against three versions:
- the baseline `ebce582`;
- the first stage-1 implementation `e6ca468`;
- the repaired code `ec723d3`.

It is reproduced byte for byte.

**The repairs, compared with the first stage-1 implementation: no difference on this data.** None of the three repaired paths is reached here:
- in a fresh, complete ingestion every covered fact has a verified identity;
- each issuer's inputs are recorded together;
- the comparison's lookup is `definition_governed_only`.

**The repaired code, compared with the baseline.** Reverse-DCF statuses are identical (22 / 198 / 27), and no row differs in status or value. Every remaining difference:

| Effect | Rows | What differs | Explanation |
|---|---|---|---|
| TTM refusal | 1 TTM (JPM, Q1 2012) | One derived TTM is absent | D6: the current group disagrees. The 10-Q reported 26.712B and the 10-Q/A 26.052B, both visible at the amendment's bound. The baseline used the later filing. |
| Cited prior claim | 174 Change Discovery rows (10 calendar-length issuers) | Which agreeing prior-period claim is cited, and so its availability: 160 later, 14 earlier, ranging from −364 to +374 days | Representative order (§3), accepted (§7). The shifts are mostly about a year: an original filing against a later filing's comparative column. |
| Cited current claim | 3 Change Discovery rows (HON `REVENUE`: 2024-07-01, 2024-10-01, 2025-01-01) | Which agreeing current claim is cited; the candidate's `publicly_available_at` is 69 days later (2024-02-16 → 2024-04-25) | Representative order, accepted |
| Cited evidence | 3 reverse-DCF rows (HON, the same dates) | Which agreeing FY2023 revenue claim is cited as evidence, 69 days later. The status is INSUFFICIENT_EVIDENCE in both versions. | Representative order, accepted |

AAPL, HD and JNJ show no difference. No difference is unexplained.

## 9. Merge record (2026-10-12)

The merges were owner-authorized. Both PRs were merged on GitHub with merge commits at their pinned heads, after the live heads and `master` (`ebce582`) were rechecked against the owner's pins. Both branches and every original commit are preserved.

| PR | Reviewed head → merge commit | Merged (UTC) |
|---|---|---|
| #25 (RFC Revision 6, approval record) | `55f8dec` → `19c3eb4` | 2026-10-12 04:51:45 |
| #26 (this implementation; retargeted to `master` after #25 merged) | `447de2f` → `27b5175` | 2026-10-12 04:52:10 |

- **Tree check:** `master` after #26 has tree `25ade03`, exactly the tested tree of #26. The functional suite was therefore not repeated.
- **Tests:** 2,585 tests passed at that tree. The owner ran them independently.
- **Accepted differences:** the differences from the pinned baseline recorded in §8 stand as accepted:
  - the JPM Q1 2012 TTM refusal;
  - the 174 prior-claim and 3 current-claim citation changes in Change Discovery, including the three 69-day availability shifts for HON candidates;
  - the 3 HON reverse-DCF evidence citations.

  No row differs in status or value.
- **Unchanged:** every limitation in §6 and every gate. Stage 2 remains approved in design only, with implementation unauthorized. TTM comparison and valuation remain disabled. Q1 stays closed; Q2–Q6 and the remaining Q7 items stay open. S0c, S0d and S1–S8 stay gated, outputs remain `SHADOW_ONLY`, and the S0 gate is not passed.
