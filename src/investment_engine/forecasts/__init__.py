"""Phase 8 (Underwriting/Forecasts), forecasts half, per
docs/ENGINE_SPEC.md §37-38, §78 item 16, §81.13, and the approved
Phase 8 design note.

This slice implements:

    Forecast              (ledger.py)             -- the Forecast Ledger, §37
    ExpectedEvent         (calendar.py)            -- the Expectation Calendar, §38
    CatalystAlignmentState (catalyst_alignment.py) -- the Validated-Asymmetry
                                                       survival/confirmation
                                                       horizon-alignment fix,
                                                       per docs/METHOD_CHANGE_RFC_
                                                       VALIDATED_ASYMMETRY_CLASSIFICATION.md §8
    ConfirmabilityState   (confirmability.py)      -- per docs/METHOD_CHANGE_RFC_
                                                       VALIDATED_ASYMMETRY_CLASSIFICATION.md §6

Deliberately does not implement forecast/calendar RESOLUTION mechanics
(populating `actual_outcome`/`brier_score`, or automatically
transitioning `resolution_status` from real observed evidence) -- see
each module's docstring for why. `Forecast.status` and
`ExpectedEvent.importance` are free text, not closed enums, since
ENGINE_SPEC.md does not define an exhaustive vocabulary for either.

`catalyst_alignment.py` is the one module in this package that also
imports `investment_engine.research.survival` (Phase 5) -- it does not
implement or modify the Validated-Asymmetry classifier itself, which
remains unbuilt.
"""

from investment_engine.forecasts.calendar import (
    EventResolutionStatus,
    ExpectationCalendarRepository,
    ExpectedEvent,
    InMemoryExpectationCalendarRepository,
)
from investment_engine.forecasts.catalyst_alignment import CatalystAlignmentState, resolve_catalyst_alignment
from investment_engine.forecasts.confirmability import ConfirmabilityResolution, ConfirmabilityState, resolve_confirmability
from investment_engine.forecasts.ledger import Forecast, ForecastRepository, InMemoryForecastRepository

__all__ = [
    "Forecast",
    "ForecastRepository",
    "InMemoryForecastRepository",
    "EventResolutionStatus",
    "ExpectedEvent",
    "ExpectationCalendarRepository",
    "InMemoryExpectationCalendarRepository",
    "CatalystAlignmentState",
    "resolve_catalyst_alignment",
    "ConfirmabilityState",
    "ConfirmabilityResolution",
    "resolve_confirmability",
]
