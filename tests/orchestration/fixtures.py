"""Fixtures for `orchestration.daily_engine` tests. Builds on
`tests/thesis_watch/attention_queue_fixtures.py::new_attention_queue_bundle()`
(already provides the full Thesis Watch/Attention/Research/Brief object
graph) -- adds only the Phase 1/2 Change Discovery collaborators
(`MetricObservationRepository`/`MetricDefinitionRepository`/
`DataHealthRunRepository`/`RejectionMemoryRepository`), reusing the
bundle's OWN already-shared `documents`/`chunks`/`change_candidates`
instances rather than constructing a second, disconnected set -- exactly
`tests/change_discovery/fixtures.py::new_engine_bundle`'s own pattern,
wired onto the SAME repository instances the Thesis Watch side already
uses so a candidate the daily engine creates is visible to everything
else in the bundle.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from investment_engine.change_discovery import (
    InMemoryRejectionMemoryRepository,
    MaterialityInputs,
    MaterialityStatus,
)
from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository
from investment_engine.point_in_time.market_data import metric_observations_from_xbrl_facts
from investment_engine.point_in_time.metrics import (
    InMemoryMetricDefinitionRepository,
    InMemoryMetricObservationRepository,
    MetricObservation,
)
from investment_engine.point_in_time.period_identity import InMemoryReportedPeriodIdentityRepository
from investment_engine.research.document_derived_facts import InMemoryDocumentDerivedMetricFactRepository
from investment_engine.orchestration import DailyEngineRepositories

from tests.change_discovery.fixtures import add_definition
from tests.point_in_time.fixtures import make_document, make_fact_observation
from tests.thesis_watch.attention_queue_fixtures import (
    add_fact_claim,
    build_grounded_thesis_version,
    build_next_thesis_version,
    build_ungrounded_thesis_version,
    make_assessment,
    make_change_candidate,
    make_expectations_map,
    make_human_decision,
    make_hypothesis,
    new_attention_queue_bundle,
    record_resolution,
    utc,
)

__all__ = [
    "utc",
    "seed_synthetic_xbrl_annual_revenue",
    "add_fact_claim",
    "build_grounded_thesis_version",
    "build_next_thesis_version",
    "build_ungrounded_thesis_version",
    "make_assessment",
    "make_change_candidate",
    "make_expectations_map",
    "make_human_decision",
    "make_hypothesis",
    "record_resolution",
    "add_definition",
    "make_document",
    "make_fact_observation",
    "ten_percent_materiality_rule",
    "new_daily_engine_bundle",
    "seed_two_quarters",
    "repos_from_bundle",
]


def ten_percent_materiality_rule(inputs: MaterialityInputs) -> MaterialityStatus:
    """The exact rule `tests/change_discovery/test_material_change.py`
    already uses -- reused verbatim rather than inventing a second one."""
    if inputs.magnitude is None:
        return MaterialityStatus.NOT_MATERIAL
    if abs(inputs.magnitude) >= 10.0:
        return MaterialityStatus.MATERIAL
    return MaterialityStatus.NOT_MATERIAL


def new_daily_engine_bundle():
    bundle = new_attention_queue_bundle()
    bundle["observations"] = InMemoryMetricObservationRepository(bundle["documents"], bundle["chunks"])
    # Annual-period RFC stage 1: a fresh period-identity store bound to the same stores.
    bundle["period_identities"] = InMemoryReportedPeriodIdentityRepository(
        documents=bundle["documents"], chunks=bundle["chunks"], metric_observations=bundle["observations"],
    )
    bundle["definitions"] = InMemoryMetricDefinitionRepository()
    bundle["data_health"] = InMemoryDataHealthRunRepository()
    bundle["rejections"] = InMemoryRejectionMemoryRepository()
    bundle["document_derived_facts"] = InMemoryDocumentDerivedMetricFactRepository()
    return bundle


def seed_two_quarters(
    bundle, *, metric_id: str = "REVENUE", company_id: str = "COMPANY-1",
    q1_value: float, q2_value: float,
    q1_at: dt.datetime, q2_at: dt.datetime,
    definition_publicly_available_at: Optional[dt.datetime] = None,
) -> None:
    """Two comparable FACT periods for `metric_id`/`company_id` -- the
    smallest real data a `ChangeDiscoveryEngine.evaluate()` call needs to
    reach a genuine COMPARABLE/MATERIAL-or-NOT_MATERIAL determination,
    mirroring `tests/change_discovery/test_material_change.py`'s own
    `_seed_two_quarters` exactly (reused, not re-derived, since this
    bundle's own `documents`/`observations` are freshly namespaced per
    call site and a generic helper avoids duplicating the same
    boilerplate document/observation construction across every test)."""
    documents = bundle["documents"]
    observations = bundle["observations"]
    definitions = bundle["definitions"]

    add_definition(definitions, metric_id, publicly_available_at=definition_publicly_available_at or q1_at)

    doc1_id, doc2_id = f"{metric_id}-DOC-Q1", f"{metric_id}-DOC-Q2"
    documents.add(make_document(doc1_id, "Q1 filing", publicly_available_at=q1_at, ingested_at=q1_at, recorded_at=q1_at, source_type="EARNINGS_RELEASE"))
    documents.add(make_document(doc2_id, "Q2 filing", publicly_available_at=q2_at, ingested_at=q2_at, recorded_at=q2_at, source_type="EARNINGS_RELEASE"))

    observations.add(make_fact_observation(
        f"{metric_id}-OBS-Q1", metric_id, company_id, q1_value,
        effective_at=q1_at, publicly_available_at=q1_at, ingested_at=q1_at, recorded_at=q1_at, source_id=doc1_id,
    ))
    observations.add(make_fact_observation(
        f"{metric_id}-OBS-Q2", metric_id, company_id, q2_value,
        effective_at=q2_at, publicly_available_at=q2_at, ingested_at=q2_at, recorded_at=q2_at, source_id=doc2_id,
    ))


def seed_synthetic_xbrl_annual_revenue(
    bundle, *, company_id: str, cik: int, start: str, end: str, value: int, accn: str,
    accepted_at: dt.datetime, recorded_at: dt.datetime,
) -> MetricObservation:
    """A SYNTHETIC annual REVENUE baseline written through the real SEC XBRL
    producer into the bundle's bound stores, so that it carries a verified
    period identity like the real XBRL fact it is compared with.

    Annual-period RFC stage 1 (D4): Change Discovery never compares a governed
    (SEC XBRL) period with a hand-seeded, non-governed one -- that is a
    one-sided identity, so the comparison is UNKNOWN. A synthetic baseline for a
    real XBRL current period must therefore be governed too. The accession
    number and its acceptance time are invented for the fixture; nothing here
    is market evidence."""
    result = metric_observations_from_xbrl_facts(
        company_id=company_id, cik=cik,
        concept_responses={("us-gaap", "Revenues"): {"units": {"USD": [
            {"start": start, "end": end, "val": value, "accn": accn, "form": "10-K"},
        ]}}},
        filing_accepted_at={accn: accepted_at}, documents=bundle["documents"], metric_observations=bundle["observations"],
        chunks=bundle["chunks"], period_identities=bundle["period_identities"], run_id="synthetic-xbrl-baseline",
        methodology_version="methodology_v2.4", ingested_at=recorded_at, recorded_at=recorded_at,
    )
    (observation,) = [o for o in result.observations if o.metric_id == "REVENUE"]
    return observation


def repos_from_bundle(bundle) -> DailyEngineRepositories:
    return DailyEngineRepositories(
        observations=bundle["observations"], definitions=bundle["definitions"], documents=bundle["documents"],
        data_health=bundle["data_health"], change_candidates=bundle["change_candidates"], rejections=bundle["rejections"],
        claims=bundle["claims"], expected_events=bundle["calendar"], resolutions=bundle["resolutions"],
        thesis_versions=bundle["thesis_versions"], thesis_watch_evaluations=bundle["thesis_watch_evaluations"],
        scenario_sets=bundle["scenario_sets"], causal_analyses=bundle["analyses"], human_decisions=bundle["human_decisions"],
        decision_thesis_contexts=bundle["decision_thesis_contexts"],
        variant_perception_assessments=bundle["variant_perception_assessments"],
        document_derived_facts=bundle["document_derived_facts"],
        portfolio_snapshots=bundle.get("portfolio_snapshots"), positions=bundle.get("positions"),
        chunks=bundle["chunks"], period_identities=bundle["period_identities"],
    )
