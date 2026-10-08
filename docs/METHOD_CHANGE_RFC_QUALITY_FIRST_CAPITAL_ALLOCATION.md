# METHOD CHANGE RFC — Quality-First Capital Allocation

**Status:** **APPROVED WITH AMENDMENTS by the owner, 2026-10-08, decisions D1–D18.** This is Revision 2. It incorporates every approval and amendment and records the owner's decision text in summary (§"Owner decision record").

**Methodology version:** approved for adoption as `methodology_v2.5`. All `v2.1`, `v2.2` and `v2.4` requirements and invariants remain in force unless this RFC explicitly amends them.

**Not yet canonicalized.** `docs/ENGINE_SPEC.md` is unchanged and still names `methodology_v2.4` as active, and no `methodology_versions` row exists for `v2.5`. Canonicalization (an `ENGINE_SPEC.md` addendum, the §64 version list, and the bootstrap row) is a separate step that has **not** been performed (U5).

**Implementation status:**
- Only S0a (status reconciliation) and S0b (financial-data normalization) are authorized now.
- S1–S8 must not begin until S0 data correctness is demonstrated and this specification is internally consistent. Each stage also needs the U-decisions it depends on (U1–U9 below) to be resolved first.
- No new output may leave `SHADOW_ONLY`.

**Companion document:** `docs/QUALITY_FIRST_ALLOCATION_AUDIT_AND_PLAN.md`: the audit, conflicts C1–C13, dependency map and staged plan.

**What approval means.** The methodology below is binding investment logic for the stages it names. Each stage is implemented through the ordinary `CLAUDE.md` workflow, and each schema lands only when its stage needs it, after its contract, provenance, invariants and tests are documented (D17).

**What approval does not mean:**
- that anything beyond S0a/S0b is implemented;
- that any threshold is validated or optimal. Every number below is an **owner-authorized provisional assumption** for shadow testing, held in versioned configuration and recorded as a methodology trial (§81.7);
- that any output may influence production.

---

## Owner decision record (2026-10-08)

| # | Decision | Effect on this revision |
|---|---|---|
| D1 | Approve with amendments; adopt `methodology_v2.5` once incorporated; preserve `v2.4` invariants | This revision; canonicalization pending (U5) |
| D2 | Approve the six dimensions, epistemic categories, and the ban on price performance or popularity as quality evidence | P1 |
| D3 | Conditional approval. Filing-grounded ROIC and FCF. FCF = OCF − capex, with SBC modelled separately as a shareholder cost. Minimum 3 comparable fiscal years, preferably 5. Incremental ROIC only when reliable. No moat from ROIC alone. Explain accounting distortions. Add `QUALITY_WATCHLIST`. Add an explicit unrated / alternative-model state. | P1 |
| D4 | 3-year and 5-year annualized returns, by IRR with timed distributions; exit FCF yield preferred; versioned assumptions and sensitivities; no double-counting of dividends, buybacks, reinvestment or net-debt changes | P2; K5–K6 |
| D5 | Scenario weights stay judgmental until calibrated | P2 |
| D6 | Keep both lanes and the Lane B requirements. Non-Lane-A ≠ speculative. Support inapplicable and insufficient-evidence states. | P3 |
| D7 | Shadow: Lane B premium 4 pp over the strongest comparable alternative; excess BEAR-loss coefficient 0.10; incremental stressed-dilution coefficient 0.10; survival WATCH +3 pp; FAIL ineligible. No double-counting. Provisional. | P3; K3 |
| D8 | Broad US total-market benchmark; 3-month T-bill cash proxy; judgmental equity premium 4 pp over the Treasury yield, with sensitivity; a current short yield is never treated as guaranteed for 5 years | P4; K4 |
| D9 | §41 is unchanged; a separate engine recommendation vocabulary is used | P4 |
| D10 | Shadow: materiality margin 3 pp annualized; downside tolerance ≤ 15 pp additional cumulative BEAR loss unless an explicit unresolved-risk state is returned; the uncertainty-overlap rule is kept; evidence-based costs, or an illustrative 10 bp per side for liquid fixtures; taxes only when supplied by the human | P4 |
| D11 | Rule-based sizing guidance, not optimization. Shadow caps: Lane A name 10%; Lane B name 2%; aggregate Lane B 10%; shared driver 25%; absolute name 10%; stress-loss budget 2% of NAV. Downside cap = loss_budget / BEAR_loss_fraction, with safeguards. Advisory only. | P6; K1 |
| D12 | §82.4: downstream Decision & Portfolio may consume upstream research and underwriting; upstream never depends on downstream decisions, targets or sizing, directly or indirectly | §"Dependency clarification" |
| D13 | Re-review the existing normalization fixes and land them in small tested PRs, in priority order: share semantics; coherent snapshots; staleness and conflict detection; revenue concept families; debt mapping. Optional TTM = FY − prior YTD + current YTD, derived, with compatibility checks. | S0b; K7 |
| D14 | Authoritative Treasury data; documented PIT total-return benchmark; observed liquidity; Yahoo kept temporarily with recorded limitations; no fabricated availability | P4, S0c |
| D15 | Shadow valuation alert: BASE 5-year ≥ 12% **and** ≥ benchmark + 3 pp; hysteresis 1.5 pp; 30-day cooldown; re-evaluated on new material filings and weekly price checks; price-only events never become thesis changes | P5; K8 |
| D16 | PIT integrity, ex-ante methodology, baselines, no survivorship or look-ahead; no unsupported outperformance claims; ≥ 90-day prospective shadow period; never automatic promotion | P7, P8 |
| D17 | Schemas approved in stages, when each stage needs them | All |
| D18 | Correct the stale status documentation; factual and documentation-only | S0a |

