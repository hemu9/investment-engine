"""Tests for `assemble_thesis_version_comparison`/`ThesisVersionComparison`
(Slice 2), per docs/ENGINE_SPEC.md §40-41. Golden-case tests using the
shipped Phase 8/9 builders are Slice 3's job (test_decision_golden_cases.py);
these tests exercise the comparison-assembly function and its own
construction invariants directly.
"""

from __future__ import annotations

import unittest

from investment_engine.decision import DecisionAction, ThesisVersionComparison, assemble_thesis_version_comparison
from investment_engine.forecasts import MispricingState
from investment_engine.forecasts.validated_asymmetry import ClassificationRefusalReason, ValidatedAsymmetryClass, ValidatedAsymmetryOutcome
from investment_engine.research import SurvivalStatus
from tests.decision.fixtures import make_human_decision, new_decision_bundle, utc
from tests.forecasts.test_validated_asymmetry_assessment import _build_full_validated_asymmetry_case, _make_assessment
from tests.thesis.fixtures import make_thesis_version
from tests.thesis.test_thesis_version import _build_minimal_thesis_ingredients


def _build_root_ingredients(bundle, *, as_of=utc(2025, 7, 1)):
    """A refused (UNKNOWN-survival) ThesisVersion, distinct ids from the
    default `_build_minimal_thesis_ingredients()` call so it can coexist
    in the same bundle as a second, richer thesis."""
    ingredients = _build_minimal_thesis_ingredients(
        bundle, ca_id="CA-OLD", ss_id="SS-OLD", survival_id="SURV-OLD", vaa_id="VAA-OLD",
    )
    thesis = make_thesis_version(
        bundle, "TV-OLD", thesis_id="THESIS-1",
        scenario_set_id="SS-OLD", validated_asymmetry_assessment_id="VAA-OLD",
        invalidation_conditions=("Demand does not materialize.",),
        as_of=as_of,
    )
    return thesis


def _build_validated_ingredients(bundle, *, as_of=utc(2025, 8, 1)):
    """A real VALIDATED_ASYMMETRY-classified ThesisVersion, per
    `_build_full_validated_asymmetry_case`'s own default outcome."""
    full_ingredients = _build_full_validated_asymmetry_case(bundle)
    assessment = _make_assessment(bundle, "VAA-NEW", full_ingredients)
    thesis = make_thesis_version(
        bundle, "TV-NEW", thesis_id="THESIS-1",
        scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-NEW",
        invalidation_conditions=("Demand does not materialize.", "A key customer relationship lapses."),
        as_of=as_of,
    )
    return thesis, assessment


class RootDecisionComparisonTests(unittest.TestCase):
    def test_root_decision_has_no_predecessor_state(self):
        bundle = new_decision_bundle()
        thesis = _build_root_ingredients(bundle)
        decision = make_human_decision(
            bundle, "DEC-1", current_thesis_version_id=thesis.thesis_version_id,
            decision_action=DecisionAction.WATCH, as_of=utc(2025, 7, 2),
        )

        comparison = assemble_thesis_version_comparison(
            decision, thesis_versions=bundle["thesis_versions"], validated_asymmetry_assessments=bundle["validated_asymmetry_assessments"],
        )

        self.assertFalse(comparison.has_predecessor)
        self.assertIsNone(comparison.previous_thesis_version_id)
        self.assertIsNone(comparison.previous_validated_asymmetry_outcome)
        self.assertIsNone(comparison.previous_mispricing_state)
        self.assertIsNone(comparison.previous_survival_state)
        self.assertIsNone(comparison.previous_payoff_state)
        self.assertIsNone(comparison.previous_invalidation_conditions)
        self.assertIsNone(comparison.validated_asymmetry_outcome_changed)
        self.assertIsNone(comparison.mispricing_state_changed)
        self.assertIsNone(comparison.survival_state_changed)
        self.assertIsNone(comparison.payoff_state_changed)
        self.assertIsNone(comparison.invalidation_conditions_added)
        self.assertIsNone(comparison.invalidation_conditions_removed)

        self.assertEqual(comparison.current_thesis_version_id, thesis.thesis_version_id)
        self.assertEqual(comparison.current_survival_state, SurvivalStatus.UNKNOWN)
        self.assertEqual(comparison.current_mispricing_state, MispricingState.NOT_ASSESSED)
        self.assertEqual(
            comparison.current_validated_asymmetry_outcome,
            ValidatedAsymmetryOutcome(classification=None, refusal_reason=ClassificationRefusalReason.SURVIVAL_UNKNOWN),
        )
        self.assertEqual(comparison.current_invalidation_conditions, ("Demand does not materialize.",))


