# Phase 6 Checkpoint Report — Reference-Class Preregistration and Selection Integrity

**Status: ready for review.** Phase 5 (all seven structured-research roles) is formally closed as of `docs/PHASE_5_RESEARCH_SYNTHESIZER_CHECKPOINT.md`'s round-2 correction (committed as `446957a`). This checkpoint covers Phase 6's first slice: reference-class preregistration and selection integrity, per `docs/ENGINE_SPEC.md` §28 (outside-view/base-rate engine), §29 (inside vs. outside view — deferred, see §16), §81.8 (reference-class selection integrity), and §81.17's required adversarial test family "reference-class conclusion changed by reasonable alternatives." Full suite: **610/610 passing** (586 pre-existing + 24 new in `test_reference_class_selection.py`). No Phase 0.5-5 file was modified. `docs/ENGINE_SPEC.md` and every governance document are untouched. `methodology_v2.2` unchanged.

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
- **`ReferenceClassSpecification`** — the complete ex-ante query: target context (`company_id`/`security_id`/`context_research_synthesis_id`), `reference_question`/`event_family`, `matching_methodology`/`matching_rule_version`/`candidate_classes`, `inclusion_criteria`/`exclusion_criteria`, `time_window_start`/`time_window_end`, `outcome_definition`/`success_definition`/`outcome_horizon_description`/`outcome_resolution_rule`, `minimum_data_requirements`/`known_limitations`/`anticipated_biases`, an optional `materiality_threshold`, and `preregistered_at`/`as_of_time`/point-in-time metadata. `__post_init__` requires `success_definition`/`outcome_definition`/`matching_methodology` etc. to all be non-empty (§10: "success_rate is meaningless unless success was defined ex ante") and requires unique `class_id`/`hierarchy_position` values across `candidate_classes`.
- **`InMemoryReferenceClassSpecificationRepository`** — `add()` unconditionally refuses a duplicate `reference_class_query_id`. This single check is what makes "a specification is immutable after use" and "changing rules requires a new specification/version" structural rather than a convention (`test_specification_is_immutable_after_use`, `test_changing_rules_requires_a_new_specification_id`).

## 3. Historical case / outcome separation (`src/investment_engine/reference_class/cases.py`)

`HistoricalCase` (matching inputs: `event_time`, `matching_inputs`, `matching_input_publicly_available_at`) and `CaseOutcome` (`is_success`, `outcome_metric_value`, `outcome_resolved_at`) are two entirely separate dataclasses, stored in two entirely separate repositories. This is structural, not a naming convention: `MatchingCriterion.matches()` and `ReferenceClassCandidateDefinition.matches()` both take only a `Mapping[str, Any]` of matching inputs — there is no parameter through which a `CaseOutcome` could even be passed to the matching step (`test_matching_cannot_access_outcome_fields`, verified by direct field introspection on `HistoricalCase`). `test_identical_matching_inputs_with_different_outcomes_receive_identical_eligibility` proves two cases with the same matching inputs but opposite outcomes are both included identically — inclusion genuinely never sees the outcome. `is_success` is never computed by this package: it is the caller's/an upstream process's already-applied result of the specification's own ex-ante `success_definition` — this package only ever aggregates already-determined outcomes.

## 4. Point-in-time handling

Two structurally distinct temporal gates, both enforced in `selection.py`'s `_evaluate_candidate`, using existing PIT primitives (`require_timezone_aware`) rather than a parallel temporal framework:

1. **Matching-input historical integrity** (§6): a case is excluded (`MATCHING_INPUT_NOT_PIT_VALID`) whenever `matching_input_publicly_available_at > event_time` — information disclosed well after a historical event (the kickoff's own "2023 information cannot qualify a 2021 event" example) can never retroactively qualify it. `test_future_matching_information_cannot_qualify_a_historical_case` proves this directly.
2. **Outcome resolution visibility** (§6/§9): a case is excluded (`OUTCOME_NOT_YET_RESOLVED`) whenever its `CaseOutcome.outcome_resolved_at > as_of` for THIS selection run — even if the real-world outcome is already recorded in the repository (as it would be, in a historical-replay scenario), a query at an earlier `as_of` never sees it. `test_unresolved_outcome_cannot_enter_statistics` runs the SAME specification/case twice, at two different `as_of` values, and confirms the earlier run excludes it while the later run includes it.

`ReferenceClassSelectionResult` is a permanent record (`InMemoryReferenceClassSelectionResultRepository` refuses a duplicate `selection_result_id`) — a later, better-informed selection run is always a NEW record, never a mutation of an earlier one. `test_later_knowledge_does_not_alter_an_earlier_frozen_result` adds a new case/outcome after an earlier result was already stored and confirms the earlier, already-frozen result is byte-for-byte unchanged on re-fetch.

## 5. Candidate classes and fallback hierarchy

`ReferenceClassSpecification.candidates_by_hierarchy()` sorts by the preregistered `hierarchy_position`; `ReferenceClassSelector.select()` evaluates **every** candidate (never only the first), then walks the ordered list and selects the first candidate with `sample_size > 0` — this is the deterministic fallback mechanism §7/§81.8 call for, and it is entirely derived from the preregistered hierarchy, never invented at selection time. `fallback_used` records whether a non-first candidate was ultimately selected. `test_fallback_rule_use_is_recorded` and `test_all_candidate_classes_considered_are_preserved` confirm both halves of this directly. If NO candidate anywhere has an eligible, outcome-resolved case, the result's `status` is `INSUFFICIENT_REFERENCE_CLASS` and `selected_class_id` is `None` — never a forced selection merely because a number was wanted (`test_insufficient_reference_class_is_reported_rather_than_forced`). No hidden minimum-sample-size policy is applied beyond "at least one data point exists" — see §9's unresolved-decisions list.

## 6. Selection audit trail

`ReferenceClassSelectionResult` answers every question §12 lists: `candidate_results` (every candidate considered, in hierarchy order), `CandidateClassResult.exclusion_reasons` (a typed `ExclusionReason` for every excluded case — never a bare drop, `test_exclusions_carry_rule_grounded_reasons`), `selected_class_id`/`fallback_used`/`status`, a deterministic (never LLM-authored) `selection_rationale` string describing exactly which hierarchy position won and why, and `known_selection_biases` (copied verbatim from the specification's own `known_limitations`/`anticipated_biases` — never invented at selection time). `test_selected_class_never_appears_without_candidate_set_or_rationale` proves the dataclass itself refuses to construct a result with an empty rationale.

## 7. Deterministic outside-view statistics

`sample_size`, `success_rate`, `median_outcome`, and `dispersion` are computed by plain Python arithmetic (`statistics.median`/`statistics.pstdev`) over eligible, outcome-resolved cases only — never by an LLM (there is no LLM stage in this module at all; see §1). `dispersion_definition` is always recorded as `"POPULATION_STANDARD_DEVIATION"` — a simple, conventional definition, explicitly named on every result rather than left implicit (§9's "do not choose a specific statistical dispersion estimator unless... the choice is explicit and recorded"). `historical_distribution` is the sorted tuple of raw outcome-metric values among eligible cases. `test_statistics_are_computed_deterministically_from_eligible_resolved_cases` verifies all four statistics against hand-computed expected values.

## 8. Alternative-class sensitivity

Statistics are computed for **every** preregistered candidate, not only the selected one — `ReferenceClassSelectionResult.alternative_results()` exposes the rest directly (`test_selected_and_alternative_results_are_both_preserved`, `test_reasonable_alternative_can_produce_a_different_conclusion_without_being_hidden`). `alternative_differs_materially(class_id, *, materiality_threshold)` is a pure, on-demand comparison — it returns `None` (never a false "immaterial") whenever no `materiality_threshold` is supplied, per §11's explicit "do not invent the numerical definition of materially... if no materiality threshold is specified, report the alternative statistics without declaring them immaterial" (`test_no_materiality_threshold_means_no_immateriality_is_declared`). `test_reference_class_conclusion_changed_by_reasonable_alternatives` is the required §81.17 adversarial test family itself: a specific vs. broad candidate produce genuinely different success rates (1.0 vs. ~0.33), and with an explicit, caller-supplied `materiality_threshold=0.2` the comparison correctly reports `True`.

## 9. Cherry-picking prevention

Structural, not process-only: (1) matching never receives an outcome (§3); (2) a specification is immutable once used, so a success rule or matching criterion cannot be edited after seeing results — only a NEW specification (new id) can change either, and the original specification/result remain untouched (`test_post_hoc_success_rule_modification_cannot_rewrite_an_existing_result`); (3) `test_matching_ignores_an_incidentally_outcome_shaped_key` proves a stray outcome-shaped key sitting inside `matching_inputs` (never referenced by any preregistered criterion) has zero effect on inclusion — there is no implicit special-casing of "outcome-looking" fields, only whatever criteria were actually preregistered; (4) every exclusion is a typed, rule-grounded `ExclusionReason`, never a silent drop.

## 10. LLM boundary

None. Per §17's own instruction ("use an LLM only if there is a genuinely semantic task that cannot be represented by preregistered deterministic rules") and this slice's actual scope (matching, hierarchy walking, arithmetic statistics), no task in this slice meets that bar. `investment_engine.reference_class` has zero LLM/semantic_fn call sites, zero raw-output validation machinery, and zero denylist — because there is no free-text model output anywhere to validate. `selection_rationale` is a deterministic, code-generated string, never model-authored. If a genuinely semantic task is identified in a later Phase 6 slice (e.g., §29's inside/outside comparison, deferred here — see §16), it will get its own TYPED INPUT → LLM → STRICT VALIDATION → TYPED OUTPUT boundary at that time, matching every Phase 5 role's precedent.

## 11. Files changed

- `src/investment_engine/reference_class/__init__.py` — new (package docstring + exports).
- `src/investment_engine/reference_class/specification.py` — new (`MatchOperator`, `MatchingCriterion`, `ReferenceClassCandidateDefinition`, `ReferenceClassSpecification`, repository).
- `src/investment_engine/reference_class/cases.py` — new (`HistoricalCase`, `CaseOutcome`, repositories).
- `src/investment_engine/reference_class/selection.py` — new (`ExclusionReason`, `SelectionStatus`, `CandidateClassResult`, `ReferenceClassSelectionResult`, repository, `ReferenceClassSelector`).
- `tests/reference_class/__init__.py`, `tests/reference_class/fixtures.py`, `tests/reference_class/test_reference_class_selection.py` — new, 24 tests.
- No Phase 0.5-5 file was modified — `investment_engine.reference_class` imports nothing from `investment_engine.research`, `investment_engine.expectations`, `investment_engine.repricing`, or `investment_engine.change_discovery` (verified directly by AST-based import inspection in `test_package_does_not_import_phase_5_research`); it reuses only `investment_engine._immutable` and `investment_engine.point_in_time.temporal`.

## 12. Tests and results

24 tests in `test_reference_class_selection.py`, full suite green:

```
Ran 610 tests in 0.336s — OK
```

(586 pre-existing tests untouched and passing, + 24 in this file.)

| Category | Count | Covered by |
|---|---|---|
| Preregistration | 4 | `PreregistrationTests` |
| Outcome blindness | 2 | `OutcomeBlindnessTests` |
| Point in time | 3 | `PointInTimeTests` |
| Selection integrity | 4 | `SelectionIntegrityTests` |
| Deterministic statistics | 1 | `DeterministicStatisticsTests` |
| Alternatives / sensitivity | 4 | `AlternativeSensitivityTests` |
| No cherry-picking | 3 | `NoCherryPickingTests` |
| Scope | 3 | `ScopeTests` |

No existing test anywhere in the suite was weakened.

## 13. Unresolved methodology decisions

Per §81.8's own explicit text and the kickoff's instruction to preserve these rather than silently resolve them:

1. **The exact matching method remains unresolved.** This slice implements only exact/range/set-membership rules (`MatchOperator`) over caller-declared features — no nearest-neighbor distance, similarity score, or embedding-based matching exists anywhere in this codebase.
2. **Similarity weights, if any, remain unresolved.** `MatchingCriterion` has no weight field; all criteria within a candidate are combined with unweighted logical AND (`ReferenceClassCandidateDefinition.matches()`).
3. **Any shrinkage rule remains unresolved.** `success_rate`/`median_outcome`/`dispersion` are computed directly from the eligible sample with no Bayesian or empirical shrinkage toward a prior.
4. **Minimum sample-size policy remains unresolved.** The only threshold enforced is "sample_size > 0" (needed to select a candidate at all, per §8's "do not force a class"); there is no minimum-N confidence policy (e.g., "require at least 10 cases"). A caller must inspect `sample_size` themselves and judge sufficiency.
5. **The materiality threshold for alternative-class disagreement remains unresolved by default.** `ReferenceClassSpecification.materiality_threshold` is `Optional[float]`, `None` unless a caller explicitly supplies one; `alternative_differs_materially()` returns `None` (not a judgment) in that case.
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
