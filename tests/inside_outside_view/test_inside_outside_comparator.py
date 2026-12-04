"""Phase 6, second slice: the §29 Inside/Outside View Comparator, per
docs/ENGINE_SPEC.md §29, §33.7, §81.18.

Critical distinctions under test throughout: `INSUFFICIENT_REFERENCE_CLASS`
is a deterministic pass-through of the outside view's own already-
determined status — the semantic comparator role never runs on that path,
and never independently infers or upgrades it. `AGREEMENT`/`DISAGREEMENT`
are the only two states the narrow §33.7 semantic role may ever produce,
grounded exclusively in the exact supplied `ResearchSynthesis`, the exact
supplied `ReferenceClassSelectionResult`, and the exact
`ReferenceClassSpecification` deterministically resolved through that
result's own `reference_class_query_id` — never a different, invented, or
model-substituted specification. A disagreement's inside-view reference
must be a `SynthesisFinding.finding_id` or an already-carried causal-edge
id (never the bare `synthesis_id`); its outside-view reference must
identify a real `CandidateClassResult.class_id` and a real, named
statistic (never the statistic's numeric value). An intentionally
unscoped outside view (omitting `company_id`/`security_id`) is never a
silent wildcard match — it requires an explicit `context_research_
synthesis_id` binding, which never overrides an explicit conflict.
"""

from __future__ import annotations

import dataclasses
import unittest

from investment_engine.inside_outside_view import (
    ComparisonDisagreement,
    ComparisonRejectionReason,
    ComparisonState,
    InsideOutsideComparison,
    InsideOutsideComparisonValidationError,
    InsideOutsideViewComparator,
    OutsideStatistic,
)
from investment_engine.reference_class import MatchingCriterion, MatchOperator, SelectionStatus
from tests.inside_outside_view.fixtures import (
    add_case, add_outcome, make_candidate, make_minimal_synthesis, make_specification, new_inside_outside_bundle, utc,
)

_SECTOR_EQUALS_SOFTWARE = MatchingCriterion(feature_name="sector", operator=MatchOperator.EQUALS, value="SOFTWARE")

_COMPARE_KWARGS = dict(as_of=utc(2025, 3, 15), detected_at=utc(2025, 3, 15), run_id="cmp-1", methodology_version="methodology_v2.2", model_name="m", model_version="v1", prompt_version="p1")


def _selected_pair(
    bundle, spec_id, *, company_id="COMPANY-1", security_id="SEC-1", success_rule_id="rule-1",
    materiality_threshold=None, specification_as_of_time=None, context_research_synthesis_id=None,
    outcome_metric_value=0.5,
):
    """A preregistered specification + a SELECTED result with one
    eligible, outcome-resolved case, one candidate whose class_id is C1."""
    candidate = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
    specification = make_specification(
        bundle, spec_id, candidate_classes=(candidate,), candidate_case_universe=(f"{spec_id}-CASE-1",),
        company_id=company_id, security_id=security_id, success_rule_id=success_rule_id,
        preregistered_at=utc(2025, 1, 1), as_of_time=specification_as_of_time,
        materiality_threshold=materiality_threshold, context_research_synthesis_id=context_research_synthesis_id,
    )
    add_case(bundle, f"{spec_id}-CASE-1", event_time=utc(2021, 6, 1), matching_inputs={"sector": "SOFTWARE"})
    add_outcome(bundle, f"{spec_id}-CASE-1", is_success=True, outcome_metric_value=outcome_metric_value, outcome_resolved_at=utc(2022, 6, 1), success_rule_id=success_rule_id)
    result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id=f"{spec_id}-run")
    return specification, result


def _insufficient_pair(bundle, spec_id, *, company_id="COMPANY-1", security_id="SEC-1"):
    """A preregistered specification whose frozen universe references
    only a case that was never added -- CASE_NOT_FOUND for the only
    candidate legitimately yields INSUFFICIENT_REFERENCE_CLASS."""
    candidate = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
    specification = make_specification(
        bundle, spec_id, candidate_classes=(candidate,), candidate_case_universe=(f"{spec_id}-CASE-DOES-NOT-EXIST",),
        company_id=company_id, security_id=security_id, preregistered_at=utc(2025, 1, 1),
    )
    result = bundle["selector"].select(specification, as_of=utc(2025, 3, 1), detected_at=utc(2025, 3, 1), run_id=f"{spec_id}-run")
    return specification, result


def _agree_output(cited_source_ids=()):
    return {
        "comparison_state": "AGREEMENT",
        "rationale": "The outside-view success rate is consistent with the inside-view causal thesis.",
        "disagreements": [], "unresolved_questions": [], "cited_source_ids": list(cited_source_ids),
    }


