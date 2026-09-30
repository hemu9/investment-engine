"""`ThesisVariantPerceptionAssessment`, per
docs/THESIS_VARIANT_PERCEPTION_WIRING_DESIGN.md.

Critical distinction under test throughout: Axis A (the causal
relationship between a thesis and one `AlternativeHypothesis`, asserted
here) is independent of Axis B (`AlternativeHypothesis.reflected_in_price`,
read live from the real, upstream object -- never copied, recomputed, or
overwritten by this module). `ALIGNED + reflected_in_price=False` and
`ALIGNED + reflected_in_price=True` must both be representable without
contradiction.
"""

from __future__ import annotations

import dataclasses
import unittest

from investment_engine.decision.thesis_comparison import ThesisVersionComparison
from investment_engine.research.alternative_hypothesis import AlternativeHypothesis
from investment_engine.thesis.variant_perception import (
    ThesisAlternativeRelationship,
    ThesisAlternativeRelationshipType,
    ThesisVariantPerceptionAssessment,
)
from tests.thesis.variant_perception_fixtures import (
    build_minimal_thesis,
    make_expectations_map,
    make_hypothesis,
    new_variant_perception_bundle,
    utc,
)

_REL = ThesisAlternativeRelationshipType


def _rel(hyp_id: str, relationship: _REL, rationale: str = "Rationale text explaining the classification.") -> ThesisAlternativeRelationship:
    return ThesisAlternativeRelationship(alternative_hypothesis_id=hyp_id, relationship=relationship, rationale=rationale)


def _assessment(bundle, assessment_id: str, *, thesis_version_id: str, expectations_map_id=None,
                 alternative_relationships=(), unaddressed_alternative_hypothesis_ids=(),
                 company_id: str = "COMPANY-1", security_id="SEC-1", as_of=None) -> ThesisVariantPerceptionAssessment:
    as_of = as_of or utc(2025, 7, 1)
    return ThesisVariantPerceptionAssessment(
        assessment_id=assessment_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id,
        thesis_version_id=thesis_version_id, expectations_map_id=expectations_map_id,
        alternative_relationships=alternative_relationships,
        unaddressed_alternative_hypothesis_ids=unaddressed_alternative_hypothesis_ids,
        as_of_time=as_of, detected_at=as_of, ingested_at=as_of, recorded_at=as_of,
    )


class AxisIndependenceTests(unittest.TestCase):
    """The core requirement: causal relationship and reflected_in_price
    are two independent facts, never merged into one."""

    def test_aligned_with_not_yet_reflected_in_price(self) -> None:
        bundle = new_variant_perception_bundle()
        build_minimal_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        hyp = make_hypothesis(
            bundle, "HYP-B", statement="B", mechanism="mechanism B",
            challenged_consensus_assumption="assumption", reflected_in_price=False, as_of=utc(2025, 1, 1),
        )
        assessment = _assessment(bundle, "VPA-1", thesis_version_id="TV-1", alternative_relationships=(_rel("HYP-B", _REL.ALIGNED),))
        bundle["variant_perception_assessments"].add(assessment)

        stored_relationship = assessment.alternative_relationships[0]
        self.assertEqual(stored_relationship.relationship, _REL.ALIGNED)
        # Axis B is read live from the real hypothesis, never stored on the assessment.
        self.assertFalse(hasattr(stored_relationship, "reflected_in_price"))
        self.assertIs(bundle["hypotheses"].get("HYP-B").reflected_in_price, False)

    def test_aligned_with_already_reflected_in_price(self) -> None:
        """'good causal thesis, weak variant perception' -- both facts
        stored independently, no contradiction."""
        bundle = new_variant_perception_bundle()
        build_minimal_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        hyp = make_hypothesis(
            bundle, "HYP-B", statement="B", mechanism="mechanism B",
            challenged_consensus_assumption="assumption", reflected_in_price=True, as_of=utc(2025, 1, 1),
        )
        assessment = _assessment(bundle, "VPA-1", thesis_version_id="TV-1", alternative_relationships=(_rel("HYP-B", _REL.ALIGNED),))
        bundle["variant_perception_assessments"].add(assessment)

        self.assertEqual(assessment.alternative_relationships[0].relationship, _REL.ALIGNED)
        self.assertIs(bundle["hypotheses"].get("HYP-B").reflected_in_price, True)
        # The assessment's own stored content is IDENTICAL in shape to the not-yet-reflected case --
        # only the live read of reflected_in_price differs, never the stored relationship.

    def test_reflected_in_price_unknown_remains_unresolved(self) -> None:
        bundle = new_variant_perception_bundle()
        build_minimal_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        make_hypothesis(
            bundle, "HYP-B", statement="B", mechanism="mechanism B",
            challenged_consensus_assumption="assumption", reflected_in_price=None, as_of=utc(2025, 1, 1),
        )
        assessment = _assessment(bundle, "VPA-1", thesis_version_id="TV-1", alternative_relationships=(_rel("HYP-B", _REL.ALIGNED),))
        bundle["variant_perception_assessments"].add(assessment)

        # Nothing on the assessment defaults an unassessed reflected_in_price to True/False.
        self.assertIsNone(bundle["hypotheses"].get("HYP-B").reflected_in_price)
        self.assertEqual(assessment.alternative_relationships[0].relationship, _REL.ALIGNED)


