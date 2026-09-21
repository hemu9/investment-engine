# Phase 9 Design — Thesis Object (§39)

**Status:** IMPLEMENTED. This document is the original design; it is retained as-written (design reasoning unchanged) with status annotations added at closeout to show how each open question actually resolved. It is not a progress log — for implementation detail, test counts, and per-slice results, see `docs/PHASE_9_THESIS_OBJECT_SLICE_1_CHECKPOINT.md`, `..._SLICE_2_CHECKPOINT.md`, and `..._SLICE_3_CHECKPOINT.md`.

Slices 1-3 (schema + repository, versioning-chain behavior, golden cases) are all implemented on `phase9/thesis-object`, merged to `master`. In summary: `HorizonSpec` was resolved and implemented mirroring `ScenarioBranch.horizon_start`/`horizon_end` exactly; `variant_view` was resolved **for this implementation** as a reference to `ResearchSynthesis.disagreements` — this remains the inference recorded in §4/§9 below, not a stronger canonical definition than was actually established (`ENGINE_SPEC.md` itself never defines the term); `for_thesis(thesis_id)` and full `previous_thesis_version_id` chain-resolution behavior are implemented (Slice 2); fork policy (whether two versions may share a predecessor) remains an unresolved, explicitly-flagged policy question, not decided by this work; `evidence_confidence`, `action_urgency`, and `financial_transmission` remain deferred, unimplemented, because no upstream Phase 5-8 producer exists for any of them. `ENGINE_SPEC.md`'s own canonical "Phase 9 — Decision Journal/Counterfactuals" (§0 below) remains separate and unimplemented — nothing in this work addresses it.

**Documents inspected:** `CLAUDE.md`; `docs/ENGINE_SPEC.md` (§6-8, §33.2-33.5, §35-40, §46, §64-65, §73, §77, §81.9, §81.12-81.14, §81.16); `docs/IMPLEMENTATION_PLAN.md` (component inventory, phase-order table, V2.1/V2.2 amendment sections); `docs/target_architecture.md` (component/module table, decision-support framework section); `docs/data_model.md` (§1 four-category tagging rule, §3 immutability rules including the `thesis_versions` freeze rule, §5 horizon-preservation note); `docs/PHASE_8_UNDERWRITING_FORECASTS_CORE_CHECKPOINT.md`; the current source tree (`research/`, `underwriting/`, `forecasts/` packages) directly, to ground every reference this design proposes in a real, already-shipped schema rather than an assumed one.

---

## 0. A naming/numbering conflict, surfaced before anything else

**Finding, not a recommendation to silently resolve:** `docs/ENGINE_SPEC.md` itself (`## Phase 9 — Decision Journal / Counterfactuals`, line 3128) and its own canonical build-order tables (§81.16's phase-placement table, and `docs/IMPLEMENTATION_PLAN.md` §10's explicit numbered sequence: *"Underwriting/Forecasts (8) → Decision Journal/Counterfactuals (9) → Portfolio Risk (10) → Outcome Evaluation (11) → Mispricing Engine (12)..."*) assign the numeral **"Phase 9" to Decision Journal/Counterfactuals** (§42-43, §81.3, §81.13) — not to Thesis assembly. The Thesis Object manager (§39) is not given an explicit phase number anywhere in ENGINE_SPEC's own tables; by pipeline position (`IMPLEMENTATION_PLAN.md` §1's architecture map places `THESIS OBJECT §39` directly after the `Underwriting/Forecasts` spine and before `Decision Discipline §40-41`), it most naturally belongs at the tail of the same build slot as canonical Phase 8, or as an unlabeled bridge slot between canonical Phase 8 and canonical Phase 9.

This session's own prior work — including the just-merged `docs/PHASE_8_UNDERWRITING_FORECASTS_CORE_CHECKPOINT.md`, checked into `master` — has, across many turns, used "Phase 9" informally to mean "whatever phase builds the Thesis object," including in that checkpoint's own closing line. That convention is now the project's *de facto* local numbering, but it genuinely diverges from ENGINE_SPEC's own explicit numbering.

