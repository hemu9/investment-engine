"""The External Validation Analyst's typed output contract, per
docs/ENGINE_SPEC.md §9.1, §35.2, §81.5, §81.10. See validation_analyst.py
for the role itself; this module is the schema only.

Two distinct "independence" questions, kept structurally separate
(the task's own explicit critical distinction):

  SOURCE independence   "are these documents genuinely independent
                          evidence, or derivative reporting of the same
                          underlying source?" — already answered by
                          Phase 1's `point_in_time.evidence_lineage`
                          module (round-2 corrected). This module never
                          re-derives it; `assess_source_independence` is
                          pure composition over that module.
  VALIDATOR independence "are these genuinely different third parties
                          independently exposing themselves to the
                          company, or one counterparty in several roles?"
                          — answered here, by `assess_validator_independence`,
                          entirely independently of which/how many source
                          documents back each relationship.

Reuses existing vocabulary: `ClaimDirectness` (Phase 1) for
`evidence_directness` — the same firsthand-vs-relayed axis, now applied
to a validator relationship's evidence rather than a claim's.

Identity is never resolved by an LLM. `validator_id`, when known, must
come from a caller-supplied, pre-vetted `disclosed_validator_identities`
mapping (validation_analyst.py) — the semantic function may only SELECT
among those pre-established identities or request UNDISCLOSED; it cannot
invent one. This is what makes "the system must not infer a famous
counterparty identity merely from deal size, industry clues or management
hints" (§9.1) structural rather than a prompt instruction: there is no
code path by which free-text LLM output becomes a `validator_id` at all.

Round-2 correction: `validator_independence_group` is, for the exact same
reason, never LLM-authored free text either. Independence (unlike, say, a
qualitative assessment) is a claim that two THIRD PARTIES are actually the
same or actually different — an LLM inventing an arbitrary group string
per relationship could otherwise manufacture either false independence
(two UNDISCLOSED counterparties given different made-up strings, silently
"proving" they're distinct validators) or false correlation (two genuinely
distinct named validators given the same made-up string). Only
deterministic/pre-vetted information may establish this field's value:
`resolve_validator_independence_group` derives it from a vetted
`validator_id` by default, and `validation_analyst.py`'s
`disclosed_validator_group_keys` mechanism (mirroring
`disclosed_validator_identities` exactly) is the only way a caller-vetted
override/merge can be applied — the semantic function may SELECT a
pre-vetted key, never invent a group value directly.
"""

from __future__ import annotations

import datetime as dt
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Mapping, Optional, Sequence

from investment_engine._immutable import deep_freeze
from investment_engine.point_in_time.evidence_lineage import (
    ClaimDirectness,
    EvidenceLineageRepository,
    IndependenceAssessment,
    assess_independence,
)
from investment_engine.point_in_time.temporal import (
    AppendOnlyStore,
    AsOfMode,
    require_dependent_not_before_dependency,
    require_timezone_aware,
)
from investment_engine.research.claims import ResearchClaimRepository


class ValidatorIdentityStatus(Enum):
    """§9.1: 'validator_id = UNKNOWN / UNDISCLOSED' is a first-class,
    explicit state — never a null the caller forgot to fill in."""

    NAMED = "NAMED"
    UNDISCLOSED = "UNDISCLOSED"


