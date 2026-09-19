"""The Research Synthesizer, per docs/ENGINE_SPEC.md §33.5.

The final Phase 5 role. Enforces the same stage separation as every prior
role:

    EXPLICIT VALIDATED COMPONENT OUTPUTS (CausalAnalysis, plus optional
        ResearchClaims / ExpectationsInterpretation /
        ExternalValidationAssessment+ValidatorRelationships /
        SurvivalAssessment / AdversarialAssessment+AdversarialChallenges)
    -> LLM SYNTHESIS               (self._semantic_fn — opaque, untrusted)
    -> STRICT DETERMINISTIC VALIDATION (this module — deterministic, no LLM)
    -> TYPED RESEARCH SYNTHESIS     (ResearchSynthesis, synthesis.py)

§33.5: "Combines validated structured outputs. Does not trade." This role
assembles; it does not re-derive. Component ids on the resulting
`ResearchSynthesis` come ENTIRELY from what the caller explicitly passed
to `.synthesize()` — the raw-output allowlist has no field for any of
them, so there is no code path by which the semantic function could
attach, detach, or substitute a component reference. The five
`ComponentStatus` fields are computed the same way, purely from whether/
how each component was supplied — never from the semantic function's own
narrative.
"""

from __future__ import annotations

import datetime as dt
import re
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping, Optional, Protocol, Sequence

from investment_engine._immutable import canonical_hash
from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.research.adversarial import (
    AdversarialAssessment,
    AdversarialChallenge,
    context_association_mismatch_reason,
)
from investment_engine.research.causal import CausalAnalysis
from investment_engine.research.claims import ResearchClaim
from investment_engine.research.errors import ResearchSynthesisValidationError
from investment_engine.research.expectations import ExpectationsInterpretation
from investment_engine.research.survival import SurvivalAssessment
from investment_engine.research.synthesis import (
    ComponentStatus,
    ResearchSynthesis,
    ResearchSynthesisRepository,
    SynthesisDisagreement,
    SynthesisFinding,
)
from investment_engine.research.validation import ExternalValidationAssessment, ValidatorRelationship

_TOP_LEVEL_ALLOWED_KEYS = frozenset(
    {"findings", "disagreements", "contradicting_evidence_claim_ids", "unknowns", "resolution_conditions", "synthesis_narrative"}
)
_FINDING_ALLOWED_KEYS = frozenset(
    {"finding_text", "supporting_claim_ids", "supporting_causal_edge_ids", "supporting_validator_relationship_ids", "supporting_challenge_ids"}
)
_DISAGREEMENT_ALLOWED_KEYS = frozenset({"description", "causal_edge_id", "challenge_id"})

# Defense-in-depth against a compromised/hostile-instruction-following
# semantic_fn: §33.5 is explicit this role never trades and introduces no
# hidden decision layer (no BUY/SELL/HOLD, position sizing, price target,
# overall conviction/research/validation/thesis score, Validated-Asymmetry
# class, or Phase-6 scenario probability). No field in the accepted
# schema is shaped like any of these, but free text could still try to
# smuggle one — mirrors every prior role's word-boundary denylist.
_DISALLOWED_FREE_TEXT_TERMS = frozenset(
    {"buy", "sell", "hold", "undervalued", "overvalued", "recommendation", "conviction", "attractive",
     "investment signal", "price target", "position sizing", "position size", "expected return",
     "portfolio weight", "research score", "validation score", "thesis score", "buy probability",
     "conviction score", "validated asymmetry", "scenario probability"}
)
_DISALLOWED_FREE_TEXT_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(term) for term in _DISALLOWED_FREE_TEXT_TERMS) + r")\b", re.IGNORECASE
)


class ResearchSynthesisSemanticFn(Protocol):
    """A caller-injected, opaque LLM-calling function. Its return value is
    completely untrusted."""

    def __call__(self, inputs: "ResearchSynthesisInputs") -> Any: ...


