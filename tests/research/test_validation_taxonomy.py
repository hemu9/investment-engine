"""Tests for the external-validation evidence taxonomy, per
docs/METHOD_CHANGE_RFC_EXTERNAL_VALIDATION_EVIDENCE_TAXONOMY.md
(approved, Revision 3): `RelationshipCategory`, `CommitmentStrength`,
`additional_relationship_categories`, `ValidationDimension`,
`supported_dimensions()`, `qualifies()`, and the per-dimension
`resolve_validation_profile()` aggregation.
"""

from __future__ import annotations

import dataclasses
import unittest

from investment_engine.point_in_time.evidence_lineage import ClaimDirectness
from investment_engine.research import (
    AssessmentLevel,
    CommitmentStrength,
    ExternalValidationAssessment,
    ExternalValidationProfile,
    RelationshipCategory,
    RelationshipCurrentStatus,
    ValidationDimension,
    ValidationState,
    ValidatorIdentityStatus,
    ValidatorRelationship,
    qualifies,
    resolve_validation_profile,
    supported_dimensions,
)
from tests.research.validation_fixtures import add_fact_claim, new_validation_bundle, utc


def _no_op_semantic_fn(inputs):  # pragma: no cover -- never invoked; these tests construct objects directly
    raise AssertionError("the semantic function must not be called by these tests")


def new_bundle():
    return new_validation_bundle(_no_op_semantic_fn)


def make_relationship(
    bundle, relationship_id: str, claim_id: str, *, as_of, company_id: str = "COMPANY-1", security_id="SEC-1",
    relationship_category: RelationshipCategory = RelationshipCategory.CUSTOMER_OR_COMMERCIAL,
    additional_relationship_categories: tuple = (),
    commitment_strength: CommitmentStrength = CommitmentStrength.SIGNED_CONTRACT,
    current_status: RelationshipCurrentStatus = RelationshipCurrentStatus.ACTIVE,
    evidence_directness: ClaimDirectness = ClaimDirectness.DIRECT,
    domain_relevance: AssessmentLevel = AssessmentLevel.HIGH,
    validator_independence_group=None,
    **overrides,
) -> ValidatorRelationship:
    defaults = dict(
        relationship_id=relationship_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id,
        validator_identity_status=ValidatorIdentityStatus.UNDISCLOSED, validator_id=None, validator_type=None,
        validator_credibility=AssessmentLevel.UNKNOWN, domain_relevance=domain_relevance,
        relationship_type="A commercial relationship.", relationship_start=None, relationship_end=None,
        current_status=current_status,
        diligence_depth=AssessmentLevel.UNKNOWN, economic_exposure=AssessmentLevel.UNKNOWN,
        reputational_exposure=AssessmentLevel.UNKNOWN, recency=AssessmentLevel.UNKNOWN,
        evidence_directness=evidence_directness,
        source_ids=(claim_id,), economic_validation_evidence=None,
        validator_independence_group=validator_independence_group, confidence=None,
        publicly_available_at=as_of, ingested_at=as_of, recorded_at=as_of,
        relationship_category=relationship_category, additional_relationship_categories=tuple(additional_relationship_categories),
        commitment_strength=commitment_strength,
    )
    defaults.update(overrides)
    relationship = ValidatorRelationship(**defaults)
    bundle["relationships"].add(relationship)
    return relationship


def make_assessment(bundle, assessment_id: str, *, company_id: str = "COMPANY-1", security_id="SEC-1", as_of, relationship_ids: tuple = ()) -> ExternalValidationAssessment:
    assessment = ExternalValidationAssessment(
        assessment_id=assessment_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id,
        relationship_ids=relationship_ids, unknowns=(),
        as_of_time=as_of, detected_at=as_of, ingested_at=as_of, recorded_at=as_of,
    )
    bundle["validation_assessments"].add(assessment)
    return assessment


