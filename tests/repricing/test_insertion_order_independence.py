"""Insertion-order independence for both EventRepricing and
LongTermRerating — the same invariant Phase 1/2 established, reimplemented
locally here since repricing does not import change_discovery."""

from __future__ import annotations

import datetime as dt
import unittest

from tests.repricing.fixtures import add_price, new_engine_bundle, utc


class EventRepricingInsertionOrderTests(unittest.TestCase):
    def test_reversed_insertion_order_yields_an_identical_result(self) -> None:
        forward = new_engine_bundle(sector_benchmark_security_ids={"TECH": "BENCH-TECH"}, run_id="run-forward")
        reversed_bundle = new_engine_bundle(sector_benchmark_security_ids={"TECH": "BENCH-TECH"}, run_id="run-reversed")

        specs = [
            ("OBS-SEC-PRIOR", "SEC-1", dt.date(2025, 5, 30), 100.0, utc(2025, 5, 30, 21)),
            ("OBS-SEC-EVENT", "SEC-1", dt.date(2025, 6, 2), 110.0, utc(2025, 6, 2, 21)),
            ("OBS-BM-PRIOR", "BENCH-MARKET", dt.date(2025, 5, 30), 200.0, utc(2025, 5, 30, 21)),
            ("OBS-BM-EVENT", "BENCH-MARKET", dt.date(2025, 6, 2), 204.0, utc(2025, 6, 2, 21)),
            ("OBS-SECTOR-PRIOR", "BENCH-TECH", dt.date(2025, 5, 30), 50.0, utc(2025, 5, 30, 21)),
            ("OBS-SECTOR-EVENT", "BENCH-TECH", dt.date(2025, 6, 2), 51.5, utc(2025, 6, 2, 21)),
        ]
        for obs_id, security_id, trading_date, close, available_at in specs:
            add_price(forward, obs_id, security_id, trading_date, close, publicly_available_at=available_at)
        for obs_id, security_id, trading_date, close, available_at in reversed(specs):
            add_price(reversed_bundle, obs_id, security_id, trading_date, close, publicly_available_at=available_at)

        from tests.repricing.fixtures import add_universe_snapshot
        add_universe_snapshot(
            forward, "SEC-1", "COMPANY-1", sector="TECH",
            snapshot_date=dt.date(2025, 1, 1), publicly_available_at=utc(2025, 1, 1),
        )
        add_universe_snapshot(
            reversed_bundle, "SEC-1", "COMPANY-1", sector="TECH",
            snapshot_date=dt.date(2025, 1, 1), publicly_available_at=utc(2025, 1, 1),
        )

        forward_result = forward["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
        )
        reversed_result = reversed_bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
        )

        self.assertEqual(forward_result.event_close, reversed_result.event_close)
        self.assertEqual(forward_result.prior_close, reversed_result.prior_close)
        self.assertEqual(forward_result.event_day_return, reversed_result.event_day_return)
        self.assertEqual(forward_result.market_excess_return, reversed_result.market_excess_return)
        self.assertEqual(forward_result.sector_excess_return, reversed_result.sector_excess_return)
        self.assertEqual(forward_result.classification, reversed_result.classification)
        self.assertEqual(forward_result.blocking_reason, reversed_result.blocking_reason)


class LongTermReratingInsertionOrderTests(unittest.TestCase):
    def test_reversed_insertion_order_yields_an_identical_result(self) -> None:
        forward = new_engine_bundle(run_id="run-forward")
        reversed_bundle = new_engine_bundle(run_id="run-reversed")

        specs = [
            ("OBS-CURRENT", "SEC-1", dt.date(2025, 12, 1), 200.0, utc(2025, 12, 1, 21)),
            ("OBS-6M", "SEC-1", dt.date(2025, 6, 1), 150.0, utc(2025, 6, 1, 21)),
            ("OBS-1Y", "SEC-1", dt.date(2024, 12, 1), 100.0, utc(2024, 12, 1, 21)),
        ]
        for obs_id, security_id, trading_date, close, available_at in specs:
            add_price(forward, obs_id, security_id, trading_date, close, publicly_available_at=available_at)
        for obs_id, security_id, trading_date, close, available_at in reversed(specs):
            add_price(reversed_bundle, obs_id, security_id, trading_date, close, publicly_available_at=available_at)

        as_of = utc(2025, 12, 1, 23, 0)
        forward_result = forward["engine"].evaluate_long_term_rerating(
            company_id="COMPANY-1", security_id="SEC-1", as_of=as_of,
        )
        reversed_result = reversed_bundle["engine"].evaluate_long_term_rerating(
            company_id="COMPANY-1", security_id="SEC-1", as_of=as_of,
        )

        self.assertEqual(forward_result.current_close, reversed_result.current_close)
        forward_returns = [(h.horizon, h.price_return) for h in forward_result.horizons]
        reversed_returns = [(h.horizon, h.price_return) for h in reversed_result.horizons]
        self.assertEqual(forward_returns, reversed_returns)


if __name__ == "__main__":
    unittest.main()
