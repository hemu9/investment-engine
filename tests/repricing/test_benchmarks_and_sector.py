"""Market/sector excess returns, point-in-time sector resolution, and the
"never silently substitute a missing sector benchmark" rule (round-5
decisions 7-8)."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.repricing import RepricingBlockingReason
from tests.repricing.fixtures import add_price, add_universe_snapshot, new_engine_bundle, utc


def _seed_security_and_market(bundle):
    add_price(bundle, "OBS-SEC-PRIOR", "SEC-1", dt.date(2025, 5, 30), 100.0, publicly_available_at=utc(2025, 5, 30, 21))
    add_price(bundle, "OBS-SEC-EVENT", "SEC-1", dt.date(2025, 6, 2), 110.0, publicly_available_at=utc(2025, 6, 2, 21))
    add_price(bundle, "OBS-BM-PRIOR", "BENCH-MARKET", dt.date(2025, 5, 30), 200.0, publicly_available_at=utc(2025, 5, 30, 21))
    add_price(bundle, "OBS-BM-EVENT", "BENCH-MARKET", dt.date(2025, 6, 2), 204.0, publicly_available_at=utc(2025, 6, 2, 21))


class MarketExcessReturnTests(unittest.TestCase):
    def test_market_excess_is_security_return_minus_benchmark_return(self) -> None:
        bundle = new_engine_bundle()
        _seed_security_and_market(bundle)

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
        )

        security_return = 110.0 / 100.0 - 1.0
        benchmark_return = 204.0 / 200.0 - 1.0
        self.assertAlmostEqual(result.market_excess_return, security_return - benchmark_return)
        self.assertIsNone(result.market_excess_blocking_reason)
        self.assertEqual(result.market_benchmark_security_id, "BENCH-MARKET")


class SectorExcessReturnTests(unittest.TestCase):
    def test_sector_excess_uses_the_configured_sector_benchmark(self) -> None:
        bundle = new_engine_bundle(sector_benchmark_security_ids={"TECH": "BENCH-TECH"})
        _seed_security_and_market(bundle)
        add_universe_snapshot(
            bundle, "SEC-1", "COMPANY-1", sector="TECH",
            snapshot_date=dt.date(2025, 1, 1), publicly_available_at=utc(2025, 1, 1),
        )
        add_price(bundle, "OBS-SECTOR-PRIOR", "BENCH-TECH", dt.date(2025, 5, 30), 50.0, publicly_available_at=utc(2025, 5, 30, 21))
        add_price(bundle, "OBS-SECTOR-EVENT", "BENCH-TECH", dt.date(2025, 6, 2), 51.5, publicly_available_at=utc(2025, 6, 2, 21))

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
        )

        security_return = 110.0 / 100.0 - 1.0
        sector_return = 51.5 / 50.0 - 1.0
        self.assertEqual(result.sector, "TECH")
        self.assertEqual(result.sector_benchmark_security_id, "BENCH-TECH")
        self.assertAlmostEqual(result.sector_excess_return, security_return - sector_return)
        self.assertIsNone(result.sector_excess_blocking_reason)

    def test_no_sector_assigned_leaves_sector_excess_none_with_explicit_reason(self) -> None:
        bundle = new_engine_bundle(sector_benchmark_security_ids={"TECH": "BENCH-TECH"})
        _seed_security_and_market(bundle)
        # No UniverseSnapshot registered for SEC-1 at all.

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
        )

        self.assertIsNone(result.sector)
        self.assertIsNone(result.sector_excess_return)
        self.assertEqual(result.sector_excess_blocking_reason, RepricingBlockingReason.NO_SECTOR_ASSIGNED)
        # Never silently substitute the market benchmark for a missing
        # sector benchmark.
        self.assertIsNone(result.sector_benchmark_security_id)

    def test_a_sector_with_no_configured_benchmark_is_not_silently_substituted(self) -> None:
        bundle = new_engine_bundle(sector_benchmark_security_ids={})  # nothing configured
        _seed_security_and_market(bundle)
        add_universe_snapshot(
            bundle, "SEC-1", "COMPANY-1", sector="ENERGY",
            snapshot_date=dt.date(2025, 1, 1), publicly_available_at=utc(2025, 1, 1),
        )

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
        )

        self.assertEqual(result.sector, "ENERGY")
        self.assertIsNone(result.sector_benchmark_security_id)
        self.assertIsNone(result.sector_excess_return)
        self.assertEqual(result.sector_excess_blocking_reason, RepricingBlockingReason.NO_BENCHMARK_CONFIGURED)
        # The market excess must still be computed independently.
        self.assertIsNotNone(result.market_excess_return)


if __name__ == "__main__":
    unittest.main()
