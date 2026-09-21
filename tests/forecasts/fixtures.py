"""Synthetic fixtures for Phase 8 forecasts tests (Forecast Ledger,
Expectation Calendar). Reuses `tests.underwriting.fixtures` for the
optional `ScenarioSet` linkage, matching every prior phase's fixture
convention of reusing real upstream objects rather than stand-ins.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from investment_engine.forecasts import Forecast, InMemoryForecastRepository
from tests.underwriting.fixtures import make_ready_causal_analysis, make_scenario_set, new_underwriting_bundle, utc

__all__ = [
    "utc", "new_forecasts_bundle", "make_ready_causal_analysis", "make_scenario_set", "make_forecast",
]


def new_forecasts_bundle():
    bundle = new_underwriting_bundle()
    forecasts = InMemoryForecastRepository(scenario_sets=bundle["scenario_sets"])
    bundle["forecasts"] = forecasts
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
