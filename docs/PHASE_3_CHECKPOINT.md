# Phase 3 Checkpoint Report — Deterministic Repricing

**Status: round 7 correction applied, ready for review.** Round 1 (built per the round-5 design decisions) shipped 227/227 green tests; round 6 fixed six correctness gaps; round 7 (this update) fixes one more. Full suite: 242/242 passing (192 frozen Phase 0.5/1/2 + 50 Phase 3 tests). `docs/ENGINE_SPEC.md` and all Phase 1/2 files are untouched.

## 1. Implementation completed

New package `src/investment_engine/repricing/`, built entirely on top of the frozen Phase 1 foundation. Entirely decoupled from `investment_engine.change_discovery` (Phase 2) — neither module imports the other; correlation is via an opaque `event_reference_id` string only (round-5 decision 10).

- **`enums.py`** — `RepricingClassification` (`UNPRICED`/`PARTIAL`/`HEAVY`/`EXTREME`/`UNKNOWN`, §22, literal), `PriceAdjustmentBasis` (`SPLIT_AND_DIVIDEND_ADJUSTED`/`SPLIT_ADJUSTED_ONLY`/`UNADJUSTED`/`UNKNOWN`), `RepricingBlockingReason` (fixed, closed vocabulary — decision 8; renamed/expanded in round 6, see below), `ValuationConsensusStatus` (`NOT_YET_ASSESSED`), `RerateHorizon` (`SIX_MONTHS`/`ONE_YEAR`/`THREE_YEARS`/`FIVE_YEARS` — decision 3).
- **`errors.py`** — `RepricingClassificationContractError`, mirrors Phase 2's `MaterialityRuleContractError`.
- **`trading_calendar.py`** *(new, round 6)* — `TradingCalendar` (ABC) and `ExplicitTradingCalendar`: an explicit, caller-supplied source of truth for which dates are trading sessions and when each session closes. Never inferred from any security's own price series.
- **`prices.py`** — `PriceObservation` (a new entity, not a reuse of `MetricObservation`: keyed by `security_id` + `trading_date`, not `(metric_id, company_id, ...)`, since a company's share classes can have different prices on the same day; every observation declares `adjustment_basis`), `PriceObservationRepository`/`InMemoryPriceObservationRepository` — same temporal machinery, evidence-anchor validation, and independent-claim/supersession semantics as `MetricObservationRepository`, reused via direct calls to Phase 1's `temporal.py`/`documents.py` (no Phase 1 file modified).
- **`classification.py`** — `RepricingClassificationInputs`, `RepricingClassificationFn` — the "framework measures, caller supplies the threshold" pattern (decision 1).
- **`event_repricing.py`** — `EventRepricing` (§22 schema, including the valuation/consensus fields per decision 2). Round 6 added `one_day_blocking_reason`/`five_day_blocking_reason` fields.
- **`long_term_rerating.py`** — `HorizonReturn` (one per §23 window; round 6 added its own `sector`/`sector_benchmark_security_id` fields — see issue 5 below), `LongTermRerating` (validates it always carries exactly the 4 `RerateHorizon` members, in order), `LongTermReratingRepository`/`InMemoryLongTermReratingRepository`.
- **`repricing_engine.py`** — `RepricingEngine` with two independent entry points:
  - `evaluate_event_repricing()` (§22): data-health gate → resolve event session via the explicit `TradingCalendar` (the first session whose close is at or after `event_time`, or a caller-supplied `event_session_override`) → resolve prior close (calendar session immediately before) → **event/prior basis-compatibility check (round 7)** → compute `event_day_return = event_close/prior_close - 1`, `1d_return`/`5d_return` at the EXACT calendar offset relative to `event_close`, each **basis-checked against the event close (round 7)** (decision 5, literal) → market/sector excess returns, basis-compatibility-checked against the benchmark (round 6, issue 4) → sector resolved point-in-time at the event session date (decision 7) → caller's classification rule (validated) → store.
  - `evaluate_long_term_rerating()` (§23): same data-health gate → resolve "current" session via a tolerance-bounded calendar walk (round 6, issue 3) → for each of 6m/1y/3y/5y (decision 3), resolve via the same tolerance-bounded walk from the calendar-arithmetic cutoff → **current/horizon basis-compatibility check (round 7)** → price return + market/sector excess per horizon, with sector re-resolved AT EACH HORIZON's own date (round 6, issue 5).
  - Every price group (a security+date, possibly multiple independent claims) is resolved through one shared gate: value-conflict check → adjustment-basis-consistency check → adjustment-basis-suitability check (decision 6) → deterministic representative selection by `observation_id` (never insertion order, never a source-quality ranking — mirrors Phase 2's `_sorted_by_observation_id`, reimplemented locally to keep the modules decoupled). As of round 7, EVERY pair of security-price points compared within a single return (event/prior, event/1d, event/5d, current/horizon) — not just security-vs-benchmark — additionally requires matching `adjustment_basis` before the comparison is made.
- **`__init__.py`** — public API surface, now exporting `TradingCalendar`/`ExplicitTradingCalendar`.

## 2. Round-5 decisions as implemented

| # | Decision | Where |
|---|---|---|
| 1 | Caller-supplied classification rule; `UNKNOWN` if absent; every result validated | `RepricingEngine._classify()`, `RepricingClassificationContractError` |
| 2 | §22 valuation/consensus fields present, `Optional[float] = None`, paired with `ValuationConsensusStatus.NOT_YET_ASSESSED` | `EventRepricing` (validated in `__post_init__`) |
| 3 | All four §23 horizons | `RerateHorizon`, `LongTermRerating.horizons` |
| 4 | Event-session timing defined and documented | See round-6 corrections below — now calendar- and close-time-based |
| 5 | Exact return formulas | `event_day_return = event_close/prior_close - 1`; `1d`/`5d` relative to `event_close`, implemented literally |
| 6 | Adjustment basis declared; unknown/unadjusted blocks normal output | `PriceObservation.adjustment_basis` (required), `_resolve_day_price()` |
| 7 | Sector resolved at event-time point-in-time; never today's sector, never silently substituted | `RepricingEngine._resolve_sector()`; extended in round 6 to be called per-horizon for §23 |
| 8 | Explicit benchmark security_ids; fixed blocking-reason enum | `market_benchmark_security_id`/`sector_benchmark_security_id` fields; `RepricingBlockingReason` (revised in round 6) |
| 9 | Point-in-time correctness everywhere; equal-timestamp ties raise | All price/universe reads go through `research_as_of(as_of)`; `AmbiguousRevisionError` never caught |
| 10 | Opaque event reference; no shared Event subsystem | `EventRepricing.event_reference_id: Optional[str]`; no `Event` entity introduced |

## 3. Round-6 corrections (this update)

An independent review of the round-1 implementation found six defects:

1. **Session identity was inferred solely from whatever dates happened to have a price observation.** `_session_offset` indexed into the sorted list of a security's OWN available price dates — a data gap in that one series would silently change what "1 session later" or "5 sessions later" meant, since the algorithm would skip right over the gap without noticing.
   - **Fix:** added `trading_calendar.py` — `TradingCalendar`/`ExplicitTradingCalendar`, an explicit, caller-supplied list of session dates, entirely independent of any security's own price history. `RepricingEngine` now requires a `trading_calendar` at construction (no default — which dates count as sessions is a methodology decision this engine refuses to invent). Event/prior/1d/5d session resolution now goes through the calendar; a missing intermediate session is never silently bridged — if the calendar's exact +1/+5 session has no price, that specific field is `None` with an explicit reason (see issue 6).
2. **An after-hours event could resolve to a close that predates it.** The old date-only resolution treated any event whose CALENDAR DATE matched a trading day as using that day's own close, even if the event happened after that day's market close.
   - **Fix:** `TradingCalendar.session_close_at()` gives each session a real close instant; `first_session_at_or_after()` finds the first session whose close is AT OR AFTER the event's exact timestamp — an after-hours event now correctly rolls to the NEXT session. A caller can also pass `event_session_override` to supply the event session directly.
3. **A long-term horizon could be satisfied by an arbitrarily stale price.** The old "nearest available price at or before the target" search had no bound — a security that stopped trading for a year could still "satisfy" a 6-month lookback with a year-old price.
   - **Fix:** added `_resolve_price_within_tolerance()` and a required `long_term_horizon_tolerance_sessions` constructor parameter (no invented default). The engine walks the calendar backward from the target session by at most that many sessions; exceeding the tolerance (or finding no price at all within it) reports `INSUFFICIENT_PRICE_HISTORY`. The same bounded walk now also resolves the "current" reference price for §23, for the identical reason.
4. **Excess returns did not check that the security and benchmark shared the same adjustment basis.** A dividend-adjusted security return diffed against a price-only-adjusted benchmark return silently produced a distorted "excess" figure, even though each individual return was itself internally "suitable".
   - **Fix:** `_excess_return()` now takes the security's own resolved `adjustment_basis` and requires both benchmark observations (later/earlier) to match it exactly; a mismatch reports `RepricingBlockingReason.INCOMPATIBLE_ADJUSTMENT_BASIS` instead of a numerically-present-but-invalid excess return.
5. **Long-term sector-excess used one sector for every horizon.** Sector was resolved once at the "current" date and reused for all four horizons, even though a company's sector classification could have been different 5 years ago than it is today.
   - **Fix:** `HorizonReturn` now carries its own `sector`/`sector_benchmark_security_id` fields, resolved at THAT horizon's own `resolved_date` — not at "current". The top-level `LongTermRerating.sector`/`sector_benchmark_security_id` fields remain, now explicitly documented as "sector as of the current reference date" (general context), distinct from each horizon's own point-in-time sector.
6. **1d/5d and benchmark unavailability had no recorded reason.** A missing 1-day or 5-day price simply left the field `None` with nothing explaining why.
   - **Fix:** added `EventRepricing.one_day_blocking_reason`/`five_day_blocking_reason`, populated with the same `RepricingBlockingReason` vocabulary used elsewhere.

**Enum vocabulary change:** `RepricingBlockingReason.NO_EVENT_SESSION_PRICE`, `NO_PRIOR_CLOSE`, and `NO_BENCHMARK_PRICE` were retired in favor of two orthogonal reasons: `NO_TRADING_SESSION_AVAILABLE` (the calendar itself could not resolve an applicable session — e.g. past either end of the known calendar) and `NO_PRICE_FOR_SESSION` (a session WAS resolved but no usable price observation exists there). Which field the reason is attached to (`blocking_reason` vs. `one_day_blocking_reason` vs. `market_excess_blocking_reason`, etc.) already tells you *where*; the reason itself now tells you *what kind* of gap it is, uniformly across every price point. Also added `INCOMPATIBLE_ADJUSTMENT_BASIS` (issue 4).

## 4. Round-7 correction (this update)

Round 6 fixed basis-compatibility between a security and its BENCHMARK (issue 4), but a further review found the same defect between two price points of the SECURITY ITSELF:

1. **A security's own price pairs were never checked against each other for adjustment-basis compatibility.** `event_day_return`, `1d_return`, `5d_return`, and a long-term `price_return` are each a ratio of two of the security's OWN closes — event/prior, event/+1-session, event/+5-session, and current/horizon respectively. None of these pairs was checked for matching `PriceAdjustmentBasis` before round 7, even though each individual price was already validated as internally "suitable" (round-5 decision 6) and (for benchmarks) cross-checked against the OTHER series (round-6 issue 4). A security whose event-day close came from a dividend-adjusted feed and whose prior close came from a price-only-adjusted feed would silently produce a distorted return.
   - **Fix:** every one of the four pairs is now explicitly checked:
     - **event ↔ prior**: checked immediately after both resolve successfully, before `event_day_return` is computed. A mismatch is treated as fatal to the whole evaluation — the same way a missing prior price already was — since `event_day_return` underlies everything downstream (1d/5d are expressed relative to `event_close`; excess returns are expressed relative to `event_day_return`). `blocking_reason = INCOMPATIBLE_ADJUSTMENT_BASIS`, `event_day_return`/`event_close`/`prior_close` all stay `None`.
     - **event ↔ +1 session** and **event ↔ +5 session**: each checked independently against the event close's own basis. A mismatch is non-fatal to the rest of the record (mirroring how a missing 1d/5d price already was) — only that field's own `one_day_return`/`five_day_return` and `one_day_blocking_reason`/`five_day_blocking_reason` are affected.
     - **current ↔ each horizon**: checked independently per `HorizonReturn`, before `price_return` is computed. A mismatch blocks only that one horizon (`price_return = None`, `blocking_reason = INCOMPATIBLE_ADJUSTMENT_BASIS`); other horizons compute normally if their own basis matches "current".
   - The existing security-vs-benchmark check (round 6, issue 4) is unchanged and still applies on top of these — an excess return requires BOTH the security's own pair to be basis-consistent AND the benchmark's resolved basis to match the security's.

## 5. Tests and results

50 tests in `tests/repricing/` (35 from round 1, 10 from round 6, 5 new for round 7), plus the full pre-existing suite, all green:

```
Ran 242 tests in 0.210s — OK
```

(192 pre-existing Phase 0.5/1/2 tests untouched and passing, + 50 Phase 3 tests.)

No existing test's expectations changed this round — round 7 is additive only (a new gate that only activates on a genuine basis mismatch; no prior test constructed one).

| Area | Test file |
|---|---|
| Event-session timing (exact day, weekend, after-hours, explicit override, no-session-at-all) + exact return-window arithmetic | `test_event_session_and_returns.py` |
| Point-in-time leakage (future price/benchmark/sector never used) | `test_point_in_time_leakage.py` |
| Missing data, conflicting independent price claims, corroboration vs. conflict | `test_missing_and_conflicting_data.py` |
| Equal-timestamp revision ties raise `AmbiguousRevisionError` | `test_missing_and_conflicting_data.py::AmbiguousRevisionPropagationTests` |
| Price-adjustment basis (unsuitable, unknown, inconsistent-within-group); security/benchmark basis compatibility *(round 6)*; event/prior, event/1d, event/5d basis compatibility *(round 7)* | `test_adjustment_basis.py` |
| Market/sector excess returns; sector point-in-time; missing/unconfigured benchmark never substituted | `test_benchmarks_and_sector.py` |
| All four §23 horizons; insufficient history; nearest-available-price resolution; stale-price tolerance *(round 6)*; per-horizon sector resolution *(round 6)*; current/horizon basis compatibility *(round 7)* | `test_long_term_rerating.py` |
| Classification-rule contract (absent → `UNKNOWN`; invalid return rejected; valid rule honored) | `test_classification_contract.py` |
| Insertion-order independence (event repricing and long-term rerating) | `test_insertion_order_independence.py` |
| §22 valuation/consensus fields present, `None`, explicit status; invariant enforcement | `test_valuation_consensus_fields.py` |
| Data-health gate (both entry points) | `test_data_health_gate.py` |
| *(bonus)* Explicit blocking reasons for missing 1d/5d and calendar-edge cases *(round 6)* | `test_event_session_and_returns.py::ReturnArithmeticEdgeCaseTests` |

## 6. Design/methodology decisions still open (documented, not silently resolved)

1. **Intraday timing beyond a single session-close instant is not modeled.** The calendar knows each session's close time, which correctly resolves before/after-close ordering (round-6 fix 2), but `PriceObservation` still carries only a `trading_date` — there is no intraday price path (open, high, low, volume-weighted, etc.) and no way to ask "what was the price 2 hours after the event" within the same session.
2. **Long-term rerating excess returns are an approved-methodology extension, not explicitly requested by §23's literal text.** §23 asks for the horizons themselves; computing market/sector excess per horizon reuses the already-approved excess-return computation (decision 8) rather than inventing anything new, but is a scope choice made during implementation, not a line item in the round-5 decisions. Flagging it for visibility.
3. **§23's qualitative synthesis is out of scope.** "Alongside: historical valuation, estimate revisions, fundamental growth, major thesis changes" (§23) is not attempted — it requires Phase 4's valuation/estimates subsystem and/or human judgment, not a deterministic calculation.
4. **No batch/multi-security scanner.** `evaluate_event_repricing()`/`evaluate_long_term_rerating()` are single-security calls, matching Phase 2's "smallest coherent unit" precedent.
5. **Corporate actions are not consulted directly.** Phase 3 works entirely from caller-supplied `security_id`s and does not resolve tickers or query `CorporateActionRepository` — point-in-time correctness for corporate actions is preserved by construction (nothing "looks up current," per decision 9) rather than by any explicit corporate-action-aware logic in this module.
6. **`_excess_return`'s benchmark price is still required on the EXACT same two dates as the security's**, not the benchmark's own independently-nearest session. If a benchmark has no observation on one of those exact dates, that excess return is `NO_PRICE_FOR_SESSION` rather than falling back to the benchmark's nearest session — a conservative choice (never compare mismatched windows), not explicitly specified by the round-5 decisions.
7. **The tolerance-bounded walk (round 6, issue 3) stops at the first session with ANY price data, even if that price is itself unusable** (conflicting claims or a bad adjustment basis) — mirroring Phase 2's "stop at first exclusion" rule rather than skipping past a bad price to an older good one. This means a single corrupted price observation partway through the tolerance window can produce a specific-reason failure (e.g. `CONFLICTING_PRICE_OBSERVATIONS`) instead of `INSUFFICIENT_PRICE_HISTORY`, even though a usable price might exist a few sessions further back within the same tolerance budget.
8. **A 1d/5d or single-horizon basis mismatch (round 7) is treated as non-fatal to the rest of the record**, while an event/prior or a benchmark mismatch is fatal to the dimension it feeds. This asymmetry is intentional (1d/5d/each-horizon are independent, supplementary fields; event_day_return and each horizon's price_return are each other's own foundation) but is a design choice worth surfacing rather than assuming obvious.

## 6. Known limitations

- `PriceObservation` is FACT-only — there is no `DERIVED` price (e.g. a computed VWAP), mirroring Phase 2's FACT-only baselining decision for metrics.
- `ExplicitTradingCalendar` applies one uniform `session_close_time` to every session — no per-exchange or daylight-saving-aware close time.
- `long_term_horizon_tolerance_sessions` is a single global tolerance applied uniformly to the "current" reference price and all four horizons; a caller cannot configure a tighter tolerance for 6m than for 5y (arguably reasonable given more staleness is tolerable further back, but not currently expressible).
- Test fixtures (`tests/repricing/fixtures.py`) default to a wide Monday-Friday `ExplicitTradingCalendar` spanning 2015-2035 with no holiday calendar — a defensible test-only simplification, never used by the production `RepricingEngine` itself, which always requires an explicit calendar from its caller.

## 7. Deviations from ENGINE_SPEC.md

None identified — no §22/§23 requirement was reinterpreted, simplified, or dropped without being flagged in section 6 above.

## Recommendation for next phase

Phase 1 (156 tests) and Phase 2 (36 tests) remain untouched and frozen; Phase 3 changes across all three rounds are additive/corrective only, scoped to `src/investment_engine/repricing/` and its tests. Before Phase 4 (Reverse Expectations, §24-25): (a) Phase 4 is expected to populate the `pre_event_valuation`/`post_event_valuation`/`pre_event_consensus`/`post_event_consensus` fields this phase left at `NOT_YET_ASSESSED` — its design should account for how it transitions `ValuationConsensusStatus`; (b) Phase 4 (or an earlier infrastructure task) will need to supply a real `TradingCalendar` implementation backed by an actual market-calendar data source, since Phase 3 only provides the `ExplicitTradingCalendar` primitive and a test-only weekday approximation.

**Not beginning Phase 4** — stopping here for review, per instructions.
