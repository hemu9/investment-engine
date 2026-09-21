# Phase 8 Checkpoint — Underwriting/Forecasts Deterministic Core

**Status: implemented.** This checkpoint covers the methodology-unblocked slice of Phase 8 identified in `docs/PHASE_8_UNDERWRITING_FORECASTS_DESIGN.md` (commit `efff14e`) and scoped by the user's approved boundary decisions: `Thesis` assembly (§39) is out of scope (Phase 9 work), and the codebase now follows the target architecture's `underwriting/`/`forecasts/` package split rather than the flat `research/` layout used through Phase 5-7. Full suite: **854/854 passing** (739 pre-existing + 115 new across `tests/underwriting/` and `tests/forecasts/`). No Phase 0.5-7 file was modified — this slice is additive-only, in two new, self-contained packages. `docs/ENGINE_SPEC.md` was not touched.

## 1. Architecture — two new packages, following the target architecture's boundary

- `investment_engine.underwriting` (`scenarios.py`, `completeness.py`) — Scenario Sets and their completeness/omitted-risk check (§36, §81.9).
- `investment_engine.forecasts` (`ledger.py`, `calendar.py`) — the Forecast Ledger and Expectation Calendar (§37-38).

`forecasts` imports `underwriting.scenarios` (for the optional `ScenarioSet` linkage on `Forecast`/`ExpectedEvent`) — the one intentional cross-package dependency, matching the target architecture's own pipeline ordering (Scenarios → Forecast Ledger → Expectation Calendar). `underwriting` imports nothing from `forecasts` (verified directly, `ScopeTests.test_underwriting_package_does_not_import_forecasts_package`). Both packages consume Phase 5 (`research.causal`, `research.expectations`) and Phase 6 (`reference_class.selection`, `inside_outside_view.comparison`) outputs purely by reference — no Phase 5/6 file was modified.

## 2. `ScenarioSet` / `ScenarioBranch` (`underwriting/scenarios.py`) — §36, §81.13

- **`ScenarioLabel`** — `BULL`/`BASE`/`BEAR`, closed (verbatim spec vocabulary).
- **`ScenarioBranch`** — `key_assumptions`/`conditions_required` required non-empty; every numeric range (`revenue_range`/`margin_range`/`fcf_range`/`valuation_range`) `Optional` — never a fabricated value when data is unavailable (`CLAUDE.md`). `valuation_method`/`valuation_range` required together or absent together ("show your work"). `horizon_start`/`horizon_end` give each branch its own optional realization window (§81.13) — never a forced single thesis-level date. A degenerate range (`low == high`) is deliberately **not** rejected — judging "false precision" is left to analyst/reviewer judgment, not a numeric threshold this module invents.
- **`ScenarioSet`** — references `causal_analysis_id` (required) and `reference_class_selection_result_id`/`inside_outside_comparison_id`/`expectations_interpretation_id` (each `Optional`) by id only, never copying fields. Enforces exactly one `BULL`/`BASE`/`BEAR` branch and that probabilities sum to 1 within a fixed floating-point tolerance (`1e-9` — a numerics constant, not an economic threshold).
- **`InMemoryScenarioSetRepository`** — independently re-validates every invariant at storage time, including re-walking every nested `ScenarioBranch` (catching a branch tampered via `object.__setattr__` after construction, even nested inside an already-validated set), and independently re-verifies each referenced upstream record's existence, `company_id` exact / `security_id` Optional-tolerant match, and point-in-time ordering (`require_dependent_not_before_dependency`).

