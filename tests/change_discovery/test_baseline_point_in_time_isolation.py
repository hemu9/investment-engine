"""Future information must never leak into a historical baseline or into
which period is treated as 'current' (docs/ENGINE_SPEC.md's look-ahead-bias
safeguard, exercised through Phase 2)."""

from __future__ import annotations

import unittest

from investment_engine.change_discovery import ChangeFamily, ComparabilityStatus
from tests.change_discovery.fixtures import add_definition, new_engine_bundle, utc
from tests.point_in_time.fixtures import make_document, make_fact_observation


class FutureInformationExclusionTests(unittest.TestCase):
    def test_a_not_yet_public_future_quarter_is_excluded_from_the_query(self) -> None:
        bundle = new_engine_bundle()
        documents = bundle["documents"]
        observations = bundle["observations"]
        add_definition(bundle["definitions"], "REVENUE", publicly_available_at=utc(2025, 1, 1))

        for doc_id, month, value in (("DOC-Q1", 4, 100.0), ("DOC-Q2", 7, 130.0), ("DOC-Q3", 10, 999.0)):
            documents.add(
                make_document(
                    doc_id, f"filing {doc_id}", publicly_available_at=utc(2025, month, 1),
                    ingested_at=utc(2025, month, 1), recorded_at=utc(2025, month, 1),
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
        # Q3 is not yet publicly available as of the query time below.
        observations.add(
            make_fact_observation(
                "OBS-Q3", "REVENUE", "COMPANY-1", 999.0,
                effective_at=utc(2025, 9, 30), publicly_available_at=utc(2025, 10, 1),
                ingested_at=utc(2025, 10, 1), recorded_at=utc(2025, 10, 1), source_id="DOC-Q3",
            )
        )

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
        )

        self.assertEqual(candidate.comparability_status, ComparabilityStatus.COMPARABLE)
        self.assertEqual(candidate.current_state.reported_value, 130.0)
        self.assertEqual(candidate.prior_state.reported_value, 100.0)
        self.assertAlmostEqual(candidate.magnitude, 30.0)
        # The future Q3 figure must never appear anywhere in the result.
        self.assertNotIn(999.0, [b.reported_value for b in candidate.historical_baselines])
        self.assertNotEqual(candidate.current_state.observation_id, "OBS-Q3")


if __name__ == "__main__":
    unittest.main()