class RelationshipTypeTests(unittest.TestCase):
    def test_partial_overlap(self) -> None:
        bundle = new_variant_perception_bundle()
        build_minimal_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        make_hypothesis(bundle, "HYP-C", statement="C", mechanism="m", challenged_consensus_assumption="a", as_of=utc(2025, 1, 1))
        assessment = _assessment(bundle, "VPA-1", thesis_version_id="TV-1", alternative_relationships=(_rel("HYP-C", _REL.PARTIAL_OVERLAP),))
        bundle["variant_perception_assessments"].add(assessment)
        self.assertEqual(assessment.alternative_relationships[0].relationship, _REL.PARTIAL_OVERLAP)

    def test_conflicts(self) -> None:
        bundle = new_variant_perception_bundle()
        build_minimal_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="a", as_of=utc(2025, 1, 1))
        assessment = _assessment(bundle, "VPA-1", thesis_version_id="TV-1", alternative_relationships=(_rel("HYP-A", _REL.CONFLICTS),))
        bundle["variant_perception_assessments"].add(assessment)
        self.assertEqual(assessment.alternative_relationships[0].relationship, _REL.CONFLICTS)

    def test_considered_not_relevant(self) -> None:
        bundle = new_variant_perception_bundle()
        build_minimal_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        make_hypothesis(bundle, "HYP-D", statement="D", mechanism="m", challenged_consensus_assumption="a", as_of=utc(2025, 1, 1))
        assessment = _assessment(bundle, "VPA-1", thesis_version_id="TV-1", alternative_relationships=(_rel("HYP-D", _REL.CONSIDERED_NOT_RELEVANT),))
        bundle["variant_perception_assessments"].add(assessment)
        self.assertEqual(assessment.alternative_relationships[0].relationship, _REL.CONSIDERED_NOT_RELEVANT)

    def test_rationale_required_non_empty(self) -> None:
        with self.assertRaises(ValueError):
            _rel("HYP-A", _REL.ALIGNED, rationale="   ")

    def test_relationship_must_be_enum_member(self) -> None:
        with self.assertRaises(ValueError):
            ThesisAlternativeRelationship(alternative_hypothesis_id="HYP-A", relationship="ALIGNED", rationale="text")


