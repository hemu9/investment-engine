"""Rejection-memory behavior, per docs/ENGINE_SPEC.md §63: every rejected
candidate leaves a durable record naming company, candidate, reason,
evidence, date, and what would reopen it — and a subsequent evaluation of
the same company/metric/change_family is recognized as RECURRING, not
NOVEL."""

from __future__ import annotations

import unittest

from investment_engine.change_discovery import (
    CandidateStatus,
    ChangeFamily,
    MaterialityInputs,
    MaterialityStatus,
    NoveltyStatus,
)
from tests.change_discovery.fixtures import add_definition, new_engine_bundle, utc
from tests.point_in_time.fixtures import make_document, make_fact_observation


def _never_material(inputs: MaterialityInputs) -> MaterialityStatus:
    return MaterialityStatus.NOT_MATERIAL


class RejectionMemoryTests(unittest.TestCase):
    def test_a_rejected_candidate_is_recorded_in_rejection_memory(self) -> None:
        bundle = new_engine_bundle(materiality_rule=_never_material)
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

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
        )

        self.assertEqual(candidate.status, CandidateStatus.REJECTED)

        rejections = bundle["rejections"]
        records = rejections.for_company("COMPANY-1")
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record.candidate_id, candidate.candidate_id)
        self.assertEqual(record.metric_id, "REVENUE")
        self.assertEqual(record.change_family, ChangeFamily.DEMAND)
        self.assertTrue(record.reason)
        self.assertTrue(record.evidence_summary)
        self.assertTrue(record.what_would_reopen_it)
        self.assertTrue(
            rejections.has_prior_rejection("COMPANY-1", "REVENUE", utc(2025, 7, 3), ChangeFamily.DEMAND)
        )
        self.assertFalse(
            rejections.has_prior_rejection("COMPANY-1", "REVENUE", utc(2025, 7, 2), ChangeFamily.DEMAND)
        )

    def test_a_second_evaluation_of_the_same_metric_and_family_is_recurring_not_novel(self) -> None:
        bundle = new_engine_bundle(materiality_rule=_never_material)
        documents = bundle["documents"]
        observations = bundle["observations"]
        add_definition(bundle["definitions"], "REVENUE", publicly_available_at=utc(2025, 1, 1))

        for doc_id, month, value in (
            ("DOC-Q1", 4, 100.0), ("DOC-Q2", 7, 100.0), ("DOC-Q3", 10, 100.0),
        ):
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
                "OBS-Q2", "REVENUE", "COMPANY-1", 100.0,
                effective_at=utc(2025, 6, 30), publicly_available_at=utc(2025, 7, 1),
                ingested_at=utc(2025, 7, 1), recorded_at=utc(2025, 7, 1), source_id="DOC-Q2",
            )
        )
        observations.add(
            make_fact_observation(
                "OBS-Q3", "REVENUE", "COMPANY-1", 100.0,
                effective_at=utc(2025, 9, 30), publicly_available_at=utc(2025, 10, 1),
                ingested_at=utc(2025, 10, 1), recorded_at=utc(2025, 10, 1), source_id="DOC-Q3",
            )
        )

        first = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
            current_effective_at=utc(2025, 6, 30),
        )
        second = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 10, 2),
            current_effective_at=utc(2025, 9, 30),
        )

        self.assertEqual(first.novelty, NoveltyStatus.NOVEL)
        self.assertEqual(second.novelty, NoveltyStatus.RECURRING)


if __name__ == "__main__":
    unittest.main()
