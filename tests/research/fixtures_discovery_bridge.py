"""Fixtures for `research.discovery_bridge` tests.

Builds a single bundle sharing one real `documents`/`chunks` pair across
`change_discovery`'s `ChangeCandidate` (which validates nothing about its
own `primary_source_ids`/`secondary_source_ids` at construction time --
the bridge itself is the first thing to resolve and validate them),
`open_world_discovery`'s `OpenWorldDiscoveryLead` (which DOES validate its
`supporting_evidence` against real documents/chunks at `add()` time), and
`research`'s own `ResearchClaimRepository`/`EvidenceExtractor`.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from investment_engine.change_discovery.change_candidate import ChangeCandidate
from investment_engine.change_discovery.enums import (
    CandidateStatus,
    ChangeFamily,
    ComparabilityStatus,
    Direction,
    EvidenceQuality,
    MaterialityStatus,
    NoveltyStatus,
    PersistenceHypothesis,
)
from investment_engine.change_discovery.change_candidate import InMemoryChangeCandidateRepository
from investment_engine.open_world_discovery.lead import InMemoryOpenWorldDiscoveryLeadRepository, OpenWorldDiscoveryLead
from investment_engine.research.claims import EvidenceReference, InMemoryResearchClaimRepository
from investment_engine.research.evidence_extractor import EvidenceExtractor
from tests.point_in_time.fixtures import make_document, new_repo_bundle, utc

__all__ = ["utc", "make_document", "new_bridge_bundle", "make_change_candidate", "make_lead"]


def new_bridge_bundle(extraction_fn):
    # One shared documents/chunks pair -- so a document added once is
    # visible to ChangeCandidate/OpenWorldDiscoveryLead resolution AND to
    # claim provenance validation alike (unlike tests.research.fixtures'
    # own new_extractor_bundle(), which builds an isolated pair not
    # reachable from a discovery object constructed against a different
    # bundle).
    documents, chunks, _observations = new_repo_bundle()
    claims = InMemoryResearchClaimRepository(documents, chunks)
    extractor = EvidenceExtractor(claims=claims, extraction_fn=extraction_fn)
    candidates = InMemoryChangeCandidateRepository()
    leads = InMemoryOpenWorldDiscoveryLeadRepository(documents=documents, chunks=chunks)
    return {
        "documents": documents,
        "chunks": chunks,
        "claims": claims,
        "extractor": extractor,
        "candidates": candidates,
        "leads": leads,
    }


def make_change_candidate(
    bundle, candidate_id: str, *,
    company_id: str = "COMPANY-1", security_id: str = "SEC-1",
    primary_source_ids: tuple[str, ...] = (), secondary_source_ids: tuple[str, ...] = (),
    status: CandidateStatus = CandidateStatus.PROMOTED,
    evaluation_as_of: dt.datetime, rejection_reason: Optional[str] = None,
    **overrides,
) -> ChangeCandidate:
    defaults = dict(
        candidate_id=candidate_id, run_id="fixture-run", methodology_version="methodology_v2.4",
        company_id=company_id, security_id=security_id,
        metric_id="METRIC-1", change_family=ChangeFamily.DEMAND, change_summary="Backlog grew materially.",
        detected_at=evaluation_as_of, event_time=evaluation_as_of, publicly_available_at=evaluation_as_of,
        evaluation_as_of=evaluation_as_of,
        current_state=None, prior_state=None, historical_baselines=(),
        comparability_status=ComparabilityStatus.COMPARABLE,
        magnitude=0.2, direction=Direction.INCREASE,
        persistence_hypothesis=PersistenceHypothesis.UNKNOWN, novelty=NoveltyStatus.NOVEL,
        primary_source_ids=primary_source_ids, secondary_source_ids=secondary_source_ids,
        evidence_quality=EvidenceQuality.HIGH,
        materiality_status=MaterialityStatus.MATERIAL, data_health_status=None,
        status=status, rejection_reason=rejection_reason,
    )
    defaults.update(overrides)
    candidate = ChangeCandidate(**defaults)
    bundle["candidates"].add(candidate)
    return candidate


def make_lead(
    bundle, lead_id: str, *,
    company_id: Optional[str] = None, security_id: Optional[str] = None,
    supporting_evidence: tuple[EvidenceReference, ...],
    claimed_state: str = "A new, unmodeled state was observed.",
    publicly_available_at: dt.datetime,
    ingested_at: Optional[dt.datetime] = None, recorded_at: Optional[dt.datetime] = None,
    **overrides,
) -> OpenWorldDiscoveryLead:
    ingested_at = ingested_at or publicly_available_at
    recorded_at = recorded_at or ingested_at
    defaults = dict(
        open_world_discovery_lead_id=lead_id, run_id="fixture-run", methodology_version="methodology_v2.4",
        company_id=company_id, security_id=security_id,
        claimed_state=claimed_state, supporting_evidence=supporting_evidence,
        publicly_available_at=publicly_available_at, ingested_at=ingested_at, recorded_at=recorded_at,
        model_name="test-llm", model_version="v1", prompt_version="p1", input_hash="fixture-hash",
    )
    defaults.update(overrides)
    lead = OpenWorldDiscoveryLead(**defaults)
    bundle["leads"].add(lead)
    return lead
