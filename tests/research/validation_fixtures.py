"""Synthetic fixtures for External Validation Analyst tests. Builds on
tests/research/fixtures.py exactly as causal_fixtures.py/expectations_fixtures.py
do, adding an `InMemoryValidatorRelationshipRepository` and wiring
`ExternalValidationAnalyst` on top of the same claims/documents/lineage
repositories so evidence-lineage-based source-independence tests exercise
a real, shared `EvidenceLineageRepository`.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from tests.point_in_time.fixtures import make_document, utc
from tests.research.fixtures import new_extractor_bundle

from investment_engine.point_in_time.evidence_lineage import ClaimDirectness, EvidenceLineageRecord
from investment_engine.point_in_time.metrics import MetricValueCategory
from investment_engine.research import (
    EvidenceReference,
    ExternalValidationAnalyst,
    InMemoryExternalValidationAssessmentRepository,
    InMemoryValidatorRelationshipRepository,
    ResearchClaim,
)

__all__ = ["utc", "make_document", "new_validation_bundle", "add_fact_claim", "add_lineage_record"]


def new_validation_bundle(semantic_fn):
    bundle = new_extractor_bundle(lambda raw: {"facts": [], "inferences": [], "unknowns": [], "contradicting_evidence": [], "source_ids": [], "confidence": None})
    relationships = InMemoryValidatorRelationshipRepository(bundle["claims"])
    assessments = InMemoryExternalValidationAssessmentRepository(relationships)
    analyst = ExternalValidationAnalyst(relationships=relationships, assessments=assessments, semantic_fn=semantic_fn)
    bundle["relationships"] = relationships
    bundle["validation_assessments"] = assessments
    bundle["analyst"] = analyst
    return bundle


def add_fact_claim(
    bundle, claim_id: str, document_id: str, text: str, *, company_id: str = "COMPANY-1",
    security_id: Optional[str] = "SEC-1", publicly_available_at: dt.datetime, extracted_at: Optional[dt.datetime] = None,
) -> ResearchClaim:
    extracted_at = extracted_at or publicly_available_at
    document = make_document(document_id, text, publicly_available_at=publicly_available_at, ingested_at=publicly_available_at, recorded_at=publicly_available_at)
    bundle["documents"].add(document)
    claim = ResearchClaim(
        claim_id=claim_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        category=MetricValueCategory.FACT,
        company_id=company_id, security_id=security_id, change_candidate_id=None,
        claim_type="OTHER", claim_text=text,
        supporting_evidence=(EvidenceReference(source_id=document_id),), counterevidence=(),
        publicly_available_at=publicly_available_at, ingested_at=extracted_at, recorded_at=extracted_at,
    )
    bundle["claims"].add(claim)
    return claim


def add_lineage_record(
    bundle, document_id: str, *, publicly_available_at: dt.datetime,
    evidence_independence_group: Optional[str] = None, origin_source_id: Optional[str] = None,
    is_primary_observation: Optional[bool] = None, is_derivative_reporting: Optional[bool] = None,
    claim_directness: ClaimDirectness = ClaimDirectness.UNKNOWN,
) -> EvidenceLineageRecord:
    record = EvidenceLineageRecord(
        document_version_id=document_id,
        is_primary_observation=is_primary_observation,
        is_derivative_reporting=is_derivative_reporting,
        claim_directness=claim_directness,
        publicly_available_at=publicly_available_at, ingested_at=publicly_available_at, recorded_at=publicly_available_at,
        origin_source_id=origin_source_id,
        evidence_independence_group=evidence_independence_group,
    )
    bundle["lineage"].add(record)
    return record
