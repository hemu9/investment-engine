# Automated Investment Research & Decision Engine
## Consolidated V2.4 Implementation Specification (Adversarial Design Addendum + Compressed-Core Architecture Addendum Approved)

**Status:** Target architecture  
**Purpose:** Claude Code implementation specification  
**Primary objective:** Build a continuously improving, point-in-time investment research and decision-support system for U.S.-listed equities.

**V2.1 methodology amendment:** Adds the Survival / Reality Gate, External Validation Assessment, and Validated-Asymmetry Classification. This amendment is explicitly user-authorized and must be treated as binding methodology, not an optional implementation heuristic. It remains fully in force under V2.2 (unchanged, unweakened — see below).

**V2.2 methodology status:** `methodology_v2.2` was approved by the user on 2026-09-17 (`docs/METHOD_CHANGE_RFC_V2.2_ADVERSARIAL_DESIGN.md`), superseding `methodology_v2.1`. The adversarial design review's controls (§81) became binding methodology at that time, not a discussion draft, and remain binding, unchanged and unweakened, under `methodology_v2.4` (below). Approval was a methodology-status change, not an implementation-completeness claim: which §81 controls are actually built, versus still pending, is tracked per phase (see each phase's checkpoint report, e.g. `docs/PHASE_4_CHECKPOINT.md`, and the Phase 1/3/4 adoption-gap audit performed alongside this approval) — a control being "active" methodology does not mean it is yet implemented. Phase-local methodology choices §81 explicitly defers (exact factor models, statistical corrections, cost schedules, valuation models, crash-warning formulas) remain undecided and are not resolved by that approval.

**V2.4 methodology status:** `methodology_v2.4` is the active methodology version, approved by the user on 2026-09-23 (`docs/METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md`), superseding `methodology_v2.2` directly — `methodology_v2.3` was never adopted as an active version (see §64). This addendum (§82) canonicalizes a six-domain architectural classification axis, a formally defined influence vocabulary, and a small number of genuinely new or extended cross-cutting invariants; every `v2.1`/`v2.2` requirement remains fully in force, unchanged. As with `v2.2`, approval is a methodology-status change, not an implementation-completeness claim: §82 authorizes none of the compressed-core design's seven deferred primitives (`EvidenceSnapshot`, `AnalysisTask`, `CognitionAssignment`, `PerspectiveRecord` extensions, `CapabilityBaselineSnapshot`, `BenchmarkProtocol` schema, `EdgeTrial` schema) or any other item listed in §82.10, and does not renumber or reorder any existing phase, checkpoint, or component.

**Temporal naming note:** Older schemas in this specification use `available_at` as a shorthand. The canonical Phase 1 field vocabulary is defined in `docs/data_model.md` §2: `source_published_at`, `publicly_available_at` (or its uncertainty envelope), `ingested_at`, `recorded_at`, and the two supersession fields. The detailed data model governs where the shorthand is ambiguous.

---

# 0. Mission

Build a system that answers:

> **What is materially changing, what is materially mispriced, why might the market be wrong, what would have to happen for us to be right or wrong, how much is already priced in, what independent external evidence validates the thesis, which parties have a meaningful economic stake of their own in the outcome, what information should we obtain next, and how should new evidence change an existing decision?**

The system should improve because it accumulates:

- better point-in-time data;
- better causal representations;
- better reference classes;
- better forecasts;
- better evaluations;
- better human corrections;
- better understanding of previous errors;
- better understanding of portfolio-wide shared assumptions.

The long-term proprietary asset is not the model.

It is the accumulated investment process and dataset.

---

# 1. What this system is

This is:

- an information-processing system;
- a change-detection system;
- a mispricing-discovery system;
- a causal reasoning system;
- an expectations-reconstruction system;
- a forecasting system;
- a research-prioritization system;
- a decision journal;
- a portfolio-risk model;
- an evaluation and learning system.

It is NOT:

- an autonomous trading bot;
- a collection of agents voting on stocks;
- a stock-picking chatbot;
- a price-dip scanner;
- an LLM wrapper around financial APIs;
- a backtest optimized to historical winners;
- a mechanism for automating the user's existing biases.

---

# 2. Fundamental architecture rule

The system must separate:

```text
DATA
↓
DETERMINISTIC TRANSFORMS
↓
EVIDENCE
↓
MODEL INFERENCE
↓
HUMAN JUDGMENT
↓
FUTURE OUTCOME
```

These categories must never silently collapse into one another.

In particular:

```text
HUMAN BELIEF ≠ GROUND TRUTH

MODEL BELIEF ≠ GROUND TRUTH

STOCK RETURN ≠ THESIS CORRECTNESS

CONSENSUS ≠ MARKET EXPECTATIONS

OPEN-SOURCE OUTPUT ≠ TRUSTED DATA

LLM CONFIDENCE ≠ EVIDENCE QUALITY
```

---

# 3. Core design principles

## 3.1 Point-in-time correctness

Every system component must answer:

> What could an investor actually have known at this timestamp?

Important records therefore require:

```text
effective_at
source_published_at
publicly_available_at or an availability envelope
ingested_at
recorded_at
superseded_publicly_at
superseded_in_system_at
```

Historical evaluation must not access future:

- filings;
- restatements;
- consensus;
- prices;
- universe membership;
- guidance;
- transcripts;
- analyst revisions;
- corporate actions;
- economic releases.

Look-ahead leakage is considered a critical system defect.

---

## 3.2 Facts, calculations and interpretations remain separate

### Fact

```text
Funded backlog = $420 million.
```

Must have source provenance.

### Calculation

```text
Funded backlog increased 46.3% YoY.
```

Must be deterministic and reproducible.

### Interpretation

```text
The increase may imply an acceleration in demand.
```

Must explicitly be marked as inference.

The database must preserve these categories.

---

## 3.3 UNKNOWN is legitimate output

Supported states must include:

```text
UNKNOWN
INSUFFICIENT_EVIDENCE
NOT_COMPARABLE
CONFLICTING_EVIDENCE
DATA_UNHEALTHY
NEEDS_RESEARCH
NEEDS_REPRICING
UNDERIDENTIFIED
NOT_EVALUABLE
```

`UNDERIDENTIFIED` (already implemented, e.g. `IdentifiabilityStatus.UNDERIDENTIFIED`) and `NOT_EVALUABLE` (§82.9) are added to this list under `methodology_v2.4` as a vocabulary completion — both were already required in substance by this rule; neither is a new kind of allowed non-answer.

The system must never invent missing values merely to complete a workflow.

---

## 3.4 Disagreement is information

Do not force artificial agreement.

Preserve disagreement between:

- human and model;
- model and deterministic calculation;
- different models;
- company-specific reasoning and historical base rates;
- market prices and analyst consensus;
- different data providers.

A disagreement should become an inspectable system object.

---

## 3.5 Complexity must justify itself

Every sophisticated component must compete against a simpler alternative.

If:

```text
simple system ≈ complex system
```

prefer the simpler system.

Agent count, code size and architectural sophistication are not measures of investment quality.

---

# 4. Top-level workflows

The system now has FOUR major investment workflows.

---

# A. Change Discovery Engine

Purpose:

Identify material new operational, financial, competitive, regulatory or business-state changes across the investable universe.

Primary question:

> What changed?

Price is NOT used as the discovery trigger.

---

# B. State / Expectations Mispricing Engine

Purpose:

Identify opportunities where no fresh operational change is required.

Primary question:

> Is the current price embedding an implausible or excessively pessimistic/optimistic future state?

Possible sources:

- extreme implied assumptions;
- forced selling;
- spin-offs;
- complexity;
- temporary liquidity dislocations;
- misunderstood durability;
- misunderstood normalized margins;
- capital structure changes;
- asset-value discrepancies.

This workflow is deliberately separate from Change Discovery.

It prevents:

```text
"stock declined"
```

from contaminating:

```text
"business materially changed"
```

while still allowing price-driven opportunities to exist.

---

# C. Thesis & Valuation Trigger Watch

Purpose:

Monitor existing:

- holdings;
- watchlist companies;
- promoted discoveries;
- researched opportunities.

Primary question:

> Has new information invalidated, strengthened or materially changed our previous underwriting?

---

# D. Portfolio / Shared-Assumption Risk Engine

Purpose:

Identify when multiple positions depend on the same underlying causal assumption.

Primary question:

> What hidden portfolio bet are we actually making?

Examples:

```text
AI_CAPEX_GROWTH
CLOUD_CONSUMPTION
ENTERPRISE_SOFTWARE_SPEND
INTEREST_RATE_SENSITIVITY
GRID_CAPEX
BIOTECH_REGULATORY
CONSUMER_CREDIT
CHINA_DEMAND
SEMICONDUCTOR_CYCLE
```

---

# 5. Cross-cutting systems

The four workflows share:

```text
POINT-IN-TIME DATA PLATFORM
EVIDENCE / PROVENANCE LAYER
EVIDENCE LINEAGE / DEPENDENCE GRAPH
CAUSAL GRAPH
REFERENCE CLASS LIBRARY
FORECAST LEDGER
EXPECTATION CALENDAR
DECISION JOURNAL
OUTCOME EVALUATION
MARKET-TRUTH / SECURITY OUTCOME LAYER
JUDGMENT DATASET
EXPERIMENT / METHODOLOGY-TRIAL LEDGER
SURVIVAL / REALITY GATE
EXTERNAL VALIDATION EVIDENCE
VALIDATED-ASYMMETRY CLASSIFICATION
SYSTEM BENCHMARKS
MODEL EVALUATION
DATA HEALTH
SECURITY
```

`EVIDENCE LINEAGE / DEPENDENCE GRAPH`, `MARKET-TRUTH / SECURITY OUTCOME LAYER`, and `EXPERIMENT / METHODOLOGY-TRIAL LEDGER` are part of the approved V2.2 addendum (§81, `methodology_v2.2`) — they are active methodology requirements, but as of this approval none of them is yet implemented (see the Phase 1/3/4 adoption-gap audit); they are listed here for architectural completeness, not as a claim of current implementation coverage. `SURVIVAL / REALITY GATE`, `EXTERNAL VALIDATION EVIDENCE`, and `VALIDATED-ASYMMETRY CLASSIFICATION` were already active under `methodology_v2.1` and remain active, unchanged, under `methodology_v2.2` and `methodology_v2.4` (§82).

---

# 6. Canonical Change Discovery workflow

```text
UNIVERSE SNAPSHOT
↓
POINT-IN-TIME DATA INGESTION
↓
STRUCTURED FACT EXTRACTION
↓
COMPANY STATE HISTORY
↓
PRIOR / CURRENT DELTA
↓
COMPARABILITY CHECK
↓
MATERIALITY
↓
IMMEDIATE REPRICING
↓
RESEARCH PRIORITY
↓
EXPECTED VALUE OF INFORMATION
↓
SPECIALIST ROUTING
↓
CAUSAL RESEARCH
↓
REFERENCE CLASS / BASE RATE
↓
FINANCIAL TRANSMISSION
↓
REVERSE-IMPLIED EXPECTATIONS
↓
ADVERSARIAL CHALLENGE
↓
SCENARIOS
↓
FORECASTS
↓
VALUATION / EXPECTED VALUE
↓
PORTFOLIO OVERLAP
↓
HUMAN DECISION
↓
FROZEN SNAPSHOT
↓
OUTCOME EVALUATION
↓
POSTMORTEM
↓
JUDGMENT DATASET
```

---

# 7. Canonical Expectations Mispricing workflow

```text
UNIVERSE
↓
VALUATION / PRICE STATE
↓
REVERSE-IMPLIED EXPECTATIONS
↓
HISTORICAL NORMALIZATION
↓
REFERENCE CLASS
↓
SEARCH FOR EXPLANATION
↓
VERIFY FUNDAMENTALS
↓
DISTINGUISH:
REAL DETERIORATION
vs
TEMPORARY DISLOCATION
↓
CAUSAL UNDERWRITING
↓
CATALYST REQUIREMENT?
↓
SCENARIOS
↓
DECISION
```

The engine must NOT assume a low multiple means undervaluation.

---

# 8. Investable universe

Maintain dated `UniverseSnapshot`.

Minimum fields:

```text
security_id
company_id
ticker
company_name
CIK
exchange
security_type
market_cap
liquidity
country
sector
industry
is_active
snapshot_date
```

Use stable internal IDs.

Support:

- ticker changes;
- mergers;
- delistings;
- symbol reuse;
- spin-offs;
- multiple share classes.

Historical testing must use historical membership.

---

# 9. Evidence hierarchy

Preferred order:

1. regulatory filings;
2. company earnings releases;
3. government/regulatory databases;
4. official contracts, clinical registries, permits, awards;
5. company transcripts;
6. reputable secondary reporting;
7. analyst research where legally available;
8. community/social sources as leads only.

Every factual claim must preserve:

```text
source_id
source_type
source_date
source_published_at
publicly_available_at or an availability envelope
document_location
```

## 9.1 External validation is evidence, not a prestige score

The system must explicitly distinguish **independent validation with economic or reputational exposure** from generic institutional presence.

Examples of weak evidence by itself:

```text
passive index ownership
generic institutional ownership
a famous fund name with no known diligence depth
an underwriter/auditor name alone
a historical VC backer that has substantially exited
management claims that a prestigious counterparty is interested
```

Potentially stronger evidence, subject to source verification and context:

```text
meaningful current specialist-VC ownership
board involvement by a domain-relevant investor
recent insider or strategic-investor capital at an economically meaningful size
credible third-party technical validation
customer pilot with disclosed scope
commercial deployment
material signed revenue contract
non-cancellable / take-or-pay customer commitment
multiple independent sophisticated customers committing capital
```

The engine must never convert a prestigious name into a strong validation conclusion without storing the underlying evidence.

For each validator relationship preserve, where knowable:

```text
validator_id
validator_type
domain_relevance
relationship_type
relationship_start
relationship_end
current_status
diligence_depth
economic_exposure
reputational_exposure
recency
source_ids
independence_group
confidence
```

Correlated evidence must be de-duplicated. One counterparty acting as investor + customer + board observer is not three independent validators.

An undisclosed/unnamed counterparty may still provide strong **economic validation** when contractual terms are source-grounded (for example, material committed revenue, deposits, minimum purchases or take-or-pay economics). In that case:

```text
validator_id = UNKNOWN / UNDISCLOSED
identity_prestige_credit = NONE
contract_economic_evidence = assessed from disclosed terms
```

The system must not infer a famous counterparty identity merely from deal size, industry clues or management hints. If identity is later disclosed, record a new point-in-time relationship/version; do not retroactively give historical runs information that was unavailable then.

Validation evidence is point-in-time. Historical runs may use only relationships and commitments known at that timestamp.

---

# 10. External component trust policy

All external libraries are UNTRUSTED dependencies.

Examples:

- EdgarTools;
- OpenBB;
- FinRobot;
- Qlib;
- TradingAgents;
- FinMem;
- LEAN;
- any future package.

External code may provide:

- retrieval;
- parsing;
- normalized APIs;
- deterministic mathematics;
- workflow plumbing;
- backtesting utilities.

It may NOT silently define:

- what constitutes material change;
- expectations gaps;
- ranking methodology;
- portfolio decisions;
- investment attractiveness;
- thesis validity.

---

# 11. External component architecture

All external systems sit behind OUR interfaces.

Example:

```text
OUR METHODOLOGY
      ↓
OUR CONTRACT
      ↓
OUR ACCEPTANCE TESTS
      ↓
PROVIDER ADAPTER
      ↓
OSS LIBRARY / PAID DATA / INTERNAL IMPLEMENTATION
```

Never:

```text
OSS library
↓
investment methodology
```

---

# 12. Open-source admission procedure

Before an external component enters a material workflow, Claude Code must evaluate:

```text
correctness
test coverage
maintenance
point-in-time behavior
error handling
licensing
API stability
dependency risk
historical leakage
data provenance
silent fallback behavior
performance
```

Classify:

```text
USE
WRAP
EXTRACT_SELECTED_COMPONENT
REIMPLEMENT
REJECT
```

---

# 13. Shadow mode

Material external replacements must initially run in parallel.

```text
CURRENT IMPLEMENTATION ─────┐
                            ├→ COMPARISON
CANDIDATE IMPLEMENTATION ───┘
```

Track:

```text
disagreement_rate
missingness
error_rate
historical_leakage
latency
provider_disagreement
false_change_rate
```

Only promote after passing predefined acceptance criteria.

---

# 14. External component acceptance reports

Claude should reduce review burden to something like:

```text
COMPONENT
EdgarTools

PURPOSE
SEC/XBRL parsing

TESTS
72

PASS
69

FAILURES
3

FAILURE TYPES
custom taxonomy
amendment precedence
missing segment definition

RISK
MEDIUM

PROPOSED USE
document retrieval + base parsing

DO NOT USE FOR
temporal truth / restatement precedence

DECISION
WRAP
```

The user should not need to manually audit entire repositories.

---

# 15. Data health system

Point-in-time correctness is useless if ingestion silently failed.

Every run has:

```text
DATA_HEALTH:
GOOD
DEGRADED
INVALID
```

Check:

```text
source_freshness
expected_document_arrival
provider_error_rate
missingness
schema_drift
provider_disagreement
price_data_completeness
universe_completeness
```

If:

```text
DATA_HEALTH = INVALID
```

normal-confidence investment output must stop.

No silent degradation.

---

# 16. Hostile-input security

External content is data, not instruction.

Documents may contain malicious or irrelevant instructions.

Therefore:

### Extraction agents:

- cannot trade;
- cannot modify methodology;
- cannot modify long-term memory directly;
- cannot access sensitive tools unnecessarily.

Raw documents enter:

```text
SANDBOXED EXTRACTION
↓
VALIDATED STRUCTURED FACTS
↓
TRUSTED RESEARCH LAYER
```

Never directly:

```text
WEBPAGE/PDF
↓
FULLY PRIVILEGED AGENT
```

Agent-generated instructions found inside external documents must be ignored.

---

# 17. Company state model

Build historical company state across:

```text
revenue
gross_margin
operating_margin
FCF
orders
bookings
backlog
capacity
utilization
customers
retention
pricing
product_mix
guidance
cash
debt
share_count
capital_spending
clinical_milestones
regulatory_status
```

