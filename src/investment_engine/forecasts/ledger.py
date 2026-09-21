"""`Forecast` (Forecast Ledger), per docs/ENGINE_SPEC.md §37, §78 item
16, §81.13.

`Forecast.status` has no ENGINE_SPEC-defined closed vocabulary -- §37
names a `status` field but never enumerates its values. Per the Phase
8 kickoff's explicit instruction not to silently turn an open concept
into a closed enum, `status` is stored as free text (`Optional[str]`),
never validated against an invented set of values, and this slice
never populates or interprets it. Resolution mechanics -- actually
determining `actual_outcome`/`brier_score`/`status` from real future
evidence -- are out of scope for this slice (they require an
outcome-evidence pipeline that does not exist yet, the same
"cannot build the consumer before its source exists" boundary Phase 7
already applied to `REJECTED_IDEA_AUDIT_RECORD`); a `Forecast` may be
constructed with these fields already populated only by an external,
out-of-band caller (e.g. a backfilled historical golden case) -- this
module neither computes nor requires them.

Preserves §78 item 16 ("every serious thesis includes falsifiable
forecasts") and §81.13's duration-aware requirement by keeping each
`Forecast` an independent, immutable record at its own `target_date`:
nothing in this module collapses several forecasts at different
horizons into one record or one value -- a subject may have as many
independently-stored `Forecast`s, at as many distinct horizons, as a
caller creates.
"""

from __future__ import annotations

import datetime as dt
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, require_timezone_aware
from investment_engine.underwriting.scenarios import ScenarioSetRepository

__all__ = [
    "Forecast",
    "ForecastRepository",
    "InMemoryForecastRepository",
]


def _require_probability(name: str, value: Optional[float]) -> None:
    if value is None:
        return
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or not (0.0 <= value <= 1.0):
        raise ValueError(f"{name} must be None or a finite number in [0, 1], got {value!r}")


@dataclass(frozen=True)
class Forecast:
    """One immutable, falsifiable prediction, per §37. `subject_kind`/
    `subject_id` are an opaque reference to whichever research artifact
    this forecast is about (mirrors `research_timing.ResearchTimingRecord`'s
    own convention) -- deliberately not a `thesis_version_id` field,
    since the `Thesis` object (§39) does not exist yet and is out of
    scope for this phase. `scenario_set_id` is `Optional`: a forecast
    commonly derives from a `ScenarioBranch`'s own `conditions_required`,
    but is not required to.

    At least one of `probability`/`predicted_range` is required --
    "falsifiable prediction" (§78 item 16) requires *some* quantified
    expectation; a bare question with neither is not yet a forecast.
    """

    forecast_id: str
    run_id: str
    methodology_version: str

    company_id: str
    security_id: Optional[str]
    subject_kind: str
    subject_id: str
    scenario_set_id: Optional[str]

    created_at: dt.datetime
    target_date: dt.datetime

    question: str
    probability: Optional[float]
    predicted_range: Optional[tuple[float, float]]

    resolution_rule: str
    resolution_source: str

    as_of_time: dt.datetime
    detected_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    status: Optional[str] = None
    actual_outcome: Optional[str] = None
    brier_score: Optional[float] = None

    def __post_init__(self) -> None:
        _validate_forecast_invariants(self)

    @property
    def horizon_days(self) -> int:
        """Purely derived, never stored/caller-supplied: the number of
        days between `created_at` and `target_date`. Read-only so there
        is nothing here for a caller to tamper with independently of
        the two fields it is computed from."""
        return (self.target_date.date() - self.created_at.date()).days