---

## Problem

The active methodology is built to find what is materially changing and what is materially mispriced (§0, §6–7). It is built to classify validated asymmetry (§35). It cannot answer the owner's question:

> Where should the next dollar go to achieve the strongest defensible long-term shareholder return, given the alternatives and the risks?

**Structural gaps** (each verified on `master`; audit §3):

1. **No quality representation.** There is no representation of business quality anywhere.
2. **No forward return.** There is no per-share forward shareholder-return model. Approved payoff methodology is qualitative only (C8).
3. **No comparison against alternatives.** The engine never compares a candidate with the best quality alternative, an index, or cash. Opportunity Cost is unbuilt and unauthorized (§82.10), and cash is not represented at all.
4. **No valuation channel in attention.** Thesis Watch correctly forbids price and valuation triggers (§46.1, C9).
5. **No sizing discipline** beyond unaided human judgment.

**The result.** The engine's centre of gravity is change detection and speculative asymmetry. An exceptional business at a reasonable price, with no near-term catalyst, is structurally invisible as a capital-allocation choice.

## Evidence

- Audit §3.3 and §3.8 show no quality, forward-return, opportunity-cost or valuation-review output anywhere, including on all 9 representative cases.
- The 16-company live experiment and the earlier input-coherence review (both on unmerged branches) show the input layer is not yet decision-grade:
  - stale net debt was reported as `SOLVED`;
  - 9 of 10 `CONFLICTING_EVIDENCE` cases were quarter vs year-to-date diluted-share collisions;
  - one case (SAFX) was a genuine conflict between two entities, introduced through merger-registration filings.

  Hence S0b comes first (C4).

---

## Proposed change (as amended)

### P0. Governing principle

Add a capital-allocation objective within §81.1 levels 3–4. The hierarchy's ordering is unchanged:

> Identify exceptional businesses at attractive prices, and improve human capital-allocation decisions toward the strongest defensible long-term, risk-adjusted shareholder return available among contemporaneous alternatives — including cash and a broad index — while minimizing avoidable permanent capital loss and unnecessary complexity.

**Rules for the engine:**
1. **Decision quality first.** Prioritize decision quality, financial-data integrity, comparative underwriting and simplicity. Do not optimize the engine for discovering more speculative multibaggers. Producing fewer candidates is acceptable.
2. **Lane priority.** Lane A (quality compounders) is primary. Lane B (special situations) is secondary and must clear a higher, explicit hurdle.
3. **No label decides.** A quality label never implies a buy. A speculative label never implies rejection. Not being Lane A never implies speculative.
4. **No arbitrary scores.** No conviction score and no ranking machinery without demonstrated incremental decision value (§3.5, §52).
5. **Cash and boring are legitimate.** The engine must be able to prefer a boring but exceptional business to an exciting speculative story, and to choose cash.

This amendment is the explicit owner-initiated trigger that lifts `ARCHITECTURE_FROZEN_BY_DEFAULT` for these components only (C7).

### P1. Quality Compounder Framework — `QualityAssessment` (S1)

**Placement:** Models & Underwriting, upstream. It has no price or valuation input; quality stays structurally separate from valuation. It never depends on `decision`, `counterfactuals` or `portfolio`, directly or indirectly (D12).

**Six dimensions** (D2):
- `COMPETITIVE_ADVANTAGE`;
- `ECONOMIC_QUALITY`;
- `GROWTH_AND_REINVESTMENT_RUNWAY`;
- `FINANCIAL_RESILIENCE` (reuses `SurvivalAssessment` facts and never replaces §35.1);
- `MANAGEMENT_AND_CAPITAL_ALLOCATION`;
- `DURABILITY_AND_FORECASTABILITY`.

**Per dimension, the record holds:**
- `state ∈ {STRONG, ADEQUATE, WEAK, INSUFFICIENT_EVIDENCE, NOT_APPLICABLE}`;
- `trend ∈ {IMPROVING, STABLE, DETERIORATING, UNKNOWN}`;
- `confidence ∈ {HIGH, MEDIUM, LOW}`;
- itemized evidence.

Each evidence item carries one of `OBSERVED_FACT`, `DERIVED_METRIC` (with a formula id), `ANALYST_INFERENCE`, `UNVERIFIED_ASSUMPTION` or `MISSING_DATA`. `INSUFFICIENT_EVIDENCE` is never coerced to another state.

**Metric definitions** (D3; versioned; filing-grounded):

| Metric | Definition |
|---|---|
| FCF | Operating cash flow − capital expenditures, from the same filing period |
| SBC | Never added back as "free". It is modelled separately as a shareholder cost through dilution (P2), or an equivalent consistent treatment, never both. |
| ROIC | Filing-grounded NOPAT / average invested capital, using a versioned formula id |
| Incremental ROIC | Computed only over enough comparable periods. It is `INSUFFICIENT_EVIDENCE` when the change in invested capital is small, zero or negative, or acquisitions or accounting changes make the ratio unreliable. |

