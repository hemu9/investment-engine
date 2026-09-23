# ARCHITECTURE REVISION RFC V2.4 — COMPRESSED CORE

**Status:** DRAFT — compressed restatement of V2.4 after adversarial review  
**Methodology version:** `methodology_v2.4`  
**Replaces as working RFC:** `ARCHITECTURE_REVISION_RFC_V2_4_AMENDED.md`  
**Supporting history:** retain the longer V2.4 RFC and adversarial review as design-history artifacts  
**Production effect:** None until human approval and canonical-document reconciliation  
**Autonomy boundary:** Decision support only. No autonomous trading. No silent methodology changes.

---

## 0. Why this compressed RFC exists

The longer V2.4 design established the right concepts but accumulated too many overlapping artifacts and repeated rules.

This pass optimizes for:

```text
compression
+ rigid domain boundaries
+ few cross-domain primitives
+ explicit forbidden dependencies
+ easy extension without generic-framework overbuild
```

The objective is **not** fewer capabilities.

The objective is to make the system harder to misimplement.

The architecture should be stable enough that future discoveries normally become:

```text
new producer
new analytical artifact
new evaluation
new methodology version
```

rather than:

```text
new top-level architecture
```

After this document is reconciled with the actual repository and canonicalized, architecture changes should require evidence that a requirement cannot fit the boundaries below.

---

# 1. System purpose

The engine is:

> **A point-in-time human–AI comparative-learning and investment decision-support system that allocates scarce attention, preserves evidence integrity, builds reusable world models, compares reality with market expectations, underwrites payoff and timing, sequences capital relative to alternatives, and learns where human cognition, AI cognition, evidence advantage, and process add incremental value.**

It is not primarily:

```text
a stock scorer
an autonomous trading system
an agent swarm
a human training app
a VALIDATED_ASYMMETRY generator
a portfolio optimizer
```

Those distinctions are architectural.

---

# 2. Definition of edge

Working definition:

> **Edge = a repeatable reason our decisions outperform explicit credible baselines available under comparable information and frontier-AI capability.**

Edge is not established by:

```text
originality
contrarianism
profit
AI confidence
human conviction
model agreement
a famous validator
a high upside estimate
a VALIDATED_ASYMMETRY label
```

A material edge claim needs:

```text
named baseline(s)
prospective or otherwise clearly qualified evaluation
capability context
information/evidence context
repeatability evidence
uncertainty / identifiability state
```

The system recognizes distinct edge hypotheses:

```text
DISCOVERY / ATTENTION
EVIDENCE / INFORMATION
WORLD / CAUSAL MODEL
EXPECTATIONS
TIMING
DECISION / PORTFOLIO
EXECUTION / BEHAVIOR
HUMAN–AI COMPLEMENTARITY
```

Do not combine these into a universal `edge_score`.

---

# 3. Ultimate objective

Conceptually:

\[
\max_{\pi} E[\text{long-run geometric growth of real wealth under policy } \pi]
\]

subject to uncertainty and constraints around:

```text
permanent impairment / ruin
concentration
shared causal exposure
liquidity
financing / dilution
taxes and trading friction where applicable
data quality
model uncertainty
human attention
AI / research cost
information latency
opportunity cost
execution feasibility
```

This objective does **not** authorize a numerical optimizer before inputs can be calibrated.

The engine must not optimize proxy targets such as:

```text
number of ideas
number of labels
number of disagreements
number of human interventions
number of AI-automated tasks
maximum raw upside
maximum naive annualized return
```

---

# 4. Core invariants

These rules apply everywhere unless a canonical methodology RFC explicitly says otherwise.

## I1 — Point-in-time truth

Historical evaluation uses only information that could have been known at the relevant timestamp.

Availability uncertainty remains explicit.

## I2 — Category separation

Keep distinct:

```text
FACT
DERIVED / DETERMINISTIC
INFERENCE
JUDGMENT
DECISION
OUTCOME / EVALUATION
```

A record does not change category because it later proves correct.

## I3 — Cognition is not evidence

Human and AI outputs are perspectives on evidence.

They are never company facts merely because they were insightful, confident, or correct.

## I4 — UNKNOWN is first-class

Missing or unresolved information may remain:

```text
UNKNOWN
CONFLICTED
UNDERIDENTIFIED
NOT_COMPARABLE
NOT_EVALUABLE
```

Do not map these to neutral scores.

## I5 — Immutability

