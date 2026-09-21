# Phase 8 Design Note — Underwriting / Forecasts

**Status: design-only. No production code written.** Per `CLAUDE.md`'s pre-implementation workflow and the explicit kickoff instruction, this note states the requirement, surfaces unresolved methodology questions, and proposes an implementation-ready architecture — it does not implement Phase 8. Sources read in full or in the relevant part before writing this note: `CLAUDE.md`; `docs/ENGINE_SPEC.md` §33.5-33.7, §35-39, §40-41, §71, §73 (Phase 8), §77-78, §81.6, §81.9-81.16; `docs/IMPLEMENTATION_PLAN.md` (component inventory, ambiguity list, V2.1/V2.2 phase-local sequencing); `docs/target_architecture.md` (architecture map, validated-asymmetry layer, V2.2 extensions); `docs/data_model.md` §1, §6-9; `docs/PHASE_7_RESEARCH_TIMING_CORE_CHECKPOINT.md` and `docs/PHASE_7_RESEARCH_TIMING_AND_REJECTED_IDEA_AUDIT_DESIGN.md`; `docs/PHASE_5_SURVIVAL_REALITY_ASSESSOR_CHECKPOINT.md`, `docs/PHASE_5_EXTERNAL_VALIDATION_ANALYST_CHECKPOINT.md`, `docs/PHASE_6_REFERENCE_CLASS_INTEGRITY_CHECKPOINT.md`; and the current source tree (`src/investment_engine/research/{survival,validation,expectations,synthesis}.py`, `src/investment_engine/expectations/{expectations_gap,identifiability}.py`, `src/investment_engine/reference_class/*.py`, `src/investment_engine/inside_outside_view/*.py`, `src/investment_engine/research_timing/*.py`).

---

## 1. Purpose and scope

Per `docs/ENGINE_SPEC.md` §73 (Phase 8 — Underwriting/Forecasts), the phase implements:

```text
bull/base/bear
probabilities
valuation
forecast ledger
expectation calendar
survival gate integration
external-validation assessment
validated-asymmetry classification
```

Cross-referencing `docs/IMPLEMENTATION_PLAN.md`'s architecture map and §81.16's phase-placement table narrows this precisely:

- **"Survival gate integration" and "external-validation assessment" are not new components.** `SurvivalRealityAssessor`/`SurvivalAssessment` (§35.1) and the External Validation Analyst/`ValidatorRelationship` (§35.2) already exist, built in Phase 5 (`src/investment_engine/research/survival.py`, `validation.py`). "Integration" here means Phase 8 *consumes* these existing, already-stored assessments by reference — it does not re-implement or duplicate them.
- **What Phase 8 actually builds new:** the Scenario Set (Bull/Base/Bear, §36) plus its required Scenario Completeness Assessment (§81.9); the Forecast Ledger (§37); the Expectation Calendar (§38); and the Validated-Asymmetry Classification (§35.3) as a deterministic rule shell that references the four inputs above plus the Scenario Set.
- **The V2.2 addendum's specific Phase 8 responsibility (§81.16) is narrower still:** "Add scenario completeness, thesis-specific horizons and duration-aware forecast fields" — i.e., §81.9 and §81.13 are the V2.2-era refinements layered onto the base §36-38/§35.3 schema, not a separate body of work.
- **Objective-hierarchy framing (§81.1):** Phase 8's outputs feed forecast quality/calibration (rank 2 of the objective hierarchy) and, later, human decision quality (rank 3) — it does not itself make or authorize an investment decision. `VALIDATED_ASYMMETRY` and its siblings are underwriting states for research prioritization and thesis comparison, never a trade instruction (§35.3, restated explicitly).

**Explicitly out of scope for this phase** (see §8 below for the full list and rationale): the Thesis object (§39) as a frozen, decision-bearing aggregate; Decision Discipline/Human Decision (§40-41); forecast/expectation-calendar *resolution* mechanics (populating `actual_outcome`/`brier_score`/terminal `OCCURRED`/`FAILED_TO_OCCUR` from real future outcomes); Thesis Watch (§46); and any component downstream of a frozen decision.

## 2. Inputs and outputs

