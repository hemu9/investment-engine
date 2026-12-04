"""Phase 5, seventh and final coherent slice: the Research Synthesizer,
per docs/ENGINE_SPEC.md §33.5.

Critical distinction under test throughout: this role ASSEMBLES already-
validated Phase 5 component outputs — it never recomputes a causal edge,
an implied expectation, an identifiability status, a validation
assessment, source/validator independence, cash runway, survival status,
or adversarial evidence status, and it never manufactures consensus. A
disagreement between the original causal reasoning and an adversarial
challenge is preserved, not resolved.
"""

from __future__ import annotations

import dataclasses
import unittest

from investment_engine.expectations.identifiability import IdentifiabilityStatus, ModelApplicabilityStatus
from investment_engine.research import (
    ChallengeEvidenceStatus,
    ChallengeType,
    ComponentStatus,
    ResearchSynthesis,
    ResearchSynthesisValidationError,
    SurvivalStatus,
    SynthesisRejectionReason,
)
from tests.research.synthesis_fixtures import (
    add_fact_claim,
    add_validator_relationship,
    make_causal_analysis,
    make_expectations_interpretation,
    make_external_validation_assessment,
    make_survival_assessment,
    new_synthesis_bundle,
    run_adversarial,
    solve_gap,
    utc,
)

_MODEL_KWARGS = dict(model_name="test-llm", model_version="v1", prompt_version="p1")


def _output(findings=None, disagreements=None, unknowns=None, resolution_conditions=None, contradicting=None, narrative=None, **extra):
    out = {
        "findings": findings or [], "disagreements": disagreements or [], "unknowns": unknowns or [],
        "resolution_conditions": resolution_conditions or [], "contradicting_evidence_claim_ids": contradicting or [],
        "synthesis_narrative": narrative,
    }
    out.update(extra)
    return out


def _finding(**overrides):
    base = {
        "finding_text": "Demand appears commercially validated.",
        "supporting_claim_ids": [], "supporting_causal_edge_ids": [],
        "supporting_validator_relationship_ids": [], "supporting_challenge_ids": [],
    }
    base.update(overrides)
    return base


def _disagreement(**overrides):
    base = {
        "description": "Causal view favors durable demand; adversarial challenge proposes pull-forward instead.",
        "causal_edge_id": "EDGE-1", "challenge_id": "CHAL-1",
    }
    base.update(overrides)
    return base


def _chal(**overrides):
    base = {
        "target_edge_id": "EDGE-1", "challenge_type": ChallengeType.ALTERNATIVE_CAUSE.value,
        "challenge_text": "Orders growth may reflect pull-forward, not durable demand.",
        "challenged_assumption": "The orders increase represents durable demand.",
        "alternative_explanation": "Customers pulled forward orders ahead of a price increase.",
        "evidence_status": ChallengeEvidenceStatus.UNVERIFIED_HYPOTHESIS.value,
    }
    base.update(overrides)
    return base


def _synthesize(
    bundle, analysis, *, claims=(), expectations_interpretation=None, external_validation_assessment=None,
    validator_relationships=(), survival_assessment=None, adversarial_assessment=None, adversarial_challenges=(),
    as_of=None, run_id="run-1", **overrides,
):
    kwargs = dict(
        claims=claims, expectations_interpretation=expectations_interpretation,
        external_validation_assessment=external_validation_assessment, validator_relationships=validator_relationships,
        survival_assessment=survival_assessment, adversarial_assessment=adversarial_assessment,
        adversarial_challenges=adversarial_challenges,
        as_of=as_of or utc(2025, 3, 10), detected_at=as_of or utc(2025, 3, 10),
        run_id=run_id, methodology_version="methodology_v2.2",
    )
    kwargs.update(_MODEL_KWARGS)
    kwargs.update(overrides)
    return bundle["synthesizer"].synthesize(analysis, **kwargs)