class AssessmentLevel(Enum):
    """A deliberately coarse qualitative level for each of §35.2's
    component assessments (VALIDATOR_CREDIBILITY, DOMAIN_RELEVANCE,
    DILIGENCE_DEPTH, ECONOMIC_EXPOSURE, REPUTATIONAL_EXPOSURE, RECENCY) —
    mirroring the same "coarse 3-tier + UNKNOWN, not a resolved
    methodology position" shape `change_discovery.enums.EvidenceQuality`
    already established for Phase 2, reimplemented locally (not reused
    directly) because reusing a Phase-2-named type for validator-
    assessment semantics would itself be a confusing terminology
    conflation. `UNKNOWN` is the default when a component has not been
    assessed — never silently defaulted to a specific level."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    UNKNOWN = "UNKNOWN"


class RelationshipCurrentStatus(Enum):
    """Whether the relationship is still in force — needed to represent
    negative/reversal evidence (contract cancellation, investor exit,
    relationship termination) as a first-class state, not an afterthought."""

    ACTIVE = "ACTIVE"
    TERMINATED = "TERMINATED"
    LAPSED = "LAPSED"
    UNKNOWN = "UNKNOWN"


class RelationshipCategory(Enum):
    """§35.2's evidence-category taxonomy, per
    docs/METHOD_CHANGE_RFC_EXTERNAL_VALIDATION_EVIDENCE_TAXONOMY.md
    (approved, Revision 3). Describes WHAT KIND of counterparty
    relationship this is — never how strong, how independent, or how
    conflicted it is; those remain the existing `AssessmentLevel`
    components, `validator_independence_group`, and
    `validator_incentives_or_conflicts`, all orthogonal to this field.

    `FINANCING_OR_INVESTOR`'s exclusion from independent validation
    claims (`supported_dimensions`, `qualifies`) follows structurally
    from this category, never from a graded judgment — capital
    participation is definitionally not independent of the company's
    own success, regardless of `economic_exposure` or whether
    `validator_incentives_or_conflicts` happens to be populated."""

    CUSTOMER_OR_COMMERCIAL = "CUSTOMER_OR_COMMERCIAL"
    STRATEGIC_OR_TECHNICAL_PARTNER = "STRATEGIC_OR_TECHNICAL_PARTNER"
    FINANCING_OR_INVESTOR = "FINANCING_OR_INVESTOR"
    REGULATORY_OR_CERTIFICATION = "REGULATORY_OR_CERTIFICATION"
    UNCATEGORIZED = "UNCATEGORIZED"


class CommitmentStrength(Enum):
    """§35.2's own commitment ladder ("pilot < deployment < signed
    contract < non-cancellable commitment"), made checkable. Applies
    only to `CUSTOMER_OR_COMMERCIAL`/`STRATEGIC_OR_TECHNICAL_PARTNER`
    relationships (see the cross-invariant enforced in
    `ValidatorRelationship.__post_init__`) — `NOT_APPLICABLE` for every
    other category, never coerced onto the ladder; `UNKNOWN` when the
    ladder genuinely applies but has not been established, never
    defaulted to a rung."""

    EXPRESSED_INTEREST_OR_PASSIVE = "EXPRESSED_INTEREST_OR_PASSIVE"
    PILOT_OR_TRIAL = "PILOT_OR_TRIAL"
    DEPLOYMENT = "DEPLOYMENT"
    SIGNED_CONTRACT = "SIGNED_CONTRACT"
    NON_CANCELLABLE_COMMITMENT = "NON_CANCELLABLE_COMMITMENT"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    UNKNOWN = "UNKNOWN"


_COMMITMENT_LADDER_CATEGORIES = frozenset({RelationshipCategory.CUSTOMER_OR_COMMERCIAL, RelationshipCategory.STRATEGIC_OR_TECHNICAL_PARTNER})
_QUALIFYING_COMMITMENT_STRENGTHS = frozenset({CommitmentStrength.DEPLOYMENT, CommitmentStrength.SIGNED_CONTRACT, CommitmentStrength.NON_CANCELLABLE_COMMITMENT})
_COMMERCIAL_PROMOTION_COMMITMENT_STRENGTHS = frozenset({CommitmentStrength.SIGNED_CONTRACT, CommitmentStrength.NON_CANCELLABLE_COMMITMENT})


@dataclass(frozen=True)
class ValidatorRelationship:
    """One §9.1 validator relationship. Always fully populated whether or
    not identity, independence, or any component assessment could be
    established — `UNKNOWN`/`None` states are legitimate, auditable
    results, never silently upgraded to something more favorable.

    `source_ids` must be non-empty: "the engine must never convert a
    prestigious name into a strong validation conclusion without storing
    the underlying evidence" (§9.1) applies to every relationship, not
    only prestigious ones — there is no such thing as an evidence-free
    relationship record here.
    """

    relationship_id: str
    run_id: str
    methodology_version: str

    company_id: str
    security_id: Optional[str]

    validator_identity_status: ValidatorIdentityStatus
    validator_id: Optional[str]
    validator_type: Optional[str]
    validator_credibility: AssessmentLevel
    domain_relevance: AssessmentLevel

    relationship_type: str
    relationship_start: Optional[dt.date]
    relationship_end: Optional[dt.date]
    current_status: RelationshipCurrentStatus

    diligence_depth: AssessmentLevel
    economic_exposure: AssessmentLevel
    reputational_exposure: AssessmentLevel
    recency: AssessmentLevel
    evidence_directness: ClaimDirectness

    source_ids: tuple[str, ...]
    # §9.1: "An undisclosed/unnamed counterparty may still provide strong
    # economic validation when contractual terms are source-grounded."
    # Free text describing exactly what disclosed terms establish —
    # required whenever economic_exposure is rated HIGH (see
    # __post_init__), so a HIGH rating can never rest on unstated reasoning.
    economic_validation_evidence: Optional[str]

    # Validator independence — entirely separate from source independence
    # (see module docstring). None = not assessed; a shared value across
    # relationships = known-correlated (the same underlying counterparty);
    # a value unique to one relationship = independently established.
    # Round-2 correction: this value must originate from deterministic/
    # pre-vetted information only (a vetted `validator_id`, or a caller-
    # vetted `disclosed_validator_group_keys` selection resolved in
    # validation_analyst.py) — never raw LLM free text. There is no
    # constructor-level way to distinguish a vetted value from an unvetted
    # one here (this dataclass has no LLM awareness at all), which is
    # exactly why the trust boundary is enforced one layer up, in
    # validation_analyst.py's raw-output schema, not here.
    validator_independence_group: Optional[str]

    confidence: Optional[float]

    publicly_available_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    # docs/METHOD_CHANGE_RFC_EXTERNAL_VALIDATION_EVIDENCE_TAXONOMY.md
    # (approved, Revision 3): what KIND of relationship this is.
    # `relationship_category` is the primary classification;
    # `additional_relationship_categories` lets ONE relationship record
    # honestly carry more than one role (e.g. a counterparty who is
    # simultaneously a customer and an investor) WITHOUT a duplicate
    # relationship record — the RFC's explicit "do not create duplicate
    # relationship records merely because one validator plays multiple
    # roles" decision. Both default to the "not yet categorized" state
    # so every pre-existing construction site (this codebase's own
    # fixtures included) remains valid unchanged.
    relationship_category: RelationshipCategory = RelationshipCategory.UNCATEGORIZED
    additional_relationship_categories: tuple[RelationshipCategory, ...] = ()
    commitment_strength: CommitmentStrength = CommitmentStrength.NOT_APPLICABLE

    # §81.10: validation verifies reality; these fields keep relationship
    # ECONOMICS separate from reality-validation, so a relationship can be
    # simultaneously strong validation and poor economics without either
    # conclusion overwriting the other. All optional/defaulted — most
    # relationships will not have evidence for most of these.
    validator_incentives_or_conflicts: Optional[str] = None
    termination_rights: Optional[str] = None
    pricing_and_margin_economics: Optional[str] = None
    capex_or_working_capital_burden: Optional[str] = None
    customer_concentration: Optional[str] = None
    counterparty_credit_quality: Optional[str] = None
    exclusivity: Optional[str] = None
    exit_or_reversal_evidence: Optional[str] = None

    model_name: Optional[str] = None
    model_version: Optional[str] = None
    prompt_version: Optional[str] = None
    input_hash: Optional[str] = None
    latency_ms: Optional[float] = None
    token_usage: Optional[int] = None
    cost: Optional[float] = None

    def __post_init__(self) -> None:
        require_timezone_aware("publicly_available_at", self.publicly_available_at)
        require_timezone_aware("ingested_at", self.ingested_at)
        require_timezone_aware("recorded_at", self.recorded_at)
        if not isinstance(self.validator_identity_status, ValidatorIdentityStatus):
            raise ValueError(f"validator_identity_status must be a ValidatorIdentityStatus member, got {self.validator_identity_status!r}")
        if self.validator_identity_status is ValidatorIdentityStatus.NAMED:
            if not self.validator_id or not self.validator_id.strip():
                raise ValueError("validator_id must be a non-empty string when validator_identity_status is NAMED")
        else:
            if self.validator_id is not None:
                raise ValueError("validator_id must be None when validator_identity_status is UNDISCLOSED — no identity/prestige credit is possible without a name")
        for field_name, value in (
            ("validator_credibility", self.validator_credibility), ("domain_relevance", self.domain_relevance),
            ("diligence_depth", self.diligence_depth), ("economic_exposure", self.economic_exposure),
            ("reputational_exposure", self.reputational_exposure), ("recency", self.recency),
        ):
            if not isinstance(value, AssessmentLevel):
                raise ValueError(f"{field_name} must be an AssessmentLevel member, got {value!r}")
        if not isinstance(self.current_status, RelationshipCurrentStatus):
            raise ValueError(f"current_status must be a RelationshipCurrentStatus member, got {self.current_status!r}")
        if not isinstance(self.evidence_directness, ClaimDirectness):
            raise ValueError(f"evidence_directness must be a ClaimDirectness member, got {self.evidence_directness!r}")
        if not self.relationship_type or not self.relationship_type.strip():
            raise ValueError("relationship_type must be a non-empty string")
        object.__setattr__(self, "source_ids", tuple(self.source_ids))
        if not self.source_ids:
            raise ValueError(
                "source_ids must be non-empty — a validator relationship must be traceable to actual "
                "ResearchClaims/source evidence, never asserted without it (§9.1)"
            )
        if self.economic_exposure is AssessmentLevel.HIGH and (
            not self.economic_validation_evidence or not self.economic_validation_evidence.strip()
        ):
            raise ValueError(
                "economic_validation_evidence must be a non-empty string when economic_exposure is HIGH — a "
                "high rating can never rest on unstated reasoning (§9.1: 'never convert a prestigious name "
                "into a strong validation conclusion without storing the underlying evidence')"
            )
        if self.confidence is not None:
            if (
                not isinstance(self.confidence, (int, float))
                or isinstance(self.confidence, bool)
                or not math.isfinite(self.confidence)
                or not (0.0 <= self.confidence <= 1.0)
            ):
                raise ValueError(f"confidence must be None or a finite number in [0, 1], got {self.confidence!r}")

        if not isinstance(self.relationship_category, RelationshipCategory):
            raise ValueError(f"relationship_category must be a RelationshipCategory member, got {self.relationship_category!r}")
        object.__setattr__(self, "additional_relationship_categories", tuple(self.additional_relationship_categories))
        for category in self.additional_relationship_categories:
            if not isinstance(category, RelationshipCategory):
                raise ValueError(f"additional_relationship_categories entries must be RelationshipCategory members, got {category!r}")
        if self.relationship_category in self.additional_relationship_categories:
            raise ValueError(
                f"additional_relationship_categories must not repeat the primary relationship_category "
                f"({self.relationship_category!r})"
            )
        if RelationshipCategory.UNCATEGORIZED in self.additional_relationship_categories:
            raise ValueError("additional_relationship_categories must not contain UNCATEGORIZED")
        if len(set(self.additional_relationship_categories)) != len(self.additional_relationship_categories):
            raise ValueError(f"additional_relationship_categories must not contain duplicates, got {self.additional_relationship_categories!r}")

        if not isinstance(self.commitment_strength, CommitmentStrength):
            raise ValueError(f"commitment_strength must be a CommitmentStrength member, got {self.commitment_strength!r}")
        combined_categories = frozenset((self.relationship_category, *self.additional_relationship_categories))
        ladder_applies = bool(combined_categories & _COMMITMENT_LADDER_CATEGORIES)
        if ladder_applies and self.commitment_strength is CommitmentStrength.NOT_APPLICABLE:
            raise ValueError(
                "commitment_strength must not be NOT_APPLICABLE when relationship_category/"
                "additional_relationship_categories includes CUSTOMER_OR_COMMERCIAL or "
                "STRATEGIC_OR_TECHNICAL_PARTNER — the ladder always applies to those categories, even when its "
                "position is UNKNOWN"
            )
        if not ladder_applies and self.commitment_strength is not CommitmentStrength.NOT_APPLICABLE:
            raise ValueError(
                f"commitment_strength must be NOT_APPLICABLE when relationship_category/"
                f"additional_relationship_categories is {combined_categories!r} — the commitment ladder does not "
                "apply to FINANCING_OR_INVESTOR, REGULATORY_OR_CERTIFICATION, or UNCATEGORIZED"
            )

    @property
    def identity_known(self) -> bool:
        """Whether identity/prestige credit is even POSSIBLE here. `True`
        does not mean the validator IS credible — that is what
        `diligence_depth`/`economic_exposure`/etc. separately assess; a
        named-but-unsubstantiated validator remains weak evidence."""
        return self.validator_identity_status is ValidatorIdentityStatus.NAMED

    @property
    def combined_relationship_categories(self) -> frozenset[RelationshipCategory]:
        """The full set of roles this ONE relationship plays — its
        primary `relationship_category` plus any
        `additional_relationship_categories` — per
        docs/METHOD_CHANGE_RFC_EXTERNAL_VALIDATION_EVIDENCE_TAXONOMY.md's
        explicit "no duplicate relationship records for a validator
        playing multiple roles" decision."""
        return frozenset((self.relationship_category, *self.additional_relationship_categories))


