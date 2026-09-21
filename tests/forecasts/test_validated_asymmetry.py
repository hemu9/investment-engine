"""Decision-table tests for `classify_validated_asymmetry`, per
docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md
(Revision 7, §4/§11/§12). Exercises the pure decision function directly
-- no repository/object graph needed -- so every input combination in
the RFC's own decision table can be constructed and checked in
isolation.

Golden-case / referential-integrity / tampering tests for the
persisted `ValidatedAsymmetryAssessment` + its repository live in
test_validated_asymmetry_assessment.py.
"""

from __future__ import annotations

import unittest

from investment_engine.forecasts import ClassificationRefusalReason, ConfirmabilityState, MispricingState, ValidatedAsymmetryClass
from investment_engine.forecasts.catalyst_alignment import CatalystAlignmentState
from investment_engine.forecasts.validated_asymmetry import ValidatedAsymmetryOutcome, classify_validated_asymmetry
from investment_engine.research.survival import SurvivalStatus
from investment_engine.research.validation import ExternalValidationProfile, ValidationDimension, ValidationState

_ALL_DIMENSIONS = (
    ValidationDimension.COMMERCIAL_DEMAND, ValidationDimension.TECHNICAL_PRODUCT,
    ValidationDimension.REGULATORY_CERTIFICATION, ValidationDimension.FINANCING_CAPITAL,
)


def _profile(**overrides) -> ExternalValidationProfile:
    states = {dim: ValidationState.NOT_ASSESSED for dim in _ALL_DIMENSIONS}
    for key, value in overrides.items():
        states[getattr(ValidationDimension, key.upper())] = value
    return ExternalValidationProfile(
        commercial_demand=states[ValidationDimension.COMMERCIAL_DEMAND],
        technical_product=states[ValidationDimension.TECHNICAL_PRODUCT],
        regulatory_certification=states[ValidationDimension.REGULATORY_CERTIFICATION],
        financing_capital=states[ValidationDimension.FINANCING_CAPITAL],
        contributing_relationship_ids={},
    )


_UNSET = object()


def _classify(
    *,
    survival_state=SurvivalStatus.PASS,
    is_self_funding=None,
    payoff_state=_UNSET,
    omitted_risk_cap_applies=False,
    required_validation_dimensions=frozenset({ValidationDimension.COMMERCIAL_DEMAND}),
    validation_profile=None,
    mispricing_state=MispricingState.APPEARS_MISPRICED,
    confirmability_state=ConfirmabilityState.CONFIRMATION_PATH_RECORDED,
    catalyst_alignment_state=CatalystAlignmentState.GROUNDED_CONSISTENT,
):
    from investment_engine.underwriting import PayoffState

    if payoff_state is _UNSET:
        payoff_state = PayoffState.FAVORABLE_ASYMMETRY
    if validation_profile is None:
        validation_profile = _profile(commercial_demand=ValidationState.MEANINGFUL_MULTI_SOURCE)
    return classify_validated_asymmetry(
        survival_state=survival_state, is_self_funding=is_self_funding, payoff_state=payoff_state,
        omitted_risk_cap_applies=omitted_risk_cap_applies, required_validation_dimensions=required_validation_dimensions,
        validation_profile=validation_profile, mispricing_state=mispricing_state,
        confirmability_state=confirmability_state, catalyst_alignment_state=catalyst_alignment_state,
    )


class BrokenOrUnderminedTests(unittest.TestCase):
    def test_survival_fail_classifies_broken_regardless_of_everything_else(self) -> None:
        outcome = _classify(
            survival_state=SurvivalStatus.FAIL, payoff_state=None,
            required_validation_dimensions=frozenset(), validation_profile=_profile(),
            mispricing_state=MispricingState.NOT_ASSESSED, confirmability_state=ConfirmabilityState.NO_CONFIRMATION_PATH_RECORDED,
            catalyst_alignment_state=CatalystAlignmentState.NOT_ESTABLISHED,
        )
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.BROKEN_OR_UNDERMINED)
        self.assertIsNone(outcome.refusal_reason)

    def test_survival_fail_overrides_an_otherwise_perfect_validated_asymmetry_setup(self) -> None:
        outcome = _classify(survival_state=SurvivalStatus.FAIL)
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.BROKEN_OR_UNDERMINED)


