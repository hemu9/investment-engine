"""AlternativeHypothesis + its Analyst, per the "Expectations Map +
Alternative Hypothesis generation" kickoff instruction.

Critical distinction under test throughout: an AlternativeHypothesis is a
company-level, structurally-typed claim that the market's inferred
consensus (an ExpectationsInterpretation, if one exists) could be wrong --
never itself promoted to "consensus" or "fact." It must always be
creatable OPEN; it earns a stronger status only via `with_status()`
carrying real supporting/contradicting evidence, never in place.
"""

from __future__ import annotations

import unittest

from investment_engine.research.alternative_hypothesis import (
    AlternativeHypothesis,
    AlternativeHypothesisStatus,
    InMemoryAlternativeHypothesisRepository,
)
from investment_engine.research.alternative_hypothesis_analyst import (
    AlternativeHypothesisRejectionReason,
    AlternativeHypothesisValidationError,
)
from tests.research.alternative_hypothesis_fixtures import (
    add_fact_claim,
    make_causal_analysis,
    make_expectations_interpretation,
    new_hypothesis_bundle,
    solve_gap_with_dates,
    utc,
)

_MODEL_KWARGS = dict(model_name="test-llm", model_version="v1", prompt_version="p1")


def _hyp(**overrides):
    base = {
        "statement": "Backlog reflects real, binding future revenue, not soft bookings.",
        "mechanism": "Contracts carry cancellation penalties, so backlog converts at a high rate.",
        "challenged_consensus_assumption": "The market assumes backlog quality is low and heavily discounts it.",
        "supporting_evidence_claim_ids": [],
        "contradicting_evidence_claim_ids": [],
        "required_assumptions": ["Cancellation penalties are enforced in practice."],
        "expected_observable_consequences": ["Backlog-to-revenue conversion rate rises next two quarters."],
        "falsifiers": ["A large customer cancels without penalty."],
        "catalysts_and_timing": "Next earnings call backlog disclosure.",
        "valuation_consequence_if_true": "Currently unquantifiable without conversion-rate data.",
        "reflected_in_price": False,
        "confidence": 0.4,
    }
    base.update(overrides)
    return base


def _output(hypotheses=None, unknowns=None):
    return {"hypotheses": hypotheses or [], "unknowns": unknowns or []}


def _generate(bundle, *, claims=(), expectations_interpretation=None, change_context=(), adversarial_challenges=(), as_of=None, run_id="run-1", **overrides):
    kwargs = dict(
        company_id="COMPANY-1", security_id="SEC-1", claims=claims,
        expectations_interpretation=expectations_interpretation, change_context=change_context,
        adversarial_challenges=adversarial_challenges,
        as_of=as_of or utc(2025, 3, 5), detected_at=as_of or utc(2025, 3, 5),
        run_id=run_id, methodology_version="methodology_v2.2",
    )
    kwargs.update(_MODEL_KWARGS)
    kwargs.update(overrides)
    return bundle["hypothesis_analyst"].generate(**kwargs)


class EvidenceVsInferenceSeparationTests(unittest.TestCase):
    """The core distinction the kickoff instruction names first: observed
    evidence (a ResearchClaim) vs. an inferred hypothesis about the
    market's consensus. A hypothesis may cite claims as evidence, but the
    claim itself never becomes the hypothesis and the hypothesis never
    becomes a stored fact."""

    def test_hypothesis_cites_claim_but_claim_is_unaffected(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _output([_hyp(supporting_evidence_claim_ids=["CLAIM-1"])]))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Backlog up sharply with penalty clauses.", publicly_available_at=utc(2025, 1, 1))

        result = _generate(bundle, claims=[claim])

        self.assertEqual(len(result.hypotheses), 1)
        hyp = result.hypotheses[0]
        self.assertEqual(hyp.supporting_evidence_claim_ids, ("CLAIM-1",))
        # The claim itself is untouched -- still FACT category, still its own record.
        self.assertEqual(bundle["claims"].get("CLAIM-1").claim_text, claim.claim_text)
        # The hypothesis is OPEN -- a hypothesis, not a promoted fact.
        self.assertEqual(hyp.status, AlternativeHypothesisStatus.OPEN)

    def test_a_hypothesis_can_never_be_constructed_pre_confirmed(self) -> None:
        with self.assertRaises(ValueError):
            AlternativeHypothesis(
                hypothesis_id="direct-1", run_id="r", methodology_version="methodology_v2.2",
                company_id="COMPANY-1", security_id="SEC-1",
                statement="x", mechanism="y", challenged_consensus_assumption="z",
                expectations_interpretation_id=None,
                supporting_evidence_claim_ids=(), contradicting_evidence_claim_ids=(),
                supporting_adversarial_challenge_ids=(), source_change_candidate_id=None,
                required_assumptions=(), expected_observable_consequences=(), falsifiers=(),
                catalysts_and_timing=None, valuation_consequence_if_true="unquantifiable",
                reflected_in_price=None, status=AlternativeHypothesisStatus.CONFIRMED, confidence=None,
                as_of_time=utc(2025, 1, 1), detected_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1),
            )


