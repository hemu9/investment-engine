"""The reverse-DCF engine, per docs/ENGINE_SPEC.md §§24-25.

Deterministic only: no LLM reasoning, no agent orchestration, no
portfolio optimization, no automated trading, and — per §24 explicitly —
no LLM-invented implied expectation. This module produces ONLY the
numeric ExpectationsGap; a future Expectations Analyst (§33.3, not built
here) may later READ an already-stored, immutable ExpectationsGap and
produce a SEPARATE interpretation object, but can never write into or
substitute values inside this one.

Model (round-1 slice — the smallest coherent reverse-expectations model,
not every §24 method): a two-stage reverse DCF that solves for EXACTLY ONE
of {implied revenue growth, implied FCF margin, implied terminal growth}
per evaluation, holding the other two — plus the discount rate and
forecast horizon — fixed at caller-supplied assumptions. Free cash flow is
modeled simply as `revenue * fcf_margin` (flat margin, no separate capex/
D&A/working-capital detail) — a documented simplification, not every
possible DCF refinement. Reverse TAM-penetration, reverse clinical-
probability, reverse capacity-utilization, reverse commodity-price, and
reverse subscriber/ARPU (also listed in §24) are NOT built in this slice.

    revenue_t = base_revenue * (1 + revenue_growth) ** t         for t=1..N
    fcf_t     = revenue_t * fcf_margin
    PV(FCF)   = sum_{t=1}^{N} fcf_t / (1 + discount_rate) ** t
    terminal  = fcf_N * (1 + terminal_growth) / (discount_rate - terminal_growth)
    PV(term)  = terminal / (1 + discount_rate) ** N
    equity    = PV(FCF) + PV(term) - net_debt
    implied_price_per_share = equity / diluted_shares

Solved via bisection on the single target variable over an explicit,
caller-supplied bound (no invented default — which growth/margin/
terminal-growth range is "reasonable" is a methodology decision this
engine refuses to make). `discount_rate` strictly exceeding every
reachable terminal-growth value (bound or fixed) is validated eagerly at
ReverseDCFAssumptions construction time — it depends only on the
assumptions themselves, never on resolved data, so it is a configuration
error (ReverseDCFConfigurationError), not a stored GapStatus.

Missing/conflicting inputs (revenue, net_debt, diluted shares, market
price) are resolved through Phase 1's MetricObservationRepository and
Phase 3's PriceObservationRepository — reused directly, unmodified,
exactly the established pattern of building each phase on the frozen
ones before it. revenue and diluted_shares resolve FACT observations
only (same category-trust boundary as Phase 2/3 — each is always a
directly reported line item). net_debt additionally accepts DERIVED
observations (round-4 review, live-data implementation): per
docs/ENGINE_SPEC.md §3.2, a deterministic, reproducible "Calculation"
over Fact inputs is its own legitimate category, not itself a Fact, and
net_debt is typically exactly this — a disclosed combination of
separately reported debt/cash line items, not one single reported
figure — so a DERIVED net_debt (whose own `derivation` already resolves
to real, stored input observations) is an equally auditable source; a
FACT net_debt (e.g. a filer that discloses it as one reported line item)
remains equally acceptable. A missing or genuinely conflicting
(disagreeing independent claims) input
blocks the whole evaluation (INSUFFICIENT_EVIDENCE / CONFLICTING_EVIDENCE)
before any numeric solve is attempted — never a fabricated substitute.

Round-2 review fixed two further correctness gaps:

  - A latest-date price group whose independent claims agree on the price
    but declare DIFFERENT PriceAdjustmentBasis values is now itself
    rejected (CONFLICTING_EVIDENCE, both observation_ids preserved as
    evidence) — picking one member's basis by observation_id and
    discarding the other's, as round-1 did, could silently corrupt the
    market_price used, exactly the class of bug Phase 3 already fixed for
    its own excess-return computation. All input-resolution control flow
    now runs on a typed, internal `_ResolutionReason` enum rather than
    substring-matching a human-readable note.
  - Every numeric assumption/override is validated finite and
    sign-appropriate eagerly (ReverseDCFConfigurationError) where that is
    knowable from the assumptions alone (discount_rate > -1,
    diluted_shares_override > 0, no NaN/inf anywhere); a non-positive or
    non-finite value that only shows up in RESOLVED DATA (not an
    override) is instead a GapStatus.INSUFFICIENT_EVIDENCE outcome; and
    every valuation-function evaluation inside the solver itself is
    wrapped so a division-by-zero, overflow, or NaN/inf result becomes an
    explicit GapStatus.NUMERICAL_ERROR — never an uncaught exception or a
    silently-propagating NaN.

Round-3 review fixed a real correctness/leakage bug in which price basis
is usable here at all:

  - Round 1/2 reused Phase 3's `_SUITABLE_PRICE_BASES` verbatim
    ({SPLIT_AND_DIVIDEND_ADJUSTED, SPLIT_ADJUSTED_ONLY}). That set is
    correct for Phase 3's use case — a RETURN between two dates on the
    SAME adjustment basis, where any single retroactive adjustment factor
    cancels out of the ratio — but wrong for Phase 4's use case, which
    compares an ABSOLUTE price level (`equity_value / diluted_shares`)
    against `market_price` as of one specific historical timestamp.
    `diluted_shares` is a Phase 1 FACT metric with no split-adjustment
    concept at all (it is always whatever share count was actually
    reported/outstanding as of that historical date). A
    SPLIT_ADJUSTED_ONLY or SPLIT_AND_DIVIDEND_ADJUSTED price, by
    contrast, has been retroactively rescaled by a split/dividend factor
    that may not even have existed yet as of `as_of` — comparing it
    against a contemporaneous, unadjusted share count is not just a
    units mismatch, it can leak a FUTURE corporate action's ratio into a
    historical point-in-time evaluation (the exact look-ahead-bias
    failure CLAUDE.md and the rest of this codebase are built to
    prevent). A SPLIT_AND_DIVIDEND_ADJUSTED price additionally represents
    a synthetic total-return series, not a price ever actually
    tradeable — comparing an intrinsic-value-per-share estimate against
    it is economically meaningless regardless of the leakage question.
  - Fix: `_SUITABLE_PRICE_BASES` is now `{UNADJUSTED}` only — the one
    basis that is guaranteed to be the actual, as-traded price on that
    historical date, on the same (unadjusted, contemporaneous) basis as
    the FACT share count it is divided against. SPLIT_ADJUSTED_ONLY,
    SPLIT_AND_DIVIDEND_ADJUSTED, and UNKNOWN are all now
    `_ResolutionReason.UNSUITABLE_BASIS` -> `GapStatus.INSUFFICIENT_EVIDENCE`,
    exactly like any other unusable input: no substitution, no silent
    basis coercion, evidence preserved.

Round-5 review (docs/EXPECTATIONS_INPUT_COHERENCE_REVIEW.md) fixed a real
temporal-incoherence bug: `revenue`, `net_debt`, and `diluted_shares` were
each resolved via a fully independent "latest as of `as_of`" query, with
no check that they came from the same accounting period. Two real live
evaluations (Merck-adjacent small-caps OPTT and CNVS) reached `SOLVED` by
combining a real, current (2026) revenue/shares snapshot with a real
NET_DEBT observation over a decade stale — a company that simply stopped
tagging debt concepts in recent filings still had an old value visible
"as of" the query time, and nothing compared it against the other three
inputs' own dates. `evaluate()` now requires `revenue`/`net_debt`/
`diluted_shares` (whichever were resolved from the repository, not
overridden) to share the exact same `effective_at` before proceeding to
solve — a structural GAAP invariant (an annual filing's income statement
and its balance sheet are always dated to the same period-end), not an
invented age tolerance — and reuses the existing `GapStatus.INSUFFICIENT_EVIDENCE`
rather than inventing a new status. `market_price` is deliberately exempt:
it is resolved against wall-clock `as_of`, correctly always more current
than a filing, by this model's own pre-existing design.
"""

