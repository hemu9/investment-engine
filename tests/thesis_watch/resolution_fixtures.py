"""Fixtures for `ExpectedEventResolution` / `ThesisWatchResolutionIntegration`
tests. Builds on `tests/thesis_watch/fixtures.py::new_thesis_watch_bundle()`
-- no separate bundle composition needed; adds only the new repository/
integration wiring.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from investment_engine.forecasts import EventResolutionStatus, ExpectedEventResolution, InMemoryExpectedEventResolutionRepository
from investment_engine.thesis_watch import (
    ExpectedEventReviewService,
    InMemoryThesisWatchEvaluationRepository,
    ThesisWatchResolutionIntegration,
)

from tests.forecasts.fixtures import make_expected_event
from tests.thesis_watch.fixtures import (
    build_grounded_thesis_version,
    build_ungrounded_thesis_version,
    make_change_candidate,
    new_thesis_watch_bundle,
    utc,
)
from tests.underwriting.fixtures import add_fact_claim

__all__ = [
    "utc",
    "make_expected_event",
    "make_change_candidate",
    "build_grounded_thesis_version",
    "build_ungrounded_thesis_version",
    "add_fact_claim",
    "new_resolution_bundle",
    "make_resolution",
]


def new_resolution_bundle():
    bundle = new_thesis_watch_bundle()
    bundle["thesis_watch_evaluations"] = InMemoryThesisWatchEvaluationRepository(
        thesis_versions=bundle["thesis_versions"], change_candidates=bundle["change_candidates"],
        expected_events=bundle["calendar"],
    )
    bundle["resolutions"] = InMemoryExpectedEventResolutionRepository(
        bundle["calendar"], bundle["claims"], bundle["change_candidates"],
    )
    bundle["resolution_integration"] = ThesisWatchResolutionIntegration(
        thesis_versions=bundle["thesis_versions"], expected_events=bundle["calendar"],
        resolutions=bundle["resolutions"], thesis_watch_evaluations=bundle["thesis_watch_evaluations"],
    )
    bundle["review_service"] = ExpectedEventReviewService(
        resolutions=bundle["resolutions"], thesis_watch_integration=bundle["resolution_integration"],
    )
    return bundle


def make_resolution(
    bundle, resolution_id: str, *, expected_event_id: str, result: EventResolutionStatus,
    evidence_claim_ids: tuple[str, ...] = (), resolving_change_candidate_id: Optional[str] = None,
    supersedes_resolution_ids: tuple[str, ...] = (),
    company_id: str = "COMPANY-1", security_id: Optional[str] = "SEC-1",
    rationale: str = "Fixture-generated rationale citing the evidence above.",
    as_of: dt.datetime, **overrides,
) -> ExpectedEventResolution:
    defaults = dict(
        resolution_id=resolution_id, expected_event_id=expected_event_id,
        supersedes_resolution_ids=supersedes_resolution_ids,
        run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id,
        result=result, evidence_claim_ids=evidence_claim_ids, resolving_change_candidate_id=resolving_change_candidate_id,
        rationale=rationale,
        as_of_time=as_of, detected_at=as_of, ingested_at=as_of, recorded_at=as_of,
    )
    defaults.update(overrides)
    resolution = ExpectedEventResolution(**defaults)
    bundle["resolutions"].add(resolution)
    return resolution