class MultipleAlternativesTests(unittest.TestCase):
    def test_multiple_alternatives_in_one_map_with_distinct_relationships(self) -> None:
        bundle = new_variant_perception_bundle()
        build_minimal_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m-a", challenged_consensus_assumption="a", reflected_in_price=True, as_of=utc(2025, 1, 1))
        make_hypothesis(bundle, "HYP-B", statement="B", mechanism="m-b", challenged_consensus_assumption="b", reflected_in_price=False, as_of=utc(2025, 1, 1))
        make_expectations_map(bundle, "EM-1", alternative_hypothesis_ids=("HYP-A", "HYP-B"), as_of=utc(2025, 1, 2))

        assessment = _assessment(
            bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="EM-1",
            alternative_relationships=(_rel("HYP-A", _REL.CONFLICTS), _rel("HYP-B", _REL.ALIGNED)),
        )
        bundle["variant_perception_assessments"].add(assessment)

        relationships_by_id = {r.alternative_hypothesis_id: r.relationship for r in assessment.alternative_relationships}
        self.assertEqual(relationships_by_id, {"HYP-A": _REL.CONFLICTS, "HYP-B": _REL.ALIGNED})

    def test_duplicate_classification_of_same_alternative_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ThesisVariantPerceptionAssessment(
                assessment_id="VPA-BAD", run_id="r", methodology_version="methodology_v2.2",
                company_id="COMPANY-1", security_id="SEC-1",
                thesis_version_id="TV-1", expectations_map_id=None,
                alternative_relationships=(_rel("HYP-A", _REL.ALIGNED), _rel("HYP-A", _REL.CONFLICTS)),
                unaddressed_alternative_hypothesis_ids=(),
                as_of_time=utc(2025, 7, 1), detected_at=utc(2025, 7, 1), ingested_at=utc(2025, 7, 1), recorded_at=utc(2025, 7, 1),
            )


