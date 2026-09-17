"""Round-5 decision 9: point-in-time correctness for prices, benchmarks,
and sector data — nothing published after `as_of` may affect an event
repricing or long-term rerating result."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.repricing import RepricingBlockingReason, RepricingClassification
from tests.repricing.fixtures import add_price, add_universe_snapshot, new_engine_bundle, utc


class FuturePriceExclusionTests(unittest.TestCase):
    def test_a_not_yet_public_future_close_is_excluded_from_1d_and_5d(self) -> None:
        bundle = new_engine_bundle()
        add_price(bundle, "OBS-PRIOR", "SEC-1", dt.date(2025, 5, 30), 100.0, publicly_available_at=utc(2025, 5, 30, 21))
        add_price(bundle, "OBS-EVENT", "SEC-1", dt.date(2025, 6, 2), 110.0, publicly_available_at=utc(2025, 6, 2, 21))
        add_price(bundle, "OBS-1D", "SEC-1", dt.date(2025, 6, 3), 999.0, publicly_available_at=utc(2025, 6, 3, 21))

        # Query as_of is BEFORE the 1-day-later price becomes public.
        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0),
            as_of=utc(2025, 6, 3, 0, 0),
        )

        self.assertIsNotNone(result.event_day_return)
        self.assertIsNone(result.one_day_return)  # not yet knowable at this as_of
        self.assertNotEqual(result.event_close, 999.0)

    def test_a_future_price_never_leaks_into_long_term_rerating(self) -> None:
        bundle = new_engine_bundle()
        add_price(bundle, "OBS-OLD", "SEC-1", dt.date(2024, 1, 2), 50.0, publicly_available_at=utc(2024, 1, 2, 21))
        add_price(bundle, "OBS-CURRENT", "SEC-1", dt.date(2025, 6, 2), 100.0, publicly_available_at=utc(2025, 6, 2, 21))
        add_price(bundle, "OBS-FUTURE", "SEC-1", dt.date(2025, 12, 1), 999.0, publicly_available_at=utc(2025, 12, 1, 21))

        result = bundle["engine"].evaluate_long_term_rerating(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 6, 3),
        )

        self.assertEqual(result.current_session_date, dt.date(2025, 6, 2))
        self.assertEqual(result.current_close, 100.0)
        self.assertNotIn(999.0, [h.price_return for h in result.horizons if h.price_return is not None])


class FutureBenchmarkAndSectorExclusionTests(unittest.TestCase):
    def test_a_future_benchmark_price_does_not_leak_into_market_excess(self) -> None:
        bundle = new_engine_bundle(market_benchmark_security_id="BENCH-MARKET")
        add_price(bundle, "OBS-SEC-PRIOR", "SEC-1", dt.date(2025, 5, 30), 100.0, publicly_available_at=utc(2025, 5, 30, 21))
        add_price(bundle, "OBS-SEC-EVENT", "SEC-1", dt.date(2025, 6, 2), 110.0, publicly_available_at=utc(2025, 6, 2, 21))
        add_price(bundle, "OBS-BENCH-PRIOR", "BENCH-MARKET", dt.date(2025, 5, 30), 200.0, publicly_available_at=utc(2025, 5, 30, 21))
        # Benchmark's event-day price is not yet public as of the query.
        add_price(bundle, "OBS-BENCH-EVENT", "BENCH-MARKET", dt.date(2025, 6, 2), 202.0, publicly_available_at=utc(2025, 6, 5, 0))

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0),
            as_of=utc(2025, 6, 2, 23, 0),  # before the benchmark price is public
        )

        self.assertIsNotNone(result.event_day_return)
        self.assertIsNone(result.market_excess_return)
        self.assertEqual(result.market_excess_blocking_reason, RepricingBlockingReason.NO_PRICE_FOR_SESSION)

    def test_a_future_sector_reclassification_does_not_leak_into_an_earlier_event(self) -> None:
        bundle = new_engine_bundle(sector_benchmark_security_ids={"TECH": "BENCH-TECH", "ENERGY": "BENCH-ENERGY"})
        add_price(bundle, "OBS-SEC-PRIOR", "SEC-1", dt.date(2025, 5, 30), 100.0, publicly_available_at=utc(2025, 5, 30, 21))
        add_price(bundle, "OBS-SEC-EVENT", "SEC-1", dt.date(2025, 6, 2), 110.0, publicly_available_at=utc(2025, 6, 2, 21))
        add_price(bundle, "OBS-BENCH-M-PRIOR", "BENCH-MARKET", dt.date(2025, 5, 30), 200.0, publicly_available_at=utc(2025, 5, 30, 21))
        add_price(bundle, "OBS-BENCH-M-EVENT", "BENCH-MARKET", dt.date(2025, 6, 2), 202.0, publicly_available_at=utc(2025, 6, 2, 21))

        # Sector at the time of the event: TECH.
        add_universe_snapshot(
            bundle, "SEC-1", "COMPANY-1", sector="TECH",
            snapshot_date=dt.date(2025, 1, 1), publicly_available_at=utc(2025, 1, 1),
        )
        # A LATER reclassification to ENERGY, published well after the event.
        add_universe_snapshot(
            bundle, "SEC-1", "COMPANY-1", sector="ENERGY",
            snapshot_date=dt.date(2025, 9, 1), publicly_available_at=utc(2025, 9, 1),
        )
        add_price(bundle, "OBS-BENCH-TECH-PRIOR", "BENCH-TECH", dt.date(2025, 5, 30), 50.0, publicly_available_at=utc(2025, 5, 30, 21))
        add_price(bundle, "OBS-BENCH-TECH-EVENT", "BENCH-TECH", dt.date(2025, 6, 2), 51.0, publicly_available_at=utc(2025, 6, 2, 21))

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0),
            as_of=utc(2025, 12, 1),  # long after the later reclassification is public
        )

        # Sector must reflect what was in force AT THE EVENT, not "today".
        self.assertEqual(result.sector, "TECH")
        self.assertEqual(result.sector_benchmark_security_id, "BENCH-TECH")
        self.assertIsNotNone(result.sector_excess_return)


if __name__ == "__main__":
    unittest.main()
