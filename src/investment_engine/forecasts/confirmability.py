"""`ConfirmabilityState`, per
docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md §6
(approved for this slice; the full classifier decision procedure
remains unapproved).

Answers a narrow, existence-only question: does at least one real
`Forecast` or `ExpectedEvent` explicitly reference this `ScenarioSet`'s
own `scenario_set_id`? It proves only that a confirmation path was
ASSERTED (a real object, naming this scenario set by id, was actually
recorded) -- never that the reference is semantically relevant, that
the forecast/event has since resolved favorably, or that the company
will survive through it. `CatalystAlignmentState`
(`forecasts/catalyst_alignment.py`) is the separate, more specific
mechanism that checks the latter (does survival's own catalyst
reference align with a specific ExpectedEvent's date); this module
never duplicates that logic and carries no opinion about it.

No thesis-level horizon and no arbitrary date threshold are
introduced: this module does not ask "is the referencing Forecast/
ExpectedEvent within the thesis's horizon" (no canonical thesis-level
horizon exists yet to compare against -- §81.13 leaves that a Phase 9
question) -- it asks only whether a reference exists at all, exactly
as scoped by the RFC.

`as_of` respects the calling assessment's own historical cutoff,
preventing a Forecast/ExpectedEvent recorded (semantically) after that
cutoff from silently supplying confirmability to an earlier point-in-
time judgment -- the same anti-look-ahead discipline every other
Phase 8 point-in-time check in this codebase already applies.
Candidate records are read exclusively through each repository's own
public `for_scenario_set()` query method -- this module never reaches
into repository internals.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from enum import Enum

from investment_engine.forecasts.calendar import ExpectationCalendarRepository
from investment_engine.forecasts.ledger import ForecastRepository
from investment_engine.point_in_time.temporal import require_timezone_aware

__all__ = [
    "ConfirmabilityState",
    "ConfirmabilityResolution",
    "resolve_confirmability",
]


class ConfirmabilityState(Enum):
    """Two values only -- see module docstring. `NO_CONFIRMATION_PATH_RECORDED`
    is an insufficient-evidence state, never negative evidence: it means
    no qualifying reference was found as of the given cutoff, not that
    one was sought and found absent in some stronger sense."""

    NO_CONFIRMATION_PATH_RECORDED = "NO_CONFIRMATION_PATH_RECORDED"
    CONFIRMATION_PATH_RECORDED = "CONFIRMATION_PATH_RECORDED"


@dataclass(frozen=True)
class ConfirmabilityResolution:
    """`state` plus every contributing record's id, preserved for audit
    -- a caller can always trace CONFIRMATION_PATH_RECORDED back to the
    exact Forecast(s)/ExpectedEvent(s) that established it, never a bare
    unexplained boolean."""

    state: ConfirmabilityState
    contributing_forecast_ids: tuple[str, ...]
    contributing_expected_event_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.state, ConfirmabilityState):
            raise ValueError(f"state must be a ConfirmabilityState member, got {self.state!r}")
        object.__setattr__(self, "contributing_forecast_ids", tuple(self.contributing_forecast_ids))
        object.__setattr__(self, "contributing_expected_event_ids", tuple(self.contributing_expected_event_ids))
        if self.state is ConfirmabilityState.NO_CONFIRMATION_PATH_RECORDED and (
            self.contributing_forecast_ids or self.contributing_expected_event_ids
        ):
            raise ValueError(
                "NO_CONFIRMATION_PATH_RECORDED must not carry any contributing record ids, got "
                f"forecasts={self.contributing_forecast_ids!r}, expected_events={self.contributing_expected_event_ids!r}"
            )
        if self.state is ConfirmabilityState.CONFIRMATION_PATH_RECORDED and not (
            self.contributing_forecast_ids or self.contributing_expected_event_ids
        ):
            raise ValueError("CONFIRMATION_PATH_RECORDED requires at least one contributing forecast or expected-event id")


def resolve_confirmability(
    scenario_set_id: str, *, as_of: dt.datetime, forecasts: ForecastRepository, calendar: ExpectationCalendarRepository,
) -> ConfirmabilityResolution:
    """Pure, deterministic, read-only. Queries only through
    `forecasts.for_scenario_set()`/`calendar.for_scenario_set()` (both
    public repository interfaces), then filters to records whose own
    `as_of_time` is at or before `as_of` -- `as_of_time` plays the same
    "was this itself knowable by T" role here that it plays throughout
    Phase 8 (see `require_dependent_not_before_dependency`'s existing
    uses), so a Forecast/ExpectedEvent from after `as_of` cannot supply
    confirmability to a judgment being made as of an earlier point in
    time."""
    require_timezone_aware("as_of", as_of)
    if not scenario_set_id or not scenario_set_id.strip():
        raise ValueError("scenario_set_id must be a non-empty string")

    forecast_ids = tuple(
        f.forecast_id for f in forecasts.for_scenario_set(scenario_set_id) if f.as_of_time <= as_of
    )
    expected_event_ids = tuple(
        e.expected_event_id for e in calendar.for_scenario_set(scenario_set_id) if e.as_of_time <= as_of
    )

    state = (
        ConfirmabilityState.CONFIRMATION_PATH_RECORDED
        if (forecast_ids or expected_event_ids)
        else ConfirmabilityState.NO_CONFIRMATION_PATH_RECORDED
    )
    return ConfirmabilityResolution(
        state=state, contributing_forecast_ids=forecast_ids, contributing_expected_event_ids=expected_event_ids,
    )
