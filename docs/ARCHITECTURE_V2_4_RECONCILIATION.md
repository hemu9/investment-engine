# Architecture V2.4 Reconciliation

**Status: DESIGN/RECONCILIATION ONLY. No production code, schema, or canonical document was modified to produce this file.**

**Input treated as immutable:** `docs/rfcs/ARCHITECTURE_REVISION_RFC_V2_4_COMPRESSED_CORE.md` (1799 lines, read in full; not edited).

**Branch:** `architecture/v2.4-reconciliation`, based on `master` at `0491dae` (which already includes the RFC file and the merged Portfolio Snapshot Slice 1 work at `1aacbc4`).

**Method:** the RFC, `docs/ENGINE_SPEC.md` + `docs/IMPLEMENTATION_PLAN.md` + `docs/target_architecture.md` + `docs/data_model.md` + all four `docs/METHOD_CHANGE_RFC_*.md` + `docs/current_system_audit.md` + `docs/migration_plan.md` + `docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md` + `CLAUDE.md`, and every non-`__init__.py` file across all 16 `src/investment_engine/` packages plus their matching Phase checkpoint docs, were each read in full (in four parallel research passes) before this document was written. `decision/`, `counterfactuals/`, `portfolio/` were already known in detail from this session's own prior work (Decision Discipline, Counterfactual Ledger, Portfolio Snapshot Slice 1) and were spot-verified, not re-surveyed from scratch.

---

## A. Current implemented architecture

Sixteen packages under `src/investment_engine/`, corresponding to ENGINE_SPEC.md Phases 0.5–9 plus three out-of-band (unnumbered) components, all merged to `master`:

| Package | Phase / § | Purpose |
|---|---|---|
| `point_in_time/` | Phase 1, §8-9,§15-17 | Identity, documents, metrics, evidence lineage, data health, universe snapshots, the PIT query engine (`AsOfMode`, `resolve_current_per_key`, `AppendOnlyStore`) |
| `change_discovery/` | Phase 2, §17-21 | Deterministic materiality/discovery gate per (company, security, metric) |
| `repricing/` | Phase 3, §22-23 | Event repricing + long-term rerating, deterministic |
| `expectations/` (top-level) | Phase 4, §24-25 | Reverse-DCF solver → `ExpectationsGap`, deterministic |
| `research/` | Phase 5, §33 | Seven LLM-assisted analyst roles (evidence extractor, causal, expectations, external validation, survival, adversarial, synthesizer), each deterministic-validated |
| `reference_class/` | Phase 6, §28-29,§81.8 | Preregistered base-rate/outside-view engine |
| `inside_outside_view/` | Phase 6 (bridge), §29,§33.7 | Compares one `ResearchSynthesis` against one `ReferenceClassSelectionResult` |
| `research_timing/` | Phase 7, §30-31,§81.12-14 | Research timing envelope, delay/window status, preregistered rejected-idea audit sampling |
| `underwriting/` | Phase 8, §35-36,§81.9 | Scenario sets, omitted-risk completeness, payoff-asymmetry judgment |
| `forecasts/` | Phase 8, §35.3,§37-38 | Expectation calendar, forecast ledger, catalyst alignment, confirmability, mispricing, the deterministic Validated-Asymmetry classifier |
| `thesis/` | Phase 9, §39 | `ThesisVersion` — versioned, reference-only aggregation of Phases 5-8 |
| `decision/` | unnumbered (§40-41) | `HumanDecision`, `DecisionExecutionContext`, `thesis_comparison` (old/new thesis, probabilities, implied expectations) |
| `counterfactuals/` | unnumbered (§42) | `DecisionCounterfactual` — one atomic counterfactual path per record |
| `portfolio/` | §44 FACT half only | `PortfolioSnapshot`/`Position`, independently identified, own system-time envelope |
| `external_components/` | Phase 0.5, §10-14 | Component adapter contract, acceptance criteria/suite, shadow comparator, evaluation report — **not** investment methodology; governs third-party/library integration |

**Not implemented as any package:** Research Queue/Specialist Routing (§30-32, "Attention" proper), Portfolio Risk's DERIVED half (§44 driver_clusters/risk_state), Cross-Company Causal Graph (§45), Thesis Watch (§46), the entire Learning Architecture (§47-63: human labels, blind evaluation, missed-opportunity outcome auditing beyond the audit-*sampling* mechanism, outcome evaluation, error taxonomy, model disagreement protocol, research metrics), Opportunity Cost (§43), `methodology_versions`/`methodology_trials` persistence (§64-65,§81.7 — confirmed by grep: no code anywhere constructs these), Regime/Crash Warning Monitor (no §-number, `regime_warnings` schema still an explicit placeholder in `data_model.md`).

