# METHOD CHANGE RFC — Compressed-Core Architecture Adoption (Domain Classification, Invariant Reconciliation, Influence Vocabulary)

**Status:** APPROVED BY USER
**Active methodology version:** `methodology_v2.4`
**Previous methodology:** `methodology_v2.2`
**Approval date:** 2026-09-23
**Scope:** the smallest set of cross-cutting architectural classifications that require methodological (RFC-level) authority before any canonical document is revised or any V2.4-derived primitive is implemented: (1) a six-domain classification axis, (2) reconciliation of the compressed-core RFC's twelve invariants (I1-I12) against already-canonical principles, (3) a formally defined influence-tier vocabulary, (4)-(6) three explicit reaffirmations, (7) an architecture-evolution classification taxonomy, (8) the complexity-must-earn-its-keep principle (already canonical, restated as methodological guidance only), and (9)-(10) explicit non-authorization of every deferred V2.4 primitive plus a resolution of the apparent phase/domain conflict.
**Source document treated as immutable input, not itself approved by this RFC:** `docs/rfcs/ARCHITECTURE_REVISION_RFC_V2_4_COMPRESSED_CORE.md`. This RFC adopts a narrow subset of its content; it does not ratify the source document in full, and does not authorize anything the source document itself defers (its own §24 list) or that CLAUDE.md/this repository's governance history would otherwise require a separate RFC for.

**What approval means, and does not mean.** Approval makes the classifications and vocabulary below authoritative methodology, effective immediately, superseding `methodology_v2.2` as the active methodology version (every `v2.1`/`v2.2` requirement remains in force, unchanged and unweakened — this RFC is purely additive; no `v2.1`/`v2.2` rule is relaxed, removed, or reinterpreted). It does **not** mean: any of the seven compressed-core primitives (`EvidenceSnapshot`, `AnalysisTask`, `CognitionAssignment`, `PerspectiveRecord`, `CapabilityBaselineSnapshot`, `BenchmarkProtocol`, `EdgeTrial`) is authorized for implementation; that `docs/ENGINE_SPEC.md`/`target_architecture.md`/`IMPLEMENTATION_PLAN.md`/`data_model.md` have been revised (a separate, later step, not yet begun); that any existing Phase 0-15 roadmap entry, checkpoint, or component ordering has been renumbered or superseded; or that the influence-tier vocabulary defined below has any code path yet that constructs or checks it. See "Explicitly not authorized by this RFC" below for the complete list, and "Transition semantics" for exactly what does and does not change for already-existing artifacts as a result of this version advance.

---

## Problem

