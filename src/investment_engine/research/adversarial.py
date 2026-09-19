"""The Adversarial Analyst's typed output contract, per
docs/ENGINE_SPEC.md §33.4. See adversarial_analyst.py for the role itself
(the LLM/deterministic pipeline that produces these objects); this module
is the schema only.

§33.4's core principle: this role does NOT write a generic bear case. It
attacks SPECIFIC reasoning links — a validated `CausalEdge` from an
already-stored `CausalAnalysis` (Phase 5's Causal Analyst, §26/§27). Every
`AdversarialChallenge` carries an exact `target_causal_analysis_id` /
`target_edge_id` pair; there is no company-level "why this might not work"
free-for-all field anywhere in this schema.

It never mutates the `CausalAnalysis` it attacks. `CausalAnalysis`/
`CausalEdge` are frozen dataclasses already (causal.py) — there is no
code path here that could alter one even if this module wanted to. A
challenge is a wholly separate, additional object; the original edge's
own `confidence`/`evidence_ids`/`contradictory_evidence_ids` are never
touched. A later Research Synthesizer sees BOTH the original edge and its
challenges side by side and preserves the disagreement (§33.4) — nothing
in this module resolves it.

Evidence-backed vs. hypothetical is a STRUCTURAL distinction
(`ChallengeEvidenceStatus`), not a matter of how confidently the prose
reads: `EVIDENCE_BACKED` requires at least one real, explicitly-supplied
`ResearchClaim` in `supporting_evidence_claim_ids` (enforced in
`__post_init__`, mirroring `CausalEdge`'s "zero evidence is not a
validated link" rule); an unsubstantiated "maybe X happens" can only ever
be stored as `UNVERIFIED_HYPOTHESIS`. `adversarial_analyst.py` never lets
a challenge silently keep an `EVIDENCE_BACKED` label after its cited
evidence is filtered away for being invented — it downgrades to
`UNVERIFIED_HYPOTHESIS` instead (the same "downgrade, don't crash"
pattern the Causal/Expectations/Survival slices already established).

The adversarial role can itself be wrong: `contradictory_to_challenge_claim_ids`
preserves evidence that WEAKENS a challenge (i.e. evidence favorable to
the ORIGINAL thesis) — this is a separate list from
`supporting_evidence_claim_ids` (evidence FOR the challenge), exactly
mirroring `CausalEdge.evidence_ids`/`contradictory_evidence_ids`'s shape,
now applied one level up, to the challenge itself. Nothing in this module
systematically drops evidence favorable to the original thesis — the
goal is calibration, not maximum pessimism (§33.4 kickoff instruction).

Prior-role context (`ExpectationsInterpretation`, `ValidatorRelationship`,
`SurvivalAssessment`) is referenced by id only, never recomputed and
never duplicated: there is no implied-growth number, no validator
assessment level, and no survival dimension anywhere on
`AdversarialChallenge` — a reader follows the reference to the immutable
source object, exactly like `ExpectationsInterpretation`'s own
`expectations_gap_id` reference convention.
"""

from __future__ import annotations

import datetime as dt
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, require_timezone_aware
from investment_engine.research.causal import CausalAnalysisRepository
from investment_engine.research.claims import ResearchClaimRepository
from investment_engine.research.expectations import ExpectationsInterpretationRepository
from investment_engine.research.survival import SurvivalAssessmentRepository
from investment_engine.research.validation import ValidatorRelationshipRepository


class ChallengeType(Enum):
    """A small, closed vocabulary (kickoff's explicit "do not invent a
    huge ontology" instruction) covering the attack shapes §26/§27's
    causal chain (OBSERVED CHANGE -> CAUSE -> PERSISTENCE -> OPERATING
    DRIVER -> FINANCIAL TRANSMISSION -> FUTURE STATE) actually admits."""

    EVIDENCE_WEAKNESS = "EVIDENCE_WEAKNESS"
    ALTERNATIVE_CAUSE = "ALTERNATIVE_CAUSE"
    PERSISTENCE_CHALLENGE = "PERSISTENCE_CHALLENGE"
    TRANSMISSION_CHALLENGE = "TRANSMISSION_CHALLENGE"
    ASSUMPTION_FAILURE = "ASSUMPTION_FAILURE"
    CONTRADICTORY_EVIDENCE = "CONTRADICTORY_EVIDENCE"


