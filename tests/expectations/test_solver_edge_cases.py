"""Solver edge cases: no solution in bounds, non-convergence, ambiguous
(non-monotonic) functions, and eager configuration-error validation."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.expectations import (
    GapStatus,
    ReverseDCFAssumptions,
    ReverseDCFConfigurationError,
    TargetVariable,
)
from investment_engine.expectations.reverse_dcf import _solve_bisection
from tests.expectations.fixtures import add_metric, add_price, new_engine_bundle, utc


def _seed_basics(bundle, market_price: float) -> None:
    add_metric(bundle, "OBS-REVENUE", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
    add_metric(bundle, "OBS-NET-DEBT", "NET_DEBT", "COMPANY-1", 500.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
    add_metric(bundle, "OBS-SHARES", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", 100.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
    add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), market_price, publicly_available_at=utc(2025, 3, 1, 21))


class NoSolutionInBoundsTests(unittest.TestCase):
    def test_a_market_price_below_the_lower_bounds_implied_value_is_no_solution_below(self) -> None:
        bundle = new_engine_bundle()
        # At g=0.0 the implied price is already ~20.85 (see design notes);
        # a market price far below that cannot be reproduced by any g>=0.
        _seed_basics(bundle, market_price=5.0)
        assumptions = ReverseDCFAssumptions(
            target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=0.0, upper_bound=0.5,
            discount_rate=0.10, forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20,
            fixed_terminal_growth=0.03,
        )
        gap = bundle["engine"].evaluate(company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=assumptions)

        self.assertEqual(gap.gap_status, GapStatus.NO_SOLUTION_BELOW_LOWER_BOUND)
        self.assertIsNone(gap.implied_revenue_growth)
        self.assertIsNone(gap.solved_variable)
        self.assertFalse(gap.uncertainty.converged)

    def test_a_market_price_above_the_upper_bounds_implied_value_is_no_solution_above(self) -> None:
        bundle = new_engine_bundle()
        # At g=0.5 the implied price is well below 500; nothing in [0, 0.5]
        # can reach a market price of 500.
        _seed_basics(bundle, market_price=500.0)
        assumptions = ReverseDCFAssumptions(
            target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=0.0, upper_bound=0.5,
            discount_rate=0.10, forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20,
            fixed_terminal_growth=0.03,
        )
        gap = bundle["engine"].evaluate(company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=assumptions)

        self.assertEqual(gap.gap_status, GapStatus.NO_SOLUTION_ABOVE_UPPER_BOUND)
        self.assertIsNone(gap.implied_revenue_growth)


class BisectionHelperUnitTests(unittest.TestCase):
    """Directly exercises the generic `_solve_bisection` helper with
    artificial functions to prove the safety mechanisms work, independent
    of whether the real DCF model can ever actually trigger them."""

    def test_a_constant_function_is_non_convergent(self) -> None:
        solved_x, status, diagnostics = _solve_bisection(
            lambda x: 42.0, lower=0.0, upper=1.0, target_value=10.0, tolerance=1e-6, max_iterations=50,
            monotonicity_check_points=5,
        )
        self.assertIsNone(solved_x)
        self.assertEqual(status, GapStatus.NON_CONVERGENT)
        self.assertFalse(diagnostics.converged)

    def test_a_non_monotonic_function_is_ambiguous(self) -> None:
        # A parabola peaking off-center: net direction from endpoint to
        # endpoint is decreasing (f(0)=0.91, f(1)=0.51), but the function
        # rises first — a genuine monotonicity violation, and (unlike a
        # symmetric bump) the endpoints are NOT equal, so this exercises
        # the monotonicity check itself rather than the separate
        # constant-function check.
        def hump(x: float) -> float:
            return -((x - 0.3) ** 2) + 1.0

        solved_x, status, diagnostics = _solve_bisection(
            hump, lower=0.0, upper=1.0, target_value=0.999, tolerance=1e-6, max_iterations=50,
            monotonicity_check_points=9,
        )
        self.assertIsNone(solved_x)
        self.assertEqual(status, GapStatus.AMBIGUOUS_SOLUTION)

    def test_an_artificially_tiny_max_iterations_is_non_convergent(self) -> None:
        # A genuinely solvable, monotonic function, but starved of
        # iterations relative to the requested tolerance.
        solved_x, status, diagnostics = _solve_bisection(
            lambda x: x, lower=0.0, upper=1.0, target_value=0.33333333, tolerance=1e-12, max_iterations=1,
            monotonicity_check_points=3,
        )
        self.assertIsNone(solved_x)
        self.assertEqual(status, GapStatus.NON_CONVERGENT)
        self.assertEqual(diagnostics.iterations_used, 1)

    def test_a_solvable_function_converges(self) -> None:
        solved_x, status, diagnostics = _solve_bisection(
            lambda x: x * 2.0, lower=0.0, upper=10.0, target_value=6.0, tolerance=1e-9, max_iterations=100,
            monotonicity_check_points=5,
        )
        self.assertEqual(status, GapStatus.SOLVED)
        self.assertAlmostEqual(solved_x, 3.0, places=6)
        self.assertTrue(diagnostics.converged)


class ConfigurationErrorTests(unittest.TestCase):
    def test_lower_bound_at_or_above_upper_bound_is_a_configuration_error(self) -> None:
        with self.assertRaises(ReverseDCFConfigurationError):
            ReverseDCFAssumptions(
                target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=0.5, upper_bound=0.5,
                discount_rate=0.10, forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20,
                fixed_terminal_growth=0.03,
            )

    def test_terminal_growth_at_or_above_discount_rate_is_a_configuration_error(self) -> None:
        with self.assertRaises(ReverseDCFConfigurationError):
            ReverseDCFAssumptions(
                target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=0.0, upper_bound=0.5,
                discount_rate=0.10, forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20,
                fixed_terminal_growth=0.10,
            )

    def test_terminal_growth_upper_bound_at_or_above_discount_rate_is_a_configuration_error(self) -> None:
        with self.assertRaises(ReverseDCFConfigurationError):
            ReverseDCFAssumptions(
                target_variable=TargetVariable.TERMINAL_GROWTH, lower_bound=0.0, upper_bound=0.10,
                discount_rate=0.10, forecast_years=5, fixed_revenue_growth=0.05, fixed_fcf_margin=0.20,
                fixed_terminal_growth=0.0,
            )

    def test_non_positive_forecast_years_is_a_configuration_error(self) -> None:
        with self.assertRaises(ReverseDCFConfigurationError):
            ReverseDCFAssumptions(
                target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=0.0, upper_bound=0.5,
                discount_rate=0.10, forecast_years=0, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20,
                fixed_terminal_growth=0.03,
            )

    def test_perturbing_the_target_variables_own_fixed_name_is_a_configuration_error(self) -> None:
        with self.assertRaises(ReverseDCFConfigurationError):
            ReverseDCFAssumptions(
                target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=0.0, upper_bound=0.5,
                discount_rate=0.10, forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20,
                fixed_terminal_growth=0.03,
                sensitivity_perturbations={"fixed_revenue_growth": (0.05,)},
            )


if __name__ == "__main__":
    unittest.main()
