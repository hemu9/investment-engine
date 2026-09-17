# Investment Engine — Implementation Plan (Pre-Code Understanding Checkpoint)

**Status:** Understanding/planning artifact only. No source code has been written.
**Source of truth:** `docs/ENGINE_SPEC.md` (all section numbers below refer to it).
**Repo state at time of writing:** empty except for `CLAUDE.md` and `docs/ENGINE_SPEC.md`. No commits, no source tree. Phase 0 ("existing-system audit") therefore has nothing to inspect beyond confirming this.

This document is the output of CLAUDE.md's required pre-implementation workflow: read the spec, state understanding, identify assumptions/ambiguities, and produce a plan — before writing any implementation code.

---

## 1. System-level architecture map

```
                         GOVERNANCE / CONTROL PLANE
        (methodology_version, RFC process §65, OSS admission §10-14,
         shadow mode §13, model lifecycle §59, security §16)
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
   §28-29 → Adversarial Analyst §33.4 → Research Synthesizer §33.5 →
   Scenarios §36 → Forecast Ledger §37 → Expectation Calendar §38
                                 ▼
                        THESIS OBJECT §39 (frozen after decision)
                                 ▼
   ┌───────────────────────┬───────────────────────┬───────────────────────┐
   │ C. THESIS/VALUATION    │ D. PORTFOLIO SHARED-   │ E. REGIME/CRASH        │
   │ WATCH §46 (monitors    │ ASSUMPTION RISK        │ WARNING (plan-level    │
   │ A/B outputs + theses   │ §44-45 (cross-company  │ addition — see note    │
   │ over time)             │ graph, driver clusters)│ below; not named       │
   │                        │                        │ verbatim in spec)      │
   └───────────────────────┴───────────────────────┴───────────────────────┘
                                 ▼
                DECISION DISCIPLINE §40 → HUMAN DECISION §41
                                 ▼
        DECISION JOURNAL §67 + COUNTERFACTUAL LEDGER §42 + OPPORTUNITY
                          COST §43 (frozen snapshot)
                                 ▼
   OUTCOME EVALUATION §56 → POSTMORTEM §33.6 → JUDGMENT DATASET §47-48
                                 ▼
        LEARNING GOVERNANCE: benchmarks §51, complexity attribution §52,
        blind eval §53-54, missed-opportunity audit §55, label quality §49
```

Causal graph, reference-class library, forecast ledger, expectation calendar, decision journal, outcome evaluation, judgment dataset, benchmarks, model evaluation, data health, and security are cross-cutting (§5), not owned by any single workflow.

---

## 2–4. Component inventory: inputs, outputs, deterministic vs. LLM