class SurvivalUnknownRefusalTests(unittest.TestCase):
    def test_survival_unknown_refuses_regardless_of_everything_else(self) -> None:
        from investment_engine.underwriting import PayoffState

        outcome = _classify(survival_state=SurvivalStatus.UNKNOWN, payoff_state=PayoffState.FAVORABLE_ASYMMETRY)
        self.assertIsNone(outcome.classification)
        self.assertEqual(outcome.refusal_reason, ClassificationRefusalReason.SURVIVAL_UNKNOWN)


class PayoffGateTests(unittest.TestCase):
    def test_missing_payoff_assessment_refuses(self) -> None:
        outcome = _classify(payoff_state=None)
        self.assertEqual(outcome.refusal_reason, ClassificationRefusalReason.PAYOFF_INDETERMINATE_OR_MISSING)

    def test_indeterminate_payoff_refuses(self) -> None:
        from investment_engine.underwriting import PayoffState

        outcome = _classify(payoff_state=PayoffState.INDETERMINATE_INSUFFICIENT_EVIDENCE)
        self.assertEqual(outcome.refusal_reason, ClassificationRefusalReason.PAYOFF_INDETERMINATE_OR_MISSING)

    def test_symmetric_or_unfavorable_payoff_refuses(self) -> None:
        from investment_engine.underwriting import PayoffState

        outcome = _classify(payoff_state=PayoffState.SYMMETRIC_OR_UNFAVORABLE)
        self.assertEqual(outcome.refusal_reason, ClassificationRefusalReason.PAYOFF_UNFAVORABLE)

    def test_watch_survival_still_reaches_the_payoff_gate(self) -> None:
        from investment_engine.underwriting import PayoffState

        outcome = _classify(survival_state=SurvivalStatus.WATCH, payoff_state=PayoffState.SYMMETRIC_OR_UNFAVORABLE)
        self.assertEqual(outcome.refusal_reason, ClassificationRefusalReason.PAYOFF_UNFAVORABLE)


class MalformedRequiredDimensionsTests(unittest.TestCase):
    def test_empty_required_dimensions_refuses(self) -> None:
        outcome = _classify(required_validation_dimensions=frozenset())
        self.assertEqual(outcome.refusal_reason, ClassificationRefusalReason.MALFORMED_REQUIRED_VALIDATION_DIMENSIONS)

    def test_financing_capital_alone_refuses(self) -> None:
        outcome = _classify(required_validation_dimensions=frozenset({ValidationDimension.FINANCING_CAPITAL}))
        self.assertEqual(outcome.refusal_reason, ClassificationRefusalReason.MALFORMED_REQUIRED_VALIDATION_DIMENSIONS)

    def test_financing_capital_mixed_with_an_allowed_dimension_refuses(self) -> None:
        outcome = _classify(
            required_validation_dimensions=frozenset({ValidationDimension.COMMERCIAL_DEMAND, ValidationDimension.FINANCING_CAPITAL}),
        )
        self.assertEqual(outcome.refusal_reason, ClassificationRefusalReason.MALFORMED_REQUIRED_VALIDATION_DIMENSIONS)

    def test_all_three_allowed_dimensions_together_is_well_formed(self) -> None:
        outcome = _classify(
            required_validation_dimensions=frozenset(
                {ValidationDimension.COMMERCIAL_DEMAND, ValidationDimension.TECHNICAL_PRODUCT, ValidationDimension.REGULATORY_CERTIFICATION}
            ),
            validation_profile=_profile(
                commercial_demand=ValidationState.MEANINGFUL_MULTI_SOURCE,
                technical_product=ValidationState.MEANINGFUL_MULTI_SOURCE,
                regulatory_certification=ValidationState.MEANINGFUL_MULTI_SOURCE,
            ),
        )
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.VALIDATED_ASYMMETRY)