class RelationshipCategoryInvariantTests(unittest.TestCase):
    def test_default_category_and_commitment_strength_are_backward_compatible(self) -> None:
        # A relationship constructed exactly the way every pre-existing
        # fixture/test in this codebase already does -- with no
        # awareness of the new fields at all -- must still construct.
        bundle = new_bundle()
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        relationship = ValidatorRelationship(
            relationship_id="REL-1", run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1",
            validator_identity_status=ValidatorIdentityStatus.UNDISCLOSED, validator_id=None, validator_type=None,
            validator_credibility=AssessmentLevel.UNKNOWN, domain_relevance=AssessmentLevel.UNKNOWN,
            relationship_type="CUSTOMER", relationship_start=None, relationship_end=None,
            current_status=RelationshipCurrentStatus.ACTIVE,
            diligence_depth=AssessmentLevel.UNKNOWN, economic_exposure=AssessmentLevel.UNKNOWN,
            reputational_exposure=AssessmentLevel.UNKNOWN, recency=AssessmentLevel.UNKNOWN,
            evidence_directness=ClaimDirectness.UNKNOWN,
            source_ids=(claim.claim_id,), economic_validation_evidence=None,
            validator_independence_group=None, confidence=None,
            publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1),
        )
        self.assertEqual(relationship.relationship_category, RelationshipCategory.UNCATEGORIZED)
        self.assertEqual(relationship.additional_relationship_categories, ())
        self.assertEqual(relationship.commitment_strength, CommitmentStrength.NOT_APPLICABLE)
        self.assertEqual(supported_dimensions(relationship), frozenset())
        for dimension in ValidationDimension:
            self.assertFalse(qualifies(relationship, dimension))

    def test_commercial_category_requires_non_not_applicable_commitment_strength(self) -> None:
        bundle = new_bundle()
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        with self.assertRaises(ValueError):
            make_relationship(
                bundle, "REL-1", claim.claim_id, as_of=utc(2025, 1, 1),
                relationship_category=RelationshipCategory.CUSTOMER_OR_COMMERCIAL,
                commitment_strength=CommitmentStrength.NOT_APPLICABLE,
            )

    def test_partner_category_requires_non_not_applicable_commitment_strength(self) -> None:
        bundle = new_bundle()
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        with self.assertRaises(ValueError):
            make_relationship(
                bundle, "REL-1", claim.claim_id, as_of=utc(2025, 1, 1),
                relationship_category=RelationshipCategory.STRATEGIC_OR_TECHNICAL_PARTNER,
                commitment_strength=CommitmentStrength.NOT_APPLICABLE,
            )

    def test_financing_category_requires_not_applicable_commitment_strength(self) -> None:
        bundle = new_bundle()
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        with self.assertRaises(ValueError):
            make_relationship(
                bundle, "REL-1", claim.claim_id, as_of=utc(2025, 1, 1),
                relationship_category=RelationshipCategory.FINANCING_OR_INVESTOR,
                commitment_strength=CommitmentStrength.SIGNED_CONTRACT,
            )

    def test_regulatory_category_requires_not_applicable_commitment_strength(self) -> None:
        bundle = new_bundle()
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        with self.assertRaises(ValueError):
            make_relationship(
                bundle, "REL-1", claim.claim_id, as_of=utc(2025, 1, 1),
                relationship_category=RelationshipCategory.REGULATORY_OR_CERTIFICATION,
                commitment_strength=CommitmentStrength.UNKNOWN,
            )

    def test_regulatory_category_with_not_applicable_commitment_strength_is_valid(self) -> None:
        bundle = new_bundle()
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        relationship = make_relationship(
            bundle, "REL-1", claim.claim_id, as_of=utc(2025, 1, 1),
            relationship_category=RelationshipCategory.REGULATORY_OR_CERTIFICATION,
            commitment_strength=CommitmentStrength.NOT_APPLICABLE,
        )
        self.assertEqual(relationship.commitment_strength, CommitmentStrength.NOT_APPLICABLE)

    def test_commitment_strength_unknown_is_valid_for_commercial_ladder_category(self) -> None:
        bundle = new_bundle()
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        relationship = make_relationship(
            bundle, "REL-1", claim.claim_id, as_of=utc(2025, 1, 1),
            relationship_category=RelationshipCategory.CUSTOMER_OR_COMMERCIAL,
            commitment_strength=CommitmentStrength.UNKNOWN,
        )
        self.assertEqual(relationship.commitment_strength, CommitmentStrength.UNKNOWN)

    def test_additional_categories_cannot_repeat_primary(self) -> None:
        bundle = new_bundle()
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        with self.assertRaises(ValueError):
            make_relationship(
                bundle, "REL-1", claim.claim_id, as_of=utc(2025, 1, 1),
                relationship_category=RelationshipCategory.CUSTOMER_OR_COMMERCIAL,
                additional_relationship_categories=(RelationshipCategory.CUSTOMER_OR_COMMERCIAL,),
            )

    def test_additional_categories_cannot_contain_uncategorized(self) -> None:
        bundle = new_bundle()
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        with self.assertRaises(ValueError):
            make_relationship(
                bundle, "REL-1", claim.claim_id, as_of=utc(2025, 1, 1),
                relationship_category=RelationshipCategory.CUSTOMER_OR_COMMERCIAL,
                additional_relationship_categories=(RelationshipCategory.UNCATEGORIZED,),
            )

    def test_additional_categories_cannot_contain_duplicates(self) -> None:
        bundle = new_bundle()
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        with self.assertRaises(ValueError):
            make_relationship(
                bundle, "REL-1", claim.claim_id, as_of=utc(2025, 1, 1),
                relationship_category=RelationshipCategory.CUSTOMER_OR_COMMERCIAL,
                additional_relationship_categories=(RelationshipCategory.FINANCING_OR_INVESTOR, RelationshipCategory.FINANCING_OR_INVESTOR),
            )

    def test_multi_role_relationship_is_a_single_record(self) -> None:
        # The explicit "no duplicate relationship records merely because
        # one validator plays multiple roles" decision.
        bundle = new_bundle()
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        relationship = make_relationship(
            bundle, "REL-1", claim.claim_id, as_of=utc(2025, 1, 1),
            relationship_category=RelationshipCategory.CUSTOMER_OR_COMMERCIAL,
            additional_relationship_categories=(RelationshipCategory.FINANCING_OR_INVESTOR,),
        )
        self.assertEqual(
            relationship.combined_relationship_categories,
            frozenset({RelationshipCategory.CUSTOMER_OR_COMMERCIAL, RelationshipCategory.FINANCING_OR_INVESTOR}),
        )
        self.assertEqual(len(bundle["relationships"].research_as_of("COMPANY-1", utc(2025, 1, 2))), 1)

    def test_invalid_relationship_category_type_is_rejected(self) -> None:
        bundle = new_bundle()
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        with self.assertRaises(ValueError):
            make_relationship(bundle, "REL-1", claim.claim_id, as_of=utc(2025, 1, 1), relationship_category="CUSTOMER_OR_COMMERCIAL")

    def test_invalid_commitment_strength_type_is_rejected(self) -> None:
        bundle = new_bundle()
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        with self.assertRaises(ValueError):
            make_relationship(bundle, "REL-1", claim.claim_id, as_of=utc(2025, 1, 1), commitment_strength="SIGNED_CONTRACT")

    def test_no_composite_validation_score_field_exists(self) -> None:
        field_names = {f.name for f in dataclasses.fields(ValidatorRelationship)}
        for forbidden in ("validation_score", "score", "attractiveness", "recommendation", "rating_overall", "strength_score"):
            self.assertNotIn(forbidden, field_names)
        profile_field_names = {f.name for f in dataclasses.fields(ExternalValidationProfile)}
        for forbidden in ("score", "overall_score", "combined_score", "rating"):
            self.assertNotIn(forbidden, profile_field_names)