class ChallengeEvidenceStatus(Enum):
    """The structural distinction §33.4 requires between a real attack and
    rhetoric: "maybe competition gets worse" with no evidence must never
    become an `EVIDENCE_BACKED` contradiction — it may only ever be an
    honestly-labeled `UNVERIFIED_HYPOTHESIS`."""

    EVIDENCE_BACKED = "EVIDENCE_BACKED"
    UNVERIFIED_HYPOTHESIS = "UNVERIFIED_HYPOTHESIS"


def context_association_mismatch_reason(
    *, context_company_id: str, context_security_id: Optional[str],
    target_company_id: str, target_security_id: Optional[str], context_label: str,
) -> Optional[str]:
    """Shared association check for every kind of prior-role context this
    role may reference (`ExpectationsInterpretation`, `ValidatorRelationship`,
    `SurvivalAssessment`) — company_id must match exactly; security_id must
    match only when both sides actually know it. Used both eagerly (in
    `adversarial_analyst.py`, before any semantic call) and again at
    repository storage time as defense-in-depth. Returns `None` when
    association is confirmed."""
    if context_company_id != target_company_id:
        return f"{context_label}'s company_id {context_company_id!r} does not match the target's company_id {target_company_id!r}"
    if context_security_id is not None and target_security_id is not None and context_security_id != target_security_id:
        return f"{context_label}'s security_id {context_security_id!r} does not match the target's security_id {target_security_id!r}"
    return None


@dataclass(frozen=True)
class AdversarialChallenge:
    """One §33.4 attack on one specific `CausalEdge`. Always fully
    populated; there is no partial/draft state. `challenge_text` is the
    narrative attack; `challenged_assumption` names, specifically, what
    the original edge assumed that this challenge disputes — the kickoff's
    explicit "which exact assumption can fail" question, made a required
    field rather than left implicit in prose.
    """

    challenge_id: str
    run_id: str
    methodology_version: str

    company_id: str
    security_id: Optional[str]

    target_causal_analysis_id: str
    target_edge_id: str

    challenge_type: ChallengeType
    challenge_text: str
    challenged_assumption: str
    alternative_explanation: Optional[str]

    evidence_status: ChallengeEvidenceStatus
    supporting_evidence_claim_ids: tuple[str, ...]
    contradictory_to_challenge_claim_ids: tuple[str, ...]

    # Prior-role context — references only, never recomputed/duplicated.
    referenced_expectations_interpretation_id: Optional[str]
    referenced_validator_relationship_ids: tuple[str, ...]
    referenced_survival_assessment_id: Optional[str]

    falsification_condition: Optional[str]
    unresolved_questions: tuple[str, ...]
    confidence: Optional[float]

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
        if not isinstance(self.challenge_type, ChallengeType):
            raise ValueError(f"challenge_type must be a ChallengeType member, got {self.challenge_type!r}")
        if not isinstance(self.evidence_status, ChallengeEvidenceStatus):
            raise ValueError(f"evidence_status must be a ChallengeEvidenceStatus member, got {self.evidence_status!r}")
        if not self.challenge_text or not self.challenge_text.strip():
            raise ValueError("challenge_text must be a non-empty string")
        if not self.challenged_assumption or not self.challenged_assumption.strip():
            raise ValueError("challenged_assumption must be a non-empty string")
        if self.alternative_explanation is not None and not self.alternative_explanation.strip():
            raise ValueError("alternative_explanation must be a non-empty string when present, or None")
        if not self.target_causal_analysis_id or not self.target_edge_id:
            raise ValueError("target_causal_analysis_id and target_edge_id are both required")

        object.__setattr__(self, "supporting_evidence_claim_ids", tuple(self.supporting_evidence_claim_ids))
        object.__setattr__(self, "contradictory_to_challenge_claim_ids", tuple(self.contradictory_to_challenge_claim_ids))
        object.__setattr__(self, "referenced_validator_relationship_ids", tuple(self.referenced_validator_relationship_ids))
        object.__setattr__(self, "unresolved_questions", tuple(self.unresolved_questions))

        if self.evidence_status is ChallengeEvidenceStatus.EVIDENCE_BACKED and not self.supporting_evidence_claim_ids:
            raise ValueError(
                "evidence_status=EVIDENCE_BACKED requires at least one supporting_evidence_claim_id — a "
                "challenge with no supporting evidence is an unverified hypothesis, not a validated "
                "contradiction (§33.4)"
            )
        if self.confidence is not None:
            if (
                not isinstance(self.confidence, (int, float))
                or isinstance(self.confidence, bool)
                or not math.isfinite(self.confidence)
                or not (0.0 <= self.confidence <= 1.0)
            ):
                raise ValueError(f"confidence must be None or a finite number in [0, 1], got {self.confidence!r}")


