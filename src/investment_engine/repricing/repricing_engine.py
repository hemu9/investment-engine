"""The Repricing engine, per docs/ENGINE_SPEC.md §§22-23.

Deterministic only: no LLM reasoning, no agent orchestration, no
valuation/reverse-expectations model, no portfolio optimization, no
automated trading. Two independent capabilities, matching the spec's own
two numbered sections:

  evaluate_event_repricing()   §22, tied to one specific event (company,
                                security, event_time) — "immediate
                                repricing gate," run before expensive
                                research.
  evaluate_long_term_rerating() §23, tied only to (company, security,
                                as_of) — a standalone historical-context
                                check, not triggered by any specific event.

Both are entirely decoupled from `investment_engine.change_discovery`: this
module never imports it, and it never imports this module. An
`event_reference_id` (an opaque, caller-supplied string — e.g. a
ChangeCandidate.candidate_id) is the only correlation mechanism; there is
no shared `Event` entity (round-5 decision 10).

Session resolution (round-6 review, issues 1-2): session identity is NEVER
inferred from whichever dates happen to have a PriceObservation for one
security — a data gap in that one series must not silently change what "1
session later" means, and an after-hours event must never resolve to a
close that was set BEFORE it happened. Both are resolved through an
explicit, caller-supplied `TradingCalendar` (trading_calendar.py):

  - the event session is the first calendar session whose close is at or
    after `event_time` (so an after-hours event on day D, whose close
    already happened, resolves to D+1 — never D's own stale close);
  - `prior_close` is the calendar session immediately before the event
    session;
  - 1d/5d are the calendar sessions exactly 1/5 positions after the event
    session — if a PriceObservation is missing at that EXACT calendar
    session, the field is None with an explicit blocking reason
    (`one_day_blocking_reason`/`five_day_blocking_reason`), never silently
    filled from whatever the next available price happens to be.

A caller may also pass `event_session_override` to `evaluate_event_repricing`
to supply the event session directly, bypassing calendar resolution for
that one lookup (the calendar is still used for the prior/1d/5d sessions
around it).

Return formulas (round-5 decision 5, applied literally):

    event_day_return = event_close / prior_close - 1
    1d_return         = close_one_session_later / event_close - 1
    5d_return         = close_five_sessions_later / event_close - 1

Price-adjustment basis (round-5 decision 6; round-6 review issue 4): every
PriceObservation declares a PriceAdjustmentBasis. Only
SPLIT_AND_DIVIDEND_ADJUSTED and SPLIT_ADJUSTED_ONLY are usable for a normal
return; UNADJUSTED or UNKNOWN prices (or a corroborating group that
disagrees on basis) block that specific price point. An excess return
additionally requires the benchmark's resolved basis to MATCH the
security's own — comparing a dividend-adjusted security return against a
price-only-adjusted benchmark return would silently distort the excess
figure, so a basis mismatch blocks that excess-return field instead
(INCOMPATIBLE_ADJUSTMENT_BASIS).

Round-7 review: the SAME requirement applies to every security-price pair
compared within a single return, not just security-vs-benchmark: event
close vs. prior close, event close vs. +1/+5 session close, and (for §23)
current close vs. each long-term horizon's close. A basis mismatch in any
of these pairs leaves that specific return None with
INCOMPATIBLE_ADJUSTMENT_BASIS in the return's own blocking-reason field —
never silently computed across an invalid basis change.

Long-term horizon staleness (round-6 review, issue 3): resolving a
horizon's price is bounded by an explicit, caller-supplied
`long_term_horizon_tolerance_sessions` — the engine walks the calendar
backward from the horizon's target session by at most that many sessions
looking for a usable price. Exceeding the tolerance (or finding nothing at
all) reports INSUFFICIENT_PRICE_HISTORY rather than silently using an
arbitrarily stale price. The same walk is used to resolve the "current"
reference session for §23, for the same reason.

Sector resolution (round-5 decision 7; round-6 review issue 5): resolved
point-in-time at EACH point that needs it — the event session for §22, and
EACH horizon's own resolved session for §23 (a company's sector
classification may have been different further back), never at "today" or
at the query's `as_of`.

Economic interpretability (round 8, V2.2 §81.16 retrofit — approved
`methodology_v2.2`): `evaluate_event_repricing()` accepts two optional,
purely caller-supplied assertions, never inferred or computed by this
engine: `overlapping_event_reference_ids` (other known material events for
this same security that materially overlap the event's return window —
this module remains decoupled from `change_discovery`, so it cannot look
these up itself) and `session_state_is_normal` (whether the relevant
trading session is known to be free of a halt/shortened-session/other
abnormality this engine's `TradingCalendar` does not model). These combine
into one `EconomicInterpretabilityStatus` (CLEAN/CONTAMINATED/UNKNOWN,
repricing/enums.py) stored on `EventRepricing`. The numeric return fields
are still computed and stored exactly as before when mathematically
possible — this status never nulls out a computable number and never
attempts to allocate/attribute the move across the overlapping events; it
only tells a downstream consumer whether the number is safe to treat as
clean single-event evidence. Neither parameter is required: omitting both
(the pre-retrofit calling convention) yields UNKNOWN, never a silent CLEAN.
"""

