"""Phase 5, fifth coherent slice: the Survival / Reality Assessor, per
docs/ENGINE_SPEC.md §35.1.

Critical distinction under test throughout: this role assesses REALITY
(can the company plausibly survive long enough for the thesis to
resolve?), never attractiveness or a trade action. Deterministic
arithmetic (cash runway, self-funding, near-term maturities,
runway-vs-catalyst) is computed by this system from explicit typed facts,
never authored or altered by the semantic function.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import unittest

from investment_engine.research import (
    AssessmentLevel,
    ConcernLevel,
    DebtMaturity,
    RunwayVsCatalystStatus,
    SurvivalAssessmentValidationError,
    SurvivalDimension,
    SurvivalFinancialFacts,
    SurvivalRejectionReason,
    SurvivalStatus,
)
from tests.research.survival_fixtures import add_fact_claim, add_validator_relationship, new_survival_bundle, utc

_MODEL_KWARGS = dict(model_name="test-llm", model_version="v1", prompt_version="p1")


def _dims(overrides=None):
    overrides = overrides or {}
    return [{"dimension": dimension.value, **overrides.get(dimension, {"concern_level": ConcernLevel.UNKNOWN.value})} for dimension in SurvivalDimension]


def _output(*, status=SurvivalStatus.PASS.value, status_rationale="Adequate liquidity and no near-term threats.", dims_overrides=None, **extra):
    out = {
        "survival_status": status, "status_rationale": status_rationale, "dimensions": _dims(dims_overrides),
        "unknowns": [], "falsifier": None, "confidence": None,
    }
    out.update(extra)
    return out


def _assess(bundle, *, claims=(), validator_relationships=(), financial_facts=None, as_of=None, run_id="run-1", **overrides):
    kwargs = dict(
        company_id="COMPANY-1", security_id="SEC-1", claims=claims, validator_relationships=validator_relationships,
        financial_facts=financial_facts, as_of=as_of or utc(2025, 3, 3), detected_at=as_of or utc(2025, 3, 3),
        run_id=run_id, methodology_version="methodology_v2.2",
    )
    kwargs.update(_MODEL_KWARGS)
    kwargs.update(overrides)
    return bundle["assessor"].assess(**kwargs)


def _facts(**overrides):
    defaults = dict(facts_as_of=dt.date(2025, 3, 1))
    defaults.update(overrides)
    return SurvivalFinancialFacts(**defaults)


class HealthyCompanyTests(unittest.TestCase):
    def test_established_profitable_company_can_pass_without_venture_style_validation(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output(
            status=SurvivalStatus.PASS.value,
            status_rationale="Profitable and self-funding; no near-term financing need.",
            dims_overrides={
                SurvivalDimension.CASH_RUNWAY: {"concern_level": ConcernLevel.LOW.value, "rationale": "Self-funding; burn-down runway is not a binding constraint."},
                SurvivalDimension.FREE_CASH_FLOW_OR_BURN: {"concern_level": ConcernLevel.LOW.value, "rationale": "Positive free cash flow."},
            },
        ))
        facts = _facts(cash_and_equivalents=500.0, monthly_free_cash_flow=10.0)
        result = _assess(bundle, financial_facts=facts)

        self.assertEqual(result.assessment.survival_status, SurvivalStatus.PASS)
        self.assertTrue(result.assessment.is_self_funding)
        self.assertEqual(result.assessment.referenced_validator_relationship_ids, ())


class RunwayBurnTests(unittest.TestCase):
    def test_adequate_runway_is_computed_and_low_concern(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output(
            dims_overrides={SurvivalDimension.CASH_RUNWAY: {"concern_level": ConcernLevel.LOW.value, "rationale": "36 months of runway against burn."}},
        ))
        facts = _facts(cash_and_equivalents=360.0, monthly_free_cash_flow=-10.0)
        result = _assess(bundle, financial_facts=facts)

        self.assertAlmostEqual(result.assessment.cash_runway_months, 36.0)

    def test_inadequate_runway_is_computed_and_high_concern(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output(
            status=SurvivalStatus.WATCH.value, status_rationale="Runway is short relative to burn.",
            dims_overrides={SurvivalDimension.CASH_RUNWAY: {"concern_level": ConcernLevel.HIGH.value, "rationale": "Only 2 months of runway remain."}},
        ))
        facts = _facts(cash_and_equivalents=20.0, monthly_free_cash_flow=-10.0)
        result = _assess(bundle, financial_facts=facts)

        self.assertAlmostEqual(result.assessment.cash_runway_months, 2.0)
        self.assertEqual(result.assessment.dimension(SurvivalDimension.CASH_RUNWAY).concern_level, ConcernLevel.HIGH)

    def test_missing_cash_or_burn_is_unknown_not_fabricated(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output())
        result = _assess(bundle, financial_facts=None)

        self.assertIsNone(result.assessment.cash_runway_months)
        self.assertIsNone(result.assessment.is_self_funding)

    def test_deterministic_runway_arithmetic_cannot_be_changed_by_llm_output(self) -> None:
        bundle = new_survival_bundle(lambda inputs: {**_output(), "cash_runway_months": 999.0})
        facts = _facts(cash_and_equivalents=100.0, monthly_free_cash_flow=-10.0)

        with self.assertRaises(SurvivalAssessmentValidationError):
            _assess(bundle, financial_facts=facts)


class FinancingTests(unittest.TestCase):
    def test_near_term_financing_need_is_flagged_with_rationale(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output(
            status=SurvivalStatus.WATCH.value, status_rationale="Company will need to raise capital soon.",
            dims_overrides={SurvivalDimension.NEAR_TERM_FINANCING_NEED: {"concern_level": ConcernLevel.HIGH.value, "rationale": "Cash depletes before next catalyst; capital raise likely required within 6 months."}},
        ))
        result = _assess(bundle)

        self.assertEqual(result.assessment.dimension(SurvivalDimension.NEAR_TERM_FINANCING_NEED).concern_level, ConcernLevel.HIGH)

    def test_financing_technically_available_but_highly_dilutive_is_preserved_separately(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output(
            dims_overrides={
                SurvivalDimension.NEAR_TERM_FINANCING_NEED: {"concern_level": ConcernLevel.MEDIUM.value, "rationale": "Financing is accessible via equity markets."},
                SurvivalDimension.DILUTION_OVERHANG: {"concern_level": ConcernLevel.HIGH.value, "rationale": "Any raise at current price would be severely dilutive to existing holders."},
            },
        ))
        result = _assess(bundle)

        self.assertEqual(result.assessment.dimension(SurvivalDimension.NEAR_TERM_FINANCING_NEED).concern_level, ConcernLevel.MEDIUM)
        self.assertEqual(result.assessment.dimension(SurvivalDimension.DILUTION_OVERHANG).concern_level, ConcernLevel.HIGH)

    def test_investor_prestige_alone_does_not_imply_future_funding(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output(
            status=SurvivalStatus.WATCH.value, status_rationale="No committed financing exists despite a well-known investor.",
            dims_overrides={SurvivalDimension.NEAR_TERM_FINANCING_NEED: {"concern_level": ConcernLevel.HIGH.value, "rationale": "No committed financing is on record; a prestigious investor's presence is not itself a financing commitment."}},
            referenced_validator_relationship_ids=["REL-1"],
        ))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "A well-known fund is a passive shareholder.", publicly_available_at=utc(2025, 3, 1))
        relationship = add_validator_relationship(
            bundle, "REL-1", "CLAIM-1", economic_exposure=AssessmentLevel.UNKNOWN, publicly_available_at=utc(2025, 3, 1),
        )
        result = _assess(bundle, claims=[claim], validator_relationships=[relationship])

        self.assertEqual(result.assessment.dimension(SurvivalDimension.NEAR_TERM_FINANCING_NEED).concern_level, ConcernLevel.HIGH)
        self.assertIn(relationship.relationship_id, result.assessment.referenced_validator_relationship_ids)

    def test_explicit_committed_financing_may_count_when_source_grounded(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output(
            status=SurvivalStatus.PASS.value, status_rationale="A committed credit facility covers near-term needs.",
            dims_overrides={SurvivalDimension.NEAR_TERM_FINANCING_NEED: {
                "concern_level": ConcernLevel.LOW.value, "rationale": "Company secured a signed $50M committed credit facility.",
                "supporting_evidence_claim_ids": ["CLAIM-1"],
            }},
        ))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Company signed a $50M committed credit facility.", publicly_available_at=utc(2025, 3, 1))
        result = _assess(bundle, claims=[claim])

        dimension = result.assessment.dimension(SurvivalDimension.NEAR_TERM_FINANCING_NEED)
        self.assertEqual(dimension.concern_level, ConcernLevel.LOW)
        self.assertEqual(dimension.supporting_evidence_claim_ids, ("CLAIM-1",))


class DebtTests(unittest.TestCase):
    def test_near_term_maturity_is_computed_and_flagged(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output(
            status=SurvivalStatus.WATCH.value, status_rationale="A large maturity is due within the year.",
            dims_overrides={SurvivalDimension.DEBT_MATURITIES: {"concern_level": ConcernLevel.HIGH.value, "rationale": "A $200M note matures in 5 months with no refinancing yet arranged."}},
        ))
        facts = _facts(debt_maturities=(DebtMaturity(amount=200.0, due_date=dt.date(2025, 8, 1)),))
        result = _assess(bundle, financial_facts=facts, as_of=utc(2025, 3, 3))

        self.assertEqual(len(result.assessment.near_term_debt_maturities), 1)
        self.assertEqual(result.assessment.dimension(SurvivalDimension.DEBT_MATURITIES).concern_level, ConcernLevel.HIGH)

    def test_high_interest_burden_is_flagged_with_rationale(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output(
            dims_overrides={SurvivalDimension.INTEREST_BURDEN: {"concern_level": ConcernLevel.HIGH.value, "rationale": "Interest expense consumes the majority of operating cash flow."}},
        ))
        result = _assess(bundle)

        self.assertEqual(result.assessment.dimension(SurvivalDimension.INTEREST_BURDEN).concern_level, ConcernLevel.HIGH)

    def test_missing_maturity_information_stays_unknown(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output())
        result = _assess(bundle, financial_facts=None)

        self.assertEqual(result.assessment.near_term_debt_maturities, ())
        self.assertEqual(result.assessment.dimension(SurvivalDimension.DEBT_MATURITIES).concern_level, ConcernLevel.UNKNOWN)


class RealityFlagsTests(unittest.TestCase):
    def test_going_concern_warning_is_flagged(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output(
            status=SurvivalStatus.WATCH.value, status_rationale="Auditor issued a going-concern qualification.",
            dims_overrides={SurvivalDimension.GOING_CONCERN_FLAGS: {"concern_level": ConcernLevel.HIGH.value, "rationale": "Auditor's report includes an explicit going-concern qualification.", "supporting_evidence_claim_ids": ["CLAIM-1"]}},
        ))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Auditor's report includes a going-concern qualification.", publicly_available_at=utc(2025, 3, 1))
        result = _assess(bundle, claims=[claim])

        self.assertEqual(result.assessment.dimension(SurvivalDimension.GOING_CONCERN_FLAGS).concern_level, ConcernLevel.HIGH)

    def test_accounting_or_restatement_concern_is_flagged(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output(
            dims_overrides={SurvivalDimension.ACCOUNTING_OR_RESTATEMENT_FLAGS: {"concern_level": ConcernLevel.HIGH.value, "rationale": "Company disclosed a material restatement of prior-period revenue."}},
        ))
        result = _assess(bundle)

        self.assertEqual(result.assessment.dimension(SurvivalDimension.ACCOUNTING_OR_RESTATEMENT_FLAGS).concern_level, ConcernLevel.HIGH)

    def test_governance_or_related_party_concern_is_flagged(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output(
            dims_overrides={SurvivalDimension.RELATED_PARTY_OR_GOVERNANCE_FLAGS: {"concern_level": ConcernLevel.HIGH.value, "rationale": "CEO's family member controls a major supplier with undisclosed pricing terms."}},
        ))
        result = _assess(bundle)

        self.assertEqual(result.assessment.dimension(SurvivalDimension.RELATED_PARTY_OR_GOVERNANCE_FLAGS).concern_level, ConcernLevel.HIGH)

    def test_concern_does_not_become_an_unsupported_fraud_allegation(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output(
            dims_overrides={SurvivalDimension.ACCOUNTING_OR_RESTATEMENT_FLAGS: {
                "concern_level": ConcernLevel.HIGH.value,
                "rationale": "The restatement is a disclosed risk factor; it does not by itself establish misconduct.",
            }},
        ))
        result = _assess(bundle)

        dimension = result.assessment.dimension(SurvivalDimension.ACCOUNTING_OR_RESTATEMENT_FLAGS)
        self.assertIn("does not by itself establish misconduct", dimension.rationale)
        field_names = {f.name for f in dataclasses.fields(dimension)}
        self.assertNotIn("fraud_confirmed", field_names)


class CapexCatalystTests(unittest.TestCase):
    def test_strong_customer_validation_plus_capex_burden_can_worsen_survival(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output(
            status=SurvivalStatus.WATCH.value, status_rationale="Demand is validated but capex funding is a real constraint.",
            dims_overrides={SurvivalDimension.ABILITY_TO_FUND_REQUIRED_CAPEX: {"concern_level": ConcernLevel.HIGH.value, "rationale": "Fulfilling the contract requires capex the company cannot currently fund without external financing."}},
            referenced_validator_relationship_ids=["REL-1"],
        ))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Signed large customer take-or-pay contract.", publicly_available_at=utc(2025, 3, 1))
        relationship = add_validator_relationship(bundle, "REL-1", "CLAIM-1", publicly_available_at=utc(2025, 3, 1))
        result = _assess(bundle, claims=[claim], validator_relationships=[relationship])

        self.assertIn(relationship.relationship_id, result.assessment.referenced_validator_relationship_ids)
        self.assertEqual(result.assessment.dimension(SurvivalDimension.ABILITY_TO_FUND_REQUIRED_CAPEX).concern_level, ConcernLevel.HIGH)

    def test_ability_to_fund_required_capex_can_be_low_concern(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output(
            dims_overrides={SurvivalDimension.ABILITY_TO_FUND_REQUIRED_CAPEX: {"concern_level": ConcernLevel.LOW.value, "rationale": "Ample existing cash covers required capex without external financing."}},
        ))
        result = _assess(bundle)

        self.assertEqual(result.assessment.dimension(SurvivalDimension.ABILITY_TO_FUND_REQUIRED_CAPEX).concern_level, ConcernLevel.LOW)

    def test_runway_shorter_than_known_catalyst_horizon_is_insufficient(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output(
            status=SurvivalStatus.WATCH.value, status_rationale="Runway does not cover the known catalyst horizon.",
            dims_overrides={SurvivalDimension.ABILITY_TO_REACH_NEXT_MAJOR_CATALYST: {"concern_level": ConcernLevel.HIGH.value, "rationale": "12 months of runway against an 18-month catalyst horizon."}},
        ))
        facts = _facts(cash_and_equivalents=120.0, monthly_free_cash_flow=-10.0, catalyst_horizon_months=18.0)
        result = _assess(bundle, financial_facts=facts)

        self.assertEqual(result.assessment.runway_vs_catalyst_status, RunwayVsCatalystStatus.INSUFFICIENT)

    def test_catalyst_timing_unknown_remains_unknown(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output(
            dims_overrides={SurvivalDimension.ABILITY_TO_REACH_NEXT_MAJOR_CATALYST: {"concern_level": ConcernLevel.UNKNOWN.value}},
        ))
        facts = _facts(cash_and_equivalents=120.0, monthly_free_cash_flow=-10.0)
        result = _assess(bundle, financial_facts=facts)

        self.assertEqual(result.assessment.runway_vs_catalyst_status, RunwayVsCatalystStatus.UNKNOWN)


class ExternalValidationSeparationTests(unittest.TestCase):
    def test_strong_external_validation_cannot_override_a_genuine_survival_fail(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output(
            status=SurvivalStatus.FAIL.value, status_rationale="Going concern plus no viable financing path outweighs the customer relationship.",
            dims_overrides={
                SurvivalDimension.GOING_CONCERN_FLAGS: {"concern_level": ConcernLevel.HIGH.value, "rationale": "Auditor going-concern qualification."},
                SurvivalDimension.NEAR_TERM_FINANCING_NEED: {"concern_level": ConcernLevel.HIGH.value, "rationale": "No viable financing path identified."},
            },
            referenced_validator_relationship_ids=["REL-1"],
        ))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Large customer signed a take-or-pay contract.", publicly_available_at=utc(2025, 3, 1))
        relationship = add_validator_relationship(bundle, "REL-1", "CLAIM-1", economic_exposure=AssessmentLevel.HIGH, publicly_available_at=utc(2025, 3, 1))
        result = _assess(bundle, claims=[claim], validator_relationships=[relationship])

        self.assertEqual(result.assessment.survival_status, SurvivalStatus.FAIL)
        self.assertTrue(result.assessment.blocks_validated_asymmetry_classification)

    def test_weak_validation_does_not_automatically_imply_survival_failure(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output(
            status=SurvivalStatus.PASS.value, status_rationale="Fundamentals are healthy regardless of thin external validation.",
        ))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "An unverified rumor of customer interest.", publicly_available_at=utc(2025, 3, 1))
        relationship = add_validator_relationship(bundle, "REL-1", "CLAIM-1", economic_exposure=AssessmentLevel.UNKNOWN, publicly_available_at=utc(2025, 3, 1))
        result = _assess(bundle, claims=[claim], validator_relationships=[relationship])

        self.assertEqual(result.assessment.survival_status, SurvivalStatus.PASS)


class PointInTimeTests(unittest.TestCase):
    def test_later_financing_facts_do_not_leak_backward(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output())
        future_facts = _facts(facts_as_of=dt.date(2025, 3, 10), cash_and_equivalents=1000.0, monthly_free_cash_flow=10.0)

        with self.assertRaises(SurvivalAssessmentValidationError):
            _assess(bundle, financial_facts=future_facts, as_of=utc(2025, 3, 1))

    def test_later_restatement_claim_does_not_leak_backward(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output())
        future_claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Company disclosed a restatement.", publicly_available_at=utc(2025, 3, 10))

        with self.assertRaises(SurvivalAssessmentValidationError):
            _assess(bundle, claims=[future_claim], as_of=utc(2025, 3, 1))

    def test_later_customer_identity_does_not_leak_backward(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "A customer relationship.", publicly_available_at=utc(2025, 3, 1))
        future_relationship = add_validator_relationship(bundle, "REL-1", "CLAIM-1", publicly_available_at=utc(2025, 3, 10))

        with self.assertRaises(SurvivalAssessmentValidationError):
            _assess(bundle, claims=[claim], validator_relationships=[future_relationship], as_of=utc(2025, 3, 1))


class LLMBoundaryTests(unittest.TestCase):
    def test_invented_evidence_id_is_dropped_not_fatal(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output(
            dims_overrides={SurvivalDimension.GOING_CONCERN_FLAGS: {"concern_level": ConcernLevel.MEDIUM.value, "rationale": "note", "supporting_evidence_claim_ids": ["CLAIM-DOES-NOT-EXIST"]}},
        ))
        result = _assess(bundle)

        self.assertEqual(result.assessment.dimension(SurvivalDimension.GOING_CONCERN_FLAGS).supporting_evidence_claim_ids, ())
        self.assertEqual(len(result.rejected_references), 1)
        self.assertEqual(result.rejected_references[0].reason, SurvivalRejectionReason.INVENTED_CLAIM_ID)

    def test_invented_numeric_runway_is_a_hard_failure(self) -> None:
        bundle = new_survival_bundle(lambda inputs: {**_output(), "cash_runway_months": 42.0})
        with self.assertRaises(SurvivalAssessmentValidationError):
            _assess(bundle)

    def test_invalid_survival_status_is_a_hard_failure(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output(status="MAYBE"))
        with self.assertRaises(SurvivalAssessmentValidationError):
            _assess(bundle)

    def test_recommendation_shaped_output_is_rejected(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output(status_rationale="This is clearly a BUY at these levels."))
        with self.assertRaises(SurvivalAssessmentValidationError):
            _assess(bundle)

    def test_malformed_output_is_a_hard_failure(self) -> None:
        bundle = new_survival_bundle(lambda inputs: ["not", "a", "mapping"])
        with self.assertRaises(SurvivalAssessmentValidationError):
            _assess(bundle)


class DeterminismTests(unittest.TestCase):
    def test_deterministic_calculation_and_storage(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output())
        facts = _facts(cash_and_equivalents=100.0, monthly_free_cash_flow=-25.0)
        result = _assess(bundle, financial_facts=facts, run_id="run-xyz")

        self.assertAlmostEqual(result.assessment.cash_runway_months, 4.0)
        self.assertEqual(result.assessment.assessment_id, "run-xyz-survival")
        self.assertIs(bundle["assessments"].get("run-xyz-survival"), result.assessment)

    def test_irrelevant_input_ordering_does_not_alter_deterministic_portions(self) -> None:
        bundle = new_survival_bundle(lambda inputs: _output())
        claim_a = add_fact_claim(bundle, "CLAIM-A", "DOC-A", "Fact A.", publicly_available_at=utc(2025, 3, 1))
        claim_b = add_fact_claim(bundle, "CLAIM-B", "DOC-B", "Fact B.", publicly_available_at=utc(2025, 3, 1))
        facts = _facts(cash_and_equivalents=100.0, monthly_free_cash_flow=-10.0)

        first = _assess(bundle, claims=[claim_a, claim_b], financial_facts=facts, run_id="run-order-1")
        second = _assess(bundle, claims=[claim_b, claim_a], financial_facts=facts, run_id="run-order-2")

        self.assertEqual(first.assessment.cash_runway_months, second.assessment.cash_runway_months)
        self.assertEqual(first.assessment.is_self_funding, second.assessment.is_self_funding)
        self.assertEqual(first.assessment.runway_vs_catalyst_status, second.assessment.runway_vs_catalyst_status)


if __name__ == "__main__":
    unittest.main()