from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping, Optional

from investment_engine._immutable import deep_freeze
from investment_engine.expectations.enums import GapStatus, TargetVariable
from investment_engine.expectations.errors import ReverseDCFConfigurationError
from investment_engine.expectations.expectations_gap import (
    ExpectationsGap,
    ExpectationsGapRepository,
    SensitivityPoint,
    SolverDiagnostics,
)
from investment_engine.expectations.identifiability import IdentifiabilityAssessment, assess_identifiability
from investment_engine.point_in_time.data_health import DataHealthRunRepository, DataHealthStatus
from investment_engine.point_in_time.metrics import (
    MetricObservation,
    MetricObservationRepository,
    MetricValueCategory,
)
from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.repricing.enums import PriceAdjustmentBasis, ValuationConsensusStatus
from investment_engine.repricing.prices import PriceObservation, PriceObservationRepository

MODEL_NAME = "REVERSE_DCF_TWO_STAGE_FLAT_MARGIN_V1"

# Round-3 review: unlike Phase 3's return-oriented adjustment-basis rule
# (repricing/enums.py's PriceAdjustmentBasis docstring — those two
# "adjusted" bases exist specifically so a RETURN between two dates is
# split/dividend-safe), Phase 4 compares an ABSOLUTE price level against
# `equity_value / diluted_shares`, where `diluted_shares` is a Phase 1
# FACT with no split-adjustment concept. Only UNADJUSTED is guaranteed to
# be the actual, as-traded historical price on the same contemporaneous
# basis as that share count — an "adjusted" price may be retroactively
# rescaled by a split/dividend factor that postdates `as_of` entirely,
# which is both a units mismatch and a point-in-time leakage risk (see
# module docstring, "Round-3 review").
_SUITABLE_PRICE_BASES = {
    PriceAdjustmentBasis.UNADJUSTED,
}

_FIXED_ASSUMPTION_NAMES = {"discount_rate", "fixed_revenue_growth", "fixed_fcf_margin", "fixed_terminal_growth"}

_TARGET_TO_FIXED_NAME = {
    TargetVariable.REVENUE_GROWTH: "fixed_revenue_growth",
    TargetVariable.FCF_MARGIN: "fixed_fcf_margin",
    TargetVariable.TERMINAL_GROWTH: "fixed_terminal_growth",
}

_TARGET_TO_GAP_FIELD = {
    TargetVariable.REVENUE_GROWTH: "implied_revenue_growth",
    TargetVariable.FCF_MARGIN: "implied_margin",
    TargetVariable.TERMINAL_GROWTH: "implied_terminal_growth",
}


class _ResolutionReason(Enum):
    """Internal, typed classification of why one input (revenue, net_debt,
    diluted_shares, or market_price) could not be resolved to a single
    usable value — replaces round-1's fragile `"disagree" in note` string
    matching (round-2 review) with an explicit enum the engine switches
    on. Never exposed on ExpectationsGap itself; `GapStatus` is the
    public, typed vocabulary the caller sees."""

    MISSING = "MISSING"
    VALUE_CONFLICT = "VALUE_CONFLICT"
    BASIS_CONFLICT = "BASIS_CONFLICT"
    UNSUITABLE_BASIS = "UNSUITABLE_BASIS"
    NON_NUMERIC = "NON_NUMERIC"
    NON_POSITIVE = "NON_POSITIVE"


_CONFLICT_REASONS = {_ResolutionReason.VALUE_CONFLICT, _ResolutionReason.BASIS_CONFLICT}


