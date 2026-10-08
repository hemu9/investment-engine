# METHOD CHANGE RFC — Quality-First Capital Allocation

**Status:** **PROPOSED — NOT APPROVED.** Drafted 2026-10-08 at the owner's direction ("Investment Engine — Quality-First Capital Allocation Redesign"). No production code, schema, configuration or `docs/ENGINE_SPEC.md` text is changed by this RFC.

**Proposed methodology version:** `methodology_v2.5`. This is an additive strategic amendment: every `v2.1`, `v2.2` and `v2.4` requirement stays in force, unchanged and unweakened. The version number is the owner's decision (D1), as it was for `v2.4`.

**Companion document:** `docs/QUALITY_FIRST_ALLOCATION_AUDIT_AND_PLAN.md`, the Phase 0 audit, gap analysis, dependency map and staged plan. Conflict numbers C1–C9 below refer to that document.

**What approval would mean.** The methodology below would become binding investment logic for the stages it names, implemented stage by stage (S1–S6), each through the ordinary `CLAUDE.md` workflow.

**What approval would not mean:**
- that anything is implemented;
- that any new output may influence production;
- that any threshold is final.

Every new output starts `SHADOW_ONLY` (§82.5) and needs a separate promotion approval (P8). Every threshold lives in versioned configuration, and its initial value is an explicit owner decision (D3, D7, D10, D11, D15).

Approval may be partial. Each proposal P0–P8 is written to be accepted, modified or rejected on its own, subject to the dependencies in the audit's §6.

---

## Problem

The active methodology is built to find what is materially changing and what is materially mispriced (§0, §6–7). It is built to classify validated asymmetry (§35). It cannot answer the owner's question:

> Where should the next dollar go to achieve the strongest defensible long-term shareholder return, given the alternatives and the risks?

**Structural gaps** (from the audit; each was verified on `master`):

1. **No quality representation.** Business quality (durable advantage, economics, reinvestment runway, resilience, capital allocation, forecastability) is not represented anywhere.
2. **No forward return.** There is no per-share forward shareholder-return model. Approved payoff methodology is deliberately qualitative (C8). The reverse DCF solves one implied variable from flat-margin economics and cannot express what an investor earns from today's price over three or five years.
3. **No comparison against alternatives.** The engine never compares a candidate with alternatives: the best quality alternative, a passive benchmark, cash, or the existing portfolio. Opportunity Cost (§43) is unbuilt and unauthorized (§82.10). Cash is not represented at all.
4. **No valuation channel in attention.** Attention has no channel for "an excellent business became attractively priced". Thesis Watch rightly forbids price and valuation triggers (§46.1, C9).
5. **No sizing discipline.** There is none beyond human judgment. The derived half of Portfolio Risk is unbuilt, and portfolio optimization is unauthorized.

**The result.** The engine's centre of gravity is speculative asymmetry and change detection. A slowly compounding excellent business with moderate upside, and no near-term catalyst, is structurally invisible as a capital-allocation choice.

## Evidence

- **No quality concepts.** A direct search finds no quality metric anywhere in the code (ROIC, FCF conversion, capital intensity, moat). See audit §3.3.
- **9-case "before" baseline.** No quality, forward-return, opportunity-cost or valuation-review output exists for any of the 9 representative cases. See audit §3.8.
- **Fragile real-data path.** The 16-company live experiment (`origin/expectations-gap/live-experiment-001`) found:
  - 2 of 16 reverse DCFs solved;
  - both solved cases paired current fundamentals with net debt over a decade old;
  - 10 of 16 refused because of restated share or revenue claims.

  The defects remain on `master` (C4). Any forward-return model built before they are fixed would inherit them.
- **The constraints the redesign must respect are already canonical:**
  - §35 and §61 (no opaque score);
  - §35.1–35.3 and §82.6 (validated asymmetry, anti-Goodhart);
  - §41 and §81.14 (human-owned decisions and sizing; no optimizer);
  - §46.1 (no valuation triggers);
  - §81.1 (objective hierarchy);
  - §81.12 (contemporaneous opportunity set);
  - §81.13 (horizon-aware returns);
  - §82.5 (influence states).

---

## Proposed change