class SupportedDimensionsTests(unittest.TestCase):
    def _make(self, bundle, **overrides) -> ValidatorRelationship:
        claim = add_fact_claim(bundle, overrides.pop("claim_id", "CLAIM-1"), "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        return make_relationship(bundle, overrides.pop("relationship_id", "REL-1"), claim.claim_id, as_of=utc(2025, 1, 1), **overrides)

    def test_customer_supports_only_commercial_demand(self) -> None:
        bundle = new_bundle()
        relationship = self._make(bundle, relationship_category=RelationshipCategory.CUSTOMER_OR_COMMERCIAL, commitment_strength=CommitmentStrength.SIGNED_CONTRACT)
        self.assertEqual(supported_dimensions(relationship), frozenset({ValidationDimension.COMMERCIAL_DEMAND}))

    def test_partner_with_low_commitment_supports_only_technical_product(self) -> None:
        bundle = new_bundle()
        relationship = self._make(bundle, relationship_category=RelationshipCategory.STRATEGIC_OR_TECHNICAL_PARTNER, commitment_strength=CommitmentStrength.PILOT_OR_TRIAL)
        self.assertEqual(supported_dimensions(relationship), frozenset({ValidationDimension.TECHNICAL_PRODUCT}))

    def test_partner_with_deployment_still_does_not_support_commercial_demand(self) -> None:
        # Only SIGNED_CONTRACT/NON_CANCELLABLE_COMMITMENT promote a
        # partner relationship to also support COMMERCIAL_DEMAND.
        bundle = new_bundle()
        relationship = self._make(bundle, relationship_category=RelationshipCategory.STRATEGIC_OR_TECHNICAL_PARTNER, commitment_strength=CommitmentStrength.DEPLOYMENT)
        self.assertEqual(supported_dimensions(relationship), frozenset({ValidationDimension.TECHNICAL_PRODUCT}))

    def test_partner_with_signed_contract_supports_both_technical_and_commercial(self) -> None:
        bundle = new_bundle()
        relationship = self._make(bundle, relationship_category=RelationshipCategory.STRATEGIC_OR_TECHNICAL_PARTNER, commitment_strength=CommitmentStrength.SIGNED_CONTRACT)
        self.assertEqual(supported_dimensions(relationship), frozenset({ValidationDimension.TECHNICAL_PRODUCT, ValidationDimension.COMMERCIAL_DEMAND}))

    def test_partner_with_non_cancellable_commitment_supports_both(self) -> None:
        bundle = new_bundle()
        relationship = self._make(bundle, relationship_category=RelationshipCategory.STRATEGIC_OR_TECHNICAL_PARTNER, commitment_strength=CommitmentStrength.NON_CANCELLABLE_COMMITMENT)
        self.assertEqual(supported_dimensions(relationship), frozenset({ValidationDimension.TECHNICAL_PRODUCT, ValidationDimension.COMMERCIAL_DEMAND}))

    def test_regulatory_supports_only_regulatory_certification(self) -> None:
        bundle = new_bundle()
        relationship = self._make(bundle, relationship_category=RelationshipCategory.REGULATORY_OR_CERTIFICATION, commitment_strength=CommitmentStrength.NOT_APPLICABLE)
        self.assertEqual(supported_dimensions(relationship), frozenset({ValidationDimension.REGULATORY_CERTIFICATION}))

    def test_financing_supports_only_financing_capital(self) -> None:
        bundle = new_bundle()
        relationship = self._make(bundle, relationship_category=RelationshipCategory.FINANCING_OR_INVESTOR, commitment_strength=CommitmentStrength.NOT_APPLICABLE)
        self.assertEqual(supported_dimensions(relationship), frozenset({ValidationDimension.FINANCING_CAPITAL}))

    def test_uncategorized_supports_nothing(self) -> None:
        bundle = new_bundle()
        relationship = self._make(bundle, relationship_category=RelationshipCategory.UNCATEGORIZED, commitment_strength=CommitmentStrength.NOT_APPLICABLE)
        self.assertEqual(supported_dimensions(relationship), frozenset())

    def test_multi_role_relationship_supports_the_union_of_both_roles(self) -> None:
        # Customer + investor, one record -- financing never contaminates
        # commercial_demand's own dimension set, but both are present.
        bundle = new_bundle()
        relationship = self._make(
            bundle, relationship_category=RelationshipCategory.CUSTOMER_OR_COMMERCIAL,
            additional_relationship_categories=(RelationshipCategory.FINANCING_OR_INVESTOR,),
            commitment_strength=CommitmentStrength.SIGNED_CONTRACT,
        )
        self.assertEqual(
            supported_dimensions(relationship),
            frozenset({ValidationDimension.COMMERCIAL_DEMAND, ValidationDimension.FINANCING_CAPITAL}),
        )


class QualifiesTests(unittest.TestCase):
    def _make(self, bundle, **overrides) -> ValidatorRelationship:
        claim = add_fact_claim(bundle, overrides.pop("claim_id", "CLAIM-1"), "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        return make_relationship(bundle, overrides.pop("relationship_id", "REL-1"), claim.claim_id, as_of=utc(2025, 1, 1), **overrides)

    def test_fully_qualifying_customer_relationship(self) -> None:
        bundle = new_bundle()
        relationship = self._make(
            bundle, relationship_category=RelationshipCategory.CUSTOMER_OR_COMMERCIAL,
            commitment_strength=CommitmentStrength.SIGNED_CONTRACT, current_status=RelationshipCurrentStatus.ACTIVE,
            evidence_directness=ClaimDirectness.DIRECT, domain_relevance=AssessmentLevel.HIGH,
        )
        self.assertTrue(qualifies(relationship, ValidationDimension.COMMERCIAL_DEMAND))

    def test_a_relationship_never_qualifies_for_a_dimension_it_does_not_support(self) -> None:
        bundle = new_bundle()
        relationship = self._make(bundle, relationship_category=RelationshipCategory.CUSTOMER_OR_COMMERCIAL, commitment_strength=CommitmentStrength.SIGNED_CONTRACT)
        self.assertFalse(qualifies(relationship, ValidationDimension.REGULATORY_CERTIFICATION))
        self.assertFalse(qualifies(relationship, ValidationDimension.TECHNICAL_PRODUCT))
        self.assertFalse(qualifies(relationship, ValidationDimension.FINANCING_CAPITAL))

    def test_terminated_relationship_does_not_qualify(self) -> None:
        bundle = new_bundle()
        relationship = self._make(bundle, current_status=RelationshipCurrentStatus.TERMINATED)
        self.assertFalse(qualifies(relationship, ValidationDimension.COMMERCIAL_DEMAND))

    def test_lapsed_relationship_does_not_qualify(self) -> None:
        bundle = new_bundle()
        relationship = self._make(bundle, current_status=RelationshipCurrentStatus.LAPSED)
        self.assertFalse(qualifies(relationship, ValidationDimension.COMMERCIAL_DEMAND))

    def test_financing_dimension_never_qualifies_regardless_of_other_fields(self) -> None:
        bundle = new_bundle()
        relationship = self._make(
            bundle, relationship_category=RelationshipCategory.FINANCING_OR_INVESTOR, commitment_strength=CommitmentStrength.NOT_APPLICABLE,
            current_status=RelationshipCurrentStatus.ACTIVE, evidence_directness=ClaimDirectness.DIRECT, domain_relevance=AssessmentLevel.HIGH,
        )
        self.assertFalse(qualifies(relationship, ValidationDimension.FINANCING_CAPITAL))

    def test_uncategorized_relationship_never_qualifies(self) -> None:
        bundle = new_bundle()
        relationship = self._make(bundle, relationship_category=RelationshipCategory.UNCATEGORIZED, commitment_strength=CommitmentStrength.NOT_APPLICABLE)
        for dimension in ValidationDimension:
            self.assertFalse(qualifies(relationship, dimension))

    def test_relayed_evidence_directness_does_not_qualify(self) -> None:
        bundle = new_bundle()
        relationship = self._make(bundle, evidence_directness=ClaimDirectness.RELAYED)
        self.assertFalse(qualifies(relationship, ValidationDimension.COMMERCIAL_DEMAND))

    def test_unknown_evidence_directness_does_not_qualify(self) -> None:
        # The exact bug the adversarial review flagged: UNKNOWN must not
        # slip through a "!= RELAYED" check.
        bundle = new_bundle()
        relationship = self._make(bundle, evidence_directness=ClaimDirectness.UNKNOWN)
        self.assertFalse(qualifies(relationship, ValidationDimension.COMMERCIAL_DEMAND))

    def test_low_domain_relevance_does_not_qualify(self) -> None:
        bundle = new_bundle()
        relationship = self._make(bundle, domain_relevance=AssessmentLevel.LOW)
        self.assertFalse(qualifies(relationship, ValidationDimension.COMMERCIAL_DEMAND))

    def test_unknown_domain_relevance_does_not_qualify(self) -> None:
        bundle = new_bundle()
        relationship = self._make(bundle, domain_relevance=AssessmentLevel.UNKNOWN)
        self.assertFalse(qualifies(relationship, ValidationDimension.COMMERCIAL_DEMAND))

    def test_medium_domain_relevance_qualifies(self) -> None:
        bundle = new_bundle()
        relationship = self._make(bundle, domain_relevance=AssessmentLevel.MEDIUM)
        self.assertTrue(qualifies(relationship, ValidationDimension.COMMERCIAL_DEMAND))

    def test_expressed_interest_commitment_does_not_qualify(self) -> None:
        bundle = new_bundle()
        relationship = self._make(bundle, commitment_strength=CommitmentStrength.EXPRESSED_INTEREST_OR_PASSIVE)
        self.assertFalse(qualifies(relationship, ValidationDimension.COMMERCIAL_DEMAND))

    def test_pilot_commitment_does_not_qualify(self) -> None:
        bundle = new_bundle()
        relationship = self._make(bundle, commitment_strength=CommitmentStrength.PILOT_OR_TRIAL)
        self.assertFalse(qualifies(relationship, ValidationDimension.COMMERCIAL_DEMAND))

    def test_deployment_commitment_qualifies(self) -> None:
        bundle = new_bundle()
        relationship = self._make(bundle, commitment_strength=CommitmentStrength.DEPLOYMENT)
        self.assertTrue(qualifies(relationship, ValidationDimension.COMMERCIAL_DEMAND))

    def test_unknown_commitment_strength_does_not_qualify(self) -> None:
        bundle = new_bundle()
        relationship = self._make(bundle, commitment_strength=CommitmentStrength.UNKNOWN)
        self.assertFalse(qualifies(relationship, ValidationDimension.COMMERCIAL_DEMAND))

    def test_regulatory_relationship_qualifies_without_a_commitment_strength_gate(self) -> None:
        bundle = new_bundle()
        relationship = self._make(
            bundle, relationship_category=RelationshipCategory.REGULATORY_OR_CERTIFICATION, commitment_strength=CommitmentStrength.NOT_APPLICABLE,
        )
        self.assertTrue(qualifies(relationship, ValidationDimension.REGULATORY_CERTIFICATION))

    def test_multi_role_relationship_qualifies_for_its_commercial_role_but_never_for_financing(self) -> None:
        # A relationship's qualifying COMMERCIAL_DEMAND role must never
        # "launder" qualification for its co-occurring FINANCING_CAPITAL
        # role -- each dimension is judged independently.
        bundle = new_bundle()
        relationship = self._make(
            bundle, relationship_category=RelationshipCategory.CUSTOMER_OR_COMMERCIAL,
            additional_relationship_categories=(RelationshipCategory.FINANCING_OR_INVESTOR,),
            commitment_strength=CommitmentStrength.SIGNED_CONTRACT,
        )
        self.assertTrue(qualifies(relationship, ValidationDimension.COMMERCIAL_DEMAND))
        self.assertFalse(qualifies(relationship, ValidationDimension.FINANCING_CAPITAL))


class ResolveValidationProfileTests(unittest.TestCase):
    """The RFC's own worked examples (customer+customer,
    customer+regulator, technical-partner+regulator, investor+customer
    as separate records and as one no-duplicate record, and the
    no-double-counting multi-dimension case)."""

    def test_not_assessed_when_no_assessment_exists(self) -> None:
        profile = resolve_validation_profile(None, [])
        for dimension in ValidationDimension:
            self.assertEqual(profile.for_dimension(dimension), ValidationState.NOT_ASSESSED)

    def test_assessed_zero_relationships_when_assessment_found_nothing(self) -> None:
        bundle = new_bundle()
        assessment = make_assessment(bundle, "ASSESS-1", as_of=utc(2025, 1, 1), relationship_ids=())
        profile = resolve_validation_profile(assessment, [])
        for dimension in ValidationDimension:
            self.assertEqual(profile.for_dimension(dimension), ValidationState.ASSESSED_ZERO_RELATIONSHIPS)

    def test_example_1_customer_plus_customer(self) -> None:
        bundle = new_bundle()
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "text", publicly_available_at=utc(2025, 1, 1))
        r1 = make_relationship(bundle, "REL-1", claim1.claim_id, as_of=utc(2025, 1, 1), relationship_category=RelationshipCategory.CUSTOMER_OR_COMMERCIAL, commitment_strength=CommitmentStrength.SIGNED_CONTRACT, validator_independence_group="GROUP-A")
        r2 = make_relationship(bundle, "REL-2", claim2.claim_id, as_of=utc(2025, 1, 1), relationship_category=RelationshipCategory.CUSTOMER_OR_COMMERCIAL, commitment_strength=CommitmentStrength.NON_CANCELLABLE_COMMITMENT, validator_independence_group="GROUP-B")
        assessment = make_assessment(bundle, "ASSESS-1", as_of=utc(2025, 1, 2), relationship_ids=(r1.relationship_id, r2.relationship_id))

        profile = resolve_validation_profile(assessment, [r1, r2])
        self.assertEqual(profile.commercial_demand, ValidationState.MEANINGFUL_MULTI_SOURCE)
        self.assertEqual(profile.technical_product, ValidationState.ASSESSED_ZERO_RELATIONSHIPS)
        self.assertEqual(profile.regulatory_certification, ValidationState.ASSESSED_ZERO_RELATIONSHIPS)
        self.assertEqual(profile.financing_capital, ValidationState.ASSESSED_ZERO_RELATIONSHIPS)
        self.assertEqual(set(profile.contributing_relationship_ids[ValidationDimension.COMMERCIAL_DEMAND]), {"REL-1", "REL-2"})

    def test_example_2_customer_plus_regulator(self) -> None:
        bundle = new_bundle()
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "text", publicly_available_at=utc(2025, 1, 1))
        r1 = make_relationship(bundle, "REL-1", claim1.claim_id, as_of=utc(2025, 1, 1), relationship_category=RelationshipCategory.CUSTOMER_OR_COMMERCIAL, commitment_strength=CommitmentStrength.SIGNED_CONTRACT, validator_independence_group="GROUP-A")
        r2 = make_relationship(bundle, "REL-2", claim2.claim_id, as_of=utc(2025, 1, 1), relationship_category=RelationshipCategory.REGULATORY_OR_CERTIFICATION, commitment_strength=CommitmentStrength.NOT_APPLICABLE, validator_independence_group="GROUP-C")
        assessment = make_assessment(bundle, "ASSESS-1", as_of=utc(2025, 1, 2), relationship_ids=(r1.relationship_id, r2.relationship_id))

        profile = resolve_validation_profile(assessment, [r1, r2])
        self.assertEqual(profile.commercial_demand, ValidationState.MEANINGFUL_SINGLE_SOURCE)
        self.assertEqual(profile.technical_product, ValidationState.ASSESSED_ZERO_RELATIONSHIPS)
        self.assertEqual(profile.regulatory_certification, ValidationState.MEANINGFUL_SINGLE_SOURCE)
        self.assertEqual(profile.financing_capital, ValidationState.ASSESSED_ZERO_RELATIONSHIPS)

    def test_example_3_technical_partner_plus_regulator_never_implies_commercial_demand(self) -> None:
        bundle = new_bundle()
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "text", publicly_available_at=utc(2025, 1, 1))
        r1 = make_relationship(bundle, "REL-1", claim1.claim_id, as_of=utc(2025, 1, 1), relationship_category=RelationshipCategory.STRATEGIC_OR_TECHNICAL_PARTNER, commitment_strength=CommitmentStrength.PILOT_OR_TRIAL, validator_independence_group="GROUP-D")
        r2 = make_relationship(bundle, "REL-2", claim2.claim_id, as_of=utc(2025, 1, 1), relationship_category=RelationshipCategory.REGULATORY_OR_CERTIFICATION, commitment_strength=CommitmentStrength.NOT_APPLICABLE, validator_independence_group="GROUP-C")
        assessment = make_assessment(bundle, "ASSESS-1", as_of=utc(2025, 1, 2), relationship_ids=(r1.relationship_id, r2.relationship_id))

        profile = resolve_validation_profile(assessment, [r1, r2])
        # The kickoff's own named case: never automatically implies
        # independently validated commercial demand.
        self.assertEqual(profile.commercial_demand, ValidationState.ASSESSED_ZERO_RELATIONSHIPS)
        self.assertEqual(profile.technical_product, ValidationState.WEAK)  # R1 is a candidate but PILOT_OR_TRIAL doesn't qualify
        self.assertEqual(profile.regulatory_certification, ValidationState.MEANINGFUL_SINGLE_SOURCE)
        self.assertEqual(profile.financing_capital, ValidationState.ASSESSED_ZERO_RELATIONSHIPS)

    def test_example_4a_investor_plus_customer_as_separate_relationships(self) -> None:
        bundle = new_bundle()
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "text", publicly_available_at=utc(2025, 1, 1))
        r1 = make_relationship(bundle, "REL-1", claim1.claim_id, as_of=utc(2025, 1, 1), relationship_category=RelationshipCategory.FINANCING_OR_INVESTOR, commitment_strength=CommitmentStrength.NOT_APPLICABLE, validator_independence_group="GROUP-E")
        r2 = make_relationship(bundle, "REL-2", claim2.claim_id, as_of=utc(2025, 1, 1), relationship_category=RelationshipCategory.CUSTOMER_OR_COMMERCIAL, commitment_strength=CommitmentStrength.SIGNED_CONTRACT, validator_independence_group="GROUP-A")
        assessment = make_assessment(bundle, "ASSESS-1", as_of=utc(2025, 1, 2), relationship_ids=(r1.relationship_id, r2.relationship_id))

        profile = resolve_validation_profile(assessment, [r1, r2])
        self.assertEqual(profile.commercial_demand, ValidationState.MEANINGFUL_SINGLE_SOURCE)
        # §H.2 categorically excludes FINANCING_OR_INVESTOR from qualifies()
        # -- financing_capital is structurally capped at WEAK at best, it
        # can never reach SINGLE/MULTI_SOURCE, which is a stronger, more
        # mechanical guarantee than a consumer-side reading discipline.
        self.assertEqual(profile.financing_capital, ValidationState.WEAK)
        # The investor relationship never contributes to commercial_demand.
        self.assertNotIn("REL-1", profile.contributing_relationship_ids[ValidationDimension.COMMERCIAL_DEMAND])

    def test_example_4b_investor_plus_customer_as_one_no_duplicate_record(self) -> None:
        bundle = new_bundle()
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        r1 = make_relationship(
            bundle, "REL-1", claim.claim_id, as_of=utc(2025, 1, 1),
            relationship_category=RelationshipCategory.CUSTOMER_OR_COMMERCIAL,
            additional_relationship_categories=(RelationshipCategory.FINANCING_OR_INVESTOR,),
            commitment_strength=CommitmentStrength.SIGNED_CONTRACT, validator_independence_group="GROUP-A",
        )
        assessment = make_assessment(bundle, "ASSESS-1", as_of=utc(2025, 1, 2), relationship_ids=(r1.relationship_id,))

        profile = resolve_validation_profile(assessment, [r1])
        self.assertEqual(profile.commercial_demand, ValidationState.MEANINGFUL_SINGLE_SOURCE)
        # The relationship's qualifying commercial role never "launders"
        # qualification for its co-occurring financing role -- financing_capital
        # is still structurally capped at WEAK, even on the very same record.
        self.assertEqual(profile.financing_capital, ValidationState.WEAK)
        self.assertEqual(profile.contributing_relationship_ids[ValidationDimension.COMMERCIAL_DEMAND], ("REL-1",))
        self.assertEqual(profile.contributing_relationship_ids[ValidationDimension.FINANCING_CAPITAL], ("REL-1",))
        self.assertEqual(len(bundle["relationships"].research_as_of("COMPANY-1", utc(2025, 1, 2))), 1)

    def test_example_5_one_relationship_two_dimensions_no_double_counting(self) -> None:
        bundle = new_bundle()
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "text", publicly_available_at=utc(2025, 1, 1))
        r1 = make_relationship(bundle, "REL-1", claim1.claim_id, as_of=utc(2025, 1, 1), relationship_category=RelationshipCategory.STRATEGIC_OR_TECHNICAL_PARTNER, commitment_strength=CommitmentStrength.NON_CANCELLABLE_COMMITMENT, validator_independence_group="GROUP-F")
        r2 = make_relationship(bundle, "REL-2", claim2.claim_id, as_of=utc(2025, 1, 1), relationship_category=RelationshipCategory.CUSTOMER_OR_COMMERCIAL, commitment_strength=CommitmentStrength.SIGNED_CONTRACT, validator_independence_group="GROUP-G")
        assessment = make_assessment(bundle, "ASSESS-1", as_of=utc(2025, 1, 2), relationship_ids=(r1.relationship_id, r2.relationship_id))

        profile = resolve_validation_profile(assessment, [r1, r2])
        self.assertEqual(profile.commercial_demand, ValidationState.MEANINGFUL_MULTI_SOURCE)
        self.assertEqual(profile.technical_product, ValidationState.MEANINGFUL_SINGLE_SOURCE)
        self.assertEqual(set(profile.contributing_relationship_ids[ValidationDimension.COMMERCIAL_DEMAND]), {"REL-1", "REL-2"})
        self.assertEqual(profile.contributing_relationship_ids[ValidationDimension.TECHNICAL_PRODUCT], ("REL-1",))

    def test_no_cross_dimension_promotion(self) -> None:
        # Two single-source dimensions never combine into multi-source
        # for either one, or for a third undifferentiated reading.
        bundle = new_bundle()
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "text", publicly_available_at=utc(2025, 1, 1))
        r1 = make_relationship(bundle, "REL-1", claim1.claim_id, as_of=utc(2025, 1, 1), relationship_category=RelationshipCategory.CUSTOMER_OR_COMMERCIAL, commitment_strength=CommitmentStrength.SIGNED_CONTRACT, validator_independence_group="GROUP-A")
        r2 = make_relationship(bundle, "REL-2", claim2.claim_id, as_of=utc(2025, 1, 1), relationship_category=RelationshipCategory.REGULATORY_OR_CERTIFICATION, commitment_strength=CommitmentStrength.NOT_APPLICABLE, validator_independence_group="GROUP-C")
        assessment = make_assessment(bundle, "ASSESS-1", as_of=utc(2025, 1, 2), relationship_ids=(r1.relationship_id, r2.relationship_id))

        profile = resolve_validation_profile(assessment, [r1, r2])
        self.assertEqual(profile.commercial_demand, ValidationState.MEANINGFUL_SINGLE_SOURCE)
        self.assertEqual(profile.regulatory_certification, ValidationState.MEANINGFUL_SINGLE_SOURCE)

    def test_financing_capital_is_structurally_capped_and_never_reaches_single_or_multi_source(self) -> None:
        # FINANCING_OR_INVESTOR is categorically excluded from qualifies()
        # (§H.2) -- financing_capital can be NOT_ASSESSED,
        # ASSESSED_ZERO_RELATIONSHIPS (nothing addresses it at all), or
        # WEAK (financing relationships exist but none ever qualify), but
        # never MEANINGFUL_SINGLE_SOURCE/MEANINGFUL_MULTI_SOURCE, however
        # many independent financing sources exist. This is a stronger,
        # mechanical guarantee that financing evidence can never satisfy
        # an "independent validation" claim -- not merely a documented
        # consumer-side reading discipline.
        bundle = new_bundle()
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "text", publicly_available_at=utc(2025, 1, 1))
        r1 = make_relationship(bundle, "REL-1", claim1.claim_id, as_of=utc(2025, 1, 1), relationship_category=RelationshipCategory.FINANCING_OR_INVESTOR, commitment_strength=CommitmentStrength.NOT_APPLICABLE, validator_independence_group="GROUP-E")
        r2 = make_relationship(bundle, "REL-2", claim2.claim_id, as_of=utc(2025, 1, 1), relationship_category=RelationshipCategory.FINANCING_OR_INVESTOR, commitment_strength=CommitmentStrength.NOT_APPLICABLE, validator_independence_group="GROUP-H")
        assessment = make_assessment(bundle, "ASSESS-1", as_of=utc(2025, 1, 2), relationship_ids=(r1.relationship_id, r2.relationship_id))

        profile = resolve_validation_profile(assessment, [r1, r2])
        self.assertEqual(profile.financing_capital, ValidationState.WEAK)
        self.assertEqual(profile.commercial_demand, ValidationState.ASSESSED_ZERO_RELATIONSHIPS)

    def test_weak_is_distinct_from_assessed_zero_and_not_assessed(self) -> None:
        bundle = new_bundle()
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        r1 = make_relationship(bundle, "REL-1", claim.claim_id, as_of=utc(2025, 1, 1), relationship_category=RelationshipCategory.CUSTOMER_OR_COMMERCIAL, commitment_strength=CommitmentStrength.PILOT_OR_TRIAL)
        assessment = make_assessment(bundle, "ASSESS-1", as_of=utc(2025, 1, 2), relationship_ids=(r1.relationship_id,))

        profile = resolve_validation_profile(assessment, [r1])
        self.assertEqual(profile.commercial_demand, ValidationState.WEAK)
        self.assertNotEqual(profile.commercial_demand, ValidationState.NOT_ASSESSED)
        self.assertNotEqual(profile.commercial_demand, ValidationState.ASSESSED_ZERO_RELATIONSHIPS)

    def test_unknown_independence_group_never_promotes_to_multi_source(self) -> None:
        bundle = new_bundle()
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "text", publicly_available_at=utc(2025, 1, 1))
        r1 = make_relationship(bundle, "REL-1", claim1.claim_id, as_of=utc(2025, 1, 1), relationship_category=RelationshipCategory.CUSTOMER_OR_COMMERCIAL, commitment_strength=CommitmentStrength.SIGNED_CONTRACT, validator_independence_group=None, validator_identity_status=ValidatorIdentityStatus.UNDISCLOSED)
        r2 = make_relationship(bundle, "REL-2", claim2.claim_id, as_of=utc(2025, 1, 1), relationship_category=RelationshipCategory.CUSTOMER_OR_COMMERCIAL, commitment_strength=CommitmentStrength.SIGNED_CONTRACT, validator_independence_group=None, validator_identity_status=ValidatorIdentityStatus.UNDISCLOSED)
        assessment = make_assessment(bundle, "ASSESS-1", as_of=utc(2025, 1, 2), relationship_ids=(r1.relationship_id, r2.relationship_id))

        profile = resolve_validation_profile(assessment, [r1, r2])
        # Both qualify, but neither has a known independence group --
        # never assumed independent merely because they look different.
        self.assertEqual(profile.commercial_demand, ValidationState.MEANINGFUL_SINGLE_SOURCE)

    def test_same_independence_group_two_roles_is_still_single_source(self) -> None:
        # §35.2: "one validator in several roles != several independent
        # validators" -- two relationships (or one multi-role
        # relationship) sharing a group never count as two sources.
        bundle = new_bundle()
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "text", publicly_available_at=utc(2025, 1, 1))
        r1 = make_relationship(bundle, "REL-1", claim1.claim_id, as_of=utc(2025, 1, 1), relationship_category=RelationshipCategory.CUSTOMER_OR_COMMERCIAL, commitment_strength=CommitmentStrength.SIGNED_CONTRACT, validator_independence_group="GROUP-SAME")
        r2 = make_relationship(bundle, "REL-2", claim2.claim_id, as_of=utc(2025, 1, 1), relationship_category=RelationshipCategory.CUSTOMER_OR_COMMERCIAL, commitment_strength=CommitmentStrength.NON_CANCELLABLE_COMMITMENT, validator_independence_group="GROUP-SAME")
        assessment = make_assessment(bundle, "ASSESS-1", as_of=utc(2025, 1, 2), relationship_ids=(r1.relationship_id, r2.relationship_id))

        profile = resolve_validation_profile(assessment, [r1, r2])
        self.assertEqual(profile.commercial_demand, ValidationState.MEANINGFUL_SINGLE_SOURCE)


