"""Round-5 decision 3: every §23 horizon (6m/1y/3y/5y) is implemented."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.repricing import PriceAdjustmentBasis, RepricingBlockingReason, RerateHorizon
from tests.repricing.fixtures import add_price, new_engine_bundle, utc


class AllFourHorizonsTests(unittest.TestCase):
    def test_all_four_horizons_are_present_and_computed_when_history_exists(self) -> None:
        bundle = new_engine_bundle()
        as_of = utc(2025, 12, 1, 23, 0)
        current_date = dt.date(2025, 12, 1)
        add_price(bundle, "OBS-CURRENT", "SEC-1", current_date, 200.0, publicly_available_at=utc(2025, 12, 1, 21))
        # 6 months before 2025-12-01 = 2025-06-01, a Sunday -> nearest
        # session on/before is Friday 2025-05-30.
        add_price(bundle, "OBS-6M", "SEC-1", dt.date(2025, 5, 30), 150.0, publicly_available_at=utc(2025, 5, 30, 21))
        # 1 year before = 2024-12-01, a Sunday -> nearest session on/before
        # is Friday 2024-11-29.
        add_price(bundle, "OBS-1Y", "SEC-1", dt.date(2024, 11, 29), 100.0, publicly_available_at=utc(2024, 11, 29, 21))
        # 3 years before = 2022-12-01 (a Thursday, itself a session).
        add_price(bundle, "OBS-3Y", "SEC-1", dt.date(2022, 12, 1), 80.0, publicly_available_at=utc(2022, 12, 1, 21))
        # 5 years before = 2020-12-01 (a Tuesday, itself a session).
        add_price(bundle, "OBS-5Y", "SEC-1", dt.date(2020, 12, 1), 40.0, publicly_available_at=utc(2020, 12, 1, 21))

        result = bundle["engine"].evaluate_long_term_rerating(
            company_id="COMPANY-1", security_id="SEC-1", as_of=as_of,
        )

        self.assertEqual([h.horizon for h in result.horizons], list(RerateHorizon))
        by_horizon = {h.horizon: h for h in result.horizons}

        self.assertEqual(by_horizon[RerateHorizon.SIX_MONTHS].resolved_date, dt.date(2025, 5, 30))
        self.assertAlmostEqual(by_horizon[RerateHorizon.SIX_MONTHS].price_return, 200.0 / 150.0 - 1.0)

        self.assertEqual(by_horizon[RerateHorizon.ONE_YEAR].resolved_date, dt.date(2024, 11, 29))
        self.assertAlmostEqual(by_horizon[RerateHorizon.ONE_YEAR].price_return, 200.0 / 100.0 - 1.0)

        self.assertEqual(by_horizon[RerateHorizon.THREE_YEARS].resolved_date, dt.date(2022, 12, 1))
        self.assertAlmostEqual(by_horizon[RerateHorizon.THREE_YEARS].price_return, 200.0 / 80.0 - 1.0)

        self.assertEqual(by_horizon[RerateHorizon.FIVE_YEARS].resolved_date, dt.date(2020, 12, 1))
        self.assertAlmostEqual(by_horizon[RerateHorizon.FIVE_YEARS].price_return, 200.0 / 40.0 - 1.0)

        for horizon_return in result.horizons:
            self.assertIsNone(horizon_return.blocking_reason)

    def test_a_horizon_with_no_history_that_far_back_is_insufficient_price_history(self) -> None:
        bundle = new_engine_bundle()
        as_of = utc(2025, 12, 1, 23, 0)
        # Only 3 months of history — none of the four horizons can resolve.
        add_price(bundle, "OBS-CURRENT", "SEC-1", dt.date(2025, 12, 1), 200.0, publicly_available_at=utc(2025, 12, 1, 21))
        add_price(bundle, "OBS-RECENT", "SEC-1", dt.date(2025, 9, 1), 180.0, publicly_available_at=utc(2025, 9, 1, 21))

        result = bundle["engine"].evaluate_long_term_rerating(
            company_id="COMPANY-1", security_id="SEC-1", as_of=as_of,
        )

        for horizon_return in result.horizons:
            self.assertIsNone(horizon_return.price_return)
            self.assertEqual(horizon_return.blocking_reason, RepricingBlockingReason.INSUFFICIENT_PRICE_HISTORY)

    def test_nearest_available_price_at_or_before_the_horizon_cutoff_is_used(self) -> None:
        bundle = new_engine_bundle()
        as_of = utc(2025, 12, 1, 23, 0)
        add_price(bundle, "OBS-CURRENT", "SEC-1", dt.date(2025, 12, 1), 200.0, publicly_available_at=utc(2025, 12, 1, 21))
        # No price exactly on 2025-06-01 (the 6-month cutoff); nearest
        # available ON OR BEFORE it is 2025-05-28.
        add_price(bundle, "OBS-NEAR-6M", "SEC-1", dt.date(2025, 5, 28), 150.0, publicly_available_at=utc(2025, 5, 28, 21))
        # A LATER price than the cutoff must NOT be used (would leak).
        add_price(bundle, "OBS-AFTER-6M", "SEC-1", dt.date(2025, 6, 5), 999.0, publicly_available_at=utc(2025, 6, 5, 21))

        result = bundle["engine"].evaluate_long_term_rerating(
            company_id="COMPANY-1", security_id="SEC-1", as_of=as_of,
        )

        six_month = next(h for h in result.horizons if h.horizon == RerateHorizon.SIX_MONTHS)
        self.assertEqual(six_month.resolved_date, dt.date(2025, 5, 28))
        self.assertAlmostEqual(six_month.price_return, 200.0 / 150.0 - 1.0)


class StalePriceToleranceTests(unittest.TestCase):
    """Round-6 review, issue 3: a stale price beyond the explicit
    tolerance window must not satisfy a nearer long-term horizon."""

    def test_a_price_far_beyond_the_tolerance_window_is_insufficient_history(self) -> None:
        bundle = new_engine_bundle(long_term_horizon_tolerance_sessions=5)
        as_of = utc(2025, 12, 1, 23, 0)
        add_price(bundle, "OBS-CURRENT", "SEC-1", dt.date(2025, 12, 1), 200.0, publicly_available_at=utc(2025, 12, 1, 21))
        # The 6-month target resolves to Friday 2025-05-30 on the
        # calendar. The nearest actual price is over a month (>20
        # sessions) earlier — far beyond a 5-session tolerance.
        add_price(bundle, "OBS-STALE", "SEC-1", dt.date(2025, 4, 1), 150.0, publicly_available_at=utc(2025, 4, 1, 21))

        result = bundle["engine"].evaluate_long_term_rerating(
            company_id="COMPANY-1", security_id="SEC-1", as_of=as_of,
        )

        six_month = next(h for h in result.horizons if h.horizon == RerateHorizon.SIX_MONTHS)
        self.assertIsNone(six_month.price_return)
        self.assertEqual(six_month.blocking_reason, RepricingBlockingReason.INSUFFICIENT_PRICE_HISTORY)

    def test_the_same_stale_price_is_usable_with_a_wider_configured_tolerance(self) -> None:
        # The tolerance is caller-configured (framework measures, caller
        # supplies the threshold) — the SAME data that was rejected above
        # is accepted when the caller explicitly widens the window.
        bundle = new_engine_bundle(long_term_horizon_tolerance_sessions=45)
        as_of = utc(2025, 12, 1, 23, 0)
        add_price(bundle, "OBS-CURRENT", "SEC-1", dt.date(2025, 12, 1), 200.0, publicly_available_at=utc(2025, 12, 1, 21))
        add_price(bundle, "OBS-STALE", "SEC-1", dt.date(2025, 4, 1), 150.0, publicly_available_at=utc(2025, 4, 1, 21))

        result = bundle["engine"].evaluate_long_term_rerating(
            company_id="COMPANY-1", security_id="SEC-1", as_of=as_of,
        )

        six_month = next(h for h in result.horizons if h.horizon == RerateHorizon.SIX_MONTHS)
        self.assertEqual(six_month.resolved_date, dt.date(2025, 4, 1))
        self.assertAlmostEqual(six_month.price_return, 200.0 / 150.0 - 1.0)
        self.assertIsNone(six_month.blocking_reason)

    def test_the_current_reference_price_is_also_tolerance_bounded(self) -> None:
        # The same staleness protection applies to the "current" reference
        # price, not just the historical horizons.
        bundle = new_engine_bundle(long_term_horizon_tolerance_sessions=3)
        as_of = utc(2025, 12, 1, 23, 0)
        # No price anywhere near as_of — the nearest is over a month old.
        add_price(bundle, "OBS-OLD", "SEC-1", dt.date(2025, 10, 1), 190.0, publicly_available_at=utc(2025, 10, 1, 21))

        result = bundle["engine"].evaluate_long_term_rerating(
            company_id="COMPANY-1", security_id="SEC-1", as_of=as_of,
        )

        self.assertIsNone(result.current_close)
        self.assertIsNone(result.current_session_date)
        for horizon_return in result.horizons:
            self.assertEqual(horizon_return.blocking_reason, RepricingBlockingReason.INSUFFICIENT_PRICE_HISTORY)


class PerHorizonSectorResolutionTests(unittest.TestCase):
    """Round-6 review, issue 5: sector membership and its benchmark must
    be resolved AT EACH HORIZON's own point in time, not at "current"."""

    def test_each_horizon_resolves_its_own_sector_and_benchmark(self) -> None:
        from tests.repricing.fixtures import add_universe_snapshot

        bundle = new_engine_bundle(sector_benchmark_security_ids={"OLD_SECTOR": "BENCH-OLD", "NEW_SECTOR": "BENCH-NEW"})
        as_of = utc(2025, 12, 1, 23, 0)

        # Current price and a 6-month-ago price -> both under NEW_SECTOR.
        add_price(bundle, "OBS-CURRENT", "SEC-1", dt.date(2025, 12, 1), 200.0, publicly_available_at=utc(2025, 12, 1, 21))
        add_price(bundle, "OBS-6M", "SEC-1", dt.date(2025, 5, 30), 150.0, publicly_available_at=utc(2025, 5, 30, 21))
        # A 5-year-ago price -> back when the company was under OLD_SECTOR.
        add_price(bundle, "OBS-5Y", "SEC-1", dt.date(2020, 12, 1), 40.0, publicly_available_at=utc(2020, 12, 1, 21))

        # Sector reclassified from OLD_SECTOR to NEW_SECTOR partway through.
        add_universe_snapshot(
            bundle, "SEC-1", "COMPANY-1", sector="OLD_SECTOR",
            snapshot_date=dt.date(2018, 1, 1), publicly_available_at=utc(2018, 1, 1),
        )
        add_universe_snapshot(
            bundle, "SEC-1", "COMPANY-1", sector="NEW_SECTOR",
            snapshot_date=dt.date(2023, 1, 1), publicly_available_at=utc(2023, 1, 1),
        )

        # Benchmark prices for both sector benchmarks, at both dates.
        for sec_id, price_5y, price_6m in (("BENCH-OLD", 20.0, None), ("BENCH-NEW", None, 75.0)):
            if price_5y is not None:
                add_price(bundle, f"OBS-{sec_id}-5Y", sec_id, dt.date(2020, 12, 1), price_5y, publicly_available_at=utc(2020, 12, 1, 21))
                add_price(bundle, f"OBS-{sec_id}-CURRENT", sec_id, dt.date(2025, 12, 1), 30.0, publicly_available_at=utc(2025, 12, 1, 21))
            if price_6m is not None:
                add_price(bundle, f"OBS-{sec_id}-6M", sec_id, dt.date(2025, 5, 30), price_6m, publicly_available_at=utc(2025, 5, 30, 21))
                add_price(bundle, f"OBS-{sec_id}-CURRENT", sec_id, dt.date(2025, 12, 1), 80.0, publicly_available_at=utc(2025, 12, 1, 21))

        result = bundle["engine"].evaluate_long_term_rerating(
            company_id="COMPANY-1", security_id="SEC-1", as_of=as_of,
        )

        by_horizon = {h.horizon: h for h in result.horizons}
        six_month = by_horizon[RerateHorizon.SIX_MONTHS]
        five_year = by_horizon[RerateHorizon.FIVE_YEARS]

        self.assertEqual(six_month.sector, "NEW_SECTOR")
        self.assertEqual(six_month.sector_benchmark_security_id, "BENCH-NEW")
        self.assertIsNotNone(six_month.sector_excess_return)

        self.assertEqual(five_year.sector, "OLD_SECTOR")
        self.assertEqual(five_year.sector_benchmark_security_id, "BENCH-OLD")
        self.assertIsNotNone(five_year.sector_excess_return)

        # The two horizons legitimately used DIFFERENT benchmarks.
        self.assertNotEqual(six_month.sector_benchmark_security_id, five_year.sector_benchmark_security_id)


