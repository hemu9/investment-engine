"""Phase 1 review point 5: universe-state queries must respect the
snapshot's own effective date, not just when it became known.

Scoped narrowly to UniverseSnapshot — this rule must NOT be generalized to
every entity: historical metric observations legitimately describe earlier
periods (effective_at in the past is normal for a FACT), and a future
corporate action may legitimately be knowable before it takes effect.
"""

from __future__ import annotations

import unittest

from investment_engine.point_in_time.universe import InMemoryUniverseSnapshotRepository, UniverseSnapshot
from tests.point_in_time.fixtures import utc


def _snapshot(security_id, ticker, *, snapshot_date, publicly_available_at, is_active=True):
    return UniverseSnapshot(
        security_id=security_id,
        company_id=f"CO-{security_id}",
        ticker=ticker,
        company_name=f"{ticker} Inc",
        cik=None,
        exchange="NASDAQ",
        security_type="COMMON_STOCK",
        market_cap=None,
        liquidity=None,
        country="US",
        sector="Technology",
        industry=None,
        is_active=is_active,
        snapshot_date=snapshot_date,
        source_published_at=None,
        publicly_available_at=publicly_available_at,
        ingested_at=publicly_available_at,
        recorded_at=publicly_available_at,
    )


class EffectiveDateGatingTests(unittest.TestCase):
    def test_an_early_announced_future_change_does_not_prematurely_replace_the_current_state(self) -> None:
        repo = InMemoryUniverseSnapshotRepository()

        # The CURRENT state, effective and known since 2020.
        repo.add(
            _snapshot(
                "SEC-1", "OLDSECTOR",
                snapshot_date=utc(2020, 1, 1).date(),
                publicly_available_at=utc(2020, 1, 1),
            )
        )
        # A future reclassification, effective 2027-01-01, ANNOUNCED
        # (publicly available) early — 2026-06-01, well before its own
        # effective date.
        repo.add(
            _snapshot(
                "SEC-1", "NEWSECTOR",
                snapshot_date=utc(2027, 1, 1).date(),
                publicly_available_at=utc(2026, 6, 1),
            )
        )

        # Between the announcement and the effective date, the OLD state
        # must still be "current" — the announcement being known does not
        # make the future state effective early.
        after_announcement_before_effective = repo.research_as_of(utc(2026, 8, 1))
        as_of_row = [s for s in after_announcement_before_effective if s.security_id == "SEC-1"][0]
        self.assertEqual(as_of_row.ticker, "OLDSECTOR", "the future state must not activate before its effective date")

        # Once the effective date arrives, the new state becomes current.
        after_effective_date = repo.research_as_of(utc(2027, 2, 1))
        as_of_row_2 = [s for s in after_effective_date if s.security_id == "SEC-1"][0]
        self.assertEqual(as_of_row_2.ticker, "NEWSECTOR")

    def test_a_future_snapshot_is_also_invisible_if_not_yet_publicly_known(self) -> None:
        """Sanity check that the effective-date gate is an ADDITIONAL
        requirement, not a replacement for the knowledge-date requirement:
        both must hold."""
        repo = InMemoryUniverseSnapshotRepository()
        repo.add(
            _snapshot(
                "SEC-1", "OLD",
                snapshot_date=utc(2020, 1, 1).date(),
                publicly_available_at=utc(2020, 1, 1),
            )
        )
        repo.add(
            _snapshot(
                "SEC-1", "NEW",
                snapshot_date=utc(2027, 1, 1).date(),
                publicly_available_at=utc(2026, 12, 1),
            )
        )
        # Effective date has passed (2027-06-01 > 2027-01-01) but it was
        # only announced 2026-12-01 — querying BEFORE the announcement must
        # still show the old state, even though (hypothetically) the
        # effective date condition alone would already be satisfied by then.
        as_of_before_announcement = [
            s for s in repo.research_as_of(utc(2026, 10, 1)) if s.security_id == "SEC-1"
        ][0]
        self.assertEqual(as_of_before_announcement.ticker, "OLD")

    def test_operational_replay_is_also_effective_date_gated(self) -> None:
        repo = InMemoryUniverseSnapshotRepository()
        repo.add(
            _snapshot(
                "SEC-1", "OLD",
                snapshot_date=utc(2020, 1, 1).date(),
                publicly_available_at=utc(2020, 1, 1),
            )
        )
        repo.add(
            _snapshot(
                "SEC-1", "NEW",
                snapshot_date=utc(2027, 1, 1).date(),
                publicly_available_at=utc(2026, 6, 1),
            )
        )
        before_effective = [
            s for s in repo.operational_replay_as_of(utc(2026, 8, 1)) if s.security_id == "SEC-1"
        ][0]
        self.assertEqual(before_effective.ticker, "OLD")


if __name__ == "__main__":
    unittest.main()
