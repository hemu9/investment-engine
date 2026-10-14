# Net-Debt N2: Implementation Note (component variants, exact comparison, valuation fidelity)

**Authority.** The owner's approval of 2026-10-13, recorded in `docs/METHOD_CHANGE_RFC_NET_DEBT_N2_COMPONENT_VARIANTS.md` §11 and `docs/IMPLEMENTATION_PLAN.md` §10.9 (PR #34, `51b2481`). It covers a bounded implementation of RFC Revision 5 at `844315f`:
- **N2-A and N2-B:** variant identity, the trusted instant-chunk format, strict parsing and provenance verification (V-N2), and the covered value rule.
- **N2-C:** context-independent exact rational comparisons, including the R4 correction. Valuation arithmetic remains float.
- **N2-D:** accession-attributed availability, and the documented conservative treatment of uncertain availability.
- **N2-E and N2-G:** the unit matrix, candidate resolution, conflict precedence and deterministic representative selection.
- **N2-H:** cash policy A.
- **N2-I:** N2-ALT-8 at evaluation time only, with every performed check recorded in the stored evaluation (RFC §3.15).
- **N2-F:** legacy compatibility, and unchanged NET_DEBT ids. **A2b is accepted as an explicit remaining limitation.**
- **Also authorized:** the reverse DCF's read-only access to chunks, and the orchestration wiring this needs.

**Branch (historical).** `data/s0-net-debt-n2-variants-impl`, stacked on #34 at `51b2481`, with a separate draft PR (#35). Neither PR could be merged until the owner's authorization of 2026-10-14.

**Current status: MERGED 2026-10-14 UTC.** #34 merged as `f92f09e` and #35 (head `84a22f7`) as `a665e85`. Master's tree equals the tested tree `3016bfb`. See §9.

**Not authorized:**
- N2-ALT-4, N2-ALT-6, optional schemas (N2-ALT-5), or any new persisted type or field;
- a producer-time fidelity rule;
- migrating or re-fetching legacy stores, or collapsing duplicate citations;
- debt-definition, currency or unit-normalization changes;
- any `ENGINE_SPEC.md` change, or activating v2.5.

Q2–Q6 and the remaining Q7 decisions stay open. TTM comparison and valuation stay disabled, outputs stay `SHADOW_ONLY`, the other stage gates remain, and the S0 gate is not passed.

This note is written **before implementation** (AGENTS.md workflow, steps 1–5). Results are appended in §7.

## 1. Reading

- **`docs/ENGINE_SPEC.md`:**
  - §3.1 (point-in-time correctness) and §81.4 (uncertain availability: latest plausible bound, never a guessed exact time);
  - §3.2 (facts and calculations stay separate; NET_DEBT stays a DERIVED calculation);
  - §81.5 (repetition is not corroboration);
  - §82.2–§82.5 (invariants, package boundaries, influence states).

  Nothing here touches `decision`, `counterfactuals` or `portfolio`. The change stays inside `point_in_time` and `expectations`, which already depend on each other in this direction only (`expectations` imports `point_in_time`).
