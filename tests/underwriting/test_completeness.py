"""Tests for `ScenarioCompletenessAssessment`, per docs/ENGINE_SPEC.md
§81.9 and data_model.md §9.7.
"""

from __future__ import annotations

import unittest

from investment_engine.underwriting import (
    OmittedRiskResolutionStatus,
    OmittedRiskReview,
    ScenarioCompletenessAssessment,
    has_unresolved_applicable_omitted_risk,
)
from tests.underwriting.fixtures import (
    make_completeness_assessment,
    make_insufficient_reference_class_result,
    make_ready_causal_analysis,
    make_scenario_set,
    new_underwriting_bundle,
    utc,
)


def _review(**overrides) -> OmittedRiskReview:
    defaults = dict(risk_category="financing failure", applicable=False, rationale="Ample runway.")
    defaults.update(overrides)
    return OmittedRiskReview(**defaults)


def _assessment(**overrides) -> ScenarioCompletenessAssessment:
    defaults = dict(
        completeness_assessment_id="SCA-STANDALONE", scenario_set_id="SS-STANDALONE",
        reviews=(_review(),), probability_anchor_notes="Anchored to reference-class base rate.",
        reference_class_selection_result_id=None,
        company_specific_adjustment_notes="No company-specific adjustment applied.",
        probability_uncertainty_note="Wide uncertainty given a thin reference class.",
        tail_loss_mechanism_note="No material tail-loss mechanism identified.",
        as_of_time=utc(2025, 1, 3), detected_at=utc(2025, 1, 3), ingested_at=utc(2025, 1, 3), recorded_at=utc(2025, 1, 3),
    )
    defaults.update(overrides)
    return ScenarioCompletenessAssessment(**defaults)


class OmittedRiskReviewTests(unittest.TestCase):
    def test_valid_review_is_accepted(self) -> None:
        review = _review()
        self.assertFalse(review.applicable)

    def test_blank_risk_category_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _review(risk_category="  ")

    def test_non_bool_applicable_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _review(applicable="yes")

    def test_blank_rationale_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _review(rationale="")

    def test_applicable_true_still_requires_rationale(self) -> None:
        # Both applicable=True and applicable=False require a rationale --
        # "not applicable because..." is as much a conclusion as
        # "applicable because...".
        with self.assertRaises(ValueError):
            _review(applicable=True, rationale="")


class OmittedRiskResolutionStatusTests(unittest.TestCase):
    def test_applicable_true_requires_a_resolution_status(self) -> None:
        with self.assertRaises(ValueError):
            _review(applicable=True, resolution_status=None)

    def test_applicable_true_rejects_a_non_member_resolution_status(self) -> None:
        with self.assertRaises(ValueError):
            _review(applicable=True, resolution_status="RESOLVED")

    def test_applicable_false_requires_resolution_status_none(self) -> None:
        with self.assertRaises(ValueError):
            _review(applicable=False, resolution_status=OmittedRiskResolutionStatus.RESOLVED)

    def test_applicable_true_with_resolved_is_accepted(self) -> None:
        review = _review(applicable=True, resolution_status=OmittedRiskResolutionStatus.RESOLVED)
        self.assertEqual(review.resolution_status, OmittedRiskResolutionStatus.RESOLVED)

    def test_applicable_true_with_unresolved_is_accepted(self) -> None:
        review = _review(applicable=True, resolution_status=OmittedRiskResolutionStatus.UNRESOLVED)
        self.assertEqual(review.resolution_status, OmittedRiskResolutionStatus.UNRESOLVED)

    def test_applicable_true_with_not_assessed_is_accepted(self) -> None:
        review = _review(applicable=True, resolution_status=OmittedRiskResolutionStatus.NOT_ASSESSED)
        self.assertEqual(review.resolution_status, OmittedRiskResolutionStatus.NOT_ASSESSED)

    def test_applicable_false_with_no_resolution_status_is_accepted(self) -> None:
        review = _review(applicable=False)
        self.assertIsNone(review.resolution_status)


