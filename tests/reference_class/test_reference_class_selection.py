"""Phase 6, first slice: Reference-Class Preregistration and Selection
Integrity, per docs/ENGINE_SPEC.md §28-29, §81.8, §81.17.

Critical distinction under test throughout: a reference class is
preregistered — matching methodology, candidate hierarchy, and success
definition are frozen BEFORE any historical case is examined — and case
MATCHING INPUTS are structurally separate from case OUTCOMES, so
inclusion in a reference class can never depend on knowing whether a case
later succeeded.
"""

from __future__ import annotations

import dataclasses
import unittest

from investment_engine.reference_class import (
    CandidateClassResult,
    ExclusionReason,
    HistoricalCase,
    MatchingCriterion,
    MatchOperator,
    ReferenceClassSelectionResult,
    ReferenceClassSelector,
    ReferenceClassSpecification,
    SelectionStatus,
)
from tests.reference_class.fixtures import add_case, add_outcome, make_candidate, make_specification, new_reference_class_bundle, utc

_SECTOR_EQUALS_SOFTWARE = MatchingCriterion(feature_name="sector", operator=MatchOperator.EQUALS, value="SOFTWARE")
_MARKET_WIDE = MatchingCriterion(feature_name="event_family", operator=MatchOperator.EQUALS, value="FIRST_HYPERSCALER_WIN")


class PreregistrationTests(unittest.TestCase):
    def test_specification_is_immutable_after_use(self) -> None:
        bundle = new_reference_class_bundle()
        candidate = make_candidate("C1", hierarchy_position=0)
        make_specification(bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=("CASE-1",), preregistered_at=utc(2025, 1, 1))

        with self.assertRaises(ValueError):
            make_specification(bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=("CASE-1",), preregistered_at=utc(2025, 1, 1))

    def test_matching_rules_are_recorded_before_any_case_exists(self) -> None:
        bundle = new_reference_class_bundle()
        candidate = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        specification = make_specification(bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=("CASE-1",), preregistered_at=utc(2025, 1, 1))

        # No HistoricalCase/CaseOutcome exists anywhere in the bundle yet.
        self.assertEqual(len(specification.candidate_classes), 1)
        self.assertEqual(specification.candidate_classes[0].matching_criteria, (_SECTOR_EQUALS_SOFTWARE,))

    def test_success_definition_must_be_recorded_before_construction_succeeds(self) -> None:
        bundle = new_reference_class_bundle()
        candidate = make_candidate("C1", hierarchy_position=0)
        with self.assertRaises(ValueError):
            make_specification(bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=("CASE-1",), preregistered_at=utc(2025, 1, 1), success_definition="")

    def test_candidate_case_universe_must_be_non_empty(self) -> None:
        bundle = new_reference_class_bundle()
        candidate = make_candidate("C1", hierarchy_position=0)
        with self.assertRaises(ValueError):
            make_specification(bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=(), preregistered_at=utc(2025, 1, 1))

    def test_success_rule_id_must_be_recorded_before_construction_succeeds(self) -> None:
        bundle = new_reference_class_bundle()
        candidate = make_candidate("C1", hierarchy_position=0)
        with self.assertRaises(ValueError):
            make_specification(bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=("CASE-1",), preregistered_at=utc(2025, 1, 1), success_rule_id="")

    def test_changing_rules_requires_a_new_specification_id(self) -> None:
        bundle = new_reference_class_bundle()
        candidate_v1 = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        make_specification(bundle, "SPEC-1", candidate_classes=(candidate_v1,), candidate_case_universe=("CASE-1",), preregistered_at=utc(2025, 1, 1))

        candidate_v2 = make_candidate("C1", hierarchy_position=0, criteria=(_MARKET_WIDE,))
        # A genuinely different specification (different matching rule) is
        # only representable as a NEW id -- there is no update/patch path.
        specification_v2 = make_specification(bundle, "SPEC-2", candidate_classes=(candidate_v2,), candidate_case_universe=("CASE-1",), preregistered_at=utc(2025, 1, 1), matching_rule_version="v2")

        self.assertNotEqual(specification_v2.reference_class_query_id, "SPEC-1")
        original = bundle["specifications"].get("SPEC-1")
        self.assertEqual(original.candidate_classes[0].matching_criteria, (_SECTOR_EQUALS_SOFTWARE,))


