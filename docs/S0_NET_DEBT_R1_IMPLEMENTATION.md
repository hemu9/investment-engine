# Net-Debt Combined-Total Contract: Implementation Note (N1′, P0, C1, N1b, COMPARISON_ONLY)

**Authority.** The owner's authorization of 2026-10-12, recorded in `docs/METHOD_CHANGE_RFC_NET_DEBT_COMBINED_TOTAL_SCOPE.md` §11 and `docs/IMPLEMENTATION_PLAN.md` §10.8 (PR #31, `24faa3c`). It covers a bounded implementation of RFC Revision 5 with decisions 1–6, and COMPARISON_ONLY for decision 6.
- **N2 is deferred and unapproved.**
- **C09 remains a known limitation.**

**Branch (historical).** `data/s0-net-debt-r1-consumer-validation`, stacked on #31 at `24faa3c`. It is a separate draft PR, and **neither PR may be merged**.

**Current status: MERGED 2026-10-12 UTC.** #31 merged as `2327331` and #32 (head `503dcf0`) as `feba2ff`. Master's tree equals the tested tree `73b16a7`. See §9.

**Not authorized:**
- debt-definition, currency, lease, rounding, revenue-family, financial-institution-scope or legacy-migration changes;
- any `ENGINE_SPEC.md` change, or activating v2.5;
- any typed accession field or new persisted record type.

TTM comparison and valuation stay disabled. All outputs stay `SHADOW_ONLY`, and the S0 gate is not passed.

This note is written **before implementation** (AGENTS.md workflow, steps 1–5). The results are appended in §7 after the implementation and tests.

## 1. Reading

- **`docs/ENGINE_SPEC.md`:**
  - §3.1 (point-in-time correctness; no look-ahead);
  - §3.2 (facts and calculations stay separate; NET_DEBT is a DERIVED calculation);
  - §81.6;
  - §82.2–§82.5 (invariants, the package boundary, influence states).

  Nothing here touches `decision`, `counterfactuals` or `portfolio`. The change stays inside `point_in_time` and `expectations`, which already depend on each other in this direction.