### P0. Governing principle

Add a capital-allocation objective within §81.1 levels 3–4. It does not change the ordering of the hierarchy: epistemic integrity and calibration still come first.

> Improve human capital-allocation decisions toward the strongest defensible long-term, risk-adjusted shareholder return available among contemporaneous alternatives — including cash and a passive benchmark — while minimizing avoidable permanent capital loss and unnecessary investment complexity.

**Priority between the lanes:**
- **Lane A (quality compounders)** is the primary opportunity class.
- **Lane B (special situations, including speculative asymmetry)** is secondary. It must clear a higher, explicit risk-adjusted hurdle.

**Four rules apply to every new output:**
- A quality label never implies a buy.
- A speculative label never implies a rejection.
- A high score is never proof of an investment (`CLAUDE.md`).
- The engine generating fewer ideas is an acceptable outcome. The objective is better allocation decisions, not more candidates.

The amendment also records itself as the explicit owner-initiated trigger that lifts `ARCHITECTURE_FROZEN_BY_DEFAULT` for these components only (C7).

### P1. Quality Compounder Framework — `QualityAssessment`

**Placement:** Models & Underwriting domain, upstream. It must not import `decision`, `counterfactuals` or `portfolio` (§82.4). It takes **no price or valuation input**, which keeps quality structurally separate from valuation.

**Dimensions.** There are exactly six, and each is assessed separately:

| Dimension | Deterministic metrics where data exists (versioned definitions, D3) | Sourced qualitative evidence |
|---|---|---|
| `COMPETITIVE_ADVANTAGE` | Persistence of returns on capital and margins across a full set of comparable periods; gross-margin stability | Pricing evidence, switching costs, network effects, scale or distribution, disclosed retention or renewal, disruption threats |
| `ECONOMIC_QUALITY` | ROIC; incremental ROIC (only with sufficient comparable periods, otherwise `INSUFFICIENT_EVIDENCE`); FCF = operating cash flow − capex; FCF conversion; capital intensity (capex / revenue); variability of cash flow | Recurring or contracted revenue disclosures, cyclicality |
| `GROWTH_AND_REINVESTMENT_RUNWAY` | Organic growth where disclosed; reinvestment rate; growth consistent with reinvestment × incremental return | Addressable demand, margin sustainability, per-share compounding capacity |
| `FINANCIAL_RESILIENCE` | Net debt / FCF; interest coverage; maturity profile; SBC / revenue; net share-count change. Reuses `SurvivalAssessment` facts and never contradicts or replaces §35.1. | Refinancing exposure, capital-market dependence |
| `MANAGEMENT_AND_CAPITAL_ALLOCATION` | Buyback economics (price paid vs underwritten value, where available); dividend coverage; acquisition spend vs subsequent returns | Insider alignment, capital-structure decisions, acquisition record |
| `DURABILITY_AND_FORECASTABILITY` | Dispersion of historical outcomes; history of guidance accuracy (where disclosed) | Visibility, macro sensitivity, disruption risk, reliability of underwriting assumptions |

**Per dimension, the record holds:**
- `state ∈ {STRONG, ADEQUATE, WEAK, INSUFFICIENT_EVIDENCE, NOT_APPLICABLE}`;
- `trend ∈ {IMPROVING, STABLE, DETERIORATING, UNKNOWN}`;
- `confidence ∈ {HIGH, MEDIUM, LOW}`;
- itemized evidence.

Each evidence item carries an `epistemic_category`:
- `OBSERVED_FACT` (a cited source or a FACT metric observation);
- `DERIVED_METRIC` (a deterministic calculation over cited facts, with a formula id);
- `ANALYST_INFERENCE`;
- `UNVERIFIED_ASSUMPTION`;
- `MISSING_DATA`, which records what is missing and why, and is never omitted.

`INSUFFICIENT_EVIDENCE` is never coerced to `WEAK` or to `ADEQUATE`.

**Forbidden evidence.** These may never support a `STRONG` competitive-advantage or economic-quality state:
- market capitalization;
- price performance;
- index membership;
- popularity, media or analyst prominence;
- historical revenue growth alone;
- a famous counterparty's name alone (§9.1).