class CurrentAndHorizonBasisCompatibilityTests(unittest.TestCase):
    """Round-7 review: the "current" close and each long-term horizon's
    close must share an adjustment basis before being diffed into a
    price_return."""

    def test_a_horizon_on_a_different_basis_than_current_is_blocked(self) -> None:
        bundle = new_engine_bundle()
        as_of = utc(2025, 12, 1, 23, 0)
        add_price(
            bundle, "OBS-CURRENT", "SEC-1", dt.date(2025, 12, 1), 200.0,
            publicly_available_at=utc(2025, 12, 1, 21), adjustment_basis=PriceAdjustmentBasis.SPLIT_AND_DIVIDEND_ADJUSTED,
        )
        # 6-month horizon resolves to 2025-05-30 — individually suitable
        # but on a DIFFERENT basis than "current".
        add_price(
            bundle, "OBS-6M", "SEC-1", dt.date(2025, 5, 30), 150.0,
            publicly_available_at=utc(2025, 5, 30, 21), adjustment_basis=PriceAdjustmentBasis.SPLIT_ADJUSTED_ONLY,
        )
        # 1-year horizon matches current's basis, so it should compute normally.
        add_price(
            bundle, "OBS-1Y", "SEC-1", dt.date(2024, 11, 29), 100.0,
            publicly_available_at=utc(2024, 11, 29, 21), adjustment_basis=PriceAdjustmentBasis.SPLIT_AND_DIVIDEND_ADJUSTED,
        )

        result = bundle["engine"].evaluate_long_term_rerating(
            company_id="COMPANY-1", security_id="SEC-1", as_of=as_of,
        )

        by_horizon = {h.horizon: h for h in result.horizons}
        six_month = by_horizon[RerateHorizon.SIX_MONTHS]
        one_year = by_horizon[RerateHorizon.ONE_YEAR]

        self.assertIsNone(six_month.price_return)
        self.assertEqual(six_month.blocking_reason, RepricingBlockingReason.INCOMPATIBLE_ADJUSTMENT_BASIS)
        self.assertIsNone(six_month.market_excess_return)
        self.assertIsNone(six_month.sector_excess_return)

        self.assertIsNotNone(one_year.price_return)
        self.assertIsNone(one_year.blocking_reason)


if __name__ == "__main__":
    unittest.main()
