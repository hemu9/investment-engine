"""Phase 1 review round 5, point 1: a corporate-action correction under
the same action_id must properly supersede its original — querying the
ORIGINAL participant after the correction must not resurrect the
superseded version, and querying the NEW participant must see the
correction once it's eligible.

Exercised across both query modes, both insertion orders, and with
differing public/recording timestamps (so RESEARCH_AS_OF and
OPERATIONAL_REPLAY_AS_OF genuinely diverge in the test).
"""

from __future__ import annotations

import unittest

from investment_engine.point_in_time.errors import AmbiguousRevisionError
from investment_engine.point_in_time.identity import (
    CorporateAction,
    CorporateActionType,
    InMemoryCorporateActionRepository,
)
from investment_engine.point_in_time.temporal import AsOfMode
from tests.point_in_time.fixtures import utc


def _action(action_id, primary, *, description, effective_at, publicly_available_at, recorded_at):
    return CorporateAction(
        action_id=action_id,
        action_type=CorporateActionType.ACQUISITION,
        primary_security_id=primary,
        related_security_id=None,
        description=description,
        effective_at=effective_at,
        publicly_available_at=publicly_available_at,
        ingested_at=recorded_at,
        recorded_at=recorded_at,
    )


class CorrectionSupersedesOriginalTests(unittest.TestCase):
    def _build(self, *, forward: bool) -> InMemoryCorporateActionRepository:
        repo = InMemoryCorporateActionRepository()
        # Original: action ACT-1 involves Security A, public 2026-01-01, recorded 2026-01-05.
        original = _action(
            "ACT-1", "SEC-A", description="original filing",
            effective_at=utc(2026, 1, 1),
            publicly_available_at=utc(2026, 1, 1), recorded_at=utc(2026, 1, 5),
        )
        # Correction: SAME action_id, now involves Security C instead,
        # public 2026-06-01, recorded 2026-06-10 — deliberately different
        # public vs. recorded timestamps from the original.
        correction = _action(
            "ACT-1", "SEC-C", description="corrected filing",
            effective_at=utc(2026, 1, 1),
            publicly_available_at=utc(2026, 6, 1), recorded_at=utc(2026, 6, 10),
        )
        if forward:
            repo.add(original)
            repo.add(correction)
        else:
            repo.add(correction)
            repo.add(original)
        return repo

    def test_querying_a_before_the_correction_sees_the_original(self) -> None:
        for forward in (True, False):
            for mode in (AsOfMode.RESEARCH, AsOfMode.OPERATIONAL_REPLAY):
                with self.subTest(forward=forward, mode=mode):
                    repo = self._build(forward=forward)
                    # Before the correction is knowable in EITHER dimension:
                    as_of = utc(2026, 1, 10)
                    result = (
                        repo.research_as_of("SEC-A", as_of)
                        if mode is AsOfMode.RESEARCH
                        else repo.operational_replay_as_of("SEC-A", as_of)
                    )
                    self.assertEqual(len(result), 1)
                    self.assertEqual(result[0].description, "original filing")

    def test_querying_a_after_the_correction_does_not_resurrect_the_original(self) -> None:
        """The exact reported bug: A must NOT still appear once the
        correction (which no longer involves A) is current."""
        for forward in (True, False):
            for mode in (AsOfMode.RESEARCH, AsOfMode.OPERATIONAL_REPLAY):
                with self.subTest(forward=forward, mode=mode):
                    repo = self._build(forward=forward)
                    as_of = utc(2026, 12, 1)  # after the correction is knowable in both dimensions
                    result = (
                        repo.research_as_of("SEC-A", as_of)
                        if mode is AsOfMode.RESEARCH
                        else repo.operational_replay_as_of("SEC-A", as_of)
                    )
                    self.assertEqual(
                        result, (), "Security A's action was corrected away; it must not resurface"
                    )

    def test_querying_c_before_the_correction_is_knowable_sees_nothing(self) -> None:
        for forward in (True, False):
            for mode in (AsOfMode.RESEARCH, AsOfMode.OPERATIONAL_REPLAY):
                with self.subTest(forward=forward, mode=mode):
                    repo = self._build(forward=forward)
                    as_of = utc(2026, 1, 10)
                    result = (
                        repo.research_as_of("SEC-C", as_of)
                        if mode is AsOfMode.RESEARCH
                        else repo.operational_replay_as_of("SEC-C", as_of)
                    )
                    self.assertEqual(result, ())

    def test_querying_c_after_the_correction_sees_it(self) -> None:
        for forward in (True, False):
            for mode in (AsOfMode.RESEARCH, AsOfMode.OPERATIONAL_REPLAY):
                with self.subTest(forward=forward, mode=mode):
                    repo = self._build(forward=forward)
                    as_of = utc(2026, 12, 1)
                    result = (
                        repo.research_as_of("SEC-C", as_of)
                        if mode is AsOfMode.RESEARCH
                        else repo.operational_replay_as_of("SEC-C", as_of)
                    )
                    self.assertEqual(len(result), 1)
                    self.assertEqual(result[0].description, "corrected filing")

    def test_modes_genuinely_diverge_between_the_two_knowability_dates(self) -> None:
        """Confirms the test setup actually exercises both timestamp
        dimensions distinctly: as of a date after publicly_available_at
        but before recorded_at, RESEARCH sees the correction while
        OPERATIONAL_REPLAY does not."""
        repo = self._build(forward=True)
        as_of = utc(2026, 6, 5)  # after correction's publicly_available_at (6/1), before its recorded_at (6/10)
        research_result = repo.research_as_of("SEC-C", as_of)
        operational_result = repo.operational_replay_as_of("SEC-C", as_of)
        self.assertEqual(len(research_result), 1)
        self.assertEqual(operational_result, ())

    def test_unrelated_security_query_is_unaffected(self) -> None:
        repo = self._build(forward=True)
        repo.add(
            _action(
                "ACT-UNRELATED", "SEC-B", description="unrelated",
                effective_at=utc(2020, 1, 1),
                publicly_available_at=utc(2020, 1, 1), recorded_at=utc(2020, 1, 1),
            )
        )
        result = repo.research_as_of("SEC-B", utc(2026, 12, 1))
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].description, "unrelated")