class ChangedThesisComparisonTests(unittest.TestCase):
    def test_changed_classification_and_invalidation_conditions_are_detected(self):
        bundle = new_decision_bundle()
        old_thesis = _build_root_ingredients(bundle)
        new_thesis, _ = _build_validated_ingredients(bundle)
        decision = make_human_decision(
            bundle, "DEC-1", current_thesis_version_id=new_thesis.thesis_version_id,
            previous_thesis_version_id=old_thesis.thesis_version_id,
            decision_action=DecisionAction.ADD, as_of=utc(2025, 8, 2),
        )

        comparison = assemble_thesis_version_comparison(
            decision, thesis_versions=bundle["thesis_versions"], validated_asymmetry_assessments=bundle["validated_asymmetry_assessments"],
        )

        self.assertTrue(comparison.has_predecessor)
        self.assertEqual(comparison.previous_thesis_version_id, old_thesis.thesis_version_id)

        self.assertEqual(comparison.previous_survival_state, SurvivalStatus.UNKNOWN)
        self.assertEqual(comparison.current_survival_state, SurvivalStatus.PASS)
        self.assertTrue(comparison.survival_state_changed)

        self.assertEqual(comparison.previous_mispricing_state, MispricingState.NOT_ASSESSED)
        self.assertEqual(comparison.current_mispricing_state, MispricingState.APPEARS_MISPRICED)
        self.assertTrue(comparison.mispricing_state_changed)

        self.assertIsNone(comparison.previous_validated_asymmetry_outcome.classification)
        self.assertEqual(comparison.current_validated_asymmetry_outcome.classification, ValidatedAsymmetryClass.VALIDATED_ASYMMETRY)
        self.assertTrue(comparison.validated_asymmetry_outcome_changed)

        self.assertEqual(comparison.invalidation_conditions_added, ("A key customer relationship lapses.",))
        self.assertEqual(comparison.invalidation_conditions_removed, ())

    def test_unchanged_thesis_reports_no_deltas(self):
        bundle = new_decision_bundle()
        first = _build_root_ingredients(bundle, as_of=utc(2025, 7, 1))
        _build_minimal_thesis_ingredients(bundle, ca_id="CA-OLD-2", ss_id="SS-OLD-2", survival_id="SURV-OLD-2", vaa_id="VAA-OLD-2")
        second = make_thesis_version(
            bundle, "TV-OLD-2", thesis_id="THESIS-1", previous_thesis_version_id="TV-OLD",
            scenario_set_id="SS-OLD-2", validated_asymmetry_assessment_id="VAA-OLD-2",
            invalidation_conditions=("Demand does not materialize.",), as_of=utc(2025, 7, 5),
        )
        decision = make_human_decision(
            bundle, "DEC-1", current_thesis_version_id=second.thesis_version_id,
            previous_thesis_version_id=first.thesis_version_id,
            decision_action=DecisionAction.WATCH,
            decision_reason="No material thesis variable changed; monitoring only.",
            as_of=utc(2025, 7, 6),
        )

        comparison = assemble_thesis_version_comparison(
            decision, thesis_versions=bundle["thesis_versions"], validated_asymmetry_assessments=bundle["validated_asymmetry_assessments"],
        )

        self.assertTrue(comparison.has_predecessor)
        self.assertFalse(comparison.validated_asymmetry_outcome_changed)
        self.assertFalse(comparison.mispricing_state_changed)
        self.assertFalse(comparison.survival_state_changed)
        self.assertFalse(comparison.payoff_state_changed)
        self.assertEqual(comparison.invalidation_conditions_added, ())
        self.assertEqual(comparison.invalidation_conditions_removed, ())


