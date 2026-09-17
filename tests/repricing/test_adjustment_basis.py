"""Round-5 decision 6: unknown or unadjusted prices cannot produce normal
repricing output, and a corroborating group that disagrees on its own
adjustment basis is itself unusable.

Round-6 review, issue 4: a security return and its benchmark return must
be computed on the SAME adjustment basis before being diffed into an
excess return — comparing a dividend-adjusted security return against a
price-only-adjusted benchmark return is not methodologically valid even
though each individual return is itself "suitable"."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.repricing import PriceAdjustmentBasis, RepricingBlockingReason, RepricingClassification
from tests.repricing.fixtures import add_price, new_engine_bundle, utc


class UnsuitableAdjustmentBasisTests(unittest.TestCase):
    def test_unadjusted_event_day_price_blocks_normal_output(self) -> None:
        bundle = new_engine_bundle()
        add_price(bundle, "OBS-PRIOR", "SEC-1", dt.date(2025, 5, 30), 100.0, publicly_available_at=utc(2025, 5, 30, 21))
        add_price(
            bundle, "OBS-EVENT", "SEC-1", dt.date(2025, 6, 2), 110.0,
            publicly_available_at=utc(2025, 6, 2, 21), adjustment_basis=PriceAdjustmentBasis.UNADJUSTED,
        )

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
        )

        self.assertEqual(result.classification, RepricingClassification.UNKNOWN)
        self.assertEqual(result.blocking_reason, RepricingBlockingReason.UNSUITABLE_PRICE_ADJUSTMENT_BASIS)
        self.assertIsNone(result.event_day_return)

    def test_unknown_adjustment_basis_blocks_normal_output(self) -> None:
        bundle = new_engine_bundle()
        add_price(
            bundle, "OBS-PRIOR", "SEC-1", dt.date(2025, 5, 30), 100.0,
            publicly_available_at=utc(2025, 5, 30, 21), adjustment_basis=PriceAdjustmentBasis.UNKNOWN,
        )
        add_price(bundle, "OBS-EVENT", "SEC-1", dt.date(2025, 6, 2), 110.0, publicly_available_at=utc(2025, 6, 2, 21))

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
        )

        self.assertEqual(result.blocking_reason, RepricingBlockingReason.UNSUITABLE_PRICE_ADJUSTMENT_BASIS)

    def test_split_adjusted_only_is_still_suitable(self) -> None:
        bundle = new_engine_bundle()
        add_price(
            bundle, "OBS-PRIOR", "SEC-1", dt.date(2025, 5, 30), 100.0,
            publicly_available_at=utc(2025, 5, 30, 21), adjustment_basis=PriceAdjustmentBasis.SPLIT_ADJUSTED_ONLY,
        )
        add_price(
            bundle, "OBS-EVENT", "SEC-1", dt.date(2025, 6, 2), 110.0,
            publicly_available_at=utc(2025, 6, 2, 21), adjustment_basis=PriceAdjustmentBasis.SPLIT_ADJUSTED_ONLY,
        )

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
        )

        self.assertIsNone(result.blocking_reason)
        self.assertAlmostEqual(result.event_day_return, 0.10)


class InconsistentAdjustmentBasisWithinAGroupTests(unittest.TestCase):
    def test_two_corroborating_agreeing_prices_with_different_bases_are_unusable(self) -> None:
        bundle = new_engine_bundle()
        add_price(bundle, "OBS-PRIOR", "SEC-1", dt.date(2025, 5, 30), 100.0, publicly_available_at=utc(2025, 5, 30, 21))
        # Both claim the same 110.0 value (agree on VALUE) but declare
        # different adjustment bases — the group itself is unusable
        # regardless of which observation_id sorts first.
        add_price(
            bundle, "OBS-EVENT-A", "SEC-1", dt.date(2025, 6, 2), 110.0,
            publicly_available_at=utc(2025, 6, 2, 21), adjustment_basis=PriceAdjustmentBasis.SPLIT_AND_DIVIDEND_ADJUSTED,
        )
        add_price(
            bundle, "OBS-EVENT-B", "SEC-1", dt.date(2025, 6, 2), 110.0,
            publicly_available_at=utc(2025, 6, 2, 22), adjustment_basis=PriceAdjustmentBasis.UNADJUSTED,
        )

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
        )

        self.assertEqual(result.blocking_reason, RepricingBlockingReason.INCONSISTENT_PRICE_ADJUSTMENT_BASIS)


class IncompatibleBasisBetweenSecurityAndBenchmarkTests(unittest.TestCase):
    def test_a_benchmark_on_a_different_basis_than_the_security_blocks_market_excess(self) -> None:
        bundle = new_engine_bundle()
        add_price(
            bundle, "OBS-SEC-PRIOR", "SEC-1", dt.date(2025, 5, 30), 100.0,
            publicly_available_at=utc(2025, 5, 30, 21), adjustment_basis=PriceAdjustmentBasis.SPLIT_AND_DIVIDEND_ADJUSTED,
        )
        add_price(
            bundle, "OBS-SEC-EVENT", "SEC-1", dt.date(2025, 6, 2), 110.0,
            publicly_available_at=utc(2025, 6, 2, 21), adjustment_basis=PriceAdjustmentBasis.SPLIT_AND_DIVIDEND_ADJUSTED,
        )
        # Benchmark is internally suitable and consistent — just on a
        # DIFFERENT basis than the security.
        add_price(
            bundle, "OBS-BM-PRIOR", "BENCH-MARKET", dt.date(2025, 5, 30), 200.0,
            publicly_available_at=utc(2025, 5, 30, 21), adjustment_basis=PriceAdjustmentBasis.SPLIT_ADJUSTED_ONLY,
        )
        add_price(
            bundle, "OBS-BM-EVENT", "BENCH-MARKET", dt.date(2025, 6, 2), 204.0,
            publicly_available_at=utc(2025, 6, 2, 21), adjustment_basis=PriceAdjustmentBasis.SPLIT_ADJUSTED_ONLY,
        )

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
        )

        self.assertIsNotNone(result.event_day_return)  # the security's own return is unaffected
        self.assertIsNone(result.market_excess_return)
        self.assertEqual(
            result.market_excess_blocking_reason, RepricingBlockingReason.INCOMPATIBLE_ADJUSTMENT_BASIS
        )

    def test_a_matching_basis_between_security_and_benchmark_computes_normally(self) -> None:
        bundle = new_engine_bundle()
        for obs_id, security_id, value in (
            ("OBS-SEC-PRIOR", "SEC-1", 100.0), ("OBS-SEC-EVENT", "SEC-1", 110.0),
            ("OBS-BM-PRIOR", "BENCH-MARKET", 200.0), ("OBS-BM-EVENT", "BENCH-MARKET", 204.0),
        ):
            trading_date = dt.date(2025, 5, 30) if "PRIOR" in obs_id else dt.date(2025, 6, 2)
            available_at = utc(2025, 5, 30, 21) if "PRIOR" in obs_id else utc(2025, 6, 2, 21)
            add_price(
                bundle, obs_id, security_id, trading_date, value, publicly_available_at=available_at,
                adjustment_basis=PriceAdjustmentBasis.SPLIT_ADJUSTED_ONLY,
            )

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
        )

        self.assertIsNone(result.market_excess_blocking_reason)
        self.assertIsNotNone(result.market_excess_return)


class SecurityOwnPricePairBasisCompatibilityTests(unittest.TestCase):
    """Round-7 review: every security-price pair compared within a single
    return (not just security-vs-benchmark) must share an adjustment
    basis: event/prior, event/1d, event/5d, and (for §23) current/horizon."""

    def test_event_and_prior_basis_mismatch_blocks_the_whole_evaluation(self) -> None:
        bundle = new_engine_bundle()
        add_price(
            bundle, "OBS-PRIOR", "SEC-1", dt.date(2025, 5, 30), 100.0,
            publicly_available_at=utc(2025, 5, 30, 21), adjustment_basis=PriceAdjustmentBasis.SPLIT_ADJUSTED_ONLY,
        )
        add_price(
            bundle, "OBS-EVENT", "SEC-1", dt.date(2025, 6, 2), 110.0,
            publicly_available_at=utc(2025, 6, 2, 21), adjustment_basis=PriceAdjustmentBasis.SPLIT_AND_DIVIDEND_ADJUSTED,
        )

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
        )

        self.assertEqual(result.classification, RepricingClassification.UNKNOWN)
        self.assertEqual(result.blocking_reason, RepricingBlockingReason.INCOMPATIBLE_ADJUSTMENT_BASIS)
        self.assertIsNone(result.event_day_return)
        self.assertIsNone(result.event_close)
        self.assertIsNone(result.prior_close)

    def test_one_day_basis_mismatch_leaves_only_that_field_blocked(self) -> None:
        bundle = new_engine_bundle()
        add_price(
            bundle, "OBS-PRIOR", "SEC-1", dt.date(2025, 5, 30), 100.0,
            publicly_available_at=utc(2025, 5, 30, 21), adjustment_basis=PriceAdjustmentBasis.SPLIT_AND_DIVIDEND_ADJUSTED,
        )
        add_price(
            bundle, "OBS-EVENT", "SEC-1", dt.date(2025, 6, 2), 110.0,
            publicly_available_at=utc(2025, 6, 2, 21), adjustment_basis=PriceAdjustmentBasis.SPLIT_AND_DIVIDEND_ADJUSTED,
        )
        # 1-day session (6/3) is on a DIFFERENT basis than the event close.
        add_price(
            bundle, "OBS-1D", "SEC-1", dt.date(2025, 6, 3), 111.0,
            publicly_available_at=utc(2025, 6, 3, 21), adjustment_basis=PriceAdjustmentBasis.SPLIT_ADJUSTED_ONLY,
        )

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
        )

        # The event/prior return is unaffected — it never referenced 1D.
        self.assertIsNone(result.blocking_reason)
        self.assertIsNotNone(result.event_day_return)
        self.assertIsNone(result.one_day_return)
        self.assertEqual(result.one_day_blocking_reason, RepricingBlockingReason.INCOMPATIBLE_ADJUSTMENT_BASIS)

    def test_five_day_basis_mismatch_leaves_only_that_field_blocked(self) -> None:
        bundle = new_engine_bundle()
        add_price(
            bundle, "OBS-PRIOR", "SEC-1", dt.date(2025, 5, 30), 100.0,
            publicly_available_at=utc(2025, 5, 30, 21), adjustment_basis=PriceAdjustmentBasis.SPLIT_AND_DIVIDEND_ADJUSTED,
        )
        add_price(
            bundle, "OBS-EVENT", "SEC-1", dt.date(2025, 6, 2), 110.0,
            publicly_available_at=utc(2025, 6, 2, 21), adjustment_basis=PriceAdjustmentBasis.SPLIT_AND_DIVIDEND_ADJUSTED,
        )
        # 5-session-later date (6/9) is individually suitable but on a
        # DIFFERENT basis than the event close.
        add_price(
            bundle, "OBS-5D", "SEC-1", dt.date(2025, 6, 9), 120.0,
            publicly_available_at=utc(2025, 6, 9, 21), adjustment_basis=PriceAdjustmentBasis.SPLIT_ADJUSTED_ONLY,
        )

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
        )

        self.assertIsNone(result.blocking_reason)
        self.assertIsNotNone(result.event_day_return)
        self.assertIsNone(result.five_day_return)
        self.assertEqual(result.five_day_blocking_reason, RepricingBlockingReason.INCOMPATIBLE_ADJUSTMENT_BASIS)

    def test_matching_bases_across_event_prior_1d_5d_compute_normally(self) -> None:
        bundle = new_engine_bundle()
        for obs_id, trading_date, available_at, value in (
            ("OBS-PRIOR", dt.date(2025, 5, 30), utc(2025, 5, 30, 21), 100.0),
            ("OBS-EVENT", dt.date(2025, 6, 2), utc(2025, 6, 2, 21), 110.0),
            ("OBS-1D", dt.date(2025, 6, 3), utc(2025, 6, 3, 21), 111.0),
            ("OBS-5D", dt.date(2025, 6, 9), utc(2025, 6, 9, 21), 115.0),
        ):
            add_price(
                bundle, obs_id, "SEC-1", trading_date, value,
                publicly_available_at=available_at,
                adjustment_basis=PriceAdjustmentBasis.SPLIT_ADJUSTED_ONLY,
            )

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
        )

        self.assertIsNone(result.blocking_reason)
        self.assertIsNone(result.one_day_blocking_reason)
        self.assertIsNone(result.five_day_blocking_reason)
        self.assertIsNotNone(result.event_day_return)
        self.assertIsNotNone(result.one_day_return)
        self.assertIsNotNone(result.five_day_return)


if __name__ == "__main__":
    unittest.main()