class RequiredDimensionNotAssessedTests(unittest.TestCase):
    def test_single_required_dimension_not_assessed_refuses(self) -> None:
        outcome = _classify(validation_profile=_profile(commercial_demand=ValidationState.NOT_ASSESSED))
        self.assertEqual(outcome.refusal_reason, ClassificationRefusalReason.REQUIRED_DIMENSION_NOT_ASSESSED)

    def test_one_of_two_required_dimensions_not_assessed_refuses_even_if_the_other_is_strong(self) -> None:
        outcome = _classify(
            required_validation_dimensions=frozenset({ValidationDimension.COMMERCIAL_DEMAND, ValidationDimension.REGULATORY_CERTIFICATION}),
            validation_profile=_profile(
                commercial_demand=ValidationState.MEANINGFUL_MULTI_SOURCE, regulatory_certification=ValidationState.NOT_ASSESSED,
            ),
        )
        self.assertEqual(outcome.refusal_reason, ClassificationRefusalReason.REQUIRED_DIMENSION_NOT_ASSESSED)


class LotteryNarrativeTests(unittest.TestCase):
    def test_single_required_dimension_exactly_zero(self) -> None:
        outcome = _classify(validation_profile=_profile(commercial_demand=ValidationState.ASSESSED_ZERO_RELATIONSHIPS))
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.LOTTERY_NARRATIVE)

    def test_two_required_dimensions_both_exactly_zero(self) -> None:
        outcome = _classify(
            required_validation_dimensions=frozenset({ValidationDimension.COMMERCIAL_DEMAND, ValidationDimension.REGULATORY_CERTIFICATION}),
            validation_profile=_profile(
                commercial_demand=ValidationState.ASSESSED_ZERO_RELATIONSHIPS,
                regulatory_certification=ValidationState.ASSESSED_ZERO_RELATIONSHIPS,
            ),
        )
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.LOTTERY_NARRATIVE)


class UnvalidatedOptionalityTests(unittest.TestCase):
    def test_single_required_dimension_weak(self) -> None:
        outcome = _classify(validation_profile=_profile(commercial_demand=ValidationState.WEAK))
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.UNVALIDATED_OPTIONALITY)

    def test_mixed_zero_and_weak_across_two_required_dimensions(self) -> None:
        # Zero and weak are the SAME band for this purpose -- not every
        # dimension needs to be exactly zero (that is LOTTERY_NARRATIVE's
        # stricter, more specific claim).
        outcome = _classify(
            required_validation_dimensions=frozenset({ValidationDimension.COMMERCIAL_DEMAND, ValidationDimension.REGULATORY_CERTIFICATION}),
            validation_profile=_profile(
                commercial_demand=ValidationState.ASSESSED_ZERO_RELATIONSHIPS, regulatory_certification=ValidationState.WEAK,
            ),
        )
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.UNVALIDATED_OPTIONALITY)


class MixedValidationBandRefusalTests(unittest.TestCase):
    def test_zero_and_meaningful_single_source_mixed_refuses(self) -> None:
        outcome = _classify(
            required_validation_dimensions=frozenset({ValidationDimension.COMMERCIAL_DEMAND, ValidationDimension.REGULATORY_CERTIFICATION}),
            validation_profile=_profile(
                commercial_demand=ValidationState.ASSESSED_ZERO_RELATIONSHIPS,
                regulatory_certification=ValidationState.MEANINGFUL_SINGLE_SOURCE,
            ),
        )
        self.assertEqual(outcome.refusal_reason, ClassificationRefusalReason.MIXED_VALIDATION_BAND)

    def test_weak_and_meaningful_multi_source_mixed_refuses(self) -> None:
        outcome = _classify(
            required_validation_dimensions=frozenset({ValidationDimension.COMMERCIAL_DEMAND, ValidationDimension.REGULATORY_CERTIFICATION}),
            validation_profile=_profile(
                commercial_demand=ValidationState.WEAK, regulatory_certification=ValidationState.MEANINGFUL_MULTI_SOURCE,
            ),
        )
        self.assertEqual(outcome.refusal_reason, ClassificationRefusalReason.MIXED_VALIDATION_BAND)


