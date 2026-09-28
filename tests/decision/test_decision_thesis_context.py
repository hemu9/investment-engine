"""`DecisionThesisContext`, per the "close the loop between research/
thesis reasoning and actual investment decisions" task.

Critical property under test throughout: a `DecisionThesisContext` must
be historically IMMUTABLE and IRREWRITABLE -- once recorded, later
evidence, a later `ThesisVersion`, or a later `ThesisVariantPerceptionAssessment`
must never change what an already-recorded decision's context resolves
to. The anti-hindsight PIT check (the cited assessment/map must have
existed at or before the DECISION's own as_of_time, not merely before
the context record itself) is exercised explicitly, not merely asserted.
"""

from __future__ import annotations

import dataclasses
import unittest

from investment_engine.decision.decision_thesis_context import DecisionThesisContext, resolve_decision_thesis_context
from investment_engine.thesis.variant_perception import ThesisAlternativeRelationship, ThesisAlternativeRelationshipType
from tests.decision.decision_thesis_context_fixtures import (
    make_assessment,
    make_decision_counterfactual,
    make_expectations_map,
    make_human_decision,
    make_hypothesis,
    make_thesis_version,
    new_decision_thesis_context_bundle,
    utc,
)
from tests.thesis.test_thesis_version import _build_minimal_thesis_ingredients

_REL = ThesisAlternativeRelationshipType


def _rel(hyp_id, relationship, rationale="Rationale explaining the classification.") -> ThesisAlternativeRelationship:
    return ThesisAlternativeRelationship(alternative_hypothesis_id=hyp_id, relationship=relationship, rationale=rationale)


def _build_thesis(bundle, thesis_version_id="TV-1", *, as_of=None, ca_id="CA-1", ss_id="SS-1", survival_id="SURV-1", vaa_id="VAA-1",
                   company_id="COMPANY-1", security_id="SEC-1"):
    as_of = as_of or utc(2025, 6, 1)
    ingredients = _build_minimal_thesis_ingredients(bundle, ca_id=ca_id, ss_id=ss_id, survival_id=survival_id, vaa_id=vaa_id, as_of=as_of, company_id=company_id, security_id=security_id)
    return make_thesis_version(bundle, thesis_version_id, scenario_set_id=ss_id, validated_asymmetry_assessment_id=vaa_id, as_of=ingredients["as_of"], company_id=company_id, security_id=security_id)


def _context(bundle, context_id, *, decision_id, variant_perception_assessment_id=None, expectations_map_id=None,
             company_id="COMPANY-1", security_id="SEC-1", as_of=None) -> DecisionThesisContext:
    as_of = as_of or utc(2025, 8, 1)
    ctx = DecisionThesisContext(
        context_id=context_id, decision_id=decision_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id,
        variant_perception_assessment_id=variant_perception_assessment_id, expectations_map_id=expectations_map_id,
        as_of_time=as_of, detected_at=as_of, ingested_at=as_of, recorded_at=as_of,
    )
    return ctx


class ValidCreationTests(unittest.TestCase):
    def test_context_with_full_references_persists_and_is_retrievable(self) -> None:
        bundle = new_decision_thesis_context_bundle()
        _build_thesis(bundle, as_of=utc(2025, 6, 1))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="a", as_of=utc(2025, 1, 1))
        make_expectations_map(bundle, "EM-1", alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 2))
        make_assessment(bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="EM-1", alternative_relationships=(_rel("HYP-A", _REL.ALIGNED),), as_of=utc(2025, 6, 10))
        make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 7, 1))

        ctx = _context(bundle, "CTX-1", decision_id="D-1", variant_perception_assessment_id="VPA-1", expectations_map_id="EM-1")
        bundle["decision_thesis_contexts"].add(ctx)

        self.assertIs(bundle["decision_thesis_contexts"].get("CTX-1"), ctx)
        self.assertIs(bundle["decision_thesis_contexts"].for_decision("D-1"), ctx)

    def test_context_with_no_assessment_is_a_legitimate_state(self) -> None:
        bundle = new_decision_thesis_context_bundle()
        _build_thesis(bundle, as_of=utc(2025, 6, 1))
        make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 7, 1))

        ctx = _context(bundle, "CTX-1", decision_id="D-1")
        bundle["decision_thesis_contexts"].add(ctx)
        self.assertIsNone(ctx.variant_perception_assessment_id)
        self.assertIsNone(ctx.expectations_map_id)

    def test_expectations_map_without_assessment_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            DecisionThesisContext(
                context_id="CTX-BAD", decision_id="D-1", run_id="r", methodology_version="methodology_v2.2",
                company_id="COMPANY-1", security_id="SEC-1",
                variant_perception_assessment_id=None, expectations_map_id="EM-1",
                as_of_time=utc(2025, 8, 1), detected_at=utc(2025, 8, 1), ingested_at=utc(2025, 8, 1), recorded_at=utc(2025, 8, 1),
            )


