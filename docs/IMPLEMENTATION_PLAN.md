# Investment Engine — Implementation Plan and Design Checkpoint

**Status:** Planning artifact. The original pre-code sections (§1-9) remain historical planning context, written when the repository was empty, and are preserved as such — they are not rewritten to match current terminology. **Current repository state (reconciled against shipped code on 2026-10-08, S0a):** Phases 0.5 through 9 are implemented and merged. So are the out-of-band (unnumbered) components listed in §10.2: Decision Discipline (§40-41), Counterfactual Ledger (§42), Portfolio Snapshot (§44 FACT half), `methodology_versions`, the Thesis Watch V1 gate and its integrations, the derived Attention/Research Queue surfacing layer, shadow-only daily orchestration, Operational V1's three gap closures, Open-World Discovery V1, the live-data producers, and the Evaluation Foundation and Corpus V2 -003 work. §10 below is the current, authoritative statement of what is shipped, partial, and deferred, and supersedes this section's own historical "empty repo" framing for forward-planning purposes; it does not supersede §1-9's historical content, which remains valid design history.

**Active methodology:** `methodology_v2.4` (`docs/ENGINE_SPEC.md` §82, approved 2026-09-23 — `docs/METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md`), superseding `methodology_v2.2` directly (`methodology_v2.3` was never adopted as an active version). **Pending:** `methodology_v2.5` (quality-first capital allocation) was approved with amendments by the owner on 2026-10-08 (`docs/METHOD_CHANGE_RFC_QUALITY_FIRST_CAPITAL_ALLOCATION.md`, Revision 3, with decisions D1–D18 and resolutions U1–U9; draft PR #13). The owner authorized its canonicalization into `ENGINE_SPEC.md` (U5), which is prepared as a separate draft PR and never merged automatically. Until that PR merges, `v2.4` remains the recorded active version and no `methodology_versions` row exists for `v2.5`. See §10.2. `methodology_v2.1` (2026-09-17, Validated Asymmetry) and `methodology_v2.2` (2026-09-17, Adversarial Design) remain in force, unchanged, under `v2.4` — see §11-13 below for each amendment's own planning implications.
**Source of truth:** `docs/ENGINE_SPEC.md` (all section numbers below refer to it).
**Original repo state at time of writing:** empty except for `CLAUDE.md` and `docs/ENGINE_SPEC.md`; that statement is historical and does not describe the current repository.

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
   §28-29 → Survival/Reality + External Validation §35.1-35.3 →
   Adversarial Analyst §33.4 → Research Synthesizer §33.5 →
   Scenarios §36 → Validated Asymmetry Classification §35.3 →
   Forecast Ledger §37 → Expectation Calendar §38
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

Causal graph, reference-class library, forecast ledger, expectation calendar, decision journal, outcome evaluation, historical market-truth, evidence lineage, experiment/lockbox governance, judgment dataset, benchmarks, model evaluation, data health, and security are cross-cutting (§5, §81), not owned by any single workflow.

---

## 2–4. Component inventory: inputs, outputs, deterministic vs. LLM

| Component | Spec § | Input | Output | Det. or LLM |
|---|---|---|---|---|
| Universe Snapshot Manager | §8 | exchange/reference data | dated `UniverseSnapshot` rows | Det |
| Point-in-time Ingestion / Source Store | §3.1, §9, §66-67 | filings, transcripts, gov databases, prices, consensus | `source_documents`, provenance fields | Det |
| Evidence Lineage / Dependence Graph | §81.5 | source and evidence records | originating-source lineage and independence groups | Det |
| Historical Market-Truth / Security Outcome Layer | §81.2 | prices, corporate actions, stable security identities | economically correct security outcomes, including delistings | Det |
| Sandboxed Extraction / Evidence Extractor | §16, §33.1 | raw untrusted documents | structured facts, no recommendation | LLM (privilege-isolated, schema-validated) |
| Company State History builder | §17 | structured facts | per-metric time series | Det |
| Data Health Monitor | §15 | ingestion/provider telemetry | `GOOD/DEGRADED/INVALID` | Det |
| External Component Adapter/AcceptanceSuite/ShadowComparator | §10-14, Phase 0.5 | candidate OSS lib + our test contract | `USE/WRAP/EXTRACT/REIMPLEMENT/REJECT` report | Det framework; human promotion decision |
| Prior/Current Delta + Comparability Check | §19 | company state, historical baseline | `comparability_status`, normalized delta or `NOT_COMPARABLE` | Det |
| Change Candidate generator | §18, §20 | delta + comparability | `ChangeCandidate` | Det |
| Materiality Gate | §21 | ChangeCandidate | separate magnitude/persistence/transmission/evidence-quality/novelty scores | Det |
| Immediate Repricing Gate | §22 | event-time prices, market/sector indices, consensus | `UNPRICED/PARTIAL/HEAVY/EXTREME/UNKNOWN` | Det |
| Long-term Rerating Context | §23 | 6m/1y/3y/5y valuation & estimate history | rerating context | Det |
| Reverse-Implied Expectations engine | §24-25, §81.6 | price + valuation model | implied state or `UNDERIDENTIFIED` expectation surface/range | Det (numerical solve) |
| Expectations Analyst | §33.3 | reverse-implied output, consensus, valuation, narrative | interpretation of the gap | LLM (interprets, does not invent) |
| Reference Class / Base-Rate engine | §28-29 | historical event library | sample_size, distribution, success rate, selection biases | Det (statistics); matching may need semantic judgment |
| Causal Analyst | §26-27, §33.2 | facts, state, deltas | causal chain w/ evidence/counterevidence/confidence/falsifier | LLM |
| Adversarial Analyst | §33.4 | causal chain | attacks on specific assumptions | LLM |
| Research Synthesizer | §33.5 | validated structured outputs (causal, adversarial, expectations, survival, external validation) | combined synthesis that preserves, per claim: supporting evidence, counterevidence, source provenance, confidence, falsifier, unresolved disagreement, and missing information — never forced consensus | LLM (single schema-constrained call by default; see note below) |
| Survival / Reality Assessor | §35.1 | balance sheet, cash flow/burn, debt, dilution, governance/accounting evidence, catalyst requirements | `PASS/WATCH/FAIL/UNKNOWN` + component evidence | Hybrid: deterministic calculations + schema-constrained interpretation of sourced flags |
| External Validation Analyst | §9.1, §35.2 | contracts, customer/partner evidence, ownership/board relationships, strategic financing, technical validation | validator relationships + component assessments + independence groups | Hybrid: extraction/semantic interpretation + deterministic de-duplication/aggregation |
| Validated Asymmetry Classifier | §35.3 | survival, validation, expectations gap, payoff asymmetry, confirmability | 5-state underwriting classification | Deterministic rule shell over explicit components; methodology changes require RFC |
| Scenario Builder (Bull/Base/Bear) | §36, §81.9 | causal chain, reference class, omitted-risk prompts | probability-weighted ranges plus completeness assessment | Hybrid: LLM assumptions under schema, Det valuation math/checks |
| EV-of-Information scorer / Research Queue | §30-31, §61 | unknowns, decision sensitivity, cost estimates | `EV_INFORMATION_PRIORITY`, ranked queue | Det scoring; question phrasing may be LLM |
| Specialist Routing | §32 | discovered candidate | assigned research lens | **TBD — see ambiguity #9; do not read as decided** |
| Forecast Ledger | §37 | thesis, falsifiable questions | immutable forecast records, later Brier score | Det storage; content LLM-authored |
| Expectation Calendar | §38 | thesis milestones | `OCCURRED/DELAYED/FAILED_TO_OCCUR/UNKNOWN` | Det |
| Thesis Object manager | §39 | all upstream outputs | versioned, frozen-after-decision Thesis | Det |
| Decision Discipline engine | §40-41 | old vs. new thesis | structured diff | Det |
| Human Decision | §40-41 | decision discipline diff | `BUY/ADD/HOLD/TRIM/EXIT/WATCH/AVOID/NO_ACTION` + reason | Human |
| Counterfactual Ledger | §42 | actual decision + alternatives | tracked 30/90/180d counterfactual paths | Det |
| Decision/Execution Context | §81.3 | frozen decision-support state, market session | decision time, earliest executable time, entry convention, costs/liquidity | Det; human supplies decision |
| Opportunity Cost comparator | §43 | position vs. best alternative | comparison | Det |
| Cross-company Causal Graph | §45 | company relationships, evidence | edges, second-order candidates | Hybrid |
| Thesis Watch | §46 | monitored variables | trigger → causal update → new thesis version | Det trigger, LLM re-analysis |
| Portfolio Causal Model | §44 | positions, driver clusters | `risk_state` per position (shared-driver risk only) | Det, LLM-assisted clustering |
| Regime/Crash Warning Monitor *(plan clarification — not named verbatim in spec; see note below)* | none directly; generalizes §44's risk-state concept to a portfolio/market level | multiple independent, price- and non-price warning families (families themselves TBD — see ambiguity #17) | portfolio-level regime warning; triggers human review only — never autonomous selling, hedging, or reweighting | Det aggregation of warning families; family definitions are a methodology decision, not yet made |
| Outcome Evaluation | §56.1-56.6, §81.2/§81.11-81.15 | fundamentals, forecasts, corporate actions, prices, decision context | truth-aware, attainable, factor/contextualized outcome breakdown | Det; process outcome (56.6) needs LLM/human |
| Factor / Opportunity-Set Attribution | §81.11-81.12 | outcome, benchmarks, historical opportunity set | common-risk and relative-alternative attribution | Det; benchmark choice explicit/frozen |
| Postmortem Analyst | §33.6 | original evidence/forecast, new evidence, outcome | postmortem, not price-outcome-only | LLM |
| Judgment Dataset / Human Labels | §47-49 | model + human judgments, outcomes | labeled dataset w/ disputed/revised states | Det storage; labeling is Human |
| Missed-Opportunity Auditor | §55 | sampled non-promoted candidates | classification (`MISSED_DISCOVERY` etc.) | Det sampling; classification LLM/human |
| Benchmarks & Complexity Attribution | §51-52 | system outputs w/ and w/o component | precision/recall/calibration deltas | Det |
| Blind Evaluation partitioning | §53-54 | historical data | DEVELOPMENT/VALIDATION/HIDDEN TEST | Det (process discipline) |
| Model Lifecycle / Shadow Evaluation | §59 | candidate model version | shadow → review → promote/reject | Det harness; Human review gate |
| Methodology Trial / Evaluation Lockbox Registry | §81.7, §81.15 | experiments, variants, evaluation partitions | exposure history, retirement and selection-bias metadata | Det records; human methodology decisions |
| Rejection Memory | §63 | rejected candidates | reason, evidence, reopen conditions | Det |
| Methodology Versioning / RFC | §64-65 | proposed method change | `METHOD CHANGE RFC` | Human-approved; Claude may draft only |

**Note on every row marked "LLM" or "Hybrid" above (including Evidence Extractor, Expectations Analyst, Causal Analyst, Survival / Reality Assessor, External Validation Analyst, Adversarial Analyst, Research Synthesizer, Scenario Builder, and Postmortem Analyst):** these are logical responsibilities (named roles per §33), not a mandate for autonomous agents. The default implementation for each is the simplest schema-constrained LLM operation capable of performing the role — a single validated call/response, not an agent loop, independent memory, agent framework, multi-agent orchestration, or agent-to-agent debate. Agentizing any of these roles is an architectural choice that requires benchmarked evidence of incremental value (§3.5, §51-52), not the default reading of a role name like "Analyst." This applies uniformly and is not re-stated per row.

**Note on the Research Synthesizer specifically:** agreement between separate LLM calls (e.g., Causal Analyst and Adversarial Analyst converging) is not independent evidence and must not be treated as increasing confidence on its own (§3.4, Principle 2). The Synthesizer's job is to preserve disagreement, not resolve it into consensus.

### Portfolio risk vs. regime/crash warning are distinct concerns

The Portfolio Causal Model (§44) answers "what hidden bet does this portfolio share across positions" — a position-level, shared-driver question. This plan adds a separate, portfolio/market-level concept, the **Regime/Crash Warning Monitor**, at the user's explicit request in `docs/PLAN_REVIEW_PROMPT.md`. It began as a plan-level clarification and is now carried in `ENGINE_SPEC.md` §81 (approved as `methodology_v2.2`); its detailed methodology remains an open, phase-local decision under §81.16, not settled by that approval. Four concepts must be kept distinct and never collapsed into one signal:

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
- **Market truth / security outcomes**: `corporate_actions`, `security_return_observations`, `security_outcome_events`
- **Research/causal**: `research_runs`, `research_claims`, `causal_nodes`, `causal_edges`, `company_relationships`
- **Evidence dependence**: `evidence_lineage_edges`
- **Forward-looking**: `scenario_sets`, `forecasts`, `expectation_calendar`
- **Thesis**: `theses`, `thesis_versions` (immutable once frozen — §39, §75)
- **Learning**: `human_labels`, `model_judgments`, `disagreements`
- **Decisions**: `decisions`, `decision_counterfactuals`
- **Portfolio**: `portfolio_snapshots`, `positions`, `causal_driver_exposures`, `regime_warnings` (new — records for the Regime/Crash Warning Monitor described above; warning family, evidence, independence rationale, and status; exact schema deferred to `data_model.md` and the underlying methodology decision, not specified here)
- **Evaluation**: `outcome_snapshots`, `postmortems`
- **Evaluation governance**: `methodology_trials`, `evaluation_partitions`, `factor_exposure_observations`, `opportunity_set_snapshots`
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
- False certainty from guessed public-availability times; strict queries must use the latest plausible availability (§3.1, §81.4).
- Evidence-count inflation from syndicated, derivative or circular reporting; provenance without dependence lineage is insufficient (§81.5).
- False investment skill from incorrect corporate-action or delisting treatment, pre-information entry prices, factor exposure or unattainable gross returns (§81.2-81.3, §81.11).
- Reverse-valuation overconfidence when several parameter combinations explain the price (§81.6).
- Multiple-testing and hidden-set contamination from repeated methodology trials (§81.7, §81.15).
- Reference-class cherry-picking and scenario incompleteness despite probabilities summing to 100% (§81.8-81.9).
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

The following V2.2 questions are also intentionally deferred until their phases make them load-bearing:

- source-specific availability-envelope derivation and confidence rules;
- the canonical corporate-action/return source and exact executable-price/cost conventions;
- the evidence-independence grouping and dependence-graph adjudication rules;
- valuation-model applicability, identifiability thresholds and expectation-surface representation;
- lockbox retirement policy, trial-count caution and any statistical multiple-testing correction;
- reference-class fallback/shrinkage rules and scenario-completeness thresholds;
- factor benchmark selection, thesis-duration comparison and research-latency valuation;
- joint-stress definitions, sizing evaluation policy and the long-only/short-enabled boundary.

These are architecture-ready interfaces, not silently resolved methodology decisions.

Recommendation: treat #2, #3, #4, #8, #10, and #17 as first Method Change RFC candidates (§65) once the relevant phase is reached, rather than resolving them by convention now — they fall squarely under what Claude Code may not autonomously define (§77). #18 is a data-modeling/engineering ambiguity, not a methodology one, and can be resolved by ordinary implementation-phase design work rather than an RFC. This revision intentionally does not resolve any of #1–#18 even though it touches nearby architecture (portfolio risk, decision framework, LLM roles, point-in-time semantics, OSS acceptance process, security) — per `docs/PLAN_REVIEW_PROMPT.md`'s explicit constraint.

---

## 10. Current state and forward build sequence (updated for `methodology_v2.4`)

This section supersedes this document's own historical "empty repo" framing for forward-planning purposes. §10.1 preserves the original Phase 0/0.5/1 sequence exactly as it happened; §10.2 is a current, verified state snapshot; §10.3-10.5 give the one forward build sequence this document now recommends, replacing the previously stale "Phases 2-15 still to come" framing with what has actually shipped and what genuinely comes next.

### 10.1 Historical sequence (Phases 0-1) — unchanged, preserved as history

Following §73/§74/§79 as originally written, mapped onto the then-empty repo:

1. **Phase 0 — Existing-system audit.** The original audit found a greenfield repository. The current repository has since completed the Phase 0.5/1/2/3 implementation sequence; current-state details are maintained in the audit addendum rather than inferred from the original baseline.
2. **Phase 0.5 — External component framework.** `ExternalComponentAdapter`, `AcceptanceSuite`, `ShadowComparator`, `ComponentEvaluationReport` — mechanism only; no library integrated yet (§10-14).
3. **Phase 1 — Point-in-time data foundation.** Entity IDs, universe snapshots, raw source store, provenance, bitemporal fields, metric observations, data-health framework, plus leakage tests proving: (a) future info can't enter historical queries, (b) restatements don't overwrite history, (c) missing data yields explicit degraded/invalid states, (d) raw external text can't alter trusted instructions, (e) provider output is swappable without changing methodology (§74, §79).
4. **Stop.** Do not proceed to Phase 2 automatically — produce a checkpoint report (what was implemented, test results, unresolved architectural risks, data-provider limitations, deviations from spec, Phase 2 recommendations) per §79's explicit instruction.

Both of these historical steps happened and are not re-litigated: the repository proceeded well beyond this point, per §10.2 below.

### 10.2 Current state (verified against the repository; reconciled 2026-10-08, S0a; S0 merge status updated 2026-10-10)

This section was reconciled against the shipped code and `master`'s merge history on 2026-10-08 (owner decision D18). The previous version of this section, last updated 2026-10-02, still described Thesis Watch and the Attention/Research Queue as unbuilt, although both had shipped. Every entry below names the package and the authorizing record or merge that shipped it. Where no separate authorization record exists in `docs/`, that is stated rather than inferred.

**SHIPPED** — implemented and merged to `master`:

| Component | Package / module | Authorizing record → merge |
|---|---|---|
| Phase 0.5 — External component framework | `external_components/` | §73–§79; Phase checkpoints |
| Phase 1 — Point-in-time data foundation | `point_in_time/` | §73–§79 |
| Phase 2 — Change Discovery | `change_discovery/` | `PHASE_2_CHECKPOINT.md` |
| Phase 3 — Repricing | `repricing/` | `PHASE_3_CHECKPOINT.md` |
| Phase 4 — Reverse Expectations | `expectations/` | `PHASE_4_CHECKPOINT.md` |
| Phase 5 — Structured Research (seven analyst roles) | `research/` | Phase 5 checkpoints |
| Phase 6 — Reference Classes + Inside/Outside View | `reference_class/`, `inside_outside_view/` | `PHASE_6_REFERENCE_CLASS_INTEGRITY_CHECKPOINT.md` |
| Phase 7 — Research Timing core (partial; see below) | `research_timing/` | `PHASE_7_RESEARCH_TIMING_CORE_CHECKPOINT.md` |
| Phase 8 — Underwriting/Forecasts, incl. the Validated Asymmetry Classifier | `underwriting/`, `forecasts/` | `PHASE_8_UNDERWRITING_FORECASTS_CORE_CHECKPOINT.md`; `METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md` |
| Phase 9 — Thesis Object | `thesis/thesis_version.py` | Phase 9 slice checkpoints |
| Decision Discipline (§40-41) | `decision/human_decision.py`, `decision/thesis_comparison.py` | `DECISION_DISCIPLINE_CHECKPOINT.md` |
| Counterfactual Ledger (§42) | `counterfactuals/` | `COUNTERFACTUAL_LEDGER_CHECKPOINT.md` |
| Portfolio Snapshot (§44 FACT half) | `portfolio/` | `PORTFOLIO_SNAPSHOT_CHECKPOINT.md` |
| `methodology_versions` persistence (§64-65) | `methodology/` | `METHODOLOGY_VERSIONS_SLICE_A/B_CHECKPOINT.md` |
| Thesis Watch V1 gate (§46.1): `ThesisWatchEvaluation` record and deterministic evaluator | `thesis_watch/evaluation.py` | `METHOD_CHANGE_RFC_THESIS_WATCH_TRIGGER_MATERIALITY.md`; `THESIS_WATCH_EVALUATION_DESIGN.md` → `429a467` (2026-09-23) |
| Thesis Watch PIT head selection and promoted-change integration | `thesis_watch/head_selection.py`, `caller_integration.py` | `THESIS_VERSION_SELECTION_DESIGN.md` → `8b1473e` (2026-09-24) |
| Open-World Discovery V1 (state-inception lead capture; evaluation harness) | `open_world_discovery/` | `OPEN_WORLD_DISCOVERY_V1_DESIGN.md`, `OPEN_WORLD_DISCOVERY_EVALUATION_DESIGN.md` → `d2f0307`, `58186a9`, `568b724` (2026-09-24) |
| Operational V1 Gap 3 — Outcome/Postmortem | `outcomes/` | `OUTCOME_POSTMORTEM_V1_DESIGN.md` → `ba49915` (2026-09-25) |
| Operational V1 Gap 1 — Discovery → Research bridge | `research/discovery_bridge.py` | `DISCOVERY_RESEARCH_BRIDGE_V1_DESIGN.md` → `a7e199a` (2026-09-25) |
| Operational V1 Gap 2 — Decision ↔ Portfolio linkage | `HumanDecision.portfolio_context` | `DECISION_PORTFOLIO_LINKAGE_V1_DESIGN.md` → `20c5a7f` (2026-09-25); `OPERATIONAL_V1_FREEZE.md` |
| Live-data producers (SEC XBRL → `MetricObservation`; Yahoo bars → `PriceObservation`), `NET_DEBT` as DERIVED, revenue period semantics | `point_in_time/market_data.py` | `EXPECTATIONS_GAP_LIVE_DATA_REVIEW.md`, `LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md` → `a40728a` (2026-09-26) |
| `ExpectedEventResolution` append-only ledger, effective-state view, review service | `forecasts/expected_event_resolution.py`, `thesis_watch/resolution_integration.py`, `review_service.py` | `METHOD_CHANGE_RFC_EXPECTED_EVENT_RESOLUTION_LEDGER.md` (approved 2026-09-29) → PR #2 (`a918ec4`) |
| Attention / Research Queue surfacing (derived, not persisted): four unranked sections, recency order | `thesis_watch/attention_queue.py`, `daily_brief.py` | `METHOD_CHANGE_RFC_ATTENTION_RESEARCH_QUEUE_SURFACING.md` (approved 2026-09-29) → PR #2 |
| Narrow §31 Research Queue producer (three approved structural sources) | `thesis_watch/research_queue.py` | No separate approval record in `docs/`. The module documents its own scope reasoning. Shipped in PR #2. |
| Daily orchestration (`run_daily_engine`, `assemble_daily_engine_inputs`), **`SHADOW_ONLY`** | `orchestration/` | Attention RFC item 10 (shadow-only pending a separate promotion approval) → PR #2 |
| Expectations Map, Alternative Hypothesis, `ThesisVariantPerceptionAssessment` | `research/expectations_map.py`, `research/alternative_hypothesis*.py`, `thesis/variant_perception.py` | `THESIS_VARIANT_PERCEPTION_WIRING_DESIGN.md` (the commit message cites an approved design; the document records no approval) → PR #2 |
| `DecisionThesisContext` | `decision/decision_thesis_context.py` | No separate design document found. Shipped in PR #2. |
| Document-evidence → Change Discovery bridge | `research/document_derived_facts.py` | No separate design document found. Shipped in PR #2. |
| Evaluation Foundation: partitions, Benchmark A, ex-ante VALIDATION selection, Benchmark B price foundation and bridge mapping, audit fixes | `evaluation/` | PRs #3–#9 (2026-09-30 to 2026-10-03) |
| Corpus V2 -003 preregistration and freeze ledger | `evaluation/corpus_v2/` | `CORPUS_V2_PREREGISTRATION_003.md` → PRs #10–#11. The protocol is frozen; collection has not begun. Open PR #12 proposes superseding it with -004 (not merged). |

**PARTIAL** — real, working coverage, materially incomplete relative to the full spec section:

- **Phase 7 / Temporal Opportunity** — unchanged from the previous record. `research_timing` provides a 3-state deadline/window check (`DelayStatus`) and preregistered rejected-idea audit sampling. No numeric expected-value-of-information score exists.
- **Thesis Watch (§46)** — the V1 trigger gate, its persistence and its integrations are shipped. Automatic re-thesising is intentionally not done: `ThesisWatchEvaluation` is a terminal record (`OPERATIONAL_V1_FREEZE.md` §5).
- **Attention / Research Queue (§30-31)** — the derived surfacing layer and the narrow §31 producer are shipped. `AnalysisTask`, scoring, learned allocation and any EV-of-information formula remain unauthorized (§82.9-82.10).
- **Outcome & Learning** — `outcomes/` (human-constructed `DecisionOutcome`/`PostmortemAssessment`), `evaluation/` (partitions, benchmarks, selection) and `research_timing.rejected_idea_audit` exist. Human labels at scale, blind evaluation at scale, error-taxonomy tooling and research-system metrics are unbuilt.
- **Live-data normalization** — the four defects recorded here at the 2026-10-08 reconciliation were addressed by the S0b merges of 2026-10-10 (table below): PR #15 fixed the first three and PR #16 the fourth, also un-skipping the 2 SMG tests. The four were:
  - basic cover-page shares mixed into `DILUTED_SHARES_CONCEPTS`;
  - diluted shares not period-classified;
  - no cross-input period coherence in `ReverseDCFEngine`;
  - first-match revenue concept resolution.

  Fixes from the `expectations-gap/*` lineage had been deliberately excluded by PR #2 ("deferred for separate consideration"); the owner authorized their re-review and small re-landing (`methodology_v2.5` RFC, D13, within U9's limits; slice S0b). Still incomplete:
  - restatement continuity (S0b-3): closed for the current S0 scope under the owner's Q1 resolution of 2026-10-10 (Option D). Conflicting claims stay preserved; automated continuity is deferred, not implemented;
  - TTM valuation: construction shipped in PR #19, but valuation is refused until a separately authorized, reviewed slice satisfies the complete checklist in `docs/S0_DECISION_REQUEST.md` §3;
  - interim freshness evidence covers quarter-only figures only (§10.6).

**SHIPPED 2026-10-10 — S0 merge batch.** The owner authorized this batch on 2026-10-09. Each PR was merged on GitHub with a merge commit at its reviewed head, so every published commit and its ancestry is preserved. Merge times are 2026-10-10 00:21–00:23 UTC.

| Slice | PR: reviewed head → merge commit | What shipped | Authority |
|---|---|---|---|
| S0b part 1 (S0b-1/2, with staleness and conflict detection) | #15: `5013515` → `57015ae` | Diluted vs basic share semantics and period routing; one coherent accounting-period snapshot for `ReverseDCFEngine`'s fundamentals | D13, within U9 |
| S0b-4 revenue concept families | #16: `38fba9b` → `2ece441` | Revenue concept families; un-skips the 2 SMG tests | D13, within U9 |
| S0b-5 debt and net-debt mapping | #17: `e063106` → `f3763a3` | Expanded debt-component and net-debt mapping | D13, within U9 |
| S0b-6 TTM construction | #19: `e490689` → `0f382c5` | **Construction only:** `REVENUE_TTM` as DERIVED (FY − prior comparable YTD + current YTD) with compatibility checks. TTM *valuation* is refused by a guard and remains disabled; enabling it requires a separately authorized, reviewed slice satisfying the complete checklist in `docs/S0_DECISION_REQUEST.md` §3, not a threshold alone. | D13 and U6 (construction) |
| S0b-7 freshness disclosure, and its repair | #22: `f04ab92` → `9307acf` | Freshness metadata on `ExpectationsGap` (two narrowly authorized optional fields and a derived price-age property); no threshold, refusal or influence change. See §10.6. | The two owner approvals of 2026-10-09 (§10.6) |

Documentation and decision records merged in the same batch:
- #13 (`e2e3d09` → `4b19203`): the dated RFC approval record. Merging it records the approved RFC; it does **not** accept the RFC's unresolved K10–K12 proposals.
- #21 (`5be88d4` → `0f68483`): the dated decision request, `docs/S0_DECISION_REQUEST.md`.
- #14 (`a118ef5` → `52bdc40`): the S0a status reconciliation.

All new outputs remain `SHADOW_ONLY`. PR #20 (`v2.5` canonicalization) remains draft and unmerged. PR #18 (S0b-3 RFC) was closed unmerged on 2026-10-10, superseded by the Q1 resolution.

**Not implemented — S0b-3 restatement continuity (U8): closed for the current S0 scope (Q1 resolved, owner, 2026-10-10).** The owner adopted Option D: conflicting claims are preserved, as the shared temporal resolver already does; no production change is made; and automated restatement continuity is deferred. Continuity is not implemented, and U8 is not fully satisfied: its continuity rule remains approved but unapplied, because no relationship meeting U8 has been established. The evidence is the read-only measurement in `docs/S0B3_RESTATEMENT_INCIDENCE_MEASUREMENT.md` (with its §13 correction), and the resolution is recorded in `docs/S0_DECISION_REQUEST.md` §10. **Reopening condition:** a concrete continuity need supported by adequate U8 evidence and a reviewed representation proposal. Any new schema or temporal invariant still requires separate authorization, and Option C remains unapproved. PR #18 was closed unmerged as superseded. The measurement's other data blockers remain unresolved:
- the 52/53-week annual window: **the recognition blocker is resolved on `master`.** Its design was approved on 2026-10-10. Stage 1 (period identity, consumer guards and TTM construction) is merged through #26, and stage 2 (D1/D9) through #29 (§10.7). Duration-classification rule version 2 accepts exactly {363, 364, 365, 366, 370} elapsed days as annual; version 1 keeps its 364–366-day meaning for the records it classified. Recognition does not make any valuation usable in the measured sample: the `NET_DEBT` and revenue-conflict blockers below remain;
- `NET_DEBT` representation coverage and disagreement, and cross-concept revenue conflicts: still unauthorized.

The S0 gate is not passed.

**PLANNED / DEFERRED / GATED:**

- **`methodology_v2.5` (quality-first capital allocation)** — approved with amendments 2026-10-08 (RFC Revision 3; D1–D18 and U1–U9; merged in PR #13 on 2026-10-10 as the dated approval record, without accepting its unresolved K10–K12 proposals). Its new components are all **gated**, not implemented: `QualityAssessment`, `ForwardReturnUnderwriting`, lane assignment, `OpportunitySetSnapshot`/`AllocationComparison` (this authorizes §43 Opportunity Cost), the valuation-review attention channel, and `SizingGuidance` (a rule-based advisory envelope, explicitly not optimization). **Authorized now:** S0a (this reconciliation, D18); S0b (financial-data normalization under D13, within U9's limits; merged slices in the table above; S0b-3 closed for the current S0 scope under the Q1 resolution of 2026-10-10, Option D, continuity deferred); and the `v2.5` canonicalization PR (U5, draft PR #20, unmerged; Q6 open). S0c and S0d are planned but not yet authorized (§10.4). S1–S8 wait until the foundational data defects are resolved, the specification is internally consistent (including the RFC's K10–K12 accounting-basis items), and the applicable stage authorization is confirmed. No new output may leave `SHADOW_ONLY`.
- **Specialist Routing (§32)** — mechanism undecided (ambiguity #9).
- **Portfolio Risk's DERIVED half (§44)** — `driver_clusters`/`risk_state`/loss estimates. `v2.5` approves only the advisory sizing envelope and lane diagnostics (gated); the rest remains unauthorized.
- **Cross-Company Causal Graph (§45)** — blocked on the `company_relationships` category decision (ambiguity #18) plus its own methodology RFC.
- **`methodology_trials` / evaluation-lockbox persistence (§81.7)** — still zero real rows. `v2.5`'s provisional thresholds are to be recorded as methodology trials, which would provide the first real rows when S1+ begins.
- **Regime/Crash Warning Monitor** — formula undecided (ambiguity #17).
- **Compressed-core primitives** — all seven remain unauthorized by §82.10: `EvidenceSnapshot`, `AnalysisTask`, `CognitionAssignment`, `PerspectiveRecord` extensions, `CapabilityBaselineSnapshot`, the `BenchmarkProtocol` schema and the `EdgeTrial` schema. So do learned attention allocation, learned human-vs-AI routing, Personal Error modeling and portfolio optimization.

**Specification text noted, not changed** (`ENGINE_SPEC.md` is immutable without the owner's explicit request):
- §46.1's status line ("Thesis Watch itself is not implemented by this approval") and §82.10's continuity paragraph ("Full Thesis Watch *implementation* remains unauthorized by either RFC") accurately describe what those two RFCs authorized at the time. Implementation slices shipped afterwards under the design documents cited above.
- `docs/OPERATIONAL_V1_FREEZE.md` §6 (which describes Attention as unbuilt) is a dated checkpoint accurate as of `20c5a7f`, and is not rewritten.

### 10.3 Four independent axes (domains are not a phase-numbering system)

Per `ENGINE_SPEC.md` §82.1, adopted under `methodology_v2.4`:

```text
domain                     -> where a capability belongs (docs/target_architecture.md §10)
build phase / sequence     -> when it is implemented (this section)
methodology version        -> which governing rules apply (§64; ENGINE_SPEC.md §82)
schema/artifact version    -> which representation existed
```

The six-domain classification (Discovery & Attention → Evidence & Research → Models & Underwriting → Decision & Portfolio → Outcome & Learning → Governance) does not replace, renumber, or reorder §73's Phase 0-15 roadmap, and no phase or component listed in §10.2 above is renumbered by it. The pre-existing, self-documented conflict between §73's own roadmap and this document's historical §1 architecture-diagram ordering (`docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md` §0) is **not resolved** by adopting this axis and must not be treated as resolved.

### 10.4 Forward build sequence (reconciled 2026-10-08)

**CURRENT:** everything in §10.2's SHIPPED table.

**NEXT (authorized):**
- **S0b — financial-data normalization**, as small reviewable PRs, in the owner's order. Merge status as of 2026-10-10 (§10.2):
  - **Part 1 (PR #15, merged):** diluted vs basic share semantics; coherent accounting-period snapshots; staleness and conflicting-evidence detection for the reverse DCF's inputs. Authority: D13, within U9.
  - **Revenue concept families (PR #16, merged)** and **expanded debt and net-debt mapping (PR #17, merged).** Authority: D13, within U9.
  - **Restatement continuity (S0b-3), under U8 — closed for the current S0 scope (Q1 resolved, owner, 2026-10-10: Option D).** Conflicts stay preserved, there is no production change, and automated continuity is deferred, not implemented. U8's continuity rule is approved but unapplied. Its representation, the temporal and schema consequences, and what counts as adequate U8 evidence remain undecided, and are reopened only under the condition in §10.2. Option C remains unapproved.
  - **TTM for compatible flow metrics (PR #19, merged): construction only.** Authority: D13 and U6. TTM valuation, including U6's labelled share-denominator proxy, is not implemented and stays disabled; enabling it requires a separately authorized, reviewed slice satisfying the complete checklist in `docs/S0_DECISION_REQUEST.md` §3.
  - **S0b-7 freshness disclosure and its repair (PR #22, merged).** Authority: the two owner approvals of 2026-10-09 (§10.6). Metadata only.
- **Annual-period recognition** (owner approval of 2026-10-10). Stage 1 is merged through #26 and stage 2 (D1/D9) through #29 (§10.7). Rule version 2 accepts exactly {363, 364, 365, 366, 370} elapsed days as annual; version 1's 364–366-day meaning is preserved. TTM comparison and TTM valuation stay disabled.

**PLANNED, IMPLEMENTATION NOT YET AUTHORIZED** (the RFC authorizes only S0a, S0b and canonicalization now; their approved requirements stand and are not changed here):
- **S0c — data sources:** authoritative Treasury data; a documented point-in-time total-return benchmark; observed liquidity; Yahoo kept temporarily with its limitations recorded; no fabricated availability (D14).
- **S0d — quality-concept ingestion**, needed before quality assessment runs on real companies.

**GATED** (`methodology_v2.5` S1–S8; see the RFC's dependency map): quality assessment, forward-return underwriting, lanes, opportunity-cost comparison, the valuation-review channel, sizing guidance, the first four-way demonstration, evaluation and promotion. None may begin before the S0 gate.

**LATER / DEPENDENCY-GATED, unchanged:** Portfolio Risk's DERIVED half beyond `v2.5`'s envelope; the Cross-Company Causal Graph; `AnalysisTask` (still no real policy creating or consuming one).

**DEFERRED UNTIL DATA EXISTS, unchanged:**
- `CognitionAssignment`, `PerspectiveRecord` extensions, `CapabilityBaselineSnapshot`, the `BenchmarkProtocol` schema, the `EdgeTrial` schema;
- learned attention allocation, learned human-vs-AI routing, Personal Error modeling, portfolio optimization;
- the Learning Architecture beyond audit sampling and the outcome records;
- the Regime/Crash Warning Monitor formula.

Nothing above authorizes implementation by itself. Each item still requires its own `CLAUDE.md` pre-implementation workflow, and new complexity must justify itself against a simpler baseline (§3.5; §82.8).

### 10.5 Recommended next step (reconciled 2026-10-08)

The previous recommendation here — the `ThesisWatchEvaluation` schema/evaluator design slice — is **done**: it shipped in `429a467`, and later Thesis Watch slices shipped in `8b1473e` and PR #2.

**S0b part 1** (PR #15, merged 2026-10-10) does the following:
- corrects diluted-vs-basic share semantics;
- period-classifies diluted shares;
- makes `ReverseDCFEngine`'s fundamentals a single coherent accounting-period snapshot, anchored at the latest reported period, with no fallback to an older "complete" period.

It reproduces the live-experiment failure modes as tests before fixing them.

The S0b slices after it (PRs #16, #17, #19 and #22) were merged in the same 2026-10-10 batch (§10.2, §10.4). The authorities are specific: D13 within U9 for the normalization slices, D13 and U6 for TTM construction, and the two owner approvals of 2026-10-09 for freshness metadata and its repair (§10.6). Restatement continuity is deferred under the owner's Q1 resolution of 2026-10-10 (Option D; `docs/S0_DECISION_REQUEST.md` §10), and TTM valuation awaits the §3 checklist of `docs/S0_DECISION_REQUEST.md`. Q2–Q6 remain open in that decision request, as do the Q7 items beyond the factual subsets the owner approved on 2026-10-09 (the pre-merge reconciliation, §10.6; the PR #19 guard-comment correction; and this post-merge status update). These slices are prerequisites for every forward-return component in `methodology_v2.5`; S1–S8 remain gated.

### Historical Phase 0 prerequisite note

§79 required six documents before the original Phase 0.5/1 implementation: `current_system_audit.md`, `target_architecture.md`, `migration_plan.md`, `data_model.md`, `open_source_policy.md`, and `security.md`. They now exist and have been used as the design baseline. The original statement that all six remained outstanding is retained only as historical context and is no longer a current blocker.

### 10.6 S0b-7 freshness disclosure (owner authorization 2026-10-09)

**Authorization, exactly as given.** On 2026-10-09 the owner approved S0b-7 freshness disclosure only. That approval includes exactly one schema addition: the optional field `ExpectationsGap.latest_unused_interim_period_end: Optional[datetime] = None`.

It is an explicit authorization for that one field. It is **not** a reading that D13 generally authorizes new persisted fields.

It does **not** approve any other proposal in `docs/S0_DECISION_REQUEST.md` (Q1–Q7, draft PR #21). Those decisions remain open, TTM valuation remains disabled, and S1–S8 remain gated.

**Repair authorization (owner, 2026-10-09, same day).** The owner approved one further optional, immutable field, `ExpectationsGap.interim_freshness_provenance`. Its sole purpose is to repair S0b-7's auditability. It is a narrow extension of the one-field authorization above. It authorizes no generic audit framework, no new tables, no investment threshold and no other Q1–Q7 proposal. The owner also authorized, *if necessary*, a narrow read-only repository query supporting candidate scoping, which must reuse the shared temporal resolver and must not inspect private storage, parse exception text into structured evidence, add a second supersession algorithm or change either point-in-time mode's rules. Two such read-only queries were implemented on `MetricObservationRepository`: `research_as_of_period_window` and `research_as_of_unusable_period_dates`. Both pass a key-field-only predicate to the store's existing `as_of_matching`, so revision resolution stays with the shared resolver.

**What S0b-7 adds.** Metadata only, on `ExpectationsGap`, produced by `ReverseDCFEngine`. Shipped in PR #22 (originally stacked on PR #15; merged 2026-10-10, §10.2).

- **`latest_unused_interim_period_end`.**
  - **Meaning:** the latest period-end strictly later than the snapshot (`fundamentals_effective_at`) and no later than `as_of_time`. It comes from a FACT `REVENUE_QUARTERLY` or `DILUTED_SHARES_OUTSTANDING_QUARTERLY` observation, the approved quarter-only classification, that is public under `RESEARCH_AS_OF(as_of_time)`.
  - **Scoping:** candidates are restricted to eligible lineages before revision resolution, by company, interim metric, FACT, and a timezone-aware date inside the window. This uses `MetricObservationRepository.research_as_of_period_window`, which reuses the shared resolver unchanged. A tied historical, future-period or DERIVED lineage therefore cannot erase the disclosure.
  - **`None`** means "not established", never "no newer filing exists".
- **`interim_freshness_provenance`.** The evidence anchor for that disclosure, kept apart from `evidence`, `assumptions` and solver diagnostics. It records:
  - **Outcome:** `ESTABLISHED`, `NO_QUALIFYING_EVIDENCE`, `NOT_EVALUATED`, `UNUSABLE_PERIOD_DATE` (an interim date that is not a timezone-aware datetime, found with `research_as_of_unusable_period_dates`; no timezone is guessed) or `REVISION_AMBIGUITY` (a tie among eligible candidates; no winner is chosen).
  - **Context:** the reason, the derivation rule and version (`S0B7_LATEST_UNUSED_INTERIM_PERIOD_END`, v2), and the affected metrics. For an ambiguity it also keeps the resolver's message, verbatim and never parsed.
  - **Supporting observations:** all of them at the selected period. Their values are not compared, and they are not independent corroboration.
  - **Checks:** `validate_interim_freshness_provenance` checks every reference against the real observation (company, interim metric, FACT, exact period, public by `as_of_time`) before a gap is stored. Every gap the engine stores now carries provenance; early returns and overrides record `NOT_EVALUATED` with a reason.
- **`market_price_age_days`.** A derived, never-persisted property: whole UTC calendar days from the trading date (stored as 00:00 UTC) to `as_of_time`. It is distinct from `valuation_date_gap_days`.
- **What does not change:** no threshold, eligibility rule, ranking, alert, refusal or influence-state change. Inputs, valuation evidence, solves, sensitivities, conflict handling, `gap_status` and the existing valuation-input exceptions are unchanged. Every valuation field was verified byte-identical against PR #15's code and against the previous S0b-7 commit, across 26 scenario evaluations.

**Reproducibility, stated accurately.** The provenance is an *evidence anchor* for the recorded disclosure, not a complete replay of the repository.
- **What it lets you do:** resolve the exact observations behind an `ESTABLISHED` date with `get()`.
- **What it does not do:** rerunning `research_as_of` later does **not** reconstruct the original evaluation. Evidence that was public before `as_of_time` but backfilled afterwards can change a new evaluation's result. The stored date and provenance are immutable and never rewritten.
- **Records without provenance:** a record without `interim_freshness_provenance` was made before this repair. Its provenance was not captured, and it is never populated retrospectively from a fresh query.

**Remaining limitations:**
- **No availability envelope.** Metric observations carry none (§81.4/§9.1 are not implemented for them). Conservatism rests on producers setting `publicly_available_at` to the latest plausible time.
- **UTC convention for price age.** The convention follows the existing UTC-midnight trading-date representation. It can count one more day than the exchange-local date for evaluations between 00:00 UTC and local midnight.
- **Limited interim evidence.** It covers quarter-only figures only. Filers reporting only year-to-date figures, or quarters outside the approved 89–92-day window, yield `NO_QUALIFYING_EVIDENCE`. The year-to-date metrics of PR #19 are not used.
- **Early returns record no price date.** Blocked (early-return) evaluations record no `market_price_effective_at`, as before, so they disclose no price age. Their interim provenance is `NOT_EVALUATED`.
- **Precedence across metrics.** If any interim metric has an eligible revision tie, the date is unknown (`REVISION_AMBIGUITY`) even when another metric has a later period. An unusable interim date in a FACT lineage public by `as_of_time` likewise leaves the date unknown, whatever its period, because it cannot be compared.

**Semantic compatibility review (completed 2026-10-09; recorded, not re-run).** The owner-requested review was performed at these pinned heads:
- PR #22 at `7d41419`, stacked on PR #15 at `5013515`;
- PR #19 at `d0e68ba`, which contains its prerequisites PR #15 (`5013515`), PR #16 (`38fba9b`) and PR #17 (`e063106`);
- PR #14 at `7cc315c` (documentation only, reviewed by reading).

The combined code was PR #22 merged into PR #19 in a temporary worktree; relative to PR #19 it changed only PR #22's five files. No concrete defect was found:
- annual valuations were identical apart from the two freshness fields;
- a TTM valuation was still refused by PR #19's guard, with provenance `NOT_EVALUATED`;
- PR #19's year-to-date, TTM, net-debt and debt-component observations were never counted as interim evidence;
- the scoped lookups behaved as designed;
- a stored record kept its original date and supporting ids after a later backfill.

The test results belong to that completed run: the full suite on the combined code passed 2483 tests with 0 skipped, and the affected modules passed 124. PR #19 alone passed 2445 with 0 skipped; the difference is PR #22's 38 new tests. The 2 SMG tests skipped on PR #22's own base are un-skipped by PR #16. A textually clean merge was not treated as evidence of compatibility, and branch totals are not additive.

**Documentation reconciliation (owner approval 2026-10-09).** The owner approved the factual, pre-merge subset of Q7: this subsection is carried with matching wording on PR #14 and PR #22, and PR #14's §10.2, §10.4 and §10.5 were corrected to record branch work, authorities and pending decisions accurately. The remaining Q7 items and Q1–Q6 remain open. The active-version paragraph is unchanged (Q6). At the time of that reconciliation, PRs #14, #15, #16, #17, #19 and #22 were draft and unmerged.

**Merge record (2026-10-10).** Before the first merge, the complete combination was assembled in an isolated worktree on `origin/master` `3b4777f`, by merging #13, #21, #14, #15, #16, #17, #19 and #22 in that order at their reviewed heads (§10.2). Checks on that combination:
- Its executable code matched the reviewed integration of #19 and #22. The only differences were PR #14's `daily_brief.py` docstring and PR #19's guard comment, and the module syntax trees were otherwise identical.
- The full suite was run once: 2483 tests passed, 0 skipped.
- A behaviour comparison against the reviewed integration was identical. It covered annual valuation; TTM construction with valuation refused (`INSUFFICIENT_EVIDENCE`, no evidence); and freshness provenance kept separate from valuation evidence, with stored anchors unchanged after a backfill.
- `IMPLEMENTATION_PLAN.md` had one §10.6, and `ENGINE_SPEC.md`, the methodology bootstrap records, `AGENTS.md` and `CLAUDE.md` were unchanged.

The final `master` after the batch (`9307acf`) has exactly the tested tree, so the suite was not repeated. The suite reads the untracked, git-ignored `data/` directory, which a fresh worktree does not contain. `methodology_v2.4` remains the recorded active version (Q6 open), TTM valuation remains disabled, S0b-3 remains pending Q1, and S0c, S0d and S1–S8 remain gated.

### 10.7 Annual-period recognition in 52/53-week fiscal calendars (owner approval 2026-10-10; stage 1 and stage 2 merged 2026-10-12 UTC)

**Authorization, as given.** On 2026-10-10 the owner approved the joint contract D1–D10 of `docs/METHOD_CHANGE_RFC_ANNUAL_PERIOD_RECOGNITION_52_53_WEEK.md`, Revision 6 at `aa431bc` (draft PR #25). The explicit decisions are recorded in the RFC's §17:
- **D2:** the numeric-token wrapper, the covered-fact value refusals, canonical fact chunks and variant-distinct observation ids.
- **D3:** a schema authorization for exactly the append-only `ReportedPeriodIdentity` type and repository, with the FACT_DURATION and DERIVED_TTM variants.
- **D5:** the comparison matrix. Every comparison involving `ELAPSED_366` is NOT_COMPARABLE, and 366-day reverse-DCF bases stay consumable.
- **D6:** the stage-1 length guard, agreement across all three input groups, fail-closed candidate discovery and input-derived TTM ids.
- **The remaining contract and its sequencing,** as written.

**Status.**
- **Stage 1** (D2–D7, with today's 364–366-day annual classifier unchanged): authorized for implementation on 2026-10-10, and **merged to `master` on 2026-10-12** in PR #26 (merge record below). All its outputs remain `SHADOW_ONLY`.
- **Stage 2** (D1's 363- and 370-day annual recognition, and D9's revision of the two tests that pin 363 days as OTHER): approved in design only on 2026-10-10. **Authorized for implementation on 2026-10-12 UTC** (2026-10-11 America/Los_Angeles; entry below), and **merged to `master` on 2026-10-12 UTC** in PR #29 (stage-2 merge record below). All its outputs remain `SHADOW_ONLY`.
- The approval does not establish that any implementation is correct, and **the S0 gate is not passed.**

**Not authorized:** a general provenance framework, currency conversion, instant normalization, restatement continuity, or any `ENGINE_SPEC.md` edit. Q1 stays closed; Q2–Q6 and the remaining Q7 items stay open. TTM valuation stays disabled. S0c, S0d and S1–S8 stay gated.

**Stage-1 implementation (merged 2026-10-12).** Stage 1 was built on `data/annual-period-stage1-period-identity` (PR #26, stacked on #25) and is now on `master`. `docs/ANNUAL_PERIOD_STAGE1_IMPLEMENTATION.md` records:
- what was built;
- the implementation readings left for owner review;
- one interaction the RFC did not discuss (which agreeing claim the engines cite);
- the comparison with the pinned baseline (`ebce582`) on #24's DEVELOPMENT data.

**Owner decisions and clarifications (2026-10-11; recorded on #26 before its merge).** Recorded as given; the RFC's proposal and its approval record are not rewritten.
- At that date, #25 and #26 stayed draft and unmerged. Stage 2 remains unauthorized for implementation.
- **Representative selection:** the existing id-based selector is retained for this stage-1, `SHADOW_ONLY` slice. The documented citation changes and three availability shifts are accepted as consequences of the approved id change. No earliest-public, latest-public or source-quality preference is introduced, and the limitation is retained.
- **D6 clarification:** fail-closed discovery also governs selection of the prior comparable period's end. A potentially eligible candidate without usable identity cannot disappear before that end is chosen.
- **T5 clarification:** input identities must have been recorded no later than the TTM observation's own `recorded_at`.
- **D4 clarification:** governed observations use the engine-resolved period identity exclusively. The caller's lookup is never invoked for them.
- **Correction:** the TTM refusal and the citation and timing changes are distinct observed effects. A 2026-10-10 summary had called the TTM refusal the only real behaviour change.

The repairs, their regressions and the comparison after them are in `docs/ANNUAL_PERIOD_STAGE1_IMPLEMENTATION.md` §7–§8. No additional persisted schema, currency policy, instant normalization, restatement continuity or `ENGINE_SPEC.md` edit is authorized, and the S0 gate is not passed.

**Merge record (2026-10-12, owner-authorized).** Both PRs were merged on GitHub with merge commits at their pinned heads, after the live heads and `master` (`ebce582`) were rechecked against the owner's pins. Both branches and every original commit are preserved.

| PR | Reviewed head → merge commit | Merged (UTC) |
|---|---|---|
| #25 (RFC Revision 6, approval record) | `55f8dec` → `19c3eb4` | 2026-10-12 04:51:45 |
| #26 (stage 1, retargeted to `master` after #25 merged) | `447de2f` → `27b5175` | 2026-10-12 04:52:10 |

- **Tree check:** `master` after #26 (`27b5175`) has tree `25ade03`, exactly the tested tree of #26. The functional suite was therefore not repeated.
- **Tests:** 2,585 tests passed at that tree. The owner ran them independently.
- **Accepted differences from the pinned baseline** (#24 DEVELOPMENT data; note §8). No reverse-DCF or Change Discovery row differs in status or value. The differences:
  - the JPM Q1 2012 TTM refusal (D6);
  - 174 Change Discovery rows citing a different agreeing prior-period claim;
  - 3 HON Change Discovery rows citing a different current claim, which moves the candidate's `publicly_available_at` 69 days later;
  - 3 HON reverse-DCF rows citing different revenue evidence.

  The citation and timing differences follow from the retained id-based representative selector.
- **Limitations retained** (note §6): legacy stores are refused, and none was migrated; no currency or unit policy; instant flattening unchanged; the accession-binding residual; no cross-repository transaction; an in-memory repository only; S0b-7 unchanged.
- **Gates.** Stage 2 remains approved in design only; its implementation is unauthorized. TTM comparison and TTM valuation remain disabled. Q1 stays closed; Q2–Q6 and the remaining Q7 items stay open. S0c, S0d and S1–S8 stay gated, outputs remain `SHADOW_ONLY`, and the S0 gate is not passed.
- **Scope of the #27 status update (historical):** that update changed §10.7 only. It left the §10.2 line on the 52/53-week window and the §10.4 entry describing stage 1 as not implemented, and recorded them as superseded by this entry. A later documentation follow-up has reconciled both current-status entries with this one.

**Stage-2 implementation authorization (owner, 2026-10-12 UTC, corresponding to 2026-10-11 America/Los_Angeles; after #28 merged).** Recorded as given. Implementation of **stage 2 only** is authorized, under the D1/D9 contract approved on 2026-10-10, on a dedicated branch from `master` at `da4d5f7`.
- **Rule:** ANNUAL iff `end − start` ∈ {363, 364, 365, 366, 370} elapsed days. Quarter and year-to-date windows are unchanged. The rule applies identically to reported annual revenue and to diluted weighted-average shares, with no annualization, rescaling or calendar inference.
- **New rule version:** a new duration-classification rule version is introduced. Version 1 keeps its original 364–366-day meaning and validation.
- **Stage-1 data:** existing stage-1 observations, chunks, identities and outputs stay immutable. Identical re-ingestion must not rewrite their rule versions.
- **Unchanged:** all stage-1 source validation, variant handling, consumer guards, fail-closed discovery and temporal semantics.
  - The TTM construction rule is unchanged, and recognition does not relax its length or agreement guards.
  - The comparison matrix and the reverse-DCF base policy are unchanged: 53-week bases are refused, incompatible annual classes are not compared, and no older anchor or prior year is substituted.
  - TTM comparison and valuation stay disabled.
- **Valuation:** recognition alone does not establish valuation usability.
- **Not authorized:** additional schema or methodology, a currency policy, instant normalization, restatement continuity, or any `ENGINE_SPEC.md` change. Q1 stays closed; Q2–Q6 and the remaining Q7 items stay open. S0c, S0d and S1–S8 stay gated, outputs remain `SHADOW_ONLY`, and the S0 gate is not passed.

**Stage-2 merge record (2026-10-12 UTC, owner-authorized).** PR #29 (`data/annual-period-stage2-recognition`) was merged on GitHub with a merge commit at its pinned head, after the live head and `master` (`da4d5f7`) were rechecked against the owner's pins. The branch and its original commits (`b3ae26e`, `51e903d`, `58819c5`) are preserved.

| PR | Reviewed head → merge commit | Merged (UTC) |
|---|---|---|
| #29 (stage 2: rule version 2, D9 test revisions, appended comparison) | `58819c5` → `2f01df5` | 2026-10-12 05:25:10 |

- **Tree check:** `master` after #29 (`2f01df5`) has tree `6dcec22`, exactly the tested tree of #29. The functional suite was therefore not repeated.
- **Tests:** 2,604 tests passed at that tree. The owner ran them independently and reproduced the stage-2 comparison byte for byte.
- **What changed:** duration-classification rule `XBRL_ELAPSED_DAYS_PERIOD_KIND` version 2 accepts exactly {363, 364, 365, 366, 370} elapsed days as annual, identically for reported annual revenue and diluted weighted-average shares. Quarter and year-to-date windows are unchanged. Version 1 remains registered with its 364–366-day meaning, and records classified under it stay valid and are not rewritten on identical re-ingestion. The TTM construction rule, the comparison matrix, the reverse-DCF base policy (370-day bases refused, no older anchor or prior year substituted), the consumer guards, fail-closed discovery and temporal semantics are unchanged.
- **Measured changes against `da4d5f7`** (`diagnostics/annual_period_52_53_week/stage2_comparison.json`; #24's hash-verified DEVELOPMENT data, 13 issuers × 19 dates, `RESEARCH_AS_OF`; counts as measured, not fitted to the earlier counterfactual; earlier diagnostic outputs unchanged):
  - **57 additional snapshot anchors** (190 → 247), all for AAPL, HD and JNJ.
  - **242 additional covered observations**, none removed: 240 for AAPL, HD and JNJ (75 revenue, 165 diluted shares), and 2 for SMG (one revenue and one diluted-shares fact for a 363-day fiscal 2011 period ending 2011-09-30, first publicly available 2013-11-20). These are recorded as period variants; no filing evidence establishing them as restatements was examined.
  - **53 additional TTMs** (329 → 382: AAPL 16, HD 20, JNJ 17), none removed. New TTM refusals: 9 at the 370-day derived-span guard, 3 (AAPL) with no prior comparable period, and 3 (JNJ) where visible prior-period figures disagree.
  - **Reverse DCF:** status counts unchanged (22 CONFLICTING_EVIDENCE / 198 INSUFFICIENT_EVIDENCE / 27 SOLVED). **No valuation became usable in this sample.** The changed AAPL, HD and JNJ rows move from missing revenue to a refused 53-week base (8), missing `NET_DEBT` (30) or `NET_DEBT` not at the anchor (19).
  - **Change Discovery:** 114 rows for AAPL, HD and JNJ move from INSUFFICIENT_EVIDENCE: 72 to COMPARABLE between same-class annual periods (58 noting an older excluded period of a different annual length class, 14 an older conflicting period), 38 to NOT_COMPARABLE between 53- and 52-week years, and 4 to CONFLICTING_EVIDENCE (JNJ fiscal 2023 revenue, whose nearest prior period, fiscal 2022 ending 2023-01-01, carries disagreeing claims; no older period is substituted). No prior year is skipped.
- **Remaining valuation blockers** (stage-2 reverse-DCF rows):
  - **`NET_DEBT` missing:** AAPL 15, HD 15, DOW 15, HON 12, JPM 19, SMG 19, TRV 19.
  - **`NET_DEBT` not at the anchor:** AMGN 19, JNJ 19, MRK 19, MCD 11, UNH 4.
  - **`NET_DEBT` representation conflict:** UNH 3.
  - **Revenue conflicts:** WMT 19 (cross-concept value conflict); DOW 4 (revenue not at the anchor).
  - **53-week base refused (by design):** AAPL 4, HD 4.

  `NET_DEBT` representation coverage and disagreement, and cross-concept revenue conflicts, remain unauthorized for any change.
- **Limitations retained:** those of stage 1 (legacy stores are refused, and none was migrated; no currency or unit policy; instant flattening unchanged; the accession-binding residual; no cross-repository transaction; an in-memory repository only; S0b-7 unchanged); the retained id-based representative selector; and recognition by dates alone, which cannot distinguish a transition period or a mis-dated tag of a supported length.
- **Gates.** No further implementation or legacy-store migration is authorized. TTM comparison and TTM valuation remain disabled. Q1 stays closed; Q2–Q6 and the remaining Q7 items stay open. S0c, S0d and S1–S8 stay gated, outputs remain `SHADOW_ONLY`, and the S0 gate is not passed.
- **Earlier entries:** statements above that stage 2 was unauthorized or unmerged describe their own dates and are preserved as historical records; this entry supersedes them as current status.

### 10.8 Net-debt combined-total scope, consumer validation and guard (owner authorization 2026-10-12)

**Authorization, as given (2026-10-12).** A bounded implementation of `docs/METHOD_CHANGE_RFC_NET_DEBT_COMBINED_TOTAL_SCOPE.md` Revision 5 is authorized. The decisions are recorded in its §11:
- **N1′:** a combined total is never the sole basis for net debt.
- **C1:** consumer validation through the existing, verified `SourceDocument` reference.
- **N1b:** the unreconciled-total guard, with the corrected precedence.
- **P0:** confirmed as a repair of the documented S0b-5 contract.
- **Decision 6:** COMPARISON_ONLY.
- **Other producers and explicit overrides:** unchanged.

**Deferred and not authorized:**
- **N2 is deferred and unapproved.** C09 remains a known limitation: a differing component value the producer never stores cannot be recovered by consumer validation.
- No typed accession field or new persisted record type.
- No debt-definition, currency, lease, rounding, revenue-family, financial-institution-scope or legacy-migration change.
- No `ENGINE_SPEC.md` change, and v2.5 is not activated.

**Status (MERGED 2026-10-12 UTC, owner-authorized at pinned heads, after an independent review and a review-gap repair):**
- **PR #31** (authorization record), head `24faa3c`, merged as `2327331` at 2026-10-12T22:49:37Z (merge commit; parents `f17c3fc`, `24faa3c`).
- **PR #32** (implementation, repaired after the owner's review), head `503dcf0`, retargeted to `master` and merged as `feba2ff` at 2026-10-12T23:35:10Z (merge commit; parents `2327331`, `503dcf0`).
- **Tree verification:** `master` at `feba2ff` has tree `73b16a7`, exactly the tested tree. **2,678 tests pass** on it. Both branches and every original commit are preserved.
- Earlier status, kept for history: the record was on draft PR #31 and the implementation on draft PR #32, and neither could be merged until this authorization.
- **Repaired comparison** (part I, `diagnostics/s0_net_debt_blockers/repair_comparison.json`). Initial `ee8d6d9` vs repaired `503dcf0`, on #24's DEVELOPMENT data, reported separately by store type:
  - **Legacy stores** (master's producer): 741 evaluations; 0 changes in status, value, net-debt input or evidence ids; 42 WMT notes gained the net-debt evidence explanation.
  - **Fresh stores** (repaired producer): the same; the producer output is identical in all 39 stores.
  - **Reference model:** 0 mismatches. Statuses are unchanged: fresh 19/220/8 in every layout; legacy 22/217/8, 33/206/8 and 22/217/8. The refusal reason still depends on ingestion history (`docs/S0_NET_DEBT_R1_IMPLEMENTATION.md` §7.5).
- **Remaining limitations:**
  - N2 is deferred and unapproved; C09 remains.
  - Units and typed accession binding are unresolved.
  - Ambiguity inside the relevant scope still raises.
  - NET_DEBT's pre-existing broad input query is unchanged.
  - Legacy stores are validated when read, never migrated.
- No further implementation is authorized.

This entry covers only that slice. The §10.2 line on `NET_DEBT` representation coverage and disagreement remains accurate for the coverage findings (ND2–ND5), which stay unauthorized. TTM comparison and valuation remain disabled. Q1 stays closed; Q2–Q6 and the remaining Q7 items stay open. S0c, S0d and S1–S8 stay gated, outputs remain `SHADOW_ONLY`, and the S0 gate is not passed.

### 10.9 Net-debt N2: component variants, exact comparison and valuation fidelity (owner approval 2026-10-13)

**Authorization, as given (2026-10-13).** A bounded implementation of `docs/METHOD_CHANGE_RFC_NET_DEBT_N2_COMPONENT_VARIANTS.md` Revision 5, at head `844315f`, is authorized. The decisions are recorded in its §11:
- **N2-A and N2-B:** variant identity, the trusted instant-chunk format, strict parsing and provenance verification, and the covered value rule.
- **N2-C:** context-independent exact rational comparisons, including the R4 correction. Valuation arithmetic remains float.
- **N2-D:** accession-attributed availability, and the documented conservative treatment of uncertain availability.
- **N2-E and N2-G:** the unit matrix, candidate resolution, conflict precedence and deterministic representative selection.
- **N2-H:** cash policy A.
- **N2-I:** N2-ALT-8 at evaluation time only, with every performed check recorded in the stored evaluation (RFC §3.15).
- **N2-F:** legacy compatibility preserved and NET_DEBT ids unchanged. **A2b is accepted as an explicit remaining limitation.**
- **Also authorized:** the reverse DCF's read-only access to chunks, and the orchestration wiring this needs.

**Relation to §10.8.** This approval supersedes §10.8's "N2 is deferred and unapproved" **only for this slice**. §10.8 is preserved unchanged as history.

**Deferred and not authorized:**
- N2-ALT-4 and N2-ALT-6.
- Any new persisted type or field, and optional schemas (N2-ALT-5).
- A producer-time fidelity rule.
- Migrating or re-fetching legacy stores, and collapsing duplicate citations.
- Debt-definition changes, any `ENGINE_SPEC.md` change, and activating v2.5.

**Status: MERGED 2026-10-14 UTC** (owner-authorized at pinned heads, after an independent review and a repair):
- **PR #34** (authorization record), head `51b2481`, merged as `f92f09e` at 2026-10-14T20:10:26Z (merge commit; parents `0338f5c`, `51b2481`).
- **PR #35** (implementation and repair), head `84a22f7`, retargeted to `master` and merged as `a665e85` at 2026-10-14T20:10:54Z (merge commit; parents `f92f09e`, `84a22f7`).
- **Tree verification:** `master` at `a665e85` has tree `3016bfb`, exactly the tested tree; the prospective merge tree was checked before merging. **2,775 tests pass** on it. Both branches and every original commit are preserved.
- **Remaining limitations:** A2b; float valuation arithmetic (correct rounding can still yield zero, which is disclosed); history dependence of stored derivations; research backfill; unrecorded availability precision; staged, non-atomic writes; the unverifiable CIK segment; values never received; twin citations in re-ingested legacy stores; inherited canonical-text growth with a token's exponent; one 13-issuer DEVELOPMENT sample. Legacy stores stay unmigrated; optional schemas and citation collapsing stay unauthorized.
- No further implementation or methodology change is authorized.

Earlier status, kept for history:
- The authorization record was on PR #34 (draft, unmerged).
- The implementation was on draft PR #35 (`data/s0-net-debt-n2-variants-impl`), stacked on #34, **not merged**; neither PR could be merged until the owner's authorization of 2026-10-14.
- **Comparison** (part O, `diagnostics/s0_net_debt_blockers/n2_implementation_comparison.json`). Production equals the approved reference model (part N, `N/STRONG`):
  - on every synthetic case of parts J–N;
  - on all 741 rows of each store type: fresh, legacy as is, and legacy plus one run;
  - in outcomes, net-debt conditions, values, evidence ids, explanations and stored records.
- **Against master's production:** statuses, values and net-debt conditions are unchanged.
  - Fresh stores gain 13 recorded FAITHFUL checks and 28 id renames per layout.
  - Re-ingested legacy stores gain 28 twin combined-total citations per layout.
  - Details: `docs/S0_NET_DEBT_N2_IMPLEMENTATION.md` §7.
- **2,758 tests pass** at `64095e0`.
- **Repair after the owner's review (2026-10-14):**
  - Accepted values whose exact digits exceed CPython's integer-string limit (for example `1e-5000`, and `1e200 + 1e-4200`) are now parsed and rendered exactly, in bounded chunks.
  - Regressions first (`9c567df`), then the repair (`27be586`). The value policy and process-wide settings are unchanged.
  - **2,775 tests pass.** Part P (`n2_repair_long_exact_amounts.json`) verifies the repair against the mathematical contract with an independent oracle, and reports that the reference model shares the rendering failure. Part O's re-run is byte-identical.
  - Details: `docs/S0_NET_DEBT_N2_IMPLEMENTATION.md` §8.

This entry covers only that slice. The §10.2 line on `NET_DEBT` representation coverage and disagreement remains accurate for the coverage findings (ND2–ND5), which stay unauthorized. TTM comparison and valuation remain disabled. Q1 stays closed; Q2–Q6 and the remaining Q7 items stay open. S0c, S0d and S1–S8 stay gated, outputs remain `SHADOW_ONLY`, and the S0 gate is not passed.

### 10.10 Economic-change chain: design review, Slice 0 documentation and the Option A practice (documentation merged 2026-10-22 UTC)

**This records documentation completion only.** The chain from economic change to market expectations (find the change, trace value capture, estimate financial consequences, compare with market expectations) is **not implemented**. Nothing below changes code, schemas, validators or canonical stores.

**What merged.** PR #37 (`docs/design-review-economic-change-chain`), documentation only:
- the design review, `docs/DESIGN_REVIEW_ECONOMIC_CHANGE_TO_EXPECTATIONS.md`, including the decision brief (§16) and the owner's decision (§17);
- the Slice 0 protocol, Revisions 2 and 3, with Appendices D to G;
- the pilot's execution manifest, and its report with the correction of 2026-10-21;
- the placeholder dry-run report, rounds 1 and 2;
- the P2 transcription diagnostic: manifest, report and review findings;
- the first research dossier, versions v001 to v003.

**Merge record:**
- **Merge.** Head `c5aca1c4d0788c842a349ec27b9155486cc01e36`, merged as `a7344fb4e057248ae50c77adae0dfc7cbc9a222d` at 2026-10-22T05:01:36Z: a merge commit with parents `539274f`, `c5aca1c`.
- **Tree verification.** `master` at `a7344fb` has tree `8892cc07049e33219271238a2bc514138f282d60`, exactly the prospective merge tree checked before merging.
- **Scope.** 11 files, all added under `docs/`. No code, test, schema, validator, canonical store or tracked frozen artifact changed. The branch and every original commit are preserved.
- **Checks.** Documentation checks only: dossier quotations against the verified packet and frozen sources, tables, relative links and code fences. No functional suite was rerun.

**Approved practice** (owner, 2026-10-22; design review §17):
- **Option A,** as an interim `SHADOW_ONLY` research practice: existing claims plus a versioned, human-readable dossier under `docs/research_dossiers/`, with manual handoffs. A published version is preserved; a substantive update creates the next version, and historical decision times are never reconstructed.
- **Nullable-company (P2) claims** are approved for explicitly scoped `SHADOW_ONLY` research tasks, using the existing producers, validators and provenance requirements. This commissions no ingestion or production rollout.
- **Reported search outcomes** stay in the dossier and are never recorded as facts of absence.
- **Deferred:** Option B (a locating and linking mechanism) and Option C (a dedicated value-capture record).

**Latest dossier:** `docs/research_dossiers/hon-wws-aip-sale-2026-04-23/v003.md`. v001 and v002 are preserved unchanged.
- It is partial, covering American Industrial Partners and the unidentified WWS customers only.
- The pilot's nominations are kept as prior model proposals. **Both human research dispositions are pending the owner's review.**
- The expectations comparison is refused, for missing observed prices, unresolved basis and missing inputs.

**Limitations:**
- **Manual work:** locating a dossier, and keeping it consistent with its claims.
- **The diagnostic's claims have no live home.** They exist only as an exported record in git-ignored storage, from an in-memory store. No live repository holds them, and no company, subject or lead query finds them.
- **Local artifacts are needed** for record-level and exact-quotation checks.
- **No observed times** exist for the pilot's proposals.
- **Thin evidence:** the pilot covered one real and one synthetic case; the diagnostic used one transcriber, without adjudication of P2's semantic faithfulness.

**Not authorized:**
- any schema, interface, source collection, automated workflow or RFC for this chain;
- any further semantic invocation. The pilot's eight unused invocations remain unused.

**Unchanged:** OD-4 to OD-10 remain open. Every existing methodology decision and gate stands: outputs remain `SHADOW_ONLY`; TTM restrictions remain; v2.5 remains inactive; Q2–Q6 and the remaining Q7 items stay open; S0c, S0d and S1–S8 stay gated; and the S0 gate is not passed.

### 10.11 Accounting contract for implied-vs-underwritten comparisons (owner approval 2026-10-22, bounded)

**The source of authority** is the owner's decision recorded in [`METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md` §20](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#20-owner-decision-2026-10-22), reviewed at head `ad46778`. This entry records status only and is not itself an authorization.

**Approved, as bounded methodology:**
- AC-1 to AC-6, including SBC-2;
- AC-8, the K5 replacement;
- AC-9, the outcome rules;
- AC-10, T1 strictly within IS-18a to IS-18f;
- AC-11 and AC-12, the issuance and future-award restrictions;
- AC-13, separating the required model assumptions.

**What it does not establish:** general equivalence, real-data coverage or operational readiness.

**Undecided at the first decision:** AC-7 and R-2 to R-6. Because R-6 was then undefined, every implied-vs-underwritten comparison remained `NOT_COMPARABLE`.

**R-6 approved later on 2026-10-22: Alternative 1, the constant-parameter form** ([RFC §21](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#21-owner-decision-on-r-6-2026-10-22)).
- **The rule:** a comparison is defined only when the branch explicitly supplies the same R_0 and N, a constant g, a constant FCFF margin m on M5, and g_T under the enterprise-terminal convention, and the reverse DCF uses the branch's values for the two fixed parameters.
- **No transformation:** a varying path is never transformed to qualify. It, or a mismatched fixed parameter, gives `NOT_COMPARABLE` with R-6 named.
- **Still needed for any comparison:** IS-1 to IS-16 and R-1 must also be satisfied. Real comparisons remain blocked by unmet prerequisites.
- **Still undecided:** AC-7 and R-2 to R-5.

**Not authorized:**
- D7 reconciliation, and broader financing or award treatments;
- Q2 rules or thresholds, and any U6 change;
- data acquisition, schemas, implementation and activation;
- incorporating the decisions into the quality-first RFC, `S0_DECISION_REQUEST.md` or `ENGINE_SPEC.md`.

**Q4 and Q5:** resolved only to the extent of these bounded decisions. Their integration work is not complete, and Q2, Q3 and Q6 stay open.

**Status of the record:** the approvals were recorded on PR #39, which was a draft until it was merged. With the owner's authorization, head `ed2e7c6` was merged into `master` as `7a3caf8` (parents `018a971`, `ed2e7c6`) at 2026-10-22T22:08:32Z. The resulting tree is `5368abe`, identical to the prospective merge tree checked before merging. The bounded methodology and the R-6 constant-parameter comparison are approved. Real comparisons remain blocked by unmet prerequisites, and the contract is not operational ([RFC §22](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#22-merge-record-2026-10-22)).

**Unchanged:** every existing gate. Outputs remain `SHADOW_ONLY`, TTM restrictions remain, v2.5 remains inactive, S0c, S0d and S1–S8 stay gated, and the S0 gate is not passed.

### 10.12 Q2/K12 share-count suitability: evidence study and bounded Stage 2 pilot (research record merged 2026-10-23 UTC)

**The source of authority** is the owner's decisions recorded in the Q2 documents and the pilot records linked below. This entry records status only and is not itself an authorization.

**The record:**
- [`Q2_SHARE_COUNT_SUITABILITY_DECISION_BRIEF.md`](Q2_SHARE_COUNT_SUITABILITY_DECISION_BRIEF.md): principles approved in part (§8), the study design (§9), and the Stage 0/1 authorization and record (§10);
- [`Q2_STAGE2_PILOT_PROTOCOL.md`](Q2_STAGE2_PILOT_PROTOCOL.md): Revision 2, with the preparation and execution records (§12, §13);
- Stage 0/1: [`PREREGISTRATION.md`](../diagnostics/q2_share_count_study/PREREGISTRATION.md) (deviations 1–4) and [`STAGE1_REPORT.md`](../diagnostics/q2_share_count_study/STAGE1_REPORT.md);
- the corrected outputs of the offline diagnostic repair: [`corrected/`](../diagnostics/q2_share_count_study/corrected/);
- the pilot execution:
  - [`AUTHORIZATION.md`](../diagnostics/q2_share_count_study/stage2_pilot/execution/AUTHORIZATION.md);
  - [`PILOT_REPORT.md`](../diagnostics/q2_share_count_study/stage2_pilot/execution/PILOT_REPORT.md);
  - [`REPORTING_CORRECTIONS.md`](../diagnostics/q2_share_count_study/stage2_pilot/execution/REPORTING_CORRECTIONS.md);
  - [`SOURCE_CHECK_MEMO.md`](../diagnostics/q2_share_count_study/stage2_pilot/execution/SOURCE_CHECK_MEMO.md);
  - [`OWNER_DISPOSITION.md`](../diagnostics/q2_share_count_study/stage2_pilot/execution/OWNER_DISPOSITION.md).

**What was completed under authorization:**
- **Stages 0 and 1:**
  - **Collection:** 78 SEC requests (112,107,580 bytes), with mechanical measurements.
  - **Analysis:** 1,081 facts were extracted, and 153 review items were listed and not classified.
- **Diagnostic repair:** an offline repair (deviation 4); no observed value changed.
- **The bounded Stage 2 pilot:**
  - **Collection:** nine SEC documents (9 requests).
  - **Packets:** built from rules frozen before the fetch.
  - **Model calls:** 6 Messages and 6 token-count attempts, ledger US$1.494896 against a US$5.25 stop threshold.
  - **Outcome:** the MCD reader returned no answers.
  - **Reporting corrections:** additive (C-1 to C-4).
  - **Source check:** one unblinded check by the implementing session.
- **Owner disposition (2026-10-23):**
  - **D-1 to D-5:** accepted only as narrow, cited source descriptions. They are not adjudications, canonical claims, normalization rules or approvals to change measurements.
  - **D-6:** instrument proposals deferred.
  - **D-7:** one separate pending post-result item, PILOT-POST-1, in [`post_result_review_items.json`](../diagnostics/q2_share_count_study/stage2_pilot/execution/post_result_review_items.json).
  - **The pilot is closed.**

**Review items:** the frozen 153-item Stage 1 queue ([`corrected/semantic_review_items.csv`](../diagnostics/q2_share_count_study/corrected/semantic_review_items.csv)) is unchanged and pending. PILOT-POST-1 is pending, kept separate, and has no cause or resolution assigned.

**Checks, attributed:**
- **Synthetic and mocked tests:** 26 for Stage 1 (`test_study.py`), 41 for the pilot (`test_pilot.py`) and 17 for the harness (`test_execute.py`). All passed at `97d1674`; the later commits changed documentation only.
- **Citations:** `source_check.py` verifies 49 of 49 source citations by sha256 and byte range against the local raw files.
- **Not run:** no production test run, because no production code changed.

**What Git holds:**
- the preregistration and all tooling;
- measurements, logs and manifests with sha256 hashes;
- the frozen pilot rules, harness freeze record, ledger and raw model responses;
- the checks, comparisons, reports, corrections, memo and disposition.

**What reproduction also needs** (git-ignored local files, identified by hash):
- `data/q2_share_count_study/raw/`: 78 Stage 1 downloads;
- `stage2_raw/`: the 9 pilot documents;
- `stage2_packets/` and `stage2_requests/`.

Model outputs cannot be regenerated; only their recorded bytes can be checked. The harness tests also need the `anthropic` SDK 1.11.0 in `.venv`, which is not a declared project dependency.

**Merge record:**
- **Merge:** PR #41 head `bd983860b5898d2ff2f652ff0f10e6b3669de387` was merged into `master` as `5ff49fbf89b70c23b30ce868d5feb6d0c096b9dc` at 2026-10-23T06:26:59Z.
- **Parents:** `3fc77d4` and `bd98386`.
- **Tree:** `723c5deb094518af17fe3ba0c031564711f7a961`, identical to the prospective merge tree checked before merging.
- **Scope:** 75 added files (18 Stage 0/1, 10 corrected, 45 pilot, 2 documents) and no modified files.

**Not approved:**
- the Q2 operational rules (§8.2 of the brief);
- any suitability criterion, standalone consumer policy, U6 amendment, data-normalization implementation or activation;
- any instrument proposal;
- any further research, which is not commissioned.

**Q2 remains unresolved,** and Q3 and Q6 stay open.

**Unchanged:** every existing gate. Outputs remain `SHADOW_ONLY`, TTM restrictions remain, v2.5 remains inactive, S0c, S0d and S1–S8 stay gated, and the S0 gate is not passed.

### 10.13 Q2 share denominator for implied-vs-underwritten comparisons (owner approval 2026-10-23, bounded; design record merged 2026-10-23 UTC)

**The source of authority** is the owner's decision recorded in [`METHOD_CHANGE_RFC_Q2_SHARE_DENOMINATOR.md` §9](METHOD_CHANGE_RFC_Q2_SHARE_DENOMINATOR.md#9-owner-decision-2026-10-23-utc-bounded-documentation-only), against Revision 3 at head `5ecee18`. This entry records status only and is not itself an authorization.

**Approved, as bounded methodology for comparisons only:**
- **QD-1:** Alternative B, a verified count of common shares outstanding at the snapshot date E, with refusal and no fallback to the weighted-average proxy.
- **QD-2:** the contract. This covers:
  - the ordering E ≤ d ≤ T;
  - select-then-validate anchoring (SN-C), with the existing refusals and no fallback to an older period;
  - per-candidate evidence records;
  - IS-12C and IS-13Ca–IS-13Cf, with the stated outcomes.
- **QD-3:** comparison-only scope.
- **QD-4:** missing or malformed precision is `UNKNOWN`.
- **QD-5:** presentation consistency as the **direction** for scale verification only.
- **QD-8:** the source boundaries.
- **QD-9:** D-6 continues wherever the proxy is used.
- **QD-10:** pure basis changes in Ce, economic-claim changes in Cf, mixed events in both, within the owner's limits. The limits are:
  - an event's classification must be established from eligible evidence;
  - an unestablished classification earns no exception;
  - passing Ce waives no other condition;
  - there is no rescaling or roll-forward.

**Unresolved:**
- **QD-6:** the absence-of-event standard. Neither a search log nor a model's assertion supplies it.
- **QD-7:** the non-share-financing policy. No option is selected.
- **The scale-extraction rules** for `SV-A`.

Without them, IS-13Cd, IS-13Ce and IS-13Cf cannot pass for any real issuer.

**This records design completion only.** It is not implementation, and it is not evidence that any real comparison passes.

**Not authorized:**
- data acquisition and the P-8 manual records;
- schemas, implementation and activation;
- incorporating amendments AM-1 to AM-5 into the accounting RFC, the quality-first RFC, `S0_DECISION_REQUEST.md` or `ENGINE_SPEC.md`.

The standalone reverse DCF, U6 and P2's per-share return are unchanged.

**Checks, attributed:**
- **The RFC's embedded Appendix A diagnostic:** 52 synthetic and illustrative checks. Its embedded output reproduced exactly on a fresh run at Revision 3 and again at the decision head `bfeac75`, and the Revision 1 and Revision 2 outputs are preserved as prefixes. It is not production code, a schema or a proof.
- **Links and cited lines:** checked.
- **Not run:** production tests, because no code changed.

**Merge record:**
- **Merge:** PR #43 head `bfeac756819ca78232cdaa244118d987ef738b74` was merged into `master` as `ec2803d8fa4bb9673cd8d0b419e602374b672c3a` at 2026-10-23T19:27:59Z.
- **Parents:** `5c9bac0` and `bfeac75`.
- **Tree:** `59de95200ae055964c18bafada0516db1828bdec`, identical to the prospective merge tree checked before merging.
- **Checks before merging:** GitHub reported MERGEABLE / CLEAN, with no checks configured.
- **Scope:** one added file.

**Q2 remains unresolved** for standalone valuation and P2's per-share return. The 153 Stage 1 review items and PILOT-POST-1 remain pending.

**Unchanged:** every existing gate. Outputs remain `SHADOW_ONLY`, TTM restrictions remain, v2.5 remains inactive, S0c, S0d and S1–S8 stay gated, and the S0 gate is not passed.

### 10.14 Comparison valuation time: narrow contract NC-E (owner approval 2026-10-23, bounded; documentation record merged 2026-10-23 UTC)

**The source of authority** is the owner's decision recorded in [`METHOD_CHANGE_RFC_COMPARISON_VALUATION_TIME.md` §10](METHOD_CHANGE_RFC_COMPARISON_VALUATION_TIME.md#10-owner-decision-2026-10-23-utc-bounded-documentation-only), against Revision 2 at head `297bd44`. This entry records status only and is not itself an authorization.

**Approved, as bounded methodology for implied-vs-underwritten comparisons only:**
- **NC-1, NC-E.** The comparison is defined only at d = E:
  - The price date equals the revenue reference date E.
  - The existing annual ordinal discount exponents and the enterprise terminal convention are retained.
  - Every other approved accounting, bridge, share, price and R-6 requirement is retained.
  - When no admissible unadjusted closing price exists on E, the comparison is refused, and no other trading day is substituted.
  - The result is an **ex-post historical comparison**, conditional on information available by T. It is not a reconstruction using only the market's information on E, and it is not a current-price comparison when T is later.
- **NC-2.** When d = E, IS-13Cf is `PASS` with the reason `EMPTY_WINDOW`.
  - This establishes **only** that (E, d] is empty.
  - It establishes nothing about the count, the split basis, claims, cash eligibility or coherence of measurements on E.
  - QD-6 stays unresolved wherever a non-empty interval requires it.
- **NC-3.** `SAME_INSTANT_ASSUMED` is an explicitly recorded modelling assumption, with these safeguards:
  - a matching date is not evidence of simultaneous measurement;
  - the assumption and its limitation are recorded with every result, including refused results where relevant;
  - it never overrides eligible evidence establishing different states at the price close and the measurement instant;
  - established incompatibility, or conflicting evidence about compatibility, prevents a basis-consistent comparison, with the evidence and reasons retained;
  - no new collection, event-search standard or after-close reconciliation is authorized.
- **NC-4.** Comparisons with d > E are refused as `VALUATION_TIME_UNRESOLVED` until a separate timing decision.
  - The existing ordering restrictions still apply, and d < E is not covered.
  - Standalone reverse DCF behaviour is unchanged.
- **FD-0** of the QD-7 brief is resolved **only** within NC-E's scope.

**Not approved, and recorded only as proposals or exploratory material:**
- **The QD-7 brief** ([`QD7_FINANCING_COHERENCE_DECISION_BRIEF.md`](QD7_FINANCING_COHERENCE_DECISION_BRIEF.md)): its BC financing event screen, Options 1 to 3, and FD-1 to FD-4.
- **The RFC's exploratory timing material:**
  - the general d > E contract;
  - partial-year realized-flow subtraction;
  - interim bridge sources and roll-forward;
  - day-count and intra-year time coordinates;
  - VA-1 to VA-7;
  - a general valuation-time model.

**This records design completion only.** It is not implementation, and it is not evidence that any real comparison passes. These prerequisites remain unmet:
- the authorized records for IS-10, IS-11 and IS-12C (P-8);
- the QD-5 extraction rules (IS-13Cd);
- the flow conditions IS-1 to IS-8 and IS-16;
- an R-6 branch;
- schema (D17), implementation and activation.

**Not authorized:**
- data acquisition and manual records;
- schemas, implementation and activation;
- incorporating NC-1 to NC-4 into the accounting RFC, the share-denominator RFC, `ENGINE_SPEC.md` or any other adopted authority document.

**Checks, attributed:**
- **The RFC's embedded Appendix A diagnostic** (A.0 to A.8): synthetic and illustrative checks whose output reproduced exactly at the merged head. Revision 1's output is preserved as a prefix. It does not exhaustively implement the decision (RFC §10.3), and it is not production code, a schema or a proof.
- **The QD-7 brief's embedded diagnostic** (A.1 to A.8): it reproduced exactly at the merged head, with the Revision 1 and Revision 2 outputs preserved as prefixes.
- **Links:** checked.
- **Not run:** production tests, because no code changed.

**Merge record:**
- **Merge:** PR #45 head `dcc1db83aa79c594a7cb06aa35d3f8990d34c761` was merged into `master` as `e84dd1be7d40ea4745ad5574fcaaa5fedaac79ea` at 2026-10-23T22:26:11Z.
- **Parents:** `8597ec1` and `dcc1db8`.
- **Tree:** `63a53547beacc40a779972d5edd4abedecf9dac0`, identical to the prospective merge tree checked before merging.
- **Checks before merging:** GitHub reported MERGEABLE / CLEAN, with no checks reported. The branch-protection settings could not be read: the API returned HTTP 403 for this private repository's plan.
- **Scope:** two added files, the QD-7 brief and the valuation-time RFC.

**Q2 remains unresolved** for standalone valuation and P2's per-share return. QD-6 remains unapproved.

**Unchanged:** every existing gate. Outputs remain `SHADOW_ONLY`, TTM restrictions remain, v2.5 remains inactive, S0c, S0d and S1–S8 stay gated, and the S0 gate is not passed.

### 10.15 Implied-vs-underwritten comparison contract: documentation reconciliation (owner request 2026-10-24 UTC)

**The source of authority** for the edits is the owner's request of 2026-10-24 UTC (2026-10-23 America/Los_Angeles). It authorizes bounded documentation edits, including to `ENGINE_SPEC.md`, solely to incorporate decisions the owner had already approved, and no new methodology or implementation. The substantive authorities are the dated decisions themselves: the [accounting RFC §20 and §21](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#20-owner-decision-2026-10-22) (2026-10-22), the [share-denominator RFC §9](METHOD_CHANGE_RFC_Q2_SHARE_DENOMINATOR.md#9-owner-decision-2026-10-23-utc-bounded-documentation-only) (2026-10-23) and the [valuation-time RFC §10](METHOD_CHANGE_RFC_COMPARISON_VALUATION_TIME.md#10-owner-decision-2026-10-23-utc-bounded-documentation-only) (2026-10-23). This entry records status only and is not itself an authorization.

**The one current contract** is [`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc). The other documents carry dated amendment notes or pointers. Approved and proposed text is preserved above each note, and nothing is relabelled as approved at an earlier date.

**Traceability** ("Acct", "Shares" and "VT" are the three RFCs above):

| Amendment | Where | Owner-decision section |
|---|---|---|
| The combined comparison contract (new §25.1) | `ENGINE_SPEC.md` | Acct §20.1, §21.1, §21.3; Shares §9.1, §9.2, §9.4; VT §10.1, §10.2, §10.3 |
| IS-12 read as IS-12C for comparisons | Acct §4 | Shares §9.1 (QD-2, AM-3), §9.4 |
| IS-13 replaced by IS-13C for comparisons; `EMPTY_WINDOW` at d = E | Acct §4 | Shares §9.1 (QD-1, QD-2, AM-1), §9.4; VT §10.1 (NC-2) |
| Conditions governing the comparison; SN-C; E ≤ d ≤ T; d = E | Acct §4, "Which outcome each condition governs" | Shares §9.1 (QD-2, AM-4), §9.4; VT §10.1 (NC-1, NC-4) |
| §10.4 kept for the per-share return only | Acct §10.4 | Shares §9.1 (QD-2, AM-2), §9.4 |
| Comparison snapshot and share count cross-references | Quality-first RFC P2, "Share denominator" | Shares §9.1 (QD-3, AM-5), §9.4 |
| `SBC_c` path replaces the SBC dilution rate; interest and τ added | Quality-first RFC P2, per-branch assumptions | Acct §20.1 (AC-6; Acct §12 items 1 and 3) |
| Separate conversion prices; cash issuance is O-4, not `INCONSISTENT` | Quality-first RFC P2, "Treatment of each flow" | Acct §20.1 (AC-6, AC-11; Acct §12 items 2 and 7) |
| T1 terminal within IS-18a to IS-18f | Quality-first RFC P2, terminal value | Acct §20.1 (AC-10; Acct §12 item 6) |
| K5 replacement paragraph | Quality-first RFC P2, "Implied vs underwritten" | Acct §20.1 (AC-8; Acct §11) |
| K5 row clause; K10 item 3 withdrawn; output line | Quality-first RFC K tables and Appendix | Acct §20.1 (AC-8; Acct §11 consequential edits 1 to 3) |
| C4 the only conversion; O-2 for comparisons; margin sentence withdrawn | `S0_DECISION_REQUEST.md` §4.2 items 2 and 3 | Acct §20.1 (AC-2, AC-8, AC-9; Acct §11 consequential edit 4) |
| Q2, Q4 and Q5 bounded resolutions | `S0_DECISION_REQUEST.md` §10 | Acct §20.2, §21.4; Shares §9.1, §9.4; VT §10.1 |
| Header pointers only (no rule text) | Acct, Shares and quality-first RFC headers; `S0_DECISION_REQUEST.md` header | — |

**Not edited:** the valuation-time RFC and the QD-7 brief, which are outside the files this request covers. Their statements that incorporation was unauthorized describe their own dates, as do the corresponding bullets in §10.11, §10.13 and §10.14. This entry supersedes those bullets for incorporation only.

**Not incorporated** (unapproved, undecided or deferred): every item in §25.1's "Not part of this contract", including QD-6, QD-7, the `SV-A` extraction rules, the BC screen and FD-1 to FD-4, the general d > E design, partial-year flow subtraction, interim bridge rules, roll-forward, day-count choices, VA-1 to VA-7, AC-7 and R-2 to R-5.

**Unresolved points, reported and not settled.** Each needs an owner decision. The reconciliation above does not depend on them.
1. **AC-1's reach beyond comparisons.** AC-1 approves "the enterprise-basis reverse DCF" in an RFC scoped to comparisons (Acct §20.1, §20.2). The later decisions keep standalone valuation unchanged (QD-3, NC-4). No record says whether the standalone reverse DCF's `fixed_fcf_margin` and `discount_rate` are now defined on the M5 and enterprise-rate basis, which `S0_DECISION_REQUEST.md` §4 asked for the reverse DCF generally. §25.1 applies AC-1 only to the comparison's own evaluation and changes no standalone text.
2. **Methodology version.** No record says whether the comparison contract is an addition under the active `methodology_v2.4`, as §46.1 was, or part of `methodology_v2.5`, whose P2 text it amends and which stays inactive (Q6 open). §64 is unchanged, and no version label is assigned.
3. **Reason category for NC-E refusals.** By AC-9, the refusals under NC-1 (no admissible price on E), NC-3 (established or conflicting incompatibility) and NC-4 (`VALUATION_TIME_UNRESOLVED`) are O-2. AC-9 keeps an accounting category (IS conditions) and an assumption category (R-1, R-6), and none of these refusals is assigned to either, or to a new one. The name `NO_ADMISSIBLE_PRICE_AT_E` appears only in the proposal (VT §3.4), not in NC-1.
4. **Draft PR #20.** Its `ENGINE_SPEC.md` §83.3 ("Implied vs underwritten", basis-adjusted or growth-only) and §83.14 (K10–K12 as proposed) predate these decisions and conflict with them. #20 is outside this reconciliation and stays draft and unmerged. Merging it as drafted would reintroduce superseded text.
5. **The S1–S8 precondition.** The quality-first RFC requires the specification to be internally consistent, "including K10–K12", before S1–S8. Whether this reconciliation satisfies that condition is not decided, and is not claimed here.

**Checks, attributed:**
- **Scope:** the six allowed documentation files only. No code, test, schema, data, frozen artifact or embedded diagnostic changed; the RFCs' embedded scripts and outputs are byte-identical.
- **Links and anchors:** checked, including the new §25.1 anchor.
- **Not run:** production tests and research runs, because only documentation changed.

**Merge record (2026-10-24 UTC, owner-authorized).** The owner authorized accepting the documentation only. That resolves none of the five unresolved points above.
- **Merge:** PR #47 head `97411b94a276031a009a064eaf39f01e59e9bab3` was merged into `master` as `a4096097f53749191439d8895d89348028b184db` at 2026-10-24T03:09:44Z, with a merge commit pinned to the head.
- **Parents:** `0fb54046e1d0d83af626d3ad9da87534457fe326` and `97411b9`.
- **Tree:** `b8d9c6a0b53bb8ea3db003063e07b5fb4229de2b`, identical to the prospective merge tree checked before merging.
- **Checked before merging:**
  - both pins against the live repository;
  - a clean working tree;
  - the scope: the six authorized documentation files, 142 insertions and no deletions (the PR description's earlier "148" was a reporting error, corrected there);
  - a conflict-free prospective merge;
  - GitHub reporting MERGEABLE / CLEAN, with no checks reported.
- **Branch protection:** the settings are unknown. The API returned HTTP 403 for this private repository's plan.
- **Preserved:** the branch `docs/comparison-contract-reconciliation` and its one commit `97411b9`.
- **Checks, attributed:** those listed above were run at `97411b9` before the merge by the implementing session. They were not rerun for the merge, because the merged tree equals the checked tree. No production tests or diagnostics were run.

**Prerequisites:** unchanged and all unmet (§25.1). No real comparison passes, and this documentation merge establishes none.

**Unchanged:** every existing gate. Outputs remain `SHADOW_ONLY`, TTM restrictions remain, v2.5 remains inactive, S0c, S0d and S1–S8 stay gated, and the S0 gate is not passed. Q2 remains unresolved for standalone valuation and P2's per-share return.

### 10.16 QD-5 scale extraction: SV-A extraction rules (owner design decision 2026-10-25 UTC, bounded; design and research record merged 2026-10-25 UTC)

**The source of authority** is the owner's decision recorded in [`METHOD_CHANGE_RFC_QD5_SCALE_EXTRACTION.md` §17](METHOD_CHANGE_RFC_QD5_SCALE_EXTRACTION.md#17-owner-decision-record-sd-1-to-sd-12-2026-10-25-utc), against Revision 7 at head `c783237`, together with SD-11, decided on 2026-10-24 (RFC §15.1). They refine the QD-5 direction the owner approved on 2026-10-23 ([share-denominator RFC §9.1](METHOD_CHANGE_RFC_Q2_SHARE_DENOMINATOR.md#91-decisions)). This entry records status only. It is not itself an authorization, and it grants none.

**Approved, as bounded design for IS-13Cd in implied-vs-underwritten comparisons only** (RFC §17.1):
- **SD-11 (2026-10-24):** the claim is markup-level declaration consistency. It makes no rendering, legibility, truth or historical-availability claim.
- **SD-1:** binding B1 to B7 and the exact transformation, as revised through Revision 7, with C-SV as narrowed (RFC §15.2).
- **SD-2:** the closed vocabulary and its ambiguity handling.
- **SD-5:** P0. All applicable eligible declarations must agree.
- **SD-6:** an established contradiction maps to IS-13Cd `FAIL`. This establishes neither the correct count nor its cause.
- **SD-7:** strict aggregation. Undetermined eligibility blocks verification.
- **SD-8:** the bounded structural scope and the namespace-qualified transformation design, subject to SD-12.
- **SD-9:** approved only as the source-text eligibility policy, never as a visibility test. The font-size and colour assumptions stay withdrawn.
- **SD-12:** (a) `TR4_NUM_DOT_DECIMAL`; (b) `XS_INTEGER`. Neither approves any other transformation, general processor conformance, rescaling of the valuation denominator, or a tolerance.

**Not adopted:**
- **SD-3 (V-EX) and SD-4 (V-PROSE):** an exception from a heading's scale, or a bare prose numeral, does not by itself establish scale zero. Without another eligible, explicit declaration, the result is `UNKNOWN`.
- **P1.**
- **SD-10 (A-SCRIPT):** the strict script boundary is kept.

**Deferred:** routes B and C (rendered presentation).

**The selected configuration and the prototype mismatch** (RFC §17.3; Appendix A.14):
- **The selection:** `policy="P0"`, `v_ex=False`, `v_prose=False`, `delivery_scripts=frozenset()` and `lexical_policy=("TR4_NUM_DOT_DECIMAL", "XS_INTEGER")`, with `CONTRADICTED` mapping to `FAIL`.
- **The prototype `scale_check_r7.py` differs, and was deliberately not changed:**
  - it defaults to `v_ex=True`, `v_prose=True` and the narrower lexical subset;
  - it still offers P1 and A-SCRIPT as parameters;
  - its recorded expectations embody the unselected options.
- **The read-only audit:** `decision_configuration.py` runs the unchanged, hash-checked prototype with the selection.
  - 17 of 151 synthetic results differ from the recorded expectations: 8 from SD-3 and SD-4, 3 from P0, 1 from the strict script boundary, and 5 from SD-12.
  - Every hash-verified worked example is `UNKNOWN` (`SCRIPT_PRESENT`).

**Merging accepts the design and research record only.** It does not:
- certify the prototype;
- establish an operational IS-13Cd `PASS` for any count;
- demonstrate coverage on eligible real P-1 candidates, of which none has been tested and none exists in local evidence.

No diagnostic `VERIFIED` result, under any revision, is an operational `PASS`.

**Retained limitations** (RFC §17.4):
- **Comments:** comments inside facts are not detected.
- **Validation:** no schema or taxonomy validation is performed. There is no XHTML + iXBRL schema validation and no DTS, and XML ID uniqueness is enforced only for referenced context and unit ids.
- **Unsupported structures:** the design requires that they not verify. The prototype's refusal is demonstrated only for `UNSUPPORTED_FORMAT`, `NIL_FACT_UNSUPPORTED` and `SCRIPT_PRESENT` on the tested inputs, and listing a feature is not a reliable rejection boundary.
- **Provenance:** no independently verified original of any local filing exists. Every local filing remains `UNDETERMINED` under the strict script boundary because it contains a script. No historical-availability claim is made.
- **Coverage:** loss on eligible real P-1 candidates is unmeasured.

**Prerequisites still unmet:**
- P-1 and inline-document acquisition;
- the D17 record schema;
- a separately authorized implementation slice;
- the P-8 records for IS-10, IS-11, IS-12C and IS-13Ca;
- QD-6 wherever a non-empty interval needs it;
- the flow conditions IS-1 to IS-8 and IS-16;
- an R-6 branch with R-1;
- an admissible unadjusted closing price on E;
- the comparison schema, implementation and activation.

§10.14's prerequisite "the QD-5 extraction rules (IS-13Cd)" is now met **as design only**. No operational IS-13Cd result exists.

**Not authorized:**
- data acquisition, inline-document collection and manual records;
- model calls;
- parser work, schemas, implementation and activation;
- incorporating these rules into `ENGINE_SPEC.md` §25.1 or any other adopted authority document. §25.1 still lists the `SV-A` extraction rules under "Not part of this contract".

**Checks, attributed** (run by the implementing session at the reviewed heads; not rerun for the merge, because the merged tree equals the checked tree):
- **Each revision's diagnostic:** Revisions 1 to 7 and their evidence scripts reproduced their recorded outputs when committed. All 14 recorded outputs are embedded verbatim in the RFC's Appendix A.
- **The configuration audit:** its output reproduced byte-identically on a second run.
- **Links:** checked (31).
- **Historical whitespace:** `git diff --check` reports 64 trailing-space lines in the Revision 6 and 7 evidence outputs (12 and 20) and in their embedded copies (32). The owner acknowledged them, and the historical bytes are preserved. The last two commits introduced no new whitespace errors.
- **Not run:** production tests, because no code changed.

**Merge record (2026-10-25 UTC, owner-authorized):**
- **Merge:** PR #49 head `02361d7b9c865f141a9bfe6d81914377071c49ea` was merged into `master` as `f3941e4be32f80ad84046874d683569bc850a478` at 2026-10-25T05:16:32Z. It was a GitHub merge commit pinned to the reviewed head.
- **Parents:** `10fb2eaa6389bc3ea4275262c9d9d0bac1c22512` and `02361d7`.
- **Tree:** `a5436e20b454a1c0b65bf5e08f252e941e8a5d90`, identical to the expected tree and to the prospective merge tree checked before merging.
- **Checked before merging:**
  - both pins against the live repository;
  - a clean working tree;
  - the scope: exactly 29 added files (the RFC and `diagnostics/qd5_scale_extraction/`), with no modified or deleted files;
  - GitHub reporting MERGEABLE / CLEAN, with no checks reported.
- **Branch protection:** the settings were not read for this merge.
- **Preserved:** the branch `docs/rfc-qd5-scale-extraction` and its ten commits (`57d44be`, `6d6b91d`, `4efb37d`, `2bc4daa`, `ced47f4`, `a185e81`, `5cd06bc`, `c783237`, `eb75ce5`, `02361d7`).

**Unchanged:**
- QD-6 remains unapproved, and QD-7 and the five unresolved points of §10.15 are untouched.
- Q2 remains unresolved for standalone valuation and P2's per-share return.
- Every existing gate stays as it is. Outputs remain `SHADOW_ONLY`, TTM restrictions remain, v2.5 remains inactive, S0c, S0d and S1–S8 stay gated, and the S0 gate is not passed.

**Incorporation (2026-10-25 UTC, owner-authorized).** The owner explicitly authorized bounded documentation edits, including to `ENGINE_SPEC.md` §25.1, to incorporate the decided QD-5 design.
- **What the authorization covers:** existing decisions only. It authorizes no new methodology, no implementation, and no other authority-document incorporation.
- **What governs:** the decision sections (QD-5 RFC §15.1 and §17), not the prototype's defaults or the historical recommendations.
- **Dated history:** the "Not authorized" bullet above, which says incorporation is unauthorized and that §25.1 lists the `SV-A` extraction rules as not part of the contract, describes the position at the merge, as do the corresponding statements in §10.14 and §10.15. This entry supersedes them for QD-5 incorporation only.

| Amendment | Where | Governing decision |
|---|---|---|
| QD-5 authorities added to the status list | `ENGINE_SPEC.md` §25.1, "Status" | SD-11 (QD-5 RFC §15.1); SD-1 to SD-12 (QD-5 RFC §17.1) |
| "Precision and scale" row: precision kept separate; scale is markup-level declaration consistency under the decided design; outcomes; "never"; design only | `ENGINE_SPEC.md` §25.1, contract table | QD-4, QD-5 (Shares §9.1); SD-11; SD-1 to SD-12 |
| `SV-A` extraction rules removed from "Not part of this contract"; the options not adopted, routes B and C, other lexical forms and processor conformance added there | `ENGINE_SPEC.md` §25.1 | SD-3, SD-4, SD-5, SD-10, SD-11, SD-12 |
| The "Criteria" prerequisite: extraction rules removed; IS-13Cd has no operational result; real-candidate coverage not measured | `ENGINE_SPEC.md` §25.1, prerequisites | QD-5 RFC §17.4 |
| Dated current-status clarification; pointer beside the original `SV-A` definition | Share-denominator RFC header and §8.1 | SD-11 (QD-5 RFC §15.1, §15.2) |
| Incorporation-status pointer | QD-5 RFC header | — |

**Carried exactly as decided:**
- P0;
- no V-EX or V-PROSE;
- no A-SCRIPT;
- `TR4_NUM_DOT_DECIMAL` and `XS_INTEGER`;
- an established contradiction maps to `FAIL`, without establishing the count or its cause;
- source-text eligibility is not visibility, legibility, truth or proof of historical availability;
- no tolerance, denominator rescaling or expanded source path.

**Not changed:**
- **Coverage and certification:** no real candidate is shown to pass, the prototype is not certified, and coverage on eligible real P-1 candidates is not demonstrated.
- **Other documents:** the valuation-time RFC (§3 and §10.3) still describes the QD-5 extraction rules as unapproved. Those statements describe their own dates and are outside this request’s scope.
- **Open points:** the five unresolved points of §10.15, QD-6 where required, and QD-7.
- **Q2:** unresolved for standalone valuation and for P2's per-share return.
- **Gates:** every gate stays as it is.

**Not authorized:** collection, model calls, parser work, dependencies, schemas, canonical records, implementation, activation or any further RFC.

**Checks, attributed:**
- **Scope:** four documentation files only.
- **Links and anchors:** checked.
- **Diagnostics:** `diagnostics/` and the RFCs' embedded scripts and outputs are byte-identical to `d7c5e67`.
- **Not run:** diagnostics and production tests, because only documentation changed.

### 10.17 Comparison accounting scope: AC-14 (owner approval 2026-10-26, bounded; incorporated 2026-10-27 UTC)

**The source of authority** is the owner's decision in [`COMPARISON_ACCOUNTING_SCOPE_DECISION_BRIEF.md` §6](COMPARISON_ACCOUNTING_SCOPE_DECISION_BRIEF.md#6-owner-decision-2026-10-26-utc-bounded). It approves Part 1 (AC-14) of §5 for implied-vs-underwritten comparisons only, and merged as `1ab8d5d` (PR #53). The owner's incorporation request of 2026-10-27 UTC authorizes the documentation edits below, and adds no methodology. This entry records authorization; it grants none.

**Approved (AC-14):**
- IS-1 to IS-8 govern the branch's projected conversion to M5 under C4, and every actual conversion of filing data to M5.
- A §6.3 feature in converted data makes that conversion undefined, and a historical measure may not stand in for M5 without the C4 conversion.
- A historical §6.3 feature used in no conversion does not by itself establish `FAIL`. It does not establish `PASS`.
- The branch declares its projected treatment of every C4 component.
- The issuer and claim requirements stay unconditional, and no forecast removes a claim existing at E.

**Unresolved:**
- AC-15 (B1/B2), with no lookback, persistence presumption or evidence standard selected;
- contextual historical evidence (use (iii)).

Where these are needed, the condition stays unresolved and is never treated as satisfied. Already-identified evidence and disagreement are retained.

| Amendment | Where | Authority |
|---|---|---|
| AC-14 added to the authorities; the accounting-basis row; the Evidence prerequisite; the "not part of this contract" list | `ENGINE_SPEC.md` §25.1 | Brief §5 Part 1, §6 |
| Comparison-only notes at IS-8 (covering IS-1 to IS-8), at "What current automated inputs can establish", and at C4 | Accounting RFC §4, §5 | Brief §5 Part 1, §6 |
| §3.1 resolution note; the condition-map row; §4.2 item 6; the decision table; §7.3 and the phase P list | Feasibility protocol | Brief §6 |
| Incorporation-status pointer | Accounting-scope brief | — |

**Unchanged:**
- the original condition wording and the dated approvals;
- standalone valuation and P2's per-share return;
- borderline IS-14 and every execution prerequisite;
- the frozen diagnostic, which is not changed or certified;
- QD-6, QD-7, the five unresolved points of §10.15, and Q2;
- every gate.

**Not authorized:**
- work on AC-15 or use (iii);
- collection, model calls or issuer classification;
- records, schemas or implementation;
- study execution, activation or any gate change.

**Checks:**
- **Scope:** five documentation files.
- **Links and anchors:** checked.
- **Diagnostics:** embedded scripts and outputs are byte-identical to `1ab8d5d`.
- **Not run:** diagnostics and production tests.

### 10.18 Comparison forecast assumptions: CP-1, AC-15 B3 with S-1a, U-1, U-2 X1 (owner approval 2026-10-28, bounded; incorporated 2026-10-28 UTC)

**The source of authority** is [`COMPARISON_FORECAST_ASSUMPTIONS_DECISION_BRIEF.md` §8](COMPARISON_FORECAST_ASSUMPTIONS_DECISION_BRIEF.md#8-owner-decision-2026-10-28-utc-bounded), approved for implied-vs-underwritten comparisons only.
- **Merge:** PR #55 head `5c6d73f3e5e395fe4fdd715593b5c095b0dfaba6`, merged as `096fc5295d939db50bf11f182e7eb8622337a72c` at 2026-10-28T01:23:31Z. Its parents are `cc1faaa` and `5c6d73f`, and its tree is `3a2a1da9c15a9bcfa5b1a00bb373f5b6e9f0302b`, verified equal to the prospective tree.
- **Incorporation:** the owner's request authorizes the documentation edits below and adds no methodology. This entry records authorization; it grants none.

**Approved:**
- **CP-1:** separate consistency and permission findings, every reason retained, and an established `FAIL` preserved.
- **B3 with S-1a:** item-specific absence at E, shown by its meaning, scope and date, eligible sources public by T, and no unresolved contrary evidence.
- **U-1:** H, P and S are distinct; substitution is judged by recorded provenance.
- **X1:** history may inform a C4 component as context, with safeguards for attributed source claims.

**Limits:**
- S-1a is not a general QD-6 standard, and proves neither completeness nor future absence.
- X1 validates no measurement or conversion, permits no substitution, and does not override AC-15.
- U-1 detects no intent, and does not resolve missing provenance.
- C4, every forecast-year check, R-6 and the unconditional claim requirements still apply.
- No real issuer, forecast or comparison is validated.

**Outside the decision:**
- S-2;
- direct adoption of a valid historical M5 as the margin;
- context for g, g_T or r;
- B1, B2, X2 and X3, which are not selected; M-1 and K1, which are not adopted; and K2, which is unapproved.

| Amendment | Where | Authority |
|---|---|---|
| Authority entry; the accounting-basis row (CP-1, B3 with S-1a, U-1, X1); the Evidence prerequisite; the "not part of this contract" list | `ENGINE_SPEC.md` §25.1 | Brief §8 |
| Dated notes at IS-8 (covering IS-1 to IS-8), at "What current automated inputs can establish", at C4, and before O-2 | Accounting RFC §4, §5, §5.1 | Brief §8 |
| Status header; condition-map row; §3.1 decision block (including the category scope and the missing-provenance note); §4.2 item 6; decision-table row; §7.3; the phase P list | Feasibility protocol | Brief §8 |
| Later-decision pointer | Accounting-scope brief | — |
| Incorporation pointer | Forecast-assumptions brief | — |

**Unchanged:**
- standalone valuation and P2's per-share return;
- AC-14 and its decision record;
- the protocol's stopping rules, observation categories, execution status and frozen diagnostic;
- borderline IS-14, QD-6, QD-7, the five unresolved points of §10.15, and Q2;
- every gate.

**Not authorized:** collection, model calls, issuer classification, research records, branch construction, schemas, implementation, study execution or activation.

**Checks:**
- **Scope:** six documentation files.
- **Links and anchors:** checked.
- **Diagnostics:** `diagnostics/` and every embedded script and output are unchanged.
- **Not run:** diagnostics and production tests.

### 10.19 Comparison financial scope (IS-14): C-U, C-D, C-R, bounded O1 (owner approval 2026-10-28, bounded; incorporated 2026-10-28 UTC)

**The source of authority** is [`COMPARISON_IS14_FINANCIAL_SCOPE_DECISION_BRIEF.md` §6](COMPARISON_IS14_FINANCIAL_SCOPE_DECISION_BRIEF.md#6-owner-decision-2026-10-28-utc-bounded), approved for implied-vs-underwritten comparisons only.
- **Merge:** PR #57 head `f5cc13bed28c3a0fb3f3dee08f83823832b4a077`, merged as `1626432bc49b82cbb325683dcef5c9a50758868d` at 2026-10-28T07:02:56Z. Its parents are `074536a` and `f5cc13b`, and its tree is `1de7b5571819b92b44c9df51bad506217f5d188e`, verified equal to the prospective tree.
- **Incorporation:** the owner's request authorizes the documentation edits below and adds no methodology. This entry records authorization; it grants none.

**Approved:**
- **C-U:** the priced issuer's consolidated group as filed.
- **C-D:** the state at E, from evidence public by T; later or projected changes waive nothing.
- **C-R:** every reason and disagreement retained; established results preserved; labels are not enough by themselves.
- **O1, bounded:** a needed unresolved criterion keeps IS-14 `UNKNOWN`, and never overrides an independently established exclusion.

**Not approved:**
- S-open's universal assertion;
- S-1, or any classification-evidence standard;
- D-1, C-A, O2, O3 and D-2;
- any classifier, reviewer or process.

**Limits:**
- Consolidated scope does not decide subsidiary or segment effects.
- Banks, insurers and brokers are not declared to exhaust "financial".
- No taxonomy, absence standard, threshold, predominance rule or tracing test is adopted.
- No new classification route; no issuer certified.

| Amendment | Where | Authority |
|---|---|---|
| Authority entry; a new "Financial scope (IS-14)" row; the open choices in the "not part of this contract" list | `ENGINE_SPEC.md` §25.1 | IS-14 brief §6 |
| Dated note at IS-14 | Accounting RFC §4 | IS-14 brief §6 |
| Status pointer; condition-map row; the §3.1 IS-14 passage; §4.2 item 6; decision-table row; §7.3; the phase P list | Feasibility protocol | IS-14 brief §6 |
| Incorporation pointer | IS-14 brief | — |

**Unchanged:**
- standalone valuation and P2's per-share return;
- every other approval and open choice;
- the protocol's categories, stopping rules, execution status and frozen diagnostic;
- every gate.

**Not authorized:** external research, collection, model calls, issuer classification, research records, schemas, diagnostics, implementation, execution or activation.

**Checks:**
- **Scope:** five documentation files.
- **Links and anchors:** checked.
- **Diagnostics:** `diagnostics/` and every embedded script and output are unchanged.
- **Not run:** diagnostics and production tests.

### 10.20 Public-repository baseline: PRs #63 and #64 (merged 2026-12-01 UTC); open specification-code gaps (recorded 2026-12-03 UTC)

**This entry records; it authorizes nothing.** Neither PR changes methodology, the specification, engine code or any schema.

- **PR #63:** head `2ff0c0d`, merged as `8bd2f7b` at 2026-12-01T07:43:37Z. It adds the top-level `README.md`. Documentation only.
- **PR #64:** head `13e4d8f`, merged as `da5a750` at 2026-12-01T08:13:12Z. It brings `tools/privacy_guard.py` to `master` with 9 tests on synthetic data, adds secret and private-file patterns to `.gitignore`, and adds `SECURITY.md`. Repository settings were changed alongside, outside the diff:
  - secret scanning and push protection;
  - Dependabot alerts;
  - private vulnerability reporting;
  - a ruleset blocking force-push to and deletion of `master`;
  - a read-only default `GITHUB_TOKEN`.

**Open specification-code gaps.** These come from the public-maturity audit's finding E6, re-verified against the tree on 2026-12-03. They are reported, not resolved: `ENGINE_SPEC.md` is not changed.

1. **`NEEDS_REPRICING`.** §3.3 lists it among the states the system must support; it has 0 occurrences in `src/`.
2. **Evidence lineage.** §5 says that, as of the V2.2 approval, `EVIDENCE LINEAGE / DEPENDENCE GRAPH` was not yet implemented. `point_in_time/evidence_lineage.py` has shipped since. How much of the §81 requirement it covers is not assessed here. This is dated text, like the §82.10 note in §10.2.
3. **§82.4 coverage.** The verification §82.4 cites (`ARCHITECTURE_V2_4_RECONCILIATION.md` §G) predates the Thesis Watch integration (`8b1473e`, 2026-09-24) and daily orchestration (PR #2). Checked on 2026-12-03 by `tests/architecture/test_package_boundaries.py`, the current state is:
   - None of §82.4's eight packages imports `decision`, `counterfactuals` or `portfolio`, directly or at run time.
   - One static path exists, a `TYPE_CHECKING`-only import: `change_discovery.discovery_engine` imports the `thesis_watch` package for one annotation, and that package's `__init__` reaches `decision` through `attention_queue`, `daily_brief` and `research_queue`.
   - Packages §82.4 does not list import the downstream packages: `thesis_watch`, `orchestration` and `evaluation` import `decision`; `outcomes` imports `decision` and `counterfactuals`.

   **Open owner questions:**
   - whether §82.4 extends to transitive or type-only paths, or to packages it does not list;
   - what "in either direction" means next to "downstream portfolio objectives may consume upstream research".

   The test asserts only the unambiguous direction. It fails on any new path, without ruling on the existing one.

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


## 11. V2.1 methodology amendment — Validated Asymmetry

This plan must implement the source-of-truth changes in `ENGINE_SPEC.md` §9.1 and §35.1-35.3 when the relevant phases begin. It is deliberately **not** an extra Phase-1 scoring feature. Phase 1 only ensures the data/provenance platform can later store the necessary point-in-time evidence.

Implementation timing:

- **Phase 1:** no validation scoring; preserve provenance and bitemporal source data needed later.
- **Phase 5:** implement typed extraction/assessment for survival and external-validation evidence, including validator de-duplication and point-in-time relationship state.
- **Phase 8:** integrate survival + validation + mispricing + payoff + confirmability into the five-state validated-asymmetry classification.
- **Phase 11:** measure incremental value versus simpler baselines; remove or simplify components that do not improve out-of-sample quality.

Hard acceptance cases are those added to `ENGINE_SPEC.md` §71.


## 12. V2.2 adversarial design amendment (approved 2026-09-17)

The detailed requirements are in `docs/ENGINE_SPEC.md` §81. `methodology_v2.2` was approved by the user on 2026-09-17 (`docs/METHOD_CHANGE_RFC_V2.2_ADVERSARIAL_DESIGN.md`); it was superseded as the active methodology version by `methodology_v2.4` on 2026-09-23 (§13 below), but every requirement in this section remains fully in force, unchanged, under `v2.4`. This section maps the approved requirements onto the existing plan; it does not itself mark any requirement implemented — implementation proceeds phase-by-phase per §81.16 and is tracked in each phase's own checkpoint report (see the Phase 1/3/4 adoption-gap audit for current status).

### Cross-cutting requirements

- Use the objective hierarchy: epistemic/PIT integrity → forecast quality and calibration → human decision quality relative to the contemporaneous opportunity set → after-cost, risk-aware outcomes → research-cost reduction. Discovery counts, hit rate and raw returns remain diagnostic metrics.
- Preserve historical security outcomes independently of current universe membership. The future market-truth layer must retain corporate actions, total-return methodology, delistings, bankruptcies, mergers, tenders, spin-offs, dividends, splits, ticker changes and share-class changes.
- Freeze decision and evaluation timing: information availability, analysis/decision time, market-session state, earliest realistically executable time, entry/reference price, execution method, liquidity and cost assumptions.
- Add an availability envelope for uncertain public timestamps. Strict historical queries use the latest plausible availability; exploratory estimates are labeled and cannot silently enter strict evaluation.
- Extend provenance to a lineage/dependence graph. Derivative reporting, syndication, management-originated claims, common datasets, common counterparties and circular citations must remain visible; document count is not independent evidence count.
- Allow reverse expectations to be `UNDERIDENTIFIED` and preserve feasible surfaces/ranges, fixed-variable justifications, sensitivity and model disagreement.
- Record methodology trials, failed variants, hidden-set exposure, information that influenced changes, ablations and lockbox retirement. Hidden evaluation is not reusable after it materially influences methodology.
- Record reference-class alternatives, matching methodology, inclusions/exclusions, point-in-time eligibility, sample sizes, selection rationale and sensitivity before using a class to support a conclusion.
- Require scenario-completeness/omitted-risk checks. Bull/base/bear probabilities summing to 100% are not sufficient evidence of completeness.
- Keep V2.1 validation separate from economic attractiveness, survival, relationship economics and valuation/mispricing.

### Phase-local sequencing

| Phase | Additional design work | Why it is deferred |
|---|---|---|
| Phase 1 | Availability uncertainty, evidence lineage and corporate-action-ready interfaces | Foundation only; no investment scoring |
| Phase 3 | Event overlap, session state and contamination flags | Return interpretation becomes load-bearing here |
| Phase 4 | Consensus vintages, model applicability and underidentified expectations | Reverse valuation is implemented here |
| Phase 5 | Causal-edge epistemic strength and validation economics/incentives | Structured research owns semantic evidence assessment |
| Phase 6 | Pre-registered reference-class construction and alternatives | Matching methodology becomes load-bearing here |
| Phase 7 | Research latency, value-of-delay and frozen rejected-idea sampling | Research allocation needs timing and selection-bias controls |
| Phase 8 | Scenario completeness, thesis horizons and duration-aware forecasts | Underwriting defines the future-state comparison |
| Phase 9 | Executable-time conventions, attainable-return assumptions and opportunity-set snapshots | Counterfactuals need a frozen decision context |
| Phase 10 | Common exposures and simple joint stress scenarios | Portfolio risk needs positions and drivers |
| Phase 11 | Market-truth outcomes, factor attribution, rolling walk-forward evaluation, lockboxes, trial-history awareness and regime-warning decision value | Evaluation must measure whether added complexity improves decisions |

### Deferred methodology decisions

The following remain open and must not be filled in by convention: exact materiality thresholds; universal EV-of-Information or valuation formulas; reference-class similarity weights; factor model; scenario count; availability-source confidence rules; exact execution/trading-cost assumptions; LLM/provider choice; research cadence; short-enabled scope beyond the initial long-oriented taxonomy; portfolio-risk thresholds; and the regime-warning formula/families/thresholds. These are tracked as phase-local questions and require the RFC process when they change investment logic.

### Required future evaluation cases

The phase test plans must cover: delisted and corporate-action-adjusted outcomes; after-hours events and next executable prices; uncertain availability; derivative articles versus independent corroboration; underidentified valuations; strong validation with poor economics; unnamed contractual counterparties; reference-class selection sensitivity; contemporaneous winners and losers; sampled rejected ideas; factor-explained returns; slow theses; late research; and crash warnings with false-positive opportunity cost.

---

## 13. `methodology_v2.4` compressed-core architecture (approved 2026-09-23)

The detailed requirements are in `docs/ENGINE_SPEC.md` §82. `methodology_v2.4` was approved by the user on 2026-09-23 (`docs/METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md`) and is the active methodology version, superseding `methodology_v2.2` directly (`methodology_v2.3` was never adopted as an active version). Unlike §11/§12 above, this amendment adds **no new phase and no new implementation obligation of its own** — it is a domain-classification axis, an invariant reconciliation, and a governance vocabulary, not a set of build-order requirements. Its concrete planning implications for this document are §10.5's recommendation and, now shipped, `methodology_versions` persistence itself (§10.2).

### What this amendment changes for planning purposes

- The six-domain classification (`ENGINE_SPEC.md` §82.1) is now the canonical way to describe "where a capability belongs," used in §10.2-10.4 above and in `docs/target_architecture.md` §10. It does not change which phase anything was or will be built in.
- The `SHADOW_ONLY`/`INFORMATIONAL_ONLY`/`DECISION_SUPPORT_ELIGIBLE` influence vocabulary (§82.5) and the MODEL/FEATURE/METHODOLOGY/ARCHITECTURE evolution classification (§82.7) are now available to classify future work — §10.5 used the latter directly to determine that `methodology_versions` persistence needed only ordinary engineering review, not a new Method Change RFC (it has since shipped on that basis), and used it again to determine that Thesis Watch's trigger/materiality gate was METHODOLOGY EVOLUTION requiring one — that RFC has since been drafted and approved (`docs/METHOD_CHANGE_RFC_THESIS_WATCH_TRIGGER_MATERIALITY.md`, 2026-09-23; canonicalized at `docs/ENGINE_SPEC.md` §46.1).
- The anti-Goodhart extension on `VALIDATED_ASYMMETRY` (§82.6) adds no new implementation work; the existing classifier (`forecasts/validated_asymmetry.py`) already satisfies it (`docs/ARCHITECTURE_V2_4_RECONCILIATION.md` §B).

### What this amendment explicitly does not authorize

None of the following is scheduled as a coding task by this amendment — see §10.2/§10.4 above for where each currently sits:

```text
EvidenceSnapshot
AnalysisTask
CognitionAssignment
PerspectiveRecord extensions
CapabilityBaselineSnapshot
BenchmarkProtocol schema
EdgeTrial schema
learned attention allocation
learned human-vs-AI routing
Personal Error modeling
portfolio optimization
```

Opportunity Cost, Thesis Watch, remaining Portfolio Risk methodology, Cross-Company Causal Graph, counterfactual outcome-evaluation methodology, and the regime/crash-warning formula remain exactly as blocked as they were before this amendment — each on its own methodology RFC, unrelated to `methodology_v2.4`'s adoption.
