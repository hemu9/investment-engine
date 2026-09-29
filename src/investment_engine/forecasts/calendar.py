"""`ExpectedEvent` / the Expectation Calendar, per docs/ENGINE_SPEC.md
§38, §71, Principle 7 ("absence is evidence").

`EventResolutionStatus` IS a closed enum here -- unlike `Forecast.status`
or `OmittedRiskReview.risk_category`, §38 gives an explicit, exhaustive
four-value vocabulary verbatim ("OCCURRED, DELAYED, FAILED_TO_OCCUR,
UNKNOWN"), so reusing it as a closed `Enum` is not inventing
methodology -- it is the one case in this slice where the canonical
spec already defines the exhaustive vocabulary.

`ExpectedEvent.importance`, by contrast, has no ENGINE_SPEC-defined
vocabulary at all (§38 names the field, never its values) and is kept
as free text for the same reason `Forecast.status` and
`OmittedRiskReview.risk_category` are.

The deterministic MONITOR that would watch real evidence over time and
transition a stored event's `resolution_status` (§38: "the system must
detect: something expected DID NOT happen") is Thesis Watch (§46)
territory -- a later phase, per the architecture map placing Thesis
Watch strictly after the Expectation Calendar box. This module
provides the immutable calendar-entry record and its repository/query
surface (`InMemoryExpectationCalendarRepository`, which IS "the
calendar" -- §38 names the store, not a separate aggregate schema) --
it does not build that monitor, and a stored `ExpectedEvent`'s
`resolution_status` is never mutated after creation; a later, better-
informed record about the same milestone is a new, independent
`ExpectedEvent`, matching every other append-only record in this
codebase.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, require_timezone_aware
from investment_engine.underwriting.scenarios import ScenarioSetRepository

__all__ = [
    "EventResolutionStatus",
    "ExpectedEvent",
    "ExpectationCalendarRepository",
    "InMemoryExpectationCalendarRepository",
]


class EventResolutionStatus(Enum):
    """§38's exhaustive, verbatim four-value vocabulary."""

    OCCURRED = "OCCURRED"
    DELAYED = "DELAYED"
    FAILED_TO_OCCUR = "FAILED_TO_OCCUR"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class ExpectedEvent:
    """One expected thesis milestone, per §38. `subject_kind`/
    `subject_id` are an opaque reference (mirrors `Forecast` and
    `research_timing.ResearchTimingRecord`), since the `Thesis` object
    (§39) is out of scope for this phase. `scenario_set_id` is
    `Optional` -- linked only when a caller actually derives this
    milestone from a scenario's `conditions_required`.

    At least one of `expected_date`/(`expected_window_start` and
    `expected_window_end` together) is required -- an expectation with
    no timing information at all cannot later be judged `DELAYED` or
    `FAILED_TO_OCCUR` against anything.
    """

    expected_event_id: str
    company_id: str
    security_id: Optional[str]
    subject_kind: str
    subject_id: str
    scenario_set_id: Optional[str]

    expected_event: str
    expected_date: Optional[dt.datetime]
    expected_window_start: Optional[dt.datetime]
    expected_window_end: Optional[dt.datetime]

    importance: str
    source: str
    resolution_status: EventResolutionStatus

    as_of_time: dt.datetime
    detected_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        _validate_expected_event_invariants(self)


def _validate_expected_event_invariants(event: ExpectedEvent) -> None:
    """Every canonical `ExpectedEvent` invariant, re-derived fresh from
    `event`'s own current field values. Shared by `__post_init__` and
    the repository's `add()`."""
    require_timezone_aware("expected_date", event.expected_date)
    require_timezone_aware("expected_window_start", event.expected_window_start)
    require_timezone_aware("expected_window_end", event.expected_window_end)
    require_timezone_aware("as_of_time", event.as_of_time)
    require_timezone_aware("detected_at", event.detected_at)
    require_timezone_aware("ingested_at", event.ingested_at)
    require_timezone_aware("recorded_at", event.recorded_at)

    if not event.expected_event_id or not event.expected_event_id.strip():
        raise ValueError("expected_event_id must be a non-empty string")
    if not event.company_id or not event.company_id.strip():
        raise ValueError("company_id must be a non-empty string")
    if not event.subject_kind or not event.subject_kind.strip():
        raise ValueError("subject_kind must be a non-empty string")
    if not event.subject_id or not event.subject_id.strip():
        raise ValueError("subject_id must be a non-empty string")
    if not event.expected_event or not event.expected_event.strip():
        raise ValueError("expected_event must be a non-empty string")
    if not event.importance or not event.importance.strip():
        raise ValueError("importance must be a non-empty string")
    if not event.source or not event.source.strip():
        raise ValueError("source must be a non-empty string")

    if not isinstance(event.resolution_status, EventResolutionStatus):
        raise ValueError(f"resolution_status must be an EventResolutionStatus member, got {event.resolution_status!r}")

    has_window = event.expected_window_start is not None or event.expected_window_end is not None
    if has_window and (event.expected_window_start is None or event.expected_window_end is None):
        raise ValueError(
            "expected_window_start and expected_window_end must both be present or both be None, got "
            f"start={event.expected_window_start!r}, end={event.expected_window_end!r}"
        )
    if event.expected_window_start is not None and event.expected_window_end is not None:
        if event.expected_window_start > event.expected_window_end:
            raise ValueError(
                f"expected_window_start ({event.expected_window_start}) must not be after expected_window_end "
                f"({event.expected_window_end})"
            )
    if event.expected_date is None and not has_window:
        raise ValueError(
            f"ExpectedEvent {event.expected_event_id!r} has neither expected_date nor an expected_window -- an "
            "expectation with no timing information cannot later be judged DELAYED or FAILED_TO_OCCUR"
        )