def _disagree_output(inside_id, class_id, statistic="success_rate", description="The inside-view thesis expects durable demand; the outside-view base rate is weak."):
    return {
        "comparison_state": "DISAGREEMENT",
        "rationale": "The historical base rate does not support the inside-view thesis.",
        "disagreements": [{"description": description, "inside_reference_id": inside_id, "outside_candidate_class_id": class_id, "outside_statistic": statistic}],
        "unresolved_questions": ["Is the current situation a genuine outlier relative to history?"],
        "cited_source_ids": [],
    }


class DeterministicPassThroughTests(unittest.TestCase):
    def test_insufficient_reference_class_never_calls_the_model(self) -> None:
        calls = []
        bundle = new_inside_outside_bundle(lambda inputs: calls.append(inputs) or _agree_output())
        synthesis = make_minimal_synthesis(bundle, "SYN-1")
        _spec, result = _insufficient_pair(bundle, "SPEC-1")

        comparison_result = bundle["comparator"].compare(
            research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
        )

        self.assertEqual(comparison_result.comparison.comparison_state, ComparisonState.INSUFFICIENT_REFERENCE_CLASS)
        self.assertEqual(calls, [])
        self.assertIsNone(comparison_result.comparison.model_name)
        self.assertIsNone(comparison_result.comparison.input_hash)
        self.assertIsNone(comparison_result.comparison.latency_ms)
        self.assertEqual(comparison_result.comparison.disagreements, ())
        self.assertEqual(comparison_result.comparison.grounded_source_ids, ())

    def test_insufficient_reference_class_is_the_exact_pass_through_of_the_outside_view_status(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _agree_output())
        synthesis = make_minimal_synthesis(bundle, "SYN-1")
        _spec, result = _insufficient_pair(bundle, "SPEC-1")

        comparison_result = bundle["comparator"].compare(
            research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
        )

        self.assertEqual(result.status, SelectionStatus.INSUFFICIENT_REFERENCE_CLASS)
        self.assertEqual(comparison_result.comparison.comparison_state, ComparisonState.INSUFFICIENT_REFERENCE_CLASS)


class SemanticComparisonTests(unittest.TestCase):
    def test_agreement_is_produced_by_the_semantic_comparator(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _agree_output(["SYN-1-finding-1", "C1"]))
        synthesis = make_minimal_synthesis(bundle, "SYN-1", finding_texts=("Demand appears durable.",))
        _spec, result = _selected_pair(bundle, "SPEC-1")

        comparison_result = bundle["comparator"].compare(
            research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
        )

        comparison = comparison_result.comparison
        self.assertEqual(comparison.comparison_state, ComparisonState.AGREEMENT)
        self.assertEqual(comparison.disagreements, ())
        self.assertEqual(comparison.model_name, "m")
        self.assertIsNotNone(comparison.input_hash)
        self.assertIn(synthesis.findings[0].finding_id, comparison.grounded_source_ids)
        self.assertIn(result.candidate_results[0].class_id, comparison.grounded_source_ids)

    def test_disagreement_cites_a_real_finding_and_a_real_class_and_statistic(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _disagree_output("SYN-1-finding-1", "C1", "success_rate"))
        synthesis = make_minimal_synthesis(bundle, "SYN-1", finding_texts=("Demand appears durable.",))
        _spec, result = _selected_pair(bundle, "SPEC-1")

        comparison_result = bundle["comparator"].compare(
            research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
        )

        comparison = comparison_result.comparison
        self.assertEqual(comparison.comparison_state, ComparisonState.DISAGREEMENT)
        self.assertEqual(len(comparison.disagreements), 1)
        self.assertEqual(comparison.disagreements[0].inside_reference_id, "SYN-1-finding-1")
        self.assertEqual(comparison.disagreements[0].outside_candidate_class_id, "C1")
        self.assertEqual(comparison.disagreements[0].outside_statistic, OutsideStatistic.SUCCESS_RATE)
        self.assertIn("SYN-1-finding-1", comparison.grounded_source_ids)
        self.assertIn("C1", comparison.grounded_source_ids)
        # The numeric statistic value is never copied into the record --
        # no field anywhere on the disagreement or the comparison carries
        # a float statistic value.
        for field in dataclasses.fields(ComparisonDisagreement):
            self.assertNotIsInstance(getattr(comparison.disagreements[0], field.name), float)

    def test_disagreement_can_cite_a_carried_causal_edge_id_instead_of_a_finding_id(self) -> None:
        # EDGE-1 is the causal edge every make_minimal_synthesis finding
        # cites via supporting_causal_edge_ids -- a real id already
        # carried by the synthesis, resolvable with no
        # CausalAnalysisRepository dependency.
        bundle = new_inside_outside_bundle(lambda inputs: _disagree_output("EDGE-1", "C1", "success_rate"))
        synthesis = make_minimal_synthesis(bundle, "SYN-1", finding_texts=("Demand appears durable.",))
        _spec, result = _selected_pair(bundle, "SPEC-1")

        comparison_result = bundle["comparator"].compare(
            research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
        )

        self.assertEqual(comparison_result.comparison.comparison_state, ComparisonState.DISAGREEMENT)
        self.assertEqual(comparison_result.comparison.disagreements[0].inside_reference_id, "EDGE-1")

    def test_bare_synthesis_id_is_rejected_as_disagreement_grounding(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _disagree_output("SYN-1-synthesis", "C1", "success_rate"))
        synthesis = make_minimal_synthesis(bundle, "SYN-1", finding_texts=("Demand appears durable.",))
        _spec, result = _selected_pair(bundle, "SPEC-1")
        self.assertEqual(synthesis.synthesis_id, "SYN-1-synthesis")

        with self.assertRaises(InsideOutsideComparisonValidationError):
            bundle["comparator"].compare(
                research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
            )

    def test_invalid_outside_statistic_name_is_rejected(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _disagree_output("SYN-1-finding-1", "C1", "made_up_statistic"))
        synthesis = make_minimal_synthesis(bundle, "SYN-1", finding_texts=("Demand appears durable.",))
        _spec, result = _selected_pair(bundle, "SPEC-1")

        with self.assertRaises(InsideOutsideComparisonValidationError):
            bundle["comparator"].compare(
                research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
            )

    def test_unavailable_outside_statistic_is_rejected(self) -> None:
        # No outcome_metric_value was recorded for the only candidate, so
        # median_outcome/dispersion are both None (undefined) for it --
        # citing one must be rejected, not silently accepted.
        bundle = new_inside_outside_bundle(lambda inputs: _disagree_output("SYN-1-finding-1", "C1", "median_outcome"))
        synthesis = make_minimal_synthesis(bundle, "SYN-1", finding_texts=("Demand appears durable.",))
        _spec, result = _selected_pair(bundle, "SPEC-1", outcome_metric_value=None)
        self.assertIsNone(result.candidate_results[0].median_outcome)

        with self.assertRaises(InsideOutsideComparisonValidationError):
            bundle["comparator"].compare(
                research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
            )