**Architectural conventions already load-bearing across all sixteen packages** (verified, not assumed): every persisted record is an immutable frozen dataclass; every repository validates local invariants in `__post_init__` *and* independently re-validates the same invariants plus referential integrity in `add()` (defense-in-depth against post-construction tampering); every cross-record PIT check reuses `point_in_time.temporal`'s `require_dependent_not_before_dependency`/`AsOfMode`/`resolve_current_per_key`, never a bespoke reimplementation; every LLM-assisted role follows `typed input → opaque semantic_fn → allowlist schema validation → typed output`, with a denylist blocking investment-conclusion-shaped free text as defense-in-depth on top of the allowlist; UNKNOWN/refused/non-answer states are first-class constructible outputs everywhere, never defaulted away.

---

## B. Keep unchanged

These already satisfy the RFC's stated requirements and should not be rebuilt or reframed as "new":

- **I1 (point-in-time truth):** `point_in_time.temporal`'s `AsOfMode.RESEARCH`/`AsOfMode.OPERATIONAL_REPLAY`, `resolve_current_per_key`/`resolve_current_state_per_key`, `AppendOnlyStore`. This module *is* the RFC's cross-cutting "Point-in-Time Truth contract" — the RFC names this as underlying all domains but gives it no schema of its own, and it needs none: the schema already exists and every downstream package composes with it rather than reimplementing it.
- **I2 (category separation):** `data_model.md`'s FACT/DERIVED/INFERENCE/JUDGMENT scheme, enforced at the *field* level (not just table level) — `MetricValueCategory`, `ResearchClaim.category`, `ThesisVersion`'s explicit per-field tagging in its own design doc. INFERENCE/JUDGMENT metric categories remain deliberately unconstructible until a real producer exists — a discipline, not a gap.
- **I3 (cognition is not evidence):** enforced pervasively and specifically in `research/*` — every claim requires a citation, every role has a word-boundary denylist against investment-conclusion text, evidence lineage is composed by reference, never duplicated. Nothing here needs to change for AI-authored perspectives; the gap is the *human*-authored counterpart (see D).
- **I4 (UNKNOWN is first-class):** `SurvivalStatus.UNKNOWN`, `IdentifiabilityStatus.UNDERIDENTIFIED`, `ComparisonState.INSUFFICIENT_REFERENCE_CLASS`, `MaterialityStatus`'s five non-answer states, `ValidatedAsymmetryOutcome`'s explicit named refusal reasons (never a forced weakest-class default). The pattern is already the house style; only the RFC's exact new vocabulary (`NOT_COMPARABLE`, `NOT_EVALUABLE`) is new terminology to adopt in future Comparative-Cognition/Edge work specifically.
- **I5 (immutability):** universal frozen-dataclass, append-only, no-update-ever convention.
- **I6 (evidence independence demonstrated, not counted):** `point_in_time.evidence_lineage.assess_independence` — a real, previously-corrected bug (independence used to be wrongly inferred from `is_primary_observation` alone; now requires an explicit `evidence_independence_group` or a resolvable origin chain) makes this the strongest existing precedent for the RFC's own "evidence independence is demonstrated, not counted" language, worded almost identically.
- **I7 (downstream cannot contaminate upstream):** empirically confirmed by both codebase-survey passes — **no package in `research/`, `underwriting/`, `forecasts/`, `thesis/`, `reference_class/`, `change_discovery/`, `repricing/`, `expectations/` imports `decision`, `counterfactuals`, or `portfolio`, in either direction.** The RFC's §6 "must not" column for Evidence & Research / World-Causal / Underwriting is already satisfied by the current import graph, not merely by convention.
- **Validated Asymmetry as a classification, never a score (RFC §14):** `forecasts/validated_asymmetry.py`'s `classify_validated_asymmetry` is a pure, deterministic, total function producing one of 5 classes or a named refusal — no aggregate score, no weighting, no quota, `EMERGING_VALIDATION` explicitly preserved as researchable. This is exactly what RFC §14 asks for; already built, already correct.
- **CLAUDE.md's RFC-governance workflow (I9):** methodology changes already require a Method Change RFC with a fixed field template, human-only approval, and an explicit three-stage distinction (approved-as-methodology ≠ implemented ≠ empirically validated) that the docs survey found repeated verbatim across every RFC. This already *is* I9/§22; nothing to build.
- **`external_components.acceptance`/`shadow`/`report`:** freeze→run criteria sets, evaluator-version pinning, reference-vs-candidate shadow comparison with `None`-not-fabricated-zero rate properties, human-only promotion decision gate. This is real, working benchmark/shadow-evaluation infrastructure — not investment methodology, but structurally exactly what RFC §7.6 `BenchmarkProtocol` and the "shadow evaluation before production influence" preference ask for at the software-component layer.

---

## C. Reframe / promote (exists, should move into the new domain framing without rebuild)

