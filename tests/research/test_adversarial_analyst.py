"""Phase 5, sixth coherent slice: the Adversarial Analyst, per
docs/ENGINE_SPEC.md §33.4.

Critical distinction under test throughout: this role attacks a SPECIFIC
`CausalEdge` from an already-stored `CausalAnalysis` — never a generic
company-level bear case. It never mutates the original analysis; it
produces a separate, additional `AdversarialChallenge` object that a
later Research Synthesizer will see alongside the original edge.
"""

from __future__ import annotations

import dataclasses
import unittest

from investment_engine.point_in_time.evidence_lineage import ClaimDirectness, EvidenceLineageRecord
from investment_engine.research import (
    AdversarialAnalysisValidationError,
    AdversarialChallenge,
    AdversarialRejectionReason,
    ChallengeEvidenceStatus,
    ChallengeType,
    SurvivalStatus,
)
from tests.research.adversarial_fixtures import (
    add_fact_claim,
    add_validator_relationship,
    make_causal_analysis,
    make_expectations_interpretation,
    make_survival_assessment,
    new_adversarial_bundle,
    solve_gap,
    utc,
)

_MODEL_KWARGS = dict(model_name="test-llm", model_version="v1", prompt_version="p1")


def _output(challenges=None, unknowns=None):
    return {"challenges": challenges or [], "unknowns": unknowns or []}


def _chal(**overrides):
    base = {
        "target_edge_id": "EDGE-1",
        "challenge_type": ChallengeType.ALTERNATIVE_CAUSE.value,
        "challenge_text": "Orders growth may reflect pull-forward ahead of an announced price increase, not durable demand.",
        "challenged_assumption": "The orders increase represents durable demand.",
        "alternative_explanation": "Customers pulled forward orders ahead of an announced price increase.",
        "evidence_status": ChallengeEvidenceStatus.UNVERIFIED_HYPOTHESIS.value,
    }
    base.update(overrides)
    return base


def _challenge(
    bundle, analysis, *, claims=(), expectations_interpretation=None, validator_relationships=(),
    survival_assessment=None, as_of=None, run_id="run-1", **overrides,
):
    kwargs = dict(
        claims=claims, expectations_interpretation=expectations_interpretation,
        validator_relationships=validator_relationships, survival_assessment=survival_assessment,
        as_of=as_of or utc(2025, 3, 5), detected_at=as_of or utc(2025, 3, 5),
        run_id=run_id, methodology_version="methodology_v2.2",
    )
    kwargs.update(_MODEL_KWARGS)
    kwargs.update(overrides)
    return bundle["adversarial_analyst"].challenge(analysis, **kwargs)


