# Net-Debt Combined-Total Contract: Implementation Note (N1′, P0, C1, N1b, COMPARISON_ONLY)

**Authority.** The owner's authorization of 2026-10-12, recorded in `docs/METHOD_CHANGE_RFC_NET_DEBT_COMBINED_TOTAL_SCOPE.md` §11 and `docs/IMPLEMENTATION_PLAN.md` §10.8 (PR #31, `24faa3c`). It covers a bounded implementation of RFC Revision 5 with decisions 1–6, and COMPARISON_ONLY for decision 6.
- **N2 is deferred and unapproved.**
- **C09 remains a known limitation.**

**Branch.** `data/s0-net-debt-r1-consumer-validation`, stacked on #31 at `24faa3c`. It is a separate draft PR, and **neither PR may be merged**.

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
- **A4. P0 replay validation.** An existing observation with the producer's NET_DEBT id is a replay only if it is DERIVED, has the same set of input observation ids, and has the same value as the re-derivation. Anything else, including a refusal now, records a typed skip and writes nothing.
- **A5. Inconsistency in P0.** More than one distinct value for one component in the evidence set means no derivation. That can arise only from observations with different ids, because today's ids are one per (component, filing, date). Today's within-run inconsistent-duplicate refusal is unchanged.
  - **C09 is unchanged:** a later differing value the producer never stores is invisible to P0 and C1 alike.
- **A6. Where C1 applies.** Wherever the reverse DCF resolves NET_DEBT from the repository:
  - at the snapshot anchor;
  - and, when there is no anchor (both duration inputs overridden or absent), on the latest period's group, with the same contract.

  There is never a fallback to another period. MISSING and INCOHERENT_SNAPSHOT keep today's meaning. Every visible candidate (permitted or comparison-only) counts as visible.
- **A7. Document visibility in C1.** A document must be among `documents.research_as_of(as_of)`. If the engine has no documents repository, in-scope candidates fail closed: they become comparison-only claims (`INPUT_NOT_BOUND_TO_A_VISIBLE_SEC_FILING`).
- **A8. Internal reasons.**
  - New `_ResolutionReason` values: `NET_DEBT_NOT_REVALIDATED` and `UNRECONCILED_COMBINED_DEBT_TOTAL` (insufficiency), and `CASH_VALUE_CONFLICT` (a conflict).
  - These are internal. `GapStatus` and every persisted type are unchanged.
- **A9. Evidence.**
  - **Blocked net-debt input:** the evidence holds every visible candidate at the period, plus the combined totals and cash involved in the guard or cash conflict. The note names every reason, every comparison-only claim and its exclusion reason, and every retained invalid candidate.
  - **SOLVED evaluation:** the comparison-only claim ids are added to `evidence`, and one sentence naming them and their exclusion reasons is appended to the existing `uncertainty.notes`. This happens only when such claims exist. No field is added.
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