Frozen evidence snapshots, forecasts, perspectives, thesis versions, decisions, and evaluation inputs are not overwritten.

Revisions create new versions.

## I6 — Evidence independence is demonstrated, not counted

Derivative sources, repeated model outputs, or multiple roles held by one counterparty do not create fake corroboration.

## I7 — Downstream objectives cannot contaminate upstream truth

> **Research describes reality. Portfolio logic consumes research.**

Portfolio needs, desired exposure, and position preferences cannot alter evidence or underwriting conclusions.

## I8 — Influence is explicit

Analytical outputs declare:

```text
SHADOW_ONLY
INFORMATIONAL_ONLY
DECISION_SUPPORT_ELIGIBLE
```

There is no autonomous-action state.

## I9 — Methodology is governed

Learning may propose methodology changes.

Only the human-approved RFC process may enact them.

## I10 — Complexity must earn incremental value

Components and the full engine must be removable if they fail to improve decision quality, calibration, information quality, or risk control versus simpler baselines.

## I11 — Outcome does not rewrite reasoning quality

Profit does not prove good reasoning.

Loss does not prove bad reasoning.

## I12 — No autonomous trading

No component executes trades.

---

# 5. Stable domain model

There are **six** top-level domains.

Do not add another top-level domain unless a requirement genuinely cannot fit these.

```text
1. DISCOVERY & ATTENTION
        ↓
2. EVIDENCE & RESEARCH
        ↓
3. MODELS & UNDERWRITING
        ↓
4. DECISION & PORTFOLIO
        ↓
5. OUTCOME & LEARNING
        ↓
6. GOVERNANCE
```

`MODELS & UNDERWRITING` has four stable internal boundaries:

```text
WORLD / CAUSAL MODEL
→ MARKET EXPECTATIONS
→ UNDERWRITING / FORECASTS
→ TEMPORAL OPPORTUNITY
```

These remain separate because they answer different questions, but they do not require four different extension frameworks.

A **Comparative Cognition contract** is cross-cutting across Domains 1–5.

A **Point-in-Time Truth contract** underlies all domains.

---

# 6. Domain responsibilities and forbidden dependencies

| Domain | May consume | Primary outputs | Must not do |
|---|---|---|---|
| Discovery & Attention | point-in-time facts, discovery outputs, current research state; Attention may also consume current portfolio/decision context | candidate refs, attention decisions, analysis tasks | mutate evidence; underwrite merely because a candidate is interesting |
| Evidence & Research | sources, documents, datasets, approved acquisition routes | facts, provenance, evidence lineage, frozen evidence snapshots | consume portfolio preference to alter facts; treat human/AI opinion as evidence |
| World / Causal Model | evidence, reference classes, prior mechanism models | causal structures, mechanism applications, falsifiers, uncertainty | infer market expectations from desired portfolio action |
| Market Expectations | evidence, prices, consensus vintages, valuation models, world-model outputs | implied expectation sets/ranges, identifiability, expectation gaps | assume one price implies one unique future |
| Underwriting / Forecasts | evidence, world model, expectations, reference classes, survival/validation | scenarios, payoff, forecasts, thesis versions, validated-asymmetry state | issue portfolio instructions; optimize label count |
| Temporal Opportunity | thesis/forecasts, catalysts, market state, information latency | catalyst/repricing/realization/entry/invalidation timing assessments | collapse timing into one horizon or naive annualization |
| Decision & Portfolio | all approved upstream analysis, portfolio facts, opportunity set, frictions | human decision, sizing rationale, execution plan/actuals | mutate upstream analysis to justify allocation |
| Outcome & Learning | frozen historical artifacts, outcomes, counterfactuals, benchmark protocols | calibration, attribution, edge findings, methodology proposals | rewrite frozen past outputs; silently promote new methodology |
| Governance | proposals, evaluations, methodology trials | approved/rejected versions and policies | fabricate empirical support |

The table is normative.

---

# 7. Minimal cross-domain primitives

The compressed core deliberately minimizes generic new entities.

Existing domain-specific objects such as `ChangeCandidate`, `ScenarioSet`, `Forecast`, `ThesisVersion`, `PortfolioSnapshot`, `Position`, and existing evidence records remain valid.

Only the following cross-domain contracts are considered foundational additions.

---

## 7.1 EvidenceSnapshot

Purpose:

> Freeze the exact evidence/context available to a task, perspective, thesis, or decision without duplicating the underlying evidence.

Conceptual fields:

```text
evidence_snapshot_id
as_of_time
allowed_evidence_refs[]
allowed_context_refs[]
hidden_refs[]?            # for blind protocols
availability_state
methodology_version
recorded_at
```

This is a manifest/reference object.

It is not another evidence store.

---

## 7.2 AnalysisTask

`AnalysisTask` replaces the overlapping core concepts of `ResearchQuestion` and `CognitionTask`.

Purpose:

> Represent one decision-relevant analytical question or investigation before deciding who/what should perform it.

Conceptual fields:

```text
analysis_task_id
task_type
subject_ref
question_or_objective

decision_linkage?
decision_sensitivity?
deadline?
information_latency?

evidence_snapshot_id
allowed_context_refs[]

estimated_human_cost?
estimated_ai_cost?
estimated_data_cost?

task_definition_version
methodology_version
created_at
```

Examples:

```text
interpret operating change
investigate supplier evidence
construct causal chain
analyze survival
estimate expectations gap
map catalyst
assess entry-window durability
analyze portfolio shared-driver risk
perform postmortem attribution
```

A task is not an answer.

---

## 7.3 CognitionAssignment

Purpose:

> Record who/what was assigned an `AnalysisTask`, under what conditions.

Conceptual fields:

```text
assignment_id
analysis_task_id

executor_type        # HUMAN | AI | DETERMINISTIC | HYBRID
executor_version

assignment_policy
assignment_reason
sampling_role        # EXPLOIT | EXPLORE | CONTROL | OTHER

exposure_mode
capability_baseline_id

task_definition_version
assignment_protocol_version
evaluation_protocol_version

evidence_equivalence_state
tool_equivalence_state

time_budget?
research_budget?
followup_permissions?

started_at
completed_at?
completion_state
censoring_state?

cost_metadata
latency_metadata
```

Possible exposure modes:

```text
BLIND
PARALLEL_BLIND
AI_FIRST
HUMAN_FIRST
FULL_CONTEXT
AUTOMATED_ROUTINE
```

---

## 7.4 PerspectiveRecord

Purpose:

> Store a frozen cognitive output without pretending it is truth.

Conceptual fields:

```text
perspective_id
assignment_id

claims[]
mechanism?
expectations_view?
direction?
magnitude_range?
timing_range?

confidence?
falsifier?
unknowns[]

created_at
frozen_at
influence_state
```

`IndependentView` is **not a separate core storage primitive**.

It is a named protocol/view over human `PerspectiveRecord`s created under qualifying blind assignments.

Likewise, `DifferenceReport` is a derived comparison of frozen perspectives, not foundational truth.

---

## 7.5 CapabilityBaselineSnapshot

Purpose:

> Define what a human/AI/process comparison actually meant at the time.

Conceptual fields:

```text
capability_baseline_id
as_of_time

model_provider?
model_family?
model_version?
tool_access_profile?
retrieval_access_profile?
data_access_profile?
prompt_workflow_version?

human_process_version?
training_protocol_version?
experience_epoch?

cost_profile?
latency_profile?

recorded_at
```

Comparative claims may become stale after material capability changes.

---

## 7.6 BenchmarkProtocol

Purpose:

> Replace vague comparison with explicit prospective baselines.

Conceptual fields:

```text
benchmark_protocol_id
evaluation_scope

baseline_definitions[]
evidence_equivalence_rules
capability_baseline_refs[]

precommitted_metrics[]
comparability_requirements

methodology_version
created_at
```

Possible baseline families:

```text
PASSIVE / FACTOR
SIMPLE PROCESS
AI-ONLY
HUMAN-ONLY BLIND
HUMAN + AI
COMMON EVIDENCE
ENHANCED EVIDENCE
FULL ENGINE
ABLATED ENGINE
```

Not every case uses every baseline.

---

## 7.7 EdgeTrial

Purpose:

> Prevent the learning system from mining hindsight for convincing edge stories.

Conceptual fields:

```text
edge_trial_id
edge_hypothesis
edge_type

preregistered_scope
comparison_group
benchmark_protocol_id

evaluation_metrics[]
case_inclusion_rule
case_exclusion_rule

start_time
end_condition
prior_trial_refs[]

result_state
recorded_at
```

Distinguish:

```text
EXPLORATORY_FINDING
PREREGISTERED_TEST
REPLICATED_FINDING
```

Failed trials remain stored.

---

# 8. Concepts that are intentionally NOT separate core primitives

This is a major compression decision.

