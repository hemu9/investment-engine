"""Phase 5, third coherent slice: the Expectations Analyst, per
docs/ENGINE_SPEC.md §33.3.

Critical boundary under test throughout: the LLM interprets Phase 4's
already-computed ExpectationsGap/IdentifiabilityAssessment; it never
creates, restates, or overrides a single Phase 4 number or status. Every
test constructs a REAL ExpectationsGap via the frozen Phase 4
ReverseDCFEngine (never a hand-built stand-in), so the identifiability/
applicability values under test are genuine engine output.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.expectations import ReverseDCFAssumptions, TargetVariable
from investment_engine.expectations.identifiability import IdentifiabilityStatus, ModelApplicabilityStatus
from investment_engine.research import (
    ExpectationsInterpretationValidationError,
    ExpectationsRejectionReason,
)
from tests.research.causal_fixtures import add_fact_claim
from tests.research.expectations_fixtures import new_expectations_bundle, seed_fundamentals_and_price, utc

_MODEL_KWARGS = dict(model_name="test-llm", model_version="v1", prompt_version="p1")
_BASE_OUTPUT = {
    "interpretation_text": "Conditional on the fixed assumptions, the current price is consistent with this growth rate.",
    "business_evidence_claim_ids": [], "evidence_against_interpretation": [], "supporting_causal_edge_ids": [],
    "unknowns": [], "falsifier": None, "confidence": None, "potential_mismatch_note": None,
}


def _assumptions(**overrides) -> ReverseDCFAssumptions:
    defaults = dict(
        target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=0.0, upper_bound=0.5,
        discount_rate=0.10, forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20,
        fixed_terminal_growth=0.03,
    )
    defaults.update(overrides)
    return ReverseDCFAssumptions(**defaults)


def _solve(bundle, **assumption_overrides):
    seed_fundamentals_and_price(bundle)
    return bundle["reverse_dcf_engine"].evaluate(
        company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(**assumption_overrides),
    )


def _interpret(bundle, gap, *, causal_analysis=None, claims=(), as_of=None, run_id="run-1", **overrides):
    kwargs = dict(
        causal_analysis=causal_analysis, claims=claims, as_of=as_of or utc(2025, 3, 3), detected_at=as_of or utc(2025, 3, 3),
        run_id=run_id, methodology_version="methodology_v2.2",
    )
    kwargs.update(_MODEL_KWARGS)
    kwargs.update(overrides)
    return bundle["expectations_analyst"].interpret(gap, **kwargs)


class PartiallyIdentifiedTests(unittest.TestCase):
    def test_partially_identified_stays_explicitly_conditional(self) -> None:
        bundle = new_expectations_bundle(lambda inputs: _BASE_OUTPUT)
        gap = _solve(bundle)
        self.assertEqual(gap.identifiability.status, IdentifiabilityStatus.PARTIALLY_IDENTIFIED)

        result = _interpret(bundle, gap)

        self.assertEqual(result.interpretation.identifiability_status, IdentifiabilityStatus.PARTIALLY_IDENTIFIED)
        self.assertFalse(result.interpretation.treated_as_meaningful_market_expectation is True and gap.identifiability.model_applicability == ModelApplicabilityStatus.APPLICABLE)


class UnderidentifiedTests(unittest.TestCase):
    def test_underidentified_preserves_multiple_alternatives(self) -> None:
        bundle = new_expectations_bundle(lambda inputs: _BASE_OUTPUT)
        gap = _solve(
            bundle, identifiability_materiality_threshold=0.01,
            sensitivity_perturbations={"fixed_fcf_margin": (0.25,)},
        )
        self.assertEqual(gap.identifiability.status, IdentifiabilityStatus.UNDERIDENTIFIED)
        self.assertEqual(len(gap.identifiability.materially_different_alternatives), 1)

        result = _interpret(bundle, gap)

        self.assertEqual(result.interpretation.identifiability_status, IdentifiabilityStatus.UNDERIDENTIFIED)
        # UNDERIDENTIFIED is never treated as a meaningful, single market expectation.
        self.assertFalse(result.interpretation.treated_as_meaningful_market_expectation)


class ModelInapplicableTests(unittest.TestCase):
    def test_model_inapplicable_cannot_produce_a_normal_interpretation(self) -> None:
        bundle = new_expectations_bundle(lambda inputs: _BASE_OUTPUT)
        gap = _solve(bundle, model_applicability_assessment=False, model_applicability_rationale="Pre-revenue biotech.")
        self.assertEqual(gap.identifiability.status, IdentifiabilityStatus.MODEL_INAPPLICABLE)

        result = _interpret(bundle, gap)

        self.assertEqual(result.interpretation.identifiability_status, IdentifiabilityStatus.MODEL_INAPPLICABLE)
        self.assertFalse(result.interpretation.treated_as_meaningful_market_expectation)

    def test_model_inapplicable_rejects_a_potential_mismatch_note(self) -> None:
        bundle = new_expectations_bundle(lambda inputs: {**_BASE_OUTPUT, "potential_mismatch_note": "Looks undervalued."})
        gap = _solve(bundle, model_applicability_assessment=False, model_applicability_rationale="n/a")

        result = _interpret(bundle, gap)

        self.assertIsNone(result.interpretation.potential_mismatch_note)
        self.assertTrue(any(r.reason == ExpectationsRejectionReason.MISMATCH_NOTE_NOT_MEANINGFUL for r in result.rejected_references))


class ModelApplicabilityNotAssessedTests(unittest.TestCase):
    def test_not_assessed_applicability_remains_not_assessed(self) -> None:
        bundle = new_expectations_bundle(lambda inputs: _BASE_OUTPUT)
        gap = _solve(bundle)  # model_applicability_assessment left at its default (None -> NOT_ASSESSED)
        self.assertEqual(gap.identifiability.model_applicability, ModelApplicabilityStatus.NOT_ASSESSED)

        result = _interpret(bundle, gap)

        self.assertEqual(result.interpretation.model_applicability, ModelApplicabilityStatus.NOT_ASSESSED)
        self.assertFalse(result.interpretation.treated_as_meaningful_market_expectation)


class MeaningfulExpectationTests(unittest.TestCase):
    def test_applicable_and_partially_identified_allows_a_mismatch_note(self) -> None:
        bundle = new_expectations_bundle(lambda inputs: {**_BASE_OUTPUT, "potential_mismatch_note": "Business evidence suggests faster growth than implied; worth further research."})
        gap = _solve(bundle, model_applicability_assessment=True, model_applicability_rationale="Mature, profitable company.")
        self.assertTrue(gap.identifiability.model_applicability == ModelApplicabilityStatus.APPLICABLE)

        result = _interpret(bundle, gap)

        self.assertTrue(result.interpretation.treated_as_meaningful_market_expectation)
        self.assertIsNotNone(result.interpretation.potential_mismatch_note)
        self.assertEqual(result.rejected_references, ())


class MissingConsensusTests(unittest.TestCase):
    def test_missing_consensus_remains_missing(self) -> None:
        from investment_engine.repricing.enums import ValuationConsensusStatus

        bundle = new_expectations_bundle(lambda inputs: _BASE_OUTPUT)
        gap = _solve(bundle)
        self.assertEqual(gap.consensus_and_internal_status, ValuationConsensusStatus.NOT_YET_ASSESSED)

        result = _interpret(bundle, gap)

        self.assertEqual(result.interpretation.consensus_status, ValuationConsensusStatus.NOT_YET_ASSESSED)

    def test_llm_cannot_fabricate_a_consensus_field(self) -> None:
        bundle = new_expectations_bundle(lambda inputs: {**_BASE_OUTPUT, "consensus_comparison": "Consensus expects 12% growth."})
        gap = _solve(bundle)

        with self.assertRaises(ExpectationsInterpretationValidationError):
            _interpret(bundle, gap)


class NumericIntegrityTests(unittest.TestCase):
    def test_llm_cannot_alter_phase_4_implied_numeric_values(self) -> None:
        bundle = new_expectations_bundle(lambda inputs: {**_BASE_OUTPUT, "implied_revenue_growth": 0.99})
        gap = _solve(bundle)

        with self.assertRaises(ExpectationsInterpretationValidationError):
            _interpret(bundle, gap)

    def test_llm_cannot_change_identifiability_status(self) -> None:
        bundle = new_expectations_bundle(lambda inputs: {**_BASE_OUTPUT, "identifiability_status": "IDENTIFIED"})
        gap = _solve(bundle)

        with self.assertRaises(ExpectationsInterpretationValidationError):
            _interpret(bundle, gap)

    def test_recommendation_shaped_output_is_rejected(self) -> None:
        bundle = new_expectations_bundle(lambda inputs: {**_BASE_OUTPUT, "recommendation": "BUY"})
        gap = _solve(bundle)

        with self.assertRaises(ExpectationsInterpretationValidationError):
            _interpret(bundle, gap)

    def test_the_stored_interpretation_never_duplicates_the_market_price_field(self) -> None:
        bundle = new_expectations_bundle(lambda inputs: _BASE_OUTPUT)
        gap = _solve(bundle)
        result = _interpret(bundle, gap)
        self.assertFalse(hasattr(result.interpretation, "market_price"))
        self.assertFalse(hasattr(result.interpretation, "implied_revenue_growth"))


class CausalContextTests(unittest.TestCase):
    def test_relevant_causal_context_may_be_cited(self) -> None:
        edge_holder: dict = {}

        def causal_fn(inputs):
            return {
                "observed_change": "Orders grew.",
                "possible_causes": [{
                    "cause_id": "cause-A", "description": "New contract", "edges": [{
                        "from_node": "ORDERS", "to_node": "REVENUE", "relationship": "converts to revenue",
                        "evidence_ids": ["CLAIM-1"], "contradictory_evidence_ids": [], "confidence": 0.8,
                        "falsification_condition": "Reverses if canceled.",
                    }],
                }],
                "preferred_cause_id": "cause-A", "preferred_explanation_rationale": "Direct evidence.",
                "persistence": None, "financial_consequences": None, "unknowns": [],
            }

        def expectations_fn(inputs):
            return {
                **_BASE_OUTPUT, "business_evidence_claim_ids": ["CLAIM-1"],
                "supporting_causal_edge_ids": [edge_holder["edge_id"]],
            }

        bundle = new_expectations_bundle(expectations_fn)
        gap = _solve(bundle)
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "New enterprise customer signed.", publicly_available_at=utc(2025, 1, 1))

        from investment_engine.research import CausalAnalyst
        causal_analyst = CausalAnalyst(analyses=bundle["analyses"], semantic_fn=causal_fn)
        causal_result = causal_analyst.analyze(
            company_id="COMPANY-1", security_id="SEC-1", change_candidate=None, claims=[claim], event_repricing=None,
            as_of=utc(2025, 3, 2), detected_at=utc(2025, 3, 2), run_id="causal-run", methodology_version="methodology_v2.2",
            **_MODEL_KWARGS,
        )
        edge_holder["edge_id"] = causal_result.analysis.possible_causes[0].edges[0].edge_id

        result = bundle["expectations_analyst"].interpret(
            gap, causal_analysis=causal_result.analysis, claims=[claim],
            as_of=utc(2025, 3, 3), detected_at=utc(2025, 3, 3), run_id="run-2", methodology_version="methodology_v2.2",
            **_MODEL_KWARGS,
        )

        self.assertEqual(result.interpretation.business_evidence_claim_ids, ("CLAIM-1",))
        self.assertEqual(result.interpretation.supporting_causal_edge_ids, (edge_holder["edge_id"],))
        self.assertEqual(result.rejected_references, ())

    def test_invented_causal_or_claim_references_are_rejected(self) -> None:
        bundle = new_expectations_bundle(lambda inputs: {
            **_BASE_OUTPUT, "business_evidence_claim_ids": ["GHOST-CLAIM"], "supporting_causal_edge_ids": ["GHOST-EDGE"],
        })
        gap = _solve(bundle)

        result = _interpret(bundle, gap)

        self.assertEqual(result.interpretation.business_evidence_claim_ids, ())
        self.assertEqual(result.interpretation.supporting_causal_edge_ids, ())
        reasons = {r.reason for r in result.rejected_references}
        self.assertIn(ExpectationsRejectionReason.INVENTED_CLAIM_ID, reasons)
        self.assertIn(ExpectationsRejectionReason.INVENTED_CAUSAL_EDGE_ID, reasons)

    def test_unsupported_causal_summaries_cannot_substitute_for_validated_edges(self) -> None:
        """Strong prose in interpretation_text asserting a causal claim,
        with NO supporting_causal_edge_ids cited, must not result in any
        validated causal support being recorded."""
        bundle = new_expectations_bundle(lambda inputs: {
            **_BASE_OUTPUT,
            "interpretation_text": "This is unambiguously driven by the new hyperscaler contract signed last week.",
        })
        gap = _solve(bundle)

        result = _interpret(bundle, gap)

        self.assertEqual(result.interpretation.supporting_causal_edge_ids, ())


class PointInTimeTests(unittest.TestCase):
    def test_future_expectations_gap_cannot_leak_backward(self) -> None:
        bundle = new_expectations_bundle(lambda inputs: _BASE_OUTPUT)
        gap = _solve(bundle)
        with self.assertRaises(ExpectationsInterpretationValidationError):
            _interpret(bundle, gap, as_of=utc(2025, 1, 1))  # before the gap's own as_of_time

    def test_future_causal_analysis_cannot_leak_backward(self) -> None:
        bundle = new_expectations_bundle(lambda inputs: _BASE_OUTPUT)
        gap = _solve(bundle)
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 6, 1))
        causal_result = bundle["analyst"].analyze(
            company_id="COMPANY-1", security_id="SEC-1", change_candidate=None, claims=[claim], event_repricing=None,
            as_of=utc(2025, 6, 2), detected_at=utc(2025, 6, 2), run_id="causal-run-future", methodology_version="methodology_v2.2",
            **_MODEL_KWARGS,
        )
        with self.assertRaises(ExpectationsInterpretationValidationError):
            _interpret(bundle, gap, causal_analysis=causal_result.analysis, as_of=utc(2025, 3, 3))

    def test_future_claim_cannot_leak_backward(self) -> None:
        bundle = new_expectations_bundle(lambda inputs: _BASE_OUTPUT)
        gap = _solve(bundle)
        future_claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 6, 1))
        with self.assertRaises(ExpectationsInterpretationValidationError):
            _interpret(bundle, gap, claims=[future_claim], as_of=utc(2025, 3, 3))


class LLMBoundaryTests(unittest.TestCase):
    def test_malformed_output_is_a_hard_validation_error(self) -> None:
        bundle = new_expectations_bundle(lambda inputs: "not a dict")
        gap = _solve(bundle)
        with self.assertRaises(ExpectationsInterpretationValidationError):
            _interpret(bundle, gap)

    def test_missing_interpretation_text_is_a_hard_validation_error(self) -> None:
        bundle = new_expectations_bundle(lambda inputs: {**_BASE_OUTPUT, "interpretation_text": ""})
        gap = _solve(bundle)
        with self.assertRaises(ExpectationsInterpretationValidationError):
            _interpret(bundle, gap)

    def test_confidence_out_of_range_is_dropped_not_fatal(self) -> None:
        bundle = new_expectations_bundle(lambda inputs: {**_BASE_OUTPUT, "confidence": 1.5})
        gap = _solve(bundle)
        result = _interpret(bundle, gap)
        self.assertIsNone(result.interpretation.confidence)
        self.assertTrue(any(r.reason == ExpectationsRejectionReason.CONFIDENCE_OUT_OF_RANGE for r in result.rejected_references))


class DeterminismTests(unittest.TestCase):
    def test_deterministic_validation_and_storage_across_independent_runs(self) -> None:
        def make_fn():
            return lambda inputs: _BASE_OUTPUT

        bundle1 = new_expectations_bundle(make_fn())
        bundle2 = new_expectations_bundle(make_fn())
        gap1 = _solve(bundle1)
        gap2 = _solve(bundle2)

        result1 = _interpret(bundle1, gap1, run_id="run-Z")
        result2 = _interpret(bundle2, gap2, run_id="run-Z")

        self.assertEqual(result1.interpretation.identifiability_status, result2.interpretation.identifiability_status)
        self.assertEqual(result1.interpretation.interpretation_id, result2.interpretation.interpretation_id)


if __name__ == "__main__":
    unittest.main()
