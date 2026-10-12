"""Synthetic fixtures for Phase 2 (Change Discovery) tests.

Builds directly on tests/point_in_time/fixtures.py rather than duplicating
it — Phase 2's evidence chain (documents -> observations) is exactly Phase
1's, unmodified.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from tests.point_in_time.fixtures import make_document, make_fact_observation, new_repo_bundle, utc

from investment_engine.change_discovery import (
    ChangeDiscoveryEngine,
    definition_governed_only,
    InMemoryChangeCandidateRepository,
    InMemoryRejectionMemoryRepository,
)
from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository
from investment_engine.point_in_time.metrics import InMemoryMetricDefinitionRepository, MetricDefinition
from investment_engine.point_in_time.period_identity import InMemoryReportedPeriodIdentityRepository

__all__ = [
    "make_document",
    "make_fact_observation",
    "new_repo_bundle",
    "utc",
    "new_engine_bundle",
    "add_definition",
]


def new_engine_bundle(
    *,
    methodology_version: str = "phase2-methodology-v0",
    run_id: str = "run-0001",
    materiality_rule=None,
    max_baseline_periods: int = 8,
):
    """Wires a complete Phase 2 dependency set: the Phase 1 evidence chain
    (documents/chunks/observations) plus a metric-definition repository,
    data-health repository, and Phase 2's own candidate/rejection
    repositories, all handed to a fresh ChangeDiscoveryEngine.

    Returns a namespace-like tuple so tests can reach into whichever
    repository they need to set up a scenario.
    """
    documents, chunks, observations = new_repo_bundle()
    # Annual-period RFC stage 1: a fresh period-identity store bound to the same stores.
    period_identities = InMemoryReportedPeriodIdentityRepository(
        documents=documents, chunks=chunks, metric_observations=observations,
    )
    definitions = InMemoryMetricDefinitionRepository()
    data_health = InMemoryDataHealthRunRepository()
    candidates = InMemoryChangeCandidateRepository()
    rejections = InMemoryRejectionMemoryRepository()
    engine = ChangeDiscoveryEngine(
        observations=observations,
        definitions=definitions,
        documents=documents,
        data_health=data_health,
        candidates=candidates,
        rejections=rejections,
        methodology_version=methodology_version,
        run_id=run_id,
        # Every observation these fixtures create is definition-governed (stated, never defaulted).
        comparison_semantics=definition_governed_only,
        materiality_rule=materiality_rule,
        max_baseline_periods=max_baseline_periods,
        period_identities=period_identities,
    )
    return {
        "documents": documents,
        "chunks": chunks,
        "period_identities": period_identities,
        "observations": observations,
        "definitions": definitions,
        "data_health": data_health,
        "candidates": candidates,
        "rejections": rejections,
        "engine": engine,
    }


def add_definition(
    definitions,
    metric_id: str,
    *,
    name: str = "Quarterly Revenue",
    unit: Optional[str] = "USD_MILLIONS",
    description: str = "Revenue recognized in the fiscal quarter.",
    publicly_available_at: dt.datetime,
    ingested_at: Optional[dt.datetime] = None,
    recorded_at: Optional[dt.datetime] = None,
) -> MetricDefinition:
    ingested_at = ingested_at or publicly_available_at
    recorded_at = recorded_at or ingested_at
    definition = MetricDefinition(
        metric_id=metric_id,
        name=name,
        unit=unit,
        description=description,
        publicly_available_at=publicly_available_at,
        ingested_at=ingested_at,
        recorded_at=recorded_at,
    )
    definitions.add(definition)
    return definition
