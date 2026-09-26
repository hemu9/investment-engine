# ExpectationsGap Live-Data Review

**Status:** Design / gap-analysis only. No production code, methodology, or `ExpectationsGap` schema change is made in this document. `docs/OPERATIONAL_V1_LIVE_RUN_001_VTGN.md`'s own finding — "no real `ExpectationsGap` exists for live companies" — is investigated to its root cause here, not fixed.

---

## 0. Inspection of existing implementation

Direct `Read` of the following grounds every conclusion below:

- **`expectations/expectations_gap.py`**: `ExpectationsGap` itself, and — critically — its own `__post_init__` already contains a hand-written, explicit invariant: *"consensus/internal-base-case fields must be None while `consensus_and_internal_status` is `NOT_YET_ASSESSED` — Phase 4 has no consensus data source or forecast ledger to populate them."* This is not a new discovery; the schema's own authors already disclosed the consensus-ingestion gap at construction time.
- **`expectations/reverse_dcf.py`**: `ReverseDCFEngine` — the real, already-built, already-extensively-tested **producer** of `ExpectationsGap`. Deterministic, non-LLM, reuses Phase 1's `MetricObservationRepository` and Phase 3's `PriceObservationRepository` **directly and unmodified** ("never imports `investment_engine.change_discovery`"). It resolves exactly four real inputs — `revenue`, `net_debt`, `diluted_shares` (all `MetricObservation`s, FACT category) and `market_price` (a `PriceObservation`, `UNADJUSTED` basis only) — via `research_as_of`-style, real, PIT-correct resolution, and refuses to fabricate any of them (`GapStatus.INSUFFICIENT_EVIDENCE`/`CONFLICTING_EVIDENCE`/`DATA_UNHEALTHY` are all real, tested, non-error outcomes). Round 3 of this module's own history fixed a genuine look-ahead-bias bug (an adjusted price basis leaking a future corporate action's ratio into a historical valuation) — this module has already been adversarially reviewed for exactly the PIT-correctness concerns this task asks about.
- **`expectations/identifiability.py`**: `assess_identifiability()` — `model_applicability_assessment: Optional[bool]` is a **required, explicit, caller-supplied human/JUDGMENT assertion**, "never inferred from company characteristics this engine has no access to." `IdentifiabilityStatus.MODEL_INAPPLICABLE` is a real, already-tested path (`tests/expectations/test_identifiability_and_applicability.py`).
- **`expectations/enums.py`**: `TargetVariable` (REVENUE_GROWTH/FCF_MARGIN/TERMINAL_GROWTH) and `GapStatus` (SOLVED/INSUFFICIENT_EVIDENCE/CONFLICTING_EVIDENCE/DATA_UNHEALTHY/INFEASIBLE_ASSUMPTIONS) — both closed, exhaustive, already-adopted vocabularies; nothing here needs extension.
- **`repricing/enums.py`**: `ValuationConsensusStatus` has **exactly one member: `NOT_YET_ASSESSED`**. Its own docstring: *"the valuation model and consensus data source are Phase 4 subsystems... that do not exist yet."* This is the single, clean, codebase-wide confirmation that **no analyst-consensus ingestion abstraction of any kind exists anywhere in this repository** — not partially built, not stubbed against a real API, a literal one-member placeholder enum referenced from `EventRepricing`, `ExpectationsGap`, and `decision/thesis_comparison.py` alike.
- **`research/expectations_analyst.py`** (`ExpectationsAnalyst`): confirmed again by direct read — `interpret(expectations_gap: ExpectationsGap, *, causal_analysis: Optional[CausalAnalysis], claims: Sequence[ResearchClaim], ...)`. `expectations_gap` is **positional and required, never `Optional`** — this role cannot run at all without one real, already-stored `ExpectationsGap`.
- **`research/expectations.py`** (`ExpectationsInterpretation`): the analyst's own output — carries `identifiability_status`/`model_applicability`/`consensus_status`/`treated_as_meaningful_market_expectation` plus `interpretation_text` (LLM narrative). References `expectations_gap_id`, never copies its scalars.
- **`decision/thesis_comparison.py`**: confirmed (already inspected this session) — `_implied_expectations()` reads `ScenarioSet.expectations_interpretation_id` → `ExpectationsInterpretation` → `ExpectationsGap`, surfacing the real scalars into `ImpliedExpectationsSnapshot`. `ScenarioSet.expectations_interpretation_id` is `Optional` — every real downstream consumer already tolerates its total absence.
- **`research/synthesis.py`** (`ResearchSynthesizer`): confirmed (already inspected this session) — `expectations_interpretation: Optional[ExpectationsInterpretation] = None`, tracked via its own `ComponentStatus`, never required.
- **`point_in_time/metrics.py`** (`MetricObservation`): already carries exactly the fields a real, document-sourced fact needs — `source_id`/`source_chunk_id`/`source_content_hash`/`extractor_model_version`, `effective_at`/`publicly_available_at`/`ingested_at`/`recorded_at`, `claim_id` for independent/competing-claim handling. **No schema change is needed here either** — this record type already knows how to represent a real, sourced revenue/net-debt/share-count fact; nothing currently produces one from a real filing.
- **`repricing/prices.py`** (`PriceObservation`): already inspected this session in full — real, FACT-tier, `adjustment_basis`-aware, `research_as_of`/`operational_replay_as_of` accessors. Nothing currently populates it from a real live price feed either.
- **Guidance extraction**: searched directly — no company-guidance-extraction concept exists anywhere in `research/`, `expectations/`, or `forecasts/`. The only "guidance" hits in the whole codebase are `change_discovery.enums.ChangeFamily.GUIDANCE` (a discovery-signal category, unrelated) and an incidental docstring mention in `counterfactuals/ledger.py`.
- **`docs/OPERATIONAL_V1_LIVE_RUN_001_VTGN.md`**: confirms, from the actual live run, that `ExpectationsAnalyst.interpret()` was never attempted because "no real `ExpectationsGap` exists for VTGN anywhere in this codebase — no Phase 4 reverse-DCF has ever been run for any live company this session," and that this was recorded as a typed `BLOCKER`, correctly, rather than worked around.
- **11 existing test files** (`tests/expectations/`) exhaustively exercise `ReverseDCFEngine` — solving, sensitivity, identifiability/applicability, PIT leakage, price-basis conflicts, insertion-order independence, invalid numeric inputs — **entirely against synthetic, hand-constructed `MetricObservation`/`PriceObservation` fixtures**. Zero tests, and zero real call sites anywhere in this codebase, ever feed it real, live-sourced data.

