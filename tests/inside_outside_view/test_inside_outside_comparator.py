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
model-substituted specification.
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
)
from investment_engine.reference_class import MatchingCriterion, MatchOperator, SelectionStatus
from tests.inside_outside_view.fixtures import (
    add_case, add_outcome, make_candidate, make_minimal_synthesis, make_specification, new_inside_outside_bundle, utc,
)

_SECTOR_EQUALS_SOFTWARE = MatchingCriterion(feature_name="sector", operator=MatchOperator.EQUALS, value="SOFTWARE")

_COMPARE_KWARGS = dict(as_of=utc(2025, 3, 15), detected_at=utc(2025, 3, 15), run_id="cmp-1", methodology_version="methodology_v2.2", model_name="m", model_version="v1", prompt_version="p1")


def _selected_pair(bundle, spec_id, *, company_id="COMPANY-1", security_id="SEC-1", success_rule_id="rule-1", materiality_threshold=None):
    """A preregistered specification + a SELECTED result with one
    eligible, outcome-resolved case, one candidate whose class_id is C1."""
    candidate = make_candidate("C1", hierarchy_position=0, criteria=(_SECTOR_EQUALS_SOFTWARE,))
    specification = make_specification(
        bundle, spec_id, candidate_classes=(candidate,), candidate_case_universe=(f"{spec_id}-CASE-1",),
        company_id=company_id, security_id=security_id, success_rule_id=success_rule_id,
        preregistered_at=utc(2025, 1, 1), materiality_threshold=materiality_threshold,
    )
    add_case(bundle, f"{spec_id}-CASE-1", event_time=utc(2021, 6, 1), matching_inputs={"sector": "SOFTWARE"})
    add_outcome(bundle, f"{spec_id}-CASE-1", is_success=True, outcome_metric_value=0.5, outcome_resolved_at=utc(2022, 6, 1), success_rule_id=success_rule_id)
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


def _disagree_output(inside_id, outside_id, description="The inside-view thesis expects durable demand; the outside-view base rate is weak."):
    return {
        "comparison_state": "DISAGREEMENT",
        "rationale": "The historical base rate does not support the inside-view thesis.",
        "disagreements": [{"description": description, "inside_reference_id": inside_id, "outside_reference_id": outside_id}],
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

    def test_disagreement_cites_a_real_inside_and_outside_pairing(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _disagree_output("SYN-1-finding-1", "C1"))
        synthesis = make_minimal_synthesis(bundle, "SYN-1", finding_texts=("Demand appears durable.",))
        _spec, result = _selected_pair(bundle, "SPEC-1")

        comparison_result = bundle["comparator"].compare(
            research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
        )

        comparison = comparison_result.comparison
        self.assertEqual(comparison.comparison_state, ComparisonState.DISAGREEMENT)
        self.assertEqual(len(comparison.disagreements), 1)
        self.assertEqual(comparison.disagreements[0].inside_reference_id, "SYN-1-finding-1")
        self.assertEqual(comparison.disagreements[0].outside_reference_id, "C1")
        self.assertIn("SYN-1-finding-1", comparison.grounded_source_ids)
        self.assertIn("C1", comparison.grounded_source_ids)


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
        # A DISAGREEMENT whose outside_reference_id is a real id -- but
        # belonging to a DIFFERENT specification than the one result1
        # actually references via reference_class_query_id -- must fail
        # exactly like a purely invented id (it is not part of the
        # resolved specification's own grounding universe).
        bundle = new_inside_outside_bundle(lambda inputs: _disagree_output("SYN-1-finding-1", "rule-OTHER"))
        synthesis = make_minimal_synthesis(bundle, "SYN-1", finding_texts=("Demand appears durable.",))
        _spec1, result1 = _selected_pair(bundle, "SPEC-1", success_rule_id="rule-1")
        # A second, unrelated specification/result pair exists in the same
        # bundle with a DIFFERENT success_rule_id -- citing IT while
        # comparing against result1 must fail (it is not the specification
        # result1 actually references).
        _spec2, _result2 = _selected_pair(bundle, "SPEC-2", success_rule_id="rule-OTHER")

        with self.assertRaises(InsideOutsideComparisonValidationError):
            bundle["comparator"].compare(
                research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result1.selection_result_id, **_COMPARE_KWARGS,
            )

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

    def test_unconstrained_outside_view_company_id_is_compatible(self) -> None:
        # ReferenceClassSelectionResult.company_id is Optional -- None
        # means "not company-scoped," which is compatible with any inside
        # view's company_id, never a forced mismatch.
        bundle = new_inside_outside_bundle(lambda inputs: _agree_output())
        synthesis = make_minimal_synthesis(bundle, "SYN-1", company_id="COMPANY-1")
        _spec, result = _selected_pair(bundle, "SPEC-1", company_id=None, security_id=None)

        comparison_result = bundle["comparator"].compare(
            research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
        )
        self.assertEqual(comparison_result.comparison.company_id, "COMPANY-1")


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


class GroundingAndValidationTests(unittest.TestCase):
    def test_invented_inside_reference_id_leaves_no_substantiated_disagreement(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _disagree_output("INVENTED-FINDING-ID", "C1"))
        synthesis = make_minimal_synthesis(bundle, "SYN-1", finding_texts=("Demand appears durable.",))
        _spec, result = _selected_pair(bundle, "SPEC-1")

        with self.assertRaises(InsideOutsideComparisonValidationError):
            bundle["comparator"].compare(
                research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id, **_COMPARE_KWARGS,
            )

    def test_invented_outside_reference_id_leaves_no_substantiated_disagreement(self) -> None:
        bundle = new_inside_outside_bundle(lambda inputs: _disagree_output("SYN-1-finding-1", "INVENTED-CLASS-ID"))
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
            "disagreements": [{"description": "x", "inside_reference_id": "SYN-1-finding-1", "outside_reference_id": "C1"}],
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
            disagreements=(ComparisonDisagreement(disagreement_id="d-1", description="x", inside_reference_id="INVENTED", outside_reference_id="C1"),),
            unresolved_questions=(), grounded_source_ids=("INVENTED", "C1"),
            as_of_time=utc(2025, 3, 15), detected_at=utc(2025, 3, 15), ingested_at=utc(2025, 3, 15), recorded_at=utc(2025, 3, 15),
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
                disagreements=(ComparisonDisagreement(disagreement_id="d-1", description="x", inside_reference_id="F-1", outside_reference_id="C1"),),
                unresolved_questions=(), grounded_source_ids=("F-1", "C1"),
                as_of_time=utc(2025, 3, 5), detected_at=utc(2025, 3, 5), ingested_at=utc(2025, 3, 5), recorded_at=utc(2025, 3, 5),
                model_name="m", model_version="v1", prompt_version="p1", input_hash="h",
            )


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