class EmergingValidationTests(unittest.TestCase):
    def test_single_source_alone_is_emerging_not_validated(self) -> None:
        outcome = _classify(validation_profile=_profile(commercial_demand=ValidationState.MEANINGFUL_SINGLE_SOURCE))
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.EMERGING_VALIDATION)

    def test_two_dimensions_one_single_source_one_multi_source_is_emerging(self) -> None:
        outcome = _classify(
            required_validation_dimensions=frozenset({ValidationDimension.COMMERCIAL_DEMAND, ValidationDimension.REGULATORY_CERTIFICATION}),
            validation_profile=_profile(
                commercial_demand=ValidationState.MEANINGFUL_MULTI_SOURCE,
                regulatory_certification=ValidationState.MEANINGFUL_SINGLE_SOURCE,
            ),
        )
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.EMERGING_VALIDATION)

    def test_survival_watch_caps_at_emerging_even_with_full_multi_source_evidence(self) -> None:
        outcome = _classify(survival_state=SurvivalStatus.WATCH)
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.EMERGING_VALIDATION)

    def test_omitted_risk_cap_caps_at_emerging(self) -> None:
        outcome = _classify(omitted_risk_cap_applies=True)
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.EMERGING_VALIDATION)

    def test_priced_in_mispricing_caps_at_emerging(self) -> None:
        outcome = _classify(mispricing_state=MispricingState.APPEARS_PRICED_IN)
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.EMERGING_VALIDATION)

    def test_underidentified_mispricing_caps_at_emerging(self) -> None:
        outcome = _classify(mispricing_state=MispricingState.UNDERIDENTIFIED)
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.EMERGING_VALIDATION)

    def test_not_assessed_mispricing_caps_at_emerging(self) -> None:
        outcome = _classify(mispricing_state=MispricingState.NOT_ASSESSED)
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.EMERGING_VALIDATION)

    def test_no_confirmation_path_caps_at_emerging(self) -> None:
        outcome = _classify(confirmability_state=ConfirmabilityState.NO_CONFIRMATION_PATH_RECORDED)
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.EMERGING_VALIDATION)

    def test_grounded_inconsistent_catalyst_alignment_caps_at_emerging(self) -> None:
        outcome = _classify(catalyst_alignment_state=CatalystAlignmentState.GROUNDED_INCONSISTENT)
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.EMERGING_VALIDATION)

    def test_grounded_indeterminate_catalyst_alignment_caps_at_emerging(self) -> None:
        outcome = _classify(catalyst_alignment_state=CatalystAlignmentState.GROUNDED_INDETERMINATE)
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.EMERGING_VALIDATION)

    def test_reference_unresolved_catalyst_alignment_caps_at_emerging(self) -> None:
        outcome = _classify(catalyst_alignment_state=CatalystAlignmentState.REFERENCE_UNRESOLVED)
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.EMERGING_VALIDATION)

    def test_not_established_catalyst_alignment_without_self_funding_caps_at_emerging(self) -> None:
        outcome = _classify(catalyst_alignment_state=CatalystAlignmentState.NOT_ESTABLISHED, is_self_funding=None)
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.EMERGING_VALIDATION)

    def test_not_established_catalyst_alignment_with_is_self_funding_false_caps_at_emerging(self) -> None:
        outcome = _classify(catalyst_alignment_state=CatalystAlignmentState.NOT_ESTABLISHED, is_self_funding=False)
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.EMERGING_VALIDATION)


