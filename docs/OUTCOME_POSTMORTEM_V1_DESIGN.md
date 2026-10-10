# Outcome / Postmortem V1 — Design

**Status:** Design only. No production code, no methodology change, no canonical-doc edit. Per `docs/OPERATIONAL_V1_COMPLETION_REVIEW.md` Part 10, this is Gap 3 (highest-priority `MUST_BUILD_BEFORE_V1` item) — the minimal Outcome & Learning capability, per `docs/ENGINE_SPEC.md` §56, §33.6, and the `methodology_v2.4` six-domain classification (§82.1), where Outcome & Learning is confirmed unbuilt except one non-operational partial exception (`research_timing.rejected_idea_audit`, §4098).

**Implementation status (reconciled 2026-10-08, S0a):** implemented in `src/investment_engine/outcomes/` (`DecisionOutcome`, `PostmortemAssessment`; commit `b0f140d`), merged to `master` in `ba49915` (2026-09-25). Recorded as Gap 3, closed, in `docs/OPERATIONAL_V1_FREEZE.md`. The status sentence above is preserved unchanged as this document's state when it was written.

---

## 0. Category separation (binding throughout this document)

Five categories, never conflated, matching `docs/data_model.md` §1's FACT/DERIVED/INFERENCE/JUDGMENT axis plus CLAUDE.md's own separation requirement:

| Category | What it is | Where it lives below |
|---|---|---|
| **FACT / OUTCOME** | What actually, verifiably happened in the world by a given horizon — price moved, a `Forecast`/`ExpectedEvent` resolved a certain way, a later `ThesisVersion` does or doesn't exist. Never a judgment about whether this was good. | `DecisionOutcome` (§3) |
| **JUDGMENT (outcome quality / process quality / thesis-forecast accuracy)** | A human's (or human-owned, LLM-assisted) categorical assessment of the FACTs above. Never derived by formula from the FACTs. | `PostmortemAssessment` (§6) |
| **DECISION QUALITY (process quality)** | Specifically: was the reasoning defensible *using only information available at decision time*. Independent of whether the outcome was favorable. | `PostmortemAssessment.process_quality` (§6/§7) |
| **CAUSAL ATTRIBUTION** | Whether the observed outcome can actually be traced to the thesis mechanism, vs. an unrelated cause. A status, never a computed skill/luck split. | `PostmortemAssessment.attribution_status` (§9) |
| **LEARNING / METHODOLOGY CHANGE** | A human deciding, from a body of postmortems, to open a Method Change RFC (`docs/ENGINE_SPEC.md` §64-65, already the existing governance mechanism). Not built here — see §13, Non-Goals. | Out of scope |

No field introduced below is allowed to blend two of these rows. In particular: `DecisionOutcome` contains **zero** judgment fields (no "was this good" flag), and `PostmortemAssessment` contains **zero** raw market/forecast data (everything it needs is read by reference from `DecisionOutcome`).

---

## 1. Inspection of existing implementation (what this design must not duplicate)

Direct `Read` of the following (not summaries) grounds every decision below:

- **`HumanDecision`** (`decision/human_decision.py`): the atomic JUDGMENT-tier capital decision. Fields include `decision_id`, `previous_decision_id`, `run_id`, `methodology_version`, `company_id`, `security_id`, `current_thesis_version_id`, `previous_thesis_version_id`, `decision_action` (closed 8-enum), `decision_reason`, `decision_rule_invoked`, `expected_value_old/new`/`portfolio_impact` (hard-enforced `None`), `execution_context: DecisionExecutionContext` (only `decision_timestamp` required; everything else honestly `Optional`/`None` — no execution-price methodology exists), and the four-field FACT timing envelope `as_of_time`/`detected_at`/`ingested_at`/`recorded_at`. No mutable status field anywhere. This is the correct, and only, anchor for an outcome record — see §2.
- **`ThesisVersion`** (`thesis/thesis_version.py`): the frozen, point-in-time thesis assembly a `HumanDecision` reviews. References `scenario_set_id`, `validated_asymmetry_assessment_id`, optional `research_synthesis_id`/`change_candidate_id`, carries `invalidation_conditions` (required non-empty) and optional `HorizonSpec` fields. Chained via `previous_thesis_version_id`; `for_thesis(thesis_id)` returns every version, with **no "current/head" concept** — nothing in this codebase decides which version is authoritative. This confirms Q12's constraint: Outcome/Postmortem must not invent a head-resolution policy either.
- **`ThesisVersionComparison`** (`decision/thesis_comparison.py`): the existing precedent for "assemble a deterministic diff over references, never copy narrative." Directly informs how `DecisionOutcome` should read `PriceObservation`/`Forecast`/`ExpectedEvent` by reference rather than duplicating their content.
- **`DecisionCounterfactual`** (`counterfactuals/ledger.py`): Slice 1 schema+repo only. One row per alternative path (many rows may share one `decision_id`); its own `execution_context.decision_timestamp` is pinned to the real decision's. Its docstring explicitly defers 30/90/180d outcome-tracking as "a separate, genuinely blocked concern" pending exact execution/trading-cost assumptions — this design does **not** resolve that blocker (see §10); it only defines how a Postmortem may *reference* a frozen counterfactual path.
- **`PortfolioSnapshot`/`Position`** (`portfolio/snapshot.py`): FACT-tier only. `Position` never references `HumanDecision` at all — confirmed, standing gap (Operational V1 review's Gap 2). This design does not touch it; see §10.
- **`Forecast`** (`forecasts/ledger.py`): immutable, `actual_outcome`/`status`/`brier_score` are `Optional` fields that exist on the *same* frozen record and can only be populated at construction time by "an external, out-of-band caller" — there is no in-place resolution mechanism, and none is built here. `subject_kind`/`subject_id` are an opaque reference pair, not wired to `HumanDecision`/`ThesisVersion` today.
- **`ExpectedEvent`/`EventResolutionStatus`** (`forecasts/calendar.py`): closed 4-value enum (`OCCURRED`/`DELAYED`/`FAILED_TO_OCCUR`/`UNKNOWN`, §38 verbatim). A resolution is a **new**, independent `ExpectedEvent` record, never a mutation — direct precedent reused below.
- **`ThesisWatchEvaluation`** (`thesis_watch/evaluation.py`): a terminal, immutable record of "should this thesis be re-evaluated." No code constructs a new `ThesisVersion` from it — confirmed via grep. Deliberately has **no** `as_of_time`/`publicly_available_at`, only `recorded_at`, because it "describes an internal deterministic computation over already-recorded internal objects, not a new fact about the world." Its `add()` also establishes the exact precedent this design reuses twice: **composite natural-key uniqueness** (`(thesis_version_id, signal_type, signal_id)`) enforced at the repository, not the dataclass.
- **`MethodologyVersion`** (`methodology/versions.py`): confirms the `recorded_at`-only timing convention for a record that is a pure computation over already-stored objects, and confirms `methodology_version` is always carried as an opaque string field, never a governed reference object.
- **`PriceObservation`/`InMemoryPriceObservationRepository`** (`repricing/prices.py`): the real FACT-tier price record — `security_id`, `trading_date`, `close_price`, `adjustment_basis`, full PIT envelope, `research_as_of(security_id, as_of)`/`operational_replay_as_of(security_id, as_of)` accessors. `RepricingEngine` (`repricing/repricing_engine.py`) already contains day-price resolution with tolerance (`_resolve_day_price`, `_resolve_price_within_tolerance`) and excess-return computation (`_excess_return`), built for event-repricing/long-term-rerating (mispricing) evaluation — a related but distinct purpose. This design references `PriceObservation` by id and does not duplicate its resolution logic; whether a future implementation slice calls into `RepricingEngine` directly or writes a narrower helper is left to that slice (see §14) — not decided here, to avoid inventing return-computation methodology under the guise of a schema design.
- **`point_in_time/temporal.py`**: `require_timezone_aware`, `require_dependent_not_before_dependency` (the standard dependency-edge check every repository in this codebase reuses), `validate_temporal_fields`, `AsOfMode`/`resolve_current_per_key`. All reused verbatim below; nothing new is invented.
- **`open_world_discovery/evaluation.py`**: `JudgmentValue` (`TRUE`/`FALSE`/`NOT_EVALUABLE`, "never coerced... `NOT_EVALUABLE` is a genuine, preserved outcome") and `ImmediateQualityJudgment` (a JUDGMENT-category record: `judgment_id`, `dimension`, `value`, `rationale: Optional[str]`, `recorded_at`) are the direct precedent for how `PostmortemAssessment` structures a categorical-judgment-plus-rationale field. Reused directly for `process_quality` below (§6).
- **`docs/ENGINE_SPEC.md` §56.1-56.6** (canonical Outcome Evaluation taxonomy): six named outcome dimensions — Fundamental (§56.1), Forecast (§56.2), Expectations (§56.3), Market (§56.4: `absolute_return`/`market_relative_return`/`sector_relative_return`/`max_drawdown`/`max_favorable_excursion`), Counterfactual (§56.5), Process (§56.6: "Based only on information available at decision time: Was the reasoning defensible?"). **§33.6 Postmortem Analyst**: examines "original evidence, original forecast, new evidence, actual outcome, decision process, counterfactual" and explicitly "does not judge merely from price outcome" — the canonical statement of the FACT/JUDGMENT split this design implements.
- **`docs/data_model.md`** persistent-state table: `outcome_snapshots` is tagged **DERIVED**, PIT anchor `effective_at (30/90/180d horizon), publicly_available_at`, append-only, §56. `postmortems` is tagged **INFERENCE**, PIT anchor `(recorded_at only)`, append-only, §33.6. These two lines, read directly, **independently confirm** the two-tier timing design in §4/§8 below before this document derived it from first principles.
- **`docs/OPERATIONAL_V1_COMPLETION_REVIEW.md`**: names this as Gap 3, highest priority of the three `MUST_BUILD_BEFORE_V1` items, structurally independent of Gap 1 (Discovery→Research bridge) and Gap 2 (Decision↔Portfolio linkage).

---

## 2. Q1 — Outcome unit

**Unit: `(decision_id, horizon_label)`, not `HumanDecision` alone, and not `ThesisVersion`.**

`HumanDecision` alone is too coarse: §56/`data_model.md`'s own "tracked at 30/90/180d" language (verbatim on `decision_counterfactuals`, and `outcome_snapshots`' own `effective_at (30/90/180d horizon)` PIT anchor) requires several genuinely independent evaluation points per decision, not one. `ThesisVersion` is too indirect: a `ThesisVersion` has no notion of "was capital committed," and Principle 6 explicitly frames the outcome question around *decisions*, not merely theses. `HumanDecision` already carries a `current_thesis_version_id`, so the thesis is reachable transitively one hop away — no need to make it the anchor itself.

This mirrors `DecisionCounterfactual`'s own already-accepted cardinality correction: "one atomic counterfactual path, not the entire set." The same reasoning applies here: one `DecisionOutcome` per (decision, horizon), not one bloated record covering all horizons at once.