class OutcomeBlindnessTests(unittest.TestCase):
    def test_matching_cannot_access_outcome_fields(self) -> None:
        # Structural: MatchingCriterion.matches() takes only
        # matching_inputs -- there is no parameter through which an
        # outcome could even be passed.
        params = list(dataclasses.fields(HistoricalCase))
        field_names = {f.name for f in params}
        self.assertNotIn("is_success", field_names)
        self.assertNotIn("outcome_metric_value", field_names)

    def test_identical_matching_inputs_with_different_outcomes_receive_identical_eligibility(self) -> None:
        bundle = new_reference_class_bundle()
        candidate = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        specification = make_specification(bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=("CASE-WIN", "CASE-LOSE"), preregistered_at=utc(2025, 1, 1))
        add_case(bundle, "CASE-WIN", event_time=utc(2021, 6, 1), matching_inputs={"sector": "SOFTWARE"})
        add_outcome(bundle, "CASE-WIN", is_success=True, outcome_metric_value=0.5, outcome_resolved_at=utc(2022, 6, 1))
        add_case(bundle, "CASE-LOSE", event_time=utc(2021, 6, 1), matching_inputs={"sector": "SOFTWARE"})
        add_outcome(bundle, "CASE-LOSE", is_success=False, outcome_metric_value=0.0, outcome_resolved_at=utc(2022, 6, 1))

        result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-1")

        candidate_result = result.candidate_results[0]
        self.assertIn("CASE-WIN", candidate_result.included_case_ids)
        self.assertIn("CASE-LOSE", candidate_result.included_case_ids)


class PointInTimeTests(unittest.TestCase):
    def test_future_matching_information_cannot_qualify_a_historical_case(self) -> None:
        bundle = new_reference_class_bundle()
        candidate = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        specification = make_specification(bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=("CASE-1",), preregistered_at=utc(2025, 1, 1))
        # The sector classification is only disclosed in 2023, two years
        # after the 2021 event -- it must not qualify the case.
        add_case(bundle, "CASE-1", event_time=utc(2021, 6, 1), matching_inputs={"sector": "SOFTWARE"}, matching_input_publicly_available_at=utc(2023, 1, 1))
        add_outcome(bundle, "CASE-1", is_success=True, outcome_metric_value=0.5, outcome_resolved_at=utc(2023, 6, 1))

        result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-1")

        candidate_result = result.candidate_results[0]
        self.assertEqual(candidate_result.sample_size, 0)
        self.assertEqual(candidate_result.exclusion_reasons["CASE-1"], ExclusionReason.MATCHING_INPUT_NOT_PIT_VALID)

    def test_unresolved_outcome_cannot_enter_statistics(self) -> None:
        bundle = new_reference_class_bundle()
        candidate = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        specification = make_specification(bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=("CASE-1",), preregistered_at=utc(2025, 1, 1))
        add_case(bundle, "CASE-1", event_time=utc(2021, 6, 1), matching_inputs={"sector": "SOFTWARE"})
        add_outcome(bundle, "CASE-1", is_success=True, outcome_metric_value=0.5, outcome_resolved_at=utc(2026, 1, 1))

        early_result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-early")
        late_result = bundle["selector"].select(specification, as_of=utc(2026, 6, 1), detected_at=utc(2026, 6, 1), run_id="run-late")

        self.assertEqual(early_result.candidate_results[0].sample_size, 0)
        self.assertEqual(early_result.candidate_results[0].exclusion_reasons["CASE-1"], ExclusionReason.OUTCOME_NOT_YET_RESOLVED)
        self.assertEqual(late_result.candidate_results[0].sample_size, 1)

    def test_later_knowledge_does_not_alter_an_earlier_frozen_result(self) -> None:
        bundle = new_reference_class_bundle()
        candidate = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        specification = make_specification(bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=("CASE-1",), preregistered_at=utc(2025, 1, 1))
        add_case(bundle, "CASE-1", event_time=utc(2021, 6, 1), matching_inputs={"sector": "SOFTWARE"})
        add_outcome(bundle, "CASE-1", is_success=True, outcome_metric_value=0.5, outcome_resolved_at=utc(2022, 6, 1))

        frozen_result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-1")

        add_case(bundle, "CASE-2", event_time=utc(2021, 7, 1), matching_inputs={"sector": "SOFTWARE"})
        add_outcome(bundle, "CASE-2", is_success=False, outcome_metric_value=0.0, outcome_resolved_at=utc(2022, 7, 1))

        reloaded = bundle["results"].get(frozen_result.selection_result_id)
        self.assertEqual(reloaded.candidate_results[0].sample_size, 1)
        self.assertIs(reloaded, frozen_result)


