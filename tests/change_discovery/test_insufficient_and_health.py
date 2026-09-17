"""Insufficient-history and data-health gating outcomes."""

from __future__ import annotations

import unittest

from investment_engine.change_discovery import (
    CandidateStatus,
    ChangeFamily,
    ComparabilityStatus,
    MaterialityStatus,
)
from investment_engine.point_in_time.data_health import (
    DataHealthCondition,
    DataHealthFinding,
    DataHealthRun,
    DataHealthStatus,
)
from tests.change_discovery.fixtures import add_definition, new_engine_bundle, utc
from tests.point_in_time.fixtures import make_document, make_fact_observation


class InsufficientHistoryTests(unittest.TestCase):
    def test_a_single_observation_with_no_prior_period_is_insufficient_evidence(self) -> None:
        bundle = new_engine_bundle()
        documents = bundle["documents"]
        observations = bundle["observations"]
        add_definition(bundle["definitions"], "REVENUE", publicly_available_at=utc(2025, 1, 1))

        documents.add(
            make_document(
                "DOC-Q1", "Q1 filing", publicly_available_at=utc(2025, 4, 1),
                ingested_at=utc(2025, 4, 1), recorded_at=utc(2025, 4, 1),
            )
        )
        observations.add(
            make_fact_observation(
                "OBS-Q1", "REVENUE", "COMPANY-1", 100.0,
                effective_at=utc(2025, 3, 31), publicly_available_at=utc(2025, 4, 1),
                ingested_at=utc(2025, 4, 1), recorded_at=utc(2025, 4, 1), source_id="DOC-Q1",
            )
        )

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 4, 2),
        )

        self.assertEqual(candidate.comparability_status, ComparabilityStatus.INSUFFICIENT_EVIDENCE)
        self.assertEqual(candidate.materiality_status, MaterialityStatus.INSUFFICIENT_EVIDENCE)
        # Insufficient evidence is inconclusive, not a negative
        # determination: it must be PENDING, never REJECTED, and must
        # never be written to rejection memory.
        self.assertEqual(candidate.status, CandidateStatus.PENDING)
        self.assertIsNone(candidate.rejection_reason)
        self.assertIsNone(candidate.prior_state)
        self.assertEqual(candidate.historical_baselines, ())
        self.assertEqual(bundle["rejections"].for_company("COMPANY-1"), ())
        self.assertIn(candidate, bundle["candidates"].for_company("COMPANY-1"))

    def test_no_observations_at_all_is_insufficient_evidence(self) -> None:
        bundle = new_engine_bundle()
        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 4, 2),
        )
        self.assertEqual(candidate.comparability_status, ComparabilityStatus.INSUFFICIENT_EVIDENCE)
        self.assertEqual(candidate.status, CandidateStatus.PENDING)
        self.assertIsNone(candidate.current_state)
        self.assertEqual(bundle["rejections"].for_company("COMPANY-1"), ())


class DataHealthGateTests(unittest.TestCase):
    def test_an_invalid_data_health_run_blocks_with_data_unhealthy(self) -> None:
        bundle = new_engine_bundle()
        bundle["data_health"].add(
            DataHealthRun(
                run_id="HEALTH-1",
                findings=(
                    DataHealthFinding(
                        condition=DataHealthCondition.INGESTION_FAILURE,
                        detail="feed outage",
                        severity=DataHealthStatus.INVALID,
                    ),
                ),
                recorded_at=utc(2025, 4, 1),
            )
        )

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 4, 2),
        )

        self.assertEqual(candidate.comparability_status, ComparabilityStatus.DATA_UNHEALTHY)
        self.assertEqual(candidate.materiality_status, MaterialityStatus.DATA_UNHEALTHY)
        self.assertEqual(candidate.status, CandidateStatus.PENDING)
        self.assertIsNone(candidate.rejection_reason)
        self.assertEqual(candidate.data_health_status, DataHealthStatus.INVALID)
        self.assertEqual(bundle["rejections"].for_company("COMPANY-1"), ())

    def test_missing_metric_definition_yields_unknown_not_a_fabricated_comparable(self) -> None:
        bundle = new_engine_bundle()
        documents = bundle["documents"]
        observations = bundle["observations"]
        # No metric definition is ever registered for REVENUE.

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

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
        )

        self.assertEqual(candidate.comparability_status, ComparabilityStatus.UNKNOWN)
        self.assertEqual(candidate.materiality_status, MaterialityStatus.UNKNOWN)
        self.assertEqual(candidate.status, CandidateStatus.PENDING)
        self.assertEqual(bundle["rejections"].for_company("COMPANY-1"), ())


if __name__ == "__main__":
    unittest.main()