**41 tests** (`tests/underwriting/test_scenarios.py`): branch/set schema invariants, referential integrity against all three optional upstream references, three repository-level tampering regressions (a nested branch's `probability`, a nested branch's `label` duplicated, and the set's own `company_id`, each tampered post-construction), and scope tests (no recommendation/score field, no cross-package import).

## 3. `ScenarioCompletenessAssessment` (`underwriting/completeness.py`) — §81.9

§81.9's omitted-risk list ("such as financing failure, ... macro/regime shocks") is explicitly illustrative, not exhaustive. Per the kickoff's explicit instruction, `OmittedRiskReview.risk_category` is **free text, never a closed `Enum`** — this module enforces only structural completeness (every review well-formed, reasoned, no duplicate category), never which categories "should" be reviewed for a given company; that remains analyst/model judgment. Both `applicable=True` and `applicable=False` require a non-empty `rationale`. `probability_anchor_notes`/`company_specific_adjustment_notes`/`probability_uncertainty_note`/`tail_loss_mechanism_note` are all required non-empty free text (§81.9: "must preserve" — an honest "none identified" is required, never a silent omission). Multiple assessments may reference the same `scenario_set_id` over time (`data_model.md`: "append-only per scenario set" — a re-review is not a correction). `InMemoryScenarioCompletenessAssessmentRepository` independently re-validates every invariant (including re-walking every nested `OmittedRiskReview`) and re-verifies the referenced `ScenarioSet`/optional `ReferenceClassSelectionResult`.

**26 tests** (`tests/underwriting/test_completeness.py`): review/assessment schema invariants, referential integrity, append-only multi-assessment behavior, and two repository tampering regressions.

## 4. `Forecast` (`forecasts/ledger.py`) — §37, §78 item 16, §81.13

`status` has no `ENGINE_SPEC.md`-defined closed vocabulary (§37 names the field, never enumerates its values) — stored as free text, never validated against an invented enum. Resolution mechanics (computing `actual_outcome`/`brier_score`/`status` from real future evidence) are explicitly out of scope, the same "cannot build the consumer before its source exists" boundary Phase 7 applied to `REJECTED_IDEA_AUDIT_RECORD`. `subject_kind`/`subject_id` are an opaque reference (mirroring `research_timing.ResearchTimingRecord`), since `Thesis` (§39) is out of scope. `scenario_set_id` is an optional, independently-re-verified linkage. Every `Forecast` is an independent, immutable record at its own `target_date`; `horizon_days` is a **read-only derived property** (never a stored/caller-supplied field), so multiple forecasts at genuinely different horizons for the same subject coexist without ever being collapsed into one record or value. At least one of `probability`/`predicted_range` is required (a falsifiable prediction needs some quantified expectation); `target_date` must not precede `created_at`.

**23 tests** (`tests/forecasts/test_ledger.py`): schema invariants (including a multi-horizon preservation test proving three forecasts at 30/90/180 days each retain independent probabilities), referential integrity, and two repository tampering regressions.

## 5. `ExpectedEvent` / Expectation Calendar (`forecasts/calendar.py`) — §38, Principle 7

**`EventResolutionStatus` IS a closed enum** — unlike `Forecast.status`, §38 gives an explicit, exhaustive four-value vocabulary verbatim (`OCCURRED`/`DELAYED`/`FAILED_TO_OCCUR`/`UNKNOWN`), so reuse here is not inventing methodology. `ExpectedEvent.importance` has no such vocabulary and is kept free text for the same reason `Forecast.status` is. `InMemoryExpectationCalendarRepository` **is** "the calendar" (§38 names the store, not a separate aggregate schema) — `add()`/`get()`/`for_subject()` independently re-validate every invariant and re-verify an optionally-referenced `ScenarioSet`. The deterministic monitor that would watch real evidence and transition a stored event's `resolution_status` over time is Thesis Watch (§46) territory, a later phase; a stored `ExpectedEvent`'s `resolution_status` is never mutated after creation here — a later, better-informed record is a new, independent `ExpectedEvent`.

**23 tests** (`tests/forecasts/test_calendar.py`): event schema invariants (including the closed-enum-membership test constructing all four `EventResolutionStatus` values), referential integrity, and two repository tampering regressions. Plus **2 golden-case tests** (`tests/forecasts/test_golden_cases.py`) proving the full deterministic core composes end-to-end: one `ScenarioSet` with distinct per-branch horizons, three independent `Forecast`s at 30/90/180-day-style horizons, and one `ExpectedEvent`, all cross-referencing the same subject without any component averaging, collapsing, or overriding another's horizon or probability.

## 6. Deterministic repository defense-in-depth (cross-cutting)

Every repository added in this slice follows the shared-validator-function pattern finalized in Phase 7 (`9483bf9`): each type's full construction-time validation is extracted into a standalone module-level function, called from both `__post_init__` and the repository's `add()` — including recursively re-validating every nested value object (`ScenarioBranch` inside `ScenarioSet`, `OmittedRiskReview` inside `ScenarioCompletenessAssessment`) so a tampered nested object is caught even though it never goes through its own `__post_init__` again. Nine repository-level tampering regression tests (across all four new record types) prove `add()` — not `__post_init__` — is what catches a record mutated via `object.__setattr__` after valid construction.

## 7. Files changed

- `src/investment_engine/underwriting/__init__.py`, `scenarios.py`, `completeness.py` — new package.
- `src/investment_engine/forecasts/__init__.py`, `ledger.py`, `calendar.py` — new package.
- `tests/underwriting/__init__.py`, `fixtures.py`, `test_scenarios.py`, `test_completeness.py` — new, 67 tests.
- `tests/forecasts/__init__.py`, `fixtures.py`, `test_ledger.py`, `test_calendar.py`, `test_golden_cases.py` — new, 48 tests.
- `docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md` — new, draft RFC (not approved).
- `docs/PHASE_8_UNDERWRITING_FORECASTS_CORE_CHECKPOINT.md` — this file, new.
- No existing file anywhere else in the repository was modified.

## 8. Tests and results

115 tests across `tests/underwriting/` (67) and `tests/forecasts/` (48), full suite green:

```
Ran 854 tests in 0.573s — OK
```

(739 pre-existing tests untouched and passing, + 115 new.)

| Category | Count | Covered by |
|---|---|---|
| `ScenarioBranch`/`ScenarioSet` schema, referential integrity, tampering, scope | 41 | `tests/underwriting/test_scenarios.py` |
| `OmittedRiskReview`/`ScenarioCompletenessAssessment` schema, referential integrity, tampering | 26 | `tests/underwriting/test_completeness.py` |
| `Forecast` schema, referential integrity, tampering, multi-horizon | 23 | `tests/forecasts/test_ledger.py` |
| `ExpectedEvent` schema, referential integrity, tampering | 23 | `tests/forecasts/test_calendar.py` |
| End-to-end multi-horizon golden cases | 2 | `tests/forecasts/test_golden_cases.py` |

## 9. Intentionally deferred

- **`ValidatedAsymmetryAssessment` and all classification behavior (§35.3)** — no constructor exists anywhere in this slice that accepts a caller-supplied `classification`. A draft Method Change RFC (`docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md`) proposes the missing deterministic decision procedure, submitted for review alongside this slice; it is **not approved**, and no schema/repository/classifier code exists for it. This is the sole remaining blocker before the rest of Phase 8's originally-scoped component list (`docs/ENGINE_SPEC.md` §73) is complete.
- **The `Thesis` aggregate object (§39)** — out of scope per the user's approved boundary decision; `Thesis` construction/orchestration is Phase 9 work. Every object in this slice is independently referenceable by id (`scenario_set_id`, `completeness_assessment_id`, `forecast_id`, `expected_event_id`) precisely so a future `Thesis` assembly can cite them without this slice having guessed at `Thesis`'s own shape.
- **The Scenario Builder's LLM-facing function** — schema/storage only this slice; no semantic call, no `errors.py`, no raw-output allowlist. A future slice could add it following the exact `survival_analyst.py`/`validation_analyst.py` shape once genuinely needed.
- **Any canonical valuation methodology** beyond a caller-asserted `valuation_method`/`valuation_range` per branch — ambiguity #4 (`docs/IMPLEMENTATION_PLAN.md` §9), explicitly flagged there as an RFC candidate, unresolved by this slice.
- **Forecast/calendar resolution mechanics** — populating `actual_outcome`/`brier_score`, or transitioning `resolution_status` from real observed evidence. Requires an outcome-evidence pipeline that does not exist yet (Thesis Watch, §46, and/or Phase 11 Outcome Evaluation).
- **`Thesis`-level horizon fields** (§81.13's "primary evaluation horizon, expected catalyst window, expected fundamental realization period") — this slice provides horizon information at the granular level (per-branch `horizon_start`/`horizon_end`, per-forecast `target_date`/`horizon_days`) that a future `Thesis` object can aggregate/summarize; no thesis-level aggregate horizon field is invented here.

## 10. Unresolved methodology / design questions

Carried forward from `docs/PHASE_8_UNDERWRITING_FORECASTS_DESIGN.md` §10, updated with this slice's resolutions:

1. **RESOLVED (by user decision, this task):** `Thesis` assembly is Phase 9 work, not Phase 8.
2. **RESOLVED (by user decision, this task):** package placement follows the target architecture's `underwriting/`/`forecasts/` split, not the flat `research/` layout.
3. **RESOLVED (this slice, as a schema design choice, not methodology):** `OmittedRiskReview.risk_category`, `Forecast.status`, and `ExpectedEvent.importance` are free text, never closed enums, per the explicit instruction not to silently close an open vocabulary absent an `ENGINE_SPEC.md`-defined exhaustive list. `EventResolutionStatus` IS closed, since §38 defines its vocabulary exhaustively.
4. **STILL OPEN, now formalized as a draft RFC:** the Validated-Asymmetry classification decision procedure (§35.3) — see `docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md` for the full proposal and its own three explicitly-flagged open sub-questions (payoff-asymmetry-state derivation; the external-validation qualifying-relationship threshold; the `WEAK`/`UNKNOWN` vs. `NONE` validation-state split).
5. **STILL OPEN, deferred to whichever slice eventually builds it:** the Scenario Builder's LLM-facing function's exact input assembly (which upstream fields it reads from `ResearchSynthesis`/`CausalAnalysis` as narrative context) — not needed for this deterministic-schema-only slice.

## 11. Scope confirmation

- `methodology_v2.2` remains active; this slice touches no `docs/ENGINE_SPEC.md` content.
- No LLM/semantic_fn call site anywhere in either new package.
- No numeric expected-value, payoff-asymmetry score, or validated-asymmetry classification field anywhere in either schema (`ScopeTests`).
- No `BUY/SELL/HOLD`, sizing, or recommendation field anywhere.
- No constructor anywhere accepts an arbitrary caller-supplied classification — `ValidatedAsymmetryAssessment` does not exist in this slice at all.
- `underwriting` does not import `forecasts`; neither package imports `change_discovery`/`repricing`/`research_timing`.
- No `Thesis`/decision-discipline/counterfactual/portfolio/outcome-evaluation code was touched or added.

**Not continuing automatically** — stopping here for review, per instructions. The draft RFC (`docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md`) is submitted for review, not approval-assumed; no classifier implementation should proceed until it (or a revised version) is approved.