class ReferenceExistenceTests(unittest.TestCase):
    def test_nonexistent_decision_is_rejected(self) -> None:
        bundle = new_decision_thesis_context_bundle()
        ctx = _context(bundle, "CTX-1", decision_id="GHOST-D")
        with self.assertRaises(ValueError):
            bundle["decision_thesis_contexts"].add(ctx)

    def test_nonexistent_assessment_is_rejected(self) -> None:
        bundle = new_decision_thesis_context_bundle()
        _build_thesis(bundle, as_of=utc(2025, 6, 1))
        make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 7, 1))
        ctx = _context(bundle, "CTX-1", decision_id="D-1", variant_perception_assessment_id="GHOST-VPA")
        with self.assertRaises(ValueError):
            bundle["decision_thesis_contexts"].add(ctx)

    def test_nonexistent_expectations_map_is_rejected(self) -> None:
        bundle = new_decision_thesis_context_bundle()
        _build_thesis(bundle, as_of=utc(2025, 6, 1))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="a", as_of=utc(2025, 1, 1))
        make_assessment(bundle, "VPA-1", thesis_version_id="TV-1", alternative_relationships=(_rel("HYP-A", _REL.ALIGNED),), as_of=utc(2025, 6, 10))
        make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 7, 1))
        ctx = _context(bundle, "CTX-1", decision_id="D-1", variant_perception_assessment_id="VPA-1", expectations_map_id="GHOST-EM")
        with self.assertRaises(ValueError):
            bundle["decision_thesis_contexts"].add(ctx)


class EntityAssociationTests(unittest.TestCase):
    def test_company_mismatched_decision_is_rejected(self) -> None:
        bundle = new_decision_thesis_context_bundle()
        _build_thesis(bundle, as_of=utc(2025, 6, 1))
        make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 7, 1))
        ctx = _context(bundle, "CTX-1", decision_id="D-1", company_id="OTHER-COMPANY", security_id="OTHER-SEC")
        with self.assertRaises(ValueError):
            bundle["decision_thesis_contexts"].add(ctx)

    def test_company_mismatched_assessment_is_rejected(self) -> None:
        bundle = new_decision_thesis_context_bundle()
        _build_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        # A legitimate assessment of an UNRELATED company's own thesis --
        # real and internally consistent on its own, but must never be
        # citable from a COMPANY-1 decision's context.
        _build_thesis(bundle, "TV-OTHER", ca_id="CA-2", ss_id="SS-2", survival_id="SURV-2", vaa_id="VAA-2", company_id="OTHER-COMPANY", security_id="OTHER-SEC", as_of=utc(2025, 6, 1))
        make_hypothesis(bundle, "HYP-A", company_id="OTHER-COMPANY", security_id="OTHER-SEC", statement="A", mechanism="m", challenged_consensus_assumption="a", as_of=utc(2025, 1, 1))
        make_assessment(bundle, "VPA-1", thesis_version_id="TV-OTHER", company_id="OTHER-COMPANY", security_id="OTHER-SEC", alternative_relationships=(_rel("HYP-A", _REL.ALIGNED),), as_of=utc(2025, 6, 10))
        make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 7, 1))
        ctx = _context(bundle, "CTX-1", decision_id="D-1", variant_perception_assessment_id="VPA-1")
        with self.assertRaises(ValueError):
            bundle["decision_thesis_contexts"].add(ctx)


