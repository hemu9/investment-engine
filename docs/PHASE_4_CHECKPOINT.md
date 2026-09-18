# Phase 4 Checkpoint Report — Deterministic Reverse Expectations

**Status: round 3 correction applied, ready for review.** Round 1 shipped 272/272 green tests; round 2 fixed two further correctness gaps (basis-conflict handling, invalid numeric inputs). An independent review of round 2 found one further, more fundamental correctness bug — Phase 4 was reusing Phase 3's return-oriented price-adjustment-basis rule for an absolute-price-level comparison, which was both economically inconsistent and a point-in-time leakage risk. This document reflects the round-3 correction. Full suite: **299/299 passing** (242 frozen Phase 0.5/1/2/3 + 57 Phase 4 tests). `docs/ENGINE_SPEC.md` and all Phase 1–3 files are untouched.

**Baseline note (unchanged since round 1):** no `phase-3-complete` git tag exists (only `phase-2-complete`, pointing at commit `1952300`) — HEAD is still `5a2e223 "phase 3 completed"`, confirmed at 242/242 both at round-1 kickoff and again just before this round's changes. Phase 4 continues to build on that commit; no tag has been created unilaterally.

## 1. Design decisions (resolved, per the kickoff instruction to "resolve and document" rather than propose-and-wait)

### 1.1 Smallest coherent first slice

A deterministic **reverse DCF that solves for exactly one target variable per evaluation** — `REVENUE_GROWTH`, `FCF_MARGIN`, or `TERMINAL_GROWTH` — via bisection, holding everything else fixed at caller-supplied assumptions. §24 lists eight possible reverse methods (reverse DCF, reverse revenue growth, reverse terminal margin, reverse TAM penetration, reverse capacity utilization, reverse clinical probability, reverse subscriber/ARPU, reverse commodity-price); only the first is built. `ExpectationsGap.other_implied_variables` is reserved (always `{}`) for the others.

Solving for *multiple* variables simultaneously (e.g. jointly backing out growth AND margin) is an ill-posed inverse problem without additional constraints (infinitely many growth/margin pairs can justify one price) — explicitly out of scope, not attempted.

### 1.2 The numerical model, inputs, units, bounds

Two-stage DCF, flat FCF margin (no separate capex/D&A/working-capital detail):

```
revenue_t = base_revenue * (1 + revenue_growth) ** t     for t = 1..N
fcf_t     = revenue_t * fcf_margin
PV(FCF)   = sum_{t=1}^{N} fcf_t / (1 + discount_rate) ** t
terminal  = fcf_N * (1 + terminal_growth) / (discount_rate - terminal_growth)
PV(term)  = terminal / (1 + discount_rate) ** N
equity    = PV(FCF) + PV(term) - net_debt
implied_price_per_share = equity / diluted_shares
```

| Input | Units | Source | Required |
|---|---|---|---|
| `base_revenue` | currency, most recent annual | Phase 1 `MetricObservationRepository` (FACT only), metric_id caller-configurable (default `"REVENUE"`), or `revenue_override` | yes |
| `net_debt` | currency | same pattern, default metric_id `"NET_DEBT"`, or `net_debt_override` | yes |
| `diluted_shares` | share count | same pattern, default metric_id `"DILUTED_SHARES_OUTSTANDING"`, or `diluted_shares_override` | yes |
| `market_price` | currency per share | Phase 3 `PriceObservationRepository` (latest available, **UNADJUSTED basis only** — round-3 correction, see §1.9), or `market_price_override` | yes |
| `discount_rate`, `forecast_years`, `fixed_revenue_growth`, `fixed_fcf_margin`, `fixed_terminal_growth` | decimal / int | caller-supplied assumption, no default | yes |
| `lower_bound`/`upper_bound` (of the target variable) | decimal, same units as the target | caller-supplied, **no invented default** — which range is "reasonable" is a methodology decision this engine refuses to make | yes |
| `solver_tolerance`, `max_iterations`, `monotonicity_check_points` | engineering (not methodology) | defaulted (`1e-6`, `200`, `7`) since these are numerical-precision knobs, not investment judgment | no |
| `sensitivity_perturbations` | `{assumption_name: (alt_values,)}` | caller-supplied; empty by default (no invented perturbations) | no |