def resolve_validator_independence_group(relationship: ValidatorRelationship) -> Optional[str]:
    """Resolve which independence-group key a relationship belongs to —
    or `None` if genuinely UNKNOWN. Two relationships sharing the SAME
    known `validator_id` are trivially the same entity (§9.1: "one
    counterparty acting as investor + customer + board observer is not
    three independent validators") — this is a structural fact, not an
    inference. An explicit `validator_independence_group` overrides this
    (e.g. two different-looking validator_ids later established, via
    caller-vetted evidence, as the same underlying counterparty) — but,
    per the round-2 correction, that value can only ever have been set
    from deterministic/pre-vetted information (see module docstring and
    validation_analyst.py's `disclosed_validator_group_keys`), never from
    unvetted LLM free text. Absent either signal, the relationship's
    independence is UNKNOWN — never assumed independent merely because two
    UNDISCLOSED counterparties look different, and never assumed merged
    merely because an unvetted process asserted a shared label."""
    if relationship.validator_independence_group is not None:
        return relationship.validator_independence_group
    if relationship.validator_identity_status is ValidatorIdentityStatus.NAMED:
        return relationship.validator_id
    return None


@dataclass(frozen=True)
class ValidatorIndependenceAssessment:
    """Structural partition of a set of relationships into known-
    independent validator families vs. unknowns — deliberately not a
    score. Mirrors `evidence_lineage.IndependenceAssessment`'s shape and
    conservatism (unknowns are never split into synthetic independent
    families) without sharing code, since this operates over validator
    identity, a completely separate axis from source/document lineage."""

    known_family_groups: Mapping[str, tuple[str, ...]]
    unknown_relationship_ids: tuple[str, ...]

    @property
    def known_family_count(self) -> int:
        return len(self.known_family_groups)