@dataclass(frozen=True)
class ReverseDCFAssumptions:
    """Every fixed input the model needs, explicit and caller-supplied.
    Nothing here has an invented default that encodes an investment
    judgment; `solver_tolerance`/`max_iterations`/`monotonicity_check_points`
    are numerical-precision engineering knobs (not methodology), so they
    alone carry sensible defaults."""

    target_variable: TargetVariable
    lower_bound: float
    upper_bound: float

    discount_rate: float
    forecast_years: int

    fixed_revenue_growth: float
    fixed_fcf_margin: float
    fixed_terminal_growth: float

    revenue_metric_id: str = "REVENUE"
    net_debt_metric_id: str = "NET_DEBT"
    diluted_shares_metric_id: str = "DILUTED_SHARES_OUTSTANDING"

    revenue_override: Optional[float] = None
    net_debt_override: Optional[float] = None
    diluted_shares_override: Optional[float] = None
    market_price_override: Optional[float] = None

    solver_tolerance: float = 1e-6
    max_iterations: int = 200
    monotonicity_check_points: int = 7

    sensitivity_perturbations: Mapping[str, tuple[float, ...]] = field(default_factory=dict)

    # V2.2 §81.6/§81.16 retrofit (round 3): model applicability is, for
    # this smallest correct first implementation, an explicit caller
    # assertion — never inferred from company characteristics this engine
    # has no access to. `None` means NOT_ASSESSED, never silently
    # APPLICABLE. `identifiability_materiality_threshold` governs whether
    # a sensitivity perturbation's alternate solution counts as
    # "materially different" (see identifiability.py); left `None`, the
    # engine simply does not attempt that comparison rather than invent a
    # threshold — this is a methodology decision, not an engineering knob.
    model_applicability_assessment: Optional[bool] = None
    model_applicability_rationale: Optional[str] = None
    identifiability_materiality_threshold: Optional[float] = None

    def __post_init__(self) -> None:
        # Round-2 review: every caller-supplied numeric assumption (and
        # override, if given) must be finite before anything else is
        # checked — a NaN/inf slipping in here would otherwise poison
        # every downstream comparison silently rather than crash loudly,
        # which is worse. This is a pure assumptions-level check (no data
        # involved), so it is a configuration error like the others.
        for field_name in (
            "lower_bound", "upper_bound", "discount_rate", "fixed_revenue_growth", "fixed_fcf_margin",
            "fixed_terminal_growth", "solver_tolerance",
        ):
            value = getattr(self, field_name)
            if not math.isfinite(value):
                raise ReverseDCFConfigurationError(f"{field_name} must be a finite number, got {value!r}")
        for field_name in (
            "revenue_override", "net_debt_override", "diluted_shares_override", "market_price_override",
            "identifiability_materiality_threshold",
        ):
            value = getattr(self, field_name)
            if value is not None and not math.isfinite(value):
                raise ReverseDCFConfigurationError(f"{field_name} must be a finite number, got {value!r}")
        if self.identifiability_materiality_threshold is not None and self.identifiability_materiality_threshold <= 0:
            raise ReverseDCFConfigurationError(
                "identifiability_materiality_threshold must be positive, got "
                f"{self.identifiability_materiality_threshold!r}"
            )
        if self.model_applicability_rationale is not None and self.model_applicability_assessment is None:
            raise ReverseDCFConfigurationError(
                "model_applicability_rationale may only be set when model_applicability_assessment is "
                "not None (True or False) — a rationale without an assessment is meaningless"
            )

        if self.lower_bound >= self.upper_bound:
            raise ReverseDCFConfigurationError(
                f"lower_bound ({self.lower_bound}) must be strictly less than upper_bound ({self.upper_bound})"
            )
        if self.forecast_years <= 0:
            raise ReverseDCFConfigurationError(f"forecast_years must be positive, got {self.forecast_years}")
        if self.solver_tolerance <= 0:
            raise ReverseDCFConfigurationError(f"solver_tolerance must be positive, got {self.solver_tolerance}")
        if self.max_iterations <= 0:
            raise ReverseDCFConfigurationError(f"max_iterations must be positive, got {self.max_iterations}")
        if self.monotonicity_check_points < 2:
            raise ReverseDCFConfigurationError(
                f"monotonicity_check_points must be >= 2, got {self.monotonicity_check_points}"
            )
        # discount_rate appears as (1 + discount_rate) in every
        # denominator in the model; at exactly -1 that denominator is
        # zero (a guaranteed ZeroDivisionError), and below -1 the sign
        # alternates every period in a way no real discount rate models.
        # Known purely from the assumption itself — a configuration error.
        if self.discount_rate <= -1.0:
            raise ReverseDCFConfigurationError(f"discount_rate must be greater than -1.0, got {self.discount_rate}")
        # diluted_shares is a divisor in the final implied-price step; an
        # overridden value's sign/zero-ness is known purely from the
        # assumption itself (a data-SOURCED zero/negative share count is
        # instead a GapStatus.INSUFFICIENT_EVIDENCE outcome — see
        # _resolve_fundamentals_snapshot's require_positive handling).
        if self.diluted_shares_override is not None and self.diluted_shares_override <= 0:
            raise ReverseDCFConfigurationError(
                f"diluted_shares_override must be positive, got {self.diluted_shares_override}"
            )
        # The discount rate must exceed every reachable terminal-growth
        # value for the Gordon-growth terminal value to be defined. This
        # depends only on the assumptions themselves (never on resolved
        # data), so it is checked eagerly here rather than surfaced as a
        # data-dependent GapStatus.
        if self.target_variable is TargetVariable.TERMINAL_GROWTH:
            if self.upper_bound >= self.discount_rate:
                raise ReverseDCFConfigurationError(
                    f"terminal_growth upper_bound ({self.upper_bound}) must be strictly less than "
                    f"discount_rate ({self.discount_rate})"
                )
        elif self.fixed_terminal_growth >= self.discount_rate:
            raise ReverseDCFConfigurationError(
                f"fixed_terminal_growth ({self.fixed_terminal_growth}) must be strictly less than "
                f"discount_rate ({self.discount_rate})"
            )
        for name in self.sensitivity_perturbations:
            if name not in _FIXED_ASSUMPTION_NAMES:
                raise ReverseDCFConfigurationError(
                    f"sensitivity_perturbations key {name!r} is not a recognized fixed assumption name "
                    f"({sorted(_FIXED_ASSUMPTION_NAMES)})"
                )
            if name == _TARGET_TO_FIXED_NAME[self.target_variable]:
                raise ReverseDCFConfigurationError(
                    f"cannot perturb {name!r} — it is the target_variable being solved for, not a fixed "
                    "assumption in this evaluation"
                )


def _implied_price_per_share(
    *,
    base_revenue: float,
    revenue_growth: float,
    fcf_margin: float,
    discount_rate: float,
    terminal_growth: float,
    forecast_years: int,
    net_debt: float,
    diluted_shares: float,
) -> float:
    pv_fcf_sum = 0.0
    fcf_t = 0.0
    for t in range(1, forecast_years + 1):
        revenue_t = base_revenue * (1.0 + revenue_growth) ** t
        fcf_t = revenue_t * fcf_margin
        pv_fcf_sum += fcf_t / (1.0 + discount_rate) ** t
    terminal_value = fcf_t * (1.0 + terminal_growth) / (discount_rate - terminal_growth)
    pv_terminal = terminal_value / (1.0 + discount_rate) ** forecast_years
    equity_value = pv_fcf_sum + pv_terminal - net_debt
    return equity_value / diluted_shares


def _value_for_target(
    x: float,
    *,
    target_variable: TargetVariable,
    base_revenue: float,
    assumptions: ReverseDCFAssumptions,
    net_debt: float,
    diluted_shares: float,
) -> float:
    revenue_growth = x if target_variable is TargetVariable.REVENUE_GROWTH else assumptions.fixed_revenue_growth
    fcf_margin = x if target_variable is TargetVariable.FCF_MARGIN else assumptions.fixed_fcf_margin
    terminal_growth = x if target_variable is TargetVariable.TERMINAL_GROWTH else assumptions.fixed_terminal_growth
    return _implied_price_per_share(
        base_revenue=base_revenue,
        revenue_growth=revenue_growth,
        fcf_margin=fcf_margin,
        discount_rate=assumptions.discount_rate,
        terminal_growth=terminal_growth,
        forecast_years=assumptions.forecast_years,
        net_debt=net_debt,
        diluted_shares=diluted_shares,
    )


def _safe_eval(f, x: float) -> Optional[float]:
    """Evaluates `f(x)`, catching any arithmetic exception (division by
    zero, overflow, ...) and rejecting a non-finite (NaN/inf) result.
    Returns None on any such failure — the caller is responsible for
    turning that into an explicit GapStatus.NUMERICAL_ERROR, never letting
    a raw exception or a silently-propagating NaN escape the solver
    (round-2 review)."""
    try:
        result = f(x)
    except (ArithmeticError, ValueError):
        return None
    if not isinstance(result, (int, float)) or isinstance(result, bool):
        return None
    if not math.isfinite(result):
        return None
    return float(result)


def _numerical_error(lower: float, upper: float, at: float) -> SolverDiagnostics:
    return SolverDiagnostics(
        converged=False, iterations_used=0, final_residual=None, bracket_lower=lower, bracket_upper=upper,
        notes=f"the valuation function raised or produced a non-finite value at x={at!r}",
    )


