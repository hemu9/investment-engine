# Phase 7 Design Note — Research Timing, Value-of-Delay, and Frozen Rejected-Idea Audit Sampling

**Status: documentation-only, implementation-ready. Nothing in this note is built.** This is a design note, not a checkpoint — no code exists yet for Phase 7. It summarizes, for the implementer, the canonical contracts now committed to `docs/ENGINE_SPEC.md` (§30, §33.6, §81.12), so a future implementation pass does not need to re-derive them from spec prose alone. `docs/ENGINE_SPEC.md` remains the authoritative source; if this note and the spec ever disagree, the spec wins.

## 1. Scope

Per `docs/ENGINE_SPEC.md` §81.16's Phase 7 row: "Add research latency, value-of-delay and frozen rejected-idea audit sampling." Concretely, three responsibilities:

1. **Research timing / usability timing** — when a question was opened, when the needed evidence became available, when analysis completed, and when the result became actually usable, as four distinct timestamps.
2. **Value-of-delay / deadline / catalyst-window tracking** — preserving a hard deadline and/or catalyst window, and a closed, deterministic time-sensitivity status — never a numeric "value of waiting" score.
3. **Frozen rejected-idea audit sampling** — a preregistered, ex-ante sampling rule over rejected/non-promoted candidates, a deterministic (outcome-blind) draw against that rule, and a later, separate, semantically-classified audit of each drawn candidate's outcome.

Explicitly out of scope for this phase (per the kickoff and §81.16's own phase table): Phase 8 scenarios/scenario probabilities, §35.3 Validated-Asymmetry classification, expected-return calculation, position sizing, portfolio optimization, trading decisions, and Phase 9's opportunity-set snapshot construction (Phase 7 only reserves a linkage to it).

## 2. The four structurally separate record types

Per §81.12, these must never be merged into one object — merging them would let a later-observed outcome retroactively alter an earlier timing fact or an already-frozen sample:

| Record | Purpose | Frozen once persisted? |
|---|---|---|
| `RESEARCH_TIMING_RECORD` | Four independent timestamps for one research artifact's lifecycle | Yes — a correction is a new record, never a mutation (matches every other Phase 1-6 fact repository's append-only-by-identity convention) |
| `VALUE_OF_DELAY_ASSESSMENT` | Deadline/catalyst-window facts + a closed, deterministic `delay_status` | Yes |
| `REJECTED_IDEA_AUDIT_SAMPLE` + `REJECTED_IDEA_AUDIT_DRAW` | The ex-ante sampling rule, and the deterministic, outcome-blind act of applying it | Yes — see §3 below, this is the load-bearing integrity boundary |
| `REJECTED_IDEA_AUDIT_RECORD` | The later, semantically-classified audit outcome for one already-drawn candidate | Yes |

## 3. The sampling/draw split is the core integrity mechanism

