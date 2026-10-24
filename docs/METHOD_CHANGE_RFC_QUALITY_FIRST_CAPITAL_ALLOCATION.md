# METHOD CHANGE RFC — Quality-First Capital Allocation

**Status:** **APPROVED WITH AMENDMENTS by the owner, 2026-10-08: decisions D1–D18, and resolutions U1–U9.** This is Revision 3. It incorporates every approval, amendment and resolution, and records the owner's decision text in summary (§"Owner decision record"). Revision 3 also reports three remaining accounting-basis contradictions (K10–K12) for confirmation before S2.

**Methodology version:** approved for adoption as `methodology_v2.5`. All `v2.1`, `v2.2` and `v2.4` requirements and invariants remain in force unless this RFC explicitly amends them.

**Canonicalization: authorized, not yet merged.** The owner explicitly authorized modifying `docs/ENGINE_SPEC.md` to canonicalize `v2.5` (U5). The `ENGINE_SPEC.md` addendum, the §64 version list and the `methodology_versions` bootstrap row are prepared in a **separate draft PR**, which is never merged automatically. Until it merges, `ENGINE_SPEC.md` still names `methodology_v2.4` as active.

**Implementation status:**
- Authorized now:
  - S0a (status reconciliation);
  - S0b (financial-data normalization), in the owner's order: revenue concept families, the net-debt mapping, restatement continuity under U8, then TTM under U6, each as a separate PR;
  - the canonicalization PR (U5).
- S1–S8 must not begin until three conditions hold: the foundational data defects are resolved, this specification is internally consistent (including K10–K12), and the applicable stage authorization is confirmed.
- No new output may leave `SHADOW_ONLY`.

**Companion document:** `docs/QUALITY_FIRST_ALLOCATION_AUDIT_AND_PLAN.md`: the audit, conflicts C1–C13, dependency map and staged plan.