**Evidence window:** at least 3 comparable fiscal years where applicable; 5 preferred. A shorter history is `INSUFFICIENT_EVIDENCE` for persistence claims.

**`accounting_distortions`** is an explicit list. It names, for example:
- negative or near-zero invested capital (such as after large buybacks);
- goodwill-dominated capital;
- material lease or revenue-recognition changes;
- capitalized vs expensed development costs.

It explains how each affects the metrics. Misleading denominators are flagged, never silently used.

**Forbidden evidence for business quality** (D2). None of these may support any quality state:
- market capitalization;
- price performance;
- index membership;
- popularity, media or analyst prominence;
- historical growth alone;
- a famous counterparty's name alone (§9.1).

**No moat from ROIC alone** (D3). `COMPETITIVE_ADVANTAGE = STRONG` requires both:
- a `DERIVED_METRIC` showing persistence of returns or margins across the evidence window;
- at least one `OBSERVED_FACT` of a durability mechanism: pricing, switching costs, network effects, scale or distribution, or contracted or recurring revenue.

High reported ROIC on its own is never sufficient.

**Classification.** This is a deterministic rule over dimension states. It is not a weighted sum and produces no composite score; exact thresholds are versioned (D3). The critical dimensions are `COMPETITIVE_ADVANTAGE`, `ECONOMIC_QUALITY` and `FINANCIAL_RESILIENCE`. The rules are evaluated **in this order**, and the first match wins:

| Order | State | Rule | Buy-eligible? |
|---|---|---|---|
| 1 | `QUALITY_UNRATED_ALTERNATIVE_MODEL_REQUIRED` | The template does not apply: banks, insurers, REITs, and other cases where ROIC/FCF are not meaningful | No, until an alternative model exists |
| 2 | `QUALITY_ELIGIBLE` | `COMPETITIVE_ADVANTAGE` = `STRONG`; `ECONOMIC_QUALITY` = `STRONG`; `FINANCIAL_RESILIENCE` ∈ {`STRONG`, `ADEQUATE`}; every other dimension ∈ {`STRONG`, `ADEQUATE`, `NOT_APPLICABLE`} | Can enter Lane A (P3) |
| 3 | `QUALITY_WATCHLIST` | A credible candidate that does not yet meet every strong-quality requirement: no critical dimension is `WEAK`, and at least one critical dimension is `STRONG`. Examples: a durability mechanism not yet evidenced by an `OBSERVED_FACT`; `ECONOMIC_QUALITY` only `ADEQUATE`; a critical dimension still `INSUFFICIENT_EVIDENCE` while another is `STRONG`. | **No.** Research and monitoring only. |
| 4 | `INSUFFICIENT_EVIDENCE` | Any critical dimension is `INSUFFICIENT_EVIDENCE` | No |
| 5 | `NOT_ELIGIBLE` | Otherwise | Not as Lane A |

**Anti-Goodhart.** The §82.6 anti-Goodhart rule extends to every quality state: no state is a discovery target, a count to maximize, or a ranking.

**Producers.** Deterministic metrics are computed in code. Sourced qualitative evidence may come from an existing research role under a schema (§33); it stays `ANALYST_INFERENCE` unless it cites a fact. Human overrides are recorded alongside the computed value, never replacing it (§3.4).

### P2. Long-term shareholder-return underwriting — `ForwardReturnUnderwriting` (S2)

**Placement:** Models & Underwriting, upstream. It references an `ExpectationsGap`, an optional `QualityAssessment`, and a `ScenarioSet` or its own explicit assumption branches.

**Starting state.** One point-in-time, coherent accounting-period snapshot (S0b), resolved under a declared `AsOfMode`:
- fundamentals with exactly equal period-ends;
- the latest reported period, never an older "complete" one;
- correct diluted-share semantics;
- net debt and other disclosed claims at the same balance-sheet date;
- an `UNADJUSTED` price, with its trading date and age.

An incoherent or superseded snapshot, a conflict, or missing data is refused with a recorded reason.

**Per branch (BEAR/BASE/BULL) and per horizon (3 and 5 years; D4), the assumptions are explicit, cited and versioned:**
- revenue CAGR and the FCF-margin path;
- the reinvestment requirement and incremental return;
- the SBC dilution rate;
- buybacks and the cash they consume;
- dividends;
- the net-debt path and acquisition spend;
- the terminal valuation, by exit FCF yield (preferred; an exit FCF multiple is allowed only where justified).

**Annualized return.** The IRR of today's price against per-share dividends, at their projected timing, plus the terminal per-share value (D4).

**Cash-flow identity and no double-counting** (D4, K6). For each projected year:

```text
FCF_t (= OCF_t − capex_t; reinvestment capex already deducted)
  = dividends_t + buybacks_t + net debt repayment_t (or − new borrowing)
    + acquisition spend_t + change in excess cash_t
```