- **`docs/IMPLEMENTATION_PLAN.md`:** §10.2, §10.7 (stage 1's covered-fact contract), §10.8 (the net-debt contract) and §10.9 (this approval).
- **The RFC,** Revisions 1–5 and §11. The reference models are parts J–N in `diagnostics/s0_net_debt_blockers/` (`n2_component_variants.py`, `n2_revision2.py` … `n2_revision5.py`). The approved reference behaviour is part N's model: part K's Revision 2 producer under part L's exact arithmetic and part M's R4 comparison; part L's resolver and guard with cash policy A; part N's recorded N2-ALT-8 gate.
- **Code:**
  - `point_in_time/market_data.py`: the S0b-5 instant block, P0, and stage 1's covered-fact path (`_ingest_covered_fact`, D7 staged writes);
  - `point_in_time/period_identity.py`: `canonical_fact_text`, `fact_value_token`, `canonical_decimal`, `fact_variant_key`, `fact_observation_id`, `fact_chunk_id`;
  - `point_in_time/net_debt_components.py`: the shared S0b-5 definitions and `assess_component_values`;
  - `point_in_time/metrics.py` and `documents.py`: provenance validation (a chunk must exist, belong to the document and match its hash);
  - `expectations/reverse_dcf.py`: `_NetDebtView`, `_c1_finding`, `_net_debt_guard`, `_resolve_net_debt` and the evaluate path.

## 2. Requirement (restated)

**Producer** (`metric_observations_from_xbrl_facts`, OPERATIONAL_REPLAY_AS_OF at the run's `recorded_at`):
1. **Identity (N2-A).** Each of the eight S0b-5 component concepts' **instant** facts is one observation per distinct variant: (taxonomy, concept, unit, end, accession, canonical decimal). The key is stage 1's `fact_variant_key` with `start = null`, and the id is `fact_observation_id(cik, metric, key)`. Equivalent spellings are one variant; different units or decimals are different variants. Durations of these concepts are still skipped.
2. **Provenance (N2-A).** Each variant is bound to a canonical-fact chunk of its filing document: stage 1's `canonical_fact_text` with `start = null` (exactly twelve fields; `frame` excluded), `chunk_id = fact_chunk_id(text)`, locator `companyconcept {taxonomy}:{concept} units[{unit}] INSTANT {end} accn {accn}`.
3. **Value rule (N2-B).** Stage 1's `fact_value_token`: JSON numeric tokens are kept as their exact text, already-parsed finite numbers are canonicalized, and strings, booleans and non-finite values are refused with a typed skip, never written.
4. **Writes (RFC §3.5).** Prevalidated in memory, then document, chunk and observation are written as separate adds. There is no cross-repository transaction: a failure part-way can leave a document or chunk without its observation, and no orphan observation can exist. The same id with the same chunk writes nothing; the same id with a different chunk attaches nothing and records a skip. Within one response, facts are taken in canonical-text order.
5. **Availability (N2-D).** A variant is public at its accession's acceptance, unless its own `filed` is missing or unparseable, or 00:00 UTC+14 on its `filed` date is after the acceptance. Then it is public at max(acceptance, this run's `ingested_at`), the latest plausible bound.
6. **P0 additions (RFC §3.9).** Chunk-bound evidence must pass V-N2 (`UNVERIFIED_VARIANT_PROVENANCE:<reason>` otherwise). Every pair of eligible claims of each component is compared exactly, under the unit matrix. Refusals: inconsistent component values, `COMPONENT_UNITS_DIFFER`, `EXACT_COMPARISON_UNESTABLISHED`, `MIXED_UNITS`, `REPRESENTATIONS_DISAGREE` and failed cross-checks (exact), `EXACT_AGREEMENT_UNESTABLISHED`. The NET_DEBT value stays float arithmetic; its id, formula text and replay validation are unchanged.

**Consumer** (reverse DCF, RESEARCH_AS_OF):
7. **V-N2 (N2-A)** by recomputation only, with read-only chunk access. Chunk-bound evidence that fails it is ineligible everywhere: C1 inputs (`UNVERIFIED_VARIANT_PROVENANCE`), component claims, combined totals and cash in the guard.
8. **Exact comparison (N2-C, R4).** A reported quantity is (exact rational from the verified canonical decimal, if any; stored float; recorded unit, if any). Sums and differences are exact rationals, independent of any `decimal` context. EQUAL / DIFFERENT for two exact amounts; float `!=` for two float-only values; a float-only value against an exact amount: EQUAL_AT_FLOAT_PRECISION when the float's exact binary value equals the amount, UNESTABLISHED when it equals only the amount's correctly rounded conversion, DIFFERENT otherwise. Known different units are NOT_COMPARABLE (N2-E). No tolerance.
9. **C1 (RFC §3.9).** Structural checks unchanged; numeric steps in the same order with exact comparisons; new findings `UNVERIFIED_VARIANT_PROVENANCE`, `COMPONENT_UNITS_DIFFER`, `EXACT_COMPARISON_UNESTABLISHED`, `MIXED_UNITS`. `VALUE_NOT_REPRODUCED` stays float arithmetic.
10. **Guard (N1b with N2-E and N2-H).** Combined total against a validated debt sum: DIFFERENT is unreconciled (approved); NOT_COMPARABLE is `COMBINED_TOTAL_NOT_COMPARABLE`; UNESTABLISHED is `EXACT_COMPARISON_UNESTABLISHED`. Same-concept cash: DIFFERENT is a cash conflict; NOT_COMPARABLE is `COMBINED_TOTAL_FILING_CASH_NOT_COMPARABLE` (policy A, an insufficiency); UNESTABLISHED is unestablished.
11. **Candidate resolution (N2-G).** Exact amounts and units only for validated candidates whose every input is a verified variant; everyone else is float-only with an unrecorded unit. Every pair of visible candidates is compared. Precedence: VALUE_CONFLICT; CASH_VALUE_CONFLICT; `NET_DEBT_CANDIDATES_NOT_COMPARABLE`; `NET_DEBT_EXACT_COMPARISON_UNESTABLISHED`; NET_DEBT_NOT_REVALIDATED; NON_NUMERIC; the guard (unreconciled, not comparable, unestablished, cash not comparable); the fidelity gate; resolved. The representative is the permitted candidate with the lowest id.
12. **Fidelity (N2-I, N2-ALT-8).** Only where a value would otherwise be supplied, every permitted candidate with verified exact provenance is checked, in id order: its stored float must equal the correctly rounded binary64 conversion of its exact net amount (IEEE equality). Every check is recorded in the evaluation's existing net-debt evidence note:
    `valuation fidelity [rule N2_VALUATION_FLOAT_FIDELITY/1; policy N2-ALT-8]: <id>: exact <decimal>, stored <float>, correctly rounded <float>, <RESULT>`.
    Any unfaithful candidate refuses the evaluation (`NET_DEBT_VALUATION_FLOAT_NOT_FAITHFUL`, INSUFFICIENT).
13. **Unchanged:** legacy (unit-unrecorded) evidence, out-of-scope producers, explicit overrides, stored observations and stored evaluations. A legacy-only store reproduces today's behaviour and texts exactly.

## 3. Assumptions and readings (stated before implementation)

- **R1. One shared pure module.** Identity, chunk text, the strict parser, V-N2, quantities, exact comparison, the exact component assessment, availability and fidelity live in a new module `point_in_time/net_debt_variants.py`, with no I/O. Both the producer and the reverse DCF import it; the reverse DCF still never imports the network-fetching `market_data`. The concept-to-metric map moves, unchanged, to `net_debt_components.py`; `market_data.DEBT_COMPONENT_METRIC_IDS` remains as the same object.
- **R2. Strict parsing.** RFC §3.4 requires "exactly one canonical instant fact". The parser therefore requires the text to be exactly the canonical encoding of its own fields: twelve fields, `start` null, the seven identity and value fields as strings, a known token origin, and a byte-for-byte canonical round trip (numbers parsed as tokens, so a canonical text always round-trips). The value token must match the JSON number grammar. Part J's transcription checks a subset; the two agree on every text the producer writes, and this one also refuses duplicate keys, whitespace, non-canonical spellings and malformed tokens.
- **R3. V-N2 reasons.** As in part J: `NO_CHUNK_REPOSITORY`, `CHUNK_MISSING`, `CHUNK_HASH_OR_ID_MISMATCH`, `CHUNK_OF_ANOTHER_DOCUMENT`, `NOT_ONE_CANONICAL_INSTANT_FACT`, `CONCEPT_NOT_THIS_COMPONENT`, `END_NOT_THE_OBSERVATION_DATE`, `NOT_THE_ACCESSIONS_FILING_DOCUMENT`, `VALUE_TOKEN_NOT_FINITE`, `VALUE_NOT_THE_OBSERVATIONS`, `VARIANT_ID_NOT_RECOMPUTED`. The id check is `XBRL-<digits>-<metric>-V-<recomputed key>`; the CIK value itself is not verifiable (RFC §8).
- **R4. Producer prevalidation includes V-N2.** Before writing, the producer verifies the in-memory observation against the in-memory chunk with the same function consumers use, so it never writes a variant the consumer would refuse (for example a non-string accession). A fact whose `end` is not a date is a typed skip, never an exception.
- **R5. Legacy-id instant handling is removed.** The pre-N2 instant id (`XBRL-<cik>-<metric>-<accn>-INSTANT-<end>`), its replay path and S0b-5's same-id "inconsistent duplicate" refusal no longer exist for new runs (part K's N2 model has neither). A differing value is now its own stored claim, and P0's exact comparison of the visible evidence refuses the date. Legacy observations stay where they are: P0 reads them as stored components of the filing, C1 reads them as unit-unrecorded claims, and they are never re-identified, annotated or migrated.
- **R6. Without a chunk repository**, the reverse DCF fails closed on chunk-bound evidence (`NO_CHUNK_REPOSITORY`). Legacy evidence has no chunk and is unaffected.
- **R7. Non-numeric claims never establish agreement.** Against an exact amount, a float-only value that is not a finite number (a string, a boolean, NaN or ±inf) compares DIFFERENT. Part M's transcription computes `Fraction(value)`, which would parse `"600"` or `True`; that corner never occurs in its cases or in the real data. Between two float-only values, today's `!=` comparison is kept unchanged.
- **R8. One resolver.** `_resolve_net_debt` is rewritten once, natively, with part L's precedence and texts, and contains the fidelity gate. It never delegates to an older implementation. Where nothing compared carries an exact amount or a recorded unit, its comparisons reduce to today's float comparisons, so its outputs equal today's. On a resolved outcome the candidate ids stay today's (the permitted ids); a fidelity refusal lists every candidate at the period, as every other refusal does. The stored evaluation's evidence is the same either way.
- **R9. Cash policy A is fixed.** No policy B switch exists.
- **R10. Recorded text.** The exact decimal is built from digits with no decimal context, in the same notation part N wrote (plain, with scientific notation only below 1E-6; integers stay plain). Floats are written with `repr`; a missing conversion is written `None`.
- **R11. Skip texts are run output, not persisted.** The refusal phrases are kept. Representation totals in skips show exact decimals where recorded. Skip texts are not part of the comparison.
- **R12. The ingestion order within a response** is canonical-text order; a fact whose text cannot be built sorts last, in response order (as in part K).
- **R13. `assess_component_values` is kept unchanged.** The producer uses the exact assessment, which gives the same outcome for float-only data.