class ProvenanceTests(unittest.TestCase):
    def test_invented_claim_ids_are_filtered_but_the_hypothesis_still_survives(self) -> None:
        """Mirrors AdversarialChallenge's own precedent: an invented
        per-field reference is dropped and flagged, but does not sink an
        otherwise-valid hypothesis (unlike a missing REQUIRED field)."""
        bundle = new_hypothesis_bundle(lambda inputs: _output([_hyp(supporting_evidence_claim_ids=["GHOST-CLAIM"])]))
        result = _generate(bundle)

        self.assertEqual(len(result.hypotheses), 1)
        self.assertEqual(result.hypotheses[0].supporting_evidence_claim_ids, ())
        reasons = {r.reason for r in result.rejected_items}
        self.assertIn(AlternativeHypothesisRejectionReason.INVENTED_CLAIM_ID, reasons)

    def test_repository_re_verifies_claim_references_at_storage_time(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _output())
        bad = AlternativeHypothesis(
            hypothesis_id="direct-1", run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1",
            statement="x", mechanism="y", challenged_consensus_assumption="z",
            expectations_interpretation_id=None,
            supporting_evidence_claim_ids=("GHOST-CLAIM",), contradicting_evidence_claim_ids=(),
            supporting_adversarial_challenge_ids=(), source_change_candidate_id=None,
            required_assumptions=(), expected_observable_consequences=(), falsifiers=(),
            catalysts_and_timing=None, valuation_consequence_if_true="unquantifiable",
            reflected_in_price=None, status=AlternativeHypothesisStatus.OPEN, confidence=None,
            as_of_time=utc(2025, 1, 1), detected_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1),
        )
        with self.assertRaises(ValueError):
            bundle["hypotheses"].add(bad)

    def test_change_context_reference_is_carried_through_when_real(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _output([_hyp(source_change_candidate_id="CHG-1")]))
        result = _generate(bundle, change_context=[("CHG-1", "BACKLOG", "Backlog grew 30% QoQ.")])

        self.assertEqual(len(result.hypotheses), 1)
        self.assertEqual(result.hypotheses[0].source_change_candidate_id, "CHG-1")

    def test_invented_change_reference_is_rejected(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _output([_hyp(source_change_candidate_id="GHOST-CHG")]))
        result = _generate(bundle)

        self.assertEqual(len(result.hypotheses), 0)
        reasons = {r.reason for r in result.rejected_items}
        self.assertIn(AlternativeHypothesisRejectionReason.INVENTED_CHANGE_REFERENCE, reasons)


