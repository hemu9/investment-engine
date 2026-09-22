"""Tests for `PortfolioSnapshot`/`Position`/their repositories (Slice 1
only), per docs/ENGINE_SPEC.md §44 and
docs/PORTFOLIO_SNAPSHOT_CHECKPOINT.md. No `driver_clusters`,
`risk_state`, or any other risk-methodology field here -- see the
module docstrings for why those are genuinely deferred.

`Position` is an independently-identified, snapshot-scoped record
referencing its owning `PortfolioSnapshot` by id -- corrected from an
earlier revision of this slice, which made it an anonymous value
object nested inside `PortfolioSnapshot`. See
docs/PORTFOLIO_SNAPSHOT_CHECKPOINT.md for why that was wrong.
`position_id` never implies continuity across snapshots.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.portfolio import (
    InMemoryPortfolioSnapshotRepository,
    InMemoryPositionRepository,
    PortfolioSnapshot,
    Position,
)


def utc(year: int, month: int, day: int, hour: int = 0, minute: int = 0, second: int = 0) -> dt.datetime:
    return dt.datetime(year, month, day, hour, minute, second, tzinfo=dt.timezone.utc)


def _new_bundle():
    snapshots = InMemoryPortfolioSnapshotRepository()
    positions = InMemoryPositionRepository(portfolio_snapshots=snapshots)
    return {"portfolio_snapshots": snapshots, "positions": positions}


def _make_snapshot(bundle, portfolio_snapshot_id="PS-1", *, snapshot_date=dt.date(2025, 6, 1), as_of=None, **overrides):
    as_of = as_of or utc(snapshot_date.year, snapshot_date.month, snapshot_date.day)
    defaults = dict(
        portfolio_snapshot_id=portfolio_snapshot_id, run_id="r", methodology_version="methodology_v2.2",
        snapshot_date=snapshot_date, publicly_available_at=as_of, ingested_at=as_of, recorded_at=as_of,
    )
    defaults.update(overrides)
    snapshot = PortfolioSnapshot(**defaults)
    bundle["portfolio_snapshots"].add(snapshot)
    return snapshot


def _make_position(
    bundle, position_id, *, portfolio_snapshot_id="PS-1", company_id="COMPANY-1", security_id="SEC-1",
    quantity=100.0, portfolio_weight=None, ingested_at=None, recorded_at=None,
) -> Position:
    ingested_at = ingested_at or utc(2025, 6, 1)
    recorded_at = recorded_at or ingested_at
    position = Position(
        position_id=position_id, portfolio_snapshot_id=portfolio_snapshot_id,
        company_id=company_id, security_id=security_id, quantity=quantity, portfolio_weight=portfolio_weight,
        ingested_at=ingested_at, recorded_at=recorded_at,
    )
    bundle["positions"].add(position)
    return position


class PositionConstructionTests(unittest.TestCase):
    def _kwargs(self, **overrides) -> dict:
        defaults = dict(
            position_id="POS-1", portfolio_snapshot_id="PS-1",
            company_id="COMPANY-1", security_id="SEC-1", quantity=100.0, portfolio_weight=None,
            ingested_at=utc(2025, 6, 1), recorded_at=utc(2025, 6, 1),
        )
        defaults.update(overrides)
        return defaults

    def test_valid_minimal_position_is_accepted(self) -> None:
        position = Position(**self._kwargs())
        self.assertEqual(position.quantity, 100.0)
        self.assertIsNone(position.portfolio_weight)

    def test_naive_ingested_at_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            Position(**self._kwargs(ingested_at=dt.datetime(2025, 6, 1)))

    def test_naive_recorded_at_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            Position(**self._kwargs(recorded_at=dt.datetime(2025, 6, 1)))

    def test_recorded_at_before_ingested_at_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            Position(**self._kwargs(ingested_at=utc(2025, 6, 2), recorded_at=utc(2025, 6, 1)))

    def test_recorded_at_equal_to_ingested_at_is_accepted(self) -> None:
        position = Position(**self._kwargs(ingested_at=utc(2025, 6, 1), recorded_at=utc(2025, 6, 1)))
        self.assertEqual(position.recorded_at, position.ingested_at)

    def test_recorded_at_after_ingested_at_is_accepted(self) -> None:
        position = Position(**self._kwargs(ingested_at=utc(2025, 6, 1), recorded_at=utc(2025, 6, 5)))
        self.assertEqual(position.recorded_at, utc(2025, 6, 5))

    def test_blank_position_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            Position(**self._kwargs(position_id="  "))

    def test_blank_portfolio_snapshot_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            Position(**self._kwargs(portfolio_snapshot_id=""))

    def test_blank_company_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            Position(**self._kwargs(company_id="  "))

    def test_blank_security_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            Position(**self._kwargs(security_id=""))

    def test_zero_quantity_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            Position(**self._kwargs(quantity=0.0))

    def test_negative_quantity_is_rejected(self) -> None:
        # Short-enabled analysis is not implied by these fields
        # (docs/data_model.md §9.8) -- a negative quantity is rejected,
        # not interpreted as a short.
        with self.assertRaises(ValueError):
            Position(**self._kwargs(quantity=-10.0))

    def test_non_finite_quantity_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            Position(**self._kwargs(quantity=float("inf")))

    def test_directly_asserted_portfolio_weight_is_accepted(self) -> None:
        # Never computed by this module -- a caller-asserted fact only.
        position = Position(**self._kwargs(portfolio_weight=0.08))
        self.assertEqual(position.portfolio_weight, 0.08)

    def test_negative_portfolio_weight_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            Position(**self._kwargs(portfolio_weight=-0.01))

    def test_non_finite_portfolio_weight_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            Position(**self._kwargs(portfolio_weight=float("nan")))

    def test_portfolio_weight_greater_than_one_is_accepted(self) -> None:
        # No upper bound is asserted -- a leverage/normalization
        # convention is unspecified, so this module does not invent one.
        position = Position(**self._kwargs(portfolio_weight=1.25))
        self.assertEqual(position.portfolio_weight, 1.25)


class PortfolioSnapshotConstructionTests(unittest.TestCase):
    def _kwargs(self, **overrides) -> dict:
        defaults = dict(
            portfolio_snapshot_id="PS-1", run_id="r", methodology_version="methodology_v2.2",
            snapshot_date=dt.date(2025, 6, 1),
            publicly_available_at=utc(2025, 6, 1), ingested_at=utc(2025, 6, 1), recorded_at=utc(2025, 6, 1),
        )
        defaults.update(overrides)
        return defaults

    def test_valid_minimal_snapshot_is_accepted(self) -> None:
        snapshot = PortfolioSnapshot(**self._kwargs())
        self.assertEqual(snapshot.portfolio_snapshot_id, "PS-1")

    def test_blank_portfolio_snapshot_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            PortfolioSnapshot(**self._kwargs(portfolio_snapshot_id="   "))

    def test_naive_publicly_available_at_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            PortfolioSnapshot(**self._kwargs(publicly_available_at=dt.datetime(2025, 6, 1)))

    def test_naive_recorded_at_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            PortfolioSnapshot(**self._kwargs(recorded_at=dt.datetime(2025, 6, 1)))

    def test_ingested_after_recorded_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            PortfolioSnapshot(**self._kwargs(ingested_at=utc(2025, 6, 2), recorded_at=utc(2025, 6, 1)))


class PortfolioSnapshotRepositoryTests(unittest.TestCase):
    def test_snapshot_persists_and_is_retrievable(self) -> None:
        bundle = _new_bundle()
        snapshot = _make_snapshot(bundle, "PS-1")
        self.assertIs(bundle["portfolio_snapshots"].get("PS-1"), snapshot)

    def test_get_returns_none_for_unknown_id(self) -> None:
        bundle = _new_bundle()
        self.assertIsNone(bundle["portfolio_snapshots"].get("DOES-NOT-EXIST"))

    def test_duplicate_portfolio_snapshot_id_is_rejected(self) -> None:
        bundle = _new_bundle()
        _make_snapshot(bundle, "PS-1")
        with self.assertRaises(ValueError):
            _make_snapshot(bundle, "PS-1")

    def test_all_snapshots_returns_empty_tuple_when_none_stored(self) -> None:
        bundle = _new_bundle()
        self.assertEqual(bundle["portfolio_snapshots"].all_snapshots(), ())

    def test_all_snapshots_returns_every_snapshot_sorted_by_date(self) -> None:
        bundle = _new_bundle()
        _make_snapshot(bundle, "PS-LATER", snapshot_date=dt.date(2025, 7, 1))
        _make_snapshot(bundle, "PS-EARLIER", snapshot_date=dt.date(2025, 6, 1))

        self.assertEqual(
            [s.portfolio_snapshot_id for s in bundle["portfolio_snapshots"].all_snapshots()],
            ["PS-EARLIER", "PS-LATER"],
        )

    def test_repository_rejects_portfolio_snapshot_id_tampered_to_blank(self) -> None:
        bundle = _new_bundle()
        snapshot = PortfolioSnapshot(
            portfolio_snapshot_id="PS-1", run_id="r", methodology_version="methodology_v2.2",
            snapshot_date=dt.date(2025, 6, 1),
            publicly_available_at=utc(2025, 6, 1), ingested_at=utc(2025, 6, 1), recorded_at=utc(2025, 6, 1),
        )
        object.__setattr__(snapshot, "portfolio_snapshot_id", "   ")
        with self.assertRaises(ValueError):
            bundle["portfolio_snapshots"].add(snapshot)


class PositionRepositoryHappyPathTests(unittest.TestCase):
    def test_position_persists_and_is_retrievable_by_position_id(self) -> None:
        bundle = _new_bundle()
        _make_snapshot(bundle, "PS-1")
        position = _make_position(bundle, "POS-1", portfolio_snapshot_id="PS-1")
        self.assertIs(bundle["positions"].get("POS-1"), position)

    def test_get_returns_none_for_unknown_position_id(self) -> None:
        bundle = _new_bundle()
        self.assertIsNone(bundle["positions"].get("DOES-NOT-EXIST"))

    def test_multiple_positions_can_belong_to_one_snapshot(self) -> None:
        bundle = _new_bundle()
        _make_snapshot(bundle, "PS-1")
        p1 = _make_position(bundle, "POS-1", portfolio_snapshot_id="PS-1", company_id="COMPANY-1", security_id="SEC-1")
        p2 = _make_position(bundle, "POS-2", portfolio_snapshot_id="PS-1", company_id="COMPANY-2", security_id="SEC-2")

        for_snapshot = bundle["positions"].for_snapshot("PS-1")
        self.assertEqual(set(for_snapshot), {p1, p2})
        self.assertEqual(len(for_snapshot), 2)

    def test_for_snapshot_returns_empty_tuple_when_none_recorded(self) -> None:
        # An empty portfolio (no positions recorded for a snapshot) is
        # a legitimate, representable state.
        bundle = _new_bundle()
        _make_snapshot(bundle, "PS-1")
        self.assertEqual(bundle["positions"].for_snapshot("PS-1"), ())

    def test_same_company_security_in_two_different_snapshots_is_allowed(self) -> None:
        # position_id carries no cross-snapshot continuity meaning --
        # the same security recurring across snapshots is normal.
        bundle = _new_bundle()
        _make_snapshot(bundle, "PS-1", snapshot_date=dt.date(2025, 6, 1))
        _make_snapshot(bundle, "PS-2", snapshot_date=dt.date(2025, 7, 1))
        p1 = _make_position(bundle, "POS-1", portfolio_snapshot_id="PS-1", company_id="COMPANY-1", security_id="SEC-1")
        p2 = _make_position(
            bundle, "POS-2", portfolio_snapshot_id="PS-2", company_id="COMPANY-1", security_id="SEC-1",
            ingested_at=utc(2025, 7, 1), recorded_at=utc(2025, 7, 1),
        )

        self.assertNotEqual(p1.position_id, p2.position_id)
        self.assertEqual(bundle["positions"].for_snapshot("PS-1"), (p1,))
        self.assertEqual(bundle["positions"].for_snapshot("PS-2"), (p2,))

    def test_duplicate_position_id_is_rejected(self) -> None:
        bundle = _new_bundle()
        _make_snapshot(bundle, "PS-1")
        _make_position(bundle, "POS-1", portfolio_snapshot_id="PS-1", company_id="COMPANY-1", security_id="SEC-1")
        with self.assertRaises(ValueError):
            _make_position(bundle, "POS-1", portfolio_snapshot_id="PS-1", company_id="COMPANY-2", security_id="SEC-2")

    def test_duplicate_company_security_within_one_snapshot_is_rejected(self) -> None:
        bundle = _new_bundle()
        _make_snapshot(bundle, "PS-1")
        _make_position(bundle, "POS-1", portfolio_snapshot_id="PS-1", company_id="COMPANY-1", security_id="SEC-1")
        with self.assertRaises(ValueError):
            _make_position(bundle, "POS-2", portfolio_snapshot_id="PS-1", company_id="COMPANY-1", security_id="SEC-1")


class PositionReferentialIntegrityTests(unittest.TestCase):
    def test_missing_portfolio_snapshot_is_rejected(self) -> None:
        bundle = _new_bundle()
        with self.assertRaises(ValueError):
            _make_position(bundle, "POS-1", portfolio_snapshot_id="DOES-NOT-EXIST")


class PositionSystemTimeIntegrityTests(unittest.TestCase):
    """`Position.recorded_at`/`ingested_at` vs. its owning
    `PortfolioSnapshot`'s own `recorded_at` -- the operational-replay
    PIT correction. See snapshot.py's own module docstring."""

    def test_position_recorded_at_equal_to_snapshot_recorded_at_is_accepted(self) -> None:
        bundle = _new_bundle()
        _make_snapshot(bundle, "PS-1", as_of=utc(2025, 6, 1))
        position = _make_position(
            bundle, "POS-1", portfolio_snapshot_id="PS-1",
            ingested_at=utc(2025, 6, 1), recorded_at=utc(2025, 6, 1),
        )
        self.assertEqual(position.recorded_at, utc(2025, 6, 1))

    def test_later_backfilled_position_referencing_an_older_snapshot_is_accepted_and_retains_its_own_later_timestamps(self) -> None:
        # A Position legitimately recorded well after its snapshot (a
        # backfill) is accepted -- and must retain its own, later
        # recorded_at rather than being narrowed to the snapshot's, since
        # that visible gap is exactly what OPERATIONAL_REPLAY_AS_OF(T)
        # (docs/data_model.md §2.1) needs to distinguish it from a
        # position this engine actually possessed contemporaneously.
        bundle = _new_bundle()
        _make_snapshot(bundle, "PS-1", as_of=utc(2025, 6, 1))
        position = _make_position(
            bundle, "POS-1", portfolio_snapshot_id="PS-1",
            ingested_at=utc(2025, 9, 1), recorded_at=utc(2025, 9, 1),
        )
        self.assertEqual(position.recorded_at, utc(2025, 9, 1))
        self.assertEqual(position.ingested_at, utc(2025, 9, 1))

    def test_position_recorded_at_before_snapshot_recorded_at_is_rejected(self) -> None:
        bundle = _new_bundle()
        _make_snapshot(bundle, "PS-1", as_of=utc(2025, 6, 10))
        with self.assertRaises(ValueError):
            _make_position(
                bundle, "POS-1", portfolio_snapshot_id="PS-1",
                ingested_at=utc(2025, 6, 1), recorded_at=utc(2025, 6, 1),
            )


