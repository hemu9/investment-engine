"""Synthetic fixtures for Survival / Reality Assessor tests. Builds on
tests/research/fixtures.py and tests/research/validation_fixtures.py
exactly as every other Phase 5 fixtures module does, adding an
`InMemorySurvivalAssessmentRepository` and wiring `SurvivalRealityAssessor`
on top of the shared claims/validator-relationship repositories so
external-validation-context tests exercise real, stored
`ValidatorRelationship` objects rather than hand-built stand-ins.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from tests.point_in_time.fixtures import make_document, utc
from tests.research.validation_fixtures import add_fact_claim, new_validation_bundle

from investment_engine.research import (
    AssessmentLevel,
    InMemorySurvivalAssessmentRepository,
    SurvivalRealityAssessor,
)

__all__ = ["utc", "make_document", "new_survival_bundle", "add_fact_claim", "add_validator_relationship"]


def new_survival_bundle(semantic_fn):
    bundle = new_validation_bundle(lambda inputs: {"relationships": []})
    assessments = InMemorySurvivalAssessmentRepository(bundle["claims"], bundle["relationships"])
    assessor = SurvivalRealityAssessor(assessments=assessments, semantic_fn=semantic_fn)
    bundle["assessments"] = assessments
    bundle["assessor"] = assessor
    return bundle


def add_validator_relationship(
    bundle, relationship_id: str, claim_id: str, *, company_id: str = "COMPANY-1",
    security_id: Optional[str] = "SEC-1", economic_exposure: AssessmentLevel = AssessmentLevel.HIGH,
    economic_validation_evidence: str = "Disclosed non-cancellable take-or-pay commitment.",
    publicly_available_at: dt.datetime,
):
    from investment_engine.research.validation import (
        ClaimDirectness,
        RelationshipCurrentStatus,
        ValidatorIdentityStatus,
        ValidatorRelationship,
    )

    relationship = ValidatorRelationship(
        relationship_id=relationship_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id,
        validator_identity_status=ValidatorIdentityStatus.UNDISCLOSED, validator_id=None, validator_type="CUSTOMER",
        validator_credibility=AssessmentLevel.UNKNOWN, domain_relevance=AssessmentLevel.UNKNOWN,
        relationship_type="CUSTOMER", relationship_start=None, relationship_end=None,
        current_status=RelationshipCurrentStatus.ACTIVE,
        diligence_depth=AssessmentLevel.UNKNOWN, economic_exposure=economic_exposure,
        reputational_exposure=AssessmentLevel.UNKNOWN, recency=AssessmentLevel.UNKNOWN,
        evidence_directness=ClaimDirectness.UNKNOWN,
        source_ids=(claim_id,), economic_validation_evidence=economic_validation_evidence,
        validator_independence_group=None, confidence=None,
        publicly_available_at=publicly_available_at, ingested_at=publicly_available_at, recorded_at=publicly_available_at,
    )
    bundle["relationships"].add(relationship)
    return relationship