`REJECTED_IDEA_AUDIT_SAMPLE` (the rule: population definition, sampling method, stratification, sample size, random seed, `preregistered_at`) and `REJECTED_IDEA_AUDIT_DRAW` (the rule's deterministic application, producing `sampled_rejected_candidate_ids`) are separate types, mirroring `ReferenceClassSpecification`/`ReferenceClassSelectionResult`'s own preregister-then-select split (§81.8) — and, at a finer grain, `HistoricalCase`/`CaseOutcome`'s structural separation, since the draw must be computed with **zero access to any candidate's later-realized outcome**. A future `RejectedIdeaAuditDrawer`-equivalent should take the same shape as `ReferenceClassSelector`: a pure function of the (already-frozen) sample rule and the (point-in-time) rejected-candidate population, with no outcome data ever passed in.

`sampling_method` (`SIMPLE_RANDOM`/`STRATIFIED_RANDOM`/`SYSTEMATIC`, or whichever closed vocabulary is chosen) and the exact default remain unresolved methodology decisions (§13-style, matching §81.8's own list) — this note does not pick one. `stratification_rules`, if used, need a typed, enforceable representation (not free text) — reusing `reference_class.MatchingCriterion`'s shape (named feature / operator / value) is a reasonable implementation choice, but Phase 7 should define its own equivalent type rather than importing `investment_engine.reference_class` directly, to avoid an unnecessary cross-package dependency between two otherwise-independent phases (mirroring why `investment_engine.reference_class` itself does not import `investment_engine.research`).

## 4. Later realized-outcome audit and its LLM boundary

`REJECTED_IDEA_AUDIT_RECORD` is produced **strictly after** its `REJECTED_IDEA_AUDIT_DRAW` is frozen, and only for ids that draw already fixed. It references (never copies) the original rejection's own recorded reasoning (`original_decision_reference_id`) and reserves (never builds) a link to the Phase 9 opportunity-set snapshot (`opportunity_set_snapshot_reference`).

`audit_outcome` is a closed six-member taxonomy — `GOOD_REJECTION` / `MISSED_DISCOVERY` / `BAD_RANKING` / `INSUFFICIENT_DATA` / `INCORRECT_THESIS_REJECTION` / `HINDSIGHT_ONLY_VISIBILITY` — defined in full in §81.12. No numeric research-quality score, hit rate, or aggregate audit metric is derived from it in this phase.

Classifying which of the six applies is genuinely semantic (distinguishing "the reasoning was flawed" from "the outcome was merely unknowable" is not reducible to a numeric rule without inventing an arbitrary one) — so this is handled by the **existing** §33.6 Postmortem Analyst role, extended rather than duplicated into a new LLM role, per CLAUDE.md's "keep the number of LLM components small" and §33's own instruction. The extension's boundary, per §81.12/§33.6:

- Never selects which candidates enter the sample (that is the deterministic draw's job, already done).
- Never re-litigates a candidate the draw did not already fix.
- Never judges merely from price/outcome magnitude alone (§33.6's pre-existing constraint).
- Never forces `INSUFFICIENT_DATA` into one of the other five categories merely to produce an answer.
- Must ground `audit_rationale` in the specific `outcome_evidence_reference_ids` and the specific original reasoning cited — never freestanding prose, never an invented reference (the same grounding discipline §81.18 established for the §29 comparator: TYPED INPUT → LLM → STRICT DETERMINISTIC VALIDATION → TYPED OUTPUT).
- Subject to the same word-boundary denylist every other role already uses (no BUY/SELL/HOLD, sizing, expected-value, Validated-Asymmetry, or scenario-probability language).

## 5. What remains genuinely unresolved (not decided by this note or by the spec edit)

1. The exact `sampling_method` default and its parameters (§81.12 leaves this explicitly unresolved, matching §81.8's own precedent for reference-class matching).
2. The exact `stratification_rules` typed representation (an equivalent-shaped, Phase-7-local type vs. some shared primitive) — an implementation-time choice, not a methodology one.
3. The precise `delay_status` closing-threshold (if one is ever preregistered) — absent one, `delay_status` only ever resolves to `NO_HARD_DEADLINE`/`WINDOW_OPEN`/`WINDOW_CLOSED`.
4. `population_definition`'s exact rule for "rejected/non-promoted" once a real decision taxonomy (§81.14: `BUY/ADD/HOLD/TRIM/EXIT/WATCH/AVOID/NO_ACTION`) and a Thesis object (§39) actually exist in code — today neither is implemented, so `subject_kind`/`subject_id` and `rejected_candidate_id` are necessarily opaque forward references.
5. How `opportunity_set_snapshot_reference` is populated before Phase 9 builds real snapshot construction — until then this field is reserved and may remain unset without blocking an audit record's other content.

## 6. Not started

§35.3 Validated-Asymmetry classification, §36/Phase 8 scenarios and scenario probabilities, expected value, position sizing, portfolio optimization, and any trading decision remain untouched. Phase 9's opportunity-set snapshot construction is referenced but not built.