## 4. Implementation plan

1. **`point_in_time/net_debt_components.py`:** add the concept map (moved), and two `RepresentationOutcome` members (`MIXED_UNITS`, `EXACT_AGREEMENT_UNESTABLISHED`).
2. **`point_in_time/net_debt_variants.py` (new, pure):**
   - instant text, strict parser, variant key, chunk locator;
   - `verify_instant_variant_chunk(observation, chunk)` and `verify_instant_variant(observation, chunks)`;
   - `instant_availability_is_uncertain(filed, acceptance)`;
   - `ReportedQuantity`, `quantity_total`, `compare_quantities` (R4), `Comparison`;
   - `component_quantity`, `assess_component_quantities`;
   - `binary64`, `exact_decimal_text`, `FidelityResult`, `FidelityCheck`, `check_valuation_fidelity`.
3. **Producer:** replace the instant block with variant ingestion (`_ingest_component_instant`), and extend P0 with V-N2, exact component comparison and the exact assessment. Remove the dead legacy-id instant code.
4. **Reverse DCF:**
   - `_NetDebtView` gains `chunks`, cached verification and quantities, and V-N2 in `eligible`;
   - `_c1_finding` with exact numeric steps;
   - `_net_debt_guard` returns a structured result with the matrix;
   - `_resolve_net_debt(..., chunks=None)` with candidate quantities, the precedence of item 11 and the fidelity gate;
   - `ReverseDCFEngine(chunks=...)`, passed to the resolver.
