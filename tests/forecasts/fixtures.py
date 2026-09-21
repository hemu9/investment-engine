"""Synthetic fixtures for Phase 8 forecasts tests (Forecast Ledger,
Expectation Calendar). Reuses `tests.underwriting.fixtures` for the
optional `ScenarioSet` linkage, matching every prior phase's fixture
convention of reusing real upstream objects rather than stand-ins.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from investment_engine.forecasts import EventResolutionStatus, ExpectedEvent, Forecast, InMemoryExpectationCalendarRepository, InMemoryForecastRepository
from tests.underwriting.fixtures import make_ready_causal_analysis, make_scenario_set, new_underwriting_bundle, utc

__all__ = [
    "utc", "new_forecasts_bundle", "make_ready_causal_analysis", "make_scenario_set", "make_forecast", "make_expected_event",
]


def new_forecasts_bundle():
    bundle = new_underwriting_bundle()
    forecasts = InMemoryForecastRepository(scenario_sets=bundle["scenario_sets"])
    calendar = InMemoryExpectationCalendarRepository(scenario_sets=bundle["scenario_sets"])
    bundle["forecasts"] = forecasts
    bundle["calendar"] = calendar
    return bundle


def make_forecast(
    bundle, forecast_id: str, *, subject_kind: str = "ResearchSynthesis", subject_id: str = "SUBJECT-1",
    company_id: str = "COMPANY-1", security_id: Optional[str] = "SEC-1", scenario_set_id: Optional[str] = None,
    created_at: dt.datetime, target_date: dt.datetime, probability: Optional[float] = 0.6,
    predicted_range: Optional[tuple[float, float]] = None, **overrides,
) -> Forecast:
    defaults = dict(
        forecast_id=forecast_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id, subject_kind=subject_kind, subject_id=subject_id,
        scenario_set_id=scenario_set_id, created_at=created_at, target_date=target_date,
        question="Will the company win a second hyperscaler customer?",
        probability=probability, predicted_range=predicted_range,
        resolution_rule="Resolves YES if a press release or filing names a second hyperscaler customer by target_date.",
        resolution_source="Company press releases and SEC filings.",
        as_of_time=created_at, detected_at=created_at, ingested_at=created_at, recorded_at=created_at,
    )
    defaults.update(overrides)
    forecast = Forecast(**defaults)
    bundle["forecasts"].add(forecast)
    return forecast


def make_expected_event(
    bundle, expected_event_id: str, *, subject_kind: str = "ResearchSynthesis", subject_id: str = "SUBJECT-1",
    company_id: str = "COMPANY-1", security_id: Optional[str] = "SEC-1", scenario_set_id: Optional[str] = None,
    as_of: dt.datetime, expected_date: Optional[dt.datetime] = None,
    expected_window_start: Optional[dt.datetime] = None, expected_window_end: Optional[dt.datetime] = None,
    resolution_status: EventResolutionStatus = EventResolutionStatus.UNKNOWN, **overrides,
) -> ExpectedEvent:
    if expected_date is None and expected_window_start is None and expected_window_end is None:
        expected_date = as_of
    defaults = dict(
        expected_event_id=expected_event_id, company_id=company_id, security_id=security_id,
        subject_kind=subject_kind, subject_id=subject_id, scenario_set_id=scenario_set_id,
        expected_event="Capacity expansion online.",
        expected_date=expected_date, expected_window_start=expected_window_start, expected_window_end=expected_window_end,
        importance="HIGH", source="Management guidance on Q2 earnings call.",
        resolution_status=resolution_status,
        as_of_time=as_of, detected_at=as_of, ingested_at=as_of, recorded_at=as_of,
    )
    defaults.update(overrides)
    event = ExpectedEvent(**defaults)
    bundle["calendar"].add(event)
    return event
