"""A revenue/net_debt/shares/price fact published after `as_of` must never
affect a reverse-DCF evaluation."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.expectations import GapStatus, ReverseDCFAssumptions, TargetVariable
from tests.expectations.fixtures import add_metric, add_price, new_engine_bundle, utc


def _assumptions() -> ReverseDCFAssumptions:
    return ReverseDCFAssumptions(
        target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=0.0, upper_bound=0.5,
        discount_rate=0.10, forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20,
        fixed_terminal_growth=0.03,
    )


class FutureFactExclusionTests(unittest.TestCase):
    def test_a_future_revenue_restatement_does_not_leak_into_the_solve(self) -> None:
        bundle = new_engine_bundle()
        add_metric(
            bundle, "OBS-REVENUE-ORIGINAL", "REVENUE", "COMPANY-1", 1000.0,
            effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1),
        )
        # A restated, much larger revenue figure published LATER.
        add_metric(
            bundle, "OBS-REVENUE-RESTATED", "REVENUE", "COMPANY-1", 5000.0,
            effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 6, 1),
            claim_id="CLAIM-REVENUE-Q4-2024",
        )
        add_metric(
            bundle, "OBS-NET-DEBT", "NET_DEBT", "COMPANY-1", 500.0,
            effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1),
        )
        add_metric(
            bundle, "OBS-SHARES", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", 100.0,
            effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1),
        )
        add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142, publicly_available_at=utc(2025, 3, 1, 21))

        # Query as_of is BEFORE the restatement becomes public.
        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertAlmostEqual(gap.implied_revenue_growth, 0.10, places=5)
        self.assertEqual(gap.assumptions["base_revenue"], 1000.0)
        self.assertNotIn("OBS-REVENUE-RESTATED", gap.evidence)

    def test_a_future_price_does_not_leak_into_market_price(self) -> None:
        bundle = new_engine_bundle()
        add_metric(
            bundle, "OBS-REVENUE", "REVENUE", "COMPANY-1", 1000.0,
            effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1),
        )
        add_metric(
            bundle, "OBS-NET-DEBT", "NET_DEBT", "COMPANY-1", 500.0,
            effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1),
        )
        add_metric(
            bundle, "OBS-SHARES", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", 100.0,
            effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1),
        )
        add_price(bundle, "OBS-PRICE-EARLY", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142, publicly_available_at=utc(2025, 3, 1, 21))
        add_price(bundle, "OBS-PRICE-FUTURE", "SEC-1", dt.date(2025, 6, 1), 999.0, publicly_available_at=utc(2025, 6, 1, 21))

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.market_price, 34.42857142857142)
        self.assertEqual(gap.market_price_source_id, "OBS-PRICE-EARLY")


if __name__ == "__main__":
    unittest.main()
