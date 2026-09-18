"""V2.2 §81.6/§81.16 retrofit (round 3): identifiability and valuation-
model applicability. See identifiability.py's module docstring and
IdentifiabilityStatus/ModelApplicabilityStatus for the contract. A SOLVED
scalar must never be presented as an unconditional, uniquely identified
market expectation merely because bisection converged."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.expectations import (
    GapStatus,
    IdentifiabilityAssessment,
    IdentifiabilityStatus,
    ModelApplicabilityStatus,
    ReverseDCFAssumptions,
    ReverseDCFConfigurationError,
    TargetVariable,
)
from tests.expectations.fixtures import add_metric, add_price, new_engine_bundle, utc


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


class ConditionalSolveIsNeverUnconditionalTests(unittest.TestCase):
    def test_a_solved_result_is_partially_identified_never_identified(self) -> None:
        """Bisection converging must never, by itself, be presented as an
        unconditional market expectation."""
        bundle = new_engine_bundle()
        _seed_fundamentals(bundle)

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertIsNotNone(gap.identifiability)
        self.assertEqual(gap.identifiability.status, IdentifiabilityStatus.PARTIALLY_IDENTIFIED)
        self.assertNotEqual(gap.identifiability.status, IdentifiabilityStatus.IDENTIFIED)
        self.assertEqual(
            set(gap.identifiability.fixed_variables), {TargetVariable.FCF_MARGIN, TargetVariable.TERMINAL_GROWTH}
        )
        self.assertIn("conditional", gap.identifiability.rationale.lower())
        self.assertEqual(gap.identifiability.materially_different_alternatives, ())

    def test_identified_is_never_reachable_through_the_real_engine(self) -> None:
        """Structural guard: no combination of inputs to this model can
        ever produce IDENTIFIED — it always fixes 2 of 3 variables."""
        bundle = new_engine_bundle()
        _seed_fundamentals(bundle)
        per_target_bounds = {
            TargetVariable.REVENUE_GROWTH: (0.0, 0.5),
            TargetVariable.FCF_MARGIN: (0.0, 0.5),
            TargetVariable.TERMINAL_GROWTH: (0.0, 0.05),  # must stay below discount_rate=0.10
        }
        for target, (lower, upper) in per_target_bounds.items():
            gap = bundle["engine"].evaluate(
                company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2),
                assumptions=_assumptions(target_variable=target, lower_bound=lower, upper_bound=upper),
            )
            if gap.gap_status is GapStatus.SOLVED:
                self.assertNotEqual(gap.identifiability.status, IdentifiabilityStatus.IDENTIFIED)


class ModelApplicabilityTests(unittest.TestCase):
    def test_model_applicability_unknown_when_not_assessed(self) -> None:
        bundle = new_engine_bundle()
        _seed_fundamentals(bundle)

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.identifiability.model_applicability, ModelApplicabilityStatus.NOT_ASSESSED)
        self.assertIsNone(gap.identifiability.model_applicability_rationale)
        self.assertNotEqual(gap.identifiability.status, IdentifiabilityStatus.MODEL_INAPPLICABLE)

    def test_model_explicitly_applicable_is_recorded_and_still_conditional(self) -> None:
        bundle = new_engine_bundle()
        _seed_fundamentals(bundle)

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2),
            assumptions=_assumptions(
                model_applicability_assessment=True,
                model_applicability_rationale="Mature, profitable, revenue-generating company; DCF assumptions hold.",
            ),
        )

        self.assertEqual(gap.identifiability.model_applicability, ModelApplicabilityStatus.APPLICABLE)
        self.assertEqual(gap.identifiability.status, IdentifiabilityStatus.PARTIALLY_IDENTIFIED)

    def test_model_explicitly_inapplicable_overrides_a_technically_successful_solve(self) -> None:
        bundle = new_engine_bundle()
        _seed_fundamentals(bundle)

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2),
            assumptions=_assumptions(
                model_applicability_assessment=False,
                model_applicability_rationale="Pre-revenue biotech; flat-margin two-stage DCF does not apply.",
            ),
        )

        # The engine still computes the scalar where mathematically
        # possible (never withheld) ...
        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertIsNotNone(gap.implied_revenue_growth)
        # ... but identifiability makes clear it means nothing.
        self.assertEqual(gap.identifiability.status, IdentifiabilityStatus.MODEL_INAPPLICABLE)
        self.assertEqual(gap.identifiability.model_applicability, ModelApplicabilityStatus.INAPPLICABLE)
        self.assertIn("biotech", gap.identifiability.model_applicability_rationale)

    def test_model_inapplicable_still_surfaces_even_when_the_evaluation_is_blocked(self) -> None:
        bundle = new_engine_bundle()
        # No fundamentals/price seeded -> evaluation blocks on missing data.

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2),
            assumptions=_assumptions(model_applicability_assessment=False, model_applicability_rationale="n/a"),
        )

        self.assertEqual(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIsNotNone(gap.identifiability)
        self.assertEqual(gap.identifiability.status, IdentifiabilityStatus.MODEL_INAPPLICABLE)

    def test_a_rationale_without_an_assessment_is_a_configuration_error(self) -> None:
        with self.assertRaises(ReverseDCFConfigurationError):
            _assumptions(model_applicability_rationale="some reason")


class UnderidentifiedTests(unittest.TestCase):
    def test_a_materially_different_alternative_makes_the_result_underidentified(self) -> None:
        bundle = new_engine_bundle()
        _seed_fundamentals(bundle)

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2),
            assumptions=_assumptions(
                identifiability_materiality_threshold=0.01,
                sensitivity_perturbations={"fixed_fcf_margin": (0.25,)},
            ),
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertEqual(gap.identifiability.status, IdentifiabilityStatus.UNDERIDENTIFIED)
        self.assertEqual(len(gap.identifiability.materially_different_alternatives), 1)
        self.assertEqual(gap.identifiability.materially_different_alternatives[0].perturbed_assumption, "fixed_fcf_margin")

    def test_a_sensitivity_perturbation_within_the_threshold_stays_partially_identified(self) -> None:
        bundle = new_engine_bundle()
        _seed_fundamentals(bundle)

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2),
            assumptions=_assumptions(
                identifiability_materiality_threshold=10.0,  # deliberately huge: nothing crosses it
                sensitivity_perturbations={"fixed_fcf_margin": (0.21,)},
            ),
        )

        self.assertEqual(gap.identifiability.status, IdentifiabilityStatus.PARTIALLY_IDENTIFIED)
        self.assertEqual(gap.identifiability.materially_different_alternatives, ())

    def test_no_threshold_means_the_comparison_is_never_attempted(self) -> None:
        """Without a caller-supplied materiality threshold, the engine
        never invents one — it simply cannot reach UNDERIDENTIFIED."""
        bundle = new_engine_bundle()
        _seed_fundamentals(bundle)

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2),
            assumptions=_assumptions(sensitivity_perturbations={"fixed_fcf_margin": (0.99,)}),
        )

        self.assertEqual(gap.identifiability.status, IdentifiabilityStatus.PARTIALLY_IDENTIFIED)

    def test_non_positive_materiality_threshold_is_a_configuration_error(self) -> None:
        with self.assertRaises(ReverseDCFConfigurationError):
            _assumptions(identifiability_materiality_threshold=0.0)


class IdentifiabilityAssessmentInvariantTests(unittest.TestCase):
    def test_underidentified_requires_an_actual_alternative(self) -> None:
        with self.assertRaises(ValueError):
            IdentifiabilityAssessment(
                status=IdentifiabilityStatus.UNDERIDENTIFIED,
                fixed_variables=(TargetVariable.FCF_MARGIN,),
                rationale="r",
                model_applicability=ModelApplicabilityStatus.NOT_ASSESSED,
                model_applicability_rationale=None,
                materiality_threshold=0.1,
                materially_different_alternatives=(),
            )

    def test_model_inapplicable_status_requires_inapplicable_applicability(self) -> None:
        with self.assertRaises(ValueError):
            IdentifiabilityAssessment(
                status=IdentifiabilityStatus.MODEL_INAPPLICABLE,
                fixed_variables=(),
                rationale="r",
                model_applicability=ModelApplicabilityStatus.APPLICABLE,
                model_applicability_rationale=None,
                materiality_threshold=None,
                materially_different_alternatives=(),
            )

    def test_a_solved_gap_without_identifiability_is_rejected(self) -> None:
        """Structural guard: it must be impossible to construct a SOLVED
        ExpectationsGap without an identifiability assessment."""
        from investment_engine.expectations import ExpectationsGap, SolverDiagnostics
        from investment_engine.repricing.enums import ValuationConsensusStatus

        with self.assertRaises(ValueError):
            ExpectationsGap(
                expectations_gap_id="X", run_id="run", methodology_version="v0", model_name="TEST",
                company_id="COMPANY-1", security_id="SEC-1",
                as_of_time=utc(2025, 3, 2), detected_at=utc(2025, 3, 2),
                market_price=34.0, market_price_source_id=None,
                target_variable=TargetVariable.REVENUE_GROWTH, solved_variable=TargetVariable.REVENUE_GROWTH,
                implied_revenue_growth=0.1, implied_margin=None, implied_terminal_growth=None,
                other_implied_variables={},
                consensus_forecast=None, internal_base_case=None, implied_vs_consensus=None,
                implied_vs_internal=None,
                consensus_and_internal_status=ValuationConsensusStatus.NOT_YET_ASSESSED,
                sensitivity_ranges=(), evidence=(), assumptions={},
                uncertainty=SolverDiagnostics(True, 1, 0.0, 0.0, 1.0, "ok"),
                gap_status=GapStatus.SOLVED, data_health_status=None,
                # identifiability omitted -> defaults to None -> must raise
            )


if __name__ == "__main__":
    unittest.main()
