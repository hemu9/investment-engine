"""Phase 5, fourth coherent slice: the External Validation Analyst, per
docs/ENGINE_SPEC.md §9.1, §35.2, §81.5, §81.10.

Critical distinction under test throughout: SOURCE independence (Phase
1's evidence_lineage — are these genuinely independent documents, or
derivative reporting of the same underlying disclosure?) is a completely
separate axis from VALIDATOR independence (are these genuinely different
third parties, or one counterparty in several roles?) — neither is ever
inferred from the other.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import unittest

from investment_engine.point_in_time.evidence_lineage import ClaimDirectness
from investment_engine.research import (
    AssessmentLevel,
    RelationshipCurrentStatus,
    ValidationAssessmentValidationError,
    ValidationRejectionReason,
    ValidatorIdentityStatus,
    ValidatorRelationship,
    assess_source_independence,
    assess_validator_independence,
)
from tests.research.validation_fixtures import add_fact_claim, add_lineage_record, new_validation_bundle, utc

_MODEL_KWARGS = dict(model_name="test-llm", model_version="v1", prompt_version="p1")


def _rel(**overrides):
    base = {"relationship_type": "CUSTOMER", "source_ids": ["CLAIM-1"]}
    base.update(overrides)
    return base


def _assess(
    bundle, *, claims, disclosed_validator_identities=None, disclosed_validator_group_keys=None,
    as_of=None, run_id="run-1", **overrides,
):
    kwargs = dict(
        company_id="COMPANY-1", security_id="SEC-1", claims=claims,
        disclosed_validator_identities=disclosed_validator_identities or {},
        disclosed_validator_group_keys=disclosed_validator_group_keys or {},
        as_of=as_of or utc(2025, 3, 3), detected_at=as_of or utc(2025, 3, 3),
        run_id=run_id, methodology_version="methodology_v2.2",
    )
    kwargs.update(_MODEL_KWARGS)
    kwargs.update(overrides)
    return bundle["analyst"].assess(**kwargs)


def _one_claim(bundle, claim_id="CLAIM-1", document_id="DOC-1", publicly_available_at=None):
    return add_fact_claim(
        bundle, claim_id, document_id, "A customer disclosed a multi-year commitment.",
        publicly_available_at=publicly_available_at or utc(2025, 3, 1),
    )


class PrestigeVsEvidenceTests(unittest.TestCase):
    def test_high_economic_exposure_without_justification_is_rejected(self) -> None:
        claim = self._claim = None
        bundle = new_validation_bundle(lambda inputs: {
            "relationships": [_rel(
                validator_id=None, economic_exposure=AssessmentLevel.HIGH.value,
                economic_validation_evidence=None,
            )],
        })
        claim = _one_claim(bundle)
        result = _assess(bundle, claims=[claim], disclosed_validator_identities={})

        self.assertEqual(result.relationships, ())
        self.assertEqual(len(result.rejected_relationships), 1)
        self.assertEqual(result.rejected_relationships[0].reason, ValidationRejectionReason.HIGH_EXPOSURE_WITHOUT_EVIDENCE)

    def test_named_prestigious_validator_with_unassessed_components_is_stored_as_weak_not_upgraded(self) -> None:
        # A famous validator_id alone must never upgrade domain_relevance/
        # diligence_depth/economic_exposure away from their honest UNKNOWN
        # default -- prestige is not evidence.
        bundle = new_validation_bundle(lambda inputs: {
            "relationships": [_rel(validator_id="FAMOUS-FUND")],
        })
        claim = _one_claim(bundle)
        result = _assess(bundle, claims=[claim], disclosed_validator_identities={"FAMOUS-FUND": "A Famous Fund"})

        self.assertEqual(len(result.relationships), 1)
        relationship = result.relationships[0]
        self.assertEqual(relationship.validator_id, "FAMOUS-FUND")
        self.assertEqual(relationship.domain_relevance, AssessmentLevel.UNKNOWN)
        self.assertEqual(relationship.diligence_depth, AssessmentLevel.UNKNOWN)
        self.assertEqual(relationship.economic_exposure, AssessmentLevel.UNKNOWN)
        self.assertEqual(relationship.validator_credibility, AssessmentLevel.UNKNOWN)

    def test_named_famous_validator_without_credibility_evidence_is_unknown(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {
            "relationships": [_rel(validator_id="FAMOUS-FUND")],
        })
        claim = _one_claim(bundle)
        result = _assess(bundle, claims=[claim], disclosed_validator_identities={"FAMOUS-FUND": "A Famous Fund"})

        self.assertEqual(result.relationships[0].validator_credibility, AssessmentLevel.UNKNOWN)

    def test_source_grounded_evidence_can_support_an_assessed_credibility_level(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {
            "relationships": [_rel(validator_id="ACME", validator_credibility=AssessmentLevel.MEDIUM.value)],
        })
        claim = _one_claim(bundle)
        result = _assess(bundle, claims=[claim], disclosed_validator_identities={"ACME": "Acme Corp"})

        self.assertEqual(result.relationships[0].validator_credibility, AssessmentLevel.MEDIUM)


class SourceDependenceTests(unittest.TestCase):
    def test_derivative_reports_of_one_press_release_resolve_to_one_family(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {
            "relationships": [_rel(source_ids=["CLAIM-1"]), _rel(source_ids=["CLAIM-2"])],
        })
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Wire report A of the press release.", publicly_available_at=utc(2025, 3, 1))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Wire report B of the same press release.", publicly_available_at=utc(2025, 3, 1))
        add_lineage_record(bundle, "DOC-1", publicly_available_at=utc(2025, 3, 1), evidence_independence_group="PRESS-RELEASE-X")
        add_lineage_record(bundle, "DOC-2", publicly_available_at=utc(2025, 3, 1), evidence_independence_group="PRESS-RELEASE-X")

        result = _assess(bundle, claims=[claim1, claim2])
        assessment = assess_source_independence(bundle["lineage"], bundle["claims"], result.relationships, utc(2025, 3, 3))

        self.assertEqual(assessment.known_family_count, 1)
        self.assertEqual(assessment.unknown_document_ids, ())

    def test_explicitly_independent_sources_resolve_to_distinct_families(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {
            "relationships": [_rel(source_ids=["CLAIM-1"]), _rel(source_ids=["CLAIM-2"])],
        })
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Independent customer disclosure A.", publicly_available_at=utc(2025, 3, 1))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Independent customer disclosure B.", publicly_available_at=utc(2025, 3, 1))
        add_lineage_record(bundle, "DOC-1", publicly_available_at=utc(2025, 3, 1), evidence_independence_group="FAMILY-A")
        add_lineage_record(bundle, "DOC-2", publicly_available_at=utc(2025, 3, 1), evidence_independence_group="FAMILY-B")

        result = _assess(bundle, claims=[claim1, claim2])
        assessment = assess_source_independence(bundle["lineage"], bundle["claims"], result.relationships, utc(2025, 3, 3))

        self.assertEqual(assessment.known_family_count, 2)

    def test_no_lineage_assertion_resolves_to_unknown_source_independence(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {
            "relationships": [_rel(source_ids=["CLAIM-1"]), _rel(source_ids=["CLAIM-2"])],
        })
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Undocumented lineage A.", publicly_available_at=utc(2025, 3, 1))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Undocumented lineage B.", publicly_available_at=utc(2025, 3, 1))
        # No lineage record added for either document.

        result = _assess(bundle, claims=[claim1, claim2])
        assessment = assess_source_independence(bundle["lineage"], bundle["claims"], result.relationships, utc(2025, 3, 3))

        self.assertEqual(assessment.known_family_count, 0)
        self.assertEqual(len(assessment.unknown_document_ids), 2)


class ValidatorIndependenceTests(unittest.TestCase):
    """Round-2: validator independence must come only from deterministic/
    pre-vetted information. `validator_group_key` is the only field the
    semantic function may populate, and only a key already present in the
    caller-supplied `disclosed_validator_group_keys` mapping is honored —
    an arbitrary LLM-invented group string is rejected outright, never
    silently accepted as either a merge or a proof of distinctness."""

    def test_same_named_validator_across_two_relationships_is_one_family(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {
            "relationships": [
                _rel(validator_id="ACME", relationship_type="CUSTOMER"),
                _rel(validator_id="ACME", relationship_type="INVESTOR"),
            ],
        })
        claim = _one_claim(bundle)
        result = _assess(bundle, claims=[claim], disclosed_validator_identities={"ACME": "Acme Corp"})

        assessment = assess_validator_independence(result.relationships)
        self.assertEqual(assessment.known_family_count, 1)
        self.assertEqual(len(assessment.known_family_groups["ACME"]), 2)

    def test_two_distinct_pre_vetted_validators_remain_distinct(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {
            "relationships": [_rel(validator_id="ACME"), _rel(validator_id="BETA")],
        })
        claim = _one_claim(bundle)
        result = _assess(bundle, claims=[claim], disclosed_validator_identities={"ACME": "Acme Corp", "BETA": "Beta Inc"})

        assessment = assess_validator_independence(result.relationships)
        self.assertEqual(assessment.known_family_count, 2)

    def test_caller_pre_vetted_common_underlying_entity_merges_two_distinct_labels(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {
            "relationships": [
                _rel(validator_id="ACME", validator_group_key="acme-beta-common-entity"),
                _rel(validator_id="BETA", validator_group_key="acme-beta-common-entity"),
            ],
        })
        claim = _one_claim(bundle)
        result = _assess(
            bundle, claims=[claim], disclosed_validator_identities={"ACME": "Acme Corp", "BETA": "Beta Inc"},
            disclosed_validator_group_keys={"acme-beta-common-entity": "COMBINED-UNDERLYING-ENTITY"},
        )

        assessment = assess_validator_independence(result.relationships)
        self.assertEqual(assessment.known_family_count, 1)

    def test_arbitrary_llm_group_string_outside_the_pre_vetted_mapping_is_rejected(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {
            "relationships": [_rel(validator_id="ACME", validator_group_key="made-up-key")],
        })
        claim = _one_claim(bundle)
        result = _assess(
            bundle, claims=[claim], disclosed_validator_identities={"ACME": "Acme Corp"},
            disclosed_validator_group_keys={},
        )

        self.assertEqual(result.relationships, ())
        self.assertEqual(result.rejected_relationships[0].reason, ValidationRejectionReason.INFERRED_VALIDATOR_GROUP)

    def test_two_undisclosed_relationships_cannot_become_independent_via_llm_created_group_ids(self) -> None:
        # The exact failure the review found: previously the LLM could
        # emit two different made-up group strings for two UNDISCLOSED
        # relationships and have them counted as two INDEPENDENT
        # validators, with no actual evidence of distinctness. Now, with
        # no pre-vetted mapping supplied, any validator_group_key is
        # rejected and both relationships fall back to UNKNOWN.
        bundle = new_validation_bundle(lambda inputs: {
            "relationships": [
                _rel(validator_id=None, validator_group_key="A"),
                _rel(validator_id=None, validator_group_key="B"),
            ],
        })
        claim = _one_claim(bundle)
        result = _assess(bundle, claims=[claim], disclosed_validator_identities={}, disclosed_validator_group_keys={})

        self.assertEqual(result.relationships, ())
        self.assertEqual(len(result.rejected_relationships), 2)
        self.assertTrue(all(r.reason == ValidationRejectionReason.INFERRED_VALIDATOR_GROUP for r in result.rejected_relationships))

    def test_undisclosed_validators_are_never_assumed_independent(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {
            "relationships": [_rel(validator_id=None), _rel(validator_id=None)],
        })
        claim = _one_claim(bundle)
        result = _assess(bundle, claims=[claim], disclosed_validator_identities={})

        assessment = assess_validator_independence(result.relationships)
        self.assertEqual(assessment.known_family_count, 0)
        self.assertEqual(len(assessment.unknown_relationship_ids), 2)


class UnnamedCounterpartyTests(unittest.TestCase):
    def test_llm_supplying_an_id_outside_disclosed_identities_is_rejected_as_inferred(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {
            "relationships": [_rel(validator_id="MICROSOFT")],
        })
        claim = _one_claim(bundle)
        result = _assess(bundle, claims=[claim], disclosed_validator_identities={})

        self.assertEqual(result.relationships, ())
        self.assertEqual(result.rejected_relationships[0].reason, ValidationRejectionReason.INFERRED_VALIDATOR_IDENTITY)

    def test_undisclosed_validator_can_still_carry_strong_economic_validation_evidence(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {
            "relationships": [_rel(
                validator_id=None, economic_exposure=AssessmentLevel.HIGH.value,
                economic_validation_evidence="Disclosed non-cancellable take-or-pay commitment of $50M/year for 5 years.",
            )],
        })
        claim = _one_claim(bundle)
        result = _assess(bundle, claims=[claim], disclosed_validator_identities={})

        self.assertEqual(len(result.relationships), 1)
        relationship = result.relationships[0]
        self.assertEqual(relationship.validator_identity_status, ValidatorIdentityStatus.UNDISCLOSED)
        self.assertEqual(relationship.economic_exposure, AssessmentLevel.HIGH)

    def test_undisclosed_validator_has_no_validator_id_stored(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {"relationships": [_rel(validator_id=None)]})
        claim = _one_claim(bundle)
        result = _assess(bundle, claims=[claim], disclosed_validator_identities={})

        relationship = result.relationships[0]
        self.assertIsNone(relationship.validator_id)
        self.assertFalse(relationship.identity_known)

    def test_identity_disclosed_later_is_a_new_relationship_never_a_retroactive_edit(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {"relationships": [_rel(validator_id=inputs.disclosed_validator_identities.get("_select"))]})
        claim = _one_claim(bundle)

        # Run 1: identity not yet disclosed.
        first = _assess(bundle, claims=[claim], disclosed_validator_identities={}, run_id="run-1")
        self.assertEqual(first.relationships[0].validator_identity_status, ValidatorIdentityStatus.UNDISCLOSED)

        # Run 2 (later point in time): identity now disclosed.
        second = _assess(
            bundle, claims=[claim], disclosed_validator_identities={"ACME": "Acme Corp", "_select": "ACME"},
            run_id="run-2", as_of=utc(2025, 3, 10),
        )
        self.assertEqual(second.relationships[0].validator_identity_status, ValidatorIdentityStatus.NAMED)
        self.assertEqual(second.relationships[0].validator_id, "ACME")

        # The first (historical) record is untouched -- no mutation.
        reloaded_first = bundle["relationships"].get(first.relationships[0].relationship_id)
        self.assertEqual(reloaded_first.validator_identity_status, ValidatorIdentityStatus.UNDISCLOSED)


class EconomicsSeparationTests(unittest.TestCase):
    def test_strong_validation_evidence_coexists_with_poor_relationship_economics(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {
            "relationships": [_rel(
                economic_exposure=AssessmentLevel.HIGH.value,
                economic_validation_evidence="Signed non-cancellable take-or-pay contract.",
                pricing_and_margin_economics="Thin/negative gross margin on this contract.",
                capex_or_working_capital_burden="Requires substantial upfront capex to fulfill.",
                customer_concentration="This single customer is over 60% of pipeline revenue.",
            )],
        })
        claim = _one_claim(bundle)
        result = _assess(bundle, claims=[claim])

        relationship = result.relationships[0]
        self.assertEqual(relationship.economic_exposure, AssessmentLevel.HIGH)
        self.assertIn("negative gross margin", relationship.pricing_and_margin_economics)
        self.assertIn("60%", relationship.customer_concentration)

    def test_economics_fields_are_optional_and_default_to_none(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {"relationships": [_rel()]})
        claim = _one_claim(bundle)
        result = _assess(bundle, claims=[claim])

        relationship = result.relationships[0]
        self.assertIsNone(relationship.pricing_and_margin_economics)
        self.assertIsNone(relationship.capex_or_working_capital_burden)
        self.assertIsNone(relationship.exit_or_reversal_evidence)

    def test_no_aggregate_validation_score_field_exists(self) -> None:
        field_names = {f.name for f in dataclasses.fields(ValidatorRelationship)}
        for forbidden in ("validation_score", "score", "attractiveness", "recommendation", "rating_overall"):
            self.assertNotIn(forbidden, field_names)


class EvidenceIntegrityTests(unittest.TestCase):
    def test_relationship_citing_an_invented_claim_id_is_rejected(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {"relationships": [_rel(source_ids=["CLAIM-DOES-NOT-EXIST"])]})
        claim = _one_claim(bundle)
        result = _assess(bundle, claims=[claim])

        self.assertEqual(result.relationships, ())
        self.assertEqual(result.rejected_relationships[0].reason, ValidationRejectionReason.INVENTED_SOURCE_ID)

    def test_relationship_with_no_source_ids_is_rejected(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {"relationships": [_rel(source_ids=[])]})
        claim = _one_claim(bundle)
        result = _assess(bundle, claims=[claim])

        self.assertEqual(result.rejected_relationships[0].reason, ValidationRejectionReason.NO_SOURCE_EVIDENCE)

    def test_claim_not_yet_public_as_of_cutoff_raises_eagerly(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {"relationships": []})
        claim = _one_claim(bundle, publicly_available_at=utc(2025, 3, 10))

        with self.assertRaises(ValidationAssessmentValidationError):
            _assess(bundle, claims=[claim], as_of=utc(2025, 3, 1))

    def test_disallowed_investment_conclusion_shaped_free_text_is_rejected(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {
            "relationships": [_rel(economic_validation_evidence="This is clearly a BUY, highly attractive.", economic_exposure=AssessmentLevel.HIGH.value)],
        })
        claim = _one_claim(bundle)
        result = _assess(bundle, claims=[claim])

        self.assertEqual(result.rejected_relationships[0].reason, ValidationRejectionReason.DISALLOWED_FREE_TEXT)

    def test_unrecognized_top_level_field_raises_structural_error(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {"relationships": [], "investment_conclusion": "BUY"})
        claim = _one_claim(bundle)

        with self.assertRaises(ValidationAssessmentValidationError):
            _assess(bundle, claims=[claim])


class UnknownFieldBoundaryTests(unittest.TestCase):
    def test_a_model_supplied_independence_group_rejects_the_relationship(self) -> None:
        # Validator independence comes only from pre-vetted information; `validator_independence_group` is
        # deliberately not accepted from the model. A relationship carrying it is refused, not silently stripped.
        # The same relationship without the field is accepted, so the refusal comes from that field alone.
        bundle = new_validation_bundle(lambda inputs: {"relationships": [_rel(validator_id="ACME")]})
        accepted = _assess(bundle, claims=[_one_claim(bundle)], disclosed_validator_identities={"ACME": "Acme Corp"})
        self.assertEqual(len(accepted.relationships), 1)

        bundle = new_validation_bundle(lambda inputs: {"relationships": [
            _rel(validator_id="ACME", validator_independence_group="independent-of-everyone")]})
        refused = _assess(bundle, claims=[_one_claim(bundle)], disclosed_validator_identities={"ACME": "Acme Corp"})
        self.assertEqual(refused.relationships, ())
        self.assertEqual([r.reason for r in refused.rejected_relationships], [ValidationRejectionReason.UNKNOWN_FIELD])


class StrictDateTests(unittest.TestCase):
    """Model-supplied relationship dates must be exactly YYYY-MM-DD (public-maturity plan D4; audit finding E3).
    `date.fromisoformat` accepts more forms from Python 3.11 on, so without this the same output would pass the gate
    on one interpreter and fail it on another."""

    def _start(self, value):
        bundle = new_validation_bundle(lambda inputs: {"relationships": [_rel(relationship_start=value)]})
        return _assess(bundle, claims=[_one_claim(bundle)])

    def test_a_calendar_date_is_accepted(self) -> None:
        (relationship,) = self._start("2024-01-15").relationships
        self.assertEqual(relationship.relationship_start, dt.date(2024, 1, 15))

    def test_every_other_form_is_refused_on_every_python_version(self) -> None:
        for value in ("2026-W01-1", "2026-001", "20260101", "2024-1-15", "2024-01-15T00:00:00", " 2024-01-15",
                      "2024-01-15\n", "2024-02-30", "\uff12\uff10\uff12\uff14-01-15"):
            with self.subTest(value=value):
                result = self._start(value)
                self.assertEqual(result.relationships, ())
                self.assertEqual([r.reason for r in result.rejected_relationships], [ValidationRejectionReason.INVALID_DATE])


class DeterminismTests(unittest.TestCase):
    def test_relationship_id_is_deterministic_from_run_id_and_index(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {"relationships": [_rel(), _rel()]})
        claim = _one_claim(bundle)
        result = _assess(bundle, claims=[claim], run_id="run-xyz")

        self.assertEqual(result.relationships[0].relationship_id, "run-xyz-validator-1")
        self.assertEqual(result.relationships[1].relationship_id, "run-xyz-validator-2")

    def test_publicly_available_at_is_the_deterministic_max_of_cited_claims(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {
            "relationships": [_rel(source_ids=["CLAIM-1", "CLAIM-2"])],
        })
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Earlier disclosure.", publicly_available_at=utc(2025, 3, 1))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Later disclosure.", publicly_available_at=utc(2025, 3, 2))

        result = _assess(bundle, claims=[claim1, claim2], as_of=utc(2025, 3, 3))

        self.assertEqual(result.relationships[0].publicly_available_at, utc(2025, 3, 2))


class PersistedAssessmentEnvelopeTests(unittest.TestCase):
    """Round-2 integration correction: a validation run producing zero
    `ValidatorRelationship`s must still leave a durable, queryable trace —
    otherwise "assessed, found nothing" is indistinguishable from "never
    run" once the transient `ValidationAssessmentResult` disappears."""

    def test_zero_relationship_run_persists_an_assessed_no_findings_envelope(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {"relationships": [], "unknowns": ["No disclosed counterparty relationships were found in the supplied claims."]})
        claim = _one_claim(bundle)

        result = _assess(bundle, claims=[claim], run_id="run-empty")

        self.assertEqual(result.relationships, ())
        self.assertEqual(result.assessment.relationship_ids, ())
        self.assertEqual(result.assessment.unknowns, ("No disclosed counterparty relationships were found in the supplied claims.",))
        stored = bundle["validation_assessments"].get("run-empty-validation")
        self.assertIsNotNone(stored)
        self.assertEqual(stored.relationship_count, 0)

    def test_non_empty_run_envelope_references_relationship_ids_without_duplicating_fields(self) -> None:
        bundle = new_validation_bundle(lambda inputs: {"relationships": [_rel()]})
        claim = _one_claim(bundle)

        result = _assess(bundle, claims=[claim], run_id="run-nonempty")

        self.assertEqual(result.assessment.relationship_ids, (result.relationships[0].relationship_id,))
        field_names = {f.name for f in dataclasses.fields(result.assessment)}
        self.assertNotIn("economic_exposure", field_names)
        self.assertNotIn("validator_id", field_names)


if __name__ == "__main__":
    unittest.main()
