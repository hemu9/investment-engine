# Target Architecture

> **Status note (2026-12-03).** This document dates from Phase 0 and is maintained for its design content. Its "Phase" line records when it was written, not the current state of the project. For current status, see [`IMPLEMENTATION_PLAN.md` §10](IMPLEMENTATION_PLAN.md#10-current-state-and-forward-build-sequence-updated-for-methodology_v24).

**Phase:** 0 (§73, §79). **Source of truth:** `docs/ENGINE_SPEC.md`. Consistent with `docs/IMPLEMENTATION_PLAN.md` (all corrections from `docs/PLAN_REVIEW_PROMPT.md` are carried forward here).

**Active methodology:** `methodology_v2.4` (`docs/ENGINE_SPEC.md` §82, approved 2026-09-23 — `docs/METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md`), superseding `methodology_v2.2` directly (`methodology_v2.3` was never adopted as an active version). §10 below makes the resulting six-domain classification and cross-cutting vocabulary visible in this document; it does not redraw §1's pipeline or replace §3's component table, and it does not authorize implementation of any deferred V2.4 primitive.

This document describes the target shape of the system: its layers, components, module/process boundaries, and the deterministic/LLM/human split. It does not specify database schemas (see `data_model.md`), OSS admission mechanics (see `open_source_policy.md`), or security controls (see `security.md`).

---

## 1. Architecture map

```
                         GOVERNANCE / CONTROL PLANE
        (methodology_version, RFC process §65, OSS admission §10-14,
         shadow mode §13, model lifecycle §59, security §16,
         influence vocabulary + architecture-evolution class. §82)
                                    │
┌───────────────────────────────────────────────────────────────────────┐
│                    POINT-IN-TIME DATA PLATFORM (§3.1, Phase 1)        │
│  Universe Snapshots §8 → Source Documents/Provenance §9 →              │
│  Sandboxed Extraction §16 → Structured Facts → Company State §17 →     │
│  Data Health §15                                                       │
└───────────────────────────────────────────────────────────────────────┘
                │                                    │
   ┌────────────▼────────────┐         ┌─────────────▼────────────────┐
   │ A. CHANGE DISCOVERY §6   │         │ B. MISPRICING DISCOVERY §7    │
   │ delta→comparability→     │         │ valuation state→reverse-      │
   │ materiality→repricing    │         │ implied expectations→         │
   │ (price NOT the trigger)  │         │ deterioration-vs-dislocation  │
   └────────────┬─────────────┘         └─────────────┬────────────────┘
                └───────────────┬────────────────────┘
                                 ▼
              SHARED RESEARCH & UNDERWRITING SPINE
   EV-of-Information §30 → Research Queue §31 → Specialist Routing §32
   → Causal Analyst §33.2 → Reverse Expectations §24 → Reference Class
   §28-29 → External Validation + Survival/Reality §35.1-35.3 →
   Adversarial Analyst §33.4 → Research Synthesizer §33.5 →
   Scenarios §36 → Forecast Ledger §37 → Expectation Calendar §38
                                 ▼
                VALIDATED ASYMMETRY LAYER §35.1-35.3
      (survival → validation → mispricing → payoff → confirmability)
                                 ▼
                        THESIS OBJECT §39 (frozen after decision)
                                 ▼
   ┌───────────────────────┬───────────────────────┬───────────────────────┐
   │ C. THESIS/VALUATION    │ D. PORTFOLIO SHARED-   │ E. REGIME/CRASH        │
   │ WATCH §46              │ ASSUMPTION RISK §44-45 │ WARNING (plan-level;   │
   │                        │                        │ see §5 below)          │
   └───────────────────────┴───────────────────────┴───────────────────────┘
                                 ▼
   DECISION-SUPPORT FRAMEWORK §40-41 (structured, repeatable comparison)
                                 ▼
                          HUMAN DECISION §41
                                 ▼
        DECISION JOURNAL + COUNTERFACTUAL LEDGER §42 + OPPORTUNITY
                          COST §43 (frozen snapshot)
                                 ▼
   OUTCOME EVALUATION §56 → POSTMORTEM §33.6 → JUDGMENT DATASET §47-48
                                 ▼
        LEARNING GOVERNANCE: benchmarks §51, complexity attribution §52,
        blind eval §53-54, missed-opportunity audit §55, label quality §49
```

Causal graph, reference-class library, forecast ledger, expectation calendar, decision journal, outcome evaluation, historical market-truth, evidence lineage, experiment/lockbox governance, judgment dataset, benchmarks, model evaluation, data health, and security are cross-cutting (§5, §81), shared by all four workflows (A–D) and the added regime-monitoring concern (E).

---

## 2. Process/module shape: this is a pipeline of functions, not a fleet of agents

This is the single most important architectural decision this document makes explicit, per the user's correction: **do not assume every logical Analyst role requires a separate autonomous agent or service.**

- §33 opens with "Keep the number [of LLM components] small," and lists six named roles (Evidence Extractor, Causal Analyst, Expectations Analyst, Adversarial Analyst, Research Synthesizer, Postmortem Analyst) plus a Scenario Builder implied by §36. V2.1 adds two hybrid logical responsibilities under §35 — Survival / Reality Assessor and External Validation Analyst — whose semantic portions follow the same schema-constrained-call rule rather than implying new autonomous agents. §72's build philosophy ranks `deterministic code > validated structured LLM reasoning > free-form agent behavior`. Nothing in the spec calls for an agent framework, agent memory, or agent-to-agent orchestration — §79 explicitly excludes "an agent framework," "a multi-agent debate system," and "all research agents" from even the first implementation milestone.
- **Default implementation shape:** each named LLM role is a **function**: a typed input, a single LLM call (or a small fixed number of calls if genuinely needed, e.g., one call per scenario branch), and a schema-validated typed output (§34's structured reasoning contract: `facts`, `inferences`, `unknowns`, `contradicting_evidence`, `source_ids`, `confidence`, plus `model`, `model_version`, `prompt_version`, `input_hash`, `output`, `latency`, `token_usage`, `cost`). No independent memory beyond what's explicitly persisted to the data layer (research_claims, causal_nodes/edges, etc.). No autonomous tool use beyond read access to the evidence/data layer needed to perform that specific role.
- **These functions run inside the deterministic pipeline**, not as standing services: the pipeline (change discovery → repricing → research spine → thesis → decision) is orchestrated by deterministic code that calls into an LLM function at specific, well-defined points, validates the output against a schema, and persists it. The LLM function does not decide what happens next in the pipeline; deterministic control flow does.
- **Agentizing a role (giving it multi-step autonomy, tool use beyond read access, or persistent independent memory) is a deliberate upgrade, not a default.** It requires the same justification the spec requires of any added complexity: a benchmarked, measurable improvement over the simple schema-constrained-call baseline (§3.5, §51-52). Until such a benchmark exists, every LLM role in the component table below defaults to the plain function shape.
- **Process boundary:** nothing here requires more than one deployable process/package at this stage. The suggested repository structure (§68) is a single Python package (`src/investment_engine/`) with internal module boundaries (`ingestion/`, `discovery/`, `causal/`, `llm/`, etc.), invoked via a single CLI (§69). Splitting any module into a separately deployed service is a future decision that would need its own justification (e.g., a concrete scaling or isolation requirement) — it is not assumed here.

## 3. Component inventory

Reproduced from `docs/IMPLEMENTATION_PLAN.md` §2–4, which remains the authoritative version of this table; presented here for architectural completeness.

| Component | Spec § | Shape | Det./LLM/Human |
|---|---|---|---|
| Universe Snapshot Manager | §8 | module | Det |
| Point-in-time Ingestion / Source Store | §3.1, §9, §66-67 | module | Det |
| Evidence Lineage / Dependence Graph | §81.5 | module over source/evidence repositories | Det; independence remains evidence-based |
| Historical Market-Truth / Security Outcome Layer | §81.2 | module over prices, corporate actions and stable security identities | Det |
| Evidence Extractor | §16, §33.1 | function, sandboxed | LLM |
| Company State History builder | §17 | module | Det |
| Data Health Monitor | §15 | module | Det |
| External Component Adapter/AcceptanceSuite/ShadowComparator | §10-14 | framework module | Det + human promotion |
| Prior/Current Delta + Comparability Check | §19 | module | Det |
| Change Candidate generator | §18, §20 | module | Det |
| Materiality Gate | §21 | module | Det |
| Immediate Repricing Gate | §22 | module | Det |
| Long-term Rerating Context | §23 | module | Det |
| Reverse-Implied Expectations engine | §24 | module (numerical solvers) | Det |
| Expectations Analyst | §33.3 | function | LLM |
| Reference Class / Base-Rate engine | §28-29 | module | Det (+ semantic matching, TBD) |
| Causal Analyst | §26-27, §33.2 | function | LLM |
| Adversarial Analyst | §33.4 | function | LLM |
| Research Synthesizer | §33.5 | function | LLM |
| Survival / Reality Assessor | §35.1 | module (Det calculations) + function (schema-constrained sourced-flag interpretation where needed) | Hybrid |
| External Validation Analyst | §9.1, §35.2 | module (relationship/de-dup logic) + function (schema-constrained evidence interpretation where needed) | Hybrid |
| Validated Asymmetry Classifier | §35.3 | deterministic rule shell over explicit component states | Det |
| Scenario Builder | §36 | function (LLM) + module (Det math) | Hybrid |
| EV-of-Information scorer / Research Queue | §30-31, §61 | module | Det |
| Specialist Routing | §32 | module — mechanism **TBD**: rule-based classification vs. a constrained LLM classifier is not decided (ambiguity #9). Do not implement this as deterministic-by-default; the choice is deferred until the relevant phase can benchmark which mechanism performs better and is justified by that evidence. | TBD (ambiguity #9) |
| Forecast Ledger | §37 | module | Det storage, LLM-authored content |
| Expectation Calendar | §38 | module | Det |
| Thesis Object manager | §39 | module | Det |
| Decision-Support Framework (Decision Discipline) | §40-41 | module | Det |
| Human Decision | §40-41 | — | Human |
| Counterfactual Ledger | §42 | module | Det |
| Opportunity Cost comparator | §43 | module | Det |
| Cross-company Causal Graph | §45 | module | Hybrid |
| Thesis Watch | §46 | module (trigger) + function (LLM re-analysis) | Det + LLM |
| Portfolio Causal Model | §44 | module | Det + LLM-assisted clustering |
| Regime/Crash Warning Monitor *(plan-level; see §5 below)* | none directly | module | Det aggregation over TBD warning families |
| Outcome Evaluation | §56.1-56.6 | module | Det (+ LLM/human for process outcome) |
| Decision/Execution Context | §81.3 | module + immutable decision snapshot | Det; human supplies decision |
| Factor / Opportunity-Set Attribution | §81.11-81.12 | module | Det; benchmark choice is frozen and explicit |
| Methodology Trial / Evaluation Lockbox Registry | §81.7, §81.15 | module + governance records | Det; human methodology decisions |
| Scenario Completeness Check | §81.9 | module over scenario inputs | Det check; semantic omission identification may be LLM-assisted |
| Postmortem Analyst | §33.6 | function | LLM |
| Judgment Dataset / Human Labels | §47-49 | module | Det storage; labeling is human |
| Missed-Opportunity Auditor | §55 | module | Det sampling (+ LLM/human classification) |
| Benchmarks & Complexity Attribution | §51-52 | module | Det |
| Blind Evaluation partitioning | §53-54 | process discipline | Det |
| Model Lifecycle / Shadow Evaluation | §59 | module | Det harness; human review gate |
| Rejection Memory | §63 | module | Det |
| Methodology Versioning / RFC | §64-65 | module + document | Human-approved |

## 4. Decision-support framework (explicit, per user correction)

The final decision — `BUY / ADD / HOLD / TRIM / EXIT / WATCH / AVOID / NO_ACTION` — is always human-owned (§41). The architecture's job is to make the comparison the human sees **structurally identical every time**, so decisions remain comparable across cases rather than the reasoning framework silently drifting from one review to the next. Per §40, extended with §42-44:

Before a human chooses an action, the Decision-Support Framework module produces a structured comparison covering, at minimum:

1. Thesis change (which causal-chain variables actually changed — §40)
2. Evidence change (new facts, contradicting evidence)
3. Valuation / implied-expectations change (old vs. new implied expectations, old vs. new EV — §40, §24-25)
4. Catalyst / expectation-calendar change (occurred/delayed/failed-to-occur milestones — §38)
5. Downside / falsification evidence (which falsifiers from the causal chain and forecasts have fired or moved — §26-27, §37)
6. Opportunity cost (current position vs. best available alternative — §43)
7. Portfolio / shared-driver risk (§44) and, where applicable, an active regime/crash warning (§5 below)
8. Relevant uncertainty and missing information (carried through from the Research Synthesizer's preserved unknowns — §4 of `data_model.md`)

This module is deterministic in the sense that it always assembles the same fixed set of fields from upstream state; it does not itself judge whether the change is "enough" to act on — that judgment stays with the human, and the framework explicitly allows a decision with **no** thesis-variable change (e.g., trimming on volatility alone) as long as that fact is made visible rather than hidden (§40's own example). This is decision *support*, never decision *automation* — it must never be extended into autonomous capital allocation (explicit constraint from `docs/PLAN_REVIEW_PROMPT.md`, consistent with §1 and §41).

## 5. Portfolio risk vs. regime/crash warning (explicit, per user correction)

Four concepts are kept structurally distinct and must never be collapsed into a single signal:

1. **Company thesis deterioration** (Thesis Watch, §46) — has a specific company's causal story broken?
2. **Valuation/expectations deterioration** (Expectations pipeline, §24-25, §33.3) — has the market's implied view moved against the thesis, independent of any operating change?
3. **Shared-driver portfolio risk** (Portfolio Causal Model, §44-45) — do multiple positions depend on the same causal assumption?
4. **Regime/crash warning** — a portfolio- or market-wide severe-drawdown warning, independent of 1–3.

**Regime/crash warning began as a plan-level addition and is now carried in `ENGINE_SPEC.md` §81 (approved as `methodology_v2.2`).** Its detailed methodology remains an open, phase-local decision (§81.16) — approval activates the requirement to build it, not any specific formula. The following hard constraints remain fixed:

- Must use **multiple independent warning families** — not a single signal, and not price alone.
- Must include **non-price evidence**.
- **Triggers human review only.** It has no authority to sell, hedge, or reweight positions, under any circumstance (consistent with §1's prohibition on autonomous trading).

What is **not** decided here, and must go through an `ENGINE_SPEC.md` update or a Method Change RFC (§65) before implementation: which warning families to use, how "independence" between families is defined or verified, how family-level signals combine into a single warning state, and what threshold constitutes a "warning." This is tracked as ambiguity #17 in `docs/IMPLEMENTATION_PLAN.md` and is not resolved here or elsewhere in this document set.

## 6. Storage and technology shape

Per §66-68 (explicitly labeled "Recommended"/"Suggested" in the spec, not mandatory):

- Recommended initial storage: DuckDB + Parquet, accessed only through repository interfaces so a different backend (e.g., Postgres) can replace it later without changing methodology code (§66). This is a low-complexity default consistent with §3.5 ("prefer the simpler system") given a greenfield repo with no existing data-platform constraints.
- Suggested package layout: a single Python package `src/investment_engine/` with the module boundaries listed in §68 (`ingestion/`, `providers/`, `discovery/{change,mispricing}/`, `expectations/`, `causal/`, `research_priority/`, `routing/`, `research/`, `underwriting/`, `forecasts/`, `relationships/`, `portfolio/`, `monitoring/`, `decisions/`, `counterfactuals/`, `learning/`, `evaluation/`, `security/`, `llm/`, `external_components/`, `db/`, `workflows/`, `cli.py`), plus `config/`, `tests/{unit,integration,point_in_time,leakage,security,data_health,providers,golden_cases,blind_evaluation,regression}/`.
- A `monitoring/` (or an added `regime/`) module boundary is the natural home for the Regime/Crash Warning Monitor once its methodology is defined — no new top-level infrastructure is implied by adding it.
- No message queue, workflow orchestrator, web framework, or agent-orchestration framework is introduced. The system is CLI-invoked (§69) and does not require a running service for its first several phases. Nothing in the spec calls for real-time/streaming infrastructure.

## 7. What this document does not decide

Consistent with `docs/IMPLEMENTATION_PLAN.md` §9 and the constraint against resolving methodology ambiguities merely because this document touches nearby architecture:

- No materiality thresholds, EV-of-Information formula, canonical valuation methodology, reference-class matching method, or LLM vendor/model choice is fixed here (ambiguities #2, #3, #4, #8, #10).
- No universe inclusion criteria, ingestion cadence, or UI surface beyond the CLI is fixed here (ambiguities #5, #6, #11).
- No regime/crash warning family, combination rule, or threshold is fixed here (ambiguity #17).
- No Specialist Routing implementation mechanism (rule-based vs. constrained classifier) is fixed here (ambiguity #9) — an earlier version of this document incorrectly labeled it deterministic/rule-based by default; that has been corrected in §3's component table.
- No validated-asymmetry evidence weighting, survival-gate threshold, validator-independence rule, or classification calibration is fixed here beyond the binding qualitative requirements in `ENGINE_SPEC.md` §9.1 and §35.1-35.3; these remain methodology decisions for the relevant phases.

These remain open and are to be resolved via the methodology decision process (RFC, §65) at the phase where they first become load-bearing — not silently by this document.


## 8. Validated-asymmetry layer (V2.1 methodology amendment)

This is a cross-cutting underwriting layer, not a fifth discovery engine and not an autonomous trade signal.

Required separation:

1. **Survival / Reality Gate** — can the company fund itself and reach the thesis catalyst without unacceptable financing, accounting or governance risk?
2. **External Validation** — what independent sophisticated party has actually validated the product/company, what evidence supports that conclusion, and what current economic/reputational exposure do they bear?
3. **Mispricing / Expectations Gap** — is the validation already fully reflected in price?
4. **Payoff Asymmetry** — what is the probability-weighted upside/downside distribution?
5. **Catalyst / Confirmability** — what evidence can resolve the thesis and on what horizon?

The layer outputs one of `VALIDATED_ASYMMETRY`, `EMERGING_VALIDATION`, `UNVALIDATED_OPTIONALITY`, `LOTTERY_NARRATIVE`, `BROKEN_OR_UNDERMINED`. Raw evidence remains inspectable. A single famous validator, passive institutional ownership, or several roles held by the same counterparty must not be counted as multiple independent validations. An unnamed counterparty may receive economic-validation credit from disclosed contractual commitments, but receives no prestige/identity credit until the identity is actually public.


## 9. V2.2 adversarial design extensions (approved 2026-09-17; implementation phased per §81.16)

The V2.2 additions extend the existing layers; they do not create a second investment pipeline. Approval (`docs/METHOD_CHANGE_RFC_V2.2_ADVERSARIAL_DESIGN.md`) makes the items below binding methodology; none of the deterministic modules described here exist yet as of this approval (see the Phase 1/3/4 adoption-gap audit).

- The **objective hierarchy** governs evaluation across the system: epistemic and point-in-time integrity first, forecast quality/calibration second, human decision quality relative to the contemporaneous opportunity set third, after-cost risk-aware outcomes fourth, and research-cost reduction fifth. Local metrics such as idea count, hit rate or raw return remain diagnostic measures.
- The **historical market-truth layer** joins stable security identity, corporate-action history, delisting/bankruptcy outcomes and total-return methodology. It prevents disappeared securities from vanishing from evaluation.
- The **decision/execution context** sits between frozen decision support and outcome evaluation. It records when the decision was made, the market session, the earliest realistic execution, entry-price convention, liquidity and cost assumptions. It never executes an order.
- The **availability envelope** is part of the point-in-time platform. Strict research queries use the latest plausible public-availability time; exploratory estimates are labeled and cannot silently enter strict evaluation.
- The **evidence lineage graph** traces derivative reports to originating sources and exposes shared datasets, management origin, common counterparties, syndication and circular citations. Document count is not an independence count.
- The **trial/lockbox registry** records methodology variants, failed experiments, hidden-data exposure, information influencing changes, ablations and test-set retirement. A repeatedly consulted hidden set is no longer treated as untouched.
- The **reference-class interface** records candidate classes, matching methodology, inclusion/exclusion rules, sample sizes, selection rationale and sensitivity to reasonable alternatives before a class is used to support a conclusion.
- The **scenario completeness check** detects material omitted states without requiring a large scenario tree. Bull/base/bear probabilities summing to 100% are insufficient by themselves.
- **Factor attribution, contemporaneous opportunity sets, research latency, thesis-specific horizons and attainable-return assumptions** are evaluation context. They do not become new investment scores automatically.

All V2.2 components default to deterministic modules with explicit typed inputs and outputs. Semantic work may use the existing schema-constrained logical LLM responsibilities. No component becomes an autonomous agent, trader or capital allocator. The V2.2 RFC is approved; methodology-affecting thresholds, model choices and combination rules nonetheless remain open, phase-local decisions (§81.16) that this approval does not resolve.

## 10. V2.4 compressed-core architecture extensions (approved 2026-09-23; classification and vocabulary only — see `docs/ENGINE_SPEC.md` §82)

`docs/METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md` established `methodology_v2.4`, superseding `methodology_v2.2` directly (`methodology_v2.3` was never adopted as an active version — see ENGINE_SPEC §64). This section makes the resulting six-domain classification and cross-cutting vocabulary visible in this document without redrawing §1's pipeline or replacing §3's component table — every component named below already appears there under its existing name and section reference.

### 10.1 Six-domain classification (orthogonal to §1's pipeline)

§1's pipeline answers "in what order does work flow"; the domains below answer "which conceptual area owns this capability" — a different, independent axis (ENGINE_SPEC §82.1):

```
domain                     -> where a capability belongs
build phase (§73)          -> when it is implemented
methodology version (§64)  -> which governing rules apply
schema/artifact version    -> which representation existed
```

No component in §3 is renumbered, renamed, or reordered by the mapping below.

```
DISCOVERY & ATTENTION
  → EVIDENCE & RESEARCH
    → MODELS & UNDERWRITING
        [ WORLD / CAUSAL MODEL → MARKET EXPECTATIONS → UNDERWRITING / FORECASTS → TEMPORAL OPPORTUNITY ]
      → DECISION & PORTFOLIO
        → OUTCOME & LEARNING
          → GOVERNANCE
```

### 10.2 Domain mapping and implementation status

Status reflects current repository state (`docs/ARCHITECTURE_V2_4_RECONCILIATION.md`), not the compressed-core design source. **SHIPPED** = implemented and merged. **PARTIAL** = real, working coverage that is materially incomplete relative to the domain's full scope. **PLANNED/DEFERRED** = no implementation exists, and none is authorized by this revision.

| Domain | Components (existing name / §3 row, where applicable) | Status |
|---|---|---|
| **Discovery & Attention** | Change Candidate generator / Materiality Gate (§18-21) | SHIPPED |
| | EV-of-Information scorer / Research Queue (§30-31, §61) — today, only the timing/delay-window envelope and preregistered rejected-idea audit sampling (`research_timing`); no numeric EV-of-information score exists | PARTIAL |
| | Specialist Routing (§32) | PLANNED (mechanism TBD, ambiguity #9) |
| | `AnalysisTask` / attention-decision object (§82.9) | DEFERRED — not authorized |
| **Evidence & Research** | Point-in-time Ingestion / Evidence Lineage / Data Health (§3.1, §9, §15, §81.5); Evidence Extractor, Causal Analyst, Expectations Analyst, Adversarial Analyst, Research Synthesizer, External Validation Analyst, Survival/Reality Assessor (§33.1-33.5, §35.1-35.2) | SHIPPED |
| | `EvidenceSnapshot` (generic manifest object) | DEFERRED — not authorized; existing evidence-lineage composition already covers today's needs |
| **World / Causal Model** | Causal Analyst (§26-27, §33.2); Reference Class / Base-Rate engine (§28-29); Inside/Outside View Comparator (§33.7) | SHIPPED |
| | Reusable cross-company `MechanismModel`; Cross-company Causal Graph (§45) | PLANNED/DEFERRED — not authorized |
| **Market Expectations** | Reverse-Implied Expectations engine (§24); Expectations Analyst (§33.3) | SHIPPED |
| **Underwriting / Forecasts** | Scenario Builder (§36); Forecast Ledger (§37); Expectation Calendar (§38); Validated Asymmetry Classifier (§35.3); Thesis Object manager (§39) | SHIPPED |
| **Temporal Opportunity** | Research-timing/value-of-delay envelope; catalyst-alignment clock | PARTIAL — only ~3 of the six named clocks (catalyst, entry-window, information-latency) have any representation; repricing/fundamental-realization/invalidation clocks are not distinctly modeled anywhere |
| **Decision & Portfolio** | Decision-Support Framework / Human Decision (§40-41); Counterfactual Ledger (§42); Portfolio Causal Model's FACT half — Portfolio Snapshot / Position (§44) | SHIPPED |
| | Opportunity Cost comparator (§43); Portfolio Causal Model's DERIVED half (§44); `OpportunitySetSnapshot`; switching-hurdle formalization | PLANNED/DEFERRED — blocked on methodology; not authorized here |
| | Thesis Watch (§46) | PLANNED — its V1 trigger/materiality methodology is approved (`docs/ENGINE_SPEC.md` §46.1, `docs/METHOD_CHANGE_RFC_THESIS_WATCH_TRIGGER_MATERIALITY.md`); no implementation exists yet; not authorized by this revision |
| | `CognitionAssignment`, `PerspectiveRecord` extensions, `CapabilityBaselineSnapshot` | DEFERRED — not authorized |
| **Outcome & Learning** | Missed-Opportunity Auditor's preregistered sampling mechanism (rejected-idea audit) | PARTIAL — the one real exception in this domain |
| | Judgment Dataset/Human Labels (§47-49); Outcome Evaluation (§56); Postmortem Analyst (§33.6); Benchmarks & Complexity Attribution (§51-52); Blind Evaluation (§53-54); `methodology_trials` persistence (§81.7) | PLANNED/DEFERRED — no implementation exists yet |
| | `BenchmarkProtocol` schema, `EdgeTrial` schema, edge attribution, full-engine-vs-simple-baseline harness | DEFERRED — not authorized; `external_components`'s Acceptance/Shadow machinery (§10-14) is the pattern to extend when this is eventually built |
| **Governance** | Methodology Versioning / RFC (§64-65); `methodology_versions` persistence (§64-65, §81.7); External Component Adapter/AcceptanceSuite/ShadowComparator (§10-14) | SHIPPED |
| | Influence vocabulary (`SHADOW_ONLY`/`INFORMATIONAL_ONLY`/`DECISION_SUPPORT_ELIGIBLE`, §82.5); architecture-evolution classification (§82.7) | SHIPPED **as methodology/vocabulary only** — no code path constructs or checks either yet |

### 10.3 Cross-cutting concepts (not implementation layers)

Extending §1's existing cross-cutting list (causal graph, reference-class library, forecast ledger, expectation calendar, decision journal, outcome evaluation, historical market-truth, evidence lineage, experiment/lockbox governance, judgment dataset, benchmarks, model evaluation, data health, security) with three concepts made canonical by `methodology_v2.4`. None of these is a new module, service, or persisted table by itself:

- **Point-in-Time integrity** — already cross-cutting (§1); unchanged. `AsOfMode`/`resolve_current_per_key` (`point_in_time.temporal`) remain the one PIT query engine; `methodology_v2.4` does not introduce a second one.
- **Comparative Cognition** — architectural boundaries only (§82.9): human/AI cognition remains distinguishable from evidence; task ownership is empirical and nonstationary; blindness/exposure provenance matters; an uncontrolled comparison may be `NOT_COMPARABLE`; findings may require revalidation after a capability/process change. No comparator component exists yet — this is a constraint on any future one, not a component itself.
- **Influence state / governance** — the `SHADOW_ONLY`/`INFORMATIONAL_ONLY`/`DECISION_SUPPORT_ELIGIBLE` vocabulary (§82.5) and the MODEL/FEATURE/METHODOLOGY/ARCHITECTURE evolution classification (§82.7) sit in the Governance / Control Plane band at the top of §1's diagram, alongside `methodology_version` and the RFC process — extending that band's existing responsibilities, not adding a new plane.
- **Methodology/versioning** — unchanged in shape (§64-65); now also governs the influence-tier promotion rule (§82.5) and the architecture-evolution threshold (§82.7).

### 10.4 Explicitly not authorized

Consistent with `docs/ENGINE_SPEC.md` §82.10, this document does not claim any of the following exist as components, and none is authorized by this revision: `EvidenceSnapshot`, `AnalysisTask`, `CognitionAssignment`, `PerspectiveRecord` extensions, `CapabilityBaselineSnapshot`, `BenchmarkProtocol` schema, `EdgeTrial` schema, learned attention allocation, learned human-vs-AI routing, Personal Error modeling, portfolio optimization, Opportunity Cost, Thesis Watch implementation, Cross-Company Causal Graph, remaining Portfolio Risk methodology, counterfactual outcome-evaluation methodology, or a regime/crash-warning formula. Their appearance in §10.2's table as PLANNED/DEFERRED is a status marker, not a commitment or a schema. (Thesis Watch's V1 trigger/materiality *methodology* — not its implementation — is approved separately, `docs/ENGINE_SPEC.md` §46.1; this revision's own non-authorization list is unaffected by that separate approval.)