def _solve_bisection(
    f,
    *,
    lower: float,
    upper: float,
    target_value: float,
    tolerance: float,
    max_iterations: int,
    monotonicity_check_points: int,
) -> tuple[Optional[float], GapStatus, SolverDiagnostics]:
    f_lower = _safe_eval(f, lower)
    if f_lower is None:
        return None, GapStatus.NUMERICAL_ERROR, _numerical_error(lower, upper, lower)
    f_upper = _safe_eval(f, upper)
    if f_upper is None:
        return None, GapStatus.NUMERICAL_ERROR, _numerical_error(lower, upper, upper)

    if f_lower == f_upper:
        return (
            None,
            GapStatus.NON_CONVERGENT,
            SolverDiagnostics(
                converged=False, iterations_used=0, final_residual=None, bracket_lower=lower, bracket_upper=upper,
                notes="the valuation function is constant across the supplied bounds; no root can be bracketed",
            ),
        )

    increasing = f_upper > f_lower

    # Round-1 safety net: this model is analytically monotonic in each of
    # its three target variables (holding the others fixed, with a
    # positive base_revenue and non-degenerate discount_rate), so true
    # multiple roots should not arise — but a cheap empirical spot-check
    # is kept as defense-in-depth rather than trusting the analytic
    # argument silently. A caller-supplied bound spanning a genuinely
    # non-monotonic region (e.g. via a future, different valuation model)
    # is reported as AMBIGUOUS_SOLUTION, never bisected anyway.
    step = (upper - lower) / (monotonicity_check_points - 1)
    sample_values: list[float] = []
    for i in range(monotonicity_check_points):
        x = lower + i * step
        value = _safe_eval(f, x)
        if value is None:
            return None, GapStatus.NUMERICAL_ERROR, _numerical_error(lower, upper, x)
        sample_values.append(value)
    for previous, current in zip(sample_values, sample_values[1:]):
        if (increasing and current < previous) or (not increasing and current > previous):
            return (
                None,
                GapStatus.AMBIGUOUS_SOLUTION,
                SolverDiagnostics(
                    converged=False, iterations_used=0, final_residual=None, bracket_lower=lower,
                    bracket_upper=upper, notes="the valuation function is not monotonic across the supplied bounds",
                ),
            )

    lo, hi = lower, upper
    lo_residual, hi_residual = f_lower - target_value, f_upper - target_value

    if lo_residual == 0:
        return lo, GapStatus.SOLVED, SolverDiagnostics(True, 0, 0.0, lower, upper, "exact match at lower bound")
    if hi_residual == 0:
        return hi, GapStatus.SOLVED, SolverDiagnostics(True, 0, 0.0, lower, upper, "exact match at upper bound")

    if (lo_residual > 0) == (hi_residual > 0):
        # No sign change: the market price cannot be reproduced anywhere
        # within the supplied bounds.
        below = (increasing and lo_residual > 0) or (not increasing and lo_residual < 0)
        status = GapStatus.NO_SOLUTION_BELOW_LOWER_BOUND if below else GapStatus.NO_SOLUTION_ABOVE_UPPER_BOUND
        return (
            None,
            status,
            SolverDiagnostics(
                converged=False, iterations_used=0, final_residual=min(abs(lo_residual), abs(hi_residual)),
                bracket_lower=lower, bracket_upper=upper,
                notes="the valuation function does not bracket the market price within the supplied bounds",
            ),
        )

    for iteration in range(1, max_iterations + 1):
        mid = (lo + hi) / 2.0
        mid_value = _safe_eval(f, mid)
        if mid_value is None:
            return None, GapStatus.NUMERICAL_ERROR, _numerical_error(lo, hi, mid)
        mid_residual = mid_value - target_value
        if abs(mid_residual) <= tolerance or (hi - lo) / 2.0 <= tolerance:
            return (
                mid,
                GapStatus.SOLVED,
                SolverDiagnostics(True, iteration, abs(mid_residual), lo, hi, "bisection converged"),
            )
        if (mid_residual > 0) == (lo_residual > 0):
            lo, lo_residual = mid, mid_residual
        else:
            hi, hi_residual = mid, mid_residual

    mid = (lo + hi) / 2.0
    final_value = _safe_eval(f, mid)
    final_residual = abs(final_value - target_value) if final_value is not None else None
    return (
        None,
        GapStatus.NON_CONVERGENT,
        SolverDiagnostics(
            False, max_iterations, final_residual, lo, hi,
            "max_iterations exhausted without meeting solver_tolerance",
        ),
    )


def _values_conflict(values: list[Any]) -> bool:
    if len(values) <= 1:
        return False
    first = values[0]
    return any(v != first for v in values[1:])


_DEFAULT_RESOLVABLE_CATEGORIES = frozenset({MetricValueCategory.FACT})


@dataclass(frozen=True)
class _FundamentalsSpec:
    """One non-overridden fundamentals input the snapshot search must
    resolve: which metric_id to look under, whether its value must be
    positive (diluted_shares only), and which categories are trustworthy
    for it (net_debt alone also accepts DERIVED, per round-4 review)."""

    label: str
    metric_id: str
    require_positive: bool
    allowed_categories: frozenset


def _resolve_fundamentals_snapshot(
    metric_observations: MetricObservationRepository,
    company_id: str,
    as_of: dt.datetime,
    specs: tuple[_FundamentalsSpec, ...],
) -> tuple[dict[str, MetricObservation], Optional[_ResolutionReason], str, tuple[str, ...]]:
    """Round-6 review (accounting-period/snapshot selection): makes the
    accounting PERIOD, not each metric independently, the unit of
    selection. Conceptually: candidate periods -> assemble required
    inputs -> validate coherent snapshot -> choose freshest valid
    snapshot. Returns (by_label, reason, note, candidate_ids); `by_label`
    maps every `spec.label` to its resolved `MetricObservation` on
    success (empty dict on failure).

    `specs` should contain exactly the fundamentals NOT bypassed by a
    caller-supplied override (a caller resolving zero specs — every
    fundamental overridden — gets back an empty, non-failing result
    immediately; there is nothing to search).

    Algorithm: a candidate accounting period (`effective_at`) is only
    considered at all if EVERY spec has at least one real observation
    dated to it — this is what "never mix accounting periods" and "if
    the newest period is incomplete, fall back to the next-newest
    complete coherent snapshot" both reduce to: a period missing even one
    required input for even one spec is never a candidate in the first
    place, so iterating candidates newest-first and taking the first one
    automatically skips every incomplete period and lands on the
    freshest complete one. PIT correctness is inherited for free from
    `research_as_of` (the same query this module's earlier, now-removed
    single-metric resolver always used) — a fact whose
    `publicly_available_at` is after `as_of` is
    never visible to this function at all, so it can never be selected
    regardless of how "fresh" its own `effective_at` looks.

    A genuine VALUE_CONFLICT (or a NON_NUMERIC/NON_POSITIVE data-quality
    defect) at the freshest complete candidate is a hard stop, never
    silently bypassed by trying an older complete candidate — CLAUDE.md's
    "disagreement is information" and this module's own pre-existing
    per-metric behavior (neither ever fell back past a conflict either)
    both apply identically here; "incomplete" (§ required behavior 2)
    means a period missing data entirely, never a period whose data
    disagrees with itself."""
    if not specs:
        return {}, None, "", ()

    visible_by_label: dict[str, tuple[MetricObservation, ...]] = {}
    for spec in specs:
        observations = metric_observations.research_as_of(spec.metric_id, company_id, as_of)
        visible_by_label[spec.label] = tuple(o for o in observations if o.category in spec.allowed_categories)

    candidate_dates: Optional[set[dt.datetime]] = None
    for spec in specs:
        dates = {o.effective_at for o in visible_by_label[spec.label]}
        candidate_dates = dates if candidate_dates is None else (candidate_dates & dates)
    candidate_dates = candidate_dates or set()

    # Seed evidence with each spec's OWN latest period, independent of
    # whether a coherent cross-spec snapshot exists at all -- preserves
    # this module's pre-existing "partial evidence is still recorded for
    # a blocked evaluation" guarantee (round-2 review) even when, e.g.,
    # one spec has zero observations anywhere and so never contributes
    # any candidate date to the intersection below.
    seen_candidate_ids: set[str] = set()
    for spec in specs:
        observations = visible_by_label[spec.label]
        if observations:
            own_latest = max(o.effective_at for o in observations)
            seen_candidate_ids.update(o.observation_id for o in observations if o.effective_at == own_latest)

    for target_date in sorted(candidate_dates, reverse=True):
        resolved: dict[str, MetricObservation] = {}
        for spec in specs:
            group = [o for o in visible_by_label[spec.label] if o.effective_at == target_date]
            candidate_ids = tuple(sorted(o.observation_id for o in group))
            seen_candidate_ids.update(candidate_ids)
            if _values_conflict([o.reported_value for o in group]):
                category_names = "/".join(sorted(c.value for c in spec.allowed_categories))
                return (
                    {}, _ResolutionReason.VALUE_CONFLICT,
                    f"independent {category_names} {spec.label} observations disagree for accounting "
                    f"period {target_date.isoformat()!r}",
                    tuple(sorted(seen_candidate_ids)),
                )
            representative = sorted(group, key=lambda o: o.observation_id)[0]
            value = representative.reported_value
            if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
                return (
                    {}, _ResolutionReason.NON_NUMERIC,
                    f"{spec.label}'s value for accounting period {target_date.isoformat()!r} is not a finite number",
                    tuple(sorted(seen_candidate_ids)),
                )
            if spec.require_positive and value <= 0:
                return (
                    {}, _ResolutionReason.NON_POSITIVE,
                    f"{spec.label}'s value for accounting period {target_date.isoformat()!r} ({value!r}) must be positive",
                    tuple(sorted(seen_candidate_ids)),
                )
            resolved[spec.label] = representative
        # Every spec resolved cleanly at this exact date -- dates were
        # tried newest first, so this is the freshest complete coherent
        # snapshot; stop searching.
        return resolved, None, "", tuple(sorted(seen_candidate_ids))

    return (
        {}, _ResolutionReason.MISSING,
        "no accounting period has a complete, coherent " + "/".join(spec.label for spec in specs)
        + " snapshot visible as of the query time",
        tuple(sorted(seen_candidate_ids)),
    )