class AssessmentThesisMismatchTests(unittest.TestCase):
    """Invariant 4: the assessment must actually belong to the SAME
    ThesisVersion the decision itself references."""

    def test_assessment_of_a_different_thesis_version_is_rejected(self) -> None:
        bundle = new_decision_thesis_context_bundle()
        _build_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        _build_thesis(bundle, "TV-OTHER", ca_id="CA-2", ss_id="SS-2", survival_id="SURV-2", vaa_id="VAA-2", as_of=utc(2025, 6, 1))
        make_assessment(bundle, "VPA-OTHER", thesis_version_id="TV-OTHER", as_of=utc(2025, 6, 10))
        make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 7, 1))
        ctx = _context(bundle, "CTX-1", decision_id="D-1", variant_perception_assessment_id="VPA-OTHER")
        with self.assertRaises(ValueError):
            bundle["decision_thesis_contexts"].add(ctx)


class ExpectationsMapMismatchTests(unittest.TestCase):
    """Invariant 5: expectations_map_id must equal the cited assessment's
    own expectations_map_id exactly."""

    def test_map_not_matching_the_assessments_own_map_is_rejected(self) -> None:
        bundle = new_decision_thesis_context_bundle()
        _build_thesis(bundle, as_of=utc(2025, 6, 1))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="a", as_of=utc(2025, 1, 1))
        make_expectations_map(bundle, "EM-REAL", alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 2))
        make_expectations_map(bundle, "EM-WRONG", alternative_hypothesis_ids=(), as_of=utc(2025, 1, 2))
        make_assessment(bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="EM-REAL", alternative_relationships=(_rel("HYP-A", _REL.ALIGNED),), as_of=utc(2025, 6, 10))
        make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 7, 1))

        ctx = _context(bundle, "CTX-1", decision_id="D-1", variant_perception_assessment_id="VPA-1", expectations_map_id="EM-WRONG")
        with self.assertRaises(ValueError):
            bundle["decision_thesis_contexts"].add(ctx)


class DuplicateContextTests(unittest.TestCase):
    """Invariant 6: at most one DecisionThesisContext per HumanDecision."""

    def test_second_competing_context_for_same_decision_is_rejected(self) -> None:
        bundle = new_decision_thesis_context_bundle()
        _build_thesis(bundle, as_of=utc(2025, 6, 1))
        make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 7, 1))
        bundle["decision_thesis_contexts"].add(_context(bundle, "CTX-1", decision_id="D-1"))
        with self.assertRaises(ValueError):
            bundle["decision_thesis_contexts"].add(_context(bundle, "CTX-2", decision_id="D-1", as_of=utc(2025, 9, 1)))

    def test_duplicate_context_id_is_rejected(self) -> None:
        bundle = new_decision_thesis_context_bundle()
        _build_thesis(bundle, as_of=utc(2025, 6, 1))
        make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 7, 1))
        bundle["decision_thesis_contexts"].add(_context(bundle, "CTX-1", decision_id="D-1"))
        with self.assertRaises(ValueError):
            bundle["decision_thesis_contexts"].add(_context(bundle, "CTX-1", decision_id="D-1"))


