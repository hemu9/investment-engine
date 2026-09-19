"""The Research Synthesizer's typed output contract, per
docs/ENGINE_SPEC.md §33.5. See research_synthesizer.py for the role
itself; this module is the schema only.

§33.5's core principle: "Combines validated structured outputs. Does not
trade." This is the FINAL Phase 5 role — it assembles what the prior six
roles (Evidence Extractor, Causal Analyst, Expectations Analyst, External
Validation Analyst, Survival / Reality Assessor, Adversarial Analyst)
already established, disputed, or left unknown. It is deliberately NOT
"one more analyst that redoes all the reasoning," and it is NOT a
recommendation:

  - It never recomputes a causal edge, a reverse-implied expectation, an
    identifiability status, a validation assessment, source/validator
    independence, cash runway, survival status, or adversarial evidence
    status. Those remain owned by their source components; this schema
    references them by id, never copies their fields (`ResearchSynthesis`
    stores `causal_analysis_id`/`expectations_interpretation_id`/
    `external_validation_assessment_id`/`survival_assessment_id`/
    `adversarial_assessment_id` — never a duplicated `survival_status`, an
    `identifiability_status`, or any other prior-role scalar).
  - It never manufactures consensus. `SynthesisDisagreement` is a
    first-class object precisely because forced consensus is disallowed:
    a Causal Analyst's preferred explanation and an Adversarial Analyst's
    evidence-backed challenge to the SAME `CausalEdge` are both preserved,
    side by side, with no "resolution"/"winner" field anywhere on this
    schema. The mere existence of a `SynthesisDisagreement` record means
    "disputed, unresolved" — there is no other state it could represent.
  - Every `SynthesisFinding` must cite at least one real, already-existing
    supporting reference (a claim, a causal edge, a validator
    relationship, or an adversarial challenge) — enforced in
    `__post_init__`. An LLM asserting a fact with zero structural grounding
    cannot become a `SynthesisFinding` at all; `research_synthesizer.py`
    drops it (itemized, non-fatal) rather than constructing an ungrounded
    one.
  - There is no overall confidence, conviction, research score, validation
    score, or thesis score anywhere in this schema — §35's
    EVIDENCE_CONFIDENCE / PAYOFF_ASYMMETRY / ACTION_URGENCY separation is
    explicitly out of scope for Phase 5 (this module has none of the
    later inputs those would require), and component-level confidences
    remain on their own component objects, never aggregated here.

`ComponentStatus` is the mechanism that lets a reader distinguish "this
role was never run" from "this role ran and found nothing" — the exact
representational gap the round-2/round-3 corrections to the External
Validation Analyst and Adversarial Analyst (see their own checkpoints)
were made to close. `ResearchSynthesizer` computes each component's
status purely from whether/how the caller supplied that component's
envelope — never from re-running or re-interpreting it.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, require_timezone_aware
from investment_engine.research.adversarial import (
    AdversarialAssessmentRepository,
    AdversarialChallengeRepository,
    context_association_mismatch_reason,
)
from investment_engine.research.causal import CausalAnalysisRepository
from investment_engine.research.claims import ResearchClaimRepository
from investment_engine.research.expectations import ExpectationsInterpretationRepository
from investment_engine.research.survival import SurvivalAssessmentRepository
from investment_engine.research.validation import ExternalValidationAssessmentRepository

__all__ = [
    "ComponentStatus",
    "SynthesisFinding",
    "SynthesisDisagreement",
    "ResearchSynthesis",
    "ResearchSynthesisRepository",
    "InMemoryResearchSynthesisRepository",
]


class ComponentStatus(Enum):
    """Whether a Phase 5 component contributed to this synthesis.
    `ASSESSED_NO_FINDINGS` is only meaningful for the two zero-to-many
    roles (External Validation, Adversarial) — a role that legitimately
    ran and produced no child records. `NOT_ASSESSED` means the caller
    simply did not supply that component at all; it is never inferred as
    a favorable or unfavorable state (§35.1's "do not infer PASS simply
    because a component is absent," generalized to every component)."""

    NOT_ASSESSED = "NOT_ASSESSED"
    ASSESSED = "ASSESSED"
    ASSESSED_NO_FINDINGS = "ASSESSED_NO_FINDINGS"


@dataclass(frozen=True)
class SynthesisFinding:
    """One grounded, cross-component observation. Must cite at least one
    real supporting reference — an LLM stating a fact with nothing behind
    it cannot become a `SynthesisFinding` (§33.5 kickoff: "the LLM must
    not invent a new factual finding with no source component").
    References are ids only, resolved against the real objects by
    `research_synthesizer.py` before construction and re-verified by
    `InMemoryResearchSynthesisRepository` at storage time — this object
    itself only enforces "at least one reference of some kind exists,"
    since it has no access to the real repositories to check EXISTENCE.
    """

    finding_id: str
    finding_text: str
    supporting_claim_ids: tuple[str, ...]
    supporting_causal_edge_ids: tuple[str, ...]
    supporting_validator_relationship_ids: tuple[str, ...]
    supporting_challenge_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        if not self.finding_text or not self.finding_text.strip():
            raise ValueError("finding_text must be a non-empty string")
        object.__setattr__(self, "supporting_claim_ids", tuple(self.supporting_claim_ids))
        object.__setattr__(self, "supporting_causal_edge_ids", tuple(self.supporting_causal_edge_ids))
        object.__setattr__(self, "supporting_validator_relationship_ids", tuple(self.supporting_validator_relationship_ids))
        object.__setattr__(self, "supporting_challenge_ids", tuple(self.supporting_challenge_ids))
        if not (
            self.supporting_claim_ids or self.supporting_causal_edge_ids
            or self.supporting_validator_relationship_ids or self.supporting_challenge_ids
        ):
            raise ValueError(
                f"SynthesisFinding {self.finding_id!r} cites no supporting reference of any kind — a synthesized "
                "finding must be grounded in at least one validated component (§33.5)"
            )


@dataclass(frozen=True)
class SynthesisDisagreement:
    """A preserved, unresolved tension between the original causal
    reasoning and an adversarial attack on it. Deliberately has no
    "resolution"/"winner"/state field: the mere existence of this record
    means disputed and unresolved — there is nothing else it could mean,
    since this schema has no mechanism to resolve a disagreement (§33.5
    kickoff: "the objective is not forced consensus")."""

    disagreement_id: str
    description: str
    causal_edge_id: str
    challenge_id: str

    def __post_init__(self) -> None:
        if not self.description or not self.description.strip():
            raise ValueError("description must be a non-empty string")
        if not self.causal_edge_id or not self.challenge_id:
            raise ValueError("causal_edge_id and challenge_id are both required")


@dataclass(frozen=True)
class ResearchSynthesis:
    """The final Phase 5 assembly for one company/security, per §33.5.
    Primarily references + structured cross-component relationships +
    concise narrative text — deliberately NOT a second database of every
    prior component's fields. Component ids are populated purely from
    what the caller explicitly supplied to `ResearchSynthesizer.synthesize()`
    — never authored, invented, or altered by the semantic function (the
    raw-output allowlist has no field for any of them).
    """

    synthesis_id: str
    run_id: str
    methodology_version: str

    company_id: str
    security_id: Optional[str]

    causal_analysis_id: str
    expectations_interpretation_id: Optional[str]
    external_validation_assessment_id: Optional[str]
    survival_assessment_id: Optional[str]
    adversarial_assessment_id: Optional[str]

    causal_status: ComponentStatus
    expectations_status: ComponentStatus
    external_validation_status: ComponentStatus
    survival_component_status: ComponentStatus
    adversarial_status: ComponentStatus

    findings: tuple[SynthesisFinding, ...]
    disagreements: tuple[SynthesisDisagreement, ...]
    contradicting_evidence_claim_ids: tuple[str, ...]
    unknowns: tuple[str, ...]
    resolution_conditions: tuple[str, ...]

    synthesis_narrative: Optional[str]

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
        for field_name, value in (
            ("causal_status", self.causal_status), ("expectations_status", self.expectations_status),
            ("external_validation_status", self.external_validation_status),
            ("survival_component_status", self.survival_component_status),
            ("adversarial_status", self.adversarial_status),
        ):
            if not isinstance(value, ComponentStatus):
                raise ValueError(f"{field_name} must be a ComponentStatus member, got {value!r}")
        # Round-2 correction: tightened from one-directional ("id is None
        # implies NOT_ASSESSED") to exact biconditionals, and — for the
        # three singleton components — to a specific, single legal
        # non-NOT_ASSESSED value. ASSESSED_NO_FINDINGS is only meaningful
        # for the two zero-to-many roles (External Validation,
        # Adversarial); this dataclass alone cannot verify THAT value is
        # actually correct for those two (it has no access to the real
        # assessment object's relationship_count/challenge_count) — that
        # part is enforced by InMemoryResearchSynthesisRepository at
        # storage time, re-deriving the expected status from the real
        # referenced records.
        if self.causal_status is not ComponentStatus.ASSESSED:
            raise ValueError(
                f"causal_status must always be ASSESSED, got {self.causal_status!r} — a ResearchSynthesis "
                "always has a CausalAnalysis (it is a required input)"
            )
        if (self.expectations_interpretation_id is None) != (self.expectations_status is ComponentStatus.NOT_ASSESSED):
            raise ValueError("expectations_status must be NOT_ASSESSED if and only if expectations_interpretation_id is None")
        if self.expectations_interpretation_id is not None and self.expectations_status is not ComponentStatus.ASSESSED:
            raise ValueError(
                f"expectations_status must be ASSESSED when expectations_interpretation_id is present, got "
                f"{self.expectations_status!r} — ASSESSED_NO_FINDINGS is not meaningful for this singleton component"
            )
        if (self.survival_assessment_id is None) != (self.survival_component_status is ComponentStatus.NOT_ASSESSED):
            raise ValueError("survival_component_status must be NOT_ASSESSED if and only if survival_assessment_id is None")
        if self.survival_assessment_id is not None and self.survival_component_status is not ComponentStatus.ASSESSED:
            raise ValueError(
                f"survival_component_status must be ASSESSED when survival_assessment_id is present, got "
                f"{self.survival_component_status!r} — ASSESSED_NO_FINDINGS is not meaningful for this singleton component"
            )
        if (self.external_validation_assessment_id is None) != (self.external_validation_status is ComponentStatus.NOT_ASSESSED):
            raise ValueError("external_validation_status must be NOT_ASSESSED if and only if external_validation_assessment_id is None")
        if (self.adversarial_assessment_id is None) != (self.adversarial_status is ComponentStatus.NOT_ASSESSED):
            raise ValueError("adversarial_status must be NOT_ASSESSED if and only if adversarial_assessment_id is None")

        object.__setattr__(self, "findings", tuple(self.findings))
        object.__setattr__(self, "disagreements", tuple(self.disagreements))
        object.__setattr__(self, "contradicting_evidence_claim_ids", tuple(self.contradicting_evidence_claim_ids))
        object.__setattr__(self, "unknowns", tuple(self.unknowns))
        object.__setattr__(self, "resolution_conditions", tuple(self.resolution_conditions))


class ResearchSynthesisRepository(ABC):
    @abstractmethod
    def add(self, synthesis: ResearchSynthesis) -> None: ...

    @abstractmethod
    def get(self, synthesis_id: str) -> Optional[ResearchSynthesis]: ...

    @abstractmethod
    def research_as_of(self, company_id: str, as_of: dt.datetime) -> tuple[ResearchSynthesis, ...]: ...


class InMemoryResearchSynthesisRepository(ResearchSynthesisRepository):
    """Keyed by permanent `synthesis_id` — no revision concept, matching
    every other Phase 5 derived-analysis-object repository. Re-verifies
    every component reference and every finding/disagreement's structural
    grounding against the real, already-stored objects — this is the
    actual enforcement boundary; `ResearchSynthesizer`
    (research_synthesizer.py) is simply the path that always satisfies
    it. Deliberately does NOT require a `ValidatorRelationshipRepository`
    or `AdversarialChallengeRepository` directly: membership of a cited
    `supporting_validator_relationship_id`/`supporting_challenge_id` is
    checked against the real, already-validated
    `ExternalValidationAssessment.relationship_ids`/
    `AdversarialAssessment.challenge_ids` instead — those envelopes are
    themselves already the enforcement boundary for "does this id
    actually belong to this run." Round-2 correction: `AdversarialAssessment
    .challenge_ids` establishes membership but not each challenge's own
    `target_edge_id` — a `SynthesisDisagreement` pairing a real challenge
    with a real-but-wrong edge would otherwise pass membership checks
    alone. Closing that requires the real `AdversarialChallenge` objects,
    so this repository now also takes an `AdversarialChallengeRepository`
    dependency."""

    def __init__(
        self,
        claims: ResearchClaimRepository,
        causal_analyses: CausalAnalysisRepository,
        expectations_interpretations: ExpectationsInterpretationRepository,
        external_validation_assessments: ExternalValidationAssessmentRepository,
        survival_assessments: SurvivalAssessmentRepository,
        adversarial_assessments: AdversarialAssessmentRepository,
        adversarial_challenges: AdversarialChallengeRepository,
    ) -> None:
        self._claims = claims
        self._causal_analyses = causal_analyses
        self._expectations_interpretations = expectations_interpretations
        self._external_validation_assessments = external_validation_assessments
        self._survival_assessments = survival_assessments
        self._adversarial_assessments = adversarial_assessments
        self._adversarial_challenges = adversarial_challenges
        self._by_id: dict[str, ResearchSynthesis] = {}

    def add(self, synthesis: ResearchSynthesis) -> None:
        if synthesis.synthesis_id in self._by_id:
            raise ValueError(f"synthesis_id {synthesis.synthesis_id!r} already exists; syntheses are permanent")

        causal_analysis = self._causal_analyses.get(synthesis.causal_analysis_id)
        if causal_analysis is None:
            raise ValueError(f"ResearchSynthesis {synthesis.synthesis_id!r} references CausalAnalysis {synthesis.causal_analysis_id!r}, which does not exist")
        if causal_analysis.company_id != synthesis.company_id:
            raise ValueError(f"ResearchSynthesis {synthesis.synthesis_id!r} (company {synthesis.company_id!r}) references CausalAnalysis belonging to company {causal_analysis.company_id!r}")
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=synthesis.as_of_time, dependent_recorded_at=synthesis.recorded_at,
            dependency_publicly_available_at=causal_analysis.as_of_time, dependency_recorded_at=causal_analysis.recorded_at,
            dependent_label=f"ResearchSynthesis {synthesis.synthesis_id!r}", dependency_label=f"its cited CausalAnalysis {causal_analysis.analysis_id!r}",
        )
        valid_edge_ids = {edge.edge_id for cause in causal_analysis.possible_causes for edge in cause.edges}

        valid_relationship_ids: set = set()
        if synthesis.external_validation_assessment_id is not None:
            assessment = self._external_validation_assessments.get(synthesis.external_validation_assessment_id)
            if assessment is None:
                raise ValueError(f"ResearchSynthesis {synthesis.synthesis_id!r} references ExternalValidationAssessment {synthesis.external_validation_assessment_id!r}, which does not exist")
            if assessment.company_id != synthesis.company_id:
                raise ValueError(f"ResearchSynthesis {synthesis.synthesis_id!r} references ExternalValidationAssessment belonging to an unrelated company")
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=synthesis.as_of_time, dependent_recorded_at=synthesis.recorded_at,
                dependency_publicly_available_at=assessment.as_of_time, dependency_recorded_at=assessment.recorded_at,
                dependent_label=f"ResearchSynthesis {synthesis.synthesis_id!r}", dependency_label=f"its cited ExternalValidationAssessment {assessment.assessment_id!r}",
            )
            valid_relationship_ids = set(assessment.relationship_ids)
            expected_status = ComponentStatus.ASSESSED_NO_FINDINGS if assessment.relationship_count == 0 else ComponentStatus.ASSESSED
            if synthesis.external_validation_status is not expected_status:
                raise ValueError(
                    f"ResearchSynthesis {synthesis.synthesis_id!r} claims external_validation_status="
                    f"{synthesis.external_validation_status.value}, but the referenced ExternalValidationAssessment "
                    f"{assessment.assessment_id!r} has {assessment.relationship_count} relationship(s), which "
                    f"derives to {expected_status.value}"
                )

        if synthesis.expectations_interpretation_id is not None:
            interpretation = self._expectations_interpretations.get(synthesis.expectations_interpretation_id)
            if interpretation is None:
                raise ValueError(f"ResearchSynthesis {synthesis.synthesis_id!r} references ExpectationsInterpretation {synthesis.expectations_interpretation_id!r}, which does not exist")
            mismatch = context_association_mismatch_reason(
                context_company_id=interpretation.company_id, context_security_id=interpretation.security_id,
                target_company_id=synthesis.company_id, target_security_id=synthesis.security_id,
                context_label=f"ExpectationsInterpretation {interpretation.interpretation_id!r}",
            )
            if mismatch is not None:
                raise ValueError(f"ResearchSynthesis {synthesis.synthesis_id!r}: {mismatch}")
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=synthesis.as_of_time, dependent_recorded_at=synthesis.recorded_at,
                dependency_publicly_available_at=interpretation.as_of_time, dependency_recorded_at=interpretation.recorded_at,
                dependent_label=f"ResearchSynthesis {synthesis.synthesis_id!r}", dependency_label=f"its cited ExpectationsInterpretation {interpretation.interpretation_id!r}",
            )

        if synthesis.survival_assessment_id is not None:
            survival_assessment = self._survival_assessments.get(synthesis.survival_assessment_id)
            if survival_assessment is None:
                raise ValueError(f"ResearchSynthesis {synthesis.synthesis_id!r} references SurvivalAssessment {synthesis.survival_assessment_id!r}, which does not exist")
            mismatch = context_association_mismatch_reason(
                context_company_id=survival_assessment.company_id, context_security_id=survival_assessment.security_id,
                target_company_id=synthesis.company_id, target_security_id=synthesis.security_id,
                context_label=f"SurvivalAssessment {survival_assessment.assessment_id!r}",
            )
            if mismatch is not None:
                raise ValueError(f"ResearchSynthesis {synthesis.synthesis_id!r}: {mismatch}")
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=synthesis.as_of_time, dependent_recorded_at=synthesis.recorded_at,
                dependency_publicly_available_at=survival_assessment.as_of_time, dependency_recorded_at=survival_assessment.recorded_at,
                dependent_label=f"ResearchSynthesis {synthesis.synthesis_id!r}", dependency_label=f"its cited SurvivalAssessment {survival_assessment.assessment_id!r}",
            )

        valid_challenge_ids: set = set()
        if synthesis.adversarial_assessment_id is not None:
            adversarial_assessment = self._adversarial_assessments.get(synthesis.adversarial_assessment_id)
            if adversarial_assessment is None:
                raise ValueError(f"ResearchSynthesis {synthesis.synthesis_id!r} references AdversarialAssessment {synthesis.adversarial_assessment_id!r}, which does not exist")
            if adversarial_assessment.company_id != synthesis.company_id:
                raise ValueError(f"ResearchSynthesis {synthesis.synthesis_id!r} references AdversarialAssessment belonging to an unrelated company")
            if adversarial_assessment.target_causal_analysis_id != synthesis.causal_analysis_id:
                raise ValueError(f"ResearchSynthesis {synthesis.synthesis_id!r} references AdversarialAssessment targeting a different CausalAnalysis")
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=synthesis.as_of_time, dependent_recorded_at=synthesis.recorded_at,
                dependency_publicly_available_at=adversarial_assessment.as_of_time, dependency_recorded_at=adversarial_assessment.recorded_at,
                dependent_label=f"ResearchSynthesis {synthesis.synthesis_id!r}", dependency_label=f"its cited AdversarialAssessment {adversarial_assessment.assessment_id!r}",
            )
            valid_challenge_ids = set(adversarial_assessment.challenge_ids)
            expected_status = ComponentStatus.ASSESSED_NO_FINDINGS if adversarial_assessment.challenge_count == 0 else ComponentStatus.ASSESSED
            if synthesis.adversarial_status is not expected_status:
                raise ValueError(
                    f"ResearchSynthesis {synthesis.synthesis_id!r} claims adversarial_status="
                    f"{synthesis.adversarial_status.value}, but the referenced AdversarialAssessment "
                    f"{adversarial_assessment.assessment_id!r} has {adversarial_assessment.challenge_count} "
                    f"challenge(s), which derives to {expected_status.value}"
                )

        cited_claim_ids: set = set(synthesis.contradicting_evidence_claim_ids)
        for finding in synthesis.findings:
            for edge_id in finding.supporting_causal_edge_ids:
                if edge_id not in valid_edge_ids:
                    raise ValueError(f"ResearchSynthesis {synthesis.synthesis_id!r} finding {finding.finding_id!r} cites causal edge {edge_id!r}, which does not exist in the referenced CausalAnalysis")
            for relationship_id in finding.supporting_validator_relationship_ids:
                if relationship_id not in valid_relationship_ids:
                    raise ValueError(f"ResearchSynthesis {synthesis.synthesis_id!r} finding {finding.finding_id!r} cites validator relationship {relationship_id!r}, which is not part of the referenced ExternalValidationAssessment")
            for challenge_id in finding.supporting_challenge_ids:
                if challenge_id not in valid_challenge_ids:
                    raise ValueError(f"ResearchSynthesis {synthesis.synthesis_id!r} finding {finding.finding_id!r} cites challenge {challenge_id!r}, which is not part of the referenced AdversarialAssessment")
            cited_claim_ids.update(finding.supporting_claim_ids)

        for disagreement in synthesis.disagreements:
            if disagreement.causal_edge_id not in valid_edge_ids:
                raise ValueError(f"ResearchSynthesis {synthesis.synthesis_id!r} disagreement {disagreement.disagreement_id!r} cites causal edge {disagreement.causal_edge_id!r}, which does not exist in the referenced CausalAnalysis")
            if disagreement.challenge_id not in valid_challenge_ids:
                raise ValueError(f"ResearchSynthesis {synthesis.synthesis_id!r} disagreement {disagreement.disagreement_id!r} cites challenge {disagreement.challenge_id!r}, which is not part of the referenced AdversarialAssessment")
            # Round-2 correction: membership in AdversarialAssessment.challenge_ids
            # does not establish that the challenge actually attacks THIS
            # edge — resolve the real AdversarialChallenge and verify its
            # own target_edge_id matches, rather than trusting an
            # arbitrary real-edge/real-challenge pairing.
            challenge = self._adversarial_challenges.get(disagreement.challenge_id)
            if challenge is None:
                raise ValueError(f"ResearchSynthesis {synthesis.synthesis_id!r} disagreement {disagreement.disagreement_id!r} references challenge_id {disagreement.challenge_id!r}, which does not exist in the challenge repository")
            if challenge.target_causal_analysis_id != synthesis.causal_analysis_id:
                raise ValueError(f"ResearchSynthesis {synthesis.synthesis_id!r} disagreement {disagreement.disagreement_id!r}'s challenge {disagreement.challenge_id!r} targets a different CausalAnalysis ({challenge.target_causal_analysis_id!r})")
            if challenge.target_edge_id != disagreement.causal_edge_id:
                raise ValueError(
                    f"ResearchSynthesis {synthesis.synthesis_id!r} disagreement {disagreement.disagreement_id!r} pairs "
                    f"challenge {disagreement.challenge_id!r} (which actually targets edge {challenge.target_edge_id!r}) "
                    f"with a different causal_edge_id {disagreement.causal_edge_id!r} — a disagreement may only "
                    "connect a challenge to the exact edge it attacks"
                )

        for claim_id in cited_claim_ids:
            claim = self._claims.get(claim_id)
            if claim is None:
                raise ValueError(f"ResearchSynthesis {synthesis.synthesis_id!r} references claim_id {claim_id!r}, which does not exist")
            if claim.company_id is not None and claim.company_id != synthesis.company_id:
                raise ValueError(f"ResearchSynthesis {synthesis.synthesis_id!r} references claim {claim_id!r} belonging to an unrelated company")
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=synthesis.as_of_time, dependent_recorded_at=synthesis.recorded_at,
                dependency_publicly_available_at=claim.publicly_available_at, dependency_recorded_at=claim.recorded_at,
                dependent_label=f"ResearchSynthesis {synthesis.synthesis_id!r}", dependency_label=f"its cited claim {claim_id!r}",
            )

        self._by_id[synthesis.synthesis_id] = synthesis

    def get(self, synthesis_id: str) -> Optional[ResearchSynthesis]:
        return self._by_id.get(synthesis_id)

    def research_as_of(self, company_id: str, as_of: dt.datetime) -> tuple[ResearchSynthesis, ...]:
        return tuple(s for s in self._by_id.values() if s.company_id == company_id and s.as_of_time <= as_of)