class ComponentAssemblyTests(unittest.TestCase):
    def test_all_five_components_assemble(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output([_finding(supporting_causal_edge_ids=["EDGE-1"])]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        gap = solve_gap(bundle, as_of=utc(2025, 3, 2))
        interpretation = make_expectations_interpretation(bundle, "INTERP-1", gap, as_of_time=utc(2025, 3, 3))
        relationship = add_validator_relationship(bundle, "REL-1", "CLAIM-1", publicly_available_at=utc(2025, 3, 1))
        validation_assessment = make_external_validation_assessment(bundle, "VAL-1", relationship_ids=("REL-1",), as_of_time=utc(2025, 3, 4))
        survival_assessment = make_survival_assessment(bundle, "SURV-1", as_of_time=utc(2025, 3, 5))
        adv_result = run_adversarial(bundle, analysis, challenges_output=[_chal()], claims=[claim], as_of=utc(2025, 3, 6), run_id="adv-run")

        result = _synthesize(
            bundle, analysis, claims=[claim], expectations_interpretation=interpretation,
            external_validation_assessment=validation_assessment, validator_relationships=[relationship],
            survival_assessment=survival_assessment, adversarial_assessment=adv_result.assessment,
            adversarial_challenges=adv_result.challenges,
        )

        self.assertEqual(result.synthesis.causal_status, ComponentStatus.ASSESSED)
        self.assertEqual(result.synthesis.expectations_status, ComponentStatus.ASSESSED)
        self.assertEqual(result.synthesis.external_validation_status, ComponentStatus.ASSESSED)
        self.assertEqual(result.synthesis.survival_component_status, ComponentStatus.ASSESSED)
        self.assertEqual(result.synthesis.adversarial_status, ComponentStatus.ASSESSED)

    def test_missing_optional_components_are_not_assessed(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        result = _synthesize(bundle, analysis, claims=[claim])

        self.assertEqual(result.synthesis.expectations_status, ComponentStatus.NOT_ASSESSED)
        self.assertEqual(result.synthesis.external_validation_status, ComponentStatus.NOT_ASSESSED)
        self.assertEqual(result.synthesis.survival_component_status, ComponentStatus.NOT_ASSESSED)
        self.assertEqual(result.synthesis.adversarial_status, ComponentStatus.NOT_ASSESSED)

    def test_completed_zero_result_external_validation_is_assessed_no_findings(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        validation_assessment = make_external_validation_assessment(bundle, "VAL-1", relationship_ids=(), as_of_time=utc(2025, 3, 4))

        result = _synthesize(bundle, analysis, claims=[claim], external_validation_assessment=validation_assessment)

        self.assertEqual(result.synthesis.external_validation_status, ComponentStatus.ASSESSED_NO_FINDINGS)

    def test_completed_zero_result_adversarial_is_assessed_no_findings(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        adv_result = run_adversarial(bundle, analysis, challenges_output=[], claims=[claim], as_of=utc(2025, 3, 6), run_id="adv-run")

        result = _synthesize(bundle, analysis, claims=[claim], adversarial_assessment=adv_result.assessment)

        self.assertEqual(result.synthesis.adversarial_status, ComponentStatus.ASSESSED_NO_FINDINGS)


class AssociationAndPitTests(unittest.TestCase):
    def test_wrong_company_context_is_rejected(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        other_claim = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Unrelated company data.", publicly_available_at=utc(2025, 3, 1), company_id="COMPANY-2")
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        relationship = add_validator_relationship(bundle, "REL-1", "CLAIM-2", company_id="COMPANY-2", publicly_available_at=utc(2025, 3, 1))
        validation_assessment = make_external_validation_assessment(bundle, "VAL-1", company_id="COMPANY-2", relationship_ids=("REL-1",), as_of_time=utc(2025, 3, 2))

        with self.assertRaises(ResearchSynthesisValidationError):
            _synthesize(bundle, analysis, claims=[claim], external_validation_assessment=validation_assessment)

    def test_wrong_security_context_is_rejected_where_known(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", security_id="SEC-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        gap = solve_gap(bundle, as_of=utc(2025, 3, 2), security_id="SEC-2")
        interpretation = make_expectations_interpretation(bundle, "INTERP-1", gap, as_of_time=utc(2025, 3, 3))

        with self.assertRaises(ResearchSynthesisValidationError):
            _synthesize(bundle, analysis, claims=[claim], expectations_interpretation=interpretation)

    def test_future_component_is_rejected(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        survival_assessment = make_survival_assessment(bundle, "SURV-1", as_of_time=utc(2025, 3, 20))

        with self.assertRaises(ResearchSynthesisValidationError):
            _synthesize(bundle, analysis, claims=[claim], survival_assessment=survival_assessment, as_of=utc(2025, 3, 10))

    def test_later_component_does_not_leak_backward(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        future_claim = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Later disclosed fact.", publicly_available_at=utc(2025, 3, 20))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        with self.assertRaises(ResearchSynthesisValidationError):
            _synthesize(bundle, analysis, claims=[claim, future_claim], as_of=utc(2025, 3, 10))


class GroundingTests(unittest.TestCase):
    def test_finding_citing_a_supplied_component_is_stored(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output([_finding(supporting_causal_edge_ids=["EDGE-1"])]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        result = _synthesize(bundle, analysis, claims=[claim])

        self.assertEqual(len(result.synthesis.findings), 1)
        self.assertEqual(result.synthesis.findings[0].supporting_causal_edge_ids, ("EDGE-1",))

    def test_invented_top_level_field_is_a_hard_failure(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output(overall_conviction=0.9))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        with self.assertRaises(ResearchSynthesisValidationError):
            _synthesize(bundle, analysis, claims=[claim])

    def test_invented_causal_edge_or_validator_relationship_reference_is_dropped(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output([_finding(
            supporting_causal_edge_ids=["EDGE-DOES-NOT-EXIST"], supporting_validator_relationship_ids=["REL-DOES-NOT-EXIST"],
        )]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        result = _synthesize(bundle, analysis, claims=[claim])

        self.assertEqual(result.synthesis.findings, ())
        reasons = {r.reason for r in result.rejected_items}
        self.assertIn(SynthesisRejectionReason.INVENTED_CAUSAL_EDGE_ID, reasons)
        self.assertIn(SynthesisRejectionReason.INVENTED_VALIDATOR_RELATIONSHIP_ID, reasons)

    def test_free_text_finding_without_grounding_is_rejected(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output([_finding()]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        result = _synthesize(bundle, analysis, claims=[claim])

        self.assertEqual(result.synthesis.findings, ())
        self.assertEqual(result.rejected_items[0].reason, SynthesisRejectionReason.UNGROUNDED_FINDING)


class DisagreementPreservationTests(unittest.TestCase):
    def test_causal_claim_and_adversarial_challenge_both_survive(self) -> None:
        # run_adversarial's deterministic challenge_id ("<run_id>-challenge-1")
        # is known ahead of time since it depends only on the adversarial
        # run_id used below, not on anything the synthesis semantic_fn sees.
        bundle = new_synthesis_bundle(lambda inputs: _output(
            findings=[_finding(finding_text="Causal Analyst preferred explanation: durable demand.", supporting_causal_edge_ids=["EDGE-1"])],
            disagreements=[_disagreement(challenge_id="adv-run-challenge-1")],
        ))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        adv_result = run_adversarial(bundle, analysis, challenges_output=[_chal()], claims=[claim], as_of=utc(2025, 3, 6), run_id="adv-run")

        result = _synthesize(bundle, analysis, claims=[claim], adversarial_assessment=adv_result.assessment, adversarial_challenges=adv_result.challenges)

        self.assertEqual(len(result.synthesis.findings), 1)
        self.assertEqual(len(result.synthesis.disagreements), 1)
        self.assertEqual(result.synthesis.disagreements[0].causal_edge_id, "EDGE-1")
        self.assertEqual(result.synthesis.disagreements[0].challenge_id, adv_result.challenges[0].challenge_id)

    def test_synthesizer_cannot_mutate_original_causal_edge(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output(disagreements=[_disagreement()]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        edge_before = analysis.possible_causes[0].edges[0]
        adv_result = run_adversarial(bundle, analysis, challenges_output=[_chal()], claims=[claim], as_of=utc(2025, 3, 6), run_id="adv-run")

        _synthesize(bundle, analysis, claims=[claim], adversarial_assessment=adv_result.assessment, adversarial_challenges=adv_result.challenges)

        edge_after = bundle["analyses"].get("ANALYSIS-1").possible_causes[0].edges[0]
        self.assertEqual(edge_before.confidence, edge_after.confidence)
        self.assertIs(bundle["analyses"].get("ANALYSIS-1"), analysis)

    def test_challenge_counterevidence_remains_visible(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        noncancellable = add_fact_claim(bundle, "CLAIM-NC", "DOC-NC", "Non-cancellable 3-year contract.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        adv_result = run_adversarial(
            bundle, analysis, challenges_output=[_chal(contradictory_to_challenge_claim_ids=["CLAIM-NC"])],
            claims=[claim, noncancellable], as_of=utc(2025, 3, 6), run_id="adv-run",
        )

        self.assertEqual(adv_result.challenges[0].contradictory_to_challenge_claim_ids, ("CLAIM-NC",))
        result = _synthesize(bundle, analysis, claims=[claim, noncancellable], adversarial_assessment=adv_result.assessment, adversarial_challenges=adv_result.challenges)
        # The Synthesizer does not touch this at all -- it remains visible on the original, unmutated challenge object.
        stored_challenge = bundle["challenges"].get(adv_result.challenges[0].challenge_id)
        self.assertEqual(stored_challenge.contradictory_to_challenge_claim_ids, ("CLAIM-NC",))
        self.assertIsNotNone(result.synthesis.adversarial_assessment_id)

    def test_no_forced_winner_between_thesis_and_challenge(self) -> None:
        field_names = {f.name for f in dataclasses.fields(
            __import__("investment_engine.research.synthesis", fromlist=["SynthesisDisagreement"]).SynthesisDisagreement
        )}
        self.assertNotIn("winner", field_names)
        self.assertNotIn("resolution", field_names)
        self.assertNotIn("resolved_in_favor_of", field_names)


class ValidatorRelationshipPointInTimeTests(unittest.TestCase):
    def test_a_supplied_relationship_record_published_after_as_of_is_refused(self) -> None:
        # RESEARCH_AS_OF. The repository will not store an assessment dated before a relationship it cites, so with
        # consistent stored records this guard is reached only when the caller passes a different record under the
        # same relationship id, such as a later restatement. That record must still be refused if it was not yet
        # public at as_of. The same call with the record the assessment cited is accepted.
        bundle = new_synthesis_bundle(lambda inputs: _output([_finding(supporting_validator_relationship_ids=["REL-1"])]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        relationship = add_validator_relationship(bundle, "REL-1", "CLAIM-1", publicly_available_at=utc(2025, 3, 1))
        validation_assessment = make_external_validation_assessment(bundle, "VAL-1", relationship_ids=("REL-1",),
                                                                    as_of_time=utc(2025, 3, 2))

        def run(record, run_id):
            return _synthesize(bundle, analysis, claims=[claim], external_validation_assessment=validation_assessment,
                               validator_relationships=[record], as_of=utc(2025, 3, 10), run_id=run_id)

        self.assertEqual(len(run(relationship, "run-cited").synthesis.findings), 1)
        later = utc(2025, 3, 11)
        restated = dataclasses.replace(relationship, publicly_available_at=later, ingested_at=later, recorded_at=later)
        with self.assertRaisesRegex(ResearchSynthesisValidationError, "not publicly available until"):
            run(restated, "run-restated")


class UnknownFieldBoundaryTests(unittest.TestCase):
    """A field the model may not supply is refused, never silently ignored. Each test first runs the same output
    without the extra field, so the refusal is shown to come from that field alone."""

    def _run(self, output):
        bundle = new_synthesis_bundle(lambda inputs: output)
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        adv_result = run_adversarial(bundle, analysis, challenges_output=[_chal()], claims=[claim], as_of=utc(2025, 3, 6), run_id="adv-run")
        return _synthesize(bundle, analysis, claims=[claim], adversarial_assessment=adv_result.assessment,
                           adversarial_challenges=adv_result.challenges)

    @staticmethod
    def _unknown_field_rejections(result):
        return [r for r in result.rejected_items if r.reason == SynthesisRejectionReason.UNKNOWN_FIELD]

    def test_an_unrecognized_field_on_a_finding_rejects_that_finding(self) -> None:
        finding = _finding(supporting_causal_edge_ids=["EDGE-1"])
        accepted = self._run(_output([finding]))
        self.assertEqual(len(accepted.synthesis.findings), 1)
        self.assertEqual(self._unknown_field_rejections(accepted), [])

        refused = self._run(_output([{**finding, "conviction": "HIGH"}]))
        self.assertEqual(refused.synthesis.findings, ())
        self.assertEqual(len(self._unknown_field_rejections(refused)), 1)

    def test_an_unrecognized_field_on_a_disagreement_rejects_it_rather_than_storing_a_resolution(self) -> None:
        disagreement = _disagreement(challenge_id="adv-run-challenge-1")
        accepted = self._run(_output(disagreements=[disagreement]))
        self.assertEqual(len(accepted.synthesis.disagreements), 1)
        self.assertEqual(self._unknown_field_rejections(accepted), [])

        refused = self._run(_output(disagreements=[{**disagreement, "resolved_in_favor_of": "causal_analysis"}]))
        self.assertEqual(refused.synthesis.disagreements, ())
        self.assertEqual(len(self._unknown_field_rejections(refused)), 1)


class ExpectationsHandlingTests(unittest.TestCase):
    def test_partially_identified_remains_conditional(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        gap = solve_gap(bundle, as_of=utc(2025, 3, 2))
        self.assertEqual(gap.identifiability.status, IdentifiabilityStatus.PARTIALLY_IDENTIFIED)
        interpretation = make_expectations_interpretation(bundle, "INTERP-1", gap, as_of_time=utc(2025, 3, 3))

        result = _synthesize(bundle, analysis, claims=[claim], expectations_interpretation=interpretation)

        self.assertEqual(result.synthesis.expectations_status, ComponentStatus.ASSESSED)
        self.assertEqual(result.synthesis.expectations_interpretation_id, "INTERP-1")

    def test_underidentified_remains_underidentified(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        gap = solve_gap(bundle, as_of=utc(2025, 3, 2), identifiability_materiality_threshold=0.01, sensitivity_perturbations={"fixed_fcf_margin": (0.25,)})
        self.assertEqual(gap.identifiability.status, IdentifiabilityStatus.UNDERIDENTIFIED)
        interpretation = make_expectations_interpretation(bundle, "INTERP-1", gap, as_of_time=utc(2025, 3, 3))

        result = _synthesize(bundle, analysis, claims=[claim], expectations_interpretation=interpretation)

        stored = bundle["interpretations"].get(result.synthesis.expectations_interpretation_id)
        self.assertEqual(stored.identifiability_status, IdentifiabilityStatus.UNDERIDENTIFIED)

    def test_model_inapplicable_cannot_become_a_clean_expectation(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        gap = solve_gap(bundle, as_of=utc(2025, 3, 2), model_applicability_assessment=False)
        self.assertEqual(gap.identifiability.model_applicability, ModelApplicabilityStatus.INAPPLICABLE)
        interpretation = make_expectations_interpretation(bundle, "INTERP-1", gap, as_of_time=utc(2025, 3, 3))

        result = _synthesize(bundle, analysis, claims=[claim], expectations_interpretation=interpretation)

        stored = bundle["interpretations"].get(result.synthesis.expectations_interpretation_id)
        self.assertEqual(stored.model_applicability, ModelApplicabilityStatus.INAPPLICABLE)
        self.assertFalse(stored.treated_as_meaningful_market_expectation)

    def test_potential_mismatch_does_not_become_automatic_mispricing(self) -> None:
        field_names = {f.name for f in dataclasses.fields(
            __import__("investment_engine.research.synthesis", fromlist=["ResearchSynthesis"]).ResearchSynthesis
        )}
        for forbidden in ("mispricing", "undervalued", "overvalued"):
            self.assertNotIn(forbidden, field_names)


class ValidationHandlingTests(unittest.TestCase):
    def test_strong_reality_validation_and_poor_economics_coexist(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output([
            _finding(finding_text="Demand appears commercially validated.", supporting_validator_relationship_ids=["REL-1"]),
            _finding(finding_text="Contract economics are weak despite the validated relationship.", supporting_claim_ids=["CLAIM-MARGIN"]),
        ]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        margin_claim = add_fact_claim(bundle, "CLAIM-MARGIN", "DOC-MARGIN", "The contract carries thin gross margins.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        relationship = add_validator_relationship(bundle, "REL-1", "CLAIM-1", publicly_available_at=utc(2025, 3, 1))
        validation_assessment = make_external_validation_assessment(bundle, "VAL-1", relationship_ids=("REL-1",), as_of_time=utc(2025, 3, 2))

        result = _synthesize(bundle, analysis, claims=[claim, margin_claim], external_validation_assessment=validation_assessment, validator_relationships=[relationship])

        self.assertEqual(len(result.synthesis.findings), 2)

    def test_no_prestige_based_upgrade(self) -> None:
        field_names = {f.name for f in dataclasses.fields(
            __import__("investment_engine.research.synthesis", fromlist=["ResearchSynthesis"]).ResearchSynthesis
        )}
        self.assertNotIn("validator_credibility", field_names)
        self.assertNotIn("validation_score", field_names)

    def test_source_and_validator_independence_remain_separate(self) -> None:
        # Structural: this schema copies neither independence axis at all
        # -- both remain owned by validation.py's own, already-corrected
        # assess_source_independence/assess_validator_independence.
        field_names = {f.name for f in dataclasses.fields(
            __import__("investment_engine.research.synthesis", fromlist=["ResearchSynthesis"]).ResearchSynthesis
        )}
        self.assertNotIn("source_independence", field_names)
        self.assertNotIn("validator_independence", field_names)

    def test_zero_relationships_after_assessment_differs_from_not_assessed(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        validation_assessment = make_external_validation_assessment(bundle, "VAL-1", relationship_ids=(), as_of_time=utc(2025, 3, 2))

        not_assessed_result = _synthesize(bundle, analysis, claims=[claim], run_id="run-not-assessed")
        assessed_empty_result = _synthesize(bundle, analysis, claims=[claim], external_validation_assessment=validation_assessment, run_id="run-assessed-empty")

        self.assertEqual(not_assessed_result.synthesis.external_validation_status, ComponentStatus.NOT_ASSESSED)
        self.assertEqual(assessed_empty_result.synthesis.external_validation_status, ComponentStatus.ASSESSED_NO_FINDINGS)


class SurvivalHandlingTests(unittest.TestCase):
    def test_fail_remains_fail_and_blocker_remains_visible(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        survival_assessment = make_survival_assessment(bundle, "SURV-1", as_of_time=utc(2025, 3, 2), survival_status=SurvivalStatus.FAIL, status_rationale="Going concern risk.")

        result = _synthesize(bundle, analysis, claims=[claim], survival_assessment=survival_assessment)

        stored = bundle["survival_assessments"].get(result.synthesis.survival_assessment_id)
        self.assertEqual(stored.survival_status, SurvivalStatus.FAIL)
        self.assertTrue(stored.blocks_validated_asymmetry_classification)

    def test_unknown_remains_unknown(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        survival_assessment = make_survival_assessment(bundle, "SURV-1", as_of_time=utc(2025, 3, 2), survival_status=SurvivalStatus.UNKNOWN, status_rationale=None)

        result = _synthesize(bundle, analysis, claims=[claim], survival_assessment=survival_assessment)

        stored = bundle["survival_assessments"].get(result.synthesis.survival_assessment_id)
        self.assertEqual(stored.survival_status, SurvivalStatus.UNKNOWN)

    def test_strong_upside_or_validation_cannot_overwrite_fail(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output([_finding(supporting_validator_relationship_ids=["REL-1"])]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        relationship = add_validator_relationship(bundle, "REL-1", "CLAIM-1", publicly_available_at=utc(2025, 3, 1))
        validation_assessment = make_external_validation_assessment(bundle, "VAL-1", relationship_ids=("REL-1",), as_of_time=utc(2025, 3, 1))
        survival_assessment = make_survival_assessment(bundle, "SURV-1", as_of_time=utc(2025, 3, 2), survival_status=SurvivalStatus.FAIL, status_rationale="Going concern risk.")

        result = _synthesize(
            bundle, analysis, claims=[claim], external_validation_assessment=validation_assessment,
            validator_relationships=[relationship], survival_assessment=survival_assessment,
        )

        stored = bundle["survival_assessments"].get(result.synthesis.survival_assessment_id)
        self.assertEqual(stored.survival_status, SurvivalStatus.FAIL)


class AdversarialHandlingTests(unittest.TestCase):
    def test_evidence_backed_stays_distinct_from_unverified_hypothesis(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        pricing_claim = add_fact_claim(bundle, "CLAIM-PRICING", "DOC-PRICING", "Announced price increase.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        adv_result = run_adversarial(
            bundle, analysis, claims=[claim, pricing_claim], as_of=utc(2025, 3, 6), run_id="adv-run",
            challenges_output=[
                _chal(evidence_status=ChallengeEvidenceStatus.EVIDENCE_BACKED.value, supporting_evidence_claim_ids=["CLAIM-PRICING"]),
                _chal(evidence_status=ChallengeEvidenceStatus.UNVERIFIED_HYPOTHESIS.value),
            ],
        )

        statuses = {c.evidence_status for c in adv_result.challenges}
        self.assertEqual(statuses, {ChallengeEvidenceStatus.EVIDENCE_BACKED, ChallengeEvidenceStatus.UNVERIFIED_HYPOTHESIS})
        result = _synthesize(bundle, analysis, claims=[claim, pricing_claim], adversarial_assessment=adv_result.assessment, adversarial_challenges=adv_result.challenges)
        self.assertEqual(result.synthesis.adversarial_status, ComponentStatus.ASSESSED)

    def test_zero_challenges_after_completed_analysis_differs_from_role_not_run(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        adv_result = run_adversarial(bundle, analysis, challenges_output=[], claims=[claim], as_of=utc(2025, 3, 6), run_id="adv-run")

        not_run_result = _synthesize(bundle, analysis, claims=[claim], run_id="run-not-run")
        completed_empty_result = _synthesize(bundle, analysis, claims=[claim], adversarial_assessment=adv_result.assessment, run_id="run-completed-empty")

        self.assertEqual(not_run_result.synthesis.adversarial_status, ComponentStatus.NOT_ASSESSED)
        self.assertEqual(completed_empty_result.synthesis.adversarial_status, ComponentStatus.ASSESSED_NO_FINDINGS)


class NoHiddenDecisionLayerTests(unittest.TestCase):
    def test_recommendation_shaped_narrative_is_rejected(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output(narrative="Overall, this looks like a clear BUY."))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        with self.assertRaises(ResearchSynthesisValidationError):
            _synthesize(bundle, analysis, claims=[claim])

    def test_position_sizing_or_price_target_narrative_is_rejected(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output(narrative="Suggested position sizing of 5% with a price target of $80."))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        with self.assertRaises(ResearchSynthesisValidationError):
            _synthesize(bundle, analysis, claims=[claim])

    def test_overall_score_or_validated_asymmetry_or_scenario_probability_is_rejected(self) -> None:
        for phrase in ("The overall conviction score here is high.", "This qualifies as a validated asymmetry.", "Scenario probability favors the bull case."):
            with self.subTest(phrase=phrase):
                bundle = new_synthesis_bundle(lambda inputs: _output(narrative=phrase))
                claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
                analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
                with self.assertRaises(ResearchSynthesisValidationError):
                    _synthesize(bundle, analysis, claims=[claim])


class DeterminismTests(unittest.TestCase):
    def test_reversed_ordering_produces_same_actual_semantic_input_ordering(self) -> None:
        captured = []

        def semantic_fn(inputs):
            captured.append([c.claim_id for c in inputs.claims])
            return _output()

        bundle = new_synthesis_bundle(semantic_fn)
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        claim_a = add_fact_claim(bundle, "CLAIM-A", "DOC-A", "Fact A.", publicly_available_at=utc(2025, 3, 1))
        claim_b = add_fact_claim(bundle, "CLAIM-B", "DOC-B", "Fact B.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        _synthesize(bundle, analysis, claims=[claim, claim_b, claim_a], run_id="run-1")
        _synthesize(bundle, analysis, claims=[claim, claim_a, claim_b], run_id="run-2")

        self.assertEqual(captured[0], captured[1])
        self.assertEqual(captured[0], sorted(captured[0]))

    def test_same_logical_inputs_produce_the_same_hash(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        claim_a = add_fact_claim(bundle, "CLAIM-A", "DOC-A", "Fact A.", publicly_available_at=utc(2025, 3, 1))
        claim_b = add_fact_claim(bundle, "CLAIM-B", "DOC-B", "Fact B.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        first = _synthesize(bundle, analysis, claims=[claim, claim_a, claim_b], run_id="run-1")
        second = _synthesize(bundle, analysis, claims=[claim, claim_b, claim_a], run_id="run-2")

        self.assertEqual(first.input_hash, second.input_hash)

    def test_material_component_change_produces_a_different_hash(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        survival_assessment = make_survival_assessment(bundle, "SURV-1", as_of_time=utc(2025, 3, 2))

        without_survival = _synthesize(bundle, analysis, claims=[claim], run_id="run-1")
        with_survival = _synthesize(bundle, analysis, claims=[claim], survival_assessment=survival_assessment, run_id="run-2")

        self.assertNotEqual(without_survival.input_hash, with_survival.input_hash)


def _direct_synthesis(**overrides) -> ResearchSynthesis:
    """Builds a minimally-valid `ResearchSynthesis` for direct-construction
    invariant tests — bypasses `ResearchSynthesizer` entirely."""
    defaults = dict(
        synthesis_id="direct-1", run_id="direct-run", methodology_version="methodology_v2.2",
        company_id="COMPANY-1", security_id="SEC-1",
        causal_analysis_id="ANALYSIS-1", expectations_interpretation_id=None,
        external_validation_assessment_id=None, survival_assessment_id=None, adversarial_assessment_id=None,
        causal_status=ComponentStatus.ASSESSED, expectations_status=ComponentStatus.NOT_ASSESSED,
        external_validation_status=ComponentStatus.NOT_ASSESSED, survival_component_status=ComponentStatus.NOT_ASSESSED,
        adversarial_status=ComponentStatus.NOT_ASSESSED,
        findings=(), disagreements=(), contradicting_evidence_claim_ids=(), unknowns=(), resolution_conditions=(),
        synthesis_narrative=None,
        as_of_time=utc(2025, 3, 10), detected_at=utc(2025, 3, 10), ingested_at=utc(2025, 3, 10), recorded_at=utc(2025, 3, 10),
    )
    defaults.update(overrides)
    return ResearchSynthesis(**defaults)


class DisagreementEdgeIntegrityTests(unittest.TestCase):
    """Round-2 correction: a SynthesisDisagreement must connect a
    challenge to the EXACT edge it attacks — membership of both ids in
    their respective real object sets is not sufficient."""

    def test_challenge_paired_with_its_actual_target_edge_is_accepted(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output(disagreements=[_disagreement(causal_edge_id="EDGE-1", challenge_id="adv-run-challenge-1")]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", edge_ids=("EDGE-1", "EDGE-2"), evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        adv_result = run_adversarial(bundle, analysis, challenges_output=[_chal(target_edge_id="EDGE-1")], claims=[claim], as_of=utc(2025, 3, 6), run_id="adv-run")

        result = _synthesize(bundle, analysis, claims=[claim], adversarial_assessment=adv_result.assessment, adversarial_challenges=adv_result.challenges)

        self.assertEqual(len(result.synthesis.disagreements), 1)

    def test_challenge_paired_with_a_different_real_edge_is_rejected(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output(disagreements=[_disagreement(causal_edge_id="EDGE-A", challenge_id="adv-run-challenge-1")]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", edge_ids=("EDGE-A", "EDGE-B"), evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        # The challenge genuinely targets EDGE-B, not EDGE-A -- both ids
        # are real, but this specific pairing is not.
        adv_result = run_adversarial(bundle, analysis, challenges_output=[_chal(target_edge_id="EDGE-B")], claims=[claim], as_of=utc(2025, 3, 6), run_id="adv-run")

        result = _synthesize(bundle, analysis, claims=[claim], adversarial_assessment=adv_result.assessment, adversarial_challenges=adv_result.challenges)

        self.assertEqual(result.synthesis.disagreements, ())
        self.assertEqual(result.rejected_items[0].reason, SynthesisRejectionReason.CHALLENGE_EDGE_MISMATCH)

    def test_two_valid_edges_cannot_be_arbitrarily_paired_with_one_challenge(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output(disagreements=[
            _disagreement(causal_edge_id="EDGE-A", challenge_id="adv-run-challenge-1"),
            _disagreement(causal_edge_id="EDGE-B", challenge_id="adv-run-challenge-1"),
        ]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", edge_ids=("EDGE-A", "EDGE-B"), evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        adv_result = run_adversarial(bundle, analysis, challenges_output=[_chal(target_edge_id="EDGE-A")], claims=[claim], as_of=utc(2025, 3, 6), run_id="adv-run")

        result = _synthesize(bundle, analysis, claims=[claim], adversarial_assessment=adv_result.assessment, adversarial_challenges=adv_result.challenges)

        # Only the disagreement matching the challenge's real target edge survives.
        self.assertEqual(len(result.synthesis.disagreements), 1)
        self.assertEqual(result.synthesis.disagreements[0].causal_edge_id, "EDGE-A")
        self.assertEqual(len(result.rejected_items), 1)
        self.assertEqual(result.rejected_items[0].reason, SynthesisRejectionReason.CHALLENGE_EDGE_MISMATCH)

    def test_direct_repository_insertion_of_a_malformed_disagreement_fails(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", edge_ids=("EDGE-A", "EDGE-B"), evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        adv_result = run_adversarial(bundle, analysis, challenges_output=[_chal(target_edge_id="EDGE-A")], claims=[claim], as_of=utc(2025, 3, 6), run_id="adv-run")

        from investment_engine.research import SynthesisDisagreement

        malformed = _direct_synthesis(
            causal_analysis_id="ANALYSIS-1",
            adversarial_assessment_id=adv_result.assessment.assessment_id, adversarial_status=ComponentStatus.ASSESSED,
            disagreements=(SynthesisDisagreement(
                disagreement_id="bad-1", description="Mismatched pairing.",
                causal_edge_id="EDGE-B", challenge_id=adv_result.challenges[0].challenge_id,
            ),),
        )

        with self.assertRaises(ValueError):
            bundle["syntheses"].add(malformed)

    def test_original_causal_analysis_and_challenge_remain_unchanged(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output(disagreements=[_disagreement(causal_edge_id="EDGE-A", challenge_id="adv-run-challenge-1")]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", edge_ids=("EDGE-A", "EDGE-B"), evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        adv_result = run_adversarial(bundle, analysis, challenges_output=[_chal(target_edge_id="EDGE-A")], claims=[claim], as_of=utc(2025, 3, 6), run_id="adv-run")
        challenge_before = adv_result.challenges[0]

        _synthesize(bundle, analysis, claims=[claim], adversarial_assessment=adv_result.assessment, adversarial_challenges=adv_result.challenges)

        self.assertIs(bundle["analyses"].get("ANALYSIS-1"), analysis)
        challenge_after = bundle["challenges"].get(challenge_before.challenge_id)
        self.assertEqual(challenge_before.target_edge_id, challenge_after.target_edge_id)
        self.assertIs(challenge_before, challenge_after)


class ComponentStatusDerivationTests(unittest.TestCase):
    """Round-2 correction: ComponentStatus must be re-derivable from the
    real referenced records, both at direct construction (for the three
    singleton components) and at repository storage time (for the two
    zero-to-many components, where the correct ASSESSED vs.
    ASSESSED_NO_FINDINGS value depends on the real child count)."""

    def test_causal_status_cannot_be_not_assessed(self) -> None:
        with self.assertRaises(ValueError):
            _direct_synthesis(causal_status=ComponentStatus.NOT_ASSESSED)

    def test_expectations_id_with_not_assessed_status_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _direct_synthesis(expectations_interpretation_id="INTERP-1", expectations_status=ComponentStatus.NOT_ASSESSED)

    def test_expectations_id_with_assessed_no_findings_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _direct_synthesis(expectations_interpretation_id="INTERP-1", expectations_status=ComponentStatus.ASSESSED_NO_FINDINGS)

    def test_survival_id_with_not_assessed_status_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _direct_synthesis(survival_assessment_id="SURV-1", survival_component_status=ComponentStatus.NOT_ASSESSED)

    def test_survival_id_with_assessed_no_findings_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _direct_synthesis(survival_assessment_id="SURV-1", survival_component_status=ComponentStatus.ASSESSED_NO_FINDINGS)

    def test_validation_envelope_with_zero_relationships_claiming_assessed_is_rejected_at_storage(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        validation_assessment = make_external_validation_assessment(bundle, "VAL-1", relationship_ids=(), as_of_time=utc(2025, 3, 2))

        malformed = _direct_synthesis(
            causal_analysis_id="ANALYSIS-1",
            external_validation_assessment_id="VAL-1", external_validation_status=ComponentStatus.ASSESSED,
        )

        with self.assertRaises(ValueError):
            bundle["syntheses"].add(malformed)

    def test_validation_envelope_with_relationships_claiming_assessed_no_findings_is_rejected_at_storage(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        relationship = add_validator_relationship(bundle, "REL-1", "CLAIM-1", publicly_available_at=utc(2025, 3, 1))
        validation_assessment = make_external_validation_assessment(bundle, "VAL-1", relationship_ids=("REL-1",), as_of_time=utc(2025, 3, 2))

        malformed = _direct_synthesis(
            causal_analysis_id="ANALYSIS-1",
            external_validation_assessment_id="VAL-1", external_validation_status=ComponentStatus.ASSESSED_NO_FINDINGS,
        )

        with self.assertRaises(ValueError):
            bundle["syntheses"].add(malformed)

    def test_adversarial_zero_challenge_envelope_claiming_assessed_is_rejected_at_storage(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        adv_result = run_adversarial(bundle, analysis, challenges_output=[], claims=[claim], as_of=utc(2025, 3, 6), run_id="adv-run")

        malformed = _direct_synthesis(
            causal_analysis_id="ANALYSIS-1",
            adversarial_assessment_id=adv_result.assessment.assessment_id, adversarial_status=ComponentStatus.ASSESSED,
        )

        with self.assertRaises(ValueError):
            bundle["syntheses"].add(malformed)

    def test_adversarial_non_empty_envelope_claiming_assessed_no_findings_is_rejected_at_storage(self) -> None:
        bundle = new_synthesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        adv_result = run_adversarial(bundle, analysis, challenges_output=[_chal()], claims=[claim], as_of=utc(2025, 3, 6), run_id="adv-run")

        malformed = _direct_synthesis(
            causal_analysis_id="ANALYSIS-1",
            adversarial_assessment_id=adv_result.assessment.assessment_id, adversarial_status=ComponentStatus.ASSESSED_NO_FINDINGS,
        )

        with self.assertRaises(ValueError):
            bundle["syntheses"].add(malformed)


if __name__ == "__main__":
    unittest.main()
