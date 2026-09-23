"""Tests for `bootstrap_methodology_versions` (Slice B), per
docs/METHODOLOGY_VERSIONS_SLICE_B_CHECKPOINT.md. Does not touch
`active()`/`active_as_of()`/`methodology_trials`/any correction
mechanism -- none exists.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.methodology import (
    EffectiveAtPrecision,
    InMemoryMethodologyVersionRepository,
    MethodologyVersion,
    bootstrap_methodology_versions,
)


def utc(year: int, month: int, day: int, hour: int = 0, minute: int = 0, second: int = 0) -> dt.datetime:
    return dt.datetime(year, month, day, hour, minute, second, tzinfo=dt.timezone.utc)


BOOTSTRAP_TIME = utc(2026, 9, 24, 10, 0, 0)  # an arbitrary, deterministic "actual insertion time"


class BootstrapHistoricalContentsTests(unittest.TestCase):
    def test_bootstrap_produces_exactly_the_v2_1_v2_2_v2_4_lineage(self) -> None:
        repo = InMemoryMethodologyVersionRepository()
        bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)
        self.assertEqual(
            [v.methodology_version for v in repo.all_versions()],
            ["methodology_v2.1", "methodology_v2.2", "methodology_v2.4"],
        )

    def test_v2_1_is_the_root(self) -> None:
        repo = InMemoryMethodologyVersionRepository()
        bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)
        self.assertIsNone(repo.get("methodology_v2.1").previous_version)

    def test_v2_2_chains_to_v2_1_and_v2_4_chains_to_v2_2(self) -> None:
        repo = InMemoryMethodologyVersionRepository()
        bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)
        self.assertEqual(repo.get("methodology_v2.2").previous_version, "methodology_v2.1")
        self.assertEqual(repo.get("methodology_v2.4").previous_version, "methodology_v2.2")

    def test_methodology_v2_3_does_not_exist(self) -> None:
        repo = InMemoryMethodologyVersionRepository()
        bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)
        self.assertIsNone(repo.get("methodology_v2.3"))
        self.assertNotIn(
            "methodology_v2.3", [v.methodology_version for v in repo.all_versions()],
        )


class BootstrapDatesAndPrecisionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = InMemoryMethodologyVersionRepository()
        bootstrap_methodology_versions(self.repo, recorded_at=BOOTSTRAP_TIME)

    def test_v2_1_effective_date_matches_authoritative_rfc_approval_date(self) -> None:
        # docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY.md: "Approved by the
        # user on 2026-09-17".
        version = self.repo.get("methodology_v2.1")
        self.assertEqual(version.effective_at, utc(2026, 9, 17))
        self.assertEqual(version.effective_at_precision, EffectiveAtPrecision.DATE_ONLY)

    def test_v2_2_effective_date_matches_authoritative_rfc_approval_date(self) -> None:
        # docs/METHOD_CHANGE_RFC_V2.2_ADVERSARIAL_DESIGN.md: "Approval date: 2026-09-17".
        version = self.repo.get("methodology_v2.2")
        self.assertEqual(version.effective_at, utc(2026, 9, 17))
        self.assertEqual(version.effective_at_precision, EffectiveAtPrecision.DATE_ONLY)

    def test_v2_4_effective_date_matches_authoritative_rfc_approval_date(self) -> None:
        # docs/METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md: "Approval date: 2026-09-23".
        version = self.repo.get("methodology_v2.4")
        self.assertEqual(version.effective_at, utc(2026, 9, 23))
        self.assertEqual(version.effective_at_precision, EffectiveAtPrecision.DATE_ONLY)

    def test_all_three_effective_at_values_are_normalized_to_midnight_utc(self) -> None:
        for version in self.repo.all_versions():
            self.assertEqual(version.effective_at.time(), dt.time(0, 0, 0))
            self.assertEqual(version.effective_at.utcoffset(), dt.timedelta(0))


class BootstrapRecordedAtTests(unittest.TestCase):
    def test_recorded_at_uses_the_supplied_bootstrap_timestamp(self) -> None:
        repo = InMemoryMethodologyVersionRepository()
        bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)
        for version in repo.all_versions():
            self.assertEqual(version.recorded_at, BOOTSTRAP_TIME)

    def test_recorded_at_is_never_the_historical_effective_date(self) -> None:
        repo = InMemoryMethodologyVersionRepository()
        bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)
        for version in repo.all_versions():
            self.assertNotEqual(version.recorded_at, version.effective_at)
            self.assertGreater(version.recorded_at, version.effective_at)

    def test_naive_recorded_at_is_rejected(self) -> None:
        repo = InMemoryMethodologyVersionRepository()
        with self.assertRaises(ValueError):
            bootstrap_methodology_versions(repo, recorded_at=dt.datetime(2026, 9, 24))

    def test_different_bootstrap_calls_may_use_different_recorded_at(self) -> None:
        # Demonstrates recorded_at genuinely reflects insertion time, not
        # a fixed constant baked into the bootstrap data itself.
        later_time = utc(2026, 10, 1)
        repo_a = InMemoryMethodologyVersionRepository()
        bootstrap_methodology_versions(repo_a, recorded_at=BOOTSTRAP_TIME)
        repo_b = InMemoryMethodologyVersionRepository()
        bootstrap_methodology_versions(repo_b, recorded_at=later_time)
        self.assertEqual(repo_a.get("methodology_v2.1").recorded_at, BOOTSTRAP_TIME)
        self.assertEqual(repo_b.get("methodology_v2.1").recorded_at, later_time)


class BootstrapRfcProvenanceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = InMemoryMethodologyVersionRepository()
        bootstrap_methodology_versions(self.repo, recorded_at=BOOTSTRAP_TIME)

    def test_v2_1_adoption_rfc_ref(self) -> None:
        self.assertEqual(
            self.repo.get("methodology_v2.1").adoption_rfc_ref,
            "docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY.md",
        )

    def test_v2_2_adoption_rfc_ref(self) -> None:
        self.assertEqual(
            self.repo.get("methodology_v2.2").adoption_rfc_ref,
            "docs/METHOD_CHANGE_RFC_V2.2_ADVERSARIAL_DESIGN.md",
        )

    def test_v2_4_adoption_rfc_ref(self) -> None:
        self.assertEqual(
            self.repo.get("methodology_v2.4").adoption_rfc_ref,
            "docs/METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md",
        )


class BootstrapIdempotencyTests(unittest.TestCase):
    def test_repeated_bootstrap_against_matching_history_is_a_no_op(self) -> None:
        repo = InMemoryMethodologyVersionRepository()
        first = bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)
        second = bootstrap_methodology_versions(repo, recorded_at=utc(2026, 12, 1))
        self.assertEqual(first, second)
        # The second call's recorded_at is NOT applied -- the original
        # bootstrap's recorded_at is preserved untouched.
        for version in repo.all_versions():
            self.assertEqual(version.recorded_at, BOOTSTRAP_TIME)
        self.assertEqual(len(repo.all_versions()), 3)

    def test_repeated_bootstrap_does_not_duplicate_rows(self) -> None:
        repo = InMemoryMethodologyVersionRepository()
        bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)
        bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)
        bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)
        self.assertEqual(len(repo.all_versions()), 3)

    def test_conflicting_partial_history_is_rejected_not_completed(self) -> None:
        # Only v2.1 exists (a partial, not-yet-complete bootstrap state).
        # This is deliberately NOT auto-completed -- see bootstrap.py's
        # own module docstring for why.
        repo = InMemoryMethodologyVersionRepository()
        repo.add(
            MethodologyVersion(
                methodology_version="methodology_v2.1",
                previous_version=None,
                effective_at=utc(2026, 9, 17),
                effective_at_precision=EffectiveAtPrecision.DATE_ONLY,
                adoption_rfc_ref="docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY.md",
                recorded_at=BOOTSTRAP_TIME,
            )
        )
        with self.assertRaises(ValueError):
            bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)
        # Still just the one, unmodified, pre-existing row.
        self.assertEqual(len(repo.all_versions()), 1)

    def test_conflicting_unrelated_history_is_rejected_not_rewritten(self) -> None:
        repo = InMemoryMethodologyVersionRepository()
        repo.add(
            MethodologyVersion(
                methodology_version="some-other-methodology",
                previous_version=None,
                effective_at=utc(2020, 1, 1),
                effective_at_precision=EffectiveAtPrecision.DATE_ONLY,
                adoption_rfc_ref="docs/SOME_OTHER_RFC.md",
                recorded_at=BOOTSTRAP_TIME,
            )
        )
        with self.assertRaises(ValueError):
            bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)
        self.assertEqual(len(repo.all_versions()), 1)
        self.assertEqual(repo.all_versions()[0].methodology_version, "some-other-methodology")

    def test_conflicting_field_value_on_an_otherwise_matching_row_is_rejected(self) -> None:
        # Same identity/chain shape, but a different adoption_rfc_ref --
        # a genuine factual conflict, not merely a different recorded_at.
        repo = InMemoryMethodologyVersionRepository()
        repo.add(
            MethodologyVersion(
                methodology_version="methodology_v2.1",
                previous_version=None,
                effective_at=utc(2026, 9, 17),
                effective_at_precision=EffectiveAtPrecision.DATE_ONLY,
                adoption_rfc_ref="docs/WRONG_RFC_REFERENCE.md",
                recorded_at=BOOTSTRAP_TIME,
            )
        )
        with self.assertRaises(ValueError):
            bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)


if __name__ == "__main__":
    unittest.main()
