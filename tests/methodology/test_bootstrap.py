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


BOOTSTRAP_TIME = utc(2026, 10, 9, 10, 0, 0)  # an arbitrary, deterministic "actual insertion time", after every adoption


class BootstrapHistoricalContentsTests(unittest.TestCase):
    def test_bootstrap_produces_exactly_the_v2_1_v2_2_v2_4_v2_5_lineage(self) -> None:
        repo = InMemoryMethodologyVersionRepository()
        bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)
        self.assertEqual(
            [v.methodology_version for v in repo.all_versions()],
            ["methodology_v2.1", "methodology_v2.2", "methodology_v2.4", "methodology_v2.5"],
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

    def test_v2_5_chains_to_v2_4(self) -> None:
        repo = InMemoryMethodologyVersionRepository()
        bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)
        self.assertEqual(repo.get("methodology_v2.5").previous_version, "methodology_v2.4")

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

    def test_v2_5_effective_date_matches_authoritative_rfc_approval_date(self) -> None:
        # docs/METHOD_CHANGE_RFC_QUALITY_FIRST_CAPITAL_ALLOCATION.md: "APPROVED WITH
        # AMENDMENTS by the owner, 2026-10-08" -- the approval date, as for every
        # earlier row, not the date ENGINE_SPEC.md §83 is merged.
        version = self.repo.get("methodology_v2.5")
        self.assertEqual(version.effective_at, utc(2026, 10, 8))
        self.assertEqual(version.effective_at_precision, EffectiveAtPrecision.DATE_ONLY)

    def test_every_effective_at_value_is_normalized_to_midnight_utc(self) -> None:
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
        later_time = utc(2026, 11, 1)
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

    def test_v2_5_adoption_rfc_ref(self) -> None:
        self.assertEqual(
            self.repo.get("methodology_v2.5").adoption_rfc_ref,
            "docs/METHOD_CHANGE_RFC_QUALITY_FIRST_CAPITAL_ALLOCATION.md",
        )