@dataclass(frozen=True)
class ResearchSynthesisInputs:
    """The complete, explicit, already-point-in-time-and-association-valid
    input set passed to the semantic function. `causal_analysis` is the
    one required primary input; everything else is optional context,
    already canonicalized (sorted by stable id) before this object is
    built."""

    causal_analysis: CausalAnalysis
    claims: tuple[ResearchClaim, ...]
    expectations_interpretation: Optional[ExpectationsInterpretation]
    external_validation_assessment: Optional[ExternalValidationAssessment]
    validator_relationships: tuple[ValidatorRelationship, ...]
    survival_assessment: Optional[SurvivalAssessment]
    adversarial_assessment: Optional[AdversarialAssessment]
    adversarial_challenges: tuple[AdversarialChallenge, ...]
    causal_status: ComponentStatus
    expectations_status: ComponentStatus
    external_validation_status: ComponentStatus
    survival_component_status: ComponentStatus
    adversarial_status: ComponentStatus


class SynthesisRejectionReason(Enum):
    UNKNOWN_FIELD = "UNKNOWN_FIELD"
    INVALID_FIELD_TYPE = "INVALID_FIELD_TYPE"
    MISSING_REQUIRED_FIELD = "MISSING_REQUIRED_FIELD"
    INVENTED_CLAIM_ID = "INVENTED_CLAIM_ID"
    INVENTED_CAUSAL_EDGE_ID = "INVENTED_CAUSAL_EDGE_ID"
    INVENTED_VALIDATOR_RELATIONSHIP_ID = "INVENTED_VALIDATOR_RELATIONSHIP_ID"
    INVENTED_CHALLENGE_ID = "INVENTED_CHALLENGE_ID"
    CHALLENGE_EDGE_MISMATCH = "CHALLENGE_EDGE_MISMATCH"
    UNGROUNDED_FINDING = "UNGROUNDED_FINDING"
    DISALLOWED_FREE_TEXT = "DISALLOWED_FREE_TEXT"


@dataclass(frozen=True)
class RejectedItem:
    index: int
    kind: str  # "finding" | "disagreement"
    reason: SynthesisRejectionReason
    detail: str


@dataclass(frozen=True)
class ResearchSynthesisResult:
    synthesis: ResearchSynthesis
    rejected_items: tuple[RejectedItem, ...]

    model_name: str
    model_version: str
    prompt_version: str
    input_hash: str
    latency_ms: float


def _contains_disallowed_term(*texts: Optional[str]) -> bool:
    for text in texts:
        if text and _DISALLOWED_FREE_TEXT_PATTERN.search(text):
            return True
    return False


