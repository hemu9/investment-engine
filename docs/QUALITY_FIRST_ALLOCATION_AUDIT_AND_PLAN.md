# Quality-First Capital Allocation — Phase 0 Audit, Gap Analysis and Implementation Plan

**Status:** Phase 0 deliverable. Documentation only. No production code, schema, configuration or methodology is changed by this document. It accompanies `docs/METHOD_CHANGE_RFC_QUALITY_FIRST_CAPITAL_ALLOCATION.md`, which is **PROPOSED, not approved**.

**Base commit audited:** `origin/master` at `3b4777f` (methodology `methodology_v2.4`). Branch: `methodology/quality-first-capital-allocation`.

**Why this stops before code.** Every substantive part of the requested redesign falls under `CLAUDE.md` change control and `docs/ENGINE_SPEC.md` §77:
- research-ranking and attention philosophy;
- the decision taxonomy;
- portfolio-risk methodology;
- scenario and expectations methodology;
- evaluation methodology;
- new persisted schemas;
- the promotion of new outputs between influence states.

Several items are also explicitly listed as not authorized by `methodology_v2.4` (§82.10: Opportunity Cost, portfolio optimization, the derived half of Portfolio Risk). The request itself is the owner's direction to change the design. But the concrete rules (eligibility, hurdles, sizing caps, alert thresholds) are not yet specified anywhere, so they are drafted in the RFC for approval rather than implemented by convention.

---

## 1. Documents and code inspected

**Methodology, read in full:**
- `docs/ENGINE_SPEC.md` (V2.4, including §46.1);
- `docs/IMPLEMENTATION_PLAN.md`.

**Amendments since `v2.4`:**
- `METHOD_CHANGE_RFC_THESIS_WATCH_TRIGGER_MATERIALITY.md` (approved 2026-09-23);
- `METHOD_CHANGE_RFC_EXPECTED_EVENT_RESOLUTION_LEDGER.md` (approved 2026-09-29);
- `METHOD_CHANGE_RFC_ATTENTION_RESEARCH_QUEUE_SURFACING.md` (approved 2026-09-29);
- `METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md` (approved, Revision 7).

`METHOD_CHANGE_RFC_EXTERNAL_VALIDATION_EVIDENCE_TAXONOMY.md` is still a draft, not approved.

**Status records:**
- `docs/OPERATIONAL_V1_FREEZE.md`;
- `docs/ARCHITECTURE_V2_4_RECONCILIATION.md` §G;
- `docs/EXPECTATIONS_GAP_LIVE_DATA_REVIEW.md`;
- `docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md`.

**The "16-company corpus".** This is `docs/EXPECTATIONS_GAP_LIVE_EXPERIMENT_001.md`, which exists only on the unmerged branch `origin/expectations-gap/live-experiment-001` (commit `4ba729f`).

**Code, read at the contract level:**
- `expectations/` (`reverse_dcf.py`, `expectations_gap.py`, `identifiability.py`);
- `underwriting/` (`scenarios.py`, `payoff.py`);
- `forecasts/` (`mispricing.py`, `validated_asymmetry.py`);
- `decision/human_decision.py`;
- `portfolio/snapshot.py`;
- `counterfactuals/ledger.py`;
- `research/survival.py`, `research/expectations_map.py`;
- `thesis_watch/` (`attention_queue.py`, `research_queue.py`, `daily_brief.py`);
- `orchestration/` (`daily_engine.py`, `daily_input_acquisition.py`);
- `point_in_time/market_data.py`, `point_in_time/universe.py`;
- `evaluation/` (`historical_case.py`, `runner.py`);
- `tests/evaluation/corpus_cases.py`.

The import graph across all packages was computed directly from the source.

---

## 2. Conflicts and inconsistencies found (reported, not resolved)

Per `CLAUDE.md`, these are surfaced for the owner. None is resolved by this document.

