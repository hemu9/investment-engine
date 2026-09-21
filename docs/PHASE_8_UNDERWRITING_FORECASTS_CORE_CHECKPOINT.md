# Phase 8 Checkpoint — Underwriting/Forecasts (Final Closeout)

**Status: COMPLETE, approved, merged to `master`.** This checkpoint covers the full arc of Phase 8 work on `phase8/underwriting-forecasts-core` (branched from `phase8/design-checkpoint` at commit `efff14e`): the original deterministic core (Scenario Sets, completeness, Forecast Ledger, Expectation Calendar), the external-validation dimension-aggregation extension, the survival/confirmation horizon-alignment mechanism (`CatalystAlignmentState`), `PayoffAssessment`, `ConfirmabilityState`, `MispricingState`, and finally the deterministic Validated-Asymmetry classifier (`classify_validated_asymmetry`/`ValidatedAsymmetryAssessment`) implementing all five §35.3 classes. `Thesis` assembly (§39) remains out of scope throughout, per the original approved boundary decision — see §9 (Phase 9 handoff) below.

**Final full suite: 1090/1090 passing** (854 at the first checkpoint + 236 added across the taxonomy extension, catalyst alignment, `PayoffAssessment`/`ConfirmabilityState`, and classifier stages). `docs/ENGINE_SPEC.md` was never touched at any point in Phase 8.

## 1. Architecture — package layout, final

- `investment_engine.underwriting` — `scenarios.py` (Scenario Sets, §36/§81.13), `completeness.py` (completeness/omitted-risk, §81.9, now including resolution tracking — §5 below), `payoff.py` (`PayoffAssessment`, §6 below).
- `investment_engine.forecasts` — `ledger.py` (Forecast Ledger, §37), `calendar.py` (Expectation Calendar, §38), `catalyst_alignment.py` (§7 below), `confirmability.py` (§8 below), `mispricing.py` (§9 below), `validated_asymmetry.py` (the classifier itself, §10 below).
- `investment_engine.research.validation` — extended in place (not a new package) with the dimension-aware external-validation taxonomy (§4 below), since it is Phase 5's own validation domain that Phase 8's classifier depends on.

`underwriting` still does not import `forecasts`. `forecasts` imports `underwriting` (unchanged since the original slice) and, in `catalyst_alignment.py`/`confirmability.py`/`mispricing.py`/`validated_asymmetry.py`, also imports `research.*` — `validated_asymmetry.py` is the one module that imports across all three (research, underwriting, forecasts), since it is the integration point that assembles the classifier from every other Phase 8 input. No Phase 5-7 file was modified except the narrow, additive extensions named in §4 and §7.

## 2. `ScenarioSet` / `ScenarioBranch` (`underwriting/scenarios.py`) — §36, §81.13 — unchanged since the original slice

41 tests (`tests/underwriting/test_scenarios.py`). See the original checkpoint text (preserved in git history) for full detail; unaffected by every later Phase 8 addition.

## 3. `ScenarioCompletenessAssessment` (`underwriting/completeness.py`) — §81.9 — extended with resolution tracking

Unchanged in its original design (structural completeness only, free-text `risk_category`, required `rationale` regardless of `applicable`). **Extended, final closeout stage:** `OmittedRiskReview` gained `resolution_status: Optional[OmittedRiskResolutionStatus]` — a closed, **three**-value enum (`NOT_ASSESSED`/`RESOLVED`/`UNRESOLVED`), required exactly when `applicable=True` and required `None` when `applicable=False`. This closes an audited gap: the classifier's own "no unresolved applicable omitted risk" ceiling gate (§35.3, `VALIDATED_ASYMMETRY`) was previously not mechanically evaluable, since nothing distinguished "applicable and since mitigated" from "applicable and still outstanding." A two-value `{RESOLVED, UNRESOLVED}` design was drafted and rejected during review: it would have forced every applicable risk into one of two buckets with no way to express "never re-checked," reproducing the same UNKNOWN-vs-negative-evidence conflation this methodology guards against elsewhere. `has_unresolved_applicable_omitted_risk(assessment) -> bool` is the reusable, exact mechanical test the classifier calls: `True` iff any review is `applicable=True` and not `RESOLVED` — `NOT_ASSESSED` and `UNRESOLVED` cap identically, but remain distinct stored facts; only an affirmative `RESOLVED` lifts the cap.