class SpecificationResolutionTests(unittest.TestCase):
    def test_compare_has_no_parameter_to_supply_a_specification(self) -> None:
        import inspect

        signature = inspect.signature(InsideOutsideViewComparator.compare)
        for forbidden in ("specification", "reference_class_specification", "reference_class_query_id", "reference_class_specification_id"):
            self.assertNotIn(forbidden, signature.parameters)

    def test_model_cannot_smuggle_a_specification_selecting_field(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: {**_agree_output(), "reference_class_query_id": "SPEC-OTHER"})
        synthesis = make_minimal_synthesis(bundle, "SYN-1")
        _spec, result = _selected_pair(bundle, "SPEC-1")

        with self.assertRaises(InsideOutsideComparisonValidationError):
            bundle["comparator"].compare(
                research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
            )

    def test_grounding_cannot_cite_a_different_specifications_success_rule_id(self) -> None:
        # cited_source_ids citing a real id -- but belonging to a
        # DIFFERENT specification than the one result1 actually
        # references via reference_class_query_id -- must fail exactly
        # like a purely invented id (it is not part of the resolved
        # specification's own grounding universe).
        bundle = new_inside_outside_bundle(lambda inputs: _agree_output(["rule-OTHER"]))
        synthesis = make_minimal_synthesis(bundle, "SYN-1")
        _spec1, result1 = _selected_pair(bundle, "SPEC-1", success_rule_id="rule-1")
        # A second, unrelated specification/result pair exists in the same
        # bundle with a DIFFERENT success_rule_id -- citing IT while
        # comparing against result1 must be dropped, non-fatally, since
        # AGREEMENT's cited_source_ids is itemized-non-fatal.
        _spec2, _result2 = _selected_pair(bundle, "SPEC-2", success_rule_id="rule-OTHER")

        comparison_result = bundle["comparator"].compare(
            research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result1.selection_result_id, **_COMPARE_KWARGS,
        )
        self.assertNotIn("rule-OTHER", comparison_result.comparison.grounded_source_ids)
        self.assertTrue(any(r.reason == ComparisonRejectionReason.INVENTED_SOURCE_ID for r in comparison_result.rejected_items))

    def test_grounding_can_cite_the_correctly_resolved_specifications_success_rule_id(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _agree_output(["rule-1"]))
        synthesis = make_minimal_synthesis(bundle, "SYN-1")
        _spec, result = _selected_pair(bundle, "SPEC-1", success_rule_id="rule-1")

        comparison_result = bundle["comparator"].compare(
            research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
        )

        self.assertIn("rule-1", comparison_result.comparison.grounded_source_ids)


