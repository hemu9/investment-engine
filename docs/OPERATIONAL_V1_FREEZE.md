# Operational V1 Freeze Checkpoint

**This is a documentation-only checkpoint. No production code, no methodology, and no prior design document is modified or redesigned by this file.**

---

## 1. Freeze record

| Field | Value |
|---|---|
| Master commit (this freeze) | `20c5a7f0b6c416dd91744fb437211e2035eb6867` (`20c5a7f`) |
| Active methodology version | `methodology_v2.4` (approved 2026-09-23, `docs/METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md`; unchanged by any work in this checkpoint) |
| Full test suite | **1671/1671 passing** |
| Date of freeze | 2026-09-26 |

---

## 2. `OPERATIONAL_V1_STRUCTURALLY_COMPLETE` — definition and confirmation

**Definition:** the engine can carry a single, real (non-fixture) investment opportunity through every stage of `docs/OPERATIONAL_V1_COMPLETION_REVIEW.md` Part 7's own walkthrough — discovery, evidence, research, underwriting, thesis, decision (linked to real portfolio state), and eventual outcome/postmortem — with every stage producing a frozen, auditable artifact or an explicit, recorded human decision, and with point-in-time reconstruction holding throughout. It does **not** mean every capability named anywhere in `docs/ENGINE_SPEC.md` is built; it means the three items that specifically blocked an end-to-end run are closed and nothing else in the reviewed system structurally blocks one.