**40 tests** (`tests/underwriting/test_completeness.py`, up from 26 at the original checkpoint): schema/repository invariants as before, plus `OmittedRiskResolutionStatus` construction invariants, `has_unresolved_applicable_omitted_risk` behavior across every combination, and a repository tampering test for `resolution_status`.

## 4. External-validation dimension aggregation (`research/validation.py`) — extension, per the approved taxonomy RFC

Implements `docs/METHOD_CHANGE_RFC_EXTERNAL_VALIDATION_EVIDENCE_TAXONOMY.md` (approved, Revision 3) in the existing Phase 5 validation domain: `RelationshipCategory` (5 members), `CommitmentStrength` (the §35.2 ladder), `additional_relationship_categories` (one relationship, multiple roles, no duplicate records), the derived `ValidationDimension` (`COMMERCIAL_DEMAND`/`TECHNICAL_PRODUCT`/`REGULATORY_CERTIFICATION`/`FINANCING_CAPITAL`), `supported_dimensions()`, dimension-parameterized `qualifies()`, and `resolve_validation_profile()` producing four independent per-dimension `ValidationState` values (`NOT_ASSESSED`/`ASSESSED_ZERO_RELATIONSHIPS`/`WEAK`/`MEANINGFUL_SINGLE_SOURCE`/`MEANINGFUL_MULTI_SOURCE`), reusing the unmodified `assess_validator_independence()`. `FINANCING_CAPITAL` is structurally incapable of exceeding `WEAK` — a financing/investor role can never "launder" into commercial validation, even on a multi-role relationship record (the one bug this slice's own tests caught and fixed: `qualifies()` must be dimension-parameterized, not a bare per-relationship boolean).

**55 tests**, entirely new (`tests/research/test_validation_taxonomy.py`): every enum invariant, `supported_dimensions()`/`qualifies()` derivation including the dimension-laundering regression, and `resolve_validation_profile()` against all of the taxonomy RFC's own worked examples.

## 5. Survival/confirmation horizon alignment (`forecasts/catalyst_alignment.py`) — `CatalystAlignmentState`

Answers a narrow question: does `SurvivalAssessment.cash_runway_months` reach a specific, real `ExpectedEvent`'s dated milestone. `SurvivalFinancialFacts` gained opaque `catalyst_subject_kind`/`catalyst_subject_id` fields (mirroring `ResearchTimingRecord`'s pattern, preserving the phase-layering rule that `research/survival.py` never imports Phase 8 types — resolution happens in `forecasts/catalyst_alignment.py` instead, the one module permitted to import both). Allowed kind: `"ExpectedEvent"` only. Required survival-through date: `expected_date` if present, else `expected_window_end`. Comparison uses whole-calendar-month floor/ceiling bracketing from `facts_as_of` — never a days-per-month conversion. `CatalystAlignmentState` has five values: `NOT_ESTABLISHED`, `REFERENCE_UNRESOLVED`, `GROUNDED_CONSISTENT`, `GROUNDED_INCONSISTENT`, `GROUNDED_INDETERMINATE` (the last preserving the genuine calendar-rounding band no canonical arithmetic can resolve, rather than forcing it into a positive or negative reading).