**Treatment of each flow:**
- A continuing holder receives **dividends only** as cash distributions.
- Buybacks act **only** through the per-share count, net of SBC and other issuance. They are never also counted as a distribution.
- Debt repayment acts **only** through the terminal claim structure.
- Growth that requires acquisitions must deduct acquisition spend.
- Any assumption set that violates the identity, or implies buybacks beyond available cash, is flagged `INCONSISTENT`, never silently corrected.

**Terminal value on a consistent basis** (K5). FCF = OCF − capex is post-interest (levered) under US GAAP, so the terminal value is computed on an **equity basis**: terminal equity value = FCF_{N+1} / exit equity FCF yield. Net debt affects equity value through interest and through explicit repayment or issuance in the identity, and is **not** subtracted again at the terminal date. The alternative unlevered method (add back after-tax interest, apply a yield to enterprise value, subtract terminal net debt) is allowed only as a fully separate, labelled method. The two are never mixed.

An issuer whose OCF excludes interest paid (an IFRS classification) gets an `accounting_distortions` entry and an explicit basis adjustment, or `MODEL_INAPPLICABLE`.

**Implied vs underwritten.** The cited `ExpectationsGap` (reverse DCF) treats FCF margin as a firm-level flow with net debt subtracted. Comparing its implied margin with the levered underwriting margin is therefore **basis-adjusted or restricted to implied growth**, and the record says which (K5). `UNDERIDENTIFIED` and `MODEL_INAPPLICABLE` pass through unchanged (§81.6). A low multiple is never treated as undervaluation by itself (§7).

**Scenario weights** (D5). They are optional. Every weight is `weight_basis = JUDGMENTAL`; `EMPIRICALLY_CALIBRATED` requires a cited calibration record, and none exists. A weighted figure is named `JUDGMENTAL_WEIGHTED_RETURN`. It is **never** the basis of the Lane B hurdle (K3).

**Also recorded:**
- a sensitivity table over each key assumption, including the exit yield and the equity premium (D8);
- the BEAR outcome, as a cumulative loss fraction at the horizon (a peak-to-trough interim drawdown is not modelled, and the record says so);
- missing critical data;
- invalidation conditions (cited from `ThesisVersion`, where a thesis exists);
- a staleness disclosure for the price.

**Applicability.** Negative FCF, pre-revenue, financials, insurers and REITs are `MODEL_INAPPLICABLE` for this template. They route to alternative modelling, never a forced compounder template.

`PayoffAssessment` and the Validated-Asymmetry classifier are **unchanged** and do not consume these returns (C8).

### P3. Investment lanes — `OpportunityLaneAssignment` (S3)

Lane assignment is deterministic and by **positive identification**. Non-Lane-A is never automatically speculative (D6):

| Assignment | Rule |
|---|---|
| `LANE_A_QUALITY_COMPOUNDER` | `QUALITY_ELIGIBLE`, and the P2 template is applicable. No catalyst is required. Temporary valuation compression with an intact thesis is a legitimate route to attractiveness. |
| `QUALITY_WATCHLIST` | From P1. Monitored and researched. Not buy-eligible. |
| `LANE_B_SPECIAL_SITUATION` | Only with a declared, evidence-cited situation type: `EMERGING_BUSINESS`, `TURNAROUND`, `EVENT_DRIVEN`, `CAPITAL_INTENSIVE_GROWTH` or `SPECULATIVE_ASYMMETRY` |
| `ORDINARY_NOT_QUALIFIED` | Neither quality-qualified nor a declared special situation. Treatment in comparison and sizing is undecided (U4). Until decided, it cannot reach `ADVANTAGE_ESTABLISHED`. |
| `ALTERNATIVE_MODEL_REQUIRED` | `MODEL_INAPPLICABLE`, or quality is `QUALITY_UNRATED_ALTERNATIVE_MODEL_REQUIRED` |
| `INSUFFICIENT_EVIDENCE` | Unassigned. Remains researchable. |

**Lane B requirements.** Each is a separate, cited record. A missing requirement blocks `ADVANTAGE_ESTABLISHED`, never research:
- an explicit downside scenario;
- a funding and dilution stress test: runway under the BEAR operating path, the shares issued at a stressed price, and the per-share effect;
- execution-risk analysis;
- evidence of mispricing (`MispricingState`, `ExpectationsGap`);
- catalysts or operating milestones as `ExpectedEvent`s;
- the existing Validated-Asymmetry classification, unchanged. `EMERGING_VALIDATION` remains researchable.

**Lane B hurdle** (D7; provisional, versioned, units explicit). All quantities are decimal fractions; 4 pp = 0.04 annualized:

```text
lane_b_required_base_return(h) =
      R_alt(h)                                         # strongest comparable alternative's BASE
                                                       # annualized return: best Lane A, index, or cash
    + 0.04                                             # base premium
    + 0.10 × max(0, L_cand − L_alt)                    # excess cumulative BEAR-loss fraction
    + 0.10 × max(0, D_stress − D_base)                 # incremental stressed per-share dilution
    + 0.03 if survival = WATCH                         # FAIL: never ADVANTAGE_ESTABLISHED (§35.1)
```