- **`docs/IMPLEMENTATION_PLAN.md`:** §10.2 (S0b-5, PR #17), §10.7 and §10.8.
- **The RFC,** Revisions 1–5 and §11, with the evidence in `diagnostics/s0_net_debt_blockers/` (parts A–G).
- **Code:**
  - `point_in_time/market_data.py`: the S0b-5 producer block, `_make_fact_observation`, `_filing_document`;
  - `expectations/reverse_dcf.py`: `_resolve_metric_fact_at`, `_resolve_latest_metric_fact`, `_resolve_group`, `_values_conflict`, the evaluate path and `_store`;
  - `point_in_time/period_identity.py`: `SEC_XBRL_FILING_SOURCE_TYPE`;
  - `point_in_time/metrics.py`: provenance validation;
  - `point_in_time/temporal.py`: the inclusive `<=` visibility rule of the shared resolver.

## 2. Requirement (restated)

1. **N1′ (producer).** A combined total (`DEBT_TOTAL_LONGTERM_AND_SHORTTERM`, R1) is never the sole basis for NET_DEBT.
   - A derivation's basis is a complete component representation: R2, otherwise R3.
   - Where R1 is also present for the same filing and date, it must agree exactly. This is a same-filing **consistency check**, not corroboration.
   - Disagreement keeps today's refusal.
2. **P0 (producer repair of S0b-5).**
   - **Evidence set.** For each (filing, date) the current run touches, the evidence set is the current responses plus eligible already-stored components of the same company, filing document and date.
   - **Same id.** An existing NET_DEBT with the same id is a replay only if it is the same derivation. Otherwise nothing is written, a typed skip is recorded, and the stored observation is left unchanged.
3. **C1 (consumer, reverse DCF).** A DERIVED NET_DEBT with any S0b-5 component-id input is in scope, and is consumable only if all of these hold:
   - **Inputs:** FACTs, bound through a non-null `source_id` to an existing `SEC_XBRL_FILING` `SourceDocument` that is visible under RESEARCH_AS_OF at the evaluation time. All from one filing, of the candidate's company and period, finite, and visible.
   - **Roles:** exactly one representation's debt members, and one cash input.
   - **R1 basis:** if the basis is R1, it must be consistent with a complete component representation in the same filing.
   - **Same-filing evidence** (eligible only) has a single value per component, agreeing representations, a passing cross-check and the priority cash concept.
   - **The candidate's value** equals debt minus cash.
4. **Retention (Revision 4).** A candidate whose own value fails the engine's numeric check is never removed by C1. It stays in group resolution.
5. **COMPARISON_ONLY (decision 6).** A finite candidate that fails C1 stays a comparison-only claim:
   - **Disagreement detection** uses the engine's `_values_conflict` over every visible candidate.
   - **The value** comes only from permitted candidates, through the engine's `_resolve_group`. A comparison-only claim never supplies it, establishes agreement or becomes the representative.
   - **Only comparison-only claims** give INSUFFICIENT_EVIDENCE.
6. **N1b.** The unreconciled combined-total guard and the same-concept cash check apply only to validated candidates, with RFC §3.4's precedence.
7. **Evidence.** Comparison-only claims and their exclusion reasons are preserved in the evaluation's evidence.
8. **Unchanged:** out-of-scope producers (FACT NET_DEBT, or DERIVED with no component input) and explicit overrides. Stored observations and historical evaluations are never modified.

## 3. Assumptions and readings (stated before implementation)

- **A1. Shared definitions.** The S0b-5 component metric ids, the three representations, the cash priority and the representation assessment move to one new module, `point_in_time/net_debt_components.py`. It has no network access and no I/O, and both producer and consumer use it.
  - `market_data` keeps its existing public names, including `DEBT_COMPONENT_METRIC_IDS`, `_DEBT_REPRESENTATIONS` and `_CASH_PRIORITY`, as aliases.
  - The engine continues not to import the network-fetching `market_data`.
  - The source type reuses `period_identity.SEC_XBRL_FILING_SOURCE_TYPE`.
- **A2. Basis order.** The basis is the first complete non-R1 representation in S0b-5's existing order (R2 before R3). That is the order today's producer already uses among R2 and R3.
- **A3. P0's point-in-time semantics.** The producer acts at system time. Stored components and filing documents are read under OPERATIONAL_REPLAY_AS_OF at the run's own `recorded_at`, using the shared resolver, which is inclusive.
  - **Eligible:** FACT, the company, `source_id` equal to the filing document this producer creates for the accession (reference identity; nothing is parsed), a document of the SEC type visible under that mode, the period end, and a finite value.
  - **Scope:** P0 evaluates only (filing, date) keys the current responses touch. It never creates a derivation for a key the current run does not touch.
  - *Revised in §8.2 (owner review):* eligibility applies to the whole evidence set, current responses included, and every read is scoped to the relevant whole lineages.
- **A4. P0 replay validation.** An existing observation with the producer's NET_DEBT id is a replay only if it is DERIVED, has the same set of input observation ids, and has the same value as the re-derivation. Anything else, including a refusal now, records a typed skip and writes nothing.
- **A5. Inconsistency in P0.** More than one distinct value for one component in the evidence set means no derivation. That can arise only from observations with different ids, because today's ids are one per (component, filing, date). Today's within-run inconsistent-duplicate refusal is unchanged.
  - **C09 is unchanged:** a later differing value the producer never stores is invisible to P0 and C1 alike.
- **A6. Where C1 applies.** Wherever the reverse DCF resolves NET_DEBT from the repository:
  - at the snapshot anchor;
  - and, when there is no anchor (both duration inputs overridden or absent), on the latest period's group, with the same contract.

  There is never a fallback to another period. MISSING and INCOHERENT_SNAPSHOT keep today's meaning. Every visible candidate (permitted or comparison-only) counts as visible.
- **A7. Document visibility in C1.** A document must be among `documents.research_as_of(as_of)`. If the engine has no documents repository, in-scope candidates fail closed: they become comparison-only claims (`INPUT_NOT_BOUND_TO_A_VISIBLE_SEC_FILING`).
  - *Revised in §8.2 (owner review):* the same test, read through the document's own lineage only.
- **A8. Internal reasons.**
  - New `_ResolutionReason` values: `NET_DEBT_NOT_REVALIDATED` and `UNRECONCILED_COMBINED_DEBT_TOTAL` (insufficiency), and `CASH_VALUE_CONFLICT` (a conflict).
  - These are internal. `GapStatus` and every persisted type are unchanged.
- **A9. Evidence.**
  - **Blocked net-debt input:** the evidence holds every visible candidate at the period, plus the combined totals and cash involved in the guard or cash conflict. The note names every reason, every comparison-only claim and its exclusion reason, and every retained invalid candidate.
  - **SOLVED evaluation:** the comparison-only claim ids are added to `evidence`, and one sentence naming them and their exclusion reasons is appended to the existing `uncertainty.notes`. This happens only when such claims exist. No field is added.
  - *Revised in §8.2 (owner review):* the sentence is also appended when another input blocks.
- **A10. Test revisions.** Only as the approved change requires:
  - `test_r1_a_combined_total_is_used_alone` and `test_concepts_used_names_every_representation_actually_derived` (`test_market_data_net_debt.py`) pin standalone R1;
  - `test_case_6_…` (`test_period_identity.py`) uses a standalone combined total only to make a NET_DEBT exist;
  - `test_a_derived_net_debt_over_real_fact_inputs_reaches_a_solved_gap` (`test_net_debt_derived_category.py`) uses an in-scope shape C1 refuses: one debt component plus cash, on two non-SEC documents.

  Each keeps its protections, with a fixture that satisfies the approved contract. The refused shapes are pinned by new tests.

## 4. Implementation plan

1. **`point_in_time/net_debt_components.py`** (new; definitions and pure functions):
   - component metric ids and the cash priority;
   - the representations;
   - `assess_component_values` (complete representations, the N1′ basis, agreement, cross-check, cash);
   - `is_finite_number`.
2. **`point_in_time/market_data.py`.** It imports these definitions and rewrites the NET_DEBT block for N1′ and P0, keeping today's message formats and adding typed messages for the new refusals. The docstring is updated.
3. **`expectations/reverse_dcf.py`:**
   - **`_resolve_net_debt_at`:** C1, the retention rule, COMPARISON_ONLY, N1b and precedence, reusing `_values_conflict` and `_resolve_group`;
   - the evaluate path uses it at the anchor and on the latest-period path;
   - comparison-only ids and notes are carried into the evidence (A9);
   - the new internal reasons are added.
4. **Tests:**
   - new `tests/point_in_time/test_market_data_net_debt_p0.py` (N1′ and P0);
   - new `tests/expectations/test_net_debt_consumer_validation.py` (C1, COMPARISON_ONLY, N1b, precedence, scope, overrides, temporal boundaries, C09);
   - the A10 revisions.
5. **Diagnostic, appended** (`diagnostics/s0_net_debt_blockers/implementation_comparison.py` → `.json`). On #24's DEVELOPMENT data in the three ingestion layouts, it compares:
   - **legacy stores** populated by the pinned `master` (`f17c3fc`) producer, evaluated by the new engine;
   - **fresh stores** populated by the repaired producer, evaluated by the new engine;
   - the pinned `master` engine on its own stores (the baseline);
   - the RFC reference model on both store types.

   It measures status counts, the usable (SOLVED) set, evidence changes and ingestion-history dependence. A fidelity check requires the reconstructed legacy store to match the `master` export exactly.
6. **Checks:** relevant tests, then the full suite, reproducibility of every diagnostic, and an inspection of the full diff.

## 5. Acceptance tests (defined before implementation)

**Producer (N1′, P0):**
- **P1.** R1 alone with cash: no NET_DEBT, and a typed "combined total uncorroborated" skip. The components stay stored as FACTs.
- **P2.** R1 = R2: the basis is R2, the value is unchanged, and the formula records the R1 consistency check.
- **P3.** R1 ≠ R2: no NET_DEBT; the conflict is recorded (unchanged).
- **P4.** R2 and R3 without R1: unchanged.
- **P5.** Partial ingestion, combined first. Run 2 supplies only components: P0 sees the stored combined total, refuses with a conflict, and writes nothing. In a fresh repaired store, run 1 wrote nothing (N1′).
- **P6.** Partial ingestion, components first. Run 2 supplies only the combined total: P0 sees the stored components, refuses with a conflict, and records that the stored R2 NET_DEBT is not reproduced. It stays unchanged.
- **P7.** Identical replay writes nothing.
- **P8.** An existing same-id NET_DEBT with different inputs, for example a legacy R1 basis: no write, and a typed "not reproduced" skip.
- **P9.** A stored component recorded **after** the run's `recorded_at` is not used. Recorded-time boundary.
- **P10.** A stored component of another company, another filing document, another date, a non-SEC document or a non-finite value is not used.
- **P11.** C09: a later inconsistent component value is not stored. The earlier NET_DEBT stays, and this is pinned as a limitation.

**Consumer (C1, COMPARISON_ONLY, N1b, precedence, scope):**
- **E1.** A valid R2 derivation from the producer: SOLVED (unchanged).
- **E2.** A legacy R1-only derivation (no component representation): a comparison-only claim; INSUFFICIENT (`NET_DEBT_NOT_REVALIDATED`). Its id and reason are in the evidence.
- **E3.** A legacy R1-basis derivation with a consistent R2 in the same filing: consumable.
- **E4.** A stale R2 derivation whose filing also has a disagreeing combined total (the components-first store): comparison-only.
- **E5.** A usable 600 and an excluded finite 650: CONFLICTING, with both ids and the exclusion reason recorded.
- **E6.** A usable 600 and an excluded finite 600: SOLVED from the usable one only. The excluded id and reason are in the evidence and notes.
- **E7.** One excluded finite candidate only: INSUFFICIENT; its value is never used.
- **E8.** Two excluded finite candidates that differ: CONFLICTING.
- **E9.** Invalid values: a NaN or string FACT, a NaN in-scope candidate retained, and an excluded finite claim beside an invalid one. Outcomes match the engine's existing comparison and NON_NUMERIC behaviour.
- **E10.** Unsupported shapes:
  - DERIVED components;
  - a non-SEC document;
  - two filings;
  - another company or date;
  - a non-finite input;
  - two cash inputs;
  - an extra input;
  - no documents repository on the engine.

  Each is excluded with its typed reason.
- **E11.** Conflict and guard combinations (A1–A7 of the RFC):
  - value + guard;
  - value + cash + guard;
  - cash + guard;
  - value with a partly reconciling total;
  - guard only;
  - value only;
  - cash only.
- **E12.** Out of scope:
  - a FACT NET_DEBT, and a DERIVED NET_DEBT from non-component inputs: unchanged, and not guarded;
  - an out-of-scope candidate disagreeing with an in-scope one: CONFLICTING;
  - a non-finite explicit override is still rejected by `ReverseDCFAssumptions`.
- **E13.** Temporal boundaries under RESEARCH_AS_OF:
  - an excluded claim, or a combined total, from a filing not yet public has no effect;
  - once public, it does;
  - a document that is not yet visible fails C1.
- **E14.** The latest-period path, when revenue and shares are overridden: the same contract, with no fallback to an older period.
- **E15.** Existing stores are never modified. The repository contents are identical before and after evaluation.

**Regression:** the full suite passes, with only the A10 revisions.

## 6. Comparison plan

See §4 item 5. Counts and refusal reasons are **not** assumed to match the reference model or each other. Every difference between the implementation and the reference model is listed and explained, or reported as a defect.

## 7. Results (appended after implementation)

### 7.1 What changed

- **`point_in_time/net_debt_components.py`** (new). The S0b-5 component ids, the three representations, the cash priority, `assess_component_values` (N1′: the first complete non-R1 representation is the basis) and `is_finite_number`. It has no network access and no I/O.
- **`point_in_time/market_data.py`.**
  - Its constants are now aliases of the shared definitions, and the filing document's source type is `SEC_XBRL_FILING_SOURCE_TYPE`.
  - The NET_DEBT block implements N1′ and P0:
    - the evidence set includes the eligible stored components, read under OPERATIONAL_REPLAY_AS_OF at the run's `recorded_at`;
    - an existing id is a replay only for the same inputs and value;
    - typed messages cover "combined total uncorroborated", inconsistent evidence-set values and "not reproduced".
  - Today's message formats are kept, and the docstring is updated.
- **`expectations/reverse_dcf.py`:**
  - `_resolve_net_debt` (C1, the retention rule, COMPARISON_ONLY, N1b, precedence), used at the anchor and on the no-anchor latest-period path;
  - three internal reasons;
  - comparison-only ids and an evidence sentence carried into the stored evaluation;
  - `_resolve_group`'s numeric check now calls the shared `is_finite_number`, an identical rule.

  `GapStatus`, `ExpectationsGap` and every persisted type are unchanged.

### 7.2 Tests

**The full suite passes: 2,645 tests** (2,604 before, plus 41 new).
- **New:** `tests/point_in_time/test_market_data_net_debt_p0.py` (P1–P12) and `tests/expectations/test_net_debt_consumer_validation.py` (E1–E15 and the end-to-end partial-ingestion orders).
- **Revised (A10 only):**
  - `test_r1_a_combined_total_is_used_alone`, now `…_alone_is_never_the_sole_basis`;
  - `test_concepts_used_names_every_representation_actually_derived`, whose 2024-12-31 period now derives from R3 with R1 as the consistency check (values 600 and 750 unchanged);
  - `test_case_6_…`, whose fixture adds a complete component representation so a NET_DEBT still exists;
  - `test_a_derived_net_debt_over_real_fact_inputs_reaches_a_solved_gap`, whose fixture is now an R2 derivation on one SEC filing document.
- **Pinned:** the former shape of the last fixture is now pinned as a comparison-only claim (`test_its_former_shape_is_now_a_comparison_only_claim`).

**Mutation check.** Ten defects were planted, one at a time, in a scratch copy of `src`. Each was detected by the tests targeting it:
- Revision 2's guard-before-conflict;
- missing references binding;
- the retention rule removed;
- comparison-only claims dropped from disagreement detection;
- document visibility skipped;
- N1′ removed;
- P0's stored evidence removed;
- P0's recorded-time filter removed;
- P0's replay validation removed;
- P0's document-type check removed.

### 7.3 Comparison with the pinned master and the reference model

The diagnostic is `diagnostics/s0_net_debt_blockers/implementation_comparison.py` → `implementation_comparison.json`, on #24's DEVELOPMENT data, RESEARCH_AS_OF, 13 issuers × 19 dates, in three ingestion layouts.
- **Legacy stores** are populated by the pinned `master` producer (`f17c3fc`) and rebuilt under this branch's code. The rebuilt stores match master's export exactly: all 34,163 observation fingerprints and every document.
- **Fresh stores** are populated by this branch's repaired producer.

| CONFLICTING / INSUFFICIENT / SOLVED | One run | Combined total first | Components first |
|---|---|---|---|
| Pinned `master` (today's producer and engine) | 22/198/27 | 33/175/39 | 22/175/50 |
| Legacy store, this branch's engine | 22/217/8 | 33/206/8 | 22/217/8 |
| Fresh store, this branch's producer and engine | **19/220/8** | **19/220/8** | **19/220/8** |

- **Reference model:** the implementation and the reference model (RFC Revision 5's N1′ + C1 + N1b + COMPARISON_ONLY) **agree on every row**, in status, net-debt condition and resolved value, for both store types in all three layouts. There are 0 mismatches.
- **The usable (SOLVED) set** is MCD's 8 rows in every layout and store type. Against master's one-run store, it loses:
  - HON's 7 rows, whose figure omits a face debt line production counts as debt (investigation report, ND1);
  - UNH's 12 rows: 1 from a combined total alone, and 11 refused by the guard because a 10-K combined total differs from the 10-Q face-line debt.

  The split layouts lose more rows (39 and 50 SOLVED under master), whose results depended on ingestion order: HON, MRK and UNH.
- **Producer.** Fresh stores hold fewer NET_DEBT observations, and no fresh id carries a value that differs from the legacy one:

  | Layout | Legacy | Fresh | Difference |
  |---|---|---|---|
  | One run | 275 | 247 | the 28 combined-total-only derivations (HON 4, UNH 24) are not written |
  | Combined total first | 441 | 247 | |
  | Components first | 441 | 413 | stale R2 derivations from the first run remain stored, unchanged |

### 7.4 Evidence changes (against master, same rows)

The new engine adds to the stored evidence:
- **the combined totals cited by the guard:** UNH 14 ids, WMT 27 ids, counted across rows;
- **comparison-only and other net-debt candidates on blocked rows:** for example UNH 10 ids in the legacy one-run store, and MRK 27 in the legacy split stores.

Fresh stores also **lack** the ids of derivations that were never written: HON 7, UNH 4. No SOLVED row holds a comparison-only claim in this sample.

### 7.5 Ingestion-history dependence (reported, not assumed)

- **Pinned `master`:** the usable set depends on the layout (27, 39 or 50 SOLVED).
- **Legacy stores, new engine.** The usable set is identical in every layout. **The refusal type still depends on history:**
  - with the combined total first, today's producer stored combined-total-only derivations, and they become comparison-only claims;
  - that makes 11 UNH rows CONFLICTING instead of INSUFFICIENT;
  - WMT's net-debt condition changes on 14 rows, with its status unchanged because of revenue.
- **Fresh stores.** Status is identical in every layout. The net-debt reason differs on MRK's 19 rows and UNH's 4 when components arrive first: R2 derivations written before the combined total arrived are stored, and become comparison-only (`NET_DEBT_NOT_REVALIDATED`, not `INCOHERENT_SNAPSHOT`).
- **Fresh compared with legacy:**
  - UNH's 3 cross-filing rows are CONFLICTING in legacy stores but INSUFFICIENT (`UNRECONCILED_COMBINED_DEBT_TOTAL`) in fresh ones. A fresh store never holds the combined-total-only derivation, so the difference surfaces only through the guard, with the combined total in the evidence.
  - HON's rows are `NET_DEBT_NOT_REVALIDATED` (legacy) rather than MISSING (fresh).

### 7.6 Limits of the "preserved disagreement" claim

Comparison-only claims preserve a disagreement **only where a derivation is actually stored**:
- **Fresh stores** never store a combined-total-only derivation. There, an unreconciled combined total is surfaced by the guard as an insufficiency, never as a conflict.
- **C09 remains a known limitation** (N2 is deferred and unapproved). A differing component value that the producer never stores cannot be recovered by any consumer rule (`test_p11_…`).

### 7.7 Limitations

- C09, with N2 deferred.
- Instants carry no unit, so units cannot be verified.
- The binding is the verified `SourceDocument` reference; there is no typed accession.
- Out-of-scope producers are unvalidated by design.
- Legacy stores are validated at consumption, never migrated.
- This is one 13-issuer DEVELOPMENT sample.
- **Earlier diagnostics are pinned to master.** Parts A–G and their committed outputs reproduce byte for byte under the pinned `master` code (verified). They are not expected to reproduce under this branch's changed engine.
- **Nothing is passed or activated:** TTM comparison and valuation stay disabled, outputs stay `SHADOW_ONLY`, and the S0 gate is not passed.

## 8. Repair after the owner's review (appended 2026-10-12)

The owner's review of draft PR #32 reproduced three implementation gaps.
- **Regressions first.** Each gap is reproduced by a regression committed first as an expected failure (`271b067`).
- **Repair.** New commits on the same branch: `3994860` (scoped read-only queries) and `3178e39` (the repair).
- **Comparison.** `9bda545` appends the part I diagnostic.
- History is not rewritten.

The approved contract is unchanged. The repair changes no methodology, persisted schema, temporal-resolution rule, influence state or stage gate. N2 stays deferred, and C09 stays a known limitation.

### 8.1 Gaps reproduced

1. **P0 eligibility covered stored components only.** Observations from the current response entered the derivation unchecked, including an existing observation reused through the replay path.
   - Cash recorded 09-01 and DebtCurrent recorded 09-03; a 09-02 run repeating DebtCurrent with new noncurrent debt. The 09-03 record entered the derivation and raised `TemporalIntegrityError`.
   - A pre-existing `PRESS_RELEASE` document under the filing-document id, with every R2 component in the current response: NET_DEBT 600. A superseded filing-document version behaved the same.
   - Current noncurrent debt of +inf (also -inf and NaN): a non-finite NET_DEBT.
   - A reused observation of another company, another filing document or another balance-sheet date was used.
2. **The net-debt evidence explanation was lost when another input blocked.** A valid 600 plus a comparison-only 600 (`INPUT_NOT_FACT`), with a revenue conflict blocking: the excluded id was in the evidence, but the notes held only the revenue conflict. It was also lost when net debt blocked through the engine's own comparison, without one of the contract's refusals.
3. **Broad reads resolved revisions outside the relevant scope.**
   - Both producer and consumer enumerated every document lineage. An unrelated document revision tie raised `AmbiguousRevisionError` and aborted ingestion (OPERATIONAL_REPLAY_AS_OF) or valuation (RESEARCH_AS_OF).
   - Component reads resolved every period before filtering. A `DEBT_CURRENT` tie at another period aborted both.

### 8.2 Repair (revised readings of A3, A7 and A9)

- **A3′. Eligibility applies to the whole evidence set (producer).**
  - **Which observations.** For each (filing, date), every observation the key touches:
    - the current responses, new or reused through the replay path;
    - the stored components bound to that filing document at that date.
  - **Eligible** means the approved checks: FACT; this company; `source_id` equal to the accession's filing document; the balance-sheet date; a finite value; and visible at the run, that is, its lineage's current version under OPERATIONAL_REPLAY_AS_OF at the run's `recorded_at`.
  - **Filing document.** It must be an `SEC_XBRL_FILING` document that is its lineage's current version at the run. Otherwise the date is refused with an explanatory skip: `FILING_DOCUMENT_MISSING`, `FILING_DOCUMENT_NOT_SEC` or `FILING_DOCUMENT_NOT_VISIBLE_AT_THIS_RUN`.
  - **Exclusions.** Each excluded observation is named in one skip with its reason, and never used: `NOT_A_FACT`, `OTHER_COMPANY`, `NOT_BOUND_TO_THIS_FILING_DOCUMENT`, `OTHER_BALANCE_SHEET_DATE`, `NON_FINITE_VALUE` or `NOT_VISIBLE_AT_THIS_RUN`.
  - **Unchanged:**
    - instant FACT ingestion and every stored record;
    - S0b-5's within-run inconsistent-duplicate refusal, which still applies to the current response even when the stored fact it contradicts is not eligible;
    - every other message format.
- **A7′. Reads are scoped to the relevant whole lineages before the shared resolver runs.** The new read-only queries (authorized in the review) select whole lineages only. Every scope field is part of the lineage key, and the shared resolver is unchanged.
  - **Producer (OPERATIONAL_REPLAY_AS_OF):** the filing document's lineage, and the company's component lineages at the key's date.
  - **Consumer (RESEARCH_AS_OF):** the company's component lineages at the evaluation period, and the lineage of each bound document.
  - **Document visibility:** a document is visible when it is its own lineage's current version. That is equivalent to membership in the broad current set, and tests check it on both backends.
  - **Ties:** a tie inside the scope still raises. Nothing is caught, suppressed or chosen.
- **A9′. The net-debt evidence explanation is kept in every applicable stored outcome.**
  - **What:** comparison-only claims and their exclusion reasons, retained candidates, guard findings and notes. It is appended as `| net debt evidence: …` wherever net debt examined candidates:
    - when another input blocks;
    - when net debt blocks through the engine's own comparison.
  - **Not repeated:** a net-debt refusal whose note already carries it.
  - **Unchanged:** primary-blocker selection and the gap status.
  - **Scope:** only the authorized net-debt provenance. Other failing inputs are not reported.

**Not changed, and noted:** the NET_DEBT input's own read (`_visible_facts`, shared with revenue and shares) is master's existing all-period read. A revision tie in a NET_DEBT lineage at another period therefore still aborts evaluation, exactly as on master (`f17c3fc`). It is outside the review's scope, and this repair does not change it.

### 8.3 Tests

**The full suite passes: 2,678 tests**, 33 more than the 2,645 at `ee8d6d9`:
- 22 regressions and controls in `271b067`;
- 9 scoped-query tests in `3994860`;
- 2 controls in `3178e39`.

**The 13 regressions**, expected failures at `271b067`, pass with the repair:
- the future record repeated in the current response;
- a non-SEC filing document;
- a superseded filing-document version;
- non-finite current components (+inf, -inf, NaN);
- the company, binding and date checks on a reused observation (its FACT-check case was added with the repair);
- a revenue conflict, a missing price and a non-primary net-debt refusal keeping the exclusion reason;
- a net-debt conflict keeping its guard note;
- an unrelated document tie, in both modes;
- an irrelevant-period component tie, in producer and consumer.

**Controls** (passing before and after):
- an earlier reused record, and one at exactly the run's `recorded_at`, are evidence;
- a reused observation that passes every check is evidence;
- a tie inside the relevant component scope, or inside the filing document's lineage, still raises in both modes;
- a net-debt refusal that is the primary blocker names its evidence once;
- an other-input refusal without net-debt evidence is unchanged;
- a non-finite stored component is named with its reason;
- the inconsistent-duplicate refusal still blocks when the contradicted stored fact is not eligible.

**Scoped queries** (`tests/point_in_time/test_scoped_lineage_queries.py`, both document backends):
- with no tie, each query equals the broad query restricted to its scope;
- each mode keeps its own timestamp;
- ties outside the scope do not block, and ties inside it raise.

**Revised:** P10's non-SEC test now expects the explicit document refusal instead of "no complete debt representation". The current responses on that document are no longer evidence either.

**Mutation check:** 26 defects, planted one at a time in a scratch copy of `src`. All were detected:
- each eligibility check removed, and current-response observations exempted;
- each document check removed;
- broad document and component reads restored, in producer and consumer;
- a relevant tie suppressed, in producer and consumer;
- every document version treated as visible;
- the inconsistent-duplicate refusal limited to eligible evidence;
- exclusions not named in a skip;
- the gap-2 append removed or duplicated, or the contract refusals left without their evidence;
- the queries filtering by version id, filtering after resolution, resolving every JSONL lineage, or swapping modes.

### 8.4 Repaired comparison (part I, appended)

The diagnostic is `diagnostics/s0_net_debt_blockers/repair_comparison.py` → `repair_comparison.json`. Parts A–H and their outputs are untouched.
- **Initial side.** The initial implementation (`ee8d6d9`) is measured from a worktree. Its production sources are hash-checked against git.
- **Repaired side.** The repaired branch is measured on the same inputs: #24's DEVELOPMENT data, 13 issuers × 19 dates, three layouts.
- **Inputs.** Part H's master export is reused after its hashes are checked against part H's record.

**Checks:** all pass.
- Legacy reconstruction matches master's export exactly.
- Each fresh store equals the one part H's builder produces.
- The initial export reproduces part H's committed rows exactly: 1,482 rows, 0 mismatches.
- Part H's own `compare`, rerun under the repaired code with its output redirected outside the repository, reproduces `implementation_comparison.json` byte for byte.
- Part I's output reproduces byte for byte on a rerun.

| Initial → repaired | Legacy stores | Fresh stores |
|---|---|---|
| Evaluations compared | 741 | 741 |
| Status, blocker, net-debt value, net-debt input or evidence ids changed | **0** | **0** |
| Notes changed | 42 | 42 |

**The notes changes.** All 42 in each store type are the gap-2 append, and nothing else. They are all WMT rows (14 per layout), CONFLICTING because of a revenue value conflict.
- **Legacy stores:** the comparison-only NET_DEBT claims (`R1_WITHOUT_A_CONSISTENT_COMPONENT_REPRESENTATION_IN_THE_SAME_FILING`) and the unreconciled combined totals.
- **Fresh stores:**
  - one run, and combined total first: the guard's unreconciled-total finding;
  - components first: that finding plus the stale R2 derivation as a comparison-only claim (`REPRESENTATIONS_DISAGREE`).

**Producer (fresh stores).** All 39 stores are identical between the two implementations: every observation, every NET_DEBT and component record, and every run's NET_DEBT skips. On this sample:
- no observation is excluded by the newly uniform checks;
- no document or component revision tie exists.

**Producer (legacy stores):** not applicable. They hold master's own NET_DEBT records, rebuilt from the export, and the repaired producer never re-derives them.

**Against the reference model and master:**
- 0 mismatches with the reference model, for both store types in all three layouts;
- status counts and usable sets equal part H's everywhere, so §7.3's table and the MCD-only usable set are unchanged.

### 8.5 Limitations (added)

- **Ties inside the scope.** The scoped reads remove aborts caused by unrelated ties only. A tie inside the relevant scope still raises `AmbiguousRevisionError` and stops the run or evaluation, by design.
- **NET_DEBT's own read** is unchanged from master (§8.2).
- **Exclusions are not persisted.** They are reported in the producer's `skipped` list, like every other producer skip.
- **One sample.** The comparison exercises the repair's code paths on one DEVELOPMENT sample, where none of the reproduced conditions occurs. The regressions are what prove the gaps are closed.
- **Unchanged:** C09 with N2 deferred, and every limitation in §7.7. Nothing is merged, passed or activated: outputs stay `SHADOW_ONLY`, and the S0 gate is not passed.

## 9. Merge record (appended 2026-10-12)

The owner completed an independent review, ran all 2,678 tests and rechecked the original defect probes. The owner then authorized merging at pinned heads. Each GitHub action was approved through a human permission prompt.

| Step | Pin / result |
|---|---|
| Starting `master` | `f17c3fc3a491d30c48ac25ac0c5a89243cdc0624` |
| #31 head (authorization record) | `24faa3c9fe542ff9efb28fdd51daf3554f751a00` → merge commit `2327331ee25ae740ff9d7fe0ada9c8ce88e1df02`, 2026-10-12T22:49:37Z |
| #32 head (repaired implementation), retargeted to `master` | `503dcf0eafc1183bc745f2f3b167c1bf298a7f5f` → merge commit `feba2ff498d9c50ea44bffe1f70c0869b707b41c`, 2026-10-12T23:35:10Z |
| Prospective tree of #32 (local and GitHub's test merge) | `73b16a7adae81357d378fdfd64667eae32a11e88` |
| `master` tree after the merge | `73b16a7adae81357d378fdfd64667eae32a11e88`, equal to the tested tree |

- **Merges:** GitHub merge commits with each exact head enforced. There was no squash, rebase or force-push, and both branches are preserved.
- **Tests:** 2,678 pass on the tested tree.
- **Comparison:** the repaired results are in §8.4, with legacy and fresh stores reported separately. The ingestion-history dependence of refusal reasons in §7.5 still holds.
- **Remaining limitations:**
  - N2 is deferred and unapproved; C09 remains.
  - Units and typed accession binding are unresolved.
  - Ambiguity inside the relevant scope still raises.
  - NET_DEBT's pre-existing broad input query is unchanged.
  - Legacy stores are validated when read, never migrated.
- **Not authorized:** any further implementation. Q2–Q6 and the remaining Q7 items stay open. TTM comparison and valuation stay disabled, v2.5 is not activated, outputs stay `SHADOW_ONLY`, other stage gates remain, and the S0 gate is not passed.