class NoSilentCherryPickingTests(unittest.TestCase):
    """The audit invariant: every alternative in a cited ExpectationsMap
    must be classified or explicitly listed as unaddressed."""

    def test_omitting_a_map_alternative_entirely_is_rejected(self) -> None:
        bundle = new_variant_perception_bundle()
        build_minimal_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="a", as_of=utc(2025, 1, 1))
        make_hypothesis(bundle, "HYP-B", statement="B", mechanism="m", challenged_consensus_assumption="b", as_of=utc(2025, 1, 1))
        make_expectations_map(bundle, "EM-1", alternative_hypothesis_ids=("HYP-A", "HYP-B"), as_of=utc(2025, 1, 2))

        # Only HYP-B is classified; HYP-A is neither classified nor marked unaddressed.
        assessment = _assessment(
            bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="EM-1",
            alternative_relationships=(_rel("HYP-B", _REL.ALIGNED),),
        )
        with self.assertRaises(ValueError) as ctx:
            bundle["variant_perception_assessments"].add(assessment)
        self.assertIn("HYP-A", str(ctx.exception))

    def test_explicitly_marking_unaddressed_satisfies_the_invariant(self) -> None:
        bundle = new_variant_perception_bundle()
        build_minimal_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="a", as_of=utc(2025, 1, 1))
        make_hypothesis(bundle, "HYP-B", statement="B", mechanism="m", challenged_consensus_assumption="b", as_of=utc(2025, 1, 1))
        make_expectations_map(bundle, "EM-1", alternative_hypothesis_ids=("HYP-A", "HYP-B"), as_of=utc(2025, 1, 2))

        assessment = _assessment(
            bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="EM-1",
            alternative_relationships=(_rel("HYP-B", _REL.ALIGNED),),
            unaddressed_alternative_hypothesis_ids=("HYP-A",),
        )
        bundle["variant_perception_assessments"].add(assessment)
        self.assertEqual(assessment.unaddressed_alternative_hypothesis_ids, ("HYP-A",))

    def test_referencing_an_alternative_outside_the_cited_map_is_rejected(self) -> None:
        bundle = new_variant_perception_bundle()
        build_minimal_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="a", as_of=utc(2025, 1, 1))
        make_hypothesis(bundle, "HYP-OUTSIDE", statement="X", mechanism="m", challenged_consensus_assumption="x", as_of=utc(2025, 1, 1))
        make_expectations_map(bundle, "EM-1", alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 2))

        assessment = _assessment(
            bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="EM-1",
            alternative_relationships=(_rel("HYP-A", _REL.ALIGNED), _rel("HYP-OUTSIDE", _REL.CONFLICTS)),
        )
        with self.assertRaises(ValueError) as ctx:
            bundle["variant_perception_assessments"].add(assessment)
        self.assertIn("HYP-OUTSIDE", str(ctx.exception))

    def test_classified_and_unaddressed_cannot_overlap(self) -> None:
        with self.assertRaises(ValueError):
            ThesisVariantPerceptionAssessment(
                assessment_id="VPA-BAD", run_id="r", methodology_version="methodology_v2.2",
                company_id="COMPANY-1", security_id="SEC-1",
                thesis_version_id="TV-1", expectations_map_id="EM-1",
                alternative_relationships=(_rel("HYP-A", _REL.ALIGNED),),
                unaddressed_alternative_hypothesis_ids=("HYP-A",),
                as_of_time=utc(2025, 7, 1), detected_at=utc(2025, 7, 1), ingested_at=utc(2025, 7, 1), recorded_at=utc(2025, 7, 1),
            )

    def test_unaddressed_without_a_cited_map_is_rejected(self) -> None:
        """There is no defined universe of 'available' alternatives without
        a cited ExpectationsMap, so nothing can legitimately be
        'unaddressed' relative to it."""
        with self.assertRaises(ValueError):
            ThesisVariantPerceptionAssessment(
                assessment_id="VPA-BAD", run_id="r", methodology_version="methodology_v2.2",
                company_id="COMPANY-1", security_id="SEC-1",
                thesis_version_id="TV-1", expectations_map_id=None,
                alternative_relationships=(),
                unaddressed_alternative_hypothesis_ids=("HYP-A",),
                as_of_time=utc(2025, 7, 1), detected_at=utc(2025, 7, 1), ingested_at=utc(2025, 7, 1), recorded_at=utc(2025, 7, 1),
            )


class NoExpectationsMapTests(unittest.TestCase):
    """A causal-relationship-only assessment with no market-expectations
    context at all is a legitimate, honest state."""

    def test_assessment_with_no_expectations_map_is_valid(self) -> None:
        bundle = new_variant_perception_bundle()
        build_minimal_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="a", as_of=utc(2025, 1, 1))
        assessment = _assessment(bundle, "VPA-1", thesis_version_id="TV-1", alternative_relationships=(_rel("HYP-A", _REL.ALIGNED),))
        bundle["variant_perception_assessments"].add(assessment)
        self.assertIsNone(assessment.expectations_map_id)