def assess_validator_independence(relationships: Sequence[ValidatorRelationship]) -> ValidatorIndependenceAssessment:
    groups: dict[str, list[str]] = {}
    unknown: list[str] = []
    for relationship in relationships:
        group = resolve_validator_independence_group(relationship)
        if group is None:
            unknown.append(relationship.relationship_id)
        else:
            groups.setdefault(group, []).append(relationship.relationship_id)
    return ValidatorIndependenceAssessment(
        known_family_groups=deep_freeze({key: tuple(ids) for key, ids in groups.items()}),
        unknown_relationship_ids=tuple(unknown),
    )


def assess_source_independence(
    lineage: EvidenceLineageRepository,
    claims: ResearchClaimRepository,
    relationships: Sequence[ValidatorRelationship],
    as_of: dt.datetime,
) -> IndependenceAssessment:
    """Pure composition over Phase 1's (round-2 corrected)
    `evidence_lineage.assess_independence` — the SOURCE-independence
    question, entirely separate from `assess_validator_independence`
    above. Never re-derives or duplicates that module's logic.

    `ValidatorRelationship.source_ids` are `ResearchClaim` ids (validated
    at storage time against a `ResearchClaimRepository`, matching every
    other Phase 5 role's evidence-reference convention) — not document
    ids. Evidence lineage is asserted at the document-version level (Phase
    1), so this function resolves each cited claim to the underlying
    `document_version_id`s in its own `supporting_evidence` before
    delegating to `evidence_lineage.assess_independence`. A claim with no
    resolvable document reference contributes nothing (there is nothing to
    look up); it is neither a family member nor an "unknown" document —
    absence of a claim reference is a different fact from an unresolved
    lineage assertion, and `assess_independence` operates over document
    ids either way.
    """
    document_ids: list[str] = []
    for relationship in relationships:
        for claim_id in relationship.source_ids:
            claim = claims.get(claim_id)
            if claim is None:
                continue
            document_ids.extend(reference.source_id for reference in claim.supporting_evidence)
    return assess_independence(lineage, document_ids, as_of)


