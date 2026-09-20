# Phase 6 Checkpoint Report — Reference-Class Preregistration and Selection Integrity

**Status: ready for review.** Phase 5 (all seven structured-research roles) is formally closed as of `docs/PHASE_5_RESEARCH_SYNTHESIZER_CHECKPOINT.md`'s round-2 correction (committed as `446957a`). This checkpoint covers Phase 6's first slice — reference-class preregistration and selection integrity, per `docs/ENGINE_SPEC.md` §28 (outside-view/base-rate engine), §81.8 (reference-class selection integrity), and §81.17's required adversarial test family "reference-class conclusion changed by reasonable alternatives" — and Phase 6's **second slice** (see §15): the explicit §29/§33.7/§81.18 inside-view/outside-view comparison, now including its **round-2 correction** (this pass, see §15.9). Full suite: **670/670 passing** (627 pre-existing + 43 in `tests/inside_outside_view/`, up from 31). No Phase 0.5-5 file, and no existing Phase 6 first-slice file (`src/investment_engine/reference_class/*`), was modified in either the first slice's build or the second slice's build/correction — the second slice and its correction are confined entirely to `investment_engine.inside_outside_view` and its own tests. `docs/ENGINE_SPEC.md` and every governance document are untouched by this pass. `methodology_v2.2` unchanged.

**Round 2:** implements the four canonical Phase 6 integrity contracts committed to `docs/ENGINE_SPEC.md` §28/§81.8 (commit `cd03038`) — see §0.1 below.

**Round 3:** implements the two further canonical §81.8 contracts committed in `7ab0e61` — see §0.2 below. Rounds 2-3 are code-compliance passes only; no methodology beyond what was already committed to `docs/ENGINE_SPEC.md` was introduced, and every item §81.8 explicitly leaves unresolved (§13) remains unresolved.

**Second slice:** implements the §29/§33.7/§81.18 inside-view/outside-view comparison (`InsideOutsideComparison`) as its own new top-level package, `investment_engine.inside_outside_view` — see §15 below.

**Second slice, round 2 (this pass):** corrects the second slice's disagreement-grounding, scope-binding, and specification PIT contracts against `docs/ENGINE_SPEC.md` at commit `8c92809` — see §15.9 below.

## 0.1 Round 2: closing the four V2.2 reference-class integrity gaps

Each fix is a structural/typed enforcement, not a documentation-only or process change:

1. **Frozen, ex-ante historical case universe (gap 1).** `ReferenceClassSpecification` gained a required, non-empty, unique `candidate_case_universe: tuple[str, ...]` field, frozen at preregistration time. `ReferenceClassSelector.select()` and `_evaluate_candidate()` no longer accept a caller-supplied `candidate_case_ids` parameter at all — the case universe is read exclusively from `specification.candidate_case_universe`. A historical case that exists in the repository and would otherwise match perfectly, but was never part of the frozen universe, is now structurally invisible to selection: it appears in neither `included_case_ids` nor `excluded_case_ids` (`test_a_case_outside_the_frozen_universe_is_invisible_to_selection_even_if_it_would_match`, `test_select_no_longer_accepts_a_caller_supplied_case_id_list`, `test_candidate_case_universe_is_frozen_and_immutable`, `test_candidate_case_universe_must_be_non_empty`).
2. **Success/failure bound to an immutable success-rule identity (gap 2).** `CaseOutcome` gained a required, non-empty `success_rule_id: str`, and `CaseOutcomeRepository`/`InMemoryCaseOutcomeRepository` are now keyed by the composite `(case_id, success_rule_id)` instead of `case_id` alone — `get()` takes both. `ReferenceClassSpecification` gained a required, non-empty `success_rule_id: str`; `_evaluate_candidate()` now looks up `outcomes.get(case_id, specification.success_rule_id)`. An outcome recorded under a different success rule than the specification's own is indistinguishable from no outcome at all (reuses `OUTCOME_MISSING` — a new `SUCCESS_RULE_MISMATCH` reason was judged unnecessary since "no valid outcome under this rule" already accurately describes it). The same case may legitimately carry multiple `CaseOutcome` records, one per success rule (`test_outcome_recorded_under_a_different_success_rule_id_is_not_valid_evidence`, `test_same_case_can_carry_two_outcomes_under_two_success_rules_and_only_the_matching_one_is_used`).
3. **Typed, enforceable inclusion/exclusion/minimum-data rules (gap 3).** `ReferenceClassSpecification` gained three new typed fields, all defaulting to empty so existing preregistrations are unaffected unless a caller opts in: `inclusion_rules: tuple[MatchingCriterion, ...]` (a case must satisfy ALL, if any are preregistered), `exclusion_rules: tuple[MatchingCriterion, ...]` (a case is excluded if it satisfies ANY), and `required_matching_input_features: tuple[str, ...]` (a case is excluded unless its `matching_inputs` contains every named feature). The existing free-text `inclusion_criteria`/`exclusion_criteria`/`minimum_data_requirements` fields are preserved unchanged as documentary rationale — they no longer carry any enforcement burden. Three new `ExclusionReason` members (`INSUFFICIENT_MATCHING_DATA`, `FAILS_EXCLUSION_RULE`, `FAILS_INCLUSION_RULE`) make every rule-driven exclusion rule-grounded and typed, checked in `_evaluate_candidate()` immediately after the structural PIT gate and before the candidate's own `matching_criteria` (`test_typed_exclusion_rule_produces_a_rule_grounded_exclusion_reason`, `test_typed_inclusion_rule_excludes_a_case_that_fails_to_satisfy_it`, `test_typed_minimum_data_rule_excludes_a_case_missing_a_required_feature`).
4. **Frozen, preregistered materiality threshold (gap 4).** `ReferenceClassSelectionResult` gained a `materiality_threshold: Optional[float]` field, copied from `specification.materiality_threshold` at `ReferenceClassSelector.select()` time and validated non-negative. `alternative_differs_materially(class_id)` no longer accepts a `materiality_threshold` keyword argument at all — it reads only `self.materiality_threshold`. Post-hoc threshold shopping (calling the same result with a different threshold to get a different materiality answer) is now structurally unavailable, not merely discouraged; if no threshold was preregistered, the frozen field is `None` and the method always returns `None` (`test_result_freezes_the_specifications_own_materiality_threshold_at_selection_time`, `test_alternative_differs_materially_no_longer_accepts_a_call_time_threshold`).

All four fixes are confined to `src/investment_engine/reference_class/{specification,cases,selection}.py` and their tests/fixtures; no other package was touched.

## 0.2 Round 3: success-rule identity and persisted-result re-validation

Closes the two further contracts committed to `docs/ENGINE_SPEC.md` §81.8 in `7ab0e61`:

5. **`success_rule_id` identifies one immutable success-rule definition, not an arbitrary label (gap 5).** `ReferenceClassSpecification` gained `success_rule_signature()`, returning `(success_definition, outcome_definition, outcome_horizon_description, outcome_resolution_rule)` — the exact content §81.8 means by "success-rule definition / outcome-resolution semantics." `InMemoryReferenceClassSpecificationRepository` now tracks, across every specification it has ever accepted, which signature each `success_rule_id` is already bound to; `add()` rejects a new specification that reuses an existing `success_rule_id` with a *different* signature, while a specification that reuses the id with an *identical* signature is accepted normally (legitimate reuse across specifications genuinely sharing one success rule remains possible) (`test_success_rule_id_cannot_be_reused_for_a_different_success_rule_definition`, `test_success_rule_id_cannot_be_reused_for_a_different_outcome_resolution_rule`, `test_success_rule_id_can_be_reused_when_the_underlying_success_rule_is_identical`). This required updating one pre-existing test (`test_post_hoc_success_rule_modification_cannot_rewrite_an_existing_result`) to give its second, deliberately-different-success-definition specification its own `success_rule_id`, matching what the test's own comment already said conceptually ("a different success rule... requires a new specification"). Note: the signature check is exact-text equality over the four fields, not a semantic-equivalence judgment — a genuinely identical rule reworded with different wording would (correctly, if conservatively) be treated as a conflict requiring a new id, rather than the module attempting to infer semantic sameness.
6. **Persisted `ReferenceClassSelectionResult` records are independently re-validated against their referenced `ReferenceClassSpecification` at storage time (gap 6).** `InMemoryReferenceClassSelectionResultRepository.add()` now re-checks exact equality, field by field, of every value a result claims to have copied from its own specification: `methodology_version`, `company_id`, `security_id`, and — the specific case §81.8 calls out — `materiality_threshold`. A hand-constructed (or otherwise tampered) result that carries a different value than its own specification's preregistered one is rejected at storage, independent of how the result was built; this is the same defense-in-depth re-validation pattern Phase 5 repositories already use (e.g. `ComponentStatus` re-derivation) rather than a new mechanism (`test_selection_result_storage_rejects_a_materiality_threshold_that_does_not_match_its_specification`, `test_selection_result_storage_rejects_a_company_id_that_does_not_match_its_specification`).

Both fixes are confined to `specification.py` and `selection.py` and their tests; no new file, no new public export, and no change to `cases.py`, `fixtures.py`, or `__init__.py` was needed.

## 0. Final Phase-5 corrections and closure (already committed)

Committed as `446957a` before this slice began: (1) `SynthesisDisagreement` now requires the referenced `AdversarialChallenge`'s own `target_edge_id` to match the disagreement's `causal_edge_id` — membership in the assessment's `challenge_ids` alone was insufficient, since it never established which edge a challenge actually attacks; enforced both eagerly (itemized `CHALLENGE_EDGE_MISMATCH`) and at repository storage (now `AdversarialChallengeRepository`-backed); (2) `ComponentStatus` is now re-derived and enforced at storage: `ResearchSynthesis.__post_init__` requires exact biconditionals (causal always `ASSESSED`; expectations/survival exactly `ASSESSED` or `NOT_ASSESSED`, `ASSESSED_NO_FINDINGS` never meaningful for those singletons), and `InMemoryResearchSynthesisRepository.add()` re-derives `external_validation_status`/`adversarial_status` from the real assessment's `relationship_count`/`challenge_count` and rejects any drift. See `docs/PHASE_5_RESEARCH_SYNTHESIZER_CHECKPOINT.md` §17. **Phase 5 is formally closed; no further Phase 5 review was performed in this pass.**

## 1. Phase-6 architecture — the preregistered reference-class construction flow

```
PREREGISTER REFERENCE-CLASS SPECIFICATION   (specification.py — frozen before any case is examined)
        ↓
LOAD POINT-IN-TIME-ELIGIBLE HISTORICAL CASES (cases.py — matching inputs, structurally separate from outcomes)
        ↓
APPLY PRE-REGISTERED SELECTION               (selection.py — deterministic matching, no LLM)
        ↓
REPORT ALL REASONABLE CANDIDATE CLASSES      (CandidateClassResult, one per preregistered candidate)
        ↓
SELECT / FALL BACK / DECLARE INSUFFICIENT    (walk the frozen hierarchy; first non-empty sample wins)
        ↓
SENSITIVITY TO ALTERNATIVE REASONABLE CLASSES (alternative_results() / alternative_differs_materially())
```

There is deliberately **no LLM/semantic-function stage anywhere in this slice**. Every task this first Phase 6 slice performs — matching against preregistered criteria, walking a preregistered fallback hierarchy, computing sample size/success rate/median/dispersion — already has a complete deterministic representation, and §17's own instruction is "use an LLM only if there is a genuinely semantic task that cannot be represented by preregistered deterministic rules." Introducing a semantic_fn stage with nothing genuinely semantic for it to do would violate CLAUDE.md's "do not use an agent merely because an agent can perform the task." This is a deliberate architectural departure from every Phase 5 role (which all had a TYPED INPUT → LLM → STRICT VALIDATION → TYPED OUTPUT shape) — Phase 6 slice 1 is TYPED INPUT → DETERMINISTIC RULES → TYPED OUTPUT, full stop.

## 2. Reference-class specification schema (`src/investment_engine/reference_class/specification.py`)

- **`MatchOperator`** — `EQUALS`/`IN`/`RANGE`, a deliberately minimal closed vocabulary of deterministic operators — never a distance metric, similarity score, or learned weight.
- **`MatchingCriterion`** — one rule over one named, caller-declared `feature_name` (free text — no closed vocabulary of matching features is invented) with a JSON-like `value` (frozen via `deep_freeze`). `matches(matching_inputs)` is pure and takes ONLY matching inputs.
- **`ReferenceClassCandidateDefinition`** — one preregistered candidate in the fallback hierarchy: `class_id`, `definition`, `matching_criteria`, an explicit `hierarchy_position` (never inferred from storage order), and a required `rationale`.
- **`ReferenceClassSpecification`** — the complete ex-ante query: target context (`company_id`/`security_id`/`context_research_synthesis_id`), `reference_question`/`event_family`, `matching_methodology`/`matching_rule_version`/`candidate_classes`, a required non-empty, unique **`candidate_case_universe: tuple[str, ...]`** (round 2, gap 1 — the frozen historical case universe the query draws from; `ReferenceClassSelector.select()` reads this directly and no longer accepts a case-id list at call time), `inclusion_criteria`/`exclusion_criteria` (free-text rationale) alongside typed **`inclusion_rules`/`exclusion_rules: tuple[MatchingCriterion, ...]`** (round 2, gap 3 — the enforceable rules; empty by default), `time_window_start`/`time_window_end`, `outcome_definition`/`success_definition` alongside a required non-empty **`success_rule_id: str`** (round 2, gap 2 — the immutable success-rule identity an outcome must be recorded against to count as evidence for this specification), `outcome_horizon_description`/`outcome_resolution_rule`, typed **`required_matching_input_features: tuple[str, ...]`** (round 2, gap 3 — the enforceable minimum-data floor; empty by default) alongside the free-text `minimum_data_requirements`/`known_limitations`/`anticipated_biases`, an optional `materiality_threshold` (round 2, gap 4 — now also frozen onto the selection result at selection time, see §8), and `preregistered_at`/`as_of_time`/point-in-time metadata. `__post_init__` requires `success_definition`/`success_rule_id`/`outcome_definition`/`matching_methodology` etc. to all be non-empty (§10: "success_rate is meaningless unless success was defined ex ante") and requires unique `class_id`/`hierarchy_position` values across `candidate_classes` and unique ids across `candidate_case_universe`.
- **`InMemoryReferenceClassSpecificationRepository`** — `add()` unconditionally refuses a duplicate `reference_class_query_id`. This single check is what makes "a specification is immutable after use" and "changing rules requires a new specification/version" structural rather than a convention (`test_specification_is_immutable_after_use`, `test_changing_rules_requires_a_new_specification_id`).