**Variables:**
- `L` is the cumulative BEAR loss fraction at the horizon: `max(0, 1 − BEAR terminal value per share plus cumulative dividends, divided by the entry price)`.
- `D_base` is the dilution already embedded in the BASE projection. `D_stress` is the per-share dilution under the funding stress test.

**No double-counting** (K3):
- The hurdle is compared with the **BASE** annualized return, never a weighted return that already includes BEAR outcomes.
- The dilution term charges only dilution **beyond** what BASE already assumes.
- These coefficients are owner-authorized provisional assumptions, not validated or optimal values. They are not horizon-scaled (a 3-year and a 5-year excess loss yield the same annualized charge); that simplification is recorded.

### P4. Opportunity-cost engine — `OpportunitySetSnapshot` and `AllocationComparison` (S4)

**Placement:** Decision & Portfolio, downstream. It consumes upstream artifacts by id and never alters them (D12). This authorizes §43.

**When it runs:** for every proposed `ADD` or new `BUY`, and for each holding on a scheduled review. All evidence is `RESEARCH_AS_OF(decision_time)`.

**What it compares:**
1. **The candidate:** BEAR, BASE and BULL; L; lane; quality state; confidence; data health.
2. **The strongest comparable eligible Lane A alternative:** taken from an `OpportunitySetSnapshot`, a frozen, point-in-time membership with a hash (§81.12).
3. **A broad US total-market index** (D8). Its expected return is the Treasury yield plus a **judgmental 4 pp equity premium**, with sensitivity. Its BEAR loss is undecided (U1).
4. **Cash.** The 3-month T-bill is the current cash yield (D8). For multi-year horizons it is **never treated as guaranteed**: the return over horizon h needs an explicit reinvestment treatment (K4, U3).
5. **Portfolio impact:** post-trade weight against the P6 caps; shared-driver exposure; existing size; liquidity; the funding source.

**What it accounts for:**
- uncertainty, as ranges and sensitivity;
- liquidity and concentration;
- correlated exposure (declared shared drivers; factor exposure `UNKNOWN` until data exists, and disclosed);
- transaction costs: evidence-based where available. For liquid US-listed fixtures only, a **labelled illustrative 10 bp per side** is allowed. Real costs that are missing stay `UNKNOWN`;
- taxes, **only** when supplied by the human. This amends §81.11's "taxes out of scope" only to allow that optional input.

**`ADVANTAGE_ESTABLISHED` requires all of** (D10; provisional):
- **Margin:** the candidate's BASE annualized return is at least **3 pp** above the best comparable alternative's BASE, and, for Lane B, at least the P3 hurdle. The alternative set always excludes the candidate itself;
- **Overlap:** the advantage survives the sensitivity range (the uncertainty-overlap rule);
- **Downside:** `L_cand − L_alt ≤ 0.15` (15 pp of additional cumulative BEAR loss). A larger excess never yields an advantage: the comparison returns the explicit unresolved-risk state `UNRESOLVED_DOWNSIDE_RISK`, as D10 requires;
- **Confidence and data:** confidence is not `LOW`, data health is `GOOD`, and survival is not `FAIL`;
- **Lane:** the assignment is `LANE_A` or a Lane B that meets every requirement. `QUALITY_WATCHLIST`, `ORDINARY_NOT_QUALIFIED` (until U4) and `ALTERNATIVE_MODEL_REQUIRED` cannot qualify.

**Engine recommendation vocabulary.** This is closed and is decision support only; §41 is unchanged (D9):

```text
ADVANTAGE_ESTABLISHED      ALTERNATIVE_PREFERRED      BENCHMARK_PREFERRED
CASH_PREFERRED             NO_MEANINGFUL_ADVANTAGE    UNRESOLVED_DOWNSIDE_RISK
RESEARCH_NEEDED            ABSTAIN_INSUFFICIENT_EVIDENCE
```

When uncertainty prevents a defensible comparison, the result is `NO_MEANINGFUL_ADVANTAGE` or `ABSTAIN_INSUFFICIENT_EVIDENCE`, never a forced winner. The rationale is templated, deterministic text; no LLM is used.

**New schema** (D17, in stage): cash representation, `OpportunitySetSnapshot`, `AllocationComparison`.

### P5. Quality-first discovery and attention (S5)

**The channel.** A derived valuation-review channel, separate from Thesis Watch: §46.1 is unchanged, and nothing here creates or influences a `ThesisWatchEvaluation`. The four approved Attention sections are unchanged in content, grouping, ordering and next-step text. New sections are appended beside them, unranked, in recency order with a stable-id tiebreak:
- `VALUATION_THRESHOLD_CROSSED`;
- `FORWARD_RETURN_IMPROVED_WITHOUT_DETERIORATION`;
- `ECONOMICS_DETERIORATING`;
- `REALLOCATION_CANDIDATE` (see U7);
- `HIGH_CONFIDENCE_ALLOCATION` (only after P8 promotion).

**Lane A valuation alert** (D15; provisional):

```text
T = max(0.12, benchmark_expected_return(5y) + 0.03)
fire     when BASE_5y_annualized ≥ T and the alert state is ARMED
re-arm   only after BASE_5y_annualized < T − 0.015          # hysteresis 1.5 pp
cooldown 30 days per (company_id, threshold_id, direction)
```

