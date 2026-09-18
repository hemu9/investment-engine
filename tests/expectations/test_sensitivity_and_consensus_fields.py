"""Sensitivity ranges (caller-supplied perturbations only, never invented)
and the §22-mirrored consensus/internal-base-case fields (always
NOT_YET_ASSESSED in this Phase 4 slice — see the checkpoint's design
section on the Phase 3 relationship)."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.expectations import (
    ExpectationsGap,
    GapStatus,
    ReverseDCFAssumptions,
    SolverDiagnostics,
    TargetVariable,
)
from investment_engine.repricing.enums import ValuationConsensusStatus
from tests.expectations.fixtures import add_metric, add_price, new_engine_bundle, utc


def _seed_basics(bundle) -> None:
    add_metric(bundle, "OBS-REVENUE", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
    add_metric(bundle, "OBS-NET-DEBT", "NET_DEBT", "COMPANY-1", 500.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
    add_metric(bundle, "OBS-SHARES", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", 100.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
    add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142, publicly_available_at=utc(2025, 3, 1, 21))


class SensitivityRangesTests(unittest.TestCase):
    def test_no_perturbations_supplied_means_no_sensitivity_ranges(self) -> None:
        bundle = new_engine_bundle()
        _seed_basics(bundle)
        assumptions = ReverseDCFAssumptions(
            target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=0.0, upper_bound=0.5,
            discount_rate=0.10, forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20,
            fixed_terminal_growth=0.03,
        )
        gap = bundle["engine"].evaluate(company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=assumptions)
        self.assertEqual(gap.sensitivity_ranges, ())

    def test_a_discount_rate_perturbation_is_resolved_independently(self) -> None:
        bundle = new_engine_bundle()
        _seed_basics(bundle)
        assumptions = ReverseDCFAssumptions(
            target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=0.0, upper_bound=0.5,
            discount_rate=0.10, forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20,
            fixed_terminal_growth=0.03,
            sensitivity_perturbations={"discount_rate": (0.08, 0.12)},
        )
        gap = bundle["engine"].evaluate(company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=assumptions)

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertEqual(len(gap.sensitivity_ranges), 2)
        by_value = {p.perturbed_value: p for p in gap.sensitivity_ranges}
        self.assertEqual(by_value[0.08].perturbed_assumption, "discount_rate")
        self.assertEqual(by_value[0.08].resulting_status, GapStatus.SOLVED)
        self.assertEqual(by_value[0.12].resulting_status, GapStatus.SOLVED)
        # A lower discount rate makes the same market price justifiable
        # with LESS implied growth than a higher discount rate would need.
        self.assertLess(by_value[0.08].resulting_solved_value, by_value[0.12].resulting_solved_value)

    def test_a_perturbation_that_breaks_feasibility_is_reported_not_raised(self) -> None:
        bundle = new_engine_bundle()
        _seed_basics(bundle)
        assumptions = ReverseDCFAssumptions(
            target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=0.0, upper_bound=0.5,
            discount_rate=0.10, forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20,
            fixed_terminal_growth=0.03,
            # Pushing discount_rate down to exactly terminal_growth makes
            # the perturbed assumptions self-contradictory.
            sensitivity_perturbations={"discount_rate": (0.03, 0.02)},
        )
        gap = bundle["engine"].evaluate(company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=assumptions)

        # The BASE evaluation is unaffected by an infeasible perturbation.
        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        by_value = {p.perturbed_value: p for p in gap.sensitivity_ranges}
        self.assertEqual(by_value[0.03].resulting_status, GapStatus.INFEASIBLE_ASSUMPTIONS)
        self.assertIsNone(by_value[0.03].resulting_solved_value)
        self.assertEqual(by_value[0.02].resulting_status, GapStatus.INFEASIBLE_ASSUMPTIONS)

    def test_sensitivity_is_not_attempted_when_base_inputs_are_missing(self) -> None:
        bundle = new_engine_bundle()
        # No facts seeded at all.
        assumptions = ReverseDCFAssumptions(
            target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=0.0, upper_bound=0.5,
            discount_rate=0.10, forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20,
            fixed_terminal_growth=0.03,
            sensitivity_perturbations={"discount_rate": (0.08,)},
        )
        gap = bundle["engine"].evaluate(company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=assumptions)

        self.assertEqual(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertEqual(gap.sensitivity_ranges, ())


class ConsensusAndInternalBaseCaseFieldsTests(unittest.TestCase):
    def test_consensus_and_internal_fields_are_none_with_explicit_not_yet_assessed_status(self) -> None:
        bundle = new_engine_bundle()
        _seed_basics(bundle)
        assumptions = ReverseDCFAssumptions(
            target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=0.0, upper_bound=0.5,
            discount_rate=0.10, forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20,
            fixed_terminal_growth=0.03,
        )
        gap = bundle["engine"].evaluate(company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=assumptions)

        self.assertEqual(gap.consensus_and_internal_status, ValuationConsensusStatus.NOT_YET_ASSESSED)
        self.assertIsNone(gap.consensus_forecast)
        self.assertIsNone(gap.internal_base_case)
        self.assertIsNone(gap.implied_vs_consensus)
        self.assertIsNone(gap.implied_vs_internal)

    def test_a_value_cannot_be_set_while_status_is_not_yet_assessed(self) -> None:
        with self.assertRaises(ValueError):
            ExpectationsGap(
                expectations_gap_id="X", run_id="run", methodology_version="v0", model_name="TEST",
                company_id="COMPANY-1", security_id="SEC-1",
                as_of_time=utc(2025, 3, 2), detected_at=utc(2025, 3, 2),
                market_price=None, market_price_source_id=None,
                target_variable=TargetVariable.REVENUE_GROWTH, solved_variable=None,
                implied_revenue_growth=None, implied_margin=None, implied_terminal_growth=None,
                other_implied_variables={},
                consensus_forecast=0.5,  # <-- inconsistent with NOT_YET_ASSESSED below
                internal_base_case=None, implied_vs_consensus=None, implied_vs_internal=None,
                consensus_and_internal_status=ValuationConsensusStatus.NOT_YET_ASSESSED,
                sensitivity_ranges=(), evidence=(), assumptions={},
                uncertainty=SolverDiagnostics(False, 0, None, None, None, "n/a"),
                gap_status=GapStatus.INSUFFICIENT_EVIDENCE, data_health_status=None,
            )


if __name__ == "__main__":
    unittest.main()