class AdversarialChallengeRepository(ABC):
    @abstractmethod
    def add(self, challenge: AdversarialChallenge) -> None: ...

    @abstractmethod
    def get(self, challenge_id: str) -> Optional[AdversarialChallenge]: ...

    @abstractmethod
    def for_causal_analysis(self, target_causal_analysis_id: str) -> tuple[AdversarialChallenge, ...]: ...


class InMemoryAdversarialChallengeRepository(AdversarialChallengeRepository):
    """Keyed by permanent `challenge_id` — no revision concept, matching
    every other Phase 5 derived-analysis-object repository. Validates the
    target edge, every cited claim, and every prior-role context reference
    against the real objects they claim to describe; this is the actual
    enforcement boundary — `AdversarialAnalyst` (adversarial_analyst.py)
    is simply the path that always satisfies it.
    """

    def __init__(
        self,
        claims: ResearchClaimRepository,
        causal_analyses: CausalAnalysisRepository,
        expectations_interpretations: ExpectationsInterpretationRepository,
        validator_relationships: ValidatorRelationshipRepository,
        survival_assessments: SurvivalAssessmentRepository,
    ) -> None:
        self._claims = claims
        self._causal_analyses = causal_analyses
        self._expectations_interpretations = expectations_interpretations
        self._validator_relationships = validator_relationships
        self._survival_assessments = survival_assessments
        self._by_id: dict[str, AdversarialChallenge] = {}

    def add(self, challenge: AdversarialChallenge) -> None:
        if challenge.challenge_id in self._by_id:
            raise ValueError(f"challenge_id {challenge.challenge_id!r} already exists; challenges are permanent")

        causal_analysis = self._causal_analyses.get(challenge.target_causal_analysis_id)
        if causal_analysis is None:
            raise ValueError(
                f"AdversarialChallenge {challenge.challenge_id!r} targets CausalAnalysis "
                f"{challenge.target_causal_analysis_id!r}, which does not exist"
            )
        if causal_analysis.company_id != challenge.company_id:
            raise ValueError(
                f"AdversarialChallenge {challenge.challenge_id!r} (company {challenge.company_id!r}) targets "
                f"CausalAnalysis {challenge.target_causal_analysis_id!r} belonging to company "
                f"{causal_analysis.company_id!r} — a challenge can never target an unrelated company's analysis"
            )
        valid_edge_ids = {edge.edge_id for cause in causal_analysis.possible_causes for edge in cause.edges}
        if challenge.target_edge_id not in valid_edge_ids:
            raise ValueError(
                f"AdversarialChallenge {challenge.challenge_id!r} targets edge_id {challenge.target_edge_id!r}, "
                f"which does not exist in CausalAnalysis {challenge.target_causal_analysis_id!r}"
            )
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=challenge.as_of_time,
            dependent_recorded_at=challenge.recorded_at,
            dependency_publicly_available_at=causal_analysis.as_of_time,
            dependency_recorded_at=causal_analysis.recorded_at,
            dependent_label=f"AdversarialChallenge {challenge.challenge_id!r}",
            dependency_label=f"its targeted CausalAnalysis {challenge.target_causal_analysis_id!r}",
        )

        for claim_id in (*challenge.supporting_evidence_claim_ids, *challenge.contradictory_to_challenge_claim_ids):
            claim = self._claims.get(claim_id)
            if claim is None:
                raise ValueError(f"AdversarialChallenge {challenge.challenge_id!r} references claim_id {claim_id!r}, which does not exist")
            if claim.company_id is not None and claim.company_id != challenge.company_id:
                raise ValueError(
                    f"AdversarialChallenge {challenge.challenge_id!r} (company {challenge.company_id!r}) references "
                    f"claim {claim_id!r} belonging to company {claim.company_id!r}"
                )
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=challenge.as_of_time,
                dependent_recorded_at=challenge.recorded_at,
                dependency_publicly_available_at=claim.publicly_available_at,
                dependency_recorded_at=claim.recorded_at,
                dependent_label=f"AdversarialChallenge {challenge.challenge_id!r}",
                dependency_label=f"its cited claim {claim_id!r}",
            )

        if challenge.referenced_expectations_interpretation_id is not None:
            interpretation = self._expectations_interpretations.get(challenge.referenced_expectations_interpretation_id)
            if interpretation is None:
                raise ValueError(
                    f"AdversarialChallenge {challenge.challenge_id!r} references ExpectationsInterpretation "
                    f"{challenge.referenced_expectations_interpretation_id!r}, which does not exist"
                )
            mismatch = context_association_mismatch_reason(
                context_company_id=interpretation.company_id, context_security_id=interpretation.security_id,
                target_company_id=challenge.company_id, target_security_id=challenge.security_id,
                context_label=f"ExpectationsInterpretation {interpretation.interpretation_id!r}",
            )
            if mismatch is not None:
                raise ValueError(f"AdversarialChallenge {challenge.challenge_id!r}: {mismatch}")
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=challenge.as_of_time,
                dependent_recorded_at=challenge.recorded_at,
                dependency_publicly_available_at=interpretation.as_of_time,
                dependency_recorded_at=interpretation.recorded_at,
                dependent_label=f"AdversarialChallenge {challenge.challenge_id!r}",
                dependency_label=f"its referenced ExpectationsInterpretation {interpretation.interpretation_id!r}",
            )

        for relationship_id in challenge.referenced_validator_relationship_ids:
            relationship = self._validator_relationships.get(relationship_id)
            if relationship is None:
                raise ValueError(
                    f"AdversarialChallenge {challenge.challenge_id!r} references validator relationship "
                    f"{relationship_id!r}, which does not exist"
                )
            mismatch = context_association_mismatch_reason(
                context_company_id=relationship.company_id, context_security_id=relationship.security_id,
                target_company_id=challenge.company_id, target_security_id=challenge.security_id,
                context_label=f"ValidatorRelationship {relationship.relationship_id!r}",
            )
            if mismatch is not None:
                raise ValueError(f"AdversarialChallenge {challenge.challenge_id!r}: {mismatch}")
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=challenge.as_of_time,
                dependent_recorded_at=challenge.recorded_at,
                dependency_publicly_available_at=relationship.publicly_available_at,
                dependency_recorded_at=relationship.recorded_at,
                dependent_label=f"AdversarialChallenge {challenge.challenge_id!r}",
                dependency_label=f"its referenced validator relationship {relationship_id!r}",
            )

        if challenge.referenced_survival_assessment_id is not None:
            survival_assessment = self._survival_assessments.get(challenge.referenced_survival_assessment_id)
            if survival_assessment is None:
                raise ValueError(
                    f"AdversarialChallenge {challenge.challenge_id!r} references SurvivalAssessment "
                    f"{challenge.referenced_survival_assessment_id!r}, which does not exist"
                )
            mismatch = context_association_mismatch_reason(
                context_company_id=survival_assessment.company_id, context_security_id=survival_assessment.security_id,
                target_company_id=challenge.company_id, target_security_id=challenge.security_id,
                context_label=f"SurvivalAssessment {survival_assessment.assessment_id!r}",
            )
            if mismatch is not None:
                raise ValueError(f"AdversarialChallenge {challenge.challenge_id!r}: {mismatch}")
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=challenge.as_of_time,
                dependent_recorded_at=challenge.recorded_at,
                dependency_publicly_available_at=survival_assessment.as_of_time,
                dependency_recorded_at=survival_assessment.recorded_at,
                dependent_label=f"AdversarialChallenge {challenge.challenge_id!r}",
                dependency_label=f"its referenced SurvivalAssessment {survival_assessment.assessment_id!r}",
            )

        self._by_id[challenge.challenge_id] = challenge

    def get(self, challenge_id: str) -> Optional[AdversarialChallenge]:
        return self._by_id.get(challenge_id)

    def for_causal_analysis(self, target_causal_analysis_id: str) -> tuple[AdversarialChallenge, ...]:
        return tuple(c for c in self._by_id.values() if c.target_causal_analysis_id == target_causal_analysis_id)