from __future__ import annotations

import calendar
import datetime as dt
from typing import Mapping, Optional, Sequence

from investment_engine.point_in_time.data_health import DataHealthRunRepository, DataHealthStatus
from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.point_in_time.universe import UniverseSnapshotRepository
from investment_engine.repricing.classification import RepricingClassificationFn, RepricingClassificationInputs
from investment_engine.repricing.enums import (
    EconomicInterpretabilityStatus,
    PriceAdjustmentBasis,
    RepricingBlockingReason,
    RepricingClassification,
    RerateHorizon,
    ValuationConsensusStatus,
)
from investment_engine.repricing.errors import RepricingClassificationContractError
from investment_engine.repricing.event_repricing import EventRepricing, EventRepricingRepository
from investment_engine.repricing.long_term_rerating import (
    HorizonReturn,
    LongTermRerating,
    LongTermReratingRepository,
)
from investment_engine.repricing.prices import PriceObservation, PriceObservationRepository
from investment_engine.repricing.trading_calendar import TradingCalendar

_SUITABLE_ADJUSTMENT_BASES = {
    PriceAdjustmentBasis.SPLIT_AND_DIVIDEND_ADJUSTED,
    PriceAdjustmentBasis.SPLIT_ADJUSTED_ONLY,
}

_HORIZON_MONTHS: dict[RerateHorizon, int] = {
    RerateHorizon.SIX_MONTHS: 6,
    RerateHorizon.ONE_YEAR: 12,
    RerateHorizon.THREE_YEARS: 36,
    RerateHorizon.FIVE_YEARS: 60,
}


def _sorted_by_observation_id(group: list[PriceObservation]) -> list[PriceObservation]:
    """A stable, deterministic ordering for a group of corroborating
    (agreeing, adjustment-basis-consistent) independent price claims, keyed
    on observation_id — a structural identifier, never a source-quality
    ranking. Only used to pick a single canonical representative after a
    group is confirmed to agree on both value and adjustment basis; never
    used to decide which value or basis "wins" (mirrors Phase 2's
    _sorted_by_observation_id, reimplemented locally to keep the two
    modules decoupled)."""
    return sorted(group, key=lambda o: o.observation_id)


def _source_ids(observations: list[PriceObservation]) -> tuple[str, ...]:
    return tuple(sorted({o.source_id for o in observations if o.source_id is not None}))


def _economic_interpretability(
    overlapping_event_reference_ids: Optional[Sequence[str]],
    session_state_is_normal: Optional[bool],
) -> tuple[EconomicInterpretabilityStatus, Optional[tuple[str, ...]]]:
    """V2.2 §81.16 retrofit: combines two caller-supplied assertions (never
    inferred by this engine — see EconomicInterpretabilityStatus's
    docstring) into one typed status. Contamination is sticky (either
    condition being bad makes the whole return CONTAMINATED); either
    condition being unassessed makes it UNKNOWN unless contamination was
    already found; CLEAN requires both to be explicitly assessed and both
    to be fine."""
    overlap_ids = tuple(overlapping_event_reference_ids) if overlapping_event_reference_ids is not None else None
    overlap_found = bool(overlap_ids)
    session_abnormal = session_state_is_normal is False
    if overlap_found or session_abnormal:
        return EconomicInterpretabilityStatus.CONTAMINATED, overlap_ids
    if overlap_ids is None or session_state_is_normal is None:
        return EconomicInterpretabilityStatus.UNKNOWN, overlap_ids
    return EconomicInterpretabilityStatus.CLEAN, overlap_ids


def _values_conflict(group: list[PriceObservation]) -> bool:
    if len(group) <= 1:
        return False
    first = group[0].close_price
    return any(o.close_price != first for o in group[1:])


def _group_adjustment_basis(group: list[PriceObservation]) -> tuple[Optional[PriceAdjustmentBasis], bool]:
    bases = {o.adjustment_basis for o in group}
    if len(bases) != 1:
        return None, False
    return next(iter(bases)), True


def _resolve_day_price(
    group: list[PriceObservation],
) -> tuple[Optional[PriceObservation], Optional[RepricingBlockingReason]]:
    """Resolves the single usable price for one (security, trading_date)
    group, or the reason it could not be resolved. An empty group returns
    (None, None) — the CALLER supplies NO_PRICE_FOR_SESSION (or a more
    specific reason it already knows) in that case."""
    if not group:
        return None, None
    if _values_conflict(group):
        return None, RepricingBlockingReason.CONFLICTING_PRICE_OBSERVATIONS
    basis, consistent = _group_adjustment_basis(group)
    if not consistent:
        return None, RepricingBlockingReason.INCONSISTENT_PRICE_ADJUSTMENT_BASIS
    if basis not in _SUITABLE_ADJUSTMENT_BASES:
        return None, RepricingBlockingReason.UNSUITABLE_PRICE_ADJUSTMENT_BASIS
    return _sorted_by_observation_id(group)[0], None