---

## 1. Q1 — Exact fields/inputs `ExpectationsGap` requires today

Two distinct input categories, confirmed by direct read of `ReverseDCFEngine.evaluate()`/`ReverseDCFAssumptions`:

**A. Real, resolvable FACT data** (four inputs, each independently override-able but never fabricated when absent):
1. `revenue` — a `MetricObservation` with `metric_id="REVENUE"` (configurable), `category=FACT`, resolved via the real repository's point-in-time-correct latest-fact resolution for the target `company_id` as of `as_of`.
2. `net_debt` — a `MetricObservation`, `metric_id="NET_DEBT"`.
3. `diluted_shares` — a `MetricObservation`, `metric_id="DILUTED_SHARES_OUTSTANDING"`, required strictly positive.
4. `market_price` — a `PriceObservation` for the target `security_id`, **`adjustment_basis=UNADJUSTED` only** (Round 3's own fixed, documented invariant — every other basis is `INSUFFICIENT_EVIDENCE` by design, not a bug to route around).

**B. Caller-supplied methodology/JUDGMENT assumptions** (`ReverseDCFAssumptions`, never invented by the engine):
`target_variable`, `lower_bound`/`upper_bound` (the solve range — "which growth/margin/terminal-growth range is 'reasonable' is a methodology decision this engine refuses to make"), `discount_rate`, `forecast_years`, the two fixed values for whichever `TargetVariable`s are *not* being solved, and — separately — `model_applicability_assessment: Optional[bool]` (an explicit human assertion of whether a flat-margin revenue-growth reverse-DCF is even the right valuation lens for this company at all).

**C. Genuinely unbuilt inputs the schema already discloses as absent** (§0): `consensus_forecast`/`internal_base_case`/`implied_vs_consensus`/`implied_vs_internal` — all held to `None` by a hard constructor invariant while `consensus_and_internal_status=NOT_YET_ASSESSED`, because no consensus data source or internal forecast ledger exists anywhere in this codebase.

---

## 2. Q2 — Which required inputs are currently producible from real live data?

**None of category A, for any company, anywhere in this codebase, today.** Confirmed directly: no code path anywhere ingests a real 10-Q/10-K/XBRL filing (or any other real source) into a `MetricObservation` with `metric_id` in `{REVENUE, NET_DEBT, DILUTED_SHARES_OUTSTANDING}`. This is not specific to VTGN — it is true of every one of the 50 companies in `docs/OPERATIONAL_V1_LIVE_DISCOVERY_001.md`'s own corpus, and every real company this codebase has ever touched. Real `PriceObservation`s are likewise never populated from a live price feed anywhere — only from hand-built test fixtures (`tests/repricing/fixtures.py`).

Category B (assumptions) is, by design, always caller-suppliable — a human can assert a discount rate and a solve range for any company at any time; this was never blocked.

---

## 3. Q3 — Which are missing?

Exactly the four category-A real facts, for every live company: no producer exists that reads a real, public, PIT-timestamped source and writes a real `MetricObservation`/`PriceObservation`. This is **the same missing capability** `docs/OPERATIONAL_V1_COMPLETION_REVIEW.md` already named as a `POST_V1_ENHANCEMENT` ("real metric-observation extraction for closed-world Change Discovery") and that `docs/OPERATIONAL_V1_LIVE_DISCOVERY_001.md` already confirmed empirically blocks closed-world Change Discovery on real data. **This review's central finding is that the ExpectationsGap live-use failure and the closed-world Discovery live-use failure are not two separate gaps — they are the same root cause observed from two different entry points.**

---

## 4. Q4 — Why was VTGN specifically unable to produce one?

**Two independent, compounding reasons**, both confirmed directly rather than assumed:

1. **No data existed.** No real `MetricObservation` for `REVENUE`/`NET_DEBT`/`DILUTED_SHARES_OUTSTANDING`, and no real `PriceObservation`, was ever ingested for VTGN — the live-run corpus contains only the one text press release, never any price or fundamental-metric feed.
2. **Even with real data, the model itself would very likely be flagged inapplicable.** VTGN is described in its own frozen source document as a "late clinical-stage biopharmaceutical company" with no product revenue mentioned anywhere. A two-stage, flat-margin, revenue-growth/FCF-margin reverse-DCF (`reverse_dcf.py`'s own documented model — "a two-stage reverse DCF... Free cash flow is modeled simply as `revenue * fcf_margin`") is not a methodologically sound valuation lens for a pre-revenue, binary-regulatory-catalyst company; its value is driven by clinical/regulatory probability trees, not steady-state margin economics. The schema's own `model_applicability_assessment=False` → `IdentifiabilityStatus.MODEL_INAPPLICABLE` path exists precisely for this case (§0, already tested) — meaning **a correctly-functioning pipeline, even fully supplied with real data, would likely and honestly return `MODEL_INAPPLICABLE` for VTGN, not a solved implied value.** This is not a defect to fix; it is the architecture correctly refusing to force a wrong model onto the wrong company — and it materially narrows which companies a metric-ingestion producer would actually make useful for expectations analysis (§8).

---

## 5. Q5 — What is the missing capability, primarily?

**Metric ingestion (fundamental facts from real company filings), not analyst-consensus ingestion, not company-guidance extraction, and not a new valuation/inference abstraction.**

- **Not analyst-consensus ingestion**: `ValuationConsensusStatus`'s single-member placeholder state confirms this was never built and is explicitly, separately deferred — filling it in is a *different*, larger undertaking (a real third-party consensus-estimate data source) than what `ReverseDCFEngine` itself needs to run at all. `ExpectationsGap` already tolerates its total absence.
- **Not company-guidance extraction**: no such concept exists anywhere; and even if it did, `ReverseDCFEngine` does not consume "guidance" as an input category — it consumes point-in-time fundamental facts (revenue, net debt, share count) and a market price, which guidance figures are not.
- **Not historical expectation tracking**: `ExpectationsGap` is already a permanent, append-only, point-in-time record — "historical tracking" already exists structurally the moment real gaps start being recorded; nothing new is needed for that.
- **Not valuation/implied-expectations inference**: `ReverseDCFEngine` already *is* that inference engine, real, deterministic, and extensively tested.
- **It is metric ingestion**: a real producer that reads real, public, primary-source filings (or a structured feed derived from them) and writes real `MetricObservation`s for a small, closed set of `metric_id`s, plus a real producer that reads a public price feed and writes real `PriceObservation`s.

---

## 6. Q6 — What public/PIT-valid data sources could fill the gap, without fabricating expectations?

- **SEC's XBRL structured-data APIs** (`data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json` or the narrower `companyconcept` endpoint per concept) — every 10-Q/10-K filer tags its primary financial statements with standardized US-GAAP XBRL concepts (e.g. `Revenues` or `RevenueFromContractWithCustomerExcludingAssessedTax` for revenue; `EntityCommonStockSharesOutstanding` or `WeightedAverageNumberOfDilutedSharesOutstanding` for share count). Each fact carries its own `start`/`end` period, `val`, `form`, `filed` date, and `accn` (accession number) — real, structured, machine-readable, already timestamped provenance, directly mappable onto `MetricObservation.source_id`/`effective_at`/`publicly_available_at` without inventing any new PIT convention. This is the same primary-source discipline (SEC EDGAR, "Accepted"/filing timestamps as `publicly_available_at`) already established and used throughout `docs/OPEN_WORLD_DISCOVERY_REAL_CORPUS_DESIGN.md` and this session's own live corpus work.
- **`net_debt` is not a single reported XBRL line item** for most filers — it is a real, disclosed derived quantity (total debt minus cash and equivalents), typically requiring 2-3 separate XBRL facts (e.g. `LongTermDebtNoncurrent`, `DebtCurrent`/`ShortTermBorrowings`, `CashAndCashEquivalentsAtCarryingValue`) combined by a small, deterministic, disclosed formula — not a new methodology invention, but a genuine, disclosed complexity point worth naming explicitly rather than glossing over.
- **A real price feed** for `market_price` — any of several free/public sources provide daily unadjusted close prices; this repository does not currently integrate with any of them. This is the more tractable of the two gaps (a single scalar per security per day, no XBRL-tag-mapping ambiguity), and this codebase already has the exact target schema (`PriceObservation`, `UNADJUSTED` basis) ready to receive it.
- **Analyst consensus / guidance data sources are explicitly out of scope for closing *this* gap** — `ReverseDCFEngine` does not need them to run at all; they would only ever populate the already-separately-deferred `consensus_and_internal_status`/`consensus_forecast` fields, a distinct, larger, and more expensive data-licensing question this review does not need to solve to unblock `ExpectationsGap` production itself.

No consensus number, guidance figure, or market expectation is ever invented by any of the above — every one is a real, disclosed, primary-source fact or a small, disclosed, deterministic combination of primary-source facts.

---

## 7. Q7 — Smallest producer needed for V1

**Two small, thin, deterministic producer functions — no new schema, no new repository type, no new domain, no optimizer:**

1. `metric_observations_from_xbrl_facts(cik, metric_id_map, ...) -> tuple[MetricObservation, ...]` — fetches a company's real SEC XBRL company-facts, maps a small, explicit, caller-configured set of US-GAAP concept names onto this codebase's own `metric_id`s (`REVENUE`, `DILUTED_SHARES_OUTSTANDING`, and the disclosed net-debt combination), and constructs real `MetricObservation`s with `source_id` set to the real filing's `document_version_id` (reusing the exact SEC-filing-to-`SourceDocument` ingestion convention already established this session) and `publicly_available_at` set to that filing's own real "Accepted"/filed timestamp — never the XBRL period-end date, which is a `effective_at` concept, not a knowability concept (the same `effective_at` vs. `publicly_available_at` distinction `MetricObservation`'s own schema already enforces).
2. `price_observations_from_feed(security_id, ...) -> tuple[PriceObservation, ...]` — fetches real, `UNADJUSTED` daily closes from one real, named, public source, constructing real `PriceObservation`s with the feed's own real availability timestamp.

Both write into the **already-real, unmodified** `InMemoryMetricObservationRepository`/`InMemoryPriceObservationRepository` (or their `Jsonl*` equivalents). `ReverseDCFEngine` itself needs **zero changes** — it already consumes exactly these two repository types.

---

## 8. Q8 — Can we produce useful `ExpectationsGap` records for some companies before supporting every expectation type?

**Yes, and this should be stated as a real, near-term-tractable scope, not an eventual aspiration.** Given §4's finding, the producer in §7 is genuinely useful **only** for companies where a revenue-growth/FCF-margin reverse-DCF is a defensible model in the first place: mature, revenue-generating, single-or-simple-segment operating companies with clean, standard XBRL tagging (the mechanically-selected corpus in `docs/OPERATIONAL_V1_LIVE_DISCOVERY_001.md` already contains several plausible candidates — e.g. `KBH`, `CBRL`, `SMG`, `GBX`, `HTLD`). It is **not** useful, and should not be forced to be useful, for pre-revenue biotechs (`VTGN`, `BLSM`, `HCWB`, `TNXP`), SPACs/shells (`RIBBR`, `LPBBU`, `FJDIR`), or companies with genuinely non-standard capital structures. Building the metric-ingestion producer does not require solving every company type at once — it requires an honest `model_applicability_assessment=False` for the types it does not fit, exactly as the schema already anticipates.

---

## 9. Q9 — What cases must remain `UNKNOWN`/unavailable rather than forcing a gap?

- Any company/period where the real XBRL facts genuinely disagree (independent, conflicting values) or are simply absent — `GapStatus.CONFLICTING_EVIDENCE`/`INSUFFICIENT_EVIDENCE`, already real, tested, non-fabricated outcomes; the new producer must feed the same repositories the same way every other real producer does and let `ReverseDCFEngine`'s own existing resolution logic make this call, never pre-filter or paper over a conflict itself.
- Any pre-revenue, binary-catalyst, or otherwise structurally-mismatched company (§4/§8) — `model_applicability_assessment=False` → `MODEL_INAPPLICABLE`, never forced to `SOLVED`.
- Any price observation not on an `UNADJUSTED` basis — already, correctly, `INSUFFICIENT_EVIDENCE` by Round 3's own fixed invariant; the new price producer must honestly tag whatever basis the real feed actually provides, never assert `UNADJUSTED` without verifying it.
- Analyst consensus, guidance, and "internal base case" figures — remain `None`/`NOT_YET_ASSESSED` exactly as today; this review's proposed producer does not touch, and does not need to touch, that separately-deferred concern.

---

## 10. Q10 — What tests/real corpus would prove the producer works?

- **Unit tests** for the XBRL-concept-mapping function against real, frozen SEC XBRL API responses (saved fixtures, mirroring this session's own "freeze the real acquisition, never re-fetch live during tests" discipline) for a small, deliberately diverse set: one clean mature industrial (e.g. `KBH` or `GBX`), one with a genuinely conflicting or missing tag (to exercise `INSUFFICIENT_EVIDENCE`/`CONFLICTING_EVIDENCE` for real), and one pre-revenue biotech (to exercise the `MODEL_INAPPLICABLE` path end-to-end on real, not synthetic, data for the first time).
- **An integration test** running the real, unmodified `ReverseDCFEngine.evaluate()` against the real `MetricObservation`/`PriceObservation`s the new producer wrote for one real company, confirming a genuine `SOLVED` (or honestly non-`SOLVED`) outcome end-to-end — the first time this already-tested engine has ever been exercised on non-fixture data.
- **A small real corpus** (3-5 companies drawn from an already-frozen, mechanically-selected universe — e.g. reusing `docs/OPERATIONAL_V1_LIVE_DISCOVERY_001.md`'s own 50-company sample rather than hand-picking new "interesting" names) with real XBRL facts and real prices fetched and frozen, exactly mirroring the real-corpus discipline already established for `docs/OPEN_WORLD_DISCOVERY_REAL_CORPUS_DESIGN.md`.

---

## 11. Summary answers (required end-of-document form)

- **Exact root cause:** no producer anywhere in this codebase ever writes a real `MetricObservation` (`REVENUE`/`NET_DEBT`/`DILUTED_SHARES_OUTSTANDING`) or a real `UNADJUSTED` `PriceObservation` for any live company. `ReverseDCFEngine` (the actual `ExpectationsGap` producer) is complete, real, deterministic, and already extensively tested — it has simply never been given real data to run on. This is the identical root cause already named, from a different angle, as closed-world Change Discovery's own `POST_V1_ENHANCEMENT` gap.
- **Existing usable inputs:** the full schema (`ExpectationsGap`, `MetricObservation`, `PriceObservation`), the full solver (`ReverseDCFEngine`), the full identifiability/applicability gate, and every downstream consumer's already-built tolerance for a missing or inapplicable gap. None of this needs to change.
- **Missing inputs:** real `MetricObservation`s for three specific `metric_id`s, sourced from real filings; a real `UNADJUSTED` `PriceObservation` feed. Nothing else is missing to make `ReverseDCFEngine` run for real.
- **Proposed minimal producer/API:** two small, deterministic functions — `metric_observations_from_xbrl_facts()` and `price_observations_from_feed()` (§7) — writing into the already-real repositories. No new domain, no new top-level package strictly required (a natural home is a new module inside `point_in_time` or a small new `market_data`-scoped module reusing `point_in_time`'s own conventions — an implementation-slice decision for later, not decided here).
- **Required external/public data sources:** SEC's XBRL company-facts/company-concept API (free, public, already-timestamped, no license needed) for fundamentals; any one real, named, public daily-close price feed for `UNADJUSTED` prices.
- **PIT semantics:** `publicly_available_at` must be the real filing's own "Accepted"/filed timestamp (never the XBRL period-end date, which is `effective_at`), reusing this session's own already-established SEC-filing PIT convention exactly; the price feed's own real availability timestamp for `PriceObservation`. No new PIT primitive is needed — `MetricObservation`/`PriceObservation` already carry the correct fields.
- **Cases it can and cannot support:** can support mature, revenue-generating, cleanly-XBRL-tagged operating companies. Cannot, and must not be forced to, support pre-revenue/binary-catalyst companies (correctly routed to `MODEL_INAPPLICABLE`), companies with conflicting or missing real data (correctly routed to `CONFLICTING_EVIDENCE`/`INSUFFICIENT_EVIDENCE`), or analyst-consensus/guidance-dependent analysis (a separately-deferred, larger concern this producer does not touch).
- **Smallest implementation slice:** the two producer functions in §7, plus their focused unit tests and one real integration test (§10) proving `ReverseDCFEngine` runs end-to-end on real, non-fixture data for at least one real company for the first time. `ExpectationsGap`, `ReverseDCFEngine`, `ReverseDCFAssumptions`, and every downstream consumer remain **completely unmodified**.
- **Whether any methodology change is required:** **No.** No field, invariant, enum, or model was found that the current architecture cannot represent. The `model_applicability_assessment`/`MODEL_INAPPLICABLE` mechanism this review leans on for VTGN-type cases already exists and is already tested — this review does not invent it. `methodology_v2.4` is unaffected.
- **Whether this is now the highest-value next engineering task:** **A strong candidate, on two grounds this review can state plainly without redesigning anything:** (1) it closes a concretely-demonstrated live-use failure (`docs/OPERATIONAL_V1_LIVE_RUN_001_VTGN.md`), not a theoretical one; (2) because the root cause is identical to closed-world Change Discovery's own already-named gap, building it would very likely unblock *both* Expectations Analysis *and* closed-world Change Discovery simultaneously — the two independently-highest-value remaining `POST_V1_ENHANCEMENT` items this codebase has, from one piece of engineering work. This review recommends it as the next candidate for a dedicated design task, but does not itself authorize starting one.

---

## 12. Confirmation

No production code, test, methodology, or `ExpectationsGap`/`ReverseDCFEngine` schema was modified during this review. No new field, enum member, or invariant was found necessary anywhere in the existing architecture. This document is the entire output of this task.