| Component | Reads (by reference, never copied) | Produces |
|---|---|---|
| Scenario Builder (§36) | `CausalAnalysis` (§33.2), `ReferenceClassSelectionResult`/`InsideOutsideComparison` (§28-29, Phase 6), `ExpectationsInterpretation` (§33.3) | `ScenarioSet` (bull/base/bear `ScenarioBranch` records) |
| Scenario Completeness Check (§81.9) | the `ScenarioSet` just built, reference-class priors | `ScenarioCompletenessAssessment` |
| Forecast Ledger (§37) | `ResearchSynthesis`/`ScenarioSet` context (falsifiable questions typically derive from causal-chain/scenario `conditions_required`) | immutable `Forecast` records |
| Expectation Calendar (§38) | thesis milestones (from causal chain, scenario `conditions_required`, forecasts) | `ExpectedEvent` records, each independently resolvable over time |
| Validated-Asymmetry Classifier (§35.3) | `SurvivalAssessment` (existing, §35.1), `ExternalValidationAssessment`/`ValidatorRelationship`s (existing, §35.2), `ExpectationsInterpretation.identifiability_status` (existing, §33.3), `ScenarioSet` + `ScenarioCompletenessAssessment` (new, this phase) | `ValidatedAsymmetryAssessment` |

None of these components query a live repository of their own accord to "look up" upstream state autonomously — consistent with every existing Phase 5/6/7 component in this codebase, each takes explicit, caller-curated inputs and each repository's `add()` independently re-verifies referenced ids exist, belong to the same `company_id`, and satisfy point-in-time ordering (the pattern established since Phase 5 and reused unchanged through Phase 7).

## 3. Proposed domain objects / schemas

All new types follow the codebase's established conventions: frozen dataclasses, `__all__`-exported modules, `require_timezone_aware` on every timestamp, tuple-normalized sequences, permanent/immutable-by-id repositories (`InMemoryXRepository.add()` refuses a duplicate id), and independent repository-level re-validation of every invariant `__post_init__` already checks (the shared-validator-function pattern completed in Phase 7, `9483bf9`).

### 3.1 `ScenarioBranch` / `ScenarioSet` (§36, `underwriting/scenarios.py` or similar)

```text
ScenarioLabel = BULL | BASE | BEAR                       # closed, exactly 3 branches per set

ScenarioBranch:
  scenario_branch_id
  label: ScenarioLabel
  probability: float                                     # single point estimate (§36 lists "probability" singular)
  key_assumptions: tuple[str, ...]                        # non-empty
  revenue_range: (low, high)                              # explicit range, never a single fabricated point
  margin_range: (low, high)
  fcf_range: (low, high)
  capital_needs: str | structured note
  valuation_method: str                                   # caller-asserted, e.g. "reverse_dcf_forward" — see §7 open question
  valuation_range: (low, high)
  time_horizon: <duration/date>                            # ties into §81.13, see 3.4
  conditions_required: tuple[str, ...]

ScenarioSet:
  scenario_set_id
  run_id / methodology_version
  company_id / security_id
  causal_analysis_id                                       # required upstream reference
  reference_class_selection_result_id: Optional[str]       # Optional — a scenario set may exist before/without an outside view
  inside_outside_comparison_id: Optional[str]
  expectations_interpretation_id: Optional[str]
  branches: tuple[ScenarioBranch, ScenarioBranch, ScenarioBranch]   # exactly BULL, BASE, BEAR — no duplicates, no omission
  as_of_time / detected_at / ingested_at / recorded_at
  model_name / model_version / prompt_version / input_hash / ...   # §34 metadata, since branch narrative content is LLM-authored
```

