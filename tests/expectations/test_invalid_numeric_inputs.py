"""Round-2 review, issue 2: invalid numeric inputs must never crash the
engine. `diluted_shares <= 0`, zero/singular discount denominators, and
non-finite (NaN/inf) values are each either an eager
ReverseDCFConfigurationError (when knowable from the assumptions alone)
or an explicit GapStatus outcome (when it only shows up in resolved
data or during the solve itself) — never a raw ZeroDivisionError or
silently-propagating NaN."""

from __future__ import annotations

import datetime as dt
import math
import unittest

from investment_engine.expectations import (
    GapStatus,
    ReverseDCFAssumptions,
    ReverseDCFConfigurationError,
    TargetVariable,
)
from investment_engine.expectations.reverse_dcf import _solve_bisection
from investment_engine.repricing.enums import PriceAdjustmentBasis
from investment_engine.repricing.prices import PriceObservation
from tests.expectations.fixtures import add_metric, add_price, new_engine_bundle, utc
from tests.point_in_time.fixtures import make_document


def _seed_fundamentals(bundle, *, shares: float = 100.0) -> None:
    add_metric(bundle, "OBS-REVENUE", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
    add_metric(bundle, "OBS-NET-DEBT", "NET_DEBT", "COMPANY-1", 500.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
    add_metric(bundle, "OBS-SHARES", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", shares, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
    add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142, publicly_available_at=utc(2025, 3, 1, 21))


def _assumptions(**overrides) -> ReverseDCFAssumptions:
    defaults = dict(
        target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=0.0, upper_bound=0.5,
        discount_rate=0.10, forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20,
        fixed_terminal_growth=0.03,
    )
    defaults.update(overrides)
    return ReverseDCFAssumptions(**defaults)


class DilutedSharesConfigurationTests(unittest.TestCase):
    def test_a_zero_diluted_shares_override_is_a_configuration_error(self) -> None:
        with self.assertRaises(ReverseDCFConfigurationError):
            _assumptions(diluted_shares_override=0.0)

    def test_a_negative_diluted_shares_override_is_a_configuration_error(self) -> None:
        with self.assertRaises(ReverseDCFConfigurationError):
            _assumptions(diluted_shares_override=-50.0)

    def test_a_positive_diluted_shares_override_is_fine(self) -> None:
        _assumptions(diluted_shares_override=100.0)  # must not raise


class DilutedSharesDataOutcomeTests(unittest.TestCase):
    def test_a_zero_resolved_diluted_shares_is_insufficient_evidence_not_a_crash(self) -> None:
        bundle = new_engine_bundle()
        _seed_fundamentals(bundle, shares=0.0)

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIsNone(gap.implied_revenue_growth)
        self.assertIn("OBS-SHARES", gap.evidence)

    def test_a_negative_resolved_diluted_shares_is_insufficient_evidence_not_a_crash(self) -> None:
        bundle = new_engine_bundle()
        _seed_fundamentals(bundle, shares=-100.0)

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIsNone(gap.implied_revenue_growth)


class DiscountRateConfigurationTests(unittest.TestCase):
    def test_discount_rate_at_minus_one_is_a_configuration_error(self) -> None:
        with self.assertRaises(ReverseDCFConfigurationError):
            _assumptions(discount_rate=-1.0, fixed_terminal_growth=-2.0)

    def test_discount_rate_below_minus_one_is_a_configuration_error(self) -> None:
        with self.assertRaises(ReverseDCFConfigurationError):
            _assumptions(discount_rate=-1.5, fixed_terminal_growth=-2.0)


class NonFiniteAssumptionTests(unittest.TestCase):
    def test_nan_discount_rate_is_a_configuration_error(self) -> None:
        with self.assertRaises(ReverseDCFConfigurationError):
            _assumptions(discount_rate=float("nan"))

    def test_infinite_fixed_fcf_margin_is_a_configuration_error(self) -> None:
        with self.assertRaises(ReverseDCFConfigurationError):
            _assumptions(fixed_fcf_margin=float("inf"))

    def test_nan_upper_bound_is_a_configuration_error(self) -> None:
        with self.assertRaises(ReverseDCFConfigurationError):
            _assumptions(upper_bound=float("nan"))

    def test_nan_revenue_override_is_a_configuration_error(self) -> None:
        with self.assertRaises(ReverseDCFConfigurationError):
            _assumptions(revenue_override=float("nan"))

    def test_infinite_market_price_override_is_a_configuration_error(self) -> None:
        with self.assertRaises(ReverseDCFConfigurationError):
            _assumptions(market_price_override=float("inf"))


class NonFiniteResolvedDataTests(unittest.TestCase):
    def test_a_nan_resolved_revenue_is_insufficient_evidence_not_a_crash(self) -> None:
        bundle = new_engine_bundle()
        add_metric(bundle, "OBS-REVENUE", "REVENUE", "COMPANY-1", float("nan"), effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-NET-DEBT", "NET_DEBT", "COMPANY-1", 500.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-SHARES", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", 100.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.0, publicly_available_at=utc(2025, 3, 1, 21))

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIsNone(gap.implied_revenue_growth)

    def test_a_nan_resolved_price_is_insufficient_evidence_not_a_crash(self) -> None:
        bundle = new_engine_bundle()
        _seed_fundamentals(bundle)
        # Directly construct a NaN-priced observation (PriceObservation's
        # own __post_init__ only checks isinstance(float), which a NaN
        # satisfies).
        bundle["documents"].add(
            make_document(
                "DOC-OBS-PRICE-NAN", "nan price record", publicly_available_at=utc(2025, 3, 5, 21),
                ingested_at=utc(2025, 3, 5, 21), recorded_at=utc(2025, 3, 5, 21),
            )
        )
        nan_price = PriceObservation(
            observation_id="OBS-PRICE-NAN", security_id="SEC-1", trading_date=dt.date(2025, 3, 5),
            close_price=float("nan"), adjustment_basis=PriceAdjustmentBasis.SPLIT_AND_DIVIDEND_ADJUSTED,
            publicly_available_at=utc(2025, 3, 5, 21), ingested_at=utc(2025, 3, 5, 21), recorded_at=utc(2025, 3, 5, 21),
            source_id="DOC-OBS-PRICE-NAN",
        )
        bundle["prices"].add(nan_price)

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 6), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIsNone(gap.implied_revenue_growth)


class SolverNumericalErrorTests(unittest.TestCase):
    """Direct unit tests on the generic bisection helper — the real DCF
    model is analytically well-behaved given validated assumptions, so
    these artificial functions exist to prove the safety net itself
    works, independent of whether the real model can ever trigger it."""

    def test_a_function_that_raises_zero_division_is_a_numerical_error(self) -> None:
        def divides_by_x(x: float) -> float:
            return 1.0 / x

        solved_x, status, diagnostics = _solve_bisection(
            divides_by_x, lower=-1.0, upper=1.0, target_value=0.5, tolerance=1e-6, max_iterations=50,
            monotonicity_check_points=5,
        )
        self.assertIsNone(solved_x)
        self.assertEqual(status, GapStatus.NUMERICAL_ERROR)
        self.assertFalse(diagnostics.converged)

    def test_a_function_returning_nan_is_a_numerical_error(self) -> None:
        solved_x, status, diagnostics = _solve_bisection(
            lambda x: float("nan"), lower=0.0, upper=1.0, target_value=0.5, tolerance=1e-6, max_iterations=50,
            monotonicity_check_points=5,
        )
        self.assertIsNone(solved_x)
        self.assertEqual(status, GapStatus.NUMERICAL_ERROR)

    def test_a_function_returning_infinity_is_a_numerical_error(self) -> None:
        solved_x, status, diagnostics = _solve_bisection(
            lambda x: float("inf") if x > 0.5 else x, lower=0.0, upper=1.0, target_value=0.9,
            tolerance=1e-6, max_iterations=50, monotonicity_check_points=5,
        )
        self.assertIsNone(solved_x)
        self.assertEqual(status, GapStatus.NUMERICAL_ERROR)

    def test_a_function_that_only_blows_up_mid_bisection_is_still_caught(self) -> None:
        # Well-behaved at both endpoints and across the monotonicity
        # sample grid, but raises exactly at a midpoint the bisection
        # loop itself will visit.
        def trap(x: float) -> float:
            if abs(x - 0.375) < 1e-9:
                raise ZeroDivisionError("boom")
            return x

        solved_x, status, diagnostics = _solve_bisection(
            trap, lower=0.0, upper=1.0, target_value=0.375, tolerance=1e-12, max_iterations=50,
            monotonicity_check_points=3,
        )
        self.assertIsNone(solved_x)
        self.assertEqual(status, GapStatus.NUMERICAL_ERROR)


if __name__ == "__main__":
    unittest.main()