class AntiHindsightPointInTimeTests(unittest.TestCase):
    """Invariant 3: the cited assessment/map must be PIT-valid AT THE
    DECISION'S OWN EFFECTIVE TIME, not merely before the context record
    itself was written -- the core anti-hindsight check."""

    def test_assessment_built_after_the_decision_cannot_be_cited(self) -> None:
        bundle = new_decision_thesis_context_bundle()
        _build_thesis(bundle, as_of=utc(2025, 6, 1))
        make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 7, 1))
        # The assessment is built AFTER the decision -- it could not have
        # informed it, even though the context record itself is dated later still.
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="a", as_of=utc(2025, 1, 1))
        make_assessment(bundle, "VPA-LATE", thesis_version_id="TV-1", alternative_relationships=(_rel("HYP-A", _REL.ALIGNED),), as_of=utc(2025, 9, 1))

        ctx = _context(bundle, "CTX-1", decision_id="D-1", variant_perception_assessment_id="VPA-LATE", as_of=utc(2025, 9, 2))
        with self.assertRaises(ValueError):
            bundle["decision_thesis_contexts"].add(ctx)

    def test_expectations_map_built_after_the_decision_cannot_be_cited(self) -> None:
        bundle = new_decision_thesis_context_bundle()
        _build_thesis(bundle, as_of=utc(2025, 6, 1))
        make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 7, 1))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="a", as_of=utc(2025, 1, 1))
        make_expectations_map(bundle, "EM-LATE", alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 9, 1))
        make_assessment(bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="EM-LATE", alternative_relationships=(_rel("HYP-A", _REL.ALIGNED),), as_of=utc(2025, 9, 5))

        ctx = _context(bundle, "CTX-1", decision_id="D-1", variant_perception_assessment_id="VPA-1", expectations_map_id="EM-LATE", as_of=utc(2025, 9, 6))
        with self.assertRaises(ValueError):
            bundle["decision_thesis_contexts"].add(ctx)

    def test_context_record_itself_cannot_predate_the_decision(self) -> None:
        bundle = new_decision_thesis_context_bundle()
        _build_thesis(bundle, as_of=utc(2025, 6, 1))
        make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 7, 1))
        ctx = _context(bundle, "CTX-1", decision_id="D-1", as_of=utc(2025, 1, 1))
        with self.assertRaises(ValueError):
            bundle["decision_thesis_contexts"].add(ctx)


class HistoricalImmutabilityTests(unittest.TestCase):
    """A HumanDecision's already-recorded context must resolve to the
    exact same content after later evidence, a later ThesisVersion, or a
    later assessment is recorded for the SAME company -- never silently
    upgraded, downgraded, or rewritten."""

    def test_context_unchanged_after_later_thesis_version_and_assessment(self) -> None:
        bundle = new_decision_thesis_context_bundle()
        _build_thesis(bundle, "TV-1", as_of=utc(2025, 6, 1))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="a", as_of=utc(2025, 1, 1))
        make_expectations_map(bundle, "EM-1", alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 2))
        original_assessment = make_assessment(bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="EM-1", alternative_relationships=(_rel("HYP-A", _REL.ALIGNED),), as_of=utc(2025, 6, 10))
        make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 7, 1))
        original_ctx = _context(bundle, "CTX-1", decision_id="D-1", variant_perception_assessment_id="VPA-1", expectations_map_id="EM-1", as_of=utc(2025, 7, 2))
        bundle["decision_thesis_contexts"].add(original_ctx)

        # Later evidence arrives: a new ThesisVersion, a new hypothesis
        # assessment, and a new decision -- none of this touches D-1's own context.
        _build_thesis(bundle, "TV-2", ca_id="CA-2", ss_id="SS-2", survival_id="SURV-2", vaa_id="VAA-2", as_of=utc(2025, 10, 1))
        make_hypothesis(bundle, "HYP-B", statement="B", mechanism="m2", challenged_consensus_assumption="a2", reflected_in_price=True, as_of=utc(2025, 10, 5))
        newer_assessment = make_assessment(bundle, "VPA-2", thesis_version_id="TV-2", alternative_relationships=(_rel("HYP-B", _REL.CONFLICTS),), as_of=utc(2025, 10, 10))
        # TV-1/TV-2 are two independent theses (different thesis_id), not
        # versions of one chain, so previous_thesis_version_id is not used
        # here -- this test is about D-1's context staying unchanged, not
        # about the version-chain relationship between the two theses.
        make_human_decision(bundle, "D-2", current_thesis_version_id="TV-2", as_of=utc(2025, 11, 1))
        newer_ctx = _context(bundle, "CTX-2", decision_id="D-2", variant_perception_assessment_id="VPA-2", as_of=utc(2025, 11, 2))
        bundle["decision_thesis_contexts"].add(newer_ctx)

        # D-1's context resolves to EXACTLY what it always did.
        resolved = bundle["decision_thesis_contexts"].for_decision("D-1")
        self.assertEqual(resolved, original_ctx)
        self.assertEqual(resolved.variant_perception_assessment_id, "VPA-1")
        self.assertEqual(resolved.expectations_map_id, "EM-1")
        # And the assessment it points to is untouched -- still ALIGNED with HYP-A, still real.
        stored_original_assessment = bundle["variant_perception_assessments"].get("VPA-1")
        self.assertEqual(stored_original_assessment, original_assessment)
        self.assertEqual(stored_original_assessment.alternative_relationships[0].relationship, _REL.ALIGNED)
        # D-2's own, separate context is independently correct too.
        self.assertEqual(bundle["decision_thesis_contexts"].for_decision("D-2").variant_perception_assessment_id, "VPA-2")