**Confirmed true as of `20c5a7f`.** All three `MUST_BUILD_BEFORE_V1` items named in `docs/OPERATIONAL_V1_COMPLETION_REVIEW.md` Part 4/Part 6/Part 10 are closed, verified by direct import against this exact commit (not by re-reading a design doc's intent):

| Gap | Status | Where |
|---|---|---|
| Gap 3 — minimal Outcome/postmortem capability | **Closed** | `investment_engine.outcomes` (`DecisionOutcome`, `PostmortemAssessment`) — `docs/OUTCOME_POSTMORTEM_V1_DESIGN.md` |
| Gap 1 — Discovery → Research input bridge | **Closed** | `investment_engine.research.discovery_bridge` (`bridge_change_candidate_to_evidence`, `bridge_open_world_lead_to_evidence`) — `docs/DISCOVERY_RESEARCH_BRIDGE_V1_DESIGN.md` |
| Gap 2 — Decision ↔ Portfolio-state linkage | **Closed** | `HumanDecision.portfolio_context: Optional[PortfolioContext]` — `docs/DECISION_PORTFOLIO_LINKAGE_V1_DESIGN.md` |

`docs/OPERATIONAL_V1_COMPLETION_REVIEW.md` itself names **exactly** these three items as `MUST_BUILD_BEFORE_V1` (Part 4) and no others; that document is not edited by this checkpoint, and no re-review of the wider codebase was performed to search for a fourth one — this checkpoint records that the three previously identified are closed, not that a fresh audit found zero gaps of any kind.

---

## 3. The end-to-end V1 flow (as it now actually runs)

This updates `docs/OPERATIONAL_V1_COMPLETION_REVIEW.md` Part 7's own walkthrough to reflect the three gaps now closed — restated here, not redesigned:

1. A real `SourceDocument`/`SourceChunk` is PIT-ingested (`point_in_time`, real since Phase 1).
2. A real opportunity is identified: either `change_discovery.discovery_engine.ChangeDiscoveryEngine.evaluate()` produces a `PROMOTED ChangeCandidate` from real metric history, or `open_world_discovery.state_inception.extract_state_inception_leads` (or a human) produces an `OpenWorldDiscoveryLead` from real evidence, followed by **explicit human nomination** — a person assigning/confirming `company_id`/`security_id` for the lead, never inferred by any code (`docs/DISCOVERY_RESEARCH_BRIDGE_V1_DESIGN.md` §6).
3. `research.discovery_bridge.bridge_change_candidate_to_evidence` / `bridge_open_world_lead_to_evidence` resolves the real `SourceDocument`s already named on that discovery object and calls the existing `EvidenceExtractor.extract()`, producing real, persisted `ResearchClaim`s carrying `change_candidate_id` or the new `open_world_discovery_lead_id` provenance field.
4. `CausalAnalyst.analyze()` produces a real `CausalAnalysis` from those claims. `SurvivalRealityAssessor`, `ExternalValidationAnalyst`, and (only if a real, separately-computed `ExpectationsGap` already exists) `ExpectationsAnalyst` run as relevant; `AdversarialAnalyst` and `ResearchSynthesizer` both consume the real `CausalAnalysis`, producing a real `ResearchSynthesis`.
5. A human authors a real `ScenarioSet` (Bull/Base/Bear) referencing `causal_analysis_id` directly — `ResearchSynthesis` is not the underwriting hand-off (`docs/DISCOVERY_RESEARCH_BRIDGE_V1_DESIGN.md` §9 confirms this by direct schema inspection) — producing a real `PayoffAssessment`.
6. A human authors a real `ThesisVersion` referencing `scenario_set_id`/`validated_asymmetry_assessment_id` and, optionally, `research_synthesis_id`, with non-empty `invalidation_conditions`.
7. A human records a real `HumanDecision`: one of the 8 defined actions, a required `decision_reason`, linked to the `ThesisVersion`, and — via the new `portfolio_context` — linked to the real, contemporaneous `PortfolioSnapshot`/`Position` state, naming an honest, caller-asserted intended action (never an assertion that it was executed).
8. Execution happens **entirely outside** the engine, unchanged — the engine never places trades.
9. Later, a new `PROMOTED ChangeCandidate` or resolved `ExpectedEvent` may trigger a real `ThesisWatchEvaluation`; a human reads its materiality judgment and, if warranted, manually authors a new `ThesisVersion` through the existing Thesis package (the declared V1 human step — §5 below).
10. After real time has passed, a human gathers the real, already-existing PIT facts (price observations, any relevant `Forecast`/`ExpectedEvent`, any later `ThesisVersion`) and constructs a real `DecisionOutcome`, then a `PostmortemAssessment` judging outcome quality, process quality, thesis/forecast accuracy, and attribution — independently of one another, per that design's own category separation.

**Expected artifacts after one full run:** `SourceDocument`/`SourceChunk`, a `ChangeCandidate` or `OpenWorldDiscoveryLead` (plus a recorded nomination decision for the latter), `ResearchClaim`s, `CausalAnalysis`, `ResearchSynthesis` (plus intermediate role outputs), `ScenarioSet` + `PayoffAssessment`, `ThesisVersion`, `HumanDecision` (linked to both thesis and portfolio state), optionally a `DecisionCounterfactual`, one or more `ThesisWatchEvaluation`s over time, and eventually a `DecisionOutcome` + `PostmortemAssessment`.

---

## 4. Full-suite verification performed for this freeze

- Merged `operational-v1/decision-portfolio-linkage` (`e55c47c`) into `master` with `--no-ff` → `20c5a7f`.
- Ran the full suite on `20c5a7f`: **1671/1671 passing.**
- Directly imported `investment_engine.outcomes`, `investment_engine.research.discovery_bridge`, and `investment_engine.decision.human_decision.PortfolioContext` against this exact commit to confirm all three gap closures are physically present on `master`, not merely claimed by an earlier design document.
- Confirmed `docs/OPERATIONAL_V1_COMPLETION_REVIEW.md` names exactly three `MUST_BUILD_BEFORE_V1` items (Part 4) and no fourth.
- Pushed `master` to `origin`.

---

## 5. Explicit human judgment boundaries

These are not gaps — they are `docs/ENGINE_SPEC.md`'s own stated design ("Human judgment remains a deliberate part of the system where specified"), confirmed real and load-bearing at each point:

| Point in the flow | Human judgment recorded as |
|---|---|
| Open-world discovery identity assignment | The explicit `company_id`/`security_id` arguments passed to `bridge_open_world_lead_to_evidence` — never inferred |
| Scenario content authorship (Bull/Base/Bear assumptions, valuation ranges) | `ScenarioSet.branches` — a documented Phase 8 design decision, no Scenario Builder function exists or is intended |
| Thesis authorship (horizon, invalidation conditions) | `ThesisVersion.invalidation_conditions`/`thesis_horizon_rationale` |
| The capital decision itself | `HumanDecision.decision_action`/`decision_reason`, and now `portfolio_context.intended_change_description`/`intended_target_quantity` |
| Re-thesis triggering | A human reading a `ThesisWatchEvaluation`'s materiality judgment and manually authoring a new `ThesisVersion` — `ThesisWatchEvaluation` is, and remains, a terminal record; nothing constructs a new `ThesisVersion` from it automatically |
| Outcome/postmortem classification | Every field on `PostmortemAssessment` (`outcome_quality`, `process_quality`, directional judgments, `attribution_status`) — none inferred from `DecisionOutcome`'s own return figures |

---

## 6. Intentionally deferred capabilities (not blockers)

Each of these was already classified in `docs/OPERATIONAL_V1_COMPLETION_REVIEW.md` Part 4/Part 5 as `CAN_BE_EXPLICIT_HUMAN_STEP`, `POST_V1_ENHANCEMENT`, or `NOT_CURRENTLY_JUSTIFIED` — restated here for the freeze record, not redecided:

- **Open-World multi-pass extraction** — designed and evaluated this session's own prior work (`docs/OPEN_WORLD_DISCOVERY_EXTRACTION_CONSISTENCY.md`); recorded as a legitimate future optimization, not required for V1.
- **Open-World lead promotion methodology** — deliberately deferred; V1 runs on capture-only leads plus explicit human nomination.
- **Attention / Research Queue** — not built; a human manually queues research. Explicitly unauthorized by `methodology_v2.4`'s own addendum (§82.10).
- **Opportunity Cost** — not built; human judgment substitutes.
- **Portfolio Risk DERIVED half** (`risk_state`/`driver_clusters`/loss estimates) — not built; `PortfolioSnapshot`/`Position` remain FACT-tier only, blocked on its own unresolved methodology RFC, unrelated to `methodology_v2.4`.
- **Cross-Company Causal Graph** — not built; not needed for a single-thesis, human-mediated loop.
- **`ExpectedEvent` automatic caller integration** — real, non-test consumers exist (`research/survival.py`, `forecasts/confirmability.py`, `forecasts/catalyst_alignment.py`, `thesis_watch/evaluation.py`), but no live/automatic resolution driver exists anywhere; a human or scheduled batch step invoking the evaluator on demand is the accepted V1 answer.
- **Automated Thesis Watch re-thesising** — `ThesisWatchEvaluation` remains a terminal record by design (§5 above); automating construction of a new `ThesisVersion` from it is explicitly not done.
- **Regime / Crash Warning** — not built, no references anywhere in the codebase.
- **`AnalysisTask` / `CognitionAssignment`** — explicitly not authorized by the `methodology_v2.4` addendum (§82.10); independently re-examined and rejected twice in `docs/IMPLEMENTATION_PLAN.md` for having zero real rows and zero real callers.
- **Comparative Cognition** — no references anywhere in the codebase; not built.
- **Automated attribution** — `PostmortemAssessment.attribution_status` is a closed, human-judged categorical status (`IDENTIFIED`/`PARTIALLY_IDENTIFIED`/`UNDERIDENTIFIED`/`NOT_EVALUABLE`); no automatic PnL-fraction or skill/luck split exists or is planned.
- **Portfolio optimization / trading** — no optimizer, no autonomous sizing, no execution/trading integration exists anywhere; execution remains entirely external to the engine (§1/§41/§78 item 35, and `methodology_v2.4`'s I12).

---

## 7. Known limitations that are NOT blockers

Disclosed explicitly, per this session's own design docs, so they are not mistaken for defects:

- **No cash/capital representation exists anywhere.** `PortfolioSnapshot`/`Position` represent security holdings only; "cash available" cannot be checked or recorded by this engine at all (`docs/DECISION_PORTFOLIO_LINKAGE_V1_DESIGN.md` §6). A human's own knowledge of available capital remains entirely outside the engine.
- **`Position` cross-snapshot continuity is undefined.** Whether "100 shares of ACME" in one snapshot is "the same" logical position as in an earlier one is explicitly unrepresented — no continuity or comparison convention is specified anywhere.
- **Closed-world Change Discovery's real metric-observation extraction from real documents does not exist** — `ChangeDiscoveryEngine.evaluate()` is real and deterministic but requires real metric history nothing in the system currently produces from real documents; Open-World Discovery or manual nomination already originate real opportunities regardless.
- **`ExpectationsAnalyst` depends on a real, separately-computed `ExpectationsGap`** (Phase 4, reverse-DCF) that this session's work does not produce; every downstream consumer (`AdversarialAnalyst`, `ResearchSynthesizer`) already treats it as legitimately `Optional`, so a V1 run is not blocked by its absence.
- **`DecisionCounterfactual` 30/90/180-day outcome evaluation is not built** — the ledger records alternative paths at decision time only; a `PostmortemAssessment` may reference frozen counterfactual paths but never computes an outcome for them, per that record's own already-documented, still-unresolved execution/trading-cost blocker.
- **`DecisionOutcome`'s `sector_relative_return`/`max_drawdown`/`max_favorable_excursion` are not built** — no sector registry or intraday price series exists; an explicit, disclosed scope reduction in `docs/OUTCOME_POSTMORTEM_V1_DESIGN.md` §5.
- **No correction/re-claim mechanism exists for a `DecisionOutcome` discovered to be wrong after the fact** — an explicit, disclosed V1 boundary (`docs/OUTCOME_POSTMORTEM_V1_DESIGN.md` §9); no real need has been demonstrated yet.
- **No `decision_action`-conditional hard requirement exists on `PortfolioContext`** (e.g. `EXIT` does not require `existing_position_id`) — a documented convention, not a schema invariant, per `docs/DECISION_PORTFOLIO_LINKAGE_V1_DESIGN.md` §4/§6.

None of the above blocks a real, single-thesis, human-mediated end-to-end run. Each is either a genuinely separate concern with its own future decision point, or a limitation whose absence is honestly representable (an honest `None`/absence) rather than silently papered over.

---

## 8. `ARCHITECTURE_FROZEN_BY_DEFAULT`

**Stated explicitly: the architecture is frozen by default as of this checkpoint.** Future changes to it should normally originate from one of:

- live-use friction (a real run hits a wall this design didn't anticipate);
- an observed failure (something in production behaves wrong, not merely "could theoretically be improved");
- a controlled evaluation (Phase 11's own outcome-evaluation machinery showing a specific capability would measurably help, per `docs/ENGINE_SPEC.md`'s own "a complicated system must outperform a simpler system to justify its existence," Principle 9);
- or a concrete operational requirement (a real, present need, not an imagined future one — mirroring the exact test already applied and re-applied to reject `AnalysisTask`/`methodology_trials` in `docs/IMPLEMENTATION_PLAN.md`: "zero real rows and zero real callers... schema for its own sake").

This checkpoint does not itself propose, imply, or schedule any future change. It records that the three items structurally required for a first real end-to-end run are closed, and that everything else deliberately deferred remains deliberately deferred, pending exactly one of the four triggers above — never merely because more capability could be imagined.

---

## 9. Confirmation

No production code was written or modified by this checkpoint. No design document (`docs/OUTCOME_POSTMORTEM_V1_DESIGN.md`, `docs/DISCOVERY_RESEARCH_BRIDGE_V1_DESIGN.md`, `docs/DECISION_PORTFOLIO_LINKAGE_V1_DESIGN.md`, `docs/OPERATIONAL_V1_COMPLETION_REVIEW.md`) was edited or redesigned. `methodology_v2.4` is unchanged. No deferred item listed in §6 is characterized as a defect — each is recorded exactly as it was already classified, with the reason it remains deferred stated plainly. This document is the entire output of this task.
