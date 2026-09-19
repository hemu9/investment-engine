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

    @property
    def identity_known(self) -> bool:
        """Whether identity/prestige credit is even POSSIBLE here. `True`
        does not mean the validator IS credible — that is what
        `diligence_depth`/`economic_exposure`/etc. separately assess; a
        named-but-unsubstantiated validator remains weak evidence."""
        return self.validator_identity_status is ValidatorIdentityStatus.NAMED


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