class ValidatorRelationshipRepository(ABC):
    @abstractmethod
    def add(self, relationship: ValidatorRelationship) -> None: ...

    @abstractmethod
    def get(self, relationship_id: str) -> Optional[ValidatorRelationship]: ...

    @abstractmethod
    def research_as_of(self, company_id: str, as_of: dt.datetime) -> tuple[ValidatorRelationship, ...]: ...


class InMemoryValidatorRelationshipRepository(ValidatorRelationshipRepository):
    """Keyed by `relationship_id`: a permanent identity, no revision
    concept — a later identity disclosure or a status change is a NEW
    relationship record (a new `relationship_id`, its own later
    `publicly_available_at`), never a mutation of the old one. This is
    exactly what makes "never retroactively give historical runs
    information that was unavailable then" (§9.1) automatic: a query at
    an earlier `as_of` simply never sees a record whose own
    `publicly_available_at` is later."""

    def __init__(self, claims: ResearchClaimRepository) -> None:
        self._claims = claims
        self._store = AppendOnlyStore(key_fn=lambda r: r.relationship_id)
        self._by_id: dict[str, ValidatorRelationship] = {}

    def add(self, relationship: ValidatorRelationship) -> None:
        if relationship.relationship_id in self._by_id:
            raise ValueError(f"relationship_id {relationship.relationship_id!r} already exists; relationships are permanent")
        for source_id in relationship.source_ids:
            claim = self._claims.get(source_id)
            if claim is None:
                raise ValueError(
                    f"ValidatorRelationship {relationship.relationship_id!r} references source_id {source_id!r}, "
                    "which does not exist"
                )
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=relationship.publicly_available_at,
                dependent_recorded_at=relationship.recorded_at,
                dependency_publicly_available_at=claim.publicly_available_at,
                dependency_recorded_at=claim.recorded_at,
                dependent_label=f"ValidatorRelationship {relationship.relationship_id!r}",
                dependency_label=f"its cited claim {source_id!r}",
            )
        self._store.add(relationship)
        self._by_id[relationship.relationship_id] = relationship

    def get(self, relationship_id: str) -> Optional[ValidatorRelationship]:
        return self._by_id.get(relationship_id)

    def research_as_of(self, company_id: str, as_of: dt.datetime) -> tuple[ValidatorRelationship, ...]:
        return tuple(
            self._store.as_of_matching(as_of, AsOfMode.RESEARCH, lambda r: r.company_id == company_id)  # type: ignore[attr-defined]
        )


