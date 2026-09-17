"""Test E — survivorship bias: a historical universe query must not
silently use present-day universe membership.
"""

from __future__ import annotations

import unittest

from investment_engine.point_in_time.universe import InMemoryUniverseSnapshotRepository, UniverseSnapshot
from tests.point_in_time.fixtures import utc


def _snapshot(security_id, ticker, *, snapshot_date, is_active):
    t = utc(snapshot_date.year, snapshot_date.month, snapshot_date.day)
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
        publicly_available_at=t,
        ingested_at=t,
        recorded_at=t,
    )


class SurvivorshipTests(unittest.TestCase):
    def test_no_current_universe_accessor_exists(self) -> None:
        """Structural guard: there must be no method that returns "the"
        universe without an as_of parameter — that is what would make
        survivorship leakage easy by accident."""
        repo = InMemoryUniverseSnapshotRepository()
        public_methods = [m for m in dir(repo) if not m.startswith("_")]
        for name in public_methods:
            if name in ("add",):
                continue
            method = getattr(repo, name)
            if not callable(method):
                continue
            code = method.__func__.__code__  # type: ignore[attr-defined]
            self.assertIn(
                "as_of",
                code.co_varnames[: code.co_argcount],
                f"{name} does not require an as_of parameter — this would make it easy to "
                "accidentally query today's universe instead of a historical one",
            )

    def test_a_delisted_company_still_appears_in_its_historical_universe(self) -> None:
        repo = InMemoryUniverseSnapshotRepository()
        # DEFUNCT co was active 2015-2019, delisted 2020, absent from any
        # "current" universe today.
        repo.add(_snapshot("DEFUNCT-SEC", "DEFCO", snapshot_date=utc(2015, 1, 1).date(), is_active=True))
        repo.add(_snapshot("DEFUNCT-SEC", "DEFCO", snapshot_date=utc(2020, 1, 1).date(), is_active=False))
        # SURVIVOR co has been active the whole time.
        repo.add(_snapshot("SURVIVOR-SEC", "SURV", snapshot_date=utc(2015, 1, 1).date(), is_active=True))

        historical_2017 = {s.security_id: s for s in repo.research_as_of(utc(2017, 1, 1))}
        today_equivalent = {s.security_id: s for s in repo.research_as_of(utc(2026, 1, 1))}

        # A historical query for 2017 must include the (then-active) company
        # that later went defunct — a present-day-only universe would omit it.
        self.assertIn("DEFUNCT-SEC", historical_2017)
        self.assertTrue(historical_2017["DEFUNCT-SEC"].is_active)

        # A "today" query correctly shows it as inactive, but it is NOT
        # silently removed from the record — its historical existence is
        # still there for research queries, which is the whole point.
        self.assertIn("DEFUNCT-SEC", today_equivalent)
        self.assertFalse(today_equivalent["DEFUNCT-SEC"].is_active)

    def test_a_company_that_ipos_later_is_absent_from_earlier_universes(self) -> None:
        repo = InMemoryUniverseSnapshotRepository()
        ipo_date = utc(2023, 1, 1)
        repo.add(_snapshot("NEWCO-SEC", "NEWTICK", snapshot_date=ipo_date.date(), is_active=True))

        before_ipo = {s.security_id for s in repo.research_as_of(utc(2020, 1, 1))}
        after_ipo = {s.security_id for s in repo.research_as_of(utc(2024, 1, 1))}

        self.assertNotIn("NEWCO-SEC", before_ipo)
        self.assertIn("NEWCO-SEC", after_ipo)


if __name__ == "__main__":
    unittest.main()
