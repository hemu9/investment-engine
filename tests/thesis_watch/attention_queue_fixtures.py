"""Fixtures for `attention_queue()` tests. Builds on
`tests/decision/decision_thesis_context_fixtures.py::new_decision_thesis_context_bundle()`
(already provides `thesis_versions`/`human_decisions`/
`decision_thesis_contexts`/`calendar`/`change_candidates`/`analyses`/
`scenario_sets` on one shared object graph) -- adds only the Thesis
Watch repository/integration wiring, and reuses
`tests/thesis_watch/fixtures.py`'s own thesis-building helpers directly
rather than re-deriving the same object graph a second time.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from investment_engine.forecasts import EventResolutionStatus, InMemoryExpectedEventResolutionRepository
from investment_engine.point_in_time.temporal import AsOfMode
from investment_engine.thesis_watch import (
    ExpectedEventReviewService,
    InMemoryThesisWatchEvaluationRepository,
    ThesisWatchPromotionIntegration,
    ThesisWatchResolutionIntegration,
)

from tests.decision.decision_thesis_context_fixtures import (
    make_assessment,
    make_decision_counterfactual,
    make_expectations_map,
    make_human_decision,
    make_hypothesis,
    new_decision_thesis_context_bundle,
    utc,
)
from tests.forecasts.fixtures import make_expected_event
from tests.thesis_watch.fixtures import build_grounded_thesis_version, build_next_thesis_version, build_ungrounded_thesis_version, make_change_candidate
from tests.underwriting.fixtures import add_fact_claim

__all__ = [
    "utc",
    "new_attention_queue_bundle",
    "build_grounded_thesis_version",
    "build_ungrounded_thesis_version",
    "build_next_thesis_version",
    "make_change_candidate",
    "make_expected_event",
    "make_human_decision",
    "make_hypothesis",
    "make_expectations_map",
    "make_assessment",
    "make_decision_counterfactual",
    "add_fact_claim",
    "record_resolution",
]


def new_attention_queue_bundle():
    bundle = new_decision_thesis_context_bundle()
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
    bundle["promotion_integration"] = ThesisWatchPromotionIntegration(
        thesis_versions=bundle["thesis_versions"], scenario_sets=bundle["scenario_sets"],
        causal_analyses=bundle["analyses"], thesis_watch_evaluations=bundle["thesis_watch_evaluations"],
    )
    bundle["original_event_ids"] = {}
    return bundle


def record_resolution(
    bundle, resolution_id: str, *, expected_event_id: str, result: EventResolutionStatus,
    evidence_claim_ids: tuple[str, ...] = (), supersedes_resolution_ids: tuple[str, ...] = (),
    company_id: str = "COMPANY-1", security_id: Optional[str] = "SEC-1",
    rationale: str = "Fixture-generated rationale.", as_of: dt.datetime,
):
    """Records a resolution via the real, production `ExpectedEventReviewService`,
    and tracks the resolved-calendar-entry-id -> original-event-id mapping
    `attention_queue()` needs for its ambiguity re-check -- exactly the
    bookkeeping a real caller of `ThesisWatchResolutionIntegration` would
    already have."""
    outcome = bundle["review_service"].record_expected_event_resolution(
        resolution_id=resolution_id, expected_event_id=expected_event_id, result=result,
        evidence_claim_ids=evidence_claim_ids, supersedes_resolution_ids=supersedes_resolution_ids,
        rationale=rationale, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id,
        as_of_time=as_of, detected_at=as_of, ingested_at=as_of, recorded_at=as_of,
        mode=AsOfMode.RESEARCH,
    )
    if result is not EventResolutionStatus.UNKNOWN:
        bundle["original_event_ids"][f"{resolution_id}-EVENT"] = expected_event_id
    return outcome
