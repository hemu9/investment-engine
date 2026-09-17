"""Phase 1 review round 2, point 2: same-effective-date universe
corrections must resolve by knowledge/recording time, not insertion order.

Regression: same-date universe corrections resolve correctly before and
after correction availability/recording, in both insertion orders and
both query modes.
"""

from __future__ import annotations

import unittest

from investment_engine.point_in_time.universe import InMemoryUniverseSnapshotRepository, UniverseSnapshot
from tests.point_in_time.fixtures import utc


def _snapshot(security_id, ticker, *, snapshot_date, publicly_available_at, recorded_at=None, is_active=True):
    recorded_at = recorded_at or publicly_available_at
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
        sector=None,
        industry=None,
        is_active=is_active,
        snapshot_date=snapshot_date,
        source_published_at=None,
        publicly_available_at=publicly_available_at,
        ingested_at=recorded_at,
        recorded_at=recorded_at,
    )


def _resolve(forward: bool):
    """Build the same two same-date snapshots (an original and a
    correction) in either insertion order, and return the resolved ticker
    under the given query-mode accessor."""
    repo = InMemoryUniverseSnapshotRepository()
    original = _snapshot(
        "SEC-1", "ORIGSECTOR",
        snapshot_date=utc(2026, 1, 1).date(),
        publicly_available_at=utc(2025, 12, 1),
    )
    correction = _snapshot(
        "SEC-1", "CORRECTEDSECTOR",
        snapshot_date=utc(2026, 1, 1).date(),  # SAME effective date as `original`
        publicly_available_at=utc(2026, 1, 10),  # known/recorded LATER than the original
    )
    if forward:
        repo.add(original)
        repo.add(correction)
    else:
        repo.add(correction)
        repo.add(original)
    return repo


class SameDateCorrectionResolutionTests(unittest.TestCase):
    def test_research_mode_resolves_by_knowledge_time_in_forward_insertion_order(self) -> None:
        repo = _resolve(forward=True)
        before_correction_known = [s for s in repo.research_as_of(utc(2026, 1, 5)) if s.security_id == "SEC-1"][0]
        after_correction_known = [s for s in repo.research_as_of(utc(2026, 1, 15)) if s.security_id == "SEC-1"][0]
        self.assertEqual(before_correction_known.ticker, "ORIGSECTOR")
        self.assertEqual(after_correction_known.ticker, "CORRECTEDSECTOR")

    def test_research_mode_resolves_identically_in_reversed_insertion_order(self) -> None:
        repo = _resolve(forward=False)
        before_correction_known = [s for s in repo.research_as_of(utc(2026, 1, 5)) if s.security_id == "SEC-1"][0]
        after_correction_known = [s for s in repo.research_as_of(utc(2026, 1, 15)) if s.security_id == "SEC-1"][0]
        self.assertEqual(before_correction_known.ticker, "ORIGSECTOR")
        self.assertEqual(after_correction_known.ticker, "CORRECTEDSECTOR")

    def test_operational_replay_mode_resolves_identically_in_both_insertion_orders(self) -> None:
        for forward in (True, False):
            with self.subTest(forward=forward):
                repo = _resolve(forward=forward)
                before = [
                    s for s in repo.operational_replay_as_of(utc(2026, 1, 5)) if s.security_id == "SEC-1"
                ][0]
                after = [
                    s for s in repo.operational_replay_as_of(utc(2026, 1, 15)) if s.security_id == "SEC-1"
                ][0]
                self.assertEqual(before.ticker, "ORIGSECTOR")
                self.assertEqual(after.ticker, "CORRECTEDSECTOR")

    def test_forward_and_reversed_insertion_produce_identical_results_across_query_points(self) -> None:
        forward_repo = _resolve(forward=True)
        reversed_repo = _resolve(forward=False)
        for as_of in (utc(2025, 12, 15), utc(2026, 1, 5), utc(2026, 1, 15), utc(2026, 6, 1)):
            forward_tickers = sorted(s.ticker for s in forward_repo.research_as_of(as_of) if s.security_id == "SEC-1")
            reversed_tickers = sorted(
                s.ticker for s in reversed_repo.research_as_of(as_of) if s.security_id == "SEC-1"
            )
            self.assertEqual(forward_tickers, reversed_tickers, f"diverged at as_of={as_of}")

    def test_future_effective_date_gating_is_preserved_alongside_same_date_correction_logic(self) -> None:
        """The two-tier fix for same-date corrections must not weaken the
        separate future-effective-date gate (Phase 1 review round 1, point
        5)."""
        repo = InMemoryUniverseSnapshotRepository()
        repo.add(
            _snapshot(
                "SEC-1", "CURRENT",
                snapshot_date=utc(2020, 1, 1).date(),
                publicly_available_at=utc(2020, 1, 1),
            )
        )
        # A future-effective state, announced early, with its own same-date
        # correction also announced early but even later:
        repo.add(
            _snapshot(
                "SEC-1", "FUTURE-DRAFT",
                snapshot_date=utc(2027, 1, 1).date(),
                publicly_available_at=utc(2026, 6, 1),
            )
        )
        repo.add(
            _snapshot(
                "SEC-1", "FUTURE-CORRECTED",
                snapshot_date=utc(2027, 1, 1).date(),  # same future effective date
                publicly_available_at=utc(2026, 8, 1),  # a correction to the announcement, still early
            )
        )

        # Before the effective date arrives, neither future version is
        # active — the OLD state remains current regardless of which
        # future draft/correction is "more current" among themselves.
        still_current = [s for s in repo.research_as_of(utc(2026, 10, 1)) if s.security_id == "SEC-1"][0]
        self.assertEqual(still_current.ticker, "CURRENT")

        # Once the effective date arrives, the resolved (corrected) future
        # state takes effect.
        now_current = [s for s in repo.research_as_of(utc(2027, 2, 1)) if s.security_id == "SEC-1"][0]
        self.assertEqual(now_current.ticker, "FUTURE-CORRECTED")


if __name__ == "__main__":
    unittest.main()
