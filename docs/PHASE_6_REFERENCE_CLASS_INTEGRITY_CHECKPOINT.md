# Phase 6 Checkpoint Report — Reference-Class Preregistration and Selection Integrity

**Status: ready for review.** Phase 5 (all seven structured-research roles) is formally closed as of `docs/PHASE_5_RESEARCH_SYNTHESIZER_CHECKPOINT.md`'s round-2 correction (committed as `446957a`). This checkpoint covers Phase 6's first slice: reference-class preregistration and selection integrity, per `docs/ENGINE_SPEC.md` §28 (outside-view/base-rate engine), §29 (inside vs. outside view — deferred, see §16), §81.8 (reference-class selection integrity), and §81.17's required adversarial test family "reference-class conclusion changed by reasonable alternatives." Full suite: **622/622 passing** (610 pre-existing + 12 new in `test_reference_class_selection.py`). No Phase 0.5-5 file was modified. `docs/ENGINE_SPEC.md` and every governance document are untouched. `methodology_v2.2` unchanged.

**Round 2 (this pass):** implements the four canonical Phase 6 integrity contracts committed to `docs/ENGINE_SPEC.md` §28/§81.8 (commit `cd03038`) — see §0.1 below. This is a code-compliance pass only; no methodology beyond what `cd03038` already committed was introduced, and every item §81.8 explicitly leaves unresolved (§13) remains unresolved.

## 0.1 Round 2: closing the four V2.2 reference-class integrity gaps

Each fix is a structural/typed enforcement, not a documentation-only or process change:

1. **Frozen, ex-ante historical case universe (gap 1).** `ReferenceClassSpecification` gained a required, non-empty, unique `candidate_case_universe: tuple[str, ...]` field, frozen at preregistration time. `ReferenceClassSelector.select()` and `_evaluate_candidate()` no longer accept a caller-supplied `candidate_case_ids` parameter at all — the case universe is read exclusively from `specification.candidate_case_universe`. A historical case that exists in the repository and would otherwise match perfectly, but was never part of the frozen universe, is now structurally invisible to selection: it appears in neither `included_case_ids` nor `excluded_case_ids` (`test_a_case_outside_the_frozen_universe_is_invisible_to_selection_even_if_it_would_match`, `test_select_no_longer_accepts_a_caller_supplied_case_id_list`, `test_candidate_case_universe_is_frozen_and_immutable`, `test_candidate_case_universe_must_be_non_empty`).
2. **Success/failure bound to an immutable success-rule identity (gap 2).** `CaseOutcome` gained a required, non-empty `success_rule_id: str`, and `CaseOutcomeRepository`/`InMemoryCaseOutcomeRepository` are now keyed by the composite `(case_id, success_rule_id)` instead of `case_id` alone — `get()` takes both. `ReferenceClassSpecification` gained a required, non-empty `success_rule_id: str`; `_evaluate_candidate()` now looks up `outcomes.get(case_id, specification.success_rule_id)`. An outcome recorded under a different success rule than the specification's own is indistinguishable from no outcome at all (reuses `OUTCOME_MISSING` — a new `SUCCESS_RULE_MISMATCH` reason was judged unnecessary since "no valid outcome under this rule" already accurately describes it). The same case may legitimately carry multiple `CaseOutcome` records, one per success rule (`test_outcome_recorded_under_a_different_success_rule_id_is_not_valid_evidence`, `test_same_case_can_carry_two_outcomes_under_two_success_rules_and_only_the_matching_one_is_used`).
3. **Typed, enforceable inclusion/exclusion/minimum-data rules (gap 3).** `ReferenceClassSpecification` gained three new typed fields, all defaulting to empty so existing preregistrations are unaffected unless a caller opts in: `inclusion_rules: tuple[MatchingCriterion, ...]` (a case must satisfy ALL, if any are preregistered), `exclusion_rules: tuple[MatchingCriterion, ...]` (a case is excluded if it satisfies ANY), and `required_matching_input_features: tuple[str, ...]` (a case is excluded unless its `matching_inputs` contains every named feature). The existing free-text `inclusion_criteria`/`exclusion_criteria`/`minimum_data_requirements` fields are preserved unchanged as documentary rationale — they no longer carry any enforcement burden. Three new `ExclusionReason` members (`INSUFFICIENT_MATCHING_DATA`, `FAILS_EXCLUSION_RULE`, `FAILS_INCLUSION_RULE`) make every rule-driven exclusion rule-grounded and typed, checked in `_evaluate_candidate()` immediately after the structural PIT gate and before the candidate's own `matching_criteria` (`test_typed_exclusion_rule_produces_a_rule_grounded_exclusion_reason`, `test_typed_inclusion_rule_excludes_a_case_that_fails_to_satisfy_it`, `test_typed_minimum_data_rule_excludes_a_case_missing_a_required_feature`).
4. **Frozen, preregistered materiality threshold (gap 4).** `ReferenceClassSelectionResult` gained a `materiality_threshold: Optional[float]` field, copied from `specification.materiality_threshold` at `ReferenceClassSelector.select()` time and validated non-negative. `alternative_differs_materially(class_id)` no longer accepts a `materiality_threshold` keyword argument at all — it reads only `self.materiality_threshold`. Post-hoc threshold shopping (calling the same result with a different threshold to get a different materiality answer) is now structurally unavailable, not merely discouraged; if no threshold was preregistered, the frozen field is `None` and the method always returns `None` (`test_result_freezes_the_specifications_own_materiality_threshold_at_selection_time`, `test_alternative_differs_materially_no_longer_accepts_a_call_time_threshold`).