Currency-unit consistency across revenue/net_debt/market_price/shares is the caller's responsibility — Phase 4 performs no currency conversion.

### 1.3 Solver behavior and edge-case handling

- **Missing data** → `GapStatus.INSUFFICIENT_EVIDENCE`, no solve attempted; whatever inputs *were* resolved are still recorded as partial evidence.
- **Conflicting data** (two independent FACT claims disagree for the same metric/period, or two independent price claims disagree for the same trading date) → `GapStatus.CONFLICTING_EVIDENCE`, no solve attempted.
- **Infeasible assumptions**: `discount_rate` must exceed every reachable terminal-growth value. Since this depends only on the assumptions themselves (never on resolved data), it is validated *eagerly* at `ReverseDCFAssumptions` construction and raises `ReverseDCFConfigurationError` — a programming-contract error, not a stored gap. The one place a data-independent infeasibility check activates in `GapStatus` form is a *sensitivity perturbation* that pushes `discount_rate` down to/through `terminal_growth` — reported per-perturbation as `INFEASIBLE_ASSUMPTIONS`, never crashing the base evaluation.
- **No solution in bounds**: if the valuation function doesn't bracket the market price anywhere in `[lower_bound, upper_bound]`, reports `NO_SOLUTION_BELOW_LOWER_BOUND` or `NO_SOLUTION_ABOVE_UPPER_BOUND` (direction-aware, since the function may be increasing or decreasing in the target variable depending on sign of the fixed FCF margin).
- **Non-convergence**: `max_iterations` exhausted without meeting `solver_tolerance`, or the valuation function is constant across the bounds (can't bracket at all) → `NON_CONVERGENT`.
- **Multiple solutions**: this model is analytically monotonic in each of its three target variables (holding the others fixed, given positive `base_revenue` and non-degenerate `discount_rate`), so true multiple roots should not arise — but a cheap empirical monotonicity spot-check (`monotonicity_check_points` samples across the bound) is kept as defense-in-depth rather than trusting the analytic argument silently. A violation reports `AMBIGUOUS_SOLUTION` and is never bisected. Verified directly with an artificial non-monotonic function in `test_solver_edge_cases.py` (the real DCF model can't naturally trigger this given positive inputs, so the safety net is tested in isolation).
- **Sensitivity ranges**: only ever computed for assumption names the caller explicitly names in `sensitivity_perturbations`, to alternate values the caller explicitly supplies — never invented. Each perturbation is an independent re-solve; a perturbation the caller can't have known would break feasibility is reported as its own `SensitivityPoint(resulting_status=INFEASIBLE_ASSUMPTIONS)`, not a crash.
- **Uncertainty**: represented by `SolverDiagnostics` (`converged`, `iterations_used`, `final_residual`, `bracket_lower`/`bracket_upper`, `notes`) — a typed, quantitative record of *how* the solve behaved, distinct from `gap_status` (the coarse categorical outcome §25 calls `gap_status`).

### 1.4 ExpectationsGap schema and point-in-time semantics

All of §25's literal fields are present (`company_id`, `as_of_time`, `market_price`, `implied_revenue_growth`, `implied_margin`, `implied_terminal_growth`, `other_implied_variables`, `consensus_forecast`, `internal_base_case`, `implied_vs_consensus`, `implied_vs_internal`, `sensitivity_ranges`, `evidence`, `uncertainty`, `gap_status`), plus justified additions (matching the precedent every prior phase set of extending its literal spec schema for reproducibility, per CLAUDE.md's traceability requirement):

- `security_id` — a company can have multiple securities with different prices (Phase 3's exact rationale for keying prices by security, not company).
- `run_id`, `methodology_version`, `detected_at`, `model_name` — bridges §24's "Store: implied_expectation, **model**, **assumptions**, sensitivity, uncertainty" onto §25's schema, which doesn't literally list a `model` or `assumptions` field.
- `market_price_source_id`, `solved_variable` — for auditability (which observation produced the price; which of the three implied_* fields was actually solved vs. echoed back as a fixed assumption).
- `assumptions: Mapping[str, Any]` (deep-frozen) — every fixed input, satisfying §24's explicit "Store: ... assumptions" requirement.

Point-in-time: `as_of_time` is the single `RESEARCH_AS_OF` cutoff for the whole evaluation (matches spec's own field name). Unlike Phase 2's rejection memory, nothing in Phase 4 queries "prior ExpectationsGaps" point-in-time-sensitively, so no separate `evaluation_as_of` was needed. All revenue/net_debt/shares lookups go through Phase 1's `research_as_of(metric_id, company_id, as_of)`; all price lookups go through Phase 3's `research_as_of(security_id, as_of)` — nothing published after `as_of` can ever be seen (verified in `test_point_in_time_leakage.py`).

### 1.5 Provenance and evidence

`evidence: tuple[str, ...]` lists every FACT/price `observation_id` actually used (sorted for determinism). A caller-supplied `*_override` bypasses the corresponding repository lookup and therefore carries no evidence for that one input — a documented, deliberate trade-off (flexibility for tests/direct integration vs. full provenance), not a silent gap. `assumptions` records the exact resolved raw values (`base_revenue`, `net_debt`, `diluted_shares`) alongside every fixed modeling assumption, so a result is fully reproducible from the stored record alone.

### 1.6 Consensus and internal base-case comparison — relation to Phase 3

`consensus_forecast`, `internal_base_case`, `implied_vs_consensus`, `implied_vs_internal` are always `None` in this slice, paired with `consensus_and_internal_status: ValuationConsensusStatus.NOT_YET_ASSESSED` — **the exact same enum Phase 3 defined and left set on `EventRepricing`'s own valuation/consensus fields**, imported directly (read-only reuse, `investment_engine.repricing.enums.ValuationConsensusStatus`; Phase 3 is not modified). This is the concrete, direct answer to "how Phase 4 relates to Phase 3's valuation/consensus fields": both phases mark the same missing subsystem (a consensus-estimates data source and a forecast ledger, §37-38, neither built yet) with the identical vocabulary, rather than inventing two different "not available" conventions.

**Important architectural boundary, stated explicitly rather than glossed over:** Phase 4 does **not** reach back and populate Phase 3's `EventRepricing.pre_event_valuation`/`post_event_valuation`/`pre_event_consensus`/`post_event_consensus` fields. `EventRepricing` is frozen (immutable dataclass) and its own `__post_init__` invariant forbids those fields being non-`None` while its `valuation_consensus_status` is `NOT_YET_ASSESSED` — changing that would mean editing Phase 3, which is out of bounds ("keep Phase 1–3 behavior and tests frozen"). Wiring a real value into an *already-stored* `EventRepricing` would require a future, explicit Phase 3 schema revision (a new dataclass version or a new `ValuationConsensusStatus` member) — that decision is deferred, not silently worked around.

### 1.7 Deterministic/LLM boundary

Per §24 ("The Expectations Analyst then interprets the numerical output. The LLM does not invent the expectation.") and §33.3 ("Does not create implied expectations from imagination."): **Phase 4 builds no LLM component at all.** `ReverseDCFEngine` and `ExpectationsGap` are pure, deterministic Python with zero LLM dependency. The boundary is enforced structurally, not by convention alone: `ExpectationsGap` is immutable and fully typed, so a future Expectations Analyst (not built here, and not scheduled for this phase) could only ever *read* an already-computed gap and produce a *separate* interpretation object — there is no code path by which an LLM could write into or substitute a value inside this one.

## 1.8 Round-2 corrections (this update)

An independent review of the round-1 implementation found two further correctness gaps:

1. **`_resolve_latest_price()` could silently discard a basis disagreement.** If the latest-date price group had multiple independent claims that *agreed on price* but declared *different* `PriceAdjustmentBasis` values (e.g. one split-and-dividend-adjusted, one unadjusted), round-1 code checked only the value for conflict, then picked a representative by `observation_id` and consulted *only that one's* basis — silently discarding the other claim's (possibly contradictory) basis, exactly the class of bug Phase 3 fixed for its own excess-return computation (`_group_adjustment_basis`).
   - **Fix:** `_resolve_latest_price()` now checks that every observation in the latest-date group shares the *same* `adjustment_basis` before proceeding; a disagreement is reported as `_ResolutionReason.BASIS_CONFLICT`, which the engine maps to `GapStatus.CONFLICTING_EVIDENCE` — both conflicting observation_ids are preserved in `evidence`, never discarded. This surfaces as an explicit, typed outcome rather than a silent pick.
   - As part of this fix, the engine's internal control flow was refactored away from substring-matching a human-readable note (`"disagree" in note`) onto a proper internal `_ResolutionReason` enum (`MISSING`/`VALUE_CONFLICT`/`BASIS_CONFLICT`/`UNSUITABLE_BASIS`/`NON_NUMERIC`/`NON_POSITIVE`) that both `_resolve_latest_metric_fact()` and `_resolve_latest_price()` now return alongside the *candidate* observation_ids considered for the period — populated on failure as well as success, so evidence is preserved even when nothing resolved.
2. **Invalid numeric inputs could crash the engine instead of producing a typed result.** Neither `diluted_shares <= 0`, a degenerate `discount_rate` (at or below `-1.0`, making `(1+discount_rate)` zero or sign-flipping), nor a non-finite (NaN/inf) value anywhere in the pipeline was checked; each could reach a raw `ZeroDivisionError`, an `OverflowError`, or a silently-propagating `NaN` that corrupts every downstream comparison without ever raising.
   - **Fix, split by whether the fact is knowable from assumptions alone (config error) or only from resolved data (typed data outcome):**
     - `ReverseDCFAssumptions.__post_init__` now eagerly validates: every numeric field and every non-`None` `*_override` is finite (`math.isfinite`); `discount_rate > -1.0`; `diluted_shares_override > 0` if supplied. All raise `ReverseDCFConfigurationError` — these are knowable purely from the assumptions object, before any data lookup.
     - `_resolve_latest_metric_fact()` gained a `require_positive` flag (used only for diluted shares) and now also rejects non-finite resolved values — both map to `GapStatus.INSUFFICIENT_EVIDENCE` (`_ResolutionReason.NON_POSITIVE` / `NON_NUMERIC`), since a bad number *in the data* is a data-quality gap, not a caller mistake.
     - `_resolve_latest_price()` similarly rejects a non-finite resolved close price.
     - `_solve_bisection()` now routes every valuation-function evaluation through a new `_safe_eval()` wrapper that catches `ArithmeticError`/`ValueError` and rejects a non-finite result; any failure — at either bound, at a monotonicity sample point, or at a bisection midpoint — returns the new `GapStatus.NUMERICAL_ERROR` (added to the enum) instead of propagating an exception or a NaN. This is defense-in-depth for the solver itself, independent of whether the *validated* real model can still reach a degenerate evaluation (an extreme combination of otherwise-legal bounds could, in principle, overflow `(1+discount_rate)**forecast_years`).

## 1.9 Round-3 correction: price-adjustment-basis was economically wrong for this phase (this update)

An independent review raised a specific correctness concern: rounds 1–2 accepted the same two `PriceAdjustmentBasis` values Phase 3 accepts (`SPLIT_AND_DIVIDEND_ADJUSTED`, `SPLIT_ADJUSTED_ONLY`) as suitable `market_price` inputs, reusing `_SUITABLE_PRICE_BASES` from Phase 3's repricing module.

**Investigation.** Phase 3's two "adjusted" bases exist for a **RETURN** computation between two dates — `PriceAdjustmentBasis`'s own docstring (`repricing/enums.py`) states this explicitly ("only the two 'adjusted' bases are usable for normal repricing output... UNADJUSTED and UNKNOWN prices would silently corrupt a return computation across a split/dividend boundary"). A retroactive split/dividend adjustment factor is a single multiplicative constant applied uniformly across a security's whole price history; it cancels out of a ratio between two same-basis prices, which is exactly what a return is.

Phase 4 does not compute a return. It compares an **absolute price level** — `equity_value / diluted_shares` — against `market_price` as of one specific historical timestamp. `diluted_shares` is resolved from Phase 1's `MetricObservationRepository` as a plain FACT (confirmed by inspection: `point_in_time/metrics.py` has no split-adjustment concept anywhere) — it is always whatever share count was actually reported/outstanding as of that historical date, never retroactively rescaled for a later split. Pairing that contemporaneous, unadjusted share count against a price that *has* been retroactively rescaled by a split/dividend factor is:

1. **An economic-basis mismatch.** If a 2:1 split happens after the historical date, a split-adjusted price series shows half the price that actually traded that day, while `diluted_shares` remains on the pre-split count — `equity_value / diluted_shares` and `market_price` are then on different denominators by exactly the split ratio, and the "implied" growth/margin solved from that mismatch is fabricated, not backed out of the real market.
2. **A point-in-time leakage risk**, not merely a units bug. The split ratio used to build a "split-adjusted" historical price is only knowable once the split has actually happened — using it to interpret an evaluation whose `as_of` may predate that split embeds future corporate-action information into a supposedly point-in-time-correct result, exactly the class of leakage `CLAUDE.md` and every prior phase's `research_as_of`/`RESEARCH_AS_OF` discipline exists to prevent.
3. **Economically meaningless for `SPLIT_AND_DIVIDEND_ADJUSTED` specifically**, independent of the leakage question: that basis is a synthetic total-return series (assumes dividends are reinvested), not a price that was ever actually tradeable — comparing an intrinsic-value-per-share estimate against it doesn't answer "what does the market price imply," because the market never traded at that number.

`ENGINE_SPEC.md` §24-25 does not specify an adjustment-basis contract for `market_price` (it says only "CURRENT PRICE" in the worked example) — this is a real implementation-level bug, not a spec conflict requiring escalation.

**Fix (smallest principled correction).** `_SUITABLE_PRICE_BASES` in `reverse_dcf.py` is now `{PriceAdjustmentBasis.UNADJUSTED}` — the one basis guaranteed to be the actual, as-traded historical closing price on the same contemporaneous basis as the FACT share count it is divided against. `SPLIT_ADJUSTED_ONLY`, `SPLIT_AND_DIVIDEND_ADJUSTED`, and `UNKNOWN` now all resolve to `_ResolutionReason.UNSUITABLE_BASIS` → `GapStatus.INSUFFICIENT_EVIDENCE`, exactly like any other unusable input (evidence preserved, no substitution, no silent basis coercion). No new `GapStatus` member was needed — "the only price available is on an unusable basis" is a genuine non-answer, the same category `UNSUITABLE_BASIS` already existed for.

No schema change was needed (`ExpectationsGap` is unaffected); no change to Phase 1 or Phase 3 was needed or made (`PriceAdjustmentBasis` itself, and Phase 3's own use of it, are correct for Phase 3's own return-computation purpose and are left exactly as they are).

**Data-contract implication, documented as a limitation, not resolved here:** this now means a data feed that supplies *only* adjusted price series (the common case for many off-the-shelf providers, which often don't retain a raw/unadjusted series at all) cannot feed Phase 4 at all until an `UNADJUSTED` observation is also ingested for the relevant historical date. This is a real operational constraint on the eventual Phase 1 price-ingestion pipeline, not something Phase 4 can or should paper over by accepting an unsuitable basis.

**Tests added (`tests/expectations/test_price_basis_valuation_consistency.py`, 6 new tests):**
- Each basis tested individually (no conflict): `UNADJUSTED` → `SOLVED`; `SPLIT_ADJUSTED_ONLY`, `SPLIT_AND_DIVIDEND_ADJUSTED`, `UNKNOWN` → `INSUFFICIENT_EVIDENCE`.
- A concrete split-leakage scenario: 100 diluted shares outstanding (contemporaneous FACT) paired with a price available only on a `SPLIT_ADJUSTED_ONLY` basis (simulating a data feed that only ever retroactively adjusts for a later split) → refused (`INSUFFICIENT_EVIDENCE`, `market_price` is `None`, evidence preserved), proving the engine does not silently solve against a mismatched basis.
- The same scenario re-run with an `UNADJUSTED` observation instead → `SOLVED`, confirming the fix doesn't just reject everything.

**Existing tests updated to preserve their original intent** (none of these assert different *behavior* than before for a case that was already correct — they update which basis is used to exercise the path each test actually means to test):
- `tests/expectations/fixtures.py`: `add_price()`'s default `adjustment_basis` changed from `SPLIT_AND_DIVIDEND_ADJUSTED` to `UNADJUSTED`, since that is now the only basis that resolves successfully; every test that relies on the default (the large majority) is otherwise unchanged.
- `tests/expectations/test_price_basis_conflict.py::test_two_claims_on_the_same_suitable_basis_still_resolve_normally`: both observations changed from `SPLIT_ADJUSTED_ONLY` to `UNADJUSTED` — the test's point (two agreeing claims on a *suitable* basis still resolve) requires a basis that is actually suitable post-fix. The other two tests in that file were untouched, since they test basis *disagreement* within a group, which triggers `BASIS_CONFLICT` regardless of which bases are individually suitable.
- `tests/expectations/test_invalid_numeric_inputs.py::test_a_nan_resolved_price_is_insufficient_evidence_not_a_crash`: the directly-constructed NaN price observation's basis changed from `SPLIT_AND_DIVIDEND_ADJUSTED` to `UNADJUSTED`. Left unchanged, that basis would now be rejected as `UNSUITABLE_BASIS` before ever reaching the finiteness check — the test would still pass, but for the wrong reason, and would silently stop exercising the NaN-handling path it exists to prove.

## 2. Files

- `src/investment_engine/expectations/enums.py` — `TargetVariable`, `GapStatus` (11 members: `SOLVED` plus 10 legitimate non-answers, including round-2's `NUMERICAL_ERROR`).
- `src/investment_engine/expectations/errors.py` — `ReverseDCFConfigurationError` (caller-contract violations only, never a data-dependent outcome).
- `src/investment_engine/expectations/expectations_gap.py` — `SolverDiagnostics`, `SensitivityPoint`, `ExpectationsGap`, `ExpectationsGapRepository`/`InMemoryExpectationsGapRepository`.
- `src/investment_engine/expectations/reverse_dcf.py` — `ReverseDCFAssumptions`, `ReverseDCFEngine`, the bisection solver (`_solve_bisection`, now wrapped by `_safe_eval`), the FACT-resolution helpers (`_resolve_latest_metric_fact`, `_resolve_latest_price`), and the internal `_ResolutionReason` enum (round 2). `_SUITABLE_PRICE_BASES` narrowed to `{UNADJUSTED}` (round 3).
- `src/investment_engine/expectations/__init__.py` — public API surface.

## 3. Tests and results

57 tests in `tests/expectations/` (30 from round 1, 21 from round 2, 6 new for round 3), plus the full pre-existing suite, all green:

```
Ran 299 tests in 0.282s — OK
```

(242 pre-existing Phase 0.5/1/2/3 tests untouched and passing, + 57 Phase 4 tests.)

No round-1 test's expectations changed in round 2 (round 2 was additive only). Round 3 changed three existing tests' *fixture inputs* (which `PriceAdjustmentBasis` they construct with) so each keeps testing what it was designed to test now that the suitable-basis set has narrowed — see §1.9 for exactly which and why. No test's *asserted outcome* for a case that was already behaving correctly changed.

| Area | Test file |
|---|---|
| Basic solve, determinism, auditability (evidence/assumptions/model_name/run_id) | `test_reverse_dcf_solve.py` |
| Point-in-time leakage (future revenue restatement, future price) | `test_point_in_time_leakage.py` |
| Missing inputs (all/partial), numeric overrides, conflicting independent claims, corroboration vs. conflict, data-health gate | `test_missing_and_conflicting_inputs.py` |
| Solver edge cases: no solution below/above bounds; `_solve_bisection` unit-tested directly for constant/non-monotonic/iteration-starved/solvable functions; eager `ReverseDCFConfigurationError` validation | `test_solver_edge_cases.py` |
| Insertion-order independence (plain facts; corroborating independent claims) | `test_insertion_order_independence.py` |
| Sensitivity ranges (none/present/infeasible-perturbation/skipped-when-inputs-missing); consensus/internal-base-case fields present, `None`, explicit status, invariant enforcement | `test_sensitivity_and_consensus_fields.py` |
| Price basis conflict: equal prices with different bases (`CONFLICTING_EVIDENCE`, both preserved as evidence); same-basis agreement still solves; a 3-way split with one dissenting basis *(round 2)* | `test_price_basis_conflict.py` |
| Invalid numeric inputs: `diluted_shares_override`/resolved `diluted_shares` `<=0`; `discount_rate <= -1`; NaN/inf in every assumption field, override, and resolved metric/price; `_solve_bisection` unit-tested directly for a raising function, a NaN-returning function, an inf-returning function, and a function that only blows up at a specific bisection midpoint *(round 2)* | `test_invalid_numeric_inputs.py` |
| Price-basis economic suitability for absolute valuation: each basis tested individually; a concrete split-adjusted-price/pre-split-share-count mismatch refused; the same scenario solving once given the raw unadjusted price *(round 3)* | `test_price_basis_valuation_consistency.py` |

One correctness fix applied during round-1 self-audit: the "blocked" storage path's `market_price` display used `assumptions.market_price_override or (...)`, which would have silently discarded a legitimate `market_price_override=0.0` (falsy but valid) in favor of a repository lookup. Changed to explicit `is not None` checks.

## 4. Unresolved design/methodology decisions (documented, not silently resolved)

1. ~~`INFEASIBLE_ASSUMPTIONS` is unreachable via the base evaluation path~~ — unchanged this round: still reachable only through a sensitivity perturbation (`discount_rate > terminal_growth` is fully assumptions-determined and validated eagerly). Kept for forward-compatibility with a future model variant where a data-dependent infeasibility could genuinely arise.
2. **`revenue_metric_id`/`net_debt_metric_id`/`diluted_shares_metric_id` are free-text, caller-supplied strings** with sensible defaults (`"REVENUE"`, `"NET_DEBT"`, `"DILUTED_SHARES_OUTSTANDING"`) — Phase 1 has no canonical metric-ID registry to validate against, so a typo'd metric_id simply resolves to `INSUFFICIENT_EVIDENCE` rather than a distinguishable "unknown metric" error.
3. **A `*_override` sacrifices provenance for that one input.** Deliberate flexibility/auditability trade-off (documented in §1.5), not an oversight — but a caller could construct a fully-overridden, evidence-free `ExpectationsGap` that still reports `SOLVED`. Whether Phase 5+ should require at least one repository-sourced input is an open question. (Round 2 tightened the override contract itself — `diluted_shares_override` must now be positive and finite — but did not resolve this broader provenance question.)
4. **The monotonicity safety-check is a finite sample, not a proof.** `monotonicity_check_points` (default 7) could theoretically miss a narrow non-monotonic region between sample points. Judged acceptable defense-in-depth given the model's analytic monotonicity under the stated positivity assumptions — not an exhaustive guarantee.
5. **No batch/multi-security scanner** — `evaluate()` is a single (company, security, as_of) call, matching every prior phase's "smallest coherent unit" precedent.
6. **Currency-unit consistency is entirely the caller's responsibility.** Phase 4 does not detect or reject a revenue figure and a market price expressed in different currencies or scales — this would silently produce a nonsensical but "successfully solved" result. Flagged as a real limitation, not resolved here.
7. **`GapStatus.NUMERICAL_ERROR` (new, round 2) is not currently reachable through the real DCF model with validated assumptions** — the eager config-time checks (finiteness, `discount_rate > -1`, `diluted_shares_override > 0`) and the data-outcome checks (non-finite/non-positive resolved values) between them prevent every degenerate case this round's review named. It remains reachable only via an extreme *combination* of otherwise-individually-legal bounds causing a floating-point overflow (e.g. a very high `discount_rate` upper bound with a large `forecast_years`), and is directly exercised only via unit tests on `_solve_bisection` with artificial functions (`test_invalid_numeric_inputs.py::SolverNumericalErrorTests`) — mirroring how `AMBIGUOUS_SOLUTION` was handled in round 1.
8. **Basis-conflict detection (round 2) checks only the LATEST-date price group** — the same scope the original `_resolve_latest_price()` already had. It does not, and is not asked to, detect a basis inconsistency across *different* trading dates (that concern belongs to Phase 3's own return-computation logic, not Phase 4's single-point-in-time price lookup).
9. **Narrowing `_SUITABLE_PRICE_BASES` to `{UNADJUSTED}` (round 3) has a real data-ingestion implication**: any price feed that supplies only split/dividend-adjusted series for a historical date (common for off-the-shelf providers that don't retain a raw series) cannot feed Phase 4 for that date at all — it will report `INSUFFICIENT_EVIDENCE`, not a wrong answer, but a Phase 1 ingestion decision (does the raw/unadjusted close get captured as its own `PriceObservation`?) now directly gates Phase 4's coverage. Whether/how to backfill or reconstruct an unadjusted price from an adjusted one plus corporate-action history is a Phase 1/data-sourcing question, explicitly out of scope for Phase 4 to solve by relaxing its own suitability rule.

## 5. Known limitations

- FCF is modeled as a flat `revenue * fcf_margin` — no separate capex, D&A, working-capital, or margin-fade-to-terminal path. A more granular DCF is a natural, backward-compatible future extension (new `model_name`, same `ExpectationsGap` schema).
- Only annual periods are modeled (`forecast_years` is a plain integer count of equal-length periods) — no quarterly/sub-annual granularity.
- No batch scanner, no reverse TAM-penetration / reverse clinical-probability / reverse capacity-utilization / reverse commodity-price / reverse subscriber-ARPU models (all listed in §24, all deferred).
- `EventRepricing`'s valuation/consensus fields remain unpopulated by this phase (see §1.6) — a future, explicit Phase 3 schema revision is required before those specific fields can ever hold a real value.
- `revenue_override`/`net_debt_override` have no sign constraint beyond finiteness (net debt may legitimately be negative — net cash; revenue is not forced positive, since a zero base revenue is degenerate but not a crash risk) — only `diluted_shares_override` is constrained, because it alone is a divisor in the final step.

## 6. Deviations from ENGINE_SPEC.md

None identified — no §24/§25 requirement was reinterpreted, simplified, or dropped without being flagged in section 4 above. All schema fields §25 lists literally are present; the additive fields are justified in §1.4. §24-25 do not specify a price-adjustment-basis contract (the worked example only says "CURRENT PRICE"), so round 3's fix is an implementation-correctness fix, not a resolution of a spec ambiguity that needed surfacing as a conflict.

## Recommendation for next phase

Phase 1 (156 tests), Phase 2 (36 tests), and Phase 3 (50 tests) remain untouched and frozen; Phase 4 changes across all three rounds are additive/corrective only, scoped to `src/investment_engine/expectations/` and its tests. Before Phase 5, the open items most worth resolving are: (a) whether Phase 3's `EventRepricing` should eventually gain a schema revision to actually carry Phase 4's output (§1.6); (b) whether a canonical metric-ID registry (item 2 above) belongs in Phase 1 before more phases each invent their own default metric-ID conventions; and (c) the round-3 data-ingestion implication (item 9 above) — whether Phase 1's price-ingestion design guarantees an `UNADJUSTED` observation is captured for every security/date Phase 4 will need.

**Not beginning Phase 5** — stopping here for review, per instructions.