## 8.1 `IndependentView`

Derived protocol/view over human blind `PerspectiveRecord`s.

## 8.2 `DifferenceReport`

Derived comparison of frozen perspectives.

## 8.3 `ResearchQuestion`

Represented by `AnalysisTask`.

## 8.4 `CognitionTask`

Represented by `AnalysisTask`.

## 8.5 `ResearchStopAssessment`

Represented as an Attention decision/status plus reason code on the relevant task/research state.

## 8.6 `ResearchBudgetSnapshot`

Persist only if multiple tasks need one shared reusable budget snapshot; otherwise budget metadata belongs on task/assignment/attention decisions.

## 8.7 `AttentionSamplingPolicy`

A methodology/policy configuration, not necessarily a per-case entity.

## 8.8 `DecisionProcessTrace`

Prefer a derived projection over timestamped immutable artifact references.

Persist a trace only if replay cannot be reconstructed reliably or efficiently.

## 8.9 `ExecutionDeviation`

Prefer planned-versus-actual fields on existing decision/execution records.

## 8.10 `ArchitectureGap`

A finding inside `StrategyAdversaryReview`, not a separate domain object.

## 8.11 `EvidenceAdvantageAssessment`

A specialized evaluation artifact if/when needed, not a foundational cross-domain entity.

## 8.12 `NoveltyMaterialityAssessment`

A specialized analysis composed from existing novelty/materiality/expectations concepts, not automatically a new core table.

Compression rule:

> **If a concept can be represented safely as a view, policy, status, or domain-specific artifact, do not promote it to a new cross-domain primitive.**

---

# 9. Discovery and Attention

Discovery and Attention are related but distinct.

## 9.1 Discovery

Discovery asks:

> What may deserve investigation?

Existing producers may include:

```text
change discovery
mispricing discovery
cross-company relationships
reference-class anomalies
regulatory / permit / contract signals
supplier/customer evidence
human observation
AI exploration
second-order beneficiary search
rejection-memory reopening
```

Do not replace existing discovery artifacts with one generic `DiscoverySignal` table unless implementation evidence justifies it.

Instead, Attention may reference any approved discovery artifact.

---

## 9.2 Attention

Attention asks:

> What deserves scarce cognition next?

Attention decisions may include:

```text
IGNORE_FOR_NOW
MACHINE_SCREEN
AI_DEEP_DIVE
HUMAN_BLIND_THINK
PARALLEL_HUMAN_AI
ACQUIRE_DATA
WAIT_FOR_INFORMATION
ESCALATE_RESEARCH
STOP_RESEARCH
```

Attention may create zero or more `AnalysisTask`s.

Attention can consider:

```text
economic materiality
decision sensitivity
resolvability of uncertainty
information latency
deadline / catalyst relation
research cost
current portfolio relevance
opportunity cost of cognition
```

No universal attention score is required.

---

## 9.3 Exploitation versus exploration

Attention changes the dataset it later learns from.

Therefore every evaluable attention decision should be classifiable as:

```text
EXPLOIT
EXPLORE
CONTROL / AUDIT
OTHER
```

`EXPLORE` means controlled research of lower-ranked, rejected, unfamiliar, or weakly covered cases so the engine can estimate what its normal prioritization misses.

This extends the existing missed-opportunity audit.

### Hard boundary

```text
research exploration != capital experimentation
```

An idea may deserve research for learning while still failing the investment hurdle.

Shadow decisions/counterfactuals are sufficient.

---

## 9.4 Research stopping

Research must be allowed to stop because:

```text
remaining uncertainty unlikely to change decision
marginal EV-of-information below cost
answer would arrive too late
thesis already falsified
data unavailable
waiting for exogenous resolution
higher-priority research displaces it
current evidence sufficient for current decision
UNKNOWN
```

Existing EV-of-information / research-timing logic should supply the foundation.

Do not build a duplicate stopping engine.

---

# 10. Comparative Cognition

The system must learn where human, AI, deterministic methods, or combinations add value without assuming permanent ownership of tasks.

## 10.1 Clean comparison

The strongest protocol is:

```text
same AnalysisTask
same EvidenceSnapshot
human blind assignment
AI blind assignment
freeze both PerspectiveRecords
evaluate later
```

Not every live case requires this.

A prospectively sampled subset is sufficient.

---

## 10.2 Comparison qualification

Every comparative result should be classifiable as:

```text
STRICT_COMPARISON
MATCHED_COMPARISON
OBSERVATIONAL_COMPARISON
NOT_COMPARABLE
```

Comparability depends on:

```text
task selection
evidence equivalence
tool access
time/research budget
follow-up permissions
task definition
evaluation protocol
completion / censoring
```

Do not invent a learned task-difficulty score now.

---

## 10.3 Blindness

If one participant sees the other's conclusion before freezing its own perspective, the later perspective is not blind.

It may still be useful.

It must not be mislabeled independent.

---

## 10.4 Production influence

Human or experimental AI perspectives begin:

```text
SHADOW_ONLY
```

Promotion requires evidence and governance.

A future finding that human judgment adds value in a domain does **not** convert human opinion into company evidence.

It only permits approved downstream decision-support influence.

---

## 10.5 Nonstationarity

Comparative findings expire or require revalidation after material changes in:

```text
frontier model capability
tool access
data access
task protocol
human process/training
```

Possible finding status:

```text
VALID
STALE_CAPABILITY_BASELINE
REVALIDATION_REQUIRED
REJECTED
```

---

# 11. Evidence & Research

The existing point-in-time evidence architecture remains authoritative.

Required properties remain:

```text
source provenance
availability envelope
evidence lineage/dependence
primary vs derivative observation
semantic verification
data health
legal/use restrictions
```

Evidence advantage must remain separable from reasoning advantage.

A comparison may eventually ask:

```text
same cognition + common evidence
vs
same cognition + enhanced lawful evidence
```

“Enhanced” must remain lawfully acquired and lawfully usable.

No architecture change is required to create a generic evidence-edge layer.

---

# 12. World / Causal Models

Company research should improve reusable understanding where appropriate.

Existing causal analysis remains company/thesis specific.

Reusable `MechanismModel`s may represent mechanisms such as:

```text
capacity-cycle behavior
procurement bottlenecks
adoption curves
capital-intensity transitions
customer concentration effects
financing-before-catalyst dynamics
```

A mechanism model must preserve:

```text
boundary_conditions[]
applicable_domains[]
supporting_cases[]
counterexamples[]
failed_transfer_cases[]
contradictory_evidence[]
regime_dependencies[]
confidence
unknowns[]
version
```

Applying it to a new company creates a separate application record/view such as:

```text
MechanismApplication
    mechanism_model_ref
    subject_ref
    matched_conditions[]
    violated_conditions[]
    company_specific_evidence[]
    applicability_state
```

Possible applicability:

```text
STRONG_MATCH
PARTIAL_MATCH
WEAK_ANALOGY
NOT_APPLICABLE
UNKNOWN
```

Do not mutate a reusable world model to make a current company fit it.

Reference classes remain separate:

```text
MechanismModel -> why the mechanism may operate
ReferenceClass -> how similar historical cases resolved
```

Disagreement is informative.

---

# 13. Market Expectations

Expectations remain a hard boundary.

Correct business analysis is insufficient if already priced.

The relevant comparison is:

```text
our plausible future states
vs
states the market appears to require / discount
```

Preserve:

```text
consensus vintages
valuation assumptions
implied state/range
identifiability status
alternative expectation surfaces
narrative evidence
uncertainty
```

A price rarely implies one unique future.

Underidentified expectations remain underidentified.

---

# 14. Underwriting / Forecasts

Underwriting answers:

```text
Can the company survive?
Is the evidence real?
What states can occur?
What is the payoff distribution?
What are the tails?
What falsifies the thesis?
```

Existing:

```text
survival / reality
external validation
scenario sets
forecasts
expectation calendar
validated-asymmetry classification
thesis versions
```

remain valid.

`VALIDATED_ASYMMETRY` is:

```text
an underwriting state
```

not:

```text
a discovery goal
an attention quota
a portfolio ranking
an edge metric
```

The engine must be able to improve while producing fewer such labels.

---

# 15. Temporal Opportunity

Do not collapse time into one horizon.

Required clocks:

```text
CATALYST
REPRICING
FUNDAMENTAL REALIZATION
ENTRY-WINDOW
INVALIDATION
INFORMATION LATENCY
```

Initial representations should prefer:

```text
range
bucket
categorical uncertainty
UNKNOWN
```

over unjustified precise hazards.

Timing-aware comparison must not become naive annualization.

Any future capital-productivity estimate must expose:

```text
payoff distribution
timing distribution
timing confidence
entry-window uncertainty
loss path
model uncertainty
reinvestment assumptions
availability of replacement opportunities
```