Not every metric applies to every company.

Support metric-specific definitions.

---

# 18. Change families

Examples:

```text
DEMAND
ORDERS
BACKLOG
BOOKINGS
CUSTOMER_ADOPTION
CUSTOMER_CHURN
PRICING
CAPACITY
UTILIZATION
PRODUCTION
SUPPLY_CONSTRAINT
MARGIN
UNIT_ECONOMICS
REVENUE_MIX
GUIDANCE
CONTRACT
QUALIFICATION
REGULATORY
CLINICAL
CAPITAL_ALLOCATION
FINANCING
BALANCE_SHEET
MANAGEMENT
COMPETITIVE_POSITION
DISTRIBUTION
PRODUCT_LAUNCH
AI_PRODUCTIVITY
SCARCITY
OTHER
```

Normalize methodology, not domain facts.

---

# 19. Comparable baseline requirement

Every promoted change requires:

```text
CURRENT STATE
versus
COMPARABLE PRIOR STATE
```

Preferred history:

```text
4–8 comparable quarters
```

If definitions changed:

```text
normalize
or
NOT_COMPARABLE
```

No fake comparison.

---

# 20. ChangeCandidate schema

```python
ChangeCandidate:
    candidate_id
    company_id
    security_id

    detected_at
    event_time
    publicly_available_at

    change_family
    change_summary

    current_state
    prior_state
    historical_baselines

    comparability_status

    magnitude
    direction
    persistence_hypothesis
    novelty

    primary_source_ids
    secondary_source_ids

    evidence_quality
    materiality_status

    data_health_status

    repricing_status

    status
    rejection_reason

    methodology_version
    run_id
```

---

# 21. Materiality gate

Evaluate separately:

```text
MAGNITUDE
PERSISTENCE
FINANCIAL_TRANSMISSION
EVIDENCE QUALITY
NOVELTY
```

Do not let:

```text
large percentage change
```

automatically mean:

```text
material investment change
```

---

# 22. Immediate repricing gate

Run BEFORE expensive research.

Capture:

```text
prior_close
event_day_return
1d_return
5d_return

market_excess_return
sector_excess_return

pre_event_valuation
post_event_valuation

pre_event_consensus
post_event_consensus
```

Classify:

```text
UNPRICED
PARTIAL
HEAVY
EXTREME
UNKNOWN
```

Large market response increases the burden of proof.

It does not automatically reject an opportunity.

---

# 23. Long-term rerating context

Review:

```text
6m
1y
3y
5y
```

alongside:

```text
historical valuation
estimate revisions
fundamental growth
major thesis changes
```

Do not call a stock:

```text
cheap
```

merely because it fell.

Do not reject a stock merely because it rose.

---

# 24. Reverse-implied expectations

This becomes a major subsystem.

Do NOT rely primarily on an LLM to answer:

> What is priced in?

Where possible, solve numerically.

Possible methods:

```text
reverse DCF
reverse revenue growth
reverse terminal margin
reverse TAM penetration
reverse capacity utilization
reverse clinical probability
reverse subscriber/ARPU assumptions
reverse commodity-price assumption
```

Example:

```text
CURRENT PRICE
↓
VALUATION MODEL
↓
SOLVE FOR IMPLIED:
growth
margin
terminal economics
```

Store:

```text
implied_expectation
model
assumptions
sensitivity
uncertainty
```

The Expectations Analyst then interprets the numerical output.

The LLM does not invent the expectation.

---

# 25. ExpectationsGap object

```python
ExpectationsGap:
    company_id
    as_of_time

    market_price

    implied_revenue_growth
    implied_margin
    implied_terminal_growth
    other_implied_variables

    consensus_forecast
    internal_base_case

    implied_vs_consensus
    implied_vs_internal

    sensitivity_ranges

    evidence
    uncertainty

    gap_status
```

## 25.1 Implied-versus-underwritten comparison: current contract (incorporated 2026-10-24 UTC)

