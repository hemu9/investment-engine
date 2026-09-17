"""Phase 1 review round 2, point 3: independent claims and different
observation categories must not silently supersede each other.

Regression:
  - independent conflicting claims remain accessible
  - different observation categories cannot silently supersede each other
"""

from __future__ import annotations

import unittest

from investment_engine.point_in_time.metrics import (
    DerivationInfo,
    MetricObservation,
    MetricValueCategory,
)
from tests.point_in_time.fixtures import make_document, make_fact_observation, new_repo_bundle, utc


class IndependentClaimsRemainAccessibleTests(unittest.TestCase):
    def test_two_independently_sourced_disagreeing_claims_both_remain_visible(self) -> None:
        """Two different providers reporting different revenue figures for
        the same period are NOT a restatement of each other merely because
        they share metric/company/period — both must remain accessible
        (docs/ENGINE_SPEC.md §3.4: disagreement is information)."""
        documents, chunks, observations = new_repo_bundle()
        documents.add(
            make_document(
                "DOC-PROVIDER-A", "revenue: $100 million",
                publicly_available_at=utc(2026, 8, 1), ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1),
            )
        )
        documents.add(
            make_document(
                "DOC-PROVIDER-B", "revenue: $102 million",
                publicly_available_at=utc(2026, 8, 2), ingested_at=utc(2026, 8, 2), recorded_at=utc(2026, 8, 2),
            )
        )
        # No shared claim_id -> independent by default, even though they
        # describe the same metric/company/period.
        observations.add(
            make_fact_observation(
                "OBS-PROVIDER-A", "REVENUE", "CO-1", 100.0,
                effective_at=utc(2026, 6, 30),
                publicly_available_at=utc(2026, 8, 1), ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1),
                source_id="DOC-PROVIDER-A",
            )
        )
        observations.add(
            make_fact_observation(
                "OBS-PROVIDER-B", "REVENUE", "CO-1", 102.0,
                effective_at=utc(2026, 6, 30),
                publicly_available_at=utc(2026, 8, 2), ingested_at=utc(2026, 8, 2), recorded_at=utc(2026, 8, 2),
                source_id="DOC-PROVIDER-B",
            )
        )

        current = observations.research_as_of("REVENUE", "CO-1", utc(2026, 9, 1))
        values = sorted(o.reported_value for o in current)
        self.assertEqual(
            values, [100.0, 102.0], "both independent claims must remain visible, neither superseding the other"
        )

    def test_a_third_claim_sharing_a_claim_id_with_one_of_them_supersedes_only_its_own_lineage(self) -> None:
        documents, chunks, observations = new_repo_bundle()
        documents.add(
            make_document(
                "DOC-A1", "revenue: $100 million",
                publicly_available_at=utc(2026, 8, 1), ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1),
            )
        )
        documents.add(
            make_document(
                "DOC-A2", "revenue: $99 million (corrected)",
                publicly_available_at=utc(2026, 9, 1), ingested_at=utc(2026, 9, 1), recorded_at=utc(2026, 9, 1),
            )
        )
        documents.add(
            make_document(
                "DOC-B1", "revenue: $102 million",
                publicly_available_at=utc(2026, 8, 2), ingested_at=utc(2026, 8, 2), recorded_at=utc(2026, 8, 2),
            )
        )
        observations.add(
            make_fact_observation(
                "OBS-A1", "REVENUE", "CO-1", 100.0,
                effective_at=utc(2026, 6, 30),
                publicly_available_at=utc(2026, 8, 1), ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1),
                source_id="DOC-A1", claim_id="CLAIM-PROVIDER-A",
            )
        )
        observations.add(
            make_fact_observation(
                "OBS-A2", "REVENUE", "CO-1", 99.0,
                effective_at=utc(2026, 6, 30),
                publicly_available_at=utc(2026, 9, 1), ingested_at=utc(2026, 9, 1), recorded_at=utc(2026, 9, 1),
                source_id="DOC-A2", claim_id="CLAIM-PROVIDER-A",  # revises OBS-A1
            )
        )
        observations.add(
            make_fact_observation(
                "OBS-B1", "REVENUE", "CO-1", 102.0,
                effective_at=utc(2026, 6, 30),
                publicly_available_at=utc(2026, 8, 2), ingested_at=utc(2026, 8, 2), recorded_at=utc(2026, 8, 2),
                source_id="DOC-B1", claim_id="CLAIM-PROVIDER-B",  # independent of A entirely
            )
        )

        current = observations.research_as_of("REVENUE", "CO-1", utc(2026, 10, 1))
        values = sorted(o.reported_value for o in current)
        self.assertEqual(
            values,
            [99.0, 102.0],
            "provider A's revision (99.0) supersedes only its own lineage; provider B's independent "
            "claim (102.0) is untouched",
        )


class CategorySeparationTests(unittest.TestCase):
    def test_a_fact_and_a_derived_observation_for_the_same_period_do_not_compete(self) -> None:
        documents, chunks, observations = new_repo_bundle()
        documents.add(
            make_document(
                "DOC-1", "revenue: $100 million",
                publicly_available_at=utc(2026, 8, 1), ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1),
            )
        )
        fact = make_fact_observation(
            "OBS-FACT", "REVENUE", "CO-1", 100.0,
            effective_at=utc(2026, 6, 30),
            publicly_available_at=utc(2026, 8, 1), ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1),
            source_id="DOC-1",
        )
        observations.add(fact)

        # A DERIVED observation about the exact same (metric, company,
        # effective_at) — e.g. a smoothed/normalized version of the same
        # figure — must not silently replace or compete with the FACT row.
        derived = MetricObservation(
            observation_id="OBS-DERIVED-SAME-PERIOD",
            metric_id="REVENUE",
            company_id="CO-1",
            category=MetricValueCategory.DERIVED,
            reported_value=100.0,
            effective_at=utc(2026, 6, 30),  # SAME period as the FACT above
            publicly_available_at=utc(2026, 8, 1),
            ingested_at=utc(2026, 8, 1),
            recorded_at=utc(2026, 8, 1),
            derivation=DerivationInfo(
                input_observation_ids=("OBS-FACT",), methodology_version="v1", formula="identity"
            ),
        )
        observations.add(derived)

        current = observations.research_as_of("REVENUE", "CO-1", utc(2026, 9, 1))
        categories = {o.category for o in current}
        self.assertEqual(
            categories,
            {MetricValueCategory.FACT, MetricValueCategory.DERIVED},
            "both the FACT and the DERIVED row for the same period must be independently visible",
        )
        self.assertEqual(len(current), 2)


if __name__ == "__main__":
    unittest.main()