5. **Wiring:** the engine fixtures in `tests/expectations/fixtures.py` and `tests/point_in_time/period_identity_fixtures.py`. No source module constructs the engine; the orchestration already passes the chunk store to the producer.
6. **Tests** (§5). Existing tests change only where the approved change requires: legacy instant ids, the "still ingested" non-finite values (now refused), the legacy-id replay path (removed), and C09 (now closed for received values).
7. **Comparison** (§6), appended as part O.

## 5. Acceptance tests (defined before implementation)

New test modules:
- `tests/point_in_time/test_net_debt_variants.py` (pure module);
- `tests/point_in_time/test_net_debt_n2_producer.py` (producer and P0);
- `tests/expectations/test_net_debt_n2_consumer.py` (C1, guard, resolution, fidelity, stored evaluations).

| Owner's acceptance item | Cases |
|---|---|
| Within-response and cross-run variants, canonical spelling replay, float-colliding decimals | Two values in one response stored as two variants and refused by P0; a later run's differing value stored (C09 closed) and refused; `100`, `100.0` and `1e2` are one variant whose first chunk stays, with a skip; 9007199254740992 and 9007199254740993 are two variants (J10) |
| Strict chunk parsing, provenance binding, malformed evidence, staged-write failures | Parser: extra, missing and mistyped fields, non-null `start`, duplicate keys, whitespace, bad origin or token. V-N2: every reason, by tampering one binding at a time. Malformed facts (missing fields, non-string accession, non-date `end`). A repository raising on the observation write leaves a document and chunk, no observation, and a re-run completes |
| Exact representation, cross-check, guard and candidate comparisons | X1, X2, X3, L1, L1b, L1d (at ambient precisions 5, 28 and 200), X7, X8, L2 |
| Compatible, incompatible and unrecorded units | J6, J7, U1–U9 |
| Comparison-only claims, invalid values, genuine conflict precedence, out-of-scope producers | X4, refused tokens (`Infinity`, strings, booleans), a string or boolean FACT beside an exact derivation (R7), L3, L3c, L5, L5b, F10, F10b, F11 |
| Cancellation, ordinary decimal rounding, underflow, overflow, signed zero | F1, F5c, F7c, F3_single, F5b, F7, F7b, F8, F8b, F6, and the pure functions on the same amounts |
| N2-ALT-8 independent of ingestion and representative-id order | F2a, F2a_rev, F2b, F2b_rev, F3, F3_id: all refused |
| Checks read back from stored evaluations, including evaluations blocked by another input | N1–N9, read back from the engine's `ExpectationsGap` repository |
| Availability boundaries, backfill, immutable earlier observations and evaluations | A1, A3, A4, L2b, L4d, F9, N6; every earlier observation and stored evaluation is fingerprinted and re-checked after each step |
| Legacy compatibility, A2b, unchanged explicit overrides | X5, X6, A2 (`MIXED_UNITS`), A2b pinned as a limitation, legacy-only consumer tests unchanged, an override bypassing chunk-bound evidence |

## 6. Comparison plan (part O, appended)