class BackwardCompatibilityTests(unittest.TestCase):
    """Every pre-existing Phase 5 relationship-construction pattern in
    this codebase must continue to work unchanged."""

    def test_existing_survival_fixture_relationship_still_constructs(self) -> None:
        from tests.research.survival_fixtures import add_fact_claim as survival_add_fact_claim
        from tests.research.survival_fixtures import add_validator_relationship, new_survival_bundle

        bundle = new_survival_bundle(lambda inputs: {})
        claim = survival_add_fact_claim(bundle, "CLAIM-EXISTING-1", "DOC-EXISTING-1", "text", publicly_available_at=utc(2025, 1, 1))
        relationship = add_validator_relationship(bundle, "REL-EXISTING-1", claim.claim_id, publicly_available_at=utc(2025, 1, 1))
        self.assertEqual(relationship.relationship_category, RelationshipCategory.UNCATEGORIZED)
        self.assertEqual(relationship.commitment_strength, CommitmentStrength.NOT_APPLICABLE)
        for dimension in ValidationDimension:
            self.assertFalse(qualifies(relationship, dimension))

    def test_full_suite_field_introspection_unaffected(self) -> None:
        # The pre-existing scope test in test_validation_analyst.py must
        # still find no forbidden field -- proven directly here too so a
        # regression is caught in this file as well.
        field_names = {f.name for f in dataclasses.fields(ValidatorRelationship)}
        self.assertIn("relationship_category", field_names)
        self.assertIn("additional_relationship_categories", field_names)
        self.assertIn("commitment_strength", field_names)


if __name__ == "__main__":
    unittest.main()
