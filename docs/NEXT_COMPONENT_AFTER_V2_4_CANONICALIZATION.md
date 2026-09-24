# Next-Component Selection Review — After `methodology_v2.4` Canonicalization

**Status: DESIGN / ROADMAP DECISION ONLY.** No production code, schema, or canonical document is modified by this checkpoint. No Method Change RFC is drafted here.

**Branch:** `architecture/v2.4-reconciliation`, base commit `c5c9208` (the completed `methodology_v2.4` redesign, canonical-doc revision Slices 1-2, and the merged `methodology_versions` persistence work).

**Why this review exists:** `docs/IMPLEMENTATION_PLAN.md` §10.5 concluded neither `AnalysisTask` nor `methodology_trials` is currently ripe and recommended a methodology-RFC scoping step for Thesis Watch's trigger/materiality gate. This review does not accept that recommendation at face value — it re-derives the answer from first principles against six candidates (plus a check for anything more dependency-ready), using the eight evaluation criteria supplied, with special scrutiny of Thesis Watch, Attention, and Opportunity Cost specifically.

**Documents/code inspected directly for this review:** `docs/ENGINE_SPEC.md` §43 (Opportunity Cost), §44 (Portfolio Causal Model), §45 (Cross-Company Causal Graph), §46 (Thesis Watch), §56 (Outcome Evaluation) — full text of each, not summarized secondhand; `docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md` in full (the prior design review that first compared Thesis Watch against Decision Discipline); `src/investment_engine/forecasts/calendar.py`'s own module docstring (which explicitly names Thesis Watch as the owner of `ExpectedEvent.resolution_status` transitions); `src/investment_engine/thesis/thesis_version.py`'s `invalidation_conditions` field; `src/investment_engine/change_discovery/`'s materiality-gate mechanics (already known in detail from this session's own prior work). `docs/target_architecture.md` §10.2 and `docs/IMPLEMENTATION_PLAN.md` §10.2 for current SHIPPED/PARTIAL/DEFERRED state.

---

## Candidate evaluations

### 1. Thesis Watch (§46)