**Later bounded decisions that amend P2 (pointer, incorporated 2026-10-24 UTC at the owner's request; no new decision).**
- **The decisions:** the accounting contract, approved in part on 2026-10-22 ([accounting RFC](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md) §20 and §21); the comparison share denominator, approved in part on 2026-10-23 ([share-denominator RFC §9](METHOD_CHANGE_RFC_Q2_SHARE_DENOMINATOR.md#9-owner-decision-2026-10-23-utc-bounded-documentation-only)); and the narrow valuation-time contract NC-E, approved on 2026-10-23 ([valuation-time RFC §10](METHOD_CHANGE_RFC_COMPARISON_VALUATION_TIME.md#10-owner-decision-2026-10-23-utc-bounded-documentation-only)).
- **Where they apply here:** dated amendment notes in P2, after the K tables and after the Appendix. The text approved on 2026-10-08 is preserved above each note.
- **The current implied-versus-underwritten comparison contract** is [`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc).
- **What they do not do:** activate `methodology_v2.5`, accept K10–K12 as proposed, resolve Q2 for standalone valuation or the per-share return, or lift any gate. Draft PR #20 predates them and is not reconciled by these notes.

**What approval means.** The methodology below is binding investment logic for the stages it names. Each stage is implemented through the ordinary `CLAUDE.md` workflow, and each schema lands only when its stage needs it, after its contract, provenance, invariants and tests are documented (D17).

**What approval does not mean:**
- that anything beyond S0a/S0b is implemented;
- that any threshold is validated or optimal. Every number below is an **owner-authorized provisional assumption** for shadow testing, held in versioned configuration and recorded as a methodology trial (§81.7);
- that any output may influence production.

---

## Owner decision record (2026-10-08)

| # | Decision | Effect on this revision |
|---|---|---|
| D1 | Approve with amendments; adopt `methodology_v2.5` once incorporated; preserve `v2.4` invariants | This revision; canonicalization authorized (U5), in a separate draft PR |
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

**Resolutions U1–U9 (owner, 2026-10-08):**

| # | Resolution | Effect |
|---|---|---|
| U1 | Index cumulative BEAR loss: provisional **40% at 3 years** and **45% at 5 years**, with sensitivity at 25%, 40%, 50% and 60%. These are judgmental stress assumptions, not historical quantiles, probabilities or model outputs. If the recommendation changes materially across these assumptions, return an uncertainty or unresolved-comparison state. A terminal-horizon loss is not a maximum interim drawdown. | P4; K2 resolved |
| U2 | `L_sizing = max(modelled BEAR loss fraction, 0.20)`. Unknown or unreliable BEAR estimates → insufficient evidence to size. The floor is a computational safeguard, not an assertion about any security's maximum loss. All other caps still apply. | P6; K1 resolved |
| U3 | Rolling 3-month T-bills remain the cash alternative. The observed 3-month yield is current cash income. For 3-year and 5-year comparisons: explicit reinvestment-rate assumptions with sensitivity; a defensible point-in-time forward curve may inform them. A horizon-matched Treasury may be shown as a **separate** alternative (with mark-to-market risk), never silently replacing bills. Without reliable reinvestment assumptions the comparison is uncertain. The benchmark premium may use a compatible horizon-matched risk-free reference, explicitly as an assumption. | P4; K4 resolved |
| U4 | `ORDINARY_NOT_QUALIFIED` stays researchable and visible in comparisons. It is never automatically Lane B, and cannot receive `ADVANTAGE_ESTABLISHED` under the initial shadow policy until explicit underwriting eligibility requirements are approved. This does not restrict human decisions. | P3, P4; K9 resolved |
| U5 | Explicit authorization to modify `ENGINE_SPEC.md` to canonicalize `v2.5`, in a separate draft PR, after inspecting the `methodology_versions` schema and migration contracts. Never merged automatically. Prior methodology is altered only where this RFC authorizes it. | Canonicalization PR |
| U6 | TTM is built only for compatible flow metrics: FY − prior comparable YTD + current YTD, with validated period compatibility, source availability and supersession. A TTM snapshot may use the latest quarter-end balance sheet and that quarter's weighted-average diluted shares as a **separately labelled denominator proxy**, never described as an instantaneous period-end count. Where the proxy is materially unsuitable or coherence cannot be shown → insufficient evidence. A separate S0b slice. | P2, S0b-6; K7 resolved |
| U7 | Reallocation alerts may appear only in a downstream presentation or orchestration layer. They introduce no portfolio or decision dependency into upstream research, underwriting, Thesis Watch or quality assessment, and they never rewrite evidence, create a thesis change, or influence research conclusions. | P5; dependency clarification |
| U8 | Restatement-continuity filing families are initially 10-K, 10-K/A, 10-Q and 10-Q/A. Filing type alone never establishes supersession. Continuity requires the same issuer and legal entity, normalized concept, period, unit, reporting dimensions, accounting basis and source claim identity, **plus** defensible evidence of amendment, restatement or later comparative revision. Conflicting claims are preserved when their relationship cannot be established. Latest-filed-wins is never a universal rule. | S0b-3 |
| U9 | D13 supersedes the 2026-09-29 exclusion only within the approved financial-data normalization scope. Fixes are re-reviewed and re-implemented against current `master`. There is no blanket merge and no resurrection of excluded behaviour. | S0b |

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

**Two kinds of age, kept distinct.** The *reported accounting period* (the period-end the snapshot rests on) is not the same as *data freshness* (how old that period is at the valuation date, and whether newer interim periods exist that the annual model does not use). Coherence concerns the first; disclosure of the second is required (P2 "Also recorded"). A coherent snapshot can still be old.

**Share denominator.** `DILUTED_SHARES_OUTSTANDING` is a **weighted average over a fiscal period**: neither a period-end count nor a current one. Using it as a per-share denominator is a labelled proxy:
- for an annual snapshot, the fiscal-year weighted average;
- for a TTM snapshot (U6), the latest quarter's weighted average.

The proxy and its lag are disclosed. Where the proxy is materially unsuitable (for example, large issuance or buybacks since the averaging period), the result is insufficient evidence, never a silent number (K12).

> **Amendment (incorporated 2026-10-24 UTC; approved 2026-10-23 as AM-5 under QD-3, share-denominator RFC §9.1 and §9.4).** An implied-vs-underwritten comparison anchors its snapshot without the weighted-average proxy (SN-C), and its share-claim measure is the verified snapshot-date count under the comparison's IS-13C. The standalone snapshot rule and the proxy's role in standalone valuation and in the per-share return are unchanged.

**TTM** (U6) applies only to compatible flow metrics (revenue, OCF, capex), built as FY − prior comparable YTD + current YTD. It is `DERIVED`, never `FACT`. It is never applied to weighted-average share counts or to balance-sheet instants.

**Per branch (BEAR/BASE/BULL) and per horizon (3 and 5 years; D4), the assumptions are explicit, cited and versioned:**
- revenue CAGR and the FCF-margin path;
- the reinvestment requirement and incremental return;
- the SBC dilution rate;
- buybacks and the cash they consume;
- dividends;
- the net-debt path and acquisition spend;
- the terminal valuation, by exit FCF yield (preferred; an exit FCF multiple is allowed only where justified).

> **Amendment (incorporated 2026-10-24 UTC; approved 2026-10-22 as AC-6, [accounting RFC §20.1](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#201-approved-as-bounded-methodology), accounting RFC §12 items 1 and 3).** "The SBC dilution rate" is replaced by "the SBC economic-cost path `SBC_c` (future grants only), with future-grant shares derived under P2-S (SBC-2)". The per-branch assumptions also include interest paid, interest received on bridge cash, and the tax rate τ, for the C4 conversion.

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

> **Amendment (incorporated 2026-10-24 UTC; approved 2026-10-22 as AC-6 and AC-11, [accounting RFC §20.1](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#201-approved-as-bounded-methodology), accounting RFC §12 items 2 and 7).** The buyback rule is kept, with an addition: "Grant, buyback and issuance shares are converted at separately stated price assumptions (P2-S, AC-7)." AC-7 itself remains undecided. A branch with cash issuance fails IS-17 and its per-share return is O-4, outside scope, instead of `INCONSISTENT`; equity proceeds are never placed in net borrowing or excess cash.

**Terminal value on a consistent basis** (K5). FCF = OCF − capex is post-interest (levered) under US GAAP, so the terminal value is computed on an **equity basis**: terminal equity value = FCF_{N+1} / exit equity FCF yield. Net debt affects equity value through interest and through explicit repayment or issuance in the identity, and is **not** subtracted again at the terminal date. The alternative unlevered method (add back after-tax interest, apply a yield to enterprise value, subtract terminal net debt) is allowed only as a fully separate, labelled method. The two are never mixed.

> **Amendment (incorporated 2026-10-24 UTC; approved 2026-10-22 as AC-10, [accounting RFC §20.1](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#201-approved-as-bounded-methodology), accounting RFC §12 item 6).** The terminal formula reads: terminal equity value = (FCF_{N+1} − SBC_c,N+1) / y_post, where y_post is an exit equity FCF yield declared on FCF after the economic cost of future grants. The model projects no additional shares after N, and the cost of post-N grants is aggregated in the numerator. T1 applies only under IS-18a to IS-18f. D3's FCF definition and K5's equity basis are unchanged.

An issuer whose OCF excludes interest paid (an IFRS classification) gets an `accounting_distortions` entry and an explicit basis adjustment, or `MODEL_INAPPLICABLE`.

**Implied vs underwritten.** The cited `ExpectationsGap` (reverse DCF) treats FCF margin as a firm-level flow with net debt subtracted. Comparing its implied margin with the levered underwriting margin is therefore **basis-adjusted or restricted to implied growth**, and the record says which (K5). `UNDERIDENTIFIED` and `MODEL_INAPPLICABLE` pass through unchanged (§81.6). A low multiple is never treated as undervaluation by itself (§7).

> **Amendment (incorporated 2026-10-24 UTC; approved 2026-10-22 as AC-8, [accounting RFC §20.1](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#201-approved-as-bounded-methodology), accounting RFC §11).** This paragraph is replaced by: "**Implied vs underwritten.** An implied-vs-underwritten comparison is made on one declared accounting basis. For both the reverse DCF and the underwriting branch, the record states the cash-flow definition (including its treatment of interest, taxes, SBC and acquisitions), the discount-rate basis, the claims between enterprise and equity value (including cash, debt and existing equity awards), and the share-claim measure. Where the two sides are stated on different bases, the comparison uses a recorded conversion whose stated conditions are all met. Within a basis-consistent comparison, the compared variable may be revenue growth, FCF margin or terminal growth, and the record says which. Restricting the comparison to growth is not a substitute for basis consistency, because the implied growth is solved from the fixed margin, rate, claims and share inputs. Where basis consistency cannot be shown, the comparison is `NOT_COMPARABLE`, and the record states the unmet conditions. `UNDERIDENTIFIED` and `MODEL_INAPPLICABLE` pass through unchanged (§81.6). A low multiple is never treated as undervaluation by itself (§7)." The comparison also follows R-6's constant-parameter form, the snapshot-date share count and NC-E (approved 2026-10-22 and 2026-10-23); the combined contract is [`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc).

**Scenario weights** (D5). They are optional. Every weight is `weight_basis = JUDGMENTAL`; `EMPIRICALLY_CALIBRATED` requires a cited calibration record, and none exists. A weighted figure is named `JUDGMENTAL_WEIGHTED_RETURN`. It is **never** the basis of the Lane B hurdle (K3).

**Also recorded:**
- a sensitivity table over each key assumption, including the exit yield and the equity premium (D8);
- the BEAR outcome, as a cumulative loss fraction at the horizon (a peak-to-trough interim drawdown is not modelled, and the record says so);
- missing critical data;
- invalidation conditions (cited from `ThesisVersion`, where a thesis exists);
- a staleness disclosure for the price, and the fundamentals' data freshness (snapshot period-end, valuation-date gap, latest unused interim period-end).

**Applicability.** Negative FCF, pre-revenue, financials, insurers and REITs are `MODEL_INAPPLICABLE` for this template. They route to alternative modelling, never a forced compounder template.

`PayoffAssessment` and the Validated-Asymmetry classifier are **unchanged** and do not consume these returns (C8).

### P3. Investment lanes — `OpportunityLaneAssignment` (S3)

Lane assignment is deterministic and by **positive identification**. Non-Lane-A is never automatically speculative (D6):

| Assignment | Rule |
|---|---|
| `LANE_A_QUALITY_COMPOUNDER` | `QUALITY_ELIGIBLE`, and the P2 template is applicable. No catalyst is required. Temporary valuation compression with an intact thesis is a legitimate route to attractiveness. |
| `QUALITY_WATCHLIST` | From P1. Monitored and researched. Not buy-eligible. |
| `LANE_B_SPECIAL_SITUATION` | Only with a declared, evidence-cited situation type: `EMERGING_BUSINESS`, `TURNAROUND`, `EVENT_DRIVEN`, `CAPITAL_INTENSIVE_GROWTH` or `SPECULATIVE_ASYMMETRY` |
| `ORDINARY_NOT_QUALIFIED` | Neither quality-qualified nor a declared special situation. Researchable and visible in comparisons; never automatically Lane B. Cannot receive `ADVANTAGE_ESTABLISHED` under the initial shadow policy until explicit underwriting eligibility requirements are approved (U4). Does not restrict human decisions. |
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
3. **A broad US total-market index** (D8). Its expected return is a horizon-compatible risk-free reference plus a **judgmental 4 pp equity premium**, explicitly an assumption, with sensitivity (U3). Its cumulative BEAR loss is a judgmental stress assumption: **0.40 at 3 years, 0.45 at 5 years**, with sensitivity at 0.25, 0.40, 0.50 and 0.60 (U1). It is not a historical quantile or probability, and it is a terminal-horizon loss, not an interim drawdown.
4. **Cash: rolling 3-month T-bills** (U3).
   - **Current income:** the observed 3-month yield.
   - **3-year and 5-year horizons:** an explicit reinvestment-rate assumption with sensitivity, informed by a defensible point-in-time forward curve when one is available. Without reliable reinvestment assumptions, any comparison that turns on cash is marked uncertain; today's yield is never assumed to persist unchanged.
   - **Horizon-matched Treasury note:** may be shown as a **separate** alternative, with its mark-to-market risk before maturity. It never silently replaces bills.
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
- **Lane:** the assignment is `LANE_A` or a Lane B that meets every requirement. `QUALITY_WATCHLIST`, `ORDINARY_NOT_QUALIFIED` (U4, until underwriting eligibility requirements are approved) and `ALTERNATIVE_MODEL_REQUIRED` cannot qualify;
- **Robust to stress assumptions** (U1): the recommendation must be the same across the index BEAR sensitivity set (0.25, 0.40, 0.50, 0.60) and the cash reinvestment sensitivity (U3). If it changes materially, the result is `NO_MEANINGFUL_ADVANTAGE` with the recorded reason `ASSUMPTION_SENSITIVE`: the uncertainty state U1 requires. This uses the existing approved vocabulary rather than adding a new state.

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
- `REALLOCATION_CANDIDATE`: produced only in a downstream presentation or orchestration layer that consumes P4 results. It never rewrites evidence, creates a thesis change, or influences research conclusions (U7);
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
- **Otherwise:** `L_sizing = max(L, 0.20)` (U2). The 0.20 floor is a computational safeguard only, not an assertion that any security's maximum loss is 20%. A non-loss BEAR case is not evidence of zero stress loss: the horizon-end loss can be smaller than an interim drawdown, and the model can be wrong. With the floor, the downside cap never exceeds 0.02 / 0.20 = 10%, which is consistent with the absolute single-name cap.
- **Unreliable BEAR estimate:** for example, flagged `INCONSISTENT` (P2) or built on an insufficient snapshot. Treated as unknown: `INSUFFICIENT_EVIDENCE_TO_SIZE`.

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

**Attention presentation** (U7). Reallocation alerts and other presentations of downstream results live only in a downstream presentation or orchestration layer. No portfolio or decision dependency enters upstream research, underwriting, Thesis Watch or quality-assessment modules. No reallocation alert rewrites upstream evidence, creates a thesis change, or influences source research conclusions.

---

## Contradictions and invalid calculations found, with proposed corrections

Per the owner's instruction, these are reported, not silently resolved. Items marked **adopted** only make an approved rule internally consistent, without changing its intent. Items marked **open** need an owner decision (U1–U9).

| # | Issue | Proposed correction | Status |
|---|---|---|---|
| K1 | D11's downside cap divides by the BEAR loss. A BEAR loss of 0 or less makes it undefined or infinite. An unknown BEAR loss cannot be sized. | Unknown → `INSUFFICIENT_EVIDENCE_TO_SIZE`, with hard caps shown only as upper bounds. Otherwise use `max(L, L_floor)`. | Resolved (U2: floor 0.20; unreliable BEAR → insufficient evidence) |
| K2 | D7 and D10 need the comparator's BEAR loss. Cash has none (nominal 0), and the index's is undefined. | Define a judgmental index BEAR-loss assumption, with sensitivity | Resolved (U1: 0.40 / 0.45; sensitivity 0.25–0.60) |
| K3 | The D7 penalties double-count if the hurdle is applied to a judgmentally weighted return (which already includes BEAR), or if dilution already in BASE is charged again. | Apply the hurdle to the BASE return; charge only incremental dilution (`D_stress − D_base`); state the units | Adopted (P3) |
| K4 | D8: using the current 3-month bill as the 5-year cash return contradicts D8's own "never guaranteed for 5 years". The index expected return inherits the same issue. | Show the 3-month bill as the current cash yield. For horizon h, either (a) use the 3-month yield as an explicitly labelled persistence assumption with a reinvestment-rate sensitivity band, or (b) use the horizon-matched Treasury constant-maturity yield (market-implied, lockable) as the BASE, and apply the 4 pp premium to it. Recommendation: (b). | Resolved (U3: rolling bills kept; explicit reinvestment assumptions; horizon-matched note only as a separate alternative) |
| K5 | D4: applying an "exit FCF yield" to enterprise value with post-interest FCF (OCF − capex) and then subtracting net debt double-counts debt. The reverse DCF's margin is firm-level, so comparing it with a levered margin mixes bases. | Terminal value on an equity basis; the unlevered method only as a separate labelled method; a basis-adjusted or growth-only implied comparison | Adopted (P2) |
| K6 | D4 double-counting risk: buybacks as both distribution and share reduction; debt paydown as both distribution and lower claims; reinvestment counted twice | The per-year cash-flow identity and the treatment rules in P2 | Adopted (P2) |
| K7 | D13 TTM: weighted-average diluted shares are **not additive**, so FY − YTD + YTD is invalid for shares. Pairing TTM revenue with FY-end shares or net debt breaks snapshot coherence. | TTM is for flow metrics only. A TTM snapshot ends at the latest quarter-end and uses that quarter's weighted diluted shares and the same quarter-end balance sheet, all with equal period-ends. TTM is `DERIVED`, never `FACT`. | Resolved (U6), with a labelled denominator proxy; implemented only in its own S0b slice |
| K8 | D15: the threshold moves with Treasury yields, so an alert can fire with no change in the company's price or fundamentals | Add `change_basis = THRESHOLD_ONLY`; never treat it as price-driven or fundamental | Adopted (P5) |
| K9 | D11 gives no cap for `QUALITY_WATCHLIST`, `ORDINARY_NOT_QUALIFIED` or `ALTERNATIVE_MODEL_REQUIRED` | Watchlist and alternative-model cases are not buy-eligible, so no cap is needed. Ordinary businesses stay researchable and visible, but cannot reach `ADVANTAGE_ESTABLISHED` until underwriting eligibility requirements are approved, so no cap is needed yet. | Resolved (U4) |

> **Amendment (incorporated 2026-10-24 UTC; approved 2026-10-22 as AC-8, accounting RFC §11, consequential edit 1).** In K5's correction, "a basis-adjusted or growth-only implied comparison" reads "a basis-consistent implied comparison of growth, margin or terminal growth; growth-only is never a substitute for basis consistency". The equity-basis terminal stays, as the accounting RFC's §12 ("Not amended") records; only its numerator changes, under AC-10 (P2, "Terminal value on a consistent basis").

**Remaining contradictions found in Revision 3** (accounting basis between the reverse DCF and the forward equity model). Proposed corrections need owner confirmation before S2:

| # | Issue | Proposed correction | Status |
|---|---|---|---|
| K10 | **Basis mismatch: enterprise vs equity.** The reverse DCF is **enterprise-basis**: `equity = PV(revenue × fcf_margin) + PV(terminal) − net_debt`, which is only consistent if `fcf_margin` is an **unlevered** (pre-interest) margin and the discount rate is enterprise-level. D3's FCF (OCF − capex) is **post-interest (levered)**. Feeding a D3 margin into `fixed_fcf_margin`, or comparing the reverse DCF's implied margin with a D3 margin, double-counts debt. | 1. Document the reverse DCF's `fcf_margin` as unlevered (FCFF). 2. Never populate it from D3 FCF without an explicit, recorded conversion (adding back after-tax interest). 3. Restrict implied-vs-underwritten comparison to revenue growth unless such a conversion record exists. 4. Keep the forward model on an equity basis (P2). | Proposed |
| K11 | **SBC treated differently.** The reverse DCF values per share on the current weighted-average diluted count and models no future SBC dilution. The forward model charges SBC through dilution (D3). For high-SBC companies, the reverse DCF's implied expectations therefore understate what the business must deliver per share. | Record the SBC-to-revenue ratio beside every implied-vs-underwritten comparison. Mark the comparison `NOT_COMPARABLE_SBC` when SBC is material and unmodelled on the reverse-DCF side, until a reverse-DCF SBC treatment is approved. | Proposed |
| K12 | **Stale share denominator.** Both models use a *weighted-average* diluted count as the per-share denominator (U6 proxy). After large buybacks or issuance since the averaging period, the proxy misstates the current count, in opposite directions. | Disclose the proxy and its averaging period. Compare it with the latest cover-page basic count when available, used only as a diagnostic, never as a substitute (S0b-1). Above a disclosed divergence, return insufficient evidence; the divergence threshold is an owner decision for S2. | Proposed; threshold open |

> **Amendment (incorporated 2026-10-24 UTC; approved 2026-10-22 and 2026-10-23; accounting RFC §11, share-denominator RFC §9.1).** K10's item 3 ("Restrict implied-vs-underwritten comparison to revenue growth unless such a conversion record exists") is withdrawn (AC-8, consequential edit 3). The K10–K12 rows were never accepted and stay as proposed. For comparisons, the questions they raise are now governed by AC-1 and C4 (basis), AC-6 and IS-8 (SBC) and QD-1 to QD-3 (the snapshot-date share count); see [`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc). K12 remains open for standalone valuation and P2's per-share return (Q2).

## Resolved decisions (owner)

U1–U9 were resolved on 2026-10-08; the full text is in the owner decision record above.

**Items still open:**
- K10–K12 confirmation (before S2);
- the K12 divergence threshold (S2);
- explicit underwriting eligibility requirements for `ORDINARY_NOT_QUALIFIED` (U4; any time);
- the treatment of TTM-proxy unsuitability, where "materially unsuitable" needs a disclosed rule (U6). S0b-6 (PR #19) proposes that it be the K12 divergence rule. Until the threshold is set, the reverse DCF returns insufficient evidence for every TTM snapshot, and TTM revenue is constructed but not consumed;
- the S0b-3 restatement-continuity representation (U8). This blocks applying continuity, i.e. S0b-3 itself. Until it is decided, conflicting claims stay preserved, which already complies with U8. Decision request: `docs/METHOD_CHANGE_RFC_S0B3_RESTATEMENT_CONTINUITY_REPRESENTATION.md` (PR #18).

**Resolved since (owner, 2026-10-10):** the S0b-3 item above. Q1 adopted Option D for the current S0 scope:
- conflicting claims are preserved;
- no production change is made;
- automated restatement continuity is deferred.

S0b-3 is closed with that disposition. Continuity is not implemented, and U8's continuity rule remains approved but unapplied. It reopens only on a concrete continuity need, supported by adequate U8 evidence and a reviewed representation proposal. Any new schema or temporal invariant needs separate authorization, and Option C remains unapproved. PR #18 was closed unmerged as superseded. The record is `docs/S0_DECISION_REQUEST.md` §10 and `docs/S0B3_RESTATEMENT_INCIDENCE_MEASUREMENT.md` §13–§14.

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

Approved with amendments by the owner on 2026-10-08: D1–D18 and U1–U9 (above).

**Authorized now:**
- S0a and S0b, in the owner's order;
- the canonicalization PR (U5), drafted separately and never merged automatically.

**Open:** K10–K12 confirmation, before S2.

**Gated:** S1–S8.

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
  Index            expected <rf_h + 0.04 ± sens>   BEAR 0.40 (3y) / 0.45 (5y); sensitivity 0.25-0.60
  Cash             rolling 3m bills: current <y>; reinvestment assumption <path ± sens | UNCERTAIN>
  Treasury note    (optional, separate) <h>-year yield <y_h>, mark-to-market risk disclosed
  recommendation   <ADVANTAGE_ESTABLISHED | ... | CASH_PREFERRED | ABSTAIN_INSUFFICIENT_EVIDENCE>
  rationale (templated): "<Lane A> BASE exceeds <Lane B> hurdle-adjusted comparison ... ; cash ... "
```

> **Amendment (incorporated 2026-10-24 UTC; approved 2026-10-22 as AC-8, accounting RFC §11, consequential edit 2).** The `implied vs underwritten` output line reads `implied vs underwritten <variable> [basis <id> | NOT_COMPARABLE: <unmet conditions>]: implied <x> vs BASE <x> (<identifiability>)`. The shapes stay illustrative placeholders.