class UnaddressedHypothesisTests(unittest.TestCase):
    """An explicitly unaddressed hypothesis in the cited assessment must
    remain visibly unaddressed when reached through the decision context
    -- never silently reinterpreted as 'considered.'"""

    def test_unaddressed_hypothesis_is_reachable_and_stays_unaddressed(self) -> None:
        bundle = new_decision_thesis_context_bundle()
        _build_thesis(bundle, as_of=utc(2025, 6, 1))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="a", as_of=utc(2025, 1, 1))
        make_hypothesis(bundle, "HYP-B", statement="B", mechanism="m2", challenged_consensus_assumption="a2", as_of=utc(2025, 1, 1))
        make_expectations_map(bundle, "EM-1", alternative_hypothesis_ids=("HYP-A", "HYP-B"), as_of=utc(2025, 1, 2))
        make_assessment(
            bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="EM-1",
            alternative_relationships=(_rel("HYP-A", _REL.ALIGNED),),
            unaddressed_alternative_hypothesis_ids=("HYP-B",),
            as_of=utc(2025, 6, 10),
        )
        make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 7, 1))
        ctx = _context(bundle, "CTX-1", decision_id="D-1", variant_perception_assessment_id="VPA-1", expectations_map_id="EM-1")
        bundle["decision_thesis_contexts"].add(ctx)

        resolved_assessment = bundle["variant_perception_assessments"].get(
            bundle["decision_thesis_contexts"].for_decision("D-1").variant_perception_assessment_id
        )
        self.assertEqual(resolved_assessment.unaddressed_alternative_hypothesis_ids, ("HYP-B",))
        classified_ids = {r.alternative_hypothesis_id for r in resolved_assessment.alternative_relationships}
        self.assertNotIn("HYP-B", classified_ids)


