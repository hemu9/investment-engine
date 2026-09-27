# ExpectationsGap Live Experiment #001

Status: **EXPERIMENT ONLY. No production code, methodology, schema, assumptions logic, or prompts were modified.**

Branch: `expectations-gap/live-experiment-001` (created from `master` at commit `a40728a`, which already contains the merged live-data producers, the NET_DEBT category correction, and the period-semantics fix).

## 0. Objective

`ReverseDCFEngine` executing correctly is already established (`docs/EXPECTATIONS_GAP_LIVE_DATA_REVIEW.md`, `docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md`, and the real MRK validations in this session). This experiment asks a different question:

> Does a PIT-correct reverse-DCF `ExpectationsGap`, run unmodified against a small, mechanically-selected, real universe of applicable companies, provide decision-useful information beyond a simple qualitative investment-analysis baseline?

## 1. Corpus and selection (frozen before any engine output was viewed)

**Source population:** the 50 real companies of `docs/OPERATIONAL_V1_LIVE_DISCOVERY_001.md`'s own mechanically-sampled corpus (`simple_random_hash_v1`, seed `OPERATIONAL_V1_LIVE_DISCOVERY_001`), processed in their existing, already-mechanical rank order (#1–50). No new sampling was performed.

**Selection rules (pre-registered here, applied to all 50 before any `ReverseDCFEngine.evaluate()` call was made for any of them):**