| Component | Spec § | Input | Output | Det. or LLM |
|---|---|---|---|---|
| Universe Snapshot Manager | §8 | exchange/reference data | dated `UniverseSnapshot` rows | Det |
| Point-in-time Ingestion / Source Store | §3.1, §9, §66-67 | filings, transcripts, gov databases, prices, consensus | `source_documents`, provenance fields | Det |
| Sandboxed Extraction / Evidence Extractor | §16, §33.1 | raw untrusted documents | structured facts, no recommendation | LLM (privilege-isolated, schema-validated) |
| Company State History builder | §17 | structured facts | per-metric time series | Det |
| Data Health Monitor | §15 | ingestion/provider telemetry | `GOOD/DEGRADED/INVALID` | Det |
| External Component Adapter/AcceptanceSuite/ShadowComparator | §10-14, Phase 0.5 | candidate OSS lib + our test contract | `USE/WRAP/EXTRACT/REIMPLEMENT/REJECT` report | Det framework; human promotion decision |
| Prior/Current Delta + Comparability Check | §19 | company state, historical baseline | `comparability_status`, normalized delta or `NOT_COMPARABLE` | Det |
| Change Candidate generator | §18, §20 | delta + comparability | `ChangeCandidate` | Det |
| Materiality Gate | §21 | ChangeCandidate | separate magnitude/persistence/transmission/evidence-quality/novelty scores | Det |
| Immediate Repricing Gate | §22 | event-time prices, market/sector indices, consensus | `UNPRICED/PARTIAL/HEAVY/EXTREME/UNKNOWN` | Det |
| Long-term Rerating Context | §23 | 6m/1y/3y/5y valuation & estimate history | rerating context | Det |
| Reverse-Implied Expectations engine | §24 | price + valuation model | `implied_expectation`, assumptions, sensitivity | Det (numerical solve) |
| Expectations Analyst | §33.3 | reverse-implied output, consensus, valuation, narrative | interpretation of the gap | LLM (interprets, does not invent) |
| Reference Class / Base-Rate engine | §28-29 | historical event library | sample_size, distribution, success rate, selection biases | Det (statistics); matching may need semantic judgment |
| Causal Analyst | §26-27, §33.2 | facts, state, deltas | causal chain w/ evidence/counterevidence/confidence/falsifier | LLM |
| Adversarial Analyst | §33.4 | causal chain | attacks on specific assumptions | LLM |
| Research Synthesizer | §33.5 | validated structured outputs (causal, adversarial, expectations) | combined synthesis that preserves, per claim: supporting evidence, counterevidence, source provenance, confidence, falsifier, unresolved disagreement, and missing information — never forced consensus | LLM (single schema-constrained call by default; see note below) |
| Scenario Builder (Bull/Base/Bear) | §36 | causal chain, reference class | probability-weighted ranges (sum to 1) | Hybrid: LLM assumptions under schema, Det valuation math |
| EV-of-Information scorer / Research Queue | §30-31, §61 | unknowns, decision sensitivity, cost estimates | `EV_INFORMATION_PRIORITY`, ranked queue | Det scoring; question phrasing may be LLM |
| Specialist Routing | §32 | discovered candidate | assigned research lens | **TBD — see ambiguity #9; do not read as decided** |
| Forecast Ledger | §37 | thesis, falsifiable questions | immutable forecast records, later Brier score | Det storage; content LLM-authored |
| Expectation Calendar | §38 | thesis milestones | `OCCURRED/DELAYED/FAILED_TO_OCCUR/UNKNOWN` | Det |
| Thesis Object manager | §39 | all upstream outputs | versioned, frozen-after-decision Thesis | Det |
| Decision Discipline engine | §40-41 | old vs. new thesis | structured diff | Det |
| Human Decision | §40-41 | decision discipline diff | `BUY/ADD/HOLD/TRIM/EXIT/WATCH/AVOID/NO_ACTION` + reason | Human |
| Counterfactual Ledger | §42 | actual decision + alternatives | tracked 30/90/180d counterfactual paths | Det |
| Opportunity Cost comparator | §43 | position vs. best alternative | comparison | Det |
| Cross-company Causal Graph | §45 | company relationships, evidence | edges, second-order candidates | Hybrid |
| Thesis Watch | §46 | monitored variables | trigger → causal update → new thesis version | Det trigger, LLM re-analysis |
| Portfolio Causal Model | §44 | positions, driver clusters | `risk_state` per position (shared-driver risk only) | Det, LLM-assisted clustering |
| Regime/Crash Warning Monitor *(plan clarification — not named verbatim in spec; see note below)* | none directly; generalizes §44's risk-state concept to a portfolio/market level | multiple independent, price- and non-price warning families (families themselves TBD — see ambiguity #17) | portfolio-level regime warning; triggers human review only — never autonomous selling, hedging, or reweighting | Det aggregation of warning families; family definitions are a methodology decision, not yet made |
| Outcome Evaluation | §56.1-56.6 | fundamentals, forecasts, prices, decision record | outcome breakdown across 6 dimensions | Det; process outcome (56.6) needs LLM/human |
| Postmortem Analyst | §33.6 | original evidence/forecast, new evidence, outcome | postmortem, not price-outcome-only | LLM |
| Judgment Dataset / Human Labels | §47-49 | model + human judgments, outcomes | labeled dataset w/ disputed/revised states | Det storage; labeling is Human |
| Missed-Opportunity Auditor | §55 | sampled non-promoted candidates | classification (`MISSED_DISCOVERY` etc.) | Det sampling; classification LLM/human |
| Benchmarks & Complexity Attribution | §51-52 | system outputs w/ and w/o component | precision/recall/calibration deltas | Det |
| Blind Evaluation partitioning | §53-54 | historical data | DEVELOPMENT/VALIDATION/HIDDEN TEST | Det (process discipline) |
| Model Lifecycle / Shadow Evaluation | §59 | candidate model version | shadow → review → promote/reject | Det harness; Human review gate |
| Rejection Memory | §63 | rejected candidates | reason, evidence, reopen conditions | Det |
| Methodology Versioning / RFC | §64-65 | proposed method change | `METHOD CHANGE RFC` | Human-approved; Claude may draft only |