class ExactTargetingTests(unittest.TestCase):
    def test_attack_one_specific_edge(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([_chal(target_edge_id="EDGE-1")]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", edge_ids=("EDGE-1", "EDGE-2"), evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        result = _challenge(bundle, analysis, claims=[claim])

        self.assertEqual(len(result.challenges), 1)
        self.assertEqual(result.challenges[0].target_edge_id, "EDGE-1")

    def test_invented_target_edge_is_rejected(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([_chal(target_edge_id="EDGE-DOES-NOT-EXIST")]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        result = _challenge(bundle, analysis, claims=[claim])

        self.assertEqual(result.challenges, ())
        self.assertEqual(result.rejected_items[0].reason, AdversarialRejectionReason.INVENTED_TARGET_EDGE)

    def test_challenge_to_one_edge_does_not_mutate_another(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([_chal(target_edge_id="EDGE-1")]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", edge_ids=("EDGE-1", "EDGE-2"), evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        edge_2_before = analysis.possible_causes[0].edges[1]

        _challenge(bundle, analysis, claims=[claim])

        edge_2_after = bundle["analyses"].get("ANALYSIS-1").possible_causes[0].edges[1]
        self.assertEqual(edge_2_before.confidence, edge_2_after.confidence)
        self.assertEqual(edge_2_before.evidence_ids, edge_2_after.evidence_ids)

    def test_original_causal_analysis_remains_unchanged(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([_chal(target_edge_id="EDGE-1")]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        _challenge(bundle, analysis, claims=[claim])

        self.assertIs(bundle["analyses"].get("ANALYSIS-1"), analysis)


class AlternativeExplanationTests(unittest.TestCase):
    def test_plausible_alternative_cause_is_preserved(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([_chal(
            challenge_type=ChallengeType.ALTERNATIVE_CAUSE.value,
            alternative_explanation="Customers pulled forward orders ahead of an announced price increase.",
            evidence_status=ChallengeEvidenceStatus.UNVERIFIED_HYPOTHESIS.value,
        )]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        result = _challenge(bundle, analysis, claims=[claim])

        self.assertEqual(result.challenges[0].alternative_explanation, "Customers pulled forward orders ahead of an announced price increase.")
        self.assertEqual(result.challenges[0].evidence_status, ChallengeEvidenceStatus.UNVERIFIED_HYPOTHESIS)

    def test_evidence_backed_alternative_is_distinct_from_unverified_hypothesis(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([
            _chal(evidence_status=ChallengeEvidenceStatus.EVIDENCE_BACKED.value, supporting_evidence_claim_ids=["CLAIM-PRICING"]),
            _chal(evidence_status=ChallengeEvidenceStatus.UNVERIFIED_HYPOTHESIS.value, alternative_explanation="Competitive dynamics could shift."),
        ]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        pricing_claim = add_fact_claim(bundle, "CLAIM-PRICING", "DOC-PRICING", "Company announced a price increase effective next quarter.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        result = _challenge(bundle, analysis, claims=[claim, pricing_claim])

        statuses = {c.evidence_status for c in result.challenges}
        self.assertEqual(statuses, {ChallengeEvidenceStatus.EVIDENCE_BACKED, ChallengeEvidenceStatus.UNVERIFIED_HYPOTHESIS})

    def test_no_forced_preferred_alternative(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([
            _chal(alternative_explanation="Pull-forward ahead of a price increase."),
            _chal(alternative_explanation="Channel stuffing ahead of quarter-end."),
        ]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        result = _challenge(bundle, analysis, claims=[claim])

        self.assertEqual(len(result.challenges), 2)
        field_names = {f.name for f in dataclasses.fields(AdversarialChallenge)}
        self.assertNotIn("is_preferred", field_names)
        self.assertNotIn("rank", field_names)


class EvidenceTests(unittest.TestCase):
    def test_challenge_cites_real_contradictory_evidence(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([_chal(
            evidence_status=ChallengeEvidenceStatus.EVIDENCE_BACKED.value, supporting_evidence_claim_ids=["CLAIM-PRICING"],
        )]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        pricing_claim = add_fact_claim(bundle, "CLAIM-PRICING", "DOC-PRICING", "Company announced a price increase effective next quarter.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        result = _challenge(bundle, analysis, claims=[claim, pricing_claim])

        self.assertEqual(result.challenges[0].supporting_evidence_claim_ids, ("CLAIM-PRICING",))
        self.assertEqual(result.challenges[0].evidence_status, ChallengeEvidenceStatus.EVIDENCE_BACKED)

    def test_invented_claim_id_is_dropped_not_fatal(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([_chal(
            evidence_status=ChallengeEvidenceStatus.EVIDENCE_BACKED.value,
            supporting_evidence_claim_ids=["CLAIM-PRICING", "CLAIM-DOES-NOT-EXIST"],
        )]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        pricing_claim = add_fact_claim(bundle, "CLAIM-PRICING", "DOC-PRICING", "Company announced a price increase effective next quarter.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        result = _challenge(bundle, analysis, claims=[claim, pricing_claim])

        self.assertEqual(result.challenges[0].supporting_evidence_claim_ids, ("CLAIM-PRICING",))
        self.assertTrue(any(r.reason == AdversarialRejectionReason.INVENTED_CLAIM_ID for r in result.rejected_items))

    def test_evidence_favorable_to_original_thesis_can_be_stored_as_counterevidence_to_challenge(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([_chal(
            evidence_status=ChallengeEvidenceStatus.UNVERIFIED_HYPOTHESIS.value,
            contradictory_to_challenge_claim_ids=["CLAIM-NONCANCELLABLE"],
        )]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        noncancellable_claim = add_fact_claim(bundle, "CLAIM-NONCANCELLABLE", "DOC-NC", "The customer contract is non-cancellable with a 3-year delivery schedule.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        result = _challenge(bundle, analysis, claims=[claim, noncancellable_claim])

        self.assertEqual(result.challenges[0].contradictory_to_challenge_claim_ids, ("CLAIM-NONCANCELLABLE",))

    def test_correlated_evidence_is_not_treated_as_multiple_independent_confirmations(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([_chal(
            evidence_status=ChallengeEvidenceStatus.EVIDENCE_BACKED.value,
            supporting_evidence_claim_ids=["CLAIM-A", "CLAIM-B"], confidence=0.4,
        )]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        claim_a = add_fact_claim(bundle, "CLAIM-A", "DOC-A", "Wire report A of one press release.", publicly_available_at=utc(2025, 3, 1))
        claim_b = add_fact_claim(bundle, "CLAIM-B", "DOC-B", "Wire report B of the same press release.", publicly_available_at=utc(2025, 3, 1))
        bundle["lineage"].add(EvidenceLineageRecord(
            document_version_id="DOC-A", is_primary_observation=None, is_derivative_reporting=None,
            claim_directness=ClaimDirectness.UNKNOWN,
            publicly_available_at=utc(2025, 3, 1), ingested_at=utc(2025, 3, 1), recorded_at=utc(2025, 3, 1),
            evidence_independence_group="PRESS-RELEASE-X",
        ))
        bundle["lineage"].add(EvidenceLineageRecord(
            document_version_id="DOC-B", is_primary_observation=None, is_derivative_reporting=None,
            claim_directness=ClaimDirectness.UNKNOWN,
            publicly_available_at=utc(2025, 3, 1), ingested_at=utc(2025, 3, 1), recorded_at=utc(2025, 3, 1),
            evidence_independence_group="PRESS-RELEASE-X",
        ))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        result = _challenge(bundle, analysis, claims=[claim, claim_a, claim_b])

        # No automatic confidence boost from having "two" pieces of
        # evidence that are, per Phase 1 lineage, actually one family.
        self.assertEqual(result.challenges[0].confidence, 0.4)
        field_names = {f.name for f in dataclasses.fields(AdversarialChallenge)}
        self.assertNotIn("corroboration_count", field_names)
        self.assertNotIn("evidence_strength_score", field_names)


class PersistenceTransmissionTests(unittest.TestCase):
    def test_attack_persistence_assumption(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([_chal(
            challenge_type=ChallengeType.PERSISTENCE_CHALLENGE.value,
            challenged_assumption="Demand growth persists beyond the current quarter.",
        )]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        result = _challenge(bundle, analysis, claims=[claim])

        self.assertEqual(result.challenges[0].challenge_type, ChallengeType.PERSISTENCE_CHALLENGE)

    def test_attack_financial_transmission_assumption(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([_chal(
            challenge_type=ChallengeType.TRANSMISSION_CHALLENGE.value,
            challenged_assumption="Persistent demand translates into margin expansion.",
        )]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        result = _challenge(bundle, analysis, claims=[claim])

        self.assertEqual(result.challenges[0].challenge_type, ChallengeType.TRANSMISSION_CHALLENGE)

    def test_validation_evidence_can_weaken_one_challenge_while_poor_economics_strengthens_another(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([
            _chal(
                challenge_type=ChallengeType.EVIDENCE_WEAKNESS.value, challenge_text="Demand may not be real at all.",
                challenged_assumption="Orders reflect genuine end-customer demand.",
                evidence_status=ChallengeEvidenceStatus.UNVERIFIED_HYPOTHESIS.value,
                contradictory_to_challenge_claim_ids=["CLAIM-NONCANCELLABLE"],
                referenced_validator_relationship_ids=["REL-1"],
            ),
            _chal(
                challenge_type=ChallengeType.TRANSMISSION_CHALLENGE.value, challenge_text="Margins will not expand even with real demand.",
                challenged_assumption="Demand persistence translates into margin expansion.",
                evidence_status=ChallengeEvidenceStatus.EVIDENCE_BACKED.value,
                supporting_evidence_claim_ids=["CLAIM-POOR-MARGIN"],
                referenced_validator_relationship_ids=["REL-1"],
            ),
        ]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        noncancellable_claim = add_fact_claim(bundle, "CLAIM-NONCANCELLABLE", "DOC-NC", "The customer contract is non-cancellable with a 3-year delivery schedule.", publicly_available_at=utc(2025, 3, 1))
        poor_margin_claim = add_fact_claim(bundle, "CLAIM-POOR-MARGIN", "DOC-PM", "The contract carries thin, near-breakeven gross margins.", publicly_available_at=utc(2025, 3, 1))
        relationship = add_validator_relationship(bundle, "REL-1", "CLAIM-NONCANCELLABLE", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        result = _challenge(bundle, analysis, claims=[claim, noncancellable_claim, poor_margin_claim], validator_relationships=[relationship])

        demand_challenge = next(c for c in result.challenges if c.challenge_type is ChallengeType.EVIDENCE_WEAKNESS)
        margin_challenge = next(c for c in result.challenges if c.challenge_type is ChallengeType.TRANSMISSION_CHALLENGE)
        self.assertEqual(demand_challenge.contradictory_to_challenge_claim_ids, ("CLAIM-NONCANCELLABLE",))
        self.assertEqual(margin_challenge.supporting_evidence_claim_ids, ("CLAIM-POOR-MARGIN",))
        self.assertIn("REL-1", demand_challenge.referenced_validator_relationship_ids)
        self.assertIn("REL-1", margin_challenge.referenced_validator_relationship_ids)


class SurvivalContextTests(unittest.TestCase):
    def test_short_runway_can_challenge_a_long_realization_path(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([_chal(
            challenge_type=ChallengeType.ASSUMPTION_FAILURE.value,
            challenge_text="The thesis requires 24 months of capex deployment but only 9 months of runway exist.",
            challenged_assumption="The company can fund the full multi-year realization path.",
            referenced_survival_assessment_id="SURV-1",
        )]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        survival_assessment = make_survival_assessment(bundle, "SURV-1", as_of_time=utc(2025, 3, 1), cash_runway_months=9.0, survival_status=SurvivalStatus.WATCH, status_rationale="Short runway relative to plan.")

        result = _challenge(bundle, analysis, claims=[claim], survival_assessment=survival_assessment)

        self.assertEqual(result.challenges[0].referenced_survival_assessment_id, "SURV-1")

    def test_adversarial_analyst_does_not_recompute_survival(self) -> None:
        field_names = {f.name for f in dataclasses.fields(AdversarialChallenge)}
        self.assertNotIn("cash_runway_months", field_names)
        self.assertNotIn("survival_status", field_names)

    def test_strong_survival_does_not_automatically_invalidate_every_challenge(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([_chal(referenced_survival_assessment_id="SURV-1")]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        survival_assessment = make_survival_assessment(bundle, "SURV-1", as_of_time=utc(2025, 3, 1), survival_status=SurvivalStatus.PASS)

        result = _challenge(bundle, analysis, claims=[claim], survival_assessment=survival_assessment)

        self.assertEqual(len(result.challenges), 1)


class ExpectationsContextTests(unittest.TestCase):
    def test_meaningful_expectations_interpretation_may_be_referenced(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([_chal(referenced_expectations_interpretation_id="INTERP-1")]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        gap = solve_gap(bundle, as_of=utc(2025, 3, 2))
        interpretation = make_expectations_interpretation(bundle, "INTERP-1", gap, as_of_time=utc(2025, 3, 3))

        result = _challenge(bundle, analysis, claims=[claim], expectations_interpretation=interpretation, as_of=utc(2025, 3, 5))

        self.assertEqual(result.challenges[0].referenced_expectations_interpretation_id, "INTERP-1")

    def test_underidentified_context_remains_constrained(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([_chal(referenced_expectations_interpretation_id="INTERP-1")]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        gap = solve_gap(
            bundle, as_of=utc(2025, 3, 2), identifiability_materiality_threshold=0.01,
            sensitivity_perturbations={"fixed_fcf_margin": (0.25,)},
        )
        interpretation = make_expectations_interpretation(bundle, "INTERP-1", gap, as_of_time=utc(2025, 3, 3))
        self.assertFalse(interpretation.treated_as_meaningful_market_expectation)

        result = _challenge(bundle, analysis, claims=[claim], expectations_interpretation=interpretation, as_of=utc(2025, 3, 5))

        self.assertEqual(result.challenges[0].referenced_expectations_interpretation_id, "INTERP-1")

    def test_no_invented_implied_expectation_field_exists(self) -> None:
        field_names = {f.name for f in dataclasses.fields(AdversarialChallenge)}
        for forbidden in ("implied_growth_rate", "implied_expectation", "implied_margin"):
            self.assertNotIn(forbidden, field_names)


class PointInTimeAssociationTests(unittest.TestCase):
    def test_wrong_company_context_is_rejected(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        other_claim = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Unrelated company customer.", publicly_available_at=utc(2025, 3, 1), company_id="COMPANY-2")
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        relationship = add_validator_relationship(bundle, "REL-1", "CLAIM-2", company_id="COMPANY-2", publicly_available_at=utc(2025, 3, 1))

        with self.assertRaises(AdversarialAnalysisValidationError):
            _challenge(bundle, analysis, claims=[claim], validator_relationships=[relationship])

    def test_wrong_security_context_is_rejected_where_known(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", security_id="SEC-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        gap = solve_gap(bundle, as_of=utc(2025, 3, 2), security_id="SEC-2")
        interpretation = make_expectations_interpretation(bundle, "INTERP-1", gap, as_of_time=utc(2025, 3, 3))
        self.assertEqual(interpretation.security_id, "SEC-2")

        with self.assertRaises(AdversarialAnalysisValidationError):
            _challenge(bundle, analysis, claims=[claim], expectations_interpretation=interpretation, as_of=utc(2025, 3, 5))

    def test_future_claim_is_rejected(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        future_claim = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Future evidence.", publicly_available_at=utc(2025, 3, 10))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        with self.assertRaises(AdversarialAnalysisValidationError):
            _challenge(bundle, analysis, claims=[claim, future_claim], as_of=utc(2025, 3, 5))

    def test_later_evidence_does_not_leak_backward(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 10))

        with self.assertRaises(AdversarialAnalysisValidationError):
            _challenge(bundle, analysis, claims=[claim], as_of=utc(2025, 3, 1))


class LLMBoundaryTests(unittest.TestCase):
    def test_malformed_output_is_a_hard_failure(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: ["not", "a", "mapping"])
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        with self.assertRaises(AdversarialAnalysisValidationError):
            _challenge(bundle, analysis, claims=[claim])

    def test_recommendation_shaped_output_is_rejected(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([_chal(challenge_text="This is clearly a BUY regardless of the challenge.")]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        result = _challenge(bundle, analysis, claims=[claim])

        self.assertEqual(result.challenges, ())
        self.assertEqual(result.rejected_items[0].reason, AdversarialRejectionReason.DISALLOWED_FREE_TEXT)

    def test_invalid_challenge_type_or_state_is_rejected(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([_chal(challenge_type="MAYBE_A_CHALLENGE")]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        result = _challenge(bundle, analysis, claims=[claim])

        self.assertEqual(result.challenges, ())
        self.assertEqual(result.rejected_items[0].reason, AdversarialRejectionReason.INVALID_CHALLENGE_TYPE)

    def test_evidence_backed_challenge_with_zero_evidence_is_downgraded_honestly(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([_chal(
            evidence_status=ChallengeEvidenceStatus.EVIDENCE_BACKED.value, supporting_evidence_claim_ids=[],
        )]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        result = _challenge(bundle, analysis, claims=[claim])

        self.assertEqual(result.challenges[0].evidence_status, ChallengeEvidenceStatus.UNVERIFIED_HYPOTHESIS)
        self.assertTrue(any(r.reason == AdversarialRejectionReason.EVIDENCE_BACKED_WITHOUT_EVIDENCE for r in result.rejected_items))

    def test_hypothetical_challenge_cannot_masquerade_as_confirmed_contradiction(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([_chal(
            evidence_status=ChallengeEvidenceStatus.EVIDENCE_BACKED.value, supporting_evidence_claim_ids=["CLAIM-FAKE-1", "CLAIM-FAKE-2"],
        )]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        result = _challenge(bundle, analysis, claims=[claim])

        self.assertEqual(result.challenges[0].evidence_status, ChallengeEvidenceStatus.UNVERIFIED_HYPOTHESIS)
        self.assertEqual(result.challenges[0].supporting_evidence_claim_ids, ())


class ValidatorRelationshipPointInTimeTests(unittest.TestCase):
    def test_a_validator_relationship_published_after_as_of_is_refused(self) -> None:
        # RESEARCH_AS_OF: a relationship that was not yet public at as_of cannot inform a challenge dated as_of. The
        # same relationship published before as_of is accepted, so the refusal comes from its publication time alone.
        def run(published):
            bundle = new_adversarial_bundle(lambda inputs: _output([_chal()]))
            claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
            analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
            relationship = add_validator_relationship(bundle, "REL-1", "CLAIM-1", publicly_available_at=published)
            return _challenge(bundle, analysis, claims=[claim], validator_relationships=[relationship], as_of=utc(2025, 3, 5))

        self.assertEqual(len(run(utc(2025, 3, 1)).challenges), 1)
        with self.assertRaisesRegex(AdversarialAnalysisValidationError, "not publicly available until"):
            run(utc(2025, 3, 6))


class UnknownFieldBoundaryTests(unittest.TestCase):
    """A field the model may not supply is refused, never silently ignored. Each test first runs the same output
    without the extra field, so the refusal is shown to come from that field alone."""

    def _run(self, output):
        bundle = new_adversarial_bundle(lambda inputs: output)
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))
        return _challenge(bundle, analysis, claims=[claim])

    def test_a_top_level_recommendation_field_is_a_hard_validation_error(self) -> None:
        self.assertEqual(len(self._run(_output([_chal()])).challenges), 1)
        with self.assertRaises(AdversarialAnalysisValidationError):
            self._run({**_output([_chal()]), "recommendation": "SELL"})

    def test_an_unrecognized_field_on_a_challenge_rejects_that_challenge(self) -> None:
        self.assertEqual(len(self._run(_output([_chal()])).challenges), 1)
        result = self._run(_output([_chal(severity="FATAL")]))
        self.assertEqual(result.challenges, ())
        self.assertEqual([r.reason for r in result.rejected_items], [AdversarialRejectionReason.UNKNOWN_FIELD])


class DeterminismTests(unittest.TestCase):
    def test_deterministic_validation_and_storage(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([_chal()]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        result = _challenge(bundle, analysis, claims=[claim], run_id="run-xyz")

        self.assertEqual(result.challenges[0].challenge_id, "run-xyz-challenge-1")
        self.assertIs(bundle["challenges"].get("run-xyz-challenge-1"), result.challenges[0])

    def test_irrelevant_input_ordering_does_not_alter_deterministic_input_hash(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        claim_a = add_fact_claim(bundle, "CLAIM-A", "DOC-A", "Fact A.", publicly_available_at=utc(2025, 3, 1))
        claim_b = add_fact_claim(bundle, "CLAIM-B", "DOC-B", "Fact B.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        first = _challenge(bundle, analysis, claims=[claim, claim_a, claim_b], run_id="run-order-1")
        second = _challenge(bundle, analysis, claims=[claim, claim_b, claim_a], run_id="run-order-2")

        self.assertEqual(first.input_hash, second.input_hash)

    def test_reversed_caller_ordering_produces_the_same_actual_semantic_input_ordering(self) -> None:
        # Round-2 correction: the hash was already order-independent, but
        # AdversarialAnalysisInputs.claims/validator_relationships still
        # carried the caller's raw ordering — two calls could share one
        # input_hash while the LLM actually saw differently-ordered
        # inputs. Both must now be built from the same canonical,
        # claim_id-/relationship_id-sorted sequence.
        captured_orderings = []

        def semantic_fn(inputs):
            captured_orderings.append(
                ([c.claim_id for c in inputs.claims], [r.relationship_id for r in inputs.validator_relationships])
            )
            return _output([])

        bundle = new_adversarial_bundle(semantic_fn)
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        claim_a = add_fact_claim(bundle, "CLAIM-A", "DOC-A", "Fact A.", publicly_available_at=utc(2025, 3, 1))
        claim_b = add_fact_claim(bundle, "CLAIM-B", "DOC-B", "Fact B.", publicly_available_at=utc(2025, 3, 1))
        relationship_a = add_validator_relationship(bundle, "REL-A", "CLAIM-A", publicly_available_at=utc(2025, 3, 1))
        relationship_b = add_validator_relationship(bundle, "REL-B", "CLAIM-B", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        _challenge(bundle, analysis, claims=[claim, claim_b, claim_a], validator_relationships=[relationship_b, relationship_a], run_id="run-order-1")
        _challenge(bundle, analysis, claims=[claim, claim_a, claim_b], validator_relationships=[relationship_a, relationship_b], run_id="run-order-2")

        self.assertEqual(len(captured_orderings), 2)
        self.assertEqual(captured_orderings[0], captured_orderings[1])
        self.assertEqual(captured_orderings[0][0], sorted(captured_orderings[0][0]))
        self.assertEqual(captured_orderings[0][1], sorted(captured_orderings[0][1]))

    def test_materially_different_claim_ids_produce_a_different_hash(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        claim_a = add_fact_claim(bundle, "CLAIM-A", "DOC-A", "Fact A.", publicly_available_at=utc(2025, 3, 1))
        claim_c = add_fact_claim(bundle, "CLAIM-C", "DOC-C", "A materially different fact.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        first = _challenge(bundle, analysis, claims=[claim, claim_a], run_id="run-a")
        second = _challenge(bundle, analysis, claims=[claim, claim_c], run_id="run-b")

        self.assertNotEqual(first.input_hash, second.input_hash)


class PersistedAssessmentEnvelopeTests(unittest.TestCase):
    """Round-2 integration correction: an adversarial run producing zero
    `AdversarialChallenge`s must still leave a durable, queryable trace —
    otherwise "assessed, no valid challenges" is indistinguishable from
    "never run" once the transient `AdversarialAnalysisResult` disappears."""

    def test_zero_challenge_run_persists_an_assessed_no_findings_envelope(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([], unknowns=["No genuine vulnerability was identified in the supplied CausalAnalysis."]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        result = _challenge(bundle, analysis, claims=[claim], run_id="run-empty")

        self.assertEqual(result.challenges, ())
        self.assertEqual(result.assessment.challenge_ids, ())
        self.assertEqual(result.assessment.unknowns, ("No genuine vulnerability was identified in the supplied CausalAnalysis.",))
        stored = bundle["adversarial_assessments"].get("run-empty-adversarial")
        self.assertIsNotNone(stored)
        self.assertEqual(stored.challenge_count, 0)
        self.assertEqual(stored.target_causal_analysis_id, "ANALYSIS-1")

    def test_non_empty_run_envelope_references_challenge_ids_without_duplicating_fields(self) -> None:
        bundle = new_adversarial_bundle(lambda inputs: _output([_chal()]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Orders grew 20% QoQ.", publicly_available_at=utc(2025, 3, 1))
        analysis = make_causal_analysis(bundle, "ANALYSIS-1", evidence_claim_id="CLAIM-1", as_of_time=utc(2025, 3, 1))

        result = _challenge(bundle, analysis, claims=[claim], run_id="run-nonempty")

        self.assertEqual(result.assessment.challenge_ids, (result.challenges[0].challenge_id,))
        field_names = {f.name for f in dataclasses.fields(result.assessment)}
        self.assertNotIn("challenge_text", field_names)
        self.assertNotIn("evidence_status", field_names)


if __name__ == "__main__":
    unittest.main()