class DecisionCounterfactualTraversalTests(unittest.TestCase):
    """counterfactual -> HumanDecision -> decision-time thesis context."""

    def test_resolve_decision_thesis_context_traverses_from_counterfactual(self) -> None:
        bundle = new_decision_thesis_context_bundle()
        _build_thesis(bundle, as_of=utc(2025, 6, 1))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="a", as_of=utc(2025, 1, 1))
        make_assessment(bundle, "VPA-1", thesis_version_id="TV-1", alternative_relationships=(_rel("HYP-A", _REL.ALIGNED),), as_of=utc(2025, 6, 10))
        make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 7, 1))
        bundle["decision_thesis_contexts"].add(_context(bundle, "CTX-1", decision_id="D-1", variant_perception_assessment_id="VPA-1"))
        counterfactual = make_decision_counterfactual(bundle, "CF-1", decision_id="D-1", counterfactual_path="hold", as_of=utc(2025, 7, 1))

        resolved = resolve_decision_thesis_context(
            counterfactual, human_decisions=bundle["human_decisions"], decision_thesis_contexts=bundle["decision_thesis_contexts"],
        )
        self.assertIsNotNone(resolved)
        self.assertEqual(resolved.context_id, "CTX-1")
        self.assertEqual(resolved.variant_perception_assessment_id, "VPA-1")

    def test_resolve_returns_none_when_no_context_was_recorded(self) -> None:
        bundle = new_decision_thesis_context_bundle()
        _build_thesis(bundle, as_of=utc(2025, 6, 1))
        make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 7, 1))
        counterfactual = make_decision_counterfactual(bundle, "CF-1", decision_id="D-1", counterfactual_path="hold", as_of=utc(2025, 7, 1))

        resolved = resolve_decision_thesis_context(
            counterfactual, human_decisions=bundle["human_decisions"], decision_thesis_contexts=bundle["decision_thesis_contexts"],
        )
        self.assertIsNone(resolved)

    def test_resolve_rejects_a_counterfactual_with_an_invented_decision_id(self) -> None:
        bundle = new_decision_thesis_context_bundle()
        from investment_engine.counterfactuals.ledger import DecisionCounterfactual
        from investment_engine.decision.human_decision import DecisionExecutionContext
        ghost_counterfactual = DecisionCounterfactual(
            counterfactual_id="CF-GHOST", decision_id="GHOST-D", run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1", counterfactual_path="hold",
            execution_context=DecisionExecutionContext(
                decision_timestamp=utc(2025, 7, 1), market_session_state=None, earliest_executable_timestamp=None,
                evaluation_entry_price=None, execution_price_method=None, reference_execution_price=None,
                spread_slippage_assumption=None, liquidity_state=None,
            ),
            as_of_time=utc(2025, 7, 1), detected_at=utc(2025, 7, 1), ingested_at=utc(2025, 7, 1), recorded_at=utc(2025, 7, 1),
        )
        with self.assertRaises(ValueError):
            resolve_decision_thesis_context(
                ghost_counterfactual, human_decisions=bundle["human_decisions"], decision_thesis_contexts=bundle["decision_thesis_contexts"],
            )


class NoScoringOrRankingTests(unittest.TestCase):
    def test_schema_has_no_ranking_or_preferred_field(self) -> None:
        field_names = {f.name for f in dataclasses.fields(DecisionThesisContext)}
        for forbidden in ("preferred", "best", "winning", "score", "rank", "conviction"):
            self.assertFalse(any(forbidden in name for name in field_names), f"got {field_names}")