@dataclass(frozen=True)
class ExternalValidationAssessment:
    """The persisted, run-level envelope for one `ExternalValidationAnalyst.assess()`
    call. Exists solely to close a representational ambiguity: a validation
    run legitimately producing zero `ValidatorRelationship`s (nothing
    passed the evidence bar) is otherwise indistinguishable, after the
    transient `ValidationAssessmentResult` disappears, from the role never
    having been run at all. Later code (the Research Synthesizer) checks
    for the PRESENCE of one of these records — with `relationship_ids`
    possibly empty — to know "ASSESSED (zero findings)" rather than
    "NOT_ASSESSED".

    Deliberately minimal: references `relationship_ids` only, never
    duplicates a single `ValidatorRelationship` field. Rejected/malformed
    LLM items are NOT preserved here — they already have their own
    itemized audit trail via `ValidationAssessmentResult.rejected_relationships`
    at call time; this envelope's job is durable run-level auditability,
    not a second copy of the itemized review process.
    """

    assessment_id: str
    run_id: str
    methodology_version: str

    company_id: str
    security_id: Optional[str]

    relationship_ids: tuple[str, ...]
    unknowns: tuple[str, ...]

    as_of_time: dt.datetime
    detected_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    model_name: Optional[str] = None
    model_version: Optional[str] = None
    prompt_version: Optional[str] = None
    input_hash: Optional[str] = None
    latency_ms: Optional[float] = None
    token_usage: Optional[int] = None
    cost: Optional[float] = None

    def __post_init__(self) -> None:
        require_timezone_aware("as_of_time", self.as_of_time)
        require_timezone_aware("detected_at", self.detected_at)
        require_timezone_aware("ingested_at", self.ingested_at)
        require_timezone_aware("recorded_at", self.recorded_at)
        object.__setattr__(self, "relationship_ids", tuple(self.relationship_ids))
        object.__setattr__(self, "unknowns", tuple(self.unknowns))

    @property
    def relationship_count(self) -> int:
        return len(self.relationship_ids)


class ExternalValidationAssessmentRepository(ABC):
    @abstractmethod
    def add(self, assessment: ExternalValidationAssessment) -> None: ...

    @abstractmethod
    def get(self, assessment_id: str) -> Optional[ExternalValidationAssessment]: ...

    @abstractmethod
    def research_as_of(self, company_id: str, as_of: dt.datetime) -> tuple[ExternalValidationAssessment, ...]: ...


class InMemoryExternalValidationAssessmentRepository(ExternalValidationAssessmentRepository):
    """Keyed by permanent `assessment_id` — no revision concept, matching
    every other Phase 5 derived-analysis-object repository (a later,
    better-informed run is always a new record). Validates every
    `relationship_id` against the real, already-stored `ValidatorRelationship`
    it claims to summarize."""

    def __init__(self, relationships: ValidatorRelationshipRepository) -> None:
        self._relationships = relationships
        self._by_id: dict[str, ExternalValidationAssessment] = {}

    def add(self, assessment: ExternalValidationAssessment) -> None:
        if assessment.assessment_id in self._by_id:
            raise ValueError(f"assessment_id {assessment.assessment_id!r} already exists; assessments are permanent")
        for relationship_id in assessment.relationship_ids:
            relationship = self._relationships.get(relationship_id)
            if relationship is None:
                raise ValueError(
                    f"ExternalValidationAssessment {assessment.assessment_id!r} references relationship_id "
                    f"{relationship_id!r}, which does not exist"
                )
            if relationship.company_id != assessment.company_id:
                raise ValueError(
                    f"ExternalValidationAssessment {assessment.assessment_id!r} (company {assessment.company_id!r}) "
                    f"references relationship {relationship_id!r} belonging to company {relationship.company_id!r}"
                )
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=assessment.as_of_time,
                dependent_recorded_at=assessment.recorded_at,
                dependency_publicly_available_at=relationship.publicly_available_at,
                dependency_recorded_at=relationship.recorded_at,
                dependent_label=f"ExternalValidationAssessment {assessment.assessment_id!r}",
                dependency_label=f"its referenced relationship {relationship_id!r}",
            )
        self._by_id[assessment.assessment_id] = assessment

    def get(self, assessment_id: str) -> Optional[ExternalValidationAssessment]:
        return self._by_id.get(assessment_id)

    def research_as_of(self, company_id: str, as_of: dt.datetime) -> tuple[ExternalValidationAssessment, ...]:
        return tuple(
            a for a in self._by_id.values() if a.company_id == company_id and a.as_of_time <= as_of
        )


class ValidationDimension(Enum):
    """What PROPOSITION a piece of validation evidence actually
    supports, per
    docs/METHOD_CHANGE_RFC_EXTERNAL_VALIDATION_EVIDENCE_TAXONOMY.md
    (approved, Revision 3) — never a new stored field, always a pure,
    deterministic derivation from `relationship_category`/
    `additional_relationship_categories`/`commitment_strength`
    (`supported_dimensions`, below). Exists specifically so that
    heterogeneous evidence (e.g. a regulatory certification and a
    technical partnership) is never silently collapsed into one
    generic "strong validation" reading: a regulator and a technical
    partner say nothing, on their own or combined, about
    `COMMERCIAL_DEMAND`.

    `FINANCING_CAPITAL` is tracked for visibility and for cross-
    reference with `SurvivalAssessment`'s own financing dimensions
    (§35.1) only — its computed `ValidationState` (see
    `resolve_validation_profile`) must never be read as satisfying an
    "independent validation" claim under §35.3, regardless of how
    strong it computes to be."""

    COMMERCIAL_DEMAND = "COMMERCIAL_DEMAND"
    TECHNICAL_PRODUCT = "TECHNICAL_PRODUCT"
    REGULATORY_CERTIFICATION = "REGULATORY_CERTIFICATION"
    FINANCING_CAPITAL = "FINANCING_CAPITAL"