class ValidatedAsymmetryTests(unittest.TestCase):
    def test_single_required_dimension_full_bar_met(self) -> None:
        outcome = _classify()
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.VALIDATED_ASYMMETRY)

    def test_two_required_dimensions_both_multi_source_full_bar_met(self) -> None:
        outcome = _classify(
            required_validation_dimensions=frozenset({ValidationDimension.COMMERCIAL_DEMAND, ValidationDimension.TECHNICAL_PRODUCT}),
            validation_profile=_profile(
                commercial_demand=ValidationState.MEANINGFUL_MULTI_SOURCE, technical_product=ValidationState.MEANINGFUL_MULTI_SOURCE,
            ),
        )
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.VALIDATED_ASYMMETRY)

    def test_self_funding_true_with_not_established_catalyst_alignment_satisfies_the_bar(self) -> None:
        outcome = _classify(catalyst_alignment_state=CatalystAlignmentState.NOT_ESTABLISHED, is_self_funding=True)
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.VALIDATED_ASYMMETRY)

    def test_self_funding_true_does_not_rescue_grounded_inconsistent(self) -> None:
        # The self-funding disjunction substitutes ONLY for NOT_ESTABLISHED
        # -- never for an established INCONSISTENT reading.
        outcome = _classify(catalyst_alignment_state=CatalystAlignmentState.GROUNDED_INCONSISTENT, is_self_funding=True)
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.EMERGING_VALIDATION)

    def test_self_funding_true_does_not_rescue_grounded_indeterminate(self) -> None:
        outcome = _classify(catalyst_alignment_state=CatalystAlignmentState.GROUNDED_INDETERMINATE, is_self_funding=True)
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.EMERGING_VALIDATION)

    def test_self_funding_true_does_not_rescue_reference_unresolved(self) -> None:
        outcome = _classify(catalyst_alignment_state=CatalystAlignmentState.REFERENCE_UNRESOLVED, is_self_funding=True)
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.EMERGING_VALIDATION)

    def test_self_funding_does_not_substitute_for_survival_state(self) -> None:
        # RFC decision #4: self-funding does not imply survival --
        # SurvivalState = PASS remains independently mandatory even when
        # the self-funding disjunction otherwise satisfies catalyst
        # alignment.
        outcome = _classify(
            survival_state=SurvivalStatus.WATCH, catalyst_alignment_state=CatalystAlignmentState.NOT_ESTABLISHED, is_self_funding=True,
        )
        self.assertEqual(outcome.classification, ValidatedAsymmetryClass.EMERGING_VALIDATION)


class ValidatedAsymmetryOutcomeConstructionTests(unittest.TestCase):
    def test_both_none_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ValidatedAsymmetryOutcome(classification=None, refusal_reason=None)

    def test_both_set_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ValidatedAsymmetryOutcome(
                classification=ValidatedAsymmetryClass.LOTTERY_NARRATIVE,
                refusal_reason=ClassificationRefusalReason.SURVIVAL_UNKNOWN,
            )

    def test_classification_alone_is_accepted(self) -> None:
        outcome = ValidatedAsymmetryOutcome(classification=ValidatedAsymmetryClass.LOTTERY_NARRATIVE, refusal_reason=None)
        self.assertIsNone(outcome.refusal_reason)

    def test_refusal_alone_is_accepted(self) -> None:
        outcome = ValidatedAsymmetryOutcome(classification=None, refusal_reason=ClassificationRefusalReason.SURVIVAL_UNKNOWN)
        self.assertIsNone(outcome.classification)

    def test_non_member_classification_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ValidatedAsymmetryOutcome(classification="LOTTERY_NARRATIVE", refusal_reason=None)


class TotalityTests(unittest.TestCase):
    """Every call must return exactly one of classification/refusal_reason
    -- never neither, never both (enforced by ValidatedAsymmetryOutcome
    itself, exercised here across a representative sweep)."""

    def test_representative_sweep_always_returns_exactly_one(self) -> None:
        from investment_engine.underwriting import PayoffState

        survival_states = (SurvivalStatus.PASS, SurvivalStatus.WATCH, SurvivalStatus.FAIL, SurvivalStatus.UNKNOWN)
        payoff_states = (None, PayoffState.INDETERMINATE_INSUFFICIENT_EVIDENCE, PayoffState.SYMMETRIC_OR_UNFAVORABLE, PayoffState.FAVORABLE_ASYMMETRY)
        validation_states = (
            ValidationState.NOT_ASSESSED, ValidationState.ASSESSED_ZERO_RELATIONSHIPS, ValidationState.WEAK,
            ValidationState.MEANINGFUL_SINGLE_SOURCE, ValidationState.MEANINGFUL_MULTI_SOURCE,
        )
        for survival_state in survival_states:
            for payoff_state in payoff_states:
                for validation_state in validation_states:
                    with self.subTest(survival_state=survival_state, payoff_state=payoff_state, validation_state=validation_state):
                        outcome = _classify(
                            survival_state=survival_state, payoff_state=payoff_state,
                            validation_profile=_profile(commercial_demand=validation_state),
                        )
                        self.assertEqual((outcome.classification is None), (outcome.refusal_reason is not None))


if __name__ == "__main__":
    unittest.main()