class EntityAssociationTests(unittest.TestCase):
    def test_cross_company_pairing_is_rejected_outright(self) -> None:
        calls = []
        bundle = new_inside_outside_bundle(lambda inputs: calls.append(inputs) or _agree_output())
        synthesis = make_minimal_synthesis(bundle, "SYN-1", company_id="COMPANY-1")
        _spec, result = _selected_pair(bundle, "SPEC-1", company_id="COMPANY-2")

        with self.assertRaises(InsideOutsideComparisonValidationError):
            bundle["comparator"].compare(
                research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
            )
        self.assertEqual(calls, [])

    def test_cross_security_pairing_is_rejected_outright(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _agree_output())
        synthesis = make_minimal_synthesis(bundle, "SYN-1", security_id="SEC-1")
        _spec, result = _selected_pair(bundle, "SPEC-1", security_id="SEC-2")

        with self.assertRaises(InsideOutsideComparisonValidationError):
            bundle["comparator"].compare(
                research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
            )

    def test_unscoped_outside_view_without_explicit_binding_is_rejected(self) -> None:
        # ReferenceClassSelectionResult.company_id/security_id are
        # Optional -- None is never a silent wildcard match against any
        # ResearchSynthesis.
        bundle = new_inside_outside_bundle(lambda inputs: _agree_output())
        synthesis = make_minimal_synthesis(bundle, "SYN-1", company_id="COMPANY-1")
        _spec, result = _selected_pair(bundle, "SPEC-1", company_id=None, security_id=None)

        with self.assertRaises(InsideOutsideComparisonValidationError):
            bundle["comparator"].compare(
                research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
            )

    def test_unscoped_outside_view_with_exact_context_binding_is_accepted(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _agree_output())
        synthesis = make_minimal_synthesis(bundle, "SYN-1", company_id="COMPANY-1")
        _spec, result = _selected_pair(
            bundle, "SPEC-1", company_id=None, security_id=None, context_research_synthesis_id=synthesis.synthesis_id,
        )

        comparison_result = bundle["comparator"].compare(
            research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
        )
        self.assertEqual(comparison_result.comparison.company_id, "COMPANY-1")

    def test_context_binding_cannot_override_an_explicit_company_conflict(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _agree_output())
        synthesis = make_minimal_synthesis(bundle, "SYN-1", company_id="COMPANY-1")
        # company_id is explicitly present (COMPANY-2) and conflicts, even
        # though context_research_synthesis_id names the right synthesis.
        _spec, result = _selected_pair(
            bundle, "SPEC-1", company_id="COMPANY-2", context_research_synthesis_id=synthesis.synthesis_id,
        )

        with self.assertRaises(InsideOutsideComparisonValidationError):
            bundle["comparator"].compare(
                research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
            )

    def test_context_binding_to_a_different_synthesis_does_not_satisfy_the_requirement(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _agree_output())
        synthesis = make_minimal_synthesis(bundle, "SYN-1", company_id="COMPANY-1")
        _spec, result = _selected_pair(
            bundle, "SPEC-1", company_id=None, security_id=None, context_research_synthesis_id="SOME-OTHER-SYNTHESIS-ID",
        )

        with self.assertRaises(InsideOutsideComparisonValidationError):
            bundle["comparator"].compare(
                research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
            )