class BootstrapIdempotencyTests(unittest.TestCase):
    def test_empty_bootstrap_inserts_all_four(self) -> None:
        repo = InMemoryMethodologyVersionRepository()
        result = bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)
        self.assertEqual(
            [v.methodology_version for v in result],
            ["methodology_v2.1", "methodology_v2.2", "methodology_v2.4", "methodology_v2.5"],
        )

    def test_repeated_bootstrap_against_matching_history_is_a_no_op(self) -> None:
        repo = InMemoryMethodologyVersionRepository()
        first = bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)
        second = bootstrap_methodology_versions(repo, recorded_at=utc(2026, 12, 1))
        self.assertEqual(first, second)
        self.assertEqual(len(repo.all_versions()), 4)

    def test_repeated_bootstrap_preserves_original_recorded_at(self) -> None:
        repo = InMemoryMethodologyVersionRepository()
        bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)
        # A later call, with a different recorded_at, must not rewrite
        # the original rows' own recorded_at.
        bootstrap_methodology_versions(repo, recorded_at=utc(2026, 12, 1))
        for version in repo.all_versions():
            self.assertEqual(version.recorded_at, BOOTSTRAP_TIME)

    def test_repeated_bootstrap_does_not_duplicate_rows(self) -> None:
        repo = InMemoryMethodologyVersionRepository()
        bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)
        bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)
        bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)
        self.assertEqual(len(repo.all_versions()), 4)

    def test_valid_v2_1_prefix_is_completed_correctly(self) -> None:
        repo = InMemoryMethodologyVersionRepository()
        original_v2_1 = MethodologyVersion(
            methodology_version="methodology_v2.1",
            previous_version=None,
            effective_at=utc(2026, 9, 17),
            effective_at_precision=EffectiveAtPrecision.DATE_ONLY,
            adoption_rfc_ref="docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY.md",
            recorded_at=utc(2026, 9, 18),  # a distinct, earlier "original" bootstrap time
        )
        repo.add(original_v2_1)

        result = bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)

        self.assertEqual(
            [v.methodology_version for v in result],
            ["methodology_v2.1", "methodology_v2.2", "methodology_v2.4", "methodology_v2.5"],
        )
        # The pre-existing v2.1 row is untouched -- same object, same
        # original recorded_at -- never re-added or rewritten.
        self.assertIs(repo.get("methodology_v2.1"), original_v2_1)
        self.assertEqual(repo.get("methodology_v2.1").recorded_at, utc(2026, 9, 18))
        # Only the newly inserted rows use this call's recorded_at.
        self.assertEqual(repo.get("methodology_v2.2").recorded_at, BOOTSTRAP_TIME)
        self.assertEqual(repo.get("methodology_v2.4").recorded_at, BOOTSTRAP_TIME)
        self.assertEqual(repo.get("methodology_v2.5").recorded_at, BOOTSTRAP_TIME)
        self.assertIsNone(repo.get("methodology_v2.3"))

    def test_the_pre_v2_5_three_record_lineage_is_completed_with_v2_5_only(self) -> None:
        # The upgrade path: a repository bootstrapped before v2.5 was adopted holds
        # exactly v2.1 -> v2.2 -> v2.4. Only v2.5 is appended, with this call's
        # recorded_at; the three existing rows are never re-added or rewritten.
        repo = InMemoryMethodologyVersionRepository()
        earlier = utc(2026, 9, 24, 10, 0, 0)
        for version, previous, effective, rfc in (
            ("methodology_v2.1", None, utc(2026, 9, 17), "docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY.md"),
            ("methodology_v2.2", "methodology_v2.1", utc(2026, 9, 17), "docs/METHOD_CHANGE_RFC_V2.2_ADVERSARIAL_DESIGN.md"),
            ("methodology_v2.4", "methodology_v2.2", utc(2026, 9, 23),
             "docs/METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md"),
        ):
            repo.add(MethodologyVersion(
                methodology_version=version, previous_version=previous, effective_at=effective,
                effective_at_precision=EffectiveAtPrecision.DATE_ONLY, adoption_rfc_ref=rfc, recorded_at=earlier,
            ))
        original_v2_4 = repo.get("methodology_v2.4")

        result = bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)

        self.assertEqual([v.methodology_version for v in result],
                         ["methodology_v2.1", "methodology_v2.2", "methodology_v2.4", "methodology_v2.5"])
        self.assertIs(repo.get("methodology_v2.4"), original_v2_4)
        for version in ("methodology_v2.1", "methodology_v2.2", "methodology_v2.4"):
            self.assertEqual(repo.get(version).recorded_at, earlier)
        self.assertEqual(repo.get("methodology_v2.5").recorded_at, BOOTSTRAP_TIME)

    def test_bootstrap_recorded_at_earlier_than_existing_tail_is_rejected_with_zero_writes(self) -> None:
        # The exact scenario: existing v2.1.recorded_at = T1; bootstrap
        # called with recorded_at = T0 < T1. The newly appended v2.2
        # would otherwise have an earlier recorded_at than the record it
        # succeeds -- rejected by InMemoryMethodologyVersionRepository's
        # own recorded_at-monotonicity invariant, propagated unmodified
        # through bootstrap_methodology_versions.
        repo = InMemoryMethodologyVersionRepository()
        t1 = utc(2026, 9, 20)
        t0 = utc(2026, 9, 19)  # earlier than t1
        original_v2_1 = MethodologyVersion(
            methodology_version="methodology_v2.1",
            previous_version=None,
            effective_at=utc(2026, 9, 17),
            effective_at_precision=EffectiveAtPrecision.DATE_ONLY,
            adoption_rfc_ref="docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY.md",
            recorded_at=t1,
        )
        repo.add(original_v2_1)

        with self.assertRaises(ValueError):
            bootstrap_methodology_versions(repo, recorded_at=t0)

        # Zero writes: v2.1 is untouched, and no partial v2.2/v2.4 leaked in.
        self.assertEqual(len(repo.all_versions()), 1)
        self.assertIs(repo.get("methodology_v2.1"), original_v2_1)
        self.assertEqual(repo.get("methodology_v2.1").recorded_at, t1)
        self.assertIsNone(repo.get("methodology_v2.2"))

    def test_valid_v2_1_v2_2_prefix_is_completed_correctly(self) -> None:
        repo = InMemoryMethodologyVersionRepository()
        repo.add(
            MethodologyVersion(
                methodology_version="methodology_v2.1",
                previous_version=None,
                effective_at=utc(2026, 9, 17),
                effective_at_precision=EffectiveAtPrecision.DATE_ONLY,
                adoption_rfc_ref="docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY.md",
                recorded_at=utc(2026, 9, 18),
            )
        )
        original_v2_2 = MethodologyVersion(
            methodology_version="methodology_v2.2",
            previous_version="methodology_v2.1",
            effective_at=utc(2026, 9, 17),
            effective_at_precision=EffectiveAtPrecision.DATE_ONLY,
            adoption_rfc_ref="docs/METHOD_CHANGE_RFC_V2.2_ADVERSARIAL_DESIGN.md",
            recorded_at=utc(2026, 9, 19),
        )
        repo.add(original_v2_2)

        result = bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)

        self.assertEqual(
            [v.methodology_version for v in result],
            ["methodology_v2.1", "methodology_v2.2", "methodology_v2.4", "methodology_v2.5"],
        )
        self.assertIs(repo.get("methodology_v2.2"), original_v2_2)
        self.assertEqual(repo.get("methodology_v2.2").recorded_at, utc(2026, 9, 19))
        self.assertEqual(repo.get("methodology_v2.4").recorded_at, BOOTSTRAP_TIME)
        self.assertEqual(repo.get("methodology_v2.5").recorded_at, BOOTSTRAP_TIME)
        self.assertIsNone(repo.get("methodology_v2.3"))

    def test_conflicting_unrelated_history_fails_without_mutation(self) -> None:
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
        # No mutation: still just the one, unmodified, pre-existing row.
        self.assertEqual(len(repo.all_versions()), 1)
        self.assertEqual(repo.all_versions()[0].methodology_version, "some-other-methodology")

    def test_conflicting_field_value_on_an_otherwise_matching_row_fails_without_mutation(self) -> None:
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
        # No mutation and no partial insertion of v2.2/v2.4 despite the conflict.
        self.assertEqual(len(repo.all_versions()), 1)
        self.assertEqual(repo.get("methodology_v2.1").adoption_rfc_ref, "docs/WRONG_RFC_REFERENCE.md")
        self.assertIsNone(repo.get("methodology_v2.2"))

    def test_unexpected_record_at_a_non_root_position_fails_without_mutation(self) -> None:
        # v2.1 is correct; the chain's second record is NOT the expected
        # methodology_v2.2 at all -- an unexpected adopted methodology
        # record occupies that position in the lineage. (Slice A's own
        # tail-only-extension invariant makes a wrong *previous_version*
        # at this position structurally impossible to construct via the
        # ordinary add() API -- this test covers the constructible
        # sibling case: the right chain position, wrong identity.)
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
        repo.add(
            MethodologyVersion(
                methodology_version="methodology_v2.1.5",
                previous_version="methodology_v2.1",
                effective_at=utc(2026, 9, 17),
                effective_at_precision=EffectiveAtPrecision.DATE_ONLY,
                adoption_rfc_ref="docs/SOME_UNEXPECTED_RFC.md",
                recorded_at=BOOTSTRAP_TIME,
            )
        )
        with self.assertRaises(ValueError):
            bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)
        self.assertEqual(len(repo.all_versions()), 2)
        self.assertIsNone(repo.get("methodology_v2.2"))
        self.assertIsNone(repo.get("methodology_v2.4"))

    def test_lineage_longer_than_expected_fails_without_mutation(self) -> None:
        repo = InMemoryMethodologyVersionRepository()
        bootstrap_methodology_versions(repo, recorded_at=BOOTSTRAP_TIME)
        repo.add(
            MethodologyVersion(
                methodology_version="methodology_v2.6",  # a hypothetical, never-adopted future version
                previous_version="methodology_v2.5",
                effective_at=utc(2027, 1, 1),
                effective_at_precision=EffectiveAtPrecision.DATE_ONLY,
                adoption_rfc_ref="docs/SOME_FUTURE_RFC.md",
                recorded_at=BOOTSTRAP_TIME,
            )
        )
        with self.assertRaises(ValueError):
            bootstrap_methodology_versions(repo, recorded_at=utc(2027, 2, 1))
        self.assertEqual(len(repo.all_versions()), 5)


if __name__ == "__main__":
    unittest.main()