class ContradictingEvidenceAndFalsifierTests(unittest.TestCase):
    def test_contradicting_evidence_is_recorded_separately_from_supporting(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _output([
            _hyp(supporting_evidence_claim_ids=["CLAIM-1"], contradicting_evidence_claim_ids=["CLAIM-2"])
        ]))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Backlog has penalty clauses.", publicly_available_at=utc(2025, 1, 1))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Management waived penalties for a large customer last quarter.", publicly_available_at=utc(2025, 1, 2))

        result = _generate(bundle, claims=[claim1, claim2])

        hyp = result.hypotheses[0]
        self.assertEqual(hyp.supporting_evidence_claim_ids, ("CLAIM-1",))
        self.assertEqual(hyp.contradicting_evidence_claim_ids, ("CLAIM-2",))

    def test_with_status_weakened_requires_contradicting_evidence_or_falsifier(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _output([_hyp(falsifiers=[])]))
        result = _generate(bundle)
        hyp = result.hypotheses[0]

        with self.assertRaises(ValueError):
            hyp.with_status(
                hypothesis_id="hyp-2", status=AlternativeHypothesisStatus.WEAKENED,
                as_of_time=utc(2025, 4, 1), detected_at=utc(2025, 4, 1), ingested_at=utc(2025, 4, 1), recorded_at=utc(2025, 4, 1),
            )

    def test_with_status_weakened_succeeds_with_new_contradicting_claim(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _output([_hyp(falsifiers=[])]))
        claim = add_fact_claim(bundle, "CLAIM-X", "DOC-X", "A large customer cancelled without penalty.", publicly_available_at=utc(2025, 4, 1))
        result = _generate(bundle)
        hyp = result.hypotheses[0]

        weakened = hyp.with_status(
            hypothesis_id="hyp-2", status=AlternativeHypothesisStatus.WEAKENED,
            as_of_time=utc(2025, 4, 2), detected_at=utc(2025, 4, 2), ingested_at=utc(2025, 4, 2), recorded_at=utc(2025, 4, 2),
            additional_contradicting_evidence_claim_ids=("CLAIM-X",),
        )
        bundle["hypotheses"].add(weakened)
        self.assertEqual(weakened.status, AlternativeHypothesisStatus.WEAKENED)
        self.assertEqual(weakened.contradicting_evidence_claim_ids, ("CLAIM-X",))
        # The original OPEN record is untouched -- never mutated in place.
        self.assertEqual(hyp.status, AlternativeHypothesisStatus.OPEN)

    def test_with_status_supported_requires_supporting_evidence(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _output([_hyp(supporting_evidence_claim_ids=[])]))
        result = _generate(bundle)
        hyp = result.hypotheses[0]

        with self.assertRaises(ValueError):
            hyp.with_status(
                hypothesis_id="hyp-2", status=AlternativeHypothesisStatus.SUPPORTED,
                as_of_time=utc(2025, 4, 1), detected_at=utc(2025, 4, 1), ingested_at=utc(2025, 4, 1), recorded_at=utc(2025, 4, 1),
            )

    def test_falsifier_alone_is_sufficient_for_falsified_status(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _output([_hyp(falsifiers=["A large customer cancels without penalty."])]))
        result = _generate(bundle)
        hyp = result.hypotheses[0]

        falsified = hyp.with_status(
            hypothesis_id="hyp-2", status=AlternativeHypothesisStatus.FALSIFIED,
            as_of_time=utc(2025, 4, 1), detected_at=utc(2025, 4, 1), ingested_at=utc(2025, 4, 1), recorded_at=utc(2025, 4, 1),
        )
        self.assertEqual(falsified.status, AlternativeHypothesisStatus.FALSIFIED)