class ExpectationCalendarRepository(ABC):
    @abstractmethod
    def add(self, event: ExpectedEvent) -> None: ...

    @abstractmethod
    def get(self, expected_event_id: str) -> Optional[ExpectedEvent]: ...

    @abstractmethod
    def for_subject(self, subject_kind: str, subject_id: str) -> tuple[ExpectedEvent, ...]: ...

    @abstractmethod
    def for_scenario_set(self, scenario_set_id: str) -> tuple[ExpectedEvent, ...]: ...

    @abstractmethod
    def all(self) -> tuple[ExpectedEvent, ...]:
        """Every stored calendar entry, across every subject/company, in
        `(expected_event_id)` order -- added for the daily input
        acquisition layer (`orchestration.daily_input_acquisition`),
        which needs to find every still-open ExpectedEvent for a given
        company/security WITHOUT a query this repository has never
        offered (there is no `for_company`) -- mirrors
        `ThesisVersionRepository.all()`/`ExpectedEventResolutionRepository.
        all()`'s own identical precedent and rationale."""


class InMemoryExpectationCalendarRepository(ExpectationCalendarRepository):
    """Keyed by permanent `expected_event_id` -- calendar entries are
    immutable facts about what was expected and when (§38); a later
    resolution or a revised expectation is a new, independent record,
    never a mutation of this one (see module docstring). `add()`
    independently re-validates every invariant, and independently
    re-verifies an optionally-referenced `ScenarioSet`."""

    def __init__(self, *, scenario_sets: ScenarioSetRepository) -> None:
        self._scenario_sets = scenario_sets
        self._by_id: dict[str, ExpectedEvent] = {}

    def add(self, event: ExpectedEvent) -> None:
        if event.expected_event_id in self._by_id:
            raise ValueError(f"expected_event_id {event.expected_event_id!r} already exists; calendar entries are permanent")

        _validate_expected_event_invariants(event)

        if event.scenario_set_id is not None:
            scenario_set = self._scenario_sets.get(event.scenario_set_id)
            if scenario_set is None:
                raise ValueError(
                    f"ExpectedEvent {event.expected_event_id!r} references scenario_set_id {event.scenario_set_id!r}, "
                    "which does not exist"
                )
            if scenario_set.company_id != event.company_id:
                raise ValueError(
                    f"ExpectedEvent {event.expected_event_id!r} has company_id {event.company_id!r}, which does not "
                    f"match its referenced ScenarioSet {scenario_set.scenario_set_id!r}'s company_id "
                    f"{scenario_set.company_id!r}"
                )
            if scenario_set.security_id is not None and event.security_id is not None and scenario_set.security_id != event.security_id:
                raise ValueError(
                    f"ExpectedEvent {event.expected_event_id!r} has security_id {event.security_id!r}, which does "
                    f"not match its referenced ScenarioSet {scenario_set.scenario_set_id!r}'s security_id "
                    f"{scenario_set.security_id!r}"
                )
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=event.as_of_time, dependent_recorded_at=event.recorded_at,
                dependency_publicly_available_at=scenario_set.as_of_time, dependency_recorded_at=scenario_set.recorded_at,
                dependent_label=f"ExpectedEvent {event.expected_event_id!r}",
                dependency_label=f"its referenced ScenarioSet {scenario_set.scenario_set_id!r}",
            )

        self._by_id[event.expected_event_id] = event

    def get(self, expected_event_id: str) -> Optional[ExpectedEvent]:
        return self._by_id.get(expected_event_id)

    def for_subject(self, subject_kind: str, subject_id: str) -> tuple[ExpectedEvent, ...]:
        matches = [e for e in self._by_id.values() if e.subject_kind == subject_kind and e.subject_id == subject_id]
        return tuple(sorted(matches, key=lambda e: e.expected_date or e.expected_window_start))

    def for_scenario_set(self, scenario_set_id: str) -> tuple[ExpectedEvent, ...]:
        matches = [e for e in self._by_id.values() if e.scenario_set_id == scenario_set_id]
        return tuple(sorted(matches, key=lambda e: e.expected_date or e.expected_window_start))

    def all(self) -> tuple[ExpectedEvent, ...]:
        return tuple(sorted(self._by_id.values(), key=lambda e: e.expected_event_id))
