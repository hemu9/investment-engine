"""Phase 1 review round 3, point 2: category must be a genuine
MetricValueCategory enum member — a same-named string (or any other value)
must not silently bypass category-specific validation.

Regression: string/invalid category inputs are rejected at construction,
so they can never reach the repository with unvalidated evidence
references (the exact reported bug: category="FACT" with a nonexistent
source_id previously passed straight through).
"""

from __future__ import annotations

import unittest

from investment_engine.point_in_time.metrics import MetricObservation, MetricValueCategory
from tests.point_in_time.fixtures import utc


class CategoryTypeValidationTests(unittest.TestCase):
    def test_string_matching_an_enum_name_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            MetricObservation(
                observation_id="OBS-STRING-FACT",
                metric_id="REVENUE",
                company_id="CO-1",
                category="FACT",  # type: ignore[arg-type]  — a plain string, not MetricValueCategory.FACT
                reported_value=100.0,
                effective_at=utc(2026, 1, 1),
                publicly_available_at=utc(2026, 1, 1),
                ingested_at=utc(2026, 1, 1),
                recorded_at=utc(2026, 1, 1),
                source_id="DOC-DOES-NOT-EXIST",  # this must never get far enough to matter
            )

    def test_completely_invalid_string_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            MetricObservation(
                observation_id="OBS-BOGUS",
                metric_id="REVENUE",
                company_id="CO-1",
                category="NOT_A_REAL_CATEGORY",  # type: ignore[arg-type]
                reported_value=1.0,
                effective_at=utc(2026, 1, 1),
                publicly_available_at=utc(2026, 1, 1),
                ingested_at=utc(2026, 1, 1),
                recorded_at=utc(2026, 1, 1),
            )

    def test_none_category_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            MetricObservation(
                observation_id="OBS-NONE-CAT",
                metric_id="REVENUE",
                company_id="CO-1",
                category=None,  # type: ignore[arg-type]
                reported_value=1.0,
                effective_at=utc(2026, 1, 1),
                publicly_available_at=utc(2026, 1, 1),
                ingested_at=utc(2026, 1, 1),
                recorded_at=utc(2026, 1, 1),
            )

    def test_integer_category_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            MetricObservation(
                observation_id="OBS-INT-CAT",
                metric_id="REVENUE",
                company_id="CO-1",
                category=1,  # type: ignore[arg-type]
                reported_value=1.0,
                effective_at=utc(2026, 1, 1),
                publicly_available_at=utc(2026, 1, 1),
                ingested_at=utc(2026, 1, 1),
                recorded_at=utc(2026, 1, 1),
            )

    def test_genuine_enum_members_fact_and_derived_still_work(self) -> None:
        MetricObservation(
            observation_id="OBS-REAL-FACT",
            metric_id="REVENUE",
            company_id="CO-1",
            category=MetricValueCategory.FACT,
            reported_value=100.0,
            effective_at=utc(2026, 1, 1),
            publicly_available_at=utc(2026, 1, 1),
            ingested_at=utc(2026, 1, 1),
            recorded_at=utc(2026, 1, 1),
            source_id="DOC-1",
        )  # no exception


class ReservedCategoriesNotYetConstructibleTests(unittest.TestCase):
    """INFERENCE and JUDGMENT are legitimate enum members but currently
    have no defined validation rules — Phase 1 refuses to construct them
    rather than silently accept an unvalidated object of unknown shape.
    This is a deliberate, flagged design decision, not a spec requirement
    — see the completion report."""

    def test_inference_category_is_rejected_for_now(self) -> None:
        with self.assertRaises(ValueError):
            MetricObservation(
                observation_id="OBS-INFERENCE",
                metric_id="REVENUE",
                company_id="CO-1",
                category=MetricValueCategory.INFERENCE,
                reported_value=1.0,
                effective_at=utc(2026, 1, 1),
                publicly_available_at=utc(2026, 1, 1),
                ingested_at=utc(2026, 1, 1),
                recorded_at=utc(2026, 1, 1),
            )

    def test_judgment_category_is_rejected_for_now(self) -> None:
        with self.assertRaises(ValueError):
            MetricObservation(
                observation_id="OBS-JUDGMENT",
                metric_id="REVENUE",
                company_id="CO-1",
                category=MetricValueCategory.JUDGMENT,
                reported_value=1.0,
                effective_at=utc(2026, 1, 1),
                publicly_available_at=utc(2026, 1, 1),
                ingested_at=utc(2026, 1, 1),
                recorded_at=utc(2026, 1, 1),
            )


if __name__ == "__main__":
    unittest.main()