class ExpectationsInterpretationContextTests(unittest.TestCase):
    def test_meaningful_interpretation_is_cited_and_carried_through(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _output([_hyp()]))
        gap = solve_gap_with_dates(
            bundle, fundamentals_effective_at=utc(2024, 12, 31), fundamentals_publicly_available_at=utc(2025, 2, 1),
            price_date=__import__("datetime").date(2025, 3, 1), price_publicly_available_at=utc(2025, 3, 1, 21),
            as_of=utc(2025, 3, 2), model_applicability_assessment=True, model_applicability_rationale="Mature company.",
        )
        interpretation = make_expectations_interpretation(bundle, "interp-1", gap, as_of_time=utc(2025, 3, 3))

        result = _generate(bundle, expectations_interpretation=interpretation, as_of=utc(2025, 3, 5))

        self.assertEqual(result.hypotheses[0].expectations_interpretation_id, "interp-1")

    def test_company_mismatched_interpretation_is_rejected_eagerly(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _output([_hyp()]))
        gap = solve_gap_with_dates(
            bundle, company_id="OTHER-COMPANY", security_id="OTHER-SEC",
            fundamentals_effective_at=utc(2024, 12, 31), fundamentals_publicly_available_at=utc(2025, 2, 1),
            price_date=__import__("datetime").date(2025, 3, 1), price_publicly_available_at=utc(2025, 3, 1, 21),
            as_of=utc(2025, 3, 2),
        )
        interpretation = make_expectations_interpretation(bundle, "interp-mismatch", gap, as_of_time=utc(2025, 3, 3))

        with self.assertRaises(AlternativeHypothesisValidationError):
            _generate(bundle, expectations_interpretation=interpretation, as_of=utc(2025, 3, 5))


class PointInTimeTests(unittest.TestCase):
    def test_future_claim_cannot_leak_backward(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _output([_hyp()]))
        future_claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 6, 1))
        with self.assertRaises(AlternativeHypothesisValidationError):
            _generate(bundle, claims=[future_claim], as_of=utc(2025, 3, 1))

    def test_repository_rejects_a_direct_hypothesis_that_predates_its_own_cited_claim(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 6, 1))
        bad = AlternativeHypothesis(
            hypothesis_id="direct-1", run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1",
            statement="x", mechanism="y", challenged_consensus_assumption="z",
            expectations_interpretation_id=None,
            supporting_evidence_claim_ids=("CLAIM-1",), contradicting_evidence_claim_ids=(),
            supporting_adversarial_challenge_ids=(), source_change_candidate_id=None,
            required_assumptions=(), expected_observable_consequences=(), falsifiers=(),
            catalysts_and_timing=None, valuation_consequence_if_true="unquantifiable",
            reflected_in_price=None, status=AlternativeHypothesisStatus.OPEN, confidence=None,
            as_of_time=utc(2025, 1, 1), detected_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1),
        )
        with self.assertRaises(ValueError):
            bundle["hypotheses"].add(bad)


class ConflictingEvidenceTests(unittest.TestCase):
    """Both supporting AND contradicting evidence may legitimately exist
    at once -- this is the honest, adversarial-requirement shape, not an
    error state."""

    def test_hypothesis_with_both_supporting_and_contradicting_evidence_is_valid(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _output([
            _hyp(supporting_evidence_claim_ids=["CLAIM-1"], contradicting_evidence_claim_ids=["CLAIM-2"], confidence=0.3)
        ]))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Contracts have penalty clauses.", publicly_available_at=utc(2025, 1, 1))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "One penalty was waived last quarter.", publicly_available_at=utc(2025, 1, 2))

        result = _generate(bundle, claims=[claim1, claim2])
        hyp = result.hypotheses[0]
        self.assertTrue(hyp.supporting_evidence_claim_ids)
        self.assertTrue(hyp.contradicting_evidence_claim_ids)
        # Low confidence is a legitimate, honest reflection of conflicting evidence.
        self.assertEqual(hyp.confidence, 0.3)