All four fixes are confined to `src/investment_engine/reference_class/{specification,cases,selection}.py` and their tests/fixtures; no other package was touched.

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

Round 1 build, round 2 modified in place (no new files):
- `src/investment_engine/reference_class/specification.py` — round 2 added `candidate_case_universe`, `success_rule_id`, `inclusion_rules`, `exclusion_rules`, `required_matching_input_features` to `ReferenceClassSpecification` plus their `__post_init__` validation (see §0.1, §2).
- `src/investment_engine/reference_class/cases.py` — round 2 added `success_rule_id` to `CaseOutcome` and re-keyed `CaseOutcomeRepository`/`InMemoryCaseOutcomeRepository` by `(case_id, success_rule_id)` (see §0.1, §3).
- `src/investment_engine/reference_class/selection.py` — round 2 removed the `candidate_case_ids` parameter from `_evaluate_candidate`/`ReferenceClassSelector.select()`, added three new `ExclusionReason` members and their enforcement, and froze `materiality_threshold` onto `ReferenceClassSelectionResult` (see §0.1, §5, §6, §8).
- `tests/reference_class/__init__.py` — unchanged.
- `tests/reference_class/fixtures.py` — round 2 updated `make_specification()`/`add_outcome()` to supply/accept the five new fields, all with fixture defaults so existing call sites needed only the newly-required `candidate_case_universe`.
- `tests/reference_class/test_reference_class_selection.py` — round 2 updated every existing call site to the new `.select()`/`alternative_differs_materially()` signatures, and added a new `IntegrityGapRegressionTests` class plus two new `PreregistrationTests` cases (12 net new tests; see §0.1 and §12).
- No Phase 0.5-5 file was modified — `investment_engine.reference_class` imports nothing from `investment_engine.research`, `investment_engine.expectations`, `investment_engine.repricing`, or `investment_engine.change_discovery` (verified directly by AST-based import inspection in `test_package_does_not_import_phase_5_research`); it reuses only `investment_engine._immutable` and `investment_engine.point_in_time.temporal`.

## 12. Tests and results

36 tests in `test_reference_class_selection.py` (24 from round 1 + 12 new in round 2), full suite green:

```
Ran 622 tests in 0.521s — OK
```

(610 pre-existing tests untouched and passing, + 12 net new in this file.)

| Category | Count | Covered by |
|---|---|---|
| Preregistration | 6 (+2) | `PreregistrationTests` |
| Outcome blindness | 2 | `OutcomeBlindnessTests` |
| Point in time | 3 | `PointInTimeTests` |
| Selection integrity | 4 | `SelectionIntegrityTests` |
| Deterministic statistics | 1 | `DeterministicStatisticsTests` |
| Alternatives / sensitivity | 4 | `AlternativeSensitivityTests` |
| No cherry-picking | 3 | `NoCherryPickingTests` |
| Scope | 3 | `ScopeTests` |
| Integrity gap regression (round 2) | 10 | `IntegrityGapRegressionTests` |

No existing test anywhere in the suite was weakened — every round-1 test still asserts the same behavior it did before, just via the updated (frozen-universe, frozen-threshold) call signatures.

## 13. Unresolved methodology decisions

Per §81.8's own explicit text and the kickoff's instruction to preserve these rather than silently resolve them:

1. **The exact matching method remains unresolved.** This slice implements only exact/range/set-membership rules (`MatchOperator`) over caller-declared features — no nearest-neighbor distance, similarity score, or embedding-based matching exists anywhere in this codebase.
2. **Similarity weights, if any, remain unresolved.** `MatchingCriterion` has no weight field; all criteria within a candidate are combined with unweighted logical AND (`ReferenceClassCandidateDefinition.matches()`).
3. **Any shrinkage rule remains unresolved.** `success_rate`/`median_outcome`/`dispersion` are computed directly from the eligible sample with no Bayesian or empirical shrinkage toward a prior.
4. **Minimum sample-size policy remains unresolved.** The only threshold enforced is "sample_size > 0" (needed to select a candidate at all, per §8's "do not force a class"); there is no minimum-N confidence policy (e.g., "require at least 10 cases"). A caller must inspect `sample_size` themselves and judge sufficiency.
5. **The materiality threshold for alternative-class disagreement remains unresolved by default, and — as of round 2 — is frozen once it is supplied.** `ReferenceClassSpecification.materiality_threshold` is `Optional[float]`, `None` unless a caller explicitly preregisters one; if none was preregistered, materiality remains explicitly unassessed (`alternative_differs_materially()` returns `None`, never a judgment). If a threshold WAS preregistered, it is copied onto `ReferenceClassSelectionResult.materiality_threshold` at selection time and is no longer substitutable afterward — `alternative_differs_materially()` takes no threshold argument at all, so there is no way to re-run the comparison at a different, un-preregistered threshold once results are observed. What remains genuinely unresolved is only the *value itself* (what number, if any, counts as material) and its methodology — not whether it can be changed post-hoc, which round 2 now forecloses structurally.
6. **The exact allowed lag/grace window for "knowable at event time," if any, remains unresolved.** This slice implements the strictest reading of §6's example (`matching_input_publicly_available_at <= event_time`, no tolerance window) as the safe default; a future review may find a caller-configurable grace period is methodologically justified for certain event families.
7. **`event_family`/matching feature names have no closed vocabulary.** `ReferenceClassSpecification.event_family` and every `MatchingCriterion.feature_name` are free text — §28's example list (backlog acceleration, margin inflection, first hyperscaler win, etc.) is illustrative, not an enum this module enforces.

## 14. Intentionally unbuilt

Confirmed **not built** in this pass: the explicit §29 inside-view/outside-view semantic comparison (`AGREEMENT`/`DISAGREEMENT`/`INSUFFICIENT_REFERENCE_CLASS` against a Phase 5 `ResearchSynthesis`) — deferred per the kickoff's explicit permission to stop this slice at "preregistered reference-class specification + auditable deterministic reference-class result + alternative-class sensitivity"; §35.3 Validated-Asymmetry Classification; §36/Phase 8 scenarios and scenario probabilities; portfolio sizing; and any trading decision. `ReferenceClassSpecification.context_research_synthesis_id` exists purely as an opaque audit-linkage string — `investment_engine.reference_class` does not import `investment_engine.research` at all (verified by AST inspection, §11), so there is no code path by which this package could read, mutate, or automatically derive matching rules from a Phase 5 `ResearchSynthesis`.

## Scope confirmation

- `methodology_v2.2` remains active (unedited by this pass).
- No autonomous trading or sizing — nothing in this package can produce a trade action or a position size; no schema anywhere has a field for one (`test_no_scenario_probability_or_validated_asymmetry_or_trade_fields_exist`).
- No multi-agent framework — zero LLM/semantic_fn call sites anywhere in this slice (§10); `ReferenceClassSelector.select()` is one plain deterministic method.
- No outcome-aware reference-class selection — `MatchingCriterion`/`ReferenceClassCandidateDefinition.matches()` structurally cannot see a `CaseOutcome` (§3, §9).
- No post-hoc success definition — `success_definition` is required non-empty at specification construction (before any case exists) and the specification is permanently immutable thereafter (§2, §9).
- No forced reference class when evidence is insufficient — `SelectionStatus.INSUFFICIENT_REFERENCE_CLASS` is a first-class, legitimate result (§5).

## Recommendation for next slice

The next coherent Phase 6 slice is the explicit §29 inside-view/outside-view comparison: consuming a Phase 5 `ResearchSynthesis` (inside view) alongside a `ReferenceClassSelectionResult` (outside view) and producing an `AGREEMENT`/`DISAGREEMENT`/`INSUFFICIENT_REFERENCE_CLASS` typed state — explicitly never a mechanical average (§29: "a disagreement is a research prompt"). That slice will need to define its own LLM boundary (if any genuinely semantic comparison work is identified) or remain fully deterministic if the comparison can be expressed as a typed rule over the two already-computed views.

**Not continuing automatically** — stopping here for review, per instructions.