- **`research_timing/`** → the existing (partial) foundation of the **Attention** sub-domain, per RFC §9.4's own explicit instruction to reuse "existing EV-of-information / research-timing logic" rather than build a duplicate stopping engine. Note precisely what exists: `value_of_delay.DelayStatus` is a **3-state** (`NO_HARD_DEADLINE`/`WINDOW_OPEN`/`WINDOW_CLOSED`) deadline check, deliberately **not** a numeric expected-value-of-information score — ENGINE_SPEC §30's title ("Expected Value of Information") slightly overstates what's actually built. Reframe honestly as: "deadline/window awareness exists; numeric EV-of-info does not, and the RFC's own §24 explicitly defers a real value-of-waiting formula anyway."
- **`research_timing/rejected_idea_audit.py`'s preregistered sampling** (`SIMPLE_RANDOM_HASH_V1`, frozen population + deterministic reproducible draw, repository re-runs and rejects drift) → promote as the technical foundation for RFC §9.3's **EXPLORE** mechanism, generalized from "audit sample of rejected candidates" to "prospective sample of lower-ranked/rejected/weakly-covered cases." This is also the strongest existing precedent for RFC §7.7 `EdgeTrial`'s anti-hindsight-mining preregistration requirement — the pattern (freeze the rule before you can see the answer; the repository proves it) already exists twice (here and in `reference_class.specification`'s `success_rule_signature()`), not zero times.
- **`decision/thesis_comparison.py`'s `NewInformationSnapshot`/`ImpliedExpectationsSnapshot` bundle** → the existing, narrowly-scoped precedent for RFC §7.1 `EvidenceSnapshot`'s "reference, don't duplicate" discipline. Any future general-purpose `EvidenceSnapshot` should follow this bundle's pattern (freeze refs + a few copied-and-re-verified scalars, never restate the full upstream record), not invent a new one.
- **`counterfactuals/ledger.py`'s `DecisionCounterfactual`** → directly *is* RFC §17.2 "Counterfactuals" (RFC's own §25 mapping table already states this). No change needed; the one documented open item (30/90/180-day outcome-evaluation methodology, still blocked) is orthogonal to the RFC and remains blocked for the same reason it always was — no methodology exists to invent from.
- **`portfolio/snapshot.py`'s `PortfolioSnapshot`/`Position`** → directly the substrate for RFC §16.1 `OpportunitySetSnapshot.portfolio_snapshot_id` (RFC's own §25 table already states this mapping). The just-completed `PORTFOLIO_OPERATIONAL_REPLAY_AS_OF(T)` invariant documented in `docs/PORTFOLIO_SNAPSHOT_CHECKPOINT.md` §11 becomes the concrete technical prerequisite `OpportunitySetSnapshot` will need once it's built — not to be re-derived.
- **`external_components/shadow.py`'s `ShadowComparator`/`ComparisonRecord`** → the shape (reference vs. candidate, per-request agreement tracking, `Optional[float]` rates that are `None`-not-fabricated when uncomputable) generalizes cleanly to RFC §7.3 `CognitionAssignment`'s comparative-evaluation needs, but it is currently scoped to software/data-provider adapters and has no human-vs-AI vocabulary. Reframe as "the comparison *mechanism* to reuse," not as an already-built `CognitionAssignment`.
- **`reference_class/` + `inside_outside_view/`** → the existing, fully-built substrate for the World/Causal Model domain's base-rate half, matching RFC §12's own "ReferenceClass -> how similar historical cases resolved" (vs. "MechanismModel -> why the mechanism may operate") distinction almost exactly. `inside_outside_view` is the designated bridge into Market Expectations/Underwriting already — reframe both into World/Causal Model without touching either.

---

## D. Genuine gaps (concepts the current repository truly cannot represent)