**22 tests** (`tests/forecasts/test_catalyst_alignment.py`) plus **13 additional tests** in `tests/research/test_survival_analyst.py` (the new fields' invariants, repository tampering, and input-hash completeness).

## 6. `PayoffAssessment` (`underwriting/payoff.py`) — §35's payoff-asymmetry, per the classifier RFC §5

`PayoffState` is three-valued (`FAVORABLE_ASYMMETRY`/`SYMMETRIC_OR_UNFAVORABLE`/`INDETERMINATE_INSUFFICIENT_EVIDENCE`) — never a forced binary hiding a genuine "insufficient evidence" case. No numeric asymmetry formula or threshold anywhere; asymmetry is an explicit, cited, qualitative judgment via `rationale`. The repository, not caller discipline, enforces the evidentiary floor: a determinate `state` is rejected outright unless all three of the referenced `ScenarioSet`'s branches carry a real `valuation_range` and a matching `ScenarioCompletenessAssessment` is cited and cross-verified. Branch citations (`BranchValuationCitation`) are resolved and cross-checked by `ScenarioLabel` — the one identifier `ScenarioSet` structurally guarantees unique — never trusted via a bare `scenario_branch_id` string, which is not guaranteed unique across, or even within, a scenario set.

**Audit finding, corrected this closeout stage:** an earlier revision's documentation asserted "BASE is the fixed reference point" for judging asymmetry. `docs/ENGINE_SPEC.md` §35/§36 establishes no such convention, and nothing in the enforced code ever special-cased `ScenarioLabel.BASE` — all three branches are validated identically. The claim has been withdrawn from both the module docstring and the classifier RFC, with no replacement reference-point methodology introduced; the enforced grounding requirement (all three branches' real `valuation_range`s) is unaffected.

**38 tests** (`tests/underwriting/test_payoff.py`): construction invariants, missing-evidence rejection, cross-scenario/ambiguous-citation rejection, historical-leakage/PIT tests, and repository tampering.

## 7. `ConfirmabilityState` (`forecasts/confirmability.py`) — per the classifier RFC §6

Existence-only: does *any* `Forecast`/`ExpectedEvent` reference the same `scenario_set_id`. Proves only that a confirmation path was asserted — never semantic relevance, resolution outcome, or survival. No thesis-level horizon, no arbitrary date threshold.

**PIT rule, corrected this closeout stage.** `Forecast`/`ExpectedEvent` both carry the full four-field timing envelope (`as_of_time`, `detected_at`, `ingested_at`, `recorded_at`). The initial implementation filtered candidate records on `as_of_time <= as_of` alone. Audited and found insufficient: a record can legitimately be backfilled (an early `as_of_time` — what it purports to describe — paired with a late `recorded_at` — when the engine actually stored it), and such a record would otherwise retroactively confirm a classification made as of a cutoff the engine could not actually have known about at that time. **Both dimensions are now required**: a candidate qualifies only when `record.as_of_time <= as_of` AND `record.recorded_at <= as_of`. Regression tests cover the exact backfill scenario for both `Forecast` and `ExpectedEvent`, plus the boundary case where both dimensions qualify exactly at the cutoff.

`for_scenario_set()` was added as a new public method to both `ForecastRepository` and `ExpectationCalendarRepository` to support this query (an additive, backward-compatible interface extension to the already-shipped Forecast Ledger/Expectation Calendar).

**18 tests** (`tests/forecasts/test_confirmability.py`), plus 2 tests each in `test_ledger.py`/`test_calendar.py` for `for_scenario_set()`.

## 8. `MispricingState` (`forecasts/mispricing.py`) — per the classifier RFC §10

A trivial, deterministic mapping from `ExpectationsInterpretation` (Phase 5, unmodified) onto four values: `NOT_ASSESSED`, `UNDERIDENTIFIED`, `APPEARS_MISPRICED`, `APPEARS_PRICED_IN`. `UNDERIDENTIFIED` is read directly off `IdentifiabilityStatus.UNDERIDENTIFIED` (checked before the meaningful-expectation test, which is already `False` for this case but would otherwise lose the more specific fact). `materiality_threshold is not None` was verified (not merely assumed) to be an unreliable indicator of whether sensitivity analysis was performed, and plays no role here.

**8 tests** (`tests/forecasts/test_mispricing.py`).

## 9. The Validated-Asymmetry classifier (`forecasts/validated_asymmetry.py`) — §35.3, per the classifier RFC (Revision 7, approved)

Two layers:

- **`classify_validated_asymmetry()`** — a pure, deterministic, total decision function over already-resolved state values (`SurvivalState`, `is_self_funding`, `PayoffState`, `omitted_risk_cap_applies`, `required_validation_dimensions`, the per-dimension `ExternalValidationProfile`, `MispricingState`, `ConfirmabilityState`, `CatalystAlignmentState`). Returns a `ValidatedAsymmetryOutcome` carrying exactly one of a `ValidatedAsymmetryClass` (`VALIDATED_ASYMMETRY`/`EMERGING_VALIDATION`/`UNVALIDATED_OPTIONALITY`/`LOTTERY_NARRATIVE`/`BROKEN_OR_UNDERMINED`) or a named `ClassificationRefusalReason` (`SURVIVAL_UNKNOWN`/`PAYOFF_INDETERMINATE_OR_MISSING`/`PAYOFF_UNFAVORABLE`/`MALFORMED_REQUIRED_VALIDATION_DIMENSIONS`/`REQUIRED_DIMENSION_NOT_ASSESSED`/`MIXED_VALIDATION_BAND`) — never both, never neither, never a bare unexplained `None`.
- **`ValidatedAsymmetryAssessment`/`InMemoryValidatedAsymmetryAssessmentRepository`** — the persisted, auditable record. References every upstream input by id (`survival_assessment_id`, `payoff_assessment_id`, optional `external_validation_assessment_id`/`expectations_interpretation_id`) and stores the full resolved-state snapshot that produced the outcome. The repository fully re-derives every resolved value from the real referenced objects at `add()` time (re-running `resolve_validation_profile`/`resolve_mispricing_state`/`resolve_confirmability`/`resolve_catalyst_alignment`/`has_unresolved_applicable_omitted_risk`, and re-running `classify_validated_asymmetry` itself) and rejects any mismatch — the same defense-in-depth discipline every other Phase 8 repository applies, extended across the full input graph since this is the one integration point.

**The self-funding subcondition** on `CatalystAlignmentState` (classifier RFC §15): `is_self_funding is True` may satisfy the `VALIDATED_ASYMMETRY` catalyst-alignment conjunct only when `CatalystAlignmentState = NOT_ESTABLISHED` — never substituting for an established `GROUNDED_INCONSISTENT`/`GROUNDED_INDETERMINATE`/`REFERENCE_UNRESOLVED` reading, and never substituting for `SurvivalState`, which remains an independent, mandatory conjunct (`SurvivalState = PASS` exactly, checked wholly separately). `resolve_catalyst_alignment()` itself is unmodified; the subcondition lives entirely inside the classifier.

**`required_validation_dimensions` remains, throughout, an explicit, caller-supplied input** — see §10 below (Phase 9 handoff) for the full contract.

**64 tests**: 45 exhaustive decision-table tests over the pure function (`tests/forecasts/test_validated_asymmetry.py` — every class, every refusal reason, the self-funding boundary in both directions, and a representative sweep proving totality/mutual-exclusivity), plus 19 golden-case/referential-integrity/tampering tests over the full persisted object graph (`tests/forecasts/test_validated_asymmetry_assessment.py`).

## 10. Phase 9 handoff contract — `required_validation_dimensions`

The classifier requires, as an explicit input, which `ValidationDimension`(s) (`COMMERCIAL_DEMAND`/`TECHNICAL_PRODUCT`/`REGULATORY_CERTIFICATION` — never `FINANCING_CAPITAL`) a specific thesis's classification depends on, plus a non-empty rationale. **Phase 8 does not derive this value and never will** — confirmed directly against `docs/ENGINE_SPEC.md` §35–39 and against every existing Phase 8 object (`CausalAnalysis`, `ScenarioSet`/`ScenarioBranch`): none carries a structured, closed-vocabulary field naming a `ValidationDimension`, and inferring it from free text (`conditions_required`, `CausalEdge.relationship`) would be an invented heuristic, not a derivation.

**The canonical producer is deferred to Phase 9's `Thesis` object** (§39), most plausibly alongside its own `causal_chain`/`variant_view` fields. Until `Thesis` exists, `classify_validated_asymmetry()`/`ValidatedAsymmetryAssessment` accept `required_validation_dimensions` directly from whatever caller initiates a classification attempt (a human analyst today; `Thesis` once built). This is an **integration dependency** — who calls the classifier with what input — not an implementation blocker: the classifier is fully built, fully tested, and requires no change when Phase 9 eventually supplies this value through a different calling path. A missing, empty, or `FINANCING_CAPITAL`-containing value is never silently defaulted or inferred; it is the explicit, recorded `MALFORMED_REQUIRED_VALIDATION_DIMENSIONS` refusal.