**Positive requirement for `STRONG` competitive advantage.** At least one `DERIVED_METRIC` showing persistence of returns or margins across the configured number of comparable periods, plus at least one `OBSERVED_FACT` of a durability mechanism. An `ANALYST_INFERENCE` alone is never sufficient.

**Lane A eligibility.** This is a deterministic rule over dimension states. It is not a weighted sum and produces no composite score. Proposed shape (exact rule and parameters: D3):

```text
QUALITY_ELIGIBLE  iff  COMPETITIVE_ADVANTAGE = STRONG
                   and ECONOMIC_QUALITY      = STRONG
                   and FINANCIAL_RESILIENCE  in {STRONG, ADEQUATE}
                   and every other dimension in {STRONG, ADEQUATE, NOT_APPLICABLE}
                   and none of COMPETITIVE_ADVANTAGE / ECONOMIC_QUALITY /
                       FINANCIAL_RESILIENCE is INSUFFICIENT_EVIDENCE
INSUFFICIENT_EVIDENCE  if any of those three is INSUFFICIENT_EVIDENCE
NOT_ELIGIBLE      otherwise
```

**Anti-Goodhart.** §82.6 extends to `QUALITY_ELIGIBLE`. It is never a discovery target, a count to maximize, or a portfolio ranking by itself.

**Producers:**
- Deterministic metrics are computed in code.
- Qualitative evidence may be extracted by an existing research role under a schema (§33). Its output stays `ANALYST_INFERENCE` unless it cites a source fact.
- A human may author or override any state. The record keeps both values; disagreement is preserved (§3.4), never resolved silently.

### P2. Long-term shareholder-return underwriting — `ForwardReturnUnderwriting`

**Placement:** Models & Underwriting, upstream. It references an `ExpectationsGap`, a `QualityAssessment` (optional), and a `ScenarioSet` or its own explicit assumption branches.

**Starting state.** A single point-in-time, coherent accounting-period snapshot (S0b), resolved with a declared `AsOfMode`:
- revenue base (annual, or TTM if D13 approves it);
- FCF margin;
- net debt and other material claims (leases, preferred, minority interests, where disclosed);
- diluted shares (correct semantics);
- an `UNADJUSTED` price, with its trading date and staleness.

An incoherent snapshot (inputs from different periods beyond a configured tolerance), a stale price, or conflicting claims is refused. The result is `INSUFFICIENT_EVIDENCE` or `CONFLICTING_EVIDENCE`, with the reason recorded and nothing silently substituted.

**Per branch (`BEAR`/`BASE`/`BULL`) and per horizon (3 years and 5 years; D4), the assumptions are explicit and cited:**
- revenue CAGR;
- FCF-margin path (terminal-year margin);
- reinvestment requirement (capex / revenue, or reinvestment rate);
- incremental return on reinvested capital;
- annual SBC dilution;
- net buyback yield, and the cash it consumes;
- dividends and distributions;
- net-debt path;
- terminal valuation method and parameter: exit FCF yield, or exit multiple of FCF (D4).

