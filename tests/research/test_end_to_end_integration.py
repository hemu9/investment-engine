"""End-to-end integration test spanning the full Phase 5 chain named in
the Round-2 hardening instruction:

    ChangeCandidate -> CausalAnalysis -> ExpectationsInterpretation
    -> AdversarialChallenge -> ResearchSynthesis -> AlternativeHypothesis
    -> ExpectationsMap

Every link is a real, already-validated repository object -- nothing here
is a mock or a hand-built stand-in bypassing repository validation. The
scenario: a company reports a large new contract (a real `ChangeCandidate`
in the ORDERS family). Causal analysis links it to revenue growth via a
real `CausalEdge`. A real, solved `ExpectationsGap` is interpreted against
that causal context. An adversarial challenge questions whether the
contract represents durable demand or pull-forward ahead of a price
increase. A research synthesis assembles the state, preserving the
disagreement rather than resolving it. An `AlternativeHypothesis` cites
both the corroborating causal edge AND the adversarial challenge, with
distinct supporting vs. contradicting evidence. Finally, an
`ExpectationsMap` ties it all together with fully verified ReverseDCF
freshness metadata.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.expectations.enums import GapStatus
from investment_engine.research.alternative_hypothesis import AlternativeHypothesisStatus
from investment_engine.research.expectations_map import ExpectationsMap, describe_reverse_dcf_status
from tests.research.alternative_hypothesis_fixtures import (
    add_fact_claim,
    make_expectations_interpretation,
    new_hypothesis_bundle,
    solve_gap_with_dates,
    utc,
)
from tests.research.causal_fixtures import make_change_candidate

_MODEL_KWARGS = dict(model_name="test-llm", model_version="v1", prompt_version="p1")


class FullChainIntegrationTests(unittest.TestCase):
    def test_change_candidate_through_expectations_map(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: {"hypotheses": [], "unknowns": []})

        # 1. ChangeCandidate -- a real Phase 2 object, added to its own repository.
        candidate = make_change_candidate(
            "CHG-CONTRACT-1", company_id="COMPANY-1", security_id="SEC-1",
            evaluation_as_of=utc(2025, 1, 5), change_summary="Signed a new multi-year enterprise contract.",
        )
        bundle["change_candidates"].add(candidate)

        # Supporting evidence claim for the causal edge.
        claim_contract = add_fact_claim(
            bundle, "CLAIM-CONTRACT", "DOC-CONTRACT",
            "The company signed a three-year enterprise contract with defined minimum committed volumes and an early-termination penalty.",
            publicly_available_at=utc(2025, 1, 5),
        )

        # 2. CausalAnalysis -- a real CausalEdge linking the change to revenue growth.
        def causal_fn(inputs):
            return {
                "observed_change": None,  # ignored: a real ChangeCandidate was supplied
                "possible_causes": [{
                    "cause_id": "cause-contract", "description": "New enterprise contract converts to recognized revenue.",
                    "edges": [{
                        "from_node": "NEW_CONTRACT", "to_node": "REVENUE_GROWTH", "relationship": "converts to revenue over the contract term",
                        "evidence_ids": ["CLAIM-CONTRACT"], "contradictory_evidence_ids": [], "confidence": 0.7,
                        "falsification_condition": "The contract is cancelled or the customer invokes an escape clause.",
                    }],
                }],
                "preferred_cause_id": "cause-contract", "preferred_explanation_rationale": "Direct, documented contractual evidence.",
                "persistence": None, "financial_consequences": None, "unknowns": [],
            }

        bundle["analyst"]._semantic_fn = causal_fn
        causal_result = bundle["analyst"].analyze(
            company_id="COMPANY-1", security_id="SEC-1", change_candidate=candidate, claims=[claim_contract],
            event_repricing=None, as_of=utc(2025, 1, 6), detected_at=utc(2025, 1, 6),
            run_id="e2e-causal", methodology_version="methodology_v2.2", **_MODEL_KWARGS,
        )
        analysis = causal_result.analysis
        edge_id = analysis.possible_causes[0].edges[0].edge_id
        self.assertEqual(analysis.observed_change.change_candidate_id, "CHG-CONTRACT-1")

        # 3. ExpectationsInterpretation -- a real, solved ExpectationsGap, interpreted with causal context.
        gap = solve_gap_with_dates(
            bundle, fundamentals_effective_at=utc(2024, 12, 31), fundamentals_publicly_available_at=utc(2025, 2, 1),
            price_date=dt.date(2025, 3, 1), price_publicly_available_at=utc(2025, 3, 1, 21), as_of=utc(2025, 3, 2),
            model_applicability_assessment=True, model_applicability_rationale="Mature, profitable company.",
        )
        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        interpretation = make_expectations_interpretation(
            bundle, "e2e-interp", gap, as_of_time=utc(2025, 3, 3),
            interpretation_text="Conditional on the fixed assumptions, the current price implies roughly this growth rate; the new contract is not yet reflected in trailing fundamentals.",
            causal_analysis_id=analysis.analysis_id, supporting_causal_edge_ids=(edge_id,),
            business_evidence_claim_ids=("CLAIM-CONTRACT",),
        )
        self.assertTrue(interpretation.treated_as_meaningful_market_expectation)

        # 4. AdversarialChallenge -- attacks the SPECIFIC edge: is this durable demand or pull-forward?
        def adversarial_fn(inputs):
            return {"challenges": [{
                "target_edge_id": edge_id, "challenge_type": "ALTERNATIVE_CAUSE",
                "challenge_text": "The contract could reflect the customer locking in pricing ahead of an announced increase, not incremental durable demand.",
                "challenged_assumption": "The new contract represents incremental, durable demand rather than pulled-forward commitment.",
                "alternative_explanation": "Customers with advance knowledge of a price increase have an incentive to lock in multi-year volumes early.",
                "evidence_status": "UNVERIFIED_HYPOTHESIS",
                "supporting_evidence_claim_ids": [],
                "referenced_expectations_interpretation_id": "e2e-interp",
            }], "unknowns": []}

        bundle["adversarial_analyst"]._semantic_fn = adversarial_fn
        adversarial_result = bundle["adversarial_analyst"].challenge(
            analysis, claims=[claim_contract], expectations_interpretation=interpretation,
            as_of=utc(2025, 3, 4), detected_at=utc(2025, 3, 4), run_id="e2e-adversarial",
            methodology_version="methodology_v2.2", **_MODEL_KWARGS,
        )
        challenge = adversarial_result.challenges[0]
        self.assertEqual(challenge.target_edge_id, edge_id)
        self.assertEqual(challenge.referenced_expectations_interpretation_id, "e2e-interp")

        # 5. ResearchSynthesis -- assembles the state, preserving the disagreement rather than resolving it.
        def synthesis_fn(inputs):
            return {
                "findings": [{
                    "finding_text": "A newly signed multi-year enterprise contract provides documented, evidence-backed support for the causal link to revenue growth.",
                    "supporting_claim_ids": ["CLAIM-CONTRACT"], "supporting_causal_edge_ids": [edge_id],
                    "supporting_validator_relationship_ids": [], "supporting_challenge_ids": [],
                }],
                "disagreements": [{
                    "description": "Whether the contract represents durable incremental demand or price-increase-driven pull-forward is unresolved.",
                    "causal_edge_id": edge_id, "challenge_id": challenge.challenge_id,
                }],
                "unknowns": ["Whether the customer had advance knowledge of a price increase is not disclosed."],
                "resolution_conditions": ["Contract renewal behavior at the next term boundary would help distinguish the two explanations."],
                "contradicting_evidence_claim_ids": [], "synthesis_narrative": None,
            }

        bundle["synthesizer"]._semantic_fn = synthesis_fn
        synthesis_result = bundle["synthesizer"].synthesize(
            analysis, claims=[claim_contract], expectations_interpretation=interpretation,
            adversarial_assessment=adversarial_result.assessment, adversarial_challenges=[challenge],
            as_of=utc(2025, 3, 5), detected_at=utc(2025, 3, 5),
            run_id="e2e-synthesis", methodology_version="methodology_v2.2", **_MODEL_KWARGS,
        )
        synthesis = synthesis_result.synthesis
        self.assertEqual(len(synthesis.disagreements), 1)
        self.assertEqual(synthesis.disagreements[0].challenge_id, challenge.challenge_id)

        # 6. AlternativeHypothesis -- cites BOTH the causal edge's evidence (support) and the
        # adversarial challenge (as context), with supporting/contradicting evidence kept distinct.
        claim_renewal_risk = add_fact_claim(
            bundle, "CLAIM-RENEWAL-RISK", "DOC-RENEWAL-RISK",
            "The contract includes an early-termination clause exercisable by the customer with 90 days notice.",
            publicly_available_at=utc(2025, 3, 1),
        )

        def hyp_fn(inputs):
            self.assertEqual(len(inputs.adversarial_challenges), 1)
            return {"hypotheses": [{
                "statement": "The new contract represents durable, incremental demand rather than price-increase-driven pull-forward.",
                "mechanism": "The contract carries multi-year minimum committed volumes and an early-termination penalty, which raises the customer's cost of pure opportunistic pull-forward relative to a real, sustained purchasing commitment.",
                "challenged_consensus_assumption": "The market has not yet priced in the new contract's revenue at all, per the fresh ExpectationsInterpretation.",
                "supporting_evidence_claim_ids": ["CLAIM-CONTRACT"],
                "contradicting_evidence_claim_ids": ["CLAIM-RENEWAL-RISK"],
                "supporting_adversarial_challenge_ids": [challenge.challenge_id],
                "required_assumptions": ["The termination penalty is large enough to meaningfully deter opportunistic cancellation."],
                "expected_observable_consequences": ["Recognized revenue from this customer should grow in line with the contracted minimums over the next several quarters."],
                "falsifiers": ["The customer exercises the 90-day termination clause before the contract term matures."],
                "valuation_consequence_if_true": "Currently unquantifiable without the contract's disclosed dollar value.",
                "reflected_in_price": False,
            }], "unknowns": []}

        bundle["hypothesis_analyst"]._semantic_fn = hyp_fn
        hyp_result = bundle["hypothesis_analyst"].generate(
            company_id="COMPANY-1", security_id="SEC-1", claims=[claim_contract, claim_renewal_risk],
            expectations_interpretation=interpretation, adversarial_challenges=[challenge],
            as_of=utc(2025, 3, 6), detected_at=utc(2025, 3, 6), run_id="e2e-hyp",
            methodology_version="methodology_v2.2", **_MODEL_KWARGS,
        )
        self.assertEqual(len(hyp_result.hypotheses), 1)
        hyp = hyp_result.hypotheses[0]

        # Provenance survives end-to-end: the hypothesis's supporting
        # evidence traces back to the SAME claim the causal edge cited.
        self.assertEqual(hyp.supporting_evidence_claim_ids, ("CLAIM-CONTRACT",))
        # Supporting and contradicting evidence remain distinct, never merged.
        self.assertEqual(hyp.contradicting_evidence_claim_ids, ("CLAIM-RENEWAL-RISK",))
        self.assertNotEqual(set(hyp.supporting_evidence_claim_ids), set(hyp.contradicting_evidence_claim_ids))
        # The AdversarialChallenge is genuinely linked, not merely referenced in prose.
        self.assertEqual(hyp.supporting_adversarial_challenge_ids, (challenge.challenge_id,))
        self.assertEqual(hyp.expectations_interpretation_id, "e2e-interp")
        # Never promoted to a resolved fact -- created OPEN, exactly like every other hypothesis.
        self.assertEqual(hyp.status, AlternativeHypothesisStatus.OPEN)

        # 7. ExpectationsMap -- the final aggregator, referencing every prior role by id,
        # with ReverseDCF freshness metadata independently re-verified.
        expectations_map = ExpectationsMap(
            map_id="e2e-map", run_id="e2e-map-run", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1",
            expectations_interpretation_id="e2e-interp", research_synthesis_id=synthesis.synthesis_id,
            alternative_hypothesis_ids=(hyp.hypothesis_id,),
            treated_as_meaningful_market_expectation=interpretation.treated_as_meaningful_market_expectation,
            reverse_dcf_gap_status=gap.gap_status, valuation_date_gap_days=gap.valuation_date_gap_days,
            fundamentals_effective_at=gap.fundamentals_effective_at, unresolved_ambiguities=(),
            as_of_time=utc(2025, 3, 7), detected_at=utc(2025, 3, 7), ingested_at=utc(2025, 3, 7), recorded_at=utc(2025, 3, 7),
        )
        bundle["expectations_maps"].add(expectations_map)

        stored = bundle["expectations_maps"].get("e2e-map")
        self.assertEqual(stored.expectations_interpretation_id, "e2e-interp")
        self.assertEqual(stored.research_synthesis_id, synthesis.synthesis_id)
        self.assertEqual(stored.alternative_hypothesis_ids, (hyp.hypothesis_id,))

        # No unsupported consensus statement becomes fact: the map's
        # "meaningful" flag is exactly the real Interpretation's own
        # computed property, never an independently invented judgment.
        self.assertEqual(stored.treated_as_meaningful_market_expectation, interpretation.treated_as_meaningful_market_expectation)

        # ReverseDCF metadata (fresh, in this case) survives as a plain
        # fact, never converted into a fabricated certainty.
        description = describe_reverse_dcf_status(stored)
        self.assertIn("SOLVED", description)
        self.assertIn(f"{gap.valuation_date_gap_days} day", description)
        self.assertNotIn("stale", description.lower())
        self.assertNotIn("fresh", description.lower())

    def test_stale_and_missing_reverse_dcf_metadata_survive_the_full_chain(self) -> None:
        """Same chain shape, but the ExpectationsGap is a large-gap SOLVED
        result -- the staleness-adjacent metadata must reach the final
        ExpectationsMap unconverted into a fake certainty, and a company
        with NO ExpectationsInterpretation at all must still produce a
        valid, honest map."""
        bundle = new_hypothesis_bundle(lambda inputs: {"hypotheses": [], "unknowns": []})

        candidate = make_change_candidate(
            "CHG-CONTRACT-2", company_id="COMPANY-1", security_id="SEC-1",
            evaluation_as_of=utc(2025, 1, 5), change_summary="Backlog grew sharply.",
        )
        bundle["change_candidates"].add(candidate)
        claim = add_fact_claim(bundle, "CLAIM-BACKLOG", "DOC-BACKLOG", "Backlog grew 40% year over year.", publicly_available_at=utc(2025, 1, 5))

        bundle["analyst"]._semantic_fn = lambda inputs: {
            "observed_change": None,
            "possible_causes": [{
                "cause_id": "cause-backlog", "description": "Backlog growth.",
                "edges": [{
                    "from_node": "BACKLOG", "to_node": "REVENUE_GROWTH", "relationship": "converts to revenue",
                    "evidence_ids": ["CLAIM-BACKLOG"], "contradictory_evidence_ids": [], "confidence": 0.5,
                    "falsification_condition": "Backlog cancellations spike.",
                }],
            }],
            "preferred_cause_id": "cause-backlog", "preferred_explanation_rationale": "Documented backlog growth.",
            "persistence": None, "financial_consequences": None, "unknowns": [],
        }
        causal_result = bundle["analyst"].analyze(
            company_id="COMPANY-1", security_id="SEC-1", change_candidate=candidate, claims=[claim],
            event_repricing=None, as_of=utc(2025, 1, 6), detected_at=utc(2025, 1, 6),
            run_id="e2e-stale-causal", methodology_version="methodology_v2.2", **_MODEL_KWARGS,
        )
        analysis = causal_result.analysis

        # A SOLVED, meaningful, but very stale gap -- fundamentals nearly 800 days old.
        stale_gap = solve_gap_with_dates(
            bundle, fundamentals_effective_at=utc(2022, 12, 31), fundamentals_publicly_available_at=utc(2023, 2, 1),
            price_date=dt.date(2025, 3, 1), price_publicly_available_at=utc(2025, 3, 1, 21), as_of=utc(2025, 3, 2),
            model_applicability_assessment=True, model_applicability_rationale="Mature company.",
        )
        self.assertGreater(stale_gap.valuation_date_gap_days, 700)
        stale_interpretation = make_expectations_interpretation(
            bundle, "e2e-stale-interp", stale_gap, as_of_time=utc(2025, 3, 3), causal_analysis_id=analysis.analysis_id,
        )

        hyp_result = bundle["hypothesis_analyst"].generate(
            company_id="COMPANY-1", security_id="SEC-1", claims=[claim], expectations_interpretation=stale_interpretation,
            as_of=utc(2025, 3, 4), detected_at=utc(2025, 3, 4), run_id="e2e-stale-hyp",
            methodology_version="methodology_v2.2", **_MODEL_KWARGS,
        )
        self.assertEqual(hyp_result.hypotheses, ())  # no hypotheses this call -- semantic_fn returns none

        stale_map = ExpectationsMap(
            map_id="e2e-stale-map", run_id="e2e-stale-map-run", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1",
            expectations_interpretation_id="e2e-stale-interp", research_synthesis_id=None, alternative_hypothesis_ids=(),
            treated_as_meaningful_market_expectation=stale_interpretation.treated_as_meaningful_market_expectation,
            reverse_dcf_gap_status=stale_gap.gap_status, valuation_date_gap_days=stale_gap.valuation_date_gap_days,
            fundamentals_effective_at=stale_gap.fundamentals_effective_at, unresolved_ambiguities=(),
            as_of_time=utc(2025, 3, 5), detected_at=utc(2025, 3, 5), ingested_at=utc(2025, 3, 5), recorded_at=utc(2025, 3, 5),
        )
        bundle["expectations_maps"].add(stale_map)

        description = describe_reverse_dcf_status(stale_map)
        self.assertIn(f"{stale_gap.valuation_date_gap_days} day", description)
        self.assertNotIn("stale", description.lower())
        self.assertNotIn("current", description.lower())

        # A second company with NO ExpectationsInterpretation at all --
        # the map must still be constructible and honest about the absence.
        no_dcf_map = ExpectationsMap(
            map_id="e2e-no-dcf-map", run_id="e2e-no-dcf-run", methodology_version="methodology_v2.2",
            company_id="COMPANY-2", security_id=None,
            expectations_interpretation_id=None, research_synthesis_id=None, alternative_hypothesis_ids=(),
            treated_as_meaningful_market_expectation=None, reverse_dcf_gap_status=None,
            valuation_date_gap_days=None, fundamentals_effective_at=None, unresolved_ambiguities=(),
            as_of_time=utc(2025, 3, 5), detected_at=utc(2025, 3, 5), ingested_at=utc(2025, 3, 5), recorded_at=utc(2025, 3, 5),
        )
        bundle["expectations_maps"].add(no_dcf_map)
        self.assertIn("no interpretation available", describe_reverse_dcf_status(no_dcf_map))


if __name__ == "__main__":
    unittest.main()