| # | Conflict | Evidence | Why it matters here |
|---|---|---|---|
| C1 | `IMPLEMENTATION_PLAN.md` §10.2 is stale relative to the shipped code. | §10.2 lists Thesis Watch as "No implementation exists yet" and the Attention/Research Queue as "not built". `master` ships `thesis_watch/` (9 modules, about 2.5k lines: evaluator, caller integrations, `attention_queue`, `research_queue`, `daily_brief`), `orchestration/`, `outcomes/`, `open_world_discovery/` and `evaluation/`. The Attention policy was approved on 2026-09-29. | `CLAUDE.md` makes §10 the status record that must be checked before implementing. It cannot be relied on as written. |
| C2 | `OPERATIONAL_V1_FREEZE.md` §6 says the Attention/Research Queue is "not built; explicitly unauthorized". | Superseded in practice by the 2026-09-29 Attention RFC and code (commit `3335fe3`). | Any new attention channel must extend the approved 09-29 policy, not the freeze record. |
| C3 | The `thesis_watch/daily_brief.py` docstring describes the ordering as "decision-linked -> severity rank -> recency". | Approved Attention RFC item 2 and `attention_queue.py` (lines 28–36) say ordering within a section is recency only, and that severity and decision links are never sort inputs. The code matches the RFC. | Documentation drift only. Any new attention section must follow the RFC and code, not that docstring. |
| C4 | Known data-normalization defects remain on `master`. Their fixes exist only on unmerged branches. | **Diluted shares:** `point_in_time/market_data.py:131-134` still includes `dei:EntityCommonStockSharesOutstanding` (a cover-page basic count at an instant) in `DILUTED_SHARES_CONCEPTS`, next to weighted-average diluted shares. The fix is on `expectations-gap/diluted-shares-semantics-fix`. **Staleness:** `reverse_dcf.py:777-779` sets `fundamentals_effective_at` to the first available input's date, so a stale `NET_DEBT` paired with current revenue is not detected. The live experiment found this in both "solved" cases (net debt about 12–13 years older than the other inputs). **Unmerged fixes:** coherence/snapshot selection, concept families, TTM preference and net-debt expansion are on `expectations-gap/*` branches. | Phase 2 (forward-return underwriting) needs coherent, per-share fundamentals. Building it on the current input layer would propagate both defects into decision-relevant numbers. |
| C5 | `ENGINE_SPEC.md` §82.4 says "in either direction", which is ambiguous, as `CLAUDE.md` notes. | Current code: `decision` imports `expectations`, `forecasts`, `repricing`, `research`, `thesis` and `underwriting`. No protected upstream package imports `decision`, `counterfactuals` or `portfolio`. | The Opportunity-Cost and sizing components would consume new upstream artifacts from the decision side. Existing practice reads §82.4 as "upstream must not import downstream", but `CLAUDE.md` forbids resolving the ambiguity independently. Owner confirmation is required (RFC decision D12). |
| C6 | The requested RESEARCH and ABSTAIN outcomes are not in §41's decision taxonomy (`BUY/ADD/HOLD/TRIM/EXIT/WATCH/AVOID/NO_ACTION`). | §41, §81.14, `decision/human_decision.py:112-126`. | Changing §41 is a decision-taxonomy change. The RFC proposes leaving §41 untouched and adding a separate, engine-side recommendation vocabulary (RFC §P4, decision D9). |
| C7 | `ARCHITECTURE_FROZEN_BY_DEFAULT` (`OPERATIONAL_V1_FREEZE.md` §8). | Architecture changes should come from live-use friction, observed failure, controlled evaluation, or a concrete operational requirement. | This redesign is an explicit owner-initiated strategic change. The RFC records it as the triggering authorization, rather than treating the freeze as silently lifted. |
| C8 | The approved payoff methodology is qualitative only. | Validated-Asymmetry RFC §5 and `underwriting/payoff.py`: "no expected-value calculation, no asymmetry ratio, no threshold". | Phase 2's numeric scenario returns cannot live inside `PayoffAssessment` without amending approved methodology. The RFC adds a separate numeric artifact and leaves `PayoffAssessment` and the Validated-Asymmetry classifier unchanged. |
| C9 | §46.1 lists price, valuation-multiple and expectations-movement trigger families as "Explicitly not authorized". | `ENGINE_SPEC.md` §46.1. | Valuation attention (Phase 5) must be a separate channel and must never be a Thesis Watch trigger. This is also required by the request itself ("do not conflate price-only valuation changes with fundamental thesis changes"). |

---

## 3. Current-state inventory (what exists on `master`)

### 3.1 Investment evaluation and ranking

- **Investment ranking:** there is no investment-attractiveness ranking anywhere, by design:
  - §61 requires separate components and no single opaque score;
  - §82.6 forbids `VALIDATED_ASYMMETRY` from becoming a ranking objective;
  - the attention queue sorts by recency within unranked semantic sections (09-29 RFC).
- **Validated asymmetry:** `forecasts/validated_asymmetry.py` (649 lines) is a deterministic five-state classifier. It requires every one of: survival, independent validation, mispricing, payoff and catalyst/confirmability. It is not a trade instruction.
- **Payoff:** `underwriting/payoff.py` gives a qualitative `PayoffState` (`FAVORABLE_ASYMMETRY` / `SYMMETRIC_OR_UNFAVORABLE` / `INDETERMINATE_INSUFFICIENT_EVIDENCE`). It requires all three branches' `valuation_range` and a cited `ScenarioCompletenessAssessment`. There is no numeric expected value.
- **Mispricing state:** `forecasts/mispricing.py` maps an `ExpectationsInterpretation` to `APPEARS_MISPRICED` / `APPEARS_PRICED_IN` / `UNDERIDENTIFIED` / `NOT_ASSESSED`.

### 3.2 Valuation models

- **`expectations/reverse_dcf.py`** (991 lines) is a two-stage reverse DCF.
  - It solves exactly one of {revenue growth, FCF margin, terminal growth}, holding the others at caller-supplied values.
  - It uses a flat FCF margin (`revenue × margin`) and has no capex, working-capital, SBC or buyback modelling.
  - The discount rate and solver bounds are caller-supplied. The engine deliberately refuses to choose them.
  - Inputs:
    - `REVENUE`, `DILUTED_SHARES_OUTSTANDING` (FACT only);
    - `NET_DEBT` (FACT or DERIVED);
    - an `UNADJUSTED` price only.
  - Outputs `ExpectationsGap`, with identifiability (`IDENTIFIED` / `PARTIALLY_IDENTIFIED` / `UNDERIDENTIFIED` / `MODEL_INAPPLICABLE`), sensitivity points and solver diagnostics.
  - It carries the valuation-date gap between fundamentals and price as plain metadata.