@dataclass(frozen=True)
class AdversarialAssessment:
    """The persisted, run-level envelope for one `AdversarialAnalyst.challenge()`
    call. Exists solely to close a representational ambiguity: an
    adversarial run legitimately producing zero `AdversarialChallenge`s (no
    genuine vulnerability found) is otherwise indistinguishable, after the
    transient `AdversarialAnalysisResult` disappears, from the role never
    having been run at all. The Research Synthesizer checks for the
    PRESENCE of one of these records — with `challenge_ids` possibly
    empty — to know "ASSESSED (zero findings)" rather than "NOT_ASSESSED".

    Deliberately minimal: references `challenge_ids` only, never
    duplicates a single `AdversarialChallenge` field. Rejected/malformed
    LLM items are NOT preserved here — they already have their own
    itemized audit trail via `AdversarialAnalysisResult.rejected_items` at
    call time; this envelope's job is durable run-level auditability, not
    a second copy of the itemized review process.
    """

    assessment_id: str
    run_id: str
    methodology_version: str

    company_id: str
    security_id: Optional[str]
    target_causal_analysis_id: str

    challenge_ids: tuple[str, ...]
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
        object.__setattr__(self, "challenge_ids", tuple(self.challenge_ids))
        object.__setattr__(self, "unknowns", tuple(self.unknowns))

    @property
    def challenge_count(self) -> int:
        return len(self.challenge_ids)