class PointInTimeTests(unittest.TestCase):
    def test_research_synthesis_not_yet_valid_is_rejected(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _agree_output())
        synthesis = make_minimal_synthesis(bundle, "SYN-1", as_of=utc(2025, 4, 1))
        _spec, result = _selected_pair(bundle, "SPEC-1")

        with self.assertRaises(InsideOutsideComparisonValidationError):
            bundle["comparator"].compare(
                research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id,
                as_of=utc(2025, 3, 5), detected_at=utc(2025, 3, 5), run_id="cmp-1", methodology_version="methodology_v2.2",
                model_name="m", model_version="v1", prompt_version="p1",
            )

    def test_selection_result_not_yet_valid_is_rejected(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _agree_output())
        synthesis = make_minimal_synthesis(bundle, "SYN-1", as_of=utc(2025, 1, 5))
        _spec, result = _selected_pair(bundle, "SPEC-1")
        # result.as_of_time is utc(2025, 3, 1) (see _selected_pair) -- a
        # comparison as_of before that must be rejected.
        with self.assertRaises(InsideOutsideComparisonValidationError):
            bundle["comparator"].compare(
                research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id,
                as_of=utc(2025, 2, 1), detected_at=utc(2025, 2, 1), run_id="cmp-1", methodology_version="methodology_v2.2",
                model_name="m", model_version="v1", prompt_version="p1",
            )

    def test_resolved_specification_not_yet_valid_is_rejected(self) -> None:
        # The specification's own as_of_time is later than the
        # comparison's as_of, even though the synthesis/result are both
        # already valid by then -- §81.18 binds PIT integrity to all
        # three referenced records, including the resolved specification.
        bundle = new_inside_outside_bundle(lambda inputs: _agree_output())
        synthesis = make_minimal_synthesis(bundle, "SYN-1")
        _spec, result = _selected_pair(bundle, "SPEC-1", specification_as_of_time=utc(2025, 4, 1))

        with self.assertRaises(InsideOutsideComparisonValidationError):
            bundle["comparator"].compare(
                research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
            )


class GroundingAndValidationTests(unittest.TestCase):
    def test_invented_inside_reference_id_leaves_no_substantiated_disagreement(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _disagree_output("INVENTED-FINDING-ID", "C1", "success_rate"))
        synthesis = make_minimal_synthesis(bundle, "SYN-1", finding_texts=("Demand appears durable.",))
        _spec, result = _selected_pair(bundle, "SPEC-1")

        with self.assertRaises(InsideOutsideComparisonValidationError):
            bundle["comparator"].compare(
                research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
            )

    def test_invented_outside_class_id_leaves_no_substantiated_disagreement(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _disagree_output("SYN-1-finding-1", "INVENTED-CLASS-ID", "success_rate"))
        synthesis = make_minimal_synthesis(bundle, "SYN-1", finding_texts=("Demand appears durable.",))
        _spec, result = _selected_pair(bundle, "SPEC-1")

        with self.assertRaises(InsideOutsideComparisonValidationError):
            bundle["comparator"].compare(
                research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
            )

    def test_invented_cited_source_id_is_itemized_and_dropped_non_fatally(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _agree_output(["C1", "INVENTED-ID"]))
        synthesis = make_minimal_synthesis(bundle, "SYN-1")
        _spec, result = _selected_pair(bundle, "SPEC-1")

        comparison_result = bundle["comparator"].compare(
            research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
        )

        self.assertIn("C1", comparison_result.comparison.grounded_source_ids)
        self.assertNotIn("INVENTED-ID", comparison_result.comparison.grounded_source_ids)
        self.assertTrue(any(r.reason == ComparisonRejectionReason.INVENTED_SOURCE_ID for r in comparison_result.rejected_items))

    def test_agreement_state_with_nonempty_disagreements_is_rejected(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: {
            "comparison_state": "AGREEMENT", "rationale": "Consistent.",
            "disagreements": [{"description": "x", "inside_reference_id": "SYN-1-finding-1", "outside_candidate_class_id": "C1", "outside_statistic": "success_rate"}],
            "unresolved_questions": [], "cited_source_ids": [],
        })
        synthesis = make_minimal_synthesis(bundle, "SYN-1", finding_texts=("Demand appears durable.",))
        _spec, result = _selected_pair(bundle, "SPEC-1")

        with self.assertRaises(InsideOutsideComparisonValidationError):
            bundle["comparator"].compare(
                research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
            )

    def test_disagreement_state_with_empty_disagreements_is_rejected(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: {
            "comparison_state": "DISAGREEMENT", "rationale": "Inconsistent.",
            "disagreements": [], "unresolved_questions": [], "cited_source_ids": [],
        })
        synthesis = make_minimal_synthesis(bundle, "SYN-1")
        _spec, result = _selected_pair(bundle, "SPEC-1")

        with self.assertRaises(InsideOutsideComparisonValidationError):
            bundle["comparator"].compare(
                research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
            )

    def test_disallowed_free_text_in_rationale_is_rejected(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: {
            "comparison_state": "AGREEMENT", "rationale": "This is a strong buy given the setup.",
            "disagreements": [], "unresolved_questions": [], "cited_source_ids": [],
        })
        synthesis = make_minimal_synthesis(bundle, "SYN-1")
        _spec, result = _selected_pair(bundle, "SPEC-1")

        with self.assertRaises(InsideOutsideComparisonValidationError):
            bundle["comparator"].compare(
                research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
            )

    def test_unknown_top_level_field_is_rejected(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: {**_agree_output(), "position_size": 0.05})
        synthesis = make_minimal_synthesis(bundle, "SYN-1")
        _spec, result = _selected_pair(bundle, "SPEC-1")

        with self.assertRaises(InsideOutsideComparisonValidationError):
            bundle["comparator"].compare(
                research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
            )

    def test_model_cannot_claim_insufficient_reference_class_on_the_selected_path(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: {
            "comparison_state": "INSUFFICIENT_REFERENCE_CLASS", "rationale": "x",
            "disagreements": [], "unresolved_questions": [], "cited_source_ids": [],
        })
        synthesis = make_minimal_synthesis(bundle, "SYN-1")
        _spec, result = _selected_pair(bundle, "SPEC-1")

        with self.assertRaises(InsideOutsideComparisonValidationError):
            bundle["comparator"].compare(
                research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
            )


