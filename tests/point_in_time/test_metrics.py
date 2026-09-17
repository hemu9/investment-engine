"""MetricDefinition versioning and reported_value immutability."""

from __future__ import annotations

import unittest

from investment_engine.point_in_time.metrics import (
    InMemoryMetricDefinitionRepository,
    MetricDefinition,
)
from tests.point_in_time.fixtures import make_fact_observation, utc


class MetricDefinitionVersioningTests(unittest.TestCase):
    def test_a_redefinition_supersedes_the_prior_definition_but_preserves_it(self) -> None:
        repo = InMemoryMetricDefinitionRepository()
        original = MetricDefinition(
            metric_id="REVENUE",
            name="Revenue",
            unit="USD",
            description="Total quarterly revenue",
            publicly_available_at=utc(2020, 1, 1),
            ingested_at=utc(2020, 1, 1),
            recorded_at=utc(2020, 1, 1),
        )
        revised = MetricDefinition(
            metric_id="REVENUE",
            name="Revenue",
            unit="USD",
            description="Total quarterly revenue, net of discontinued operations",
            publicly_available_at=utc(2024, 1, 1),
            ingested_at=utc(2024, 1, 1),
            recorded_at=utc(2024, 1, 1),
        )
        repo.add(original)
        repo.add(revised)

        self.assertEqual(
            repo.research_as_of("REVENUE", utc(2022, 1, 1)).description,  # type: ignore[union-attr]
            "Total quarterly revenue",
        )
        self.assertEqual(
            repo.research_as_of("REVENUE", utc(2025, 1, 1)).description,  # type: ignore[union-attr]
            "Total quarterly revenue, net of discontinued operations",
        )
        self.assertIsNone(repo.research_as_of("REVENUE", utc(2019, 1, 1)))


class ReportedValueImmutabilityTests(unittest.TestCase):
    def test_reported_value_container_is_frozen(self) -> None:
        obs = make_fact_observation(
            "OBS-1",
            "SEGMENT_REVENUE",
            "CO-1",
            {"segment_a": 10.0, "segment_b": 20.0},
            effective_at=utc(2026, 1, 1),
            publicly_available_at=utc(2026, 1, 1),
            ingested_at=utc(2026, 1, 1),
            recorded_at=utc(2026, 1, 1),
            source_id="DOC-1",
        )
        with self.assertRaises(TypeError):
            obs.reported_value["segment_a"] = 999.0  # type: ignore[index]

    def test_reported_value_rejects_non_json_like_types(self) -> None:
        with self.assertRaises(TypeError):
            make_fact_observation(
                "OBS-BAD",
                "SOMETHING",
                "CO-1",
                object(),
                effective_at=utc(2026, 1, 1),
                publicly_available_at=utc(2026, 1, 1),
                ingested_at=utc(2026, 1, 1),
                recorded_at=utc(2026, 1, 1),
                source_id="DOC-1",
            )


if __name__ == "__main__":
    unittest.main()