class ReferenceAndEntityAssociationTests(unittest.TestCase):
    def test_nonexistent_thesis_version_is_rejected(self) -> None:
        bundle = new_variant_perception_bundle()
        assessment = _assessment(bundle, "VPA-1", thesis_version_id="GHOST-TV")
        with self.assertRaises(ValueError):
            bundle["variant_perception_assessments"].add(assessment)

    def test_nonexistent_expectations_map_is_rejected(self) -> None:
        bundle = new_variant_perception_bundle()
        build_minimal_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        assessment = _assessment(bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="GHOST-EM")
        with self.assertRaises(ValueError):
            bundle["variant_perception_assessments"].add(assessment)

    def test_invented_alternative_hypothesis_id_is_rejected(self) -> None:
        bundle = new_variant_perception_bundle()
        build_minimal_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        assessment = _assessment(bundle, "VPA-1", thesis_version_id="TV-1", alternative_relationships=(_rel("GHOST-HYP", _REL.ALIGNED),))
        with self.assertRaises(ValueError):
            bundle["variant_perception_assessments"].add(assessment)

    def test_company_mismatched_thesis_version_is_rejected(self) -> None:
        bundle = new_variant_perception_bundle()
        build_minimal_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        assessment = _assessment(bundle, "VPA-1", thesis_version_id="TV-1", company_id="OTHER-COMPANY", security_id="OTHER-SEC")
        with self.assertRaises(ValueError):
            bundle["variant_perception_assessments"].add(assessment)

    def test_company_mismatched_expectations_map_is_rejected(self) -> None:
        bundle = new_variant_perception_bundle()
        build_minimal_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        make_expectations_map(bundle, "EM-1", company_id="OTHER-COMPANY", security_id="OTHER-SEC", as_of=utc(2025, 1, 2))
        assessment = _assessment(bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="EM-1")
        with self.assertRaises(ValueError):
            bundle["variant_perception_assessments"].add(assessment)

    def test_company_mismatched_alternative_hypothesis_is_rejected(self) -> None:
        bundle = new_variant_perception_bundle()
        build_minimal_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        make_hypothesis(bundle, "HYP-A", company_id="OTHER-COMPANY", security_id="OTHER-SEC", statement="A", mechanism="m", challenged_consensus_assumption="a", as_of=utc(2025, 1, 1))
        assessment = _assessment(bundle, "VPA-1", thesis_version_id="TV-1", alternative_relationships=(_rel("HYP-A", _REL.ALIGNED),))
        with self.assertRaises(ValueError):
            bundle["variant_perception_assessments"].add(assessment)

    def test_repository_requires_expectations_maps_collaborator_when_cited(self) -> None:
        bundle = new_variant_perception_bundle()
        build_minimal_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        make_expectations_map(bundle, "EM-1", as_of=utc(2025, 1, 2))
        from investment_engine.thesis.variant_perception import InMemoryThesisVariantPerceptionAssessmentRepository
        bare_repo = InMemoryThesisVariantPerceptionAssessmentRepository(bundle["thesis_versions"], bundle["hypotheses"])
        assessment = _assessment(bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="EM-1")
        with self.assertRaises(ValueError):
            bare_repo.add(assessment)


class PointInTimeTests(unittest.TestCase):
    def test_future_thesis_version_cannot_leak_backward(self) -> None:
        bundle = new_variant_perception_bundle()
        build_minimal_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        assessment = _assessment(bundle, "VPA-1", thesis_version_id="TV-1", as_of=utc(2025, 1, 1))
        with self.assertRaises(ValueError):
            bundle["variant_perception_assessments"].add(assessment)

    def test_future_expectations_map_cannot_leak_backward(self) -> None:
        bundle = new_variant_perception_bundle()
        build_minimal_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        make_expectations_map(bundle, "EM-1", as_of=utc(2025, 12, 1))
        assessment = _assessment(bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="EM-1", as_of=utc(2025, 7, 1))
        with self.assertRaises(ValueError):
            bundle["variant_perception_assessments"].add(assessment)

    def test_future_alternative_hypothesis_cannot_leak_backward(self) -> None:
        bundle = new_variant_perception_bundle()
        build_minimal_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="a", as_of=utc(2025, 12, 1))
        assessment = _assessment(bundle, "VPA-1", thesis_version_id="TV-1", alternative_relationships=(_rel("HYP-A", _REL.ALIGNED),), as_of=utc(2025, 7, 1))
        with self.assertRaises(ValueError):
            bundle["variant_perception_assessments"].add(assessment)


