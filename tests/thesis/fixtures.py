"""Fixtures for `ThesisVersion` (Slice 1) tests. `new_validated_asymmetry_bundle()`
(tests/forecasts/fixtures_validated_asymmetry.py) already returns one
fully unified bundle spanning change_discovery, research, underwriting,
and forecasts -- no new bundle composition is needed here, only the new
`ThesisVersionRepository` wiring and a `ThesisVersion` builder.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from investment_engine.thesis import HorizonSpec, InMemoryThesisVersionRepository, ThesisVersion
from tests.forecasts.fixtures_validated_asymmetry import new_validated_asymmetry_bundle, utc
from tests.research.causal_fixtures import make_change_candidate

__all__ = [
    "utc",
    "new_thesis_bundle",
    "make_change_candidate",
    "make_thesis_version",
]


def new_thesis_bundle():
    bundle = new_validated_asymmetry_bundle()
    bundle["thesis_versions"] = InMemoryThesisVersionRepository(
        change_candidates=bundle["change_candidates"],
        scenario_sets=bundle["scenario_sets"],
        research_syntheses=bundle["syntheses"],
        validated_asymmetry_assessments=bundle["validated_asymmetry_assessments"],
        payoff_assessments=bundle["payoffs"],
    )
    return bundle


def make_thesis_version(
    bundle, thesis_version_id: str, *, thesis_id: Optional[str] = None,
    previous_thesis_version_id: Optional[str] = None,
    company_id: str = "COMPANY-1", security_id: Optional[str] = "SEC-1",
    change_candidate_id: Optional[str] = None,
    scenario_set_id: str, research_synthesis_id: Optional[str] = None,
    validated_asymmetry_assessment_id: str,
    primary_thesis_horizon: Optional[HorizonSpec] = None,
    expected_catalyst_window: Optional[HorizonSpec] = None,
    expected_fundamental_realization_period: Optional[HorizonSpec] = None,
    thesis_horizon_rationale: Optional[str] = None,
    invalidation_conditions: tuple[str, ...] = ("A second hyperscaler customer fails to materialize within 4 quarters.",),
    as_of: dt.datetime,
    **overrides,
) -> ThesisVersion:
    defaults = dict(
        thesis_version_id=thesis_version_id, thesis_id=thesis_id or thesis_version_id,
        previous_thesis_version_id=previous_thesis_version_id,
        run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id,
        change_candidate_id=change_candidate_id,
        scenario_set_id=scenario_set_id, research_synthesis_id=research_synthesis_id,
        validated_asymmetry_assessment_id=validated_asymmetry_assessment_id,
        primary_thesis_horizon=primary_thesis_horizon, expected_catalyst_window=expected_catalyst_window,
        expected_fundamental_realization_period=expected_fundamental_realization_period,
        thesis_horizon_rationale=thesis_horizon_rationale,
        invalidation_conditions=invalidation_conditions,
        as_of_time=as_of, detected_at=as_of, ingested_at=as_of, recorded_at=as_of,
    )
    defaults.update(overrides)
    thesis = ThesisVersion(**defaults)
    bundle["thesis_versions"].add(thesis)
    return thesis