Invariants (construction- and storage-time, per the shared-validator pattern):
- Exactly one `BULL`, one `BASE`, one `BEAR` branch — no fourth branch, no duplicate label, no omitted label (mirrors `SurvivalAssessment`'s "cover every dimension exactly once" rule).
- `sum(branch.probability for branch in branches) == 1` within a fixed floating-point tolerance (never silently normalized — a caller-supplied set that does not sum to 1 is a hard rejection, not an auto-correction, matching "never silently invent domain rules").
- Every range field is `low <= high`; no scenario stores a single fabricated point value where the spec requires a range (§36: "use ranges rather than false precision" — enforced structurally, not just by convention, e.g. reject a range with `low == high` unless the caller explicitly marks it as a genuinely degenerate/known case — **this exact threshold is a design decision surfaced in §7, not silently assumed**).
- `key_assumptions`/`conditions_required` non-empty (an asserted scenario with zero stated assumptions is not a scenario, matching `SynthesisFinding`'s "must cite something" pattern).
- Repository `add()` independently re-verifies `causal_analysis_id` exists and belongs to `company_id`; if `reference_class_selection_result_id`/`inside_outside_comparison_id`/`expectations_interpretation_id` are supplied, each is independently re-verified to exist and match `company_id`/`security_id` (Optional-tolerant, matching the §35.2/§37 pattern already used for `ValueOfDelayAssessment`).
- No `BUY/SELL/HOLD`, sizing, or scenario-level "recommendation" field anywhere — a `ScopeTests`-style field-introspection test enforces this, matching every prior phase.

### 3.2 `ScenarioCompletenessAssessment` (§81.9, §9.7 of `data_model.md`)

```text
OmittedRiskCategory = FINANCING_FAILURE | UNEXPECTED_DILUTION | FRAUD_OR_ACCOUNTING_FAILURE
  | REGULATORY_CHANGE | LITIGATION | CUSTOMER_LOSS_OR_CONCENTRATION | SUPPLY_CONSTRAINT
  | COMPETITIVE_DISRUPTION | TIMING_DELAY | TECHNOLOGICAL_FAILURE | MACRO_OR_REGIME_SHOCK
  | OTHER_TAIL

OmittedRiskReview:
  category: OmittedRiskCategory
  applicable: bool
  rationale: str                                           # required, esp. when applicable=False ("not applicable because...")

ScenarioCompletenessAssessment:
  completeness_assessment_id
  scenario_set_id                                          # exactly one per ScenarioSet
  reviews: tuple[OmittedRiskReview, ...]                    # must cover every OmittedRiskCategory exactly once
  probability_anchors: tuple[str, ...]                       # e.g. reference to the ReferenceClassSelectionResult's base rate
  company_specific_adjustments: str
  probability_uncertainty_note: str                          # §81.9's "probability uncertainty," distinct from a branch's own point probability
  tail_loss_mechanism: Optional[str]
  as_of_time / detected_at / ingested_at / recorded_at
```

This is the schema-level answer to §81.9's "must carry an explicit completeness/omitted-risk assessment" — the illustrative list in §81.9 ("such as financing failure, ... macro/regime shocks") is read here as the minimum closed enumeration a `ScenarioCompletenessAssessment` must explicitly address (each category reviewed and either marked applicable-with-rationale or not-applicable-with-rationale), with `OTHER_TAIL` as the catch-all for a material state outside the enumerated list — **this closure decision is proposed, not spec-mandated verbatim; see §7.1.**

### 3.3 `Forecast` / Forecast Ledger (§37)

```text
ForecastStatus = PENDING | OCCURRED | FAILED_TO_OCCUR | AMBIGUOUS   # resolution values; see §8 — resolution mechanics are NOT built this phase

Forecast:
  forecast_id
  thesis_reference_id: str          # opaque reference — see §7.2, since Thesis (§39) itself is out of scope this phase
  scenario_set_id: Optional[str]    # a forecast commonly derives from a scenario's conditions_required, but is not required to
  created_at
  target_date
  question: str
  probability: Optional[float]      # a forecast MAY be a point/interval prediction rather than a binary probability — see §7.3
  predicted_range: Optional[(low, high)]
  resolution_rule: str               # free text description of how resolution will be judged (§7.4 — not a typed predicate this phase)
  resolution_source: str
  status: ForecastStatus = PENDING at creation
  actual_outcome: Optional[str] = None at creation
  brier_score: Optional[float] = None at creation
  as_of_time / detected_at / ingested_at / recorded_at
```

Invariants: immutable once created (`InMemoryForecastRepository.add()` refuses duplicate `forecast_id`, matching every other Phase 5-7 record); `status`/`actual_outcome`/`brier_score` are only ever set at creation to their `PENDING`/`None`/`None` defaults in this phase — no code path in Phase 8 computes or accepts a caller-supplied non-`PENDING` status or a populated `actual_outcome` (a resolver that legitimately knows the outcome does not exist yet; accepting one now would be fabricating a value, the same failure mode Phase 7 avoided by not building the population-drawer before its source repository existed). `target_date` must be `>= created_at`'s effective date (a forecast about the past is not falsifiable). If `scenario_set_id` is supplied, independently re-verified to exist and match `company_id`.

### 3.4 `ExpectedEvent` / Expectation Calendar (§38)

```text
EventResolutionStatus = OCCURRED | DELAYED | FAILED_TO_OCCUR | UNKNOWN

ExpectedEvent:
  expected_event_id
  thesis_reference_id: str
  expected_event: str
  expected_date: Optional[dt.date]
  expected_window: Optional[(start, end)]                   # at least one of expected_date/expected_window required
  importance: <enum or free text — open, see §7.5>
  source: str
  resolution_status: EventResolutionStatus = UNKNOWN at creation
  as_of_time / detected_at / ingested_at / recorded_at
```

Invariants: at least one of `expected_date`/`expected_window` present; `expected_window` (if present) has `start <= end`. `resolution_status` starts `UNKNOWN` at creation in this phase (the deterministic *monitor* that later transitions this to `OCCURRED`/`DELAYED`/`FAILED_TO_OCCUR` by comparing against real observed evidence belongs to Thesis Watch, §46 — a later phase, per the architecture map placing Thesis Watch strictly after the Expectation Calendar box). A status transition, when eventually built, must append a new row/version rather than editing history (matching `expectation_calendar`'s `data_model.md` §6 entry: "status transitions append, not overwrite") — this phase defines the immutable creation record and the closed status vocabulary only.

### 3.5 `ValidatedAsymmetryAssessment` (§35.3)

```text
ValidatedAsymmetryClass = VALIDATED_ASYMMETRY | EMERGING_VALIDATION | UNVALIDATED_OPTIONALITY
  | LOTTERY_NARRATIVE | BROKEN_OR_UNDERMINED

ValidatedAsymmetryAssessment:
  assessment_id
  company_id / security_id
  survival_assessment_id: str                               # required — existing Phase 5 SurvivalAssessment
  external_validation_assessment_id: Optional[str]          # existing Phase 5 assessment; Optional mirrors ResearchSynthesis's own treatment
  expectations_interpretation_id: str                        # required — existing Phase 5 (Expectations Analyst) interpretation
  scenario_set_id: str                                        # required — this phase's own ScenarioSet
  scenario_completeness_assessment_id: str                    # required — must reference the SAME scenario_set_id
  classification: ValidatedAsymmetryClass
  classification_rationale: str
  component_summary: <structured references to each input's own conclusion — never a copy of survival_status/identifiability_status/etc.>
  as_of_time / detected_at / ingested_at / recorded_at
```

Invariants (repository-level, independently re-derived — see §5 for the classification rule question this cannot resolve without an RFC): every referenced id exists and matches `company_id`/`security_id`; `scenario_completeness_assessment_id`'s own `scenario_set_id` matches this record's `scenario_set_id` exactly (an assessment cannot cite a completeness check for a *different* scenario set); no `BUY/SELL/HOLD`/sizing field anywhere (matching every prior classification-shaped object in this codebase). **What this repository cannot do without further methodology guidance: independently re-derive `classification` itself the way `InMemoryValueOfDelayAssessmentRepository` re-derives `delay_status`, because no deterministic classification rule exists yet to re-derive from — see §5.1.**

## 4. Deterministic validation rules (cross-cutting)

- Probability-sums-to-1 check on `ScenarioSet` (exact, not "close enough" without an explicit, named tolerance constant — matching `derive_delay_status`'s exact-equality-closes-the-window precedent for "no silent fuzziness").
- Range ordering (`low <= high`) on every range field, on every object in this phase.
- Referential integrity + `company_id`/`security_id` cross-checks + point-in-time ordering (`require_dependent_not_before_dependency`) at every repository boundary, independently re-verified at storage time (not merely at construction), per the pattern finalized in Phase 7.
- Closed enums for `ScenarioLabel`, `OmittedRiskCategory`, `ForecastStatus`, `EventResolutionStatus`, `ValidatedAsymmetryClass` — no unlisted string ever accepted.
- No numeric aggregate score anywhere that the spec did not explicitly authorize (no single "asymmetry score," no weighted composite of the five §35.3 dimensions) — enforced by the same field-introspection `ScopeTests` pattern used in every prior phase.

## 5. Repository / service boundaries

- `underwriting/scenarios.py` (or `research/scenarios.py`, matching the existing flat `research/` layout rather than `target_architecture.md`'s more granular suggested tree — **naming/module-location is an engineering choice, not a methodology one; recommend following existing precedent of flat modules under `research/` unless the user prefers to start the `underwriting/`/`forecasts/` split named in `target_architecture.md` §6**): `ScenarioBranch`, `ScenarioSet`, repository.
- Same module or a sibling `scenario_completeness.py`: `ScenarioCompletenessAssessment`, repository (constructor-dependent on the `ScenarioSet` repository).
- `research/forecasts.py`: `Forecast`, repository.
- `research/expectation_calendar.py`: `ExpectedEvent`, repository.
- `research/validated_asymmetry.py`: `ValidatedAsymmetryAssessment`, repository (constructor-dependent on `SurvivalAssessmentRepository`, `ExternalValidationAssessmentRepository`, `ExpectationsInterpretationRepository`, the new `ScenarioSetRepository`, and the new `ScenarioCompletenessAssessmentRepository`).
- None of these query point-in-time source data directly; all consume already-validated Phase 5/6 outputs by reference, matching this codebase's established layering (no phase reaches "backward" into raw evidence once a later phase's typed object exists).
- A Scenario Builder *function* (the LLM-facing role, §36, "Hybrid: LLM assumptions under schema, Det valuation math/checks") lives alongside the schema, e.g. `scenario_builder.py`, following the exact `survival_analyst.py`/`validation_analyst.py` shape: typed input assembled from caller-curated upstream objects, one schema-constrained semantic call, strict itemized/hard-fail validation, typed output, repository storage that independently re-verifies.
- **No Validated-Asymmetry Classifier function is proposed to be built as an LLM call.** Per `target_architecture.md`'s own component table, this is "deterministic rule shell over explicit component states" — but the rule itself is unresolved (§5.1). Until it exists, this component cannot be implemented as more than a schema + referential-integrity shell.

### 5.1 The central blocking question

`docs/ENGINE_SPEC.md` §35.3 gives five qualitative input dimensions and five output states, plus explicit prohibitions ("do not mechanically multiply... unless RFC-supported calibration," "large theoretical upside... must not promote," "cannot substitute for the underlying fact," "poor investment if... already priced in") — but **no decision procedure** mapping the five dimensions' concrete states onto one of the five output classes. This is not an oversight this note can resolve by convention: §77 explicitly lists "validated-asymmetry methodology" as something "Claude Code may NOT autonomously change," and a *first* definition of the classification rule is exactly this kind of change — there is no existing rule to preserve, so writing one now would be inventing methodology, not preserving it. This blocks any deterministic implementation of the classifier itself (schema/storage/referential-integrity can still be built — see §9's implementation slices).

## 6. Interaction with prior phases

- **Phase 5** (`research/survival.py`, `validation.py`, `expectations.py`, `synthesis.py`): Phase 8 is a pure consumer. `ValidatedAsymmetryAssessment` references `SurvivalAssessment`/`ExternalValidationAssessment`/`ExpectationsInterpretation` by id — never copies `survival_status`/`identifiability_status`/component scores (matching `ResearchSynthesis`'s own "never copy a prior-role scalar" rule, §33.5). `ResearchSynthesis` itself is not directly required as an input by the schemas above (it has no field for scenario/forecast/classification ids and is not modified by this phase), though a Scenario Builder implementation will likely want to read a `ResearchSynthesis`'s preserved findings/disagreements/unknowns as *context* for LLM scenario-assumption drafting — this is a caller-side design choice, not a schema dependency.
- **Phase 6** (`reference_class/`, `inside_outside_view/`): `ScenarioSet` optionally references `ReferenceClassSelectionResult`/`InsideOutsideComparison` by id, honoring §81.9's requirement to preserve "reference-class priors" as one of the scenario-completeness anchors. Genuinely optional — a scenario set is not required to have an outside view (matching how `ExpectationsInterpretation`/`ExternalValidationAssessment` are Optional on `ResearchSynthesis`).
- **Phase 7** (`research_timing/`): distinct axis, not reused fields. §81.13 is explicit that thesis horizon/catalyst window/fundamental-realization period (Phase 8, describing *when the thesis's own payoff resolves*) is a different question from §81.12's research latency/value-of-delay (*when research itself became actionable* — already built). A `ScenarioBranch.time_horizon` or a `Forecast.target_date` is never derived from, or substituted for, a `ResearchTimingRecord`/`ValueOfDelayAssessment` field, and vice versa; the two families may reference the same `research_timing_id`/`subject_id` opaquely if a caller wants to correlate them later, but neither computes the other. No change to `research_timing/` is implied or proposed.

## 7. Explicitly NOT part of Phase 8

- **The `Thesis` object (§39) as a frozen, decision-bearing aggregate.** Per `target_architecture.md`'s own architecture map, the `THESIS OBJECT §39 (frozen after decision)` box sits *after* the "Validated Asymmetry Layer" box, and `§39`'s own field list includes `human_decision`/`decision_reason` — fields that only exist once Decision Discipline (§40-41, itself not assigned a phase number anywhere in `docs/ENGINE_SPEC.md` or `docs/IMPLEMENTATION_PLAN.md`) has run. §73's own Phase 8 bullet list does not mention "thesis object" at all. **This is a genuine, currently-unresolved phase-boundary question — see §9.1 below — not silently decided here**; this design proposes building Phase 8's four components as independently-referenceable, immutable records (each already carrying its own `company_id`/`security_id`/upstream references) precisely so that whichever phase eventually assembles `Thesis` can reference them by id without Phase 8 having guessed at `Thesis`'s own shape prematurely.
- Decision Discipline / Human Decision (§40-41) and everything downstream of a frozen decision (Counterfactual Ledger §42, Opportunity Cost §43, Decision/Execution Context §81.3).
- Forecast/Expectation-Calendar **resolution mechanics** — populating `actual_outcome`, `brier_score`, or transitioning `resolution_status` away from its creation-time default from real observed future evidence. This requires an outcome-evidence pipeline that does not exist yet (the same "cannot build the consumer before its source exists" boundary Phase 7 already applied to `REJECTED_IDEA_AUDIT_RECORD`).
- Thesis Watch (§46) — the deterministic trigger that watches monitored variables and re-runs analysis.
- Postmortem Analyst (§33.6) execution — already deferred through Phase 7; still blocked on the same decision/outcome infrastructure.
- Any canonical valuation-methodology formula beyond accepting a caller-asserted `valuation_method`/`valuation_range` per scenario (ambiguity #4, `IMPLEMENTATION_PLAN.md` §9, explicitly flagged there as an RFC candidate).
- Portfolio (§44-45, Phase 10), Outcome Evaluation (§56, Phase 11), and everything later.

## 8. Failure / rejection / UNDERIDENTIFIED behavior

- An `ExpectationsInterpretation` with `identifiability_status = UNDERIDENTIFIED` (or `MODEL_INAPPLICABLE`) is a **legitimate, fully constructible input** to Scenario Builder and the eventual classifier — it is never rejected outright, matching §81.6's "a numerical solver must not manufacture a single precise expectation merely because it can find one solution," generalized here to "downstream components must not manufacture a false mispricing conclusion merely because they need one to classify." What the classifier is allowed to *conclude* when this happens is exactly the open question in §5.1/§9.1 below (this note's working assumption, offered for explicit confirmation rather than silently coded: `VALIDATED_ASYMMETRY` — which requires "price/expectations still appear to understate the evidence" — should be structurally unreachable when the mispricing input is `UNDERIDENTIFIED`, since that specific claim cannot be honestly made; some other class, most plausibly `EMERGING_VALIDATION` or a to-be-confirmed explicit "insufficiently identified" outcome, would apply instead).
- A `ScenarioSet` whose probabilities do not sum to 1, whose ranges are inverted, or which omits/duplicates a branch label is a **hard construction/storage failure** (`ValueError`, matching every prior phase's dataclass discipline) — never silently normalized or coerced.
- A `ScenarioCompletenessAssessment` missing a required `OmittedRiskCategory` review, or supplying `applicable=False` with no rationale, is a hard failure — mirrors `SurvivalAssessment`'s "every dimension covered exactly once" and `DimensionAssessment`'s "HIGH concern requires rationale" precedents.
- A `Forecast`/`ExpectedEvent` referencing a nonexistent `scenario_set_id`, or one belonging to a different `company_id`, is a hard repository-level rejection.
- Genuinely insufficient information for scenario construction (e.g., no `CausalAnalysis` exists yet) is not a state Phase 8 needs to represent specially — the type system already makes `causal_analysis_id` a required field; the caller simply cannot construct a `ScenarioSet` yet, matching how every prior phase treats a missing required upstream input as "not yet constructible," never as an `UNKNOWN`-flavored placeholder record.

## 9. Required tests

- **Unit / schema tests** (one file per new module, matching `tests/research/test_survival_analyst.py`'s structure): construction invariants, closed-enum coverage, range ordering, probability-sum-to-1 exactness, repository duplicate-id rejection, repository referential-integrity rejection (missing/mismatched-company upstream ids), point-in-time ordering rejection.
- **Repository defense-in-depth / tampering regression tests** — per the pattern finalized in Phase 7 (`9483bf9`): construct a valid object, tamper a frozen field via `object.__setattr__`, prove `add()` (not `__post_init__`) rejects it, for every invariant the shared validator checks. This is now an established, required regression-test category for every new immutable record type in this codebase, not phase-specific.
- **Cross-scenario-set consistency tests**: `ValidatedAsymmetryAssessment` referencing a `ScenarioCompletenessAssessment` for the *wrong* `scenario_set_id` is rejected.
- **Golden cases required by §71/§81.17** that become newly buildable once Phase 8 schemas exist: "reference-class conclusion changed by reasonable alternatives" feeding scenario probability anchors; "underidentified reverse valuation" feeding a Scenario Set/classification attempt; "prestigious validator with poor economics" and "unnamed counterparty with real contractual economics" feeding the classifier's validation-dimension input; "correct thesis realized too slowly" (ties `ScenarioBranch.time_horizon`/`Forecast.target_date` to §81.13's horizon-preservation requirement). **None of these can be completed end-to-end until §5.1's classification rule exists** — they can be built as far as constructing the correct typed inputs and proving the schema layer behaves correctly, but not as far as asserting a specific resulting `ValidatedAsymmetryClass`.
- **Scope tests** (matching every prior phase): no `BUY/SELL/HOLD`/sizing/expected-value-of-information field anywhere in these schemas; no numeric aggregate asymmetry score; package does not import `change_discovery`/`repricing`/unrelated Phase modules outside its declared dependencies.

## 10. Unresolved methodology / design questions

Ranked by whether they block starting implementation at all:

### 10.1 Blocking — requires an `ENGINE_SPEC.md` update or Method Change RFC before the classifier can be implemented

1. **The Validated-Asymmetry classification rule itself (§35.3).** No decision procedure exists mapping `SURVIVAL_STATUS × validation strength × mispricing/identifiability state × payoff asymmetry × confirmability` onto one of the five output classes. §77 requires an RFC for any validated-asymmetry methodology change, and there is no prior rule to preserve — this is a first definition, squarely inside what this note must surface rather than invent. **This should be the first Phase 8 RFC**, and it should explicitly resolve the sub-question below (10.1.2) as part of the same rule.
2. **Can `VALIDATED_ASYMMETRY` ever be reached when `identifiability_status` is `UNDERIDENTIFIED`/`MODEL_INAPPLICABLE`?** This note's working assumption (§8) is "no," but that is itself a methodology position requiring the same RFC sign-off as 10.1.1, not something this design note should silently bake into the classifier.
3. **What object represents "Catalyst / Confirmability" (§35.3's fifth input dimension)?** No schema section defines a standalone confirmability assessment. This note's working proposal is that confirmability is a *structural* derived fact (does the referenced `ScenarioSet` have at least one `Forecast`/`ExpectedEvent` with a stated resolution rule/date within the stated time horizon) rather than a new semantic score — but since it is one of the five classification-rule inputs, it should be settled as part of the same RFC as 10.1.1, not decided unilaterally here.

### 10.2 Genuine phase-boundary ambiguity — needs a decision (not necessarily an RFC) before the final Phase 8 slice, but does not block starting the earlier slices

4. **Does Phase 8 include assembling the `Thesis` object (§39), or does that belong to the start of Phase 9?** Neither `docs/ENGINE_SPEC.md` §73 nor `docs/IMPLEMENTATION_PLAN.md`'s phase table assigns it explicitly; the architecture diagrams place it structurally after Phase 8's outputs and require `human_decision`/`decision_reason` fields that presuppose Decision Discipline. This note recommends treating `Thesis` assembly as **not** part of Phase 8 (see §7), building Phase 8's four components as independently-referenceable records instead, but flags this as a recommendation for confirmation, not a foregone reading of the spec.
5. **Module/package placement** (`underwriting/`+`forecasts/` per `target_architecture.md` §6's suggested tree vs. continuing the flat `research/` layout this codebase has actually used through Phase 5-7). An engineering choice, not a methodology one — recommend confirming before the first commit merely to avoid churn, not because either answer changes behavior.

### 10.3 Non-blocking design proposals stated for visibility, not silently assumed as settled methodology

6. Whether a scenario range may ever legitimately be degenerate (`low == high`) — proposed default: reject unless explicitly reasoned in `key_assumptions` (deferred to implementation-time schema design, revisit if it proves too strict against real cases).
7. `OmittedRiskCategory`'s exact closed enumeration (§81.9's list is explicitly illustrative — "such as") — proposed to close it at the eleven named categories plus `OTHER_TAIL`.
8. Whether `Forecast.probability` should be mandatory, or whether some forecasts are legitimately range-only/binary-only predictions with no probability at all — proposed: `Optional`, mirroring how many other fields in this codebase are honestly `Optional` rather than forced.
9. `resolution_rule`'s representation — proposed: free text this phase (no typed, machine-checkable predicate), deferring a §81.8-style typed inclusion/exclusion rule to whichever later phase actually builds automatic resolution.
10. `ExpectedEvent.importance`'s type (closed enum vs. free text) — not yet decided; leaning toward a small closed enum (`LOW`/`MEDIUM`/`HIGH`) for consistency with `ConcernLevel`/`AssessmentLevel` elsewhere in the codebase, but not load-bearing enough to block the rest of the design.

None of §10.3's items touch investment methodology (materiality, scoring, classification, or ranking) — they are schema-shape choices in the same category CLAUDE.md already permits Claude Code to make (data corruption/organization concerns), so they do not require RFC sign-off, only visibility.

## 11. Concrete implementation slices, recommended order

Given §10.1 blocks the classifier itself, implementation should proceed in slices that do not require that rule to exist yet — mirroring exactly how Phase 7 staged around its own dependency boundary (§81.12's "implementation staging" precedent):

1. **`ScenarioBranch`/`ScenarioSet` schema + repository** (§3.1) — fully buildable now; no blocked dependency. Includes the Scenario Builder LLM-facing function (schema-constrained call, `survival_analyst.py`-shaped), since §36's fields are fully specified and probability/range/assumption construction does not require the classification rule.
2. **`ScenarioCompletenessAssessment` schema + repository** (§3.2) — fully buildable once (1) exists; the omitted-risk category enumeration (§10.3.2) should be confirmed first to avoid rework, but is not a blocking RFC.
3. **`Forecast` / Forecast Ledger schema + repository** (§3.3) — fully buildable now, independent of (1)-(2) except for the optional `scenario_set_id` cross-reference.
4. **`ExpectedEvent` / Expectation Calendar schema + repository** (§3.4) — fully buildable now, same independence as (3).
5. **`ValidatedAsymmetryAssessment` schema + repository, referential-integrity layer only** — buildable now as a pure typed container + cross-reference validation (every id exists, matches company/security, scenario-completeness matches scenario-set) **without** a working classification rule; `classification`/`classification_rationale` would be accepted as caller-supplied and validated for shape/closed-enum-membership only, explicitly NOT re-derived by the repository (unlike `delay_status`), with this gap called out directly in the module's own docstring exactly as this design note calls it out in §5.1 — pending the RFC in §10.1.
6. **The classification rule itself** — blocked until the RFC in §10.1 is resolved. Once resolved, the repository gains the same "independently re-derive and reject drift" defense-in-depth every other derived-field repository in this codebase already has (`delay_status`, `SIMPLE_RANDOM_HASH_V1` recomputation, etc.).
7. **`Thesis` object assembly** — recommended as a Phase 9-boundary decision (§10.2.4), not part of this sequence; revisit once Decision Discipline's shape is itself designed.

Slices 1-5 can be fully implemented, tested, and merged under the existing governance discipline without touching investment methodology the way slice 6 would. Slice 5's classifier repository would ship with `classification` as an honestly-labeled, not-yet-independently-verified field — the same kind of explicit, visible gap Phase 5's Survival Assessor left open for its own PASS/WATCH/FAIL aggregation formula (§11, item 2 of that checkpoint) rather than inventing one to avoid an uncomfortable gap.

## 12. Recommendation

**Phase 8 is not yet sufficiently specified to implement the Validated-Asymmetry classifier (§35.3) itself** — that requires a Method Change RFC per §77, since no classification rule exists anywhere in the canonical spec to preserve or extend. Slices 1-5 above (Scenario Set, Scenario Completeness, Forecast Ledger, Expectation Calendar, and the classifier's referential-integrity shell) have no such blocker and are ready for implementation following this design, once §10.2's two phase-boundary questions and §10.3's schema-shape proposals are confirmed.

Recommended next step: confirm §10.2 (Thesis-object boundary, module placement) and §10.3 (schema-shape proposals) with the user, then implement slice 1 (`ScenarioSet`) as the first Phase 8 implementation commit — matching this codebase's established practice of implementing "the smallest coherent component" (`CLAUDE.md`) rather than the whole phase at once — while drafting the §10.1 RFC in parallel for the classifier.

**Not implementing further — stopping here for review, per instructions.**