**Re-evaluation cadence:** on new material filings, and on weekly scheduled price checks. An unchanged state never re-alerts.

**`change_basis` on every item:**
- `PRICE_ONLY`;
- `FUNDAMENTAL`;
- `BOTH`;
- `THRESHOLD_ONLY`: the benchmark or rate moved, and nothing about the company changed (K8).

A `PRICE_ONLY` or `THRESHOLD_ONLY` item is never promoted into a fundamental thesis change.

**Research queue.** New derived Lane A sources: `RESOLVE_MISSING_CRITICAL_DATA`, `VERIFY_DURABILITY_MECHANISM` and `RECONCILE_IMPLIED_VS_UNDERWRITTEN`. Each arises only from a structural gap in a persisted artifact. The existing three sources are unchanged.

**Discovery screens** (deterministic):
- quality businesses with temporary problems;
- valuation compression at strong cash generators;
- improving incremental economics;
- undemanding implied expectations.

Special-situation discovery is preserved and labelled.

### P6. Capital-allocation discipline — `SizingGuidance` (S6)

Rule-based guidance: an advisory maximum-weight **envelope**, `SHADOW_ONLY`. It is not optimization: there is no objective function, no solver and no target weights. It never trades and never forces changes to existing positions (D11).

**Provisional caps** (D11):

| Cap | Value |
|---|---|
| Lane A single name | 10% |
| Lane B single name | 2% |
| Aggregate Lane B | 10% |
| Shared-driver cluster | 25% |
| Absolute single name | 10% |
| Per-position stress-loss budget | 2% of NAV |

**Downside cap.** `max_weight_downside = 0.02 / L_sizing`, where `L_sizing` is the BEAR loss fraction **with safeguards** (K1):
- **Unknown BEAR loss:** no downside cap can be computed. The guidance state is `INSUFFICIENT_EVIDENCE_TO_SIZE`. Only the hard caps are shown, labelled as upper bounds and not as a recommended size.
- **BEAR loss ≤ 0, or below a floor:** use `L_sizing = max(L, L_floor)`. A non-loss BEAR case is not evidence of zero stress loss: the horizon-end loss can be smaller than an interim drawdown, and the model itself can be wrong. The floor value is undecided (U2).

**Final maximum.** The minimum of every applicable cap. Unknown concentration, uncertainty or liquidity is **disclosed and never treated as zero risk**. A higher expected return never raises any cap.

**Portfolio diagnostics.** These show capital, BEAR-weighted risk and cluster exposure for Lane A, Lane B and cash, with no "correct" weights.

### P7. Evaluation (S7)

- **Baseline:** done (audit §3.8).
- **Golden and regression tests** for the ten required behaviours, failing and passing, labelled `SYNTHETIC_OR_FIXTURE_DERIVED`.
- **Historical evaluation** (D16): point-in-time integrity; ex-ante, frozen methodology and parameters; explicit baselines (an index, cash, a simple quality-plus-FCF-yield screen, and the existing engine); no survivorship or look-ahead; costs, drawdowns and cash flows included. It is preregistered as its own approval step, gated on S0b–S0d. No outperformance is claimed without sufficient data; inconclusive results are reported as such.
- **No tuning to the past.** No parameter is tuned to backtests or to past winners. Every variant is recorded as a methodology trial.

### P8. Influence and promotion

Every new output is `SHADOW_ONLY` for **at least 90 days** of prospective observation (D16). Promotion is **never automatic**. Each output needs a separate owner approval, with evidence. No state permits trading (§82.5).

### P9. First meaningful demonstration (owner objective)

The first end-to-end demonstration is deliberately the simplest auditable comparison of four alternatives:
1. one proven high-quality compounder (Lane A);
2. one speculative opportunity (Lane B);
3. a broad US total-market index;
4. 3-month Treasury bills or cash.

**For each, it shows:**
- the evidence supporting its prospective return (cited facts, derived metrics and labelled assumptions);
- what may go wrong (BEAR, funding or dilution stress, invalidation conditions);
- why its valuation is attractive or unattractive (the BASE return against the alternatives, and implied vs underwritten expectations);
- what evidence would change the conclusion.

It must be able to conclude that the boring exceptional business is preferable to the exciting story, and that cash is preferable to both.

It runs first on labelled synthetic fixtures, and only later on real companies, once S0 data correctness and S0d concept ingestion exist. It introduces no score and no ranking beyond the P4 comparison rule.

---

## Dependency clarification (D12)

`ENGINE_SPEC.md` §82.4 is interpreted as follows for `methodology_v2.5`.

**Permitted:**
- Downstream Decision & Portfolio components (`decision`, `counterfactuals`, `portfolio`, and the new P4 and P6 components) may consume upstream research and underwriting artifacts by id. The existing code already does this.

**Forbidden:**
- Upstream research, underwriting, expectations, forecasts and quality components must never depend on downstream portfolio decisions, allocation targets or sizing preferences, directly or indirectly. That includes shared configuration that couples them, and feedback loops that make research content depend on positions.

**Enforcement** needs both:
- import-boundary tests (added in S1);
- review for functional dependencies, because static import checks are not sufficient proof (`CLAUDE.md`).

Whether attention-layer *presentation* of downstream results is consistent with this rule is flagged as U7. An example is `REALLOCATION_CANDIDATE`, which affects ordering only and changes no research content.

