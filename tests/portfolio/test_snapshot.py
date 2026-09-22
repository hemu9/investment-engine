"""Tests for `PortfolioSnapshot`/`Position`/`InMemoryPortfolioSnapshotRepository`
(Slice 1 only), per docs/ENGINE_SPEC.md §44 and
docs/PORTFOLIO_SNAPSHOT_CHECKPOINT.md. No `driver_clusters`,
`risk_state`, or any other risk-methodology field here -- see the
module docstrings for why those are genuinely deferred.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.portfolio import InMemoryPortfolioSnapshotRepository, PortfolioSnapshot, Position


def utc(year: int, month: int, day: int, hour: int = 0, minute: int = 0, second: int = 0) -> dt.datetime:
    return dt.datetime(year, month, day, hour, minute, second, tzinfo=dt.timezone.utc)


class PositionConstructionTests(unittest.TestCase):
    def _kwargs(self, **overrides) -> dict:
        defaults = dict(company_id="COMPANY-1", security_id="SEC-1", quantity=100.0, portfolio_weight=None)
        defaults.update(overrides)
        return defaults

    def test_valid_minimal_position_is_accepted(self) -> None:
        position = Position(**self._kwargs())
        self.assertEqual(position.quantity, 100.0)
        self.assertIsNone(position.portfolio_weight)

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
            positions=(Position(company_id="COMPANY-1", security_id="SEC-1", quantity=100.0, portfolio_weight=0.08),),
            snapshot_date=dt.date(2025, 6, 1),
            publicly_available_at=utc(2025, 6, 1), ingested_at=utc(2025, 6, 1), recorded_at=utc(2025, 6, 1),
        )
        defaults.update(overrides)
        return defaults

    def test_valid_minimal_snapshot_is_accepted(self) -> None:
        snapshot = PortfolioSnapshot(**self._kwargs())
        self.assertEqual(len(snapshot.positions), 1)

    def test_empty_portfolio_is_a_legitimate_state(self) -> None:
        # An all-cash portfolio is real and representable, not an error.
        snapshot = PortfolioSnapshot(**self._kwargs(positions=()))
        self.assertEqual(snapshot.positions, ())

    def test_multiple_distinct_positions_are_accepted(self) -> None:
        positions = (
            Position(company_id="COMPANY-1", security_id="SEC-1", quantity=100.0, portfolio_weight=0.08),
            Position(company_id="COMPANY-2", security_id="SEC-2", quantity=50.0, portfolio_weight=None),
        )
        snapshot = PortfolioSnapshot(**self._kwargs(positions=positions))
        self.assertEqual(len(snapshot.positions), 2)

    def test_blank_portfolio_snapshot_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            PortfolioSnapshot(**self._kwargs(portfolio_snapshot_id="   "))

    def test_duplicate_security_within_one_snapshot_is_rejected(self) -> None:
        positions = (
            Position(company_id="COMPANY-1", security_id="SEC-1", quantity=100.0, portfolio_weight=None),
            Position(company_id="COMPANY-1", security_id="SEC-1", quantity=50.0, portfolio_weight=None),
        )
        with self.assertRaises(ValueError):
            PortfolioSnapshot(**self._kwargs(positions=positions))

    def test_naive_publicly_available_at_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            PortfolioSnapshot(**self._kwargs(publicly_available_at=dt.datetime(2025, 6, 1)))

    def test_naive_recorded_at_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            PortfolioSnapshot(**self._kwargs(recorded_at=dt.datetime(2025, 6, 1)))

    def test_ingested_after_recorded_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            PortfolioSnapshot(**self._kwargs(ingested_at=utc(2025, 6, 2), recorded_at=utc(2025, 6, 1)))

    def test_non_position_entry_in_positions_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            PortfolioSnapshot(**self._kwargs(positions=("not a position",)))


class PortfolioSnapshotRepositoryTests(unittest.TestCase):
    def test_snapshot_persists_and_is_retrievable(self) -> None:
        repository = InMemoryPortfolioSnapshotRepository()
        snapshot = PortfolioSnapshot(
            portfolio_snapshot_id="PS-1", run_id="r", methodology_version="methodology_v2.2",
            positions=(), snapshot_date=dt.date(2025, 6, 1),
            publicly_available_at=utc(2025, 6, 1), ingested_at=utc(2025, 6, 1), recorded_at=utc(2025, 6, 1),
        )
        repository.add(snapshot)
        self.assertIs(repository.get("PS-1"), snapshot)

    def test_get_returns_none_for_unknown_id(self) -> None:
        repository = InMemoryPortfolioSnapshotRepository()
        self.assertIsNone(repository.get("DOES-NOT-EXIST"))

    def test_duplicate_portfolio_snapshot_id_is_rejected(self) -> None:
        repository = InMemoryPortfolioSnapshotRepository()
        make = lambda: PortfolioSnapshot(
            portfolio_snapshot_id="PS-1", run_id="r", methodology_version="methodology_v2.2",
            positions=(), snapshot_date=dt.date(2025, 6, 1),
            publicly_available_at=utc(2025, 6, 1), ingested_at=utc(2025, 6, 1), recorded_at=utc(2025, 6, 1),
        )
        repository.add(make())
        with self.assertRaises(ValueError):
            repository.add(make())

    def test_all_snapshots_returns_empty_tuple_when_none_stored(self) -> None:
        repository = InMemoryPortfolioSnapshotRepository()
        self.assertEqual(repository.all_snapshots(), ())

    def test_all_snapshots_returns_every_snapshot_sorted_by_date(self) -> None:
        repository = InMemoryPortfolioSnapshotRepository()
        later = PortfolioSnapshot(
            portfolio_snapshot_id="PS-LATER", run_id="r", methodology_version="methodology_v2.2",
            positions=(), snapshot_date=dt.date(2025, 7, 1),
            publicly_available_at=utc(2025, 7, 1), ingested_at=utc(2025, 7, 1), recorded_at=utc(2025, 7, 1),
        )
        earlier = PortfolioSnapshot(
            portfolio_snapshot_id="PS-EARLIER", run_id="r", methodology_version="methodology_v2.2",
            positions=(), snapshot_date=dt.date(2025, 6, 1),
            publicly_available_at=utc(2025, 6, 1), ingested_at=utc(2025, 6, 1), recorded_at=utc(2025, 6, 1),
        )
        # Added out of order -- the repository must sort, not rely on insertion order.
        repository.add(later)
        repository.add(earlier)

        self.assertEqual(
            [snapshot.portfolio_snapshot_id for snapshot in repository.all_snapshots()],
            ["PS-EARLIER", "PS-LATER"],
        )


class PortfolioSnapshotRepositoryTamperingTests(unittest.TestCase):
    def _real_snapshot(self) -> PortfolioSnapshot:
        return PortfolioSnapshot(
            portfolio_snapshot_id="PS-1", run_id="r", methodology_version="methodology_v2.2",
            positions=(Position(company_id="COMPANY-1", security_id="SEC-1", quantity=100.0, portfolio_weight=0.08),),
            snapshot_date=dt.date(2025, 6, 1),
            publicly_available_at=utc(2025, 6, 1), ingested_at=utc(2025, 6, 1), recorded_at=utc(2025, 6, 1),
        )

    def test_repository_rejects_portfolio_snapshot_id_tampered_to_blank(self) -> None:
        repository = InMemoryPortfolioSnapshotRepository()
        snapshot = self._real_snapshot()
        object.__setattr__(snapshot, "portfolio_snapshot_id", "   ")
        with self.assertRaises(ValueError):
            repository.add(snapshot)

    def test_repository_rejects_nested_position_quantity_tampered_to_negative(self) -> None:
        repository = InMemoryPortfolioSnapshotRepository()
        snapshot = self._real_snapshot()
        object.__setattr__(snapshot.positions[0], "quantity", -5.0)
        with self.assertRaises(ValueError):
            repository.add(snapshot)

    def test_repository_rejects_positions_tampered_to_introduce_a_duplicate(self) -> None:
        repository = InMemoryPortfolioSnapshotRepository()
        snapshot = self._real_snapshot()
        duplicate = Position(company_id="COMPANY-1", security_id="SEC-1", quantity=50.0, portfolio_weight=None)
        object.__setattr__(snapshot, "positions", snapshot.positions + (duplicate,))
        with self.assertRaises(ValueError):
            repository.add(snapshot)


if __name__ == "__main__":
    unittest.main()