**No Phase 9 object, Thesis schema, or dimension-selection logic was built in Phase 8.** Confirmed by direct search: no `Thesis` class, no `ThesisRepository`, no `thesis_version_id` field, and no function anywhere named or shaped like a dimension-selection heuristic exists in `src/investment_engine/`. The one reference to `thesis_version_id` in the codebase (`forecasts/ledger.py`'s docstring) is a note explaining why `Forecast` deliberately does **not** carry one, not an implementation of one.

## 11. Cross-cutting: repository defense-in-depth, PIT discipline

Every repository added or extended across all of Phase 8 follows the shared-validator-function pattern finalized in Phase 7: full construction-time validation extracted into a standalone function, called from both `__post_init__` and `add()`, including recursive re-validation of nested value objects, so a value tampered via `object.__setattr__` after construction is still caught at storage time. Every point-in-time dependency edge uses `require_dependent_not_before_dependency` (both the `as_of_time`/`publicly_available_at` and `recorded_at` dimensions) — the confirmability PIT fix (§7) is the one place in Phase 8 where a genuine gap in this discipline was found and closed, rather than merely reused.

## 12. Files changed across all of Phase 8 (cumulative, `phase8/underwriting-forecasts-core` vs. `master`)

- `src/investment_engine/underwriting/` — `__init__.py`, `scenarios.py`, `completeness.py`, `payoff.py`.
- `src/investment_engine/forecasts/` — `__init__.py`, `ledger.py`, `calendar.py`, `catalyst_alignment.py`, `confirmability.py`, `mispricing.py`, `validated_asymmetry.py`.
- `src/investment_engine/research/validation.py`, `research/survival.py`, `research/survival_analyst.py`, `research/__init__.py` — additive extensions only.
- `tests/underwriting/`, `tests/forecasts/`, plus `tests/research/test_validation_taxonomy.py` (new) and additions to `tests/research/test_survival_analyst.py`.
- `docs/METHOD_CHANGE_RFC_EXTERNAL_VALIDATION_EVIDENCE_TAXONOMY.md` (approved), `docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md` (approved, Revision 7), `docs/PHASE_8_UNDERWRITING_FORECASTS_DESIGN.md` (original design note), this checkpoint.
- `docs/ENGINE_SPEC.md` — **never modified**, at any point in Phase 8.

## 13. Test count, final

```
Ran 1090 tests — OK
```

| Stage | Suite size | Delta |
|---|---|---|
| Original deterministic core (Scenario Sets, completeness, Forecast Ledger, Expectation Calendar) | 854 | baseline for this checkpoint |
| External-validation dimension aggregation | 909 | +55 |
| Catalyst alignment (`CatalystAlignmentState`) | 944 | +35 |
| `PayoffAssessment` / `ConfirmabilityState` (initial) | 1001 | +57 |
| Classifier, `MispricingState`, omitted-risk resolution, confirmability PIT fix | 1090 | +89 |

## 14. Scope confirmation, final

- `methodology_v2.2` remains active; Phase 8 touches no `docs/ENGINE_SPEC.md` content, at any stage.
- No LLM/`semantic_fn` call site anywhere in any Phase 8 module — the classifier and every resolver it composes are pure/deterministic.
- No `BUY/SELL/HOLD`, sizing, or recommendation field anywhere. `ValidatedAsymmetryClass` is a classification for research prioritization, never a trade instruction (§35.3's own words, preserved verbatim in the classifier's docstrings).
- No numeric expected-value formula, payoff-asymmetry ratio, or weighted/multiplied composite score anywhere.
- No `Thesis` object, `ThesisRepository`, or dimension-selection heuristic exists anywhere in `src/investment_engine/` (§10 above).
- `underwriting` still does not import `forecasts`.

This is the final Phase 8 checkpoint. No further Phase 8 work is planned; Phase 9 (`Thesis` assembly, and supplying `required_validation_dimensions` through it) is the next phase, not begun here.