**Note on every row marked "LLM" or "Hybrid" above (Evidence Extractor, Expectations Analyst, Causal Analyst, Adversarial Analyst, Research Synthesizer, Scenario Builder, Postmortem Analyst):** these are logical responsibilities (named roles per §33), not a mandate for autonomous agents. The default implementation for each is the simplest schema-constrained LLM operation capable of performing the role — a single validated call/response, not an agent loop, independent memory, agent framework, multi-agent orchestration, or agent-to-agent debate. Agentizing any of these roles is an architectural choice that requires benchmarked evidence of incremental value (§3.5, §51-52), not the default reading of a role name like "Analyst." This applies uniformly and is not re-stated per row.

**Note on the Research Synthesizer specifically:** agreement between separate LLM calls (e.g., Causal Analyst and Adversarial Analyst converging) is not independent evidence and must not be treated as increasing confidence on its own (§3.4, Principle 2). The Synthesizer's job is to preserve disagreement, not resolve it into consensus.

### Portfolio risk vs. regime/crash warning are distinct concerns

The Portfolio Causal Model (§44) answers "what hidden bet does this portfolio share across positions" — a position-level, shared-driver question. This plan adds a separate, portfolio/market-level concept, the **Regime/Crash Warning Monitor**, at the user's explicit request in `docs/PLAN_REVIEW_PROMPT.md`. It is not named verbatim anywhere in `ENGINE_SPEC.md` and should be treated as a plan-level clarification pending reconciliation with the spec (via an update to `ENGINE_SPEC.md` itself, or a Method Change RFC per §65) before it is implemented. Four concepts must be kept distinct and never collapsed into one signal:

1. **Company thesis deterioration** — handled by Thesis Watch (§46): has a specific company's causal story broken?
2. **Valuation/expectations deterioration** — handled by the Expectations/Reverse-Implied pipeline (§24-25, §33.3): has the market's implied view moved against the thesis, independent of any operational change?
3. **Shared-driver portfolio risk** — handled by the Portfolio Causal Model (§44-45): do multiple positions depend on the same causal assumption?
4. **Regime/crash warning** — a portfolio- or market-wide severe-drawdown warning, independent of 1–3, that must draw on **multiple independent warning families** and **include non-price evidence** (not solely a price/volatility trigger). Which warning families to use, how they combine, and what constitutes "independent" are methodology decisions not yet made (see ambiguity #17) — this plan states the requirement, not the implementation.

A regime/crash warning, like every other signal in this system, **triggers human review only**. It never autonomously sells, hedges, or changes portfolio weights (consistent with §1's prohibition on autonomous trading and Principle-level human ownership of decisions, §41).

---

## 5. Human-in-the-loop points

- Final decision taxonomy output is always human-owned (§41).
- Decision Discipline surfaces the full diff but never blocks a non-thesis-driven decision — it only forces the reason to be explicit (§40). Before any human chooses `BUY/ADD/HOLD/TRIM/EXIT/WATCH/AVOID/NO_ACTION`, this diff must be a **consistent, repeatable structured comparison**, covering at minimum: thesis change, evidence change, valuation/implied-expectations change, catalyst/expectation-calendar change, downside/falsification evidence, opportunity cost (§43), portfolio/shared-driver risk (§44), and relevant uncertainty/missing information. The point is that the comparison framework itself does not change from decision to decision — only its inputs do — so decisions remain comparable over time. This does not convert the decision into autonomous capital allocation; the human still owns the choice.
- A Regime/Crash Warning (see note above) triggers mandatory human review of affected positions/theses; it never autonomously sells, hedges, or reweights.
- Human labeling (`RELEVANT_INTERESTING`, `PROMOTE/WATCH/REJECT`, etc.) is never auto-generated (§48), and is itself subject to label-quality checks (§49).
- Disagreement between human/model/deterministic-calc on materiality, expectations, valuation, or thesis validity is escalated to a human, never mechanically averaged (§3.4, §58).
- Method Change RFCs require human approval before methodology changes (materiality rules, change definitions, repricing/expectations/scenario methodology, research ranking philosophy, decision taxonomy, portfolio-risk methodology, learning labels, evaluation methodology) take effect (§65, §77).
- OSS component promotion (`USE/WRAP/EXTRACT/REIMPLEMENT/REJECT`) and shadow-mode promotion are reduced to a short report for human sign-off (§13-14).
- Model version promotion goes through a human review gate after shadow evaluation (§59).
- Hidden-test evaluation is process-isolated from active methodology development (§53).

---

## 6. Persistent state / data to be stored

From §67, grouped by function:

- **Identity & universe**: `companies`, `securities`, `universe_snapshots`
- **Evidence & provenance**: `source_documents`, `source_chunks`, `source_metadata`
- **Metrics**: `metric_definitions`, `metric_observations`
- **Health**: `data_health_runs`
- **Discovery**: `events`, `change_candidates`, `change_baselines`
- **Repricing**: `price_observations`, `event_repricing`
- **Expectations**: `implied_expectations`, `reference_classes`
- **Research/causal**: `research_runs`, `research_claims`, `causal_nodes`, `causal_edges`, `company_relationships`
- **Forward-looking**: `scenario_sets`, `forecasts`, `expectation_calendar`
- **Thesis**: `theses`, `thesis_versions` (immutable once frozen — §39, §75)
- **Learning**: `human_labels`, `model_judgments`, `disagreements`
- **Decisions**: `decisions`, `decision_counterfactuals`
- **Portfolio**: `portfolio_snapshots`, `positions`, `causal_driver_exposures`, `regime_warnings` (new — records for the Regime/Crash Warning Monitor described above; warning family, evidence, independence rationale, and status; exact schema deferred to `data_model.md` and the underlying methodology decision, not specified here)
- **Evaluation**: `outcome_snapshots`, `postmortems`
- **Model ops**: `model_runs`, `agent_traces`
- **Governance**: `component_evaluations`, `oss_component_reviews`, `methodology_versions`

Bitemporal fields (§3.1) are needed wherever point-in-time correctness matters. The spec states this as a general principle, not scoped per table — treated here as platform-wide until the data model doc pins down exceptions (see ambiguity #13 below).

**Point-in-time semantics must not be collapsed for implementation convenience, and — critically — public information availability must not be collapsed with this system's own ingestion history.** `docs/data_model.md` §2 is the authoritative definition (superseding the earlier version of this section, which incorrectly used a single `available_at` field for both meanings). It defines seven time dimensions and two separate query modes:

1. **Event/effective time** (`effective_at`) — when the underlying fact was true in the world.
2. **Source publication time** (`source_published_at`) — when the source was published or released.
3. **Public/market information availability time** (`publicly_available_at`) — when the information actually became obtainable by a diligent market participant, set to the *true historical* date even when this system ingests/backfills the record much later.
4. **System ingestion time** (`ingested_at`) — when this system's pipeline actually fetched the raw source.
5. **System recording time** (`recorded_at`) — when this system persisted the resulting observation.
6. **Revision/restatement time** — represented by a new row's own dimensions 3–5, never an edit to the prior row.
7. **Supersession time** — tracked separately per query mode: `superseded_publicly_at` and `superseded_in_system_at`.

Two distinct as-of queries follow from this: `RESEARCH_AS_OF(T)` (historical research/backtesting — "what could an investor have known at T," using `publicly_available_at`/`superseded_publicly_at`) and `OPERATIONAL_REPLAY_AS_OF(T)` (what this specific engine actually possessed at T, using `recorded_at`/`superseded_in_system_at`). **A historical backfill performed today must not make old information appear unavailable to a research query until today's ingestion date** — `publicly_available_at` must reflect the true historical date regardless of when this system got around to ingesting it. See `docs/data_model.md` §2–2.3 for the full definitions and worked examples (including a backfill example specifically demonstrating this).

---

## 7. Major data dependencies

**External (categories per §9, §17 — no vendors named, see ambiguity #1):**
SEC/regulatory filings + XBRL, company earnings releases, government/regulatory databases, official contracts/clinical registries/permits/awards, call transcripts, secondary reporting, analyst research, social/community sources (leads only), market price data, consensus estimates, corporate-actions/reference data.

**Internal sequencing dependencies:**
- Change/Mispricing Discovery require the point-in-time platform, evidence layer, and company state first.
- Repricing (Phase 3) must run before expensive research is triggered — a hard ordering constraint from §22, not just a phase preference.
- Reference classes (Phase 6) need accumulated, point-in-time-constructible historical candidates, which requires Discovery to already be running.
- Mispricing Discovery (Phase 12) is deliberately deferred until reverse-expectations and evaluation infrastructure exist, to avoid becoming an unaccountable scanner.
- Portfolio Risk (Phase 10) and Cross-Company Graph (Phase 13) depend on real positions/theses/relationships already existing.

---

## 8. Failure modes, leakage risks, and biases to guard against

- Look-ahead leakage into historical queries (§3.1) — critical defect.
- Survivorship bias from using present-day universe membership in historical tests (§8).
- Price contaminating change detection (§B intro) / false cheapness from a low multiple alone (§7, §71 golden case).
- Overfitting to rediscover past winners; must beat simple baselines (§51, §75).
- False consensus from agent agreement — confidence must not rise merely because agents agree (Principle 2); disagreement is preserved, never averaged (§3.4, §58).
- Fabricated/invented values — `UNKNOWN` etc. must be legitimate terminal states (§3.3).
- Prompt injection from hostile external documents; extraction agents are privilege-limited and cannot trade or modify methodology/memory (§16).
- Silent data degradation — `DATA_HEALTH = INVALID` must halt normal-confidence output (§15).
- Gamed/fake comparability — non-comparable baselines must be marked `NOT_COMPARABLE`, not silently forced (§19, §71).
- Hindsight-contaminated human labels used as training targets (§49).
- Premature fine-tuning (§50).
- Counterfactual overreach — better counterfactual PnL never implies the actual decision was wrong (§42).
- Judging reasoning purely by price outcome, in either direction (Principle 6, §56.6, §33.6).
- Survivorship in the discovery funnel itself — a scanner that produces almost nothing can look "accurate"; requires missed-opportunity sampling (§55).
- Uncontrolled model/OSS drift — all promotions go through shadow mode and acceptance criteria (§13, §59).
- Irreversible thesis mutation — frozen thesis versions are never overwritten (§39, §75).
- Complexity without measurable benefit (§3.5, §52).
- Absence-of-event blindness — a failed-to-occur milestone must be actively tracked as evidence (§38, Principle 7).
- Regime/crash false alarms from a single warning family — relying on one signal (especially a price-only one) risks both false positives that erode trust and false negatives when that one family fails to fire; the requirement for multiple *independent* families with non-price evidence exists specifically to guard against this.
- Regime warnings collapsing into autonomous action — a warning is a review trigger, never authorization to sell, hedge, or reweight; conflating the two would violate the no-autonomous-trading rule (§1, Principle-level human ownership, §41).

---

## 9. Ambiguous or underspecified requirements

Flagged rather than silently resolved, per CLAUDE.md:

1. No named data providers — only categories (§9, §17); §10's OSS list (EdgarTools, OpenBB, etc.) is illustrative, not mandatory.
2. No numeric materiality thresholds or scoring formula for magnitude/persistence/transmission/evidence-quality/novelty (§21).
3. No formula for combining EV-of-Information inputs into a single priority ranking (§30).
4. No canonical valuation methodology — §24 lists reverse-implied methods as "possible," not mandated; no per-company-type valuation-method mapping.
5. Universe inclusion criteria unspecified (market-cap floor, liquidity minimum, exchange list) — §8 gives schema only.
6. No cadence/scheduling model — §69 shows manual CLI invocation; unclear if ingestion/discovery should be scheduled or event-triggered.
7. "4–8 comparable quarters" (§19) is a stated preference, not a hard rule; fallback behavior outside that window is undefined.
8. Reference-class construction/matching method unspecified — rule-based, taxonomy, or embedding similarity (§28).
9. Specialist Routing classification logic unspecified — rule-based vs. LLM-classified (§32).
10. No stated LLM vendor/model policy or definition of how many distinct "models" §58's Model A/B comparison implies.
11. UI surface unclear — only CLI is specified (§69); no stated dashboard/UI scope.
12. Single-user vs. multi-user usage is unstated, relevant to label provenance and RFC/decision authority.
13. Bitemporal scope — §3.1 states the requirement generally ("important records"); not explicit whether every §67 table needs full bitemporal treatment.
14. Position/portfolio-construction mechanics — `positions`/`portfolio_weight` exist in schema (§44) despite the system explicitly not doing capital allocation; entry mechanism (manual vs. brokerage import) is unstated.
15. Disagreement escalation mechanics — §58 says "escalate" without defining the channel (blocking review command vs. passive stored record).
16. No cost budget or unit definition for the cost/research-time metrics required by §60.
17. **Regime/Crash Warning Monitor is a plan-level addition, not present verbatim in `ENGINE_SPEC.md`.** Neither the specific warning families, their independence criteria, combination logic, nor trigger thresholds are defined anywhere. This requirement is stated in this plan at the user's explicit request (`docs/PLAN_REVIEW_PROMPT.md`) but still needs either an `ENGINE_SPEC.md` update or a Method Change RFC (§65) before implementation, and the family/threshold choices themselves are exactly the kind of materiality/methodology decision Claude Code may not make unilaterally (§77).
18. **`company_relationships` category is undecided** — some edges (e.g., a disclosed supplier relationship in a filing) are FACT-sourced, others (e.g., an LLM-inferred competitive relationship) are INFERENCE (§45 doesn't specify sourcing or storage discriminator). Centralized here from `docs/data_model.md` §7; see that document for full framing. Recommend resolving when Phase 13 (Cross-Company Graph) is actually built.

Recommendation: treat #2, #3, #4, #8, #10, and #17 as first Method Change RFC candidates (§65) once the relevant phase is reached, rather than resolving them by convention now — they fall squarely under what Claude Code may not autonomously define (§77). #18 is a data-modeling/engineering ambiguity, not a methodology one, and can be resolved by ordinary implementation-phase design work rather than an RFC. This revision intentionally does not resolve any of #1–#18 even though it touches nearby architecture (portfolio risk, decision framework, LLM roles, point-in-time semantics, OSS acceptance process, security) — per `docs/PLAN_REVIEW_PROMPT.md`'s explicit constraint.

---

## 10. Proposed implementation sequence

Following §73/§74/§79 as written, mapped onto the current (empty) repo:

1. **Phase 0 — Existing-system audit.** Trivial here: no code exists. Still produces `current_system_audit.md`, `target_architecture.md`, `migration_plan.md` per §79, with the finding that this is a greenfield build.
2. **Phase 0.5 — External component framework.** `ExternalComponentAdapter`, `AcceptanceSuite`, `ShadowComparator`, `ComponentEvaluationReport` — mechanism only; no library integrated yet (§10-14).
3. **Phase 1 — Point-in-time data foundation.** Entity IDs, universe snapshots, raw source store, provenance, bitemporal fields, metric observations, data-health framework, plus leakage tests proving: (a) future info can't enter historical queries, (b) restatements don't overwrite history, (c) missing data yields explicit degraded/invalid states, (d) raw external text can't alter trusted instructions, (e) provider output is swappable without changing methodology (§74, §79).
4. **Stop.** Do not proceed to Phase 2 automatically — produce a checkpoint report (what was implemented, test results, unresolved architectural risks, data-provider limitations, deviations from spec, Phase 2 recommendations) per §79's explicit instruction.
5. **Phases 2–15**, in the order fixed by §73: Change Discovery (2) → Repricing (3) → Reverse Expectations (4) → Structured Research (5) → Reference Classes (6) → EV-of-Information (7) → Underwriting/Forecasts (8) → Decision Journal/Counterfactuals (9) → Portfolio Risk (10) → Outcome Evaluation (11) → Mispricing Engine (12, deliberately last of the two discovery engines) → Cross-Company Graph (13) → Judgment Dataset (14) → Learned Models (15, evidence-gated, never for autonomous stock selection).

### Outstanding conflict to resolve before Phase 0.5 begins

§79 requires six docs before any Phase 0.5/1 implementation: `current_system_audit.md`, `target_architecture.md`, `migration_plan.md`, `data_model.md`, `open_source_policy.md`, `security.md`. `docs/IMPLEMENTATION_PLAN.md` (this file) is not one of the six — it is a separate pre-implementation understanding/planning artifact. **All six** of the required documents remain outstanding relative to the spec's required sequence and should be produced next, before any Phase 0.5 code is written.

---

## Acceptance criteria for the next milestone (Phase 0.5 + Phase 1)

Per CLAUDE.md workflow step 5 ("define acceptance tests" before implementing) and §74/§79:

- [ ] `current_system_audit.md`, `target_architecture.md`, `migration_plan.md`, `data_model.md`, `open_source_policy.md`, `security.md` exist and are internally consistent with this plan.
- [ ] `ExternalComponentAdapter` interface + `AcceptanceSuite` contract + `ShadowComparator` + `ComponentEvaluationReport` format exist, with zero OSS libraries yet integrated into a material workflow.
- [ ] Stable company/security IDs and dated `UniverseSnapshot` schema implemented, supporting ticker changes, mergers, delistings, symbol reuse, spin-offs, multiple share classes (§8).
- [ ] Raw source-document store with full provenance and evidence-anchor fields (`source_id`, `source_type`, `source_date`, `document_location`, `source_chunk_id`/locator, `source_content_hash`, `extractor_model_version`, §9; see `docs/data_model.md` §1.2).
- [ ] Bitemporal fields present on point-in-time-sensitive records per `docs/data_model.md` §2: `effective_at`, `source_published_at`, `publicly_available_at`, `ingested_at`, `recorded_at`, `superseded_publicly_at`, `superseded_in_system_at` — with public/market availability kept structurally separate from this system's own ingestion/recording history, not collapsed into one field.
- [ ] Both as-of query modes implemented and distinguishable: `RESEARCH_AS_OF(T)` (uses `publicly_available_at`/`superseded_publicly_at`) and `OPERATIONAL_REPLAY_AS_OF(T)` (uses `recorded_at`/`superseded_in_system_at`) — see `docs/data_model.md` §2.1.
- [ ] Metric observation store supporting metric-specific definitions (§17-19), with observations treated as source-reported claims (FACT in the §1.1 sense), not verified truth.
- [ ] Data-health framework producing `GOOD/DEGRADED/INVALID` from source freshness, arrival expectations, error rate, missingness, schema drift, provider disagreement, price/universe completeness (§15).
- [ ] Automated leakage tests demonstrating: a `RESEARCH_AS_OF(T)` query cannot see information whose `publicly_available_at` is after T, including for backfilled records ingested long after T (`docs/data_model.md` §2.3's backfill case); a later restatement does not overwrite the historically-known value; missing source data produces an explicit degraded/invalid state rather than a fabricated value; raw external document text cannot alter trusted system instructions, and extraction output is treated as an untrusted candidate observation rather than an automatically-trusted fact (`docs/security.md` §1, §5); swapping a provider implementation does not require changing investment methodology code.
- [ ] No agent framework, automated trading, fine-tuning, portfolio optimization, multi-agent debate system, full backtesting stack, or blanket OSS integration introduced at this stage (§79 explicit exclusions).