def _resolve_latest_price(
    prices: PriceObservationRepository, security_id: str, as_of: dt.datetime
) -> tuple[Optional[PriceObservation], Optional[_ResolutionReason], str, tuple[str, ...]]:
    """Same (observation, reason, note, candidate_ids) contract as
    `_resolve_fundamentals_snapshot`. Round-2 review: a latest-date group whose
    members agree on price but declare DIFFERENT PriceAdjustmentBasis
    values is itself unusable — picking one member's basis and discarding
    the others' would silently corrupt whichever basis turned out to be
    wrong, exactly the bug Phase 3 fixed for its own basis-consistency
    check (see repricing_engine.py's _group_adjustment_basis). Round-3
    review: only PriceAdjustmentBasis.UNADJUSTED is a suitable basis here
    at all — see _SUITABLE_PRICE_BASES and the module docstring for why
    Phase 3's own "adjusted" bases are wrong for this absolute-price-level
    comparison."""
    observations = prices.research_as_of(security_id, as_of)
    if not observations:
        return None, _ResolutionReason.MISSING, "no price observation is visible for this security as of the query time", ()
    latest_date = max(o.trading_date for o in observations)
    latest_group = [o for o in observations if o.trading_date == latest_date]
    candidate_ids = tuple(sorted(o.observation_id for o in latest_group))
    if _values_conflict([o.close_price for o in latest_group]):
        return (
            None, _ResolutionReason.VALUE_CONFLICT,
            "independent price observations disagree for the latest available trading date", candidate_ids,
        )
    bases = {o.adjustment_basis for o in latest_group}
    if len(bases) != 1:
        return (
            None, _ResolutionReason.BASIS_CONFLICT,
            "independent price observations for the latest available trading date agree on price but "
            "declare different adjustment_basis values", candidate_ids,
        )
    basis = next(iter(bases))
    if basis not in _SUITABLE_PRICE_BASES:
        return (
            None, _ResolutionReason.UNSUITABLE_BASIS,
            f"the latest price's adjustment_basis ({basis.value}) is unsuitable", candidate_ids,
        )
    representative = sorted(latest_group, key=lambda o: o.observation_id)[0]
    if not math.isfinite(representative.close_price):
        return None, _ResolutionReason.NON_NUMERIC, "the latest price is not a finite number", candidate_ids
    return representative, None, "", candidate_ids


# docs/REVENUE_TTM_CONSTRUCTION_REVIEW.md: a PIT-safe TTM revenue base
# (latest FY + current YTD - prior-year comparable YTD, market_data.py's
# `_derive_revenue_ttm`) is a strictly more temporally-coherent base_revenue
# than the annual figure whenever it can be safely constructed -- string
# literals, not an import from market_data.py, deliberately preserving this
# module's existing decoupling from any one data source (mirrors
# `revenue_metric_id: str = "REVENUE"` itself being a bare string default).
_TTM_REVENUE_METRIC_ID = "REVENUE_TTM"
_TTM_DILUTED_SHARES_METRIC_ID = "DILUTED_SHARES_OUTSTANDING_QUARTERLY"
_TTM_REVENUE_LEG_METRIC_IDS = ("REVENUE_QUARTERLY", "REVENUE_YTD_HALF", "REVENUE_YTD_THREE_QUARTER")


def _ttm_leg_conflict(
    metric_observations: MetricObservationRepository, company_id: str, as_of: dt.datetime,
) -> tuple[Optional[str], tuple[str, ...]]:
    """Before silently falling back from an unavailable REVENUE_TTM to
    annual REVENUE, checks whether any ONE of the raw quarterly/YTD leg
    metrics that would have fed a TTM construction disagrees with ITSELF
    (independent claims for the identical period under the SAME metric_id)
    at its own freshest available period. REVENUE_QUARTERLY,
    REVENUE_YTD_HALF, and REVENUE_YTD_THREE_QUARTER are never compared
    against EACH OTHER here even when they share an `effective_at` --
    a quarter-only figure and a year-to-date figure are different
    quantities by design (the entire reason they were split into separate
    metric_ids in the first place) and a numeric difference between them
    is expected, not a conflict. Ingestion (`_derive_revenue_ttm`) already
    refuses to construct REVENUE_TTM when one of its own required legs
    conflicts with itself this way -- but from this engine's side, that
    refusal is indistinguishable from "no TTM data exists at all" unless
    checked explicitly, and a fallback to a different revenue basis must
    never look like nothing was wrong when a real disagreement was found.
    Returns (note, candidate_ids); note is None when no such conflict is
    found -- a genuinely missing TTM, not a concealed one, and the annual
    fallback may proceed."""
    conflicts: list[tuple[dt.datetime, str, tuple[str, ...]]] = []
    for metric_id in _TTM_REVENUE_LEG_METRIC_IDS:
        obs = metric_observations.research_as_of(metric_id, company_id, as_of)
        if not obs:
            continue
        latest = max(o.effective_at for o in obs)
        group = [o for o in obs if o.effective_at == latest]
        if _values_conflict([o.reported_value for o in group]):
            conflicts.append((latest, metric_id, tuple(sorted(o.observation_id for o in group))))
    if not conflicts:
        return None, ()
    latest_date, metric_id, candidate_ids = max(conflicts, key=lambda c: c[0])
    return (
        f"a TTM revenue base was not used because independent {metric_id} observations genuinely disagree "
        f"for accounting period {latest_date.isoformat()!r}",
        candidate_ids,
    )