class LLMBoundaryTests(unittest.TestCase):
    def test_disallowed_recommendation_shaped_text_is_rejected(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _output([_hyp(statement="This makes the stock attractive and a clear buy.")]))
        result = _generate(bundle)
        self.assertEqual(len(result.hypotheses), 0)
        reasons = {r.reason for r in result.rejected_items}
        self.assertIn(AlternativeHypothesisRejectionReason.DISALLOWED_FREE_TEXT, reasons)

    def test_malformed_output_is_a_hard_validation_error(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: "not a dict")
        with self.assertRaises(AlternativeHypothesisValidationError):
            _generate(bundle)

    def test_unknown_top_level_field_is_a_hard_validation_error(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: {**_output(), "recommendation": "BUY"})
        with self.assertRaises(AlternativeHypothesisValidationError):
            _generate(bundle)

    def test_confidence_out_of_range_is_dropped_not_fatal(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _output([_hyp(confidence=1.7)]))
        result = _generate(bundle)
        self.assertEqual(len(result.hypotheses), 1)
        self.assertIsNone(result.hypotheses[0].confidence)
        reasons = {r.reason for r in result.rejected_items}
        self.assertIn(AlternativeHypothesisRejectionReason.CONFIDENCE_OUT_OF_RANGE, reasons)

    def test_missing_required_field_is_dropped_not_fatal(self) -> None:
        bad_hyp = _hyp()
        del bad_hyp["mechanism"]
        bundle = new_hypothesis_bundle(lambda inputs: _output([bad_hyp]))
        result = _generate(bundle)
        self.assertEqual(len(result.hypotheses), 0)
        reasons = {r.reason for r in result.rejected_items}
        self.assertIn(AlternativeHypothesisRejectionReason.MISSING_REQUIRED_FIELD, reasons)

    def test_unquantifiable_valuation_consequence_is_a_legitimate_answer(self) -> None:
        """Avoid false precision: 'currently unquantifiable' text must not
        itself be flagged as disallowed or invalid."""
        bundle = new_hypothesis_bundle(lambda inputs: _output([_hyp(valuation_consequence_if_true="Currently unquantifiable given insufficient disclosure.")]))
        result = _generate(bundle)
        self.assertEqual(len(result.hypotheses), 1)


class UnknownFieldBoundaryTests(unittest.TestCase):
    def test_a_model_cannot_set_its_own_hypothesis_status(self) -> None:
        # `status` is assigned by the system (always OPEN on creation), never accepted from the model. A model that
        # supplies it has the whole hypothesis refused, rather than the field silently dropped. The same output
        # without the field is accepted, so the refusal comes from that field alone.
        accepted = _generate(new_hypothesis_bundle(lambda inputs: _output([_hyp()])))
        self.assertEqual([h.status for h in accepted.hypotheses], [AlternativeHypothesisStatus.OPEN])

        refused = _generate(new_hypothesis_bundle(lambda inputs: _output([_hyp(status="CONFIRMED")])))
        self.assertEqual(refused.hypotheses, ())
        self.assertEqual([r.reason for r in refused.rejected_items], [AlternativeHypothesisRejectionReason.UNKNOWN_FIELD])


class SerializationPersistenceTests(unittest.TestCase):
    def test_hypothesis_can_be_retrieved_after_storage_with_identical_fields(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _output([_hyp()]))
        result = _generate(bundle)
        stored = bundle["hypotheses"].get(result.hypotheses[0].hypothesis_id)
        self.assertEqual(stored, result.hypotheses[0])

    def test_for_company_returns_all_stored_hypotheses(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _output([_hyp(), _hyp(statement="A second, distinct alternative view.")]))
        result = _generate(bundle)
        self.assertEqual(len(result.hypotheses), 2)
        self.assertEqual(len(bundle["hypotheses"].for_company("COMPANY-1")), 2)

    def test_duplicate_hypothesis_id_is_rejected(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _output([_hyp()]))
        result = _generate(bundle)
        hyp = result.hypotheses[0]  # already stored by generate() itself
        with self.assertRaises(ValueError):
            bundle["hypotheses"].add(hyp)


class DeterminismTests(unittest.TestCase):
    def test_deterministic_id_generation_across_independent_runs(self) -> None:
        bundle1 = new_hypothesis_bundle(lambda inputs: _output([_hyp()]))
        bundle2 = new_hypothesis_bundle(lambda inputs: _output([_hyp()]))
        result1 = _generate(bundle1, run_id="run-Z")
        result2 = _generate(bundle2, run_id="run-Z")
        self.assertEqual(result1.hypotheses[0].hypothesis_id, result2.hypotheses[0].hypothesis_id)