- **`ScenarioSet`** (`underwriting/scenarios.py`): Bull/Base/Bear with probabilities summing to 1 and ranges (revenue, margin, FCF, valuation), with free-text `valuation_method`. Scenario content is human-authored by design (`OPERATIONAL_V1_FREEZE.md` §5). There is no Scenario Builder.
- **Forward shareholder-return model:** none. There is no per-share forward-return model, no 3-year or 5-year horizon return, and no explicit treatment of SBC, buybacks, dividends or terminal valuation.

### 3.3 Quality metrics

There is no business-quality representation. A search for ROIC, invested capital, moat, pricing power, switching costs, network effects, FCF conversion, capital intensity and incremental returns finds only:
- one alternative-hypothesis question template (`PRICING_POWER_CHANGE`);
- a docstring mention of "invested capital" in `portfolio/snapshot.py`.

**Closest existing material:** `research/survival.py` (`SurvivalAssessment`, §35.1). It has 11 dimensions, including cash runway, FCF or burn, debt maturities, interest burden and dilution overhang, rated `LOW/MEDIUM/HIGH/UNKNOWN` concern with cited evidence. It is a survival gate, not a quality assessment, but it overlaps the requested "financial resilience" dimension.

### 3.4 Data availability (`point_in_time/market_data.py`)

| Data | Status on `master` |
|---|---|
| **Fundamentals** (SEC XBRL company-concept API) | Revenue (2 concept names, annual vs quarterly routing); weighted-average diluted shares plus `dei:EntityCommonStockSharesOutstanding` (see C4); long-term and current debt; cash. `NET_DEBT` is derived. PIT uses the filing acceptance timestamp. |
| **Not ingested** | Operating income, net income, operating cash flow, capex, FCF, SBC, buybacks, dividends, equity or invested capital, interest expense, taxes, goodwill and acquisitions, segment data. |
| **Prices** | Yahoo chart API (`query1.finance.yahoo.com/v8/finance/chart`), recent quote and daily bars. Unofficial, with no contractual point-in-time guarantee. |
| **Cash / Treasury yields** | None. |
| **Benchmark index returns** | No production feed. Benchmark B uses fixture or captured SPY bars; the -004 study captures SPY under its own frozen plan on the PR #12 branch. |
| **Universe** | `UniverseSnapshot` schema and repository (Phase 1) exist, but no historical membership data is populated. |

The live experiment (16 companies, unmerged doc) showed:
- 2 of 16 solved;
- both solved cases used stale net debt (C4);
- 10 of 16 refused with `CONFLICTING_EVIDENCE` because of independent restated diluted-share (or revenue) claims with no claim continuity;
- 4 of 16 refused for missing `NET_DEBT` triads;
- 34 of 50 sampled companies were excluded before evaluation, per the experiment's own exclusion tables (financials, REITs, shells, pre-revenue biotech, revenue concepts not visible). Its summary text says 33; the tables list 34.

### 3.5 Research queue, Thesis Watch, attention and orchestration

- **Thesis Watch** (§46.1): a deterministic gate over exactly two signal families, PROMOTED `ChangeCandidate` and resolved `ExpectedEvent`. Outputs are `TRIGGER_REEVALUATION` / `NO_TRIGGER` / `UNKNOWN_RELEVANCE`. It is idempotent per `(thesis_version_id, signal_type, signal_id)` and never mutates a `ThesisVersion`.
- **`attention_queue()` and `build_daily_attention_brief()`**: derived and not persisted. They have four unranked sections (`UNRESOLVED_TRIGGER`, `UNKNOWN_RELEVANCE`, `AMBIGUOUS_EVIDENCE`, `SUPERSEDED`), recency order, `NO_TRIGGER` suppressed, and closed next-step text (09-29 RFC).
- **`research_queue()`**: derived §31 questions from exactly three approved structural sources (an unaddressed alternative hypothesis, an ambiguous `ExpectedEvent` resolution, unknown Thesis Watch relevance), plus caller-supplied `OpenResearchItem`s.
- **`run_daily_engine()` / `assemble_daily_engine_inputs()`**: compose the existing pieces (XBRL ingestion, extraction via a caller-injected function, Change Discovery, Thesis Watch, resolutions, the daily brief). They are `SHADOW_ONLY` pending separate promotion approval (Attention RFC item 10).
- **Event resolution:** an append-only `ExpectedEventResolution` ledger with explicit supersession. `EffectiveResolutionStatus` is `NO_RESOLUTION` / `RESOLVED` / `AMBIGUOUS` (09-29 RFC). Every read declares `RESEARCH_AS_OF` or `OPERATIONAL_REPLAY_AS_OF`.

