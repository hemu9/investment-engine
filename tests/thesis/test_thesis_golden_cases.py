"""Slice 3: end-to-end golden-case tests for `ThesisVersion`, per
docs/PHASE_9_THESIS_OBJECT_DESIGN.md and the Slice 1/2 checkpoints.

Every object graph here is real and stored through its own real
repository -- no mocks, no simplified stand-in models. Phase 8's own
golden-path builders (`_build_full_validated_asymmetry_case`/
`_make_assessment` from test_validated_asymmetry_assessment.py) and
Slice 1's minimal-ingredients builder (`_build_minimal_thesis_ingredients`
from test_thesis_version.py) are reused directly rather than
reimplemented -- this file adds no new Phase 8 classification/
validation logic of its own.
"""

from __future__ import annotations

import unittest

from investment_engine.forecasts import ClassificationRefusalReason, ValidatedAsymmetryClass
from investment_engine.research import ResearchSynthesizer, SurvivalStatus
from tests.forecasts.test_validated_asymmetry_assessment import _build_full_validated_asymmetry_case, _make_assessment
from tests.thesis.fixtures import make_change_candidate, make_thesis_version, new_thesis_bundle, utc
from tests.thesis.test_thesis_version import _build_minimal_thesis_ingredients


def _thesis_version_field_names() -> set:
    from investment_engine.thesis import ThesisVersion

    return set(ThesisVersion.__dataclass_fields__.keys())


def _synthesize(bundle, synthesis_id: str, *, causal_analysis_id: str, claim_id: str, as_of):
    analysis = bundle["analyses"].get(causal_analysis_id)
    claim = bundle["claims"].get(claim_id)
    synthesizer = ResearchSynthesizer(
        syntheses=bundle["syntheses"],
        semantic_fn=lambda inputs: {
            "findings": [], "disagreements": [], "unknowns": [], "resolution_conditions": [],
            "contradicting_evidence_claim_ids": [], "synthesis_narrative": None,
        },
    )
    result = synthesizer.synthesize(
        analysis, claims=[claim], as_of=as_of, detected_at=as_of, run_id=synthesis_id,
        methodology_version="methodology_v2.2", model_name="test-llm", model_version="v1", prompt_version="p1",
    )
    return result.synthesis


class FullObjectGraphGoldenCaseTests(unittest.TestCase):
    """Covers: ChangeCandidate + ScenarioSet + ResearchSynthesis +
    ValidatedAsymmetryAssessment all populated on one ThesisVersion, and
    proves Thesis stores only references -- the real upstream graph is
    reachable and self-consistent through those references, and nothing
    from any of the four objects is duplicated onto ThesisVersion
    itself."""

    def test_full_reference_graph_composes_and_is_reachable(self) -> None:
        bundle = new_thesis_bundle()
        ingredients = _build_full_validated_asymmetry_case(bundle)
        vaa = _make_assessment(bundle, "VAA-1", ingredients)
        # This exact ingredient combination is Phase 8's own proven
        # VALIDATED_ASYMMETRY golden path (test_validated_asymmetry_
        # assessment.py) -- asserted here only to confirm the reused
        # fixture still behaves as documented, not re-derived.
        self.assertEqual(vaa.outcome.classification, ValidatedAsymmetryClass.VALIDATED_ASYMMETRY)

        candidate = make_change_candidate("CC-1", evaluation_as_of=utc(2025, 1, 1))
        bundle["change_candidates"].add(candidate)

        synthesis = _synthesize(bundle, "RS-1", causal_analysis_id="CA-1", claim_id="CA-1-CLAIM-1", as_of=utc(2025, 1, 2))

        thesis = make_thesis_version(
            bundle, "TV-GOLDEN", thesis_id="THESIS-GOLDEN",
            scenario_set_id=ingredients["scenario_set"].scenario_set_id,
            validated_asymmetry_assessment_id=vaa.assessment_id,
            research_synthesis_id=synthesis.synthesis_id,
            change_candidate_id=candidate.candidate_id,
            as_of=utc(2025, 6, 2),
            invalidation_conditions=("A second hyperscaler customer fails to materialize within four quarters.",),
        )

        self.assertIs(bundle["thesis_versions"].get("TV-GOLDEN"), thesis)

        # Compose the real graph purely by following ThesisVersion's own
        # reference ids -- nothing here reads a value off `thesis` that
        # ThesisVersion doesn't actually store.
        real_scenario_set = bundle["scenario_sets"].get(thesis.scenario_set_id)
        real_vaa = bundle["validated_asymmetry_assessments"].get(thesis.validated_asymmetry_assessment_id)
        real_synthesis = bundle["syntheses"].get(thesis.research_synthesis_id)
        real_candidate = bundle["change_candidates"].get(thesis.change_candidate_id)

        self.assertIsNotNone(real_scenario_set)
        self.assertIsNotNone(real_vaa)
        self.assertIsNotNone(real_synthesis)
        self.assertIsNotNone(real_candidate)
        self.assertEqual(real_vaa.outcome.classification, ValidatedAsymmetryClass.VALIDATED_ASYMMETRY)
        self.assertEqual(real_synthesis.causal_analysis_id, real_scenario_set.causal_analysis_id)
        self.assertEqual(real_candidate.company_id, thesis.company_id)

        # Reference-only: none of the four referenced objects' own
        # content fields exist on ThesisVersion itself.
        thesis_field_names = _thesis_version_field_names()
        for foreign_field in (
            "survival_status", "validated_asymmetry_class", "mispricing_state", "payoff_state",
            "confirmability_state", "catalyst_alignment_state", "required_validation_dimensions",
            "validation_dimension_rationale", "possible_causes", "disagreements", "branches",
        ):
            self.assertNotIn(foreign_field, thesis_field_names)