---

## 3. Q2 — Multiple horizons

Yes. `OutcomeHorizon` is a **closed** enum — `HORIZON_30D` / `HORIZON_90D` / `HORIZON_180D` — because, exactly like `DecisionAction`/`EventResolutionStatus`, the canonical spec gives this precise, exhaustive, verbatim vocabulary with no caveat that it is illustrative ("Track: 30d / 90d / 180d", §42 and confirmed again at `outcome_snapshots`' own `effective_at (30/90/180d horizon)` in `data_model.md`).

A repository-enforced **composite natural key** `(decision_id, horizon_label)` — the identical pattern `ThesisWatchEvaluationRepository` already uses for `(thesis_version_id, signal_type, signal_id)` — guarantees a 90-day evaluation is a *different row* from a 30-day one and can never overwrite it. Each `DecisionOutcome` is independently permanent, append-only, and immutable, matching every other Phase 1-9 record.

---

## 4. Q3 — Minimum factual Outcome record

`DecisionOutcome` (schema in §5) holds only FACT/DERIVED-by-reference content:

- **Market outcome (§56.4):** `entry_price_observation_id`/`horizon_price_observation_id` — references into the real `PriceObservationRepository`, honestly `None` when no observation exists at that date (never fabricated). `absolute_return`/`market_relative_return` are `Optional[float]`, populated only when both referenced observations exist; `benchmark_security_id` names which series `market_relative_return` was computed against, itself `Optional`.
- **Forecast outcome (§56.2) / Fundamental & Expectations outcome inputs (§56.1/§56.3):** `referenced_forecast_ids: tuple[str, ...]` and `referenced_expected_event_ids: tuple[str, ...]` — explicit, caller-supplied lists of already-real `Forecast`/`ExpectedEvent` records judged relevant to this decision at this horizon. This is a deliberate, honest limitation: `Forecast.subject_kind`/`subject_id` is an opaque reference not wired to `decision_id`/`thesis_version_id` today, so there is no automatic discovery query to write without guessing at that wiring. A caller names the relevant ids explicitly; nothing here invents an auto-linking heuristic.
- **Thesis state (§56.1/§56.3, Q12):** `later_thesis_version_id: Optional[str]` — a pure FACT observation of whether a later `ThesisVersion` sharing the same `thesis_id` already exists as of the evaluation point, never a claim about whether a re-thesis *should* have happened.
- **Decision/execution honesty:** no field here assumes `HumanDecision.execution_context.evaluation_entry_price`/`reference_execution_price` were ever populated (they are `Optional` and unpopulated in every real construction path today). `entry_price_observation_id` is sourced independently from the real `PriceObservationRepository`, not derived from `execution_context`.

Nothing here is a judgment. `DecisionOutcome` never contains a "good/bad" field, a score, or a category — that is exclusively `PostmortemAssessment`'s job.

---

## 5. `DecisionOutcome` schema (Q15)

```python
class OutcomeHorizon(Enum):
    HORIZON_30D = "HORIZON_30D"
    HORIZON_90D = "HORIZON_90D"
    HORIZON_180D = "HORIZON_180D"

NOMINAL_HORIZON_DAYS = {
    OutcomeHorizon.HORIZON_30D: 30,
    OutcomeHorizon.HORIZON_90D: 90,
    OutcomeHorizon.HORIZON_180D: 180,
}

@dataclass(frozen=True)
class DecisionOutcome:
    outcome_id: str
    decision_id: str                                   # -> HumanDecision (thesis reachable transitively)
    horizon_label: OutcomeHorizon

    run_id: str
    methodology_version: str

    entry_price_observation_id: Optional[str]
    horizon_price_observation_id: Optional[str]
    absolute_return: Optional[float]
    benchmark_security_id: Optional[str]
    market_relative_return: Optional[float]

    referenced_forecast_ids: tuple[str, ...]
    referenced_expected_event_ids: tuple[str, ...]
    later_thesis_version_id: Optional[str]

    as_of_time: dt.datetime           # the horizon's own point-in-time (when its facts became knowable)
    detected_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime
```

**Field-by-field justification** (every field must earn its place, per Q15):

- `outcome_id` / `decision_id` / `horizon_label`: identity, per §2-3.
- `run_id`/`methodology_version`: mandatory on every record in this codebase; no exception invented here.
- `entry_price_observation_id`/`horizon_price_observation_id`/`absolute_return`/`benchmark_security_id`/`market_relative_return`: §56.4, justified in §4. `sector_relative_return`/`max_drawdown`/`max_favorable_excursion` (also named in §56.4) are **not** included in this V1 slice — each requires a sector-classification or intraday/path data source that does not exist in this codebase today (no `Company`/`Security` sector registry, no intraday price series); adding them now would fabricate methodology (a sector-mapping or drawdown-window convention) no canonical document specifies. This is an explicit, disclosed scope reduction, not a silent omission — see §13.
- `referenced_forecast_ids`/`referenced_expected_event_ids`/`later_thesis_version_id`: §56.1-56.3 inputs and Q12, justified in §4.
- Timing envelope: full four-field FACT/DERIVED bundle (not `recorded_at`-only), because `data_model.md` itself tags `outcome_snapshots` as DERIVED with `effective_at (30/90/180d horizon), publicly_available_at` — this is a derived assembly over multiple independently-PIT-stamped upstream facts (new public information becoming knowable exactly at the horizon date), the same shape `ThesisVersion` already has, not the "no new fact about the world" shape `ThesisWatchEvaluation`/`MethodologyVersion` have. `as_of_time` here plays the same role `effective_at` plays in `data_model.md`'s own table (this codebase already prefers the field name `as_of_time` for this role on `ThesisVersion`/`HumanDecision`, so it is reused rather than introducing a new field name for the same concept).

**No expected-value, score, or judgment field exists anywhere on this record** — mirrors `HumanDecision.expected_value_old/new` and `Position`'s own risk-tier omissions: nothing here is fabricated in the absence of a real formula.

**Repository invariants** (`InMemoryDecisionOutcomeRepository`, mirroring `ThesisWatchEvaluationRepository`/`HumanDecisionRepository` exactly):

- Rejects a duplicate `outcome_id` (permanent, append-only).
- Rejects a duplicate `(decision_id, horizon_label)` natural key — the same composite-key discipline `ThesisWatchEvaluationRepository` already established.
- Re-verifies `decision_id` resolves to a real `HumanDecision`; `entry_price_observation_id`/`horizon_price_observation_id` (when present) resolve to real `PriceObservation`s; every id in `referenced_forecast_ids`/`referenced_expected_event_ids` resolves to a real `Forecast`/`ExpectedEvent`; `later_thesis_version_id` (when present) resolves to a real `ThesisVersion` sharing `thesis_id` with the decision's own `current_thesis_version_id`'s thesis.
- `require_dependent_not_before_dependency` against the referenced `HumanDecision` (reused verbatim — the exact call `HumanDecisionRepository.add()` already makes against `ThesisVersion`), and again against each referenced `PriceObservation`/`Forecast`/`ExpectedEvent`/`ThesisVersion`.
- `as_of_time >= decision.execution_context.decision_timestamp + timedelta(days=NOMINAL_HORIZON_DAYS[horizon_label])` — the evaluation cannot claim to represent a horizon that has not yet nominally elapsed. Not exact equality (matching `_resolve_price_within_tolerance`'s own precedent of tolerant, non-fabricated-exactness dating).

---

## 6. Q6 — Postmortem assessment: smallest structured judgment layer

`PostmortemAssessment` is a **separate** record, read-only over an already-stored `DecisionOutcome` plus the original `HumanDecision`/`ThesisVersion` chain. It never stores raw market/forecast data — everything numeric lives in `DecisionOutcome`; everything here is categorical-plus-rationale, following the `ImmediateQualityJudgment` precedent exactly (never a numeric score, never silently defaulted, `NOT_EVALUABLE`/equivalent states preserved as first-class).

Three genuinely distinct judgment axes, per §56.1/§56.2/§56.3/§56.6 and Q6-Q9:

1. **Outcome quality** — plain reading of the `DecisionOutcome` facts: was the result favorable.
2. **Process quality** — §56.6, verbatim: "Based only on information available at decision time: Was the reasoning defensible?" Independent of (1) by construction — see §7.
3. **Thesis-forecast accuracy** — did operating reality (§56.1), explicit forecasts (§56.2), and market expectations (§56.3) move as the thesis predicted. Kept as three separate small judgments (not collapsed into one), each independently `NOT_EVALUABLE` when its corresponding evidence (a referenced `Forecast`, a later `ExpectationsInterpretation`, etc.) does not exist for this decision — never forced to render a verdict on missing input.

Plus attribution (§9) and an optional lesson tag (§13) — five total judgment fields, the smallest set that keeps §56.1/§56.2/§56.3/§56.6/§9's four required distinctions independently inspectable, matching the same "smallest set that makes each branch independently testable" discipline `ThesisWatchReasonCode` already applied.

---

## 7. Q7 — Process quality uses only ex-ante information

Enforced by convention plus a required field, not by machine reconstruction of historical state (which is out of scope — no snapshot-replay mechanism exists to mechanically verify "used only ex-ante info," and building one would be exactly the complexity-without-earned-value pattern §3.5/Principle 9 reject). `process_quality_basis: str` (required, non-blank) must cite specifically what was knowable at `decision.execution_context.decision_timestamp` — e.g., which `ThesisVersionComparison` fields, which `invalidation_conditions`, which `ScenarioBranch.key_assumptions` were on file *before* the outcome was known. This is the same "show your work, non-machine-verified honesty" discipline `thesis_horizon_rationale` and `ScenarioBranch.key_assumptions` already rely on.

`process_quality` itself reuses `open_world_discovery.evaluation.JudgmentValue` (`TRUE`/`FALSE`/`NOT_EVALUABLE`) directly rather than inventing a new enum — "was the reasoning defensible" is exactly the shape of question that enum already exists to answer, and reusing it is a smaller, safer change than adding a fourth "partially defensible" state no canonical text asks for; genuine partial nuance belongs in `process_quality_basis`'s free text, not a fabricated intermediate category.

---

## 8. Q4 — PIT semantics

- `DecisionOutcome.recorded_at >= HumanDecision.recorded_at` and `DecisionOutcome.as_of_time >= HumanDecision.as_of_time`, both enforced via `require_dependent_not_before_dependency` (reused verbatim, no new temporal helper written).
- Same check repeated against every other referenced record (`PriceObservation`, `Forecast`, `ExpectedEvent`, `ThesisVersion`) at `DecisionOutcome.add()` time.
- `PostmortemAssessment.recorded_at >= DecisionOutcome.recorded_at` — a hand-written `recorded_at`-only monotonicity check, the exact precedent `ThesisWatchEvaluation.add()` and `InMemoryMethodologyVersionRepository.add()` already establish for a record with no `publicly_available_at` of its own (see §9 for why `PostmortemAssessment` uses this narrower envelope, not the four-field one).
- No new PIT primitive is introduced: `require_timezone_aware`, `require_dependent_not_before_dependency`, `validate_temporal_fields` are reused exactly as every existing repository already uses them.

---

## 9. Q5 — Immutability / versioning

Both `DecisionOutcome` and `PostmortemAssessment` are `@dataclass(frozen=True)`, permanent once stored, append-only — matching every Phase 1-9 record in this codebase without exception. A 90-day evaluation is a structurally different `(decision_id, horizon_label)` row from a 30-day one; the composite natural key (§5) makes overwriting a horizon impossible through the repository's own API, not merely discouraged by convention.

**Explicit boundary, disclosed rather than silently decided:** this design does **not** provide a correction/re-claim mechanism for a `DecisionOutcome` discovered to be wrong after the fact (e.g., a later price-data restatement). `PriceObservation` itself already supports independent, non-overwriting competing claims via `claim_id` for exactly this situation at the raw-fact layer; `DecisionOutcome` could in principle grow an analogous `claim_id` later. No real need for that has been demonstrated yet in this codebase (no existing caller, no golden case), and inventing it now would repeat the exact "building the query before a caller needs it" mistake `MethodologyVersion`'s own docstring explicitly warns against. This is named as a known, deliberate, non-blocking limitation of the V1 slice, not a silently accepted gap.

---

## 10. Q10/Q11 — Counterfactual Ledger and Portfolio boundaries

**Counterfactual Ledger (Q10):** `PostmortemAssessment.counterfactual_comparison_ids: tuple[str, ...]` may reference zero or more already-stored `DecisionCounterfactual` rows for the same `decision_id`. This is **strictly an observation**: the postmortem may say "these frozen alternative paths existed" and describe them in free-text `counterfactual_rationale` (required non-blank exactly when the id tuple is non-empty; required `None` otherwise — mirroring `ThesisVersion`'s own "rationale required exactly when the related field is set" convention). No field anywhere computes an excess-return-vs-counterfactual number or asserts superiority — there is deliberately no `outperformed_counterfactual: bool` or similar field. Doing so would require exactly the execution/trading-cost methodology `DecisionCounterfactual`'s own docstring already named as unresolved, and would risk the literal "we beat the counterfactual because of skill" conclusion Q10 forbids.

**Portfolio linkage (Q11):** Not solved here, and not pretended to be solved. `DecisionOutcome`/`PostmortemAssessment` reference `decision_id` only, never `Position`/`PortfolioSnapshot` directly. `HumanDecision` today carries no execution/position reference at all (Gap 2, per the Operational V1 review) — but that gap is orthogonal to this slice: a future fix that adds, say, an `executed_position_id: Optional[str]` to `HumanDecision` itself would be automatically, transitively visible to every `DecisionOutcome` that already references that `decision_id`, requiring **zero** change to this design. This is additive by construction, exactly as Q11 requires.

---

## 11. Q9 — Attribution semantics

```python
class AttributionStatus(Enum):
    IDENTIFIED = "IDENTIFIED"
    PARTIALLY_IDENTIFIED = "PARTIALLY_IDENTIFIED"
    UNDERIDENTIFIED = "UNDERIDENTIFIED"
    NOT_EVALUABLE = "NOT_EVALUABLE"
```

Exactly the four values Q9 specifies verbatim — no fifth state invented, no numeric skill/luck split anywhere. `attribution_rationale: str` (required, non-blank) names *what* was or was not identifiable in free text (e.g., "return driven by an unrelated M&A rumor, not the thesis's stated mechanism" → `UNDERIDENTIFIED`). This status answers only "can we tell what caused this outcome," never "how much of the outcome is attributable to skill" — the latter is precisely the automatic PnL-fraction credit assignment Q9 and the V1 non-goals (§13) forbid.

---

## 12. Q13/Q14 — Minimum learning loop and first real caller

**Loop (Q13):**

```
DecisionOutcome (FACT)
   -> PostmortemAssessment (JUDGMENT: outcome quality / process quality / thesis-forecast accuracy / attribution)
      -> lesson_category / lesson_rationale (free text, open concept — see §13)
         -> a human, reading across many PostmortemAssessments over time, decides whether to
            open a Method Change RFC (docs/ENGINE_SPEC.md §64-65 — the EXISTING governance
            mechanism; nothing new is built for this step)
```

No learned router, no automated optimizer, no aggregation query beyond the plain `for_decision()` accessor (§16) — the human does the cross-postmortem synthesis by hand, exactly as `docs/ENGINE_SPEC.md`'s own §64-65 governance process already assumes for any methodology change.

**First real caller (Q14):** manual, matching `ThesisWatchEvaluation`/`HumanDecision`'s own precedent of no scheduler anywhere in this codebase:

1. A human (or a human-run script) identifies a `HumanDecision` whose nominal horizon has elapsed (`now >= decision.execution_context.decision_timestamp + NOMINAL_HORIZON_DAYS[horizon]`).
2. They gather the real, already-existing PIT facts: query `PriceObservationRepository.research_as_of`/`operational_replay_as_of` for entry/horizon prices, identify any relevant already-stored `Forecast`/`ExpectedEvent` ids, and check `ThesisVersionRepository.for_thesis(thesis_id)` for a later version.
3. They construct and store one `DecisionOutcome` via `DecisionOutcomeRepository.add()`.
4. Separately, a human reviews the frozen `HumanDecision`/`ThesisVersion`/`ThesisVersionComparison` and the new `DecisionOutcome`, and constructs+stores one `PostmortemAssessment` via `PostmortemAssessmentRepository.add()`.

No automatic trigger, no daemon, no cron — an explicit, disclosed manual step, exactly like every other V1 caller pattern already accepted in this codebase.

---

## 13. V1 Non-Goals (explicit; matches the instruction verbatim, restated with rationale)

- **No automatic PnL attribution.** `attribution_status` is a categorical state (§11), never a computed fraction.
- **No automatic skill scoring.** No numeric "skill score" field exists anywhere in this design.
- **No learned postmortem model.** Every judgment field is human-authored (LLM-assisted at most, per the codebase's existing "cognition is not evidence" discipline, §82.3); nothing here is fit from data.
- **No portfolio optimizer.** Not touched; §10.
- **No automated methodology changes.** The learning loop (§12) terminates in a human decision to open an RFC, never an automatic edit to `methodology_version`.
- **No generic experimentation framework.** This is two concrete record types with three named accessor methods each (§16), not a framework.
- **No complete counterfactual-outcome methodology.** `DecisionCounterfactual` 30/90/180d evaluation remains the explicitly deferred, genuinely blocked concern its own docstring already named; this design only lets a `PostmortemAssessment` *reference* frozen counterfactual paths (§10), never evaluate them quantitatively.
- **No automatic thesis reevaluation.** `later_thesis_version_id` is an observed fact, never a trigger (§4, §10 of `ThesisWatchEvaluation`'s own precedent already covers automatic re-evaluation triggers from signals — this design does not add a second one).
- **No automatic trading.** Not touched anywhere; consistent with I12/§1/§41/§78 item 35.
- **No universal edge score.** No aggregate cross-decision score is computed anywhere in this design.
- **No Personal Error model or Comparative Cognition system.** Not built; each `PostmortemAssessment` is independently authored with no cross-decision statistical model behind it.
- **`sector_relative_return`/`max_drawdown`/`max_favorable_excursion`** (named in §56.4 but requiring infrastructure — sector registry, intraday series — that does not exist): explicitly deferred, not silently dropped (§5).

---

## 14. Q16 — Repository APIs

Exactly as instructed: `add()`/`get()`/`for_decision()` only on both repositories, no speculative querying.

```python
class DecisionOutcomeRepository(ABC):
    def add(self, outcome: DecisionOutcome) -> None: ...
    def get(self, outcome_id: str) -> Optional[DecisionOutcome]: ...
    def for_decision(self, decision_id: str) -> tuple[DecisionOutcome, ...]: ...

class PostmortemAssessmentRepository(ABC):
    def add(self, assessment: PostmortemAssessment) -> None: ...
    def get(self, postmortem_id: str) -> Optional[PostmortemAssessment]: ...
    def for_decision(self, decision_id: str) -> tuple[PostmortemAssessment, ...]: ...
```

**Uniqueness/idempotency:**

- `DecisionOutcome`: unique `outcome_id`; unique composite `(decision_id, horizon_label)` — a second `add()` attempt for an already-evaluated horizon is rejected outright, zero partial mutation (matching `ThesisWatchEvaluationRepository`'s exact idempotency behavior).
- `PostmortemAssessment`: unique `postmortem_id`; unique `outcome_id` — at most one `PostmortemAssessment` per `DecisionOutcome` (a genuinely later re-review of the *same* horizon's facts would need a new `DecisionOutcome`/horizon to attach to, not a second postmortem contradicting the first — keeping the append-only, never-silently-revised discipline intact without inventing a postmortem-versioning scheme nothing has asked for).
- Deliberately **no** `get_by_signal`-style convenience accessor on either repository (unlike `ThesisWatchEvaluationRepository`'s own precedent) — the instruction is explicit that `add()`/`get()`/`for_decision()` is the full surface for this slice; a caller checking "has this horizon already been evaluated" can call `for_decision()` and filter, exactly as `PortfolioSnapshotRepository.all_snapshots()`'s own "return everything, let the caller decide" precedent already models.

`PostmortemAssessment` carries `decision_id` as a **denormalized** field (alongside `outcome_id`), re-verified at `add()` time to match the referenced `DecisionOutcome.decision_id` — the same "carry `company_id`/`security_id` even though reachable by reference, so a scoped query never requires a join" discipline already used throughout this codebase (e.g. `Position.company_id` alongside `portfolio_snapshot_id`).

---

## 15. `PostmortemAssessment` schema

```python
class OutcomeQualityJudgment(Enum):
    FAVORABLE = "FAVORABLE"
    UNFAVORABLE = "UNFAVORABLE"
    MIXED = "MIXED"
    NOT_EVALUABLE = "NOT_EVALUABLE"

class DirectionalJudgment(Enum):
    CONFIRMED = "CONFIRMED"
    CONTRADICTED = "CONTRADICTED"
    PARTIALLY_CONFIRMED = "PARTIALLY_CONFIRMED"
    NOT_EVALUABLE = "NOT_EVALUABLE"

class AttributionStatus(Enum):
    IDENTIFIED = "IDENTIFIED"
    PARTIALLY_IDENTIFIED = "PARTIALLY_IDENTIFIED"
    UNDERIDENTIFIED = "UNDERIDENTIFIED"
    NOT_EVALUABLE = "NOT_EVALUABLE"

@dataclass(frozen=True)
class PostmortemAssessment:
    postmortem_id: str
    outcome_id: str            # -> DecisionOutcome
    decision_id: str           # denormalized, cross-checked against outcome.decision_id

    methodology_version: str

    outcome_quality: OutcomeQualityJudgment
    outcome_quality_rationale: str

    process_quality: JudgmentValue          # reused from open_world_discovery.evaluation
    process_quality_basis: str

    fundamental_outcome_judgment: DirectionalJudgment      # §56.1
    forecast_calibration_judgment: DirectionalJudgment     # §56.2
    expectations_outcome_judgment: DirectionalJudgment     # §56.3
    thesis_forecast_rationale: str

    attribution_status: AttributionStatus
    attribution_rationale: str

    counterfactual_comparison_ids: tuple[str, ...]
    counterfactual_rationale: Optional[str]     # required iff counterfactual_comparison_ids non-empty

    lesson_category: Optional[str]              # open concept, free text — no closed taxonomy invented
    lesson_rationale: Optional[str]              # required iff lesson_category present

    recorded_at: dt.datetime
```

Why `recorded_at`-only (no `as_of_time`/`publicly_available_at`): `data_model.md` itself tags `postmortems` as **INFERENCE**, PIT anchor **`(recorded_at only)`** — an independent, direct confirmation (not derived by this document) that a postmortem is exactly the "internal computation over already-recorded objects" shape `ThesisWatchEvaluation`/`MethodologyVersion` already use, not a new fact about the world with its own public-availability timestamp.

`lesson_category` is deliberately free text, not a closed enum — matching `Forecast.status`/`ExpectedEvent.importance`/`OmittedRiskReview.risk_category`'s own "open concept, no canonical exhaustive vocabulary exists, do not invent one" precedent. It is **not** the `REJECTED_IDEA_AUDIT_DRAW` classification (`GOOD_REJECTION`/`MISSED_DISCOVERY`/etc.) — that vocabulary answers a different question (should an idea have been researched/rejected at all), not "what did this decision's postmortem teach us," and forcing reuse across two different semantic questions would be a worse fit than an honest open string.

**Repository invariants** (`InMemoryPostmortemAssessmentRepository`):

- Unique `postmortem_id`; unique `outcome_id` (§14).
- `outcome_id` resolves to a real `DecisionOutcome`; `decision_id` must equal that outcome's own `decision_id` (mirrors every `_require_matching_entity`-style cross-check in this codebase).
- Every id in `counterfactual_comparison_ids` resolves to a real `DecisionCounterfactual` whose own `decision_id` equals this postmortem's `decision_id`.
- `recorded_at >= outcome.recorded_at` (hand-written, `recorded_at`-only — §8).
- `counterfactual_rationale` non-blank iff `counterfactual_comparison_ids` non-empty, else `None`; `lesson_rationale` non-blank iff `lesson_category` present, else `None` — both mirroring `ThesisVersion`'s own "rationale required exactly when the related field is set" pattern.

---

## 16. Q17 — Worked acceptance-test example

**Case A — profitable but poorly reasoned.**

- `HumanDecision` D1: `BUY`, `decision_reason` cites an unverified rumor; the referenced `ThesisVersion`'s `ScenarioSet` rests on speculative, unfalsifiable `key_assumptions`.
- 90 days later, price is up 40% (market up 15% over the same window) — for reasons unrelated to the original thesis (an unrelated corporate action moved the stock).
- `DecisionOutcome` O1 (`HORIZON_90D`): `absolute_return=0.40`, `market_relative_return=0.25`, `referenced_forecast_ids=()`, `later_thesis_version_id=None`.
- `PostmortemAssessment` P1: `outcome_quality=FAVORABLE` ("price outcome strongly positive, both absolute and market-relative"); `process_quality=FALSE` ("decision_reason cited no verifiable causal grounding; key_assumptions were speculative and unfalsifiable as of decision_timestamp"); `fundamental_outcome_judgment=NOT_EVALUABLE` (no forecast/evidence chain existed to compare against); `attribution_status=UNDERIDENTIFIED` ("return appears driven by an unrelated corporate event, not the thesis mechanism; skill vs. luck cannot be distinguished from available evidence").

Result: `FAVORABLE` outcome quality coexists with `FALSE` process quality and `UNDERIDENTIFIED` attribution in one internally consistent record — no field contradicts another, and no field forces a false inference from the others.

**Case B — unprofitable but reasonable.**

- `HumanDecision` D2: `BUY`, grounded in a well-evidenced causal chain (`PASS` survival status, `FAVORABLE_ASYMMETRY` payoff state), explicit falsifiable `invalidation_conditions`.
- 90 days later, an exogenous shock wholly outside every stated `invalidation_condition` drives the price down 20% (market flat).
- `DecisionOutcome` O2 (`HORIZON_90D`): `absolute_return=-0.20`, `market_relative_return=-0.20`, `later_thesis_version_id=<a version authored after the shock, if one exists>` (observed, not asserted-necessary).
- `PostmortemAssessment` P2: `outcome_quality=UNFAVORABLE` ("price outcome clearly negative"); `process_quality=TRUE` ("reasoning cited verifiable, falsifiable grounding available at decision_timestamp; the adverse event fell outside every stated invalidation_condition and was not knowable ex-ante"); `attribution_status=IDENTIFIED` ("loss traceable to a specific, named exogenous event, not a flaw in the original causal reasoning").

Result: `UNFAVORABLE` outcome quality coexists with `TRUE` process quality — the direct, concrete operationalization of Principle 6 ("price performance is not sufficient evidence that reasoning was correct... a loss is not sufficient evidence that reasoning was incorrect"). Both cases are representable, side by side, with no contradiction and no forced correlation between outcome and process fields — the acceptance criterion this design must satisfy.

---

## 17. Required implementation decomposition

**One slice, not three.** Both `DecisionOutcome` and `PostmortemAssessment` are pure schema + repository, exactly like `HumanDecision` Slice 1, `ThesisVersion` Slice 1, and `DecisionCounterfactual` Slice 1 all were — no evaluator/semantic-fn logic is proposed here (unlike, e.g., `ThesisWatchEvaluation`'s Slice A/B split, which needed a genuinely separate deterministic-decision-function slice). There is no deterministic "compute the outcome" function analogous to `evaluate_change_candidate` to design: every judgment field is human-authored, and even the one derivable number (`absolute_return`) is optional and may be supplied by whatever means the caller chooses (matching `Position.portfolio_weight`'s own "caller-asserted, never computed by this module" precedent) — so there is no orchestration boundary to draw for symmetry's sake.

**Slice A (only slice): Outcome & Postmortem V1 — schema + repositories.**
- `investment_engine/outcomes/decision_outcome.py`: `OutcomeHorizon`, `DecisionOutcome`, `DecisionOutcomeRepository`, `InMemoryDecisionOutcomeRepository`.
- `investment_engine/outcomes/postmortem.py`: `OutcomeQualityJudgment`, `DirectionalJudgment`, `AttributionStatus`, `PostmortemAssessment`, `PostmortemAssessmentRepository`, `InMemoryPostmortemAssessmentRepository`.
- New top-level package `investment_engine.outcomes` (not nested under `decision`), mirroring `counterfactuals`' own precedent of being promoted to a top-level package per §68's repository-structure guidance, and reflecting the six-domain classification's own placement of Outcome & Learning as a domain distinct from Decision & Portfolio (§82.1).

A likely, but explicitly **not required for V1 usability**, future Slice B: golden-case tests exercising both worked examples in §16 as fixtures — matching `ThesisVersion`'s own "golden-case tests remain Slice 3's job" precedent. Not designed further here.

---

## 18. Operational V1 question

After this slice ships (design only, as of this document — see Status above), the `docs/OPERATIONAL_V1_COMPLETION_REVIEW.md` Part 10 priority ranking is unchanged in substance: this document resolves the **design** blocker on Gap 3 (Outcome/Postmortem), clearing the way for its implementation. The two other `MUST_BUILD_BEFORE_V1` gaps remain exactly as that review named them, untouched by this design and not newly blocked by anything introduced here:

- **Gap 1 — Discovery → Research input bridge.**
- **Gap 2 — Decision ↔ Portfolio linkage** (confirmed again directly in this inspection: `Position` still carries no `HumanDecision` reference of any kind — §10 above shows this design is compatible with, and does not attempt to solve, that gap).

No new blocker is casually introduced by this design: `Forecast`'s lack of an in-place resolution mechanism and `DecisionCounterfactual`'s deferred 30/90/180d evaluation were already-documented, pre-existing limitations (§1), not created here.

---

## 19. Architecture test

**`NO_ARCHITECTURE_CHANGE_REQUIRED`.**

`investment_engine.outcomes` sits in the Outcome & Learning domain (§82.1), strictly downstream of Decision & Portfolio (`decision`, `counterfactuals`) and, transitively, of every upstream domain — consistent with §82.4's binding rule that research/underwriting/forecasts/thesis/etc. packages never import `decision`/`counterfactuals`/`portfolio` (nothing here requires any upstream package to import `outcomes`, so that invariant is untouched). No existing schema is modified: `HumanDecision`, `ThesisVersion`, `Forecast`, `ExpectedEvent`, `PriceObservation`, and `DecisionCounterfactual` are all read strictly by reference, never edited, never subclassed, never given a new field. No mutable status field is introduced anywhere (`DecisionOutcome`/`PostmortemAssessment` are both `frozen=True`, append-only, matching every other record in this codebase). No contradiction with `methodology_v2.4` was found during this inspection.

---

## 20. Confirmation

No production code was written or modified. No file under `docs/` other than this new one was edited. `methodology_v2.4` is unchanged; no Method Change RFC is proposed or implied. This document is the entire output of this task.

---

## 21. Implementation addendum (post-implementation, `investment_engine.outcomes`)

One concrete schema refinement surfaced during implementation, disclosed here rather than silently changed: §5's schema sketch listed only `benchmark_security_id`/`market_relative_return` alongside the security's own price references. Implementation confirmed a market-relative return cannot actually be computed, or independently re-verified, from a security id alone — it requires its own pair of `PriceObservation` references (`benchmark_entry_price_observation_id`/`benchmark_horizon_price_observation_id`), matching the shape already needed for the security's own `entry_price_observation_id`/`horizon_price_observation_id`. The shipped `DecisionOutcome` therefore carries four benchmark fields (`benchmark_security_id`, `benchmark_entry_price_observation_id`, `benchmark_horizon_price_observation_id`, `market_relative_return`), required all-together-or-all-`None` exactly as §4/§5 already specified for "the benchmark group." This is an additive refinement of an underspecified sketch, not a contradiction of anything §3-5 concluded.

The deterministic return formula (§"Critical DERIVED-data invariant" in the implementation task) reuses this codebase's own established simple-return convention verbatim from `repricing/repricing_engine.py` (`later.close_price / earlier.close_price - 1.0`, and `security_return - benchmark_return` for the excess/market-relative figure) — no new return methodology was invented. `InMemoryDecisionOutcomeRepository.add()` independently recomputes both values from the referenced `PriceObservation`s and rejects any caller-supplied value that does not match within float tolerance (`1e-9`, matching `ScenarioSet`'s own established probability-sum tolerance).

See `src/investment_engine/outcomes/` for the shipped implementation and `tests/outcomes/` for the focused test suite (68 tests) built on top of it.