def _validate_forecast_invariants(forecast: Forecast) -> None:
    """Every canonical `Forecast` invariant, re-derived fresh from
    `forecast`'s own current field values. Shared by `__post_init__`
    and the repository's `add()`."""
    require_timezone_aware("created_at", forecast.created_at)
    require_timezone_aware("target_date", forecast.target_date)
    require_timezone_aware("as_of_time", forecast.as_of_time)
    require_timezone_aware("detected_at", forecast.detected_at)
    require_timezone_aware("ingested_at", forecast.ingested_at)
    require_timezone_aware("recorded_at", forecast.recorded_at)

    if not forecast.forecast_id or not forecast.forecast_id.strip():
        raise ValueError("forecast_id must be a non-empty string")
    if not forecast.company_id or not forecast.company_id.strip():
        raise ValueError("company_id must be a non-empty string")
    if not forecast.subject_kind or not forecast.subject_kind.strip():
        raise ValueError("subject_kind must be a non-empty string")
    if not forecast.subject_id or not forecast.subject_id.strip():
        raise ValueError("subject_id must be a non-empty string")
    if not forecast.question or not forecast.question.strip():
        raise ValueError("question must be a non-empty string")
    if not forecast.resolution_rule or not forecast.resolution_rule.strip():
        raise ValueError("resolution_rule must be a non-empty string")
    if not forecast.resolution_source or not forecast.resolution_source.strip():
        raise ValueError("resolution_source must be a non-empty string")

    if forecast.target_date < forecast.created_at:
        raise ValueError(
            f"target_date ({forecast.target_date}) must not precede created_at ({forecast.created_at}) -- a "
            "forecast about the past is not falsifiable"
        )

    _require_probability("probability", forecast.probability)
    if forecast.predicted_range is not None:
        low, high = forecast.predicted_range
        if not (isinstance(low, (int, float)) and isinstance(high, (int, float))) or isinstance(low, bool) or isinstance(high, bool):
            raise ValueError(f"predicted_range bounds must be numbers, got {forecast.predicted_range!r}")
        if not (math.isfinite(low) and math.isfinite(high)):
            raise ValueError(f"predicted_range bounds must be finite, got {forecast.predicted_range!r}")
        if low > high:
            raise ValueError(f"predicted_range low ({low}) must not be greater than high ({high})")

    if forecast.probability is None and forecast.predicted_range is None:
        raise ValueError(
            f"Forecast {forecast.forecast_id!r} has neither probability nor predicted_range -- a falsifiable "
            "forecast requires some quantified prediction"
        )

    if forecast.status is not None and not forecast.status.strip():
        raise ValueError("status must be a non-empty string when present")
    if forecast.actual_outcome is not None and not forecast.actual_outcome.strip():
        raise ValueError("actual_outcome must be a non-empty string when present")
    if forecast.brier_score is not None:
        if not isinstance(forecast.brier_score, (int, float)) or isinstance(forecast.brier_score, bool) or not math.isfinite(forecast.brier_score) or not (0.0 <= forecast.brier_score <= 1.0):
            raise ValueError(f"brier_score must be None or a finite number in [0, 1], got {forecast.brier_score!r}")


class ForecastRepository(ABC):
    @abstractmethod
    def add(self, forecast: Forecast) -> None: ...

    @abstractmethod
    def get(self, forecast_id: str) -> Optional[Forecast]: ...

    @abstractmethod
    def for_subject(self, subject_kind: str, subject_id: str) -> tuple[Forecast, ...]: ...

    @abstractmethod
    def for_scenario_set(self, scenario_set_id: str) -> tuple[Forecast, ...]: ...


class InMemoryForecastRepository(ForecastRepository):
    """Keyed by permanent `forecast_id` -- §37: "Once used for a
    decision, forecasts are immutable. Revisions create new versions."
    This slice treats every `Forecast` as immutable from creation
    (matching every other Phase 5-7 typed fact in this codebase); a
    revised prediction is a new `forecast_id`, never an edit. `add()`
    independently re-validates every invariant, and independently
    re-verifies an optionally-referenced `ScenarioSet`."""

    def __init__(self, *, scenario_sets: ScenarioSetRepository) -> None:
        self._scenario_sets = scenario_sets
        self._by_id: dict[str, Forecast] = {}

    def add(self, forecast: Forecast) -> None:
        if forecast.forecast_id in self._by_id:
            raise ValueError(f"forecast_id {forecast.forecast_id!r} already exists; forecasts are permanent")

        _validate_forecast_invariants(forecast)

        if forecast.scenario_set_id is not None:
            scenario_set = self._scenario_sets.get(forecast.scenario_set_id)
            if scenario_set is None:
                raise ValueError(
                    f"Forecast {forecast.forecast_id!r} references scenario_set_id {forecast.scenario_set_id!r}, "
                    "which does not exist"
                )
            if scenario_set.company_id != forecast.company_id:
                raise ValueError(
                    f"Forecast {forecast.forecast_id!r} has company_id {forecast.company_id!r}, which does not "
                    f"match its referenced ScenarioSet {scenario_set.scenario_set_id!r}'s company_id "
                    f"{scenario_set.company_id!r}"
                )
            if scenario_set.security_id is not None and forecast.security_id is not None and scenario_set.security_id != forecast.security_id:
                raise ValueError(
                    f"Forecast {forecast.forecast_id!r} has security_id {forecast.security_id!r}, which does not "
                    f"match its referenced ScenarioSet {scenario_set.scenario_set_id!r}'s security_id "
                    f"{scenario_set.security_id!r}"
                )
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=forecast.as_of_time, dependent_recorded_at=forecast.recorded_at,
                dependency_publicly_available_at=scenario_set.as_of_time, dependency_recorded_at=scenario_set.recorded_at,
                dependent_label=f"Forecast {forecast.forecast_id!r}",
                dependency_label=f"its referenced ScenarioSet {scenario_set.scenario_set_id!r}",
            )

        self._by_id[forecast.forecast_id] = forecast

    def get(self, forecast_id: str) -> Optional[Forecast]:
        return self._by_id.get(forecast_id)

    def for_subject(self, subject_kind: str, subject_id: str) -> tuple[Forecast, ...]:
        matches = [f for f in self._by_id.values() if f.subject_kind == subject_kind and f.subject_id == subject_id]
        return tuple(sorted(matches, key=lambda f: f.target_date))

    def for_scenario_set(self, scenario_set_id: str) -> tuple[Forecast, ...]:
        matches = [f for f in self._by_id.values() if f.scenario_set_id == scenario_set_id]
        return tuple(sorted(matches, key=lambda f: f.target_date))