def _group_by_trading_date(
    observations: tuple[PriceObservation, ...],
) -> dict[dt.date, list[PriceObservation]]:
    grouped: dict[dt.date, list[PriceObservation]] = {}
    for observation in observations:
        grouped.setdefault(observation.trading_date, []).append(observation)
    return grouped


def _months_before(reference: dt.date, months: int) -> dt.date:
    """Pure calendar-month arithmetic (stdlib only), clamping the day to
    the target month's actual length (e.g. Aug 31 minus 6 months -> Feb 28
    or 29, never an invalid Feb 31)."""
    total = reference.year * 12 + (reference.month - 1) - months
    year, month0 = divmod(total, 12)
    month = month0 + 1
    day = min(reference.day, calendar.monthrange(year, month)[1])
    return dt.date(year, month, day)


def _resolve_price_within_tolerance(
    trading_calendar: TradingCalendar,
    security_groups: dict[dt.date, list[PriceObservation]],
    target_date: dt.date,
    tolerance_sessions: int,
) -> tuple[Optional[dt.date], Optional[PriceObservation], Optional[RepricingBlockingReason]]:
    """Walks the explicit calendar backward from the session at/before
    `target_date`, for at most `tolerance_sessions` further steps, looking
    for a usable price (round-6 review, issue 3). Stops at the first
    session that has ANY price group — resolving it (success, or the
    specific reason it is unusable) rather than skipping past a
    conflicting/unsuitable price to an even-older session, mirroring
    Phase 2's "stop at the first exclusion" rule. Only when no session
    within the tolerance window has any price data at all is the result
    INSUFFICIENT_PRICE_HISTORY."""
    session = trading_calendar.session_on_or_before(target_date)
    if session is None:
        return None, None, RepricingBlockingReason.NO_TRADING_SESSION_AVAILABLE
    steps = 0
    while session is not None and steps <= tolerance_sessions:
        group = security_groups.get(session)
        if group:
            obs, reason = _resolve_day_price(group)
            if obs is not None:
                return session, obs, None
            return session, None, reason
        session = trading_calendar.session_before(session)
        steps += 1
    return None, None, RepricingBlockingReason.INSUFFICIENT_PRICE_HISTORY


