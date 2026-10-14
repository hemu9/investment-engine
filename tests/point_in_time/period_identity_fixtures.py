"""Shared fixtures for the annual-period RFC stage-1 acceptance tests
(docs/METHOD_CHANGE_RFC_ANNUAL_PERIOD_RECOGNITION_52_53_WEEK.md §12, stage-1 cases).

One bundle wires the REAL producer and BOTH real consumer engines to the same fresh, bound stores:
documents, chunks, metric observations and period identities. All XBRL facts are SYNTHETIC,
SEC-response-shaped fixtures for invented filers; none is market evidence. Fiscal years are calendar years
unless a test says otherwise.
"""

from __future__ import annotations

import datetime as dt
from typing import Callable, Optional

from investment_engine.change_discovery import (
    ChangeDiscoveryEngine,
    InMemoryChangeCandidateRepository,
    InMemoryRejectionMemoryRepository,
    definition_governed_only,
)
from investment_engine.expectations import (
    InMemoryExpectationsGapRepository,
    ReverseDCFAssumptions,
    ReverseDCFEngine,
    TargetVariable,
)
from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository
from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
from investment_engine.point_in_time.market_data import metric_observations_from_xbrl_facts
from investment_engine.point_in_time.metrics import (
    InMemoryMetricDefinitionRepository,
    InMemoryMetricObservationRepository,
    MetricDefinition,
)
from investment_engine.point_in_time.period_identity import InMemoryReportedPeriodIdentityRepository
from investment_engine.point_in_time.temporal import AsOfMode
from investment_engine.repricing.prices import InMemoryPriceObservationRepository
from tests.point_in_time.fixtures import make_document, make_fact_observation

TOTAL = ("us-gaap", "Revenues")
CONTRACT = ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax")
SHARES = ("us-gaap", "WeightedAverageNumberOfDilutedSharesOutstanding")
CIK = 7070
COMPANY = "PERIODCO"

# Synthetic accessions and their (latest plausible) acceptance instants.
K23, K24, K24B, Q25, Q25X, Q25Y = (
    "0007070-24-000001", "0007070-25-000001", "0007070-25-000009", "0007070-25-000010", "0007070-25-000011",
    "0007070-25-000012",
)


def utc(year: int, month: int, day: int, hour: int = 0, minute: int = 0) -> dt.datetime:
    return dt.datetime(year, month, day, hour, minute, tzinfo=dt.timezone.utc)


ACCEPTED_AT = {
    K23: utc(2024, 2, 20, 21), K24: utc(2025, 2, 20, 21), K24B: utc(2025, 3, 15, 21),
    Q25: utc(2025, 5, 1, 21), Q25X: utc(2025, 4, 30, 21), Q25Y: utc(2025, 4, 30, 21),
}
FAR_FUTURE = utc(2030, 1, 1)


def fact(start: Optional[str], end: str, val, accn: str, **metadata) -> dict:
    row = {"end": end, "val": val, "accn": accn, **metadata}
    if start is not None:
        row["start"] = start
    return row


def new_bundle(*, engine_period_identities: bool = True, engine_documents: bool = True, lookup=definition_governed_only):
    """Fresh bound stores, the real producer's targets, and both real engines on the same stores.
    `engine_period_identities=False` / `engine_documents=False` build engines WITHOUT those repositories
    (the stores still exist, so the producer still writes records)."""
    documents = InMemorySourceDocumentRepository()
    chunks = InMemorySourceChunkRepository(documents)
    observations = InMemoryMetricObservationRepository(documents, chunks)
    period_identities = InMemoryReportedPeriodIdentityRepository(
        documents=documents, chunks=chunks, metric_observations=observations,
    )
    prices = InMemoryPriceObservationRepository(documents, chunks)
    data_health = InMemoryDataHealthRunRepository()
    gaps = InMemoryExpectationsGapRepository()
    definitions = InMemoryMetricDefinitionRepository()
    for metric_id in ("REVENUE", "REVENUE_QUARTERLY", "DILUTED_SHARES_OUTSTANDING", "REVENUE_TTM"):
        definitions.add(MetricDefinition(
            metric_id=metric_id, name=metric_id, unit=None, description=f"{metric_id} (test definition)",
            publicly_available_at=utc(2000, 1, 1), ingested_at=utc(2000, 1, 1), recorded_at=utc(2000, 1, 1),
        ))
    candidates = InMemoryChangeCandidateRepository()
    rejections = InMemoryRejectionMemoryRepository()
    change_discovery = ChangeDiscoveryEngine(
        observations=observations, definitions=definitions, documents=documents, data_health=data_health,
        candidates=candidates, rejections=rejections, methodology_version="stage1-test", run_id="cde",
        comparison_semantics=lookup, period_identities=period_identities if engine_period_identities else None,
    )
    reverse_dcf = ReverseDCFEngine(
        metric_observations=observations, prices=prices, data_health=data_health, expectations_gaps=gaps,
        methodology_version="stage1-test", run_id="rdcf", documents=documents if engine_documents else None,
        period_identities=period_identities if engine_period_identities else None, chunks=chunks,
    )
    return {
        "documents": documents, "chunks": chunks, "observations": observations, "metric_observations": observations,
        "period_identities": period_identities, "prices": prices, "data_health": data_health,
        "expectations_gaps": gaps, "definitions": definitions, "candidates": candidates, "rejections": rejections,
        "change_discovery": change_discovery, "reverse_dcf": reverse_dcf,
    }


