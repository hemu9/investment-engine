# Design — Determining and Specifying the Next Component After Thesis Object

**Status: IMPLEMENTED.** This design's recommendation (§1.4: Decision Discipline / Human Decision, §40-41) was approved and built in three slices on this same branch (`next-component/design`), then corrected pre-merge to close two gaps a review found against this very document and against `ENGINE_SPEC.md` §40/`data_model.md` §9.3. See `docs/DECISION_DISCIPLINE_CHECKPOINT.md` for the implemented schema, repository behavior, comparison semantics, and final open-items disposition. Base commit `cc9865a` (master, Phase 9 Thesis Object merged, 1162/1162 passing). `docs/ENGINE_SPEC.md` remains unmodified throughout.

**Closeout confirmation:** every methodology ambiguity flagged in §7 below was resolved by explicit user decision (not invented) before or during implementation; see the per-item "Closeout status" notes in §7 and §10. A pre-merge review found that the initial Slice 1/2 implementation had under-delivered against two things this document itself already called for: §7 item 5's own execution-context field group (`decision_timestamp` etc., §9.3/§81.3), and §2's own identification of `ScenarioSet`/`ExpectationsInterpretation` as objects the comparison consumes for `OLD/NEW PROBABILITIES`/`OLD/NEW IMPLIED EXPECTATIONS` — Slice 2 as first shipped read the `ValidatedAsymmetryAssessment` half of the diff but never actually surfaced either field on `ThesisVersionComparison`. Both gaps were closed in a pre-merge correction; see `docs/DECISION_DISCIPLINE_CHECKPOINT.md` §9 for exactly what was added.

**Documents inspected:** `CLAUDE.md`; `docs/ENGINE_SPEC.md` in full for the relevant sections (§18-21, §35, §36-39, §40-46, §56, §67, §73, §81.3-81.4, §81.16, and the canonical `## Phase 0` through `## Phase 15` roadmap, read as a complete list of headers plus the full text of Phases 8-11); `docs/IMPLEMENTATION_PLAN.md` (§1 architecture map, §2-4 component inventory, §10 build sequence); `docs/target_architecture.md` (component/module table, decision-support framework section, §4-5); `docs/data_model.md` (§1 category rules, §3 immutability rules, the full persistent-state table including `decisions`/`decision_counterfactuals`, §9.3); `docs/PHASE_9_THESIS_OBJECT_DESIGN.md` and its three Slice checkpoints; the shipped `research/`, `underwriting/`, `forecasts/`, `thesis/`, `change_discovery/`, `repricing/` packages directly (confirmed by direct `grep`/`ls` that no `decision`, `portfolio`, `counterfactual`, or `thesis_watch` code exists anywhere yet).

---

## 0. Numbering: two more components with no canonical phase number, confirmed by direct inspection

Per `docs/PHASE_9_THESIS_OBJECT_DESIGN.md` §0's own precedent, this section states the numbering distinction up front rather than assuming it.

`docs/ENGINE_SPEC.md`'s own canonical `## Phase 0` – `## Phase 15` roadmap (a real, complete list of headers, confirmed by direct search) does **not** contain a phase named "Decision Discipline" or "Thesis Watch" anywhere. It contains:

```text
## Phase 9 — Decision Journal / Counterfactuals
Implement: old thesis vs new thesis / decision reason / counterfactual alternatives / opportunity cost
## Phase 10 — Portfolio Risk
Implement: holdings / driver clusters / shared assumptions / portfolio causal overlap
```

Two things follow directly from this text, not from inference:

1. **ENGINE_SPEC's own canonical "Phase 9" bundles "decision reason" together with "counterfactual alternatives" and "opportunity cost.**" It does not treat Decision Discipline (§40-41) as a separate phase — the phase-level roadmap folds it into the same four-line bullet as Counterfactual Ledger (§42) and Opportunity Cost (§43). This is the canonical roadmap's own coarse bucketing, not a claim that these are mechanically the same piece of work — the detailed prose sections (§40-41 vs §42-43) describe them separately, with separate table names (`decisions` vs `decision_counterfactuals`, `docs/ENGINE_SPEC.md` §67; confirmed independently typed in `docs/data_model.md`'s own persistent-state table, §3).
2. **Thesis Watch (§46) has no canonical phase number at all** — not folded into Phase 9, not folded into Phase 10, not mentioned in any `## Phase N` heading's text. It exists only as a numbered *section* (§46) and as a box in `docs/IMPLEMENTATION_PLAN.md`'s own architecture diagram (§1), which is a derived planning artifact, not `ENGINE_SPEC.md` itself.

**This document treats none of "Decision Discipline," "Decision Journal/Counterfactuals," or "Thesis Watch" as this project's informal next numbered phase without independently re-deriving the order from dependencies (§1 below) — per the task's own instruction not to assume the informal numbering is correct.** Whatever this document recommends is stated plainly as **project-local**, distinct from `ENGINE_SPEC.md`'s own canonical Phase 9 (Decision Journal/Counterfactuals) and Phase 10 (Portfolio Risk), exactly as the Phase 9 (Thesis Object) design document did for its own numbering.

---

## 1. Dependency comparison — the actual finding

The three candidates were compared directly against (a) their own required-input field lists in `ENGINE_SPEC.md`'s detailed prose sections, (b) `docs/IMPLEMENTATION_PLAN.md`'s architecture diagram, and (c) what already exists in the shipped codebase. The results genuinely diverge from both the canonical phase numbering and the architecture diagram's own drawn arrows, in different directions — surfaced here, not resolved by picking whichever is convenient.

### 1.1 Decision Journal / Counterfactuals (§42-43; canonical Phase 9)

- **Required input, per §42's own text:** "Every capital decision produces counterfactual paths." Its worked examples (`ACTUAL: trim 50% / COUNTERFACTUALS: hold, exit fully, trim 25%, benchmark alternative`) presuppose a *real, already-made* capital decision to track alternatives against.
- **Required input, per §43's own text:** "Capital allocation decisions should eventually compare: CURRENT POSITION vs BEST AVAILABLE ALTERNATIVE." Same presupposition — a position must already exist, meaning a `BUY`/`ADD` decision must already have happened.
- **`docs/data_model.md`'s own persistence table** confirms `decision_counterfactuals` is a separate, `DERIVED`-only table from `decisions` (§3, line 207), consistent with §42 needing a real `decisions` row to reference.
- **Conclusion: structurally impossible to build first.** There is no "no-op" or partial version of a counterfactual ledger — it has nothing to track without a real, already-recorded human decision. This holds regardless of `ENGINE_SPEC.md` numbering it as canonical "Phase 9," immediately after canonical "Phase 8" (Underwriting/Forecasts, i.e. Thesis's own upstream spine) with no separate phase number for Decision Discipline in between. **The canonical phase number does not reflect the true dependency order here** — this is the conflict this document surfaces rather than resolves.

### 1.2 Decision Discipline / Human Decision (§40-41)

- **Required input, per §40's own field list:** `PREVIOUS DECISION`, `PREVIOUS THESIS`, `NEW INFORMATION`, `WHICH VARIABLES CHANGED?`, `OLD/NEW PROBABILITIES`, `OLD/NEW EXPECTED VALUE`, `OLD/NEW IMPLIED EXPECTATIONS`, `PORTFOLIO IMPACT`, `WHAT DECISION RULE IS BEING INVOKED?`.
- **What already exists for this:** `PREVIOUS THESIS`/`NEW THESIS` is fully satisfied by the just-completed `ThesisVersion` chain (`previous_thesis_version_id`, Phase 9 Slice 2) — two real, chained `ThesisVersion`s are exactly what this needs, and nothing about producing that second version requires Thesis Watch specifically (a human or any other process can create a second `ThesisVersion` manually; Thesis Watch would only *automate* that creation). `OLD/NEW PROBABILITIES` maps directly to `ScenarioSet.branches[].probability`, reachable via each `ThesisVersion.scenario_set_id`. `OLD/NEW IMPLIED EXPECTATIONS` maps to `ScenarioSet.expectations_interpretation_id` (Optional) when present.
- **What is genuinely missing, confirmed by direct search:** `OLD/NEW EXPECTED VALUE` — no expected-value formula exists anywhere in this codebase, and inventing one now would be exactly the unilateral methodology invention `CLAUDE.md` and `ENGINE_SPEC.md` §35 both forbid ("do not mechanically multiply these into one score unless an RFC-supported calibration later demonstrates..."). `PORTFOLIO IMPACT` — Portfolio (§44-45, canonical Phase 10) does not exist; nothing computes a driver-cluster or shared-assumption exposure yet.
- **Conclusion: the one candidate whose core required inputs are already fully available**, with two honestly-representable gaps (not fabricatable, but also not required to be fabricated — see §7).

### 1.3 Thesis Watch (§46)

- **Required input, per §46's own text:** a trigger flow — `EVENT → WHICH THESIS VARIABLE CHANGED? → NEW EVIDENCE → UPDATED CAUSAL MODEL → UPDATED IMPLIED EXPECTATIONS → NEW SCENARIOS → NEW THESIS VERSION → HUMAN DECISION`. The monitored-variable list (`guidance, orders, backlog, capacity, utilization, margins, customers, contracts, regulation, management, financing, competition, qualification, valuation, forecast resolution, expected-event failure`) has **no field-level schema anywhere in `ENGINE_SPEC.md`** — unlike §40's explicit field list, §46 gives only a bullet list of categories and a flow diagram.
- **What already exists for this:** every downstream step in the trigger flow reuses already-shipped Phase 2/4/5/8 machinery (Change Discovery for detecting a company-level change; the Reverse Expectations engine for updated implied expectations; Causal Analyst/Scenario Builder/Validated-Asymmetry Classifier for the updated model/scenarios; `ThesisVersion.previous_thesis_version_id` for producing the new version). One piece is concretely named and already deferred to Thesis Watch by name in shipped code: `forecasts/calendar.py`'s own module docstring states outright that transitioning `ExpectedEvent.resolution_status` from real observed evidence "is Thesis Watch (§46) territory."
- **What is genuinely missing:** the trigger-detection/materiality gate itself — deciding *when* a monitored-variable change is significant enough to reopen research and produce a new `ThesisVersion`. `ENGINE_SPEC.md` gives no explicit rule for this (unlike, e.g., the Materiality Gate §21 or EV-of-Information §30, both of which solve an analogous but not identical problem for *first-time* discovery, not *thesis re-evaluation*). Whether Thesis Watch should reuse those two existing mechanisms, or needs its own new one, is unresolved by any canonical document.
- **Conclusion: architecturally positioned first in `docs/IMPLEMENTATION_PLAN.md`'s own diagram, but less concretely specified than Decision Discipline, and not a hard blocking prerequisite for it** — Decision Discipline's own required inputs do not name Thesis Watch, only "previous/new thesis," which the chain already provides independent of how the second version was produced.

### 1.4 The conflict, stated plainly

- `docs/ENGINE_SPEC.md`'s own canonical numbering puts Decision Journal/Counterfactuals at "Phase 9," immediately after Underwriting/Forecasts ("Phase 8"), with **no separate phase for Decision Discipline or Thesis Watch at all.**
- `docs/IMPLEMENTATION_PLAN.md`'s own architecture diagram puts **Thesis Watch and Portfolio Risk before Decision Discipline, which itself comes before Decision Journal/Counterfactual Ledger/Opportunity Cost** — a three-deep chain, none of which matches the two-level canonical numbering.
- Direct inspection of each component's own required-input fields shows **Decision Journal/Counterfactuals cannot be built first at all** (nothing to track without a real decision) and **Decision Discipline's core inputs are already fully available**, while **Thesis Watch's trigger-detection mechanism is the least concretely specified of the three.**

None of these three documents' own ordering is simply "correct" against the others; they answer different questions (a coarse roadmap, a derived pipeline diagram, and the literal field-level requirements). This document does not silently pick one — it recommends based on (c), the field-level dependency evidence, and states explicitly that this diverges from both (a) and, partially, (b).

**Recommendation: Decision Discipline / Human Decision (§40-41) is the correct next component**, ahead of both Thesis Watch and Decision Journal/Counterfactuals, because it is the only one of the three whose core required inputs are fully satisfied today, its two genuine gaps (expected value, portfolio impact) can be represented honestly as absent rather than fabricated (matching this codebase's own established practice throughout Phases 8-9), and it is a named, explicit prerequisite for Decision Journal/Counterfactuals even under `ENGINE_SPEC.md`'s own canonical Phase 9 text ("decision reason" is literally one of that phase's four bullets).

---

## 2. What existing objects Decision Discipline consumes

All by reference, none duplicated:

- **`ThesisVersion`** (`investment_engine.thesis`) — both the `NEW THESIS` (the version under review) and, via `previous_thesis_version_id`, the `PREVIOUS THESIS` — the version chain built in Phase 9 Slice 2 is exactly the mechanism this needs; no new versioning concept required.
- **`ScenarioSet`** (`investment_engine.underwriting`), reached via `ThesisVersion.scenario_set_id` — `OLD/NEW PROBABILITIES` (`ScenarioBranch.probability` for BULL/BASE/BEAR on each side of the diff).
- **`ValidatedAsymmetryAssessment`** (`investment_engine.forecasts`), reached via `ThesisVersion.validated_asymmetry_assessment_id` — for surfacing whether the classification itself changed between the two thesis versions (a genuinely new "which variable changed" signal that falls directly out of comparing two already-real objects).
- **`ExpectationsInterpretation`** (`investment_engine.research`), reached transitively via each `ScenarioSet.expectations_interpretation_id` (Optional) — `OLD/NEW IMPLIED EXPECTATIONS`, when present on either side.
- **A prior `decisions` record** (this component's own table, once it exists) — for `PREVIOUS DECISION`, itself `Optional` for a thesis's first-ever decision (mirroring `ThesisVersion.previous_thesis_version_id`'s own `None`-for-root convention).

## 3. What new schema/state Decision Discipline genuinely owns

- **The structured comparison itself** — a `DERIVED` record (per `docs/data_model.md`'s own categorization) assembling references to the two `ThesisVersion`s plus whichever of the fields above are actually available, never re-deriving or restating their content.
- **`decision_action`** — the closed, `ENGINE_SPEC.md`-defined taxonomy (§41): `BUY, ADD, HOLD, TRIM, EXIT, WATCH, AVOID, NO_ACTION`. A genuinely closed enum this time (unlike most free-text fields elsewhere in this codebase) — §41 gives the exhaustive list verbatim, exactly the same textual-closure test already applied to `EventResolutionStatus` (§38) in Phase 8.
- **`decision_reason`** — a required, non-empty `JUDGMENT`-category field (`docs/data_model.md` §1), the human's own stated reason. Per §40's own explicit example ("No material thesis variable changed. User wants to trim because of recent volatility... That does not forbid the decision. It makes the reason explicit."), a `decision_reason` with **no** underlying thesis-variable change is a legitimate, expected case — this must never be treated as invalid or as evidence the decision-support diff is broken.
- **`decision_rule_invoked`** — free text (§40: "WHAT DECISION RULE IS BEING INVOKED?"); `ENGINE_SPEC.md` names no closed vocabulary of decision rules anywhere, so this follows the same "open concept, free text, never closed prematurely" precedent as `Forecast.status`/`OmittedRiskReview.risk_category` in Phase 8.
- **`expected_value_old`/`expected_value_new`, `portfolio_impact`** — present in schema as explicit `Optional` fields, always `None` this slice (§7).

## 4. What must remain reference-only, never duplicated

Everything already computed by Phase 5-9: survival state, validation dimensions, mispricing state, payoff state, confirmability, catalyst alignment, the classification itself, causal chain content, scenario branch content, forecast/expected-event content. Decision Discipline's own comparison record cites the two `ThesisVersion` ids (and, transitively, everything each already references) — it never re-states a probability, a valuation range, or a classification value as its own field. This mirrors `ThesisVersion` itself, which established exactly this discipline one layer down.

## 5. Deterministic vs. LLM/human roles

Confirmed directly against `docs/target_architecture.md` §4 and `docs/IMPLEMENTATION_PLAN.md`'s own component table (`"Decision Discipline engine | §40-41 | old vs. new thesis | structured diff | Det"`, `"Human Decision | §40-41 | decision discipline diff | BUY/ADD/... + reason | Human"`):

- **The comparison-assembly step is deterministic.** It always assembles the same fixed set of fields from the two referenced `ThesisVersion`s (and whatever they transitively reference) — it does not judge whether a change is "enough" to act on, and does not decide anything. No LLM call anywhere in this step.
- **The decision itself is 100% human-owned** (§41: "Human owns final decision"; `CLAUDE.md`: "The software... does not autonomously make investment decisions"). `decision_action`/`decision_reason`/`decision_rule_invoked` are all `JUDGMENT`-category, human-supplied, never inferred, never defaulted, never auto-generated (`docs/data_model.md` §1's own rule for the `JUDGMENT` category, verbatim).
- **No new LLM role is introduced** — this matches the same finding Phase 9's own design reached for Thesis assembly, extended one layer further.

## 6. PIT / provenance / versioning invariants required

- Standard four-field timing envelope (`as_of_time`/`detected_at`/`ingested_at`/`recorded_at`), all timezone-aware, matching every Phase 1-9 record.
- `require_dependent_not_before_dependency` against both referenced `ThesisVersion`s (the decision cannot predate either the thesis it reviewed or, when present, the prior decision it supersedes).
- **Append-only, never edited** (`docs/data_model.md` §3: "a later decision is a new row, not an edit to the prior one") — a `decisions` record is immutable from construction, exactly like every other Phase 1-9 record; there is no "revise a decision in place" operation, matching `ThesisVersion`'s own precedent precisely (a reconsidered decision is a *new* `decisions` row, optionally citing the earlier one via `PREVIOUS DECISION`, the same append-only-chain shape Phase 9 Slice 2 already implemented for theses).
- Cross-consistency: the two referenced `ThesisVersion`s, when both present, should plausibly share the same `thesis_id` (a decision comparing two genuinely unrelated theses would be a modeling error) — this mirrors the exact `thesis_id`-continuity check `InMemoryThesisVersionRepository.add()` already performs for `previous_thesis_version_id`, one layer up.
- **A minor, real data-model naming inconsistency, surfaced rather than silently normalized:** `docs/data_model.md`'s own persistent-state table names the table `decisions` (§67-referencing row, line 206), but its later prose (line 253) calls the same concept `human_decisions`. Neither is `ENGINE_SPEC.md` §67's own literal table name (`decisions`), which this document treats as authoritative for naming, but the inconsistency is real and worth a reviewer's attention before schema naming is finalized.

## 7. Methodology ambiguities / missing producers that block full implementation

1. **No expected-value formula exists anywhere in this codebase.** `OLD/NEW EXPECTED VALUE` cannot be computed; per §35's own explicit prohibition, one must not be invented here. Proposed disposition (not adopted, flagged for confirmation): represent both fields as `Optional[float] = None` in this slice, exactly as `ScenarioBranch`'s own numeric ranges are `Optional` rather than fabricated when data is unavailable.
   - **Closeout status: implemented as proposed.** `HumanDecision.expected_value_old`/`expected_value_new` are typed `Optional[float]` but enforced to be exactly `None` at construction time (a runtime invariant, not just an unpopulated field) — see `docs/DECISION_DISCIPLINE_CHECKPOINT.md` §3.
2. **Portfolio (§44-45) does not exist.** `PORTFOLIO IMPACT` cannot be computed. Same proposed disposition: `Optional`, `None` until Portfolio Risk is built.
   - **Closeout status: implemented as proposed.** `HumanDecision.portfolio_impact` is likewise enforced `None` at construction time; see `docs/DECISION_DISCIPLINE_CHECKPOINT.md` §3.
3. **No decision-rule taxonomy exists.** `WHAT DECISION RULE IS BEING INVOKED?` has no closed vocabulary anywhere in `ENGINE_SPEC.md`. Proposed: free text, per the established "don't close an open concept" precedent — but this is itself a judgment call worth explicit confirmation, since unlike `Forecast.status` (§37, genuinely never enumerated) this field's surrounding prose ("decision rule") faintly suggests SOME taxonomy might eventually be intended (e.g., stop-loss, thesis-invalidation, rebalancing) — not confirmed anywhere, not invented here.
   - **Closeout status: resolved by explicit user decision, implemented as proposed.** `decision_rule_invoked` remains open/free-text, validated structurally only (non-blank when supplied).
4. **Whether a `decisions` record requires at least one of `PREVIOUS THESIS`/`NEW THESIS` to be present, or could exist for a thesis with no prior version at all (a first-ever `BUY`/`WATCH` decision).** Almost certainly the latter (mirroring `ThesisVersion.previous_thesis_version_id`'s own `None`-for-root precedent) but not explicitly stated anywhere in §40's text, which always frames the comparison as "old vs. new."
   - **Closeout status: resolved by explicit user decision, implemented as proposed.** `previous_decision_id`/`previous_thesis_version_id` are both independently `Optional`; a root decision is legitimate and produces no fabricated comparison/delta (`assemble_thesis_version_comparison` returns the explicit `has_predecessor=False` state).
5. **§81.3's execution-context fields** (`decision_timestamp`, `market_session_state`, `earliest_executable_timestamp`, `evaluation_entry_price`, `execution_price_method`, `reference_execution_price`, `spread_slippage_assumption`, `liquidity_state`) are named by `docs/data_model.md` §9.3 as required on **both** `decisions` and `decision_counterfactuals` records. Phase 3 (Repricing) already has a partial, adjacent concept (`EventRepricing.session_state_is_normal`) that may or may not be the right thing to reuse for `market_session_state` here — not confirmed. Proposed minimal disposition: populate only `decision_timestamp` (trivially available, the moment the human decision was recorded) in this slice; leave the remaining execution-context fields `Optional`/absent, since they matter most for Counterfactual Ledger/Outcome Evaluation, not for Decision Discipline's own core comparison-and-record step.
   - **Closeout status: implemented, in a pre-merge correction, exactly as proposed.** The initial Slice 1 (`1fe98bf`)/Slice 2 (`078b43d`) implementation shipped without this field group at all — a genuine gap this document itself had already flagged but the implementation missed. A pre-merge review caught it: `HumanDecision.execution_context: DecisionExecutionContext` now carries all eight fields, with only `decision_timestamp` required and the rest `Optional`/`None` (no `EventRepricing.session_state_is_normal` reuse attempted; still unconfirmed and not adopted). See `docs/DECISION_DISCIPLINE_CHECKPOINT.md` §9.

None of these five blocked the narrower, honest MVP described in §9 below — each had a proposed, non-fabricating default, and all five are now implemented (item 5 via the pre-merge correction, not the original Slice 1).

## 8. Explicitly out of scope

- **Decision Journal / Counterfactual Ledger (§42)** and **Opportunity Cost (§43)** — structurally downstream (§1.1); cannot be meaningfully built until real `decisions` records exist. Not started here.
- **Thesis Watch (§46)** — a separate, parallel automation layer over the same `ThesisVersion` chain; not a hard prerequisite for Decision Discipline and not built here. Forecast/`ExpectedEvent` resolution mechanics remain its named territory, untouched by this design.
- **Portfolio Risk (§44-45, canonical Phase 10)** — not built; `PORTFOLIO IMPACT` remains an honest `None` until it exists.
- **Any expected-value formula or scoring methodology** — not invented here, per §7 item 1.
- **Any automation of the decision itself** — the system never chooses `BUY`/`TRIM`/etc.; it only assembles the comparison and persists whatever a human supplies.
- **`docs/ENGINE_SPEC.md` changes** — none proposed or made.

## 9. Smallest reviewable implementation slices — implemented

Mirrored the three-slice shape that worked for Phase 9 (Thesis Object). All three are implemented; see `docs/DECISION_DISCIPLINE_CHECKPOINT.md` for the full per-slice detail (commit SHAs, exact schema, tests).

1. **Slice 1 — schema + repository (commit `1fe98bf`).** `HumanDecision` (the class name resolved the `decisions`/`human_decisions` naming question — see §6/§10 below), `decision_action` (closed enum per §41), `decision_reason`/`decision_rule_invoked` (required/free-text per §3), references to the two `ThesisVersion`s (new required, previous Optional), `expected_value_old`/`expected_value_new`/`portfolio_impact` all `Optional`/`None`-enforced. `InMemoryHumanDecisionRepository` with full referential/PIT re-validation, mirroring `InMemoryThesisVersionRepository`'s own pattern exactly. **Pre-merge correction (still part of Slice 1's schema, applied before merge):** `execution_context: DecisionExecutionContext` was added to close the §7 item 5 gap (§9.3/§81.3's decision-and-execution-context fields) that this initial commit had missed.
2. **Slice 2 — the deterministic comparison assembly (commit `078b43d`; extended in the pre-merge correction).** `assemble_thesis_version_comparison` reads the two `ThesisVersion`s (and whatever each transitively references) and produces `ThesisVersionComparison` — the `DERIVED` half of the record. As first shipped, this covered the `ValidatedAsymmetryAssessment`-derived fields (classification, mispricing, survival, payoff, invalidation conditions) but did **not** yet surface `OLD/NEW PROBABILITIES`/`OLD/NEW IMPLIED EXPECTATIONS` despite §2 above already naming `ScenarioSet`/`ExpectationsInterpretation` as consumed objects for exactly this. **Pre-merge correction:** `ScenarioProbabilities` (from each `ThesisVersion`'s own `ScenarioSet.branches`) and `ImpliedExpectationsSnapshot` (from that `ScenarioSet`'s own `expectations_interpretation_id`, honestly `None` when absent) were added to close this gap. No LLM involved in either.
3. **Slice 3 — golden cases (commit `5371822`).** End-to-end: real object graphs (reusing Phase 8/9's own golden-case builders directly), including the explicit "no material thesis variable changed, human trimmed anyway" case named verbatim in §40's own example — proving that case is accepted, not rejected.
4. **Checkpoint** — `docs/DECISION_DISCIPLINE_CHECKPOINT.md`, created after Slice 3 and updated by the pre-merge correction to document the two closed gaps.

## 10. Is this component sufficiently specified to begin implementation? — yes; implemented

All items originally flagged as needing confirmation before Slice 1's exact schema could be finalized were resolved by explicit user decision, not invented, and are now implemented:

- §7 items 1-2 (represent expected value / portfolio impact as honest `None`s rather than deferring the whole component) — confirmed and implemented.
- §7 item 3 (free-text `decision_rule_invoked` vs. some future closed taxonomy) — confirmed open/free-text and implemented.
- §7 item 4 (root decision with no prior thesis version) — confirmed legitimate and implemented (`has_predecessor=False`, no fabricated deltas).
- §6's naming inconsistency (`decisions` vs. `human_decisions`) — resolved: the class is named `HumanDecision`, matching `docs/IMPLEMENTATION_PLAN.md`'s own component-table entry; `docs/data_model.md`'s own internal inconsistency was documented, not silently normalized (`docs/DECISION_DISCIPLINE_CHECKPOINT.md` §1), and `docs/ENGINE_SPEC.md` was not modified to reconcile it.

The bigger-picture finding — that Decision Discipline, not Decision Journal/Counterfactuals or Thesis Watch, was the correct next component despite `ENGINE_SPEC.md`'s own canonical numbering suggesting otherwise — remains a judgment call about how to weigh three partially-conflicting canonical/derived documents against each other, offered as a recommendation and approved as such; it was not, and is not here retroactively treated as, the only possible reading. No canonical roadmap phase number has been assigned or renamed by this work (§0).