`docs/ARCHITECTURE_V2_4_RECONCILIATION.md` (the prior, design-only reconciliation of the compressed-core RFC against this repository's current state) found that most of the RFC's twelve invariants (I1-I12) already restate existing canonical principles under different names or compressed wording — but three things are genuinely new and cannot be safely deferred to a later, code-focused RFC, because every other V2.4-derived gap depends on them being settled first:

1. There is no existing **domain-classification axis** ("which of six domains does a capability conceptually belong to") anywhere in canon — only the existing Phase 0-15 roadmap, which answers a different question ("when do we build it") and is already known (`docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md` §0) to conflict with a second, independent ordering (`IMPLEMENTATION_PLAN.md`'s architecture-diagram ordering). Introducing a domain axis without explicitly stating it is orthogonal to both existing orderings would add a *third* competing ordering rather than resolving anything.
2. There is no existing **graduated influence-tier vocabulary** for judgment/perspective outputs — only a flat, repeated, binary rule ("the human owns the final decision"; "no component executes trades"), confirmed absent from every canonical document surveyed. Any future `PerspectiveRecord`-like object needs this settled before it can be scoped correctly, since its central purpose (per the source RFC) is declaring exactly this.
3. There is no existing **architecture-evolution classification** distinguishing routine model/feature changes (no RFC needed) from methodology changes (RFC-gated, per §64-65, already the case) from rarer architecture changes (a higher bar, requiring evidence the requirement cannot fit existing domain boundaries without violating a core invariant). Without this, "does this change need governance review" has no explicit answer for anything above the level of investment methodology specifically.

Leaving these three implicit invites exactly the failure mode `docs/ARCHITECTURE_V2_4_RECONCILIATION.md` §H.8 already flagged: a future contributor building `CognitionAssignment` or `PerspectiveRecord` could silently invent influence-tier semantics ad hoc, or silently treat the six-domain model as license to renumber completed phases, neither of which should happen without this RFC (or an equivalent) first.

## Evidence / rationale

Direct inspection of `docs/ENGINE_SPEC.md` (§2, §3, §64-65, §80), `CLAUDE.md`, and `data_model.md` §1-2 (performed for this RFC, not merely inherited from the prior reconciliation) confirms the following mapping between the compressed-core RFC's I1-I12 and existing canonical text:

| Invariant | Compressed-core wording (paraphrased) | Existing canonical anchor | Disposition |
|---|---|---|---|
| **I1** Point-in-time truth | Historical evaluation uses only information knowable at T; availability uncertainty stays explicit | §3.1 verbatim ("What could an investor actually have known at this timestamp?"); `data_model.md` §2.1 (`RESEARCH_AS_OF`/`OPERATIONAL_REPLAY_AS_OF`) | **REFERENCE** — no new text needed |
| **I2** Category separation | FACT / DERIVED / INFERENCE / JUDGMENT / DECISION / OUTCOME never silently collapse | §2's DATA→TRANSFORMS→EVIDENCE→INFERENCE→JUDGMENT→OUTCOME pipeline; §3.2 (fact/calculation/interpretation); `data_model.md` §1's four-category scheme | **REFERENCE** |
| **I3** Cognition is not evidence | Human/AI outputs are perspectives, never company facts merely for being insightful, confident, or correct | §2 verbatim: "HUMAN BELIEF ≠ GROUND TRUTH", "MODEL BELIEF ≠ GROUND TRUTH", "LLM CONFIDENCE ≠ EVIDENCE QUALITY" | **REFERENCE** — the compressed wording is a gloss on an existing rule, not a new one; see "Reaffirmation 1" below for the explicit restatement requested |
| **I4** UNKNOWN is first-class | Missing/unresolved information may remain `UNKNOWN`/`CONFLICTED`/`UNDERIDENTIFIED`/`NOT_COMPARABLE`/`NOT_EVALUABLE`, never mapped to a neutral score | §3.3 already lists `UNKNOWN`/`INSUFFICIENT_EVIDENCE`/`NOT_COMPARABLE`/`CONFLICTING_EVIDENCE`/`DATA_UNHEALTHY`/`NEEDS_RESEARCH`/`NEEDS_REPRICING` | **REFERENCE**, with one small gap noted: `UNDERIDENTIFIED` (already implemented and in active use as `IdentifiabilityStatus.UNDERIDENTIFIED`) and `NOT_EVALUABLE` are not in §3.3's own list. This RFC proposes that a future edit to §3.3 add both terms to the list — a vocabulary completion, not a new rule (§3.3's *rule* already covers them in substance) |
| **I5** Immutability | Frozen artifacts are never overwritten; revisions create new versions | Append-only convention stated in `data_model.md` ("FACT rows are append-only... never edited at all") and enforced identically by every repository in every shipped package | **REFERENCE** |
| **I6** Evidence independence demonstrated, not counted | Derivative sources/repeated model outputs/multi-role counterparties don't create fake corroboration | §9.1's de-duplication rule; §80 Principle 2 ("The system should not become more confident merely because more agents agree"); `point_in_time.evidence_lineage.assess_independence` (implemented; independence requires an explicit assertion, never inferred from `is_primary_observation` alone) | **REFERENCE** |
| **I7** Downstream cannot contaminate upstream truth | "Research describes reality. Portfolio logic consumes research." | No existing canonical text states this as a named principle — it is, however, already **empirically true** of the current codebase: `docs/ARCHITECTURE_V2_4_RECONCILIATION.md` §G confirmed by direct import-graph inspection that no package in `research/`, `underwriting/`, `forecasts/`, `thesis/`, `reference_class/`, `change_discovery/`, `repricing/`, or `expectations/` imports `decision`, `counterfactuals`, or `portfolio`, in either direction | **PROMOTE** — see "Reaffirmation 2" below; this is the one invariant genuinely worth adding as new canonical text, since the property already holds in practice but has never been stated as a rule a future contributor is bound by |
| **I8** Influence is explicit | Analytical outputs declare `SHADOW_ONLY`/`INFORMATIONAL_ONLY`/`DECISION_SUPPORT_ELIGIBLE`; no autonomous-action state | Confirmed absent from every canonical document — only a flat binary rule exists (CLAUDE.md; §1; §41 "Human owns final decision"; §78 item 35 "No component can execute trades") | **NEW** — the central adoption of this RFC; see below |
| **I9** Methodology is governed | Learning may propose methodology changes; only human-approved RFC may enact them | §64-65 (the RFC process itself, defined and in continuous use since `methodology_v2.1`) | **REFERENCE** — this RFC is itself an instance of I9 in action |
| **I10** Complexity must earn incremental value | Components/the full engine must be removable if they don't improve decision quality vs. simpler baselines | §3.5 verbatim ("Complexity must justify itself... prefer the simpler system"); §80 Principle 9 (near-verbatim: "A complicated system must outperform a simpler system to justify its existence") | **REFERENCE** — already stated twice in existing canon; see item 8 below for why this RFC restates it as guidance only |
| **I11** Outcome does not rewrite reasoning quality | Profit does not prove good reasoning; loss does not prove bad reasoning | §80 Principle 6 ("Price performance is not sufficient evidence that reasoning was correct") states the profit-side half already; Principle 4 ("Our own historical judgments may also be wrong") supports the symmetric loss-side half | **REFERENCE**, with a small generalization proposed: Principle 6's existing wording only states the profit-side case explicitly; this RFC proposes a future edit make the loss-side symmetry explicit too, since nothing in current canon actually says a loss does *not* prove bad reasoning |
| **I12** No autonomous trading | No component executes trades | CLAUDE.md; §1; §78 item 35; target_architecture.md §5 (regime warnings explicitly "no authority to sell, hedge, or reweight... under any circumstance") | **REFERENCE** — stated verbatim in at least four places already; nothing to add |

This table is itself the deliverable requested by point 2 of this RFC's mandate: every invariant is reconciled against existing wording rather than duplicated, and only I7 and I8 (plus the vocabulary-completion note on I4) represent genuinely new or extended canonical content.

## Proposed change

### 1. Adopt the six-domain architecture as a classification axis (not a phase-numbering system)

Adopt, as a way of classifying "which conceptual domain does a capability belong to" — **explicitly not** as a replacement for, renumbering of, or reordering of the existing Phase 0-15 build-sequence roadmap:

```
DISCOVERY & ATTENTION
  → EVIDENCE & RESEARCH
    → MODELS & UNDERWRITING
        [ WORLD / CAUSAL MODEL → MARKET EXPECTATIONS → UNDERWRITING / FORECASTS → TEMPORAL OPPORTUNITY ]
      → DECISION & PORTFOLIO
        → OUTCOME & LEARNING
          → GOVERNANCE
```

This axis answers **"where does this capability conceptually belong"** — a question the existing Phase 0-15 roadmap was never designed to answer and does not answer well (see point 10 below for the full four-axis resolution). It does not supersede, invalidate, or require renumbering any existing phase, checkpoint, or component: `docs/ARCHITECTURE_V2_4_RECONCILIATION.md` §F already maps every currently-shipped package onto this axis without moving, renaming, or reordering a single existing file, class, or test. Existing implementation phases and every checkpoint document (`PHASE_1_V2.2_EVIDENCE_LINEAGE_CHECKPOINT.md` through `PORTFOLIO_SNAPSHOT_CHECKPOINT.md`, and the unnumbered Decision Discipline / Counterfactual Ledger checkpoints) remain valid, authoritative, historical build-sequencing records, exactly as they are today.

### 2. Adopt I1-I12 by reference/promotion, per the table above

Adopt I1-I6, I9, I10, I12 **by reference** to their existing canonical anchors — no new text is required for these seven; they are already binding. Adopt I7 and I8 as genuinely new or extended canonical content (Reaffirmation 2 and the influence vocabulary, below, respectively). Note, for a future canonical-document edit (not performed by this RFC), the two small vocabulary-completion items: add `UNDERIDENTIFIED`/`NOT_EVALUABLE` to §3.3's list (I4), and generalize §80 Principle 6 to state the loss-side symmetry explicitly (I11).

### 3. Formally define the influence vocabulary (genuinely new)

Adopt three influence states for any analytical output (human- or AI-authored judgment, inference, or perspective) — and confirm there is no fourth, autonomous-action state:

- **`SHADOW_ONLY`** — may be stored and evaluated but cannot alter production evidence, inference, underwriting, ranking, sizing, or decision-support outputs. This is the default starting state for any new or experimental judgment/perspective source, mirroring the shadow-mode precedent already established for external-component promotion (§13, §59) but applied here to analytical judgment sources rather than software/data-provider components.
- **`INFORMATIONAL_ONLY`** — may be surfaced to the human as contextual information but does not automatically modify any canonical analytical value or production decision-support calculation. A human may read it; nothing in the system may compute from it as though it were an approved input.
- **`DECISION_SUPPORT_ELIGIBLE`** — may be consumed by approved downstream decision-support components according to methodology, but does not become source evidence (I3 still applies unconditionally — a `DECISION_SUPPORT_ELIGIBLE` perspective is never promoted to a FACT record) and does not authorize autonomous action (I12 still applies unconditionally — no influence state, including this one, permits a component to execute a trade).
- **There is no autonomous-action influence state, and none may be added by anything other than a future RFC that also amends I12** (which this RFC does not do and does not propose doing).
- **Promotion between influence states requires methodology/governance approval whenever the change would affect production behavior** — promotion is itself a methodology change under §64-65, not a parameter a component may adjust on its own. A promotion from `SHADOW_ONLY` to `INFORMATIONAL_ONLY` or higher follows the same RFC discipline already used for `methodology_v2.1`→`v2.2` and this RFC's own `v2.2`→`v2.4` step.

This vocabulary is adopted as **methodology**, not as a schema change: no `influence_state` field is added to any existing or new class by this RFC (see "Explicitly not authorized," below — `PerspectiveRecord` extensions remain deferred). A future implementation RFC that actually adds an `influence_state` field to a concrete class must use exactly these three values and this exact governance rule for promotion between them, rather than inventing an equivalent vocabulary independently.

### 4. Reaffirmation 1 — Cognition is not evidence

Restated explicitly, as requested, even though it is already canonical (I3, above): **human or AI perspectives remain judgment/inference artifacts even if later proven correct.** Correctness, confidence, agreement between models, or repeated model outputs never convert cognition into independent company evidence. This restates §2's "HUMAN BELIEF ≠ GROUND TRUTH" / "MODEL BELIEF ≠ GROUND TRUTH" / "LLM CONFIDENCE ≠ EVIDENCE QUALITY" rules in the compressed-core RFC's own explicit framing, for use directly by any future RFC or code that needs to cite this principle in the influence-vocabulary/perspective-record context specifically, without having to reach back to §2's more general architecture-rule framing each time.

### 5. Reaffirmation 2 — Research describes reality; portfolio logic consumes research

Adopted as new canonical text (the one substantive promotion under I7, above): **research describes reality; portfolio logic consumes research.** Downstream portfolio preferences may consume upstream research but may not rewrite evidence, expectations, underwriting, or thesis conclusions to justify allocation. This principle is not aspirational — `docs/ARCHITECTURE_V2_4_RECONCILIATION.md` §G already confirmed it holds today, empirically, across the entire current import graph. Adopting it explicitly converts an accidental-so-far property into a binding rule a future contributor cannot violate merely because nothing currently stops them.

### 6. Formally adopt the anti-Goodhart requirement for VALIDATED_ASYMMETRY

§35.3 already states `VALIDATED_ASYMMETRY` is "not a trade instruction" and an underwriting classification, not a score. This RFC extends that existing prohibition list with two terms that had no meaning in canon before the compressed-core RFC introduced the concepts they refer to (attention, edge): `VALIDATED_ASYMMETRY` **must never become**:

- a target count;
- an attention objective;
- a discovery objective;
- a portfolio ranking by itself;
- an edge metric.

The engine must be able to improve while producing **fewer** `VALIDATED_ASYMMETRY` labels. This directly protects `forecasts/validated_asymmetry.py`'s already-correct, already-shipped classifier (confirmed by `docs/ARCHITECTURE_V2_4_RECONCILIATION.md` §B to have no aggregate score, weighting, or quota mechanism anywhere) from being retrofitted into an optimization target by any future Attention or Edge-Attribution work, before either of those domains has any code that could do so.

### 7. Adopt the architecture-evolution classification (genuinely new)

Adopt four tiers for classifying any proposed change, in addition to (not replacing) the existing software/model/data-provider-version vs. investment-methodology-version distinction already drawn by §64:

- **MODEL EVOLUTION** — a change to which underlying LLM/model version or provider a role uses, with no change to typed contracts, categories, or invariants. Governed by existing shadow-mode/acceptance-suite promotion (§13, §59, `external_components/`), not this RFC.
- **FEATURE EVOLUTION** — a new discovery producer, evidence extractor, executor type, domain-specific artifact, or similar addition that fits entirely within an existing domain's boundaries and forbidden-dependency list without touching any of I1-I12. No RFC required beyond ordinary engineering review, mirroring the RFC's own §20 extensibility contract.
- **METHODOLOGY EVOLUTION** — any change to materiality rules, change definitions, repricing/expectations/scenario methodology, research-ranking philosophy, validated-asymmetry methodology, validation-evidence weighting, survival-gate methodology, decision taxonomy, portfolio-risk methodology, learning labels, evaluation methodology, or any of I1-I12 themselves. **Requires a Method Change RFC**, exactly as §64-65 already requires — this tier is not new in substance, only newly named as one of four tiers rather than the sole named category.
- **ARCHITECTURE EVOLUTION** — a change that cannot fit within the six existing domains, the four internal Models & Underwriting boundaries, or the dependency-contract table without violating one of I1-I12. This should be **rare**, and any proposal claiming architecture-evolution status must supply affirmative evidence that the requirement genuinely cannot be represented as feature or methodology evolution within existing boundaries — the burden of proof sits on the proposal, not on the reviewer, mirroring the compressed-core RFC's own §28 framing.

### 8. Adopt "complexity must earn incremental value" as methodological guidance only

Already canonical (§3.5, §80 Principle 9; I10, above) and restated here for completeness and to make explicit what this RFC does **not** do with it: adopting this principle is **not** authorization to implement `BenchmarkProtocol`, a full-engine-vs-simple-baseline comparison harness, or any other new evaluation framework in this slice. It remains exactly what it already was — a standing constraint any future complex component must be evaluated against when it is actually proposed — not a trigger for building the evaluation machinery itself today.

### 9. Explicitly preserve all current deferrals

This RFC authorizes none of the following. Each remains a separate future design/implementation decision, requiring its own scoping and (where it touches investment methodology) its own Method Change RFC:

- `AnalysisTask`
- `CognitionAssignment`
- human-authored `PerspectiveRecord` extensions (the `influence_state` *vocabulary* is adopted above; no field, class, or schema is added anywhere by this RFC)
- `EvidenceSnapshot`
- `CapabilityBaselineSnapshot`
- `BenchmarkProtocol` schema (the *pattern* to eventually reuse, `external_components.acceptance`, is unchanged and untouched)
- `EdgeTrial` schema
- learned attention allocation
- learned human-vs-AI routing
- Personal Error modeling
- portfolio optimization
- Opportunity Cost (§43)
- Thesis Watch (§46)
- Cross-Company Causal Graph (§45)
- remaining Portfolio Risk methodology (§44's DERIVED half)
- counterfactual outcome-evaluation methodology (the 30/90/180-day question)
- regime/crash-warning formula, families, or thresholds

### 10. Resolve the phase/domain conflict by separating four distinct questions

`docs/ARCHITECTURE_V2_4_RECONCILIATION.md` §H.1 found that the six-domain model risked becoming a *fourth* competing ordering alongside three already-unreconciled ones (ENGINE_SPEC's Phase 0-15 roadmap; `IMPLEMENTATION_PLAN.md`'s architecture-diagram ordering; field-level dependency reality). This RFC resolves the *confusion*, not the *ordering* — by making explicit that these are orthogonal axes answering different questions, none of which substitutes for another:

- **Domains** answer: *where does this capability belong?*
- **Build phases** answer: *when do we implement it?*
- **Methodology versions** answer: *which governing rules apply?*
- **Schema/artifact versions** answer: *which representation existed?*

A capability can be fully classified (e.g., "Portfolio Snapshot is in Decision & Portfolio, was built in an unnumbered slice after Phase 9, is governed by `methodology_v2.2`, and its `Position` schema is on its second additive revision") without any of the three previously-conflicting phase/ordering documents needing to agree with each other, and without renumbering a single completed phase merely to fit the domain model. The pre-existing three-way ordering conflict itself remains open and is not resolved by this RFC — it is simply no longer at risk of becoming a four-way conflict.

### 11. Methodology-version transition semantics (`methodology_v2.2` → `methodology_v2.4`)

Adopting `methodology_v2.4` changes which rules govern *newly created* analytical work going forward. It does not, by itself, touch anything already stored. Specifically:

- **Historical artifacts created under `methodology_v2.1`/`methodology_v2.2` retain those versions.** No record's `methodology_version` field is rewritten by this RFC or by the act of adoption. This follows directly from I5 (immutability) and from the existing convention already established when `v2.1`→`v2.2` happened: every `v2.1`-tagged record from before that transition remained `v2.1`-tagged afterward.
- **Nothing historical is rewritten.** Consistent with I5 and with `docs/ENGINE_SPEC.md`'s "FACT rows are append-only" discipline: this version advance is itself a new append — it does not revise, correct, or reinterpret any existing `HumanDecision`, `ThesisVersion`, `ValidatedAsymmetryAssessment`, `PortfolioSnapshot`/`Position`, `DecisionCounterfactual`, or any other previously-recorded object.
- **Existing implemented components do not automatically need schema migration merely because `methodology_v2.4` is adopted.** None of the seven compressed-core primitives is authorized by this RFC (point 9, above); nothing in any currently-shipped package's schema is required to change as a direct consequence of this version advance. A future component that *does* need a schema change to satisfy `v2.4`-governed methodology (e.g., a future `influence_state` field) is adopted through its own additive, backward-compatible change when it is actually built — exactly the precedent already set by `Position` gaining `ingested_at`/`recorded_at` as a pure addition.
- **New or revised artifacts created under the now-updated canonical methodology should record `methodology_v2.4`**, following whatever existing repository convention already governs how a record's `methodology_version` field is populated (the same convention used when `v2.1`-era code began recording `v2.2` after that transition) — this RFC does not introduce a new convention for how that field is set, only advances which value is current.
- **Schema versions remain independent from methodology versions.** A record's `methodology_version` field states which *investment-methodology rules* governed its creation; a class's own schema/shape can change (additively) for engineering reasons unrelated to methodology, exactly as `Position`'s schema changed twice (identity correction, then system-time correction) within a single methodology version (`v2.2`) with no RFC required for either, since neither altered investment logic. Advancing to `v2.4` does not imply, require, or forbid any schema change on its own.

## Alternative explanations / risks

- **Premature-authorization risk:** a reader could mistake `DECISION_SUPPORT_ELIGIBLE` or the domain model's existence for permission to start building `CognitionAssignment`/`AnalysisTask`. Mitigated by the explicit "Explicitly not authorized by this RFC" section above and its restatement in the top-of-document banner.
- **Governance-gaming risk:** the four-tier architecture-evolution classification could be misused by labeling a real architecture change as "feature evolution" to avoid RFC review. Mitigated by placing the burden of proof on the proposal (point 7, above), matching the source RFC's own §28 framing, rather than trusting self-classification.
- **Vocabulary drift risk:** without this RFC, a future contributor building a perspective-comparison mechanism could invent influence-tier semantics ad hoc and inconsistently across components. This RFC removes that risk for the tiers it defines but cannot prevent an entirely different, unrelated tier vocabulary from being introduced elsewhere without review — ordinary code review remains the backstop for that.
- **Documentation-burden risk, generally:** adding classification vocabulary without corresponding code can create the same "process without value" risk §3.5/I10 warns about generally. Mitigated by this RFC's own scope discipline (point 8: guidance only, no evaluation harness authorized) and by explicitly deferring all seven primitives rather than scaffolding empty classes for them now.
- **Naming-collision risk (methodology version), raised and resolved during review:** an earlier draft of this RFC proposed `methodology_v2.3` for exactly this adoption, reasoning that "V2.4" — as the source document defines it — means the *full* compressed core (all seven primitives, Comparative Cognition, Edge Attribution), essentially none of which this RFC adopts or authorizes, and that calling a partial, skeleton-only adoption `v2.4` risked overstating how much is settled. The user reviewed this and decided the opposite: the specific rules this RFC *does* adopt (I7, the influence vocabulary, RFC-governed promotion between influence states, the anti-Goodhart `VALIDATED_ASYMMETRY` restrictions, and the four-tier evolution classification) are cross-cutting enough, on their own, to warrant a clean methodology-version boundary — so `methodology_v2.4` is the version this RFC establishes, not `v2.3`. See "Transition semantics," below, for what this version advance does and does not change for existing artifacts. This risk is recorded as resolved, not as still-open.

## Historical cases affected

None. No investment decision has ever been made under this system (`docs/current_system_audit.md`'s "greenfield repository" finding still holds); no prior decision or historical case is retroactively reinterpreted or reopened by this RFC. This RFC is a classification/vocabulary adoption with no retroactive effect on any stored record.

## Expected benefit

Directly from the Problem/Evidence above, restated as benefits: (1) every future compressed-core-derived RFC (for `AnalysisTask`, `CognitionAssignment`, etc.) can build on a settled domain-classification vocabulary instead of re-litigating "which domain does this belong to" each time; (2) the influence-tier vocabulary exists and is defined *before* any code needs it, so the first implementation of `PerspectiveRecord.influence_state` has an authoritative definition to conform to rather than inventing one under implementation pressure; (3) the anti-Goodhart guardrail on `VALIDATED_ASYMMETRY` is in place before any Attention or Edge-Attribution code exists that could accidentally start optimizing toward it; (4) the phase/domain conflict is defused (not resolved) before it compounds into a fourth competing ordering scheme.

## Simple baseline comparison

Three alternatives were considered: (a) adopt nothing, leave the compressed-core RFC as an unincorporated design document — rejected, since `docs/ARCHITECTURE_V2_4_RECONCILIATION.md` already identified concrete risk from leaving the influence-tier and domain-classification gaps open; (b) adopt the full compressed-core RFC immediately, including all seven primitives — rejected, since this would violate I10/§3.5/Principle 9 itself (building `CapabilityBaselineSnapshot`, `EdgeTrial`, etc. with no consumer yet is exactly the complexity-without-earned-value pattern those principles exist to prevent), and would contradict the source RFC's own §23/§24 (structural contracts now, not all code immediately; fifteen explicit "do not build yet" items); (c) **adopt only the minimal governance/vocabulary skeleton now** (this RFC) — selected, since it is the smallest change that unblocks every other genuinely-new item identified in the reconciliation without authorizing any code, matching this repository's own established "smallest coherent slice" discipline used for every prior phase.

## Validation results

This RFC introduces classification vocabulary and governance rules, not executable methodology in the §81.16-17 sense — there is no code to run a golden-case, regression, or hidden-test suite against. The same three-stage distinction this repository's governance history already applies (design approval ≠ implementation verification ≠ empirical validation) applies here explicitly:

1. **Design approval (this RFC, if and when approved).** Establishes the domain axis, invariant reconciliation, and influence vocabulary as binding methodology. Does not itself build anything.
2. **Implementation verification (a future phase, as built).** The first component that actually constructs an `influence_state` field, classifies a change under the four-tier architecture-evolution taxonomy, or otherwise depends on this RFC's vocabulary must add its own tests proving its construction rules match this RFC's definitions exactly — no such component exists yet.
3. **Empirical validation (later).** Whether the domain classification or influence-tier vocabulary actually improves decision quality, calibration, or auditability versus the implicit conventions that preceded it can only be assessed once real components depend on them; it cannot be assessed today.

## Hidden-test result

Not applicable. No hidden evaluation set exists for a documentation/vocabulary-only change; none is exposed by this RFC.

## Decision

**APPROVED BY USER on 2026-09-23.** `methodology_v2.4` is the active methodology version, superseding `methodology_v2.2` (whose own requirements, and `v2.1`'s before it, remain in force under `v2.4`, per the "What approval means" note above). The user approved this RFC **in principle**, and explicitly overrode this RFC's own draft-stage proposal to version the adoption as `methodology_v2.3`: the rationale given is that the specific rules this RFC adopts — most notably "Research describes reality; portfolio logic consumes research," the formal `SHADOW_ONLY`/`INFORMATIONAL_ONLY`/`DECISION_SUPPORT_ELIGIBLE` influence vocabulary and its RFC-governed promotion rule, the anti-Goodhart `VALIDATED_ASYMMETRY` restrictions, and the four-tier MODEL/FEATURE/METHODOLOGY/ARCHITECTURE evolution classification — are sufficiently cross-cutting to warrant a clean methodology-version boundary, matching the source document's own `v2.4` naming rather than an intermediate `v2.3`. This decision activates the classifications and vocabulary in "Proposed change" above as binding methodology. It does **not** implement any of the seven compressed-core primitives, does not itself revise `ENGINE_SPEC.md`/`target_architecture.md`/`IMPLEMENTATION_PLAN.md`/`data_model.md` (a separate, later step), and does not constitute the implementation verification or empirical validation described above — see "Explicitly not authorized by this RFC" and "Transition semantics" for exactly what this approval does and does not change.
