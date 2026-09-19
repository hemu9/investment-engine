"""The Adversarial Analyst, per docs/ENGINE_SPEC.md §33.4.

Enforces the same stage separation as every prior Phase 5 role:

    EXPLICIT VALIDATED INPUTS (a real CausalAnalysis, plus optional
                                ResearchClaims / ExpectationsInterpretation /
                                ValidatorRelationships / SurvivalAssessment)
    -> LLM ADVERSARIAL INTERPRETATION  (self._semantic_fn — opaque, untrusted)
    -> STRICT DETERMINISTIC VALIDATION (this module — deterministic, no LLM)
    -> TYPED ADVERSARIAL CHALLENGES    (AdversarialChallenge, adversarial.py)

§33.4's core principle, restated as code: this role attacks SPECIFIC
`CausalEdge`s, never the company in general. Every raw challenge the
semantic function proposes must name a real `target_edge_id` from the
supplied `CausalAnalysis`; one that does not exist is rejected outright
(`INVENTED_TARGET_EDGE`), not silently attached to nothing. There is no
forced quota: a `CausalAnalysis` with no genuine vulnerability may
legitimately produce zero challenges, and one edge may legitimately
receive several independent challenges.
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
    AdversarialAssessmentRepository,
    AdversarialChallenge,
    AdversarialChallengeRepository,
    ChallengeEvidenceStatus,
    ChallengeType,
    context_association_mismatch_reason,
)
from investment_engine.research.causal import CausalAnalysis
from investment_engine.research.claims import ResearchClaim
from investment_engine.research.errors import AdversarialAnalysisValidationError
from investment_engine.research.expectations import ExpectationsInterpretation
from investment_engine.research.survival import SurvivalAssessment
from investment_engine.research.validation import ValidatorRelationship

_TOP_LEVEL_ALLOWED_KEYS = frozenset({"challenges", "unknowns"})
_CHALLENGE_ALLOWED_KEYS = frozenset(
    {"target_edge_id", "challenge_type", "challenge_text", "challenged_assumption", "alternative_explanation",
     "evidence_status", "supporting_evidence_claim_ids", "contradictory_to_challenge_claim_ids",
     "referenced_expectations_interpretation_id", "referenced_validator_relationship_ids",
     "referenced_survival_assessment_id", "falsification_condition", "unresolved_questions", "confidence"}
)
_CHALLENGE_TYPE_VALUES = {member.value for member in ChallengeType}
_EVIDENCE_STATUS_VALUES = {member.value for member in ChallengeEvidenceStatus}

# Defense-in-depth against a compromised/hostile-instruction-following
# semantic_fn: §33.4 is explicit this role produces no investment
# conclusion, only a challenge to a reasoning link. Mirrors
# survival_analyst.py's/validation_analyst.py's word-boundary denylist.
_DISALLOWED_FREE_TEXT_TERMS = frozenset(
    {"buy", "sell", "hold", "undervalued", "overvalued", "recommendation", "conviction", "attractive",
     "investment signal", "price target", "should exit", "should sell"}
)
_DISALLOWED_FREE_TEXT_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(term) for term in _DISALLOWED_FREE_TEXT_TERMS) + r")\b", re.IGNORECASE
)


class AdversarialSemanticFn(Protocol):
    """A caller-injected, opaque LLM-calling function. Its return value is
    completely untrusted."""

    def __call__(self, inputs: "AdversarialAnalysisInputs") -> Any: ...


@dataclass(frozen=True)
class AdversarialAnalysisInputs:
    """The complete, explicit, already-point-in-time-and-association-valid
    input set passed to the semantic function. `causal_analysis` is the
    one required primary input; everything else is optional context."""

    causal_analysis: CausalAnalysis
    claims: tuple[ResearchClaim, ...]
    expectations_interpretation: Optional[ExpectationsInterpretation]
    validator_relationships: tuple[ValidatorRelationship, ...]
    survival_assessment: Optional[SurvivalAssessment]


class AdversarialRejectionReason(Enum):
    UNKNOWN_FIELD = "UNKNOWN_FIELD"
    INVALID_FIELD_TYPE = "INVALID_FIELD_TYPE"
    MISSING_REQUIRED_FIELD = "MISSING_REQUIRED_FIELD"
    INVENTED_TARGET_EDGE = "INVENTED_TARGET_EDGE"
    INVALID_CHALLENGE_TYPE = "INVALID_CHALLENGE_TYPE"
    INVALID_EVIDENCE_STATUS = "INVALID_EVIDENCE_STATUS"
    INVENTED_CLAIM_ID = "INVENTED_CLAIM_ID"
    EVIDENCE_BACKED_WITHOUT_EVIDENCE = "EVIDENCE_BACKED_WITHOUT_EVIDENCE"
    INVENTED_EXPECTATIONS_REFERENCE = "INVENTED_EXPECTATIONS_REFERENCE"
    INVENTED_VALIDATOR_RELATIONSHIP_ID = "INVENTED_VALIDATOR_RELATIONSHIP_ID"
    INVENTED_SURVIVAL_REFERENCE = "INVENTED_SURVIVAL_REFERENCE"
    DISALLOWED_FREE_TEXT = "DISALLOWED_FREE_TEXT"
    CONFIDENCE_OUT_OF_RANGE = "CONFIDENCE_OUT_OF_RANGE"


@dataclass(frozen=True)
class RejectedItem:
    index: int
    field: Optional[str]
    reason: AdversarialRejectionReason
    detail: str


@dataclass(frozen=True)
class AdversarialAnalysisResult:
    """`assessment` is the persisted, run-level `AdversarialAssessment`
    envelope (stored even when `challenges` is empty) — see that class's
    docstring for why it exists."""

    assessment: AdversarialAssessment
    target_causal_analysis_id: str
    challenges: tuple[AdversarialChallenge, ...]
    rejected_items: tuple[RejectedItem, ...]
    unknowns: tuple[str, ...]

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


def _validate_confidence(value: Any) -> tuple[bool, Optional[float]]:
    if value is None:
        return True, None
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False, None
    value = float(value)
    if not (0.0 <= value <= 1.0):
        return False, None
    return True, value


def _validate_top_level(raw_output: Any) -> dict[str, Any]:
    if not isinstance(raw_output, Mapping):
        raise AdversarialAnalysisValidationError(f"adversarial output must be a mapping, got {type(raw_output).__name__}")
    unknown = set(raw_output.keys()) - _TOP_LEVEL_ALLOWED_KEYS
    if unknown:
        raise AdversarialAnalysisValidationError(
            f"adversarial output has unrecognized top-level field(s) {sorted(unknown)}; only "
            f"{sorted(_TOP_LEVEL_ALLOWED_KEYS)} are permitted — there is no recommendation/trade field"
        )
    challenges_raw = raw_output.get("challenges")
    if not isinstance(challenges_raw, list):
        raise AdversarialAnalysisValidationError(f"'challenges' must be a list, got {type(challenges_raw).__name__}")
    unknowns = raw_output.get("unknowns", [])
    if not isinstance(unknowns, list) or not all(isinstance(u, str) and u for u in unknowns):
        raise AdversarialAnalysisValidationError("'unknowns' must be a list of non-empty strings")
    return {"challenges_raw": challenges_raw, "unknowns": tuple(unknowns)}


def _validate_challenge(
    raw: Any, *, index: int, valid_edge_ids: set, claims_by_id: Mapping[str, ResearchClaim],
    expectations_interpretation_id: Optional[str], valid_relationship_ids: set, survival_assessment_id: Optional[str],
) -> tuple[Optional[dict], list[RejectedItem]]:
    rejections: list[RejectedItem] = []

    def reject(field: Optional[str], reason: AdversarialRejectionReason, detail: str) -> tuple[None, list[RejectedItem]]:
        rejections.append(RejectedItem(index=index, field=field, reason=reason, detail=detail))
        return None, rejections

    if not isinstance(raw, Mapping):
        return reject(None, AdversarialRejectionReason.INVALID_FIELD_TYPE, f"challenge must be a mapping, got {type(raw).__name__}")
    unknown = set(raw.keys()) - _CHALLENGE_ALLOWED_KEYS
    if unknown:
        return reject(None, AdversarialRejectionReason.UNKNOWN_FIELD, f"unrecognized field(s) {sorted(unknown)}")

    target_edge_id = raw.get("target_edge_id")
    if not isinstance(target_edge_id, str) or target_edge_id not in valid_edge_ids:
        return reject(
            "target_edge_id", AdversarialRejectionReason.INVENTED_TARGET_EDGE,
            f"{target_edge_id!r} does not exist in the supplied CausalAnalysis",
        )

    raw_type = raw.get("challenge_type")
    if raw_type not in _CHALLENGE_TYPE_VALUES:
        return reject("challenge_type", AdversarialRejectionReason.INVALID_CHALLENGE_TYPE, f"must be one of {sorted(_CHALLENGE_TYPE_VALUES)}, got {raw_type!r}")
    challenge_type = ChallengeType(raw_type)

    challenge_text = raw.get("challenge_text")
    if not isinstance(challenge_text, str) or not challenge_text.strip():
        return reject("challenge_text", AdversarialRejectionReason.MISSING_REQUIRED_FIELD, "must be a non-empty string")

    challenged_assumption = raw.get("challenged_assumption")
    if not isinstance(challenged_assumption, str) or not challenged_assumption.strip():
        return reject("challenged_assumption", AdversarialRejectionReason.MISSING_REQUIRED_FIELD, "must be a non-empty string")

    alternative_explanation = raw.get("alternative_explanation")
    if alternative_explanation is not None and (not isinstance(alternative_explanation, str) or not alternative_explanation.strip()):
        return reject("alternative_explanation", AdversarialRejectionReason.INVALID_FIELD_TYPE, "must be a non-empty string or null")

    raw_status = raw.get("evidence_status")
    if raw_status not in _EVIDENCE_STATUS_VALUES:
        return reject("evidence_status", AdversarialRejectionReason.INVALID_EVIDENCE_STATUS, f"must be one of {sorted(_EVIDENCE_STATUS_VALUES)}, got {raw_status!r}")
    evidence_status = ChallengeEvidenceStatus(raw_status)

    falsification_condition = raw.get("falsification_condition")
    if falsification_condition is not None and not isinstance(falsification_condition, str):
        return reject("falsification_condition", AdversarialRejectionReason.INVALID_FIELD_TYPE, "must be a string or null")

    unresolved_questions = raw.get("unresolved_questions", []) or []
    if not isinstance(unresolved_questions, list) or not all(isinstance(q, str) and q for q in unresolved_questions):
        return reject("unresolved_questions", AdversarialRejectionReason.INVALID_FIELD_TYPE, "must be a list of non-empty strings")

    if _contains_disallowed_term(challenge_text, challenged_assumption, alternative_explanation, falsification_condition, *unresolved_questions):
        return reject(None, AdversarialRejectionReason.DISALLOWED_FREE_TEXT, "contains a disallowed investment-conclusion-shaped term")

    supporting_ids: list[str] = []
    for claim_id in raw.get("supporting_evidence_claim_ids", []) or []:
        if not isinstance(claim_id, str) or claim_id not in claims_by_id:
            rejections.append(RejectedItem(index=index, field="supporting_evidence_claim_ids", reason=AdversarialRejectionReason.INVENTED_CLAIM_ID, detail=f"{claim_id!r} not among the explicitly supplied input claims"))
            continue
        supporting_ids.append(claim_id)

    contradictory_ids: list[str] = []
    for claim_id in raw.get("contradictory_to_challenge_claim_ids", []) or []:
        if not isinstance(claim_id, str) or claim_id not in claims_by_id:
            rejections.append(RejectedItem(index=index, field="contradictory_to_challenge_claim_ids", reason=AdversarialRejectionReason.INVENTED_CLAIM_ID, detail=f"{claim_id!r} not among the explicitly supplied input claims"))
            continue
        contradictory_ids.append(claim_id)

    if evidence_status is ChallengeEvidenceStatus.EVIDENCE_BACKED and not supporting_ids:
        rejections.append(RejectedItem(
            index=index, field="evidence_status", reason=AdversarialRejectionReason.EVIDENCE_BACKED_WITHOUT_EVIDENCE,
            detail="downgraded to UNVERIFIED_HYPOTHESIS — no supporting evidence survived validation",
        ))
        evidence_status = ChallengeEvidenceStatus.UNVERIFIED_HYPOTHESIS

    ref_expectations_id = raw.get("referenced_expectations_interpretation_id")
    if ref_expectations_id is not None and ref_expectations_id != expectations_interpretation_id:
        rejections.append(RejectedItem(index=index, field="referenced_expectations_interpretation_id", reason=AdversarialRejectionReason.INVENTED_EXPECTATIONS_REFERENCE, detail=f"{ref_expectations_id!r} was not the explicitly supplied ExpectationsInterpretation"))
        ref_expectations_id = None

    ref_relationship_ids: list[str] = []
    for relationship_id in raw.get("referenced_validator_relationship_ids", []) or []:
        if not isinstance(relationship_id, str) or relationship_id not in valid_relationship_ids:
            rejections.append(RejectedItem(index=index, field="referenced_validator_relationship_ids", reason=AdversarialRejectionReason.INVENTED_VALIDATOR_RELATIONSHIP_ID, detail=f"{relationship_id!r} not among the explicitly supplied validator relationships"))
            continue
        ref_relationship_ids.append(relationship_id)

    ref_survival_id = raw.get("referenced_survival_assessment_id")
    if ref_survival_id is not None and ref_survival_id != survival_assessment_id:
        rejections.append(RejectedItem(index=index, field="referenced_survival_assessment_id", reason=AdversarialRejectionReason.INVENTED_SURVIVAL_REFERENCE, detail=f"{ref_survival_id!r} was not the explicitly supplied SurvivalAssessment"))
        ref_survival_id = None

    is_valid_confidence, confidence = _validate_confidence(raw.get("confidence"))
    if not is_valid_confidence:
        rejections.append(RejectedItem(index=index, field="confidence", reason=AdversarialRejectionReason.CONFIDENCE_OUT_OF_RANGE, detail="must be null or a number in [0, 1]"))
        confidence = None

    return {
        "target_edge_id": target_edge_id,
        "challenge_type": challenge_type,
        "challenge_text": challenge_text.strip(),
        "challenged_assumption": challenged_assumption.strip(),
        "alternative_explanation": alternative_explanation,
        "evidence_status": evidence_status,
        "supporting_evidence_claim_ids": tuple(supporting_ids),
        "contradictory_to_challenge_claim_ids": tuple(contradictory_ids),
        "referenced_expectations_interpretation_id": ref_expectations_id,
        "referenced_validator_relationship_ids": tuple(ref_relationship_ids),
        "referenced_survival_assessment_id": ref_survival_id,
        "falsification_condition": falsification_condition,
        "unresolved_questions": tuple(unresolved_questions),
        "confidence": confidence,
    }, rejections


class AdversarialAnalyst:
    """Attacks specific `CausalEdge`s from an explicit, already-stored
    `CausalAnalysis`, using optional explicit context from prior Phase 5
    roles. Never mutates the `CausalAnalysis` it attacks (frozen
    dataclasses make this structurally impossible, not merely a
    convention). Never recomputes Expectations/External Validation/
    Survival — those are referenced by id only."""

    def __init__(
        self, *, challenges: AdversarialChallengeRepository, assessments: AdversarialAssessmentRepository,
        semantic_fn: AdversarialSemanticFn,
    ) -> None:
        self._challenges = challenges
        self._assessments = assessments
        self._semantic_fn = semantic_fn

    def challenge(
        self,
        causal_analysis: CausalAnalysis,
        *,
        claims: Sequence[ResearchClaim] = (),
        expectations_interpretation: Optional[ExpectationsInterpretation] = None,
        validator_relationships: Sequence[ValidatorRelationship] = (),
        survival_assessment: Optional[SurvivalAssessment] = None,
        as_of: dt.datetime,
        detected_at: dt.datetime,
        run_id: str,
        methodology_version: str,
        model_name: str,
        model_version: str,
        prompt_version: str,
    ) -> AdversarialAnalysisResult:
        require_timezone_aware("as_of", as_of)
        require_timezone_aware("detected_at", detected_at)

        company_id = causal_analysis.company_id
        security_id = causal_analysis.security_id

        if causal_analysis.as_of_time > as_of:
            raise AdversarialAnalysisValidationError(
                f"CausalAnalysis {causal_analysis.analysis_id!r} is not valid until "
                f"{causal_analysis.as_of_time}, which is after as_of={as_of}"
            )

        for claim in claims:
            if claim.publicly_available_at > as_of:
                raise AdversarialAnalysisValidationError(
                    f"ResearchClaim {claim.claim_id!r} is not publicly available until "
                    f"{claim.publicly_available_at}, which is after as_of={as_of}"
                )
            if claim.company_id is not None and claim.company_id != company_id:
                raise AdversarialAnalysisValidationError(
                    f"ResearchClaim {claim.claim_id!r} belongs to company {claim.company_id!r}, not the "
                    f"targeted analysis's company {company_id!r}"
                )

        if expectations_interpretation is not None:
            if expectations_interpretation.as_of_time > as_of:
                raise AdversarialAnalysisValidationError(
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
                raise AdversarialAnalysisValidationError(mismatch)

        for relationship in validator_relationships:
            if relationship.publicly_available_at > as_of:
                raise AdversarialAnalysisValidationError(
                    f"ValidatorRelationship {relationship.relationship_id!r} is not publicly available until "
                    f"{relationship.publicly_available_at}, which is after as_of={as_of}"
                )
            mismatch = context_association_mismatch_reason(
                context_company_id=relationship.company_id, context_security_id=relationship.security_id,
                target_company_id=company_id, target_security_id=security_id,
                context_label=f"ValidatorRelationship {relationship.relationship_id!r}",
            )
            if mismatch is not None:
                raise AdversarialAnalysisValidationError(mismatch)

        if survival_assessment is not None:
            if survival_assessment.as_of_time > as_of:
                raise AdversarialAnalysisValidationError(
                    f"SurvivalAssessment {survival_assessment.assessment_id!r} is not valid until "
                    f"{survival_assessment.as_of_time}, which is after as_of={as_of}"
                )
            mismatch = context_association_mismatch_reason(
                context_company_id=survival_assessment.company_id, context_security_id=survival_assessment.security_id,
                target_company_id=company_id, target_security_id=security_id,
                context_label=f"SurvivalAssessment {survival_assessment.assessment_id!r}",
            )
            if mismatch is not None:
                raise AdversarialAnalysisValidationError(mismatch)

        # Round-2 correction (integration): canonicalize the ACTUAL inputs
        # handed to the semantic function, not merely the hash — sorting
        # only the ids used for hashing while leaving the caller's
        # original tuple ordering in `AdversarialAnalysisInputs` would let
        # two calls share one input_hash while the LLM actually saw
        # differently-ordered claims/relationships. Both must be built
        # from the SAME canonical (claim_id-/relationship_id-sorted)
        # sequence. Permanent, immutable ids make sorting by id a stable,
        # content-derived canonicalization — not itself a place ordering
        # can leak back in.
        sorted_claims = tuple(sorted(claims, key=lambda c: c.claim_id))
        sorted_relationships = tuple(sorted(validator_relationships, key=lambda r: r.relationship_id))

        valid_edge_ids = {edge.edge_id for cause in causal_analysis.possible_causes for edge in cause.edges}
        claims_by_id = {c.claim_id: c for c in sorted_claims}
        valid_relationship_ids = {r.relationship_id for r in sorted_relationships}
        expectations_interpretation_id = expectations_interpretation.interpretation_id if expectations_interpretation else None
        survival_assessment_id = survival_assessment.assessment_id if survival_assessment else None

        input_hash = canonical_hash({
            "causal_analysis_id": causal_analysis.analysis_id,
            "claim_ids": [c.claim_id for c in sorted_claims],
            "expectations_interpretation_id": expectations_interpretation_id,
            "validator_relationship_ids": [r.relationship_id for r in sorted_relationships],
            "survival_assessment_id": survival_assessment_id,
        })

        inputs = AdversarialAnalysisInputs(
            causal_analysis=causal_analysis, claims=sorted_claims,
            expectations_interpretation=expectations_interpretation,
            validator_relationships=sorted_relationships, survival_assessment=survival_assessment,
        )
        started = time.perf_counter()
        raw_output = self._semantic_fn(inputs)
        latency_ms = (time.perf_counter() - started) * 1000.0

        parsed = _validate_top_level(raw_output)

        challenges: list[AdversarialChallenge] = []
        rejected: list[RejectedItem] = []
        for index, raw_challenge in enumerate(parsed["challenges_raw"]):
            outcome, item_rejections = _validate_challenge(
                raw_challenge, index=index, valid_edge_ids=valid_edge_ids, claims_by_id=claims_by_id,
                expectations_interpretation_id=expectations_interpretation_id,
                valid_relationship_ids=valid_relationship_ids, survival_assessment_id=survival_assessment_id,
            )
            rejected.extend(item_rejections)
            if outcome is None:
                continue

            challenge = AdversarialChallenge(
                challenge_id=f"{run_id}-challenge-{index + 1}",
                run_id=run_id,
                methodology_version=methodology_version,
                company_id=company_id,
                security_id=security_id,
                target_causal_analysis_id=causal_analysis.analysis_id,
                target_edge_id=outcome["target_edge_id"],
                challenge_type=outcome["challenge_type"],
                challenge_text=outcome["challenge_text"],
                challenged_assumption=outcome["challenged_assumption"],
                alternative_explanation=outcome["alternative_explanation"],
                evidence_status=outcome["evidence_status"],
                supporting_evidence_claim_ids=outcome["supporting_evidence_claim_ids"],
                contradictory_to_challenge_claim_ids=outcome["contradictory_to_challenge_claim_ids"],
                referenced_expectations_interpretation_id=outcome["referenced_expectations_interpretation_id"],
                referenced_validator_relationship_ids=outcome["referenced_validator_relationship_ids"],
                referenced_survival_assessment_id=outcome["referenced_survival_assessment_id"],
                falsification_condition=outcome["falsification_condition"],
                unresolved_questions=outcome["unresolved_questions"],
                confidence=outcome["confidence"],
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
            self._challenges.add(challenge)
            challenges.append(challenge)

        # Round-2 correction (integration): persist a run-level envelope
        # even when zero challenges survive validation, so a later query
        # can distinguish "this run happened and found nothing" from
        # "this role was never run" — see AdversarialAssessment's docstring.
        assessment = AdversarialAssessment(
            assessment_id=f"{run_id}-adversarial",
            run_id=run_id,
            methodology_version=methodology_version,
            company_id=company_id,
            security_id=security_id,
            target_causal_analysis_id=causal_analysis.analysis_id,
            challenge_ids=tuple(c.challenge_id for c in challenges),
            unknowns=parsed["unknowns"],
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
        self._assessments.add(assessment)

        return AdversarialAnalysisResult(
            assessment=assessment,
            target_causal_analysis_id=causal_analysis.analysis_id,
            challenges=tuple(challenges),
            rejected_items=tuple(rejected),
            unknowns=parsed["unknowns"],
            model_name=model_name, model_version=model_version, prompt_version=prompt_version,
            input_hash=input_hash, latency_ms=latency_ms,
        )