---

# 16. Decision & Portfolio

The relevant question is:

> **What should the marginal dollar do now relative to the current portfolio, cash, known alternatives, and future optionality?**

The engine may compare paths such as:

```text
hold current position
rotate
wait in cash
take partial exposure
research before acting
delay entry
add after a precommitted signal
```

The human owns the final action and size.

---

## 16.1 OpportunitySetSnapshot

Retain a frozen point-in-time set of known investable alternatives.

Conceptually:

```text
opportunity_set_snapshot_id
as_of_time
portfolio_snapshot_id

candidate_refs[]
current_position_refs[]
cash_state_ref

selection_rule_version
coverage_state
known_exclusions[]
unknown_coverage_risks[]
```

No hindsight insertion of later winners.

---

## 16.2 Switching hurdle

Rotation comparisons should be able to consume:

```text
uncertainty in both theses
taxes where applicable
spread/slippage
liquidity
shared-driver exposure
entry optionality
attention/monitoring burden
```

Do not hard-code an exact hurdle yet.

---

## 16.3 Execution

Prefer extending existing decision/execution records rather than creating a separate generic execution subsystem.

Preserve enough to compare:

```text
planned action / condition / size / falsifier / review date
vs
actual action / time / size
```

This is sufficient to distinguish analytical errors from execution deviations.

---

# 17. Outcome & Counterfactual

Outcome evaluation remains multidimensional.

Do not reduce to PnL.

Evaluate where resolvable:

```text
fundamental resolution
causal mechanism
expectations gap
forecast calibration
catalyst/timing
entry timing
sizing
portfolio substitution
execution
price outcome
opportunity cost
```

---

## 17.1 Stage-wise funnel

Preserve denominators across:

```text
eligible universe
→ discovered
→ attention-selected
→ researched
→ underwritten
→ investable / watch / reject
→ portfolio-selected
→ sized
→ executed
→ managed
→ outcome
```

The purpose is to locate where value was created or destroyed.

Do not create a universal funnel score.

---

## 17.2 Counterfactuals

Where prospectively valid, evaluate:

```text
actual path
do nothing
frozen best-known alternative
delayed entry
partial entry
simpler baseline
AI-only recommendation
human-only recommendation
```

Counterfactuals must use information and executable prices available at the original timestamp.

---

## 17.3 Process replay

Prefer deriving a process trace from immutable timestamped references.

Only persist a dedicated trace if reconstruction is unreliable or operationally expensive.

The architecture must nevertheless be able to replay:

```text
discovery
→ attention
→ tasks
→ perspectives
→ new evidence
→ thesis updates
→ temporal assessment
→ portfolio comparison
→ decision
→ execution
```

without rewriting history.

---

# 18. Learning & Edge Attribution

Learning has four distinct jobs:

```text
CALIBRATION
ERROR MODELING
COMPARATIVE COGNITION
EDGE ATTRIBUTION
```

Keep them separate.

---

## 18.1 Edge attribution is often underidentified

Required attribution identifiability:

```text
IDENTIFIED
PARTIALLY_IDENTIFIED
UNDERIDENTIFIED
NOT_EVALUABLE
```

Possible contribution categories:

```text
DISCOVERY
EVIDENCE
CAUSAL_REASONING
EXPECTATIONS
VALUATION / PAYOFF
TIMING
SIZING / PORTFOLIO
EXECUTION
EXOGENOUS LUCK
UNATTRIBUTED
```

Do not force percentage credit assignment.

> **A return rarely uniquely identifies its source of edge.**

---

## 18.2 Censoring and unresolved cases

Preserve:

```text
resolution_state
evaluation_horizon
still_open
censored_at?
censoring_reason?
```

Do not score unresolved cases as failures.

Do not silently remove them from denominators.

---

## 18.3 Full engine versus simple baseline

The engine itself must periodically compete with a strong simple AI-native workflow such as:

```text
frontier AI
+ common/primary evidence access
+ transparent research template
+ simple portfolio discipline
```

Compare multiple dimensions rather than one score:

```text
discovery quality
calibration
decision quality
missed opportunities
risk / permanent-loss avoidance
research cost
human time
latency
economic value where measurable
```

If the full engine does not justify its complexity, simplify it.

---

## 18.4 Three learning outputs

Learning findings should be classified into:

```text
WORLD LEARNING
what changed in our understanding of mechanisms / reference classes

ENGINE LEARNING
which discovery, evidence, model, attention, or decision components add value

HUMAN LEARNING
where human cognition adds, destroys, or fails to add incremental value
relative to comparable baselines
```

These are conceptual categories, not necessarily separate databases.

---

# 19. Comparative / edge evaluation safeguards

Every material edge claim should answer:

```text
What baseline?
What evidence set?
What capability version?
How were cases/tasks selected?
Were conditions comparable?
What outcomes remain unresolved?
What alternative explanations fit?
Is the result exploratory, preregistered, or replicated?
```

If these cannot be answered, confidence in the edge claim must be reduced.

---

# 20. Extensibility contract

Future features should normally enter as one of:

```text
new discovery producer
new evidence source / extractor
new AnalysisTask type
new executor for CognitionAssignment
new domain-specific analytical artifact
new MechanismModel
new benchmark protocol
new EdgeTrial
new evaluation
new methodology version
```

They should **not** require:

```text
new top-level plane
generic plugin framework
generic event bus
new truth category
cross-layer mutation
```

unless the current boundaries genuinely cannot express the requirement.

---

# 21. Core extension envelope

Domain-specific analytical artifacts should expose the smallest useful common metadata:

```text
artifact_id
schema_version

subject_ref
methodology_version
producer_type
producer_version

as_of_time
recorded_at

input_refs[]
evidence_snapshot_id?      # where applicable

uncertainty_state
unknowns[]

influence_state
supersedes_ref?            # version lineage, not destructive overwrite
```

Do **not** force every domain artifact into a generic JSON payload.

Strong typing remains preferred.

---

# 22. Governance / promotion rules

## 22.1 Production influence

New models, human judgment channels, task routers, attention policies, and edge claims begin in:

```text
SHADOW_ONLY
```

or:

```text
INFORMATIONAL_ONLY
```

Promotion to:

```text
DECISION_SUPPORT_ELIGIBLE
```

requires:

```text
defined baseline
prospective or appropriately qualified evaluation
failure analysis
complexity comparison
human approval
```

---

## 22.2 Edge claims can decay

Material changes in:

```text
AI model/tool capability
data access
task protocol
market structure
human process
```

can move findings to:

```text
STALE_CAPABILITY_BASELINE
REVALIDATION_REQUIRED
```

---

## 22.3 Architecture change threshold

After V2.4 is canonical:

> **Do not change the top-level architecture merely because a new useful feature is discovered.**

An architecture RFC is warranted only if:

1. the requirement cannot be represented cleanly through existing domains/extensions; or
2. representing it would violate a core invariant.

Everything else is model, feature, or methodology evolution.

---

# 23. First-class now

Canonical docs should represent now:

```text
six-domain architecture
four internal research-model boundaries
point-in-time and category invariants
AnalysisTask
CognitionAssignment
PerspectiveRecord
EvidenceSnapshot
CapabilityBaselineSnapshot
BenchmarkProtocol
Attention exploitation/exploration
research stopping
MechanismModel transfer safeguards
OpportunitySetSnapshot
stage-wise funnel denominators
edge-attribution identifiability
EdgeTrial
full-engine simple-baseline comparison
```

These are structural contracts, not instructions to implement all code immediately.

---

# 24. Explicitly deferred

Do not finalize yet:

```text
universal attention formula
universal edge score
exact exploration percentage
learned attention allocator
learned human-vs-AI router
Personal Error predictive model
task-difficulty model
exact value of human time
exact PnL contribution percentages
full world-model ontology
precise entry-window hazards
precise value-of-waiting formula
opportunity-arrival-rate model
learned capital allocator
portfolio optimizer
automatic automation threshold
```

These require prospective data.

---

# 25. Existing engine mapping

Preserve implemented work.

| Existing concept | Compressed-core home |
|---|---|
| Point-in-time source/evidence system | Evidence & Research |
| Change Discovery | Discovery producer |
| Repricing | Market/Temporal input |
| Reverse expectations | Market Expectations |
| Causal Analyst | World/Causal Model |
| Reference classes | World/Underwriting outside view |
| External validation | Underwriting evidence/reality |
| Survival assessment | Underwriting |
| Research timing / EV-of-information | Attention |
| ScenarioSet / Forecast | Underwriting / Forecasts |
| Expectation Calendar | Forecast resolution / Temporal |
| Validated Asymmetry | Underwriting classification only |
| ThesisVersion | Underwriting frozen synthesis |
| PortfolioSnapshot / Position | Decision & Portfolio facts |
| Decision Discipline | Decision |
| Counterfactual ledger | Outcome & Counterfactual |
| Outcome evaluation / postmortem | Outcome & Learning |
| Methodology RFC / trials | Governance |
| Missed-opportunity audit | Attention exploration + Learning |