---

## Contradictions and invalid calculations found, with proposed corrections

Per the owner's instruction, these are reported, not silently resolved. Items marked **adopted** only make an approved rule internally consistent, without changing its intent. Items marked **open** need an owner decision (U1–U9).

| # | Issue | Proposed correction | Status |
|---|---|---|---|
| K1 | D11's downside cap divides by the BEAR loss. A BEAR loss of 0 or less makes it undefined or infinite. An unknown BEAR loss cannot be sized. | Unknown → `INSUFFICIENT_EVIDENCE_TO_SIZE`, with hard caps shown only as upper bounds. Otherwise use `max(L, L_floor)`. | Adopted; the floor value is open (U2) |
| K2 | D7 and D10 need the comparator's BEAR loss. Cash has none (nominal 0), and the index's is undefined. | Define a judgmental index BEAR-loss assumption, with sensitivity | Open (U1) |
| K3 | The D7 penalties double-count if the hurdle is applied to a judgmentally weighted return (which already includes BEAR), or if dilution already in BASE is charged again. | Apply the hurdle to the BASE return; charge only incremental dilution (`D_stress − D_base`); state the units | Adopted (P3) |
| K4 | D8: using the current 3-month bill as the 5-year cash return contradicts D8's own "never guaranteed for 5 years". The index expected return inherits the same issue. | Show the 3-month bill as the current cash yield. For horizon h, either (a) use the 3-month yield as an explicitly labelled persistence assumption with a reinvestment-rate sensitivity band, or (b) use the horizon-matched Treasury constant-maturity yield (market-implied, lockable) as the BASE, and apply the 4 pp premium to it. Recommendation: (b). | Open (U3) |
| K5 | D4: applying an "exit FCF yield" to enterprise value with post-interest FCF (OCF − capex) and then subtracting net debt double-counts debt. The reverse DCF's margin is firm-level, so comparing it with a levered margin mixes bases. | Terminal value on an equity basis; the unlevered method only as a separate labelled method; a basis-adjusted or growth-only implied comparison | Adopted (P2) |
| K6 | D4 double-counting risk: buybacks as both distribution and share reduction; debt paydown as both distribution and lower claims; reinvestment counted twice | The per-year cash-flow identity and the treatment rules in P2 | Adopted (P2) |
| K7 | D13 TTM: weighted-average diluted shares are **not additive**, so FY − YTD + YTD is invalid for shares. Pairing TTM revenue with FY-end shares or net debt breaks snapshot coherence. | TTM is for flow metrics only. A TTM snapshot ends at the latest quarter-end and uses that quarter's weighted diluted shares and the same quarter-end balance sheet, all with equal period-ends. TTM is `DERIVED`, never `FACT`. | Open (U6) — not implemented in S0b part 1 |
| K8 | D15: the threshold moves with Treasury yields, so an alert can fire with no change in the company's price or fundamentals | Add `change_basis = THRESHOLD_ONLY`; never treat it as price-driven or fundamental | Adopted (P5) |
| K9 | D11 gives no cap for `QUALITY_WATCHLIST`, `ORDINARY_NOT_QUALIFIED` or `ALTERNATIVE_MODEL_REQUIRED` | Watchlist and alternative-model cases are not buy-eligible, so no cap is needed. For ordinary businesses, treatment is open; meanwhile they cannot reach `ADVANTAGE_ESTABLISHED`. | Partly adopted; U4 open |

## Unresolved decisions (owner)

| # | Decision needed | Recommendation |
|---|---|---|
| U1 | Index BEAR-case cumulative loss assumption, for excess-loss comparisons (K2) | A judgmental, documented stress loss, with sensitivity; the owner sets the value |
| U2 | Sizing floor `L_floor` (K1) | Use the U1 index BEAR loss: a single stock is never assumed safer than the market under stress |
| U3 | Multi-year cash and benchmark yield basis (K4) | (b) horizon-matched Treasury yield; the 3-month bill shown as the current cash yield |
| U4 | Treatment of `ORDINARY_NOT_QUALIFIED` businesses in comparison and sizing | Keep them out of `ADVANTAGE_ESTABLISHED` in the first shadow period; revisit with evidence |
| U5 | When to canonicalize `v2.5` into `ENGINE_SPEC.md` (§83 addendum, §64) and add the `methodology_versions` row. This needs the owner's explicit request to modify `ENGINE_SPEC.md`. | Before S1, so that S1 artifacts carry an accurate `methodology_version` |
| U6 | TTM snapshot rule (K7) | Approve the K7 rule; implement as a separate S0b slice |
| U7 | Is attention-layer presentation of downstream comparison results (`REALLOCATION_CANDIDATE`) consistent with D12, given it only affects ordering? | Yes for presentation only; research content must never depend on it |
| U8 | Restatement claim continuity: which filing form types may supersede one another for the same concept and period? (SAFX shows that S-1, S-4 and POS AM facts can describe a different entity.) | 10-K, 10-K/A, 10-Q and 10-Q/A only; everything else stays an independent claim |
| U9 | Confirm that D13 supersedes the 2026-09-29 integration decision that excluded the `expectations-gap/*` lineage ("drop, don't reconstruct, don't touch `market_data.py`") | This revision assumes D13 supersedes it for the D13 scope, and lands fixes by re-review, never by merging the old branches |

