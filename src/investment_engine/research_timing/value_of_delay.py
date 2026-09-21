"""`VALUE_OF_DELAY_ASSESSMENT`, per docs/ENGINE_SPEC.md §81.12.

`delay_status` is derived deterministically and unambiguously from exactly
`deadline_at`, `catalyst_window_end` and `as_of_time` — no other input,
and never a numeric expected value of waiting. `catalyst_window_start` is
preserved as a fact only; it never enters the derivation and never
creates a fourth, hidden status. There is no "window closing soon" state
or threshold in this phase, and none is added here.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, require_timezone_aware
from investment_engine.research_timing.timing import ResearchTimingRecordRepository

__all__ = [
    "DelayStatus",
    "derive_delay_status",
    "ValueOfDelayAssessment",
    "ValueOfDelayAssessmentRepository",
    "InMemoryValueOfDelayAssessmentRepository",
]


class DelayStatus(Enum):
    """§81.12's closed, three-state vocabulary. No finer "closing soon"
    state exists, and none is to be added."""

    NO_HARD_DEADLINE = "NO_HARD_DEADLINE"
    WINDOW_OPEN = "WINDOW_OPEN"
    WINDOW_CLOSED = "WINDOW_CLOSED"


def derive_delay_status(
    *, deadline_at: Optional[dt.datetime], catalyst_window_end: Optional[dt.datetime], as_of_time: dt.datetime,
) -> DelayStatus:
    """The exact, unambiguous §81.12 derivation:

    1. Let the applicable closing times be whichever of deadline_at/
       catalyst_window_end are non-null.
    2. If neither is present, NO_HARD_DEADLINE.
    3. Otherwise effective_closing_at = the earlier of the applicable
       closing times (or the one present, if only one is).
    4. WINDOW_OPEN if as_of_time < effective_closing_at; otherwise
       WINDOW_CLOSED (equality closes the window).
    """
    require_timezone_aware("as_of_time", as_of_time)
    require_timezone_aware("deadline_at", deadline_at)
    require_timezone_aware("catalyst_window_end", catalyst_window_end)

    applicable_closing_times = [t for t in (deadline_at, catalyst_window_end) if t is not None]
    if not applicable_closing_times:
        return DelayStatus.NO_HARD_DEADLINE
    effective_closing_at = min(applicable_closing_times)
    return DelayStatus.WINDOW_OPEN if as_of_time < effective_closing_at else DelayStatus.WINDOW_CLOSED


@dataclass(frozen=True)
class ValueOfDelayAssessment:
    """References its `ResearchTimingRecord` by id rather than copying its
    timestamps. `deadline_at`/`catalyst_window_start`/`catalyst_window_end`
    are preserved as explicit facts; this assessment interprets them for
    the timing question, it does not replace either. Never computes a
    numeric expected value of waiting."""

    value_of_delay_id: str
    run_id: str
    methodology_version: str

    company_id: str
    security_id: Optional[str]

    research_timing_id: str

    deadline_at: Optional[dt.datetime]
    catalyst_window_start: Optional[dt.datetime]
    catalyst_window_end: Optional[dt.datetime]

    delay_status: DelayStatus
    rationale: str

    as_of_time: dt.datetime
    detected_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        _validate_value_of_delay_assessment_invariants(self)


def _validate_value_of_delay_assessment_invariants(assessment: "ValueOfDelayAssessment") -> None:
    """Every canonical `ValueOfDelayAssessment` object-level invariant,
    re-derived fresh from `assessment`'s own current field values.
    Shared by `ValueOfDelayAssessment.__post_init__` (construction time)
    and `InMemoryValueOfDelayAssessmentRepository.add()` (storage time,
    before its own cross-record checks) so both call sites enforce
    exactly the same rule, from scratch, rather than the repository
    trusting that construction-time validation still holds for whatever
    object it was actually handed."""
    require_timezone_aware("deadline_at", assessment.deadline_at)
    require_timezone_aware("catalyst_window_start", assessment.catalyst_window_start)
    require_timezone_aware("catalyst_window_end", assessment.catalyst_window_end)
    require_timezone_aware("as_of_time", assessment.as_of_time)
    require_timezone_aware("detected_at", assessment.detected_at)
    require_timezone_aware("ingested_at", assessment.ingested_at)
    require_timezone_aware("recorded_at", assessment.recorded_at)

    if not assessment.value_of_delay_id or not assessment.value_of_delay_id.strip():
        raise ValueError("value_of_delay_id must be a non-empty string")
    if not assessment.company_id or not assessment.company_id.strip():
        raise ValueError("company_id must be a non-empty string")
    if not assessment.research_timing_id or not assessment.research_timing_id.strip():
        raise ValueError("research_timing_id must be a non-empty string")
    if not assessment.rationale or not assessment.rationale.strip():
        raise ValueError("rationale must be a non-empty string")

    if not isinstance(assessment.delay_status, DelayStatus):
        raise ValueError(f"delay_status must be a DelayStatus member, got {assessment.delay_status!r}")

    if (
        assessment.catalyst_window_start is not None and assessment.catalyst_window_end is not None
        and assessment.catalyst_window_start > assessment.catalyst_window_end
    ):
        raise ValueError(
            f"catalyst_window_start ({assessment.catalyst_window_start}) must not be after catalyst_window_end "
            f"({assessment.catalyst_window_end})"
        )

    expected_status = derive_delay_status(
        deadline_at=assessment.deadline_at, catalyst_window_end=assessment.catalyst_window_end,
        as_of_time=assessment.as_of_time,
    )
    if assessment.delay_status is not expected_status:
        raise ValueError(
            f"delay_status={assessment.delay_status.value} does not match the deterministic derivation "
            f"({expected_status.value}) from deadline_at/catalyst_window_end/as_of_time"
        )


class ValueOfDelayAssessmentRepository(ABC):
    @abstractmethod
    def add(self, assessment: ValueOfDelayAssessment) -> None: ...

    @abstractmethod
    def get(self, value_of_delay_id: str) -> Optional[ValueOfDelayAssessment]: ...


class InMemoryValueOfDelayAssessmentRepository(ValueOfDelayAssessmentRepository):
    """Keyed by permanent `value_of_delay_id`. `add()` first independently
    re-validates the assessment's own object-level invariants (via the
    same shared validator called by `__post_init__`), never trusting
    that construction-time validation still holds for a frozen object
    that could have been tampered via `object.__setattr__` after
    construction; it then independently re-verifies, against the actual
    referenced `ResearchTimingRecord`: the record exists; entity/security
    correspondence; point-in-time integrity; and that `delay_status` is
    an exact re-derived match of the deterministic rule."""

    def __init__(self, *, research_timing_records: ResearchTimingRecordRepository) -> None:
        self._research_timing_records = research_timing_records
        self._by_id: dict[str, ValueOfDelayAssessment] = {}

    def add(self, assessment: ValueOfDelayAssessment) -> None:
        if assessment.value_of_delay_id in self._by_id:
            raise ValueError(f"value_of_delay_id {assessment.value_of_delay_id!r} already exists; assessments are permanent")

        _validate_value_of_delay_assessment_invariants(assessment)

        timing_record = self._research_timing_records.get(assessment.research_timing_id)
        if timing_record is None:
            raise ValueError(
                f"ValueOfDelayAssessment {assessment.value_of_delay_id!r} references research_timing_id "
                f"{assessment.research_timing_id!r}, which does not exist"
            )
        if timing_record.company_id != assessment.company_id:
            raise ValueError(
                f"ValueOfDelayAssessment {assessment.value_of_delay_id!r} has company_id {assessment.company_id!r}, "
                f"which does not match its referenced ResearchTimingRecord {timing_record.research_timing_id!r}'s "
                f"company_id {timing_record.company_id!r}"
            )
        if timing_record.security_id is not None and assessment.security_id is not None and timing_record.security_id != assessment.security_id:
            raise ValueError(
                f"ValueOfDelayAssessment {assessment.value_of_delay_id!r} has security_id {assessment.security_id!r}, "
                f"which does not match its referenced ResearchTimingRecord {timing_record.research_timing_id!r}'s "
                f"security_id {timing_record.security_id!r}"
            )

        require_dependent_not_before_dependency(
            dependent_publicly_available_at=assessment.as_of_time, dependent_recorded_at=assessment.recorded_at,
            dependency_publicly_available_at=timing_record.as_of_time, dependency_recorded_at=timing_record.recorded_at,
            dependent_label=f"ValueOfDelayAssessment {assessment.value_of_delay_id!r}",
            dependency_label=f"its referenced ResearchTimingRecord {timing_record.research_timing_id!r}",
        )

        expected_status = derive_delay_status(
            deadline_at=assessment.deadline_at, catalyst_window_end=assessment.catalyst_window_end,
            as_of_time=assessment.as_of_time,
        )
        if assessment.delay_status is not expected_status:
            raise ValueError(
                f"ValueOfDelayAssessment {assessment.value_of_delay_id!r} has delay_status="
                f"{assessment.delay_status.value}, but the deterministic re-derivation is "
                f"{expected_status.value} — a stored delay_status must exactly match the rule"
            )

        self._by_id[assessment.value_of_delay_id] = assessment

    def get(self, value_of_delay_id: str) -> Optional[ValueOfDelayAssessment]:
        return self._by_id.get(value_of_delay_id)
