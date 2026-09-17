"""Comparability outcomes: a definition change producing NOT_COMPARABLE,
and conflicting independent evidence producing CONFLICTING_EVIDENCE."""

from __future__ import annotations

import unittest

from investment_engine.change_discovery import (
    CandidateStatus,
    ChangeFamily,
    ComparabilityStatus,
    MaterialityStatus,
)
from tests.change_discovery.fixtures import add_definition, new_engine_bundle, utc
from tests.point_in_time.fixtures import make_document, make_fact_observation


class DefinitionChangeComparabilityTests(unittest.TestCase):
    def test_a_redefined_metric_is_not_comparable_to_its_prior_definition(self) -> None:
        bundle = new_engine_bundle()
        definitions = bundle["definitions"]
        documents = bundle["documents"]
        observations = bundle["observations"]

        # Original definition, in force when Q1 was reported.
        add_definition(
            definitions, "REVENUE", unit="USD_MILLIONS",
            publicly_available_at=utc(2025, 1, 1),
        )
        # Redefinition (e.g. a unit/scope change) takes effect between Q1
        # and Q2's publicly_available_at.
        add_definition(
            definitions, "REVENUE", unit="USD_THOUSANDS",
            publicly_available_at=utc(2025, 5, 1),
        )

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
                "OBS-Q2", "REVENUE", "COMPANY-1", 100000.0,
                effective_at=utc(2025, 6, 30), publicly_available_at=utc(2025, 7, 1),
                ingested_at=utc(2025, 7, 1), recorded_at=utc(2025, 7, 1), source_id="DOC-Q2",
            )
        )

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
        )

        self.assertEqual(candidate.comparability_status, ComparabilityStatus.NOT_COMPARABLE)
        self.assertEqual(candidate.materiality_status, MaterialityStatus.NOT_COMPARABLE)
        # A definition change blocks comparison; it is not itself a
        # negative materiality determination, so this must be PENDING.
        self.assertEqual(candidate.status, CandidateStatus.PENDING)
        self.assertIsNone(candidate.rejection_reason)
        self.assertIsNone(candidate.magnitude)
        self.assertIsNone(candidate.prior_state)
        self.assertIsNotNone(candidate.current_state)
        self.assertEqual(bundle["rejections"].for_company("COMPANY-1"), ())


class ConflictingEvidenceTests(unittest.TestCase):
    def test_two_independent_disagreeing_claims_for_the_same_period_are_conflicting(self) -> None:
        bundle = new_engine_bundle()
        documents = bundle["documents"]
        observations = bundle["observations"]
        add_definition(bundle["definitions"], "REVENUE", publicly_available_at=utc(2025, 1, 1))

        documents.add(
            make_document(
                "DOC-Q1-A", "Q1 filing (source A)", publicly_available_at=utc(2025, 4, 1),
                ingested_at=utc(2025, 4, 1), recorded_at=utc(2025, 4, 1),
                source_type="SECONDARY_REPORTING",
            )
        )
        documents.add(
            make_document(
                "DOC-Q1-B", "Q1 filing (source B)", publicly_available_at=utc(2025, 4, 2),
                ingested_at=utc(2025, 4, 2), recorded_at=utc(2025, 4, 2),
                source_type="EARNINGS_RELEASE",
            )
        )
        # Two independent claims (distinct claim_id, defaulted from
        # observation_id) about the SAME effective period that disagree —
        # both remain visible; neither silently wins (docs/ENGINE_SPEC.md §3.4).
        observations.add(
            make_fact_observation(
                "OBS-Q1-A", "REVENUE", "COMPANY-1", 100.0,
                effective_at=utc(2025, 3, 31), publicly_available_at=utc(2025, 4, 1),
                ingested_at=utc(2025, 4, 1), recorded_at=utc(2025, 4, 1), source_id="DOC-Q1-A",
            )
        )
        observations.add(
            make_fact_observation(
                "OBS-Q1-B", "REVENUE", "COMPANY-1", 115.0,
                effective_at=utc(2025, 3, 31), publicly_available_at=utc(2025, 4, 2),
                ingested_at=utc(2025, 4, 2), recorded_at=utc(2025, 4, 2), source_id="DOC-Q1-B",
            )
        )

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 4, 3),
        )

        self.assertEqual(candidate.comparability_status, ComparabilityStatus.CONFLICTING_EVIDENCE)
        self.assertEqual(candidate.materiality_status, MaterialityStatus.CONFLICTING_EVIDENCE)
        self.assertEqual(candidate.status, CandidateStatus.PENDING)
        self.assertIsNone(candidate.rejection_reason)
        self.assertIsNone(candidate.current_state)
        self.assertEqual(candidate.primary_source_ids, ("DOC-Q1-A", "DOC-Q1-B"))
        self.assertEqual(bundle["rejections"].for_company("COMPANY-1"), ())


if __name__ == "__main__":
    unittest.main()