def supported_dimensions(relationship: ValidatorRelationship) -> frozenset[ValidationDimension]:
    """Pure, total function of a relationship's already-approved
    category/commitment-strength fields — no new evidence, no new
    stored field. `FINANCING_OR_INVESTOR` maps ONLY to
    `FINANCING_CAPITAL`, in every position (primary or additional) and
    regardless of what else co-occurs with it on the same relationship
    — this is what makes "financing/investor evidence must not
    silently become commercial validation" a structural fact rather
    than something the aggregation step has to remember to enforce.
    `UNCATEGORIZED` supports nothing."""
    categories = relationship.combined_relationship_categories
    dimensions: set[ValidationDimension] = set()
    if RelationshipCategory.CUSTOMER_OR_COMMERCIAL in categories:
        dimensions.add(ValidationDimension.COMMERCIAL_DEMAND)
    if RelationshipCategory.STRATEGIC_OR_TECHNICAL_PARTNER in categories:
        dimensions.add(ValidationDimension.TECHNICAL_PRODUCT)
        if relationship.commitment_strength in _COMMERCIAL_PROMOTION_COMMITMENT_STRENGTHS:
            dimensions.add(ValidationDimension.COMMERCIAL_DEMAND)
    if RelationshipCategory.REGULATORY_OR_CERTIFICATION in categories:
        dimensions.add(ValidationDimension.REGULATORY_CERTIFICATION)
    if RelationshipCategory.FINANCING_OR_INVESTOR in categories:
        dimensions.add(ValidationDimension.FINANCING_CAPITAL)
    return frozenset(dimensions)


def qualifies(relationship: ValidatorRelationship, dimension: ValidationDimension) -> bool:
    """The evidentiary bar a relationship must clear before it counts
    toward a SPECIFIC `ValidationDimension`'s `ValidationState`, per
    docs/METHOD_CHANGE_RFC_EXTERNAL_VALIDATION_EVIDENCE_TAXONOMY.md §H
    (approved). Deliberately parameterized by `dimension`, not evaluated
    once per relationship: a relationship that plays more than one role
    (§C) must not have a qualifying COMMERCIAL_DEMAND role "launder"
    qualification for its FINANCING_CAPITAL role, or vice versa — each
    dimension's qualification is judged on its own evidentiary merits.

    `dimension = FINANCING_CAPITAL` never qualifies, unconditionally —
    this is the mechanical, structural form of "financing/investor
    evidence must not silently become commercial validation": it holds
    even for a relationship that ALSO carries a genuinely qualifying
    `CUSTOMER_OR_COMMERCIAL`/etc. role in `additional_relationship_categories`
    (§C's "one relationship, one record, multiple roles" case) — that
    other role may still qualify for ITS OWN dimension, but never lets
    the financing role piggyback on it.

    Every remaining condition is a categorical, threshold-free fact
    except `domain_relevance`, the RFC's one explicitly flagged graded
    floor (locked to `{MEDIUM, HIGH}` per the approved decisions). A
    relationship that fails this check is not thereby negative evidence
    for `dimension` — it simply does not count as CURRENT, categorical,
    independent validation strength for it; it remains fully visible
    and stored (§E/§F of the RFC)."""
    if dimension not in supported_dimensions(relationship):
        return False
    if dimension is ValidationDimension.FINANCING_CAPITAL:
        return False
    if relationship.current_status is not RelationshipCurrentStatus.ACTIVE:
        return False
    if relationship.evidence_directness is not ClaimDirectness.DIRECT:
        return False
    if relationship.domain_relevance not in (AssessmentLevel.MEDIUM, AssessmentLevel.HIGH):
        return False
    if dimension in (ValidationDimension.COMMERCIAL_DEMAND, ValidationDimension.TECHNICAL_PRODUCT):
        if relationship.commitment_strength not in _QUALIFYING_COMMITMENT_STRENGTHS:
            return False
    return True


class ValidationState(Enum):
    """The five-value state Phase 8's Validated-Asymmetry classifier
    needs, per
    docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md and
    docs/METHOD_CHANGE_RFC_EXTERNAL_VALIDATION_EVIDENCE_TAXONOMY.md.
    Computed once PER `ValidationDimension` by `resolve_validation_profile`
    — never collapsed into one flat, cross-dimension value. `NOT_ASSESSED`
    and `ASSESSED_ZERO_RELATIONSHIPS` are both legitimate non-negative
    outcomes, kept structurally distinct from `WEAK` (assessed, and what
    was found did not clear `qualifies()`) — never merged, matching the
    same NOT_ASSESSED-vs-ASSESSED_NO_FINDINGS distinction
    `ExternalValidationAssessment` already preserves at the component
    level."""

    NOT_ASSESSED = "NOT_ASSESSED"
    ASSESSED_ZERO_RELATIONSHIPS = "ASSESSED_ZERO_RELATIONSHIPS"
    WEAK = "WEAK"
    MEANINGFUL_SINGLE_SOURCE = "MEANINGFUL_SINGLE_SOURCE"
    MEANINGFUL_MULTI_SOURCE = "MEANINGFUL_MULTI_SOURCE"