**Resolution proposed here (not silently assumed):** continue using "Phase 9" as this project's established local label for Thesis-object work, since renumbering now would require correcting an already-merged checkpoint and would create more confusion than it resolves — but name it explicitly and consistently as **"Phase 9 (project-local numbering: Thesis Object assembly) — distinct from ENGINE_SPEC.md's own canonical §81.16 'Phase 9 — Decision Journal/Counterfactuals,' which remains unbuilt and unscheduled by this work.** Every document this phase produces states this distinction up front (as this one does) so a future reader is never misled into thinking Decision Journal/Counterfactuals has been addressed. This is a labeling decision, not a methodology change, and does not touch `ENGINE_SPEC.md`.

**Closeout confirmation:** at the close of Slices 1-3, `ENGINE_SPEC.md`'s own canonical "Phase 9 — Decision Journal/Counterfactuals" remains exactly as unbuilt as it was when this document was first written — no counterfactual ledger, opportunity-cost comparator, or executable-time convention was implemented under this work. Decision Discipline (§40-41) and Thesis Watch (§46) were likewise not implemented — see §1's "explicitly out of scope" list, unchanged from the original design.

---

## 1. Phase 9 purpose and scope

**Purpose:** implement the Thesis Object manager (§39) as a purely deterministic **orchestration/aggregation** module — never a new analytical or classification role. Its job is to assemble one versioned, auditable, point-in-time-consistent record per company (per evolving thesis) that references, by id, everything Phase 5-8 already produced, plus the small number of genuinely new fields §39 requires that no earlier phase owns (thesis-level horizon fields, invalidation conditions, entry-reason reference).

**In scope, this phase:**
- `ThesisVersion` schema (the frozen, versioned record) and its repository, with full defense-in-depth referential/PIT re-validation matching every other Phase 1-8 repository.
- Versioning/identity semantics: a stable `thesis_id` across versions, a permanent `thesis_version_id` per version, an explicit `previous_thesis_version_id` chain.
- Reference wiring to already-shipped Phase 2/5/8 artifacts: `ChangeCandidate` (material-change entry point), `ScenarioSet` (Bull/Base/Bear + transitively `CausalAnalysis`), `ResearchSynthesis` (variant_view / preserved disagreements), `ValidatedAsymmetryAssessment` (survival, validation, mispricing, payoff, confirmability, catalyst-alignment — the entire §35.3 output).
- The three explicitly-required thesis-level horizon fields (`docs/data_model.md` §5: "primary thesis horizon, expected catalyst window, expected fundamental realization period") as explicit, caller-asserted (never auto-aggregated) fields.
- `invalidation_conditions` as an explicit, non-empty, falsifier-style field, mirroring the "show your work" pattern already used throughout Phase 5-8.

