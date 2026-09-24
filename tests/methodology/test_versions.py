"""Tests for `MethodologyVersion`/its repository (Slice A only), per
docs/METHODOLOGY_VERSIONS_DESIGN.md. No bootstrap of the real historical
rows (`methodology_v2.1`/`v2.2`/`v2.4`) here -- that is Slice B. No
`active()`/`active_as_of()` -- see the module docstrings for why those
are genuinely deferred.

`methodology_version` is treated throughout these tests as an OPAQUE
identity string. Most tests deliberately use generic labels (`M-A`,
`M-B`, ...) to prove nothing in the production code special-cases any
real version name; one test explicitly uses the real
`methodology_v2.1`/`v2.2`/`v2.4` labels (skipping `v2.3`) to demonstrate
that specific, real-world scenario is valid under this design.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.methodology import (
    EffectiveAtPrecision,
    InMemoryMethodologyVersionRepository,
    MethodologyVersion,
)


def utc(year: int, month: int, day: int, hour: int = 0, minute: int = 0, second: int = 0) -> dt.datetime:
    return dt.datetime(year, month, day, hour, minute, second, tzinfo=dt.timezone.utc)


def _kwargs(**overrides) -> dict:
    defaults = dict(
        methodology_version="M-A",
        previous_version=None,
        effective_at=utc(2026, 1, 1),
        effective_at_precision=EffectiveAtPrecision.DATE_ONLY,
        adoption_rfc_ref="docs/METHOD_CHANGE_RFC_EXAMPLE.md",
        recorded_at=utc(2026, 1, 1),
    )
    defaults.update(overrides)
    return defaults


def _new_repo() -> InMemoryMethodologyVersionRepository:
    return InMemoryMethodologyVersionRepository()


def _make_version(repo: InMemoryMethodologyVersionRepository, **overrides) -> MethodologyVersion:
    version = MethodologyVersion(**_kwargs(**overrides))
    repo.add(version)
    return version


class MethodologyVersionConstructionTests(unittest.TestCase):
    def test_valid_root_is_accepted(self) -> None:
        version = MethodologyVersion(**_kwargs(previous_version=None))
        self.assertIsNone(version.previous_version)

    def test_valid_non_root_is_accepted(self) -> None:
        version = MethodologyVersion(**_kwargs(methodology_version="M-B", previous_version="M-A"))
        self.assertEqual(version.previous_version, "M-A")

    def test_blank_methodology_version_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            MethodologyVersion(**_kwargs(methodology_version="   "))

    def test_blank_previous_version_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            MethodologyVersion(**_kwargs(previous_version="   "))

    def test_blank_adoption_rfc_ref_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            MethodologyVersion(**_kwargs(adoption_rfc_ref=""))

    def test_naive_recorded_at_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            MethodologyVersion(**_kwargs(recorded_at=dt.datetime(2026, 1, 1)))

    def test_exact_missing_effective_at_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            MethodologyVersion(**_kwargs(effective_at=None, effective_at_precision=EffectiveAtPrecision.EXACT))

    def test_exact_naive_effective_at_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            MethodologyVersion(
                **_kwargs(effective_at=dt.datetime(2026, 1, 1, 14, 30), effective_at_precision=EffectiveAtPrecision.EXACT)
            )

    def test_exact_with_arbitrary_time_of_day_is_accepted(self) -> None:
        # EXACT asserts the timestamp itself -- no midnight normalization applies.
        version = MethodologyVersion(
            **_kwargs(effective_at=utc(2026, 1, 1, 14, 30, 5), effective_at_precision=EffectiveAtPrecision.EXACT)
        )
        self.assertEqual(version.effective_at, utc(2026, 1, 1, 14, 30, 5))

    def test_date_only_missing_effective_at_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            MethodologyVersion(**_kwargs(effective_at=None, effective_at_precision=EffectiveAtPrecision.DATE_ONLY))

    def test_date_only_midnight_utc_is_accepted(self) -> None:
        version = MethodologyVersion(
            **_kwargs(effective_at=utc(2026, 9, 17), effective_at_precision=EffectiveAtPrecision.DATE_ONLY)
        )
        self.assertEqual(version.effective_at, utc(2026, 9, 17))

    def test_date_only_non_midnight_time_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            MethodologyVersion(
                **_kwargs(effective_at=utc(2026, 9, 17, 8, 0, 0), effective_at_precision=EffectiveAtPrecision.DATE_ONLY)
            )

    def test_date_only_non_utc_offset_is_rejected(self) -> None:
        non_utc_midnight = dt.datetime(2026, 9, 17, 0, 0, 0, tzinfo=dt.timezone(dt.timedelta(hours=5)))
        with self.assertRaises(ValueError):
            MethodologyVersion(
                **_kwargs(effective_at=non_utc_midnight, effective_at_precision=EffectiveAtPrecision.DATE_ONLY)
            )

    def test_unknown_with_none_effective_at_is_accepted(self) -> None:
        version = MethodologyVersion(
            **_kwargs(effective_at=None, effective_at_precision=EffectiveAtPrecision.UNKNOWN)
        )
        self.assertIsNone(version.effective_at)

    def test_unknown_with_non_none_effective_at_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            MethodologyVersion(
                **_kwargs(effective_at=utc(2026, 1, 1), effective_at_precision=EffectiveAtPrecision.UNKNOWN)
            )

    def test_invalid_precision_type_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            MethodologyVersion(**_kwargs(effective_at_precision="EXACT"))  # type: ignore[arg-type]


class MethodologyVersionRepositoryHappyPathTests(unittest.TestCase):
    def test_root_persists_and_is_retrievable(self) -> None:
        repo = _new_repo()
        root = _make_version(repo, methodology_version="M-A", previous_version=None)
        self.assertIs(repo.get("M-A"), root)

    def test_get_returns_none_for_unknown_id(self) -> None:
        repo = _new_repo()
        self.assertIsNone(repo.get("DOES-NOT-EXIST"))

    def test_later_lineage_add_is_retrievable(self) -> None:
        repo = _new_repo()
        _make_version(repo, methodology_version="M-A", previous_version=None)
        child = _make_version(repo, methodology_version="M-B", previous_version="M-A")
        self.assertIs(repo.get("M-B"), child)

    def test_all_versions_returns_empty_tuple_when_none_stored(self) -> None:
        repo = _new_repo()
        self.assertEqual(repo.all_versions(), ())

    def test_all_versions_returns_lineage_order(self) -> None:
        repo = _new_repo()
        a = _make_version(repo, methodology_version="M-A", previous_version=None)
        b = _make_version(repo, methodology_version="M-B", previous_version="M-A")
        c = _make_version(repo, methodology_version="M-C", previous_version="M-B")
        self.assertEqual(repo.all_versions(), (a, b, c))

    def test_normal_tail_extension_is_accepted(self) -> None:
        repo = _new_repo()
        _make_version(repo, methodology_version="M-A", previous_version=None)
        _make_version(repo, methodology_version="M-B", previous_version="M-A")
        c = _make_version(repo, methodology_version="M-C", previous_version="M-B")
        self.assertEqual(repo.get("M-C"), c)

    def test_version_label_gaps_are_accepted(self) -> None:
        # Labels are opaque -- a "skipped" label in between two adopted
        # versions is not a chain gap at all, since the chain never
        # references it in the first place.
        repo = _new_repo()
        _make_version(repo, methodology_version="M-1", previous_version=None)
        _make_version(repo, methodology_version="M-2", previous_version="M-1")
        # "M-3" is never recorded, exactly like methodology_v2.3.
        m4 = _make_version(repo, methodology_version="M-4", previous_version="M-2")
        self.assertEqual([v.methodology_version for v in repo.all_versions()], ["M-1", "M-2", "M-4"])
        self.assertIsNone(repo.get("M-3"))
        self.assertIs(repo.get("M-4"), m4)

    def test_v2_1_v2_2_v2_4_scenario_is_valid_despite_skipped_v2_3(self) -> None:
        # The real intended Slice B history, per docs/METHODOLOGY_VERSIONS_DESIGN.md
        # §8. Used here as TEST DATA only -- no production code branches on
        # these specific strings.
        repo = _new_repo()
        _make_version(
            repo, methodology_version="methodology_v2.1", previous_version=None,
            adoption_rfc_ref="docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY.md",
        )
        _make_version(
            repo, methodology_version="methodology_v2.2", previous_version="methodology_v2.1",
            adoption_rfc_ref="docs/METHOD_CHANGE_RFC_V2.2_ADVERSARIAL_DESIGN.md",
        )
        _make_version(
            repo, methodology_version="methodology_v2.4", previous_version="methodology_v2.2",
            adoption_rfc_ref="docs/METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md",
        )
        self.assertEqual(
            [v.methodology_version for v in repo.all_versions()],
            ["methodology_v2.1", "methodology_v2.2", "methodology_v2.4"],
        )
        self.assertIsNone(repo.get("methodology_v2.3"))


class MethodologyVersionRepositoryReferentialIntegrityTests(unittest.TestCase):
    def test_duplicate_methodology_version_is_rejected(self) -> None:
        repo = _new_repo()
        _make_version(repo, methodology_version="M-A", previous_version=None)
        with self.assertRaises(ValueError):
            _make_version(repo, methodology_version="M-A", previous_version=None)

    def test_second_root_is_rejected(self) -> None:
        repo = _new_repo()
        _make_version(repo, methodology_version="M-A", previous_version=None)
        with self.assertRaises(ValueError):
            _make_version(repo, methodology_version="M-B", previous_version=None)

    def test_missing_predecessor_is_rejected(self) -> None:
        repo = _new_repo()
        with self.assertRaises(ValueError):
            _make_version(repo, methodology_version="M-B", previous_version="DOES-NOT-EXIST")

    def test_branch_from_non_tail_predecessor_is_rejected(self) -> None:
        repo = _new_repo()
        _make_version(repo, methodology_version="M-A", previous_version=None)
        _make_version(repo, methodology_version="M-B", previous_version="M-A")  # tail is now M-B
        with self.assertRaises(ValueError):
            _make_version(repo, methodology_version="M-C", previous_version="M-A")  # branch from A, not the tail

    def test_self_reference_is_rejected_as_a_missing_predecessor(self) -> None:
        # Demonstrates cycles are structurally impossible, not merely
        # undetected: a record can never reference itself as its own
        # predecessor, because it does not exist in the repository yet
        # at the moment its own predecessor reference is checked.
        repo = _new_repo()
        with self.assertRaises(ValueError):
            _make_version(repo, methodology_version="M-A", previous_version="M-A")


class MethodologyVersionRepositoryRecordedAtOrderingTests(unittest.TestCase):
    """A non-root record's own recorded_at must not precede its
    predecessor's recorded_at: this engine cannot have recorded a later
    methodology version in the lineage before it recorded the version
    that version succeeds. Independent of, and in addition to, the
    effective_at/recorded_at freedom already covered by
    MethodologyVersionTemporalSemanticsTests, which is about a single
    record's own two timestamps, not two chained records' recorded_at
    values compared against each other."""

    def test_earlier_recorded_at_than_predecessor_is_rejected_with_zero_writes(self) -> None:
        repo = _new_repo()
        _make_version(repo, methodology_version="M-A", previous_version=None, recorded_at=utc(2026, 6, 1))
        with self.assertRaises(ValueError):
            _make_version(
                repo, methodology_version="M-B", previous_version="M-A", recorded_at=utc(2026, 1, 1),
            )
        self.assertIsNone(repo.get("M-B"))
        self.assertEqual([v.methodology_version for v in repo.all_versions()], ["M-A"])

    def test_equal_recorded_at_to_predecessor_is_accepted(self) -> None:
        # Equality is valid: a single bootstrap call inserting multiple
        # missing rows in one pass legitimately gives them all the same
        # recorded_at (docs/METHODOLOGY_VERSIONS_SLICE_B_CHECKPOINT.md).
        repo = _new_repo()
        same_time = utc(2026, 6, 1)
        _make_version(repo, methodology_version="M-A", previous_version=None, recorded_at=same_time)
        child = _make_version(repo, methodology_version="M-B", previous_version="M-A", recorded_at=same_time)
        self.assertEqual(child.recorded_at, same_time)

    def test_later_recorded_at_than_predecessor_is_accepted(self) -> None:
        repo = _new_repo()
        _make_version(repo, methodology_version="M-A", previous_version=None, recorded_at=utc(2026, 1, 1))
        child = _make_version(
            repo, methodology_version="M-B", previous_version="M-A", recorded_at=utc(2026, 6, 1),
        )
        self.assertEqual(child.recorded_at, utc(2026, 6, 1))


class MethodologyVersionTemporalSemanticsTests(unittest.TestCase):
    """effective_at is never consulted for succession -- only the
    previous_version chain is. These tests deliberately construct
    effective_at values that would give the WRONG answer if anything
    ever compared them, to prove nothing does."""

    def test_recorded_at_may_be_later_than_effective_at_backfill(self) -> None:
        repo = _new_repo()
        version = _make_version(
            repo, methodology_version="M-A", previous_version=None,
            effective_at=utc(2020, 1, 1), recorded_at=utc(2026, 1, 1),
        )
        self.assertEqual(version.effective_at, utc(2020, 1, 1))
        self.assertEqual(version.recorded_at, utc(2026, 1, 1))

    def test_recorded_at_may_be_earlier_than_effective_at_proactive_recording(self) -> None:
        repo = _new_repo()
        version = _make_version(
            repo, methodology_version="M-A", previous_version=None,
            effective_at=utc(2027, 1, 1), recorded_at=utc(2026, 1, 1),
        )
        self.assertEqual(version.effective_at, utc(2027, 1, 1))
        self.assertEqual(version.recorded_at, utc(2026, 1, 1))

    def test_same_date_only_effective_at_across_parent_and_child_is_accepted(self) -> None:
        # Mirrors the real methodology_v2.1/v2.2 same-calendar-date history:
        # the chain -- not effective_at comparison -- decides succession,
        # so an identical DATE_ONLY effective_at on both sides is not a tie.
        repo = _new_repo()
        same_day = utc(2026, 9, 17)
        _make_version(repo, methodology_version="M-A", previous_version=None, effective_at=same_day)
        child = _make_version(repo, methodology_version="M-B", previous_version="M-A", effective_at=same_day)
        self.assertEqual(repo.all_versions(), (repo.get("M-A"), child))

    def test_child_effective_at_may_precede_parent_effective_at(self) -> None:
        # No code derives lineage from effective_at: even a child whose
        # own effective_at is chronologically BEFORE its parent's is
        # accepted, because the repository never compares them at all.
        repo = _new_repo()
        _make_version(repo, methodology_version="M-A", previous_version=None, effective_at=utc(2026, 6, 1))
        child = _make_version(
            repo, methodology_version="M-B", previous_version="M-A", effective_at=utc(2020, 1, 1),
        )
        self.assertEqual(repo.all_versions(), (repo.get("M-A"), child))


class MethodologyVersionRepositoryTamperingTests(unittest.TestCase):
    def _real_root(self, repo: InMemoryMethodologyVersionRepository) -> MethodologyVersion:
        return MethodologyVersion(**_kwargs(methodology_version="M-A", previous_version=None))

    def _real_child(self, repo: InMemoryMethodologyVersionRepository) -> MethodologyVersion:
        _make_version(repo, methodology_version="M-A", previous_version=None)
        return MethodologyVersion(**_kwargs(methodology_version="M-B", previous_version="M-A"))

    def test_repository_rejects_methodology_version_tampered_to_blank(self) -> None:
        repo = _new_repo()
        version = self._real_root(repo)
        object.__setattr__(version, "methodology_version", "   ")
        with self.assertRaises(ValueError):
            repo.add(version)

    def test_repository_rejects_previous_version_tampered_to_blank(self) -> None:
        repo = _new_repo()
        version = self._real_child(repo)
        object.__setattr__(version, "previous_version", "   ")
        with self.assertRaises(ValueError):
            repo.add(version)

    def test_repository_rejects_adoption_rfc_ref_tampered_to_blank(self) -> None:
        repo = _new_repo()
        version = self._real_root(repo)
        object.__setattr__(version, "adoption_rfc_ref", "")
        with self.assertRaises(ValueError):
            repo.add(version)

    def test_repository_rejects_recorded_at_tampered_to_naive(self) -> None:
        repo = _new_repo()
        version = self._real_root(repo)
        object.__setattr__(version, "recorded_at", dt.datetime(2026, 1, 1))
        with self.assertRaises(ValueError):
            repo.add(version)

    def test_repository_rejects_precision_tampered_to_inconsistent_with_effective_at(self) -> None:
        repo = _new_repo()
        version = self._real_root(repo)  # DATE_ONLY with a real effective_at
        object.__setattr__(version, "effective_at_precision", EffectiveAtPrecision.UNKNOWN)
        with self.assertRaises(ValueError):
            repo.add(version)

    def test_repository_rejects_effective_at_tampered_to_naive(self) -> None:
        repo = _new_repo()
        version = self._real_root(repo)
        object.__setattr__(version, "effective_at", dt.datetime(2026, 1, 1))
        with self.assertRaises(ValueError):
            repo.add(version)


if __name__ == "__main__":
    unittest.main()