class GenuineAmbiguityWithinResolvedLineageStillRaisesTests(unittest.TestCase):
    def test_a_tied_second_correction_still_raises_for_the_currently_requested_participant(self) -> None:
        for forward in (True, False):
            for mode in (AsOfMode.RESEARCH, AsOfMode.OPERATIONAL_REPLAY):
                with self.subTest(forward=forward, mode=mode):
                    repo = InMemoryCorporateActionRepository()
                    original = _action(
                        "ACT-1", "SEC-A", description="original",
                        effective_at=utc(2026, 1, 1),
                        publicly_available_at=utc(2026, 1, 1), recorded_at=utc(2026, 1, 1),
                    )
                    same_time = utc(2026, 6, 1)
                    correction_1 = _action(
                        "ACT-1", "SEC-A", description="correction 1",
                        effective_at=utc(2026, 1, 1),
                        publicly_available_at=same_time, recorded_at=same_time,
                    )
                    correction_2 = _action(
                        "ACT-1", "SEC-A", description="correction 2 (conflicting)",
                        effective_at=utc(2026, 1, 1),
                        publicly_available_at=same_time, recorded_at=same_time,
                    )
                    records = [original, correction_1, correction_2]
                    if not forward:
                        records = list(reversed(records))
                    for record in records:
                        repo.add(record)

                    as_of = utc(2026, 12, 1)  # both corrections are the currently-applicable, tied lineage
                    with self.assertRaises(AmbiguousRevisionError):
                        if mode is AsOfMode.RESEARCH:
                            repo.research_as_of("SEC-A", as_of)
                        else:
                            repo.operational_replay_as_of("SEC-A", as_of)

                    # But BEFORE the tied corrections are knowable, the
                    # original resolves cleanly:
                    early = utc(2026, 2, 1)
                    result = (
                        repo.research_as_of("SEC-A", early)
                        if mode is AsOfMode.RESEARCH
                        else repo.operational_replay_as_of("SEC-A", early)
                    )
                    self.assertEqual(len(result), 1)
                    self.assertEqual(result[0].description, "original")


if __name__ == "__main__":
    unittest.main()
