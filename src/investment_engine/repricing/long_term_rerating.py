"""LongTermRerating, per docs/ENGINE_SPEC.md §23.

Independent of any single discovered event (unlike EventRepricing/§22):
queryable for any (company_id, security_id, as_of). Computes ONLY the
deterministic price-return/excess-return side of §23 — "alongside:
historical valuation, estimate revisions, fundamental growth, major thesis
changes" is qualitative synthesis this phase does not attempt (it requires
Phase 4's valuation/estimates subsystem and/or human judgment; see
docs/PHASE_3_CHECKPOINT.md).
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from investment_engine.point_in_time.data_health import DataHealthStatus
from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.repricing.enums import RepricingBlockingReason, RerateHorizon


@dataclass(frozen=True)
class HorizonReturn:
    """One §23 lookback window's result. `reference_date` is the
    calendar-arithmetic target (e.g. exactly 6 months before the query
    date); `resolved_date` is the trading session actually used — found by
    walking the explicit TradingCalendar backward from `reference_date`
    within an explicit tolerance, never a date after `reference_date`
    (which would leak) and never an arbitrarily stale one (round-6 review:
    a tolerance-exceeded lookup reports INSUFFICIENT_PRICE_HISTORY rather
    than silently using a far-off price).

    `sector`/`sector_benchmark_security_id` are resolved AT THIS HORIZON'S
    OWN `resolved_date` (round-6 review, issue 5) — not at the query's
    "current" date — since a company's sector may have been different
    that far back."""

    horizon: RerateHorizon
    reference_date: dt.date
    resolved_date: Optional[dt.date]
    price_return: Optional[float]
    sector: Optional[str]
    sector_benchmark_security_id: Optional[str]
    market_excess_return: Optional[float]
    market_excess_blocking_reason: Optional[RepricingBlockingReason]
    sector_excess_return: Optional[float]
    sector_excess_blocking_reason: Optional[RepricingBlockingReason]
    blocking_reason: Optional[RepricingBlockingReason]

    def __post_init__(self) -> None:
        if self.blocking_reason is not None and self.price_return is not None:
            raise ValueError("blocking_reason may only be set when price_return is None")
        if self.market_excess_blocking_reason is not None and self.market_excess_return is not None:
            raise ValueError("market_excess_blocking_reason may only be set when market_excess_return is None")
        if self.sector_excess_blocking_reason is not None and self.sector_excess_return is not None:
            raise ValueError("sector_excess_blocking_reason may only be set when sector_excess_return is None")


@dataclass(frozen=True)
class LongTermRerating:
    rerating_id: str
    run_id: str
    methodology_version: str

    company_id: str
    security_id: str

    as_of: dt.datetime
    detected_at: dt.datetime
    evaluation_as_of: dt.datetime

    current_session_date: Optional[dt.date]
    current_close: Optional[float]

    market_benchmark_security_id: Optional[str]
    sector: Optional[str]
    sector_benchmark_security_id: Optional[str]

    horizons: tuple[HorizonReturn, ...]

    data_health_status: Optional[DataHealthStatus]
    primary_source_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        require_timezone_aware("as_of", self.as_of)
        require_timezone_aware("detected_at", self.detected_at)
        require_timezone_aware("evaluation_as_of", self.evaluation_as_of)
        horizon_kinds = tuple(h.horizon for h in self.horizons)
        if horizon_kinds != tuple(RerateHorizon):
            raise ValueError(
                f"a LongTermRerating must carry exactly one HorizonReturn per RerateHorizon member, "
                f"in order {tuple(RerateHorizon)}; got {horizon_kinds}"
            )


class LongTermReratingRepository(ABC):
    @abstractmethod
    def add(self, rerating: LongTermRerating) -> None: ...

    @abstractmethod
    def get(self, rerating_id: str) -> Optional[LongTermRerating]: ...

    @abstractmethod
    def for_security(self, security_id: str) -> tuple[LongTermRerating, ...]: ...


class InMemoryLongTermReratingRepository(LongTermReratingRepository):
    def __init__(self) -> None:
        self._by_id: dict[str, LongTermRerating] = {}

    def add(self, rerating: LongTermRerating) -> None:
        if rerating.rerating_id in self._by_id:
            raise ValueError(
                f"rerating_id {rerating.rerating_id!r} already exists; records are immutable once recorded"
            )
        self._by_id[rerating.rerating_id] = rerating

    def get(self, rerating_id: str) -> Optional[LongTermRerating]:
        return self._by_id.get(rerating_id)

    def for_security(self, security_id: str) -> tuple[LongTermRerating, ...]:
        return tuple(r for r in self._by_id.values() if r.security_id == security_id)
