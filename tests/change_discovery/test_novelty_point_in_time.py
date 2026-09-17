"""Fix 1 (independent review, round 3): novelty and rejection-memory
lookups must be point-in-time correct — the order `evaluate()` calls
happen to be made in (wall-clock) must never change the result. Running a
January 2026 evaluation before a July 2025 evaluation must not make the
July 2025 evaluation look RECURRING, and must not change its promotion
outcome if the materiality rule is novelty-sensitive."""

from __future__ import annotations

import unittest

from investment_engine.change_discovery import (
    CandidateStatus,
    ChangeFamily,
    MaterialityInputs,
    MaterialityStatus,
    NoveltyStatus,
    RejectionRecord,
)
from tests.change_discovery.fixtures import add_definition, new_engine_bundle, utc
from tests.point_in_time.fixtures import make_document, make_fact_observation


def _novel_only_rule(inputs: MaterialityInputs) -> MaterialityStatus:
    """A materiality rule that only promotes a NOVEL finding — a stand-in
    for "first time we've seen this matters more than a repeat sighting."
    Deliberately novelty-sensitive so a novelty leak changes PROMOTED to
    REJECTED, not just an invisible metadata field."""
    if inputs.magnitude is None or abs(inputs.magnitude) < 10.0:
        return MaterialityStatus.NOT_MATERIAL
    return MaterialityStatus.MATERIAL if inputs.novelty is NoveltyStatus.NOVEL else MaterialityStatus.NOT_MATERIAL


def _add_period(bundle, obs_id_prefix, value, *, effective_at, publicly_available_at, source_type="EARNINGS_RELEASE"):
    doc_id = f"DOC-{obs_id_prefix}"
    bundle["documents"].add(
        make_document(
            doc_id, f"filing {doc_id}", publicly_available_at=publicly_available_at,
            ingested_at=publicly_available_at, recorded_at=publicly_available_at, source_type=source_type,
        )
    )
    bundle["observations"].add(
        make_fact_observation(
            f"OBS-{obs_id_prefix}", "REVENUE", "COMPANY-1", value,
            effective_at=effective_at, publicly_available_at=publicly_available_at,
            ingested_at=publicly_available_at, recorded_at=publicly_available_at, source_id=doc_id,
        )
    )


class NoveltyDoesNotLeakFromLaterEvaluationsTests(unittest.TestCase):
    def test_running_a_2026_evaluation_first_does_not_change_a_2025_evaluations_novelty(self) -> None:
        bundle = new_engine_bundle(materiality_rule=_novel_only_rule)
        add_definition(bundle["definitions"], "REVENUE", publicly_available_at=utc(2024, 1, 1))
        # Earlier (2025) period pair.
        _add_period(bundle, "2025-PREV", 100.0, effective_at=utc(2025, 3, 31), publicly_available_at=utc(2025, 4, 1))
        _add_period(bundle, "2025-CURR", 130.0, effective_at=utc(2025, 6, 30), publicly_available_at=utc(2025, 7, 1))
        # Later (2026) period pair — chronologically after the 2025 pair.
        _add_period(bundle, "2026-PREV", 130.0, effective_at=utc(2025, 9, 30), publicly_available_at=utc(2025, 10, 1))
        _add_period(bundle, "2026-CURR", 200.0, effective_at=utc(2025, 12, 31), publicly_available_at=utc(2026, 1, 1))

        # Run the LATER evaluation FIRST.
        bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2026, 1, 2),
            current_effective_at=utc(2025, 12, 31),
        )
        # Now run the EARLIER evaluation.
        early_candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
            current_effective_at=utc(2025, 6, 30),
        )

        # The 2025-07 evaluation must be NOVEL and PROMOTED — unaffected by
        # the fact that a 2026-01 evaluation happened to run (and be
        # stored) first.
        self.assertEqual(early_candidate.novelty, NoveltyStatus.NOVEL)
        self.assertEqual(early_candidate.status, CandidateStatus.PROMOTED)

    def test_result_matches_running_the_earlier_evaluation_alone(self) -> None:
        # Control: run ONLY the 2025-07 evaluation on a fresh bundle, with
        # nothing else ever stored, and confirm it matches the
        # "early, run after the later one" result above.
        bundle = new_engine_bundle(materiality_rule=_novel_only_rule)
        add_definition(bundle["definitions"], "REVENUE", publicly_available_at=utc(2024, 1, 1))
        _add_period(bundle, "2025-PREV", 100.0, effective_at=utc(2025, 3, 31), publicly_available_at=utc(2025, 4, 1))
        _add_period(bundle, "2025-CURR", 130.0, effective_at=utc(2025, 6, 30), publicly_available_at=utc(2025, 7, 1))

        alone_candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
            current_effective_at=utc(2025, 6, 30),
        )

        self.assertEqual(alone_candidate.novelty, NoveltyStatus.NOVEL)
        self.assertEqual(alone_candidate.status, CandidateStatus.PROMOTED)