---

## Alternatives considered

| Alternative | Why it was not chosen |
|---|---|
| A single composite quality score | Forbidden by §35 and §61, and by the owner |
| Replacing validated asymmetry | It is a hard requirement. It is kept intact as Lane B's underwriting state. |
| Valuation alerts as Thesis Watch triggers | Forbidden by §46.1 |
| Numeric returns inside `PayoffAssessment` | It would silently change approved methodology |
| A portfolio optimizer | Unauthorized (§82.10); the owner chose an advisory envelope |
| Index-only allocation | Kept as the benchmark comparator and `BENCHMARK_PREFERRED` |
| Models before data fixes | Rejected. The live experiment shows the defects would flow into decisions (C4). |
| Re-landing the old `expectations-gap` stack as-is | Rejected (D13): it bundles unrelated changes. Its snapshot-fallback commit (`af73eac`) would select an older "complete" period and so re-create the staleness defect. |

## Historical cases affected

None retroactively. No persisted record is rewritten, and every existing record keeps its own `methodology_version` (§64).

S0b changes how future evaluations resolve inputs. Previously "solved" combinations with mismatched periods become honest `INSUFFICIENT_EVIDENCE`, and quarter vs year-to-date share collisions stop masquerading as `CONFLICTING_EVIDENCE`. These are disclosed in the S0b PR.

## Expected benefit

- An explicit, auditable answer to "where should the next dollar go?", against a quality alternative, an index and cash.
- Valuation discipline for exceptional businesses.
- A priced-in risk premium for speculation.
- Honest abstention.

None of this is demonstrated yet. It must be shown by P7 against simple baselines.

## Potential failure modes

1. Quality labels drift into prestige proxies.
2. Data gaps leave most companies `INSUFFICIENT_EVIDENCE`. That is honest, but low value until S0 lands.
3. Judgmental weights are read as calibrated probabilities.
4. Provisional thresholds are later tuned to backtests.
5. Alert noise.
6. Survivorship in the definition of the quality universe.
7. The full system fails to beat an index or a simple screen. If so, simplify or remove components (§52).

## Simple baseline comparison

The comparators are an index, cash, a simple quality-plus-FCF-yield screen (the Benchmark D analogue), and the existing engine. No result exists yet.

## Validation results

None beyond S0b's own regression tests (see the S0b PR). No investment methodology is implemented.

## Hidden-test result

None. No hidden, lockbox or VALIDATION data was accessed.

## Decision

Approved with amendments by the owner on 2026-10-08 (D1–D18, above).

**Authorized now:** S0a and S0b.

**Open:** U1–U9.

**Not yet performed:** canonicalization into `ENGINE_SPEC.md` (U5).

---

## Appendix — output shapes (illustrative placeholders only)

These show structure only. They contain no data about any real company and make no claim about any security.

```text
QUALITY ASSESSMENT  <company_id>  as_of <T>  mode RESEARCH_AS_OF  methodology_v2.5
  COMPETITIVE_ADVANTAGE   <STATE> trend <TREND> confidence <CONF>
      DERIVED_METRIC   <formula_id> over <n> comparable fiscal years   [obs ids]
      OBSERVED_FACT    <cited durability mechanism>                   [source ids]
      MISSING_DATA     <what is missing, why>
  accounting_distortions  <list with effect on metrics>
  CLASSIFICATION  <QUALITY_ELIGIBLE | QUALITY_WATCHLIST | QUALITY_UNRATED_ALTERNATIVE_MODEL_REQUIRED |
                   INSUFFICIENT_EVIDENCE | NOT_ELIGIBLE>  rule <rule_id>

FORWARD RETURN  <company_id>  price <p> (<trading_date>, age <d> days)  snapshot <period_end>
  horizon 5y (IRR)   BEAR <r>  BASE <r>  BULL <r>     L (BEAR cumulative loss) <l>
  cash-flow identity  <OK | INCONSISTENT: buybacks exceed available FCF in year <t>>
  terminal basis      EQUITY (exit FCF yield <y>)
  implied vs underwritten  <growth-only | basis-adjusted>: implied <g> vs BASE <g>  (<identifiability>)
  weights JUDGMENTAL -> JUDGMENTAL_WEIGHTED_RETURN <r>  (never used for the Lane B hurdle)

FOUR-WAY COMPARISON (P9)  as_of decision_time
  Lane A <id>      BASE <r>  L <l>   evidence: <cited>  risks: <...>  would change if: <...>
  Lane B <id>      BASE <r>  L <l>   hurdle <h> (alt <r_alt> + 0.04 + penalties)  requirements <met/missing>
  Index            expected <y_h + 0.04 ± sens>   BEAR <U1>
  Cash             current 3m <y>; horizon basis <U3>
  recommendation   <ADVANTAGE_ESTABLISHED | ... | CASH_PREFERRED | ABSTAIN_INSUFFICIENT_EVIDENCE>
  rationale (templated): "<Lane A> BASE exceeds <Lane B> hurdle-adjusted comparison ... ; cash ... "
```