- **`AnalysisTask` and the Attention decision itself** (`IGNORE_FOR_NOW`/`MACHINE_SCREEN`/.../`STOP_RESEARCH`) — no Research Queue or Specialist Routing (§30-32) exists in any form. `change_discovery` is discovery-only by design (its own checkpoint explicitly defers prioritization to "a future research-prioritization phase, §30-31, Phase 7" — and Phase 7, `research_timing/`, only built the timing/audit half, not a task/prioritization object).
- **`CognitionAssignment`'s human-vs-AI executor distinction for *research* cognition** — `external_components.shadow` compares software adapters, not human vs. AI researchers. No human-authored research-role counterpart exists anywhere (JUDGMENT-category research claims remain unconstructible by design).
- **`PerspectiveRecord`'s `influence_state` tier vocabulary** (`SHADOW_ONLY`/`INFORMATIONAL_ONLY`/`DECISION_SUPPORT_ELIGIBLE`) — confirmed absent from every canonical doc surveyed. What exists today is a flat, repeated, binary rule ("human owns the final decision," "no component executes trades") with no graduated-trust vocabulary. This is the single most consequential **genuinely new canonical concept** in the whole RFC — see H.
- **`CapabilityBaselineSnapshot`** — no model-capability-epoch or human-process-version tracking exists anywhere.
- **`MechanismModel`/`MechanismApplication`** (reusable, cross-company causal mechanism, with boundary conditions/counterexamples/failed-transfer preserved) — `research.causal_analyst` is confirmed company/thesis-specific only; no cross-company reusable object exists (Cross-Company Causal Graph, §45, also unbuilt).
- **`OpportunitySetSnapshot`** itself, and the switching-hurdle formalization (§16.2) — don't exist; Opportunity Cost (§43) remains blocked exactly as previously documented, unaffected by the RFC.
- **The stage-wise funnel** (`eligible universe → discovered → attention-selected → researched → underwritten → investable/watch/reject → portfolio-selected → sized → executed → managed → outcome`) as a computable pipeline — most of its own stages (`attention-selected`, `portfolio-selected`, `sized`) don't have a producing component yet.
- **`EdgeTrial`'s specific schema** — no edge-hypothesis-testing object exists, though the *preregistration mechanism* it needs already exists twice (C, above).
- **The entire Learning Architecture beyond audit sampling** (§47-63) — no human-label schema, no blind-evaluation harness, no outcome-evaluation/error-taxonomy/model-disagreement-protocol implementation, no `methodology_versions`/`methodology_trials` persistence (confirmed absent by direct grep across `src/`).
- **Full-engine-vs-simple-baseline periodic comparison (§18.3)** — no such harness exists for investment decisions specifically (the software-component equivalent, `external_components`, does exist but doesn't cover this).
- **Regime/Crash Warning Monitor** — still an explicit schema placeholder in `data_model.md`; the RFC doesn't address it either (see H).

---

## E. Duplication check — the seven proposed primitives

| Primitive | Classification | Rationale |
|---|---|---|
| **EvidenceSnapshot** | `DEFER` (as a persisted entity) + `POLICY_ONLY` (now) | Its own stated purpose is "freeze evidence for **a task, perspective, thesis, or decision**" — it is a dependency of `AnalysisTask`/`CognitionAssignment`, neither of which exists. Persisting it now would have no consumer. The *pattern* (reference-manifest, never duplicate; support hidden/blind refs) is already established by `evidence_lineage`'s composition-not-duplication discipline and by `decision.thesis_comparison`'s snapshot bundle — adopt that pattern as a requirement on whatever eventually consumes it, rather than building a generic manifest table today. |
| **AnalysisTask** | `GENUINELY_NEW` | Nothing in the current codebase represents "a decision-relevant question, prior to assignment." `ChangeCandidate` is a discovery *output*, not a pre-assignment question; `ResearchTimingRecord` tracks an already-opened effort. This is the RFC's real, load-bearing gap — but it is only buildable once a real Attention policy exists to create it, and the RFC's own §24 defers "learned attention allocator" — the deterministic, caller-supplied-policy version (matching this codebase's `MaterialityRuleFn`/`change_family` caller-supplied-rule convention) is what should eventually get built, not a scoring model. |
| **CognitionAssignment** | `GENUINELY_NEW` (schema) + `REUSE_EXISTING` (mechanics) | No object records "who/what was assigned a task, under what exposure mode" for research cognition anywhere. But two mechanisms it needs already exist and must be reused, not reinvented: `external_components.shadow.ShadowComparator` (comparative-evaluation shape) and `research_timing.rejected_idea_audit`'s preregistered sampling (the `EXPLOIT`/`EXPLORE` sampling-role mechanic). |
| **PerspectiveRecord** | `REUSE_EXISTING` (AI side) + `GENUINELY_NEW` (human side + `influence_state`) | Every Phase 5 analyst role's typed output (`ResearchClaim`, `CausalAnalysis`, `ExpectationsInterpretation`, validator assessments, `SurvivalAssessment`, `AdversarialChallenge`, `SynthesisFinding`) already *is* a frozen, non-authoritative, evidence-anchored perspective in substance — I3 is already deeply enforced on the AI side. What's missing is (a) a human-authored counterpart role, and (b) the `influence_state` tier field, which is new canonical vocabulary (see D, H) that would need to be added additively to existing types, never retrofitted by mutation. |
| **CapabilityBaselineSnapshot** | `DEFER` | No existing analog anywhere in the 16 packages. Inert until `CognitionAssignment`/`BenchmarkProtocol` exist to reference it; the RFC's own §24 defers everything that would most need it (learned components, exact human-time value). |
| **BenchmarkProtocol** | `REUSE_EXISTING` (mechanism) + `DEFER` (research-specific schema) | `external_components.acceptance`'s `CriteriaSet`/`AcceptanceSuite` (freeze→run, versioned evaluator pinning, `PASS`/`FAIL`/`ERROR`/`MISSING`) is structurally almost exactly what's needed, generalized beyond software components to research-comparison baseline families. Extend that module's pattern when a real comparative-cognition need exists; do not build parallel plumbing now. |
| **EdgeTrial** | `REUSE_EXISTING` (mechanism) + `DEFER` (schema) | The anti-hindsight-mining preregistration pattern (`RejectedIdeaAuditSample`/`Draw`'s frozen rule + reproducible draw + drift-rejecting repository; `ReferenceClassSpecification.success_rule_signature()`'s pre-outcome rule-binding) already exists twice in this codebase. A real `EdgeTrial` object should reuse this pattern directly, not reinvent it — but building it before any edge hypothesis exists to test would be schema for its own sake. |

---

## F. Domain mapping

| RFC domain | Existing packages | Gap |
|---|---|---|
| **Discovery & Attention** | `change_discovery/` (discovery half, complete); `research_timing/` (timing/audit half, partial) | Attention proper — `AnalysisTask`, the attention decision enum, Research Queue/Specialist Routing (§30-32) — unbuilt |
| **Evidence & Research** | `point_in_time/`; `research/` (all 7 roles) | None — this domain is essentially complete relative to what the RFC asks of it |
| **World / Causal Model** | `research/causal.py`+`causal_analyst.py`; `reference_class/`; `inside_outside_view/` | `MechanismModel`/`MechanismApplication` (cross-company reuse with boundary conditions); Cross-Company Causal Graph (§45) |
| **Market Expectations** | `expectations/` (top-level, reverse-DCF); `research/expectations.py`; `forecasts/mispricing.py` | None significant — already matches RFC §13's stated requirements (identifiability, underidentified states preserved) |
| **Underwriting / Forecasts** | `underwriting/`; `forecasts/` (all six modules incl. `validated_asymmetry.py`); `thesis/thesis_version.py` | None significant — the RFC's central "must remain a classification" requirement is already met |
| **Temporal Opportunity** | `research_timing/timing.py`+`value_of_delay.py` (deadline/window, information-latency envelope); `forecasts/catalyst_alignment.py` (catalyst clock) | Only ~3 of the RFC's 6 named clocks (catalyst, entry-window, information-latency) have any representation; repricing, fundamental-realization, and invalidation clocks are not distinctly modeled anywhere |
| **Decision & Portfolio** | `decision/`; `counterfactuals/`; `portfolio/` | `OpportunitySetSnapshot`; switching-hurdle formalization; Portfolio Risk's DERIVED half (§44, still blocked on methodology, unrelated to the RFC) |
| **Outcome & Learning** | `research_timing/rejected_idea_audit.py` (the one partial exception — an audit-sampling mechanism, the closest thing to §55 Missed-Opportunity Auditing) | Everything else: human labels, blind evaluation, outcome evaluation, error taxonomy, model disagreement, research metrics, `methodology_versions`/`methodology_trials` persistence — **this is the single largest structural gap relative to the RFC of any domain** |
| **Governance** | `external_components/` (component-level); CLAUDE.md/ENGINE_SPEC §64-65,§77 (procedural, human-executed) | The RFC-governance *process* is fully satisfied procedurally; no code persists `methodology_versions`/`methodology_trials` as data, only as documents |

---

## G. Dependency contracts

The RFC's §6 table (domain → may consume / outputs / must not do) is adopted here as the target contract, annotated against what is **already empirically true** of the current import graph (verified by direct inspection of every package's imports, not assumed):

- **Evidence & Research must not consume portfolio preference to alter facts** — ✅ already true: no package in `point_in_time`/`research`/`change_discovery`/`repricing`/`expectations` imports `decision`/`counterfactuals`/`portfolio`.
- **World/Causal Model must not infer market expectations from desired portfolio action** — ✅ already true: `research.causal_analyst` has no dependency on `decision`/`portfolio` in either direction.
- **Underwriting/Forecasts must not optimize label count** — ✅ already true: `validated_asymmetry.py` has no scoring/ranking/quota mechanism to optimize.
- **Decision & Portfolio must not mutate upstream analysis to justify allocation** — ✅ already true structurally: `decision/`, `counterfactuals/`, `portfolio/` only ever *reference* upstream records by id (frozen dataclasses, no update operation exists anywhere in this codebase for any record type).
- **Outcome & Learning must not rewrite frozen past outputs; must not silently promote new methodology** — not yet testable; this domain is almost entirely unbuilt (F). The requirement should be treated as a binding constraint on its future design, not a currently-verified property.
- **Discovery & Attention must not mutate evidence; must not underwrite merely because a candidate is interesting** — ✅ `change_discovery` already satisfies this (it never touches `research`'s evidence objects, only `point_in_time`'s FACT records read-only); the "must not underwrite" half is not yet testable since Attention doesn't exist.
- **Governance must not fabricate empirical support** — ✅ already true procedurally: every RFC in this repo's history explicitly states "None" for historical cases affected when the claim is honestly none, rather than fabricating a supporting case (confirmed in the V2.2 RFC).

No contamination was found anywhere in the current dependency graph. This is worth stating plainly: **the current architecture already satisfies the RFC's dependency contract for every domain that exists today**, without needing correction. The gap is entirely in domains that don't exist yet (Attention, Outcome & Learning), not in violations of boundaries that do.

---

## H. Conflicts (surfaced, not resolved)

1. **Decision Discipline (§40-41) and Thesis Watch (§46) still have no canonical Phase number**, and three pre-existing, self-documented, mutually-inconsistent orderings already exist (ENGINE_SPEC's Phase 0-15 roadmap; IMPLEMENTATION_PLAN's architecture-diagram ordering; field-level dependency reality). The RFC's six-domain model is, in effect, a **fourth ordering scheme** that does not reconcile the other three — it introduces a different organizing axis (domain, not phase) without resolving which phase-based ordering is authoritative. This reconciliation does not resolve it either; it is flagged for the eventual canonical-doc authors.
2. **`company_relationships` category (FACT vs. INFERENCE) remains undecided** (`data_model.md` §7, deferred to Phase 13) — orthogonal to the RFC, untouched by it, still open.
3. **`regime_warnings` schema is still an explicit placeholder, with no section number** — and the RFC does not mention a regime/crash-warning concept anywhere in its 1799 lines. Neither Decision & Portfolio nor Outcome & Learning obviously homes a portfolio-wide, price-action-independent monitor of this kind under the RFC's own domain model. This is a genuine omission in the RFC relative to existing (already-approved, §81.15) methodology — flagged, not silently mapped into a domain the RFC never actually discusses.
4. **`METHOD_CHANGE_RFC_EXTERNAL_VALIDATION_EVIDENCE_TAXONOMY.md` is still formally DRAFT/NOT APPROVED**, yet its machinery (`RelationshipCategory`, `ValidationDimension`, `resolve_validation_profile`) is already implemented in `research/validation.py` and already consumed by the later, *approved* Validated-Asymmetry Classification RFC (Rev 7) as `RequiredValidationDimensions`. This is a real governance-sequencing inconsistency, predates and is unrelated to the RFC, but is load-bearing for I9 ("methodology is governed") — surfaced here rather than silently fixed, since fixing it would mean either retroactively approving a draft or unwinding already-shipped, tested code, and CLAUDE.md requires surfacing this kind of conflict rather than choosing a resolution unilaterally.
5. **RFC §21's "core extension envelope"** (a generic shared metadata schema every domain artifact should expose: `artifact_id, schema_version, subject_ref, methodology_version, ..., influence_state, supersedes_ref?`) is in tension with two things at once: (a) the RFC's **own** anti-overengineering rules (§20, §27.6: "do not force every domain artifact into a generic JSON payload... strong typing remains preferred" — already flagged as an internal tension by the RFC-reading pass), and (b) the current codebase's deeply-established, **zero-exceptions** convention of bespoke, independently-typed output objects per role, with no shared base/mixin schema found anywhere across 16 packages. Adopting §21 literally would be the first generic cross-cutting structure introduced into this codebase in nine phases of otherwise strictly bespoke typing. **Recommendation (not a resolution — the compression review in M restates this): do not adopt §21's generic envelope; each new object should keep gaining an `influence_state`-style field additively, on its own bespoke type, exactly as `IdentifiabilityAssessment`/`EconomicInterpretabilityStatus` were added additively to existing Phase 3/4 objects during the V2.2 retrofit.**
6. **The RFC's own edge-hypothesis taxonomy is internally inconsistent**: §2 lists 8 categories (including `HUMAN–AI COMPLEMENTARITY`, `EXECUTION/BEHAVIOR`), §18.1's attribution list has 10 different, overlapping-but-not-identical categories (including `CAUSAL_REASONING`, `EXOGENOUS LUCK`, `UNATTRIBUTED`, with no direct human-AI-complementarity entry). Already flagged by the RFC-reading pass as unreconciled within the RFC itself. Not resolved here.
7. **`StrategyAdversaryReview`** is named in RFC §8.10 as the home for `ArchitectureGap` findings but is never defined anywhere in the RFC — assumed pre-existing or self-evident, but it is neither; no such object exists in this codebase either. Flagged, not invented.
8. **The RFC's Comparative Cognition primitives introduce a graduated influence-tier vocabulary (`SHADOW_ONLY`/`INFORMATIONAL_ONLY`/`DECISION_SUPPORT_ELIGIBLE`) that has no precedent anywhere in current canon.** What exists today is a flat, repeated, binary rule ("human owns the final decision"; "no component executes trades") — never staged. This is not a reframe of something that already exists; it is a **genuinely new canonical concept that changes how decision-authority is expressed**, and per I9/§65 it requires its own explicit human-approved RFC before any code that depends on it (`PerspectiveRecord.influence_state`, `CognitionAssignment`) is built — it should not be adopted as an incidental side-effect of adopting the RFC's domain model in general.
9. **`thesis/thesis_version.py`'s `variant_view` field is an explicitly-documented guess** (mapped to `ResearchSynthesis.disagreements`; ENGINE_SPEC never defines "variant_view" anywhere). Pre-existing, orthogonal to the RFC, not resolved here.
10. **No "one open thesis per company" uniqueness constraint or fork policy exists** (`ThesisVersion`, by design, permits two versions sharing one `previous_thesis_version_id`, proven by a passing test, not rejected). This pre-existing open policy question becomes materially more relevant under the RFC's own `HUMAN_BLIND_THINK`/`PARALLEL_HUMAN_AI` exposure modes, which could legitimately produce two concurrent, divergent live theses for the same company under two different `CognitionAssignment`s. The RFC does not resolve this interaction; it is flagged as a place its own ambition touches, without settling, an already-open gap.

---

## I. Canonical doc plan (specified, not executed)

- **`ENGINE_SPEC.md`:** add the six-domain model, the four internal Models & Underwriting boundaries, and I1-I12 as a new organizing preamble **above** the existing §0-§81 content, without renumbering any existing section (existing §-numbers, e.g. "§44", "§81.3", are referenced literally throughout code docstrings and tests — renumbering would be a real, needless break). New §-numbers (or an explicitly-marked unnumbered appendix, following the precedent already set for Decision Discipline/Thesis Watch) would be assigned to `AnalysisTask`/`CognitionAssignment`/`PerspectiveRecord`/`CapabilityBaselineSnapshot`/`BenchmarkProtocol`/`EdgeTrial` only if and when each is actually built — never in advance of a real implementation, matching this repo's own established discipline.
- **`target_architecture.md`:** add the six-domain diagram as a new layer above the existing ~45-row component table (which stays authoritative for shape/Det.-LLM-Human columns); add the RFC's §6 dependency-contract table as new canonical "must not" guidance — it is strictly more explicit than current boundary language and, per G, conflicts with nothing found.
- **`IMPLEMENTATION_PLAN.md`:** add Attention-domain work items (Research Queue/Specialist Routing/`AnalysisTask`) as new phase-local entries. Do **not** renumber Phase 0-15, per CLAUDE.md's "do not restart phase numbering... unless there is a compelling reason" and the precedent already set by Decision Discipline/Counterfactual Ledger/Portfolio Snapshot being built as real, out-of-band, unnumbered slices. Restate (do not resolve) the ordering-conflict note from H.1.
- **`data_model.md`:** add `EvidenceSnapshot`/`AnalysisTask`/`CognitionAssignment`/`PerspectiveRecord`/`CapabilityBaselineSnapshot`/`BenchmarkProtocol`/`EdgeTrial` rows to the persistent-state table only as each is actually built, each categorized field-by-field per the existing FACT/DERIVED/INFERENCE/JUDGMENT discipline (never as one bulk composite row). The `decisions`/`human_decisions` naming inconsistency (§13 of the docs survey) is a cheap, non-methodology-altering documentation fix that could be folded into whichever future edit next touches this file for an unrelated reason — not urgent enough to justify touching the file solely for this.

---

## J. Implementation sequencing (from current state, preserving completed work)

Nothing in the RFC changes what's already shipped (Phases 0-9, plus Decision Discipline/Counterfactual Ledger/Portfolio Snapshot Slice 1). The RFC's own §23 is explicit that its "first-class now" list is "structural contracts, not instructions to implement all code immediately," and its §24 defers almost everything that would require prospective data. Given that, and given genuine gaps (D) are almost all blocked on a real consumer that doesn't exist yet (`EvidenceSnapshot` needs `AnalysisTask`; `AnalysisTask` needs a real Attention policy the RFC itself defers), the smallest coherent next step is **not** a large Comparative-Cognition or Attention build.

Proposed sequencing, preserving all existing phase/slice numbering as-is:

1. Whatever remains of the RFC-independent backlog documented in `docs/PORTFOLIO_SNAPSHOT_CHECKPOINT.md` §10 (Portfolio Risk methodology RFC, Thesis Watch trigger/materiality RFC) stays exactly where it was — this reconciliation does not reorder it.
2. **A narrowly-scoped Method Change RFC** (methodology-governance step, not code) formally proposing: (a) the six-domain model as `ENGINE_SPEC.md`'s organizing frame (additive, non-renumbering, per I above); (b) I1-I12 as canonical text (most already implied by existing §2-3/§75-80, but I8/I11/I12 are substantively new); (c) the `SHADOW_ONLY`/`INFORMATIONAL_ONLY`/`DECISION_SUPPORT_ELIGIBLE` influence-tier vocabulary specifically, since it is the one net-new consequential concept (H.8) that must be approved before any dependent code (`PerspectiveRecord`, `CognitionAssignment`) can even be scoped correctly.
3. Only after that RFC is approved: begin `AnalysisTask` schema-only design (FACT/reference-only, no scoring), mirroring exactly how `PortfolioSnapshot`/`Position` built their FACT half before any risk methodology existed.
4. Everything else in D remains blocked on either a methodology RFC (Portfolio Risk, Thesis Watch, MechanismModel transfer rules) or a real consumer that doesn't exist yet (`CapabilityBaselineSnapshot`, `EdgeTrial`, `BenchmarkProtocol`'s research-specific schema) — do not build ahead of need.

