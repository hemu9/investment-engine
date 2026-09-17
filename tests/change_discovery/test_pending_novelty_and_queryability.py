"""Round 4 (independent review): PENDING is not a settled outcome for
novelty purposes.

1. Repeated PENDING evaluations of the same (company, metric, family) must
   each report NOVEL — a run of inconclusive results never accumulates
   into a false "we've seen this before".
2. Once later evidence lets an evaluation actually settle (PROMOTED or
   REJECTED), THAT evaluation is still NOVEL (nothing settled came before
   it), but any evaluation AFTER that settled one correctly becomes
   RECURRING.
3. PENDING candidates remain fully queryable (get / for_company /
   for_company_as_of) and are never written to rejection memory — the data
   a future research-queue/prioritization phase would need to find and
   retry them is present, even though Phase 2 builds no such orchestrator.
"""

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


def _ten_percent_rule(inputs: MaterialityInputs) -> MaterialityStatus:
    if inputs.magnitude is None or abs(inputs.magnitude) < 10.0:
        return MaterialityStatus.NOT_MATERIAL
    return MaterialityStatus.MATERIAL


class RepeatedPendingEvaluationsStayNovelTests(unittest.TestCase):
    def test_two_insufficient_evidence_evaluations_in_a_row_are_both_novel(self) -> None:
        bundle = new_engine_bundle(materiality_rule=_ten_percent_rule)
        # No observations are ever added: every evaluate() call is blocked
        # by INSUFFICIENT_EVIDENCE (a PENDING outcome).

        first = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 4, 2),
        )
        second = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
        )
        third = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 10, 2),
        )

        self.assertEqual(first.status, CandidateStatus.PENDING)
        self.assertEqual(second.status, CandidateStatus.PENDING)
        self.assertEqual(third.status, CandidateStatus.PENDING)
        self.assertEqual(first.novelty, NoveltyStatus.NOVEL)
        self.assertEqual(second.novelty, NoveltyStatus.NOVEL)
        self.assertEqual(third.novelty, NoveltyStatus.NOVEL)


class LaterEvidenceSettlingAnEvaluationTests(unittest.TestCase):
    def test_a_pending_evaluation_then_a_settled_one_then_a_third_is_recurring_only_after_settling(self) -> None:
        bundle = new_engine_bundle(materiality_rule=_ten_percent_rule)
        documents = bundle["documents"]
        observations = bundle["observations"]

        # As of 2025-04-02, no data exists yet — PENDING/INSUFFICIENT_EVIDENCE.
        pending = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 4, 2),
        )
        self.assertEqual(pending.status, CandidateStatus.PENDING)
        self.assertEqual(pending.novelty, NoveltyStatus.NOVEL)

        # Later evidence arrives: two comparable quarters.
        add_definition(bundle["definitions"], "REVENUE", publicly_available_at=utc(2025, 1, 1))
        documents.add(
            make_document(
                "DOC-Q1", "Q1 filing", publicly_available_at=utc(2025, 4, 5),
                ingested_at=utc(2025, 4, 5), recorded_at=utc(2025, 4, 5),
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
                effective_at=utc(2025, 3, 31), publicly_available_at=utc(2025, 4, 5),
                ingested_at=utc(2025, 4, 5), recorded_at=utc(2025, 4, 5), source_id="DOC-Q1",
            )
        )
        observations.add(
            make_fact_observation(
                "OBS-Q2", "REVENUE", "COMPANY-1", 130.0,
                effective_at=utc(2025, 6, 30), publicly_available_at=utc(2025, 7, 1),
                ingested_at=utc(2025, 7, 1), recorded_at=utc(2025, 7, 1), source_id="DOC-Q2",
            )
        )

        # A second evaluation, now with data: settles as PROMOTED. Still
        # NOVEL, because the only prior evaluation was PENDING.
        settled = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
        )
        self.assertEqual(settled.status, CandidateStatus.PROMOTED)
        self.assertEqual(settled.novelty, NoveltyStatus.NOVEL)

        # A third evaluation, after the settled one, IS recurring —
        # settled outcomes still count normally.
        later = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 10, 2),
            current_effective_at=utc(2025, 6, 30),
        )
        self.assertEqual(later.novelty, NoveltyStatus.RECURRING)

    def test_a_settled_rejection_still_makes_a_later_evaluation_recurring(self) -> None:
        # Preserve existing REJECTED behavior: unlike PENDING, a genuine
        # negative determination still counts toward novelty.
        def never_material(inputs: MaterialityInputs) -> MaterialityStatus:
            return MaterialityStatus.NOT_MATERIAL

        bundle = new_engine_bundle(materiality_rule=never_material)
        add_definition(bundle["definitions"], "REVENUE", publicly_available_at=utc(2025, 1, 1))
        documents = bundle["documents"]
        observations = bundle["observations"]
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
                "OBS-Q2", "REVENUE", "COMPANY-1", 100.0,
                effective_at=utc(2025, 6, 30), publicly_available_at=utc(2025, 7, 1),
                ingested_at=utc(2025, 7, 1), recorded_at=utc(2025, 7, 1), source_id="DOC-Q2",
            )
        )

        first = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
        )
        second = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 10, 2),
            current_effective_at=utc(2025, 6, 30),
        )

        self.assertEqual(first.status, CandidateStatus.REJECTED)
        self.assertEqual(first.novelty, NoveltyStatus.NOVEL)
        self.assertEqual(second.novelty, NoveltyStatus.RECURRING)


class PendingCandidatesRemainQueryableAndNeverRejectedTests(unittest.TestCase):
    def test_a_pending_candidate_is_queryable_by_id_and_by_company_and_never_in_rejection_memory(self) -> None:
        bundle = new_engine_bundle()
        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 4, 2),
        )

        self.assertEqual(candidate.status, CandidateStatus.PENDING)
        self.assertEqual(bundle["candidates"].get(candidate.candidate_id), candidate)
        self.assertIn(candidate, bundle["candidates"].for_company("COMPANY-1"))
        self.assertIn(candidate, bundle["candidates"].for_company_as_of("COMPANY-1", utc(2025, 12, 31)))
        self.assertEqual(bundle["rejections"].for_company("COMPANY-1"), ())
        self.assertFalse(
            bundle["rejections"].has_prior_rejection(
                "COMPANY-1", "REVENUE", utc(2025, 12, 31), ChangeFamily.DEMAND
            )
        )


if __name__ == "__main__":
    unittest.main()