class AdversarialAssessmentRepository(ABC):
    @abstractmethod
    def add(self, assessment: AdversarialAssessment) -> None: ...

    @abstractmethod
    def get(self, assessment_id: str) -> Optional[AdversarialAssessment]: ...

    @abstractmethod
    def for_causal_analysis(self, target_causal_analysis_id: str) -> tuple[AdversarialAssessment, ...]: ...


class InMemoryAdversarialAssessmentRepository(AdversarialAssessmentRepository):
    """Keyed by permanent `assessment_id` — no revision concept, matching
    every other Phase 5 derived-analysis-object repository. Validates
    `target_causal_analysis_id` against a real `CausalAnalysis` and every
    `challenge_id` against a real, already-stored `AdversarialChallenge`."""

    def __init__(self, challenges: AdversarialChallengeRepository, causal_analyses: CausalAnalysisRepository) -> None:
        self._challenges = challenges
        self._causal_analyses = causal_analyses
        self._by_id: dict[str, AdversarialAssessment] = {}

    def add(self, assessment: AdversarialAssessment) -> None:
        if assessment.assessment_id in self._by_id:
            raise ValueError(f"assessment_id {assessment.assessment_id!r} already exists; assessments are permanent")

        causal_analysis = self._causal_analyses.get(assessment.target_causal_analysis_id)
        if causal_analysis is None:
            raise ValueError(
                f"AdversarialAssessment {assessment.assessment_id!r} targets CausalAnalysis "
                f"{assessment.target_causal_analysis_id!r}, which does not exist"
            )
        if causal_analysis.company_id != assessment.company_id:
            raise ValueError(
                f"AdversarialAssessment {assessment.assessment_id!r} (company {assessment.company_id!r}) targets "
                f"CausalAnalysis {assessment.target_causal_analysis_id!r} belonging to company "
                f"{causal_analysis.company_id!r}"
            )
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=assessment.as_of_time,
            dependent_recorded_at=assessment.recorded_at,
            dependency_publicly_available_at=causal_analysis.as_of_time,
            dependency_recorded_at=causal_analysis.recorded_at,
            dependent_label=f"AdversarialAssessment {assessment.assessment_id!r}",
            dependency_label=f"its targeted CausalAnalysis {assessment.target_causal_analysis_id!r}",
        )

        for challenge_id in assessment.challenge_ids:
            challenge = self._challenges.get(challenge_id)
            if challenge is None:
                raise ValueError(
                    f"AdversarialAssessment {assessment.assessment_id!r} references challenge_id "
                    f"{challenge_id!r}, which does not exist"
                )
            if challenge.target_causal_analysis_id != assessment.target_causal_analysis_id:
                raise ValueError(
                    f"AdversarialAssessment {assessment.assessment_id!r} references challenge {challenge_id!r}, "
                    f"which targets a different CausalAnalysis ({challenge.target_causal_analysis_id!r})"
                )
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=assessment.as_of_time,
                dependent_recorded_at=assessment.recorded_at,
                dependency_publicly_available_at=challenge.as_of_time,
                dependency_recorded_at=challenge.recorded_at,
                dependent_label=f"AdversarialAssessment {assessment.assessment_id!r}",
                dependency_label=f"its referenced challenge {challenge_id!r}",
            )

        self._by_id[assessment.assessment_id] = assessment

    def get(self, assessment_id: str) -> Optional[AdversarialAssessment]:
        return self._by_id.get(assessment_id)

    def for_causal_analysis(self, target_causal_analysis_id: str) -> tuple[AdversarialAssessment, ...]:
        return tuple(a for a in self._by_id.values() if a.target_causal_analysis_id == target_causal_analysis_id)
