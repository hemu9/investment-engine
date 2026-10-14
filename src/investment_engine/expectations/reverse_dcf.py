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

S0b-2 (2026-10-08; docs/METHOD_CHANGE_RFC_QUALITY_FIRST_CAPITAL_ALLOCATION.md,
owner decision D13): the fundamentals are ONE coherent accounting-period
snapshot, never three independently-"latest" values.

  - Before this change each of revenue, net_debt and diluted_shares was
    resolved independently as "latest as of `as_of`", and nothing compared
    their period-ends. Live Expectations Experiment #001 (unmerged doc,
    commit `4ba729f`) found that both of its "SOLVED" companies combined
    2026 revenue and shares with net debt from 2013.
  - The snapshot anchor is the latest reported period-end among the
    repository-resolved DURATION inputs (revenue, diluted shares), under
    this query's RESEARCH_AS_OF visibility. Every repository-resolved
    fundamental must have an observation dated to EXACTLY that period-end.
    That equality is a structural GAAP fact, not a tolerance: an annual
    filing's income statement (revenue) and its diluted weighted-average
    share figure both cover the fiscal period ENDING on that date, and its
    balance sheet (net debt's components) is dated to it.
  - DILUTED_SHARES_OUTSTANDING is a weighted AVERAGE over that fiscal
    period, not a period-end or current share count. Dividing equity value
    at the valuation date by it is a disclosed approximation of this model.
    Any issuance or buybacks since the averaging period are not reflected.
  - Accounting period is not data freshness. The snapshot is the latest
    REPORTED period, so it is coherent; that does not make it recent. A
    coherent annual snapshot can be many months old, and newer interim
    (10-Q) periods may exist that this annual model does not use.
    `fundamentals_effective_at` records the accounting period;
    `valuation_date_gap_days` records how old it is at the price date. No
    freshness threshold is applied; none is approved.
  - S0b-7 freshness disclosure (metadata only; owner authorization
    2026-10-09). `latest_unused_interim_period_end` names the newest
    reported quarter-only interim period-end, public under
    RESEARCH_AS_OF(as_of), that is later than the snapshot and therefore
    unused (see `_latest_unused_interim_period_end`), and
    `ExpectationsGap.market_price_age_days` derives the price's age at
    as_of. Neither changes any input, the solve, sensitivities, conflict
    handling or gap_status, and neither is a threshold or refusal.
    `interim_freshness_provenance` (S0b-7 repair) is the evidence anchor for
    the date: the outcome, the reason, the rule version and the supporting
    observation ids.
  - An input with no observation at the anchor yields
    `_ResolutionReason.INCOHERENT_SNAPSHOT` -> `GapStatus.INSUFFICIENT_EVIDENCE`,
    and the note names both dates. There is deliberately NO fallback to an
    older "complete" period: that would re-create the staleness defect
    (the excluded commit `af73eac` did exactly that).
  - A NEWER balance sheet (a later quarter-end NET_DEBT) does not
    invalidate a coherent annual snapshot: net_debt is resolved AT the
    anchor, not "latest".
  - Overridden inputs remain exempt, exactly as before.

Annual-period RFC stage 1 (docs/METHOD_CHANGE_RFC_ANNUAL_PERIOD_RECOGNITION_
52_53_WEEK.md, D4/D5; owner approval 2026-10-10). Revenue and diluted shares
resolved from GOVERNED observations (SEC XBRL duration facts of the covered
metrics, `period_identity.requires_period_identity`) need a verified
`ReportedPeriodIdentity` that this engine resolves itself, under
RESEARCH_AS_OF(as_of) -- the only mode this engine reads:
  - missing identity (no `period_identities` repository, or no visible
    verified record), or a group mixing governed and non-governed members:
    `_ResolutionReason.MISSING_PERIOD_IDENTITY` -> INSUFFICIENT_EVIDENCE;
  - differing values keep VALUE_CONFLICT; equal values whose verified
    identities differ in period start, end, kind or unit:
    `_ResolutionReason.REPORTED_IDENTITY_CONFLICT` -> CONFLICTING_EVIDENCE,
    with every candidate id kept;
  - revenue's (start, end) must equal diluted shares' when both are governed
    and repository-resolved; a mismatch with the same end is
    INCOHERENT_SNAPSHOT, naming the period start, with both groups' ids;
  - the approved base policy: 363-, 364/365- and 366-day ANNUAL bases are
    consumable (366 keeps its treatment); a 370-day (53-week) base is refused
    as UNSUITABLE_BASIS, with no older anchor substituted (reachable since
    classification rule version 2, stage 2);
  - an override carries no identity and never waives the other input's
    checks; NET_DEBT is not governed; the TTM guard is unchanged.
Without a `documents` repository a covered-metric FACT cannot be shown to be
non-governed, so it is treated as governed (fail closed).

Net-debt N2 (docs/METHOD_CHANGE_RFC_NET_DEBT_N2_COMPONENT_VARIANTS.md, owner
approval 2026-10-13, §11; see the net-debt section below). Chunk-bound debt
and cash component evidence is verified through a read-only chunk store,
reported values are compared exactly under a unit matrix, and every
valuation-fidelity check performed (N2-ALT-8) is recorded in the stored
evaluation's notes. Valuation arithmetic stays float.
"""

from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Any, Mapping, Optional, Union

from investment_engine._immutable import deep_freeze
from investment_engine.expectations.enums import GapStatus, TargetVariable
from investment_engine.expectations.errors import ReverseDCFConfigurationError
from investment_engine.expectations.expectations_gap import (
    ExpectationsGap,
    ExpectationsGapRepository,
    InterimFreshnessOutcome,
    InterimFreshnessProvenance,
    SensitivityPoint,
    SolverDiagnostics,
)
from investment_engine.expectations.identifiability import IdentifiabilityAssessment, assess_identifiability
from investment_engine.point_in_time.data_health import DataHealthRunRepository, DataHealthStatus
from investment_engine.point_in_time.documents import SourceChunkRepository, SourceDocumentRepository
from investment_engine.point_in_time.errors import AmbiguousRevisionError
from investment_engine.point_in_time.metrics import (
    MetricObservation,
    MetricObservationRepository,
    MetricValueCategory,
)
from investment_engine.point_in_time.net_debt_components import (
    CASH_PRIORITY,
    COMPONENT_METRIC_IDS,
    DEBT_COMPONENT_IDS,
    DEBT_REPRESENTATIONS,
    DEBT_TOTAL_LONGTERM_AND_SHORTTERM,
    LONG_TERM_DEBT_CROSS_CHECK,
    R1_COMBINED_TOTAL,
    is_finite_number,
)
from investment_engine.point_in_time.net_debt_variants import (
    Comparison,
    FidelityCheck,
    InstantVariantFailure,
    ReportedQuantity,
    VerifiedInstantVariant,
    check_valuation_fidelity,
    compare_component_claims,
    compare_quantities,
    component_quantity,
    observation_quantity,
    quantity_total,
    verify_instant_variant,
)
from investment_engine.point_in_time.period_identity import (
    SEC_XBRL_FILING_SOURCE_TYPE,
    AnnualBasePolicy,
    GroupPeriodIdentityStatus,
    ReportedPeriodIdentity,
    ReportedPeriodIdentityRepository,
    ReportedPeriodKind,
    annual_base_policy,
    assess_group_period_identity,
)
from investment_engine.point_in_time.temporal import AsOfMode, require_timezone_aware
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

# S0b-6 (U6): the TTM revenue metric `point_in_time.market_data` derives
# (`REVENUE_TTM_METRIC_ID`; equality is pinned by a test). Defined here
# rather than imported, so this deterministic engine does not depend on the
# network-fetching acquisition module.
_TTM_REVENUE_METRIC_ID = "REVENUE_TTM"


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
    # S0b-2: the input exists, but not at the snapshot's exact period-end.
    # An insufficiency, never a conflict (no two claims disagree).
    INCOHERENT_SNAPSHOT = "INCOHERENT_SNAPSHOT"
    # Annual-period RFC stage 1 (D4): a governed input group without a usable,
    # verified period identity -- an insufficiency.
    MISSING_PERIOD_IDENTITY = "MISSING_PERIOD_IDENTITY"
    # Annual-period RFC stage 1 (D4): equal values whose verified identities
    # differ (period start, end, kind or unit) -- a conflict.
    REPORTED_IDENTITY_CONFLICT = "REPORTED_IDENTITY_CONFLICT"
    # Net-debt contract (owner authorization 2026-10-12; RFC
    # docs/METHOD_CHANGE_RFC_NET_DEBT_COMBINED_TOTAL_SCOPE.md §3.3-§3.5, §11):
    # every visible net-debt candidate at the period failed consumer
    # validation (C1) and none may supply the value -- an insufficiency.
    NET_DEBT_NOT_REVALIDATED = "NET_DEBT_NOT_REVALIDATED"
    # N1b: a visible combined debt total differs from a validated candidate's
    # debt sum. No claim that the two are the same quantity is made -- an
    # insufficiency, never a conflict.
    UNRECONCILED_COMBINED_DEBT_TOTAL = "UNRECONCILED_COMBINED_DEBT_TOTAL"
    # N1b: a filing that reports a combined total also reports cash under the
    # same concept as a validated candidate, with a different value -- a
    # conflict (same concept, date and company).
    CASH_VALUE_CONFLICT = "CASH_VALUE_CONFLICT"
    # N2 (owner approval 2026-10-13; RFC
    # docs/METHOD_CHANGE_RFC_NET_DEBT_N2_COMPONENT_VARIANTS.md §3.13-§3.15, §11).
    # Each is an insufficiency, never a conflict: comparability or exactness
    # could not be established, or the value cannot be supplied faithfully.
    # Net-debt candidates in different recorded units.
    NET_DEBT_CANDIDATES_NOT_COMPARABLE = "NET_DEBT_CANDIDATES_NOT_COMPARABLE"
    # Net-debt candidates equal only to a correctly rounded conversion of a
    # recorded exact amount.
    NET_DEBT_EXACT_COMPARISON_UNESTABLISHED = "NET_DEBT_EXACT_COMPARISON_UNESTABLISHED"
    # A visible combined total in a recorded unit different from the validated
    # debt sum's.
    COMBINED_TOTAL_NOT_COMPARABLE = "COMBINED_TOTAL_NOT_COMPARABLE"
    # A combined total or same-concept cash equal to the validated figure only
    # as floats.
    EXACT_COMPARISON_UNESTABLISHED = "EXACT_COMPARISON_UNESTABLISHED"
    # Cash policy A: same-concept cash in a different recorded unit, in a
    # filing whose combined total is compared.
    COMBINED_TOTAL_FILING_CASH_NOT_COMPARABLE = "COMBINED_TOTAL_FILING_CASH_NOT_COMPARABLE"
    # N2-ALT-8: a permitted candidate with verified exact provenance whose
    # stored float is not the correctly rounded value of its exact amount.
    NET_DEBT_VALUATION_FLOAT_NOT_FAITHFUL = "NET_DEBT_VALUATION_FLOAT_NOT_FAITHFUL"


_CONFLICT_REASONS = {
    _ResolutionReason.VALUE_CONFLICT, _ResolutionReason.BASIS_CONFLICT, _ResolutionReason.REPORTED_IDENTITY_CONFLICT,
    _ResolutionReason.CASH_VALUE_CONFLICT,
}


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
        # _resolve_latest_metric_fact's require_positive handling).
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

# S0b-7: the approved quarter-only interim metrics, as produced by
# `point_in_time.market_data`'s period classification
# (`REVENUE_QUARTERLY_METRIC_ID`, `DILUTED_SHARES_QUARTERLY_METRIC_ID`;
# equality is pinned by a test). Defined here rather than imported, so this
# deterministic engine does not depend on the network-fetching acquisition
# module. Balance-sheet instants such as NET_DEBT are deliberately absent: an
# instant's date never demonstrates an interim reporting period.
_INTERIM_PERIOD_METRIC_IDS: tuple[str, ...] = ("REVENUE_QUARTERLY", "DILUTED_SHARES_OUTSTANDING_QUARTERLY")


_INTERIM_DERIVATION_RULE = "S0B7_LATEST_UNUSED_INTERIM_PERIOD_END"
# Version 2 (S0b-7 repair): candidates are scoped to eligible lineages before
# revision resolution; unusable period dates and revision ties are recorded as
# outcomes rather than lost.
_INTERIM_DERIVATION_RULE_VERSION = "2"


def _interim_provenance(outcome: InterimFreshnessOutcome, reason: str, **fields: Any) -> InterimFreshnessProvenance:
    return InterimFreshnessProvenance(
        outcome=outcome, reason=reason, derivation_rule=_INTERIM_DERIVATION_RULE,
        derivation_rule_version=_INTERIM_DERIVATION_RULE_VERSION, **fields,
    )


def _latest_unused_interim_period_end(
    metric_observations: MetricObservationRepository, company_id: str, as_of: dt.datetime,
    snapshot_period_end: dt.datetime,
) -> tuple[Optional[dt.datetime], InterimFreshnessProvenance]:
    """S0b-7 freshness disclosure (rule version 2): the latest period-end,
    strictly later than `snapshot_period_end` and no later than `as_of`, of
    a FACT quarter-only interim observation visible under
    RESEARCH_AS_OF(`as_of`), together with its evidence anchor.

    Visibility rests only on each observation's own `publicly_available_at`
    (the latest plausible public time, per docs/data_model.md §2.1/§9.1),
    never on `recorded_at`, `source_published_at` or `effective_at`. The
    candidates are scoped to eligible lineages (company, interim metric,
    FACT, a usable date in the window) BEFORE revision resolution. A tied
    historical, future-period or DERIVED lineage therefore cannot block the
    disclosure. A future version cannot either, since resolution only
    considers versions public by `as_of`.

    Metadata only: the result never feeds the valuation. Outcomes, in
    precedence order:
    - REVISION_AMBIGUITY: a revision tie among eligible candidates. No
      winner is chosen.
    - UNUSABLE_PERIOD_DATE: a visible interim FACT whose `effective_at` is
      not a timezone-aware datetime. It cannot be compared with the window,
      and no timezone is guessed.
    - ESTABLISHED.
    - NO_QUALIFYING_EVIDENCE: which is not proof that no newer filing
      exists.

    Only AmbiguousRevisionError from these freshness queries is caught.
    Ties in valuation inputs still propagate."""
    eligible: list[MetricObservation] = []
    ambiguous: list[str] = []
    contexts: list[str] = []
    unusable: list[str] = []
    for metric_id in _INTERIM_PERIOD_METRIC_IDS:
        try:
            eligible.extend(metric_observations.research_as_of_period_window(
                metric_id, company_id, as_of, category=MetricValueCategory.FACT,
                after=snapshot_period_end, not_after=as_of,
            ))
        except AmbiguousRevisionError as exc:
            ambiguous.append(metric_id)
            contexts.append(f"{metric_id}: {exc}")
        try:
            undated = metric_observations.research_as_of_unusable_period_dates(
                metric_id, company_id, as_of, category=MetricValueCategory.FACT,
            )
        except AmbiguousRevisionError:
            # Every version in these lineages has the same unusable date, so the
            # tie only hides which version is current. The date is unusable either way.
            undated = (None,)
        if undated:
            unusable.append(metric_id)
    if ambiguous:
        return None, _interim_provenance(
            InterimFreshnessOutcome.REVISION_AMBIGUITY,
            "a revision tie among eligible interim candidates visible under RESEARCH_AS_OF prevents establishing "
            "the latest unused interim period-end; no winner is chosen",
            affected_metric_ids=tuple(ambiguous), error_context="; ".join(contexts),
        )
    if unusable:
        return None, _interim_provenance(
            InterimFreshnessOutcome.UNUSABLE_PERIOD_DATE,
            "a visible interim FACT observation has an effective_at that is not a timezone-aware datetime, so it "
            "cannot be compared with the snapshot period-end; no timezone is guessed",
            affected_metric_ids=tuple(unusable),
        )
    if not eligible:
        return None, _interim_provenance(
            InterimFreshnessOutcome.NO_QUALIFYING_EVIDENCE,
            "no FACT quarter-only interim observation later than the snapshot period-end was public by as_of; "
            "this does not show that no newer filing exists",
        )
    latest = max(o.effective_at for o in eligible)
    supporting = tuple(sorted(o.observation_id for o in eligible if o.effective_at == latest))
    return latest, _interim_provenance(
        InterimFreshnessOutcome.ESTABLISHED,
        f"latest interim period-end later than the snapshot, public by as_of, from {len(supporting)} supporting "
        "observation(s); their values are not compared and they are not independent corroboration",
        supporting_observation_ids=supporting,
    )


def validate_interim_freshness_provenance(
    gap: ExpectationsGap, metric_observations: MetricObservationRepository,
) -> None:
    """Check a gap's freshness evidence anchor against the real observations.
    Every supporting id must resolve to an observation of the gap's company,
    of an approved interim metric, FACT, at exactly the disclosed period-end,
    and public by `as_of_time`. Affected metric ids must be interim metrics.
    Raises ValueError on any mismatch. A gap without provenance is not
    checked: its provenance was not captured."""
    provenance = gap.interim_freshness_provenance
    if provenance is None:
        return
    if not set(provenance.affected_metric_ids) <= set(_INTERIM_PERIOD_METRIC_IDS):
        raise ValueError(f"affected_metric_ids {provenance.affected_metric_ids!r} are not approved interim metrics")
    for observation_id in provenance.supporting_observation_ids:
        observation = metric_observations.get(observation_id)
        problems = []
        if observation is None:
            problems.append("does not exist")
        else:
            if observation.company_id != gap.company_id:
                problems.append(f"company {observation.company_id!r} != {gap.company_id!r}")
            if observation.metric_id not in _INTERIM_PERIOD_METRIC_IDS:
                problems.append(f"metric {observation.metric_id!r} is not an interim metric")
            if observation.category is not MetricValueCategory.FACT:
                problems.append(f"category {observation.category.value} is not FACT")
            if observation.effective_at != gap.latest_unused_interim_period_end:
                problems.append("period-end differs from the disclosed date")
            if observation.publicly_available_at > gap.as_of_time:
                problems.append("not public by as_of_time")
        if problems:
            raise ValueError(f"supporting observation {observation_id!r}: {'; '.join(problems)}")


def _resolve_latest_metric_fact(
    metric_observations: MetricObservationRepository,
    metric_id: str,
    company_id: str,
    as_of: dt.datetime,
    *,
    require_positive: bool = False,
    allowed_categories: frozenset = _DEFAULT_RESOLVABLE_CATEGORIES,
) -> tuple[Optional[MetricObservation], Optional[_ResolutionReason], str, tuple[str, ...]]:
    """Returns (observation, reason, note, candidate_ids). `observation` is
    None if the metric could not be resolved to a single usable value;
    `reason`/`note` explain why — only ever consulted when `observation`
    is None. `candidate_ids` names every observation_id that was actually
    considered for the latest period, populated on BOTH success and
    failure, so a caller can preserve evidence even for a blocked
    evaluation (round-2 review).

    `allowed_categories` defaults to FACT only, unchanged from round-1
    through this module's original construction. A caller may widen this
    to also accept `MetricValueCategory.DERIVED` for a specific input --
    per `docs/ENGINE_SPEC.md` §3.2, a deterministic, reproducible
    "Calculation" over Fact inputs (e.g. net_debt = long_term_debt +
    current_debt - cash) is its own legitimate, separately-named category,
    not a Fact, and not untrustworthy merely for being computed: `DERIVED`
    observations already carry their own `derivation.input_observation_ids`
    (each independently validated to resolve to real, already-stored
    observations at `add()` time, `metrics.py`'s own `_validate_provenance`)
    and `formula`/`methodology_version`, giving the identical audit trail a
    FACT's `source_id` gives. Widening this set is the caller's explicit,
    per-input decision -- this function itself never assumes DERIVED is
    interchangeable with FACT for every metric."""
    facts = _visible_facts(metric_observations, metric_id, company_id, as_of, allowed_categories)
    if not facts:
        category_names = "/".join(sorted(c.value for c in allowed_categories))
        return (
            None, _ResolutionReason.MISSING,
            f"no {category_names} observation for metric_id={metric_id!r} is visible as of the query time", (),
        )
    latest_effective_at = max(o.effective_at for o in facts)
    latest_group = [o for o in facts if o.effective_at == latest_effective_at]
    return _resolve_group(
        latest_group, metric_id, allowed_categories, require_positive=require_positive,
        period_phrase="the latest period", value_phrase="latest value",
    )


def _visible_facts(
    metric_observations: MetricObservationRepository, metric_id: str, company_id: str, as_of: dt.datetime,
    allowed_categories: frozenset,
) -> list[MetricObservation]:
    return [
        o
        for o in metric_observations.research_as_of(metric_id, company_id, as_of)
        if o.category in allowed_categories
    ]


def _resolve_group(
    group: list[MetricObservation], metric_id: str, allowed_categories: frozenset, *, require_positive: bool,
    period_phrase: str, value_phrase: str,
) -> tuple[Optional[MetricObservation], Optional[_ResolutionReason], str, tuple[str, ...]]:
    """The shared single-period checks: disagreeing independent claims,
    non-numeric values and (optionally) non-positive values. `group` is
    every visible observation for ONE period-end."""
    candidate_ids = tuple(sorted(o.observation_id for o in group))
    if _values_conflict([o.reported_value for o in group]):
        category_names = "/".join(sorted(c.value for c in allowed_categories))
        return (
            None, _ResolutionReason.VALUE_CONFLICT,
            f"independent {category_names} observations for metric_id={metric_id!r} disagree for {period_phrase}",
            candidate_ids,
        )
    representative = sorted(group, key=lambda o: o.observation_id)[0]
    value = representative.reported_value
    if not is_finite_number(value):
        return (
            None, _ResolutionReason.NON_NUMERIC,
            f"metric_id={metric_id!r}'s {value_phrase} is not a finite number", candidate_ids,
        )
    if require_positive and value <= 0:
        return (
            None, _ResolutionReason.NON_POSITIVE,
            f"metric_id={metric_id!r}'s {value_phrase} ({value!r}) must be positive", candidate_ids,
        )
    return representative, None, "", candidate_ids


def _latest_effective_at(
    metric_observations: MetricObservationRepository, metric_id: str, company_id: str, as_of: dt.datetime,
    allowed_categories: frozenset = _DEFAULT_RESOLVABLE_CATEGORIES,
) -> Optional[dt.datetime]:
    facts = _visible_facts(metric_observations, metric_id, company_id, as_of, allowed_categories)
    return max((o.effective_at for o in facts), default=None)


def _resolve_metric_fact_at(
    metric_observations: MetricObservationRepository,
    metric_id: str,
    company_id: str,
    as_of: dt.datetime,
    period_end: dt.datetime,
    *,
    require_positive: bool = False,
    allowed_categories: frozenset = _DEFAULT_RESOLVABLE_CATEGORIES,
) -> tuple[Optional[MetricObservation], Optional[_ResolutionReason], str, tuple[str, ...]]:
    """S0b-2: the same (observation, reason, note, candidate_ids) contract
    as `_resolve_latest_metric_fact`, but for the snapshot's exact
    `period_end` instead of this metric's own latest period. An input that
    exists only at OTHER period-ends is `INCOHERENT_SNAPSHOT` (never
    resolved from a different period); its own latest group's ids are
    returned so a blocked evaluation still preserves the evidence that was
    considered. Net debt no longer uses this function: it goes through
    `_resolve_net_debt`, which applies the net-debt contract. It is retained
    because earlier committed diagnostics call it."""
    facts = _visible_facts(metric_observations, metric_id, company_id, as_of, allowed_categories)
    if not facts:
        category_names = "/".join(sorted(c.value for c in allowed_categories))
        return (
            None, _ResolutionReason.MISSING,
            f"no {category_names} observation for metric_id={metric_id!r} is visible as of the query time", (),
        )
    group = [o for o in facts if o.effective_at == period_end]
    if not group:
        latest = max(o.effective_at for o in facts)
        latest_ids = tuple(sorted(o.observation_id for o in facts if o.effective_at == latest))
        return None, _ResolutionReason.INCOHERENT_SNAPSHOT, _incoherence_note(metric_id, period_end, latest), latest_ids
    return _resolve_group(
        group, metric_id, allowed_categories, require_positive=require_positive,
        period_phrase=f"the snapshot period-end {period_end.date().isoformat()}",
        value_phrase=f"value for the snapshot period-end {period_end.date().isoformat()}",
    )


def _identity_incoherence_note(
    revenue_metric_id: str, revenue: ReportedPeriodIdentity, shares_metric_id: str, shares: ReportedPeriodIdentity,
) -> str:
    return (
        f"incoherent accounting-period snapshot: metric_id={revenue_metric_id!r} covers "
        f"{revenue.period_start.isoformat()}..{revenue.period_end.isoformat()} but metric_id={shares_metric_id!r} covers "
        f"{shares.period_start.isoformat()}..{shares.period_end.isoformat()} (verified period identities differ in "
        "period start); the inputs are never combined, and no older snapshot or other representative is substituted"
    )


def _incoherence_note(metric_id: str, period_end: dt.datetime, latest: dt.datetime) -> str:
    return (
        f"incoherent accounting-period snapshot: the latest reported period-end is {period_end.date().isoformat()}, "
        f"but metric_id={metric_id!r} has no observation dated to it (latest visible: {latest.date().isoformat()}); "
        "fundamentals are never combined across different period-ends, and no older snapshot is substituted"
    )



# ---------------------------------------------------------------------------------------------------------------
# Net debt: consumer validation (C1), comparison-only claims (decision 6) and the unreconciled-total guard (N1b).
# Owner authorization 2026-10-12: docs/METHOD_CHANGE_RFC_NET_DEBT_COMBINED_TOTAL_SCOPE.md §3.0-§3.5 and §11. Every
# read uses RESEARCH_AS_OF(as_of), the reverse DCF's semantics, through the repositories' shared point-in-time
# resolver, for observations and documents alike. Each component and document read is scoped to the relevant whole
# lineages before that resolver runs (owner review of #32, 2026-10-12), so a revision tie outside the evaluation's
# scope cannot abort it, and one inside it still raises. Nothing stored is modified, and no preference among
# independent claims is added.
#
# N2 (owner approval 2026-10-13: docs/METHOD_CHANGE_RFC_NET_DEBT_N2_COMPONENT_VARIANTS.md §3.9-§3.15 and §11):
# - chunk-bound component evidence must pass V-N2, read through the chunk store (read only), or it is ineligible
#   everywhere: C1 inputs, component claims, combined totals and cash;
# - every comparison of reported values is exact where verified decimals are recorded (N2-C, with the R4
#   correction), under the unit matrix (N2-E): known-incompatible units are never agreement and never a conflict;
# - candidates are resolved on exact amounts, in both directions (N2-G); valuation arithmetic stays float;
# - cash policy A (N2-H), and N2-ALT-8 at evaluation time, with every performed check recorded in the stored
#   evaluation's existing notes (N2-I).
# Where nothing compared carries a recorded exact amount or unit, every comparison is today's float comparison, so
# such evidence resolves exactly as before.
# ---------------------------------------------------------------------------------------------------------------

_NET_DEBT_CATEGORIES = frozenset({MetricValueCategory.FACT, MetricValueCategory.DERIVED})


class _NetDebtRole(Enum):
    # A FACT, or a DERIVED with no S0b-5 component input: exempt from C1 and N1b, every engine check retained.
    OUT_OF_SCOPE = "OUT_OF_SCOPE"
    # In scope (a DERIVED with an S0b-5 component input) and passed C1.
    VALIDATED = "VALIDATED"
    # Failed C1, but its own value fails the engine's numeric check: never removed, so the engine's existing
    # comparison and numeric checks decide (Revision 4's retention rule).
    RETAINED_INVALID = "RETAINED_INVALID"
    # Failed C1 with a finite value: a comparison-only claim. It takes part in disagreement detection, but never
    # supplies the value, establishes agreement or becomes the representative (decision 6, COMPARISON_ONLY).
    COMPARISON_ONLY = "COMPARISON_ONLY"


@dataclass(frozen=True)
class _NetDebtCandidate:
    observation: MetricObservation
    role: _NetDebtRole
    finding: Optional[str] = None
    debt_sum: Optional[float] = None
    cash_metric: Optional[str] = None
    cash_value: Optional[float] = None


@dataclass(frozen=True)
class _NetDebtResolution:
    observation: Optional[MetricObservation]
    reason: Optional[_ResolutionReason]
    note: str
    candidate_ids: tuple[str, ...]
    # Comparison-only claims, in every outcome: kept in the evaluation's evidence even when the value resolves.
    comparison_only_ids: tuple[str, ...] = ()
    # The net-debt evidence explanation (comparison-only claims and their exclusion reasons, retained candidates,
    # guard findings and notes, and every valuation-fidelity check performed), in every outcome that examined the
    # period's candidates. The evaluation records it whichever input blocks (owner review of #32, 2026-10-12).
    evidence_note: str = ""
    # True when `note` already includes `evidence_note`: a refusal decided by the net-debt contract.
    note_carries_evidence: bool = False

    def as_tuple(self) -> tuple[Optional[MetricObservation], Optional[_ResolutionReason], str, tuple[str, ...]]:
        return self.observation, self.reason, self.note, self.candidate_ids


class _NetDebtView:
    """One evaluation's read-only view of a company's balance-sheet evidence at one period-end, under
    RESEARCH_AS_OF(as_of) for observations and documents alike. Each read is scoped to the relevant whole lineages
    before revision resolution: the company's component lineages at this period-end, and the lineage of each
    document an input is bound to.

    N2: the chunk store is read (never written) to verify chunk-bound component evidence (V-N2) and to give it its
    exact amount and recorded unit. Without a chunk store, chunk-bound evidence fails closed; evidence with no chunk
    (legacy records, other producers) has nothing to verify and is float-only with an unrecorded unit."""

    def __init__(
        self, metric_observations: MetricObservationRepository, documents: Optional[SourceDocumentRepository],
        company_id: str, as_of: dt.datetime, period_end: dt.datetime,
        chunks: Optional[SourceChunkRepository] = None,
    ) -> None:
        self._metric_observations = metric_observations
        self._documents = documents
        self._chunks = chunks
        self.company_id = company_id
        self.as_of = as_of
        self.period_end = period_end
        self._by_metric: dict[str, tuple[MetricObservation, ...]] = {}
        self._current_document_version: dict[str, Optional[str]] = {}
        self._verifications: dict[str, Union[VerifiedInstantVariant, InstantVariantFailure]] = {}

    def get(self, observation_id: str) -> Optional[MetricObservation]:
        return self._metric_observations.get(observation_id)

    def visible(self, metric_id: str) -> tuple[MetricObservation, ...]:
        if metric_id not in self._by_metric:
            self._by_metric[metric_id] = self._metric_observations.research_as_of_at_period(
                metric_id, self.company_id, self.as_of, effective_at=self.period_end,
            )
        return self._by_metric[metric_id]

    def visible_component_ids(self) -> frozenset[str]:
        return frozenset(o.observation_id for m in COMPONENT_METRIC_IDS for o in self.visible(m))

    def bound_filing(self, observation: MetricObservation) -> Optional[str]:
        """The visible SEC filing document a FACT is bound to; None otherwise. Missing references never bind."""
        if observation.category is not MetricValueCategory.FACT or observation.source_id is None or self._documents is None:
            return None
        document = self._documents.get_version(observation.source_id)
        if document is None or document.source_type != SEC_XBRL_FILING_SOURCE_TYPE:
            return None
        # Visible means: this version is its own lineage's current version (only that lineage is resolved).
        lineage = document.source_id
        if lineage not in self._current_document_version:
            current = self._documents.research_as_of_lineage(lineage, self.as_of)
            self._current_document_version[lineage] = current.document_version_id if current is not None else None
        return observation.source_id if self._current_document_version[lineage] == observation.source_id else None

    def verification(self, observation: MetricObservation) -> Union[VerifiedInstantVariant, InstantVariantFailure]:
        """V-N2 for a chunk-bound observation, by recomputation from its chunk (read only; cached by id, since
        observations are immutable)."""
        if observation.observation_id not in self._verifications:
            self._verifications[observation.observation_id] = verify_instant_variant(observation, self._chunks)
        return self._verifications[observation.observation_id]

    def provenance_verified(self, observation: MetricObservation) -> bool:
        """True for evidence with no chunk (nothing to verify) and for chunk-bound evidence that passes V-N2."""
        return observation.source_chunk_id is None or isinstance(self.verification(observation), VerifiedInstantVariant)

    def quantity(self, observation: MetricObservation) -> ReportedQuantity:
        """The observation as a reported quantity: exact amount and unit only from a verified chunk."""
        return observation_quantity(
            observation, self.verification(observation) if observation.source_chunk_id is not None else None,
        )

    def eligible(self, observation: MetricObservation) -> bool:
        """Eligible component evidence (C1): a FACT of this company and period, finite, bound to a visible SEC
        filing document, and (N2) passing V-N2 when it is chunk-bound."""
        return (observation.category is MetricValueCategory.FACT and observation.company_id == self.company_id
                and observation.effective_at == self.period_end and is_finite_number(observation.reported_value)
                and self.bound_filing(observation) is not None and self.provenance_verified(observation))


def _c1_finding(
    candidate: MetricObservation, inputs: list[Optional[MetricObservation]], view: _NetDebtView,
) -> tuple[Optional[str], Optional[float], Optional[str], Optional[float]]:
    """C1 for one in-scope candidate: (finding, debt_sum, cash_metric, cash_value). `finding` is None when the
    candidate is consumable. The checks run in a fixed order, and the most specific failure is reported first.

    N2 (RFC §3.9): a chunk-bound input that fails V-N2 is reported first (UNVERIFIED_VARIANT_PROVENANCE). The
    structural checks are unchanged. The numeric steps run in the same order with exact comparisons under the unit
    matrix: R1-basis consistency, component consistency (INCONSISTENT_COMPONENT_VISIBLE, COMPONENT_UNITS_DIFFER,
    EXACT_COMPARISON_UNESTABLISHED), recorded units (MIXED_UNITS), representation agreement, the cross-check and
    cash priority. VALUE_NOT_REPRODUCED stays valuation (float) arithmetic, and `debt_sum` is the float debt sum."""
    if any(i is not None and not view.provenance_verified(i) for i in inputs):
        return "UNVERIFIED_VARIANT_PROVENANCE", None, None, None
    if any(i is None for i in inputs):
        return "INPUT_MISSING", None, None, None
    if any(i.category is not MetricValueCategory.FACT for i in inputs):
        return "INPUT_NOT_FACT", None, None, None
    if any(i.company_id != view.company_id or i.company_id != candidate.company_id for i in inputs):
        return "INPUT_COMPANY_MISMATCH", None, None, None
    if any(i.effective_at != view.period_end for i in inputs):
        return "INPUT_DATE_MISMATCH", None, None, None
    if any(not is_finite_number(i.reported_value) for i in inputs):
        return "INPUT_NOT_FINITE", None, None, None
    if any(view.bound_filing(i) is None for i in inputs):
        return "INPUT_NOT_BOUND_TO_A_VISIBLE_SEC_FILING", None, None, None
    if len({i.source_id for i in inputs}) != 1:
        return "INPUTS_FROM_MORE_THAN_ONE_FILING", None, None, None
    visible_ids = view.visible_component_ids()
    if any(i.observation_id not in visible_ids for i in inputs):
        return "INPUT_NOT_VISIBLE", None, None, None
    debt_in = sorted(i.metric_id for i in inputs if i.metric_id in DEBT_COMPONENT_IDS)
    cash_in = [i for i in inputs if i.metric_id in CASH_PRIORITY]
    basis = next((name for name, members in DEBT_REPRESENTATIONS if sorted(members) == debt_in), None)
    if basis is None or len(cash_in) != 1 or any(i.metric_id not in COMPONENT_METRIC_IDS for i in inputs):
        return "NOT_EXACTLY_ONE_REPRESENTATION_AND_ONE_CASH_INPUT", None, None, None
    filing = inputs[0].source_id
    claims = {m: [view.quantity(o) for o in view.visible(m) if view.eligible(o) and o.source_id == filing]
              for m in COMPONENT_METRIC_IDS}
    claims = {m: quantities for m, quantities in claims.items() if quantities}
    different, not_comparable, unestablished = compare_component_claims(claims)
    inconsistent = set(different) | set(not_comparable) | set(unestablished)
    consistent = {m: component_quantity(quantities) for m, quantities in claims.items() if m not in inconsistent}
    complete = {name: quantity_total(consistent[m] for m in members) for name, members in DEBT_REPRESENTATIONS
                if all(m in consistent for m in members)}
    debt_sum = quantity_total(view.quantity(i) for i in inputs if i.metric_id in DEBT_COMPONENT_IDS)
    if basis == R1_COMBINED_TOTAL and not any(
            name != R1_COMBINED_TOTAL
            and compare_quantities(total, debt_sum) in (Comparison.EQUAL, Comparison.EQUAL_AT_FLOAT_PRECISION)
            for name, total in complete.items()):
        return "R1_WITHOUT_A_CONSISTENT_COMPONENT_REPRESENTATION_IN_THE_SAME_FILING", None, None, None
    if different:
        return "INCONSISTENT_COMPONENT_VISIBLE", None, None, None
    if not_comparable:
        return "COMPONENT_UNITS_DIFFER", None, None, None
    if unestablished:
        return "EXACT_COMPARISON_UNESTABLISHED", None, None, None
    if len({q.unit for quantities in claims.values() for q in quantities if q.unit is not None}) > 1:
        return "MIXED_UNITS", None, None, None
    totals = list(complete.values())
    pairs = [compare_quantities(a, b) for i, a in enumerate(totals) for b in totals[i + 1:]]
    if Comparison.DIFFERENT in pairs:
        return "REPRESENTATIONS_DISAGREE", None, None, None
    ltd, noncurrent, current = LONG_TERM_DEBT_CROSS_CHECK
    cross = (compare_quantities(consistent[ltd], quantity_total([consistent[noncurrent], consistent[current]]))
             if all(m in consistent for m in LONG_TERM_DEBT_CROSS_CHECK) else None)
    if cross is Comparison.DIFFERENT:
        return "LONG_TERM_DEBT_CROSS_CHECK_FAILED", None, None, None
    if Comparison.UNESTABLISHED in pairs or cross is Comparison.UNESTABLISHED:
        return "EXACT_COMPARISON_UNESTABLISHED", None, None, None
    if Comparison.NOT_COMPARABLE in pairs or cross is Comparison.NOT_COMPARABLE:
        return "MIXED_UNITS", None, None, None
    if cash_in[0].metric_id != next((m for m in CASH_PRIORITY if m in claims), None):
        return "CASH_NOT_PRIORITY", None, None, None
    float_debt_sum = sum(i.reported_value for i in inputs if i.metric_id in DEBT_COMPONENT_IDS)
    cash_value = cash_in[0].reported_value
    if not is_finite_number(candidate.reported_value) or candidate.reported_value != float_debt_sum - cash_value:
        return "VALUE_NOT_REPRODUCED", None, None, None
    return None, float_debt_sum, cash_in[0].metric_id, cash_value


def _classify_net_debt_candidate(candidate: MetricObservation, view: _NetDebtView) -> _NetDebtCandidate:
    if candidate.category is not MetricValueCategory.DERIVED or candidate.derivation is None:
        return _NetDebtCandidate(candidate, _NetDebtRole.OUT_OF_SCOPE)
    inputs = [view.get(i) for i in candidate.derivation.input_observation_ids]
    if not any(i is not None and i.metric_id in COMPONENT_METRIC_IDS for i in inputs):
        return _NetDebtCandidate(candidate, _NetDebtRole.OUT_OF_SCOPE)
    finding, debt_sum, cash_metric, cash_value = _c1_finding(candidate, inputs, view)
    if finding is None:
        return _NetDebtCandidate(candidate, _NetDebtRole.VALIDATED, None, debt_sum, cash_metric, cash_value)
    if not is_finite_number(candidate.reported_value):
        return _NetDebtCandidate(candidate, _NetDebtRole.RETAINED_INVALID, finding)
    return _NetDebtCandidate(candidate, _NetDebtRole.COMPARISON_ONLY, finding)


def _candidate_parts(view: _NetDebtView, candidate: _NetDebtCandidate) -> tuple[ReportedQuantity, ReportedQuantity]:
    """A validated candidate's debt sum and cash, as reported quantities (its inputs passed C1)."""
    inputs = [view.get(i) for i in candidate.observation.derivation.input_observation_ids]
    debt = quantity_total(view.quantity(i) for i in inputs if i.metric_id in DEBT_COMPONENT_IDS)
    cash = next(view.quantity(i) for i in inputs if i.metric_id in CASH_PRIORITY)
    return debt, cash


def _candidate_quantity(view: _NetDebtView, candidate: _NetDebtCandidate) -> ReportedQuantity:
    """N2-G (RFC §3.14): an exact amount and a unit come only from validated provenance, a validated candidate whose
    every input is a verified variant (exact debt sum minus exact cash; the inputs' single recorded unit). Every other
    candidate (comparison-only, retained-invalid, out-of-scope, legacy) is float-only with an unrecorded unit, exactly
    as the engine sees it otherwise; its exactness and unit are never inferred."""
    value = candidate.observation.reported_value
    if candidate.role is not _NetDebtRole.VALIDATED:
        return ReportedQuantity(None, value, None)
    inputs = [view.get(i) for i in candidate.observation.derivation.input_observation_ids]
    quantities = [view.quantity(i) for i in inputs]
    if any(q.exact is None for q in quantities):
        return ReportedQuantity(None, value, None)
    debt = quantity_total(q for q, i in zip(quantities, inputs) if i.metric_id in DEBT_COMPONENT_IDS)
    cash = next(q for q, i in zip(quantities, inputs) if i.metric_id in CASH_PRIORITY)
    units = {debt.unit, cash.unit}
    unit = next(iter(units)) if len(units) == 1 and None not in units else None
    return ReportedQuantity(debt.exact - cash.exact, value, unit)


@dataclass(frozen=True)
class _NetDebtGuard:
    """N1b's findings, under N2's comparison matrix (RFC §3.13)."""

    # Same-concept cash with a different value, in a filing that reports a combined total: (cash, total, candidate).
    cash_conflicts: tuple[tuple[MetricObservation, MetricObservation, _NetDebtCandidate], ...] = ()
    # Combined totals that differ from a validated debt sum (approved: UNRECONCILED_COMBINED_DEBT_TOTAL).
    unreconciled: tuple[MetricObservation, ...] = ()
    # Combined totals in a recorded unit different from the validated debt sum's (COMBINED_TOTAL_NOT_COMPARABLE).
    not_comparable_totals: tuple[MetricObservation, ...] = ()
    # Combined totals or same-concept cash equal to the validated figure only as floats.
    unestablished: tuple[MetricObservation, ...] = ()
    # Cash policy A: same-concept cash in a different recorded unit: (cash, total, candidate).
    cash_not_comparable: tuple[tuple[MetricObservation, MetricObservation, _NetDebtCandidate], ...] = ()
    notes: tuple[str, ...] = ()

    def observation_ids(self) -> set[str]:
        return ({o.observation_id for o in (*self.unreconciled, *self.not_comparable_totals, *self.unestablished)}
                | {x.observation_id for triple in (*self.cash_conflicts, *self.cash_not_comparable) for x in triple[:2]})


def _net_debt_guard(view: _NetDebtView, validated: list[_NetDebtCandidate]) -> _NetDebtGuard:
    """N1b, for validated candidates only. Only eligible combined totals are used. Every visible one is compared with
    every validated debt sum, and the candidate's cash concept in each such filing with the cash the candidate used;
    there is no latest-wins and no continuity.

    N2 (RFC §3.13): the comparisons are exact under the unit matrix. A combined total that differs stays unreconciled
    (approved); one in another recorded unit is not comparable; one equal only as floats is unestablished. Cash that
    differs stays a conflict (approved); cash in another recorded unit is never a conflict and, under policy A, an
    insufficiency; cash equal only as floats is unestablished. Equality is noted as numerical equality only."""
    if not validated:
        return _NetDebtGuard()
    combined_all = [o for o in view.visible(DEBT_TOTAL_LONGTERM_AND_SHORTTERM) if o.category is MetricValueCategory.FACT]
    combined = [o for o in combined_all if view.eligible(o)]
    notes = []
    if len(combined) != len(combined_all):
        notes.append("ineligible combined-total evidence is present and is not used by the guard")
    cash_conflicts: list = []
    unreconciled: list[MetricObservation] = []
    not_comparable: list[MetricObservation] = []
    unestablished: list[MetricObservation] = []
    cash_not_comparable: list = []
    units_recorded_for_equality = True
    for total in combined:
        total_quantity = view.quantity(total)
        for candidate in validated:
            debt, cash_used = _candidate_parts(view, candidate)
            if total_quantity.unit is None or debt.unit is None:
                units_recorded_for_equality = False
            target = {Comparison.DIFFERENT: unreconciled, Comparison.NOT_COMPARABLE: not_comparable,
                      Comparison.UNESTABLISHED: unestablished}.get(compare_quantities(total_quantity, debt))
            if target is not None and total not in target:
                target.append(total)
            for cash in view.visible(candidate.cash_metric):
                if view.eligible(cash) and cash.source_id == total.source_id:
                    cash_result = compare_quantities(view.quantity(cash), cash_used)
                    if cash_result is Comparison.DIFFERENT:
                        cash_conflicts.append((cash, total, candidate))
                    elif cash_result is Comparison.NOT_COMPARABLE:
                        cash_not_comparable.append((cash, total, candidate))
                    elif cash_result is Comparison.UNESTABLISHED and cash not in unestablished:
                        unestablished.append(cash)
            other_cash = [m for m in CASH_PRIORITY if m != candidate.cash_metric]
            if any(view.eligible(x) and x.source_id == total.source_id for m in other_cash for x in view.visible(m)):
                notes.append("a combined-total filing reports cash under a different cash concept, which is not compared")
    if not_comparable:
        notes.append("COMBINED_TOTAL_NOT_COMPARABLE: " + ", ".join(o.observation_id for o in not_comparable)
                     + " carry a recorded unit different from the validated debt sum's; neither agreement nor a value "
                       "difference")
    if unestablished:
        notes.append("EXACT_COMPARISON_UNESTABLISHED: " + ", ".join(o.observation_id for o in unestablished)
                     + " coincide with the validated figure only as floats")
    if cash_not_comparable:
        notes.append("COMBINED_TOTAL_FILING_CASH_NOT_COMPARABLE: " + ", ".join(
            f"{cash.observation_id} (filing of {total.observation_id})" for cash, total, _candidate in cash_not_comparable)
                     + " report the candidate's cash concept in a different recorded unit; never a value conflict")
    if combined and not (unreconciled or not_comparable or unestablished):
        notes.append("visible combined total(s) equal the validated debt sum: numerical equality only "
                     + ("in one recorded unit (scope and independence unknown)" if units_recorded_for_equality
                        else "(scope, unit and independence unknown)") + "; not corroboration")
    return _NetDebtGuard(tuple(cash_conflicts), tuple(unreconciled), tuple(not_comparable), tuple(unestablished),
                         tuple(cash_not_comparable), tuple(sorted(set(notes))))


def _net_debt_details(
    comparison_only: list[_NetDebtCandidate], retained: list[_NetDebtCandidate],
    cash_conflicts: list, unreconciled: list[MetricObservation], validated: list[_NetDebtCandidate], notes: list[str],
) -> str:
    parts = []
    if comparison_only:
        parts.append("comparison-only claim(s) excluded by consumer validation (C1), which never supply the value: " + "; ".join(
            f"{c.observation.observation_id} ({c.observation.reported_value!r}): {c.finding}" for c in comparison_only))
    if retained:
        parts.append("candidate(s) retained for the engine's numeric check despite a C1 finding: " + "; ".join(
            f"{c.observation.observation_id}: {c.finding}" for c in retained))
    if cash_conflicts:
        parts.append("same-concept cash conflict(s): " + "; ".join(
            f"{cash.observation_id} ({cash.reported_value!r}) in the filing of {total.observation_id} vs "
            f"{candidate.cash_value!r} used by {candidate.observation.observation_id}" for cash, total, candidate in cash_conflicts))
    if unreconciled:
        sums = sorted({c.debt_sum for c in validated})
        parts.append("unreconciled combined debt total(s) (no claim that they are the same quantity): " + "; ".join(
            f"{total.observation_id} ({total.reported_value!r})" for total in unreconciled) + f" vs validated debt sum(s) {sums}")
    parts.extend(notes)
    return "; ".join(parts)


def _with_valuation_fidelity(
    resolution: _NetDebtResolution, candidates: list[_NetDebtCandidate], quantities: list[ReportedQuantity],
    refusal_ids: tuple[str, ...],
) -> _NetDebtResolution:
    """N2-I as N2-ALT-8, at evaluation time only (RFC §3.15): the last gate before a value is supplied. Every
    permitted candidate with verified exact provenance is checked, in observation-id order: its stored float must be
    the correctly rounded binary64 value of its verified exact net amount (IEEE equality, no tolerance). Legacy,
    out-of-scope, unverified and comparison-only candidates are never checked and never given inferred exactness.
    Every performed check is appended to the evidence note, which the stored evaluation records whichever input
    blocks (rule N2_VALUATION_FLOAT_FIDELITY/1). Any unfaithful candidate refuses the value; nothing is discarded,
    preferred or re-selected, so the outcome depends on neither ingestion order nor representative-id order."""
    checks: list[FidelityCheck] = [
        check_valuation_fidelity(candidate.observation.observation_id, candidate.observation.reported_value, quantity.exact)
        for candidate, quantity in sorted(zip(candidates, quantities), key=lambda pair: pair[0].observation.observation_id)
        if candidate.role is not _NetDebtRole.COMPARISON_ONLY and quantity.exact is not None
    ]
    if not checks:
        return resolution
    explanation = "; ".join(check.text() for check in checks)
    evidence_note = f"{resolution.evidence_note}; {explanation}" if resolution.evidence_note else explanation
    if all(check.faithful for check in checks):
        return replace(resolution, evidence_note=evidence_note)
    reason = _ResolutionReason.NET_DEBT_VALUATION_FLOAT_NOT_FAITHFUL
    note = ("a permitted candidate with verified exact provenance's stored float is not the correctly rounded binary64 "
            f"value of its verified exact net amount, so no value is supplied; {evidence_note} [{reason.value}]")
    return _NetDebtResolution(None, reason, note, refusal_ids, comparison_only_ids=resolution.comparison_only_ids,
                              evidence_note=evidence_note, note_carries_evidence=True)


def _resolve_net_debt(
    metric_observations: MetricObservationRepository,
    documents: Optional[SourceDocumentRepository],
    metric_id: str,
    company_id: str,
    as_of: dt.datetime,
    period_end: Optional[dt.datetime],
    *,
    chunks: Optional[SourceChunkRepository] = None,
) -> _NetDebtResolution:
    """The net-debt input at the snapshot `period_end`, or at the latest visible period when there is no snapshot
    (both duration inputs overridden or absent). The same contract applies to both, with no fallback to another
    period. `chunks` is read only, to verify chunk-bound component evidence (N2); without it such evidence fails
    closed.

    MISSING and INCOHERENT_SNAPSHOT keep their existing meaning. At the period:
    - each visible candidate is classified (C1);
    - every pair of visible candidates, comparison-only claims included, is compared under the matrix (N2-G): a
      validated candidate whose every input is a verified variant has an exact amount and a unit, and every other
      candidate is float-only with an unrecorded unit;
    - the value is resolved only from permitted candidates; the representative is the one with the lowest id, and
      its stored float is the valuation input;
    - N1b applies to validated candidates.

    Precedence (RFC §3.4, extended by the N2 RFC §3.13-§3.15):
    1. VALUE_CONFLICT (any DIFFERENT pair, also beside incomparable or unestablished ones);
    2. CASH_VALUE_CONFLICT;
    3. NET_DEBT_CANDIDATES_NOT_COMPARABLE;
    4. NET_DEBT_EXACT_COMPARISON_UNESTABLISHED;
    5. no permitted candidate (NET_DEBT_NOT_REVALIDATED);
    6. NON_NUMERIC;
    7. UNRECONCILED_COMBINED_DEBT_TOTAL, then COMBINED_TOTAL_NOT_COMPARABLE, EXACT_COMPARISON_UNESTABLISHED and
       COMBINED_TOTAL_FILING_CASH_NOT_COMPARABLE (cash policy A);
    8. NET_DEBT_VALUATION_FLOAT_NOT_FAITHFUL (N2-ALT-8);
    9. resolved.

    Every reason present is named in the note. A group none of this affects resolves exactly as before."""
    facts = _visible_facts(metric_observations, metric_id, company_id, as_of, _NET_DEBT_CATEGORIES)
    if not facts:
        category_names = "/".join(sorted(c.value for c in _NET_DEBT_CATEGORIES))
        return _NetDebtResolution(
            None, _ResolutionReason.MISSING,
            f"no {category_names} observation for metric_id={metric_id!r} is visible as of the query time", (),
        )
    if period_end is None:
        period = max(o.effective_at for o in facts)
        period_phrase, value_phrase = "the latest period", "latest value"
    else:
        period = period_end
        if not any(o.effective_at == period for o in facts):
            latest = max(o.effective_at for o in facts)
            latest_ids = tuple(sorted(o.observation_id for o in facts if o.effective_at == latest))
            return _NetDebtResolution(
                None, _ResolutionReason.INCOHERENT_SNAPSHOT, _incoherence_note(metric_id, period, latest), latest_ids,
            )
        period_phrase = f"the snapshot period-end {period.date().isoformat()}"
        value_phrase = f"value for the snapshot period-end {period.date().isoformat()}"
    group = [o for o in facts if o.effective_at == period]  # repository read order
    view = _NetDebtView(metric_observations, documents, company_id, as_of, period, chunks=chunks)
    candidates = [_classify_net_debt_candidate(o, view) for o in group]
    validated = [c for c in candidates if c.role is _NetDebtRole.VALIDATED]
    comparison_only = [c for c in candidates if c.role is _NetDebtRole.COMPARISON_ONLY]
    retained = [c for c in candidates if c.role is _NetDebtRole.RETAINED_INVALID]
    permitted = [c.observation for c in candidates if c.role is not _NetDebtRole.COMPARISON_ONLY]
    quantities = [_candidate_quantity(view, c) for c in candidates]
    guard = _net_debt_guard(view, validated)
    details = _net_debt_details(comparison_only, retained, list(guard.cash_conflicts), list(guard.unreconciled),
                                validated, list(guard.notes))
    pairs = {compare_quantities(a, b) for i, a in enumerate(quantities) for b in quantities[i + 1:]}
    value_conflict = Comparison.DIFFERENT in pairs
    candidates_not_comparable = Comparison.NOT_COMPARABLE in pairs
    candidates_unestablished = Comparison.UNESTABLISHED in pairs
    guard_insufficient = bool(guard.unreconciled or guard.not_comparable_totals or guard.unestablished
                              or guard.cash_not_comparable)
    category_names = "/".join(sorted(c.value for c in _NET_DEBT_CATEGORIES))
    group_ids = tuple(sorted(o.observation_id for o in group))

    if not (comparison_only or retained or guard.cash_conflicts or guard_insufficient or candidates_not_comparable
            or candidates_unestablished):
        # The engine's group resolution (`_resolve_group`, unchanged texts), with the matrix in place of float `!=`.
        if value_conflict:
            return _NetDebtResolution(
                None, _ResolutionReason.VALUE_CONFLICT,
                f"independent {category_names} observations for metric_id={metric_id!r} disagree for {period_phrase}",
                group_ids, evidence_note=details,
            )
        representative = sorted(group, key=lambda o: o.observation_id)[0]
        if not is_finite_number(representative.reported_value):
            return _NetDebtResolution(
                None, _ResolutionReason.NON_NUMERIC, f"metric_id={metric_id!r}'s {value_phrase} is not a finite number",
                group_ids, evidence_note=details,
            )
        return _with_valuation_fidelity(
            _NetDebtResolution(representative, None, "", group_ids, evidence_note=details), candidates, quantities,
            group_ids,
        )

    all_ids = tuple(sorted(set(group_ids) | guard.observation_ids()))
    comparison_only_ids = tuple(sorted(c.observation.observation_id for c in comparison_only))
    suffix = f"; {details}" if details else ""

    def blocked(reason: _ResolutionReason, text: str) -> _NetDebtResolution:
        return _NetDebtResolution(None, reason, f"{text}{suffix} [{reason.value}]", all_ids,
                                  comparison_only_ids=comparison_only_ids, evidence_note=details,
                                  note_carries_evidence=True)

    if value_conflict:
        return blocked(
            _ResolutionReason.VALUE_CONFLICT,
            f"independent {category_names} observations for metric_id={metric_id!r} disagree for {period_phrase}, "
            "including claims that consumer validation excluded from supplying the value",
        )
    if guard.cash_conflicts:
        return blocked(
            _ResolutionReason.CASH_VALUE_CONFLICT,
            f"a filing that reports a combined debt total for {period_phrase} reports cash under the same concept "
            "as the validated net-debt candidate with a different value",
        )
    if candidates_not_comparable:
        return blocked(
            _ResolutionReason.NET_DEBT_CANDIDATES_NOT_COMPARABLE,
            f"visible {category_names} candidates for {period_phrase} carry different recorded units; they are neither "
            "in agreement nor in conflict, and no unit is converted or preferred",
        )
    if candidates_unestablished:
        return blocked(
            _ResolutionReason.NET_DEBT_EXACT_COMPARISON_UNESTABLISHED,
            f"visible {category_names} candidates for {period_phrase} coincide only as floats while a recorded exact "
            "amount cannot be compared exactly with a float-only candidate",
        )
    if not permitted:
        return blocked(
            _ResolutionReason.NET_DEBT_NOT_REVALIDATED,
            f"every visible {category_names} observation for metric_id={metric_id!r} at {period_phrase} failed "
            "consumer validation, so none may supply the value and no other period is substituted",
        )
    representative = sorted(permitted, key=lambda o: o.observation_id)[0]
    if not is_finite_number(representative.reported_value):
        return blocked(_ResolutionReason.NON_NUMERIC, f"metric_id={metric_id!r}'s {value_phrase} is not a finite number")
    if guard.unreconciled:
        return blocked(
            _ResolutionReason.UNRECONCILED_COMBINED_DEBT_TOTAL,
            f"a visible combined debt total for {period_phrase} is not reconciled with the validated net-debt basis",
        )
    if guard.not_comparable_totals:
        return blocked(
            _ResolutionReason.COMBINED_TOTAL_NOT_COMPARABLE,
            f"a visible combined debt total for {period_phrase} carries a recorded unit different from the validated "
            "net-debt basis, so reconciliation cannot be established",
        )
    if guard.unestablished:
        return blocked(
            _ResolutionReason.EXACT_COMPARISON_UNESTABLISHED,
            f"a visible combined-total figure for {period_phrase} coincides with the validated basis only as floats",
        )
    if guard.cash_not_comparable:
        return blocked(
            _ResolutionReason.COMBINED_TOTAL_FILING_CASH_NOT_COMPARABLE,
            f"a filing that reports a combined debt total for {period_phrase} reports the candidate's cash concept in "
            "a different recorded unit, so the cash check cannot be performed",
        )
    resolution = _NetDebtResolution(
        representative, None, "", tuple(sorted(o.observation_id for o in permitted)),
        comparison_only_ids=comparison_only_ids, evidence_note=details,
    )
    return _with_valuation_fidelity(resolution, candidates, quantities, all_ids)

def _resolve_latest_price(
    prices: PriceObservationRepository, security_id: str, as_of: dt.datetime
) -> tuple[Optional[PriceObservation], Optional[_ResolutionReason], str, tuple[str, ...]]:
    """Same (observation, reason, note, candidate_ids) contract as
    _resolve_latest_metric_fact. Round-2 review: a latest-date group whose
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


class ReverseDCFEngine:
    """Orchestrates one deterministic §24/§25 reverse-DCF evaluation.

    Reuses Phase 1's MetricObservationRepository (for revenue/net_debt/
    diluted shares — company "fundamentals" facts, §17) and Phase 3's
    PriceObservationRepository (for market_price) directly, unmodified —
    the same "build on the frozen foundation" pattern every phase has
    used. Never imports investment_engine.change_discovery.

    `documents` and `period_identities` (annual-period RFC stage 1, D4) are
    optional. Without `period_identities` every governed revenue or
    diluted-share input lacks identity and is refused; without `documents`
    every covered-metric FACT is treated as governed (module docstring).

    `chunks` (net-debt N2, owner approval 2026-10-13) is optional and read
    only: it verifies chunk-bound debt and cash component evidence (V-N2) and
    gives it its exact amount and recorded unit. Without it, chunk-bound
    component evidence fails closed; evidence with no chunk is unaffected.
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
        documents: Optional[SourceDocumentRepository] = None,
        period_identities: Optional[ReportedPeriodIdentityRepository] = None,
        chunks: Optional[SourceChunkRepository] = None,
    ) -> None:
        self._metric_observations = metric_observations
        self._documents = documents
        self._chunks = chunks
        self._period_identities = period_identities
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
        # S0b-6 (U6): a TTM snapshot's share denominator is one quarter's
        # weighted-average diluted shares -- a period average used as a
        # labelled proxy, never an instantaneous period-end count. U6 requires
        # INSUFFICIENT_EVIDENCE where that proxy is materially unsuitable, and
        # no suitability rule is approved yet (quality-first RFC, K12). A
        # suitability rule alone would NOT enable TTM valuation: revenue
        # resolution and the snapshot anchor are FACT-only, share pairing is
        # unenforced, and same-date net debt and the denominator label are
        # unresolved. Consumption may be enabled only by a separately
        # authorized, reviewed slice that satisfies the complete checklist in
        # docs/S0_DECISION_REQUEST.md §3 (draft PR #21). Until then every TTM
        # snapshot is refused here, before any input is resolved.
        if assumptions.revenue_metric_id == _TTM_REVENUE_METRIC_ID:
            return self._store(
                company_id=company_id, security_id=security_id, as_of=as_of, detected_at=detected_at,
                assumptions=assumptions, gap_status=GapStatus.INSUFFICIENT_EVIDENCE,
                data_health_status=data_health_status, market_price=None, market_price_source_id=None, evidence=(),
                uncertainty=SolverDiagnostics(
                    False, 0, None, None, None,
                    "blocked: a TTM snapshot needs an approved suitability rule for its quarterly weighted-average "
                    "diluted-share denominator proxy (U6; RFC K12 open)",
                ),
            )

        (revenue_obs, revenue_reason, revenue_note, revenue_ids), revenue_identity = self._apply_period_identity(
            self._resolve_or_override(
                assumptions.revenue_override, self._metric_observations, assumptions.revenue_metric_id,
                company_id, as_of,
            ),
            assumptions.revenue_override, as_of,
        )
        (shares_obs, shares_reason, shares_note, shares_ids), shares_identity = self._apply_period_identity(
            self._resolve_or_override(
                assumptions.diluted_shares_override, self._metric_observations, assumptions.diluted_shares_metric_id,
                company_id, as_of, require_positive=True,
            ),
            assumptions.diluted_shares_override, as_of,
        )

        # S0b-2: one coherent accounting-period snapshot (module
        # docstring). The anchor is the latest period-end among the
        # repository-resolved DURATION inputs; an input whose own latest
        # period differs from the anchor is incoherent, and net_debt (a
        # balance-sheet instant) is resolved AT the anchor, never "latest".
        duration_latest = {
            name: _latest_effective_at(self._metric_observations, metric_id, company_id, as_of)
            for name, metric_id, override in (
                ("revenue", assumptions.revenue_metric_id, assumptions.revenue_override),
                ("diluted_shares", assumptions.diluted_shares_metric_id, assumptions.diluted_shares_override),
            )
            if override is None
        }
        snapshot_period_end = max((d for d in duration_latest.values() if d is not None), default=None)
        if snapshot_period_end is not None:
            revenue_latest = duration_latest.get("revenue")
            if revenue_latest is not None and revenue_latest != snapshot_period_end:
                revenue_obs, revenue_reason = None, _ResolutionReason.INCOHERENT_SNAPSHOT
                revenue_note = _incoherence_note(assumptions.revenue_metric_id, snapshot_period_end, revenue_latest)
            shares_latest = duration_latest.get("diluted_shares")
            if shares_latest is not None and shares_latest != snapshot_period_end:
                shares_obs, shares_reason = None, _ResolutionReason.INCOHERENT_SNAPSHOT
                shares_note = _incoherence_note(assumptions.diluted_shares_metric_id, snapshot_period_end, shares_latest)

        # Annual-period RFC stage 1 (D4): equal period-ends are not enough when
        # both inputs are governed and repository-resolved -- their verified
        # periods must be identical. A mismatch is never resolved by an older
        # anchor or by choosing a favourable representative.
        if (
            revenue_obs is not None and shares_obs is not None
            and revenue_identity is not None and shares_identity is not None
            and (revenue_identity.period_start, revenue_identity.period_end)
            != (shares_identity.period_start, shares_identity.period_end)
        ):
            identity_note = _identity_incoherence_note(
                assumptions.revenue_metric_id, revenue_identity, assumptions.diluted_shares_metric_id, shares_identity,
            )
            revenue_obs, revenue_reason, revenue_note = None, _ResolutionReason.INCOHERENT_SNAPSHOT, identity_note
            shares_obs, shares_reason, shares_note = None, _ResolutionReason.INCOHERENT_SNAPSHOT, identity_note

        # net_debt is, per docs/ENGINE_SPEC.md §3.2, typically a
        # "Calculation" over reported facts (e.g. long_term_debt +
        # current_debt - cash) rather than itself a single reported
        # line item -- unlike revenue/diluted_shares, which are always
        # directly reported FACTs. DERIVED is therefore an equally
        # legitimate, equally auditable source for this one input.
        # Net-debt contract (owner authorization 2026-10-12; RFC
        # docs/METHOD_CHANGE_RFC_NET_DEBT_COMBINED_TOTAL_SCOPE.md §3.0-§3.5):
        # a DERIVED net debt built from S0b-5 components must pass consumer
        # validation (C1). A finite one that fails stays a comparison-only
        # claim, and the unreconciled-total guard (N1b) applies. The value is
        # resolved at the snapshot period-end, or at the latest period when no
        # snapshot exists; FACT net debt, other producers and an explicit
        # override keep their existing behaviour. N2 (owner approval
        # 2026-10-13): chunk-bound component evidence is verified through the
        # chunk store (read only), comparisons are exact where verified decimals
        # are recorded, and every valuation-fidelity check performed is recorded
        # in the evidence note.
        net_debt_resolution: Optional[_NetDebtResolution] = None
        if assumptions.net_debt_override is not None:
            net_debt_obs, net_debt_reason, net_debt_note, net_debt_ids = None, None, "", ()
        else:
            net_debt_resolution = _resolve_net_debt(
                self._metric_observations, self._documents, assumptions.net_debt_metric_id, company_id, as_of,
                snapshot_period_end, chunks=self._chunks,
            )
            net_debt_obs, net_debt_reason, net_debt_note, net_debt_ids = net_debt_resolution.as_tuple()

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
        # Comparison-only net-debt claims stay in the evaluation's evidence even when the value resolves from
        # permitted candidates (a blocked net-debt input already lists every candidate it considered).
        if net_debt_resolution is not None:
            evidence_ids.update(net_debt_resolution.comparison_only_ids)
        evidence_so_far = tuple(sorted(evidence_ids))

        if blocking_entry is not None:
            blocking_name, _reason, note, _ids = blocking_entry
            gap_status = GapStatus.CONFLICTING_EVIDENCE if conflict_entry is not None else GapStatus.INSUFFICIENT_EVIDENCE
            blocked_notes = f"blocked: {note}"
            if (net_debt_resolution is not None and net_debt_resolution.evidence_note
                    and not (blocking_name == "net_debt" and net_debt_resolution.note_carries_evidence)):
                # The net-debt evidence explanation is kept whichever input blocks (owner review of #32,
                # 2026-10-12); the primary blocker and the gap status are unchanged.
                blocked_notes = f"{blocked_notes} | net debt evidence: {net_debt_resolution.evidence_note}"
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
                uncertainty=SolverDiagnostics(False, 0, None, None, None, blocked_notes),
            )

        base_revenue = assumptions.revenue_override if assumptions.revenue_override is not None else revenue_obs.reported_value
        net_debt = assumptions.net_debt_override if assumptions.net_debt_override is not None else net_debt_obs.reported_value
        diluted_shares = assumptions.diluted_shares_override if assumptions.diluted_shares_override is not None else shares_obs.reported_value
        market_price = assumptions.market_price_override if assumptions.market_price_override is not None else price_obs.close_price
        market_price_source_id = price_obs.observation_id if (price_obs is not None and assumptions.market_price_override is None) else None

        # Valuation-date freshness metadata: revenue_obs/net_debt_obs/shares_obs
        # share one effective_at by construction whenever they are real
        # (non-overridden) observations -- enforced structurally by the
        # S0b-2 snapshot rule above, so the snapshot's own period-end is the
        # REPORTED accounting period this evaluation rests on (not a
        # freshness measure: valuation_date_gap_days, below, is). When only net_debt was
        # resolved from the repository (both duration inputs overridden),
        # its own period-end is used; None only when every fundamental was
        # overridden (a pure hypothetical evaluation with no real accounting
        # period at all). Pure diagnostic metadata -- does not change
        # gap_status or any solve behavior.
        if snapshot_period_end is not None:
            fundamentals_effective_at = snapshot_period_end
        else:
            fundamentals_effective_at = net_debt_obs.effective_at if net_debt_obs is not None else None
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
        if net_debt_resolution is not None and net_debt_resolution.evidence_note:
            # The net-debt evidence (comparison-only claims and their exclusion reasons, guard notes) is recorded
            # in the existing notes; no field is added.
            evidence_note = f"net debt evidence: {net_debt_resolution.evidence_note}"
            diagnostics = replace(diagnostics, notes=f"{diagnostics.notes} | {evidence_note}" if diagnostics.notes else evidence_note)

        sensitivity_ranges = self._compute_sensitivity(
            assumptions=assumptions, base_revenue=base_revenue, net_debt=net_debt, diluted_shares=diluted_shares,
            market_price=market_price,
        )

        # S0b-7: freshness metadata only, computed after the solve from
        # interim evidence the valuation never reads, and only when the
        # snapshot's period-end was established from reported (not
        # overridden) revenue and diluted shares.
        if (
            snapshot_period_end is not None
            and assumptions.revenue_override is None
            and assumptions.diluted_shares_override is None
        ):
            latest_unused_interim_period_end, interim_freshness_provenance = _latest_unused_interim_period_end(
                self._metric_observations, company_id, as_of, snapshot_period_end,
            )
        else:
            latest_unused_interim_period_end = None
            interim_freshness_provenance = _interim_provenance(
                InterimFreshnessOutcome.NOT_EVALUATED,
                "not evaluated: the snapshot period-end was not established from reported revenue and diluted "
                "shares (an override was used)",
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
            latest_unused_interim_period_end=latest_unused_interim_period_end,
            interim_freshness_provenance=interim_freshness_provenance,
        )

    def _apply_period_identity(
        self,
        resolution: tuple[Optional[MetricObservation], Optional[_ResolutionReason], str, tuple[str, ...]],
        override: Optional[float],
        as_of: dt.datetime,
    ) -> tuple[
        tuple[Optional[MetricObservation], Optional[_ResolutionReason], str, tuple[str, ...]],
        Optional[ReportedPeriodIdentity],
    ]:
        """Annual-period RFC stage 1 (D4/D5) for one duration input's resolved
        group: the same (observation, reason, note, candidate_ids) contract,
        plus the group's verified identity when it is governed and consistent.
        An override, a missing input or a VALUE_CONFLICT is returned unchanged
        (a value conflict keeps its precedence). Never consulted for net debt."""
        observation, reason, note, ids = resolution
        if override is not None or not ids or reason is _ResolutionReason.VALUE_CONFLICT:
            return resolution, None
        group = [self._metric_observations.get(i) for i in ids]
        assessment = assess_group_period_identity(
            group, documents=self._documents, period_identities=self._period_identities, as_of=as_of,
            mode=AsOfMode.RESEARCH,
        )
        metric_id = group[0].metric_id
        status = assessment.status
        if status is GroupPeriodIdentityStatus.NOT_GOVERNED:
            return resolution, None
        if status is GroupPeriodIdentityStatus.INCONSISTENT_PERIOD_IDENTITY_WITHIN_PERIOD:
            return (
                None, _ResolutionReason.REPORTED_IDENTITY_CONFLICT,
                f"independent FACT observations for metric_id={metric_id!r} report the same value for one period-end "
                f"but their verified period identities differ ({', '.join(assessment.differing_fields)}); agreement on "
                "a value does not establish the same period or unit, so no figure is chosen",
                ids,
            ), None
        if status is not GroupPeriodIdentityStatus.CONSISTENT:
            detail = {
                GroupPeriodIdentityStatus.MIXED_PERIOD_IDENTITY_GOVERNANCE:
                    "the group mixes governed SEC XBRL observations with observations that carry no period identity",
            }.get(status, f"observation(s) {list(assessment.affected_observation_ids)} have no verified period identity "
                          "visible as of the query time")
            return (
                None, _ResolutionReason.MISSING_PERIOD_IDENTITY,
                f"metric_id={metric_id!r}: {detail}; a governed input is never consumed without a verified record",
                ids,
            ), None
        identity = assessment.identity
        if reason is None and identity.period_kind is ReportedPeriodKind.ANNUAL and (
                annual_base_policy(identity.annual_length_class) is AnnualBasePolicy.REFUSED):
            return (
                None, _ResolutionReason.UNSUITABLE_BASIS,
                f"metric_id={metric_id!r}'s annual base has length class {identity.annual_length_class.value}, which "
                "the approved base policy refuses",
                ids,
            ), identity
        return resolution, identity

    def _resolve_or_override(
        self, override: Optional[float], metric_observations: MetricObservationRepository, metric_id: str,
        company_id: str, as_of: dt.datetime, *, require_positive: bool = False,
        allowed_categories: frozenset = _DEFAULT_RESOLVABLE_CATEGORIES,
    ) -> tuple[Optional[MetricObservation], Optional[_ResolutionReason], str, tuple[str, ...]]:
        if override is not None:
            return None, None, "", ()
        return _resolve_latest_metric_fact(
            metric_observations, metric_id, company_id, as_of, require_positive=require_positive,
            allowed_categories=allowed_categories,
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
        latest_unused_interim_period_end: Optional[dt.datetime] = None,
        interim_freshness_provenance: Optional[InterimFreshnessProvenance] = None,
    ) -> ExpectationsGap:
        if interim_freshness_provenance is None:
            interim_freshness_provenance = _interim_provenance(
                InterimFreshnessOutcome.NOT_EVALUATED,
                f"not evaluated: the evaluation ended with gap_status {gap_status.value} before any interim lookup",
            )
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
            latest_unused_interim_period_end=latest_unused_interim_period_end,
            interim_freshness_provenance=interim_freshness_provenance,
        )
        validate_interim_freshness_provenance(gap, self._metric_observations)
        self._expectations_gaps.add(gap)
        return gap


def _replace_fixed_assumption(
    assumptions: ReverseDCFAssumptions, name: str, value: float
) -> ReverseDCFAssumptions:
    from dataclasses import replace

    return replace(assumptions, **{name: value})