def _validate_top_level(raw_output: Any) -> dict[str, Any]:
    if not isinstance(raw_output, Mapping):
        raise ResearchSynthesisValidationError(f"synthesis output must be a mapping, got {type(raw_output).__name__}")
    unknown = set(raw_output.keys()) - _TOP_LEVEL_ALLOWED_KEYS
    if unknown:
        raise ResearchSynthesisValidationError(
            f"synthesis output has unrecognized top-level field(s) {sorted(unknown)}; only "
            f"{sorted(_TOP_LEVEL_ALLOWED_KEYS)} are permitted — component references are established "
            "deterministically from the caller's own inputs, never authored by the model, and there is no "
            "recommendation/score/sizing field"
        )

    findings_raw = raw_output.get("findings")
    if not isinstance(findings_raw, list):
        raise ResearchSynthesisValidationError(f"'findings' must be a list, got {type(findings_raw).__name__}")
    disagreements_raw = raw_output.get("disagreements")
    if not isinstance(disagreements_raw, list):
        raise ResearchSynthesisValidationError(f"'disagreements' must be a list, got {type(disagreements_raw).__name__}")

    contradicting_evidence_claim_ids = raw_output.get("contradicting_evidence_claim_ids", [])
    if not isinstance(contradicting_evidence_claim_ids, list) or not all(isinstance(c, str) for c in contradicting_evidence_claim_ids):
        raise ResearchSynthesisValidationError("'contradicting_evidence_claim_ids' must be a list of strings")

    unknowns = raw_output.get("unknowns", [])
    if not isinstance(unknowns, list) or not all(isinstance(u, str) and u for u in unknowns):
        raise ResearchSynthesisValidationError("'unknowns' must be a list of non-empty strings")

    resolution_conditions = raw_output.get("resolution_conditions", [])
    if not isinstance(resolution_conditions, list) or not all(isinstance(r, str) and r for r in resolution_conditions):
        raise ResearchSynthesisValidationError("'resolution_conditions' must be a list of non-empty strings")

    synthesis_narrative = raw_output.get("synthesis_narrative")
    if synthesis_narrative is not None and not isinstance(synthesis_narrative, str):
        raise ResearchSynthesisValidationError("'synthesis_narrative' must be a string or null")

    if _contains_disallowed_term(synthesis_narrative, *unknowns, *resolution_conditions):
        raise ResearchSynthesisValidationError(
            "output contains a disallowed investment-conclusion/hidden-decision-shaped term — this role "
            "assembles validated research, it does not trade, score, or classify"
        )

    return {
        "findings_raw": findings_raw,
        "disagreements_raw": disagreements_raw,
        "contradicting_evidence_claim_ids_raw": tuple(contradicting_evidence_claim_ids),
        "unknowns": tuple(unknowns),
        "resolution_conditions": tuple(resolution_conditions),
        "synthesis_narrative": synthesis_narrative,
    }


def _validate_finding(
    raw: Any, *, index: int, claims_by_id: Mapping[str, ResearchClaim], valid_edge_ids: set,
    valid_relationship_ids: set, valid_challenge_ids: set,
) -> tuple[Optional[dict], list[RejectedItem]]:
    rejections: list[RejectedItem] = []

    def reject(reason: SynthesisRejectionReason, detail: str) -> tuple[None, list[RejectedItem]]:
        rejections.append(RejectedItem(index=index, kind="finding", reason=reason, detail=detail))
        return None, rejections

    if not isinstance(raw, Mapping):
        return reject(SynthesisRejectionReason.INVALID_FIELD_TYPE, f"finding must be a mapping, got {type(raw).__name__}")
    unknown = set(raw.keys()) - _FINDING_ALLOWED_KEYS
    if unknown:
        return reject(SynthesisRejectionReason.UNKNOWN_FIELD, f"unrecognized field(s) {sorted(unknown)}")

    finding_text = raw.get("finding_text")
    if not isinstance(finding_text, str) or not finding_text.strip():
        return reject(SynthesisRejectionReason.MISSING_REQUIRED_FIELD, "'finding_text' must be a non-empty string")
    if _contains_disallowed_term(finding_text):
        return reject(SynthesisRejectionReason.DISALLOWED_FREE_TEXT, "contains a disallowed investment-conclusion-shaped term")

    supporting_claim_ids: list[str] = []
    for claim_id in raw.get("supporting_claim_ids", []) or []:
        if not isinstance(claim_id, str) or claim_id not in claims_by_id:
            rejections.append(RejectedItem(index=index, kind="finding", reason=SynthesisRejectionReason.INVENTED_CLAIM_ID, detail=f"{claim_id!r} not among the explicitly supplied input claims"))
            continue
        supporting_claim_ids.append(claim_id)

    supporting_edge_ids: list[str] = []
    for edge_id in raw.get("supporting_causal_edge_ids", []) or []:
        if not isinstance(edge_id, str) or edge_id not in valid_edge_ids:
            rejections.append(RejectedItem(index=index, kind="finding", reason=SynthesisRejectionReason.INVENTED_CAUSAL_EDGE_ID, detail=f"{edge_id!r} does not exist in the supplied CausalAnalysis"))
            continue
        supporting_edge_ids.append(edge_id)

    supporting_relationship_ids: list[str] = []
    for relationship_id in raw.get("supporting_validator_relationship_ids", []) or []:
        if not isinstance(relationship_id, str) or relationship_id not in valid_relationship_ids:
            rejections.append(RejectedItem(index=index, kind="finding", reason=SynthesisRejectionReason.INVENTED_VALIDATOR_RELATIONSHIP_ID, detail=f"{relationship_id!r} not among the supplied validator relationships"))
            continue
        supporting_relationship_ids.append(relationship_id)

    supporting_challenge_ids: list[str] = []
    for challenge_id in raw.get("supporting_challenge_ids", []) or []:
        if not isinstance(challenge_id, str) or challenge_id not in valid_challenge_ids:
            rejections.append(RejectedItem(index=index, kind="finding", reason=SynthesisRejectionReason.INVENTED_CHALLENGE_ID, detail=f"{challenge_id!r} not among the supplied adversarial challenges"))
            continue
        supporting_challenge_ids.append(challenge_id)

    if not (supporting_claim_ids or supporting_edge_ids or supporting_relationship_ids or supporting_challenge_ids):
        rejections.append(RejectedItem(
            index=index, kind="finding", reason=SynthesisRejectionReason.UNGROUNDED_FINDING,
            detail="no supporting reference survived validation — a finding with no real grounding cannot be stored",
        ))
        return None, rejections

    return {
        "finding_text": finding_text.strip(),
        "supporting_claim_ids": tuple(supporting_claim_ids),
        "supporting_causal_edge_ids": tuple(supporting_edge_ids),
        "supporting_validator_relationship_ids": tuple(supporting_relationship_ids),
        "supporting_challenge_ids": tuple(supporting_challenge_ids),
    }, rejections