def ingest(bundle, rows, *, recorded_at: dt.datetime, accepted_at=None, period_identities=None,
           company_id: str = COMPANY, cik: int = CIK):
    """`rows` is a sequence of (concept pair, unit, fact). Unit arrays keep their first-appearance order,
    so a test controls which variant arrives first."""
    responses: dict = {}
    for pair, unit, row in rows:
        responses.setdefault(pair, {"units": {}})["units"].setdefault(unit, []).append(row)
    return metric_observations_from_xbrl_facts(
        company_id=company_id, cik=cik, concept_responses=responses,
        filing_accepted_at=ACCEPTED_AT if accepted_at is None else accepted_at,
        documents=bundle["documents"], metric_observations=bundle["observations"], chunks=bundle["chunks"],
        period_identities=bundle["period_identities"] if period_identities is None else period_identities,
        run_id="stage1", methodology_version="methodology_v2.4", ingested_at=recorded_at, recorded_at=recorded_at,
    )


class InterruptedWrite(Exception):
    """Raised by `InterruptRecordWrite` to simulate a process interrupted between the observation write and
    its record write (RFC D7: no cross-repository transaction)."""


class InterruptRecordWrite:
    """Delegates to the real period-identity repository, but interrupts the FIRST record write whose
    observation matches `predicate` -- after the producer has already written that fact's document, chunk
    and observation."""

    def __init__(self, inner, observations, predicate: Callable) -> None:
        self._inner = inner
        self._observations = observations
        self._predicate = predicate
        self.fired = False

    def add(self, record) -> None:
        if not self.fired and self._predicate(self._observations.get(record.observation_id)):
            self.fired = True
            raise InterruptedWrite(record.observation_id)
        self._inner.add(record)

    def get(self, observation_id, as_of, mode):
        return self._inner.get(observation_id, as_of, mode)

    def get_exact(self, observation_id):
        return self._inner.get_exact(observation_id)


def interrupted_ingest(bundle, rows, *, recorded_at, predicate, accepted_at=None, **ingest_kwargs):
    """Runs the producer until the matching record write is interrupted; returns the observation left without
    its record."""
    interrupting = InterruptRecordWrite(bundle["period_identities"], bundle["observations"], predicate)
    try:
        ingest(bundle, rows, recorded_at=recorded_at, accepted_at=accepted_at, period_identities=interrupting,
               **ingest_kwargs)
    except InterruptedWrite as exc:
        return bundle["observations"].get(exc.args[0])
    raise AssertionError("the record write was never interrupted")


def add_manual_fact(bundle, observation_id: str, metric_id: str, value, *, effective_at: dt.datetime,
                    publicly_available_at: dt.datetime, source_type: str = "PRESS_RELEASE", company_id: str = COMPANY,
                    recorded_at: Optional[dt.datetime] = None):
    """A hand-seeded FACT from another producer (a non-XBRL document by default): non-governed."""
    recorded_at = recorded_at or publicly_available_at
    doc_id = f"DOC-{observation_id}"
    bundle["documents"].add(make_document(
        doc_id, f"manual record {observation_id}", publicly_available_at=publicly_available_at,
        ingested_at=recorded_at, recorded_at=recorded_at, source_type=source_type,
    ))
    observation = make_fact_observation(
        observation_id, metric_id, company_id, value, effective_at=effective_at,
        publicly_available_at=publicly_available_at, ingested_at=recorded_at, recorded_at=recorded_at, source_id=doc_id,
    )
    bundle["observations"].add(observation)
    return observation


def visible(bundle, metric_id: str, *, as_of: dt.datetime = FAR_FUTURE, company_id: str = COMPANY):
    return bundle["observations"].research_as_of(metric_id, company_id, as_of)


def record_of(bundle, observation, *, as_of: dt.datetime = FAR_FUTURE, mode: AsOfMode = AsOfMode.RESEARCH):
    return bundle["period_identities"].get(observation.observation_id, as_of, mode)


def assumptions(**overrides) -> ReverseDCFAssumptions:
    values = dict(
        target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=-0.5, upper_bound=1.0, discount_rate=0.10,
        forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20, fixed_terminal_growth=0.03,
        market_price_override=100.0,
    )
    values.update(overrides)
    return ReverseDCFAssumptions(**values)