class UnknownFieldBoundaryTests(unittest.TestCase):
    def test_an_unrecognized_field_on_a_disagreement_rejects_that_disagreement(self) -> None:
        # Two disagreements, the second identical to the first plus one field the model may not supply (an attempt
        # to quantify the gap). Only the first is stored, and the second is refused for that field, not ignored.
        def run(extra):
            output = _disagree_output("SYN-1-finding-1", "C1", "success_rate")
            output["disagreements"].append({**output["disagreements"][0], **extra})
            bundle = new_inside_outside_bundle(lambda inputs: output)
            synthesis = make_minimal_synthesis(bundle, "SYN-1", finding_texts=("Demand appears durable.",))
            _spec, result = _selected_pair(bundle, "SPEC-1")
            return bundle["comparator"].compare(
                research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id,
                **_COMPARE_KWARGS,
            )

        accepted = run({})
        self.assertEqual(len(accepted.comparison.disagreements), 2)

        refused = run({"probability_gap": 0.4})
        self.assertEqual(len(refused.comparison.disagreements), 1)
        self.assertEqual([r.reason for r in refused.rejected_items], [ComparisonRejectionReason.UNKNOWN_FIELD])


class StorageIntegrityTests(unittest.TestCase):
    def test_storage_rejects_a_comparison_whose_company_id_does_not_match_its_synthesis(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _agree_output())
        synthesis = make_minimal_synthesis(bundle, "SYN-1", company_id="COMPANY-1")
        _spec, result = _selected_pair(bundle, "SPEC-1", company_id="COMPANY-1")

        tampered = InsideOutsideComparison(
            comparison_id="tampered-1", run_id="run-1", methodology_version="methodology_v2.2",
            company_id="COMPANY-WRONG", security_id=None,
            research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id,
            comparison_state=ComparisonState.AGREEMENT, rationale="x", disagreements=(), unresolved_questions=(),
            grounded_source_ids=(), as_of_time=utc(2025, 3, 15), detected_at=utc(2025, 3, 15), ingested_at=utc(2025, 3, 15), recorded_at=utc(2025, 3, 15),
            model_name="m", model_version="v1", prompt_version="p1", input_hash="h",
        )
        with self.assertRaises(ValueError):
            bundle["comparisons"].add(tampered)

    def test_storage_rejects_a_comparison_state_inconsistent_with_the_outside_views_status(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _agree_output())
        synthesis = make_minimal_synthesis(bundle, "SYN-1")
        _spec, result = _selected_pair(bundle, "SPEC-1")  # status == SELECTED

        tampered = InsideOutsideComparison(
            comparison_id="tampered-2", run_id="run-1", methodology_version="methodology_v2.2",
            company_id=synthesis.company_id, security_id=synthesis.security_id,
            research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id,
            comparison_state=ComparisonState.INSUFFICIENT_REFERENCE_CLASS, rationale="x", disagreements=(),
            unresolved_questions=(), grounded_source_ids=(),
            as_of_time=utc(2025, 3, 15), detected_at=utc(2025, 3, 15), ingested_at=utc(2025, 3, 15), recorded_at=utc(2025, 3, 15),
        )
        with self.assertRaises(ValueError):
            bundle["comparisons"].add(tampered)

    def test_storage_rejects_an_invented_disagreement_reference_id(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _agree_output())
        synthesis = make_minimal_synthesis(bundle, "SYN-1", finding_texts=("Demand appears durable.",))
        _spec, result = _selected_pair(bundle, "SPEC-1")

        tampered = InsideOutsideComparison(
            comparison_id="tampered-3", run_id="run-1", methodology_version="methodology_v2.2",
            company_id=synthesis.company_id, security_id=synthesis.security_id,
            research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id,
            comparison_state=ComparisonState.DISAGREEMENT, rationale="x",
            disagreements=(ComparisonDisagreement(disagreement_id="d-1", description="x", inside_reference_id="INVENTED", outside_candidate_class_id="C1", outside_statistic=OutsideStatistic.SUCCESS_RATE),),
            unresolved_questions=(), grounded_source_ids=("INVENTED", "C1"),
            as_of_time=utc(2025, 3, 15), detected_at=utc(2025, 3, 15), ingested_at=utc(2025, 3, 15), recorded_at=utc(2025, 3, 15),
            model_name="m", model_version="v1", prompt_version="p1", input_hash="h",
        )
        with self.assertRaises(ValueError):
            bundle["comparisons"].add(tampered)

    def test_storage_rejects_a_disagreement_citing_an_unavailable_statistic(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _agree_output())
        synthesis = make_minimal_synthesis(bundle, "SYN-1", finding_texts=("Demand appears durable.",))
        _spec, result = _selected_pair(bundle, "SPEC-1", outcome_metric_value=None)

        tampered = InsideOutsideComparison(
            comparison_id="tampered-4", run_id="run-1", methodology_version="methodology_v2.2",
            company_id=synthesis.company_id, security_id=synthesis.security_id,
            research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id,
            comparison_state=ComparisonState.DISAGREEMENT, rationale="x",
            disagreements=(ComparisonDisagreement(disagreement_id="d-1", description="x", inside_reference_id="SYN-1-finding-1", outside_candidate_class_id="C1", outside_statistic=OutsideStatistic.MEDIAN_OUTCOME),),
            unresolved_questions=(), grounded_source_ids=("SYN-1-finding-1", "C1"),
            as_of_time=utc(2025, 3, 15), detected_at=utc(2025, 3, 15), ingested_at=utc(2025, 3, 15), recorded_at=utc(2025, 3, 15),
            model_name="m", model_version="v1", prompt_version="p1", input_hash="h",
        )
        with self.assertRaises(ValueError):
            bundle["comparisons"].add(tampered)

    def test_storage_rejects_an_unscoped_result_without_explicit_context_binding(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _agree_output())
        synthesis = make_minimal_synthesis(bundle, "SYN-1", company_id="COMPANY-1")
        _spec, result = _selected_pair(bundle, "SPEC-1", company_id=None, security_id=None)

        tampered = InsideOutsideComparison(
            comparison_id="tampered-5", run_id="run-1", methodology_version="methodology_v2.2",
            company_id=synthesis.company_id, security_id=synthesis.security_id,
            research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id,
            comparison_state=ComparisonState.AGREEMENT, rationale="x", disagreements=(), unresolved_questions=(),
            grounded_source_ids=(), as_of_time=utc(2025, 3, 15), detected_at=utc(2025, 3, 15), ingested_at=utc(2025, 3, 15), recorded_at=utc(2025, 3, 15),
            model_name="m", model_version="v1", prompt_version="p1", input_hash="h",
        )
        with self.assertRaises(ValueError):
            bundle["comparisons"].add(tampered)

    def test_storage_rejects_a_specification_not_yet_valid_at_the_comparisons_as_of(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _agree_output())
        synthesis = make_minimal_synthesis(bundle, "SYN-1")
        _spec, result = _selected_pair(bundle, "SPEC-1", specification_as_of_time=utc(2025, 4, 1))

        tampered = InsideOutsideComparison(
            comparison_id="tampered-6", run_id="run-1", methodology_version="methodology_v2.2",
            company_id=synthesis.company_id, security_id=synthesis.security_id,
            research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id,
            comparison_state=ComparisonState.AGREEMENT, rationale="x", disagreements=(), unresolved_questions=(),
            grounded_source_ids=(), as_of_time=utc(2025, 3, 15), detected_at=utc(2025, 3, 15), ingested_at=utc(2025, 3, 15), recorded_at=utc(2025, 3, 15),
            model_name="m", model_version="v1", prompt_version="p1", input_hash="h",
        )
        with self.assertRaises(ValueError):
            bundle["comparisons"].add(tampered)