`diagnostics/s0_net_debt_blockers/n2_implementation_comparison.py` → `n2_implementation_comparison.json`. Parts A–N and all earlier outputs are preserved.
- **Step 1, `export-reference`,** runs in a git worktree of `51b2481`, whose `src` equals master `0338f5c`. It runs the approved reference model (part N's `N/STRONG`) and master's production, and writes a git-ignored export under `data/s0_net_debt_blockers/n2_reference_export/`:
  - the synthetic cases of parts J (12), K (22), L (19), M (22) and N (9), with each step's evaluation and store fingerprint;
  - the real data, 741 rows per store type: fresh (three layouts), legacy as is, and legacy plus one N2 run.
- **Step 2, `compare`,** runs on this branch: production's producer and engine on the same steps. A legacy step (`PRODUCTION` in the cases) uses part K's verified transcription of master's producer (control K1); an `N2_R1` step uses part K's Revision 1 producer. Fingerprints confirm that every such step builds the same store as in the reference run.
- **Reported separately** for fresh, unchanged legacy and re-ingested legacy stores: outcomes, net-debt conditions, selected values, evidence ids and stored explanations, plus store fingerprints. Every difference is listed. A before/after summary against master's production is reported for each store type.

## 7. Results (appended after implementation)

### 7.1 What changed

| Commit | Content |
|---|---|
| `4e54b75` | This note, before any code (§1–§6) |
| `63aa58f` | Implementation and tests |
| (this commit) | Part O comparison (`diagnostics/s0_net_debt_blockers/n2_implementation_comparison.py` → `.json`) and these results |

- **`point_in_time/net_debt_variants.py` (new, pure):** the trusted instant format with its strict parser (R2), V-N2 (R3), N2-D, reported quantities with exact rational arithmetic, the comparison matrix with the R4 correction (and R7), the exact component assessment, binary64 conversion, `exact_decimal_text` and the recorded fidelity check.
- **`point_in_time/net_debt_components.py`:** the concept map (moved unchanged; `market_data.DEBT_COMPONENT_METRIC_IDS` is the same object), the cross-check label, and two outcomes of the exact assessment.
- **Producer (`market_data.py`):** variant ingestion (`_ingest_component_instant`) and P0's V-N2 eligibility and exact checks. The pre-N2 instant id, its replay path and the same-id duplicate refusal are removed (R5). NET_DEBT ids, formula text and float arithmetic are unchanged.
- **Reverse DCF (`reverse_dcf.py`):** read-only `chunks` on the engine and the view; C1, the guard and the resolver as one native implementation; N2-ALT-8 with recorded checks; six new insufficiency reasons, none of them conflicts.
- **Wiring:** the two engine fixtures pass the chunk store. No source module constructs the engine, and the orchestration already passes the chunk store to the producer.
- **No new persisted type or field.** The stored evaluation records checks in its existing notes.

### 7.2 Tests

`PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests -t .`: **2,758 tests pass** (2,678 before).
- **New (80):**
  - `tests/point_in_time/test_net_debt_variants.py` (23): identity, the strict parser, each V-N2 reason, availability, exact arithmetic under ambient precisions 5, 28 and 200, every cell of the matrix, the exact assessment (equal to the float assessment on 3,000 random float-only inputs), binary64, fidelity results and their recorded text;
  - `tests/point_in_time/test_net_debt_n2_producer.py` (23): within-response and cross-run variants, spelling replay in either response order, float-colliding decimals, the value rule, malformed evidence, producer self-verification, a staged-write failure and its re-run, availability (attributed, uncertain, partial ingestion), P0's exact and unit checks, and legacy stores (X5, X6, A2, A2b);
  - `tests/expectations/test_net_debt_n2_consumer.py` (33): C1's findings, fail-closed without chunks, the guard matrix with cash policy A, candidate resolution (U7–U9, X8, L2, L3, L3c, L3o, L5, L5b), N2-ALT-8's independence from ingestion and id order, F1–F10, N6–N8 read back from the stored evaluation, availability boundaries and backfill with immutable earlier evaluations, invalid values (R7), out-of-scope producers, overrides and a legacy-only store;
  - `test_market_data_net_debt_p0.py`: one added case, a differing pre-N2 record of the filing refusing the date.
- **Revised, only where the approved change requires:**
  - `test_market_data_net_debt.py`: fixtures carry SEC `filed` dates (N2-D); two within-response duplicate tests now expect two stored variants and "inconsistent component values".
  - `test_market_data_net_debt_p0.py`: P11 (C09 now closed for received values); g1_a (variant ids); g1_c (non-finite values refused, never written); g1_control and g1_d (their premise, the pre-N2 shared id and replay path, no longer exists).
  - `test_period_identity.py`: a string instant value is now refused (N2-B), where it was coerced.

### 7.3 Comparison with the approved reference behaviour (part O)

**Method.** Step 1 ran in a clean worktree of `51b2481` (src identical to master `0338f5c`). It exported part N's model `N/STRONG`, which is the approved reference, and master's production. Step 2 ran production on this branch. Both steps reproduce byte for byte.

**Controls (all pass):**
- **O1:** the pinned diagnostics are the approval commit's.
- **O2:** the export came from a clean worktree of that commit; its inputs are hash-verified.
- **O3:** synthetic steps pinned to master's producer or to Revision 1 build identical stores on both sides.
- **O4:** the legacy stores are identical on both sides.
- **O5:** the comparison is not vacuous. Three deliberate in-memory perturbations of production were detected (a changed recorded policy name: 11 steps; a changed chunk locator: 43 steps; the R4 correction undone: exactly F10, F10b and F11), and the unperturbed run differs nowhere.

**Synthetic cases:** parts J (12 cases), K (22), L (19), M (23) and N (11), 87 cases in all: 267 steps, including 104 evaluations.
- 0 differences in outcomes, net-debt conditions, values, evidence ids, explanations, operational reads or stores.
- 0 immutability violations.

**Real data:** #24 DEVELOPMENT evidence, 741 rows per store type.

| Store type | Production vs reference | Status counts (CONFLICTING / INSUFFICIENT / SOLVED) | Recorded checks |
|---|---|---|---|
| Fresh (each of 3 layouts) | 0 differences; stores identical | 19 / 220 / 8 | 13 rows, 13 checks, all FAITHFUL |
| Legacy as is | 0 differences; stores identical | 22 / 217 / 8; 33 / 206 / 8; 22 / 217 / 8 | none |
| Legacy plus one N2 run | 0 differences; stores identical | as legacy | none (re-ingested derivations cite legacy inputs) |

Outcomes, net-debt conditions, selected values, evidence ids and explanations were compared separately; each has 0 differences. The usable set is MCD's 8 rows in every store type.

**Before and after (production against master's production, same inputs):**
- **Statuses, values and net-debt conditions:** unchanged in every store type.
- **Fresh stores, per layout:** 41 rows change, in two ways only.
  - 13 rows (MCD 8, WMT 5) gain the recorded check, and nothing else changes.
  - 28 rows (UNH 14, WMT 14) cite the same evidence under variant ids instead of pre-N2 ids. The id-free evidence descriptors and explanations are otherwise identical.
- **Legacy stores as is:** no change.
- **Legacy stores plus one run:** 28 rows per layout (UNH 14, WMT 14) also cite the variant twin of the same filing's combined total (twin citations). Collapsing them is not authorized.

### 7.4 Readings confirmed by the comparison

R2 (strict parsing), R4 (producer self-verification) and R7 (non-numeric claims) are stricter than the reference transcriptions only for evidence the producer never writes. No difference arose on any synthetic case or real-data row.

### 7.5 Remaining limitations

- **A2b** (accepted): legacy unit-unrecorded evidence cannot be checked against a claim in another recorded unit. N2-ALT-6 is not authorized.
- **Valuation arithmetic stays float.**
  - Correct rounding can still lose an amount; F7 is disclosed as `FAITHFUL_BUT_CORRECT_ROUNDING_YIELDS_ZERO`.
  - Re-ingested legacy derivations are never checked.
- **History dependence remains.** Stored stale derivations keep refusal reasons history-dependent, and the first recorded chunk of a variant stays.
- **Backfill.** A later-retrieved, filing-attributed variant changes research re-evaluations of earlier dates. Stored evaluations are unchanged, and the reverse DCF has no operational-replay evaluation (approved scope).
- **Availability.** Its precision and earliest bound are not recorded (no envelope field), and evidence of absence is impossible.
- **Writes are staged, not atomic.** A failure part-way can leave an orphan document or chunk; it is never a claim.
- **The CIK segment of an id is not verifiable.**
- **No value that no run received can be recovered.**
- **Twin citations** in re-ingested legacy stores (above).
- **One 13-issuer DEVELOPMENT sample.**
- **Observation, not changed (stage 1's approved value rule, also on master):** a numeric token's canonical decimal is written in plain notation, so its length grows with the exponent. For example, `1e-100000` (float 0.0) is accepted and its canonical decimal has 100,002 characters. Changing the rule is outside this authorization.

### 7.6 Status

- Draft PR #35, stacked on #34. **Neither PR may be merged.**
- No `ENGINE_SPEC.md` change, and v2.5 is not activated.
- Q2–Q6 and the remaining Q7 decisions stay open. TTM comparison and valuation stay disabled, outputs stay `SHADOW_ONLY`, the other stage gates remain, and the S0 gate is not passed.

## 8. Repair after the owner's review (appended 2026-10-14)

**The review.** The owner independently confirmed that the 2,758 tests pass and that part O reproduces byte for byte, then found two failures outside those cases. Both arise on values the approved value rule accepts. #34 and #35 stay draft and unmerged. This is a repair within the existing N2 authorization, and the approved value policy is unchanged.

### 8.1 The failures, reproduced at the pinned head `64095e0`

1. **Case 1:** USD noncurrent `1e-5000`, current `0`, cash `0`.
   - **Where it fails:** V-N2 (`verify_instant_variant_chunk`) built `Fraction(canonical decimal)` from a 5,002-character string. CPython's integer-string conversion limit (4,300 digits by default) refused it, so ingestion raised.
   - **Master:** its producer completes the case, with NET_DEBT 0.0 and SOLVED 0.0.
2. **Case 2:** USD noncurrent `1e200`, current `1e-4200`, cash `0`.
   - **Producer:** every component verifies, but `exact_decimal_text` rendered the exact representation total with `str(int)` and raised. That total has a 4,401-digit coefficient, although each member fits within the limit. The producer prepares this refusal text for every derivable date, so even a successful derivation raised.
   - **Consumer:** with the derivation present, it raised the same way through `FidelityCheck.text()` while recording its faithful check.

**Also measured:**
- **The boundary is exact.** 4,300 fraction digits pass and 4,301 fail. A 4,300-digit sum passes and a 4,301-digit sum fails.
- **The consumer's own V-N2** fails on a `1e-5000` variant in the same way as the producer's (case 1's cause, on the consumer path).
- **A wider reach.** At `64095e0` the producer also failed on an ordinary-looking date such as noncurrent 700 plus current `1e-4299`: its total's coefficient has 4,302 digits.

### 8.2 The repair (`27be586`; regressions first in `9c567df`)

- **`exact_decimal_value` (new):** the exact `Fraction` of a decimal in plain notation, as `canonical_decimal` writes it. It is built from chunks of at most 512 digits, below 640, the smallest limit a process can set. V-N2 uses it in place of `Fraction(canonical decimal)`.
- **`exact_decimal_text`:** renders digits in the same bounded chunks, and finds the powers of 2 and 5 in the denominator by repeated squaring. The notation is unchanged.
- **Representations** of `ReportedQuantity`, `VerifiedInstantVariant` and `FidelityCheck` stay exact and never reach the limit.
- **Unchanged:**
  - the value rule: no exponent or magnitude cutoff;
  - process-wide settings: the integer-string limit and the `decimal` context are never read for these conversions, and never changed;
  - the recorded text: byte-identical for every value that rendered before (pinned against the pre-repair formatter on 5,000 ordinary amounts, and by part O's byte-identical re-run);
  - every other part of the producer and the consumer.
- **Reading R14:** the 512-digit chunk makes the results independent of the configured limit. A test lowers the limit temporarily to 640, the smallest CPython allows (never raising or disabling it), and restores it.

### 8.3 Tests

`PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests -t .`: **2,775 tests pass** (2,758 before the repair).

**17 new tests:**
- **Regressions (15).** Committed first in `9c567df`. 14 were marked as expected failures at `64095e0`, each confirmed to fail on the integer-string limit; the repair removed the markers and all pass. They cover:
  - both end-to-end producer failures;
  - consumer resolution with the check read back from the stored evaluation, including a case that isolates the consumer path (no producer run renders the long total);
  - positive and negative amounts;
  - values around the limit: 4,299 to 4,302 digits, and the lowest settable limit;
  - a sum whose coefficient exceeds the limit while its members do not;
  - a retry after partial ingestion that preserves every stored record (interrupted before NET_DEBT, and before cash);
  - unchanged process-wide numeric settings, asserted around every new producer and consumer test;
  - faithful rounding to zero (`1e-5000`, alone and beside a cancelled `1e30` or `1`) distinguished from erroneous cancellation (`1e-300` beside a cancelled `1e30`, UNFAITHFUL).
  - The fifteenth guards the formatting of ordinary amounts; it passed before the repair and still does.
- **Added with the repair (2):** a round trip against libmpdec at 1 to 9,000 digits, around 512, 640 and 4,300; and the representations.

### 8.4 Repair diagnostic (part P, appended)

`diagnostics/s0_net_debt_blockers/n2_repair_long_exact_amounts.py` → `n2_repair_long_exact_amounts.json`. Parts A–O and their outputs are unchanged (control P7).

**Four steps:**
1. The stores the repaired producer writes (this branch).
2. The failing head (a clean worktree of `64095e0`): its producer from scratch, with the partial store it leaves; and its consumer on the repaired stores.
3. Master's production and the approved reference model (a clean worktree of `51b2481`, src identical to master `0338f5c`).
4. Verification on this branch.

The output reproduces byte for byte.

**The approved mathematical contract** is checked with an oracle independent of the repaired code:
- exact values in libmpdec, which has no integer-string limit, inside a thread-local context with Inexact trapped;
- correct rounding by Python's `float()` parser;
- the check line, built from those values.

**Controls (all pass):**
- **P1:** the failing head reproduces both failures at the reported functions.
- **P2:** master completes case 1 with NET_DEBT 0.0.
- **P3:** the repaired production matches the contract on every case.
- **P4:** the repaired stores are deterministic, and every record the failing head wrote before it stopped equals the repaired producer's record.
- **P5:** a retry from each crashed partial store completes and preserves every record.
- **P6:** no process-wide numeric setting changes in any step.
- **P7:** parts A–O are unchanged.

Two deliberate in-memory perturbations of production were each detected by P3 and wrote nothing: an exact text truncated to 4,300 characters, and a changed recorded policy name.

| Case | Failing head (producer / consumer) | Repaired outcome and recorded check |
|---|---|---|
| P01 owner case 1: `1e-5000` | stops / stops | SOLVED 0.0; `exact 1E-5000, stored 0.0, correctly rounded 0.0, FAITHFUL_BUT_CORRECT_ROUNDING_YIELDS_ZERO (…)` |
| P02 owner case 2: `1e200 + 1e-4200` | stops / stops | Resolved 1e+200 (the solve is NON_CONVERGENT); the full 4,402-character exact decimal, FAITHFUL |
| P03 negative tiny: cash `1e-5000` | stops / stops | SOLVED 0.0; `exact -1E-5000 … correctly rounded -0.0, FAITHFUL_BUT_CORRECT_ROUNDING_YIELDS_ZERO (…)` |
| P04 negative long: `1e-4200 - 1e200` | completes / stops | Resolved -1e+200; FAITHFUL |
| P05 `1e-5000` beside a cancelled `1e30` | stops / stops | SOLVED 0.0; FAITHFUL_BUT_CORRECT_ROUNDING_YIELDS_ZERO (the supplied 0.0 is the correctly rounded value) |
| P06 control: `1e-300` beside a cancelled `1e30` | completes / completes | INSUFFICIENT; `exact 1E-300, stored 0.0, correctly rounded 1e-300, UNFAITHFUL` (erroneous cancellation) |
| P07 / P08: 4,300 / 4,301 fraction digits | P07 completes in both; P08 stops in both | SOLVED 0.0; FAITHFUL_BUT_CORRECT_ROUNDING_YIELDS_ZERO |
| P09–P12: sums of 4,299–4,302 digits | 4,299 and 4,300 complete; 4,301 and 4,302 stop | Resolved 1e+200; full exact decimals, FAITHFUL |
| P13: refusal naming the long total | stops / completes | Refused (exact R1 vs R2 disagreement); the refusal names the full 4,402-character total; INSUFFICIENT |

**Retry after partial ingestion,** from the real crashed states of `64095e0`:
- P02 had written its document, three chunks and three observations;
- P03 had written its document and two components;
- P11 and P12 had written their three components.

Each retry completes, and every earlier record is preserved.

**The approved reference model shares the rendering failure.** It is reported here and not modified.
- **Producer:** part K's refusal text calls `str(Fraction)`. It stops on P01, P02, P05, P07, P08, P11, P12 and P13, already at 4,300 fraction digits, because the denominator 10^4300 has 4,301 digits.
- **Consumer:** it stops in part M's `fidelity` record (`str(amount)`) on P01, P03, P05, P07 and P08, and in part N's `exact_decimal` on P02, P04, P11 and P12.

The repair is therefore verified against the mathematical contract, not against the reference's output.

**Part O, re-run after the repair:** its output is byte-identical (0 differences; controls O1–O5 pass).

### 8.5 Count correction

Part O records **87 synthetic cases** (J 12, K 22, L 19, M 23, N 11), 267 steps and 104 evaluations. The commit message of `64095e0`, the first description of #35 and my report said 67 cases. A progress message also gave wrong figures (186 evaluations across 327 steps). The PR description is corrected; the commit message is not rewritten.

### 8.6 Limitations (added)

- **Inherited from stage 1, unchanged:** a token's canonical decimal, and so its exact text, grows linearly with its exponent. `1e-100000` gives 100,002 characters and takes about 0.3 s to parse and render here. Memory is the only bound, and no cutoff is authorized.
- **P13 differs from master by design.** Master's float comparison writes NET_DEBT 1e+200 there, while N2 refuses it: R1 and R2 differ exactly by 1E-4200. This is approved N2 behaviour, as in X1, not an effect of the repair.

### 8.7 Status

- Draft PRs #34 and #35. **Neither may be merged.**
- No migration, optional schema, methodology expansion or gate advancement.
- Q2–Q6 and the remaining Q7 decisions stay open. TTM comparison and valuation stay disabled, outputs stay `SHADOW_ONLY`, and the S0 gate is not passed.

## 9. Merge record (appended 2026-10-14)

The owner reviewed the repair (2,775 tests pass independently; part P passes every control), kept the test that temporarily lowers the integer-string limit and restores it, and authorized merging #34 and #35, in that order, at pinned heads. Each step ran as a separate action with its own permission prompt.

| Item | Value |
|---|---|
| Master before | `0338f5c64bfcfb72ffd81a4baa42f08a0d7a8018` |
| #34 head (authorization record) | `51b24811c31c3e69dd6ca9976ec16864c2739487` → merge commit `f92f09e5bf1552b2eac890a0b8ea3eab4be6704a`, 2026-10-14T20:10:26Z |
| #35 head (implementation and repair), retargeted to `master` | `84a22f75f4de09cd406a08b4ecd6643c46afb7ba` → merge commit `a665e85f1610b1abd6999c6089d8ff3d21d77221`, 2026-10-14T20:10:54Z |
| Tested tree | `3016bfbc13df10955cc3da920b6697158710e38e` |

**Checks before acting:** the live pins, bases and mergeability matched; merge commits were allowed, and branch deletion on merge was off.

**Checks after:**
- #35's head was unchanged after #34's merge.
- The prospective merge tree equalled the tested tree before #35 was merged, and `master` at `a665e85` has exactly that tree.
- **2,775 tests pass** on it.
- Both branches and every original commit are preserved. There was no squash, rebase, force-push or direct push.

**Reproducibility clarification (part P).** The owner's rerun of part P produced identical results and controls. Its bytes differed solely at `/code/repaired/head`, which changed from `27be5866efccc981e421ebc3d37d3a78178b9a60` to `84a22f75f4de09cd406a08b4ecd6643c46afb7ba`: that field records the checkout the verification ran from. Literal byte reproduction therefore depends on the recorded checkout metadata. The frozen output (`n2_repair_long_exact_amounts.json`) is preserved unchanged.

**Retained limitations:** those in §7.5 and §8.6, including A2b and the inherited canonical-text growth. Legacy stores remain unmigrated; optional schemas and citation collapsing remain unauthorized.

No further implementation or methodology change is authorized. Q2–Q6 and the remaining Q7 decisions stay open, v2.5 stays inactive, TTM comparison and valuation stay disabled, outputs remain `SHADOW_ONLY`, the other stage gates remain, and the S0 gate is not passed.
