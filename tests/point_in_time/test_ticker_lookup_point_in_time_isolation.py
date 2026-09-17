"""Phase 1 review round 5, point 2: ticker candidate selection must be
point-in-time aware — a ticker assignment first public/recorded in the
future must not pull an unrelated security (and that security's own,
temporally unrelated ambiguity) into a historical query's scope.

Exercised across both query modes, both insertion orders, and with
differing public/recording timestamps.
"""

from __future__ import annotations

import unittest

from investment_engine.point_in_time.errors import AmbiguousRevisionError
from investment_engine.point_in_time.temporal import AsOfMode
from investment_engine.point_in_time.universe import InMemoryUniverseSnapshotRepository, UniverseSnapshot
from tests.point_in_time.fixtures import utc


def _snapshot(
    security_id,
    ticker,
    *,
    snapshot_date,
    publicly_available_at,
    recorded_at=None,
    is_active=True,
    company_id=None,
):
    recorded_at = recorded_at or publicly_available_at
    return UniverseSnapshot(
        security_id=security_id,
        company_id=company_id or f"CO-{security_id}",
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


class FutureAssignmentDoesNotDisturbHistoricalLookupTests(unittest.TestCase):
    def _build(self, *, forward: bool) -> InMemoryUniverseSnapshotRepository:
        repo = InMemoryUniverseSnapshotRepository()

        # Security X: legitimately, unambiguously holds "NEWT" from 2020,
        # then is delisted in 2026 — before Y's future assignment takes
        # over the ticker, so the two windows don't overlap.
        x_snapshot = _snapshot(
            "SEC-X", "NEWT", snapshot_date=utc(2020, 1, 1).date(), publicly_available_at=utc(2020, 1, 1)
        )
        x_delisted = _snapshot(
            "SEC-X", "NEWT", snapshot_date=utc(2026, 6, 1).date(), publicly_available_at=utc(2026, 6, 1),
            is_active=False,
        )

        # Security Y: entirely unrelated to "NEWT" as of Feb 2026 — its own
        # OLD ticker ("OLDY") has a genuine, UNRESOLVED tie from 2015, long
        # since irrelevant to Y's current state, but still present in Y's
        # raw history.
        old_tie_time = utc(2015, 6, 1)
        y_old_tie_1 = _snapshot(
            "SEC-Y", "OLDY", snapshot_date=utc(2015, 1, 1).date(), publicly_available_at=old_tie_time
        )
        y_old_tie_2 = _snapshot(
            "SEC-Y", "OLDY-CONFLICT", snapshot_date=utc(2015, 1, 1).date(), publicly_available_at=old_tie_time
        )
        # Y's genuinely current (as of anything after 2018) state:
        y_current = _snapshot(
            "SEC-Y", "SOMETHING-ELSE", snapshot_date=utc(2018, 1, 1).date(), publicly_available_at=utc(2018, 1, 1)
        )
        # The FUTURE assignment: Y takes on ticker "NEWT" starting 2027 —
        # first public AND first recorded in 2027, with differing public
        # vs. recorded timestamps.
        y_future_newt = _snapshot(
            "SEC-Y", "NEWT",
            snapshot_date=utc(2027, 1, 1).date(),
            publicly_available_at=utc(2027, 1, 1),
            recorded_at=utc(2027, 1, 10),
        )

        records = [x_snapshot, x_delisted, y_old_tie_1, y_old_tie_2, y_current, y_future_newt]
        if not forward:
            records = list(reversed(records))
        for record in records:
            repo.add(record)
        return repo

    def test_february_2026_lookup_succeeds_before_and_after_adding_the_future_assignment(self) -> None:
        for forward in (True, False):
            for mode in (AsOfMode.RESEARCH, AsOfMode.OPERATIONAL_REPLAY):
                with self.subTest(forward=forward, mode=mode):
                    repo = self._build(forward=forward)
                    as_of = utc(2026, 2, 1)
                    result = repo.find_by_ticker_as_of("NEWT", as_of, mode=mode)
                    self.assertIsNotNone(result, "the future assignment must not disturb this historical lookup")
                    self.assertEqual(result.security_id, "SEC-X")

    def test_unrelated_ys_own_ambiguity_never_surfaces_for_the_newt_query(self) -> None:
        """Explicitly proves the mechanism: Y's 2015 tie is real, but must
        never be reachable from a "NEWT" query at any point in time before
        Y itself legitimately holds "NEWT"."""
        for forward in (True, False):
            for mode in (AsOfMode.RESEARCH, AsOfMode.OPERATIONAL_REPLAY):
                with self.subTest(forward=forward, mode=mode):
                    repo = self._build(forward=forward)
                    # Even querying AT/AFTER Y's own tie date, for ticker "NEWT" specifically:
                    for as_of in (utc(2015, 7, 1), utc(2019, 1, 1), utc(2026, 2, 1)):
                        result = repo.find_by_ticker_as_of("NEWT", as_of, mode=mode)
                        self.assertEqual(
                            result.security_id if result else None,
                            "SEC-X" if as_of >= utc(2020, 1, 1) else None,
                        )

    def test_once_the_future_date_arrives_y_legitimately_resolves_for_newt(self) -> None:
        for forward in (True, False):
            for mode in (AsOfMode.RESEARCH, AsOfMode.OPERATIONAL_REPLAY):
                with self.subTest(forward=forward, mode=mode):
                    repo = self._build(forward=forward)
                    as_of = utc(2027, 6, 1)
                    result = repo.find_by_ticker_as_of("NEWT", as_of, mode=mode)
                    self.assertIsNotNone(result)
                    self.assertEqual(result.security_id, "SEC-Y")

    def test_a_genuine_current_tie_on_the_requested_ticker_still_raises(self) -> None:
        """Retain genuine ambiguity errors within the requested result: if
        the candidate security's OWN currently-applicable "NEWT" state is
        itself tied, that must still raise."""
        for forward in (True, False):
            for mode in (AsOfMode.RESEARCH, AsOfMode.OPERATIONAL_REPLAY):
                with self.subTest(forward=forward, mode=mode):
                    repo = InMemoryUniverseSnapshotRepository()
                    same_time = utc(2027, 1, 1)
                    tied_a = _snapshot(
                        "SEC-Z", "NEWT", snapshot_date=utc(2027, 1, 1).date(), publicly_available_at=same_time
                    )
                    tied_b = _snapshot(
                        "SEC-Z", "NEWT", snapshot_date=utc(2027, 1, 1).date(), publicly_available_at=same_time,
                        company_id="CO-SEC-Z",
                    )
                    records = [tied_a, tied_b]
                    if not forward:
                        records = list(reversed(records))
                    for r in records:
                        repo.add(r)
                    with self.assertRaises(AmbiguousRevisionError):
                        repo.find_by_ticker_as_of("NEWT", utc(2027, 6, 1), mode=mode)


if __name__ == "__main__":
    unittest.main()