class NoOrchestrationOrAutoSelectionTests(unittest.TestCase):
    """Structural proof, not just convention, that this module cannot
    create a ThesisVersion and has no ranking/preferred-hypothesis
    concept anywhere on its schema."""

    def test_repository_never_creates_a_thesis_version(self) -> None:
        bundle = new_variant_perception_bundle()
        # No ThesisVersion exists yet -- add() must fail, never silently create one.
        assessment = _assessment(bundle, "VPA-1", thesis_version_id="TV-NEVER-CREATED")
        with self.assertRaises(ValueError):
            bundle["variant_perception_assessments"].add(assessment)
        self.assertIsNone(bundle["thesis_versions"].get("TV-NEVER-CREATED"))

    def test_schema_has_no_ranking_or_preferred_hypothesis_field(self) -> None:
        field_names = {f.name for f in dataclasses.fields(ThesisVariantPerceptionAssessment)}
        for forbidden in ("preferred", "best", "winning", "score", "rank", "conviction"):
            self.assertFalse(
                any(forbidden in name for name in field_names),
                f"ThesisVariantPerceptionAssessment must not have a field resembling {forbidden!r}, got {field_names}",
            )
        relationship_field_names = {f.name for f in dataclasses.fields(ThesisAlternativeRelationship)}
        for forbidden in ("preferred", "best", "winning", "score", "rank", "conviction"):
            self.assertFalse(any(forbidden in name for name in relationship_field_names))

    def test_relationship_vocabulary_is_directionless_not_bullish_bearish(self) -> None:
        member_names = {member.name for member in ThesisAlternativeRelationshipType}
        for forbidden in ("BULL", "BEAR", "POSITIVE", "NEGATIVE", "GOOD", "BAD"):
            self.assertFalse(any(forbidden in name for name in member_names), member_names)


class ThesisVersionComparisonUnchangedTests(unittest.TestCase):
    """`ThesisVersionComparison` (decision/thesis_comparison.py) must not
    have been repurposed or extended to carry alternative-hypothesis/
    expectations-map content -- it keeps its own, separate,
    already-shipped version-over-version-diff job."""

    def test_thesis_version_comparison_has_no_alternative_hypothesis_fields(self) -> None:
        field_names = {f.name for f in dataclasses.fields(ThesisVersionComparison)}
        for forbidden in ("alternative", "hypothesis", "expectations_map", "variant_perception"):
            self.assertFalse(
                any(forbidden in name for name in field_names),
                f"ThesisVersionComparison must not have been extended with {forbidden!r}-related fields, got {field_names}",
            )