---

## K. Backward compatibility

Nothing proposed here requires touching any existing stored schema or artifact. Every entry in D, if and when built, should be a purely additive new table/repository — exactly the precedent set by every phase to date, most recently `Position` gaining its own `ingested_at`/`recorded_at` as a pure addition with zero change to any existing record. No sidecar metadata, no migration, and no deprecation is needed for anything currently shipped as a result of this reconciliation.

---

## L. Deferred items

Consolidated from the RFC's own §24 (15 items: universal attention formula, universal edge score, exact exploration percentage, learned attention allocator, learned human-vs-AI router, Personal Error predictive model, task-difficulty model, exact value of human time, exact PnL contribution percentages, full world-model ontology, precise entry-window hazards, precise value-of-waiting formula, opportunity-arrival-rate model, learned capital allocator, portfolio optimizer, automatic automation threshold) plus this repository's own already-standing deferrals (unaffected by the RFC): Portfolio Risk's DERIVED half (§44) and its exact methodology; Thesis Watch's trigger/materiality gate (§46); Opportunity Cost (§43); Cross-Company Causal Graph (§45); counterfactual 30/90/180-day outcome-evaluation methodology; Regime/Crash Warning Monitor's formula/families/thresholds; `company_relationships` FACT-vs-INFERENCE categorization.