def _validate_disagreement(
    raw: Any, *, index: int, valid_edge_ids: set, challenges_by_id: Mapping[str, AdversarialChallenge],
) -> tuple[Optional[dict], list[RejectedItem]]:
    rejections: list[RejectedItem] = []

    def reject(reason: SynthesisRejectionReason, detail: str) -> tuple[None, list[RejectedItem]]:
        rejections.append(RejectedItem(index=index, kind="disagreement", reason=reason, detail=detail))
        return None, rejections

    if not isinstance(raw, Mapping):
        return reject(SynthesisRejectionReason.INVALID_FIELD_TYPE, f"disagreement must be a mapping, got {type(raw).__name__}")
    unknown = set(raw.keys()) - _DISAGREEMENT_ALLOWED_KEYS
    if unknown:
        return reject(SynthesisRejectionReason.UNKNOWN_FIELD, f"unrecognized field(s) {sorted(unknown)}")

    description = raw.get("description")
    if not isinstance(description, str) or not description.strip():
        return reject(SynthesisRejectionReason.MISSING_REQUIRED_FIELD, "'description' must be a non-empty string")
    if _contains_disallowed_term(description):
        return reject(SynthesisRejectionReason.DISALLOWED_FREE_TEXT, "contains a disallowed investment-conclusion-shaped term")

    causal_edge_id = raw.get("causal_edge_id")
    if not isinstance(causal_edge_id, str) or causal_edge_id not in valid_edge_ids:
        return reject(SynthesisRejectionReason.INVENTED_CAUSAL_EDGE_ID, f"{causal_edge_id!r} does not exist in the supplied CausalAnalysis")

    challenge_id = raw.get("challenge_id")
    if not isinstance(challenge_id, str) or challenge_id not in challenges_by_id:
        return reject(SynthesisRejectionReason.INVENTED_CHALLENGE_ID, f"{challenge_id!r} not among the supplied adversarial challenges")

    # Round-2 correction: membership in the supplied challenge set is not
    # enough — a disagreement may only connect a challenge to the EXACT
    # edge that challenge itself targets. Two real, valid ids (a real edge
    # and a real challenge that targets some OTHER edge) must never be
    # arbitrarily paired.
    challenge = challenges_by_id[challenge_id]
    if challenge.target_edge_id != causal_edge_id:
        return reject(
            SynthesisRejectionReason.CHALLENGE_EDGE_MISMATCH,
            f"challenge {challenge_id!r} targets edge {challenge.target_edge_id!r}, not the disagreement's "
            f"causal_edge_id {causal_edge_id!r} — a disagreement may only connect a challenge to the exact "
            "edge it attacks",
        )

    return {"description": description.strip(), "causal_edge_id": causal_edge_id, "challenge_id": challenge_id}, rejections