- **Current state:** no code exists. `ENGINE_SPEC.md` §46 gives only a 16-item monitored-variable bullet list and a trigger-flow diagram (`EVENT → WHICH THESIS VARIABLE CHANGED? → NEW EVIDENCE → UPDATED CAUSAL MODEL → UPDATED IMPLIED EXPECTATIONS → NEW SCENARIOS → NEW THESIS VERSION → HUMAN DECISION`) — no field-level schema, no trigger threshold, unlike §40's explicit field list for Decision Discipline.
- **Real use case today:** yes. The moment a `ThesisVersion` exists (already shipped) and new evidence relevant to that company arrives, there is a genuine, immediate, unanswered question: does this specific thesis need re-evaluation? Today that question can only be answered by a human manually re-running the whole Phase 5-9 pipeline by hand.
- **Satisfied dependencies:** `ThesisVersion` (Phase 9, shipped, and already carries `invalidation_conditions: tuple[str, ...]` — required, non-empty, "what would prove this thesis wrong," per its own docstring); `ChangeCandidate`/the Materiality Gate (Phase 2, shipped, already deterministic and already materiality-gated); `ExpectedEvent`/`EventResolutionStatus` (Phase 8's Expectation Calendar, shipped) — `forecasts/calendar.py`'s own module docstring states outright that transitioning a stored event's `resolution_status` from real observed evidence "is Thesis Watch (§46) territory," and that a resolved `ExpectedEvent` is never mutated in place, only recorded as a new, independent, append-only record; Decision Discipline (shipped) already consumes exactly "previous/new `ThesisVersion`" and today can only receive a manually-produced second version.
- **Missing dependencies:** none structural — every upstream producer this needs already exists and is shipped.
- **Unresolved methodology:** one narrow question (detailed in "Special scrutiny," below): given an already-materiality-gated signal (a promoted `ChangeCandidate`, or a newly-recorded unfavorable `ExpectedEvent`) for a company with an open thesis, does it automatically warrant re-evaluation of that specific thesis, or does it need a thesis-relevance filter — and if so, what does "relevant to this thesis" mean?
- **Premature-abstraction risk:** low, if scoped as recommended. Requires no `AnalysisTask`, no `CognitionAssignment`, no generic task queue, no learned routing, no graph infrastructure, no portfolio optimizer. The trigger-detection step is a small, deterministic filter over already-existing, already-typed objects.
- **Immediate unlocks:** the first automated producer of a second `ThesisVersion` — closing the loop between Discovery → Underwriting → Decision that today requires a human to notice something changed and manually re-run the pipeline by hand. Feeds Decision Discipline directly.
- **Recommended status: NEXT.**

### 2. Attention / Research Queue (§30-32)

- **Current state:** `research_timing/` provides a 3-state deadline/window check (`DelayStatus`) and preregistered rejected-idea-audit sampling — real, but partial, and neither is a task/prioritization substrate. No Research Queue, no Specialist Routing, no `AnalysisTask` exists.
- **Real use case today:** no. Nothing currently needs to rank multiple discovered candidates against each other for research time, because there is no live, continuously-running discovery pipeline generating a real backlog to prioritize — this is still a test-driven, library-shaped codebase, not an operating system with a real queue.
- **Satisfied dependencies:** Change Discovery (a real signal source exists) and `research_timing`'s timing envelope. That is architecture, not a task substrate.
- **Missing dependencies:** an Attention policy decision (how to rank/select among competing candidates) — explicitly not authorized to be invented by `ENGINE_SPEC.md` §82.10 ("no universal attention formula," "no learned attention allocator"). No real caller exists to consume an `AnalysisTask` even if one were built schema-only.
- **Unresolved methodology:** broad, not narrow — the entire "how does scarce cognition get allocated across competing candidates" question, which §82.10 explicitly defers pending real, prospective data this repository does not yet have.
- **Premature-abstraction risk:** **high.** Any real Attention slice would force exactly the deferred primitives (`AnalysisTask`, and eventually `CognitionAssignment`) `methodology_v2.4`'s own governance explicitly did not authorize.
- **Immediate unlocks:** none real yet — would sit unused.
- **Recommended status: DEFER — confirmed, not merely inherited from `IMPLEMENTATION_PLAN.md`.** It does **not** precede Thesis Watch. Thesis Watch's own trigger decision is a narrower, different kind of question (see "Special scrutiny," below) and does not require Attention infrastructure to exist first.

### 3. Opportunity Cost (§43)

- **Current state:** no code exists. §43's own text: "Capital allocation decisions should eventually compare: CURRENT POSITION vs. BEST AVAILABLE ALTERNATIVE... not merely: stock attractive?"
- **Real use case today:** conceptually important (directly serves the user's own capital-sequencing objective), but not actionable yet — see missing dependencies.
- **Satisfied dependencies:** `PortfolioSnapshot`/`Position` (§44 FACT half, shipped) gives "current position." That is the only satisfied half.
- **Missing dependencies (compounded, not singular):** Portfolio Risk's DERIVED half (for the current position's own shared-driver risk context); a contemporaneous, ranked opportunity set (`OpportunitySetSnapshot`, which itself needs a real Discovery/Attention ranking mechanism — see above — to know what the "best available alternative" even is); switching-friction methodology (spread/slippage/tax assumptions — `docs/IMPLEMENTATION_PLAN.md`'s own "Deferred methodology decisions" list names "exact execution/trading-cost assumptions" as explicitly open).
- **Unresolved methodology:** not one narrow question — at least three independent, compounded gaps (portfolio-risk formula, opportunity-set ranking, switching-cost assumptions), none of which this document or a single narrow RFC could resolve alone.
- **Premature-abstraction risk:** high indirectly — a real implementation would need `OpportunitySetSnapshot`, which itself depends on the same Attention-ranking gap Discovery/Attention has.
- **Immediate unlocks:** none — nothing downstream is currently waiting on Opportunity Cost specifically.
- **Recommended status: NOT CURRENTLY JUSTIFIED.** Its strategic importance to the user's own objective does not change that its inputs are not ready; scheduling it now would mean inventing several methodology surfaces at once, not resolving one.

### 4. Portfolio Risk — remaining DERIVED half (§44)

- **Current state:** FACT half shipped (`portfolio/snapshot.py`, `PortfolioSnapshot`/`Position`). `driver_clusters`, `shared_assumptions`, `normal_loss_estimate`, `bear_loss_estimate`, `correlation_context`, `risk_state` (`NORMAL`/`WATCH`/`BREAK`/`UNKNOWN`) are all unbuilt.
- **Real use case today:** real (protecting capital from correlated, unrecognized risk is a genuine, live concern), but not actionable without its own methodology.
- **Satisfied dependencies:** `PortfolioSnapshot`/`Position` (shipped) supply the positions themselves.
- **Missing dependencies:** a driver-cluster identification rule, a loss-estimate formula, a correlation methodology, and `risk_state` transition rules — four separate, genuine methodology inventions bundled into one spec section, none narrow.
- **A narrower slice was explicitly considered and rejected:** a human-asserted, caller-supplied `driver_clusters` field (mirroring `Position.portfolio_weight`'s own "caller-asserted fact, never computed" precedent) was considered as a possible FACT/JUDGMENT-only escape hatch, the same way `PortfolioSnapshot` Slice 1 avoided inventing risk methodology. It was rejected: unlike `portfolio_weight`, `target_architecture.md`'s own component table explicitly frames `driver_clusters` as an *inferred, LLM-assisted clustering output* ("Det, LLM-assisted clustering"), not a caller-supplied fact. Redefining it as a bare JUDGMENT field to dodge the methodology question would itself be "silently changing a scoring definition" (CLAUDE.md's own prohibition) — not a legitimate narrow slice.
- **Unresolved methodology:** broad (four-part), not narrow.
- **Premature-abstraction risk:** low structurally (no generic infrastructure needed), but the methodology surface itself is too large for "one decision boundary."
- **Immediate unlocks:** Opportunity Cost's "current position" risk context.
- **Recommended status: READY AFTER a methodology RFC — but that RFC is not the smallest available next step** (see comparison against Thesis Watch, below).

### 5. Cross-Company Causal Graph (§45)

- **Current state:** no code exists. §45's own text: "Build gradually," with edge types listed as merely "possible," no closed schema.
- **Real use case today:** real in principle (second-order candidate discovery — "a change at company A may create an opportunity at B or C") but compounded by an unresolved data-modeling question, not just a methodology one.
- **Satisfied dependencies:** Change Discovery (a real per-company change signal exists to propagate from).
- **Missing dependencies:** the `company_relationships` category decision (FACT vs. INFERENCE — an explicit, still-open `data_model.md` §7 question, itself deferred "until Phase 13 is actually built," i.e., deferred to this very component) **plus** its own edge-type/propagation methodology.
- **Unresolved methodology:** two-layered — a data-modeling categorization question stacked on top of a genuine methodology question, neither narrow.
- **Premature-abstraction risk:** moderate — "gradual" graph-building risks becoming exactly the kind of generic graph infrastructure the anti-overengineering discipline warns against if not tightly scoped.
- **Immediate unlocks:** second-order discovery candidates (a real but not urgent capability).
- **Recommended status: NOT CURRENTLY JUSTIFIED.**

### 6. Outcome & Learning / counterfactual outcome methodology (§56, §42's 30/90/180)

- **Current state:** no code beyond `DecisionCounterfactual`'s own atomic-path schema (§42, shipped) and `research_timing.rejected_idea_audit`'s sampling mechanism. §56 itself (30/90/180-day evaluation, `56.1`-`56.6`) has zero implementation and, per its own text, gives only category labels ("Did operating reality evolve as predicted?"), no formula for any of them.
- **Real use case today:** **no, and this is a different KIND of blocker than every other candidate.** §56 evaluation requires (a) real, already-made capital decisions and (b) 30/90/180 real elapsed days since each. This repository is confirmed greenfield (`docs/current_system_audit.md`) with zero real investment decisions ever made. No amount of design or methodology work can manufacture the elapsed time this needs — it is a temporal blocker, not a methodological one.
- **Satisfied dependencies:** `DecisionCounterfactual` schema only.
- **Missing dependencies:** real decisions + real elapsed time (structurally unavailable); the market-truth layer (§81.2, `corporate_actions`/`security_return_observations`, unbuilt); factor attribution (§81.11-12, unbuilt).
- **Unresolved methodology:** calibration/attribution formulas, entirely unspecified beyond category labels.
- **Premature-abstraction risk:** would likely require premature learning/evaluation schemas if forced now.
- **Immediate unlocks:** none reachable yet regardless of design work done today.
- **Recommended status: NOT CURRENTLY JUSTIFIED — the least ready of any candidate evaluated**, since its blocker (elapsed real time) cannot be resolved by any RFC or design slice at all.

### Anything more dependency-ready than these six?

Checked and found equally or less ready: Judgment Dataset/Human Labels (§47-49, needs real human labeling activity, none exists); Regime/Crash Warning Monitor (multiple undefined warning-family methodologies, unrelated to `methodology_v2.4`); `methodology_trials` (re-confirmed per `docs/IMPLEMENTATION_PLAN.md` §10.5 — no real trial exists to bootstrap). None is more dependency-ready than Thesis Watch.

---

## Special scrutiny: Thesis Watch

**What Thesis Watch currently means under §46 and its neighbors:** a trigger-flow automation layer that, on detecting a relevant event, walks a thesis back through the already-existing pipeline (new evidence → updated causal model → updated implied expectations → new scenarios → new `ThesisVersion` → human decision) rather than requiring a human to manually re-run each Phase 5-9 step by hand. §46 itself specifies no schema and no trigger rule — only the 16-category monitored-variable list and the flow diagram.

**The exact unresolved trigger problem:** not "how do we detect that something changed" (Change Discovery and the Expectation Calendar already solve that, fully deterministic and already materiality-gated at the company level) — it is "given that something *company-material* has already been detected, does it also matter to *this specific thesis*." A company can have a real, material change (say, a regulatory filing about an unrelated product line) that is completely irrelevant to a given thesis's own causal story. Conflating "material to the company" with "material to this thesis" would be a real error this component must not make.

**Do existing Change Discovery, Forecast/Expectation Calendar, Thesis, and Decision Discipline already supply enough upstream data? Yes, essentially completely:**
- Change Discovery supplies an already-materiality-gated, per-company signal (`ChangeCandidate`, `status=PROMOTED`).
- The Expectation Calendar supplies an already-typed, closed-vocabulary resolution signal (`ExpectedEvent.resolution_status ∈ {OCCURRED, DELAYED, FAILED_TO_OCCUR, UNKNOWN}`), append-only — a new, unfavorable resolution is a new record, never a mutation, per `forecasts/calendar.py`'s own explicit design.
- `ThesisVersion` already carries `invalidation_conditions` (required, non-empty, free-text — "what would prove this thesis wrong") and `expected_catalyst_window`/`expected_fundamental_realization_period` — a thesis-specific, already-stated relevance surface to match an incoming signal against.
- Decision Discipline already consumes exactly "previous/new `ThesisVersion`" and is fully agnostic to how the second version was produced.

**Can Thesis Watch be built without `AnalysisTask`/an Attention Queue? Yes.** Its trigger decision operates over a small, already-enumerated set (currently-open theses matched against one incoming, already-materiality-gated signal) — a per-thesis binary relevance gate, not a ranking/prioritization problem across competing candidates. It is conceptually adjacent to Attention (both are "does this deserve engagement") but structurally much narrower: no queue, no scoring, no competing-candidate ranking.

**Does its trigger logic risk duplicating Change Discovery? Only if scoped incorrectly.** Thesis Watch must never re-decide company-level materiality — it must consume Change Discovery's `PROMOTED` output as a given, upstream fact, and add only the thesis-relevance layer on top. This is exactly why "materiality relative to thesis state" (the user's own framing) is the right principle: Change Discovery's materiality is company-relative and generic; Thesis Watch's relevance question is thesis-relative and specific to that thesis's own stated causal story.

**What should it detect (subset assessment):**
- **Thesis-relevant evidence change** (via `ChangeCandidate`) — in scope, most direct mechanism.
- **Forecast/milestone deviation** (via `ExpectedEvent` resolution) — in scope; explicitly named as this component's own territory by already-shipped code.
- **Invalidation/falsifier events** — in scope, and arguably the *primary* mechanism: matching an incoming signal against a thesis's own already-stated `invalidation_conditions` is the most directly thesis-specific test available, requiring no new evidence ontology.
- **Material expectations change** (consensus/`ExpectationsGap` movement) — **recommended for exclusion from the first RFC's scope.** No "significant expectations move" threshold exists anywhere (the Reverse-Expectations engine has no materiality concept of its own), making this meaningfully less ready than the other three. Defer to a later Thesis Watch extension once the first, narrower version is running.

**If Thesis Watch is next, the exact Method Change RFC question (not solved here):** *Given an already-materiality-gated company-level signal (a promoted `ChangeCandidate`, or a newly-recorded `ExpectedEvent` resolving `DELAYED`/`FAILED_TO_OCCUR`) for a company with at least one open `ThesisVersion`, what rule decides whether that signal is relevant enough to that specific thesis to trigger re-evaluation — should it be matched against the thesis's own free-text `invalidation_conditions` (and if so, by what mechanism: exact reference by id, a bounded semantic-match role, or mandatory human confirmation), should it require a human gate before any re-evaluation is triggered at all, or is a different, narrower thesis-relevance test appropriate — and should this first version cover only `ChangeCandidate`/`ExpectedEvent`-driven triggers, deliberately excluding expectations-movement triggers until the Reverse-Expectations engine has its own materiality concept?*

---

## Special scrutiny: Attention

Re-examined specifically for whether it should precede Thesis Watch, not dismissed by architectural-importance alone. Finding: it should **not** precede Thesis Watch. It still lacks a real task substrate or caller — no Research Queue, no Specialist Routing, and nothing in the current codebase would consume an `AnalysisTask` even if one existed schema-only, unlike `methodology_versions` (which had three real historical facts) or `PortfolioSnapshot` (which represents real, structurally-needed holdings data). Building any real Attention slice now would force exactly the deferred `AnalysisTask`/`CognitionAssignment` primitives `methodology_v2.4`'s own governance (`ENGINE_SPEC.md` §82.10) explicitly withheld authorization for. Thesis Watch's own trigger decision, while conceptually attention-adjacent, is structurally narrower (a per-thesis binary gate over an already-small, already-enumerated set, not a cross-candidate ranking problem) and does not require Attention infrastructure as a prerequisite.

---

## Special scrutiny: Opportunity Cost

Re-examined given its strategic importance to the user's own capital-sequencing objective. Finding: it remains blocked on **three compounded, independent inputs**, not one narrow question — Portfolio Risk's DERIVED half (unresolved), a contemporaneous ranked opportunity set (which itself depends on the same Discovery/Attention ranking gap), and switching-friction/execution-cost assumptions (explicitly named as still-open in `docs/IMPLEMENTATION_PLAN.md`'s own "Deferred methodology decisions" list). Its economic importance to the user does not change that none of its three inputs is ready; scheduling it now would require inventing several methodology surfaces simultaneously rather than resolving one narrow question, which is precisely the pattern this review is designed to avoid recommending.

---

## Recommendation

**Thesis Watch's trigger/materiality gate (§46) is confirmed as the next methodology/design slice — the same conclusion `docs/IMPLEMENTATION_PLAN.md` §10.5 reached, now independently re-derived rather than merely inherited.**

**Why it dominates every alternative at the current repository state:** it is the only candidate whose full dependency chain is already shipped (Change Discovery, Expectation Calendar, `ThesisVersion` with its own `invalidation_conditions`, Decision Discipline) and whose remaining gap is a single, narrow, well-posed relevance question rather than a compounded or temporally-impossible blocker. Attention is blocked on real infrastructure it does not yet have a caller for; Opportunity Cost and Portfolio Risk are each blocked on multiple, unresolved methodology surfaces; Cross-Company Causal Graph is blocked on a data-modeling categorization question stacked on its own methodology gap; Outcome & Learning is blocked on elapsed real time no design work can manufacture. Thesis Watch alone reduces to one decision boundary, directly answers one of the engine's core scarce-resource questions ("does a thesis need re-evaluation"), and — done correctly — introduces no premature abstraction at all.

**What is explicitly NOT next:** Attention/Research Queue (`AnalysisTask` remains unauthorized and callerless); Opportunity Cost (three compounded blockers); Portfolio Risk's DERIVED half (four-part methodology surface, no legitimate narrow slice found); Cross-Company Causal Graph (categorization question plus methodology); Outcome & Learning/counterfactual outcome methodology (blocked on elapsed real time, the least ready of all candidates); `methodology_trials` (per `docs/IMPLEMENTATION_PLAN.md` §10.5, unchanged).

**The methodology question that needs resolution** is stated in full in "Special scrutiny: Thesis Watch," above — in short: how should an already-materiality-gated, company-level signal be filtered for relevance to one specific, already-open thesis, using that thesis's own stated `invalidation_conditions` as the primary relevance surface, with expectations-movement triggers deliberately excluded from this first version's scope.

**What implementation becomes possible immediately once that methodology is approved:** a deterministic Thesis Watch trigger-evaluation function (no LLM required for the gate itself, though the underlying causal-model/scenario re-analysis it initiates still uses the existing Phase 5 LLM roles) that, for a given open `ThesisVersion` and an already-promoted `ChangeCandidate` or newly-resolved `ExpectedEvent`, returns whether re-evaluation is warranted — directly unlocking the first automated path to a second `ThesisVersion`, and with it, the first automated input to Decision Discipline that a human did not have to manually assemble by hand.