---

## M. Compression review

Areas where the RFC itself is still more than the smallest coherent architecture:

- **§21's generic core extension envelope should not be adopted as a shared base schema** (see H.5). Every invariant it's trying to satisfy is already satisfiable by adding fields to bespoke typed objects, as this codebase has done for nine phases running.
- **`EvidenceSnapshot` should not become a persisted entity until `AnalysisTask` exists to consume it** (E) — persisting it now duplicates the reference-manifest pattern already expressed ad hoc in `evidence_lineage`/`thesis_comparison` without adding real capability.
- **`BenchmarkProtocol` should not get new persistence infrastructure** — extend `external_components.acceptance`'s `CriteriaSet`/`AcceptanceSuite` machinery with new baseline-family vocabulary rather than building a parallel schema (E).
- **`CapabilityBaselineSnapshot` should be deferred outright** — nothing consumes it, and the RFC's own §24 defers everything that would most need it.
- **The dual edge-taxonomy (§2 vs. §18.1) should be collapsed into one list** in any eventual canonical rewrite — likely the §18.1 attribution-contribution list, since it's the one actually used for after-the-fact attribution, with §2's list becoming a superset/rename ("hypothesis categories") rather than a second, independent enumeration.
- **The "Comparative Cognition contract" / "Point-in-Time Truth contract" named in RFC §5 should never become their own persisted tables** — they are correctly and completely realized through I1/§10 plus the existing `point_in_time` package; naming them as "contracts" in canonical prose is fine, inventing schema for them is not.
- **The stage-wise funnel (§17.1) should be a derived view/query, never a persisted table** — per the RFC's own stated preference for "views/projections over persisted entities when no independent lifecycle exists." Once all its stages have real producing components, it should be computed on demand from each stage's own repository, not duplicated into a dedicated funnel table.

