"""Golden-case / referential-integrity / repository-tampering tests for
`ValidatedAsymmetryAssessment` + `InMemoryValidatedAsymmetryAssessmentRepository`,
per docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md
(Revision 7). Exhaustive decision-table coverage of the pure
`classify_validated_asymmetry` function lives in
test_validated_asymmetry.py; these tests exercise the full,
real object graph and the repository's defense-in-depth re-derivation.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.forecasts import (
    CatalystAlignmentState,
    ClassificationRefusalReason,
    ConfirmabilityState,
    MispricingState,
    ValidatedAsymmetryAssessment,
    ValidatedAsymmetryClass,
)
from investment_engine.forecasts.validated_asymmetry import ValidatedAsymmetryOutcome
from investment_engine.research import RelationshipCategory, SurvivalFinancialFacts, SurvivalStatus
from investment_engine.research.validation import ValidationDimension, resolve_validation_profile
from investment_engine.underwriting import PayoffState
from tests.forecasts.fixtures_validated_asymmetry import (
    make_completeness_assessment,
    make_external_validation_assessment,
    make_forecast,
    make_payoff_assessment,
    make_qualifying_relationship,
    make_ready_causal_analysis,
    make_scenario_set,
    make_survival_assessment,
    new_validated_asymmetry_bundle,
    utc,
)


def _build_full_validated_asymmetry_case(bundle, *, as_of: dt.datetime = utc(2025, 6, 1)):
    """Assembles every ingredient a VALIDATED_ASYMMETRY classification
    requires, all real, all stored, all consistent -- returns a dict of
    everything a test might need to reference or perturb."""
    make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
    scenario_set = make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
    completeness = make_completeness_assessment(bundle, "SCA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 3))
    payoff = make_payoff_assessment(
        bundle, "PA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 4),
        scenario_completeness_assessment_id="SCA-1",
    )
    # is_self_funding=True lets CatalystAlignmentState=NOT_ESTABLISHED
    # satisfy the classifier's self-funding disjunction (RFC §15) --
    # this golden case has no ExpectedEvent-grounded catalyst reference
    # at all, so NOT_ESTABLISHED is the honest, correct resolution here.
    survival = make_survival_assessment(
        bundle, "SURV-1", as_of_time=utc(2025, 1, 5), survival_status=SurvivalStatus.PASS, is_self_funding=True,
    )

    rel_a = make_qualifying_relationship(
        bundle, "REL-A", validator_id="VALIDATOR-A", publicly_available_at=utc(2025, 1, 1), claim_id="CA-1-CLAIM-1",
    )
    rel_b = make_qualifying_relationship(
        bundle, "REL-B", validator_id="VALIDATOR-B", publicly_available_at=utc(2025, 1, 1), claim_id="CA-1-CLAIM-1",
    )
    validation_assessment = make_external_validation_assessment(
        bundle, "EVA-1", relationship_ids=(rel_a.relationship_id, rel_b.relationship_id), as_of_time=utc(2025, 1, 6),
    )
    validation_profile = resolve_validation_profile(validation_assessment, [rel_a, rel_b])

    # as_of must be a day after the price observation's own
    # publicly_available_at (utc 2025-3-1 21:00) for the solve to see it
    # at all; model_applicability_assessment=True is what actually makes
    # the resulting ExpectationsGap APPLICABLE (the reverse-DCF solver
    # itself never asserts this -- it is a separate, explicit judgment
    # input, per ReverseDCFAssumptions.model_applicability_assessment).
    from tests.research.adversarial_fixtures import make_expectations_interpretation, solve_gap

    gap = solve_gap(
        bundle, as_of=utc(2025, 3, 2), model_applicability_assessment=True,
        model_applicability_rationale="Comparable growth-stage peers are consistently valued on a reverse-DCF basis.",
    )
    interpretation = make_expectations_interpretation(
        bundle, "EI-1", gap, as_of_time=utc(2025, 3, 3),
        business_evidence_claim_ids=("CA-1-CLAIM-1",),
        potential_mismatch_note="Implied growth exceeds validated business-side evidence.",
    )

    forecast = make_forecast(bundle, "FCST-1", scenario_set_id="SS-1", created_at=utc(2025, 1, 7), target_date=utc(2025, 12, 1))

    return dict(
        scenario_set=scenario_set, completeness=completeness, payoff=payoff, survival=survival,
        rel_a=rel_a, rel_b=rel_b, validation_assessment=validation_assessment, validation_profile=validation_profile,
        interpretation=interpretation, forecast=forecast, as_of=as_of,
    )


def _make_assessment(bundle, assessment_id: str, ingredients: dict, **overrides) -> ValidatedAsymmetryAssessment:
    required_dims = frozenset({ValidationDimension.COMMERCIAL_DEMAND})
    interpretation = ingredients["interpretation"]
    mispricing_state = (
        MispricingState.APPEARS_MISPRICED if interpretation is not None and interpretation.potential_mismatch_note is not None
        else MispricingState.NOT_ASSESSED
    )
    defaults = dict(
        assessment_id=assessment_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id="COMPANY-1", security_id="SEC-1",
        survival_assessment_id=ingredients["survival"].assessment_id,
        payoff_assessment_id=ingredients["payoff"].payoff_assessment_id,
        external_validation_assessment_id=ingredients["validation_assessment"].assessment_id,
        expectations_interpretation_id=interpretation.interpretation_id if interpretation is not None else None,
        required_validation_dimensions=required_dims,
        validation_dimension_rationale="Thesis depends on continued enterprise demand (commercial contracts).",
        survival_state=ingredients["survival"].survival_status,
        is_self_funding=ingredients["survival"].is_self_funding,
        payoff_state=ingredients["payoff"].state,
        omitted_risk_cap_applies=False,
        validation_profile=ingredients["validation_profile"],
        mispricing_state=mispricing_state,
        confirmability_state=ConfirmabilityState.CONFIRMATION_PATH_RECORDED,
        contributing_forecast_ids=(ingredients["forecast"].forecast_id,),
        contributing_expected_event_ids=(),
        catalyst_alignment_state=CatalystAlignmentState.NOT_ESTABLISHED,
        outcome=None,
        as_of_time=ingredients["as_of"], detected_at=ingredients["as_of"], ingested_at=ingredients["as_of"], recorded_at=ingredients["as_of"],
    )
    defaults.update(overrides)
    if defaults["outcome"] is None:
        from investment_engine.forecasts.validated_asymmetry import classify_validated_asymmetry

        defaults["outcome"] = classify_validated_asymmetry(
            survival_state=defaults["survival_state"], is_self_funding=defaults["is_self_funding"],
            payoff_state=defaults["payoff_state"], omitted_risk_cap_applies=defaults["omitted_risk_cap_applies"],
            required_validation_dimensions=defaults["required_validation_dimensions"],
            validation_profile=defaults["validation_profile"], mispricing_state=defaults["mispricing_state"],
            confirmability_state=defaults["confirmability_state"], catalyst_alignment_state=defaults["catalyst_alignment_state"],
        )
    assessment = ValidatedAsymmetryAssessment(**defaults)
    bundle["validated_asymmetry_assessments"].add(assessment)
    return assessment


class GoldenCaseTests(unittest.TestCase):
    def test_full_validated_asymmetry_case_persists_and_is_retrievable(self) -> None:
        bundle = new_validated_asymmetry_bundle()
        ingredients = _build_full_validated_asymmetry_case(bundle)
        self.assertEqual(ingredients["validation_profile"].commercial_demand.value, "MEANINGFUL_MULTI_SOURCE")
        self.assertTrue(ingredients["interpretation"].treated_as_meaningful_market_expectation)
        self.assertIsNotNone(ingredients["interpretation"].potential_mismatch_note)

        assessment = _make_assessment(bundle, "VAA-1", ingredients)
        self.assertIs(bundle["validated_asymmetry_assessments"].get("VAA-1"), assessment)
        self.assertEqual(assessment.outcome.classification, ValidatedAsymmetryClass.VALIDATED_ASYMMETRY)

    def test_watch_survival_downgrades_the_same_evidence_to_emerging_validation(self) -> None:
        # Same fully-favorable evidence graph as the VALIDATED_ASYMMETRY
        # golden case, but a REAL SurvivalAssessment with WATCH instead of
        # PASS -- the classifier must downgrade to EMERGING_VALIDATION,
        # never refuse and never silently keep the top bucket.
        bundle = new_validated_asymmetry_bundle()
        ingredients = _build_full_validated_asymmetry_case(bundle)
        watch_survival = make_survival_assessment(
            bundle, "SURV-WATCH", as_of_time=utc(2025, 1, 5), survival_status=SurvivalStatus.WATCH, is_self_funding=True,
        )
        assessment = _make_assessment(
            bundle, "VAA-1", ingredients,
            survival_assessment_id=watch_survival.assessment_id, survival_state=SurvivalStatus.WATCH,
            is_self_funding=watch_survival.is_self_funding,
            outcome=None,
        )
        self.assertEqual(assessment.outcome.classification, ValidatedAsymmetryClass.EMERGING_VALIDATION)

    def test_no_qualifying_relationships_end_to_end_is_lottery_narrative(self) -> None:
        bundle = new_validated_asymmetry_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        scenario_set = make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        completeness = make_completeness_assessment(bundle, "SCA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 3))
        payoff = make_payoff_assessment(
            bundle, "PA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 4), scenario_completeness_assessment_id="SCA-1",
        )
        survival = make_survival_assessment(bundle, "SURV-1", as_of_time=utc(2025, 1, 5), survival_status=SurvivalStatus.PASS)
        # A real ExternalValidationAssessment with ZERO relationships --
        # ASSESSED (nothing found), never NOT_ASSESSED.
        validation_assessment = make_external_validation_assessment(bundle, "EVA-1", relationship_ids=(), as_of_time=utc(2025, 1, 6))
        validation_profile = resolve_validation_profile(validation_assessment, [])
        forecast = make_forecast(bundle, "FCST-1", scenario_set_id="SS-1", created_at=utc(2025, 1, 7), target_date=utc(2025, 12, 1))

        ingredients = dict(
            survival=survival, payoff=payoff, validation_assessment=validation_assessment,
            validation_profile=validation_profile, interpretation=None, forecast=forecast, as_of=utc(2025, 6, 1),
        )
        assessment = _make_assessment(
            bundle, "VAA-1", ingredients, expectations_interpretation_id=None, mispricing_state=MispricingState.NOT_ASSESSED,
        )
        self.assertEqual(assessment.outcome.classification, ValidatedAsymmetryClass.LOTTERY_NARRATIVE)

    def test_malformed_required_dimensions_end_to_end_refuses(self) -> None:
        bundle = new_validated_asymmetry_bundle()
        ingredients = _build_full_validated_asymmetry_case(bundle)
        assessment = _make_assessment(
            bundle, "VAA-1", ingredients, required_validation_dimensions=frozenset(),
            validation_dimension_rationale="No dimension is claimed to matter here.",
            outcome=None,
        )
        self.assertIsNone(assessment.outcome.classification)
        self.assertEqual(assessment.outcome.refusal_reason, ClassificationRefusalReason.MALFORMED_REQUIRED_VALIDATION_DIMENSIONS)

    def test_broken_or_undermined_needs_no_payoff_or_validation_evidence(self) -> None:
        bundle = new_validated_asymmetry_bundle()
        survival = make_survival_assessment(bundle, "SURV-FAIL", as_of_time=utc(2025, 1, 1), survival_status=SurvivalStatus.FAIL)
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        scenario_set = make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        payoff = make_payoff_assessment(
            bundle, "PA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 3),
            state=PayoffState.INDETERMINATE_INSUFFICIENT_EVIDENCE,
            compared_branch_valuation_ranges={}, scenario_completeness_assessment_id=None,
            rationale="No completeness review yet.",
        )
        from investment_engine.forecasts.validated_asymmetry import classify_validated_asymmetry

        empty_profile = resolve_validation_profile(None, [])
        outcome = classify_validated_asymmetry(
            survival_state=SurvivalStatus.FAIL, is_self_funding=None, payoff_state=payoff.state,
            omitted_risk_cap_applies=False, required_validation_dimensions=frozenset(), validation_profile=empty_profile,
            mispricing_state=MispricingState.NOT_ASSESSED, confirmability_state=ConfirmabilityState.NO_CONFIRMATION_PATH_RECORDED,
            catalyst_alignment_state=CatalystAlignmentState.NOT_ESTABLISHED,
        )
        assessment = ValidatedAsymmetryAssessment(
            assessment_id="VAA-1", run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1",
            survival_assessment_id=survival.assessment_id, payoff_assessment_id=payoff.payoff_assessment_id,
            external_validation_assessment_id=None, expectations_interpretation_id=None,
            required_validation_dimensions=frozenset(), validation_dimension_rationale="Not applicable -- survival failed.",
            survival_state=SurvivalStatus.FAIL, is_self_funding=None, payoff_state=payoff.state,
            omitted_risk_cap_applies=False, validation_profile=empty_profile, mispricing_state=MispricingState.NOT_ASSESSED,
            confirmability_state=ConfirmabilityState.NO_CONFIRMATION_PATH_RECORDED, contributing_forecast_ids=(),
            contributing_expected_event_ids=(), catalyst_alignment_state=CatalystAlignmentState.NOT_ESTABLISHED,
            outcome=outcome,
            as_of_time=utc(2025, 1, 4), detected_at=utc(2025, 1, 4), ingested_at=utc(2025, 1, 4), recorded_at=utc(2025, 1, 4),
        )
        bundle["validated_asymmetry_assessments"].add(assessment)
        self.assertEqual(assessment.outcome.classification, ValidatedAsymmetryClass.BROKEN_OR_UNDERMINED)


class ReferentialIntegrityTests(unittest.TestCase):
    def test_missing_survival_assessment_is_rejected(self) -> None:
        bundle = new_validated_asymmetry_bundle()
        ingredients = _build_full_validated_asymmetry_case(bundle)
        with self.assertRaises(ValueError):
            _make_assessment(bundle, "VAA-1", ingredients, survival_assessment_id="DOES-NOT-EXIST")

    def test_missing_payoff_assessment_is_rejected(self) -> None:
        bundle = new_validated_asymmetry_bundle()
        ingredients = _build_full_validated_asymmetry_case(bundle)
        with self.assertRaises(ValueError):
            _make_assessment(bundle, "VAA-1", ingredients, payoff_assessment_id="DOES-NOT-EXIST")

    def test_missing_external_validation_assessment_is_rejected(self) -> None:
        bundle = new_validated_asymmetry_bundle()
        ingredients = _build_full_validated_asymmetry_case(bundle)
        with self.assertRaises(ValueError):
            _make_assessment(bundle, "VAA-1", ingredients, external_validation_assessment_id="DOES-NOT-EXIST")

    def test_missing_expectations_interpretation_is_rejected(self) -> None:
        bundle = new_validated_asymmetry_bundle()
        ingredients = _build_full_validated_asymmetry_case(bundle)
        with self.assertRaises(ValueError):
            _make_assessment(bundle, "VAA-1", ingredients, expectations_interpretation_id="DOES-NOT-EXIST")

    def test_company_id_mismatch_against_external_validation_assessment_is_rejected(self) -> None:
        bundle = new_validated_asymmetry_bundle()
        ingredients = _build_full_validated_asymmetry_case(bundle)
        with self.assertRaises(ValueError):
            _make_assessment(bundle, "VAA-1", ingredients, company_id="COMPANY-OTHER")

    def test_pit_violation_before_survival_assessment_is_rejected(self) -> None:
        bundle = new_validated_asymmetry_bundle()
        ingredients = _build_full_validated_asymmetry_case(bundle, as_of=utc(2025, 1, 1))
        with self.assertRaises(ValueError):
            _make_assessment(
                bundle, "VAA-1", ingredients,
                as_of_time=utc(2024, 1, 1), detected_at=utc(2024, 1, 1), ingested_at=utc(2024, 1, 1), recorded_at=utc(2024, 1, 1),
            )

    def test_duplicate_assessment_id_is_rejected(self) -> None:
        bundle = new_validated_asymmetry_bundle()
        ingredients = _build_full_validated_asymmetry_case(bundle)
        _make_assessment(bundle, "VAA-1", ingredients)
        with self.assertRaises(ValueError):
            _make_assessment(bundle, "VAA-1", ingredients)


class ResolvedStateMismatchTests(unittest.TestCase):
    """The repository must re-derive every resolved-state field from the
    real referenced objects and reject a stored value that does not
    match -- never trust the caller's snapshot at face value."""

    def test_wrong_stored_survival_state_is_rejected(self) -> None:
        bundle = new_validated_asymmetry_bundle()
        ingredients = _build_full_validated_asymmetry_case(bundle)
        assessment = _make_assessment(bundle, "VAA-1", ingredients)
        tampered_outcome = ValidatedAsymmetryOutcome(classification=None, refusal_reason=ClassificationRefusalReason.SURVIVAL_UNKNOWN)
        object.__setattr__(assessment, "survival_state", SurvivalStatus.UNKNOWN)
        object.__setattr__(assessment, "outcome", tampered_outcome)
        with self.assertRaises(ValueError):
            bundle["validated_asymmetry_assessments"].add(
                ValidatedAsymmetryAssessment(**{**assessment.__dict__, "assessment_id": "VAA-2"})
            )

    def test_wrong_stored_validation_profile_is_rejected(self) -> None:
        bundle = new_validated_asymmetry_bundle()
        ingredients = _build_full_validated_asymmetry_case(bundle)
        from investment_engine.research.validation import ExternalValidationProfile, ValidationState

        wrong_profile = ExternalValidationProfile(
            commercial_demand=ValidationState.WEAK, technical_product=ValidationState.NOT_ASSESSED,
            regulatory_certification=ValidationState.NOT_ASSESSED, financing_capital=ValidationState.NOT_ASSESSED,
            contributing_relationship_ids={},
        )
        with self.assertRaises(ValueError):
            _make_assessment(
                bundle, "VAA-1", ingredients, validation_profile=wrong_profile,
                outcome=ValidatedAsymmetryOutcome(classification=ValidatedAsymmetryClass.UNVALIDATED_OPTIONALITY, refusal_reason=None),
            )

    def test_wrong_stored_mispricing_state_is_rejected(self) -> None:
        bundle = new_validated_asymmetry_bundle()
        ingredients = _build_full_validated_asymmetry_case(bundle)
        with self.assertRaises(ValueError):
            _make_assessment(bundle, "VAA-1", ingredients, mispricing_state=MispricingState.UNDERIDENTIFIED)

    def test_wrong_stored_confirmability_state_is_rejected(self) -> None:
        bundle = new_validated_asymmetry_bundle()
        ingredients = _build_full_validated_asymmetry_case(bundle)
        with self.assertRaises(ValueError):
            _make_assessment(bundle, "VAA-1", ingredients, confirmability_state=ConfirmabilityState.NO_CONFIRMATION_PATH_RECORDED)

    def test_wrong_stored_contributing_forecast_ids_is_rejected(self) -> None:
        bundle = new_validated_asymmetry_bundle()
        ingredients = _build_full_validated_asymmetry_case(bundle)
        with self.assertRaises(ValueError):
            _make_assessment(bundle, "VAA-1", ingredients, contributing_forecast_ids=("FABRICATED-ID",))

    def test_wrong_stored_omitted_risk_cap_is_rejected(self) -> None:
        bundle = new_validated_asymmetry_bundle()
        ingredients = _build_full_validated_asymmetry_case(bundle)
        with self.assertRaises(ValueError):
            _make_assessment(bundle, "VAA-1", ingredients, omitted_risk_cap_applies=True)


class OutcomeTamperingTests(unittest.TestCase):
    def test_repository_rejects_an_outcome_tampered_after_construction(self) -> None:
        bundle = new_validated_asymmetry_bundle()
        ingredients = _build_full_validated_asymmetry_case(bundle)
        assessment = _make_assessment(bundle, "VAA-1", ingredients)
        tampered = ValidatedAsymmetryOutcome(classification=ValidatedAsymmetryClass.LOTTERY_NARRATIVE, refusal_reason=None)
        object.__setattr__(assessment, "outcome", tampered)
        # __post_init__ already ran at construction time with the ORIGINAL
        # outcome; re-adding this now-tampered instance under a fresh id
        # must be caught by the shared invariant re-check, not merely by
        # __post_init__ (which already ran and cannot re-run here).
        with self.assertRaises(ValueError):
            from investment_engine.forecasts.validated_asymmetry import _validate_assessment_invariants

            _validate_assessment_invariants(assessment)


if __name__ == "__main__":
    unittest.main()