**Status.** Incorporated at the owner's explicit request of 2026-10-24 UTC (2026-10-23 America/Los_Angeles), solely to state decisions the owner had already approved. It adds no methodology. The authorities, by approval date:
- **2026-10-22:** the accounting contract, approved in part ([accounting RFC §20](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#20-owner-decision-2026-10-22)), and R-6 Alternative 1 ([accounting RFC §21](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#21-owner-decision-on-r-6-2026-10-22));
- **2026-10-23:** the comparison share denominator, approved in part ([share-denominator RFC §9](METHOD_CHANGE_RFC_Q2_SHARE_DENOMINATOR.md#9-owner-decision-2026-10-23-utc-bounded-documentation-only)), and the narrow valuation-time contract NC-E ([valuation-time RFC §10](METHOD_CHANGE_RFC_COMPARISON_VALUATION_TIME.md#10-owner-decision-2026-10-23-utc-bounded-documentation-only));
- **2026-10-28:** IS-14 financial scope: C-U, C-D, C-R and bounded O1 ([IS-14 brief §6](COMPARISON_IS14_FINANCIAL_SCOPE_DECISION_BRIEF.md#6-owner-decision-2026-10-28-utc-bounded)), approved as bounded methodology and incorporated here at the owner's request; no methodology is added (`docs/IMPLEMENTATION_PLAN.md` §10.19).
- **2026-10-28:** CP-1, AC-15 option B3 with S-1a, U-1 and U-2 option X1 ([forecast-assumptions brief §8](COMPARISON_FORECAST_ASSUMPTIONS_DECISION_BRIEF.md#8-owner-decision-2026-10-28-utc-bounded)), approved as bounded methodology, and incorporated here the same day at the owner's request, adding no methodology (`docs/IMPLEMENTATION_PLAN.md` §10.18).
- **2026-10-26:** AC-14, the accounting scope of IS-1 to IS-8 for comparisons, approved as bounded methodology ([accounting-scope brief §5 Part 1, as limited by §6](COMPARISON_ACCOUNTING_SCOPE_DECISION_BRIEF.md#6-owner-decision-2026-10-26-utc-bounded)). It was incorporated here on 2026-10-27 UTC at the owner's request, which adds no methodology (`docs/IMPLEMENTATION_PLAN.md` §10.17).
- **2026-10-24 and 2026-10-25:** the QD-5 scale-extraction design, approved as design only: SD-11 ([QD-5 RFC §15.1](METHOD_CHANGE_RFC_QD5_SCALE_EXTRACTION.md#151-decision-recorded-owner-2026-10-24)) and SD-1 to SD-12 ([QD-5 RFC §17](METHOD_CHANGE_RFC_QD5_SCALE_EXTRACTION.md#17-owner-decision-record-sd-1-to-sd-12-2026-10-25-utc)). It was incorporated here on 2026-10-25 UTC at the owner's explicit request, which adds no methodology (`docs/IMPLEMENTATION_PLAN.md` §10.16).

Those decision sections, and the rule text they approve, govern. This subsection is the single current statement of how they combine. It cites their full text rather than repeating it, and a discrepancy between this summary and a decision section is a defect to report, not a rule. Points the records leave unresolved are listed in `docs/IMPLEMENTATION_PLAN.md` §10.15 and are not settled here.

**Not operational.** No real comparison passes, and nothing here is implemented. Every output stays `SHADOW_ONLY` (§82.5). §64's active methodology version is unchanged, and `methodology_v2.5` stays inactive.

**Scope: three separate outputs.** This contract governs only the implied-versus-underwritten comparison: an underwriting branch's stated value of one parameter against the value the reverse DCF implies for it (§24–25). The comparison makes its own reverse-DCF evaluation, with the branch's fixed parameters (R-6). Two other outputs keep their own rules:
- **Standalone valuation** (`ExpectationsGap`): its snapshot rule, the weighted-average diluted-share proxy (U6), its refusals and its behaviour are unchanged (QD-3, NC-4). Q2 remains unresolved for it.
- **P2's per-share return** (O-3/O-4, quality-first RFC P2): IS-1 to IS-18 as approved, with IS-12, IS-13 and the U6 proxy unchanged (QD-3). AC-7 and R-2 to R-5 govern only this output and remain undecided. Q2 remains unresolved for it.

For one issuer, the comparison and the standalone gap can imply different values. They are labelled separately and never merged or substituted (QD-3). The comparison and the per-share return are never combined into one figure (AC-9).

**The contract.** "Acct", "Shares" and "VT" are the accounting, share-denominator and valuation-time RFCs.

| Element | Rule | Authority |
|---|---|---|
| Accounting basis | Both sides declare the same cash-flow measure, discount-rate basis, tax case, claims bridge, SBC treatment and share-claim measure (C1). The comparison's reverse DCF is enterprise-basis: `m` is the FCFF margin on M5 (after acquisitions and after `SBC_c`, before financing), and `r` is an enterprise-level rate counting the interest tax shield once (C2). Filing data is converted to M5 only by C4. Acquired operations are included from closing; the price enters only as `Acq_t` when paid (IS-7).<br>**Scope of IS-1 to IS-8 (AC-14):**<br>• they govern the branch's projected conversion to M5 under C4, which a directly entered margin cannot bypass, and every actual conversion of filing data to M5;<br>• a §6.3 feature present in data being converted makes that conversion undefined, and a historical measure may not stand in for M5 without the C4 conversion;<br>• a historical §6.3 feature used in no conversion establishes neither `FAIL` nor `PASS` by itself;<br>• the branch declares its projected treatment of every C4 component;<br>• IS-1's US GAAP requirement, IS-5's claims clause, IS-9 to IS-11, IS-12C, IS-13C, IS-14, IS-15, C5 and C6 stay unconditional, and no forecast assumption removes a claim existing at E.<br>**Forecast assumptions (2026-10-28):**<br>• **CP-1:** accounting consistency and permission are assessed separately, and every reason is retained. An unresolved permission question never replaces an independently established `FAIL`. No labelled assumption or context cures an inconsistent projected conversion, removes a claim existing at E, or bypasses R-6, and every forecast year is checked;<br>• **AC-15 (B3 with S-1a):** a declared projection may assume an item absent, as a labelled assumption, only where S-1a evidence shows that specific item absent at E. S-1a requires the item's meaning, scope and date, with a state covering E; eligible sources public by T; and no unresolved contrary evidence. A reported zero alone, silence, or evidence about another item does not suffice. Where a projection assumes absent an item whose presence at E is established, the affected condition is `UNKNOWN`, because S-2 is deferred; the item's established presence is kept as such. Where the item's state at E is unknown or conflicting, the affected condition is `UNKNOWN`, with the evidence retained. An independently established `FAIL` and every additional reason are preserved. S-1a governs only a historical feature's projected absence under AC-15; it is not a general requirement for every zero or absent projected quantity, and other requirements still apply. S-1a proves neither completeness nor future absence, which stays a labelled assumption, and it is not a general QD-6 standard;<br>• **U-1:** historical C4 conversion (H), the projected C4 calculation (P) and setting a component from history (S) are distinct.<br>&nbsp;&nbsp;– Under X1, a historical measure may inform a projected C4 component, including by formula. The component then goes through P.<br>&nbsp;&nbsp;– Directly adopting a non-H historical margin or M5 target, or back-solving components to reproduce one, is substitution, whatever its label. Performing P does not cure it.<br>&nbsp;&nbsp;– Numerical equality alone is not substitution; recorded provenance governs.<br>&nbsp;&nbsp;– U-1 detects no intent. With provenance missing, the classification stays unresolved and permission is not established;<br>• **U-2 (X1):** history may inform a C4 component as labelled context. A relevant §6.3 feature in the cited data is disclosed, and the projection is checked as declared. An attributed source claim with an unresolved basis may inform judgment only if it is disclosed as such, attributed with source, economic date and publication bound, and recorded as an unestablished measurement. It never sets m or M5, and is never recorded as an established historical M5. X1 validates no measurement or conversion, permits no substitution, and does not override AC-15 | AC-1, AC-2 (Acct §20.1; text: Acct §5, §6); AC-14 (accounting-scope brief §5, §6); CP-1, B3 with S-1a, U-1, X1 (forecast-assumptions brief §8) |
| Financial scope (IS-14) | "The issuer is non-financial" (Acct §4). Assessed for the priced issuer's consolidated group as presented in eligible filings (C-U), as the economic state at E, from evidence public by T under `RESEARCH_AS_OF(T)` (C-D). Consolidated scope does not decide how a subsidiary or segment classifies the group. A change in business composition after E, or one projected by the branch, does not change IS-14 for that comparison, and it waives no forecast, claims, accounting or comparison requirement. Every applicable reason and relevant disagreement is retained, and independently established results are preserved. Codes, labels and names are observations that do not alone establish classification (C-R). Where classification is not established, the existing `UNKNOWN` rule applies. Where an unresolved mixed-group or borderline criterion is needed to determine IS-14, it stays `UNKNOWN` with that reason. That never overrides an independently established exclusion (O1). No classification standard, taxonomy, threshold, absence test or tracing test is adopted, and banks, insurers and brokers are not declared to exhaust "financial". The decision supplies no new classification route and certifies no issuer | IS-14 (Acct §4); C-U, C-D, C-R, O1 (IS-14 brief §6) |
| Scope conditions | IS-1 to IS-11, IS-12C, IS-13C and IS-14 to IS-16 govern the comparison; IS-17 and IS-18a–f do not. Each is `PASS`, `FAIL` or `UNKNOWN`, and only `PASS` satisfies it | AC-2, AC-9 (Acct §20.1, §21.3); AM-4 under QD-2 (Shares §9.1, §9.4; text: Shares §5) |
| SBC | One primitive, `SBC_c`: a branch assumption of the grant-date fair value of awards granted after the valuation date, never cash, deducted in M5 on both sides. Under SBC-2 the reverse DCF carries the cost and P2's per-share return derives the grant shares. IS-8 applies; future grants are limited to the IS-16 instrument; unresolved existing awards are excluded (IS-11) | AC-5, AC-6, AC-12 (Acct §20.1; text: Acct §8, §9) |
| Bridge | C6: equity value = EV − `NET_DEBT` + Σ a_j, each a_j a separately evidenced adjustment line with an explicit sign; a line never edits `NET_DEBT`. `NET_DEBT` is SOLVED under N2 at the snapshot date with the cash member `CASH_AND_EQUIVALENTS` (IS-9). Cash eligibility needs an authorized source-grounded record and is separate from N2 (IS-10, Acct §7.2). Nothing is counted twice or omitted unrecorded (C5) | AC-1, AC-3, AC-4 (Acct §20.1; text: Acct §5, §7; signs: Shares §1) |
| R-1 | `r` is a labelled caller assumption with sensitivity, stated for each comparison | AC-13 (Acct §20.1, §20.3) |
| R-6, constant parameters | The branch explicitly supplies the reverse DCF's R_0 and N, one constant g, one constant m on M5 in every forecast year, and g_T under the enterprise-terminal convention. The evaluation uses the branch's values for the two fixed parameters and compares the branch's value of the solved one. A varying path is never fitted, averaged, smoothed or otherwise transformed, and its acquisition, SBC, financing or terminal assumptions are never altered to fit. A varying path or a mismatched fixed parameter is `NOT_COMPARABLE`, with R-6 named. R-6 validates no P2 exit-yield model, selects no rate or price convention, establishes no identifiability and makes no gap an investment conclusion | R-6 Alternative 1 (Acct §21.1, §21.3) |
| Compared variable | Within a basis-consistent comparison, revenue growth, FCF margin or terminal growth, and the record says which. Growth-only is never a substitute for basis consistency. A low multiple is never undervaluation by itself (§7) | AC-8 (Acct §11) |
| Snapshot E (SN-C) | Select, then validate. E is the latest period end of the annual `REVENUE` metric visible under `RESEARCH_AS_OF(T)`, chosen before any check. The existing refusals then apply at that E, and none moves E backwards. There is no fallback to an older usable period, and the weighted-average proxy takes no part. If validation fails, every IS-13C sub-condition is `UNKNOWN` (`SNAPSHOT_NOT_ESTABLISHED`). R_0 is the revenue at E, and `NET_DEBT` is resolved at E | QD-2 (Shares §9.1; text: Shares §3.0) |
| Shares | S is `S_E^v`, a verified count of common shares outstanding at E. Candidates are non-dimensional `us-gaap:CommonStockSharesOutstanding` facts at instant E, in a 10-K, 10-K/A, 10-Q or 10-Q/A for which the issuer is a registrant, visible at T. Each candidate keeps its own record of identity and every defect. IS-12C (single class, by authorized record) and IS-13Ca–IS-13Cf apply, combined as `FAIL`, else `UNKNOWN`, else `PASS`. The weighted-average proxy is never used in a comparison, labelled or not | QD-1, QD-2 (Shares §9.1; text: Shares §3.1, §3.3) |
| Precision and scale | Precision and scale are separate conditions.<br>**Precision (IS-13Cb):** missing or malformed `decimals` makes IS-13Cb `UNKNOWN`, every declaration is kept, and precision never decides scale.<br>**Scale (IS-13Cd):** follows `SV-A` as narrowed by SD-11, that is **markup-level declaration consistency**. The tagged value must agree with the declarations selected, under the approved extraction policy, from source-text-eligible text in the inline document of the candidate's own filing ([QD-5 RFC §15.2](METHOD_CHANGE_RFC_QD5_SCALE_EXTRACTION.md#152-c-sv-as-narrowed-the-current-proposed-claim)). Source-text eligibility is not visibility, legibility, truth or proof of historical availability. The approved design:<br>• binding B1 to B7, with an exact, namespace-qualified transformation (SD-1, SD-8);<br>• a closed vocabulary, with unlisted or ambiguous wording `UNKNOWN` (SD-2);<br>• no V-EX or V-PROSE default: an exception from a heading's scale, or a bare prose numeral, does not establish scale zero (SD-3, SD-4);<br>• P0, under which all applicable eligible declarations must agree (SD-5);<br>• strict aggregation, in which undetermined eligibility blocks (SD-7);<br>• source-text eligibility only (SD-9);<br>• the strict script boundary, with no A-SCRIPT (SD-10);<br>• the lexical forms `TR4_NUM_DOT_DECIMAL` and `XS_INTEGER` (SD-12).<br>**Outcomes:** `PASS` only if every bound candidate verifies. An established contradiction is `FAIL`, which establishes neither the correct count nor its cause (SD-6). Anything else is `UNKNOWN`.<br>**Never:** a tolerance, a magnitude bound, rescaling of the denominator, or any other source path.<br>**Design only:** no operational IS-13Cd result exists, and the prototype diagnostic is not certified ([QD-5 RFC §17.4](METHOD_CHANGE_RFC_QD5_SCALE_EXTRACTION.md#174-what-is-approved-what-is-demonstrated-and-what-remains)) | QD-4, QD-5 (Shares §9.1); SD-11 (QD-5 RFC §15.1); SD-1 to SD-12 (QD-5 RFC §17.1) |
| Split basis and claim changes | IS-13Ce requires basis compatibility in both directions, without rescaling. Pure basis changes are handled by IS-13Ce, economic-claim changes by IS-13Cf, and mixed events by both. A name is not a classification: the classification and the count's presentation basis must be established from eligible evidence, an unestablished classification earns no exception, and passing IS-13Ce waives no other condition. The engine never rescales or rolls forward | QD-10 (Shares §9.1, §9.2) |
| Source boundaries | P-1 is the only candidate path; P-2 to P-7 are excluded pending their own proposals; P-8 records are required and not authorized. D-6 continues wherever the proxy is used and does not govern this count | QD-8, QD-9 (Shares §9.1; text: Shares §4) |
| Valuation time (NC-E) | The price date d equals the revenue reference date E. Discounting keeps the existing annual ordinal exponents, F_t/(1 + r)^t for t = 1..N, one period per fiscal year whatever its length in days. The terminal keeps the enterprise convention F_N(1 + g_T)/(r − g_T) discounted by (1 + r)^N, with t = 0 read as E. No day count or intra-year coordinate is chosen. Every other approved accounting, bridge, share, price and R-6 requirement is retained | NC-1 (VT §10.1; text: VT §3.1, §3.2) |
| Price | The unadjusted closing price of the priced security on E. When no admissible unadjusted closing price exists on E, the comparison is refused. No other trading day is substituted. The existing price-basis rule, refusing split-adjusted or unknown-basis prices, is unchanged | NC-1 (VT §10.1; cases considered: VT §3.4) |
| IS-13Cf at d = E | `PASS` with the reason `EMPTY_WINDOW`. This establishes only that (E, d] is empty, and nothing about the count, the split basis, claims, cash eligibility or the coherence of measurements on E. QD-6 still governs wherever a non-empty interval requires it, for example IS-13Ce when the presentation basis date b differs from E | NC-2 (VT §10.1) |
| Same instant | `SAME_INSTANT_ASSUMED` is an explicitly recorded modelling assumption, recorded with its limitation on every result, including refused results where relevant. A matching date is not evidence of simultaneous measurement. The assumption never overrides eligible evidence establishing different states at the price close and the measurement instant. Established incompatibility, or conflicting evidence about compatibility, prevents a basis-consistent comparison, with the evidence and reasons retained. No collection, event-search standard or after-close reconciliation is authorized | NC-3 (VT §10.1) |
| Interpretation | An ex-post historical comparison, conditional on information available by T. It is not a reconstruction using only the market's information on E, and not a current-price comparison when T is later than E | NC-1 (VT §10.1) |
| d > E | Refused as `VALUATION_TIME_UNRESOLVED` until a separate timing decision. d < E and d > T are outside the comparison under the ordering E ≤ d ≤ T, and the empty-window clarification does not cover d < E | NC-4 (VT §10.1); QD-2 (Shares §3.0) |
| Point in time | Every input is read under `RESEARCH_AS_OF(T)`, with conservative availability bounds (IS-15). Evidence public after T is ineligible; evidence public by T but backfilled later is eligible. A later cutoff is a separate, append-only evaluation. Retrieving a stored comparison is not `OPERATIONAL_REPLAY_AS_OF`, and no replay-mode comparison is defined | AC-2 (IS-15); as applied in Shares §3.5 (QD-2) |

**Outcomes.** O-1 requires every scope condition above to be `PASS`, R-1 stated, R-6 satisfied, and NC-E's conditions met. Otherwise the comparison is O-2 `NOT_COMPARABLE`, the only non-success outcome, which names every unmet condition with its reasons and keeps the accounting and assumption categories separate (AC-9; Acct §21.3). The identifiability state, including `UNDERIDENTIFIED` and `MODEL_INAPPLICABLE`, passes through unchanged under every outcome and never changes it. Satisfying R-6 does not establish identifiability (§81.6).

**Not part of this contract** (unapproved, undecided or deferred; none may be filled in by convention):
- for the comparison: the QD-6 absence-of-event standard; QD-7, the non-share-financing policy, with no option selected (NC-E's window is empty, and the owner's NC-E prerequisites, VT §10.3, do not list it); FD-0 outside NC-E;
- for valuation time: the general d > E contract; partial-year realized-flow subtraction; interim bridge sources and roll-forward; day-count and intra-year coordinates; VA-1 to VA-7; a general valuation-time model;
- the QD-7 brief's BC financing event screen, its Options 1 to 3 and FD-1 to FD-4;
- for P2's per-share return: AC-7 and R-2 to R-5; D7 reconciliation; a financing-identity amendment; a general terminal or buyback reconciliation; other award types;
- for financial scope (IS-14 brief §6): any classification-evidence standard (including S-1); definitions of covered operations (D-1); a group-wide absence criterion (C-A); options O2 and O3 (and D-2); any classifier, reviewer or classification process. These are open choices, not prerequisites for every case;
- for forecast assumptions (forecast-assumptions brief §8):
  - S-2;
  - direct adoption of a valid historical M5 as the projected margin;
  - context for g, g_T or r;
  - B1, B2, X2 and X3, which are not selected; M-1 and K1, which are not adopted; and K2, which is unapproved;
- for scale (QD-5): the options not adopted (V-EX, V-PROSE, P1 and A-SCRIPT); rendered presentation (routes B and C, deferred); any transformation, format or lexical form beyond SD-12; general processor conformance;
- the standalone Q2 policy and any U6 change; P-2 to P-7; a replay-mode comparison; any tolerance, threshold or materiality test.

**Prerequisites before any real comparison can pass, all unmet:**
- **Evidence:** for IS-1 to IS-8 and IS-16 (AC-14): the branch's declared projected components; historical flow data only for any actual conversion; and, unconditionally, the issuer attributes and claims at E (no ingested input establishes them, Acct §4). Two further needs follow from the 2026-10-28 decision: S-1a evidence wherever a projection assumes a historical feature absent under AC-15 B3, and recorded provenance for the projected m, M5 and any supported component (U-1, X1); P-1 acquisition carrying `decimals` and the context entity, and the inline documents `SV-A` needs; the P-8 records for cash eligibility (IS-10), instruments outstanding at E (IS-11), the single class (IS-12C), the presentation basis, split and event evidence, and the security mapping. None of this acquisition or record creation is authorized. Each comparison also needs an admissible unadjusted closing price on E.
- **Criteria:** QD-6 wherever a non-empty interval requires it. The QD-5 extraction design is approved (above), but IS-13Cd has no operational result: it needs the evidence, schema and implementation listed here. The coverage on eligible real P-1 candidates has not been measured.
- **A branch:** an underwriting branch in R-6's constant-parameter form, with R-1 stated. P2 (S2) is gated.
- **Schema (D17):** the records the contract requires (Acct §15; Shares §8.2). None is approved.
- **Implementation:** separately authorized slices. None is authorized, and no comparison is computed today.
- **Activation:** none. Outputs stay `SHADOW_ONLY`, and promotion needs approval under §82.5. `methodology_v2.5` stays inactive, S0c, S0d and S1–S8 stay gated, TTM valuation stays disabled, and the S0 gate is not passed.

---

# 26. Causal reasoning

Research must represent:

```text
OBSERVED CHANGE
↓
CAUSE
↓
PERSISTENCE
↓
OPERATING DRIVER
↓
FINANCIAL TRANSMISSION
↓
FUTURE STATE
↓
EXPECTATIONS GAP
↓
VALUATION
```

Every link has:

```text
evidence
counterevidence
confidence
falsifier
```

---

# 27. CausalEdge schema

```python
CausalEdge:
    from_node
    to_node

    relationship
    direction

    evidence_ids
    contradictory_evidence_ids

    confidence
    horizon

    falsification_condition
```

---

# 28. Outside-view / base-rate engine

Every serious thesis should ask:

> What usually happens in comparable situations?

Examples:

```text
backlog acceleration
margin inflection
new product qualification
capacity expansion
first hyperscaler win
clinical Phase 2 success
major contract award
turnaround cost cutting
post-IPO drawdown
large guidance cut
```

Reference classes must be point-in-time constructible where used historically.

Preregister, before any historical case is examined (see §81.8 for the integrity requirements this binds):

```text
REFERENCE_CLASS_QUERY
reference_question
event_family
matching_methodology
candidate_case_universe
inclusion_rule
exclusion_rule
minimum_data_rule
success_rule_id
candidate_classes
materiality_threshold
preregistered_at
```

Return:

```text
REFERENCE_CLASS
sample_definition
sample_size
historical_distribution
success_rate
median_outcome
dispersion
known_selection_biases
```

---

# 29. Inside view vs outside view

Store separately:

```text
INSIDE_VIEW
company-specific causal thesis

OUTSIDE_VIEW
historical comparable outcomes
```

Then explicitly show:

```text
AGREEMENT
DISAGREEMENT
INSUFFICIENT_REFERENCE_CLASS
```

Do not average them mechanically.

A disagreement is a research prompt.

`INSIDE_VIEW` is an existing, already-persisted Phase 5 `ResearchSynthesis` (§33.5), referenced by its `synthesis_id`. `OUTSIDE_VIEW` is an existing, already-persisted Phase 6 `ReferenceClassSelectionResult` (§28, §81.8), referenced by its `selection_result_id`. Both source records are immutable and remain separately visible in their own right; the comparison below references them by id and cites their already-computed content — it never copies, recomputes, restates, or re-derives their underlying reasoning, findings, disagreements, statistics, or exclusion reasons.

The outside view's own semantic meaning — its `reference_question`, `outcome_definition`, `success_definition`/`success_rule_id`, `outcome_horizon_description`, and `outcome_resolution_rule` — is not carried on `ReferenceClassSelectionResult` itself; it lives on the immutable `ReferenceClassSpecification` the result references via `reference_class_query_id` (§28, §81.8). The comparator must deterministically resolve that exact specification to interpret the outside-view statistics and reference question — it may never select, substitute, invent, or alter which specification applies, and resolving it does not permit recomputing or modifying the reference-class result itself.

If the referenced `ReferenceClassSelectionResult.status` is `INSUFFICIENT_REFERENCE_CLASS`, the comparison state is `INSUFFICIENT_REFERENCE_CLASS` — a deterministic pass-through of the outside view's own already-determined status, never independently inferred and never upgraded to `AGREEMENT`/`DISAGREEMENT` by the comparison layer regardless of how clear-cut the inside view's causal thesis appears.

Otherwise, `AGREEMENT`/`DISAGREEMENT` describe only the relationship between the two already-computed views — never a combined confidence score, a probability, a recommendation, a position size, an expected-value estimate, or a Validated-Asymmetry classification (§35). A `DISAGREEMENT` preserves the disagreement as a research prompt rather than adjudicating which view is correct: the comparison records what specifically disagrees, not a resolution.

Typed output contract:

```text
INSIDE_OUTSIDE_COMPARISON
comparison_id
company_id
security_id
research_synthesis_id
reference_class_selection_result_id
comparison_state              # AGREEMENT | DISAGREEMENT | INSUFFICIENT_REFERENCE_CLASS
rationale
disagreements                 # zero or more; each cites a specific inside-view SynthesisFinding.finding_id or already-carried causal-edge id, paired with a specific outside-view CandidateClassResult.class_id and named statistic (never its numeric value), never freestanding prose
unresolved_questions
grounded_source_ids           # exact set of ids, drawn only from the two referenced records, actually cited by rationale/disagreements
as_of_time
detected_at
ingested_at
recorded_at
```

A disagreement's inside-view reference must be a specific `SynthesisFinding.finding_id`, or a causal-edge id already carried by one of the referenced `ResearchSynthesis`'s own findings/disagreements (a finding's `supporting_causal_edge_ids`, or a `SynthesisDisagreement.causal_edge_id`) — resolving these requires no new dependency on a `CausalAnalysisRepository`, since the synthesis already carries them inline. The bare `synthesis_id` alone is not sufficiently specific to ground a disagreement. Its outside-view reference must identify both a specific `CandidateClassResult.class_id` and the specific named statistic being contrasted (e.g. `success_rate`, `median_outcome`, `dispersion`, `sample_size`) — never the statistic's numeric value, which remains solely on the immutable `ReferenceClassSelectionResult` and must never be copied into the comparison record; semantic prose interprets what a referenced statistic means, it does not restate the number in its place.

Comparing a company-specific causal thesis against historical base-rate statistics is a semantic judgment, not an arithmetic one: the two views are not numerically commensurable (a `ResearchSynthesis` produces no probability or score to average or threshold against, by design — §35), so no deterministic numeric rule can decide `AGREEMENT` vs. `DISAGREEMENT` without inventing an arbitrary comparison methodology. Where the outside view's own status already resolves the comparison (`INSUFFICIENT_REFERENCE_CLASS`), it stays fully deterministic and no model call occurs. Otherwise, the narrow semantic-comparison role defined in §33.7 is explicitly permitted to determine `comparison_state`/`rationale`/`disagreements`/`unresolved_questions`; §81.18 binds the grounding and validation requirements that role must satisfy, and §34 governs the `model`/`model_version`/`prompt_version`/`input_hash` metadata such a call must persist (present only when the §33.7 role actually ran; absent for the deterministic `INSUFFICIENT_REFERENCE_CLASS` pass-through).

No BUY/SELL/HOLD, sizing, expected-value estimate, Validated-Asymmetry classification (§35), or scenario probability (§36) is produced by this comparison.

---

# 30. Expected Value of Information

Research time is scarce capital.

Before deep research, ask:

> What unknown could most change our decision?

For each major unknown:

```text
decision_sensitivity
probability_information_resolves_it
research_cost
time_cost
data_cost
expected_decision_impact
```

Produce:

```text
EV_INFORMATION_PRIORITY
```

This controls which research task happens next.

Preserving when information actually became available, when analysis completed and when a result became usable — as opposed to only when a question was opened — is a separate, Phase 7 responsibility (§81.12). `EV_INFORMATION_PRIORITY` prioritizes which unresolved unknown to research next; it is never computed for, or applied to, an already-completed thesis's own timing.

---

# 31. Research queue

Instead of:

```text
top 10 highest conviction stocks
```

use:

```text
candidate
next_question
why_question_matters
evidence_needed
research_cost
decision_impact
```

Example:

```text
QUESTION:
Is the backlog cancellable?

WHY:
If cancellable, our revenue-conversion assumption collapses.

SOURCE:
10-K contract language + call transcript.

COST:
Low.

DECISION IMPACT:
High.
```

---

# 32. Specialist routing

Only after discovery:

```text
QUALITY_GROWTH_RESET
BIO_CLINICAL
AI_INFRASTRUCTURE
AI_PRODUCTIVITY
INDUSTRIAL_CAPACITY
SPECIAL_SITUATION
RECENT_IPO
GENERAL
```

These are research lenses, not discovery filters.

---

# 33. LLM components

Keep the number small.

---

## 33.1 Evidence Extractor

Purpose:

Convert unstructured evidence into structured facts.

No recommendation.

---

## 33.2 Causal Analyst

Produces:

```text
observed_change
possible_causes
preferred_explanation
evidence_for
evidence_against
persistence
financial_consequences
unknowns
falsifiers
```

---

## 33.3 Expectations Analyst

Interprets:

```text
reverse-implied expectations
consensus
valuation
narrative
historical rerating
```

Does not create implied expectations from imagination.

---

## 33.4 Adversarial Analyst

Attacks specific causal links.

Not:

```text
write a bear case
```

but:

```text
Which exact assumption can fail?
What evidence contradicts it?
What alternate causal explanation fits the facts?
```

---

## 33.5 Research Synthesizer

Combines validated structured outputs.

Does not trade.

---

## 33.6 Postmortem Analyst

Examines:

```text
original evidence
original forecast
new evidence
actual outcome
decision process
counterfactual
```

Does not judge merely from price outcome.

Also performs the §81.12 rejected-idea audit classification, for a candidate a frozen `REJECTED_IDEA_AUDIT_DRAW` has already fixed: assigning exactly one of `GOOD_REJECTION`/`MISSED_DISCOVERY`/`BAD_RANKING`/`INSUFFICIENT_DATA`/`INCORRECT_THESIS_REJECTION`/`HINDSIGHT_ONLY_VISIBILITY`, grounded in the original decision's own recorded reasoning and the evidence actually available since. Never selects which candidates enter the sample; never re-litigates a candidate the draw did not already fix.

---

## 33.7 Inside/Outside View Comparator

Purpose:

Classify the relationship (§29) between an existing `ResearchSynthesis` (inside view) and an existing `ReferenceClassSelectionResult` (outside view). Never produces either one; never recomputes their statistics or reasoning.

Produces:

```text
comparison_state
rationale
disagreements
unresolved_questions
```

Grounded exclusively in the exact `ResearchSynthesis`/`ReferenceClassSelectionResult` records supplied: an inside-view citation must be a real `SynthesisFinding.finding_id` or an already-carried causal-edge id, never the bare `synthesis_id`; an outside-view citation must identify a real `CandidateClassResult.class_id` and a real, named statistic, never a copied numeric value — never invents a source id, restates an altered statistic or status, or fabricates a finding either record does not already contain (§81.18).

May deterministically resolve the exact `ReferenceClassSpecification` referenced by the supplied result's `reference_class_query_id` solely to interpret its meaning (`reference_question`, `success_definition`, `outcome_resolution_rule`, etc.) — never to select, substitute, or alter which specification applies, and never to recompute the result's own statistics (§81.18).

Runs only when the outside view has actually reached `SELECTED` (§28, §81.8); when the outside view is `INSUFFICIENT_REFERENCE_CLASS`, the comparison is a deterministic pass-through and this role does not run at all.

Not:

```text
buy/sell/hold
position size
expected value
Validated-Asymmetry classification
scenario probability
resolving a disagreement in favor of either view
```

---

# 34. Structured reasoning contract

All model outputs validated by typed schemas.

Minimum:

```json
{
  "facts": [],
  "inferences": [],
  "unknowns": [],
  "contradicting_evidence": [],
  "source_ids": [],
  "confidence": null
}
```

Persist:

```text
model
model_version
prompt_version
input_hash
output
latency
token_usage
cost
```

---

# 35. Conviction and validated-asymmetry model

Do not collapse everything into `CONVICTION` or one opaque score.

Maintain separately:

### Evidence confidence

```text
How likely is our factual/causal interpretation to be correct?
```

### Payoff asymmetry

```text
How attractive is the outcome distribution if the thesis is correct?
```

### Action urgency

```text
Why must capital/research be deployed now rather than later?
```

Store:

```text
EVIDENCE_CONFIDENCE
PAYOFF_ASYMMETRY
ACTION_URGENCY
```

A stock can be:

```text
high confidence
low asymmetry
low urgency
```

or:

```text
medium confidence
very high asymmetry
high urgency
```

These are different opportunities.

## 35.1 Survival / Reality Gate

Before an opportunity can qualify as high-conviction validated asymmetry, assess whether the company can plausibly survive long enough for the thesis to resolve.

Minimum dimensions:

```text
cash_runway
free_cash_flow_or_burn
near_term_financing_need
debt_maturities
interest_burden
dilution_overhang
going_concern_flags
accounting_or_restatement_flags
related_party_or_governance_flags
ability_to_fund_required_capex
ability_to_reach_next_major_catalyst
```

Output:

```text
SURVIVAL_STATUS = PASS | WATCH | FAIL | UNKNOWN
```

Rules:

- `FAIL` prevents classification as `VALIDATED_ASYMMETRY`; it does not instruct the human to trade.
- `UNKNOWN` must remain unknown rather than being imputed optimistically.
- Strong upside never overrides a failed survival/reality gate.
- Established profitable companies may pass trivially; the gate is not intended to penalize them for lacking venture-style evidence.

## 35.2 External Validation Assessment

External validation asks:

> What sophisticated third party has independently evaluated the company or product, what did they actually commit, and what do they stand to lose if they are wrong?

Do not use a single prestige variable. Preserve component assessments:

```text
VALIDATOR_CREDIBILITY
DOMAIN_RELEVANCE
DILIGENCE_DEPTH
ECONOMIC_EXPOSURE
REPUTATIONAL_EXPOSURE
RECENCY
INDEPENDENCE
EVIDENCE_DIRECTNESS
```

A deterministic aggregation may be used for research ranking only after calibration, but raw component values and evidence must remain visible.

Important distinctions:

```text
passive ownership << active specialist ownership
historical backing << meaningful current exposure
pilot < deployment < signed contract < non-cancellable commitment
one validator in several roles != several independent validators
prestige without underlying evidence = weak/unknown validation
```

## 35.3 Validated-Asymmetry Classification

After survival, validation, expectations/mispricing, scenario payoff and catalyst/confirmability are separately assessed, classify the opportunity:

```text
VALIDATED_ASYMMETRY
EMERGING_VALIDATION
UNVALIDATED_OPTIONALITY
LOTTERY_NARRATIVE
BROKEN_OR_UNDERMINED
```

Definitions:

- `VALIDATED_ASYMMETRY`: survival is acceptable; independent evidence materially supports the thesis; upside remains meaningfully asymmetric; and price/expectations still appear to understate the evidence.
- `EMERGING_VALIDATION`: credible validation is appearing but remains incomplete, economically small, concentrated in one validator, or too early to justify the highest-confidence bucket. Keep in the research queue.
- `UNVALIDATED_OPTIONALITY`: large theoretical upside exists, but independent real-world validation is insufficient.
- `LOTTERY_NARRATIVE`: the thesis is driven mainly by TAM, story, extreme right-tail upside or promotional interpretation without adequate evidence that the probability distribution has improved.
- `BROKEN_OR_UNDERMINED`: survival, accounting, governance or thesis-integrity problems overwhelm the apparent upside.

This classification is **not a trade instruction**. It is an underwriting state used for research prioritization, thesis comparison and later evaluation.

Conceptually, the desired opportunity has all of the following:

```text
SURVIVAL
+ INDEPENDENT VALIDATION
+ MISPRICING / EXPECTATIONS GAP
+ PAYOFF ASYMMETRY
+ CATALYST OR CONFIRMABILITY
```

Do not mechanically multiply these into one score unless an RFC-supported calibration later demonstrates that the product improves out-of-sample decision quality.

Most importantly:

> Validation can increase confidence in an underlying fact. It cannot substitute for the underlying fact, and a credible company can still be a poor investment if the validation is already fully priced.

---

# 36. Bull / Base / Bear scenarios

Each scenario:

```text
probability
key_assumptions
revenue_range
margin_range
FCF_range
capital_needs
valuation_method
valuation_range
time_horizon
conditions_required
```

Probabilities sum to 1.

Use ranges rather than false precision.

---

# 37. Forecast ledger

Every serious thesis makes falsifiable predictions.

```text
forecast_id
thesis_version_id
created_at
target_date

question
probability
predicted_range

resolution_rule
resolution_source

status
actual_outcome

brier_score
```

Once used for a decision, forecasts are immutable.

Revisions create new versions.

---

# 38. Expectation calendar

The system must detect:

```text
something expected DID NOT happen
```

Every thesis can generate expected milestones:

```text
qualification expected by Q3
capacity expected online by June
guidance expected to be reiterated
trial enrollment expected complete
customer conversion expected within 2 quarters
```

Store:

```text
expected_event
expected_date
expected_window
importance
source
resolution_status
```

Possible states:

```text
OCCURRED
DELAYED
FAILED_TO_OCCUR
UNKNOWN
```

Absence is evidence.

---

# 39. Thesis object

```text
thesis_version_id
company_id
created_at
as_of_time

material_change
or
mispricing_state

causal_chain
variant_view

reverse_implied_expectations
market_expectations

reference_class
inside_view
outside_view

financial_transmission

bull_case
base_case
bear_case

forecasts
expectation_calendar

catalysts
invalidation_conditions

valuation
expected_value

survival_status
survival_assessment
validation_evidence
validation_components
validator_independence
validated_asymmetry_class

evidence_confidence
payoff_asymmetry
action_urgency

major_unknowns
strongest_counterargument

portfolio_cluster
shared_assumptions

human_decision
decision_reason

methodology_version
```

Freeze after decision.

---

# 40. Decision discipline

The final human decision must itself be structured.

Before changing a position, show:

```text
PREVIOUS DECISION
PREVIOUS THESIS

NEW INFORMATION

WHICH VARIABLES CHANGED?

OLD PROBABILITIES
NEW PROBABILITIES

OLD EXPECTED VALUE
NEW EXPECTED VALUE

OLD IMPLIED EXPECTATIONS
NEW IMPLIED EXPECTATIONS

PORTFOLIO IMPACT

WHAT DECISION RULE IS BEING INVOKED?
```

The system should make emotional/informal changes visible.

Example:

```text
No material thesis variable changed.
User wants to trim because of recent volatility.
```

That does not forbid the decision.

It makes the reason explicit.

---

# 41. Decision taxonomy

```text
BUY
ADD
HOLD
TRIM
EXIT
WATCH
AVOID
NO_ACTION
```

Human owns final decision.

---

# 42. Counterfactual ledger

Every capital decision produces counterfactual paths.

For a trim:

```text
ACTUAL:
trim 50%

COUNTERFACTUALS:
hold
exit fully
trim 25%
benchmark alternative
```

For a purchase:

```text
ACTUAL:
buy

COUNTERFACTUALS:
hold cash
buy benchmark
buy next-best opportunity
```

Track:

```text
30d
90d
180d
```

But do NOT conclude:

```text
counterfactual made more money
therefore decision was wrong
```

Use counterfactuals as one evaluation dimension.

---

# 43. Opportunity cost

Capital allocation decisions should eventually compare:

```text
CURRENT POSITION
vs
BEST AVAILABLE ALTERNATIVE
```

Not merely:

```text
stock attractive?
```

Portfolio capital is scarce.

---

# 44. Portfolio causal model

Represent each position with shared drivers.

```text
position
portfolio_weight

driver_clusters
shared_assumptions

normal_loss_estimate
bear_loss_estimate

liquidity
correlation_context

risk_state
```

Risk state:

```text
NORMAL
WATCH
BREAK
UNKNOWN
```

---

# 45. Cross-company causal graph

Build gradually.

Possible edges:

```text
CUSTOMER_OF
SUPPLIER_OF
COMPETES_WITH
DEPENDS_ON
ENABLES
CAPACITY_BOTTLENECK_FOR
SUBSTITUTE_FOR
```

Purpose:

A change at company A may create an opportunity at B or C.

Example:

```text
hyperscaler capex
↓
networking demand
↓
optical components
↓
manufacturing bottleneck
```

Cross-company propagation creates SECOND-ORDER candidates.

These candidates still pass all normal evidence and repricing gates.

---

# 46. Thesis Watch

Monitor:

```text
guidance
orders
backlog
capacity
utilization
margins
customers
contracts
regulation
management
financing
competition
qualification
valuation
forecast resolution
expected-event failure
```

Trigger flow:

```text
EVENT
↓
WHICH THESIS VARIABLE CHANGED?
↓
NEW EVIDENCE
↓
UPDATED CAUSAL MODEL
↓
UPDATED IMPLIED EXPECTATIONS
↓
NEW SCENARIOS
↓
NEW THESIS VERSION
↓
HUMAN DECISION
```

## 46.1 V1 trigger/materiality gate (approved 2026-09-23)

**Status:** Approved by the user on 2026-09-23 (`docs/METHOD_CHANGE_RFC_THESIS_WATCH_TRIGGER_MATERIALITY.md`), under the active `methodology_v2.4` (§82) — a methodology addition, not a new top-level version. Establishes the deterministic gate that decides whether an already-qualified signal is relevant enough to a specific, already-open `ThesisVersion` to warrant re-evaluation — the one genuinely unresolved step the trigger flow above left open. Approval is a methodology-status change, not an implementation-completeness claim (the same distinction §64-65 already draws for every prior RFC): Thesis Watch itself is not implemented by this approval — see `docs/IMPLEMENTATION_PLAN.md` §10.5 for the actual next design slice.

**V1 signal universe — exhaustive; no other trigger family is authorized in V1:**

```text
1. a PROMOTED ChangeCandidate (§20-21)
2. a resolved ExpectedEvent (§38)
```

**`ChangeCandidate` relevance rule.** Resolve the thesis's own causal-grounding reference — the `ChangeCandidate`/`metric_id` that grounded the thesis's own `CausalAnalysis` (§26-27):

```text
new_candidate.metric_id == grounding.metric_id
    -> TRIGGER_REEVALUATION        (strongest link, checked first)

new_candidate.change_family == grounding.change_family
    -> TRIGGER_REEVALUATION        (sufficient ONLY as the specific grounding
                                     candidate's own family, already established
                                     through the thesis's own causal-grounding
                                     chain -- never a generic "same broad
                                     category anywhere" shortcut)

grounding unresolvable, or the incoming candidate lacks metric_id
    -> UNKNOWN_RELEVANCE

grounding resolvable, and neither the metric nor the permitted
grounding-family relationship overlaps
    -> NO_TRIGGER
```

**`ExpectedEvent` relevance rule.** Only an event whose `scenario_set_id` exactly matches the thesis's own `scenario_set_id` belongs to this gate. An unresolved (`UNKNOWN`) event is not yet a trigger signal — it is simply not a signal at all until it resolves:

```text
FAILED_TO_OCCUR -> TRIGGER_REEVALUATION
DELAYED         -> TRIGGER_REEVALUATION
OCCURRED        -> TRIGGER_REEVALUATION
```

Membership in the thesis's own `ScenarioSet` already prospectively established relevance; resolution creates new thesis-relevant information even when confirmatory (`OCCURRED`).

**Output states — exactly three; no V1 expansion:**

```text
TRIGGER_REEVALUATION
NO_TRIGGER
UNKNOWN_RELEVANCE
```

`TRIGGER_REEVALUATION` does **not** mean the thesis changed, weakened, or was invalidated; that a new `ThesisVersion` must be created; or any `BUY`/`SELL`/`HOLD`, portfolio action, or position-size change. It means only that the frozen thesis should be reconsidered using the newly resolved signal. The downstream re-evaluation process owns any actual thesis revision (§39-41); Thesis Watch itself owns none of it — a `TRIGGER_REEVALUATION` followed by a downstream "thesis unchanged" conclusion is a valid, expected outcome, not a contradiction.

**Immutability.** Thesis Watch never mutates the existing `ThesisVersion`. If downstream re-evaluation determines a material change, the existing version remains frozen and ordinary thesis-versioning semantics apply (§39, §75) — a revision is always a new version, never an edit.

**UNKNOWN.** `UNKNOWN_RELEVANCE` is a genuine, permanent state, never auto-coerced to `NO_TRIGGER` or `TRIGGER_REEVALUATION`. It remains queryable for later human review; no generic task-routing subsystem is authorized or required to act on it.

**Idempotency.** The natural evaluation identity is `(thesis_version_id, signal_type, signal_id)` — the same signal must not repeatedly trigger re-evaluation of the same frozen `ThesisVersion`. A later `ThesisVersion` is a different version and may independently evaluate the same underlying signal when point-in-time semantics permit. The concrete persistence schema for this key is not specified here — that is a later, separate design slice's job (`docs/IMPLEMENTATION_PLAN.md` §10.5).

**Point-in-time integrity.** A trigger evaluation uses only information available at evaluation time; later information cannot retroactively change a historically recorded trigger result.

**Thesis Watch does not:** re-decide Change Discovery's own company-level materiality determination (§21); re-derive the Expectation Calendar's own resolution model (§38); perform thesis synthesis; create evidence; perform portfolio decisions or determine `BUY`/`SELL`/size; or create an Attention queue of any kind. It decides only thesis-specific relevance for an already-qualified signal.

**Explicitly not authorized by this addendum:** expectations-movement, price, valuation-multiple, analyst-estimate, or narrative trigger families; portfolio-weight changes; Opportunity Cost; generic news; `AnalysisTask`; `CognitionAssignment`; learned relevance routing; a generic Attention queue; an event bus; causal-graph infrastructure; an LLM-generated trigger confidence score; a trigger scoring system; automatic trade actions; or implementation of Thesis Watch itself (schema, repository, or evaluator) — each remains a separate future design/methodology decision.

**Empirical concern noted, not resolved as a blocking ambiguity:** triggering on every matching `OCCURRED` resolution may eventually prove too frequent/noisy in practice. This is not a methodology gap requiring resolution before implementation — it is to be measured from real evaluations once Thesis Watch exists and revisited through the ordinary Method Change RFC process only if evidence shows excessive trigger burden. The approved rule is not changed preemptively.

---

# 47. Learning architecture

Never treat one source of judgment as truth.

Store:

```text
MODEL_JUDGMENT
HUMAN_JUDGMENT
SUBSEQUENT_EVIDENCE
EVENTUAL_OUTCOME
```

separately.

---

# 48. Human label schema

```text
candidate_id

human_label

RELEVANT_INTERESTING
RELEVANT_NOT_INTERESTING
IRRELEVANT

PROMOTE
WATCH
REJECT

reason_codes
free_text_reason

confidence
timestamp
```

---

# 49. Label quality

Human labels can be wrong.

Before using them as training targets:

```text
check consistency
check hindsight contamination
check outcome contamination
check repeated-pattern evidence
check second review where material
```

Allow:

```text
LABEL_DISPUTED
LABEL_REVISED
```

Never rewrite the original label.

---

# 50. No premature fine-tuning

Fine-tuning is forbidden in initial stages.

Requirements before training:

1. enough high-quality examples;
2. stable label taxonomy;
3. held-out evaluation set;
4. human-label consistency measurement;
5. frontier-model baseline;
6. task sufficiently repetitive;
7. demonstrated economic or quality benefit.

---

# 51. Simple-system benchmarks

The full engine must compete against simpler baselines.

Examples:

```text
BENCHMARK A
raw change detector

BENCHMARK B
change + repricing

BENCHMARK C
estimate revision screen

BENCHMARK D
simple valuation screen

BENCHMARK E
market index

BENCHMARK F
sector-relative rules
```

Track whether each added layer contributes incremental value.

---

# 52. Complexity attribution

For every major subsystem:

```text
SYSTEM WITHOUT COMPONENT
vs
SYSTEM WITH COMPONENT
```

Measure:

```text
precision
recall
forecast calibration
research cost
false positives
investment outcomes
```

Delete components that add complexity without measurable value.

---

# 53. Blind evaluation

Maintain three historical evaluation partitions:

```text
DEVELOPMENT
VALIDATION
HIDDEN TEST
```

The hidden test set should not be used while developing methodology.

Claude must not inspect future outcomes from hidden cases before evaluation.

This reduces unconscious overfitting.

---

# 54. Golden cases vs blind cases

### Golden cases

Known examples used for regression testing.

### Blind cases

Unknown outcomes used for honest evaluation.

Both are required.

---

# 55. Missed-opportunity auditing

A scanner can appear accurate simply by producing almost nothing.

Periodically sample companies not promoted.

Classify:

```text
MISSED_DISCOVERY
MISSED_MATERIALITY
MISSED_REPRICING_GAP
MISSED_EXPECTATIONS_GAP
MISSED_RESEARCH_PROMOTION
CORRECT_REJECTION
```

Approximate recall.

---

# 56. Outcome evaluation

Evaluate serious decisions at:

```text
30 days
90 days
180 days
```

Long-duration theses can extend farther.

---

## 56.1 Fundamental outcome

Did operating reality evolve as predicted?

---

## 56.2 Forecast outcome

Were explicit probabilistic predictions calibrated?

---

## 56.3 Expectations outcome

Did market expectations move toward the thesis?

---

## 56.4 Market outcome

Track:

```text
absolute_return
market_relative_return
sector_relative_return
max_drawdown
max_favorable_excursion
```

---

## 56.5 Counterfactual outcome

Compare alternative actions.

---

## 56.6 Process outcome

Based only on information available at decision time:

> Was the reasoning defensible?

---

# 57. Error taxonomy

```text
DISCOVERY_ERROR
MISSED_OPPORTUNITY
BAD_BASELINE
DATA_ERROR
DATA_STALENESS
EXTRACTION_ERROR
CAUSAL_ERROR
BASE_RATE_ERROR
PERSISTENCE_ERROR
FINANCIAL_TRANSMISSION_ERROR
EXPECTATIONS_ERROR
REVERSE_VALUATION_ERROR
VALUATION_ERROR
TIMING_ERROR
CATALYST_ERROR
FORECAST_CALIBRATION_ERROR
RESEARCH_PRIORITY_ERROR
POSITION_SIZING_ERROR
PORTFOLIO_CORRELATION_ERROR
EXIT_ERROR
LABEL_ERROR
MODEL_DRIFT
PROCESS_CORRECT
LUCK_POSITIVE
LUCK_NEGATIVE
UNKNOWN
```

Multiple labels allowed.

---

# 58. Model disagreement protocol

For materially important questions, optionally compare:

```text
MODEL A
MODEL B
DETERMINISTIC MODEL
HUMAN
```

Escalate if disagreement affects:

```text
materiality
expectations
valuation
thesis validity
```

Do not simply average outputs.

---

# 59. Model lifecycle

Treat model changes as system changes.

Before promoting a new model version:

```text
run golden cases
run blind validation
compare extraction
compare causal judgments
compare forecasts
compare costs
compare disagreement
```

Then:

```text
SHADOW
→ REVIEW
→ PROMOTE / REJECT
```

Pin model versions wherever possible.

---

# 60. Research system metrics

Track:

### Discovery

```text
candidates_per_run
promotion_rate
rejection_rate
duplicate_rate
miss_rate
```

### Data

```text
primary_source_coverage
baseline_failure_rate
data_health_failures
provider_disagreement
```

### Research

```text
fact_accuracy
citation_coverage
contradiction_detection
human_override_rate
```

### Forecasting

```text
Brier score
calibration
accuracy by horizon
accuracy by change family
```

### Complexity

```text
incremental_value_by_component
cost_per_promoted_candidate
LLM_cost
research_time_saved
```

### Decisions

```text
decision_changes_without_new_evidence
counterfactual_regret
process_error_frequency
```

---

# 61. Research priority scoring

Keep components separate:

```text
evidence_quality
change_magnitude
persistence
financial_transmission
expectations_gap
survival_status
validation_strength
validation_independence
validation_recency
timing
confirmability
downside_identifiability
base_rate_support
payoff_asymmetry
action_urgency
```

Do NOT turn one opaque number into the investment conclusion.

Ranking exists to allocate research attention.

---

# 62. Theme allocation

Only AFTER objective discovery.

Possible research allocation preference:

```text
60% AI-related
30% broader secular
10% idiosyncratic
```

This is NOT:

- universe construction;
- capital allocation;
- discovery filter.

It can be changed independently.

---

# 63. Rejection memory

Every rejected idea stores:

```text
company
candidate
reason
evidence
date
what_would_reopen_it
```

Prevents repeated wasted research.

---

# 64. Methodology versioning

Investment methodology version:

```text
methodology_v2.4
```

Prior versions (preserved, not deleted, in the append-only `methodology_versions` table, §67 — nothing historical is rewritten merely because a later version is active):

```text
methodology_v2.2  superseded 2026-09-23 per docs/METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md
methodology_v2.1  superseded 2026-09-17 per docs/METHOD_CHANGE_RFC_V2.2_ADVERSARIAL_DESIGN.md
```

`methodology_v2.3` was never adopted as an active version. The Method Change RFC that ultimately became `methodology_v2.4`'s approval initially proposed versioning its adoption as `v2.3` (on the reasoning that it adopted only a partial, skeleton-only subset of the compressed-core design); the user reviewed this and decided the specific rules adopted were cross-cutting enough to warrant advancing directly to `v2.4` instead, matching the compressed-core source document's own naming. See `docs/METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md`'s Decision section for the full record. This is preserved here as historical design context, not as a version that was ever active.

Every record's own `methodology_version` field states which investment-methodology rules governed its creation and is never rewritten after the fact; a record created under `v2.1`/`v2.2` remains tagged `v2.1`/`v2.2` permanently. Schema/artifact versions remain independent of methodology versions: a class's own shape may change additively for engineering reasons (e.g. `Position` gained `ingested_at`/`recorded_at` twice within a single methodology version) without requiring a methodology version change, and a methodology version change does not by itself require any schema change (§82).

independent from:

```text
software_version
model_version
data_provider_version
```

Every thesis references all relevant versions.

---

# 65. Method change RFC

Claude cannot silently alter investment logic.

Required:

```text
METHOD CHANGE RFC

Problem
Evidence
Proposed change
Alternative explanations
Historical cases affected
Expected benefit
Potential failure mode
Simple baseline comparison
Validation results
Hidden-test result
Decision
```

---

# 66. Repository data layer

Recommended initial storage:

```text
DuckDB + Parquet
```

Use repository interfaces so Postgres or another backend can replace it later.

---

# 67. Core tables

```text
companies
securities
universe_snapshots

source_documents
source_chunks
source_metadata

metric_definitions
metric_observations

data_health_runs

events
change_candidates
change_baselines

price_observations
event_repricing

implied_expectations
reference_classes

external_validators
validation_relationships
validation_evidence
survival_assessments
validated_asymmetry_assessments

research_runs
research_claims
causal_nodes
causal_edges

company_relationships

scenario_sets
forecasts
expectation_calendar

theses
thesis_versions

human_labels
model_judgments
disagreements

decisions
decision_counterfactuals

portfolio_snapshots
positions
causal_driver_exposures

outcome_snapshots
postmortems

model_runs
agent_traces

component_evaluations
oss_component_reviews

methodology_versions

v2.2 additions (approved; not yet implemented — §81.16 phase placement)
corporate_actions
security_return_observations
security_outcome_events
decision_execution_context
evidence_lineage_edges
methodology_trials
evaluation_partitions
reference_class_queries
scenario_completeness_assessments
factor_exposure_observations
opportunity_set_snapshots
```

---

# 68. Suggested repository structure

```text
investment-engine/
│
├── README.md
├── pyproject.toml
├── .env.example
│
├── config/
│   ├── universe.yaml
│   ├── methodology.yaml
│   ├── providers.yaml
│   ├── models.yaml
│   └── security.yaml
│
├── docs/
│   ├── architecture.md
│   ├── methodology.md
│   ├── data_model.md
│   ├── evaluation.md
│   ├── security.md
│   ├── open_source_policy.md
│   ├── current_system_audit.md
│   └── decisions/
│
├── src/investment_engine/
│   │
│   ├── ingestion/
│   ├── providers/
│   ├── entities/
│   ├── point_in_time/
│   ├── extraction/
│   ├── state/
│   ├── data_health/
│   │
│   ├── discovery/
│   │   ├── change/
│   │   └── mispricing/
│   │
│   ├── repricing/
│   ├── expectations/
│   │   ├── reverse_dcf.py
│   │   ├── implied_growth.py
│   │   └── implied_probability.py
│   │
│   ├── causal/
│   ├── reference_classes/
│   ├── research_priority/
│   ├── routing/
│   ├── research/
│   ├── underwriting/
│   │   ├── survival.py
│   │   ├── validation.py
│   │   └── asymmetry.py
│   ├── forecasts/
│   ├── relationships/
│   ├── portfolio/
│   ├── monitoring/
│   ├── decisions/
│   ├── counterfactuals/
│   ├── learning/
│   ├── evaluation/
│   ├── security/
│   ├── llm/
│   ├── external_components/
│   ├── db/
│   ├── workflows/
│   └── cli.py
│
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── point_in_time/
│   ├── leakage/
│   ├── security/
│   ├── data_health/
│   ├── providers/
│   ├── golden_cases/
│   ├── blind_evaluation/
│   └── regression/
│
└── data/
```

---

# 69. CLI examples

```bash
engine ingest --date 2026-09-16

engine data-health

engine discover-changes \
  --as-of 2026-09-16T16:00:00-04:00

engine discover-mispricing \
  --as-of 2026-09-16T16:00:00-04:00

engine research <candidate_id>

engine next-question <candidate_id>

engine reverse-expectations AAPL

engine reference-class <candidate_id>

engine review <company>

engine portfolio-risk

engine evaluate --horizon 90d

engine counterfactual <decision_id>

engine postmortem <thesis_id>

engine audit-misses --date 2026-09-16

engine evaluate-component edgartools

engine shadow-report
```

---

# 70. Testing hierarchy

## Unit tests

Deterministic mathematics.

## Point-in-time tests

Future information inaccessible.

## Leakage tests

Later corrections cannot contaminate earlier states.

## Data health tests

Missing feeds trigger degraded/invalid state.

## Security tests

External content cannot manipulate trusted workflow instructions.

## Provider tests

Compare external provider outputs against verified fixtures.

## Golden cases

Known examples.

## Blind tests

Unseen historical periods.

## Regression tests

Previously fixed errors stay fixed.

---

# 71. Required golden-case categories

Include:

```text
real change / investable
real change / already priced
fake materiality
price move without fundamental change
metric-definition break
nonbinding backlog
successful thesis / losing stock
failed thesis / winning stock
lucky profit
premature trim
correct exit
missing expected milestone
portfolio shared-assumption failure
mispricing without new event
false cheapness
external provider data error
model disagreement
```

---

Additional validated-asymmetry golden cases must include:

```text
passive index ownership does not count as strong external validation
prestigious historical VC that has exited is weaker than meaningful current exposure
pilot < deployment < signed contract < non-cancellable commitment
same entity acting as investor + customer + board member is de-duplicated
high theoretical upside + failed survival gate cannot become validated asymmetry
strong validation + no expectations gap cannot become validated asymmetry
emerging validation remains in the research queue rather than being discarded
historical run cannot use validator relationships or contract terms revealed later
unnamed material contract can earn economic-validation credit but no counterparty-prestige credit
```


# 72. Build philosophy

Prefer:

```text
deterministic code
>
validated structured LLM reasoning
>
free-form agent behavior
```

Use LLMs where semantic reasoning is genuinely necessary.

---

# 73. Build order

## Phase 0 — Existing-system audit

Claude Code must inspect current code before major modifications.

Produce:

```text
docs/current_system_audit.md
docs/target_architecture.md
docs/migration_plan.md
```

Map:

```text
KEEP
REFACTOR
MIGRATE
DELETE
UNKNOWN
```

---

## Phase 0.5 — External component audit framework

Before integrating any major OSS library:

Build:

```text
ExternalComponentAdapter
AcceptanceSuite
ShadowComparator
ComponentEvaluationReport
```

Do not yet integrate every library.

Create the mechanism first.

---

## Phase 1 — Point-in-time data foundation

Build:

```text
entity IDs
universe snapshots
raw source store
provenance
bitemporal timestamps
metric observations
data-health framework
```

Write leakage tests.

This is the first serious milestone.

---

## Phase 2 — Deterministic Change Discovery

Build:

```text
company state
historical baseline
comparability
change detection
materiality
rejection memory
```

Support a small number of reliable signals first.

---

## Phase 3 — Repricing

Build:

```text
event-time prices
market excess returns
sector excess returns
long-term rerating
repricing classification
```

---

## Phase 4 — Reverse Expectations

Implement at least:

```text
reverse DCF
implied growth
implied margin
```

for relevant companies.

Architecture must support other domain-specific reverse models later.

---

## Phase 5 — Structured Research

Implement:

```text
Evidence Extractor
Causal Analyst
Expectations Analyst
External Validation Analyst
Survival / Reality Assessor
Adversarial Analyst
Research Synthesizer
```

External Validation must extract/store the underlying relationship evidence rather than infer strength from famous names. It must de-duplicate correlated validators and preserve point-in-time status.

Survival / Reality assessment must explicitly surface cash runway, financing/dilution, debt/capital needs, accounting/governance flags and ability to reach the relevant catalyst.

Strict schemas.

---

## Phase 6 — Reference Classes

Build initial historical event library.

Start narrow.

Examples:

```text
backlog acceleration
margin inflection
guidance revision
customer pilot -> commercial deployment
strategic investment with continuing exposure
material signed customer commitment
```

Do not attempt to solve every event category immediately.

---

## Phase 7 — Research Prioritization / EV Information

Implement:

```text
unknown identification
decision sensitivity
research-cost estimation
next-best-question
```

---

## Phase 8 — Underwriting / Forecasts

Implement:

```text
bull/base/bear
probabilities
valuation
forecast ledger
expectation calendar
survival gate integration
external-validation assessment
validated-asymmetry classification
```

The highest-confidence asymmetric bucket requires evidence that the thesis is both real **and still mispriced**. Large theoretical upside by itself must not promote an opportunity. `EMERGING_VALIDATION` remains researchable so the engine can identify opportunities before validation becomes fully obvious.

---

## Phase 9 — Decision Journal / Counterfactuals

Implement:

```text
old thesis vs new thesis
decision reason
counterfactual alternatives
opportunity cost
```

---

## Phase 10 — Portfolio Risk

Implement:

```text
holdings
driver clusters
shared assumptions
portfolio causal overlap
```

---

## Phase 11 — Outcome Evaluation

Implement:

```text
30d
90d
180d

fundamental
forecast
expectations
market
counterfactual
process
validation-resolution
survival-gate accuracy
validated-asymmetry class transitions
```

Evaluate whether validation/survival features improve precision, calibration, drawdown avoidance or opportunity capture versus simpler baselines. Do not preserve the added complexity merely because it sounds sensible.

---

## Phase 12 — State / Expectations Mispricing Engine

Only after reverse-expectations and evaluation infrastructure exist.

This prevents building another vibes scanner.

---

## Phase 13 — Cross-company graph

Add:

```text
supplier
customer
competitor
dependency
bottleneck
```

Generate second-order candidates.

---

## Phase 14 — Judgment Dataset

Formalize:

```text
human labels
model judgments
disagreements
outcomes
postmortems
```

---

## Phase 15 — Learned models

Only if evidence supports them.

Possible future targets:

```text
candidate relevance classifier
change materiality classifier
document triage
reference-class retrieval
```

Not autonomous stock selection.

---

# 74. First implementation milestone

Do NOT ask Claude to build the entire engine in one pass.

The immediate task remains:

> Inspect the existing repository and produce the architecture/migration documents.

Then implement only:

```text
PHASE 0
PHASE 0.5 framework
PHASE 1
```

Phase 1 must demonstrate:

```text
A historical query at T cannot access information published after T.
```

with automated tests.

---

# 75. Claude Code operational rules

Claude Code must:

- inspect before rewriting;
- preserve working behavior unless intentionally replaced;
- write tests before trusting integrations;
- make small reversible changes;
- document assumptions;
- stop on ambiguous methodology;
- never silently invent domain rules;
- never change methodology to make backtests look better;
- never promote external code merely because it is popular;
- never trust LLM output without schema validation;
- never overwrite historical thesis versions.

---

# 76. Claude Code is allowed to autonomously change

```text
implementation bugs
tests
performance
observability
error handling
data corruption
code organization
provider adapters
```

provided investment methodology does not change.

---

# 77. Claude Code may NOT autonomously change

```text
materiality rules
change definitions
repricing methodology
scenario methodology
expectations methodology
research ranking philosophy
validated-asymmetry methodology
validation evidence weighting / aggregation
survival-gate methodology
decision taxonomy
portfolio-risk methodology
learning labels
evaluation methodology
```

These require an RFC.

---

# 78. V2 Definition of Done

The architecture is functioning when:

1. Historical runs cannot see future information.

2. Every factual claim has provenance.

3. Data failures produce explicit degraded states.

4. External dependencies are replaceable.

5. Material OSS dependencies pass acceptance tests.

6. External documents cannot directly control privileged workflows.

7. Change Discovery operates independently from stock-price discovery.

8. Mispricing Discovery is a separate workflow.

9. Every change has a real prior/current baseline.

10. Repricing happens before expensive research.

11. Market expectations are numerically reverse-engineered wherever possible.

12. Company-specific reasoning can be compared with reference-class outcomes.

13. The system can identify the highest-value next research question.

14. Facts and inferences remain separate.

15. LLM output validates against schemas.

16. Every serious thesis includes falsifiable forecasts.

17. Expected events can fail to occur and trigger reconsideration.

18. Previous thesis versions remain immutable.

19. Decisions explicitly identify what new evidence caused the change.

20. Actions create counterfactual histories.

21. Portfolio risk reflects shared causal assumptions rather than ticker count.

22. System performance is compared against simple baselines.

23. Hidden historical evaluation is maintained.

24. Missed opportunities are sampled and audited.

25. Human labels are not treated as automatic truth.

26. Model judgments are not treated as automatic truth.

27. Model upgrades run through shadow evaluation.

28. Disagreement is preserved and surfaced.

29. Complexity that fails to produce measurable benefit can be removed.

30. Prestigious names or passive institutional ownership cannot independently create strong validation.

31. Validation evidence is stored at the relationship/evidence level and correlated validators are de-duplicated.

32. High theoretical upside cannot bypass a failed survival/reality gate.

33. A credible, validated company cannot be classified as validated asymmetry unless a meaningful expectations/mispricing gap remains.

34. `EMERGING_VALIDATION` opportunities remain discoverable for further research.

35. No component can execute trades.

Items 36-47 describe the success criteria for the approved V2.2 addendum (§81, `methodology_v2.2`, approved 2026-09-17 — `docs/METHOD_CHANGE_RFC_V2.2_ADVERSARIAL_DESIGN.md`). They are now part of the active Definition of Done as methodology requirements. Being "active" does not mean satisfied: each item should be treated as unmet until the relevant phase's own tests confirm it (see the Phase 1/3/4 adoption-gap audit for the items already-built phases can currently claim).

36. The system objective hierarchy prevents local metrics from silently becoming the system objective.

37. Historical evaluation preserves economically correct outcomes for corporate actions, delistings and disappeared securities.

38. Decision time, earliest executable time and evaluation entry price are frozen and cannot be confused with pre-information prices.

39. Uncertain public availability is represented explicitly and cannot silently pass a strict historical query.

40. Evidence lineage makes derivative reporting and dependence visible; repeated reporting is not counted as independent corroboration.

41. Reverse expectations can remain `UNDERIDENTIFIED` rather than manufacturing a precise scalar.

42. Methodology trials, failed variants, hidden-set exposure and lockbox retirement are preserved.

43. Reference-class alternatives and selection rationale are retained before a class supports a conclusion.

44. Scenario completeness is assessed separately from probabilities summing to 100%.

45. Outcomes distinguish attainable, factor-attributed and opportunity-set-relative performance from raw returns.

46. Research latency, thesis-specific horizons and rejected-idea sampling are evaluable.

47. Portfolio joint stress, sizing scope and long-only/short scope remain explicit and human-owned.

---

# 79. Immediate instruction to Claude Code

Use this exact sequence:

> Read this complete specification and inspect the existing repository before implementing major changes.
>
> Do not assume the current code matches the specification.
>
> Do not assume the specification requires a full rewrite.
>
> First produce:
>
> - `docs/current_system_audit.md`
> - `docs/target_architecture.md`
> - `docs/migration_plan.md`
> - `docs/data_model.md`
> - `docs/open_source_policy.md`
> - `docs/security.md`
>
> Identify every existing component as:
>
> - KEEP
> - REFACTOR
> - MIGRATE
> - REPLACE
> - DELETE
> - NEEDS REVIEW
>
> Then create the generic external-component evaluation framework:
>
> - adapter boundary;
> - acceptance-test interface;
> - shadow comparison mechanism;
> - structured component evaluation report.
>
> Do not yet adopt an open-source package merely because it appears useful.
>
> Then implement Phase 1 only:
>
> - stable company/security identifiers;
> - dated universe snapshots;
> - raw source-document storage;
> - provenance;
> - bitemporal information fields;
> - metric observations;
> - data-health monitoring;
> - leakage tests.
>
> Demonstrate with automated tests that:
>
> 1. future information cannot enter historical queries;
> 2. later restatements do not overwrite historical knowledge;
> 3. missing source data produces an explicit degraded/invalid state;
> 4. raw external text cannot modify trusted system instructions;
> 5. provider output can later be replaced without changing investment methodology.
>
> Do not implement:
>
> - an agent framework;
> - automated trading;
> - fine-tuning;
> - portfolio optimization;
> - a multi-agent debate system;
> - a full backtesting stack;
> - every open-source integration;
> - all research agents.
>
> Keep the initial implementation small, typed, testable and reversible.
>
> At the end of Phase 1, produce a checkpoint report containing:
>
> - what was implemented;
> - test results;
> - unresolved architectural risks;
> - data-provider limitations;
> - deviations from this specification;
> - recommendations for Phase 2.
>
> Do not begin Phase 2 automatically.

---

# 80. Final governing principles

### Principle 1

**The engine must be designed to discover when it is wrong.**

### Principle 2

**The system should not become more confident merely because more agents agree.**

### Principle 3

**External software may accelerate implementation but may not define investment truth.**

### Principle 4

**Our own historical judgments may also be wrong.**

### Principle 5

**Market prices are evidence, not answers.**

### Principle 6

**Price performance is not sufficient evidence that reasoning was correct.** Nor is the reverse: a loss is not sufficient evidence that reasoning was incorrect (made explicit under `methodology_v2.4`, §82.9 — profit does not prove good reasoning, and loss does not prove bad reasoning).

### Principle 7

**A missing expected event is information.**

### Principle 8

**Research attention is capital and should be allocated according to expected informational value.**

### Principle 9

**A complicated system must outperform a simpler system to justify its existence.**

### Principle 10

**Prestige is not validation.** Store the underlying economic, technical or contractual evidence and the validator's current exposure.

### Principle 11

**The accumulated dataset of evidence, forecasts, decisions, disagreements, errors and outcomes is the durable asset.**

---

# 81. V2.2 adversarial design addendum (approved)

**Status:** Approved by the user on 2026-09-17 (`docs/METHOD_CHANGE_RFC_V2.2_ADVERSARIAL_DESIGN.md`). `methodology_v2.2` became the active methodology version at that time, superseding `methodology_v2.1` — whose validated-asymmetry requirements (§9.1, §35.1-35.3) remain fully in force, unchanged. `methodology_v2.2` was itself superseded by `methodology_v2.4` on 2026-09-23 (§82); every control in this section remains binding, unchanged and unweakened, under `v2.4`. Approval activates these controls as binding methodology; it does not certify that they are implemented. §81.16 fixes phase placement; implementation status per phase is tracked in that phase's own checkpoint report, and a Phase 1/3/4 adoption-gap audit was performed alongside this approval.

**Source:** `investment_engine_adversarial_design_review_v2.2.md`, semantically integrated into this specification. The current pipeline remains:

```text
point-in-time data
→ deterministic facts/transforms
→ evidence
→ structured inference/research
→ expectations and valuation
→ scenarios / forecasts / thesis
→ structured decision support
→ human decision
→ frozen decision record
→ outcome evaluation
→ postmortem / learning
```

This addendum makes the architecture able to absorb the review's findings without creating parallel scoring systems, autonomous agents, autonomous capital allocation, or a replacement for the V2.1 methodology. New investment rules remain subject to §64-65 and §77.

## 81.1 Objective hierarchy

The engine must not optimize a component-local proxy by default. Its evaluation and governance hierarchy is:

1. Preserve epistemic integrity and point-in-time correctness.
2. Improve the quality and calibration of investment-relevant forecasts.
3. Improve human decision quality relative to the contemporaneous opportunity set.
4. Improve after-cost, risk-aware economic outcomes over sufficiently long samples.
5. Reduce research cost, only subject to 1–4.

Evidence quality, forecast calibration, thesis quality, discovery precision/recall, decision quality, realized returns, risk-adjusted returns and opportunity cost are separate evaluation dimensions. Candidate count, hit rate or raw return must not silently become the system objective. Final investment decisions remain human-owned (§40-41).

## 81.2 Historical market truth and security outcomes

Historical outcome evaluation must use economically correct security histories, including securities that later disappear from the active universe. The design therefore requires point-in-time, append-only records for:

```text
corporate_actions
security_return_observations
security_outcome_events
```

Where applicable, these records must represent split factors, cash and stock dividends, mergers and acquisitions, tender consideration, spin-offs and distributions, bankruptcies, delistings and delisting proceeds/returns, trading halts, ticker changes, share-class changes and security-to-company mappings. `security_return_observations` must state its adjustment and total-return methodology and preserve the underlying price/action observations. A missing terminal outcome or a delisted security is an explicit data state, never a silent exclusion.

The historical universe (§8) and the historical security outcome layer are separate: universe membership answers whether a security was eligible or discoverable then; outcome records answer what economically happened to that security afterward.

## 81.3 Decision time, executable time and evaluation entry

Decision-support and economic evaluation must distinguish:

```text
publicly_available_at or an availability envelope
analysis_started_at
decision_timestamp
market_session_state
earliest_executable_timestamp
evaluation_entry_price
execution_price_method
reference_execution_price
spread_slippage_assumption
liquidity_state
```

An after-hours release cannot be evaluated using a pre-release price. The engine does not execute trades, but every evaluated decision or counterfactual must use a frozen, realistically executable entry convention. Exact intraday execution rules, cost assumptions and market-impact models remain phase-local decisions until specified through the methodology process.

## 81.4 Uncertain public availability

`publicly_available_at` must not imply false precision. Where the exact public-availability instant cannot be established, preserve an availability envelope:

```text
public_availability_earliest
public_availability_latest
availability_precision = EXACT | BOUNDED | DATE_ONLY | UNKNOWN
availability_evidence
availability_confidence
```

`publicly_available_at` may be populated as the canonical exact value only when justified by the stated precision. Strict historical evaluation must exclude a record when its latest plausible availability is after the query time, and must label bounded or unknown availability rather than treating a guessed time as exact. Exploratory queries may use a documented looser policy, but that result is not a strict backtest result.

## 81.5 Evidence lineage and dependence

Source provenance must support dependence analysis across all evidence, not only external validators. Evidence and source records should preserve, where applicable:

```text
origin_source_id
derived_from_source_ids
evidence_independence_group
is_primary_observation
is_derivative_reporting
claim_directness
```

The lineage graph must make syndication, derived reporting, management-originated claims, common datasets, common counterparties and circular citations visible. Ten articles repeating one press release are one underlying evidence family unless independent origin is demonstrated. Corroboration must never be counted mechanically by document count. This extends §9.1's validator de-duplication rule without weakening the unnamed-counterparty rule.

## 81.6 Reverse expectations may be underidentified

Reverse-implied expectations (§24-25) must be able to return:

```text
identifiability_status = IDENTIFIED | PARTIALLY_IDENTIFIED | UNDERIDENTIFIED | MODEL_INAPPLICABLE
fixed_variables_and_justification
feasible_parameter_combinations_or_expectation_surface
sensitivity_ranges
alternative_model_results
model_disagreement
```

When multiple materially different parameter combinations explain the observed valuation, the output is a range, surface or sensitivity set. A numerical solver must not manufacture a single precise expectation merely because it can find one solution. The Expectations Analyst interprets this output; it does not invent the expectation.

## 81.7 Methodology trials and evaluation lockboxes

Repeated methodology experimentation is itself a source of historical overfitting. Persist a trial ledger, including failed trials, with at least:

```text
trial_id
hypothesis_or_proposed_change
methodology_version
features_rules_and_parameter_variants
datasets_and_periods_examined
evaluation_partition_ids
hidden_information_exposed
information_influencing_the_change
complexity_or_ablation_comparison
validation_results
final_decision
```

Evaluation partitions must also preserve creation, access/exposure history and `test_set_retired_at`. A hidden set that materially influences a methodology change is retired and replaced rather than treated as permanently hidden. The architecture supports multiple-testing and selection-bias caution without prescribing a particular statistical correction. §51-54's simple baselines, complexity attribution and blind evaluation remain required.

## 81.8 Reference-class selection integrity

Reference-class queries (§28-29) must record the ex-ante matching methodology, hierarchy/fallback rules, candidate classes considered where appropriate, inclusion and exclusion logic, sample sizes, time-window choice, selected class and rationale, point-in-time reconstructability, and sensitivity to other reasonable classes. Matching inputs used for a historical run must themselves be knowable at the original event time. The system must make cherry-picking detectable.

The following bind the `REFERENCE_CLASS_QUERY` (§28) itself, not merely how a selection is later reported:

- The historical case universe (`candidate_case_universe`) a query draws from must be defined and frozen as part of the ex-ante query — never arbitrarily assembled, extended or narrowed at selection time.
- Success/failure evaluation must be bound to the query's own preregistered specification via an immutable `success_rule_id`; an outcome determination is valid evidence only for the specification whose success-rule identity it was evaluated under. A `success_rule_id` identifies a specific, immutable success-rule definition — not merely an arbitrary label — and the same `success_rule_id` must not denote different success definitions or outcome-resolution semantics across specifications; reusing a `success_rule_id` across specifications is valid only when the underlying success rule is genuinely the same.
- Any inclusion rule, exclusion rule or minimum-data rule that affects which cases are selected must have a typed, enforceable representation as part of the query — descriptive text alone does not satisfy this requirement.
- An alternative-class `materiality_threshold`, if preregistered, is frozen as part of the query and must not be substituted after results are observed. If no threshold was preregistered, materiality remains explicitly unassessed rather than inferred after the fact. A persisted reference-class result must be validated against its own referenced query at storage time, including exact equality of this frozen `materiality_threshold`; storage must refuse to persist a result that carries a different threshold than the one preregistered in the query it references.

These requirements bind what must be preregistered and frozen, not how matching, weighting, shrinkage or minimum-sample sufficiency are ultimately decided: the exact matching method, any similarity weights, any shrinkage rule, and the default minimum sample-size policy all remain unresolved methodology decisions.

## 81.9 Scenario completeness and omitted risk

Bull/base/bear probabilities summing to 100% do not establish completeness. Scenario sets (§36) must carry an explicit completeness/omitted-risk assessment that considers material applicable states such as financing failure, unexpected dilution, fraud or accounting failure, regulatory change, litigation, customer loss or concentration, supply constraints, competitive disruption, timing delay, technological failure and macro/regime shocks.

The check may identify an `OTHER/TAIL` state or document why a material omitted state is not applicable. It must preserve probability anchors, reference-class priors, company-specific adjustments, probability uncertainty and tail-loss mechanisms. It must detect material omissions without mechanically generating dozens of scenarios.

## 81.10 Validation verifies reality, not attractiveness

V2.1 external validation (§9.1, §35.2) remains evidence about whether a company or product is real and has been independently assessed. It must remain separate from:

```text
economic quality of the relationship
survival / financing burden
valuation / mispricing
payoff asymmetry
```

For example, a large customer commitment can validate product reality while creating poor margins, capex or working-capital stress, concentration, cancellation risk, unfavorable pricing or new financing needs. Future validation records should therefore preserve validator incentives/conflicts, termination rights, pricing and margin economics, capex/working-capital burden, concentration, counterparty credit quality, exclusivity and later exit/reversal. Validation cannot automatically increase investment attractiveness.

## 81.11 Attainable returns and common-risk attribution

Outcome evaluation (§56) must distinguish observed or gross theoretical returns from realistically attainable results. The model must have room for signal-to-action delay, bid/ask, slippage, commissions or other trading costs, liquidity, market impact and borrow costs if shorts are ever approved. Taxes remain out of scope unless explicitly added later.

Where applicable, evaluation should report market, sector, size, growth/value, momentum and other reasonable systematic exposures, plus matched-peer, reference-class, cash/risk-free and contemporaneous-opportunity-set comparisons. No single canonical factor model is selected here; the purpose is to avoid equating raw return with stock-selection skill.

## 81.12 Research timing, opportunity set and rejected ideas

Research outputs must preserve when they became usable, not only when a question was opened. Research evaluation must distinguish correctness from timeliness and record information latency, deadline, catalyst window and value-of-delay where relevant.

Opportunity-cost comparisons must use the historical opportunity set that was realistically eligible and discoverable at the decision time. Rejected and non-promoted candidates must be audited through a frozen, statistically sensible sampling rule, including ordinary rejected ideas rather than only spectacular historical winners. Audit outcomes must distinguish good rejection, missed discovery, bad ranking, insufficient data, incorrect thesis rejection and hindsight-only visibility.

Four record types implement this and must remain structurally separate — research timing facts, value-of-delay interpretation, the frozen rejected-idea sampling rule (and its resulting draw), and the later realized-outcome audit are never merged into one object, so that observing a later outcome can never retroactively rewrite an earlier timing fact or an already-frozen sample.

**Research timing:**

```text
RESEARCH_TIMING_RECORD
research_timing_id
run_id
methodology_version
company_id
security_id
subject_kind
subject_id
research_opened_at
controlling_evidence_ids
evidence_availability_earliest
evidence_availability_latest
evidence_availability_precision = EXACT | BOUNDED | DATE_ONLY | UNKNOWN
evidence_available_at
analysis_completed_at
usable_at
as_of_time
detected_at
ingested_at
recorded_at
```

`subject_kind`/`subject_id` are an opaque reference to whichever research artifact this timing describes (a `CausalAnalysis`, `ResearchSynthesis`, `ReferenceClassSelectionResult`, `InsideOutsideComparison`, or a later thesis object, §39) — never a duplicated copy of that artifact's own fields. `research_opened_at` is when the question was first raised.

Evidence availability reuses §81.4's envelope rather than a parallel model: `controlling_evidence_ids` preserves which real evidence records' availability controls this research result (a reference, never a copy — the underlying records carry their own `availability_evidence`/`availability_confidence`, per §81.4, and are not restated here). `evidence_availability_earliest`/`evidence_availability_latest`/`evidence_availability_precision` are the aggregated envelope across those records (e.g., the latest of their own latest-plausible-availability bounds, when the controlling set has more than one member); `evidence_available_at` — a single canonical exact instant — may be populated only when `evidence_availability_precision = EXACT`, exactly as §81.4 permits `publicly_available_at` to be exact only when justified. Bounded or unknown availability must retain its earliest/latest envelope rather than being collapsed to a guessed timestamp. Strict historical timing reconstruction must use `evidence_availability_latest` (the latest plausible bound, never the earliest or the exact field) and must exclude the record from a query whose `as_of` predates it; `UNKNOWN` precision is never treated as precise and is never treated as confirming availability by any given query time, matching §81.4's own "must not treat a guessed time as exact." Evidence may legitimately have become public before the research question was opened — there is no requirement that `research_opened_at <= evidence_availability_earliest`.

**Evidence-envelope dependency.** This envelope is the approved contract regardless of what today's evidence repositories can produce, but a producer must not overstate what those repositories can currently support. A source whose only asserted fact is a single exact `publicly_available_at` (as in the currently implemented evidence models) may legitimately populate `evidence_availability_precision = EXACT` with `evidence_availability_earliest = evidence_availability_latest = evidence_available_at` — that is an honest `EXACT` assertion, not a fabrication. It must not, however, be used to manufacture a `BOUNDED`/`DATE_ONLY`/`UNKNOWN` envelope: those precisions require genuine upstream uncertainty information that an exact-only source does not carry. A producer that automatically resolves `controlling_evidence_ids` spanning multiple evidence types into one aggregated envelope is only fully enabled once the corresponding upstream §81.4 availability-envelope interfaces actually exist and expose that uncertainty; until then, no component may claim to deterministically validate evidence-availability semantics the current repositories cannot actually provide. If the controlling availability is genuinely `UNKNOWN` and no defensible `evidence_availability_latest` exists, none may be invented — the research must not be treated as historically confirmed usable by any given `as_of`, matching §81.4's own refusal to treat a guessed time as exact.

`analysis_completed_at` (when the analytical output was produced) must not precede `research_opened_at`, and must not precede `evidence_availability_latest` for any evidence the analysis actually claims to rely on — an analysis cannot be complete before the evidence it depends on was knowable. `usable_at` (when the result became actually usable for a decision — e.g. pending independent verification or a required disclosure lag) must be `>= analysis_completed_at`. These four-plus-envelope facts are independently meaningful; collapsing them loses exactly the correctness-versus-timeliness distinction this section requires. They are distinct from, and orthogonal to, §81.3's execution-timing chain (`analysis_started_at`/`decision_timestamp`/`earliest_executable_timestamp`): §81.3 governs when a decision could be acted on in the market; `RESEARCH_TIMING_RECORD` governs when the research itself moved through its own lifecycle.

**Value-of-delay interpretation:**

```text
VALUE_OF_DELAY_ASSESSMENT
value_of_delay_id
run_id
methodology_version
company_id
security_id
research_timing_id
deadline_at
catalyst_window_start
catalyst_window_end
delay_status
rationale
as_of_time
detected_at
ingested_at
recorded_at
```

References its `RESEARCH_TIMING_RECORD` by id rather than copying its timestamps. `deadline_at` (a hard decision deadline, if one exists) and `catalyst_window_start`/`catalyst_window_end` (the expected window during which a catalyst is anticipated) are preserved as explicit facts, consistent with §39's `catalysts` field and §38's expectation-calendar windows — this assessment interprets them for the timing question, it does not replace either. When both `catalyst_window_start` and `catalyst_window_end` are present, `catalyst_window_start` must not be after `catalyst_window_end`.

`delay_status` is derived deterministically and unambiguously from exactly `deadline_at`, `catalyst_window_end` and `as_of_time` — no other input:

1. Let the applicable closing times be whichever of `deadline_at`/`catalyst_window_end` are non-null.
2. If neither is present, `delay_status = NO_HARD_DEADLINE`.
3. Otherwise let `effective_closing_at` be the earlier of the applicable closing times (if only one is present, that one).
4. `delay_status = WINDOW_OPEN` if `as_of_time < effective_closing_at`; otherwise `delay_status = WINDOW_CLOSED`.

`catalyst_window_start` is a preserved timing fact only — it never enters this derivation and never creates a fourth, hidden status. This phase defines exactly these three states; no "window closing soon" state or threshold exists, and none is to be added. This assessment never computes a numeric expected value of waiting — `EV_INFORMATION_PRIORITY` (§30) remains the only sanctioned research-prioritization output, and only over unresolved unknowns, never over a single already-analyzed thesis's own timing.

**Frozen rejected-idea audit sampling:**

```text
REJECTED_IDEA_AUDIT_SAMPLE
audit_sample_id
run_id
methodology_version
population_definition
population_window_start
population_window_end
sampling_method
stratification_rules
sample_size_target
random_seed
preregistered_at
```

```text
REJECTED_IDEA_AUDIT_DRAW
audit_draw_id
audit_sample_id
eligible_population_candidate_ids
eligible_population_hash
population_size_at_draw
sampled_rejected_candidate_ids
drawn_at
as_of_time
detected_at
ingested_at
recorded_at
```

Mirrors §81.8's own preregister-then-select discipline: `REJECTED_IDEA_AUDIT_SAMPLE` is the frozen, ex-ante rule — `population_definition` (what counts as "rejected/non-promoted," e.g. every `human_decision` of `AVOID`/`NO_ACTION`/an expired `WATCH`, §81.14), `sampling_method`, `stratification_rules` (if any, must have a typed, enforceable representation — descriptive text alone does not satisfy this requirement, generalizing §81.8's own inclusion/exclusion-rule discipline), and a frozen `random_seed`, all fixed before the population is drawn from.

`REJECTED_IDEA_AUDIT_DRAW` freezes the exact eligible population, not only its size — this is the core anti-cherry-picking boundary. `eligible_population_candidate_ids` is the canonical, deterministically ordered (ascending by candidate id) tuple of every candidate that satisfied `population_definition`/the population window as of `drawn_at`; `eligible_population_hash` is a stable content hash over that exact tuple, for tamper-evident reproducibility without requiring every consumer to re-diff the full list. `population_size_at_draw` must equal `len(eligible_population_candidate_ids)` exactly — a persisted draw whose stated size does not match its own frozen population is invalid. Every id in `sampled_rejected_candidate_ids` must be a member of `eligible_population_candidate_ids`. Population membership is determined solely by `population_definition` and the point-in-time-eligible candidate facts as of `drawn_at` — never by any candidate's later-realized outcome, which does not exist at draw time in any code path the draw is given access to. A `REJECTED_IDEA_AUDIT_DRAW` is permanent once persisted, exactly like every other frozen preregistration/selection record in this specification: no candidate may be added to, or removed from, an already-persisted draw's eligible population or sample on the basis of what was later learned about it, and a later, better-informed re-draw is always a new `REJECTED_IDEA_AUDIT_DRAW` (a new id), never a mutation of an existing one. Storing the full eligible population (not only its size or hash) is what makes the draw reproducible and auditable: given the same frozen `REJECTED_IDEA_AUDIT_SAMPLE` and the same `eligible_population_candidate_ids`, re-running the sampling method below must deterministically reproduce the exact same `sampled_rejected_candidate_ids`. Ordinary rejected ideas must be included on the same terms as any other population member — a sample restricted to, or weighted toward, spectacular historical winners does not satisfy this requirement.

**Population source integrity.** A production `REJECTED_IDEA_AUDIT_DRAW` construction path must not accept an arbitrary caller-supplied `eligible_population_candidate_ids` list as its source of truth — that would let the population itself be cherry-picked at draw time, exactly the failure mode §81.8 already forecloses for `candidate_case_universe` (never caller-supplied at selection time either). The eligible population must instead be deterministically derived from real, persisted candidate/decision records, by applying the already-frozen `population_definition`, `population_window_start`/`population_window_end` and `drawn_at` against that source repository; only the resulting ids are then frozen into `eligible_population_candidate_ids` and sampled via `SIMPLE_RANDOM_HASH_V1`. Storage-time validation of population/sample/hash internal consistency is necessary but not sufficient: it confirms whatever population was supplied is internally coherent, not that the population was honestly derived from the real source repository rather than hand-assembled. See "Implementation staging" below for when a production population-builder/drawer that actually enforces this derivation can exist.

**Initial sampling method.** `sampling_method` is a closed vocabulary. For the initial V2.2 implementation, `SIMPLE_RANDOM_HASH_V1` is the one fully specified, required method — a versioned, hash-ranked sampling-without-replacement procedure with no dependence on runtime PRNG behavior:

1. Canonicalize `eligible_population_candidate_ids` by sorting ascending as strings.
2. For each candidate id, compute `digest = SHA-256(UTF8(random_seed) + b"|" + UTF8(candidate_id))`.
3. Rank the canonicalized ids ascending by `digest` (interpreted as a big-endian unsigned integer), breaking any tie (a practical impossibility at SHA-256 width, but defined for total determinism) by ascending candidate id.
4. Select the first `min(sample_size_target, population_size_at_draw)` ids from that ranked order as `sampled_rejected_candidate_ids`.

`STRATIFIED_RANDOM` and `SYSTEMATIC` remain named, reserved vocabulary values for a future methodology addition — they are not implemented by this phase and must not be treated as available until their own sampling semantics and any typed stratification-rule representation are canonically specified. A `REJECTED_IDEA_AUDIT_SAMPLE` preregistering `sampling_method = SIMPLE_RANDOM_HASH_V1` need not populate `stratification_rules` at all.

**Later realized-outcome audit:**

```text
REJECTED_IDEA_AUDIT_RECORD
audit_record_id
audit_draw_id
rejected_candidate_id
company_id
security_id
original_decision_reference_id
original_reasoning_reference_ids
opportunity_set_snapshot_reference
audit_outcome
audit_rationale
outcome_evidence_reference_ids
evaluated_at
as_of_time
detected_at
ingested_at
recorded_at
model_name
model_version
prompt_version
input_hash
```

Produced strictly after `REJECTED_IDEA_AUDIT_DRAW` is already frozen, and only for the ids that draw already fixed — evaluating a candidate is never itself license to add it to, or remove another candidate from, the sample. `original_decision_reference_id` references the original rejection's own top-level recorded decision (e.g. a thesis object's `decision_reason`, §39) by id — never copied or restated. `original_reasoning_reference_ids` goes further: the specific, fine-grained pieces of the original reasoning the audit actually relies on (e.g. specific causal edges, findings, or claims that composed the rejection) — a bare top-level decision id is not sufficiently specific to ground an audit finding, exactly as a bare `synthesis_id` is not sufficiently specific to ground a §29 disagreement (§81.18). `outcome_evidence_reference_ids` is the equivalent fine-grained citation into the later evidence actually available. `opportunity_set_snapshot_reference` links to the historical opportunity set that was realistically eligible and discoverable at the original decision time (§81.2's historical universe, formalized as a snapshot artifact in Phase 9, §81.16); Phase 7 reserves this linkage without building snapshot construction itself.

`audit_outcome` is exactly one of:

```text
GOOD_REJECTION
MISSED_DISCOVERY
BAD_RANKING
INSUFFICIENT_DATA
INCORRECT_THESIS_REJECTION
HINDSIGHT_ONLY_VISIBILITY
```

The six are mutually distinguished by the candidate's original workflow stage, checked in this order, so overlapping labels are never chosen arbitrarily:

1. Was the candidate realistically discoverable/eligible from information available at the time at all? If not — `HINDSIGHT_ONLY_VISIBILITY`. The missed value was visible only in hindsight; it is never used to excuse a `MISSED_DISCOVERY`/`INCORRECT_THESIS_REJECTION`/`BAD_RANKING` finding merely because the later outcome was large.
2. Is there enough evidence, now or as of the original decision, to judge the remaining question at all? If not — `INSUFFICIENT_DATA`. A legitimate, first-class outcome, never a forced classification into one of the others.
3. Was the candidate ever surfaced or meaningfully considered by the research process? If not (though realistically discoverable) — `MISSED_DISCOVERY`.
4. Was the candidate surfaced/considered but improperly deprioritized relative to the contemporaneous research queue/opportunity set, without ever reaching an explicit rejection decision (§30-31)? — `BAD_RANKING`.
5. Was the candidate explicitly evaluated and rejected? If the rejection reasoning itself was materially wrong — `INCORRECT_THESIS_REJECTION`. If the rejection process/reasoning was sound — `GOOD_REJECTION`, even if the later realized outcome happened to be favorable; realized price/outcome alone can never determine or override this category.

This taxonomy is closed; no numeric research-quality score, hit rate or single audit metric is derived from it here. `audit_rationale` must cite the specific `original_reasoning_reference_ids` and `outcome_evidence_reference_ids` it is actually grounded in — deterministic validation must verify both citation sets resolve to real records, per the same grounding discipline §81.18 already requires of the §29 comparator — never freestanding prose, never an invented reference.

The §33.6 Postmortem Analyst (never a new, additional LLM role) performs this classification where genuinely semantic judgment is required: distinguishing "the reasoning was flawed" from "the outcome was merely unlucky or unknowable" cannot be reduced to a numeric rule without inventing an arbitrary one, matching §29's own reasoning for why its narrow comparator role exists. It must never judge merely from price/outcome magnitude alone (§33.6's own existing constraint), never resolve `INSUFFICIENT_DATA` into a forced classification, and never introduce a BUY/SELL/HOLD, sizing, expected-value, Validated-Asymmetry or scenario-probability concept — the same denylist discipline every other LLM role in this specification already applies.

**Dependency boundary.** This phase defines `REJECTED_IDEA_AUDIT_RECORD`'s typed contract and integrity rules now; it does not fabricate the decision, opportunity-set or market-outcome infrastructure those rules reference. `original_decision_reference_id`/`original_reasoning_reference_ids` presuppose a real, queryable decision/reasoning store (a Thesis object and decision taxonomy, §39/§81.14) and `opportunity_set_snapshot_reference` presupposes Phase 9's opportunity-set snapshot construction — neither exists yet. A fully grounded producer of `REJECTED_IDEA_AUDIT_RECORD` can only run once its referenced original-decision and outcome-evidence repositories actually exist and are populated.

**Implementation staging.** The first Phase 7 implementation slice may safely build, now: the typed `RESEARCH_TIMING_RECORD` schema, its immutable repository, and the internal ordering validation above; the deterministic `VALUE_OF_DELAY_ASSESSMENT`; the typed `REJECTED_IDEA_AUDIT_SAMPLE`; the immutable `REJECTED_IDEA_AUDIT_DRAW` schema and repository, including population/sample/hash internal-consistency validation; and the `SIMPLE_RANDOM_HASH_V1` deterministic sampling primitive with its own reproducibility validation (re-running it against the same frozen inputs must reproduce the same sample). It must defer: a production rejected-population builder/drawer that actually derives `eligible_population_candidate_ids` from a real source repository, until persisted decision/candidate infrastructure (§39/§81.14) exists to derive it from; automatic, general evidence-envelope resolution across arbitrary `controlling_evidence_ids`, until the upstream §81.4 availability-envelope interfaces those evidence types would need actually exist; and the semantic `REJECTED_IDEA_AUDIT_RECORD` producer, until its original-decision/reasoning and outcome-evidence dependencies exist and are populated. None of this changes the approved sampling algorithm, audit taxonomy, value-of-delay derivation, or timing schema — it only states when each piece may be safely and honestly built.

## 81.13 Thesis horizons and duration-aware value

Standardized 30/90/180-day snapshots remain useful operational views, but every thesis must preserve its primary evaluation horizon, expected catalyst window and expected fundamental realization period. Outcome evaluation must not choose a favorable horizon after the result is known.

Where appropriate, forecasts and opportunity comparisons must retain enough information to distinguish the same expected return over six months from over five years. The exact annualization convention remains a phase-local methodology decision.

## 81.14 Portfolio dependence, sizing and scope

Portfolio risk (§44-45) must eventually support shared fundamental drivers, shared funding/liquidity dependencies, common customer/counterparty exposure, common factor exposure and simple joint stress scenarios. A shared-driver label is not a complete dependence model, and this requirement does not authorize a portfolio optimizer.

The system may provide structured sizing-relevant information and evaluate human sizing decisions retrospectively. It must preserve current weight, proposed/actual weight, thesis-specific downside, shared-driver exposure, liquidity, concentration, sizing rationale and human override where sizing is in scope. Final sizing remains human-owned.

The initial decision taxonomy is long-oriented (`BUY/ADD/HOLD/TRIM/EXIT/WATCH/AVOID/NO_ACTION`). Short-enabled analysis is deferred and must not enter implicitly; if added, it requires separate actions, borrow and recall economics, different loss mechanics and dedicated risk treatment.

## 81.15 Evaluation protocol and regime-warning discipline

Phase 11 evaluation must support expanding or rolling walk-forward folds, out-of-time reporting, purge/embargo handling when outcome windows overlap, regime/subperiod reporting, uncertainty intervals where appropriate, a final untouched lockbox and comparison against simpler baselines. The final lockbox must not be repeatedly consulted during methodology development.

The plan-level Regime/Crash Warning Monitor remains separate from company thesis deterioration, valuation/expectations deterioration and shared-driver portfolio risk. It remains human-review only. It may become a core signal only after evaluation of warning frequency, false positives, lead time, conditional drawdown information, calibration, behavior across regimes, drawdowns avoided and opportunity cost from defensive reactions. Until then it is informational context.

## 81.16 Phase placement and implementation constraints

The additions are staged without changing the core pipeline:

| Phase | V2.2 design responsibility |
|---|---|
| Phase 1 | Preserve availability uncertainty, source/evidence lineage, security identity and corporate-action-ready outcome interfaces. No scoring is added. |
| Phase 3 | Resolve event overlap, session state and contamination flags before return evaluation is treated as economically interpretable. |
| Phase 4 | Add consensus vintages, valuation-model applicability and `UNDERIDENTIFIED` expectation outputs. |
| Phase 5 | Add causal-edge epistemic strength and validation economics/incentives while preserving V2.1 validator independence and unnamed-counterparty rules. |
| Phase 6 | Pre-register reference-class construction, alternatives and sensitivity before selecting a class; then compare the selected outside view against an existing inside-view `ResearchSynthesis` (§29). |
| Phase 7 | Add research latency, value-of-delay and frozen rejected-idea audit sampling. |
| Phase 8 | Add scenario completeness, thesis-specific horizons and duration-aware forecast fields. |
| Phase 9 | Add executable-time conventions, attainable-return assumptions and opportunity-set snapshots. |
| Phase 10 | Add simple joint portfolio stress and dependence dimensions. |
| Phase 11 | Add market-truth outcomes, factor attribution, walk-forward/lockbox evaluation, trial-history awareness and regime-warning decision-value tests. |

No item in this addendum requires an agent framework, distributed service, message queue, autonomous trading, autonomous capital allocation or a blanket external-component integration. New methodology choices remain governed by §64-65, §77 and the V2.2 RFC.

## 81.17 Required adversarial test families

The appropriate later phases must cover at least:

```text
delisted security and corporate-action-adjusted outcome
after-hours event and next executable price
uncertain source availability
many derivative reports from one originating source
genuinely independent corroboration
underidentified reverse valuation
prestigious validator with poor economics
unnamed counterparty with real contractual economics
reference-class conclusion changed by reasonable alternatives
historical winner correctly rejected with contemporaneous information
historical loser that looked compelling contemporaneously
promoted candidate plus sampled rejected candidate
raw return explained by common-factor exposure
correct thesis realized too slowly
correct research delivered after repricing
crash warning with high false-positive opportunity cost
```

These are golden, regression, blind or evaluation cases as appropriate; they are not a requirement to fabricate data or implement all future components now.

## 81.18 Inside-view / outside-view comparison integrity

The §29 comparison (`INSIDE_OUTSIDE_COMPARISON`) binds an existing Phase 5 `ResearchSynthesis` and an existing Phase 6 `ReferenceClassSelectionResult` and must not become a parallel source of investment conclusions:

- The comparison references its inside-view (`research_synthesis_id`) and outside-view (`reference_class_selection_result_id`) source records by id only. Both remain immutable and independently retrievable; the comparison must not copy, recompute, or restate their underlying reasoning, findings, disagreements, statistics, or exclusion reasons — only cite them.
- The referenced `ResearchSynthesis` and `ReferenceClassSelectionResult` must both actually exist and must each match the comparison's own `company_id`/`security_id`. A cross-company or cross-security pairing is invalid and must be rejected outright — never semantically interpreted as an `AGREEMENT`/`DISAGREEMENT`/`INSUFFICIENT_REFERENCE_CLASS` judgment. A `None` `company_id` or `security_id` on the reference-class side is never a silent wildcard match: an intentionally unscoped `ReferenceClassSpecification`/`ReferenceClassSelectionResult` (one that omits a company_id and/or a security_id) may only be compared against a `ResearchSynthesis` when the resolved specification's `context_research_synthesis_id` is explicitly set to that exact `synthesis_id` — this existing, previously audit-only field becomes the explicit binding a caller must preregister for an unscoped comparison to be valid at all. This binding closes an absent scope dimension only; it never overrides an explicit `company_id`/`security_id` present on both sides that actually conflicts. Absent this explicit binding, an unscoped result is not comparable to any `ResearchSynthesis`.
- Each disagreement's inside-view reference must be a specific `SynthesisFinding.finding_id`, or a causal-edge id already carried by the referenced `ResearchSynthesis`'s own findings/disagreements — resolving these never requires a new dependency on a `CausalAnalysisRepository`, since the synthesis already carries them inline; the bare `synthesis_id` alone is not sufficiently specific to ground a disagreement. Its outside-view reference must identify both a specific `CandidateClassResult.class_id` and the specific named statistic being contrasted — never the statistic's numeric value, which remains solely on the immutable `ReferenceClassSelectionResult` and must never be copied into the comparison record. Deterministic validation must resolve both the cited class_id and the cited statistic name against the real referenced `ReferenceClassSelectionResult`, never merely check they look well-formed in isolation.
- Point-in-time integrity binds the comparison itself: neither referenced record may contain or reflect information later than the comparison's own `as_of_time`. The comparison preserves each source record's own already-established point-in-time boundary rather than letting later information leak backward into an earlier comparison.
- Deterministic validation/storage must independently re-check the entity/security correspondence and point-in-time constraints above against the actual referenced `ResearchSynthesis`/`ReferenceClassSelectionResult` records — never trust a copied id, `company_id`/`security_id`, or timestamp supplied by model output or by the caller alone.
- The comparator must deterministically resolve the exact `ReferenceClassSpecification` referenced by the supplied `ReferenceClassSelectionResult.reference_class_query_id`. That specification is used only to interpret the meaning of the outside-view statistics and reference question (`reference_question`, `outcome_definition`, `success_definition`/`success_rule_id`, `outcome_horizon_description`, `outcome_resolution_rule`) — the comparator/model may not select, substitute, invent, or alter which specification applies.
- Deterministic validation/storage must verify that the resolved specification is exactly the one referenced by the supplied selection result's own `reference_class_query_id` — never a different, model-suggested, or otherwise substituted specification. Point-in-time, entity, and security integrity (above) apply to this resolution as well: the specification is reached only through the same already-validated `reference_class_query_id` link the result itself was checked against at storage (§81.8), never re-derived or looked up independently.
- Semantic grounding may cite the resolved specification's own fields needed to interpret the outside view, but the comparison must still never recompute, alter, or restate the reference-class result's own statistics — resolving the specification's meaning is not license to touch its numbers.
- `comparison_state = INSUFFICIENT_REFERENCE_CLASS` is determined solely by the referenced `ReferenceClassSelectionResult.status`; the comparison layer must not independently infer it or upgrade it to `AGREEMENT`/`DISAGREEMENT`.
- `AGREEMENT`/`DISAGREEMENT` describe only the relationship between the two views — never a combined confidence score, a probability, a recommendation, a position size, an expected-value estimate, or a Validated-Asymmetry classification.
- No mechanical averaging or numeric blending of inside-view content with outside-view statistics is permitted (§29).
- A `DISAGREEMENT` preserves the disagreement as a research prompt (§29) rather than resolving it in favor of either view; `disagreements`/`unresolved_questions` record what specifically disagrees, not a resolution.
- Any semantic judgment performed by the §33.7 comparator role must be grounded exclusively in the exact supplied `ResearchSynthesis`, the exact supplied `ReferenceClassSelectionResult`, and the exact `ReferenceClassSpecification` deterministically resolved through that result's `reference_class_query_id` — no other source or specification may be introduced, and the resolved specification's fields may only interpret the outside-view's meaning, never recompute, alter, or substitute the persisted reference-class result. Deterministic, itemized validation (§34) rejects: any source id not among those three records; any restated statistic or status inconsistent with what the referenced records themselves persist; and any BUY/SELL/HOLD, sizing, expected-value, Validated-Asymmetry, or scenario-probability content appearing in the output.
- This comparison introduces no new investment methodology: Validated-Asymmetry classification (§35.3), scenario probabilities (§36), expected value (§30), position sizing (§81.14), and trading remain governed entirely by their own sections, untouched by this contract.

---

# 82. V2.4 compressed-core architecture addendum (approved)

**Status:** Approved by the user on 2026-09-23 (`docs/METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md`). `methodology_v2.4` is the active methodology version, superseding `methodology_v2.2` directly (`methodology_v2.3` was never adopted as an active version — §64). All `v2.1`/`v2.2` requirements (§9.1, §35.1-35.3, §81) remain fully in force, unchanged. This addendum canonicalizes a domain-classification axis, an influence vocabulary, and a small number of genuinely new or extended invariants; it does not authorize implementation of any compressed-core primitive — see §82.10. Approval is a methodology-status change, not an implementation-completeness claim.

**Source:** `docs/rfcs/ARCHITECTURE_REVISION_RFC_V2_4_COMPRESSED_CORE.md` (compressed design source — not itself canonical in full; adopted only to the extent this addendum states) and `docs/ARCHITECTURE_V2_4_RECONCILIATION.md` (reconciliation against current implementation), both referenced, not duplicated, by this addendum. The current pipeline (§81's own source statement) is unchanged by this addendum.

## 82.1 Six-domain architectural classification (not a phase system)

A classification axis answering "where does this capability conceptually belong," orthogonal to the existing Phase 0-15 build sequence (§73), which answers "when is it built":

```text
DISCOVERY & ATTENTION
→ EVIDENCE & RESEARCH
→ MODELS & UNDERWRITING
    [ WORLD / CAUSAL MODEL → MARKET EXPECTATIONS → UNDERWRITING / FORECASTS → TEMPORAL OPPORTUNITY ]
→ DECISION & PORTFOLIO
→ OUTCOME & LEARNING
→ GOVERNANCE
```

Four independent questions, never conflated:

```text
domain                    -> where a capability belongs
build phase                -> when it is implemented (§73)
methodology version        -> which governing rules apply (§64)
schema/artifact version    -> which representation existed
```

No completed phase is renumbered or reordered by this classification. `docs/ARCHITECTURE_V2_4_RECONCILIATION.md` §F maps every currently shipped package onto this axis without moving, renaming, or reordering any existing file, class, or test:

| Domain | Current packages (illustrative, not exhaustive) |
|---|---|
| Discovery & Attention | `change_discovery` (discovery half, complete); `research_timing` (timing/audit half, partial) |
| Evidence & Research | `point_in_time`; `research` (Phase 5's seven analyst roles) |
| World / Causal Model | `research.causal`/`causal_analyst`; `reference_class`; `inside_outside_view` |
| Market Expectations | `expectations` (reverse-DCF); `research.expectations`; `forecasts.mispricing` |
| Underwriting / Forecasts | `underwriting`; `forecasts` |
| Temporal Opportunity | `research_timing.timing`/`value_of_delay`; `forecasts.catalyst_alignment` (partial coverage of the temporal clocks named in §82.9 — most are not yet distinctly represented) |
| Decision & Portfolio | `decision`; `counterfactuals`; `portfolio` |
| Outcome & Learning | `research_timing.rejected_idea_audit` (the one partial exception; otherwise unbuilt) |
| Governance | `external_components` (component-level); §64-65, §77 (methodology-level, procedural) |

The pre-existing, self-documented ordering conflict between §73's Phase 0-15 roadmap and `docs/IMPLEMENTATION_PLAN.md`'s architecture-diagram ordering (`docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md` §0) is not resolved by this classification and must not be treated as resolved by it.

## 82.2 Invariant reconciliation (I1-I12)

The compressed-core RFC's twelve invariants are adopted by reference where an equivalent rule is already canonical, and by new or extended text only where genuinely new. Full field-by-field reconciliation: `docs/METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md`. Summary:

| Invariant | Disposition | Canonical anchor |
|---|---|---|
| I1 point-in-time truth | already canonical | §3.1; `data_model.md` §2.1 |
| I2 category separation | already canonical | §2; §3.2; `data_model.md` §1 |
| I3 cognition is not evidence | already canonical, reaffirmed | §2 ("HUMAN BELIEF ≠ GROUND TRUTH", "LLM CONFIDENCE ≠ EVIDENCE QUALITY"); §82.3 |
| I4 UNKNOWN is first-class | already canonical, vocabulary extended | §3.3 |
| I5 immutability | already canonical | append-only convention, `data_model.md` |
| I6 evidence independence demonstrated, not counted | already canonical | §9.1; §80 Principle 2 |
| I7 downstream cannot contaminate upstream truth | new (already empirically true; now binding) | §82.4 |
| I8 influence is explicit | new | §82.5 |
| I9 methodology is governed | already canonical | §64-65 |
| I10 complexity must earn incremental value | already canonical | §3.5; §80 Principle 9 |
| I11 outcome does not rewrite reasoning quality | already canonical, generalized | §80 Principle 6 |
| I12 no autonomous trading | already canonical | §1; §41; §78 item 35 |

## 82.3 Reaffirmation: cognition is not evidence

Restated explicitly for direct citation by any future influence-vocabulary or perspective-record work, per §2's existing rule: human or AI perspectives remain judgment/inference artifacts even if later proven correct. Correctness, confidence, agreement between models, or repeated model outputs never convert cognition into independent company evidence.

## 82.4 Reaffirmation: research describes reality; portfolio logic consumes research

Downstream portfolio objectives may consume upstream research but may not rewrite evidence, causal conclusions, market expectations, underwriting, forecasts, or thesis conclusions to justify a desired allocation. This is not aspirational: direct inspection of every shipped package's imports confirms no package in `research`/`underwriting`/`forecasts`/`thesis`/`reference_class`/`change_discovery`/`repricing`/`expectations` imports `decision`, `counterfactuals`, or `portfolio`, in either direction (`docs/ARCHITECTURE_V2_4_RECONCILIATION.md` §G). This addendum makes that property a binding rule, not merely an accidental one.

## 82.5 Influence vocabulary

Three influence states for any analytical judgment or perspective output. There is no fourth, autonomous-action state:

```text
SHADOW_ONLY               may be recorded and evaluated; cannot alter production
                          evidence, inference, underwriting, ranking, sizing, or
                          decision-support outputs
INFORMATIONAL_ONLY        may be surfaced to the human as context; does not
                          automatically modify any canonical analytical value or
                          production decision-support calculation
DECISION_SUPPORT_ELIGIBLE may be consumed by approved downstream decision-support
                          components per methodology; does not become source
                          evidence (§82.3 still applies unconditionally) and does
                          not authorize autonomous action (§1, §41, §78 item 35
                          still apply unconditionally)
```

Promotion between influence states requires methodology/governance approval (§64-65) whenever the change affects production behavior; a component may never promote its own output. No influence state, including `DECISION_SUPPORT_ELIGIBLE`, permits a component to execute a trade.

This vocabulary is adopted as methodology only. No field, class, or schema is added to any existing or new object by this addendum — see §82.10.

## 82.6 VALIDATED_ASYMMETRY anti-Goodhart extension

§35.3 already states `VALIDATED_ASYMMETRY` is not a trade instruction. This addendum extends that prohibition explicitly to concepts that did not exist in canon before this addendum: it must never become a discovery objective, an attention objective, a target count, a portfolio ranking by itself, or an edge metric. The engine must be able to improve while producing fewer `VALIDATED_ASYMMETRY` labels. §35.1-35.3 remain otherwise unchanged.

## 82.7 Architecture-evolution classification

Four tiers for classifying a proposed change, in addition to (not replacing) §64's existing software/model/data-provider-version vs. investment-methodology-version distinction:

```text
MODEL EVOLUTION         a change to which model/provider a role uses; no change
                        to typed contracts, categories, or invariants --
                        governed by existing shadow-mode/acceptance promotion
                        (§13, §59), not a Method Change RFC
FEATURE EVOLUTION       a new discovery producer, evidence extractor, executor
                        type, or domain-specific artifact that fits entirely
                        within an existing domain's boundaries -- ordinary
                        engineering review, no RFC required
METHODOLOGY EVOLUTION   any change to materiality rules, change definitions,
                        repricing/expectations/scenario methodology, validated-
                        asymmetry methodology, decision taxonomy, portfolio-risk
                        methodology, or any invariant in this addendum --
                        requires a Method Change RFC (§64-65), unchanged from
                        existing practice
ARCHITECTURE EVOLUTION  a change that cannot fit within the six domains, the
                        four internal Models & Underwriting boundaries, or
                        their dependency contracts (§82.1) without violating an
                        invariant -- exceptional; the proposal bears the burden
                        of showing the requirement genuinely cannot be
                        represented as feature or methodology evolution first
```

## 82.8 Complexity requirement (guidance only)

Restated for completeness (already canonical, §3.5, §80 Principle 9): every sophisticated component must be compared against a simpler credible baseline and removed or simplified if it fails to improve decision quality, calibration, information quality, or risk control. This addendum does not authorize or specify a `BenchmarkProtocol` schema or any new evaluation framework — see §82.10.

## 82.9 Attention, Comparative Cognition, and Edge: architectural boundaries only

These three areas are made first-class at the architectural (domain-boundary and vocabulary) level only. No new persisted schema, learned model, or scoring formula is authorized for any of them.

**Attention**, distinct from Discovery:

```text
DISCOVERY  "What may deserve investigation?"
ATTENTION  "Where should scarce cognition/research effort go next?"
```

Existing components already partially occupy this boundary and are reframed, not rebuilt: `research_timing.timing`/`value_of_delay` (deadline/window awareness, information-latency envelope — not a numeric expected-value-of-information score, despite §30's title); `research_timing.rejected_idea_audit` (preregistered, hash-based sampling — the existing technical foundation for exploitation-vs-exploration sampling, below); `change_discovery`'s `RejectionMemoryRepository` (informational only, already explicitly deferred to a future prioritization phase, §30-31). Preserve:

- exploitation (investigate currently high-priority cases) versus exploration (prospectively sample lower-ranked/rejected/weakly-covered cases to estimate what normal prioritization misses);
- research exploration is never capital experimentation — an idea may deserve research for learning while still failing the investment hurdle;
- research may stop when additional information is unlikely to have sufficient expected decision value, arrives too late, or is displaced by higher-priority research.

No numeric attention-allocation formula, expected-value-of-information formula, or exploration-percentage target is specified or authorized here (§80 Principle 8 already establishes that research attention is capital to be allocated by expected informational value, as a principle, not a formula).

**Comparative Cognition** — human/AI cognition remains distinguishable from evidence (§82.3) at all times. Architectural boundaries adopted now:

- task ownership (which of human, AI, or both should perform a given analysis) is empirical and nonstationary — no permanent rule ("humans are better at X," "AI should always do Y") may be hard-coded;
- exposure/blindness provenance matters: if one participant sees another's conclusion before freezing its own, the later output is not blind and must not be mislabeled independent;
- an uncontrolled or partially-controlled comparison may be legitimately `NOT_COMPARABLE` rather than forced into a ranking;
- a comparative finding may require revalidation after a material change in model capability, tool access, data access, or human process — a finding is not permanent by default;
- human blind reasoning remains quarantined from production evidence exactly as I3/§82.3 already requires.

**Edge** — working definition adopted: a repeatable reason decisions outperform explicit, credible, named baselines under comparable information and capability. Preserve:

- edge is never established by originality, contrarianism, profit, confidence, agreement, a validator's prestige, or a `VALIDATED_ASYMMETRY` label alone;
- a profitable outcome does not automatically validate the reasoning that produced it (§80 Principle 6, extended);
- edge attribution may be `IDENTIFIED`/`PARTIALLY_IDENTIFIED`/`UNDERIDENTIFIED`/`NOT_EVALUABLE` — "profitable, but source of edge unknown" is a legitimate, permanent conclusion, not a defect to resolve;
- learning may propose a methodology change; only §64-65's human-approved RFC process may enact one;
- the full engine's complexity should eventually be compared against a simpler, credible process (§82.8).

No universal edge score, learned attention allocator, learned human-vs-AI router, or Personal Error model is authorized.

## 82.10 Explicitly not authorized by this addendum

This addendum authorizes none of the following. Each remains a separate future design/implementation decision requiring its own scoping and, where it touches investment methodology, its own Method Change RFC:

```text
EvidenceSnapshot
AnalysisTask
CognitionAssignment
PerspectiveRecord extensions (the influence-state VOCABULARY is adopted, §82.5;
                              no field, class, or schema is added anywhere)
CapabilityBaselineSnapshot
BenchmarkProtocol schema
EdgeTrial schema
learned attention allocation
learned human-vs-AI routing
Personal Error modeling
portfolio optimization
Opportunity Cost (§43)
Thesis Watch (§46)
Cross-Company Causal Graph (§45)
remaining Portfolio Risk methodology (§44's DERIVED half)
counterfactual outcome-evaluation methodology (§42, the 30/90/180-day question)
regime/crash-warning formula, families, or thresholds (§81.15)
```

Architectural description in §82.1-82.9 must not be read as authorization for any item above. Building any of them requires its own implementation slice and, where applicable, its own Method Change RFC — exactly the discipline already used for every prior phase.

**Update, for continuity, not a rewrite of this addendum's own historical scope:** Thesis Watch's V1 trigger/materiality methodology was separately approved on 2026-09-23 (§46.1, `docs/METHOD_CHANGE_RFC_THESIS_WATCH_TRIGGER_MATERIALITY.md`) — this §82 addendum itself still authorized none of it, and that remains an accurate record of what §82's own approval covered. Full Thesis Watch *implementation* remains unauthorized by either RFC; only the trigger/materiality decision logic is now approved methodology (§46.1).