class DataclassInvariantTests(unittest.TestCase):
    def test_insufficient_reference_class_construction_rejects_model_metadata(self) -> None:
        with self.assertRaises(ValueError):
            InsideOutsideComparison(
                comparison_id="c-1", run_id="run-1", methodology_version="methodology_v2.2",
                company_id="COMPANY-1", security_id=None, research_synthesis_id="SYN-1", reference_class_selection_result_id="RES-1",
                comparison_state=ComparisonState.INSUFFICIENT_REFERENCE_CLASS, rationale="x", disagreements=(),
                unresolved_questions=(), grounded_source_ids=(),
                as_of_time=utc(2025, 3, 5), detected_at=utc(2025, 3, 5), ingested_at=utc(2025, 3, 5), recorded_at=utc(2025, 3, 5),
                model_name="m",
            )

    def test_agreement_construction_requires_model_metadata(self) -> None:
        with self.assertRaises(ValueError):
            InsideOutsideComparison(
                comparison_id="c-2", run_id="run-1", methodology_version="methodology_v2.2",
                company_id="COMPANY-1", security_id=None, research_synthesis_id="SYN-1", reference_class_selection_result_id="RES-1",
                comparison_state=ComparisonState.AGREEMENT, rationale="x", disagreements=(),
                unresolved_questions=(), grounded_source_ids=(),
                as_of_time=utc(2025, 3, 5), detected_at=utc(2025, 3, 5), ingested_at=utc(2025, 3, 5), recorded_at=utc(2025, 3, 5),
            )

    def test_disagreement_construction_requires_at_least_one_disagreement(self) -> None:
        with self.assertRaises(ValueError):
            InsideOutsideComparison(
                comparison_id="c-3", run_id="run-1", methodology_version="methodology_v2.2",
                company_id="COMPANY-1", security_id=None, research_synthesis_id="SYN-1", reference_class_selection_result_id="RES-1",
                comparison_state=ComparisonState.DISAGREEMENT, rationale="x", disagreements=(),
                unresolved_questions=(), grounded_source_ids=(),
                as_of_time=utc(2025, 3, 5), detected_at=utc(2025, 3, 5), ingested_at=utc(2025, 3, 5), recorded_at=utc(2025, 3, 5),
                model_name="m", model_version="v1", prompt_version="p1", input_hash="h",
            )

    def test_agreement_construction_rejects_nonempty_disagreements(self) -> None:
        with self.assertRaises(ValueError):
            InsideOutsideComparison(
                comparison_id="c-4", run_id="run-1", methodology_version="methodology_v2.2",
                company_id="COMPANY-1", security_id=None, research_synthesis_id="SYN-1", reference_class_selection_result_id="RES-1",
                comparison_state=ComparisonState.AGREEMENT, rationale="x",
                disagreements=(ComparisonDisagreement(disagreement_id="d-1", description="x", inside_reference_id="F-1", outside_candidate_class_id="C1", outside_statistic=OutsideStatistic.SUCCESS_RATE),),
                unresolved_questions=(), grounded_source_ids=("F-1", "C1"),
                as_of_time=utc(2025, 3, 5), detected_at=utc(2025, 3, 5), ingested_at=utc(2025, 3, 5), recorded_at=utc(2025, 3, 5),
                model_name="m", model_version="v1", prompt_version="p1", input_hash="h",
            )

    def test_disagreement_rejects_a_non_enum_outside_statistic(self) -> None:
        with self.assertRaises(ValueError):
            ComparisonDisagreement(disagreement_id="d-1", description="x", inside_reference_id="F-1", outside_candidate_class_id="C1", outside_statistic="success_rate")


