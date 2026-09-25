"""Tests for `PostmortemAssessment`/`InMemoryPostmortemAssessmentRepository`,
per docs/OUTCOME_POSTMORTEM_V1_DESIGN.md §6-9/§15-16 and
docs/ENGINE_SPEC.md §33.6/§56.6.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import re
import unittest

from investment_engine.open_world_discovery.evaluation import JudgmentValue
from investment_engine.outcomes import (
    AttributionStatus,
    DirectionalJudgment,
    OutcomeQualityJudgment,
    PostmortemAssessment,
)
from tests.counterfactuals.test_ledger import _build_real_decision
from tests.outcomes.fixtures import (
    add_price,
    make_decision_counterfactual,
    make_decision_outcome,
    make_postmortem_assessment,
    new_outcomes_bundle,
    utc,
)


def _build_decision_with_outcome(bundle, decision_id="HD-1", *, absolute_return=0.10, horizon_close=110.0, as_of=utc(2025, 6, 1)):
    decision = _build_real_decision(bundle, decision_id, as_of=as_of)
    add_price(bundle, f"ENTRY-{decision_id}", "SEC-1", dt.date(2025, 6, 1), 100.0, publicly_available_at=utc(2025, 6, 1))
    add_price(bundle, f"HORIZON-{decision_id}", "SEC-1", dt.date(2025, 7, 1), horizon_close, publicly_available_at=utc(2025, 7, 1))
    outcome = make_decision_outcome(
        bundle, f"DO-{decision_id}", decision_id=decision_id,
        entry_price_observation_id=f"ENTRY-{decision_id}", horizon_price_observation_id=f"HORIZON-{decision_id}",
        absolute_return=absolute_return, as_of=utc(2025, 7, 1),
    )
    return decision, outcome


class PostmortemAssessmentConstructionTests(unittest.TestCase):
    def _kwargs(self, **overrides) -> dict:
        defaults = dict(
            postmortem_assessment_id="PM-1", decision_outcome_id="DO-1", decision_id="HD-1",
            methodology_version="methodology_v2.4",
            outcome_quality=OutcomeQualityJudgment.FAVORABLE, outcome_quality_rationale="Positive return over horizon.",
            process_quality=JudgmentValue.TRUE, process_quality_basis="Reasoning was grounded in verifiable evidence.",
            fundamental_outcome_judgment=DirectionalJudgment.CONFIRMED,
            forecast_calibration_judgment=DirectionalJudgment.NOT_EVALUABLE,
            expectations_outcome_judgment=DirectionalJudgment.NOT_EVALUABLE,
            thesis_forecast_rationale="Operating reality evolved as the thesis predicted.",
            attribution_status=AttributionStatus.IDENTIFIED, attribution_rationale="Return traceable to the stated mechanism.",
            counterfactual_comparison_ids=(), counterfactual_rationale=None,
            lesson_category=None, lesson_rationale=None,
            recorded_at=utc(2025, 7, 2),
        )
        defaults.update(overrides)
        return defaults

    def test_valid_assessment_is_accepted(self) -> None:
        assessment = PostmortemAssessment(**self._kwargs())
        self.assertEqual(assessment.outcome_quality, OutcomeQualityJudgment.FAVORABLE)

    def test_blank_postmortem_assessment_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            PostmortemAssessment(**self._kwargs(postmortem_assessment_id="  "))

    def test_non_enum_outcome_quality_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            PostmortemAssessment(**self._kwargs(outcome_quality="FAVORABLE"))

    def test_blank_outcome_quality_rationale_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            PostmortemAssessment(**self._kwargs(outcome_quality_rationale="   "))

    def test_non_judgment_value_process_quality_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            PostmortemAssessment(**self._kwargs(process_quality="TRUE"))

    def test_not_evaluable_process_quality_is_a_legitimate_value(self) -> None:
        assessment = PostmortemAssessment(**self._kwargs(
            process_quality=JudgmentValue.NOT_EVALUABLE, process_quality_basis="Insufficient recorded ex-ante detail.",
        ))
        self.assertEqual(assessment.process_quality, JudgmentValue.NOT_EVALUABLE)

    def test_counterfactual_rationale_required_when_ids_present(self) -> None:
        with self.assertRaises(ValueError):
            PostmortemAssessment(**self._kwargs(counterfactual_comparison_ids=("DC-1",), counterfactual_rationale=None))

    def test_counterfactual_rationale_forbidden_when_ids_absent(self) -> None:
        with self.assertRaises(ValueError):
            PostmortemAssessment(**self._kwargs(counterfactual_comparison_ids=(), counterfactual_rationale="should not be here"))

    def test_lesson_rationale_required_when_category_present(self) -> None:
        with self.assertRaises(ValueError):
            PostmortemAssessment(**self._kwargs(lesson_category="PROCESS_GAP", lesson_rationale=None))

    def test_lesson_rationale_forbidden_when_category_absent(self) -> None:
        with self.assertRaises(ValueError):
            PostmortemAssessment(**self._kwargs(lesson_category=None, lesson_rationale="should not be here"))

    def test_free_text_lesson_category_is_accepted(self) -> None:
        # Open concept, no closed taxonomy -- any non-blank label is valid.
        assessment = PostmortemAssessment(**self._kwargs(
            lesson_category="Should have required a second, independent catalyst before sizing up.",
            lesson_rationale="The original thesis relied on a single, unverified catalyst.",
        ))
        self.assertIsNotNone(assessment.lesson_category)

    def test_naive_recorded_at_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            PostmortemAssessment(**self._kwargs(recorded_at=dt.datetime(2025, 7, 2)))

    def test_no_numeric_universal_score_field_exists(self) -> None:
        # Every field must be identity, an enum/JudgmentValue, a
        # rationale string, a reference id/tuple, or a timestamp --
        # never a raw float/int score.
        numeric_pattern = re.compile(r"\bfloat\b|\bint\b")
        for field in dataclasses.fields(PostmortemAssessment):
            self.assertNotRegex(
                field.type, numeric_pattern,
                msg=f"field {field.name!r} has type {field.type!r}, which looks like a numeric score field",
            )


class PostmortemAssessmentRepositoryHappyPathTests(unittest.TestCase):
    def test_valid_assessment_persists_and_is_retrievable(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_outcome(bundle, "HD-1")
        assessment = make_postmortem_assessment(
            bundle, "PM-1", decision_outcome_id="DO-HD-1", decision_id="HD-1", recorded_at=utc(2025, 7, 2),
        )
        self.assertIs(bundle["postmortems"].get("PM-1"), assessment)
        self.assertEqual(bundle["postmortems"].for_decision("HD-1"), (assessment,))

    def test_factual_decision_outcome_remains_unchanged_after_postmortem_is_recorded(self) -> None:
        bundle = new_outcomes_bundle()
        _, outcome = _build_decision_with_outcome(bundle, "HD-1")
        before = dataclasses.replace(outcome)
        make_postmortem_assessment(
            bundle, "PM-1", decision_outcome_id="DO-HD-1", decision_id="HD-1",
            outcome_quality=OutcomeQualityJudgment.UNFAVORABLE, recorded_at=utc(2025, 7, 2),
        )
        after = bundle["decision_outcomes"].get("DO-HD-1")
        self.assertEqual(before, after)
        self.assertEqual(after.absolute_return, 0.10)

    def test_for_decision_returns_empty_tuple_when_no_assessment_recorded(self) -> None:
        bundle = new_outcomes_bundle()
        self.assertEqual(bundle["postmortems"].for_decision("DOES-NOT-EXIST"), ())

    def test_second_assessment_for_same_outcome_is_rejected(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_outcome(bundle, "HD-1")
        make_postmortem_assessment(bundle, "PM-1", decision_outcome_id="DO-HD-1", decision_id="HD-1", recorded_at=utc(2025, 7, 2))
        with self.assertRaises(ValueError):
            make_postmortem_assessment(bundle, "PM-2", decision_outcome_id="DO-HD-1", decision_id="HD-1", recorded_at=utc(2025, 7, 3))


class PostmortemAssessmentReferentialIntegrityTests(unittest.TestCase):
    def test_missing_decision_outcome_is_rejected(self) -> None:
        bundle = new_outcomes_bundle()
        with self.assertRaises(ValueError):
            make_postmortem_assessment(bundle, "PM-1", decision_outcome_id="DOES-NOT-EXIST", decision_id="HD-1", recorded_at=utc(2025, 7, 2))

    def test_decision_id_mismatch_against_outcome_is_rejected(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_outcome(bundle, "HD-1")
        with self.assertRaises(ValueError):
            make_postmortem_assessment(bundle, "PM-1", decision_outcome_id="DO-HD-1", decision_id="HD-WRONG", recorded_at=utc(2025, 7, 2))

    def test_recorded_at_before_outcome_recorded_at_is_rejected(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_outcome(bundle, "HD-1")
        with self.assertRaises(ValueError):
            make_postmortem_assessment(bundle, "PM-1", decision_outcome_id="DO-HD-1", decision_id="HD-1", recorded_at=utc(2025, 6, 1))

    def test_recorded_at_equal_to_outcome_recorded_at_is_accepted(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_outcome(bundle, "HD-1")
        assessment = make_postmortem_assessment(bundle, "PM-1", decision_outcome_id="DO-HD-1", decision_id="HD-1", recorded_at=utc(2025, 7, 1))
        self.assertEqual(assessment.recorded_at, utc(2025, 7, 1))

    def test_valid_counterfactual_reference_is_accepted(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_outcome(bundle, "HD-1")
        make_decision_counterfactual(bundle, "DC-1", decision_id="HD-1", as_of=utc(2025, 6, 2))
        assessment = make_postmortem_assessment(
            bundle, "PM-1", decision_outcome_id="DO-HD-1", decision_id="HD-1",
            counterfactual_comparison_ids=("DC-1",), counterfactual_rationale="Holding would have avoided the drawdown.",
            recorded_at=utc(2025, 7, 2),
        )
        self.assertEqual(assessment.counterfactual_comparison_ids, ("DC-1",))

    def test_invalid_counterfactual_reference_is_rejected(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_outcome(bundle, "HD-1")
        with self.assertRaises(ValueError):
            make_postmortem_assessment(
                bundle, "PM-1", decision_outcome_id="DO-HD-1", decision_id="HD-1",
                counterfactual_comparison_ids=("DOES-NOT-EXIST",), counterfactual_rationale="n/a",
                recorded_at=utc(2025, 7, 2),
            )

    def test_counterfactual_reference_from_a_different_decision_is_rejected(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_outcome(bundle, "HD-1")
        _build_real_decision(bundle, "HD-2", company_id="COMPANY-2", security_id="SEC-2")
        make_decision_counterfactual(
            bundle, "DC-OTHER", decision_id="HD-2", company_id="COMPANY-2", security_id="SEC-2", as_of=utc(2025, 6, 2),
        )
        with self.assertRaises(ValueError):
            make_postmortem_assessment(
                bundle, "PM-1", decision_outcome_id="DO-HD-1", decision_id="HD-1",
                counterfactual_comparison_ids=("DC-OTHER",), counterfactual_rationale="n/a",
                recorded_at=utc(2025, 7, 2),
            )


class PostmortemAssessmentDirectionalJudgmentTests(unittest.TestCase):
    def test_confirmed_contradicted_partially_confirmed_and_not_evaluable_are_all_representable(self) -> None:
        # Each value is exercised on the dataclass directly (not via
        # repository add()), since at most one PostmortemAssessment may
        # attach to a given DecisionOutcome (see the cardinality test
        # above) -- these are all-distinct standalone constructions.
        for value in DirectionalJudgment:
            obj = PostmortemAssessment(
                postmortem_assessment_id=f"PM-DJ-{value.value}", decision_outcome_id="DO-HD-1", decision_id="HD-1",
                methodology_version="methodology_v2.4",
                outcome_quality=OutcomeQualityJudgment.NOT_EVALUABLE, outcome_quality_rationale="n/a",
                process_quality=JudgmentValue.NOT_EVALUABLE, process_quality_basis="n/a",
                fundamental_outcome_judgment=value, forecast_calibration_judgment=value, expectations_outcome_judgment=value,
                thesis_forecast_rationale="n/a",
                attribution_status=AttributionStatus.NOT_EVALUABLE, attribution_rationale="n/a",
                counterfactual_comparison_ids=(), counterfactual_rationale=None,
                lesson_category=None, lesson_rationale=None,
                recorded_at=utc(2025, 7, 2),
            )
            self.assertEqual(obj.fundamental_outcome_judgment, value)

    def test_underidentified_attribution_is_accepted(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_outcome(bundle, "HD-1")
        assessment = make_postmortem_assessment(
            bundle, "PM-1", decision_outcome_id="DO-HD-1", decision_id="HD-1",
            attribution_status=AttributionStatus.UNDERIDENTIFIED,
            attribution_rationale="Return appears driven by an unrelated event, not the thesis mechanism.",
            recorded_at=utc(2025, 7, 2),
        )
        self.assertEqual(assessment.attribution_status, AttributionStatus.UNDERIDENTIFIED)


class AcceptanceExampleTests(unittest.TestCase):
    """Part E of the implementation task / §16 of the approved design:
    both a profitable-but-poorly-reasoned and an unprofitable-but-
    reasonable decision must be representable without contradiction --
    the core methodological invariant (Principle 6: price performance
    is not sufficient evidence that reasoning was correct, and a loss
    is not sufficient evidence it was incorrect)."""

    def test_case_1_positive_return_with_contradicted_forecast_and_poor_process(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_outcome(bundle, "HD-1", absolute_return=0.40, horizon_close=140.0)
        assessment = make_postmortem_assessment(
            bundle, "PM-1", decision_outcome_id="DO-HD-1", decision_id="HD-1",
            outcome_quality=OutcomeQualityJudgment.FAVORABLE,
            outcome_quality_rationale="Price outcome strongly positive over the horizon.",
            process_quality=JudgmentValue.FALSE,
            process_quality_basis="decision_reason cited an unverified rumor with no falsifiable grounding available at decision time.",
            fundamental_outcome_judgment=DirectionalJudgment.CONTRADICTED,
            forecast_calibration_judgment=DirectionalJudgment.NOT_EVALUABLE,
            expectations_outcome_judgment=DirectionalJudgment.NOT_EVALUABLE,
            thesis_forecast_rationale="The stated mechanism did not occur; the price move was driven by an unrelated event.",
            attribution_status=AttributionStatus.UNDERIDENTIFIED,
            attribution_rationale="Return appears driven by an unrelated corporate event, not the thesis mechanism.",
            recorded_at=utc(2025, 7, 2),
        )
        self.assertEqual(assessment.outcome_quality, OutcomeQualityJudgment.FAVORABLE)
        self.assertEqual(assessment.process_quality, JudgmentValue.FALSE)
        self.assertEqual(assessment.fundamental_outcome_judgment, DirectionalJudgment.CONTRADICTED)
        self.assertEqual(assessment.attribution_status, AttributionStatus.UNDERIDENTIFIED)

    def test_case_2_negative_return_with_good_process_and_reasonable_thesis(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_outcome(bundle, "HD-1", absolute_return=-0.20, horizon_close=80.0)
        assessment = make_postmortem_assessment(
            bundle, "PM-1", decision_outcome_id="DO-HD-1", decision_id="HD-1",
            outcome_quality=OutcomeQualityJudgment.UNFAVORABLE,
            outcome_quality_rationale="Price outcome clearly negative over the horizon.",
            process_quality=JudgmentValue.TRUE,
            process_quality_basis=(
                "Reasoning cited verifiable, falsifiable grounding available at decision time; the adverse event "
                "fell outside every stated invalidation condition and was not knowable ex-ante."
            ),
            fundamental_outcome_judgment=DirectionalJudgment.PARTIALLY_CONFIRMED,
            forecast_calibration_judgment=DirectionalJudgment.NOT_EVALUABLE,
            expectations_outcome_judgment=DirectionalJudgment.NOT_EVALUABLE,
            thesis_forecast_rationale="The core thesis mechanism was on track; an unrelated exogenous shock caused the loss.",
            attribution_status=AttributionStatus.IDENTIFIED,
            attribution_rationale="Loss traceable to a specific, named exogenous event, not a flaw in the original reasoning.",
            recorded_at=utc(2025, 7, 2),
        )
        self.assertEqual(assessment.outcome_quality, OutcomeQualityJudgment.UNFAVORABLE)
        self.assertEqual(assessment.process_quality, JudgmentValue.TRUE)
        self.assertEqual(assessment.attribution_status, AttributionStatus.IDENTIFIED)


if __name__ == "__main__":
    unittest.main()