class ResearchSynthesizer:
    """Assembles the current structured research state for one company/
    security from explicit, caller-curated Phase 5 component outputs.
    Never recomputes any prior role's output; never queries a repository
    itself; never browses; never reruns a prior analyst."""

    def __init__(self, *, syntheses: ResearchSynthesisRepository, semantic_fn: ResearchSynthesisSemanticFn) -> None:
        self._syntheses = syntheses
        self._semantic_fn = semantic_fn

    def synthesize(
        self,
        causal_analysis: CausalAnalysis,
        *,
        claims: Sequence[ResearchClaim] = (),
        expectations_interpretation: Optional[ExpectationsInterpretation] = None,
        external_validation_assessment: Optional[ExternalValidationAssessment] = None,
        validator_relationships: Sequence[ValidatorRelationship] = (),
        survival_assessment: Optional[SurvivalAssessment] = None,
        adversarial_assessment: Optional[AdversarialAssessment] = None,
        adversarial_challenges: Sequence[AdversarialChallenge] = (),
        as_of: dt.datetime,
        detected_at: dt.datetime,
        run_id: str,
        methodology_version: str,
        model_name: str,
        model_version: str,
        prompt_version: str,
    ) -> ResearchSynthesisResult:
        require_timezone_aware("as_of", as_of)
        require_timezone_aware("detected_at", detected_at)

        company_id = causal_analysis.company_id
        security_id = causal_analysis.security_id

        if causal_analysis.as_of_time > as_of:
            raise ResearchSynthesisValidationError(
                f"CausalAnalysis {causal_analysis.analysis_id!r} is not valid until "
                f"{causal_analysis.as_of_time}, which is after as_of={as_of}"
            )

        for claim in claims:
            if claim.publicly_available_at > as_of:
                raise ResearchSynthesisValidationError(
                    f"ResearchClaim {claim.claim_id!r} is not publicly available until "
                    f"{claim.publicly_available_at}, which is after as_of={as_of}"
                )
            if claim.company_id is not None and claim.company_id != company_id:
                raise ResearchSynthesisValidationError(
                    f"ResearchClaim {claim.claim_id!r} belongs to company {claim.company_id!r}, not the "
                    f"targeted analysis's company {company_id!r}"
                )

        if expectations_interpretation is not None:
            if expectations_interpretation.as_of_time > as_of:
                raise ResearchSynthesisValidationError(
                    f"ExpectationsInterpretation {expectations_interpretation.interpretation_id!r} is not valid "
                    f"until {expectations_interpretation.as_of_time}, which is after as_of={as_of}"
                )
            mismatch = context_association_mismatch_reason(
                context_company_id=expectations_interpretation.company_id,
                context_security_id=expectations_interpretation.security_id,
                target_company_id=company_id, target_security_id=security_id,
                context_label=f"ExpectationsInterpretation {expectations_interpretation.interpretation_id!r}",
            )
            if mismatch is not None:
                raise ResearchSynthesisValidationError(mismatch)

        if external_validation_assessment is not None:
            if external_validation_assessment.as_of_time > as_of:
                raise ResearchSynthesisValidationError(
                    f"ExternalValidationAssessment {external_validation_assessment.assessment_id!r} is not valid "
                    f"until {external_validation_assessment.as_of_time}, which is after as_of={as_of}"
                )
            mismatch = context_association_mismatch_reason(
                context_company_id=external_validation_assessment.company_id,
                context_security_id=external_validation_assessment.security_id,
                target_company_id=company_id, target_security_id=security_id,
                context_label=f"ExternalValidationAssessment {external_validation_assessment.assessment_id!r}",
            )
            if mismatch is not None:
                raise ResearchSynthesisValidationError(mismatch)
            for relationship in validator_relationships:
                if relationship.relationship_id not in external_validation_assessment.relationship_ids:
                    raise ResearchSynthesisValidationError(
                        f"ValidatorRelationship {relationship.relationship_id!r} is not part of the supplied "
                        f"ExternalValidationAssessment {external_validation_assessment.assessment_id!r}"
                    )
        elif validator_relationships:
            raise ResearchSynthesisValidationError(
                "validator_relationships were supplied without an external_validation_assessment to anchor them"
            )

        for relationship in validator_relationships:
            if relationship.publicly_available_at > as_of:
                raise ResearchSynthesisValidationError(
                    f"ValidatorRelationship {relationship.relationship_id!r} is not publicly available until "
                    f"{relationship.publicly_available_at}, which is after as_of={as_of}"
                )
            mismatch = context_association_mismatch_reason(
                context_company_id=relationship.company_id, context_security_id=relationship.security_id,
                target_company_id=company_id, target_security_id=security_id,
                context_label=f"ValidatorRelationship {relationship.relationship_id!r}",
            )
            if mismatch is not None:
                raise ResearchSynthesisValidationError(mismatch)

        if survival_assessment is not None:
            if survival_assessment.as_of_time > as_of:
                raise ResearchSynthesisValidationError(
                    f"SurvivalAssessment {survival_assessment.assessment_id!r} is not valid until "
                    f"{survival_assessment.as_of_time}, which is after as_of={as_of}"
                )
            mismatch = context_association_mismatch_reason(
                context_company_id=survival_assessment.company_id, context_security_id=survival_assessment.security_id,
                target_company_id=company_id, target_security_id=security_id,
                context_label=f"SurvivalAssessment {survival_assessment.assessment_id!r}",
            )
            if mismatch is not None:
                raise ResearchSynthesisValidationError(mismatch)

        if adversarial_assessment is not None:
            if adversarial_assessment.as_of_time > as_of:
                raise ResearchSynthesisValidationError(
                    f"AdversarialAssessment {adversarial_assessment.assessment_id!r} is not valid until "
                    f"{adversarial_assessment.as_of_time}, which is after as_of={as_of}"
                )
            if adversarial_assessment.company_id != company_id:
                raise ResearchSynthesisValidationError(
                    f"AdversarialAssessment {adversarial_assessment.assessment_id!r} belongs to company "
                    f"{adversarial_assessment.company_id!r}, not the targeted analysis's company {company_id!r}"
                )
            if adversarial_assessment.target_causal_analysis_id != causal_analysis.analysis_id:
                raise ResearchSynthesisValidationError(
                    f"AdversarialAssessment {adversarial_assessment.assessment_id!r} targets CausalAnalysis "
                    f"{adversarial_assessment.target_causal_analysis_id!r}, not the supplied "
                    f"{causal_analysis.analysis_id!r}"
                )
            for challenge in adversarial_challenges:
                if challenge.challenge_id not in adversarial_assessment.challenge_ids:
                    raise ResearchSynthesisValidationError(
                        f"AdversarialChallenge {challenge.challenge_id!r} is not part of the supplied "
                        f"AdversarialAssessment {adversarial_assessment.assessment_id!r}"
                    )
        elif adversarial_challenges:
            raise ResearchSynthesisValidationError(
                "adversarial_challenges were supplied without an adversarial_assessment to anchor them"
            )

        for challenge in adversarial_challenges:
            if challenge.as_of_time > as_of:
                raise ResearchSynthesisValidationError(
                    f"AdversarialChallenge {challenge.challenge_id!r} is not valid until "
                    f"{challenge.as_of_time}, which is after as_of={as_of}"
                )
            if challenge.target_causal_analysis_id != causal_analysis.analysis_id:
                raise ResearchSynthesisValidationError(
                    f"AdversarialChallenge {challenge.challenge_id!r} targets CausalAnalysis "
                    f"{challenge.target_causal_analysis_id!r}, not the supplied {causal_analysis.analysis_id!r}"
                )

        # Canonicalize BOTH the actual semantic inputs and the hash from
        # the same sorted-by-stable-id sequence (the exact lesson the
        # Adversarial Analyst's own round-2 correction established — see
        # docs/PHASE_5_ADVERSARIAL_ANALYST_CHECKPOINT.md §13).
        sorted_claims = tuple(sorted(claims, key=lambda c: c.claim_id))
        sorted_relationships = tuple(sorted(validator_relationships, key=lambda r: r.relationship_id))
        sorted_challenges = tuple(sorted(adversarial_challenges, key=lambda c: c.challenge_id))

        claims_by_id = {c.claim_id: c for c in sorted_claims}
        valid_edge_ids = {edge.edge_id for cause in causal_analysis.possible_causes for edge in cause.edges}
        valid_relationship_ids = {r.relationship_id for r in sorted_relationships}
        valid_challenge_ids = {c.challenge_id for c in sorted_challenges}
        challenges_by_id = {c.challenge_id: c for c in sorted_challenges}

        # Component completion state — computed purely from what was
        # supplied, never from the semantic function's own narrative.
        causal_status = ComponentStatus.ASSESSED
        expectations_status = ComponentStatus.ASSESSED if expectations_interpretation is not None else ComponentStatus.NOT_ASSESSED
        if external_validation_assessment is None:
            external_validation_status = ComponentStatus.NOT_ASSESSED
        elif external_validation_assessment.relationship_count == 0:
            external_validation_status = ComponentStatus.ASSESSED_NO_FINDINGS
        else:
            external_validation_status = ComponentStatus.ASSESSED
        survival_component_status = ComponentStatus.ASSESSED if survival_assessment is not None else ComponentStatus.NOT_ASSESSED
        if adversarial_assessment is None:
            adversarial_status = ComponentStatus.NOT_ASSESSED
        elif adversarial_assessment.challenge_count == 0:
            adversarial_status = ComponentStatus.ASSESSED_NO_FINDINGS
        else:
            adversarial_status = ComponentStatus.ASSESSED

        expectations_interpretation_id = expectations_interpretation.interpretation_id if expectations_interpretation else None
        external_validation_assessment_id = external_validation_assessment.assessment_id if external_validation_assessment else None
        survival_assessment_id = survival_assessment.assessment_id if survival_assessment else None
        adversarial_assessment_id = adversarial_assessment.assessment_id if adversarial_assessment else None

        input_hash = canonical_hash({
            "causal_analysis_id": causal_analysis.analysis_id,
            "claim_ids": [c.claim_id for c in sorted_claims],
            "expectations_interpretation_id": expectations_interpretation_id,
            "external_validation_assessment_id": external_validation_assessment_id,
            "validator_relationship_ids": [r.relationship_id for r in sorted_relationships],
            "survival_assessment_id": survival_assessment_id,
            "adversarial_assessment_id": adversarial_assessment_id,
            "challenge_ids": [c.challenge_id for c in sorted_challenges],
        })

        inputs = ResearchSynthesisInputs(
            causal_analysis=causal_analysis, claims=sorted_claims,
            expectations_interpretation=expectations_interpretation,
            external_validation_assessment=external_validation_assessment,
            validator_relationships=sorted_relationships, survival_assessment=survival_assessment,
            adversarial_assessment=adversarial_assessment, adversarial_challenges=sorted_challenges,
            causal_status=causal_status, expectations_status=expectations_status,
            external_validation_status=external_validation_status,
            survival_component_status=survival_component_status, adversarial_status=adversarial_status,
        )
        started = time.perf_counter()
        raw_output = self._semantic_fn(inputs)
        latency_ms = (time.perf_counter() - started) * 1000.0

        parsed = _validate_top_level(raw_output)

        findings: list[SynthesisFinding] = []
        rejected: list[RejectedItem] = []
        for index, raw_finding in enumerate(parsed["findings_raw"]):
            outcome, item_rejections = _validate_finding(
                raw_finding, index=index, claims_by_id=claims_by_id, valid_edge_ids=valid_edge_ids,
                valid_relationship_ids=valid_relationship_ids, valid_challenge_ids=valid_challenge_ids,
            )
            rejected.extend(item_rejections)
            if outcome is None:
                continue
            findings.append(SynthesisFinding(
                finding_id=f"{run_id}-finding-{index + 1}",
                finding_text=outcome["finding_text"],
                supporting_claim_ids=outcome["supporting_claim_ids"],
                supporting_causal_edge_ids=outcome["supporting_causal_edge_ids"],
                supporting_validator_relationship_ids=outcome["supporting_validator_relationship_ids"],
                supporting_challenge_ids=outcome["supporting_challenge_ids"],
            ))

        disagreements: list[SynthesisDisagreement] = []
        for index, raw_disagreement in enumerate(parsed["disagreements_raw"]):
            outcome, item_rejections = _validate_disagreement(
                raw_disagreement, index=index, valid_edge_ids=valid_edge_ids, challenges_by_id=challenges_by_id,
            )
            rejected.extend(item_rejections)
            if outcome is None:
                continue
            disagreements.append(SynthesisDisagreement(
                disagreement_id=f"{run_id}-disagreement-{index + 1}",
                description=outcome["description"], causal_edge_id=outcome["causal_edge_id"], challenge_id=outcome["challenge_id"],
            ))

        contradicting_evidence_claim_ids: list[str] = []
        for claim_id in parsed["contradicting_evidence_claim_ids_raw"]:
            if claim_id not in claims_by_id:
                rejected.append(RejectedItem(index=-1, kind="contradicting_evidence", reason=SynthesisRejectionReason.INVENTED_CLAIM_ID, detail=f"{claim_id!r} not among the explicitly supplied input claims"))
                continue
            contradicting_evidence_claim_ids.append(claim_id)

        synthesis = ResearchSynthesis(
            synthesis_id=f"{run_id}-synthesis",
            run_id=run_id,
            methodology_version=methodology_version,
            company_id=company_id,
            security_id=security_id,
            causal_analysis_id=causal_analysis.analysis_id,
            expectations_interpretation_id=expectations_interpretation_id,
            external_validation_assessment_id=external_validation_assessment_id,
            survival_assessment_id=survival_assessment_id,
            adversarial_assessment_id=adversarial_assessment_id,
            causal_status=causal_status,
            expectations_status=expectations_status,
            external_validation_status=external_validation_status,
            survival_component_status=survival_component_status,
            adversarial_status=adversarial_status,
            findings=tuple(findings),
            disagreements=tuple(disagreements),
            contradicting_evidence_claim_ids=tuple(contradicting_evidence_claim_ids),
            unknowns=parsed["unknowns"],
            resolution_conditions=parsed["resolution_conditions"],
            synthesis_narrative=parsed["synthesis_narrative"],
            as_of_time=as_of,
            detected_at=detected_at,
            ingested_at=detected_at,
            recorded_at=detected_at,
            model_name=model_name,
            model_version=model_version,
            prompt_version=prompt_version,
            input_hash=input_hash,
            latency_ms=latency_ms,
        )
        self._syntheses.add(synthesis)

        return ResearchSynthesisResult(
            synthesis=synthesis, rejected_items=tuple(rejected),
            model_name=model_name, model_version=model_version, prompt_version=prompt_version,
            input_hash=input_hash, latency_ms=latency_ms,
        )