class HasUnresolvedApplicableOmittedRiskTests(unittest.TestCase):
    def test_no_applicable_reviews_at_all_does_not_cap(self) -> None:
        assessment = _assessment(reviews=(_review(applicable=False),))
        self.assertFalse(has_unresolved_applicable_omitted_risk(assessment))

    def test_applicable_and_resolved_does_not_cap(self) -> None:
        assessment = _assessment(reviews=(
            _review(applicable=True, resolution_status=OmittedRiskResolutionStatus.RESOLVED),
        ))
        self.assertFalse(has_unresolved_applicable_omitted_risk(assessment))

    def test_applicable_and_unresolved_caps(self) -> None:
        assessment = _assessment(reviews=(
            _review(applicable=True, resolution_status=OmittedRiskResolutionStatus.UNRESOLVED),
        ))
        self.assertTrue(has_unresolved_applicable_omitted_risk(assessment))

    def test_applicable_and_not_assessed_caps_the_same_as_unresolved(self) -> None:
        # NOT_ASSESSED is a distinct stored fact from UNRESOLVED, but must
        # cap identically -- absence of a confirmed resolution is never
        # treated as if it were resolved.
        assessment = _assessment(reviews=(
            _review(applicable=True, resolution_status=OmittedRiskResolutionStatus.NOT_ASSESSED),
        ))
        self.assertTrue(has_unresolved_applicable_omitted_risk(assessment))

    def test_one_resolved_and_one_unresolved_still_caps(self) -> None:
        assessment = _assessment(reviews=(
            _review(risk_category="financing failure", applicable=True, resolution_status=OmittedRiskResolutionStatus.RESOLVED),
            _review(risk_category="customer concentration", applicable=True, resolution_status=OmittedRiskResolutionStatus.UNRESOLVED),
        ))
        self.assertTrue(has_unresolved_applicable_omitted_risk(assessment))

    def test_multiple_resolved_reviews_do_not_cap(self) -> None:
        assessment = _assessment(reviews=(
            _review(risk_category="financing failure", applicable=True, resolution_status=OmittedRiskResolutionStatus.RESOLVED),
            _review(risk_category="customer concentration", applicable=True, resolution_status=OmittedRiskResolutionStatus.RESOLVED),
        ))
        self.assertFalse(has_unresolved_applicable_omitted_risk(assessment))


class ScenarioCompletenessAssessmentTests(unittest.TestCase):
    def test_valid_assessment_is_accepted(self) -> None:
        assessment = _assessment()
        self.assertEqual(len(assessment.reviews), 1)

    def test_empty_reviews_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _assessment(reviews=())

    def test_duplicate_risk_category_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _assessment(reviews=(_review(risk_category="financing failure"), _review(risk_category="Financing Failure")))

    def test_different_risk_categories_are_accepted(self) -> None:
        assessment = _assessment(reviews=(
            _review(risk_category="financing failure"),
            _review(
                risk_category="customer concentration", applicable=True, rationale="Top 1 customer is 40% of revenue.",
                resolution_status=OmittedRiskResolutionStatus.UNRESOLVED,
            ),
        ))
        self.assertEqual(len(assessment.reviews), 2)

    def test_non_review_entry_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _assessment(reviews=("not-a-review",))

    def test_blank_probability_anchor_notes_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _assessment(probability_anchor_notes="")

    def test_blank_company_specific_adjustment_notes_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _assessment(company_specific_adjustment_notes="   ")

    def test_blank_probability_uncertainty_note_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _assessment(probability_uncertainty_note="")

    def test_blank_tail_loss_mechanism_note_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _assessment(tail_loss_mechanism_note="")

    def test_naive_datetime_is_rejected(self) -> None:
        import datetime as dt
        with self.assertRaises(ValueError):
            _assessment(as_of_time=dt.datetime(2025, 1, 3))

    def test_empty_scenario_set_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _assessment(scenario_set_id="")