class PositionRepositoryTamperingTests(unittest.TestCase):
    def _real_position(self, bundle) -> Position:
        _make_snapshot(bundle, "PS-1", as_of=utc(2025, 6, 1))
        return Position(
            position_id="POS-1", portfolio_snapshot_id="PS-1",
            company_id="COMPANY-1", security_id="SEC-1", quantity=100.0, portfolio_weight=0.08,
            ingested_at=utc(2025, 6, 1), recorded_at=utc(2025, 6, 1),
        )

    def test_repository_rejects_portfolio_snapshot_id_tampered_to_a_missing_snapshot(self) -> None:
        bundle = _new_bundle()
        position = self._real_position(bundle)
        object.__setattr__(position, "portfolio_snapshot_id", "DOES-NOT-EXIST")
        with self.assertRaises(ValueError):
            bundle["positions"].add(position)

    def test_repository_rejects_quantity_tampered_to_negative(self) -> None:
        bundle = _new_bundle()
        position = self._real_position(bundle)
        object.__setattr__(position, "quantity", -5.0)
        with self.assertRaises(ValueError):
            bundle["positions"].add(position)

    def test_repository_rejects_company_id_tampered_to_blank(self) -> None:
        bundle = _new_bundle()
        position = self._real_position(bundle)
        object.__setattr__(position, "company_id", "   ")
        with self.assertRaises(ValueError):
            bundle["positions"].add(position)

    def test_repository_rejects_recorded_at_tampered_to_before_ingested_at(self) -> None:
        bundle = _new_bundle()
        position = self._real_position(bundle)
        object.__setattr__(position, "recorded_at", utc(2025, 5, 1))
        with self.assertRaises(ValueError):
            bundle["positions"].add(position)

    def test_repository_rejects_recorded_at_tampered_to_before_snapshot_recorded_at(self) -> None:
        bundle = _new_bundle()
        position = self._real_position(bundle)
        # Tamper both fields together so the local (ingested_at <=
        # recorded_at) invariant still holds -- this isolates the
        # cross-record dependency-ordering check against the snapshot.
        object.__setattr__(position, "ingested_at", utc(2025, 5, 1))
        object.__setattr__(position, "recorded_at", utc(2025, 5, 1))
        with self.assertRaises(ValueError):
            bundle["positions"].add(position)


if __name__ == "__main__":
    unittest.main()
