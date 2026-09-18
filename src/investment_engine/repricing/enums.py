"""Phase 3 shared vocabulary, per docs/ENGINE_SPEC.md §§22-23.

None of these enums encode a classification THRESHOLD — see
classification.py's RepricingClassificationFn for how that boundary is
kept visible (caller-supplied) rather than silently answered here.
"""

from __future__ import annotations

from enum import Enum


class RepricingClassification(Enum):
    """Verbatim from docs/ENGINE_SPEC.md §22. What counts as PARTIAL vs.
    HEAVY vs. EXTREME is never decided in this module — only by a
    caller-supplied RepricingClassificationFn (classification.py)."""

    UNPRICED = "UNPRICED"
    PARTIAL = "PARTIAL"
    HEAVY = "HEAVY"
    EXTREME = "EXTREME"
    UNKNOWN = "UNKNOWN"


class PriceAdjustmentBasis(Enum):
    """Every PriceObservation must declare what it has already had applied.
    Per the round-5 decision: only the two "adjusted" bases are usable for
    normal repricing output. UNADJUSTED and UNKNOWN prices would silently
    corrupt a return computation across a split/dividend boundary, so the
    engine refuses to compute a normal return from them (see
    repricing_engine.py's _resolve_day_price)."""

    SPLIT_AND_DIVIDEND_ADJUSTED = "SPLIT_AND_DIVIDEND_ADJUSTED"
    SPLIT_ADJUSTED_ONLY = "SPLIT_ADJUSTED_ONLY"
    UNADJUSTED = "UNADJUSTED"
    UNKNOWN = "UNKNOWN"


class RepricingBlockingReason(Enum):
    """The fixed, closed vocabulary of reasons a repricing computation (or
    one dimension of it, e.g. a single excess-return field) could not be
    completed. Never a free-text string — a caller/auditor must be able to
    enumerate every possible reason.

    Round-6 review renamed the session-related reasons to be orthogonal:
    NO_TRADING_SESSION_AVAILABLE means the TradingCalendar itself could not
    resolve an applicable session at all (e.g. past either end of the known
    calendar); NO_PRICE_FOR_SESSION means a session WAS resolved but no
    usable price observation exists there (a data gap) — this replaces the
    old, dual-purpose NO_EVENT_SESSION_PRICE/NO_PRIOR_CLOSE/
    NO_BENCHMARK_PRICE members, which field placement (blocking_reason vs.
    one_day_blocking_reason vs. market/sector-excess reason fields) already
    disambiguates by location.
    """

    DATA_UNHEALTHY = "DATA_UNHEALTHY"
    NO_TRADING_SESSION_AVAILABLE = "NO_TRADING_SESSION_AVAILABLE"
    NO_PRICE_FOR_SESSION = "NO_PRICE_FOR_SESSION"
    CONFLICTING_PRICE_OBSERVATIONS = "CONFLICTING_PRICE_OBSERVATIONS"
    UNSUITABLE_PRICE_ADJUSTMENT_BASIS = "UNSUITABLE_PRICE_ADJUSTMENT_BASIS"
    INCONSISTENT_PRICE_ADJUSTMENT_BASIS = "INCONSISTENT_PRICE_ADJUSTMENT_BASIS"
    INCOMPATIBLE_ADJUSTMENT_BASIS = "INCOMPATIBLE_ADJUSTMENT_BASIS"
    NO_BENCHMARK_CONFIGURED = "NO_BENCHMARK_CONFIGURED"
    NO_SECTOR_ASSIGNED = "NO_SECTOR_ASSIGNED"
    INSUFFICIENT_PRICE_HISTORY = "INSUFFICIENT_PRICE_HISTORY"


class EconomicInterpretabilityStatus(Enum):
    """V2.2 §81.16 retrofit: whether a computed repricing return may be
    treated as clean evidence about the SPECIFIC event it is attached to.
    Never an attribution/allocation across confounding events — this
    engine has no causal-attribution model and does not build one here.
    It only ever reflects what the CALLER has explicitly asserted (via
    RepricingEngine.evaluate_event_repricing's overlap/session-state
    parameters); it is never inferred automatically from price behavior.

    CLEAN         both overlap and session-state were explicitly assessed,
                  and neither found a problem.
    CONTAMINATED  a materially overlapping event was asserted, or the
                  session was explicitly asserted abnormal (halt,
                  shortened session, etc.). The numeric return fields are
                  still computed and stored where mathematically possible
                  (per the same "never withhold a computable number"
                  principle as everything else in this engine) — this
                  status exists so a downstream consumer knows NOT to
                  treat that number as clean single-event evidence.
    UNKNOWN       overlap and/or session-state were never assessed by the
                  caller. Never silently promoted to CLEAN."""

    CLEAN = "CLEAN"
    CONTAMINATED = "CONTAMINATED"
    UNKNOWN = "UNKNOWN"


class ValuationConsensusStatus(Enum):
    """§22 lists pre/post-event valuation and consensus fields, but the
    valuation model and consensus data source are Phase 4 subsystems
    (§24-25) that do not exist yet. Rather than silently omitting the
    fields (which §22 requires) or fabricating a value, every EventRepricing
    carries them as explicit Optional[float] = None alongside this single
    status — mirroring exactly how Phase 2's ChangeCandidate.repricing_status
    stayed NOT_YET_ASSESSED for a dimension that phase could not compute."""

    NOT_YET_ASSESSED = "NOT_YET_ASSESSED"


class RerateHorizon(Enum):
    """The four §23 long-term rerating windows. 3y/5y are included per the
    round-5 decision (the original Phase 3 kickoff proposed narrowing to
    6m/1y only; that proposal was overridden)."""

    SIX_MONTHS = "6M"
    ONE_YEAR = "1Y"
    THREE_YEARS = "3Y"
    FIVE_YEARS = "5Y"
