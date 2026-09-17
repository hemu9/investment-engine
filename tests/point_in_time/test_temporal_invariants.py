"""Phase 1 review point 2: centrally-enforced temporal invariants.

  - timestamps used in comparisons must be timezone-aware
  - ingested_at <= recorded_at
  - supersession timestamps, when present, must not precede the
    corresponding record's own availability/recording timestamp
  - invalid temporal intervals fail explicitly at construction time

Deliberately NOT tested here (because it must not be enforced): any
ordering between publicly_available_at and ingested_at — a legitimate
historical backfill has publicly_available_at far in the past and
ingested_at far in the future, which is fine and must remain fine.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.point_in_time.errors import TemporalIntegrityError
from investment_engine.point_in_time.identity import Company
from investment_engine.point_in_time.temporal import validate_temporal_fields
from tests.point_in_time.fixtures import utc

NAIVE = dt.datetime(2026, 1, 1)  # no tzinfo


class SharedValidatorTests(unittest.TestCase):
    def test_naive_timestamp_is_rejected(self) -> None:
        with self.assertRaises(TemporalIntegrityError):
            validate_temporal_fields(
                ingested_at=NAIVE,
                recorded_at=utc(2026, 1, 1),
                publicly_available_at=utc(2026, 1, 1),
            )

    def test_ingested_after_recorded_is_rejected(self) -> None:
        with self.assertRaises(TemporalIntegrityError):
            validate_temporal_fields(
                ingested_at=utc(2026, 1, 2),
                recorded_at=utc(2026, 1, 1),
                publicly_available_at=utc(2026, 1, 1),
            )

    def test_ingested_equal_to_recorded_is_allowed(self) -> None:
        validate_temporal_fields(
            ingested_at=utc(2026, 1, 1),
            recorded_at=utc(2026, 1, 1),
            publicly_available_at=utc(2026, 1, 1),
        )  # no exception

    def test_backfill_where_publicly_available_at_is_far_before_ingested_at_is_allowed(self) -> None:
        # This is the normal backfill shape and must never be rejected.
        validate_temporal_fields(
            ingested_at=utc(2026, 6, 1),
            recorded_at=utc(2026, 6, 1),
            publicly_available_at=utc(2022, 8, 1),
        )  # no exception

    def test_no_check_exists_relating_publicly_available_at_to_ingested_at_in_either_direction(self) -> None:
        # Even the (unusual) case of publicly_available_at AFTER
        # ingested_at must not be rejected by this validator — no
        # assumption about their relative order is baked in here.
        validate_temporal_fields(
            ingested_at=utc(2026, 1, 1),
            recorded_at=utc(2026, 1, 1),
            publicly_available_at=utc(2026, 6, 1),
        )  # no exception

    def test_superseded_publicly_at_before_publicly_available_at_is_rejected(self) -> None:
        with self.assertRaises(TemporalIntegrityError):
            validate_temporal_fields(
                ingested_at=utc(2026, 1, 1),
                recorded_at=utc(2026, 1, 1),
                publicly_available_at=utc(2026, 6, 1),
                superseded_publicly_at=utc(2026, 1, 1),  # precedes publicly_available_at
            )

    def test_superseded_in_system_at_before_recorded_at_is_rejected(self) -> None:
        with self.assertRaises(TemporalIntegrityError):
            validate_temporal_fields(
                ingested_at=utc(2026, 1, 1),
                recorded_at=utc(2026, 6, 1),
                superseded_in_system_at=utc(2026, 1, 1),  # precedes recorded_at
            )

    def test_supersession_timestamps_equal_to_their_base_are_allowed(self) -> None:
        validate_temporal_fields(
            ingested_at=utc(2026, 1, 1),
            recorded_at=utc(2026, 1, 1),
            publicly_available_at=utc(2026, 1, 1),
            superseded_publicly_at=utc(2026, 1, 1),
            superseded_in_system_at=utc(2026, 1, 1),
        )  # no exception


class EntityConstructionEnforcesInvariantsTests(unittest.TestCase):
    """The validator must actually be wired into every entity's
    __post_init__, not just exist standalone — spot-checked here via
    Company; every other Phase 1 entity calls the same function."""

    def test_company_construction_rejects_naive_timestamps(self) -> None:
        with self.assertRaises(TemporalIntegrityError):
            Company(
                company_id="CO-1",
                legal_name="Acme",
                publicly_available_at=NAIVE,
                ingested_at=NAIVE,
                recorded_at=NAIVE,
            )

    def test_company_construction_rejects_ingested_after_recorded(self) -> None:
        with self.assertRaises(TemporalIntegrityError):
            Company(
                company_id="CO-1",
                legal_name="Acme",
                publicly_available_at=utc(2026, 1, 1),
                ingested_at=utc(2026, 1, 2),
                recorded_at=utc(2026, 1, 1),
            )

    def test_valid_company_construction_succeeds(self) -> None:
        Company(
            company_id="CO-1",
            legal_name="Acme",
            publicly_available_at=utc(2026, 1, 1),
            ingested_at=utc(2026, 1, 1),
            recorded_at=utc(2026, 1, 1),
        )  # no exception


if __name__ == "__main__":
    unittest.main()
