"""Fix 1 (independent review round 2): unresolved outcomes must not become
definitive rejections. NEEDS_RESEARCH (no materiality_rule supplied, or a
rule that itself defers) must land as CandidateStatus.PENDING and must
never be written to rejection memory — only a genuine negative
determination (NOT_MATERIAL) may."""

from __future__ import annotations

import unittest

from investment_engine.change_discovery import (
    CandidateStatus,
    ChangeFamily,
    ComparabilityStatus,
    MaterialityInputs,
    MaterialityStatus,
)
from tests.change_discovery.fixtures import add_definition, new_engine_bundle, utc
from tests.point_in_time.fixtures import make_document, make_fact_observation


def _defer_to_research(inputs: MaterialityInputs) -> MaterialityStatus:
    return MaterialityStatus.NEEDS_RESEARCH


def _seed_two_comparable_quarters(bundle) -> None:
    documents = bundle["documents"]
    observations = bundle["observations"]
    add_definition(bundle["definitions"], "REVENUE", publicly_available_at=utc(2025, 1, 1))
    documents.add(
        make_document(
            "DOC-Q1", "Q1 filing", publicly_available_at=utc(2025, 4, 1),
            ingested_at=utc(2025, 4, 1), recorded_at=utc(2025, 4, 1),
        )
    )
    documents.add(
        make_document(
            "DOC-Q2", "Q2 filing", publicly_available_at=utc(2025, 7, 1),
            ingested_at=utc(2025, 7, 1), recorded_at=utc(2025, 7, 1),
        )
    )
    observations.add(
        make_fact_observation(
            "OBS-Q1", "REVENUE", "COMPANY-1", 100.0,
            effective_at=utc(2025, 3, 31), publicly_available_at=utc(2025, 4, 1),
            ingested_at=utc(2025, 4, 1), recorded_at=utc(2025, 4, 1), source_id="DOC-Q1",
        )
    )
    observations.add(
        make_fact_observation(
            "OBS-Q2", "REVENUE", "COMPANY-1", 130.0,
            effective_at=utc(2025, 6, 30), publicly_available_at=utc(2025, 7, 1),
            ingested_at=utc(2025, 7, 1), recorded_at=utc(2025, 7, 1), source_id="DOC-Q2",
        )
    )


class NoMaterialityRuleSuppliedTests(unittest.TestCase):
    def test_no_rule_supplied_defaults_to_needs_research_and_pending_not_rejected(self) -> None:
        bundle = new_engine_bundle(materiality_rule=None)
        _seed_two_comparable_quarters(bundle)

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
        )

        self.assertEqual(candidate.comparability_status, ComparabilityStatus.COMPARABLE)
        self.assertEqual(candidate.materiality_status, MaterialityStatus.NEEDS_RESEARCH)
        self.assertEqual(candidate.status, CandidateStatus.PENDING)
        self.assertIsNone(candidate.rejection_reason)
        self.assertEqual(bundle["rejections"].for_company("COMPANY-1"), ())
        self.assertIn(candidate, bundle["candidates"].for_company("COMPANY-1"))

    def test_a_rule_that_itself_returns_needs_research_is_also_pending(self) -> None:
        bundle = new_engine_bundle(materiality_rule=_defer_to_research)
        _seed_two_comparable_quarters(bundle)

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
        )

        self.assertEqual(candidate.materiality_status, MaterialityStatus.NEEDS_RESEARCH)
        self.assertEqual(candidate.status, CandidateStatus.PENDING)
        self.assertEqual(bundle["rejections"].for_company("COMPANY-1"), ())


class OnlyGenuineNegativeDeterminationsAreRejectedTests(unittest.TestCase):
    def test_not_material_is_the_only_outcome_that_writes_rejection_memory(self) -> None:
        def never_material(inputs: MaterialityInputs) -> MaterialityStatus:
            return MaterialityStatus.NOT_MATERIAL

        bundle = new_engine_bundle(materiality_rule=never_material)
        _seed_two_comparable_quarters(bundle)

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
        )

        self.assertEqual(candidate.materiality_status, MaterialityStatus.NOT_MATERIAL)
        self.assertEqual(candidate.status, CandidateStatus.REJECTED)
        self.assertIsNotNone(candidate.rejection_reason)
        self.assertEqual(len(bundle["rejections"].for_company("COMPANY-1")), 1)


if __name__ == "__main__":
    unittest.main()
