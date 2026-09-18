"""EventRepricing, per docs/ENGINE_SPEC.md §22 ("Immediate repricing gate").

Carries its own event identity (company_id, security_id, event_time)
directly, exactly like Phase 2's ChangeCandidate does — there is no shared
`Event` entity (round-5 decision 10). `event_reference_id` is an opaque,
caller-supplied string (e.g. a ChangeCandidate.candidate_id) for external
correlation only; this module never imports change_discovery, and
change_discovery never imports this module.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from investment_engine.point_in_time.data_health import DataHealthStatus
from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.repricing.enums import (
    EconomicInterpretabilityStatus,
    RepricingBlockingReason,
    RepricingClassification,
    ValuationConsensusStatus,
)


@dataclass(frozen=True)
class EventRepricing:
    """The complete record of one deterministic immediate-repricing
    evaluation. Always fully populated, whether or not a normal
    classification could be produced — an UNKNOWN classification is a
    legitimate, auditable answer (docs/ENGINE_SPEC.md §3.3), not an error
    path, and carries exactly the same evidentiary detail as a determined
    one.
    """

    event_repricing_id: str
    run_id: str
    methodology_version: str

    company_id: str
    security_id: str
    event_reference_id: Optional[str]

    event_time: dt.datetime
    detected_at: dt.datetime
    evaluation_as_of: dt.datetime

    event_session_date: Optional[dt.date]
    prior_session_date: Optional[dt.date]

    prior_close: Optional[float]
    event_close: Optional[float]
    event_day_return: Optional[float]

    one_day_session_date: Optional[dt.date]
    one_day_return: Optional[float]
    one_day_blocking_reason: Optional[RepricingBlockingReason]
    five_day_session_date: Optional[dt.date]
    five_day_return: Optional[float]
    five_day_blocking_reason: Optional[RepricingBlockingReason]

    market_benchmark_security_id: Optional[str]
    market_excess_return: Optional[float]
    market_excess_blocking_reason: Optional[RepricingBlockingReason]

    sector: Optional[str]
    sector_benchmark_security_id: Optional[str]
    sector_excess_return: Optional[float]
    sector_excess_blocking_reason: Optional[RepricingBlockingReason]

    # §22 lists these explicitly; Phase 4 (§24-25) owns the valuation model
    # and consensus data source. Never silently omitted (round-5 decision
    # 2): always present, always None in Phase 3, always paired with an
    # explicit status so a reader never mistakes "not built yet" for "we
    # checked and there is none".
    pre_event_valuation: Optional[float]
    post_event_valuation: Optional[float]
    pre_event_consensus: Optional[float]
    post_event_consensus: Optional[float]
    valuation_consensus_status: ValuationConsensusStatus

    classification: RepricingClassification
    blocking_reason: Optional[RepricingBlockingReason]
    data_health_status: Optional[DataHealthStatus]

    primary_source_ids: tuple[str, ...]
    secondary_source_ids: tuple[str, ...]

    # V2.2 §81.16 retrofit (round 8): whether event_day_return/1d/5d may be
    # treated as clean single-event evidence, per repricing/enums.py's
    # EconomicInterpretabilityStatus docstring. Defaulted (not inserted
    # earlier in the field list) so the pre-existing direct-construction
    # test in tests/repricing/test_valuation_consensus_fields.py, which
    # predates this retrofit, keeps working unmodified.
    economic_interpretability: EconomicInterpretabilityStatus = EconomicInterpretabilityStatus.UNKNOWN
    overlapping_event_reference_ids: Optional[tuple[str, ...]] = None
    session_state_is_normal: Optional[bool] = None

    def __post_init__(self) -> None:
        require_timezone_aware("event_time", self.event_time)
        require_timezone_aware("detected_at", self.detected_at)
        require_timezone_aware("evaluation_as_of", self.evaluation_as_of)
        if self.blocking_reason is not None and self.classification is not RepricingClassification.UNKNOWN:
            raise ValueError("blocking_reason may only be set when classification is UNKNOWN")
        if self.market_excess_blocking_reason is not None and self.market_excess_return is not None:
            raise ValueError("market_excess_blocking_reason may only be set when market_excess_return is None")
        if self.sector_excess_blocking_reason is not None and self.sector_excess_return is not None:
            raise ValueError("sector_excess_blocking_reason may only be set when sector_excess_return is None")
        if self.one_day_blocking_reason is not None and self.one_day_return is not None:
            raise ValueError("one_day_blocking_reason may only be set when one_day_return is None")
        if self.five_day_blocking_reason is not None and self.five_day_return is not None:
            raise ValueError("five_day_blocking_reason may only be set when five_day_return is None")
        if not isinstance(self.valuation_consensus_status, ValuationConsensusStatus):
            raise ValueError(
                f"valuation_consensus_status must be a ValuationConsensusStatus member, got "
                f"{self.valuation_consensus_status!r}"
            )
        if self.valuation_consensus_status is ValuationConsensusStatus.NOT_YET_ASSESSED and any(
            value is not None
            for value in (
                self.pre_event_valuation,
                self.post_event_valuation,
                self.pre_event_consensus,
                self.post_event_consensus,
            )
        ):
            raise ValueError(
                "valuation/consensus fields must be None while valuation_consensus_status is "
                "NOT_YET_ASSESSED — Phase 3 has no valuation model or consensus source to populate them"
            )
        if not isinstance(self.economic_interpretability, EconomicInterpretabilityStatus):
            raise ValueError(
                f"economic_interpretability must be an EconomicInterpretabilityStatus member, got "
                f"{self.economic_interpretability!r}"
            )
        overlap_found = bool(self.overlapping_event_reference_ids)
        overlap_assessed = self.overlapping_event_reference_ids is not None
        session_assessed = self.session_state_is_normal is not None
        session_abnormal = self.session_state_is_normal is False
        if self.economic_interpretability is EconomicInterpretabilityStatus.CLEAN:
            if not (overlap_assessed and not overlap_found and session_assessed and not session_abnormal):
                raise ValueError(
                    "economic_interpretability may only be CLEAN when overlap was assessed and found "
                    "none AND session state was assessed and found normal"
                )
        elif self.economic_interpretability is EconomicInterpretabilityStatus.CONTAMINATED:
            if not (overlap_found or session_abnormal):
                raise ValueError(
                    "economic_interpretability may only be CONTAMINATED when an overlap was actually "
                    "found or the session state was actually found abnormal"
                )
        else:  # UNKNOWN
            if overlap_found or session_abnormal:
                raise ValueError(
                    "economic_interpretability must not be UNKNOWN when a contaminating condition was "
                    "actually found — it should be CONTAMINATED"
                )


class EventRepricingRepository(ABC):
    @abstractmethod
    def add(self, event_repricing: EventRepricing) -> None: ...

    @abstractmethod
    def get(self, event_repricing_id: str) -> Optional[EventRepricing]: ...

    @abstractmethod
    def for_security(self, security_id: str) -> tuple[EventRepricing, ...]: ...


class InMemoryEventRepricingRepository(EventRepricingRepository):
    def __init__(self) -> None:
        self._by_id: dict[str, EventRepricing] = {}

    def add(self, event_repricing: EventRepricing) -> None:
        if event_repricing.event_repricing_id in self._by_id:
            raise ValueError(
                f"event_repricing_id {event_repricing.event_repricing_id!r} already exists; "
                "records are immutable once recorded"
            )
        self._by_id[event_repricing.event_repricing_id] = event_repricing

    def get(self, event_repricing_id: str) -> Optional[EventRepricing]:
        return self._by_id.get(event_repricing_id)

    def for_security(self, security_id: str) -> tuple[EventRepricing, ...]:
        return tuple(e for e in self._by_id.values() if e.security_id == security_id)