**Outputs, computed deterministically:**
- terminal per-share value;
- cumulative distributions per share;
- annualized total shareholder return, by the declared annualization convention (proposed: IRR of today's price against per-share distributions plus terminal value; D4).

**Consistency checks.** These are flagged, never silently corrected:
- growth vs reinvestment × incremental return;
- buybacks vs available FCF after dividends and debt service;
- terminal margin outside the company's observed range without a cited justification;
- share count vs SBC and buybacks.

**Scenario weights.** Weights are optional. When present, each carries `weight_basis ∈ {JUDGMENTAL, EMPIRICALLY_CALIBRATED}`. `EMPIRICALLY_CALIBRATED` requires a cited calibration record; none exist, so all initial weights are `JUDGMENTAL`. A weighted figure is named `JUDGMENTAL_WEIGHTED_RETURN`. It is never presented as a probability-calibrated expectation.

**Implied vs underwritten.** The cited `ExpectationsGap`'s implied growth or margin is compared with the BASE assumptions, and the gap is recorded. If the gap is `UNDERIDENTIFIED` or `MODEL_INAPPLICABLE`, that state passes through unchanged (§81.6). A cheap-looking multiple alone is never treated as undervaluation (§7).

**Also recorded:**
- **uncertainty:** a sensitivity table over each key assumption;
- **downside:** BEAR return and peak-to-trough value change;
- **missing critical data;**
- **thesis invalidation conditions:** cited from `ThesisVersion.invalidation_conditions` where a thesis exists.

**Applicability.** Negative FCF, pre-revenue, financials, insurers and REITs are `MODEL_INAPPLICABLE` for this template. They route to Lane B's alternative modelling: milestone and funding-path scenarios on the existing `ScenarioSet`, the survival gate, and a funding-stress test. The compounder template is never forced.

**Relationship to existing methodology.**
- `PayoffAssessment` and the Validated-Asymmetry classifier are **unchanged**. They do not consume these numeric returns.
- This amends the Validated-Asymmetry RFC §5's "no expected-value calculation" stance only by adding this separate artifact (C8).
- §36's scenario structure and §81.9's completeness assessment continue to apply. A `ForwardReturnUnderwriting` built from a `ScenarioSet` cites that set's `ScenarioCompletenessAssessment` when one exists.

### P3. Two investment lanes — `OpportunityLaneAssignment`

**Lane assignment** is a deterministic rule over existing states. It is not a judgment of attractiveness:
- **`LANE_A_QUALITY_COMPOUNDER`:** `QUALITY_ELIGIBLE`, and `ForwardReturnUnderwriting` is applicable. No catalyst is required. Temporary valuation compression with an unchanged thesis is a legitimate route to attractiveness.
- **`LANE_B_SPECIAL_SITUATION`:** every other researched opportunity. This includes emerging businesses, turnarounds, event-driven situations, capital-intensive growth and speculative asymmetry.
- **`UNASSIGNED_INSUFFICIENT_EVIDENCE`:** when the quality assessment is `INSUFFICIENT_EVIDENCE`. It stays researchable and is never dropped.

**Lane B requirements.** Each is a separate, cited record; a missing requirement blocks `ADVANTAGE_ESTABLISHED` (P4) but never blocks research:
- an explicit downside scenario;
- a funding and dilution stress test: cash runway under a BEAR operating path, shares issued if forced to raise at a stressed price, and per-share impact;
- execution-risk analysis;
- evidence of mispricing (`MispricingState` and the `ExpectationsGap`);
- required catalysts or operating milestones as `ExpectedEvent`s;
- the existing Validated-Asymmetry classification, unchanged. `EMERGING_VALIDATION` remains researchable.

**Lane B hurdle.** It is configurable and justified, with no hard-coded constant. Proposed form (coefficients: D7):

```text
lane_b_required_return(h) =
    max( best eligible Lane A BASE return(h),
         passive benchmark expected return(h),
         cash yield(h) )
  + base_premium
  + downside_coefficient  × max(0, |BEAR loss| − reference BEAR loss of the Lane A comparator)
  + dilution_coefficient  × stressed per-share dilution
  + survival_adjustment   (WATCH > PASS; FAIL is never eligible, §35.1)
```

The coefficients are set ex ante, recorded as a methodology trial (§81.7) and never tuned on backtests. If no eligible Lane A comparator exists, the passive benchmark is the comparator.

### P4. Opportunity-cost engine — `OpportunitySetSnapshot` and `AllocationComparison`

**Placement:** Decision & Portfolio domain, downstream. It consumes upstream artifacts by id and never modifies them (§82.4; dependency direction D12). This authorizes §43 Opportunity Cost (currently listed in §82.10).

**When it runs:**
- for every proposed `ADD` or new `BUY` the human asks to compare;
- for each existing holding on a scheduled review, to detect relative-opportunity deterioration.

**What it compares**, using evidence available as of the decision date only (`RESEARCH_AS_OF(decision_time)`):
1. the candidate: BEAR, BASE and BULL returns; downside; lane; quality states; confidence; data health;
2. the strongest eligible Lane A alternative. This comes from an `OpportunitySetSnapshot`: the contemporaneous, point-in-time set of `QUALITY_ELIGIBLE` companies with a current underwriting, frozen with its membership hash (§81.12);
3. a diversified passive-equity benchmark (definition and expected-return method: D8);
4. cash or short-duration Treasuries, at the contemporaneous 3-month bill yield (D8, D14);
5. portfolio impact: post-trade weight, shared-driver and cluster concentration, existing position size, liquidity (ADV), and the requested funding source.

**What it accounts for:**
- forecast uncertainty (ranges and sensitivity, never point estimates alone);
- liquidity and concentration;
- correlated exposures (declared shared drivers; factor exposure is `UNKNOWN` until data exists);
- existing size;
- transaction costs from `DecisionExecutionContext` assumptions;
- taxes only where the human supplies them (D10). Otherwise they are recorded as `NOT_INCLUDED`.

**Comparison rule.** It never ranks by bull case or expected CAGR alone. `ADVANTAGE_ESTABLISHED` requires all of the following:
- the BASE advantage over the best alternative is at least the materiality margin;
- the advantage survives the sensitivity range (no overlap rule);
- the BEAR outcome is within the downside tolerance relative to the alternative;
- confidence is not `LOW`;
- data health is `GOOD`;
- for Lane B, the hurdle and every Lane B requirement in P3 are met.

The margin and the tolerance are set in D10.

**Engine recommendation vocabulary.** This is a closed list and is decision support only:

```text
ADVANTAGE_ESTABLISHED
NO_MEANINGFUL_ADVANTAGE
ALTERNATIVE_PREFERRED        (a named Lane A alternative is stronger)
BENCHMARK_PREFERRED
CASH_PREFERRED
RESEARCH_NEEDED              (thesis deterioration, a missing Lane B requirement,
                              or a resolvable critical unknown)
ABSTAIN_INSUFFICIENT_EVIDENCE
```

§41's human `DecisionAction` taxonomy is **unchanged**. RESEARCH and ABSTAIN exist as engine recommendations, not human actions (C6, D9). The rationale is deterministic templated text generated from the structured fields; no LLM is used.

**New persisted schema:**
- cash representation: an additive `PortfolioSnapshot` field, or a sibling record (D17);
- `OpportunitySetSnapshot`;
- `AllocationComparison`.

### P5. Quality-first discovery and attention

**A valuation-review channel separate from Thesis Watch.** It is derived and not persisted, like the existing brief. Nothing in it creates or influences a `ThesisWatchEvaluation`, so §46.1 is unchanged.

**The four approved Attention sections are unchanged** in content, grouping, ordering and next-step text. New sections are appended beside them. Each is unranked, uses recency order with a stable-id tiebreak (as in 09-29 RFC items 1–2), and has a closed next-step text (research actions only):

| Section | Meaning | `change_basis` |
|---|---|---|
| `VALUATION_THRESHOLD_CROSSED` | A Lane A company's BASE return crossed the configured attractiveness threshold, with hysteresis | `PRICE_ONLY` / `FUNDAMENTAL` / `BOTH`, derived deterministically |
| `FORWARD_RETURN_IMPROVED_WITHOUT_DETERIORATION` | Prospective return rose because of price, with no deteriorating quality trend and no PROMOTED adverse change | `PRICE_ONLY` |
| `ECONOMICS_DETERIORATING` | A previously eligible company has a quality dimension trend `DETERIORATING`, or a PROMOTED adverse `ChangeCandidate` | `FUNDAMENTAL` |
| `REALLOCATION_CANDIDATE` | A holding's scheduled `AllocationComparison` returned `ALTERNATIVE_PREFERRED`, `BENCHMARK_PREFERRED` or `CASH_PREFERRED` | n/a |
| `HIGH_CONFIDENCE_ALLOCATION` | `ADVANTAGE_ESTABLISHED` with `HIGH` confidence. Surfaced only after P8 promotion. | n/a |

**Noise control:**
- each crossing alerts once;
- alert identity is `(company_id, threshold_id, direction, regime_id)`;
- a hysteresis band and a cooldown apply (D15);
- scheduled reviews follow a configured cadence, such as after each periodic filing, instead of daily re-alerting.

**Research queue.** New derived `ResearchQuestion` source types for Lane A, each generated only from a structural gap in a persisted artifact (the 09-29 "no hallucinated task" discipline):
- `RESOLVE_MISSING_CRITICAL_DATA`;
- `VERIFY_DURABILITY_MECHANISM`;
- `RECONCILE_IMPLIED_VS_UNDERWRITTEN`.

The three existing sources are unchanged.

**Discovery screens.** These are deterministic, over persisted assessments:
- high-quality businesses with temporary operating problems (eligible, with a recent trend dip and an improved forward return);
- valuation compression at strong cash generators;
- improving incremental economics;
- undemanding implied expectations (implied growth below the BASE case and below history).

Special-situation discovery (Change Discovery and Open-World Discovery) is preserved and labelled Lane B.

### P6. Capital-allocation discipline — `SizingGuidance` (an envelope, not an optimizer)

**Placement:** Decision & Portfolio, downstream. Final sizing remains human-owned (§81.14). No trade is ever executed.

**The guidance is a maximum-weight envelope**, the minimum of these configured caps (D11):
- a lane cap;
- a quality-state cap;
- a downside cap: the BEAR loss × the per-position loss budget;
- an uncertainty cap, from sensitivity width and confidence;
- a liquidity cap (ADV);
- a shared-driver cluster cap;
- an absolute single-name cap. No single-stock all-in is permitted.

A higher expected return **never raises** a cap above the quality, downside and uncertainty caps. The largest positions therefore do not go automatically to the highest estimated upside. There is no objective function, no solver and no target weights. That distinguishes this envelope from the "portfolio optimization" that §82.10 leaves unauthorized; D11 asks the owner to confirm the distinction.

**Portfolio diagnostics.** These show capital, BEAR-weighted risk and cluster exposure by Lane A, Lane B and cash. No category has a "correct" weight.

### P7. Evaluation and regression

- **Baseline before any change.** Done: 2385 tests pass on `3b4777f`, and the 9-case "before" table (audit §3.8).
- **Golden and regression tests** for the ten required behaviours (audit §8), with failing and passing examples. All are labelled `SYNTHETIC_OR_FIXTURE_DERIVED`.
- **Historical evaluation** compares the policy against the existing engine, a diversified index strategy, and a predetermined, point-in-time investable quality universe. It runs only on data available at each decision date, and is preregistered:
  - the universe rule is fixed ex ante on point-in-time data, never from today's known winners;
  - parameters are frozen;
  - DEVELOPMENT, VALIDATION and HIDDEN partitions and a lockbox are used (§53, §81.7, §81.15);
  - costs, drawdowns and cash-flow assumptions are included;
  - simple baselines are included: an index fund, and a simple quality-plus-FCF-yield screen (the Benchmark D analogue).

  Inconclusive results are reported as inconclusive. This is not feasible on current data (audit §11.5). It is gated on S0b–S0d, and the first preregistration is its own approval step.
- **Prospective shadow period.** All new outputs run `SHADOW_ONLY` for a configured period before any promotion is proposed.
- **No tuning to past winners.** Parameters are never tuned to maximize backtest performance or rediscover past winners. Every variant, including failed ones, is recorded as a methodology trial. This provides the first real rows for `methodology_trials`, making that §81.7 persistence ripe.

### P8. Influence and promotion

Every new artifact and section starts `SHADOW_ONLY`. Promotion to `INFORMATIONAL_ONLY` or `DECISION_SUPPORT_ELIGIBLE` is a separate owner approval for each output. It is informed by the P7 evidence and the shadow period. No state permits trading (§82.5).

---

## Alternative explanations and alternatives considered

| Alternative | Why it was not chosen |
|---|---|
| A single composite quality score | Forbidden by §35 and §61; the owner's request also excludes it. Dimension states plus an explicit eligibility rule are auditable. |
| Replacing validated asymmetry with quality | Validated asymmetry is a hard requirement (`CLAUDE.md`). It is kept intact as Lane B's underwriting state. |
| Valuation alerts as Thesis Watch triggers | Forbidden by §46.1. It would also conflate price movement with thesis change. |
| Numeric returns inside `PayoffAssessment` | It would silently change approved methodology and the Validated-Asymmetry classifier's inputs. A separate artifact keeps both auditable. |
| A portfolio optimizer | Unauthorized (§82.10). The owner forbids all-in sizing and automatic execution. An envelope keeps sizing human-owned. |
| Index-only allocation | It is a legitimate outcome and is built in as the benchmark comparator and `BENCHMARK_PREFERRED`. The system must beat it to justify itself (§80 Principle 9). |
| Building the models before fixing the data | Rejected: the live experiment shows that defects would flow into decision-relevant numbers (C4). |

## Historical cases affected

**None retroactively.** No persisted record is rewritten. Every existing record keeps its own `methodology_version` (§64).

The 9-case golden corpus and its expected outputs are unchanged. New behaviour appears only in new artifacts and new attention sections.

## Expected benefit

- **Answering the core question.** The engine can now answer "where should the next dollar go?", explicitly against the best quality alternative, an index and cash.
- **Recognizing quality.** An excellent business at an attractive forward valuation becomes visible without a catalyst. One at an excessive price fails the hurdle.
- **Pricing the risk of speculation.** Speculative ideas must pay for their additional uncertainty, dilution and permanent-loss risk, but are not rejected by label.
- **Fewer, better-justified recommendations,** with explicit abstention.

None of this is demonstrated yet. It must be shown by P7, against simple baselines.

## Potential failure modes

1. Quality labels drift into prestige proxies (Goodhart). Mitigated by the forbidden-evidence rules and the §82.6 extension.
2. Data gaps make most companies `INSUFFICIENT_EVIDENCE`, so the engine says little. That is honest, but low value until S0b–S0d land.
3. Judgmental scenario weights are read as calibrated probabilities. Mitigated by `weight_basis` labelling.
4. Threshold, hurdle and cap values are arbitrary or later tuned to backtests. Mitigated by ex-ante setting, versioned configuration and trial recording.
5. Valuation alerts become noisy. Mitigated by hysteresis, cooldown and cadence.
6. Survivorship or hindsight enters the quality-universe definition. Mitigated by an ex-ante point-in-time rule and keeping delisted names.
7. The full system fails to beat an index or a simple quality-plus-FCF-yield screen. Then the components are simplified or removed (§52).

## Simple baseline comparison

The required comparators are:
1. a diversified index fund;
2. cash at the contemporaneous bill yield;
3. a simple deterministic screen: an ex-ante quality rule plus FCF yield (Benchmark D analogue);
4. the existing engine (the current 9-case behaviour and its eventual historical replay).

No result exists yet.

## Validation results

None. Nothing is implemented.

## Hidden-test result

None. No hidden or lockbox data has been accessed or exposed for this RFC.

---

## Decision (pending — requires the owner)

| # | Decision | Recommendation |
|---|---|---|
| D1 | Approve the governing principle (P0); choose the methodology version | Approve; `methodology_v2.5` (additive) |
| D2 | Quality dimensions, states, evidence categories and forbidden evidence (P1) | Approve as written |
| D3 | Metric definitions (ROIC, FCF and SBC treatment, the incremental-ROIC window); the eligibility rule and its initial thresholds | Owner sets the thresholds. Definitions to follow standard filings-based formulas, versioned. |
| D4 | Horizons (3 and 5 years), annualization (IRR), terminal method (exit FCF yield vs multiple), discount-rate policy for comparisons, consistency tolerances | 3 and 5 years; IRR; exit FCF yield. Owner sets the tolerances. |
| D5 | Scenario-weight policy (P2) | All `JUDGMENTAL` until calibration exists |
| D6 | Lane rules and Lane B requirements (P3) | Approve as written |
| D7 | Lane B hurdle form and initial coefficients | Approve the form; owner sets the coefficients ex ante |
| D8 | Passive benchmark (instrument and expected-return method); cash proxy | Broad US total-market index; expected return = a cash yield plus a stated, labelled equity premium (simplest honest choice); 3-month T-bill |
| D9 | Recommendation vocabulary vs §41 | Keep §41 unchanged; adopt the P4 vocabulary engine-side |
| D10 | Materiality margin, downside tolerance, the uncertainty-overlap rule, transaction costs, optional human-supplied taxes (amends §81.11's "taxes out of scope") | Owner sets the values; taxes optional and human-supplied |
| D11 | Authorize the rule-based `SizingGuidance` envelope as distinct from optimization; set the caps and the single-name cap | Authorize the envelope; owner sets the caps |
| D12 | §82.4 dependency direction: may the downstream `decision` and `portfolio` code import the new upstream artifacts? (current code already does this for `research`, `underwriting` and others) | Confirm "upstream must not import downstream" as the reading for these components |
| D13 | Land the existing `expectations-gap/*` data fixes (S0b); approve or reject TTM revenue preference | Land the fixes after re-review; decide TTM separately |
| D14 | Data sources: Treasury yields, benchmark total-return series, liquidity; keep or replace the Yahoo price feed | Public Treasury yield source; benchmark TR from a named PIT feed; keep Yahoo for now with the caveat recorded |
| D15 | Valuation-review sections, thresholds, hysteresis, cooldown and cadence (P5) | Approve the sections; owner sets the values |
| D16 | Evaluation plan: preregistration approach, baselines, lockbox, shadow-period length, promotion criteria (P7, P8) | Approve the approach; preregistration is a separate later approval |
| D17 | New persisted schemas: `QualityAssessment`, `ForwardReturnUnderwriting`, `OpportunityLaneAssignment` (plus Lane B stress records), `OpportunitySetSnapshot`, `AllocationComparison`, cash representation, `SizingGuidance` | Approve; each lands in its stage |
| D18 | Reconcile the `IMPLEMENTATION_PLAN.md` §10 status record with shipped code (audit C1–C3; S0a) | Approve as a docs-only slice |

---

## Appendix — proposed output shapes (illustrative placeholders only)

These show structure only. They contain no data about any real company and make no claim about any security.

```text
QUALITY ASSESSMENT  <company_id>  as_of <T>  mode RESEARCH_AS_OF  methodology_v2.5 (proposed)
  COMPETITIVE_ADVANTAGE   <STATE> trend <TREND> confidence <CONF>
      DERIVED_METRIC   <formula_id> over <n> comparable periods  [obs ids]
      OBSERVED_FACT    <cited disclosure>                        [source ids]
      MISSING_DATA     <what is missing, why>
  ECONOMIC_QUALITY        <STATE> ...
  ... (six dimensions)
  LANE A ELIGIBILITY      <QUALITY_ELIGIBLE | NOT_ELIGIBLE | INSUFFICIENT_EVIDENCE>  rule <rule_id>

FORWARD RETURN  <company_id>  price <p> (<trading_date>, staleness <d>)  snapshot <period>
  horizon 5y   BEAR <r_bear>  BASE <r_base>  BULL <r_bull>   (annualized, IRR)
  weights JUDGMENTAL <w_bear>/<w_base>/<w_bull>  ->  JUDGMENTAL_WEIGHTED_RETURN <r>
  implied (reverse DCF) growth <g_imp> vs BASE <g_base>   identifiability <STATUS>
  consistency  <OK | FLAGGED: growth vs reinvestment × incremental return>
  missing critical data  <list>     invalidation  <cited conditions>

ALLOCATION COMPARISON  candidate <id> (Lane <A|B>)  as_of decision_time
  candidate BASE <r> [sens <lo>..<hi>]  BEAR <r>
  best Lane A alternative <id> BASE <r> BEAR <r>   benchmark <r>   cash <y>
  portfolio impact: post-trade weight <w> (cap <c>), cluster <name> <w_cluster>
  recommendation  <ADVANTAGE_ESTABLISHED | NO_MEANINGFUL_ADVANTAGE | ... | ABSTAIN_INSUFFICIENT_EVIDENCE>
  rationale (templated): "<candidate> BASE exceeds <alternative> by <d>, which is within the
  sensitivity range; no meaningful advantage is established."

DAILY BRIEF  (existing four sections unchanged)  +  VALUATION REVIEW
  VALUATION_THRESHOLD_CROSSED      <company> <direction> threshold <id>  basis <PRICE_ONLY>
      Next step: "Re-underwrite the base case before treating the new return as decision-relevant."
  ECONOMICS_DETERIORATING          <company> <dimension> DETERIORATING  basis <FUNDAMENTAL>
      Next step: "Review whether the deterioration changes the quality assessment."
```