class SelectionIntegrityTests(unittest.TestCase):
    def test_all_candidate_classes_considered_are_preserved(self) -> None:
        bundle = new_reference_class_bundle()
        candidate_specific = make_candidate("SPECIFIC", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        candidate_broad = make_candidate("BROAD", hierarchy_position=1, criteria=(_MARKET_WIDE,))
        specification = make_specification(bundle, "SPEC-1", candidate_classes=(candidate_specific, candidate_broad), candidate_case_universe=("CASE-1",), preregistered_at=utc(2025, 1, 1))
        add_case(bundle, "CASE-1", event_time=utc(2021, 6, 1), matching_inputs={"sector": "SOFTWARE", "event_family": "FIRST_HYPERSCALER_WIN"})
        add_outcome(bundle, "CASE-1", is_success=True, outcome_metric_value=0.5, outcome_resolved_at=utc(2022, 6, 1))

        result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-1")

        self.assertEqual({r.class_id for r in result.candidate_results}, {"SPECIFIC", "BROAD"})

    def test_exclusions_carry_rule_grounded_reasons(self) -> None:
        bundle = new_reference_class_bundle()
        candidate = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        specification = make_specification(bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=("CASE-1", "CASE-DOES-NOT-EXIST"), preregistered_at=utc(2025, 1, 1))
        add_case(bundle, "CASE-1", event_time=utc(2021, 6, 1), matching_inputs={"sector": "HARDWARE"})
        add_outcome(bundle, "CASE-1", is_success=True, outcome_metric_value=0.5, outcome_resolved_at=utc(2022, 6, 1))

        result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-1")

        candidate_result = result.candidate_results[0]
        self.assertEqual(candidate_result.exclusion_reasons["CASE-1"], ExclusionReason.FAILS_CRITERION)
        self.assertEqual(candidate_result.exclusion_reasons["CASE-DOES-NOT-EXIST"], ExclusionReason.CASE_NOT_FOUND)

    def test_fallback_rule_use_is_recorded(self) -> None:
        bundle = new_reference_class_bundle()
        candidate_specific = make_candidate("SPECIFIC", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        candidate_broad = make_candidate("BROAD", hierarchy_position=1, criteria=(_MARKET_WIDE,))
        specification = make_specification(bundle, "SPEC-1", candidate_classes=(candidate_specific, candidate_broad), candidate_case_universe=("CASE-1",), preregistered_at=utc(2025, 1, 1))
        # No case matches "SPECIFIC" (wrong sector), but the broader
        # fallback (event_family only) does match.
        add_case(bundle, "CASE-1", event_time=utc(2021, 6, 1), matching_inputs={"sector": "HARDWARE", "event_family": "FIRST_HYPERSCALER_WIN"})
        add_outcome(bundle, "CASE-1", is_success=True, outcome_metric_value=0.5, outcome_resolved_at=utc(2022, 6, 1))

        result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-1")

        self.assertTrue(result.fallback_used)
        self.assertEqual(result.selected_class_id, "BROAD")

    def test_insufficient_reference_class_is_reported_rather_than_forced(self) -> None:
        bundle = new_reference_class_bundle()
        candidate = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        # The universe is frozen and non-empty, but references only a case
        # id that was never added to the case repository -- CASE_NOT_FOUND
        # for every candidate still legitimately yields INSUFFICIENT_
        # REFERENCE_CLASS, never a forced selection.
        specification = make_specification(bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=("CASE-DOES-NOT-EXIST",), preregistered_at=utc(2025, 1, 1))

        result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-1")

        self.assertEqual(result.status, SelectionStatus.INSUFFICIENT_REFERENCE_CLASS)
        self.assertIsNone(result.selected_class_id)


class DeterministicStatisticsTests(unittest.TestCase):
    def test_statistics_are_computed_deterministically_from_eligible_resolved_cases(self) -> None:
        bundle = new_reference_class_bundle()
        candidate = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        specification = make_specification(bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=tuple(f"CASE-{i}" for i in range(4)), preregistered_at=utc(2025, 1, 1))
        for i, (success, value) in enumerate([(True, 0.4), (True, 0.2), (False, 0.0), (False, 0.1)]):
            add_case(bundle, f"CASE-{i}", event_time=utc(2021, 1, i + 1), matching_inputs={"sector": "SOFTWARE"})
            add_outcome(bundle, f"CASE-{i}", is_success=success, outcome_metric_value=value, outcome_resolved_at=utc(2022, 1, 1))

        result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-1")

        candidate_result = result.candidate_results[0]
        self.assertEqual(candidate_result.sample_size, 4)
        self.assertAlmostEqual(candidate_result.success_rate, 0.5)
        self.assertAlmostEqual(candidate_result.median_outcome, 0.15)
        self.assertAlmostEqual(candidate_result.historical_distribution, (0.0, 0.1, 0.2, 0.4))
        self.assertIsNotNone(candidate_result.dispersion)
        self.assertEqual(candidate_result.dispersion_definition, "POPULATION_STANDARD_DEVIATION")


class AlternativeSensitivityTests(unittest.TestCase):
    def test_selected_and_alternative_results_are_both_preserved(self) -> None:
        bundle = new_reference_class_bundle()
        candidate_specific = make_candidate("SPECIFIC", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        candidate_broad = make_candidate("BROAD", hierarchy_position=1, criteria=(_MARKET_WIDE,))
        specification = make_specification(bundle, "SPEC-1", candidate_classes=(candidate_specific, candidate_broad), candidate_case_universe=("CASE-1", "CASE-2"), preregistered_at=utc(2025, 1, 1))
        add_case(bundle, "CASE-1", event_time=utc(2021, 6, 1), matching_inputs={"sector": "SOFTWARE", "event_family": "FIRST_HYPERSCALER_WIN"})
        add_outcome(bundle, "CASE-1", is_success=True, outcome_metric_value=0.5, outcome_resolved_at=utc(2022, 6, 1))
        add_case(bundle, "CASE-2", event_time=utc(2021, 7, 1), matching_inputs={"sector": "HARDWARE", "event_family": "FIRST_HYPERSCALER_WIN"})
        add_outcome(bundle, "CASE-2", is_success=False, outcome_metric_value=0.0, outcome_resolved_at=utc(2022, 7, 1))

        result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-1")

        self.assertEqual(result.selected_class_id, "SPECIFIC")
        alternatives = result.alternative_results()
        self.assertEqual(len(alternatives), 1)
        self.assertEqual(alternatives[0].class_id, "BROAD")

    def test_reasonable_alternative_can_produce_a_different_conclusion_without_being_hidden(self) -> None:
        bundle = new_reference_class_bundle()
        candidate_specific = make_candidate("SPECIFIC", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        candidate_broad = make_candidate("BROAD", hierarchy_position=1, criteria=(_MARKET_WIDE,))
        specification = make_specification(bundle, "SPEC-1", candidate_classes=(candidate_specific, candidate_broad), candidate_case_universe=("CASE-1", "CASE-2"), preregistered_at=utc(2025, 1, 1))
        add_case(bundle, "CASE-1", event_time=utc(2021, 6, 1), matching_inputs={"sector": "SOFTWARE", "event_family": "FIRST_HYPERSCALER_WIN"})
        add_outcome(bundle, "CASE-1", is_success=True, outcome_metric_value=0.5, outcome_resolved_at=utc(2022, 6, 1))
        add_case(bundle, "CASE-2", event_time=utc(2021, 7, 1), matching_inputs={"sector": "HARDWARE", "event_family": "FIRST_HYPERSCALER_WIN"})
        add_outcome(bundle, "CASE-2", is_success=False, outcome_metric_value=0.0, outcome_resolved_at=utc(2022, 7, 1))

        result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-1")

        selected = result.candidate_result("SPECIFIC")
        alternative = result.candidate_result("BROAD")
        self.assertEqual(selected.success_rate, 1.0)
        self.assertEqual(alternative.success_rate, 0.5)

    def test_reference_class_conclusion_changed_by_reasonable_alternatives(self) -> None:
        """The required §81.17 adversarial test family: 'reference-class
        conclusion changed by reasonable alternatives.'"""
        bundle = new_reference_class_bundle()
        candidate_specific = make_candidate("SPECIFIC", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        candidate_broad = make_candidate("BROAD", hierarchy_position=1, criteria=(_MARKET_WIDE,))
        specification = make_specification(
            bundle, "SPEC-1", candidate_classes=(candidate_specific, candidate_broad),
            candidate_case_universe=("CASE-1", "CASE-2", "CASE-3"), preregistered_at=utc(2025, 1, 1),
            materiality_threshold=0.2,
        )
        add_case(bundle, "CASE-1", event_time=utc(2021, 6, 1), matching_inputs={"sector": "SOFTWARE", "event_family": "FIRST_HYPERSCALER_WIN"})
        add_outcome(bundle, "CASE-1", is_success=True, outcome_metric_value=0.5, outcome_resolved_at=utc(2022, 6, 1))
        add_case(bundle, "CASE-2", event_time=utc(2021, 7, 1), matching_inputs={"sector": "HARDWARE", "event_family": "FIRST_HYPERSCALER_WIN"})
        add_outcome(bundle, "CASE-2", is_success=False, outcome_metric_value=0.0, outcome_resolved_at=utc(2022, 7, 1))
        add_case(bundle, "CASE-3", event_time=utc(2021, 8, 1), matching_inputs={"sector": "HARDWARE", "event_family": "FIRST_HYPERSCALER_WIN"})
        add_outcome(bundle, "CASE-3", is_success=False, outcome_metric_value=0.0, outcome_resolved_at=utc(2022, 8, 1))

        result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-1")

        # SPECIFIC (success_rate=1.0, n=1) vs. BROAD (success_rate=1/3):
        # a reasonable alternative changes the outside-view conclusion.
        # The threshold is read from the result's own frozen
        # materiality_threshold -- it is no longer a call-time parameter.
        self.assertEqual(result.materiality_threshold, 0.2)
        differs = result.alternative_differs_materially("BROAD")
        self.assertTrue(differs)

    def test_no_materiality_threshold_means_no_immateriality_is_declared(self) -> None:
        bundle = new_reference_class_bundle()
        candidate_specific = make_candidate("SPECIFIC", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        candidate_broad = make_candidate("BROAD", hierarchy_position=1, criteria=(_MARKET_WIDE,))
        specification = make_specification(bundle, "SPEC-1", candidate_classes=(candidate_specific, candidate_broad), candidate_case_universe=("CASE-1",), preregistered_at=utc(2025, 1, 1), materiality_threshold=None)
        add_case(bundle, "CASE-1", event_time=utc(2021, 6, 1), matching_inputs={"sector": "SOFTWARE", "event_family": "FIRST_HYPERSCALER_WIN"})
        add_outcome(bundle, "CASE-1", is_success=True, outcome_metric_value=0.5, outcome_resolved_at=utc(2022, 6, 1))

        result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-1")

        self.assertIsNone(result.materiality_threshold)
        self.assertIsNone(result.alternative_differs_materially("BROAD"))


class NoCherryPickingTests(unittest.TestCase):
    def test_matching_ignores_an_incidentally_outcome_shaped_key(self) -> None:
        bundle = new_reference_class_bundle()
        candidate = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        specification = make_specification(bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=("CASE-1",), preregistered_at=utc(2025, 1, 1))
        # A stray "is_success"-shaped key inside matching_inputs (never
        # referenced by any preregistered criterion) has zero effect.
        add_case(bundle, "CASE-1", event_time=utc(2021, 6, 1), matching_inputs={"sector": "SOFTWARE", "is_success": False})
        add_outcome(bundle, "CASE-1", is_success=True, outcome_metric_value=0.5, outcome_resolved_at=utc(2022, 6, 1))

        result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-1")

        self.assertEqual(result.candidate_results[0].sample_size, 1)

    def test_post_hoc_success_rule_modification_cannot_rewrite_an_existing_result(self) -> None:
        bundle = new_reference_class_bundle()
        candidate = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        specification = make_specification(bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=("CASE-1",), preregistered_at=utc(2025, 1, 1), success_definition="Revenue conversion exceeds 20%.")
        add_case(bundle, "CASE-1", event_time=utc(2021, 6, 1), matching_inputs={"sector": "SOFTWARE"})
        add_outcome(bundle, "CASE-1", is_success=True, outcome_metric_value=0.5, outcome_resolved_at=utc(2022, 6, 1))
        original_result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-1")

        # A different success rule can only be represented as a NEW
        # specification (a new id) -- there is no way to edit SPEC-1's
        # success_definition in place. It also needs its own
        # success_rule_id: the same id cannot denote two different
        # success-rule definitions (§81.8).
        candidate_v2 = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        make_specification(bundle, "SPEC-2", candidate_classes=(candidate_v2,), candidate_case_universe=("CASE-1",), preregistered_at=utc(2025, 1, 1), success_definition="Revenue conversion exceeds 50%.", success_rule_id="fixture-success-rule-v2")

        untouched = bundle["results"].get(original_result.selection_result_id)
        self.assertIs(untouched, original_result)
        self.assertEqual(bundle["specifications"].get("SPEC-1").success_definition, "Revenue conversion exceeds 20%.")

    def test_selected_class_never_appears_without_candidate_set_or_rationale(self) -> None:
        with self.assertRaises(ValueError):
            ReferenceClassSelectionResult(
                selection_result_id="bad-1", reference_class_query_id="SPEC-1", run_id="run-1",
                methodology_version="methodology_v2.2", company_id="COMPANY-1", security_id="SEC-1",
                candidate_results=(), selected_class_id=None, fallback_used=False,
                status=SelectionStatus.SELECTED, selection_rationale="",
                known_selection_biases=(), materiality_threshold=None,
                as_of_time=utc(2025, 3, 1), detected_at=utc(2025, 3, 1),
                ingested_at=utc(2025, 3, 1), recorded_at=utc(2025, 3, 1),
            )


class ScopeTests(unittest.TestCase):
    def test_no_scenario_probability_or_validated_asymmetry_or_trade_fields_exist(self) -> None:
        for cls in (ReferenceClassSpecification, ReferenceClassSelectionResult, CandidateClassResult):
            field_names = {f.name for f in dataclasses.fields(cls)}
            for forbidden in (
                "scenario_probability", "validated_asymmetry", "buy", "sell", "hold",
                "position_size", "portfolio_weight", "expected_value", "conviction",
            ):
                self.assertNotIn(forbidden, field_names, f"{cls.__name__} must not have a {forbidden!r} field")

    def test_package_does_not_import_phase_5_research(self) -> None:
        import ast
        import inspect

        import investment_engine.reference_class.cases as cases_module
        import investment_engine.reference_class.selection as selection_module
        import investment_engine.reference_class.specification as specification_module

        for module in (cases_module, selection_module, specification_module):
            tree = ast.parse(inspect.getsource(module))
            imported_modules = [
                alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names
            ] + [
                node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module
            ]
            self.assertFalse(
                any(name == "investment_engine.research" or name.startswith("investment_engine.research.") for name in imported_modules),
                f"{module.__name__} must not import investment_engine.research (Phase 5), got imports: {imported_modules}",
            )

    def test_reference_class_result_never_mutates_the_specification(self) -> None:
        bundle = new_reference_class_bundle()
        candidate = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        specification = make_specification(bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=("CASE-1",), preregistered_at=utc(2025, 1, 1))

        bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-1")

        self.assertIs(bundle["specifications"].get("SPEC-1"), specification)


class IntegrityGapRegressionTests(unittest.TestCase):
    """Regression tests proving the four V2.2 Phase 6 reference-class
    integrity contracts committed in docs/ENGINE_SPEC.md §81.8: a frozen,
    ex-ante historical case universe; success/failure evaluation bound to
    an immutable success_rule_id; typed, enforceable inclusion/exclusion/
    minimum-data rules; and a frozen, preregistered materiality_threshold
    that cannot be substituted after results are observed."""

    # --- Gap 1: frozen, ex-ante historical case universe -----------------

    def test_select_no_longer_accepts_a_caller_supplied_case_id_list(self) -> None:
        import inspect

        signature = inspect.signature(ReferenceClassSelector.select)
        self.assertNotIn("candidate_case_ids", signature.parameters)

    def test_a_case_outside_the_frozen_universe_is_invisible_to_selection_even_if_it_would_match(self) -> None:
        bundle = new_reference_class_bundle()
        candidate = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        specification = make_specification(bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=("CASE-IN",), preregistered_at=utc(2025, 1, 1))
        add_case(bundle, "CASE-IN", event_time=utc(2021, 6, 1), matching_inputs={"sector": "SOFTWARE"})
        add_outcome(bundle, "CASE-IN", is_success=True, outcome_metric_value=0.5, outcome_resolved_at=utc(2022, 6, 1))
        # CASE-OUTSIDE would match the candidate perfectly, but it was
        # never part of the specification's own frozen universe.
        add_case(bundle, "CASE-OUTSIDE", event_time=utc(2021, 6, 1), matching_inputs={"sector": "SOFTWARE"})
        add_outcome(bundle, "CASE-OUTSIDE", is_success=False, outcome_metric_value=0.0, outcome_resolved_at=utc(2022, 6, 1))

        result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-1")

        candidate_result = result.candidate_results[0]
        self.assertEqual(candidate_result.included_case_ids, ("CASE-IN",))
        self.assertNotIn("CASE-OUTSIDE", candidate_result.included_case_ids)
        self.assertNotIn("CASE-OUTSIDE", candidate_result.excluded_case_ids)
        self.assertNotIn("CASE-OUTSIDE", candidate_result.exclusion_reasons)

    def test_candidate_case_universe_is_frozen_and_immutable(self) -> None:
        bundle = new_reference_class_bundle()
        candidate = make_candidate("C1", hierarchy_position=0)
        specification = make_specification(bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=("CASE-1", "CASE-2"), preregistered_at=utc(2025, 1, 1))
        with self.assertRaises(dataclasses.FrozenInstanceError):
            specification.candidate_case_universe = ("CASE-3",)

    # --- Gap 2: success_rule_id binds an outcome to its own specification -

    def test_outcome_recorded_under_a_different_success_rule_id_is_not_valid_evidence(self) -> None:
        bundle = new_reference_class_bundle()
        candidate = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        specification = make_specification(
            bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=("CASE-1",),
            preregistered_at=utc(2025, 1, 1), success_rule_id="RULE-A",
        )
        add_case(bundle, "CASE-1", event_time=utc(2021, 6, 1), matching_inputs={"sector": "SOFTWARE"})
        # An outcome exists for CASE-1, but only under a DIFFERENT
        # success rule than SPEC-1's own -- it must not count as evidence.
        add_outcome(bundle, "CASE-1", is_success=True, outcome_metric_value=0.5, outcome_resolved_at=utc(2022, 6, 1), success_rule_id="RULE-B")

        result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-1")

        candidate_result = result.candidate_results[0]
        self.assertEqual(candidate_result.sample_size, 0)
        self.assertEqual(candidate_result.exclusion_reasons["CASE-1"], ExclusionReason.OUTCOME_MISSING)

    def test_same_case_can_carry_two_outcomes_under_two_success_rules_and_only_the_matching_one_is_used(self) -> None:
        bundle = new_reference_class_bundle()
        candidate_a = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        specification_a = make_specification(
            bundle, "SPEC-A", candidate_classes=(candidate_a,), candidate_case_universe=("CASE-1",),
            preregistered_at=utc(2025, 1, 1), success_rule_id="RULE-A",
        )
        candidate_b = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        specification_b = make_specification(
            bundle, "SPEC-B", candidate_classes=(candidate_b,), candidate_case_universe=("CASE-1",),
            preregistered_at=utc(2025, 1, 1), success_rule_id="RULE-B",
        )
        add_case(bundle, "CASE-1", event_time=utc(2021, 6, 1), matching_inputs={"sector": "SOFTWARE"})
        # Two structurally distinct outcome records for the SAME case,
        # one per success rule, with opposite is_success determinations.
        add_outcome(bundle, "CASE-1", is_success=True, outcome_metric_value=0.5, outcome_resolved_at=utc(2022, 6, 1), success_rule_id="RULE-A")
        add_outcome(bundle, "CASE-1", is_success=False, outcome_metric_value=0.0, outcome_resolved_at=utc(2022, 6, 1), success_rule_id="RULE-B")

        result_a = bundle["selector"].select(specification_a, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-a")
        result_b = bundle["selector"].select(specification_b, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-b")

        self.assertEqual(result_a.candidate_results[0].success_rate, 1.0)
        self.assertEqual(result_b.candidate_results[0].success_rate, 0.0)

    # --- Gap 3: typed, enforceable inclusion/exclusion/minimum-data rules -

    def test_typed_exclusion_rule_produces_a_rule_grounded_exclusion_reason(self) -> None:
        bundle = new_reference_class_bundle()
        candidate = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        pilot_only = MatchingCriterion(feature_name="deal_stage", operator=MatchOperator.EQUALS, value="PILOT")
        specification = make_specification(
            bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=("CASE-1",),
            preregistered_at=utc(2025, 1, 1), exclusion_rules=(pilot_only,),
        )
        # Matches the candidate's own criterion (sector=SOFTWARE), but is
        # a pilot -- the specification-level exclusion rule must still
        # remove it, not merely a free-text exclusion_criteria description.
        add_case(bundle, "CASE-1", event_time=utc(2021, 6, 1), matching_inputs={"sector": "SOFTWARE", "deal_stage": "PILOT"})
        add_outcome(bundle, "CASE-1", is_success=True, outcome_metric_value=0.5, outcome_resolved_at=utc(2022, 6, 1))

        result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-1")

        candidate_result = result.candidate_results[0]
        self.assertEqual(candidate_result.sample_size, 0)
        self.assertEqual(candidate_result.exclusion_reasons["CASE-1"], ExclusionReason.FAILS_EXCLUSION_RULE)

    def test_typed_inclusion_rule_excludes_a_case_that_fails_to_satisfy_it(self) -> None:
        bundle = new_reference_class_bundle()
        candidate = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        production_only = MatchingCriterion(feature_name="deal_stage", operator=MatchOperator.EQUALS, value="PRODUCTION")
        specification = make_specification(
            bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=("CASE-1",),
            preregistered_at=utc(2025, 1, 1), inclusion_rules=(production_only,),
        )
        # Matches the candidate's own criterion (sector=SOFTWARE), but
        # fails the specification-level inclusion rule (not PRODUCTION).
        add_case(bundle, "CASE-1", event_time=utc(2021, 6, 1), matching_inputs={"sector": "SOFTWARE", "deal_stage": "LETTER_OF_INTENT"})
        add_outcome(bundle, "CASE-1", is_success=True, outcome_metric_value=0.5, outcome_resolved_at=utc(2022, 6, 1))

        result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-1")

        candidate_result = result.candidate_results[0]
        self.assertEqual(candidate_result.sample_size, 0)
        self.assertEqual(candidate_result.exclusion_reasons["CASE-1"], ExclusionReason.FAILS_INCLUSION_RULE)

    def test_typed_minimum_data_rule_excludes_a_case_missing_a_required_feature(self) -> None:
        bundle = new_reference_class_bundle()
        candidate = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        specification = make_specification(
            bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=("CASE-1",),
            preregistered_at=utc(2025, 1, 1), required_matching_input_features=("disclosed_deal_size",),
        )
        # Matches the candidate's own criterion, but is missing a feature
        # the specification requires as a minimum-data floor.
        add_case(bundle, "CASE-1", event_time=utc(2021, 6, 1), matching_inputs={"sector": "SOFTWARE"})
        add_outcome(bundle, "CASE-1", is_success=True, outcome_metric_value=0.5, outcome_resolved_at=utc(2022, 6, 1))

        result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-1")

        candidate_result = result.candidate_results[0]
        self.assertEqual(candidate_result.sample_size, 0)
        self.assertEqual(candidate_result.exclusion_reasons["CASE-1"], ExclusionReason.INSUFFICIENT_MATCHING_DATA)

    # --- Gap 4: frozen, preregistered materiality_threshold --------------

    def test_alternative_differs_materially_no_longer_accepts_a_call_time_threshold(self) -> None:
        import inspect

        signature = inspect.signature(ReferenceClassSelectionResult.alternative_differs_materially)
        self.assertNotIn("materiality_threshold", signature.parameters)

    def test_result_freezes_the_specifications_own_materiality_threshold_at_selection_time(self) -> None:
        bundle = new_reference_class_bundle()
        candidate = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        specification = make_specification(
            bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=("CASE-1",),
            preregistered_at=utc(2025, 1, 1), materiality_threshold=0.15,
        )
        add_case(bundle, "CASE-1", event_time=utc(2021, 6, 1), matching_inputs={"sector": "SOFTWARE"})
        add_outcome(bundle, "CASE-1", is_success=True, outcome_metric_value=0.5, outcome_resolved_at=utc(2022, 6, 1))

        result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-1")

        self.assertEqual(result.materiality_threshold, 0.15)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            result.materiality_threshold = 0.99

    # --- Gap 5: success_rule_id identifies one immutable definition -----

    def test_success_rule_id_cannot_be_reused_for_a_different_success_rule_definition(self) -> None:
        bundle = new_reference_class_bundle()
        candidate_a = make_candidate("C1", hierarchy_position=0)
        make_specification(
            bundle, "SPEC-A", candidate_classes=(candidate_a,), candidate_case_universe=("CASE-1",),
            preregistered_at=utc(2025, 1, 1), success_rule_id="SHARED-RULE",
            success_definition="Revenue conversion exceeds 20% within 12 months.",
        )
        candidate_b = make_candidate("C1", hierarchy_position=0)
        # SAME success_rule_id, but a genuinely different success
        # definition -- the id must not be reusable for conflicting
        # semantics (§81.8).
        with self.assertRaises(ValueError):
            make_specification(
                bundle, "SPEC-B", candidate_classes=(candidate_b,), candidate_case_universe=("CASE-1",),
                preregistered_at=utc(2025, 1, 1), success_rule_id="SHARED-RULE",
                success_definition="Revenue conversion exceeds 50% within 12 months.",
            )

    def test_success_rule_id_cannot_be_reused_for_a_different_outcome_resolution_rule(self) -> None:
        bundle = new_reference_class_bundle()
        candidate_a = make_candidate("C1", hierarchy_position=0)
        make_specification(
            bundle, "SPEC-A", candidate_classes=(candidate_a,), candidate_case_universe=("CASE-1",),
            preregistered_at=utc(2025, 1, 1), success_rule_id="SHARED-RULE",
            outcome_resolution_rule="Outcome resolves when the 12-month revenue figure is disclosed.",
        )
        candidate_b = make_candidate("C1", hierarchy_position=0)
        # Same success_definition, but different outcome-resolution
        # semantics under the SAME id -- also a conflicting definition.
        with self.assertRaises(ValueError):
            make_specification(
                bundle, "SPEC-B", candidate_classes=(candidate_b,), candidate_case_universe=("CASE-1",),
                preregistered_at=utc(2025, 1, 1), success_rule_id="SHARED-RULE",
                outcome_resolution_rule="Outcome resolves on the earlier of disclosure or contract termination.",
            )

    def test_success_rule_id_can_be_reused_when_the_underlying_success_rule_is_identical(self) -> None:
        bundle = new_reference_class_bundle()
        candidate_a = make_candidate("C1", hierarchy_position=0)
        specification_a = make_specification(
            bundle, "SPEC-A", candidate_classes=(candidate_a,), candidate_case_universe=("CASE-1",),
            preregistered_at=utc(2025, 1, 1), success_rule_id="SHARED-RULE",
        )
        candidate_b = make_candidate("C1", hierarchy_position=0)
        # Genuinely the same success rule (identical fixture defaults for
        # success_definition/outcome_definition/outcome_horizon_description/
        # outcome_resolution_rule) -- reuse of the same id is legitimate.
        specification_b = make_specification(
            bundle, "SPEC-B", candidate_classes=(candidate_b,), candidate_case_universe=("CASE-2",),
            preregistered_at=utc(2025, 1, 1), success_rule_id="SHARED-RULE",
        )
        self.assertEqual(specification_a.success_rule_signature(), specification_b.success_rule_signature())

    # --- Gap 6: persisted results are independently re-validated --------

    def test_selection_result_storage_rejects_a_materiality_threshold_that_does_not_match_its_specification(self) -> None:
        bundle = new_reference_class_bundle()
        candidate = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        specification = make_specification(
            bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=("CASE-1",),
            preregistered_at=utc(2025, 1, 1), materiality_threshold=0.15,
        )
        add_case(bundle, "CASE-1", event_time=utc(2021, 6, 1), matching_inputs={"sector": "SOFTWARE"})
        add_outcome(bundle, "CASE-1", is_success=True, outcome_metric_value=0.5, outcome_resolved_at=utc(2022, 6, 1))
        genuine_result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-1")

        # A hand-constructed result claiming a DIFFERENT threshold than
        # the one its own specification actually preregistered must be
        # rejected at storage time -- independent re-validation, not
        # merely trusting whatever the caller copied in.
        tampered_result = dataclasses.replace(genuine_result, selection_result_id="run-1-tampered-threshold", materiality_threshold=0.99)
        with self.assertRaises(ValueError):
            bundle["results"].add(tampered_result)

    def test_selection_result_storage_rejects_a_company_id_that_does_not_match_its_specification(self) -> None:
        bundle = new_reference_class_bundle()
        candidate = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
        specification = make_specification(
            bundle, "SPEC-1", candidate_classes=(candidate,), candidate_case_universe=("CASE-1",),
            preregistered_at=utc(2025, 1, 1), company_id="COMPANY-1",
        )
        add_case(bundle, "CASE-1", event_time=utc(2021, 6, 1), matching_inputs={"sector": "SOFTWARE"})
        add_outcome(bundle, "CASE-1", is_success=True, outcome_metric_value=0.5, outcome_resolved_at=utc(2022, 6, 1))
        genuine_result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id="run-1")

        tampered_result = dataclasses.replace(genuine_result, selection_result_id="run-1-tampered-company", company_id="COMPANY-DIFFERENT")
        with self.assertRaises(ValueError):
            bundle["results"].add(tampered_result)


if __name__ == "__main__":
    unittest.main()