1. **Structural/sector exclusion** — companies for which the model's core assumptions (a single class of common equity; a straightforward revenue-driven FCF margin; net debt as a simple debt-minus-cash figure) do not apply at all: blank-check/shell/SPAC entities, depository institutions, insurers, investment managers/broker-dealers, REITs/UPREIT operating-partnership units, and a non-common-equity security (a preferred share class).
2. **Pre-revenue/clinical-stage biotech and biological-products materiality floor** (SIC 2834, 2836 — this targets exactly the task's own named example): excluded unless real, most-recently-reported annual revenue is **≥ $100,000,000** — a bright-line, pre-registered materiality floor chosen to separate a mature, profitable life-sciences company from a clinical-stage/development-stage one, decided before checking which specific companies it would include or exclude.
3. **General revenue-generating floor** (all other sectors): excluded if real annual revenue is **$0 or absent** under the two production concept names (`us-gaap:Revenues`, `us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax`) — the company is not "revenue-generating" in the sense this experiment requires, or the producer's fixed concept list cannot see it at all (recorded as a distinct reason, not conflated with "no revenue").
4. Real diluted-shares fact must exist, and a real, fetchable current price must exist (Yahoo chart API).

**`NET_DEBT` triad availability was deliberately NOT used as a pre-screening gate.** Its absence is preserved as a legitimate `INSUFFICIENT_EVIDENCE` runtime outcome (per this task's own explicit instruction to preserve that state), not an exclusion reason decided in advance — excluding on it beforehand would have been equivalent to pre-selecting only companies likely to reach `SOLVED`, which is exactly the "select based on how the result looks" the task forbids.

### Excluded (17 — structural/sector)

| Ticker | Reason |
|---|---|
| RIBBR, LPBBU, FJDIR | Blank-check/shell/SPAC (SIC 6770 or disclosed as such in the source corpus) — no real operating business to model |
| INBKZ, OBK, HBNC, FMFG, NBTB | Depository institution (SIC 60xx) — revenue/margin structure and net-debt concept do not map to this model |
| PGR, ALL-PB | Insurer (SIC 6331); ALL-PB is also a preferred share class, not common equity `implied_price_per_share` can apply to |
| BAM, TOP | Investment manager / broker-dealer (SIC 62xx) — fee/AUM-driven economics, not a product-revenue DCF |
| VTR, VRMK, STRW, BRT | REIT / UPREIT operating-partnership units (SIC 6798) — FFO/NAV-valued, not FCF-margin DCF; VRMK's "shares" are LP units, not common stock |
| TONX | SIC 6199 "Finance Services"; wildly discontinuous revenue history ($10.5M → $8K → $12.8M across 2021–2025) consistent with a shell-like business-model pivot rather than an ordinary operating company; also the original corpus's own note that its filing was image-only/non-extractable |

### Excluded (7 — pre-revenue/sub-materiality pharma, SIC 2834/2836)

| Ticker | Real annual revenue found | Reason |
|---|---|---|
| TNXP | $13.1M (FY2025) | Below $100M materiality floor |
| BLSM | none | No annual revenue fact at all |
| JAGX | $11.5M (FY2025) | Below floor |
| NTHI | $39,990 (FY2025) | Below floor |
| HCWB | $4.1M (FY2020, also stale) | Below floor |
| ERNAW | $582K (FY2024) | Below floor |
| VTGN | –$227K (FY2023, a revenue reversal) | Below floor; already independently established as `MODEL_INAPPLICABLE`/pre-revenue in `docs/OPERATIONAL_V1_LIVE_RUN_001_VTGN.md` |

### Excluded (10 — no/zero revenue, or producer cannot see it)

| Ticker | Reason |
|---|---|
| JMKE | No revenue or diluted-shares data under the production concept list at all |
| WHK | No revenue data |
| INGM | No revenue data under either production revenue concept (a real, disclosed coverage gap — Ingram Micro is a large real distributor) |
| TBNRL | Real annual revenue = $0 (development-stage oil/gas exploration) |
| VISM | Real annual revenue = $0 |
| KTB | No revenue data under either production concept (a real, disclosed coverage gap — Kontoor Brands is a real, listed apparel company) |
| ABAT | Real annual revenue = $0 (2019, also stale) |
| CBRL | No revenue data under either production concept (a real, disclosed coverage gap — Cracker Barrel is a real, well-known restaurant chain) |
| ELMT | No revenue data |
| SMTK | $697K (FY2025) — below a $1M general "not negligible" floor |

**16 companies met all pre-registered criteria and were frozen as the experimental universe** before any `ReverseDCFEngine.evaluate()` call:

TECH, SNOA, QIND, SAFX, ITP, GBX, RLBY, IE, OPTT, DSP, IPW, NTIC, CNVS, HTLD, SMG, KBH.

This is within the requested 10–20 range, but the process is disclosed in full: **33 of the 50 real, mechanically-sampled companies (66%) were excluded**, the large majority for structural/sector reasons or because the producer's fixed, disclosed concept-priority list simply cannot see their revenue at all under either of the two production concept names. This corpus-coverage rate is itself one of this experiment's findings (§7).

## 2. Frozen assumption policy

Decided and written down **before** any company's `ReverseDCFEngine.evaluate()` was run, and applied identically to all 16 — none tuned per company, before or after seeing results:

```python
ReverseDCFAssumptions(
    target_variable=TargetVariable.REVENUE_GROWTH,
    lower_bound=-0.90, upper_bound=5.00,
    discount_rate=0.10,
    forecast_years=5,
    fixed_revenue_growth=0.0,       # not the target; unused when solving for growth
    fixed_fcf_margin=0.15,
    fixed_terminal_growth=0.025,
    model_applicability_assessment=True,
)
```

`target_variable=REVENUE_GROWTH` was chosen because implied growth is the most broadly interpretable, comparable-across-companies output of the three the model can solve for. `discount_rate=10%` and `fixed_terminal_growth=2.5%` are generic, textbook WACC/long-run-growth proxies. `fixed_fcf_margin=15%` is a single, round, "moderately profitable mature company" assumption.

**This is explicitly recorded as a limitation, not a defensible common policy:** `docs/PHASE_4_CHECKPOINT.md` (this model's own design-of-record) provides no sector-differentiated or company-class-differentiated assumption framework, and Phase 4's own explicit position is that "which range is reasonable... is a methodology decision this engine refuses to make." Applying one flat 15% FCF margin identically to a railcar manufacturer (GBX), a homebuilder (KBH), an ocean-power R&D company (OPTT), and a life-sciences reagents company (TECH) is not economically defensible for most of them — it was adopted here only because the task requires a single frozen policy and forbids per-company tuning, and the alternative (inventing a sector-conditional assumption framework mid-experiment) would itself have been an undisclosed methodology change. See §6.

## 3. Solved/refusal counts

| Outcome | Count | Companies |
|---|---|---|
| `GapStatus.SOLVED` | 2 | OPTT, CNVS |
| `GapStatus.CONFLICTING_EVIDENCE` | 10 | QIND, SAFX, GBX, IE, DSP, IPW, NTIC, HTLD, SMG, KBH |
| `GapStatus.INSUFFICIENT_EVIDENCE` | 4 | TECH, SNOA, ITP, RLBY |
| `GapStatus.MODEL_INAPPLICABLE` | 0 | (none — every included company was assessed applicable by the pre-registered selection criteria themselves) |

**12.5% (2/16) reached a solved numeric result.** All 10 `CONFLICTING_EVIDENCE` cases have the identical real cause: **independent, disagreeing `DILUTED_SHARES_OUTSTANDING` FACT claims for the same latest period** (except QIND and SAFX, whose conflict is in `REVENUE` itself) — a real-world XBRL phenomenon (a later-filed accession restates a prior comparative period's share count or revenue to a different value) that `_resolve_latest_metric_fact`'s existing conflict check correctly refuses to silently resolve by picking one. All 4 `INSUFFICIENT_EVIDENCE` cases are missing `NET_DEBT`: none of TECH, SNOA, ITP, or RLBY's real filings tag a `LongTermDebtNoncurrent`/`DebtCurrent`/`CashAndCashEquivalentsAtCarryingValue` triad that co-occurs on one accession/period-end (TECH and RLBY genuinely appear to be low/no-debt companies whose filers simply never tag the relevant concepts, matching the same category of gap already found for AAPL in `docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md`'s companion work).

## 4. Identifiability results (the 2 solved cases)

Both solved gaps: `identifiability.status = PARTIALLY_IDENTIFIED`, `identifiability.model_applicability = APPLICABLE` (the frozen policy's own explicit assertion, never inferred). `PARTIALLY_IDENTIFIED` is the expected, correct state here — REVENUE_GROWTH is solved conditional on FCF_MARGIN and TERMINAL_GROWTH being held fixed at the frozen policy's assumptions, exactly as `docs/PHASE_4_CHECKPOINT.md` documents this model always doing.

## 5. The two solved cases, in full — and a real finding neither this experiment nor the prior validations had yet exposed

| | OPTT (Ocean Power Technologies) | CNVS (Cineverse Corp.) |
|---|---|---|
| Market price (real, current, UNADJUSTED) | $2.01 (2026-09-25) | $2.02 (2026-09-25) |
| `base_revenue` (real, annual FACT) | $3,737,000 (period end **2026-04-30**) | $65,733,000 (period end **2026-03-31**) |
| `diluted_shares` (real, annual/quarterly FACT) | 8,236,617 (period end **2026-07-31**) | 20,671,000 (period end **2026-06-30**) |
| `net_debt` (real, DERIVED) | –$8,304,941 (period end **2013-01-31**) | $231,857,000 (period end **2013-12-31**) |
| Implied revenue growth (frozen policy) | **4.25%** | **20.09%** |

**Both "successes" resolve `net_debt` to a real observation that is over a decade stale relative to the other three inputs used in the same evaluation** (OPTT: revenue/shares from 2026 paired with net debt from January 2013 — a ~13-year gap; CNVS: the same pattern, a ~12-year gap). This is real, honestly point-in-time-correct behavior — `_resolve_latest_metric_fact` genuinely returns the most recent value visible as of `as_of` for *each input independently*, and neither company has filed a `LongTermDebtNoncurrent`/`DebtCurrent` fact since roughly 2013 (both appear to have simply stopped carrying — or stopped tagging — that kind of debt). But nothing in `ReverseDCFEngine`, `ExpectationsGap`, or this producer checks that the four resolved inputs are *contemporaneous with each other* — a caller reading `GapStatus.SOLVED` has no signal, short of manually inspecting each evidence `observation_id`'s embedded date, that one input is 13 years older than the other three. This is a real `QUALITY_FAILURE`, not a hypothetical one — see §7.

## 6. Engine vs. baseline comparison

An independent, blind baseline ("what does this price seem to imply, what would have to be true, what's the key uncertainty") was produced by a fresh general-purpose agent given only: ticker, one-line business description, real current price, and real most-recent annual revenue + its date — never shown any `ReverseDCFEngine` output, gap status, or implied-growth number, and instructed not to attempt any DCF math itself. Both outputs were frozen (this document) before being compared.

*(Baseline text reproduced in Appendix A. Comparison synthesis below.)*

**Where ReverseDCF added something the baseline could not (OPTT, CNVS — the 2 solved cases):** the baseline can say, qualitatively, "the market seems to expect modest/aggressive growth" but cannot produce a specific number conditional on a stated, inspectable, reproducible set of assumptions. ReverseDCF's real contribution here is exactly that conditionality and reproducibility — not a claim about truth. For CNVS specifically, a 20.09% implied growth rate under a 15% margin assumption is a concrete, falsifiable anchor a researcher could push back on ("is 20% growth plausible for a streaming/media licensing business at this margin?") in a way "the market seems optimistic" is not. For OPTT, the qualitative baseline and the 4.25% figure are *both* nearly worthless for the same underlying reason — OPTT's is a real, historically loss-making micro-cap where a flat 15% FCF margin assumption is very unlikely to be realistic, and (per §5) the 4.25% figure additionally rests on 13-year-stale net debt; the specific number here provides a false sense of precision the baseline's qualitative hedging avoided.

**Where the baseline surfaced something ReverseDCF structurally cannot (the 12 refused cases and, arguably, all 16):** for every `CONFLICTING_EVIDENCE`/`INSUFFICIENT_EVIDENCE` company, the baseline still produced a qualitative view of embedded expectations (sector cyclicality, competitive position, balance-sheet concerns) using only public knowledge plus the same real price/revenue figures — information ReverseDCF cannot represent at all once it refuses. `ExpectationsGap`'s scalar/refusal vocabulary has no room for "the qualitative direction is probably X even though I can't produce a number" — that is by design (§25 of `docs/ENGINE_SPEC.md` deliberately keeps numeric solve and semantic interpretation separate, and this Phase 4 slice implements only the numeric half), but it does mean that on this real corpus, for 14 of 16 companies (87.5%), a qualitative baseline was the *only* one of the two approaches that produced any information at all.

**Did the model correctly refuse to answer where inappropriate?** Yes for every one of the 10 `CONFLICTING_EVIDENCE`/4 `INSUFFICIENT_EVIDENCE` cases — none of these refusals look wrong on inspection; they reflect genuine, real data problems (restated share counts; untagged debt), not an overcautious engine. The concerning finding is not a false refusal — it is the two false-*positive*-looking successes described in §5.

**Would the output change what further research should investigate?** For CNVS: yes — a 20% implied growth rate is concrete enough to be worth checking against the company's own guidance/consensus (which this Phase 4 slice does not yet ingest, per `docs/PHASE_4_CHECKPOINT.md`). For OPTT: the *correct* research action the number should trigger is "why is net debt 13 years stale," not "is 4.25% growth priced in" — i.e., in this one case the ExpectationsGap's most decision-useful signal is actually a data-quality alarm, not an investment signal.

## 7. Observed BLOCKER / FRICTION / QUALITY_FAILURE items

- **QUALITY_FAILURE (high severity, newly discovered here):** no cross-input temporal-consistency check exists across the four resolved inputs (`revenue`, `net_debt`, `diluted_shares`, `market_price`). Both of this experiment's 2 solved gaps combine current (2026) revenue/shares/price with net-debt figures over a decade old, with `GapStatus.SOLVED` giving no visible signal of this. See §5.
- **FRICTION (high frequency, real and pervasive):** independent, disagreeing `DILUTED_SHARES_OUTSTANDING` (and occasionally `REVENUE`) FACT claims across different accessions — a later filing restates an earlier period's comparative figure to a different value — caused 10/16 (62.5%) of all evaluations to correctly, but unproductively, refuse via `CONFLICTING_EVIDENCE`. The schema already has the right primitive for this (`claim_id`, "pass the SAME claim_id across two calls to model a genuine revision/restatement of the same claim" — `point_in_time/metrics.py`), but the live XBRL producer never assigns claim continuity; every observation gets an independent `claim_id` by default. See §9.
- **BLOCKER (moderate frequency):** `NET_DEBT`'s required three-tag co-occurrence (`LongTermDebtNoncurrent`/`DebtCurrent`/`CashAndCashEquivalentsAtCarryingValue` on the same accession+period-end) is simply absent for many real, legitimate, low-or-no-debt companies (TECH, SNOA, ITP, RLBY here; also AAPL and several others already found in `docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md`'s companion work). The current design correctly never assumes a missing tag means zero debt — but this means a large share of genuinely fine, revenue-generating companies can never reach `SOLVED` at all under the current triad requirement.
- **FRICTION (moderate frequency):** the fixed, two-name revenue concept-priority list (`Revenues`, `RevenueFromContractWithCustomerExcludingAssessedTax`) cannot see real revenue at all for several well-known, unambiguously revenue-generating real companies in this exact corpus (Ingram Micro, Kontoor Brands, Cracker Barrel) — a real coverage gap, not a data-quality problem with those companies.
- **Corpus-composition finding:** two-thirds (33/50, 66%) of a corpus that was itself sampled purely to test *discovery* signal (not selected for financial-data cleanliness) had to be excluded before any `ReverseDCFEngine` call could even be attempted — mostly for structural/sector reasons (financials, REITs, shells, pre-revenue biotech) rather than for pipeline immaturity. This says more about the corpus's composition than about the pipeline, but it does mean this specific 50-company sample is a narrow base for stress-testing Expectations coverage broadly.

## 8. Assumption-sensitivity

The single frozen 15% FCF-margin assumption is very likely materially wrong for at least one of the two solved companies (OPTT, a historically loss-making R&D-stage marine-power company) and plausible-but-unverified for the other (CNVS). Since `implied_revenue_growth` is a direct, roughly linear function of the assumed margin in this model (a lower assumed margin requires a higher implied growth rate to reach the same market-implied equity value, and vice versa), the 4.25%/20.09% figures reported here should be read strictly as **the revenue growth conditional on a 15% FCF margin and a 2.5% terminal growth rate — not "the market's expectation."** Per the task's own semantic rule, this document does not use the unqualified phrase anywhere above the market-implied-value-conditional-on-stated-assumptions framing.

## 9. Does the existing machinery appear worth retaining?

**Yes, as a deterministic core component — not yet as a standalone decision-useful tool on real, unfiltered small/mid-cap data.** The engine and producers behaved exactly as designed: never fabricated a value, correctly refused on genuine conflicts, correctly derived net debt only when real components co-occurred, and correctly labeled every solved result's identifiability/applicability state. That discipline is real and valuable, and nothing in this experiment suggests loosening it. But on this real 16-company sample, it produced a directly usable number for only 2 companies (12.5%), and even those two numbers carry an undisclosed staleness risk a user would not notice without manually auditing evidence dates. The qualitative baseline, by contrast, produced *some* usable information for all 16. The honest conclusion is that the current implementation's value today is largely as a disciplined, non-fabricating filter and cross-check — not yet as a primary source of decision-useful numeric expectations across a broad real universe.

## 10. Single highest-value next improvement (not implemented)

**A cross-input temporal-consistency check inside `ReverseDCFEngine`'s resolution step**, surfacing (at minimum, as an additional `SolverDiagnostics`/evidence-level note, not necessarily a new `GapStatus`) when the four resolved inputs' `effective_at`/`publicly_available_at` values span an implausible gap (e.g., net debt more than N months older than revenue) — so a `SOLVED` result can no longer silently combine 2026 revenue with 2013 net debt without visible disclosure. This is judged higher-value than fixing the `DILUTED_SHARES_OUTSTANDING` restatement/`claim_id` friction (§7) because that friction produces a *safe* refusal (no wrong answer reaches the user), whereas the staleness gap in §5 produces a result that *looks* successful while resting on silently mismatched vintages — the more dangerous failure mode of the two. This improvement is named here only; it is not designed or implemented in this experiment.

---

## Appendix A — Independent baseline analysis (verbatim, frozen before comparison)

Produced by a fresh general-purpose agent given only ticker, one-line business description, real current price, and real most-recent annual revenue + its date for all 16 companies in one batch. The agent was never shown any `ReverseDCFEngine` output, gap status, or implied-growth number, and was explicitly instructed not to attempt any DCF/reverse-DCF/numeric growth solve. Reproduced verbatim below, exactly as returned, before any comparison in §6 was written.

> Qualitative baseline analyst read — 16 companies. No DCF/reverse-DCF/numeric growth-solve was performed anywhere below; all figures are rough multiple-of-revenue framing used only to describe how "demanding" the price looks in plain terms.
>
> **1. TECH — Bio-Techne Corp.**
> (a) At ~$72.61 and ~$1.2B revenue, the implied revenue multiple is rich (high single digits), consistent with the market still treating this as a premium, high-margin life-sciences tools/reagents franchise expecting a return to strong organic growth and margin expansion, not a mature industrial-multiple business.
> (b) For this to make sense, biopharma/academic research funding and instrument capex need to recover from the post-2022 slowdown, and Bio-Techne's protein analysis, spatial biology, and diagnostics platforms need to keep taking share rather than facing reagent commoditization.
> (c) Biggest uncertainty: the pace and durability of biotech/academic R&D funding recovery (including NIH funding dynamics), which drives reagent and instrument demand broadly.
>
> **2. SNOA — Sonoma Pharmaceuticals**
> (a) A sub-$1.50 stock on ~$19.5M revenue for a small specialty wound-care company typically signals a market pricing in ongoing thin/negative profitability and balance-sheet fragility rather than a growth premium.
> (b) It would need sustained path to profitability, no further heavy dilution, and real traction expanding Microcyn-based products into new geographies/distribution beyond its current niche.
> (c) I have limited visibility into SNOA's current share count/capital structure; the single biggest risk is financing/dilution risk common to small-cap medical device/consumer health names with thin margins — flagging genuine uncertainty here rather than guessing at specifics.
>
> **3. QIND — Quality Industrial Corp.**
> (a) A price in the thousandths of a dollar against ~$16.3M revenue is characteristic of an extreme micro-cap with a very large or heavily diluted share count; the price level alone tells you the market assigns minimal per-share equity value, not that the business itself is necessarily worth little.
> (b) For any sensible valuation story, it would need to demonstrate real, sustainable profitability in its industrial equipment business, control further share dilution, and establish a credible capital structure.
> (c) This name is genuinely too obscure/thinly covered for me to have a substantive fundamental view beyond the structural micro-cap dilution/going-concern risk — I'd rather say that than invent detail.
>
> **4. SAFX — XCF Global, Inc.**
> (a) At $0.373 with ~$20.8M revenue, this reads as a speculative, story-driven valuation typical of early-stage sustainable-aviation-fuel (SAF) names — pricing likely reflects some blend of hoped-for capacity scale-up and real skepticism/distress given the sub-$1 share price.
> (b) It would need successful scale-up of production capacity, durable policy support (fuel-blending mandates, tax credits such as those supporting SAF economics), secured feedstock supply, and financing without crushing dilution.
> (c) Biggest uncertainty: policy/subsidy dependence — SAF economics are highly sensitive to government incentives that could change, plus the capital intensity of scaling refining capacity.
>
> **5. ITP — IT Tech Packaging, Inc.**
> (a) Note the revenue figure given (2024-12-31) is roughly two years stale relative to the current price date, which itself is a red flag for data currency; that caveat aside, a $0.16 stock on ~$75.8M revenue for a China-based paper manufacturer implies the market applies a heavy discount typical of US-listed China small caps.
> (b) It would require investors to trust reported earnings/cash flow, confidence that cash can actually be repatriated to US shareholders, and stable paper pricing/input costs in a commodity business.
> (c) Biggest uncertainty: governance and audit-quality/related-party risk endemic to US-listed China-domiciled small caps, compounded here by stale reported financials.
>
> **6. GBX — Greenbrier Companies Inc.**
> (a) At $42.54 on ~$3.24B revenue, the implied revenue multiple is low (well under 1x), consistent with a mature, cyclical industrial manufacturer priced on normalized mid-cycle margins rather than a growth story.
> (b) This makes sense if railcar order backlogs and the leasing/fleet-management recurring-revenue business sustain margins through freight-cycle troughs, and North American freight demand doesn't deteriorate sharply further.
> (c) Biggest uncertainty: cyclicality of rail traffic/freight and industrial capex, which drives order backlog volatility.
>
> **7. RLBY — Reliability Incorporated**
> (a) A $0.05 share price against ~$20.7M revenue again signals either a very large diluted share count or genuine distress pricing; staffing/technical-services businesses are inherently low-margin, so minimal equity value assigned here is not surprising in isolation.
> (b) It would need demonstrated sustainable profitability, a cleaned-up capital structure with limited further dilution, and differentiated positioning versus larger staffing competitors.
> (c) I have very limited specific knowledge of this company's fundamentals — this is too thinly covered for a confident view beyond the generic thin-margin, commoditized nature of staffing businesses.
>
> **8. IE — Ivanhoe Electric Inc.**
> (a) With only ~$3.2M revenue against a $10.56 share price (implying a market cap likely well into the hundreds of millions to low billions given typical share count), essentially all value here is exploration/resource optionality — copper and critical-minerals electrification narrative, not current earnings power.
> (b) It would need exploration success at its projects (e.g., copper-focused assets) to convert into proven/probable reserves, permitting progress, financing to reach production, and a favorable copper/critical-minerals pricing backdrop.
> (c) Biggest uncertainty: binary exploration and permitting risk plus dilution risk from financing needs before any mine reaches production — classic junior-mining uncertainty.
>
> **9. OPTT — Ocean Power Technologies, Inc.**
> (a) At $2.01 on ~$3.7M revenue, the valuation still embeds a speculative "eventual commercialization" story for maritime autonomous power/surveillance systems, given the company's long history of minimal revenue relative to its narrative.
> (b) It would need pilot/government-defense contracts to convert into recurring, scaled revenue and a path to profitability after years of cash burn.
> (c) Biggest uncertainty: execution/commercialization risk — OPTT has a long track record of the story not yet translating into durable revenue growth, plus repeated historical dilution.
>
> **10. DSP — Viant Technology Inc.**
> (a) At $12.19 on ~$344.2M revenue, the implied multiple looks relatively modest for an ad-tech software/DSP platform, suggesting the market is not pricing aggressive share-gain assumptions versus larger competitors — more a steady-growth-with-margin-expansion story than a hypergrowth one.
> (b) It would need continued CTV/programmatic share gains, stable take rates/margins, and effective competition against The Trade Desk and the walled-garden platforms (Google, Amazon, Meta).
> (c) Biggest uncertainty: competitive intensity in programmatic advertising and sensitivity to overall digital ad-spend cyclicality.
>
> **11. IPW — iPower Inc.**
> (a) A $1.25 price on ~$66.1M revenue implies the market treats this as a low-margin, commoditized e-commerce retailer with limited moat — cheap on revenue but reflecting real doubt about durable earnings.
> (b) It would need a durable Amazon marketplace relationship, diversification beyond its current niche (home/garden, including hydroponics-adjacent categories), and improved cost control/margins.
> (c) Biggest uncertainty: platform/channel concentration risk (heavy Amazon dependency) plus demand cyclicality in its niche categories.
>
> **12. NTIC — Northern Technologies International Corp.**
> (a) At $7.80 on ~$84.2M revenue, the implied multiple is modest (roughly around 1x revenue), consistent with a niche, profitable specialty-chemicals/corrosion-prevention business priced for steady, low-growth durability rather than a re-rating.
> (b) It would need continued stability of its international joint-venture network (Zerust-branded corrosion protection), steady global industrial demand, and disciplined capital allocation.
> (c) Biggest uncertainty: geographic/joint-venture concentration risk and limited outside visibility into JV governance and economics in various international markets.
>
> **13. CNVS — Cineverse Corp.**
> (a) At $2.02 on ~$65.7M revenue, the valuation likely reflects speculative optionality tied to occasional content hits (theatrical/streaming, e.g., horror-genre franchise successes) rather than steady-state streaming economics, given this stock's history of event-driven volatility.
> (b) It would need Cineverse to convert hit content into recurring, higher-margin distribution/streaming revenue rather than relying on one-off theatrical windfalls.
> (c) Biggest uncertainty: content-hit dependency and the generally difficult structural economics of small independent streaming/media companies competing against much larger platforms.
>
> **14. HTLD — Heartland Express Inc.**
> (a) At $11.30 on ~$805.7M revenue, the modest implied multiple suggests the market is pricing a cyclical trough — depressed current freight-cycle earnings with an expectation of eventual margin recovery, not a structural growth story.
> (b) It would need the multi-year freight recession/overcapacity environment to ease, successful integration of Heartland's recent acquisitions, and operating ratios to recover toward historical norms.
> (c) Biggest uncertainty: timing and duration of the freight cycle, plus execution risk integrating acquired fleets during a still-weak rate environment.
>
> **15. SMG — Scotts Miracle-Gro Co.**
> (a) At $50.89 on ~$3.41B revenue, the sub-1x revenue multiple reflects a mature consumer-products business burdened by leverage concerns and skepticism about returning to pre-2021 margins, especially given the boom-bust in its Hawthorne (hydroponics/cannabis-cultivation supply) segment.
> (b) It would need continued deleveraging, stabilization or further strategic action on Hawthorne, and steady core lawn-and-garden pricing power without heavy promotional erosion.
> (c) Biggest uncertainty: balance-sheet leverage combined with the uncertain trajectory of the cannabis-cultivation-linked Hawthorne segment.
>
> **16. KBH — KB Home**
> (a) At $48.01 on ~$6.24B revenue, homebuilders are better read through book value and ROE than revenue multiples; the well-below-1x revenue multiple is typical for the sector and reflects normal homebuilder economics plus some market caution on housing demand given elevated mortgage rates.
> (b) It would need mortgage rates to ease or stabilize, absorption pace to hold up, the land/lot pipeline to remain profitably priced, and no sharp home-price correction.
> (c) Biggest uncertainty: interest-rate/mortgage-affordability sensitivity and broader housing-cycle risk.
>
> General note: for SNOA, QIND, RLBY, and to a lesser extent OPTT and ITP, my specific-company knowledge is thin (these are lightly-covered micro/nano-caps); I've given the structurally honest read available from sector characteristics and the given price/revenue figures rather than inventing company-specific detail I don't have confidence in.

Two points worth flagging about this baseline, unprompted by the experiment's own framing: (1) for **ITP**, the baseline agent — with no access to any PIT/data-currency tooling, working from the raw date given to it — independently noticed and flagged the same real staleness this document's own selection criteria deliberately did not pre-screen on (§1 requires only that a real annual revenue fact exist, not that it be recent, since the task's own Data section only requires the *price* to be current); (2) for the two `SOLVED` companies (OPTT, CNVS), the baseline's qualitative reads are, respectively, "a long track record of the story not yet translating into durable revenue growth" (OPTT) and "speculative optionality tied to occasional content hits ... rather than steady-state streaming economics" (CNVS) — both consistent with, but not more specific than, the numeric 4.25%/20.09% figures ReverseDCF produced.
