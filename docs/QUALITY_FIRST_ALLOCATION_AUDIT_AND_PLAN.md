# Quality-First Capital Allocation — Phase 0 Audit, Gap Analysis and Implementation Plan

**Status:** Phase 0 deliverable, **Revision 3** (2026-10-08; factual correction to §3.4 and §4 the same day: the live experiment's conflicts were not restatements). It accompanies `docs/METHOD_CHANGE_RFC_QUALITY_FIRST_CAPITAL_ALLOCATION.md`, which the owner **approved with amendments**: decisions D1–D18 and resolutions U1–U9 (RFC Revision 3). This document is documentation only.

**Authorized now:**
- **S0a:** status reconciliation (PR #14).
- **S0b:** financial-data normalization (part 1 is PR #15; the remaining slices follow as separate PRs, in the owner's order).
- **Canonicalization:** `v2.5` into `ENGINE_SPEC.md` (U5), as a separate draft PR.

**Not authorized:** S1–S8 must not begin until the foundational data defects are resolved, the specification is internally consistent (including RFC K10–K12), and the applicable stage authorization is confirmed. No new output may leave `SHADOW_ONLY`.

**Base commit audited:** `origin/master` at `3b4777f` (methodology `methodology_v2.4`). `methodology_v2.5` is approved; its canonicalization is authorized (U5) and prepared in a separate draft PR. Branch: `methodology/quality-first-capital-allocation`.

**Why Phase 0 stopped before code.** Every substantive part of the redesign falls under `CLAUDE.md` change control and `docs/ENGINE_SPEC.md` §77: research-ranking and attention philosophy, the decision taxonomy, portfolio-risk methodology, scenario and expectations methodology, evaluation methodology, new persisted schemas, and the promotion of new outputs between influence states. Several items were also unauthorized under §82.10 (Opportunity Cost, portfolio optimization, the derived half of Portfolio Risk). The owner has since approved the methodology with amendments; this revision records that approval and the resulting plan.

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

Per `CLAUDE.md`, these are surfaced for the owner. The last column records their status after decisions D1–D18.

| # | Conflict | Evidence | Status after D1–D18 |
|---|---|---|---|
| C1 | `IMPLEMENTATION_PLAN.md` §10.2 is stale relative to the shipped code. | §10.2 lists Thesis Watch as "No implementation exists yet" and the Attention/Research Queue as "not built". `master` ships `thesis_watch/` (evaluator, caller integrations, `attention_queue`, `research_queue`, `daily_brief`), `orchestration/`, `outcomes/`, `open_world_discovery/` and `evaluation/`. | **S0a** (D18): corrected factually, documentation only. |
| C2 | `OPERATIONAL_V1_FREEZE.md` §6 says the Attention/Research Queue is "not built; explicitly unauthorized". | Superseded in practice by the 2026-09-29 Attention RFC and code (commit `3335fe3`). | S0a records the supersession in `IMPLEMENTATION_PLAN.md` §10. The freeze checkpoint itself is a dated historical record, accurate as of `20c5a7f`, and is not rewritten. |
| C3 | The `thesis_watch/daily_brief.py` docstring describes the ordering as "decision-linked -> severity rank -> recency". | Approved Attention RFC item 2 and `attention_queue.py` (lines 28–36): ordering within a section is recency only; the code matches the RFC. | **S0a**: docstring corrected; no behaviour change. |
| C4 | Known data-normalization defects remain on `master`; their fixes exist only on unmerged branches. | **Diluted shares:** `market_data.py:131-134` mixes the basic cover-page count into `DILUTED_SHARES_CONCEPTS`, and diluted shares are not period-classified. **Staleness:** `reverse_dcf.py` resolves each input's latest value independently, with no coherence check. | **S0b** (D13): part 1 (share semantics, coherent snapshots, staleness) in progress; later slices listed in §7. |
| C5 | `ENGINE_SPEC.md` §82.4 "in either direction" is ambiguous. | `decision` already imports upstream packages; no protected upstream package imports downstream. | **Resolved by D12.** Downstream may consume upstream; upstream never depends on downstream, directly or indirectly. Documented in the RFC's "Dependency clarification". U7 is open. |
| C6 | The requested RESEARCH/ABSTAIN outcomes are not in §41's taxonomy. | §41; `decision/human_decision.py:112-126`. | **Resolved by D9.** §41 is unchanged; an engine recommendation vocabulary is used (RFC P4). |
| C7 | `ARCHITECTURE_FROZEN_BY_DEFAULT` (`OPERATIONAL_V1_FREEZE.md` §8). | Architecture changes should come from friction, failure, evaluation or a concrete requirement. | Recorded in the RFC (P0) as the owner-initiated trigger, for these components only. |
| C8 | Approved payoff methodology is qualitative only. | Validated-Asymmetry RFC §5; `underwriting/payoff.py`. | Resolved by design: a separate numeric artifact (RFC P2); `PayoffAssessment` and the classifier are unchanged. |
| C9 | §46.1 forbids price, valuation-multiple and expectations-movement triggers. | `ENGINE_SPEC.md` §46.1. | Resolved by design: a separate valuation-review channel (RFC P5), with `change_basis` including `THRESHOLD_ONLY`. |
| C10 | The `reverse_dcf.py:770-776` comment says the three fundamentals "share one effective_at by construction". | False on `master`: nothing enforces it. It was true only in the excluded `af73eac` lineage, and was carried in by the reconstructed freshness commit `9271633`. | **S0b part 1** makes it true structurally and corrects the comment. |
| C11 | A 2026-09-29 integration commit (`e374480`) recorded an owner decision to exclude the 7-commit `expectations-gap/*` lineage ("drop, don't reconstruct, don't touch `market_data.py`"). | Commit messages `e374480` and `9271633`; the 2 skipped SMG tests on `master` depend on the excluded `f1fd472`. | D13 authorizes re-review and small re-landing. The RFC treats D13 as superseding the earlier exclusion for the D13 scope (U9, flagged for confirmation). |
| C12 | The excluded snapshot-selection commit `af73eac` falls back to the newest *complete* older period when the latest period is incomplete. | `af73eac` commit message ("an incomplete newer period is skipped automatically in favor of the freshest complete one"). | It would re-create the staleness defect (OPTT: a coherent but roughly 13-year-old snapshot). It is **not** re-landed; S0b uses the latest-period anchor instead (§7). |
| C13 | §81.11 says taxes are out of scope unless added later. | D10 allows taxes only when supplied by the human. | Recorded in the RFC (P4) as an explicit, optional, human-supplied amendment. |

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
- 10 of 16 refused with `CONFLICTING_EVIDENCE`. *Corrected 2026-10-08:* an earlier revision of this document attributed these to restated claims without claim continuity. The coherence review (unmerged commit `7c013c0`) found **none** were same-entity restatements:
  - 9 were the quarter vs year-to-date diluted-share period collision (fixed by S0b-1, PR #15);
  - 1 (SAFX) was a different entity's facts filed under the registrant's CIK through an S-4, a correctly detected conflict;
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
2. restatement claim-continuity is decided. Its real incidence is unmeasured (see the correction in §3.4), and applying it needs a representation decision: `docs/METHOD_CHANGE_RFC_S0B3_RESTATEMENT_CONTINUITY_REPRESENTATION.md`, PR #18;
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
10. **Package boundaries** (§82.4, as clarified by D12). Downstream Decision & Portfolio may consume upstream research and underwriting by id. Upstream quality, forward-return and research artifacts never depend on `decision`, `counterfactuals` or `portfolio`, directly or indirectly. Enforcement is import-boundary tests (from S1) plus functional review.
11. **Data honesty.** No fabricated values; `UNKNOWN`, `INSUFFICIENT_EVIDENCE` and `MODEL_INAPPLICABLE` are first-class; no silent substitution of incompatible metrics; staleness is surfaced.
12. **Evaluation discipline.** §51–55 and §81.7 / §81.15 apply. Simple baselines must be beaten; no tuning on hidden or lockbox data; failed trials are recorded.

---

## 6. Dependency map

```text
                    Owner: D1-D18 + U1-U9 decided (2026-10-08)
                    Open: K10-K12 (before S2)   Canonicalization: authorized (U5)
                                   │
          ┌────────────────────────┼─────────────────────────────┐
          ▼                        ▼                             ▼
 S0a Status reconciliation   S0b Data-layer correctness      S0c New data sources
 (AUTHORIZED; docs only)     (AUTHORIZED; small PRs)         (after S0b; D14):
                              part 1: share semantics,        Treasury yields,
                                coherent snapshot,            benchmark TR,
                                staleness detection           liquidity (ADV)
                              part 2+: revenue concept families,
                                net-debt mapping, restatement
                                continuity (U8), TTM (U6)
                                   │
                                   ▼
                        S0d Quality concept ingestion
                        (OCF, capex, SBC, buybacks, dividends,
                         operating income, net income, equity,
                         interest, taxes, basic shares) — data only
                                   │
             ═══════ gate: S0 data defects resolved + spec internally         ═══════
             ═══════ consistent (K10–K12) + stage authorization confirmed     ═══════
                                   │
                ┌──────────────────┴──────────────────┐
                ▼                                     ▼
      S1 QualityAssessment                  S2 ForwardReturnUnderwriting
                └──────────────────┬──────────────────┘
                                   ▼
                        S3 Lane assignment + Lane B hurdle
                                   │
             ┌─────────────────────┼─────────────────────┐
             ▼                     ▼                     ▼
   S4 OpportunitySet +       S5 Valuation-review    S6 SizingGuidance
      AllocationComparison      attention channel      (advisory envelope)
      + cash representation
             └─────────────────────┼─────────────────────┘
                                   ▼
               P9 first demonstration (four-way comparison; fixtures first)
                                   ▼
               S7 Evaluation (≥ 90-day shadow; preregistered historical study)
                                   ▼
               S8 Promotion decisions (never automatic)
```

---

## 7. Implementation plan

Each slice is a separate, reviewable PR with regression tests and documented acceptance criteria. Nothing is merged into `master` by the implementer.

### 7.1 Authorized now

**S0a — status reconciliation (D18; documentation only).**
- **Scope:**
  - correct `IMPLEMENTATION_PLAN.md` §10 (and its header status sentence) to match the shipped code, citing each package's authorizing RFC or design document, or stating plainly that none was found;
  - record the v2.5 approval and the S0a/S0b authorization;
  - correct the `daily_brief.py` ordering docstring (C3).
- Historical checkpoints (for example `OPERATIONAL_V1_FREEZE.md`) are not rewritten.
- **Acceptance:**
  - every package under `src/investment_engine/` appears in §10 with its status and authorizing record;
  - no production behaviour changes, and the full suite is unchanged;
  - statements are verifiable against the code (imports and the module list).

**S0b part 1 — share semantics, coherent snapshots, staleness detection (D13, items 1–3).**
- **S0b-1, diluted vs basic share semantics:**
  - `DILUTED_SHARES_CONCEPTS` contains only `us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding`. The basic, instant cover-page count (`dei:EntityCommonStockSharesOutstanding`) is never a diluted substitute.
  - Diluted-share facts are period-classified like revenue: annual goes to `DILUTED_SHARES_OUTSTANDING`; quarter-only goes to `DILUTED_SHARES_OUTSTANDING_QUARTERLY`; year-to-date and unclassifiable spans are skipped with a recorded reason; instant facts are rejected as malformed for this family.
- **S0b-2, coherent accounting-period snapshot and staleness detection in `ReverseDCFEngine`:**
  - the snapshot anchor is the latest reported period among the repository-resolved duration inputs (revenue, diluted shares);
  - every repository-resolved fundamental must exist at **exactly** that period-end;
  - a newer period that lacks any input is never replaced by an older "complete" period (C12);
  - a violation yields the existing `GapStatus.INSUFFICIENT_EVIDENCE`, with a note naming each input's latest available period. Evidence is preserved;
  - newer quarterly balance sheets do not invalidate an annual snapshot;
  - overrides are exempt, as before;
  - `fundamentals_effective_at` is the anchor, which makes the C10 comment true.
- **Acceptance.** These failure modes are reproduced as tests that fail on unmodified `master` and pass after the fix:
  - stale net debt with current revenue and shares reported as `SOLVED`;
  - quarter vs year-to-date diluted-share collision → false `CONFLICTING_EVIDENCE`;
  - basic cover-page shares used as diluted;
  - stale revenue (an old concept) paired with current shares.

  Also: a coherent annual snapshot still solves when newer quarterly net debt exists; overrides are unaffected; the full suite passes; the change in each existing test is explained (fixtures made coherent where their purpose is unrelated).

### 7.2 Remaining S0 slices (authorized by D13 and U6–U9; separate stacked PRs, in the owner's order)

| Slice | Scope | Governing decision |
|---|---|---|
| S0b-4 | Revenue concept families: resolve across `Revenues` / `RevenueFromContract…` per period, not first-match; un-skip the 2 SMG tests. **Draft PR #16.** | D13 item 4; U9 (re-review `f1fd472`, never resurrect it) |
| S0b-5 | Expanded debt and net-debt mapping, with explicit precedence and cross-validation. **Draft PR #17.** | D13 item 5; U9 (re-review `f944a77` part 3 and `50a071c`) |
| S0b-3 | Restatement continuity: 10-K, 10-K/A, 10-Q and 10-Q/A only, with strict claim identity plus defensible evidence of amendment or restatement; conflicts preserved otherwise. **Blocked on an owner decision:** applying continuity with a shared `claim_id` makes `OPERATIONAL_REPLAY_AS_OF` raise on batch-recorded lineages (RFC, PR #18). | U8 |
| S0b-6 | Optional TTM for compatible flow metrics, with a labelled quarterly weighted-average diluted-share denominator proxy | U6; only after the non-TTM path is correct |
| S0b-7 | Freshness disclosure: price age, and fundamentals' latest unused interim period-end, as metadata (no refusal threshold without a decision) | D13 item 3 |
| S0c | Treasury yields (3-month; point-in-time forward curve if defensible), benchmark total return, liquidity | D14; U3 |
| S0d | Quality concept ingestion, including the basic cover-page share count as its own metric (diagnostic only; RFC K12) | — |
| Canon | `ENGINE_SPEC.md` `v2.5` addendum, §64, and the `methodology_versions` bootstrap row | U5 |

### 7.3 Gated (not authorized until the S0 gate passes)

| Stage | Scope | Key tests |
|---|---|---|
| S1 | `QualityAssessment` (RFC P1), including `QUALITY_WATCHLIST`, the unrated state, `accounting_distortions`, the no-moat-from-ROIC-alone rule, and import-boundary tests | 1, 6, 7, 9 |
| S2 | `ForwardReturnUnderwriting` (P2): the cash-flow identity, an equity-basis terminal value, and the K5 implied-vs-underwritten basis | 2, 3, 6 |
| S3 | Lane assignment by positive identification; the Lane B hurdle (K3 units; BASE only) | 4, 5 |
| S4 | Cash representation, `OpportunitySetSnapshot`, `AllocationComparison` (D10 rule), the recommendation vocabulary | 4, 5, 6, 8 |
| S5 | The valuation-review channel (D15 rule; hysteresis, cooldown, `change_basis`) | 1, 3, 7, 9 |
| S6 | The `SizingGuidance` envelope (D11; K1 safeguards) | 8 |
| P9 | First demonstration: the four-way comparison, on labelled fixtures first | 2, 4, 5 |
| S7 | ≥ 90-day shadow period; preregistered historical evaluation | 10 |
| S8 | Promotion decisions (never automatic) | — |

---

## 8. Acceptance tests for the requested behaviours

All of these run on fixtures labelled `SYNTHETIC_OR_FIXTURE_DERIVED`, never presented as market evidence. Each includes at least one failing example and one passing example. Thresholds are the owner's provisional values (RFC D7, D10, D11, D15).

| # | Behaviour | Passing example | Failing / contrast example | Stage |
|---|---|---|---|---|
| 1 | Exceptional business at a reasonable valuation gets research priority without a catalyst | `QUALITY_ELIGIBLE`; BASE 5-year ≥ 12% and ≥ benchmark + 3 pp; no `ExpectedEvent` → `VALUATION_THRESHOLD_CROSSED` plus a Lane A research question | Same business as `QUALITY_WATCHLIST` → research only, never buy-eligible | S1, S2, S5 |
| 2 | Exceptional business at an excessive valuation fails the hurdle | BASE below cash or the benchmark (+3 pp margin) → `CASH_PREFERRED` or `BENCHMARK_PREFERRED` / `NO_MEANINGFUL_ADVANTAGE` | After a price decline, BASE clears the margin → `ADVANTAGE_ESTABLISHED` is possible | S2, S4 |
| 3 | A price decline without deterioration improves prospective returns and can trigger valuation attention | `change_basis = PRICE_ONLY`; one alert; no Thesis Watch trigger; no repeat within 30 days | `ECONOMIC_QUALITY` trend `DETERIORATING` → `change_basis = BOTH` plus `ECONOMICS_DETERIORATING` | S2, S5 |
| 4 | Speculative business with high bull upside but severe dilution or permanent-loss risk does not outrank a quality alternative | Lane B: excess L 0.10 (within the 15 pp tolerance) and incremental dilution 0.30 → hurdle = R_alt + 0.04 + 0.01 + 0.03 = R_alt + 0.08; candidate BASE below it → `ALTERNATIVE_PREFERRED` | Excess L 0.40 (above 15 pp) → `UNRESOLVED_DOWNSIDE_RISK`, never `ADVANTAGE_ESTABLISHED`, whatever the BULL case | S3, S4 |
| 5 | An attractive speculative investment stays eligible when its payoff compensates for its risk | Lane B: survival `PASS`, every requirement met, BASE ≥ hurdle, excess L ≤ 15 pp → `ADVANTAGE_ESTABLISHED` possible (sized ≤ 2%, aggregate ≤ 10%) | Survival `FAIL` → never eligible | S3, S4, S6 |
| 6 | Missing evidence produces uncertainty or abstention | Missing FCF or shares → `INSUFFICIENT_EVIDENCE` → `ABSTAIN_INSUFFICIENT_EVIDENCE`; unknown BEAR → `INSUFFICIENT_EVIDENCE_TO_SIZE` | Complete data → a determinate result | S1, S2, S4, S6 |
| 7 | Material thesis deterioration affects decisions even when cheap | PROMOTED adverse change plus a `DETERIORATING` trend and a cheap price → `RESEARCH_NEEDED` | No deterioration → normal comparison | S1, S4, S5 |
| 8 | Concentration and correlation constrain recommendations | Shared-driver cluster at 25% → envelope 0; unknown cluster data disclosed, not treated as zero | Unconstrained candidate → the minimum of the other caps | S4, S6 |
| 9 | Existing §46.1, research-queue, Thesis Watch and orchestration invariants are intact | Full suite passes; existing attention sections and `research_queue()` are byte-identical on existing fixtures; valuation items never create a `ThesisWatchEvaluation` | A mutation feeding price into Thesis Watch fails a test | All |
| 10 | Historical evaluation uses only information available at each decision date | `RESEARCH_AS_OF(T)` everywhere; later restatements are invisible at T; delisted names are retained | An injected future filing or price is refused | S0b–S0d, S7 |

---

## 9. Baseline, before/after comparisons and example outputs

- **Regression baseline:** 2385 tests, all passing, 2 skipped, on `3b4777f` (§3.8).
- **Before (representative cases):** the table in §3.8. No quality, forward-return, opportunity-cost or valuation-review output exists for any case.
- **After:** produced only once S1–S5 exist, and on real companies only after S0b–S0d. S0b's own before/after (data-layer outcomes) is reported in its PR.
- **Example outputs:** placeholder shapes only (RFC appendix), including the P9 four-way comparison.

---

## 10. Decisions

**Decided:** D1–D18 and U1–U9 (RFC "Owner decision record").

**Open** (none blocks S0):
- RFC K10–K12, the accounting-basis contradictions between the reverse DCF and the forward equity model, to be confirmed before S2;
- the K12 share-denominator divergence threshold;
- underwriting eligibility requirements for `ORDINARY_NOT_QUALIFIED`;
- the TTM-proxy "materially unsuitable" rule, which S0b-6 will propose.

---

## 11. Remaining limitations and unresolved risks

1. **Data coverage.** XBRL tagging varies. After S0b part 1, more companies will correctly show `INSUFFICIENT_EVIDENCE` rather than false `SOLVED` or `CONFLICTING_EVIDENCE`. That is a correctness improvement, not a coverage improvement. The earlier review estimated **0 of 16** live-experiment companies reach a trustworthy solve after the share and coherence fixes alone.
2. **Qualitative dimensions** depend on sourced judgment. Mitigations: forbidden evidence, `ANALYST_INFERENCE` labelling, and no moat from ROIC alone.
3. **No point-in-time consensus estimates.** Forward returns are underwriting assumptions, not market forecasts.
4. **Prices.** Yahoo is unofficial (kept temporarily, D14). Benchmark total return needs dividends. The age of the price used is not yet disclosed (S0b-7).
5. **Historical evaluation** is not feasible at the requested depth until S0b–S0d and a survivorship-free universe exist. No outperformance will be claimed without sufficient data.
6. **Survivorship and hindsight** in quality-universe definitions. Universes are defined by an ex-ante point-in-time rule.
7. **Overfitting.** Provisional thresholds are owner-set, versioned and recorded as trials, never tuned to backtests.
8. **Complexity** must beat simple baselines (an index, cash, a simple quality-plus-FCF-yield screen).
9. **Sizing** without factor or covariance data uses declared drivers only. Unknowns are disclosed.
10. **Model simplifications** (recorded, not hidden):
    - BEAR loss is a horizon-end figure, not an interim drawdown (U1);
    - the D7 coefficients are not horizon-scaled;
    - the weighted-average diluted share count is a period average, not a period-end or current count (U6, K12).
11. **Accounting basis** (RFC K10, K11). The reverse DCF is enterprise-basis and models no future SBC dilution. The forward model is equity-basis and charges SBC through dilution. Their implied-vs-underwritten comparison is valid only for revenue growth, or through an explicit conversion record.
12. **Accounting period vs data freshness.** A coherent snapshot can still be old: for example, an annual snapshot when newer 10-Q periods exist, or a company that stopped filing. Coherence is enforced (S0b part 1). Freshness is disclosed (`valuation_date_gap_days`; the S0b-7 interim-period disclosure) but not refused, because no refusal threshold has been approved.
13. **Reinvestment uncertainty for cash** (U3). Until S0c provides a defensible point-in-time forward curve, many multi-year cash comparisons will be marked uncertain.