@dataclass(frozen=True)
class ExternalValidationProfile:
    """The per-dimension validation-evidence profile for one company/
    security as of one time — deliberately NOT a single collapsed
    value. `financing_capital` is present for visibility/cross-
    reference only; consumers (the Phase 8 classifier, in particular)
    must never read it as satisfying an "independent validation" claim
    (see `ValidationDimension.FINANCING_CAPITAL`'s own docstring).
    `contributing_relationship_ids` preserves, per dimension, exactly
    which relationships were candidates for it (whether or not they
    individually qualified) — evidence from different dimensions
    remains visible and traceable, never interchangeable."""

    commercial_demand: ValidationState
    technical_product: ValidationState
    regulatory_certification: ValidationState
    financing_capital: ValidationState
    contributing_relationship_ids: Mapping[ValidationDimension, tuple[str, ...]]

    def __post_init__(self) -> None:
        for field_name, value in (
            ("commercial_demand", self.commercial_demand), ("technical_product", self.technical_product),
            ("regulatory_certification", self.regulatory_certification), ("financing_capital", self.financing_capital),
        ):
            if not isinstance(value, ValidationState):
                raise ValueError(f"{field_name} must be a ValidationState member, got {value!r}")
        object.__setattr__(
            self, "contributing_relationship_ids",
            deep_freeze({dimension: tuple(ids) for dimension, ids in self.contributing_relationship_ids.items()}),
        )

    def for_dimension(self, dimension: ValidationDimension) -> ValidationState:
        return {
            ValidationDimension.COMMERCIAL_DEMAND: self.commercial_demand,
            ValidationDimension.TECHNICAL_PRODUCT: self.technical_product,
            ValidationDimension.REGULATORY_CERTIFICATION: self.regulatory_certification,
            ValidationDimension.FINANCING_CAPITAL: self.financing_capital,
        }[dimension]


def _resolve_dimension_state(
    dimension: ValidationDimension, assessment: Optional[ExternalValidationAssessment],
    relationships: Sequence[ValidatorRelationship],
) -> tuple[ValidationState, tuple[str, ...]]:
    if assessment is None:
        return ValidationState.NOT_ASSESSED, ()
    candidates = [r for r in relationships if dimension in supported_dimensions(r)]
    if not candidates:
        return ValidationState.ASSESSED_ZERO_RELATIONSHIPS, ()
    qualifying_relationships = [r for r in candidates if qualifies(r, dimension)]
    contributing_ids = tuple(r.relationship_id for r in candidates)
    if not qualifying_relationships:
        return ValidationState.WEAK, contributing_ids
    independence = assess_validator_independence(qualifying_relationships)
    if len(independence.known_family_groups) >= 2:
        return ValidationState.MEANINGFUL_MULTI_SOURCE, contributing_ids
    return ValidationState.MEANINGFUL_SINGLE_SOURCE, contributing_ids


def resolve_validation_profile(
    assessment: Optional[ExternalValidationAssessment], relationships: Sequence[ValidatorRelationship],
) -> ExternalValidationProfile:
    """The deterministic aggregation from `ValidatorRelationship`
    records into every `ValidationState` Phase 8 needs, per
    docs/METHOD_CHANGE_RFC_EXTERNAL_VALIDATION_EVIDENCE_TAXONOMY.md
    (approved, Revision 3). `relationships` must already be resolved
    from `assessment.relationship_ids` by the caller (mirroring
    `assess_validator_independence`/`assess_source_independence`'s own
    "caller supplies real objects, this function performs no repository
    lookups" convention) — `assessment=None` means the External
    Validation component was never run at all, distinct from an
    assessment whose `relationship_ids` happens to be empty.

    No cross-dimension promotion of any kind: each dimension's
    `ValidationState` is computed strictly from relationships that
    themselves support that dimension (`supported_dimensions`) and
    independently clear `qualifies()` — two single-source dimensions
    are never combined into a multi-source reading for either one, and
    `financing_capital`'s state, however strong, is never allowed to
    stand in for any of the other three."""
    per_dimension = {
        dimension: _resolve_dimension_state(dimension, assessment, relationships)
        for dimension in ValidationDimension
    }
    return ExternalValidationProfile(
        commercial_demand=per_dimension[ValidationDimension.COMMERCIAL_DEMAND][0],
        technical_product=per_dimension[ValidationDimension.TECHNICAL_PRODUCT][0],
        regulatory_certification=per_dimension[ValidationDimension.REGULATORY_CERTIFICATION][0],
        financing_capital=per_dimension[ValidationDimension.FINANCING_CAPITAL][0],
        contributing_relationship_ids={dimension: ids for dimension, (_, ids) in per_dimension.items()},
    )