### 3.6 Portfolio decisions

- **`HumanDecision`**: the §41 action, a required reason, optional caller-asserted `expected_value_old/new`, `DecisionExecutionContext` (§81.3) and an optional `PortfolioContext` (snapshot link plus intended change).
- **`PortfolioSnapshot` / `Position`**: the FACT half of §44, with quantity and optional weight. There is **no cash or capital representation** (`OPERATIONAL_V1_FREEZE.md` §7).
- **`DecisionCounterfactual`**: alternative paths recorded at decision time only. There is no 30/90/180-day outcome evaluation.
- **`DecisionOutcome` / `PostmortemAssessment`**: human-constructed outcome and postmortem.
- **Not built:** Opportunity Cost (§43), Portfolio Risk's derived half, sizing guidance and portfolio optimization. All are unauthorized under §82.10 or blocked on their own RFC.

### 3.7 Outputs and schemas used downstream

**Persisted and immutable:**
- `MetricObservation`, `PriceObservation`, `ExpectationsGap`;
- `ExpectationsInterpretation`, `ExpectationsMap`;
- `CausalAnalysis`, `ResearchSynthesis`, `SurvivalAssessment`, the validation records;
- `ScenarioSet`, `ScenarioCompletenessAssessment`, `PayoffAssessment`, `ValidatedAsymmetryAssessment`;
- `Forecast`, `ExpectedEvent`, `ExpectedEventResolution`;
- `ThesisVersion`, `ThesisVariantPerceptionAssessment`, `ThesisWatchEvaluation`;
- `HumanDecision`, `DecisionThesisContext`, `DecisionCounterfactual`;
- `PortfolioSnapshot`, `Position`;
- `DecisionOutcome`, `PostmortemAssessment`;
- `MethodologyVersion`.

**Derived and not persisted:** `AttentionQueueItem`, `DailyAttentionItem`, `DailyAttentionBrief`, `ResearchQuestion`.

The redesign must not change any of these contracts. It adds new artifacts that reference them by id.

### 3.8 Tests and evaluation datasets

**Baseline full suite on `3b4777f`:** 2385 tests, all passing, 2 skipped (run for this audit).

**Historical golden corpus:** `tests/evaluation/corpus_cases.py`, 9 cases. Every case is `SYNTHETIC_OR_FIXTURE_DERIVED`; it is a pipeline-mechanics corpus, not evidence of genuine discovery.