class SnowflakeAcceptanceTests(unittest.TestCase):
    """The Round-2 design's own worked example: Alternative A (AI
    commoditizes software/data infrastructure) vs. Alternative B (AI
    increases governed-data demand). The human thesis aligns with B."""

    def _setup(self, *, b_reflected_in_price):
        bundle = new_variant_perception_bundle()
        build_minimal_thesis(bundle, "TV-SNOW", as_of=utc(2025, 6, 1))
        make_hypothesis(
            bundle, "HYP-A", statement="AI commoditizes software/data infrastructure.",
            mechanism="Raw-data-access tooling becomes sufficient for most workloads, reducing the need for a managed platform layer.",
            challenged_consensus_assumption="The managed platform layer remains a necessary intermediary.",
            reflected_in_price=True, as_of=utc(2025, 1, 1),
        )
        make_hypothesis(
            bundle, "HYP-B", statement="AI increases governed-data demand and strengthens the control-plane role.",
            mechanism="AI training/inference workloads require trusted, permissioned, well-governed data, increasing demand for the platform that provides it.",
            challenged_consensus_assumption="The market assumes AI commoditizes the platform rather than strengthening its role.",
            reflected_in_price=b_reflected_in_price, as_of=utc(2025, 1, 1),
        )
        make_expectations_map(bundle, "EM-SNOW", alternative_hypothesis_ids=("HYP-A", "HYP-B"), as_of=utc(2025, 1, 2))
        return bundle

    def test_thesis_aligns_with_b_which_is_underrepresented(self) -> None:
        bundle = self._setup(b_reflected_in_price=False)
        assessment = _assessment(
            bundle, "VPA-SNOW", thesis_version_id="TV-SNOW", expectations_map_id="EM-SNOW",
            alternative_relationships=(
                _rel("HYP-A", _REL.CONFLICTS, "The thesis requires governed data to remain necessary even as raw-access tooling matures, which directly contradicts A."),
                _rel("HYP-B", _REL.ALIGNED, "The thesis's causal mechanism is B's mechanism: governed data demand strengthens the control-plane role."),
            ),
        )
        bundle["variant_perception_assessments"].add(assessment)

        by_id = {r.alternative_hypothesis_id: r.relationship for r in assessment.alternative_relationships}
        self.assertEqual(by_id["HYP-B"], _REL.ALIGNED)
        self.assertEqual(by_id["HYP-A"], _REL.CONFLICTS)
        # The "underrepresented" reading comes from following HYP-B's own reflected_in_price --
        # never a field asserted by the assessment itself.
        self.assertIs(bundle["hypotheses"].get("HYP-B").reflected_in_price, False)
        # The system never asserts "B is true" anywhere: no such field exists (see NoOrchestrationOrAutoSelectionTests).
        self.assertFalse(hasattr(assessment, "conclusion"))
        self.assertFalse(hasattr(assessment, "winning_hypothesis_id"))

    def test_thesis_aligns_with_b_which_is_already_reflected_in_price(self) -> None:
        """'good causal thesis, weak variant perception,' represented
        without contradiction."""
        bundle = self._setup(b_reflected_in_price=True)
        assessment = _assessment(
            bundle, "VPA-SNOW-2", thesis_version_id="TV-SNOW", expectations_map_id="EM-SNOW",
            alternative_relationships=(
                _rel("HYP-A", _REL.CONFLICTS, "Same reasoning as before."),
                _rel("HYP-B", _REL.ALIGNED, "Same causal mechanism as before."),
            ),
        )
        bundle["variant_perception_assessments"].add(assessment)

        by_id = {r.alternative_hypothesis_id: r.relationship for r in assessment.alternative_relationships}
        # Axis A is identical to the underrepresented case -- the causal classification did not change.
        self.assertEqual(by_id["HYP-B"], _REL.ALIGNED)
        # Axis B now reads differently, live, with zero change to the stored assessment's own fields.
        self.assertIs(bundle["hypotheses"].get("HYP-B").reflected_in_price, True)


class SerializationPersistenceTests(unittest.TestCase):
    def test_assessment_can_be_retrieved_after_storage(self) -> None:
        bundle = new_variant_perception_bundle()
        build_minimal_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        assessment = _assessment(bundle, "VPA-1", thesis_version_id="TV-1")
        bundle["variant_perception_assessments"].add(assessment)
        self.assertEqual(bundle["variant_perception_assessments"].get("VPA-1"), assessment)

    def test_for_thesis_version_returns_all_matching_assessments(self) -> None:
        bundle = new_variant_perception_bundle()
        build_minimal_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        bundle["variant_perception_assessments"].add(_assessment(bundle, "VPA-1", thesis_version_id="TV-1", as_of=utc(2025, 7, 1)))
        bundle["variant_perception_assessments"].add(_assessment(bundle, "VPA-2", thesis_version_id="TV-1", as_of=utc(2025, 8, 1)))
        self.assertEqual(len(bundle["variant_perception_assessments"].for_thesis_version("TV-1")), 2)

    def test_duplicate_assessment_id_is_rejected(self) -> None:
        bundle = new_variant_perception_bundle()
        build_minimal_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        assessment = _assessment(bundle, "VPA-1", thesis_version_id="TV-1")
        bundle["variant_perception_assessments"].add(assessment)
        with self.assertRaises(ValueError):
            bundle["variant_perception_assessments"].add(_assessment(bundle, "VPA-1", thesis_version_id="TV-1", as_of=utc(2025, 8, 1)))


if __name__ == "__main__":
    unittest.main()