Do not rebuild an existing object merely because this RFC uses a different conceptual label.

---

# 26. Minimal acceptance tests for the architecture

The canonical design is not ready unless it can enforce or later test the following.

## Truth / contamination

```text
human hypothesis cannot become company evidence
AI agreement cannot become independent evidence
portfolio preference cannot mutate research
frozen artifacts are not overwritten
UNKNOWN is preserved
```

## Attention

```text
a candidate can receive no further research
exploration cases can be selected prospectively
research exploration need not deploy capital
research can stop
```

## Comparative cognition

```text
blindness exposure is recorded
task assignment provenance is recorded
comparison can be NOT_COMPARABLE
task/evaluation protocol versions are frozen
unresolved cases remain visible
```

## World models

```text
mechanism transfer can fail
failed transfer does not rewrite historical model
counterexamples remain visible
```

## Decision

```text
opportunity set is frozen at decision time
later winners cannot be inserted
upstream analysis cannot be rewritten for sizing
```

## Learning

```text
profit does not automatically validate reasoning
edge attribution can be UNDERIDENTIFIED
failed EdgeTrials remain stored
stale capability baselines can invalidate old conclusions
full engine can be compared with a simpler workflow
```

## Validated asymmetry

```text
fewer VALIDATED_ASYMMETRY labels can be an improvement
label count is never the optimization target
```

---

# 27. Anti-overengineering rules

1. **Prefer existing domain objects over new cross-domain entities.**
2. **Prefer views/projections over persisted artifacts when no independent lifecycle exists.**
3. **Prefer categorical uncertainty before precise probabilities.**
4. **Prefer deterministic/simple baselines before learned allocation.**
5. **Prefer shadow evaluation before production influence.**
6. **Do not build runtime plugin infrastructure for conceptual extensibility.**
7. **Do not create one score when several distinct measurements matter.**
8. **Do not add a module merely to encode a recent regret.**
9. **Do not solve a future data problem before the prospective dataset exists.**
10. **If two concepts differ only by workflow wording, attempt to share one primitive.**

---

# 28. Architecture freeze statement

Once this compressed V2.4 is reconciled against the repository and approved:

```text
architecture is frozen by default
```

Future discoveries should first be classified as:

```text
MODEL EVOLUTION
better method for an existing question

FEATURE EVOLUTION
new producer / task / artifact / evaluation inside current domains

METHODOLOGY EVOLUTION
changes how an existing decision is made; requires RFC

ARCHITECTURE EVOLUTION
cannot fit without violating boundaries/invariants; rare
```

The burden of proof is on **ARCHITECTURE EVOLUTION**.

---

# 29. End-state loop

The entire engine can be reduced to:

```text
OBSERVE
  ↓
DISCOVER
  ↓
ALLOCATE ATTENTION
  ↓
FREEZE EVIDENCE / TASK CONTEXT
  ↓
GENERATE / COMPARE PERSPECTIVES WHERE USEFUL
  ↓
MODEL WORLD / CAUSAL MECHANISM
  ↓
MODEL MARKET EXPECTATIONS
  ↓
UNDERWRITE PAYOFF + SURVIVAL + TAILS
  ↓
MODEL TEMPORAL OPPORTUNITY
  ↓
COMPARE PORTFOLIO PATHS
  ↓
HUMAN DECISION + EXECUTION
  ↓
OBSERVE OUTCOME
  ↓
RUN COUNTERFACTUAL + ATTRIBUTION
  ↓
LEARN:
    WORLD
    ENGINE
    HUMAN
  ↓
CHANGE METHODOLOGY ONLY THROUGH GOVERNANCE
```

The durable asset is the point-in-time dataset connecting:

```text
what was noticed
what received attention
what evidence was available
what task was asked
who/what reasoned about it
what each perspective believed
what model of the world was active
what the market was believed to expect
what payoff/timing was underwritten
what alternatives existed
what decision was made
what actually happened
what can and cannot be attributed
```

The engine should automate whatever no longer benefits from scarce human cognition **only when measured evidence supports doing so**.

It should preserve human involvement where independent incremental value is demonstrated.

And when the evidence cannot determine where edge came from, it should say so.