class AdversarialChallengeLinkageTests(unittest.TestCase):
    """Round-2 hardening: an AlternativeHypothesis must be able to cite a
    real, prior AdversarialChallenge as supporting context -- this was
    previously schema-complete (`supporting_adversarial_challenge_ids` on
    `AlternativeHypothesis` itself) but unreachable from the Analyst,
    which always hardcoded it to `()`."""

    def _real_challenge(self, bundle):
        claim = add_fact_claim(bundle, "CLAIM-EDGE", "DOC-EDGE", "New contract signed.", publicly_available_at=utc(2025, 1, 1))
        analysis = make_causal_analysis(bundle, "analysis-1", evidence_claim_id="CLAIM-EDGE", as_of_time=utc(2025, 1, 2))
        bundle["adversarial_analyst"]._semantic_fn = lambda inputs: {"challenges": [{
            "target_edge_id": "EDGE-1", "challenge_type": "ALTERNATIVE_CAUSE",
            "challenge_text": "The orders increase may reflect pull-forward, not durable demand.",
            "challenged_assumption": "The orders increase represents durable demand.",
            "alternative_explanation": "Customers pulled forward orders ahead of an announced price increase.",
            "evidence_status": "UNVERIFIED_HYPOTHESIS",
        }], "unknowns": []}
        result = bundle["adversarial_analyst"].challenge(
            analysis, claims=[claim], as_of=utc(2025, 1, 3), detected_at=utc(2025, 1, 3),
            run_id="chal-run", methodology_version="methodology_v2.2", **_MODEL_KWARGS,
        )
        return claim, result.challenges[0]

    def test_hypothesis_can_cite_a_real_adversarial_challenge(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _output())
        claim, challenge = self._real_challenge(bundle)

        bundle["hypothesis_analyst"]._semantic_fn = lambda inputs: _output([
            _hyp(supporting_adversarial_challenge_ids=[challenge.challenge_id])
        ])
        result = _generate(bundle, claims=[claim], adversarial_challenges=[challenge], as_of=utc(2025, 1, 4))

        self.assertEqual(len(result.hypotheses), 1)
        self.assertEqual(result.hypotheses[0].supporting_adversarial_challenge_ids, (challenge.challenge_id,))

    def test_invented_challenge_id_is_filtered_but_hypothesis_survives(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _output([
            _hyp(supporting_adversarial_challenge_ids=["GHOST-CHALLENGE"])
        ]))
        result = _generate(bundle)

        self.assertEqual(len(result.hypotheses), 1)
        self.assertEqual(result.hypotheses[0].supporting_adversarial_challenge_ids, ())
        reasons = {r.reason for r in result.rejected_items}
        self.assertIn(AlternativeHypothesisRejectionReason.INVENTED_CHALLENGE_ID, reasons)

    def test_company_mismatched_challenge_is_rejected_eagerly(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _output())
        claim = add_fact_claim(bundle, "CLAIM-EDGE-2", "DOC-EDGE-2", "New contract signed.", publicly_available_at=utc(2025, 1, 1), company_id="OTHER-COMPANY", security_id="OTHER-SEC")
        analysis = make_causal_analysis(bundle, "analysis-2", company_id="OTHER-COMPANY", security_id="OTHER-SEC", evidence_claim_id="CLAIM-EDGE-2", as_of_time=utc(2025, 1, 2))
        bundle["adversarial_analyst"]._semantic_fn = lambda inputs: {"challenges": [{
            "target_edge_id": "EDGE-1", "challenge_type": "ALTERNATIVE_CAUSE",
            "challenge_text": "The orders increase may reflect pull-forward, not durable demand.",
            "challenged_assumption": "The orders increase represents durable demand.",
            "alternative_explanation": "Customers pulled forward orders.",
            "evidence_status": "UNVERIFIED_HYPOTHESIS",
        }], "unknowns": []}
        result = bundle["adversarial_analyst"].challenge(
            analysis, claims=[claim], as_of=utc(2025, 1, 3), detected_at=utc(2025, 1, 3),
            run_id="chal-run-2", methodology_version="methodology_v2.2", **_MODEL_KWARGS,
        )
        challenge = result.challenges[0]

        with self.assertRaises(AlternativeHypothesisValidationError):
            _generate(bundle, adversarial_challenges=[challenge], as_of=utc(2025, 1, 4))


if __name__ == "__main__":
    unittest.main()