def _resolve_revenue_preferring_ttm(
    metric_observations: MetricObservationRepository,
    company_id: str,
    as_of: dt.datetime,
    assumptions: ReverseDCFAssumptions,
) -> tuple[dict[str, MetricObservation], Optional[_ResolutionReason], str, tuple[str, ...]]:
    """Prefers a PIT-safe TTM snapshot (REVENUE_TTM + period-end NET_DEBT +
    the discrete quarter's own WeightedAverageNumberOfDilutedSharesOutstanding,
    all sharing one `effective_at` -- exactly the existing snapshot
    resolver's own invariant, unmodified) over the annual REVENUE snapshot,
    falling back to annual ONLY when a TTM snapshot is genuinely
    unavailable -- never when it is blocked by a genuine conflict.
    TTM preference activates only when the caller has not customized
    `revenue_metric_id`/`diluted_shares_metric_id` away from their
    documented defaults, and revenue is not overridden -- an explicit
    caller choice is never silently overridden."""
    prefers_ttm = (
        assumptions.revenue_override is None
        and assumptions.revenue_metric_id == "REVENUE"
        and assumptions.diluted_shares_metric_id == "DILUTED_SHARES_OUTSTANDING"
    )
    net_debt_spec = (
        _FundamentalsSpec(
            "net_debt", assumptions.net_debt_metric_id, False,
            frozenset({MetricValueCategory.FACT, MetricValueCategory.DERIVED}),
        ) if assumptions.net_debt_override is None else None
    )
    shares_overridden = assumptions.diluted_shares_override is not None

    if prefers_ttm:
        ttm_specs = tuple(
            spec for spec in (
                # REVENUE_TTM is DERIVED (a Calculation over three real FACT
                # legs -- docs/ENGINE_SPEC.md Sec3.2, exactly like NET_DEBT),
                # never itself a FACT -- the FACT-only default would silently
                # filter every real REVENUE_TTM observation out here.
                _FundamentalsSpec(
                    "revenue", _TTM_REVENUE_METRIC_ID, False,
                    frozenset({MetricValueCategory.FACT, MetricValueCategory.DERIVED}),
                ),
                net_debt_spec,
                _FundamentalsSpec("diluted_shares", _TTM_DILUTED_SHARES_METRIC_ID, True, _DEFAULT_RESOLVABLE_CATEGORIES)
                if not shares_overridden else None,
            ) if spec is not None
        )
        by_label, reason, note, ids = _resolve_fundamentals_snapshot(metric_observations, company_id, as_of, ttm_specs)
        if reason is None or reason in _CONFLICT_REASONS:
            # Either a real TTM snapshot was resolved, or TTM was
            # attempted and genuinely conflicts -- never silently fall
            # back to annual in the conflicting case: a known
            # disagreement must never be erased by trying a different,
            # unrelated revenue basis.
            return by_label, reason, note, ids
        # `reason` is MISSING (or a data-quality defect unrelated to
        # conflict) -- before falling back, confirm a genuine conflict is
        # not hiding one level down, in the raw legs a TTM construction
        # would have needed but never reached (e.g. ingestion itself
        # already refused to construct REVENUE_TTM for exactly this
        # reason).
        leg_note, leg_ids = _ttm_leg_conflict(metric_observations, company_id, as_of)
        if leg_note is not None:
            return {}, _ResolutionReason.VALUE_CONFLICT, leg_note, tuple(sorted(set(ids) | set(leg_ids)))

    annual_specs = tuple(
        spec for spec in (
            _FundamentalsSpec("revenue", assumptions.revenue_metric_id, False, _DEFAULT_RESOLVABLE_CATEGORIES)
            if assumptions.revenue_override is None else None,
            net_debt_spec,
            _FundamentalsSpec("diluted_shares", assumptions.diluted_shares_metric_id, True, _DEFAULT_RESOLVABLE_CATEGORIES)
            if not shares_overridden else None,
        ) if spec is not None
    )
    return _resolve_fundamentals_snapshot(metric_observations, company_id, as_of, annual_specs)