class ComparisonReferentialIntegrityTests(unittest.TestCase):
    def test_missing_current_thesis_version_raises(self):
        bundle = new_decision_bundle()
        thesis = _build_root_ingredients(bundle)
        decision = make_human_decision(
            bundle, "DEC-1", current_thesis_version_id=thesis.thesis_version_id, as_of=utc(2025, 7, 2),
        )
        object.__setattr__(decision, "current_thesis_version_id", "DOES-NOT-EXIST")

        with self.assertRaises(ValueError):
            assemble_thesis_version_comparison(
                decision, thesis_versions=bundle["thesis_versions"], validated_asymmetry_assessments=bundle["validated_asymmetry_assessments"],
            )

    def test_missing_previous_thesis_version_raises(self):
        bundle = new_decision_bundle()
        thesis = _build_root_ingredients(bundle)
        decision = make_human_decision(
            bundle, "DEC-1", current_thesis_version_id=thesis.thesis_version_id, as_of=utc(2025, 7, 2),
        )
        object.__setattr__(decision, "previous_thesis_version_id", "DOES-NOT-EXIST")

        with self.assertRaises(ValueError):
            assemble_thesis_version_comparison(
                decision, thesis_versions=bundle["thesis_versions"], validated_asymmetry_assessments=bundle["validated_asymmetry_assessments"],
            )


class ThesisVersionComparisonConstructionTests(unittest.TestCase):
    def _minimal_no_predecessor_kwargs(self):
        return dict(
            current_thesis_version_id="TV-1", previous_thesis_version_id=None, has_predecessor=False,
            current_validated_asymmetry_outcome=ValidatedAsymmetryOutcome(
                classification=None, refusal_reason=ClassificationRefusalReason.SURVIVAL_UNKNOWN
            ),
            previous_validated_asymmetry_outcome=None, validated_asymmetry_outcome_changed=None,
            current_mispricing_state=MispricingState.NOT_ASSESSED, previous_mispricing_state=None, mispricing_state_changed=None,
            current_survival_state=SurvivalStatus.UNKNOWN, previous_survival_state=None, survival_state_changed=None,
            current_payoff_state=None, previous_payoff_state=None, payoff_state_changed=None,
            current_invalidation_conditions=("A condition.",), previous_invalidation_conditions=None,
            invalidation_conditions_added=None, invalidation_conditions_removed=None,
        )

    def test_valid_no_predecessor_comparison_constructs(self):
        ThesisVersionComparison(**self._minimal_no_predecessor_kwargs())

    def test_has_predecessor_false_with_a_populated_previous_field_is_rejected(self):
        kwargs = self._minimal_no_predecessor_kwargs()
        kwargs["previous_thesis_version_id"] = "TV-0"
        with self.assertRaises(ValueError):
            ThesisVersionComparison(**kwargs)

    def test_has_predecessor_true_with_a_missing_previous_field_is_rejected(self):
        kwargs = self._minimal_no_predecessor_kwargs()
        kwargs["has_predecessor"] = True
        kwargs["previous_thesis_version_id"] = "TV-0"
        # previous_validated_asymmetry_outcome intentionally left None
        with self.assertRaises(ValueError):
            ThesisVersionComparison(**kwargs)

    def test_blank_current_thesis_version_id_is_rejected(self):
        kwargs = self._minimal_no_predecessor_kwargs()
        kwargs["current_thesis_version_id"] = "   "
        with self.assertRaises(ValueError):
            ThesisVersionComparison(**kwargs)

    def test_empty_current_invalidation_conditions_is_rejected(self):
        kwargs = self._minimal_no_predecessor_kwargs()
        kwargs["current_invalidation_conditions"] = ()
        with self.assertRaises(ValueError):
            ThesisVersionComparison(**kwargs)


if __name__ == "__main__":
    unittest.main()