class TwoVersionChainGoldenCaseTests(unittest.TestCase):
    def test_real_two_version_chain_composes(self) -> None:
        bundle = new_thesis_bundle()
        root_ingredients = _build_minimal_thesis_ingredients(
            bundle, ca_id="CA-ROOT", ss_id="SS-ROOT", survival_id="SURV-ROOT", vaa_id="VAA-ROOT", as_of=utc(2025, 6, 1),
        )
        second_ingredients = _build_minimal_thesis_ingredients(
            bundle, ca_id="CA-SECOND", ss_id="SS-SECOND", survival_id="SURV-SECOND", vaa_id="VAA-SECOND", as_of=utc(2025, 9, 1),
        )

        root = make_thesis_version(
            bundle, "TV-ROOT", thesis_id="THESIS-CHAIN",
            scenario_set_id="SS-ROOT", validated_asymmetry_assessment_id="VAA-ROOT",
            as_of=root_ingredients["as_of"],
        )
        second = make_thesis_version(
            bundle, "TV-SECOND", thesis_id="THESIS-CHAIN", previous_thesis_version_id="TV-ROOT",
            scenario_set_id="SS-SECOND", validated_asymmetry_assessment_id="VAA-SECOND",
            as_of=second_ingredients["as_of"],
        )

        chain = bundle["thesis_versions"].for_thesis("THESIS-CHAIN")
        self.assertEqual([t.thesis_version_id for t in chain], ["TV-ROOT", "TV-SECOND"])

        resolved_previous = bundle["thesis_versions"].get(second.previous_thesis_version_id)
        self.assertIs(resolved_previous, root)
        self.assertEqual(resolved_previous.thesis_id, second.thesis_id)


class RefusalPassthroughGoldenCaseTests(unittest.TestCase):
    """Covers: ThesisVersion referencing a real, persisted REFUSAL
    ValidatedAsymmetryAssessment (never a classification) -- Thesis
    must accept it as-is, with no reinterpretation, rejection, or
    replacement of the Phase 8 outcome."""

    def test_thesis_referencing_a_refused_assessment_persists_the_refusal_unchanged(self) -> None:
        bundle = new_thesis_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)  # survival_status=UNKNOWN -> refuses
        real_vaa_before = bundle["validated_asymmetry_assessments"].get("VAA-1")
        self.assertIsNone(real_vaa_before.outcome.classification)
        self.assertEqual(real_vaa_before.outcome.refusal_reason, ClassificationRefusalReason.SURVIVAL_UNKNOWN)

        thesis = make_thesis_version(
            bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=ingredients["as_of"],
        )

        # Thesis construction/storage did not raise, reject, or require
        # a real classification -- a REFUSAL is accepted exactly like a
        # real classification would be.
        self.assertIs(bundle["thesis_versions"].get("TV-1"), thesis)

        # The referenced VAA, read back through Thesis's own reference,
        # is the SAME object with the SAME refusal -- untouched.
        real_vaa_after = bundle["validated_asymmetry_assessments"].get(thesis.validated_asymmetry_assessment_id)
        self.assertIs(real_vaa_after, real_vaa_before)
        self.assertIsNone(real_vaa_after.outcome.classification)
        self.assertEqual(real_vaa_after.outcome.refusal_reason, ClassificationRefusalReason.SURVIVAL_UNKNOWN)

        # ThesisVersion itself carries no classification/refusal field
        # of its own to have reinterpreted this with.
        thesis_field_names = _thesis_version_field_names()
        self.assertNotIn("outcome", thesis_field_names)
        self.assertNotIn("validated_asymmetry_class", thesis_field_names)
        self.assertNotIn("refusal_reason", thesis_field_names)


if __name__ == "__main__":
    unittest.main()