class RepricingEngine:
    """Orchestrates deterministic §22/§23 evaluations.

    Benchmark selection (round-5 decision 8) is entirely caller-supplied
    and explicit: one market benchmark security_id, plus a sector-name to
    benchmark-security_id mapping. A sector with no configured benchmark
    never falls back to the market benchmark or to zero — it is reported
    as explicitly unavailable (NO_BENCHMARK_CONFIGURED).

    `trading_calendar` and `long_term_horizon_tolerance_sessions` are both
    required, with no built-in default: which dates count as trading
    sessions, and how much staleness is tolerable for a long-term
    lookback, are methodology decisions this engine refuses to invent
    (round-6 review, issues 1 and 3).
    """

    def __init__(
        self,
        *,
        prices: PriceObservationRepository,
        universe: UniverseSnapshotRepository,
        data_health: DataHealthRunRepository,
        event_repricings: EventRepricingRepository,
        long_term_ratings: LongTermReratingRepository,
        trading_calendar: TradingCalendar,
        long_term_horizon_tolerance_sessions: int,
        market_benchmark_security_id: str,
        sector_benchmark_security_ids: Mapping[str, str],
        methodology_version: str,
        run_id: str,
        classification_rule: Optional[RepricingClassificationFn] = None,
    ) -> None:
        self._prices = prices
        self._universe = universe
        self._data_health = data_health
        self._event_repricings = event_repricings
        self._long_term_ratings = long_term_ratings
        self._trading_calendar = trading_calendar
        self._long_term_horizon_tolerance_sessions = long_term_horizon_tolerance_sessions
        self._market_benchmark_security_id = market_benchmark_security_id
        self._sector_benchmark_security_ids = dict(sector_benchmark_security_ids)
        self._methodology_version = methodology_version
        self._run_id = run_id
        self._classification_rule = classification_rule
        self._event_seq = 0
        self._rerating_seq = 0

    # --- §22: Immediate repricing gate -------------------------------------

    def evaluate_event_repricing(
        self,
        *,
        company_id: str,
        security_id: str,
        event_time: dt.datetime,
        as_of: dt.datetime,
        detected_at: Optional[dt.datetime] = None,
        event_reference_id: Optional[str] = None,
        event_session_override: Optional[dt.date] = None,
        overlapping_event_reference_ids: Optional[Sequence[str]] = None,
        session_state_is_normal: Optional[bool] = None,
    ) -> EventRepricing:
        require_timezone_aware("event_time", event_time)
        require_timezone_aware("as_of", as_of)
        detected_at = detected_at if detected_at is not None else as_of
        require_timezone_aware("detected_at", detected_at)

        # AmbiguousRevisionError from any repository call below is
        # deliberately never caught: a genuine simultaneous-revision
        # ambiguity must propagate, not be silently absorbed (same
        # invariant Phase 1/2 preserve).
        health_run = self._data_health.latest_as_of(as_of)
        data_health_status = health_run.status if health_run is not None else None
        if data_health_status is DataHealthStatus.INVALID:
            return self._store_event_repricing(
                company_id=company_id,
                security_id=security_id,
                event_reference_id=event_reference_id,
                event_time=event_time,
                detected_at=detected_at,
                as_of=as_of,
                classification=RepricingClassification.UNKNOWN,
                blocking_reason=RepricingBlockingReason.DATA_UNHEALTHY,
                data_health_status=data_health_status,
            )

        security_observations = self._prices.research_as_of(security_id, as_of)
        security_groups = _group_by_trading_date(security_observations)

        # Round-6 review, issues 1-2: the event session comes from the
        # explicit calendar (close-time-aware, so an after-hours event
        # resolves to the NEXT session), or from the caller's explicit
        # override — never from whichever dates happen to have a price.
        if event_session_override is not None:
            event_session_date = event_session_override
        else:
            event_session_date = self._trading_calendar.first_session_at_or_after(event_time)
        if event_session_date is None:
            return self._store_event_repricing(
                company_id=company_id,
                security_id=security_id,
                event_reference_id=event_reference_id,
                event_time=event_time,
                detected_at=detected_at,
                as_of=as_of,
                classification=RepricingClassification.UNKNOWN,
                blocking_reason=RepricingBlockingReason.NO_TRADING_SESSION_AVAILABLE,
                data_health_status=data_health_status,
            )

        event_group = security_groups.get(event_session_date, [])
        event_price_obs, event_reason = _resolve_day_price(event_group)
        if event_price_obs is None:
            return self._store_event_repricing(
                company_id=company_id,
                security_id=security_id,
                event_reference_id=event_reference_id,
                event_time=event_time,
                detected_at=detected_at,
                as_of=as_of,
                event_session_date=event_session_date,
                classification=RepricingClassification.UNKNOWN,
                blocking_reason=event_reason or RepricingBlockingReason.NO_PRICE_FOR_SESSION,
                data_health_status=data_health_status,
                primary_source_ids=_source_ids(event_group),
            )

        prior_session_date = self._trading_calendar.session_before(event_session_date)
        if prior_session_date is None:
            return self._store_event_repricing(
                company_id=company_id,
                security_id=security_id,
                event_reference_id=event_reference_id,
                event_time=event_time,
                detected_at=detected_at,
                as_of=as_of,
                event_session_date=event_session_date,
                classification=RepricingClassification.UNKNOWN,
                blocking_reason=RepricingBlockingReason.NO_TRADING_SESSION_AVAILABLE,
                data_health_status=data_health_status,
                primary_source_ids=_source_ids(event_group),
            )

        prior_group = security_groups.get(prior_session_date, [])
        prior_price_obs, prior_reason = _resolve_day_price(prior_group)
        if prior_price_obs is None:
            return self._store_event_repricing(
                company_id=company_id,
                security_id=security_id,
                event_reference_id=event_reference_id,
                event_time=event_time,
                detected_at=detected_at,
                as_of=as_of,
                event_session_date=event_session_date,
                prior_session_date=prior_session_date,
                classification=RepricingClassification.UNKNOWN,
                blocking_reason=prior_reason or RepricingBlockingReason.NO_PRICE_FOR_SESSION,
                data_health_status=data_health_status,
                primary_source_ids=_source_ids(event_group),
                secondary_source_ids=_source_ids(prior_group),
            )

        # Round-7 review: a mismatched adjustment basis between the event
        # close and prior close is exactly as invalid as a mismatch
        # against a benchmark (issue 4, round 6) — comparing a
        # dividend-adjusted close against a price-only-adjusted close
        # silently distorts the return even though each individual price
        # is itself "suitable". This is treated as fatal to the whole
        # evaluation, the same way a missing prior price already is: there
        # is no meaningful event_day_return, and therefore nothing for 1d/
        # 5d/excess to be computed relative to.
        if event_price_obs.adjustment_basis != prior_price_obs.adjustment_basis:
            return self._store_event_repricing(
                company_id=company_id,
                security_id=security_id,
                event_reference_id=event_reference_id,
                event_time=event_time,
                detected_at=detected_at,
                as_of=as_of,
                event_session_date=event_session_date,
                prior_session_date=prior_session_date,
                classification=RepricingClassification.UNKNOWN,
                blocking_reason=RepricingBlockingReason.INCOMPATIBLE_ADJUSTMENT_BASIS,
                data_health_status=data_health_status,
                primary_source_ids=_source_ids(event_group),
                secondary_source_ids=_source_ids(prior_group),
            )

        event_close = event_price_obs.close_price
        prior_close = prior_price_obs.close_price
        event_day_return = event_close / prior_close - 1.0
        security_basis = event_price_obs.adjustment_basis

        # 1d/5d: EXACT calendar offsets. A missing intermediate session is
        # never silently bridged (round-6 review, issue 1) — if the exact
        # +1/+5 session has no usable price, the field stays None with an
        # explicit reason (round-6 review, issue 6), never filled from
        # whatever the next available price happens to be. Round-7 review:
        # a price that IS usable but on an adjustment basis incompatible
        # with the event close is likewise never diffed against it.
        one_day_session_date = self._trading_calendar.session_offset(event_session_date, 1)
        one_day_return: Optional[float] = None
        one_day_blocking_reason: Optional[RepricingBlockingReason] = None
        if one_day_session_date is None:
            one_day_blocking_reason = RepricingBlockingReason.NO_TRADING_SESSION_AVAILABLE
        else:
            one_day_obs, reason = _resolve_day_price(security_groups.get(one_day_session_date, []))
            if one_day_obs is None:
                one_day_blocking_reason = reason or RepricingBlockingReason.NO_PRICE_FOR_SESSION
            elif one_day_obs.adjustment_basis != security_basis:
                one_day_blocking_reason = RepricingBlockingReason.INCOMPATIBLE_ADJUSTMENT_BASIS
            else:
                one_day_return = one_day_obs.close_price / event_close - 1.0

        five_day_session_date = self._trading_calendar.session_offset(event_session_date, 5)
        five_day_return: Optional[float] = None
        five_day_blocking_reason: Optional[RepricingBlockingReason] = None
        if five_day_session_date is None:
            five_day_blocking_reason = RepricingBlockingReason.NO_TRADING_SESSION_AVAILABLE
        else:
            five_day_obs, reason = _resolve_day_price(security_groups.get(five_day_session_date, []))
            if five_day_obs is None:
                five_day_blocking_reason = reason or RepricingBlockingReason.NO_PRICE_FOR_SESSION
            elif five_day_obs.adjustment_basis != security_basis:
                five_day_blocking_reason = RepricingBlockingReason.INCOMPATIBLE_ADJUSTMENT_BASIS
            else:
                five_day_return = five_day_obs.close_price / event_close - 1.0

        market_excess_return, market_excess_reason, market_sources = self._excess_return(
            self._market_benchmark_security_id,
            as_of,
            event_session_date,
            prior_session_date,
            event_day_return,
            security_basis,
        )

        sector = self._resolve_sector(security_id, event_session_date)
        sector_benchmark_security_id: Optional[str] = None
        sector_excess_return: Optional[float] = None
        sector_excess_reason: Optional[RepricingBlockingReason] = None
        sector_sources: tuple[str, ...] = ()
        if sector is None:
            sector_excess_reason = RepricingBlockingReason.NO_SECTOR_ASSIGNED
        else:
            sector_benchmark_security_id = self._sector_benchmark_security_ids.get(sector)
            if sector_benchmark_security_id is None:
                sector_excess_reason = RepricingBlockingReason.NO_BENCHMARK_CONFIGURED
            else:
                sector_excess_return, sector_excess_reason, sector_sources = self._excess_return(
                    sector_benchmark_security_id,
                    as_of,
                    event_session_date,
                    prior_session_date,
                    event_day_return,
                    security_basis,
                )

        classification = self._classify(
            event_day_return, one_day_return, five_day_return, market_excess_return, sector_excess_return
        )

        primary_source_ids = _source_ids(event_group + prior_group)
        secondary_source_ids = tuple(sorted(set(market_sources) | set(sector_sources)))

        interpretability, overlap_ids = _economic_interpretability(
            overlapping_event_reference_ids, session_state_is_normal
        )

        return self._store_event_repricing(
            company_id=company_id,
            security_id=security_id,
            event_reference_id=event_reference_id,
            event_time=event_time,
            detected_at=detected_at,
            as_of=as_of,
            event_session_date=event_session_date,
            prior_session_date=prior_session_date,
            prior_close=prior_close,
            event_close=event_close,
            event_day_return=event_day_return,
            one_day_session_date=one_day_session_date,
            one_day_return=one_day_return,
            one_day_blocking_reason=one_day_blocking_reason,
            five_day_session_date=five_day_session_date,
            five_day_return=five_day_return,
            five_day_blocking_reason=five_day_blocking_reason,
            market_benchmark_security_id=self._market_benchmark_security_id,
            market_excess_return=market_excess_return,
            market_excess_blocking_reason=market_excess_reason,
            sector=sector,
            sector_benchmark_security_id=sector_benchmark_security_id,
            sector_excess_return=sector_excess_return,
            sector_excess_blocking_reason=sector_excess_reason,
            classification=classification,
            blocking_reason=None,
            data_health_status=data_health_status,
            primary_source_ids=primary_source_ids,
            secondary_source_ids=secondary_source_ids,
            economic_interpretability=interpretability,
            overlapping_event_reference_ids=overlap_ids,
            session_state_is_normal=session_state_is_normal,
        )

    # --- §23: Long-term rerating context -----------------------------------

    def evaluate_long_term_rerating(
        self,
        *,
        company_id: str,
        security_id: str,
        as_of: dt.datetime,
        detected_at: Optional[dt.datetime] = None,
    ) -> LongTermRerating:
        require_timezone_aware("as_of", as_of)
        detected_at = detected_at if detected_at is not None else as_of
        require_timezone_aware("detected_at", detected_at)

        health_run = self._data_health.latest_as_of(as_of)
        data_health_status = health_run.status if health_run is not None else None

        if data_health_status is DataHealthStatus.INVALID:
            horizons = tuple(
                HorizonReturn(
                    horizon=horizon,
                    reference_date=_months_before(as_of.date(), months),
                    resolved_date=None,
                    price_return=None,
                    sector=None,
                    sector_benchmark_security_id=None,
                    market_excess_return=None,
                    market_excess_blocking_reason=None,
                    sector_excess_return=None,
                    sector_excess_blocking_reason=None,
                    blocking_reason=RepricingBlockingReason.DATA_UNHEALTHY,
                )
                for horizon, months in _HORIZON_MONTHS.items()
            )
            return self._store_long_term_rerating(
                company_id=company_id,
                security_id=security_id,
                as_of=as_of,
                detected_at=detected_at,
                current_session_date=None,
                current_close=None,
                market_benchmark_security_id=self._market_benchmark_security_id,
                sector=None,
                sector_benchmark_security_id=None,
                horizons=horizons,
                data_health_status=data_health_status,
                primary_source_ids=(),
            )

        security_observations = self._prices.research_as_of(security_id, as_of)
        security_groups = _group_by_trading_date(security_observations)
        primary_sources: list[PriceObservation] = []

        # Round-6 review, issue 3: the "current" reference price is also
        # resolved via the tolerance-bounded calendar walk — an as_of long
        # after the security stopped trading must not silently pick up an
        # arbitrarily stale "current" price either.
        current_session_date, current_obs, current_reason = _resolve_price_within_tolerance(
            self._trading_calendar, security_groups, as_of.date(), self._long_term_horizon_tolerance_sessions
        )
        if current_session_date is not None and current_obs is not None:
            primary_sources.extend(security_groups[current_session_date])
        current_close = current_obs.close_price if current_obs is not None else None

        current_sector = (
            self._resolve_sector(security_id, current_session_date) if current_session_date is not None else None
        )
        current_sector_benchmark = (
            self._sector_benchmark_security_ids.get(current_sector) if current_sector is not None else None
        )

        horizons: list[HorizonReturn] = []
        for horizon, months in _HORIZON_MONTHS.items():
            reference_date = _months_before(as_of.date(), months)
            if current_close is None or current_session_date is None:
                horizons.append(
                    HorizonReturn(
                        horizon=horizon,
                        reference_date=reference_date,
                        resolved_date=None,
                        price_return=None,
                        sector=None,
                        sector_benchmark_security_id=None,
                        market_excess_return=None,
                        market_excess_blocking_reason=None,
                        sector_excess_return=None,
                        sector_excess_blocking_reason=None,
                        blocking_reason=current_reason or RepricingBlockingReason.INSUFFICIENT_PRICE_HISTORY,
                    )
                )
                continue

            resolved_date, horizon_obs, horizon_reason = _resolve_price_within_tolerance(
                self._trading_calendar, security_groups, reference_date, self._long_term_horizon_tolerance_sessions
            )
            if horizon_obs is None:
                horizons.append(
                    HorizonReturn(
                        horizon=horizon,
                        reference_date=reference_date,
                        resolved_date=resolved_date,
                        price_return=None,
                        sector=None,
                        sector_benchmark_security_id=None,
                        market_excess_return=None,
                        market_excess_blocking_reason=None,
                        sector_excess_return=None,
                        sector_excess_blocking_reason=None,
                        blocking_reason=horizon_reason or RepricingBlockingReason.INSUFFICIENT_PRICE_HISTORY,
                    )
                )
                continue

            # Round-7 review: the "current" close and this horizon's close
            # must share the same adjustment basis before being diffed —
            # otherwise the price_return itself would be computed across
            # an invalid basis change, exactly like the event/prior-close
            # check above.
            if horizon_obs.adjustment_basis != current_obs.adjustment_basis:
                horizons.append(
                    HorizonReturn(
                        horizon=horizon,
                        reference_date=reference_date,
                        resolved_date=resolved_date,
                        price_return=None,
                        sector=None,
                        sector_benchmark_security_id=None,
                        market_excess_return=None,
                        market_excess_blocking_reason=None,
                        sector_excess_return=None,
                        sector_excess_blocking_reason=None,
                        blocking_reason=RepricingBlockingReason.INCOMPATIBLE_ADJUSTMENT_BASIS,
                    )
                )
                continue

            price_return = current_close / horizon_obs.close_price - 1.0
            primary_sources.extend(security_groups[resolved_date])
            horizon_basis = horizon_obs.adjustment_basis

            market_excess, market_reason, _market_sources = self._excess_return(
                self._market_benchmark_security_id,
                as_of,
                current_session_date,
                resolved_date,
                price_return,
                horizon_basis,
            )

            # Round-6 review, issue 5: sector is resolved AT THIS
            # HORIZON'S OWN resolved session — not at "current" — since
            # the company's sector may have been different that far back.
            horizon_sector = self._resolve_sector(security_id, resolved_date)
            horizon_sector_benchmark: Optional[str] = None
            if horizon_sector is None:
                sector_excess, sector_reason = None, RepricingBlockingReason.NO_SECTOR_ASSIGNED
            else:
                horizon_sector_benchmark = self._sector_benchmark_security_ids.get(horizon_sector)
                if horizon_sector_benchmark is None:
                    sector_excess, sector_reason = None, RepricingBlockingReason.NO_BENCHMARK_CONFIGURED
                else:
                    sector_excess, sector_reason, _sector_sources = self._excess_return(
                        horizon_sector_benchmark,
                        as_of,
                        current_session_date,
                        resolved_date,
                        price_return,
                        horizon_basis,
                    )

            horizons.append(
                HorizonReturn(
                    horizon=horizon,
                    reference_date=reference_date,
                    resolved_date=resolved_date,
                    price_return=price_return,
                    sector=horizon_sector,
                    sector_benchmark_security_id=horizon_sector_benchmark,
                    market_excess_return=market_excess,
                    market_excess_blocking_reason=market_reason,
                    sector_excess_return=sector_excess,
                    sector_excess_blocking_reason=sector_reason,
                    blocking_reason=None,
                )
            )

        return self._store_long_term_rerating(
            company_id=company_id,
            security_id=security_id,
            as_of=as_of,
            detected_at=detected_at,
            current_session_date=current_session_date,
            current_close=current_close,
            market_benchmark_security_id=self._market_benchmark_security_id,
            sector=current_sector,
            sector_benchmark_security_id=current_sector_benchmark,
            horizons=tuple(horizons),
            data_health_status=data_health_status,
            primary_source_ids=_source_ids(primary_sources),
        )

    # --- shared helpers ------------------------------------------------

    def _resolve_sector(self, security_id: str, at_date: dt.date) -> Optional[str]:
        # Round-5 decision 7: sector is resolved AS OF THE EVENT/REFERENCE
        # DATE, never as of "today" and never as of the outer query's
        # as_of (which could be long after the date being evaluated) —
        # `UniverseSnapshotRepository.research_as_of` already guarantees
        # both knowable-by-T and effective-by-T for whatever T is passed.
        as_of_dt = dt.datetime.combine(at_date, dt.time.min, tzinfo=dt.timezone.utc)
        snapshots = self._universe.research_as_of(as_of_dt)
        matches = [s for s in snapshots if s.security_id == security_id]
        if not matches:
            return None
        return matches[0].sector

    def _excess_return(
        self,
        benchmark_security_id: Optional[str],
        as_of: dt.datetime,
        later_date: dt.date,
        earlier_date: dt.date,
        security_return: float,
        security_adjustment_basis: PriceAdjustmentBasis,
    ) -> tuple[Optional[float], Optional[RepricingBlockingReason], tuple[str, ...]]:
        if benchmark_security_id is None:
            return None, RepricingBlockingReason.NO_BENCHMARK_CONFIGURED, ()
        benchmark_observations = self._prices.research_as_of(benchmark_security_id, as_of)
        benchmark_groups = _group_by_trading_date(benchmark_observations)
        later_group = benchmark_groups.get(later_date, [])
        earlier_group = benchmark_groups.get(earlier_date, [])
        later_obs, later_reason = _resolve_day_price(later_group)
        earlier_obs, earlier_reason = _resolve_day_price(earlier_group)
        if later_obs is None or earlier_obs is None:
            reason = later_reason or earlier_reason or RepricingBlockingReason.NO_PRICE_FOR_SESSION
            return None, reason, ()
        # Round-6 review, issue 4: a security return computed on one
        # adjustment basis (e.g. dividend-adjusted) must never be diffed
        # against a benchmark return computed on a DIFFERENT basis (e.g.
        # price-only) — that comparison is not methodologically valid even
        # though both individual returns are each internally "suitable".
        if later_obs.adjustment_basis != security_adjustment_basis or earlier_obs.adjustment_basis != security_adjustment_basis:
            return None, RepricingBlockingReason.INCOMPATIBLE_ADJUSTMENT_BASIS, ()
        benchmark_return = later_obs.close_price / earlier_obs.close_price - 1.0
        excess = security_return - benchmark_return
        return excess, None, _source_ids(later_group + earlier_group)

    def _classify(
        self,
        event_day_return: Optional[float],
        one_day_return: Optional[float],
        five_day_return: Optional[float],
        market_excess_return: Optional[float],
        sector_excess_return: Optional[float],
    ) -> RepricingClassification:
        if self._classification_rule is None:
            return RepricingClassification.UNKNOWN
        inputs = RepricingClassificationInputs(
            event_day_return=event_day_return,
            one_day_return=one_day_return,
            five_day_return=five_day_return,
            market_excess_return=market_excess_return,
            sector_excess_return=sector_excess_return,
        )
        result = self._classification_rule(inputs)
        if not isinstance(result, RepricingClassification):
            raise RepricingClassificationContractError(
                "classification_rule must return a RepricingClassification member; got "
                f"{result!r} ({type(result).__name__}). Refusing to store any EventRepricing for "
                "this evaluation."
            )
        return result

    def _store_event_repricing(
        self,
        *,
        company_id: str,
        security_id: str,
        event_reference_id: Optional[str],
        event_time: dt.datetime,
        detected_at: dt.datetime,
        as_of: dt.datetime,
        classification: RepricingClassification,
        blocking_reason: Optional[RepricingBlockingReason],
        data_health_status: Optional[DataHealthStatus],
        event_session_date: Optional[dt.date] = None,
        prior_session_date: Optional[dt.date] = None,
        prior_close: Optional[float] = None,
        event_close: Optional[float] = None,
        event_day_return: Optional[float] = None,
        one_day_session_date: Optional[dt.date] = None,
        one_day_return: Optional[float] = None,
        one_day_blocking_reason: Optional[RepricingBlockingReason] = None,
        five_day_session_date: Optional[dt.date] = None,
        five_day_return: Optional[float] = None,
        five_day_blocking_reason: Optional[RepricingBlockingReason] = None,
        market_benchmark_security_id: Optional[str] = None,
        market_excess_return: Optional[float] = None,
        market_excess_blocking_reason: Optional[RepricingBlockingReason] = None,
        sector: Optional[str] = None,
        sector_benchmark_security_id: Optional[str] = None,
        sector_excess_return: Optional[float] = None,
        sector_excess_blocking_reason: Optional[RepricingBlockingReason] = None,
        primary_source_ids: tuple[str, ...] = (),
        secondary_source_ids: tuple[str, ...] = (),
        economic_interpretability: EconomicInterpretabilityStatus = EconomicInterpretabilityStatus.UNKNOWN,
        overlapping_event_reference_ids: Optional[tuple[str, ...]] = None,
        session_state_is_normal: Optional[bool] = None,
    ) -> EventRepricing:
        self._event_seq += 1
        record = EventRepricing(
            event_repricing_id=f"{self._run_id}-event-{self._event_seq}",
            run_id=self._run_id,
            methodology_version=self._methodology_version,
            company_id=company_id,
            security_id=security_id,
            event_reference_id=event_reference_id,
            event_time=event_time,
            detected_at=detected_at,
            evaluation_as_of=as_of,
            event_session_date=event_session_date,
            prior_session_date=prior_session_date,
            prior_close=prior_close,
            event_close=event_close,
            event_day_return=event_day_return,
            one_day_session_date=one_day_session_date,
            one_day_return=one_day_return,
            one_day_blocking_reason=one_day_blocking_reason,
            five_day_session_date=five_day_session_date,
            five_day_return=five_day_return,
            five_day_blocking_reason=five_day_blocking_reason,
            market_benchmark_security_id=market_benchmark_security_id,
            market_excess_return=market_excess_return,
            market_excess_blocking_reason=market_excess_blocking_reason,
            sector=sector,
            sector_benchmark_security_id=sector_benchmark_security_id,
            sector_excess_return=sector_excess_return,
            sector_excess_blocking_reason=sector_excess_blocking_reason,
            pre_event_valuation=None,
            post_event_valuation=None,
            pre_event_consensus=None,
            post_event_consensus=None,
            valuation_consensus_status=ValuationConsensusStatus.NOT_YET_ASSESSED,
            classification=classification,
            blocking_reason=blocking_reason,
            data_health_status=data_health_status,
            primary_source_ids=primary_source_ids,
            secondary_source_ids=secondary_source_ids,
            economic_interpretability=economic_interpretability,
            overlapping_event_reference_ids=overlapping_event_reference_ids,
            session_state_is_normal=session_state_is_normal,
        )
        self._event_repricings.add(record)
        return record

    def _store_long_term_rerating(
        self,
        *,
        company_id: str,
        security_id: str,
        as_of: dt.datetime,
        detected_at: dt.datetime,
        current_session_date: Optional[dt.date],
        current_close: Optional[float],
        market_benchmark_security_id: Optional[str],
        sector: Optional[str],
        sector_benchmark_security_id: Optional[str],
        horizons: tuple[HorizonReturn, ...],
        data_health_status: Optional[DataHealthStatus],
        primary_source_ids: tuple[str, ...],
    ) -> LongTermRerating:
        self._rerating_seq += 1
        record = LongTermRerating(
            rerating_id=f"{self._run_id}-rerating-{self._rerating_seq}",
            run_id=self._run_id,
            methodology_version=self._methodology_version,
            company_id=company_id,
            security_id=security_id,
            as_of=as_of,
            detected_at=detected_at,
            evaluation_as_of=as_of,
            current_session_date=current_session_date,
            current_close=current_close,
            market_benchmark_security_id=market_benchmark_security_id,
            sector=sector,
            sector_benchmark_security_id=sector_benchmark_security_id,
            horizons=horizons,
            data_health_status=data_health_status,
            primary_source_ids=primary_source_ids,
        )
        self._long_term_ratings.add(record)
        return record