class SnowflakeAcceptanceTests(unittest.TestCase):
    """Alternative A (AI commoditizes the platform) vs. Alternative B (AI
    strengthens governed-data/control-plane demand). The thesis aligns
    with B, conflicts with A; the decision references the exact
    assessment that existed at decision time."""

    def _setup(self, *, b_reflected_in_price):
        bundle = new_decision_thesis_context_bundle()
        _build_thesis(bundle, "TV-SNOW", as_of=utc(2025, 6, 1))
        make_hypothesis(
            bundle, "HYP-A", statement="AI commoditizes software/data infrastructure.",
            mechanism="Raw-data-access tooling becomes sufficient for most workloads.",
            challenged_consensus_assumption="The managed platform layer remains necessary.",
            reflected_in_price=True, as_of=utc(2025, 1, 1),
        )
        make_hypothesis(
            bundle, "HYP-B", statement="AI increases governed-data demand and strengthens the control-plane role.",
            mechanism="AI training/inference workloads require trusted, permissioned, governed data.",
            challenged_consensus_assumption="The market assumes AI commoditizes rather than strengthens the platform.",
            reflected_in_price=b_reflected_in_price, as_of=utc(2025, 1, 1),
        )
        make_expectations_map(bundle, "EM-SNOW", alternative_hypothesis_ids=("HYP-A", "HYP-B"), as_of=utc(2025, 1, 2))
        make_assessment(
            bundle, "VPA-SNOW", thesis_version_id="TV-SNOW", expectations_map_id="EM-SNOW",
            alternative_relationships=(
                _rel("HYP-A", _REL.CONFLICTS, "Thesis requires governed data to remain necessary, contradicting A."),
                _rel("HYP-B", _REL.ALIGNED, "Thesis's mechanism is B's mechanism."),
            ),
            as_of=utc(2025, 6, 10),
        )
        make_human_decision(bundle, "D-SNOW", current_thesis_version_id="TV-SNOW", as_of=utc(2025, 7, 1))
        return bundle

    def test_decision_references_the_exact_decision_time_assessment(self) -> None:
        bundle = self._setup(b_reflected_in_price=False)
        ctx = _context(bundle, "CTX-SNOW", decision_id="D-SNOW", variant_perception_assessment_id="VPA-SNOW", expectations_map_id="EM-SNOW", as_of=utc(2025, 7, 2))
        bundle["decision_thesis_contexts"].add(ctx)

        resolved = bundle["decision_thesis_contexts"].for_decision("D-SNOW")
        assessment = bundle["variant_perception_assessments"].get(resolved.variant_perception_assessment_id)
        by_id = {r.alternative_hypothesis_id: r.relationship for r in assessment.alternative_relationships}
        self.assertEqual(by_id["HYP-B"], _REL.ALIGNED)
        self.assertEqual(by_id["HYP-A"], _REL.CONFLICTS)
        self.assertIs(bundle["hypotheses"].get("HYP-B").reflected_in_price, False)

    def test_original_decision_unchanged_after_later_evidence(self) -> None:
        bundle = self._setup(b_reflected_in_price=False)
        ctx = _context(bundle, "CTX-SNOW", decision_id="D-SNOW", variant_perception_assessment_id="VPA-SNOW", expectations_map_id="EM-SNOW", as_of=utc(2025, 7, 2))
        bundle["decision_thesis_contexts"].add(ctx)

        # Later evidence: B becomes reflected in price (a real, independent update to a NEW hypothesis record).
        make_hypothesis(
            bundle, "HYP-B-V2", statement="AI increases governed-data demand and strengthens the control-plane role.",
            mechanism="Same mechanism, later re-assessed once the market caught up.",
            challenged_consensus_assumption="No longer an assumption gap -- already priced in.",
            reflected_in_price=True, as_of=utc(2025, 12, 1),
        )
        # D-SNOW's own context still resolves to the ORIGINAL assessment, citing the ORIGINAL HYP-B (not yet reflected).
        resolved = bundle["decision_thesis_contexts"].for_decision("D-SNOW")
        assessment = bundle["variant_perception_assessments"].get(resolved.variant_perception_assessment_id)
        by_id = {r.alternative_hypothesis_id: r.relationship for r in assessment.alternative_relationships}
        self.assertIn("HYP-B", by_id)
        self.assertNotIn("HYP-B-V2", by_id)
        self.assertIs(bundle["hypotheses"].get("HYP-B").reflected_in_price, False)

    def test_decision_aligned_with_already_reflected_hypothesis(self) -> None:
        """The second required case: B already reflected in price at
        decision time -- 'good causal thesis, weak variant perception,'
        still no contradiction, still no stored verdict."""
        bundle = self._setup(b_reflected_in_price=True)
        ctx = _context(bundle, "CTX-SNOW-2", decision_id="D-SNOW", variant_perception_assessment_id="VPA-SNOW", expectations_map_id="EM-SNOW", as_of=utc(2025, 7, 2))
        bundle["decision_thesis_contexts"].add(ctx)

        resolved = bundle["decision_thesis_contexts"].for_decision("D-SNOW")
        assessment = bundle["variant_perception_assessments"].get(resolved.variant_perception_assessment_id)
        by_id = {r.alternative_hypothesis_id: r.relationship for r in assessment.alternative_relationships}
        self.assertEqual(by_id["HYP-B"], _REL.ALIGNED)
        self.assertIs(bundle["hypotheses"].get("HYP-B").reflected_in_price, True)
        self.assertFalse(hasattr(ctx, "conclusion"))


if __name__ == "__main__":
    unittest.main()