class ScenarioCompletenessAssessmentRepositoryTests(unittest.TestCase):
    def test_valid_assessment_persists_and_is_retrievable(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        assessment = make_completeness_assessment(bundle, "SCA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 3))
        self.assertIs(bundle["completeness"].get("SCA-1"), assessment)

    def test_duplicate_completeness_assessment_id_is_rejected(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        make_completeness_assessment(bundle, "SCA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 3))
        with self.assertRaises(ValueError):
            make_completeness_assessment(bundle, "SCA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 3))

    def test_missing_scenario_set_is_rejected(self) -> None:
        bundle = new_underwriting_bundle()
        with self.assertRaises(ValueError):
            make_completeness_assessment(bundle, "SCA-1", scenario_set_id="DOES-NOT-EXIST", as_of=utc(2025, 1, 3))

    def test_pit_violation_before_scenario_set_is_rejected(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 10))
        with self.assertRaises(ValueError):
            make_completeness_assessment(bundle, "SCA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 1))

    def test_missing_reference_class_selection_result_is_rejected(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        with self.assertRaises(ValueError):
            make_completeness_assessment(
                bundle, "SCA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 3),
                reference_class_selection_result_id="DOES-NOT-EXIST",
            )

    def test_reference_class_selection_result_company_mismatch_is_rejected(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", company_id="COMPANY-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", company_id="COMPANY-1", as_of=utc(2025, 1, 2))
        rc = make_insufficient_reference_class_result(bundle, "RCQ-1", company_id="COMPANY-2", as_of=utc(2025, 1, 1))
        with self.assertRaises(ValueError):
            make_completeness_assessment(
                bundle, "SCA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 3),
                reference_class_selection_result_id=rc.selection_result_id,
            )

    def test_valid_reference_class_selection_result_is_accepted(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", company_id="COMPANY-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", company_id="COMPANY-1", as_of=utc(2025, 1, 2))
        rc = make_insufficient_reference_class_result(bundle, "RCQ-1", company_id="COMPANY-1", as_of=utc(2025, 1, 1))
        assessment = make_completeness_assessment(
            bundle, "SCA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 3),
            reference_class_selection_result_id=rc.selection_result_id,
        )
        self.assertEqual(assessment.reference_class_selection_result_id, rc.selection_result_id)

    def test_multiple_assessments_for_the_same_scenario_set_are_both_retained(self) -> None:
        # data_model.md: "append-only per scenario set" -- a re-review is
        # not a correction to a prior one; both survive.
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        first = make_completeness_assessment(bundle, "SCA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 3))
        second = make_completeness_assessment(bundle, "SCA-2", scenario_set_id="SS-1", as_of=utc(2025, 2, 1))
        self.assertEqual(set(bundle["completeness"].for_scenario_set("SS-1")), {first, second})


class ScenarioCompletenessAssessmentTamperingTests(unittest.TestCase):
    def test_repository_rejects_a_review_rationale_tampered_after_construction(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        review = _review()
        assessment = ScenarioCompletenessAssessment(
            completeness_assessment_id="SCA-1", scenario_set_id="SS-1", reviews=(review,),
            probability_anchor_notes="Anchor.", reference_class_selection_result_id=None,
            company_specific_adjustment_notes="Adjustment.", probability_uncertainty_note="Uncertainty.",
            tail_loss_mechanism_note="Tail-loss mechanism.",
            as_of_time=utc(2025, 1, 3), detected_at=utc(2025, 1, 3), ingested_at=utc(2025, 1, 3), recorded_at=utc(2025, 1, 3),
        )
        object.__setattr__(assessment.reviews[0], "rationale", "")
        with self.assertRaises(ValueError):
            bundle["completeness"].add(assessment)

    def test_repository_rejects_a_scenario_set_id_tampered_after_construction(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        assessment = ScenarioCompletenessAssessment(
            completeness_assessment_id="SCA-1", scenario_set_id="SS-1", reviews=(_review(),),
            probability_anchor_notes="Anchor.", reference_class_selection_result_id=None,
            company_specific_adjustment_notes="Adjustment.", probability_uncertainty_note="Uncertainty.",
            tail_loss_mechanism_note="Tail-loss mechanism.",
            as_of_time=utc(2025, 1, 3), detected_at=utc(2025, 1, 3), ingested_at=utc(2025, 1, 3), recorded_at=utc(2025, 1, 3),
        )
        object.__setattr__(assessment, "scenario_set_id", "DOES-NOT-EXIST")
        with self.assertRaises(ValueError):
            bundle["completeness"].add(assessment)

    def test_repository_rejects_a_resolution_status_tampered_to_none_after_construction(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        review = _review(applicable=True, resolution_status=OmittedRiskResolutionStatus.RESOLVED)
        assessment = ScenarioCompletenessAssessment(
            completeness_assessment_id="SCA-1", scenario_set_id="SS-1", reviews=(review,),
            probability_anchor_notes="Anchor.", reference_class_selection_result_id=None,
            company_specific_adjustment_notes="Adjustment.", probability_uncertainty_note="Uncertainty.",
            tail_loss_mechanism_note="Tail-loss mechanism.",
            as_of_time=utc(2025, 1, 3), detected_at=utc(2025, 1, 3), ingested_at=utc(2025, 1, 3), recorded_at=utc(2025, 1, 3),
        )
        object.__setattr__(assessment.reviews[0], "resolution_status", None)
        with self.assertRaises(ValueError):
            bundle["completeness"].add(assessment)


if __name__ == "__main__":
    unittest.main()
