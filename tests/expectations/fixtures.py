"""Synthetic fixtures for Phase 4 (Reverse Expectations) tests.

Builds on tests/point_in_time/fixtures.py (for MetricObservation facts)
exactly as tests/change_discovery/fixtures.py and tests/repricing/fixtures.py
do, plus reuses Phase 3's PriceObservation directly for market_price.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from tests.point_in_time.fixtures import make_document, make_fact_observation, utc

from investment_engine.expectations import (
    InMemoryExpectationsGapRepository,
    ReverseDCFEngine,
)
from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository
from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
from investment_engine.point_in_time.metrics import InMemoryMetricObservationRepository
from investment_engine.point_in_time.period_identity import InMemoryReportedPeriodIdentityRepository
from investment_engine.repricing.enums import PriceAdjustmentBasis
from investment_engine.repricing.prices import InMemoryPriceObservationRepository, PriceObservation

__all__ = ["utc", "new_engine_bundle", "add_metric", "add_price"]


def new_engine_bundle(*, methodology_version: str = "phase4-methodology-v0", run_id: str = "run-0001"):
    documents = InMemorySourceDocumentRepository()
    chunks = InMemorySourceChunkRepository(documents)
    metric_observations = InMemoryMetricObservationRepository(documents, chunks)
    # Annual-period RFC stage 1: a fresh period-identity store bound to the same
    # documents, chunks and observations, and the documents the engine needs to
    # tell governed (SEC XBRL) observations from all others.
    period_identities = InMemoryReportedPeriodIdentityRepository(
        documents=documents, chunks=chunks, metric_observations=metric_observations,
    )
    prices = InMemoryPriceObservationRepository(documents, chunks)
    data_health = InMemoryDataHealthRunRepository()
    expectations_gaps = InMemoryExpectationsGapRepository()
    engine = ReverseDCFEngine(
        metric_observations=metric_observations,
        prices=prices,
        data_health=data_health,
        expectations_gaps=expectations_gaps,
        methodology_version=methodology_version,
        run_id=run_id,
        documents=documents,
        period_identities=period_identities,
        chunks=chunks,  # net-debt N2: read only, to verify chunk-bound component evidence
    )
    return {
        "documents": documents,
        "chunks": chunks,
        "period_identities": period_identities,
        "metric_observations": metric_observations,
        "prices": prices,
        "data_health": data_health,
        "expectations_gaps": expectations_gaps,
        "engine": engine,
    }


def add_metric(
    bundle,
    observation_id: str,
    metric_id: str,
    company_id: str,
    value: float,
    *,
    effective_at: dt.datetime,
    publicly_available_at: dt.datetime,
    claim_id: Optional[str] = None,
    ingested_at: Optional[dt.datetime] = None,
    recorded_at: Optional[dt.datetime] = None,
):
    ingested_at = ingested_at or publicly_available_at
    recorded_at = recorded_at or ingested_at
    doc_id = f"DOC-{observation_id}"
    bundle["documents"].add(
        make_document(
            doc_id, f"fundamental data record {observation_id}",
            publicly_available_at=publicly_available_at, ingested_at=ingested_at, recorded_at=recorded_at,
        )
    )
    observation = make_fact_observation(
        observation_id, metric_id, company_id, value,
        effective_at=effective_at, publicly_available_at=publicly_available_at,
        ingested_at=ingested_at, recorded_at=recorded_at, source_id=doc_id, claim_id=claim_id,
    )
    bundle["metric_observations"].add(observation)
    return observation


def add_price(
    bundle,
    observation_id: str,
    security_id: str,
    trading_date: dt.date,
    close_price: float,
    *,
    publicly_available_at: dt.datetime,
    adjustment_basis: PriceAdjustmentBasis = PriceAdjustmentBasis.UNADJUSTED,
    claim_id: Optional[str] = None,
    ingested_at: Optional[dt.datetime] = None,
    recorded_at: Optional[dt.datetime] = None,
) -> PriceObservation:
    ingested_at = ingested_at or publicly_available_at
    recorded_at = recorded_at or ingested_at
    doc_id = f"DOC-{observation_id}"
    bundle["documents"].add(
        make_document(
            doc_id, f"price feed record {observation_id}",
            publicly_available_at=publicly_available_at, ingested_at=ingested_at, recorded_at=recorded_at,
        )
    )
    observation = PriceObservation(
        observation_id=observation_id, security_id=security_id, trading_date=trading_date,
        close_price=close_price, adjustment_basis=adjustment_basis, publicly_available_at=publicly_available_at,
        ingested_at=ingested_at, recorded_at=recorded_at, claim_id=claim_id, source_id=doc_id,
    )
    bundle["prices"].add(observation)
    return observation