**Other evaluation assets:**
- Corpus V1 (`data/corpus_v1`, 10 companies × 2 earnings releases);
- Benchmarks A and B;
- the Corpus V2 prospective protocol (-003 frozen on `master`; open PR #12 proposes superseding it with -004, which is prepared and not frozen);
- the 16-company live experiment (unmerged doc).

None of these assets provides point-in-time fundamentals, prices and a survivorship-free universe sufficient for a multi-year capital-allocation backtest.

**"Before" baseline on the representative cases.** This is what the current engine surfaces. It was run offline through `tests/evaluation/corpus_cases.build_corpus()`; no network was used and nothing was written.

| Case | Company | As of | Claims | Change Discovery | Attention (UT/UR/AE/SUP) | Research questions | Quality / fwd-return / opportunity-cost / valuation review |
|---|---|---|---|---|---|---|---|
| AAPL-FISCAL-CALENDAR | AAPL | 2018-11-06 | 0 | — | 0/0/0/0 | 0 | none (not representable) |
| SMG-CONCEPT-TRANSITION | SMG | 2025-12-01 | 0 | — | 0/0/0/0 | 0 | none |
| MERCK-SUCCESS | MERCK | 2026-03-01 | 0 | 1 created, PROMOTED | 1/0/0/0 | 0 | none |
| TRV-SOURCE-MISSING | TRV | 2026-02-01 | 0 | — | 0/0/0/0 | 0 | none |
| AMGN-QUIET-DAY | AMGN | 2026-01-15 | 0 | — | 0/0/0/0 | 0 | none |
| MCD-COMP-SALES-DECELERATION | MCD | 2026-05-10 | 16 | — | 0/0/0/0 | 0 | none |
| DOW-NARRATIVE-NUANCE | DOW | 2026-02-01 | 9 | 1 created, PROMOTED | 1/0/0/0 | 0 | none |
| HON-BACKLOG-GAP | HON | 2026-02-01 | 16 | — | 0/0/0/0 | 0 | none |
| WMT-HUMAN-DECISION | WMT | 2026-02-21 | 25 | 1 created, REJECTED | 0/0/0/0 | 0 | none |

UT/UR/AE/SUP = `UNRESOLVED_TRIGGER` / `UNKNOWN_RELEVANCE` / `AMBIGUOUS_EVIDENCE` / `SUPERSEDED`.

**What the baseline shows.** The current engine answers "what changed, and does it touch an open thesis?". It has no representation of business quality, forward shareholder return, alternatives, cash or sizing. So for every case the question "where should the next dollar go?" is structurally unanswerable today, not merely answered badly.

---

## 4. Gap analysis by requested phase

| Phase | What exists to reuse | Gap | Hard prerequisites | Methodology approval | New persisted schema |
|---|---|---|---|---|---|
| **1. Quality Compounder Framework** | `SurvivalAssessment` (resilience overlap); evidence/claim provenance (`ResearchClaim`, metric observations); the epistemic categories in §3.2 (fact / calculation / interpretation) | Six-dimension assessment; evidence tagged by epistemic category; derived quality metrics; Lane A eligibility rule | XBRL ingestion of the quality concepts (§3.4); claim continuity for restatements; C4 fixes | Yes: dimension states, eligibility rule, metric definitions, forbidden evidence types | `QualityAssessment` |
| **2. Forward-return underwriting** | `ReverseDCFEngine` and `ExpectationsGap` (implied expectations); `ScenarioSet` (human-authored branches); identifiability / `MODEL_INAPPLICABLE` | Per-share 3-year and 5-year return model (growth, margins, reinvestment, SBC, buybacks, net debt and claims, dividends, terminal value); consistency checks; judgmental vs calibrated weights; sensitivity; implied-vs-underwritten comparison; price staleness policy | C4 fixes (coherent snapshot, diluted-share semantics); new concepts (§3.4); a staleness policy | Yes: amends the "no numeric expected value" stance via a separate artifact (C8); annualization convention (§81.13 leaves it phase-local); terminal-value method; discount-rate policy | `ForwardReturnUnderwriting` |
| **3. Two lanes** | `ValidatedAsymmetryAssessment`, `SurvivalAssessment`, `MispricingState`, `ExpectedEvent` (Lane B requirements already largely represented) | Lane assignment; Lane B funding/dilution stress and execution-risk records; a configurable, justified hurdle | Phases 1–2 | Yes: lane rules and hurdle function (research-ranking philosophy) | `OpportunityLaneAssignment`; possibly `FundingStressTest` |
| **4. Opportunity-cost engine** | `HumanDecision`, `PortfolioContext`, `DecisionExecutionContext`, `DecisionCounterfactual` (the hold-cash / benchmark / next-best paths of §42) | Contemporaneous opportunity set; passive-benchmark and cash alternatives; portfolio impact; a comparison state and rationale | Phases 1–3; cash representation; Treasury-yield and benchmark data; `OpportunitySetSnapshot` (§81.12/§81.16) | Yes: §43 is unauthorized under §82.10; the recommendation vocabulary (C6) | `OpportunitySetSnapshot`, `AllocationComparison`, cash representation |
| **5. Quality-first discovery and attention** | The approved Attention sections and recency ordering; `research_queue()`; `ExpectationsGap`; Change Discovery and Open-World Discovery (Lane B discovery) | A valuation-review channel separate from §46.1; price-only vs fundamental tagging; hysteresis and cooldown; scheduled reviews; new Lane A research-question sources; quality screens | Phases 1–2 (and 4 for reallocation items) | Yes: extends the 09-29 Attention policy (new sections and their semantics) | None if kept derived. A schedule or alert ledger would be new schema if persisted. |
| **6. Capital allocation discipline** | `PortfolioSnapshot` / `Position`; human-owned sizing (§81.14) | Rule-based sizing envelope; single-name cap; lane-level diagnostics; correlation / common-factor exposure | Phases 1–4; cash representation; liquidity data (ADV); factor or covariance data (absent, so marked `UNKNOWN`) | Yes: portfolio-risk methodology. A rule-based envelope must be explicitly distinguished from the unauthorized "portfolio optimization" (§82.10). | `SizingGuidance` |
| **7. Evaluation and regression** | Historical-case harness; golden corpus; Benchmarks A and B; `validation_selection`; preregistration discipline (Corpus V2) | Golden tests for the 10 required behaviours; a point-in-time historical evaluation against the existing engine, an index and a predetermined quality universe | PIT fundamentals and prices over multiple years; a survivorship-free universe; costs; `methodology_trials` (§81.7) | Yes: evaluation methodology (preregistration, partitions, lockbox) | `methodology_trials` (§81.7, first real rows) |

**The data gap is the critical path.** Phases 1 and 2 cannot produce honest output for real companies until:
1. the quality concepts are ingested with point-in-time timestamps;
2. restatement claim-continuity is fixed;
3. inputs are taken from one coherent accounting-period snapshot;
4. diluted-share semantics are corrected.

Without these, most real companies would correctly resolve to `INSUFFICIENT_EVIDENCE` or `CONFLICTING_EVIDENCE`. That is honest, but it is not decision-useful.

---

## 5. Constraints the redesign must preserve

These are binding today; the RFC is written to respect each one.

1. **Epistemic first.** §81.1's objective hierarchy remains: epistemic and point-in-time integrity comes before forecast quality, which comes before decision quality, which comes before after-cost risk-aware outcomes, which comes before research cost. The new capital-allocation objective sits within levels 3–4. It never overrides levels 1–2.
2. **Validated asymmetry is unchanged.**
   - §9.1 and §35.1–35.3 stand as written.
   - `EMERGING_VALIDATION` stays researchable.
   - Survival `FAIL` still blocks `VALIDATED_ASYMMETRY`.
   - The §82.6 anti-Goodhart extension applies equally to any new quality label: a quality label never becomes a discovery target, count or ranking.
3. **No opaque score** (§35, §61). Components stay separate. Any aggregation needs RFC-backed calibration (§35.3).
4. **§46.1 is unchanged.** Valuation and price signals never enter Thesis Watch.
5. **The 09-29 Attention policy is unchanged** for its four sections. New sections are added beside them, never inserted into their semantics or ordering.
6. **Human ownership.** §41's decision taxonomy is unchanged. Final decisions and sizing remain human. No trading, no autonomous allocation (§1, §78 item 35, I12).
7. **Influence states** (§82.5). Every new output starts `SHADOW_ONLY`. Promotion needs separate approval.
8. **Point-in-time semantics.** Each new reader states `RESEARCH_AS_OF` or `OPERATIONAL_REPLAY_AS_OF` and applies it everywhere. Uncertain availability is treated conservatively (§81.4).
9. **Append-only.** Corrections are new records. Effective state is derived from explicit supersession (the 09-29 Resolution Ledger pattern).
10. **Package boundaries** (§82.4). Quality and forward-return artifacts live upstream (Models & Underwriting) and must not import `decision`, `counterfactuals` or `portfolio`. Opportunity cost and sizing live downstream and consume upstream outputs by id. See C5.
11. **Data honesty.** No fabricated values; `UNKNOWN`, `INSUFFICIENT_EVIDENCE` and `MODEL_INAPPLICABLE` are first-class; no silent substitution of incompatible metrics; staleness is surfaced.
12. **Evaluation discipline.** §51–55 and §81.7 / §81.15 apply. Simple baselines must be beaten; no tuning on hidden or lockbox data; failed trials are recorded.

---

## 6. Dependency map

```text
                        RFC approval (owner) ── decisions D1-D18
                                  │
          ┌───────────────────────┼───────────────────────────────┐
          ▼                       ▼                               ▼
 S0a Status reconciliation   S0b Data-layer remediation      S0c New data sources
 (IMPLEMENTATION_PLAN §10;   (land/re-review expectations-   (T-bill yields; benchmark
  docs only)                  gap fixes: diluted shares,      total-return series;
                              snapshot coherence, claim        ADV/liquidity) — PIT
                              continuity, concept families,    adapters only
                              net-debt; TTM needs approval)
                                  │
                                  ▼
                       S0d Quality concept ingestion (XBRL:
                       OCF, capex, SBC, buybacks, dividends,
                       operating income, net income, equity,
                       interest, taxes) — data only
                                  │
                ┌─────────────────┴──────────────────┐
                ▼                                    ▼
      S1 QualityAssessment                 S2 ForwardReturnUnderwriting
      (6 dimensions, evidence              (per-share 3y/5y, scenarios,
       categories, eligibility)             consistency, sensitivity,
                │                           reverse-DCF comparison)
                └─────────────────┬──────────────────┘
                                  ▼
                       S3 Lane assignment + Lane B
                       requirements + hurdle
                                  │
             ┌────────────────────┼─────────────────────┐
             ▼                    ▼                     ▼
   S4 OpportunitySetSnapshot  S5 Valuation-review    S6 SizingGuidance +
   + AllocationComparison     attention channel +     portfolio diagnostics
   + cash representation      research-queue sources  (needs S4 + cash)
   (needs S0c)                + quality screens
             │                (reallocation items
             │                 need S4)
             └────────────────────┬─────────────────────┘
                                  ▼
                       S7 Evaluation: golden/regression tests
                       (built inside S1-S6) + preregistered PIT
                       historical evaluation (needs S0b-S0d) +
                       prospective shadow period
                                  │
                                  ▼
                       S8 Promotion decisions (§82.5) +
                       canonicalize into ENGINE_SPEC (§83) +
                       methodology_versions row for the new version
```

---

## 7. Implementation plan (staged; each stage is a separate, reviewable PR)

Every stage follows the `CLAUDE.md` workflow: state the requirement, list ambiguities, define acceptance tests, implement the smallest coherent slice, run the suites, and record a checkpoint. Every new output is `SHADOW_ONLY` until S8.

| Stage | Scope | Methodology status | Key acceptance tests |
|---|---|---|---|
| **S0a** | Reconcile `IMPLEMENTATION_PLAN.md` §10 with shipped code (C1–C3). Docs only. | Needs the owner's OK, because §10 records authorization status. | Every package on `master` appears in §10 with its authorizing RFC or design. |
| **S0b** | Re-review the unmerged `expectations-gap/*` fixes against current `master` and land them via normal PRs: diluted-share concept semantics; accounting-period snapshot coherence (all inputs from one period, or refuse); claim continuity for restated comparatives; revenue concept families; net-debt mapping expansion. TTM revenue preference is excluded unless approved (D13). | Data engineering (FEATURE evolution), except TTM, which is methodology per `LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md` §6. | The two live-experiment failure modes are reproduced as failing tests first: stale net debt reported as `SOLVED`, and a restated share count producing `CONFLICTING_EVIDENCE`. Both are then fixed. Basic and diluted counts are never mixed. |
| **S0c** | PIT adapters for 3-month Treasury yields and a benchmark total-return series; daily liquidity (ADV) from existing bars. | Data engineering. Which benchmark and which cash proxy is a methodology decision (D8). | Availability timestamps are honest. A missing day is an explicit state. No forward-fill without a label. |
| **S0d** | XBRL ingestion of the quality concepts, with period-kind routing and acceptance-time PIT. | Data engineering. Metric definitions used for judgments are in S1. | Concept-coverage report on a mechanically sampled set. Inapplicable filers are reported, not hidden. |
| **S1** | `QualityAssessment`: six dimensions, closed states, trend, confidence, evidence items tagged by epistemic category, deterministic derived metrics, and the Lane A eligibility rule from versioned config. It has no price or valuation input. | RFC §P1 | Tests 1, 6, 7(partial), 9; a moat cannot be inferred from growth, market cap or price; missing data gives `INSUFFICIENT_EVIDENCE`, not `WEAK`. |
| **S2** | `ForwardReturnUnderwriting`: per-share 3-year and 5-year bear/base/bull annualized returns; consistency checks; `JUDGMENTAL` vs `EMPIRICALLY_CALIBRATED` weights; sensitivity; a citation to `ExpectationsGap` and the implied-vs-underwritten gap; `MODEL_INAPPLICABLE` routing; a staleness flag. | RFC §P2 | Tests 2, 3, 6; an internally inconsistent assumption set (growth that does not match reinvestment and incremental returns) is flagged; an excessive valuation fails the hurdle. |
| **S3** | `OpportunityLaneAssignment`; Lane B funding and dilution stress plus execution-risk records; the hurdle function from versioned config. | RFC §P3 | Tests 4, 5; a quality label never yields "buy"; a speculative label never yields "reject". |
| **S4** | Cash representation; `OpportunitySetSnapshot` (contemporaneous eligible Lane A set); `AllocationComparison` (candidate vs best Lane A alternative vs benchmark vs cash vs portfolio impact) with a closed recommendation vocabulary and templated rationale. | RFC §P4 | Tests 4, 5, 6, 8; decision-date-only evidence; abstains when the advantage is not established. |
| **S5** | Valuation-review attention sections (derived), price-only vs fundamental tagging, hysteresis and cooldown, scheduled reviews, Lane A research-question sources, quality screens. | RFC §P5 | Tests 1, 3, 7, 9; no repeated daily alert for the same crossing; the four existing sections are unchanged byte-for-byte on the existing fixtures. |
| **S6** | `SizingGuidance` envelope and lane-level portfolio diagnostics. | RFC §P6 | Test 8; the highest upside never automatically gets the largest cap; the single-name cap is never exceeded. |
| **S7** | Golden-corpus extension with failing and passing examples; preregistered PIT historical evaluation design (frozen universe rule, parameters, partitions, costs); a prospective shadow period. | RFC §P7 | Test 10; inconclusive results reported as such; every trial recorded. |
| **S8** | Promotion decisions per output; `ENGINE_SPEC.md` §83 canonicalization; a `methodology_versions` row. | Owner approval | None (governance). |

---

## 8. Acceptance tests for the requested behaviours

All of these run on fixtures labelled `SYNTHETIC_OR_FIXTURE_DERIVED` and are never presented as market evidence. Each includes at least one failing example and one passing example.

| # | Behaviour | Passing example (should pass the rule) | Failing / contrast example | Stage |
|---|---|---|---|---|
| 1 | Exceptional business at a reasonable valuation gets research priority without a catalyst | `QUALITY_ELIGIBLE` and BASE 5-year return above the threshold, with no `ExpectedEvent`: appears in the valuation-review section and gets a Lane A research question | Same business with every quality dimension `INSUFFICIENT_EVIDENCE`: does not appear as eligible; gets a "resolve missing critical data" question instead | S1, S2, S5 |
| 2 | Exceptional business at an excessive valuation fails the buy hurdle | `QUALITY_ELIGIBLE`, but BASE return below the cash and benchmark alternatives: `CASH_PREFERRED` or `NO_MEANINGFUL_ADVANTAGE` | Same business after a price decline that lifts BASE above the hurdle: `ADVANTAGE_ESTABLISHED` is possible | S2, S4 |
| 3 | A price decline without fundamental deterioration improves prospective returns and can trigger valuation attention | Price −25% with unchanged underwriting assumptions: higher BASE return; `change_basis = PRICE_ONLY`; one valuation-review item; no Thesis Watch trigger | Price −25% with a deteriorating `ECONOMIC_QUALITY` trend: `change_basis = BOTH` and an `ECONOMICS_DETERIORATING` item | S2, S5 |
| 4 | Speculative business with high bull upside but severe dilution or permanent-loss risk does not automatically outrank a quality alternative | Lane B candidate: BULL very high, BEAR −80%, dilution stress failing; vs a Lane A alternative: `ALTERNATIVE_PREFERRED` | Same candidate with funded runway and passing dilution stress, but BASE still below the hurdle: still `NO_MEANINGFUL_ADVANTAGE` | S3, S4 |
| 5 | An attractive speculative investment stays eligible when its payoff genuinely compensates for its risk | Lane B with survival `PASS`, validated evidence, mispricing, BASE above the hurdle and an acceptable BEAR: `ADVANTAGE_ESTABLISHED` is possible | Same, but survival `FAIL`: never eligible, whatever the upside (§35.1) | S3, S4 |
| 6 | Missing evidence produces uncertainty or abstention, not fabricated conviction | Missing FCF or share data: underwriting is `INSUFFICIENT_EVIDENCE`; comparison is `ABSTAIN_INSUFFICIENT_EVIDENCE` | Complete data: a determinate comparison | S1, S2, S4 |
| 7 | Material thesis deterioration affects decisions even when valuation looks cheap | PROMOTED deterioration (existing Thesis Watch), plus a `DETERIORATING` quality trend and a cheap price: `RESEARCH_NEEDED`, not `ADVANTAGE_ESTABLISHED` | No deterioration, same price: comparison proceeds normally | S1, S4, S5 |
| 8 | Concentration and correlated exposures constrain recommendations | Candidate in a shared-driver cluster already at its cap: the sizing envelope is constrained and the comparison records the concentration | Uncorrelated candidate: unconstrained by the cluster cap | S4, S6 |
| 9 | Existing §46.1, research-queue, Thesis Watch and orchestration invariants stay intact | The full existing suite passes unchanged; the four attention sections and `research_queue()` output are identical on existing fixtures; valuation items never create a `ThesisWatchEvaluation` | A mutation adding a price signal to Thesis Watch makes a test fail | All |
| 10 | Historical evaluation uses only information available at each decision date | Fundamentals, prices and opportunity set resolved with `RESEARCH_AS_OF(T)`; a later restatement is invisible at T; delisted names are retained | An injected future filing or price is refused by a leakage test | S0b–S0d, S7 |

---

## 9. Baseline, before/after comparisons and example outputs

- **Regression baseline:** 2385 tests, all passing, 2 skipped, on `3b4777f` (§3.8).
- **Before (representative cases):** the table in §3.8. The current engine produces no quality, forward-return, opportunity-cost or valuation-review output for any case.
- **After:** cannot be produced honestly before S1–S5 exist and the S0 data work lands. The planned comparison re-runs the same 9 cases plus new fixture cases. Real-company before/after comparisons need S0b–S0d first. Without them, real companies would show the live experiment's failure modes rather than the redesign's behaviour.
- **Example outputs** (research queue, company evaluation, daily brief): the RFC (§P1–P5) gives the proposed output shapes with placeholders only. They contain no numbers or company claims that could be mistaken for evaluations.

---

## 10. Decisions requiring the owner

These are listed in full in the RFC's Decision section (D1–D18). The ones that block S0 are:
- **D13:** land the existing data-normalization branches, and decide whether to approve TTM revenue preference;
- **D18 (S0a):** approve the `IMPLEMENTATION_PLAN.md` §10 reconciliation;
- **D8 / D14:** the cash and benchmark proxies and their data sources.

Everything from S1 onward needs RFC approval: in whole, in part, or with modifications.

---

## 11. Remaining limitations and unresolved risks

1. **Data coverage.** XBRL tagging varies by filer; many companies will remain `INSUFFICIENT_EVIDENCE` for some dimensions. Financials, insurers, REITs and pre-revenue companies need different models and will be `MODEL_INAPPLICABLE` for the compounder template.
2. **Qualitative dimensions.** Competitive advantage and management quality depend on sourced judgment. There is a risk of narrative and prestige bias; mitigations are the forbidden-evidence rules and `ANALYST_INFERENCE` labelling.
3. **No point-in-time consensus estimates.** Forward returns are underwriting assumptions, not market forecasts. Comparing them with implied expectations is only as good as the reverse DCF's identifiability.
4. **Prices.** The Yahoo chart API is unofficial. Unadjusted vs adjusted bases matter (`reverse_dcf.py` already refuses adjusted bases for level comparisons). Benchmark total return needs dividends.
5. **Historical evaluation is not currently feasible** at the requested depth: there is no multi-year PIT fundamentals store and no survivorship-free universe. Any near-term historical claim would be limited and must be labelled as such.
6. **Survivorship and hindsight risk** in defining a "quality universe". It must be defined by an ex-ante rule over point-in-time data, never by today's known winners.
7. **Overfitting risk** from tuning thresholds. Thresholds are set ex ante, versioned and recorded as methodology trials; no lockbox use during development.
8. **Complexity risk** (§3.5). The redesign must beat simple baselines: an index fund, and a simple quality-plus-FCF-yield screen (the analogue of the spec's Benchmark D). Otherwise components should be simplified or removed.
9. **Sizing** without factor or covariance data can only use declared shared drivers. Factor exposure stays `UNKNOWN` until data exists.
10. **Governance.** C1 (a stale status record) means authorization status must be read from the RFCs and design docs, not §10, until S0a lands.