**Explicitly out of scope, this phase (each is a separate, later component per §39's own field list, IMPLEMENTATION_PLAN.md's component table, and target_architecture.md):**
- `human_decision`/`decision_reason` — Decision Discipline / Human Decision (§40-41), a separate, not-yet-built component.
- `portfolio_cluster`/`shared_assumptions` — Portfolio Risk (§44-45, canonical Phase 10).
- Thesis Watch's trigger/monitoring logic (§46) — detecting "which thesis variable changed" and automatically producing a new version is a separate, later, LLM-assisted component. This phase builds the versioned record structure Thesis Watch will later write to; it does not build the watcher.
- `valuation`/`expected_value` as numeric fields — no canonical EV formula exists anywhere in this codebase, and inventing one now would violate §35's explicit prohibition ("do not mechanically multiply these into one score unless an RFC-supported calibration later demonstrates that the product improves out-of-sample decision quality"). Left unpopulated/absent this phase, not fabricated.
- `evidence_confidence`/`action_urgency` (the other two legs of §35's `EVIDENCE_CONFIDENCE`/`PAYOFF_ASYMMETRY`/`ACTION_URGENCY` triad) — no existing Phase 5-8 producer computes either. See §9 (open questions) below; not invented here.
- Any new LLM/semantic role. Dimension-selection for the classifier (the user's stated Phase 8→9 handoff concern) turns out, on inspection (§5 below), to require no new role at all.

---

## 2. Canonical Thesis object/schema — MVP for this phase

```
ThesisVersion:
  # --- Identity / versioning ---
  thesis_version_id: str                       # permanent, unique per version
  thesis_id: str                                # stable across all versions of the same evolving thesis
  previous_thesis_version_id: Optional[str]     # chain to the version this one supersedes; None for the first

  run_id: str
  methodology_version: str

  company_id: str
  security_id: Optional[str]

  # --- Entry reason (§39's "material_change or mispricing_state") ---
  change_candidate_id: Optional[str]            # set when this thesis originated from Change Discovery (§6/§18-21)
  # mispricing-originated theses have no separate reference field --
  # see §6 below for why, and the one explicit open question this leaves.

  # --- Core references (reference-only; nothing here is copied from upstream) ---
  scenario_set_id: str                          # §36 Bull/Base/Bear -- causal_analysis_id reachable transitively
  research_synthesis_id: Optional[str]          # §33.5 -- variant_view / preserved disagreements, see §6 below
  validated_asymmetry_assessment_id: str        # §35.3 -- survival, validation, mispricing, payoff,
                                                 # confirmability, catalyst-alignment, ALL reachable transitively

  # --- Thesis-level horizon (explicit JUDGMENT, never auto-aggregated -- data_model.md §5) ---
  primary_thesis_horizon: Optional[HorizonSpec]
  expected_catalyst_window: Optional[HorizonSpec]
  expected_fundamental_realization_period: Optional[HorizonSpec]
  thesis_horizon_rationale: Optional[str]       # required non-empty whenever any horizon field above is set

  # --- Falsifiability (explicit JUDGMENT) ---
  invalidation_conditions: tuple[str, ...]      # non-empty -- "what would prove this thesis wrong"

  as_of_time: dt.datetime
  detected_at: dt.datetime
  ingested_at: dt.datetime
  recorded_at: dt.datetime
```

`HorizonSpec` is a small value object (shape resolved and implemented as proposed — see the closeout status on open question #2 in §9) carrying a date range, mirroring `ScenarioBranch.horizon_start`/`horizon_end`'s own shape rather than inventing a new convention.

**Deliberately absent from this schema, and why:**

| §39 field | Disposition |
|---|---|
| `material_change` | Represented by `change_candidate_id` (Optional) rather than a duplicated copy of `ChangeCandidate`'s own fields. |
| `mispricing_state` | Not a separate field — reachable transitively via `validated_asymmetry_assessment_id` → its own `mispricing_state`. See §6. |
| `causal_chain` | Not a separate field — reachable via `scenario_set_id` → `ScenarioSet.causal_analysis_id` → `CausalAnalysis.possible_causes`/`preferred_cause_id`. See §6. |
| `variant_view` | Represented by `research_synthesis_id` → `ResearchSynthesis.disagreements`. See §6 (this is the one reference whose exact target is a genuine open question, not a confirmed one). |
| `reverse_implied_expectations`, `market_expectations` | Reachable via `scenario_set_id` → `expectations_interpretation_id` (Optional on `ScenarioSet`) → the real `ExpectationsGap`/`ExpectationsInterpretation`. |
| `reference_class`, `inside_view`, `outside_view` | Reachable via `scenario_set_id` → `reference_class_selection_result_id`/`inside_outside_comparison_id` (both Optional on `ScenarioSet`). |
| `financial_transmission` | No existing Phase 5-8 producer. Not invented here — flagged in §9. |
| `bull_case`, `base_case`, `bear_case` | Reachable via `scenario_set_id` → `ScenarioSet.branches`. |
| `forecasts`, `expectation_calendar` | Reachable via `scenario_set_id` (both `ForecastRepository.for_scenario_set()`/`ExpectationCalendarRepository.for_scenario_set()` already query by it) — and, more precisely, via `validated_asymmetry_assessment_id` → `contributing_forecast_ids`/`contributing_expected_event_ids`, which already record exactly which ones were actually used for confirmability. |
| `catalysts` | Reachable via `validated_asymmetry_assessment_id` → `catalyst_alignment_state` (and, transitively, the referenced `SurvivalFinancialFacts.catalyst_subject_id`). |
| `invalidation_conditions` | Kept as a genuine new field (see schema above) — nothing upstream owns "what would prove this wrong" at the thesis level. |
| `valuation`, `expected_value` | Not built — see §1 above. |
| `survival_status`, `survival_assessment`, `validation_evidence`, `validation_components`, `validator_independence`, `validated_asymmetry_class` | ALL reachable transitively via `validated_asymmetry_assessment_id` — none duplicated. |
| `evidence_confidence`, `payoff_asymmetry`, `action_urgency` | `payoff_asymmetry` reachable via `validated_asymmetry_assessment_id` → `payoff_state`; `evidence_confidence`/`action_urgency` have no producer — flagged in §9. |
| `major_unknowns`, `strongest_counterargument` | Plausibly reachable via `research_synthesis_id` → `ResearchSynthesis.unknowns`/`disagreements`, but see the same open question as `variant_view`. |
| `portfolio_cluster`, `shared_assumptions` | Out of scope (§1). |
| `human_decision`, `decision_reason` | Out of scope (§1). |
| `methodology_version` | Present in the MVP schema above. |

The MVP schema is deliberately much shorter than §39's full field list. Every field not listed above is reachable by following one or two id references — exactly the "reference, never duplicate" discipline every Phase 5-8 object already follows, extended one more hop.

---

## 3. Versioning / identity semantics

- **`thesis_id`** is the stable logical thread. Nothing about it is inferred or computed — it is caller-asserted at the creation of the first version and copied forward by whatever process creates each subsequent version (Thesis Watch, later, or a human today).
- **`thesis_version_id`** is permanent and unique per version, exactly like every other id in this codebase — never reused, never mutated.
- **`previous_thesis_version_id`** is `None` for a thesis's first version, and a real, existing `thesis_version_id` sharing the same `thesis_id` for every subsequent one. The repository re-validates: the referenced prior version exists, shares `thesis_id`, shares `company_id`/`security_id` (Optional-tolerant match, matching every other cross-reference check in this codebase), and point-in-time-precedes the new version (`require_dependent_not_before_dependency`).
- **Freeze semantics.** Per `docs/data_model.md` line 141 ("frozen once used for a decision... the prior version's content is never edited"), and consistent with the universal convention already established across every Phase 1-8 record: `ThesisVersion` is immutable from construction, exactly like everything else in this codebase — there is no separate "draft, then frozen" mutable state to build. What "frozen after decision" adds, once Decision Discipline exists, is a *version-chain* integrity guarantee (a decided-upon version's position in history must never be retroactively reinterpreted), not a field-mutability guarantee this phase needs to newly enforce. This phase's own repository enforces ordinary append-only immutability; a future Decision Discipline phase may add its own chain-integrity check once `human_decision` exists to check against.
- **Multiple theses per company.** Nothing in this phase assumes exactly one live `thesis_id` per `company_id` — the schema supports multiple independent, concurrently-open theses for the same company (e.g., two genuinely distinct causal stories under separate research), though nothing here builds machinery to reconcile or compare them; that is left to whatever later process needs it.

---

## 4. `causal_chain` and `variant_view` representation

- **`causal_chain`**: not a new field. `ScenarioSet.causal_analysis_id` (required on every `ScenarioSet`) already resolves to the real `CausalAnalysis`, whose `possible_causes`/`preferred_cause_id`/`preferred_explanation_rationale` fields already ARE the causal chain, per §33.2/§26-27. `ThesisVersion.scenario_set_id` is the one hop needed.
- **`variant_view`**: the best-grounded candidate, based on direct inspection of the schema, is `ResearchSynthesis.disagreements` (`tuple[SynthesisDisagreement, ...]`) — each one "a preserved, unresolved tension between the original causal reasoning and an adversarial attack on it" (verbatim from `synthesis.py`'s own docstring), which is exactly what "an alternative view kept visible, never forced to consensus" means. `ThesisVersion.research_synthesis_id` (Optional, since not every thesis will have run the full Research Synthesizer) is the reference.
- **This is an inference, not a confirmed definition** — `variant_view` appears nowhere in `ENGINE_SPEC.md` except its bare listing in §39's field block; it is never defined, glossed, or cross-referenced anywhere else in any canonical doc. The `SynthesisDisagreement` reading is the most textually and architecturally consistent candidate found, but it should be treated as a proposed interpretation pending confirmation, not a settled fact — see §9.

---

## 5. How Thesis produces `required_validation_dimensions` — resolved, and simpler than expected

**Key finding: Thesis does not need to build any new dimension-selection logic at all.** `ValidatedAsymmetryAssessment` (Phase 8) already has `required_validation_dimensions: frozenset[ValidationDimension]` and `validation_dimension_rationale: str` as its own stored, caller-supplied fields (`forecasts/validated_asymmetry.py`). The Phase 8→9 "handoff" the user describes is a **process-ordering** fact, not a missing schema: whoever constructs the `ValidatedAsymmetryAssessment` a given `ThesisVersion` will reference must already have supplied `required_validation_dimensions`/`validation_dimension_rationale` to it — that already happened, by construction, before `ThesisVersion` can even be assembled (its `validated_asymmetry_assessment_id` must resolve to a real, already-persisted record).

`ThesisVersion` therefore does **not** duplicate `required_validation_dimensions`/`validation_dimension_rationale` as its own fields. It references `validated_asymmetry_assessment_id`, and any consumer who needs to know which dimensions were required, and why, follows that one reference — exactly the same "reference, never duplicate" discipline applied to `causal_chain`.

**Who actually asserts the value, and how "never default/infer/select-strongest" is enforced:** unchanged from the Phase 8 RFC's own resolution (Revision 5, §3.5) — a human analyst (or, eventually, whatever process replaces this step) supplies `required_validation_dimensions` directly when constructing the `ValidatedAsymmetryAssessment`, grounded in the same `CausalAnalysis`/`ScenarioSet` this `ThesisVersion` also references. `classify_validated_asymmetry`'s own `MALFORMED_REQUIRED_VALIDATION_DIMENSIONS` refusal (empty, or containing `FINANCING_CAPITAL`) already exists as the mechanical guard against a missing or degenerate value; nothing new is needed to satisfy "never default." "Never select whichever dimension happens to look strongest" is a discipline on the *human/process* supplying the value, not something a deterministic Thesis-assembly module could check computationally without re-introducing exactly the inference-from-evidence this instruction forbids — this remains a process/governance expectation on whoever calls the classifier, stated explicitly in the RFC's own rationale field requirement (`validation_dimension_rationale` must be non-empty and is expected to be reviewable), not a new runtime check this phase invents.

**No new LLM role is introduced.** This matches `target_architecture.md`'s own labeling of "Thesis Object manager | §39 | module | Det" — a purely deterministic assembly module.

---

## 6. What evidence/rationale is required for validation-dimension selection

Unchanged from the Phase 8 RFC: `validation_dimension_rationale` must be a non-empty string, already enforced by `ValidatedAsymmetryAssessment`'s own construction invariants. Phase 9 adds no additional evidence requirement on top of this — it inherits whatever was already required to construct the referenced `ValidatedAsymmetryAssessment` in the first place. If Phase 9 review later decides this rationale needs a stronger, more structured form (e.g., required citation of specific `CausalEdge`/`PossibleCause` ids that the rationale is "about"), that would be its own methodology change against the already-approved, already-implemented `ValidatedAsymmetryAssessment` schema — not something to retrofit silently here.

---

## 7. How Thesis references Phase 5-8 outputs without duplicating them

Every reference is an id, cross-validated by the repository (existence, `company_id` exact match, `security_id` Optional-tolerant match, point-in-time ordering via `require_dependent_not_before_dependency`) — exactly the pattern every Phase 5-8 repository already uses. Two cross-consistency checks are new, because `ThesisVersion` is the first object to reference two artifacts that themselves reference a common third artifact:

- **`scenario_set_id` vs. `validated_asymmetry_assessment_id`'s own transitive scenario set.** `ValidatedAsymmetryAssessment` doesn't store `scenario_set_id` directly, but its `payoff_assessment_id` resolves to a `PayoffAssessment` whose own `scenario_set_id` must equal `ThesisVersion.scenario_set_id` — otherwise `ThesisVersion` would be referencing two artifacts about *different* scenario sets, silently. The repository must check this explicitly.
- **`research_synthesis_id`'s own `causal_analysis_id` vs. `scenario_set_id`'s own `causal_analysis_id`.** If both are present, they must agree, for the same reason.

`docs/data_model.md`'s own component table (line 199) describes `scenario_sets` as "append-only per thesis version" — worth flagging as a genuine, minor documentation/implementation tension: the already-shipped `ScenarioSet` (Phase 8) carries no `thesis_version_id` field at all (it couldn't, since `Thesis` didn't exist yet), so the *reference direction* implemented here is `ThesisVersion → ScenarioSet`, not `ScenarioSet → ThesisVersion`. This is the correct, minimal-disruption resolution — retrofitting a new field onto an already-shipped, already-tested Phase 8 object would be a needless backward-incompatible change — and it satisfies the same intent (a scenario set becomes "in scope" for a thesis via that thesis's own reference to it; multiple thesis versions may reference the same scenario set unchanged, or a new one, exactly matching "append-only" from the thesis side).

---

## 8. How multiple scenario horizons / forecasts / expected events compose

No new composition logic is needed. This was fully solved by Phase 8's own design:

- **Per-branch horizons**: each `ScenarioBranch` already carries its own optional `horizon_start`/`horizon_end` (§81.13) — three independent horizons per `ScenarioSet`, never forced into one.
- **Multiple forecasts at multiple horizons**: `Forecast.target_date`/`horizon_days` are already per-record, and Phase 8's own golden-case test proves three forecasts at 30/90/180-day horizons coexist under one `scenario_set_id` without averaging or collapsing.
- **Multiple expected events**: same pattern via `ExpectedEvent`/`ExpectationCalendarRepository.for_scenario_set()`.
- **Which ones were actually used for confirmability**: already recorded, per classification attempt, on `ValidatedAsymmetryAssessment.contributing_forecast_ids`/`contributing_expected_event_ids` (Phase 8, `resolve_confirmability`'s own output). `ThesisVersion` inherits this transitively via `validated_asymmetry_assessment_id` — it does not need its own list of forecast/event ids.
- **Across thesis versions over time**: each new `thesis_version_id` (via Thesis Watch, later) independently references whichever `scenario_set_id` is current at that time — unchanged or re-built. Nothing about this phase's schema needs to change to support that; it already falls out of "each version is an independent, immutable record."

The three genuinely new thesis-level horizon fields (`primary_thesis_horizon`/`expected_catalyst_window`/`expected_fundamental_realization_period`, required by `docs/data_model.md` §5) are explicit, caller-asserted summaries **on top of** this granular data — never a computed aggregate. See open question in §9 for their exact representation.

---

## 9. Unresolved methodology questions (flagged, not resolved here) — closeout status added

1. **`variant_view`'s exact source is inferred, not confirmed.** Proposed: `ResearchSynthesis.disagreements`. Plausible alternative readings exist (e.g., `CausalAnalysis.possible_causes` minus the preferred one; `AdversarialAssessment`'s own challenges directly). Needs explicit confirmation before this reference is finalized in code.
   **Closeout status: implemented as proposed** (`ThesisVersion.research_synthesis_id` → `ResearchSynthesis.disagreements`, Slice 1). This is the choice made *for this implementation*, not a stronger canonical definition than was ever established — `ENGINE_SPEC.md` still never defines `variant_view` anywhere, and the alternative readings above were never formally ruled out, only not adopted.
2. **`HorizonSpec`'s exact shape.** Should the three thesis-level horizon fields be a single date, a `(start, end)` range (mirroring `ScenarioBranch`), or something with its own precision/uncertainty envelope (mirroring `docs/data_model.md` §81.4's availability-envelope pattern)? Not decided here — proposed as the smallest option (mirroring `ScenarioBranch.horizon_start`/`horizon_end`) pending confirmation.
   **Closeout status: implemented as proposed** — `HorizonSpec(start, end)`, both independently `Optional[dt.datetime]`, ordering checked only when both are present, identical to `ScenarioBranch.horizon_start`/`horizon_end` (Slice 1).
3. **`evidence_confidence`/`action_urgency`**: no existing Phase 5-8 producer computes either. Building them now would mean inventing new, un-reviewed rating methodology mid-checkpoint — explicitly the kind of unilateral methodology invention CLAUDE.md forbids. Proposed: leave both out of the MVP schema entirely (not even as unpopulated `Optional` fields) until a dedicated design pass defines what they mean and how they're produced, exactly as Phase 8 deferred `PayoffAssessment`/`ConfirmabilityState` behind their own RFC before building them.
   **Closeout status: still deferred, unimplemented.** No producer was built or invented across Slices 1-3; both fields remain absent from `ThesisVersion`'s schema entirely.
4. **`financial_transmission`**: same disposition as #3 — no existing producer, not invented here.
   **Closeout status: still deferred, unimplemented**, for the same reason.
5. **The `material_change` vs. `mispricing_state` "OR" semantics.** Is a `change_candidate_id` reference (when present) meant to be *mutually exclusive* with a mispricing-driven entry (i.e., can a thesis ever have both a real `ChangeCandidate` AND have been independently mispricing-motivated), or is this genuinely an inclusive "at least one, possibly both" case? Proposed here (not confirmed): treat `change_candidate_id` as `Optional`, non-exclusive — a thesis with no `ChangeCandidate` reference is implicitly mispricing-motivated (mispricing context is always available transitively via `scenario_set_id`'s own optional `expectations_interpretation_id`), but nothing this phase builds enforces "exactly one of the two."
   **Closeout status: implemented as proposed, never separately reconfirmed.** `change_candidate_id` shipped as `Optional`, non-exclusive, with no mutual-exclusivity check anywhere in `InMemoryThesisVersionRepository`. This was carried through Slices 1-3 without objection but was never itself the subject of an explicit confirmation question — it stands on the same footing as when it was first proposed here.
6. **Multiple concurrent `thesis_id`s per company** (§3) — left unconstrained. Should a repository-level uniqueness rule eventually apply ("at most one open, undecided thesis per company/security at a time")? Not decided; deferred to whenever Decision Discipline needs to reason about "the" current thesis for a position.
   **Closeout status: still unconstrained, unresolved** — no uniqueness rule was added. Closely related to the **fork-policy question** raised during Slice 2 (whether two `ThesisVersion`s may share the same `previous_thesis_version_id`): that, too, was left explicitly unresolved and unenforced (a dedicated passing test, `test_two_versions_may_share_the_same_previous_version`, proves forking is not rejected) — see `docs/PHASE_9_THESIS_OBJECT_SLICE_2_CHECKPOINT.md` §5. Neither "one open thesis per company" nor "no forking a version chain" is implemented; both remain open for whichever future phase (most plausibly Decision Discipline or Thesis Watch) actually needs an answer.
7. **Whether `ThesisVersionRepository` needs a `for_thesis(thesis_id)` accessor now** (to walk a version chain) in addition to `get(thesis_version_id)`/`for_company(company_id)` — proposed yes, mirroring every other Phase 8 repository's `for_scenario_set`/`for_company`-style accessor, but not yet finalized.
   **Closeout status: implemented** (Slice 2) — returns every version sharing a `thesis_id`, sorted by `as_of_time`; not a "current version"/"head" resolution.

None of these blocked a coherent MVP implementation slice (§10) — each had a proposed, minimal, non-presumptuous default that kept the door open rather than closing it via an invented answer. Items 1 and 2 were the two that most directly affected the exact field shapes in §2's schema and were confirmed (via the proposed defaults) before that code was written, per the Slice 1 kickoff instruction.

---

## 10. Whether Thesis performs orchestration only, or introduces new methodology

**Orchestration only**, confirmed by this design: every field in the MVP schema (§2) is either (a) a plain reference to an already-shipped Phase 2/5/8 artifact, (b) a versioning/identity field with no analytical content, or (c) one of the two genuinely new field groups (thesis-level horizons, invalidation conditions) — both of which are explicit, caller-asserted judgment fields, never a computed/inferred aggregation. No new classification, no new scoring, no new LLM role, no new epistemic state. This matches `target_architecture.md`'s own "Det" labeling for the Thesis Object manager exactly.

---

## 11. Invariants and repository boundaries

- `ThesisVersion` is immutable from construction (frozen dataclass), matching every other Phase 1-8 record.
- `ThesisVersionRepository.add()` independently re-validates every local invariant, then independently re-verifies: `scenario_set_id` exists and company/security match; `validated_asymmetry_assessment_id` exists, company/security match, AND its transitive scenario set (via `PayoffAssessment.scenario_set_id`) equals `scenario_set_id` (§7); `research_synthesis_id` (if present) exists, company/security match, and its transitive `causal_analysis_id` (if both present) equals `scenario_set_id`'s own `causal_analysis_id`; `change_candidate_id` (if present) exists and company/security match; `previous_thesis_version_id` (if present) exists, shares `thesis_id`, company/security match, and point-in-time-precedes this version. Every reference gets a `require_dependent_not_before_dependency` check.
- `invalidation_conditions` must be non-empty (mirrors the "must cite/state something" discipline used throughout Phase 5-8).
- `thesis_horizon_rationale` must be non-empty whenever any of the three horizon fields is populated (mirrors `PayoffAssessment.rationale`'s unconditional requirement, scoped here to only when there's something to explain).
- `ThesisVersion` is `underwriting`/`forecasts`/`research`-agnostic in the phase-layering sense: it is the first module allowed to import from all of `research.*`, `underwriting.*`, and `forecasts.*` at once (mirroring `forecasts/validated_asymmetry.py`'s own precedent as "the one module that integrates across all three").

## 12. PIT / provenance requirements

Unchanged from every prior phase: `as_of_time`/`detected_at`/`ingested_at`/`recorded_at`, all timezone-aware, all independently validated. Every cross-reference uses the same `require_dependent_not_before_dependency` (both the `as_of_time`/`publicly_available_at`-equivalent dimension and the `recorded_at` dimension) established since Phase 1 and reused, unmodified, through every Phase 5-8 repository. No new PIT concept is introduced. (The one PIT-adjacent audit finding from Phase 8's own closeout — that a "historical cutoff" check must use both temporal dimensions, not one — is already fully absorbed into the existing helper function; Thesis reuses it, it does not need to rediscover it.)

## 13. Test strategy

Mirrors Phase 8's own layered approach:
1. **Schema/construction invariant tests** — every `ThesisVersion` field's own local invariants (non-empty ids, non-empty `invalidation_conditions`, `thesis_horizon_rationale` conditionally required, timezone-aware timestamps).
2. **Referential-integrity tests** — each of the cross-consistency checks in §11, including the two novel ones (§7): a `ThesisVersion` whose `scenario_set_id` disagrees with its `validated_asymmetry_assessment_id`'s transitive scenario set must be rejected; same for the `research_synthesis_id`/`causal_analysis_id` pair.
3. **Versioning-chain tests** — `previous_thesis_version_id` resolution, `thesis_id` continuity, PIT ordering across the chain, rejection of a chain reference to a different `thesis_id`.
4. **Repository tampering tests** — matching every other Phase 1-8 repository's `object.__setattr__`-after-construction regression pattern.
5. **Golden-case tests** — a full, real object graph (real `ChangeCandidate` or omitted, real `ScenarioSet`, real `ResearchSynthesis`, real `ValidatedAsymmetryAssessment` reused directly from the Phase 8 fixtures already built in `tests/forecasts/fixtures_validated_asymmetry.py`) proving one coherent `ThesisVersion` assembles end-to-end, plus a two-version chain proving `previous_thesis_version_id` composition.
6. No new golden-case category is needed for `UNKNOWN`/`UNDERIDENTIFIED` propagation specifically — §8 already established Thesis introduces no new logic here; existing Phase 8 tests already cover every refusal/UNKNOWN path at the `ValidatedAsymmetryAssessment` level, and Thesis's own tests only need to prove the reference survives (a `ThesisVersion` referencing a REFUSED `ValidatedAsymmetryAssessment` constructs and persists normally).

## 14. Implementation slices — all complete

1. **Slice 1 — schema + repository. IMPLEMENTED.** `ThesisVersion`, `ThesisVersionRepository`/`InMemoryThesisVersionRepository`, all invariants from §11, construction + referential-integrity + tampering tests. See `docs/PHASE_9_THESIS_OBJECT_SLICE_1_CHECKPOINT.md`.
2. **Slice 2 — versioning chain. IMPLEMENTED.** `previous_thesis_version_id` resolution (existence, `thesis_id` continuity, company/security match, PIT ordering), chain tests, `for_thesis(thesis_id)`. See `docs/PHASE_9_THESIS_OBJECT_SLICE_2_CHECKPOINT.md`, including its own §5 note on the unresolved fork-policy question.
3. **Slice 3 — golden cases. IMPLEMENTED.** End-to-end assembly reusing real Phase 8 fixtures (a full four-reference object graph, a real two-version chain, and a real REFUSAL `ValidatedAsymmetryAssessment` proven to pass through unreinterpreted). See `docs/PHASE_9_THESIS_OBJECT_SLICE_3_CHECKPOINT.md`.
4. **Checkpoint.** Reported after each slice, matching the discipline every prior phase in this codebase has followed; this document's own closeout status (§0 and this section) is the final report for the design as a whole.

Final full suite at closeout: 1162/1162 passing. `docs/ENGINE_SPEC.md` was not modified at any point across the design or any of the three slices.

## 15. Was Phase 9 sufficiently specified to begin implementation? — Yes, confirmed by the outcome

The two confirmations flagged as blocking (open questions #1 and #2 in §9) were resolved using the proposed defaults before Slice 1 began, per explicit instruction: `variant_view` → `ResearchSynthesis.disagreements`; `HorizonSpec` → mirrors `ScenarioBranch.horizon_start`/`horizon_end`. Every other open question (#3-7) used its proposed, non-blocking default and none required revisiting once implementation was under way — no methodology invention was needed at any point, and no golden case in Slice 3 exposed an implementation inconsistency requiring a design change. Thesis remained orchestration-only throughout, exactly as designed here.