class ReverseDCFEngine:
    """Orchestrates one deterministic §24/§25 reverse-DCF evaluation.

    Reuses Phase 1's MetricObservationRepository (for revenue/net_debt/
    diluted shares — company "fundamentals" facts, §17) and Phase 3's
    PriceObservationRepository (for market_price) directly, unmodified —
    the same "build on the frozen foundation" pattern every phase has
    used. Never imports investment_engine.change_discovery.
    """

    def __init__(
        self,
        *,
        metric_observations: MetricObservationRepository,
        prices: PriceObservationRepository,
        data_health: DataHealthRunRepository,
        expectations_gaps: ExpectationsGapRepository,
        methodology_version: str,
        run_id: str,
    ) -> None:
        self._metric_observations = metric_observations
        self._prices = prices
        self._data_health = data_health
        self._expectations_gaps = expectations_gaps
        self._methodology_version = methodology_version
        self._run_id = run_id
        self._seq = 0

    def evaluate(
        self,
        *,
        company_id: str,
        security_id: str,
        as_of: dt.datetime,
        assumptions: ReverseDCFAssumptions,
        detected_at: Optional[dt.datetime] = None,
    ) -> ExpectationsGap:
        require_timezone_aware("as_of", as_of)
        detected_at = detected_at if detected_at is not None else as_of
        require_timezone_aware("detected_at", detected_at)

        # AmbiguousRevisionError from any repository call below is
        # deliberately never caught here — a genuine simultaneous-revision
        # ambiguity must propagate, not be silently absorbed (same
        # invariant every prior phase preserves).
        health_run = self._data_health.latest_as_of(as_of)
        data_health_status = health_run.status if health_run is not None else None
        if data_health_status is DataHealthStatus.INVALID:
            return self._store(
                company_id=company_id, security_id=security_id, as_of=as_of, detected_at=detected_at,
                assumptions=assumptions, gap_status=GapStatus.DATA_UNHEALTHY, data_health_status=data_health_status,
                market_price=None, market_price_source_id=None, evidence=(),
                uncertainty=SolverDiagnostics(False, 0, None, None, None, "blocked: data health is INVALID"),
            )

        # Round-6 review (accounting-period/snapshot selection): revenue,
        # net_debt, and diluted_shares are resolved JOINTLY, as a single
        # accounting-period snapshot, not independently -- see
        # `_resolve_fundamentals_snapshot`'s own docstring. Only the
        # fundamentals NOT bypassed by a caller override are searched; an
        # overridden input contributes its raw value directly and is
        # exempt from snapshot selection entirely (the caller's own
        # already-accepted responsibility, matching this module's
        # existing currency-unit-consistency precedent).
        #
        # docs/REVENUE_TTM_CONSTRUCTION_REVIEW.md: `_resolve_revenue_preferring_ttm`
        # additionally prefers a PIT-safe TTM snapshot over the annual one
        # when available, falling back to annual only when TTM is
        # genuinely unavailable (never when it is blocked by a genuine
        # conflict) -- it returns the identical (by_label, reason, note,
        # ids) shape `_resolve_fundamentals_snapshot` always has, so
        # nothing below this call changes.
        fundamentals_by_label, fundamentals_reason, fundamentals_note, fundamentals_ids = _resolve_revenue_preferring_ttm(
            self._metric_observations, company_id, as_of, assumptions,
        )
        revenue_obs = fundamentals_by_label.get("revenue")
        net_debt_obs = fundamentals_by_label.get("net_debt")
        shares_obs = fundamentals_by_label.get("diluted_shares")
        # `fundamentals_reason` is None either because every spec resolved
        # (all three of revenue_obs/net_debt_obs/shares_obs that were
        # actually searched for are now non-None) or because there was
        # nothing to search (every fundamental overridden) -- in neither
        # case should the per-input `resolutions` entries below report a
        # failure for an input that was never overridden but also never
        # searched (impossible: every non-overridden input is always in
        # `fundamentals_specs`). When `fundamentals_reason` IS set, it
        # applies identically to every non-overridden fundamental, since
        # they were resolved as one joint snapshot, not independently.
        revenue_reason = fundamentals_reason if revenue_obs is None and assumptions.revenue_override is None else None
        revenue_note = fundamentals_note if revenue_reason is not None else ""
        revenue_ids = fundamentals_ids if revenue_reason is not None else ()
        net_debt_reason = fundamentals_reason if net_debt_obs is None and assumptions.net_debt_override is None else None
        net_debt_note = fundamentals_note if net_debt_reason is not None else ""
        net_debt_ids = fundamentals_ids if net_debt_reason is not None else ()
        shares_reason = fundamentals_reason if shares_obs is None and assumptions.diluted_shares_override is None else None
        shares_note = fundamentals_note if shares_reason is not None else ""
        shares_ids = fundamentals_ids if shares_reason is not None else ()

        price_obs: Optional[PriceObservation] = None
        price_reason: Optional[_ResolutionReason] = None
        price_note = ""
        price_ids: tuple[str, ...] = ()
        if assumptions.market_price_override is None:
            price_obs, price_reason, price_note, price_ids = _resolve_latest_price(self._prices, security_id, as_of)

        resolutions = [
            ("revenue", revenue_obs, revenue_reason, revenue_note, revenue_ids, assumptions.revenue_override),
            ("net_debt", net_debt_obs, net_debt_reason, net_debt_note, net_debt_ids, assumptions.net_debt_override),
            (
                "diluted_shares", shares_obs, shares_reason, shares_note, shares_ids,
                assumptions.diluted_shares_override,
            ),
            ("market_price", price_obs, price_reason, price_note, price_ids, assumptions.market_price_override),
        ]

        # Round-2 review: control flow is now driven by the typed
        # _ResolutionReason each helper returns, never by substring
        # matching on a human-readable note. Evidence is preserved even
        # for a FAILED resolution — the candidate observation_ids that
        # were actually considered (e.g. both sides of a basis conflict)
        # are recorded, not just the ones that successfully resolved.
        failed = [(name, reason, note, ids) for name, obs, reason, note, ids, override in resolutions if obs is None and override is None]
        conflict_entry = next((entry for entry in failed if entry[1] in _CONFLICT_REASONS), None)
        blocking_entry = conflict_entry or (failed[0] if failed else None)

        evidence_ids: set[str] = set()
        for _name, obs, _reason, _note, ids, override in resolutions:
            if override is not None:
                continue
            if obs is not None:
                evidence_ids.add(obs.observation_id)
            else:
                evidence_ids.update(ids)
        evidence_so_far = tuple(sorted(evidence_ids))

        if blocking_entry is not None:
            _name, _reason, note, _ids = blocking_entry
            gap_status = GapStatus.CONFLICTING_EVIDENCE if conflict_entry is not None else GapStatus.INSUFFICIENT_EVIDENCE
            if assumptions.market_price_override is not None:
                blocked_market_price = assumptions.market_price_override
            elif price_obs is not None:
                blocked_market_price = price_obs.close_price
            else:
                blocked_market_price = None
            return self._store(
                company_id=company_id, security_id=security_id, as_of=as_of, detected_at=detected_at,
                assumptions=assumptions, gap_status=gap_status, data_health_status=data_health_status,
                market_price=blocked_market_price,
                market_price_source_id=price_obs.observation_id if price_obs else None,
                evidence=evidence_so_far,
                uncertainty=SolverDiagnostics(False, 0, None, None, None, f"blocked: {note}"),
            )

        # Coherence is now structural, not verified after the fact: since
        # revenue/net_debt/diluted_shares were resolved as ONE joint
        # snapshot search (`_resolve_fundamentals_snapshot`, round-6
        # review), reaching this point with all three non-overridden
        # inputs successfully resolved already guarantees they share the
        # identical accounting `effective_at` -- there is no longer a
        # separate post-hoc equality check to run. (Round-5 review
        # originally added exactly this kind of check here, comparing
        # each independently-resolved input's `effective_at` after the
        # fact; round-6 replaced independent-then-verify with the
        # snapshot search itself, which cannot produce an incoherent
        # result in the first place.)
        base_revenue = assumptions.revenue_override if assumptions.revenue_override is not None else revenue_obs.reported_value
        net_debt = assumptions.net_debt_override if assumptions.net_debt_override is not None else net_debt_obs.reported_value
        diluted_shares = assumptions.diluted_shares_override if assumptions.diluted_shares_override is not None else shares_obs.reported_value
        market_price = assumptions.market_price_override if assumptions.market_price_override is not None else price_obs.close_price
        market_price_source_id = price_obs.observation_id if (price_obs is not None and assumptions.market_price_override is None) else None

        # Valuation-date freshness metadata (docs/VALUATION_DATE_FRESHNESS_AUDIT.md):
        # revenue_obs/net_debt_obs/shares_obs share one effective_at by
        # construction whenever they are real (non-overridden) observations
        # (the joint snapshot search above), so any one of them anchors the
        # accounting period this evaluation actually rests on; None only
        # when every fundamental was overridden (a pure hypothetical
        # evaluation with no real accounting period at all).
        fundamentals_effective_at = next(
            (obs.effective_at for obs in (revenue_obs, net_debt_obs, shares_obs) if obs is not None), None
        )
        # PriceObservation.trading_date is a plain dt.date; converted to a
        # timezone-aware midnight-UTC datetime for the same reason
        # `_period_effective_at` (market_data.py) already converts XBRL
        # period-end date strings the identical way -- an existing, not a
        # new, convention for representing a date as an effective_at.
        market_price_effective_at = (
            dt.datetime.combine(price_obs.trading_date, dt.time.min, tzinfo=dt.timezone.utc)
            if price_obs is not None else None
        )
        valuation_date_gap_days: Optional[int] = None
        if fundamentals_effective_at is not None:
            reference_date = market_price_effective_at if market_price_effective_at is not None else as_of
            valuation_date_gap_days = (reference_date - fundamentals_effective_at).days

        def value_fn(x: float, *, override_assumptions: ReverseDCFAssumptions = assumptions) -> float:
            return _value_for_target(
                x, target_variable=override_assumptions.target_variable, base_revenue=base_revenue,
                assumptions=override_assumptions, net_debt=net_debt, diluted_shares=diluted_shares,
            )

        solved_x, gap_status, diagnostics = _solve_bisection(
            value_fn, lower=assumptions.lower_bound, upper=assumptions.upper_bound, target_value=market_price,
            tolerance=assumptions.solver_tolerance, max_iterations=assumptions.max_iterations,
            monotonicity_check_points=assumptions.monotonicity_check_points,
        )

        sensitivity_ranges = self._compute_sensitivity(
            assumptions=assumptions, base_revenue=base_revenue, net_debt=net_debt, diluted_shares=diluted_shares,
            market_price=market_price,
        )

        return self._store(
            company_id=company_id, security_id=security_id, as_of=as_of, detected_at=detected_at,
            assumptions=assumptions, gap_status=gap_status, data_health_status=data_health_status,
            market_price=market_price, market_price_source_id=market_price_source_id,
            evidence=evidence_so_far, uncertainty=diagnostics, solved_x=solved_x,
            base_revenue=base_revenue, net_debt=net_debt, diluted_shares=diluted_shares,
            sensitivity_ranges=sensitivity_ranges,
            fundamentals_effective_at=fundamentals_effective_at,
            market_price_effective_at=market_price_effective_at,
            valuation_date_gap_days=valuation_date_gap_days,
        )

    def _compute_sensitivity(
        self, *, assumptions: ReverseDCFAssumptions, base_revenue: float, net_debt: float, diluted_shares: float,
        market_price: float,
    ) -> tuple[SensitivityPoint, ...]:
        points: list[SensitivityPoint] = []
        for assumption_name, alt_values in assumptions.sensitivity_perturbations.items():
            for alt_value in alt_values:
                try:
                    perturbed = _replace_fixed_assumption(assumptions, assumption_name, alt_value)
                except ReverseDCFConfigurationError:
                    # A perturbation that makes the assumptions
                    # self-contradictory (e.g. pushing discount_rate down
                    # to/through terminal_growth) is reported AS a
                    # sensitivity finding, not a crash — this is exactly
                    # the case GapStatus.INFEASIBLE_ASSUMPTIONS exists for.
                    points.append(
                        SensitivityPoint(
                            perturbed_assumption=assumption_name, perturbed_value=alt_value,
                            resulting_status=GapStatus.INFEASIBLE_ASSUMPTIONS, resulting_solved_value=None,
                        )
                    )
                    continue

                def perturbed_value_fn(x: float, *, _perturbed: ReverseDCFAssumptions = perturbed) -> float:
                    return _value_for_target(
                        x, target_variable=_perturbed.target_variable, base_revenue=base_revenue,
                        assumptions=_perturbed, net_debt=net_debt, diluted_shares=diluted_shares,
                    )

                solved_x, status, _diagnostics = _solve_bisection(
                    perturbed_value_fn, lower=perturbed.lower_bound, upper=perturbed.upper_bound,
                    target_value=market_price, tolerance=perturbed.solver_tolerance,
                    max_iterations=perturbed.max_iterations,
                    monotonicity_check_points=perturbed.monotonicity_check_points,
                )
                points.append(
                    SensitivityPoint(
                        perturbed_assumption=assumption_name, perturbed_value=alt_value, resulting_status=status,
                        resulting_solved_value=solved_x if status is GapStatus.SOLVED else None,
                    )
                )
        return tuple(points)

    def _store(
        self,
        *,
        company_id: str,
        security_id: str,
        as_of: dt.datetime,
        detected_at: dt.datetime,
        assumptions: ReverseDCFAssumptions,
        gap_status: GapStatus,
        data_health_status,
        market_price: Optional[float],
        market_price_source_id: Optional[str],
        evidence: tuple[str, ...],
        uncertainty: SolverDiagnostics,
        solved_x: Optional[float] = None,
        base_revenue: Optional[float] = None,
        net_debt: Optional[float] = None,
        diluted_shares: Optional[float] = None,
        sensitivity_ranges: tuple[SensitivityPoint, ...] = (),
        fundamentals_effective_at: Optional[dt.datetime] = None,
        market_price_effective_at: Optional[dt.datetime] = None,
        valuation_date_gap_days: Optional[int] = None,
    ) -> ExpectationsGap:
        self._seq += 1
        gap_id = f"{self._run_id}-gap-{self._seq}"

        implied_revenue_growth: Optional[float] = None
        implied_margin: Optional[float] = None
        implied_terminal_growth: Optional[float] = None
        solved_variable: Optional[TargetVariable] = None

        if gap_status is GapStatus.SOLVED:
            solved_variable = assumptions.target_variable
            field_name = _TARGET_TO_GAP_FIELD[assumptions.target_variable]
            values = {
                "implied_revenue_growth": assumptions.fixed_revenue_growth,
                "implied_margin": assumptions.fixed_fcf_margin,
                "implied_terminal_growth": assumptions.fixed_terminal_growth,
            }
            values[field_name] = solved_x
            implied_revenue_growth = values["implied_revenue_growth"]
            implied_margin = values["implied_margin"]
            implied_terminal_growth = values["implied_terminal_growth"]

        identifiability: Optional[IdentifiabilityAssessment] = assess_identifiability(
            target_variable=assumptions.target_variable,
            solved=gap_status is GapStatus.SOLVED,
            solved_x=solved_x,
            model_applicability_assessment=assumptions.model_applicability_assessment,
            model_applicability_rationale=assumptions.model_applicability_rationale,
            materiality_threshold=assumptions.identifiability_materiality_threshold,
            sensitivity_ranges=sensitivity_ranges,
        )

        assumptions_record: Mapping[str, Any] = deep_freeze(
            {
                "target_variable": assumptions.target_variable.value,
                "lower_bound": assumptions.lower_bound,
                "upper_bound": assumptions.upper_bound,
                "discount_rate": assumptions.discount_rate,
                "forecast_years": assumptions.forecast_years,
                "fixed_revenue_growth": assumptions.fixed_revenue_growth,
                "fixed_fcf_margin": assumptions.fixed_fcf_margin,
                "fixed_terminal_growth": assumptions.fixed_terminal_growth,
                "revenue_metric_id": assumptions.revenue_metric_id,
                "net_debt_metric_id": assumptions.net_debt_metric_id,
                "diluted_shares_metric_id": assumptions.diluted_shares_metric_id,
                "solver_tolerance": assumptions.solver_tolerance,
                "max_iterations": assumptions.max_iterations,
                "monotonicity_check_points": assumptions.monotonicity_check_points,
                "base_revenue": base_revenue,
                "net_debt": net_debt,
                "diluted_shares": diluted_shares,
            }
        )

        gap = ExpectationsGap(
            expectations_gap_id=gap_id,
            run_id=self._run_id,
            methodology_version=self._methodology_version,
            model_name=MODEL_NAME,
            company_id=company_id,
            security_id=security_id,
            as_of_time=as_of,
            detected_at=detected_at,
            market_price=market_price,
            market_price_source_id=market_price_source_id,
            target_variable=assumptions.target_variable,
            solved_variable=solved_variable,
            implied_revenue_growth=implied_revenue_growth,
            implied_margin=implied_margin,
            implied_terminal_growth=implied_terminal_growth,
            other_implied_variables={},
            consensus_forecast=None,
            internal_base_case=None,
            implied_vs_consensus=None,
            implied_vs_internal=None,
            consensus_and_internal_status=ValuationConsensusStatus.NOT_YET_ASSESSED,
            sensitivity_ranges=sensitivity_ranges,
            evidence=evidence,
            assumptions=assumptions_record,
            uncertainty=uncertainty,
            gap_status=gap_status,
            data_health_status=data_health_status,
            identifiability=identifiability,
            fundamentals_effective_at=fundamentals_effective_at,
            market_price_effective_at=market_price_effective_at,
            valuation_date_gap_days=valuation_date_gap_days,
        )
        self._expectations_gaps.add(gap)
        return gap


def _replace_fixed_assumption(
    assumptions: ReverseDCFAssumptions, name: str, value: float
) -> ReverseDCFAssumptions:
    from dataclasses import replace

    return replace(assumptions, **{name: value})
