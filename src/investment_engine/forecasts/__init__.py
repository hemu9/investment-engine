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
    MispricingState       (mispricing.py)          -- per docs/METHOD_CHANGE_RFC_
                                                       VALIDATED_ASYMMETRY_CLASSIFICATION.md §10
    ValidatedAsymmetryClass /
    ValidatedAsymmetryAssessment
                          (validated_asymmetry.py) -- the §35.3 classifier
                                                       itself, per docs/METHOD_CHANGE_RFC_
                                                       VALIDATED_ASYMMETRY_CLASSIFICATION.md
                                                       (Revision 7)

Deliberately does not implement forecast/calendar RESOLUTION mechanics
(populating `actual_outcome`/`brier_score`, or automatically
transitioning `resolution_status` from real observed evidence) -- see
each module's docstring for why. `Forecast.status` and
`ExpectedEvent.importance` are free text, not closed enums, since
ENGINE_SPEC.md does not define an exhaustive vocabulary for either.

`catalyst_alignment.py`, `confirmability.py`, `mispricing.py` and
`validated_asymmetry.py` are the modules in this package permitted to
also import `investment_engine.research.*` and
`investment_engine.underwriting.*` -- `validated_asymmetry.py` is the
one integration point that imports across all three (research,
underwriting, forecasts) to assemble the classifier itself. It does
not build the Phase 9 `Thesis` object or any dimension-selection logic
-- `required_validation_dimensions` remains a caller-supplied input
throughout.
"""

from investment_engine.forecasts.calendar import (
    EventResolutionStatus,
    ExpectationCalendarRepository,
    ExpectedEvent,
    InMemoryExpectationCalendarRepository,
)
from investment_engine.forecasts.catalyst_alignment import CatalystAlignmentState, resolve_catalyst_alignment
from investment_engine.forecasts.confirmability import ConfirmabilityResolution, ConfirmabilityState, resolve_confirmability
from investment_engine.forecasts.expected_event_resolution import (
    EffectiveResolution,
    EffectiveResolutionStatus,
    ExpectedEventResolution,
    ExpectedEventResolutionRepository,
    InMemoryExpectedEventResolutionRepository,
    effective_resolution,
)
from investment_engine.forecasts.ledger import Forecast, ForecastRepository, InMemoryForecastRepository
from investment_engine.forecasts.mispricing import MispricingState, resolve_mispricing_state
from investment_engine.forecasts.validated_asymmetry import (
    ClassificationRefusalReason,
    InMemoryValidatedAsymmetryAssessmentRepository,
    ValidatedAsymmetryAssessment,
    ValidatedAsymmetryAssessmentRepository,
    ValidatedAsymmetryClass,
    ValidatedAsymmetryOutcome,
    classify_validated_asymmetry,
)

__all__ = [
    "Forecast",
    "ForecastRepository",
    "InMemoryForecastRepository",
    "EventResolutionStatus",
    "ExpectedEvent",
    "ExpectationCalendarRepository",
    "InMemoryExpectationCalendarRepository",
    "ExpectedEventResolution",
    "ExpectedEventResolutionRepository",
    "InMemoryExpectedEventResolutionRepository",
    "EffectiveResolution",
    "EffectiveResolutionStatus",
    "effective_resolution",
    "CatalystAlignmentState",
    "resolve_catalyst_alignment",
    "ConfirmabilityState",
    "ConfirmabilityResolution",
    "resolve_confirmability",
    "MispricingState",
    "resolve_mispricing_state",
    "ValidatedAsymmetryClass",
    "ClassificationRefusalReason",
    "ValidatedAsymmetryOutcome",
    "classify_validated_asymmetry",
    "ValidatedAsymmetryAssessment",
    "ValidatedAsymmetryAssessmentRepository",
    "InMemoryValidatedAsymmetryAssessmentRepository",
]
