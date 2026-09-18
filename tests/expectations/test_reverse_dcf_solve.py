"""Basic reverse-DCF solve, determinism, and auditability."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.expectations import (
    GapStatus,
    MODEL_NAME,
    ReverseDCFAssumptions,
    TargetVariable,
)
from tests.expectations.fixtures import add_metric, add_price, new_engine_bundle, utc


def _seed_basics(bundle) -> None:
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
    add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142, publicly_available_at=utc(2025, 3, 1, 21))


def _base_assumptions(**overrides) -> ReverseDCFAssumptions:
    defaults = dict(
        target_variable=TargetVariable.REVENUE_GROWTH,
        lower_bound=0.0,
        upper_bound=0.5,
        discount_rate=0.10,
        forecast_years=5,
        fixed_revenue_growth=0.0,
        fixed_fcf_margin=0.20,
        fixed_terminal_growth=0.03,
    )
    defaults.update(overrides)
    return ReverseDCFAssumptions(**defaults)


class BasicSolveTests(unittest.TestCase):
    def test_solves_the_expected_implied_growth(self) -> None:
        bundle = new_engine_bundle()
        _seed_basics(bundle)

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2),
            assumptions=_base_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertEqual(gap.solved_variable, TargetVariable.REVENUE_GROWTH)
        self.assertAlmostEqual(gap.implied_revenue_growth, 0.10, places=5)
        self.assertEqual(gap.implied_margin, 0.20)
        self.assertEqual(gap.implied_terminal_growth, 0.03)
        self.assertTrue(gap.uncertainty.converged)
        self.assertEqual(gap.model_name, MODEL_NAME)

    def test_result_is_deterministic_across_repeated_calls(self) -> None:
        bundle = new_engine_bundle()
        _seed_basics(bundle)
        assumptions = _base_assumptions()

        first = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=assumptions,
        )
        second = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=assumptions,
        )

        self.assertEqual(first.implied_revenue_growth, second.implied_revenue_growth)
        self.assertEqual(first.gap_status, second.gap_status)
        self.assertEqual(first.evidence, second.evidence)
        self.assertEqual(first.uncertainty, second.uncertainty)


class AuditabilityTests(unittest.TestCase):
    def test_evidence_and_assumptions_are_fully_recorded(self) -> None:
        bundle = new_engine_bundle()
        _seed_basics(bundle)

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2),
            assumptions=_base_assumptions(),
        )

        self.assertEqual(
            set(gap.evidence), {"OBS-REVENUE", "OBS-NET-DEBT", "OBS-SHARES", "OBS-PRICE"}
        )
        self.assertEqual(gap.market_price_source_id, "OBS-PRICE")
        self.assertEqual(gap.assumptions["base_revenue"], 1000.0)
        self.assertEqual(gap.assumptions["net_debt"], 500.0)
        self.assertEqual(gap.assumptions["diluted_shares"], 100.0)
        self.assertEqual(gap.assumptions["discount_rate"], 0.10)
        self.assertEqual(gap.assumptions["forecast_years"], 5)
        self.assertEqual(gap.run_id, "run-0001")
        self.assertEqual(gap.methodology_version, "phase4-methodology-v0")
        self.assertIn(gap, bundle["expectations_gaps"].for_security("SEC-1"))


if __name__ == "__main__":
    unittest.main()