class RejectionMemoryDoesNotLeakFromLaterEvaluationsTests(unittest.TestCase):
    def test_a_later_rejection_does_not_make_an_earlier_evaluation_recurring(self) -> None:
        def never_material(inputs: MaterialityInputs) -> MaterialityStatus:
            return MaterialityStatus.NOT_MATERIAL

        bundle = new_engine_bundle(materiality_rule=never_material)
        add_definition(bundle["definitions"], "REVENUE", publicly_available_at=utc(2024, 1, 1))
        _add_period(bundle, "2025-PREV", 100.0, effective_at=utc(2025, 3, 31), publicly_available_at=utc(2025, 4, 1))
        _add_period(bundle, "2025-CURR", 100.0, effective_at=utc(2025, 6, 30), publicly_available_at=utc(2025, 7, 1))
        _add_period(bundle, "2026-PREV", 100.0, effective_at=utc(2025, 9, 30), publicly_available_at=utc(2025, 10, 1))
        _add_period(bundle, "2026-CURR", 100.0, effective_at=utc(2025, 12, 31), publicly_available_at=utc(2026, 1, 1))

        # Run the LATER (2026) evaluation first — NOT_MATERIAL, rejected,
        # writes a rejection record with evaluation_as_of=2026-01-02.
        bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2026, 1, 2),
            current_effective_at=utc(2025, 12, 31),
        )
        # The earlier (2025-07) evaluation's own research perspective
        # precedes the 2026 rejection's evaluation_as_of, so it must still
        # be NOVEL.
        early_candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
            current_effective_at=utc(2025, 6, 30),
        )

        self.assertEqual(early_candidate.novelty, NoveltyStatus.NOVEL)

    def test_has_prior_rejection_is_strictly_point_in_time(self) -> None:
        rejections = new_engine_bundle()["rejections"]

        rejections.add(
            RejectionRecord(
                rejection_id="R1", company_id="COMPANY-1", candidate_id="C1", metric_id="REVENUE",
                change_family=ChangeFamily.DEMAND, reason="materiality_status=NOT_MATERIAL",
                evidence_summary="...", recorded_at=utc(2026, 1, 2),
                what_would_reopen_it="...", evaluation_as_of=utc(2026, 1, 2),
            )
        )

        self.assertFalse(rejections.has_prior_rejection("COMPANY-1", "REVENUE", utc(2025, 7, 2), ChangeFamily.DEMAND))
        self.assertFalse(rejections.has_prior_rejection("COMPANY-1", "REVENUE", utc(2026, 1, 2), ChangeFamily.DEMAND))
        self.assertTrue(rejections.has_prior_rejection("COMPANY-1", "REVENUE", utc(2026, 1, 3), ChangeFamily.DEMAND))


if __name__ == "__main__":
    unittest.main()