---

## N. Recommended next slice

**Draft (design/governance only, not code) the narrowly-scoped Method Change RFC described in J.2**: adopt the six-domain model as `ENGINE_SPEC.md`'s organizing frame, adopt I1-I12 as canonical text, and — as its single most consequential and most carefully-scoped element — formally propose the `SHADOW_ONLY`/`INFORMATIONAL_ONLY`/`DECISION_SUPPORT_ELIGIBLE` influence-tier vocabulary (H.8) for explicit human approval, exactly as `VALIDATED_ASYMMETRY` and the V2.2 adversarial design were each adopted methodology-first, code-second. This keeps the "approved as methodology ≠ implemented ≠ empirically validated" discipline (found load-bearing throughout this codebase's governance history) intact, and is the one step every other genuinely-new primitive in this reconciliation (D, E) is actually blocked behind.

---

## Confirmation

- No production code was modified.
- No schema was migrated.
- No canonical document (`ENGINE_SPEC.md`, `target_architecture.md`, `IMPLEMENTATION_PLAN.md`, `data_model.md`) was edited.
- `docs/rfcs/ARCHITECTURE_REVISION_RFC_V2_4_COMPRESSED_CORE.md` was read only, never edited.
- This file, `docs/ARCHITECTURE_V2_4_RECONCILIATION.md`, is the only repository change produced by this task.