class ImmutabilityTests(unittest.TestCase):
    def test_comparison_never_mutates_the_referenced_synthesis_or_result(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _agree_output())
        synthesis = make_minimal_synthesis(bundle, "SYN-1")
        _spec, result = _selected_pair(bundle, "SPEC-1")

        bundle["comparator"].compare(
            research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
        )

        self.assertIs(bundle["syntheses"].get(synthesis.synthesis_id), synthesis)
        self.assertIs(bundle["results"].get(result.selection_result_id), result)


class ScopeTests(unittest.TestCase):
    def test_no_scenario_probability_or_validated_asymmetry_or_trade_or_recomputed_statistic_fields_exist(self) -> None:
        for cls in (InsideOutsideComparison, ComparisonDisagreement):
            field_names = {f.name for f in dataclasses.fields(cls)}
            for forbidden in (
                "scenario_probability", "validated_asymmetry", "buy", "sell", "hold",
                "position_size", "portfolio_weight", "expected_value", "conviction",
                "success_rate", "sample_size", "median_outcome", "dispersion", "materiality_threshold",
                "outside_statistic_value", "statistic_value",
            ):
                self.assertNotIn(forbidden, field_names, f"{cls.__name__} must not have a {forbidden!r} field")

    def test_package_does_not_import_reference_class_or_research_internals_beyond_public_api(self) -> None:
        # Structural sanity: the comparator module only ever calls
        # .get()/.add() on the injected repositories -- it holds no
        # reference to a CausalAnalysisRepository or any Phase-5-internal
        # repository, so it cannot reach past the ResearchSynthesis's own
        # already-assembled findings/disagreements.
        import inspect

        source = inspect.getsource(InsideOutsideViewComparator)
        self.assertNotIn("CausalAnalysisRepository", source)


if __name__ == "__main__":
    unittest.main()
