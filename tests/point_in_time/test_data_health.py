"""Test F — missing information must produce an explicit missing/degraded/
invalid state, never a fabricated value, plus the INVALID-halts-downstream
guarantee (docs/ENGINE_SPEC.md §15).
"""

from __future__ import annotations

import unittest

from investment_engine.point_in_time.data_health import (
    DataHealthCondition,
    DataHealthFinding,
    DataHealthInvalidError,
    DataHealthRun,
    DataHealthStatus,
    InMemoryDataHealthRunRepository,
)
from tests.point_in_time.fixtures import new_repo_bundle, utc


class MissingDataIsExplicitTests(unittest.TestCase):
    def test_a_repository_miss_returns_nothing_not_a_fabricated_default(self) -> None:
        _, _, repo = new_repo_bundle()
        result = repo.research_as_of("REVENUE", "CO-NEVER-SEEN", utc(2026, 1, 1))
        self.assertEqual(result, ())  # explicit empty, never e.g. a zero-value observation

    def test_good_degraded_invalid_are_distinguished(self) -> None:
        good = DataHealthRun(run_id="RUN-GOOD", findings=(), recorded_at=utc(2026, 1, 1))
        degraded = DataHealthRun(
            run_id="RUN-DEGRADED",
            findings=(
                DataHealthFinding(
                    condition=DataHealthCondition.STALE_SOURCE,
                    detail="price feed is 2 days stale",
                    severity=DataHealthStatus.DEGRADED,
                ),
            ),
            recorded_at=utc(2026, 1, 1),
        )
        invalid = DataHealthRun(
            run_id="RUN-INVALID",
            findings=(
                DataHealthFinding(
                    condition=DataHealthCondition.INGESTION_FAILURE,
                    detail="universe snapshot ingestion failed entirely",
                    severity=DataHealthStatus.INVALID,
                ),
            ),
            recorded_at=utc(2026, 1, 1),
        )

        self.assertEqual(good.status, DataHealthStatus.GOOD)
        self.assertEqual(degraded.status, DataHealthStatus.DEGRADED)
        self.assertEqual(invalid.status, DataHealthStatus.INVALID)

    def test_invalid_status_is_worst_of_all_findings(self) -> None:
        mixed = DataHealthRun(
            run_id="RUN-MIXED",
            findings=(
                DataHealthFinding(DataHealthCondition.STALE_SOURCE, "minor staleness", DataHealthStatus.DEGRADED),
                DataHealthFinding(
                    DataHealthCondition.MISSING_EXPECTED_DATA, "entire universe missing", DataHealthStatus.INVALID
                ),
            ),
            recorded_at=utc(2026, 1, 1),
        )
        self.assertEqual(mixed.status, DataHealthStatus.INVALID)

    def test_a_finding_cannot_claim_good_severity(self) -> None:
        with self.assertRaises(ValueError):
            DataHealthFinding(DataHealthCondition.SCHEMA_DRIFT, "irrelevant", DataHealthStatus.GOOD)


class InvalidHaltsDownstreamTests(unittest.TestCase):
    def test_raise_if_invalid_raises_only_when_invalid(self) -> None:
        good = DataHealthRun(run_id="RUN-GOOD", findings=(), recorded_at=utc(2026, 1, 1))
        degraded = DataHealthRun(
            run_id="RUN-DEGRADED",
            findings=(
                DataHealthFinding(DataHealthCondition.PROVIDER_DISAGREEMENT, "two feeds disagree", DataHealthStatus.DEGRADED),
            ),
            recorded_at=utc(2026, 1, 1),
        )
        invalid = DataHealthRun(
            run_id="RUN-INVALID",
            findings=(
                DataHealthFinding(DataHealthCondition.INCOMPLETE_UNIVERSE_DATA, "half the universe missing", DataHealthStatus.INVALID),
            ),
            recorded_at=utc(2026, 1, 1),
        )

        good.raise_if_invalid()  # no exception
        degraded.raise_if_invalid()  # no exception — DEGRADED does not halt
        with self.assertRaises(DataHealthInvalidError):
            invalid.raise_if_invalid()


class DataHealthRunRepositoryTests(unittest.TestCase):
    def test_latest_as_of_is_operational_only(self) -> None:
        repo = InMemoryDataHealthRunRepository()
        repo.add(DataHealthRun(run_id="RUN-1", findings=(), recorded_at=utc(2026, 1, 1)))
        repo.add(
            DataHealthRun(
                run_id="RUN-2",
                findings=(
                    DataHealthFinding(DataHealthCondition.STALE_SOURCE, "stale", DataHealthStatus.DEGRADED),
                ),
                recorded_at=utc(2026, 1, 5),
            )
        )

        self.assertEqual(repo.latest_as_of(utc(2026, 1, 3)).run_id, "RUN-1")  # type: ignore[union-attr]
        self.assertEqual(repo.latest_as_of(utc(2026, 1, 10)).run_id, "RUN-2")  # type: ignore[union-attr]
        self.assertIsNone(repo.latest_as_of(utc(2025, 1, 1)))


if __name__ == "__main__":
    unittest.main()