## 3. Historical case / outcome separation (`src/investment_engine/reference_class/cases.py`)

`HistoricalCase` (matching inputs: `event_time`, `matching_inputs`, `matching_input_publicly_available_at`) and `CaseOutcome` (`success_rule_id`, `is_success`, `outcome_metric_value`, `outcome_resolved_at`) are two entirely separate dataclasses, stored in two entirely separate repositories. This is structural, not a naming convention: `MatchingCriterion.matches()` and `ReferenceClassCandidateDefinition.matches()` both take only a `Mapping[str, Any]` of matching inputs — there is no parameter through which a `CaseOutcome` could even be passed to the matching step (`test_matching_cannot_access_outcome_fields`, verified by direct field introspection on `HistoricalCase`). `test_identical_matching_inputs_with_different_outcomes_receive_identical_eligibility` proves two cases with the same matching inputs but opposite outcomes are both included identically — inclusion genuinely never sees the outcome. `is_success` is never computed by this package: it is the caller's/an upstream process's already-applied result of the specification's own ex-ante `success_definition` — this package only ever aggregates already-determined outcomes.

**Round 2 (gap 2):** `CaseOutcomeRepository`/`InMemoryCaseOutcomeRepository` are now keyed by the composite `(case_id, success_rule_id)` rather than `case_id` alone — `get(case_id, success_rule_id)`. A historical case may legitimately carry more than one `CaseOutcome` record, one per distinct preregistered success rule that has evaluated it; `_evaluate_candidate()` (selection.py) only ever looks up the outcome recorded under the specification's own `success_rule_id`, so an outcome determination is valid evidence only for the specification whose success-rule identity it was evaluated under (§81.8).

## 4. Point-in-time handling

Two structurally distinct temporal gates, both enforced in `selection.py`'s `_evaluate_candidate`, using existing PIT primitives (`require_timezone_aware`) rather than a parallel temporal framework:

1. **Matching-input historical integrity** (§6): a case is excluded (`MATCHING_INPUT_NOT_PIT_VALID`) whenever `matching_input_publicly_available_at > event_time` — information disclosed well after a historical event (the kickoff's own "2023 information cannot qualify a 2021 event" example) can never retroactively qualify it. `test_future_matching_information_cannot_qualify_a_historical_case` proves this directly.
2. **Outcome resolution visibility** (§6/§9): a case is excluded (`OUTCOME_NOT_YET_RESOLVED`) whenever its `CaseOutcome.outcome_resolved_at > as_of` for THIS selection run — even if the real-world outcome is already recorded in the repository (as it would be, in a historical-replay scenario), a query at an earlier `as_of` never sees it. `test_unresolved_outcome_cannot_enter_statistics` runs the SAME specification/case twice, at two different `as_of` values, and confirms the earlier run excludes it while the later run includes it.

`ReferenceClassSelectionResult` is a permanent record (`InMemoryReferenceClassSelectionResultRepository` refuses a duplicate `selection_result_id`) — a later, better-informed selection run is always a NEW record, never a mutation of an earlier one. `test_later_knowledge_does_not_alter_an_earlier_frozen_result` adds a new case/outcome after an earlier result was already stored and confirms the earlier, already-frozen result is byte-for-byte unchanged on re-fetch.

## 5. Candidate classes and fallback hierarchy

`ReferenceClassSpecification.candidates_by_hierarchy()` sorts by the preregistered `hierarchy_position`; `ReferenceClassSelector.select()` evaluates **every** candidate against the specification's own frozen `candidate_case_universe` (round 2, gap 1 — never a caller-supplied case-id list; `select()` no longer accepts one) (never only the first), then walks the ordered list and selects the first candidate with `sample_size > 0` — this is the deterministic fallback mechanism §7/§81.8 call for, and it is entirely derived from the preregistered hierarchy, never invented at selection time. `fallback_used` records whether a non-first candidate was ultimately selected. `test_fallback_rule_use_is_recorded` and `test_all_candidate_classes_considered_are_preserved` confirm both halves of this directly. If NO candidate anywhere has an eligible, outcome-resolved case, the result's `status` is `INSUFFICIENT_REFERENCE_CLASS` and `selected_class_id` is `None` — never a forced selection merely because a number was wanted (`test_insufficient_reference_class_is_reported_rather_than_forced`). No hidden minimum-sample-size policy is applied beyond "at least one data point exists" — see §9's unresolved-decisions list.

## 6. Selection audit trail

`ReferenceClassSelectionResult` answers every question §12 lists: `candidate_results` (every candidate considered, in hierarchy order), `CandidateClassResult.exclusion_reasons` (a typed `ExclusionReason` for every excluded case — never a bare drop, `test_exclusions_carry_rule_grounded_reasons`), `selected_class_id`/`fallback_used`/`status`, a deterministic (never LLM-authored) `selection_rationale` string describing exactly which hierarchy position won and why, and `known_selection_biases` (copied verbatim from the specification's own `known_limitations`/`anticipated_biases` — never invented at selection time). `test_selected_class_never_appears_without_candidate_set_or_rationale` proves the dataclass itself refuses to construct a result with an empty rationale. `ExclusionReason` now has eight members: the original `CASE_NOT_FOUND`/`MATCHING_INPUT_NOT_PIT_VALID`/`FAILS_CRITERION`/`OUTCOME_MISSING`/`OUTCOME_NOT_YET_RESOLVED`, plus round 2's `INSUFFICIENT_MATCHING_DATA`/`FAILS_EXCLUSION_RULE`/`FAILS_INCLUSION_RULE` (gap 3 — see §0.1).

## 7. Deterministic outside-view statistics

`sample_size`, `success_rate`, `median_outcome`, and `dispersion` are computed by plain Python arithmetic (`statistics.median`/`statistics.pstdev`) over eligible, outcome-resolved cases only — never by an LLM (there is no LLM stage in this module at all; see §1). `dispersion_definition` is always recorded as `"POPULATION_STANDARD_DEVIATION"` — a simple, conventional definition, explicitly named on every result rather than left implicit (§9's "do not choose a specific statistical dispersion estimator unless... the choice is explicit and recorded"). `historical_distribution` is the sorted tuple of raw outcome-metric values among eligible cases. `test_statistics_are_computed_deterministically_from_eligible_resolved_cases` verifies all four statistics against hand-computed expected values.

## 8. Alternative-class sensitivity

Statistics are computed for **every** preregistered candidate, not only the selected one — `ReferenceClassSelectionResult.alternative_results()` exposes the rest directly (`test_selected_and_alternative_results_are_both_preserved`, `test_reasonable_alternative_can_produce_a_different_conclusion_without_being_hidden`). `alternative_differs_materially(class_id)` is a pure, on-demand comparison — it returns `None` (never a false "immaterial") whenever no threshold was preregistered, per §11's explicit "do not invent the numerical definition of materially... if no materiality threshold is specified, report the alternative statistics without declaring them immaterial" (`test_no_materiality_threshold_means_no_immateriality_is_declared`). `test_reference_class_conclusion_changed_by_reasonable_alternatives` is the required §81.17 adversarial test family itself: a specific vs. broad candidate produce genuinely different success rates (1.0 vs. ~0.33), and with a preregistered `materiality_threshold=0.2` the comparison correctly reports `True`.

**Round 2 (gap 4):** `materiality_threshold` is no longer a call-time keyword argument to `alternative_differs_materially()` — the method takes only `class_id`. `ReferenceClassSelectionResult.materiality_threshold` is frozen onto the result from `specification.materiality_threshold` at `ReferenceClassSelector.select()` time, so a result's own materiality answer cannot be changed by calling it again with a different threshold after results are observed — post-hoc threshold shopping is structurally unavailable (`test_result_freezes_the_specifications_own_materiality_threshold_at_selection_time`, `test_alternative_differs_materially_no_longer_accepts_a_call_time_threshold`). The "no threshold preregistered ⇒ materiality remains unassessed, never inferred" behavior is unchanged.

## 9. Cherry-picking prevention

Structural, not process-only: (1) matching never receives an outcome (§3); (2) a specification is immutable once used, so a success rule or matching criterion cannot be edited after seeing results — only a NEW specification (new id) can change either, and the original specification/result remain untouched (`test_post_hoc_success_rule_modification_cannot_rewrite_an_existing_result`); (3) `test_matching_ignores_an_incidentally_outcome_shaped_key` proves a stray outcome-shaped key sitting inside `matching_inputs` (never referenced by any preregistered criterion) has zero effect on inclusion — there is no implicit special-casing of "outcome-looking" fields, only whatever criteria were actually preregistered; (4) every exclusion is a typed, rule-grounded `ExclusionReason`, never a silent drop; (5) **(round 2)** the case universe itself is now frozen at preregistration — a case cannot be quietly added to or dropped from the pool `select()` draws from after the fact, since `select()` reads only `specification.candidate_case_universe` and never a caller-supplied list (`test_a_case_outside_the_frozen_universe_is_invisible_to_selection_even_if_it_would_match`); (6) **(round 2)** an outcome recorded under a different success rule cannot be substituted in to change a specification's own result, since lookups are keyed to `specification.success_rule_id` exactly (`test_outcome_recorded_under_a_different_success_rule_id_is_not_valid_evidence`); (7) **(round 2)** a materiality "immaterial" judgment can no longer be manufactured post-hoc by calling `alternative_differs_materially()` with a different threshold than the one preregistered (§8).

## 10. LLM boundary

None. Per §17's own instruction ("use an LLM only if there is a genuinely semantic task that cannot be represented by preregistered deterministic rules") and this slice's actual scope (matching, hierarchy walking, arithmetic statistics), no task in this slice meets that bar. `investment_engine.reference_class` has zero LLM/semantic_fn call sites, zero raw-output validation machinery, and zero denylist — because there is no free-text model output anywhere to validate. `selection_rationale` is a deterministic, code-generated string, never model-authored. If a genuinely semantic task is identified in a later Phase 6 slice (e.g., §29's inside/outside comparison, deferred here — see §16), it will get its own TYPED INPUT → LLM → STRICT VALIDATION → TYPED OUTPUT boundary at that time, matching every Phase 5 role's precedent.

## 11. Files changed

Original slice (unchanged from round 1):
- `src/investment_engine/reference_class/__init__.py` — package docstring + exports (unchanged in round 2 — no new public name was introduced; the new fields/enum members live on existing exported classes).

Round 1 build, modified in place across rounds 2-3 (no new files):
- `src/investment_engine/reference_class/specification.py` — round 2 added `candidate_case_universe`, `success_rule_id`, `inclusion_rules`, `exclusion_rules`, `required_matching_input_features` to `ReferenceClassSpecification` plus their `__post_init__` validation (§0.1, §2). Round 3 added `success_rule_signature()` and the `success_rule_id`-reuse consistency check inside `InMemoryReferenceClassSpecificationRepository.add()` (§0.2).
- `src/investment_engine/reference_class/cases.py` — round 2 added `success_rule_id` to `CaseOutcome` and re-keyed `CaseOutcomeRepository`/`InMemoryCaseOutcomeRepository` by `(case_id, success_rule_id)` (§0.1, §3). Untouched in round 3.
- `src/investment_engine/reference_class/selection.py` — round 2 removed the `candidate_case_ids` parameter from `_evaluate_candidate`/`ReferenceClassSelector.select()`, added three new `ExclusionReason` members and their enforcement, and froze `materiality_threshold` onto `ReferenceClassSelectionResult` (§0.1, §5, §6, §8). Round 3 added the field-by-field frozen-value re-validation inside `InMemoryReferenceClassSelectionResultRepository.add()` (§0.2).
- `tests/reference_class/__init__.py` — unchanged.
- `tests/reference_class/fixtures.py` — round 2 updated `make_specification()`/`add_outcome()` to supply/accept the five new fields, all with fixture defaults so existing call sites needed only the newly-required `candidate_case_universe`. Untouched in round 3 (all round-3 tests use fixture defaults or explicit overrides already supported).
- `tests/reference_class/test_reference_class_selection.py` — round 2 updated every existing call site to the new `.select()`/`alternative_differs_materially()` signatures and added `IntegrityGapRegressionTests` plus two new `PreregistrationTests` cases (12 net new tests). Round 3 added 5 more tests to `IntegrityGapRegressionTests` (§0.2) and fixed `test_post_hoc_success_rule_modification_cannot_rewrite_an_existing_result` to give its second specification its own `success_rule_id` (see §0.2, item 5).
- No Phase 0.5-5 file was modified — `investment_engine.reference_class` imports nothing from `investment_engine.research`, `investment_engine.expectations`, `investment_engine.repricing`, or `investment_engine.change_discovery` (verified directly by AST-based import inspection in `test_package_does_not_import_phase_5_research`); it reuses only `investment_engine._immutable` and `investment_engine.point_in_time.temporal`.

## 12. Tests and results

41 tests in `test_reference_class_selection.py` (24 round 1 + 12 round 2 + 5 round 3), full suite green:

```
Ran 627 tests in 0.523s — OK
```

(622 pre-existing tests untouched and passing, + 5 net new in round 3.)

| Category | Count | Covered by |
|---|---|---|
| Preregistration | 6 | `PreregistrationTests` |
| Outcome blindness | 2 | `OutcomeBlindnessTests` |
| Point in time | 3 | `PointInTimeTests` |
| Selection integrity | 4 | `SelectionIntegrityTests` |
| Deterministic statistics | 1 | `DeterministicStatisticsTests` |
| Alternatives / sensitivity | 4 | `AlternativeSensitivityTests` |
| No cherry-picking | 3 | `NoCherryPickingTests` |
| Scope | 3 | `ScopeTests` |
| Integrity gap regression (rounds 2-3) | 15 (10 + 5) | `IntegrityGapRegressionTests` |

No existing test anywhere in the suite was weakened — every earlier-round test still asserts the same behavior it did before; one test (`test_post_hoc_success_rule_modification_cannot_rewrite_an_existing_result`) needed a `success_rule_id` addition to stay valid under the new round-3 identity check, without changing what it actually proves.

## 13. Unresolved methodology decisions

Per §81.8's own explicit text and the kickoff's instruction to preserve these rather than silently resolve them:

1. **The exact matching method remains unresolved.** This slice implements only exact/range/set-membership rules (`MatchOperator`) over caller-declared features — no nearest-neighbor distance, similarity score, or embedding-based matching exists anywhere in this codebase.
2. **Similarity weights, if any, remain unresolved.** `MatchingCriterion` has no weight field; all criteria within a candidate are combined with unweighted logical AND (`ReferenceClassCandidateDefinition.matches()`).
3. **Any shrinkage rule remains unresolved.** `success_rate`/`median_outcome`/`dispersion` are computed directly from the eligible sample with no Bayesian or empirical shrinkage toward a prior.
4. **Minimum sample-size policy remains unresolved.** The only threshold enforced is "sample_size > 0" (needed to select a candidate at all, per §8's "do not force a class"); there is no minimum-N confidence policy (e.g., "require at least 10 cases"). A caller must inspect `sample_size` themselves and judge sufficiency.
5. **The materiality threshold for alternative-class disagreement remains unresolved by default, and — as of round 2 — is frozen once it is supplied.** `ReferenceClassSpecification.materiality_threshold` is `Optional[float]`, `None` unless a caller explicitly preregisters one; if none was preregistered, materiality remains explicitly unassessed (`alternative_differs_materially()` returns `None`, never a judgment). If a threshold WAS preregistered, it is copied onto `ReferenceClassSelectionResult.materiality_threshold` at selection time and is no longer substitutable afterward — `alternative_differs_materially()` takes no threshold argument at all, so there is no way to re-run the comparison at a different, un-preregistered threshold once results are observed. What remains genuinely unresolved is only the *value itself* (what number, if any, counts as material) and its methodology — not whether it can be changed post-hoc, which round 2 now forecloses structurally.
6. **The exact allowed lag/grace window for "knowable at event time," if any, remains unresolved.** This slice implements the strictest reading of §6's example (`matching_input_publicly_available_at <= event_time`, no tolerance window) as the safe default; a future review may find a caller-configurable grace period is methodologically justified for certain event families.
7. **`event_family`/matching feature names have no closed vocabulary.** `ReferenceClassSpecification.event_family` and every `MatchingCriterion.feature_name` are free text — §28's example list (backlog acceleration, margin inflection, first hyperscaler win, etc.) is illustrative, not an enum this module enforces.

## 14. Intentionally unbuilt (first slice)

Confirmed **not built** in the first slice: the explicit §29 inside-view/outside-view semantic comparison (`AGREEMENT`/`DISAGREEMENT`/`INSUFFICIENT_REFERENCE_CLASS` against a Phase 5 `ResearchSynthesis`) — deferred per the kickoff's explicit permission to stop this slice at "preregistered reference-class specification + auditable deterministic reference-class result + alternative-class sensitivity." **This is now built — see §15.** `§35.3 Validated-Asymmetry Classification`; `§36`/Phase 8 scenarios and scenario probabilities; portfolio sizing; and any trading decision remain unbuilt, including by the second slice (§15). `ReferenceClassSpecification.context_research_synthesis_id` exists purely as an opaque audit-linkage string — `investment_engine.reference_class` still does not import `investment_engine.research` at all (verified by AST inspection, §11); the new second-slice package (`investment_engine.inside_outside_view`) is the one place that imports both, and it does not modify either.

## 15. Second slice: the §29 Inside/Outside View Comparator (this pass)

### 15.1 Architecture — why a new top-level package

`investment_engine.inside_outside_view` (`comparison.py` for the typed schema, `comparator.py` for the role, `errors.py`) is a **new top-level package**, not an addition to `investment_engine.reference_class` or `investment_engine.research`. It is the one place in the codebase that is *supposed* to depend on both: `investment_engine.reference_class` explicitly does not import `investment_engine.research` at all (§11), and adding the comparison there — or into `investment_engine.research` — would have compromised that decoupling for every other Phase-5-only or Phase-6-only consumer. Verified directly: an AST-based import inspection over `comparison.py`/`comparator.py`/`__init__.py`/`errors.py` confirms `investment_engine.reference_class` and `investment_engine.research` are imported (as intended) while `investment_engine.reference_class` itself and `investment_engine.research` itself remain untouched (0 files modified in either package).

Two structurally distinct paths, matching §29 exactly:

```
OUTSIDE VIEW STATUS = INSUFFICIENT_REFERENCE_CLASS
    -> DETERMINISTIC PASS-THROUGH -- no InsideOutsideComparisonInputs is
       even constructed, no model call occurs at all.

OUTSIDE VIEW STATUS = SELECTED
    -> resolve the exact ReferenceClassSpecification via the result's own
       reference_class_query_id (no parameter exists through which a
       caller or a model could supply a different one)
    -> LLM SEMANTIC COMPARISON (self._semantic_fn -- opaque, untrusted)
    -> STRICT DETERMINISTIC VALIDATION (grounding, denylist,
       comparison_state/disagreement-count coherence)
    -> TYPED InsideOutsideComparison
```

### 15.2 Typed output contract (`src/investment_engine/inside_outside_view/comparison.py`)

- **`ComparisonState`** — `AGREEMENT`/`DISAGREEMENT`/`INSUFFICIENT_REFERENCE_CLASS`. The §33.7 comparator role may only ever produce the first two; `INSUFFICIENT_REFERENCE_CLASS` is written exclusively by the deterministic pass-through path in `comparator.py`.
- **`OutsideStatistic`** (round 2) — the closed vocabulary of named `CandidateClassResult` statistics a disagreement may contrast: `SAMPLE_SIZE`/`SUCCESS_RATE`/`MEDIAN_OUTCOME`/`DISPERSION`. Never the statistic's numeric value itself.
- **`ComparisonDisagreement`** — `disagreement_id`, `description`, `inside_reference_id`, `outside_candidate_class_id`, `outside_statistic` (round 2: split from a single `outside_reference_id` into these two typed fields). `inside_reference_id` must be a real `SynthesisFinding.finding_id`, or a causal-edge id already carried by the referenced `ResearchSynthesis`'s own findings/disagreements (`supporting_causal_edge_ids`/`SynthesisDisagreement.causal_edge_id`) — round 2 removed the bare `synthesis_id` and the meta `SynthesisDisagreement.disagreement_id` from this specific grounding universe, since neither is sufficiently specific to ground a disagreement. `outside_candidate_class_id` must be a real `CandidateClassResult.class_id`; `outside_statistic` must be an `OutsideStatistic` member that is actually defined (non-`None`) for that specific candidate — the statistic's numeric value is never copied into this record.
- **`InsideOutsideComparison`** — `comparison_id`, `company_id` (always populated, from the referenced `ResearchSynthesis`), `security_id`, `research_synthesis_id`, `reference_class_selection_result_id`, `comparison_state`, `rationale`, `disagreements`, `unresolved_questions`, `grounded_source_ids`, PIT/audit metadata (`as_of_time`/`detected_at`/`ingested_at`/`recorded_at`), and optional model metadata (`model_name`/`model_version`/`prompt_version`/`input_hash`/`latency_ms`/`token_usage`/`cost`) matching §34's persist list. `__post_init__` enforces two exact biconditionals as defense-in-depth: `comparison_state` and "at least one disagreement recorded" (DISAGREEMENT iff non-empty); and `comparison_state` and "model metadata present" (INSUFFICIENT_REFERENCE_CLASS iff absent) — so which path actually ran is always auditable from the record alone, never inferred.
- **`InMemoryInsideOutsideComparisonRepository`** — keyed by permanent `comparison_id`; `add()` independently re-verifies (never trusting the constructed object alone): both source records exist; the resolved `ReferenceClassSpecification` (via the result's own `reference_class_query_id`) exists; entity/security correspondence across all three, **including (round 2) the explicit `context_research_synthesis_id` binding required for an intentionally unscoped result**; point-in-time integrity against **all three** referenced records — `ResearchSynthesis`, `ReferenceClassSelectionResult`, and (round 2) the resolved `ReferenceClassSpecification`; `comparison_state` is an exact re-derived biconditional of the referenced result's own `status` (never independently inferred or upgraded); and every disagreement's/`grounded_source_ids`' fine-grained id actually belongs to the real referenced records, **including (round 2) that a cited `outside_statistic` is actually defined for the cited candidate**.

### 15.3 The role (`src/investment_engine/inside_outside_view/comparator.py`)

`InsideOutsideViewComparator.compare(*, research_synthesis_id, reference_class_selection_result_id, as_of, detected_at, run_id, methodology_version, model_name, model_version, prompt_version)` — no `specification`/`reference_class_query_id` parameter exists anywhere in this signature (`test_compare_has_no_parameter_to_supply_a_specification`, direct `inspect.signature` check); the exact specification is always resolved internally via `specifications.get(result.reference_class_query_id)`.

Eager, hard-fail checks before any model call is even considered, on every call:
1. Both `research_synthesis_id`/`reference_class_selection_result_id` resolve to real, already-stored records.
2. The resolved `ReferenceClassSpecification` (via the result's own `reference_class_query_id`) exists.
3. Entity/security correspondence: an *explicit* cross-company or cross-security pairing (both sides carry a value and they differ) is rejected outright, unconditionally — never overridable. **(Round 2 correction.)** `ReferenceClassSelectionResult.company_id`/`security_id` are `Optional`; a `None` on that side is no longer treated as a silent wildcard. If either is `None` (an intentionally unscoped reference class), the pairing is valid only when the resolved specification's own `context_research_synthesis_id` is explicitly set to the exact `synthesis_id` being compared — otherwise the comparison is rejected (`test_unscoped_outside_view_without_explicit_binding_is_rejected`, `test_unscoped_outside_view_with_exact_context_binding_is_accepted`, `test_context_binding_cannot_override_an_explicit_company_conflict`, `test_context_binding_to_a_different_synthesis_does_not_satisfy_the_requirement`).
4. Point-in-time integrity: none of the **three** referenced records — `ResearchSynthesis`, `ReferenceClassSelectionResult`, and **(round 2)** the resolved `ReferenceClassSpecification` — may be valid only after the comparison's own `as_of` (`test_resolved_specification_not_yet_valid_is_rejected`).

Then the split:
- **`status == INSUFFICIENT_REFERENCE_CLASS`**: builds the `InsideOutsideComparison` directly with a deterministic, code-generated rationale, empty `disagreements`/`unresolved_questions`/`grounded_source_ids`, and no model metadata — `self._semantic_fn` is never called (`test_insufficient_reference_class_never_calls_the_model` asserts the injected function records zero invocations).
- **`status == SELECTED`**: canonicalizes actual inputs and the `input_hash` from the same sorted-by-stable-id sequences (finding ids, synthesis-disagreement ids, candidate class ids — the exact lesson the Adversarial Analyst's own round-2 correction established), builds `InsideOutsideComparisonInputs` (the real `ResearchSynthesis`/`ReferenceClassSelectionResult`/resolved `ReferenceClassSpecification` objects — nothing else), invokes `self._semantic_fn`, then deterministically validates the raw output.

### 15.4 Grounding and validation

Raw output allowlist: `comparison_state` (must be exactly `"AGREEMENT"`/`"DISAGREEMENT"` — the model can never claim `"INSUFFICIENT_REFERENCE_CLASS"` itself, `test_model_cannot_claim_insufficient_reference_class_on_the_selected_path`), `rationale`, `disagreements`, `unresolved_questions`, `cited_source_ids`. Any other top-level key is a hard fail (`test_unknown_top_level_field_is_rejected`) — there is no field a model could use to select/substitute a specification (`test_model_cannot_smuggle_a_specification_selecting_field`), recommend, size, or score.

**Round 2 correction — disagreement grounding tightened to two typed, separately-checked references:**
- `inside_reference_id` is validated against `{finding_ids} ∪ {causal-edge ids already carried by findings' supporting_causal_edge_ids} ∪ {causal-edge ids already carried by the synthesis's own SynthesisDisagreement.causal_edge_id}` — resolved with **no new `CausalAnalysisRepository` dependency**, since the synthesis already carries these ids inline. The bare `synthesis_id` is deliberately excluded from this universe and is rejected as insufficiently specific (`test_bare_synthesis_id_is_rejected_as_disagreement_grounding`); a real carried causal-edge id is accepted exactly like a finding id (`test_disagreement_can_cite_a_carried_causal_edge_id_instead_of_a_finding_id`).
- `outside_candidate_class_id`/`outside_statistic` are validated together against the real `ReferenceClassSelectionResult.candidate_results`: the class id must exist, the statistic name must be a real `OutsideStatistic` member (`test_invalid_outside_statistic_name_is_rejected`), and the named statistic's actual value on that specific candidate must not be `None` (`test_unavailable_outside_statistic_is_rejected`) — an invalid name and an unavailable-but-real name are both rejected, never silently accepted. The statistic's numeric value itself is never read back from raw output at all (there is no field for it in the allowlist) and never stored on `ComparisonDisagreement` (`test_disagreement_cites_a_real_finding_and_a_real_class_and_statistic` asserts no field on the object ever holds a `float`).

An invented id/name in either position is itemized and dropped (`ComparisonRejectionReason.INVENTED_SOURCE_ID`/`INVALID_STATISTIC`/`STATISTIC_UNAVAILABLE`), never silently kept. Citing a **real id belonging to the wrong pairing** is rejected exactly like a purely invented one: citing another specification's own `success_rule_id` (via `cited_source_ids`) while comparing against a *different* result is dropped non-fatally just like an invented id (`test_grounding_cannot_cite_a_different_specifications_success_rule_id`) — grounding is scoped to the one correctly-resolved specification, not "any real id anywhere in the system."

`cited_source_ids` (free-form grounding for an `AGREEMENT`, which has no disagreement pairing to hang a citation off of) are itemized and non-fatally dropped if invented (`test_invented_cited_source_id_is_itemized_and_dropped_non_fatally`) — matching every prior Phase 5 role's "an individual invented reference is dropped, not a hard fail" convention; its valid universe remains the broad one (`synthesis_id`, finding/edge ids, the synthesis's own disagreement ids, `selection_result_id`, candidate class ids, `reference_class_query_id`, `success_rule_id`) since it is not the tightened structured-disagreement pairing. A `DISAGREEMENT` claim that ends up with **zero** surviving disagreements after itemized filtering IS a hard fail (`test_invented_inside_reference_id_leaves_no_substantiated_disagreement`, `test_invented_outside_class_id_leaves_no_substantiated_disagreement`) — an unsubstantiated disagreement claim is exactly the "uncertain inference stored as fact" CLAUDE.md prohibits. `comparison_state`/`disagreements`-count coherence (`AGREEMENT` forbids any; `DISAGREEMENT` requires ≥1) is checked both on the raw output (top-level, before itemization) and again on the final object (`InsideOutsideComparison.__post_init__`, after itemization) — two independent checks of the same invariant at two different points, not redundant given the itemization step between them.

The same word-boundary denylist every Phase 5 role already applies (BUY/SELL/HOLD, sizing, expected-return, conviction/research/validation/thesis score, Validated-Asymmetry, scenario probability) is checked across `rationale`/`unresolved_questions` (top-level, hard fail) and each disagreement's own `description` (itemized, non-fatal) — `test_disallowed_free_text_in_rationale_is_rejected`.

### 15.5 LLM boundary

This is the one narrow semantic-comparison role §29/§33.7 permit: classifying whether a company-specific causal thesis agrees or disagrees with historical base-rate statistics is a semantic judgment, not an arithmetic one (a `ResearchSynthesis` produces no probability or score to average or threshold against, by design), so no deterministic numeric rule could decide `AGREEMENT` vs. `DISAGREEMENT` without inventing an arbitrary comparison methodology. The `INSUFFICIENT_REFERENCE_CLASS` path is, and remains, fully deterministic with zero LLM involvement — there is nothing to compare when the outside view itself found no eligible historical case. `InsideOutsideComparisonInputs` supplies the model with exactly three real objects (`research_synthesis`, `reference_class_selection_result`, `reference_class_specification`) and nothing else — no raw `CausalAnalysis`, no repository access (`test_package_does_not_import_reference_class_or_research_internals_beyond_public_api` confirms the role's own source never even names `CausalAnalysisRepository`).

### 15.6 Files changed

Original second-slice build:
- `src/investment_engine/inside_outside_view/__init__.py`, `comparison.py`, `comparator.py`, `errors.py` — new package (4 files).
- `tests/inside_outside_view/__init__.py`, `fixtures.py`, `test_inside_outside_comparator.py` — new, 31 tests.

Round 2 correction (this pass) — modified in place, no new files:
- `src/investment_engine/inside_outside_view/comparison.py` — added `OutsideStatistic`; split `ComparisonDisagreement.outside_reference_id` into `outside_candidate_class_id`/`outside_statistic`; tightened `inside_reference_id`'s grounding universe; rewrote `InMemoryInsideOutsideComparisonRepository.add()`'s entity/security check into the explicit `context_research_synthesis_id`-binding rule; added the resolved specification's PIT re-check; added statistic-availability re-validation.
- `src/investment_engine/inside_outside_view/comparator.py` — same corrections applied to the eager pre-model checks and to `_validate_disagreement`/`.compare()`'s SELECTED-path grounding.
- `src/investment_engine/inside_outside_view/__init__.py` — exports the new `OutsideStatistic`.
- `tests/inside_outside_view/test_inside_outside_comparator.py` — updated every disagreement-shaped test to the new two-field contract; added 12 net new tests for the four corrected contracts (43 total, up from 31).
- No existing file in `src/investment_engine/reference_class/`, `src/investment_engine/research/`, `tests/reference_class/`, `tests/research/`, or anywhere else was modified by the second slice or its correction.

### 15.7 Tests and results

43 tests in `test_inside_outside_comparator.py` (31 from the original build + 12 new in the round-2 correction), full suite green:

```
Ran 670 tests in 0.552s — OK
```

(627 pre-existing tests untouched and passing, + 43 in this file.)

| Category | Count | Covered by |
|---|---|---|
| Deterministic pass-through | 2 | `DeterministicPassThroughTests` |
| Semantic comparison (AGREEMENT/DISAGREEMENT, grounding shape) | 6 (+4) | `SemanticComparisonTests` |
| Specification resolution | 4 | `SpecificationResolutionTests` |
| Entity/security association (incl. explicit scope binding) | 6 (+3) | `EntityAssociationTests` |
| Point in time (incl. resolved specification) | 3 (+1) | `PointInTimeTests` |
| Grounding and validation | 7 | `GroundingAndValidationTests` |
| Storage integrity (repository-level re-validation) | 6 (+3) | `StorageIntegrityTests` |
| Dataclass invariants | 5 (+1) | `DataclassInvariantTests` |
| Immutability of source records | 1 | `ImmutabilityTests` |
| Scope | 2 | `ScopeTests` |

### 15.8 Unresolved / implementation decisions specific to this slice

1. **`grounded_source_ids` excludes the two top-level record ids and statistic names.** `research_synthesis_id`/`reference_class_selection_result_id` already have their own dedicated fields on `InsideOutsideComparison`; `grounded_source_ids` holds only the finer-grained ids (`finding_id`/carried causal-edge id/`class_id`/`reference_class_query_id`/`success_rule_id`) actually cited. A disagreement's `outside_statistic` (round 2) is a schema field name, identical across every result, not an id drawn from a specific referenced record — it is never added to `grounded_source_ids`; only its paired `outside_candidate_class_id` is.
2. **`cited_source_ids`' grounding universe remains broader than a structured disagreement's own pairing.** Round 2 tightened only `ComparisonDisagreement`'s two typed references; the free-form `cited_source_ids` mechanism (used chiefly by `AGREEMENT`) still accepts the synthesis's own `synthesis_id`/disagreement ids and the specification's `reference_class_query_id`/`success_rule_id`, since those are real ids the model may legitimately want to name when explaining an agreement without a structural pairing to hang the citation on.
3. **The explicit `context_research_synthesis_id` binding is exact-string equality, not a set/list of authorized syntheses.** A `ReferenceClassSpecification` binds to at most one `ResearchSynthesis` at a time via this field; comparing the same unscoped reference class against a second, different synthesis requires a second specification (a new `reference_class_query_id`) with its own binding — consistent with every other Phase 6 "a new fact requires a new record" convention, not an oversight.

All open V2.2 methodology items already recorded in §13 (exact matching method, similarity weights, shrinkage, minimum sample-size policy, materiality threshold value, PIT lag window, `event_family` vocabulary) are unaffected by this slice and remain unresolved.

### 15.9 Round 2 correction (this pass) — recap

Brings the second slice into compliance with the four canonical corrections committed to `docs/ENGINE_SPEC.md` §29/§33.7/§81.18 at commit `8c92809`:

1. **Inside-view disagreement grounding tightened.** `SynthesisFinding.finding_id` and causal-edge ids already carried by the synthesis's own findings/disagreements (`supporting_causal_edge_ids`/`SynthesisDisagreement.causal_edge_id`) are accepted with **no new `CausalAnalysisRepository` dependency** — the now-resolved concern that raw-edge grounding would require one (previously recorded in this section) does not hold, since the synthesis already carries these ids inline. The bare `synthesis_id` is now rejected as insufficiently specific.
2. **Outside-view disagreement grounding retyped.** `ComparisonDisagreement.outside_reference_id` is replaced by `outside_candidate_class_id`/`outside_statistic` (the new `OutsideStatistic` enum). The statistic name is validated against the real `CandidateClassResult` (both that it is a recognized name and that it is actually defined/non-`None` for that specific candidate); its numeric value is never read from raw output, never stored on the comparison, and remains solely on the immutable `ReferenceClassSelectionResult`.
3. **Explicit scope binding replaces "`None` = wildcard."** An intentionally unscoped `ReferenceClassSelectionResult`/`ReferenceClassSpecification` (omitting `company_id` and/or `security_id`) is comparable only when the resolved specification's `context_research_synthesis_id` exactly equals the supplied `ResearchSynthesis.synthesis_id`. An explicit, conflicting `company_id`/`security_id` present on both sides still hard-fails regardless of this binding — the binding closes an absent dimension, it never overrides a real conflict. Enforced both eagerly (`comparator.py`) and again at repository storage (`comparison.py`).
4. **Point-in-time integrity extended to the resolved specification.** The comparator and the repository both now reject a resolved `ReferenceClassSpecification` whose own `as_of_time` postdates the comparison's `as_of` — previously only the `ResearchSynthesis` and `ReferenceClassSelectionResult` were checked; §81.18 binds all three referenced records.

All four fixes are confined to `comparison.py`/`comparator.py`/`__init__.py` and their own tests; `reference_class`/`research` remain untouched, and the deterministic `INSUFFICIENT_REFERENCE_CLASS` no-model path, specification resolution solely through `reference_class_query_id`, and every recommendation/sizing/EV/scenario/Validated-Asymmetry prohibition are all preserved unchanged.

## Scope confirmation

- `methodology_v2.2` remains active (unedited by this pass).
- No autonomous trading or sizing — nothing in either Phase 6 package can produce a trade action or a position size; no schema anywhere has a field for one (`test_no_scenario_probability_or_validated_asymmetry_or_trade_fields_exist`, and the second slice's own `test_no_scenario_probability_or_validated_asymmetry_or_trade_or_recomputed_statistic_fields_exist`).
- No multi-agent framework — zero LLM/semantic_fn call sites on the deterministic paths of either slice (§10, §15.5); `ReferenceClassSelector.select()` and the `INSUFFICIENT_REFERENCE_CLASS` comparator path are each one plain deterministic method/branch. The second slice's one narrow semantic role (§33.7) is the only LLM call site added, and only ever runs on the `SELECTED` path.
- No outcome-aware reference-class selection — `MatchingCriterion`/`ReferenceClassCandidateDefinition.matches()` structurally cannot see a `CaseOutcome` (§3, §9).
- No post-hoc success definition — `success_definition` is required non-empty at specification construction (before any case exists) and the specification is permanently immutable thereafter (§2, §9).
- No forced reference class when evidence is insufficient — `SelectionStatus.INSUFFICIENT_REFERENCE_CLASS` is a first-class, legitimate result (§5), and the second slice's comparator passes it through deterministically rather than upgrading it (§15.3).
- No specification substitution in the comparison layer — `InsideOutsideViewComparator.compare()` has no parameter through which a caller or a model could select, substitute, invent, or alter which `ReferenceClassSpecification` is consulted (§15.3, §81.18).
- No Validated-Asymmetry classification, scenario probability, expected value, or position sizing was introduced by the second slice — confirmed by field introspection (§15.7 `ScopeTests`) exactly as the first slice already confirms for its own schema.

## Recommendation for next slice

The explicit §29 inside-view/outside-view comparison (this checkpoint's prior recommendation) is now built — see §15. The next coherent piece of unbuilt V2.2 methodology remains §35.3 Validated-Asymmetry Classification (building on both the first slice's reference-class statistics and the second slice's `InsideOutsideComparison` as inputs, without letting either recompute the other), or §36/Phase 8 scenario completeness — neither was started in this pass, per instructions.

**Not continuing automatically** — stopping here for review, per instructions.
