"""The Alternative Hypothesis generator's typed output contract and
orchestration, mirroring every other Phase 5 role's shape
(`adversarial_analyst.py` most closely, since both produce a list of
attack-shaped records from an untrusted semantic function).

`STRUCTURAL_QUESTIONS` is prompt material, NOT a per-company checklist:
`AlternativeHypothesisAnalyst` never iterates it and never forces one
hypothesis per question. It exists so a caller building the semantic
function's prompt has a concrete, company-agnostic starting vocabulary
("is demand being underestimated?", "is backlog real future revenue or
low-quality/nonbinding demand?") without inventing a fresh, uncontrolled
ontology per call -- the same role `ChallengeType`'s "small, closed
vocabulary" plays in adversarial.py, except here it seeds PROMPTS, not a
stored enum, because a hypothesis's actual content must come from the
company's real evidence, never a canned template. Nothing in this module
requires or checks that a generated hypothesis maps onto any specific
question here.

The adversarial requirement (kickoff §"Adversarial requirement") is
enforced structurally, not left to the model's discretion: a hypothesis
missing `required_assumptions`, or claiming a `reflected_in_price`
determination, or naming a `valuation_consequence_if_true`, is not
REJECTED for omitting these (they may genuinely be unresolved -- that
gap belongs in `unknowns`/empty tuples, not fabricated) but the top-level
allowlist has no field shaped like a bare conclusion ("BUY"/"attractive")
anywhere, exactly like every other Phase 5 role.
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
from investment_engine.research.adversarial import context_association_mismatch_reason
from investment_engine.research.alternative_hypothesis import (
    AlternativeHypothesis,
    AlternativeHypothesisRepository,
    AlternativeHypothesisStatus,
)
from investment_engine.research.claims import ResearchClaim
from investment_engine.research.errors import ResearchError
from investment_engine.research.expectations import ExpectationsInterpretation

__all__ = [
    "STRUCTURAL_QUESTIONS",
    "AlternativeHypothesisValidationError",
    "AlternativeHypothesisSemanticFn",
    "AlternativeHypothesisGenerationInputs",
    "AlternativeHypothesisRejectionReason",
    "RejectedItem",
    "AlternativeHypothesisGenerationResult",
    "AlternativeHypothesisAnalyst",
]


class AlternativeHypothesisValidationError(ResearchError, ValueError):
    """Raised when raw semantic-generation output does not have the
    minimum required top-level shape to validate individual hypotheses
    against (not a mapping, a non-list `hypotheses`/`unknowns` field, or
    an unrecognized top-level field — including any field shaped like a
    recommendation, trade, or single numeric score, since none is ever
    allowlisted). An individual invented claim reference, invalid status,
    out-of-range confidence, or disallowed conclusion-shaped term within
    one hypothesis is NOT raised as this exception — see `RejectedItem`
    for that itemized, non-fatal path."""


# Company-agnostic prompt seeds, per the kickoff's own example list —
# never iterated or enforced by this module's validator; see module
# docstring.
STRUCTURAL_QUESTIONS: tuple[tuple[str, str], ...] = (
    ("DEMAND_UNDERESTIMATED", "Is demand being underestimated?"),
    ("DEMAND_PULL_FORWARD", "Is apparent demand temporary or pull-forward?"),
    ("CAPACITY_CONSTRAINT", "Is capacity becoming the constraint rather than demand?"),
    ("PRICING_POWER_CHANGE", "Is pricing power changing?"),
    ("CUSTOMER_CONCENTRATION", "Is customer concentration being misunderstood?"),
    ("TAM_EXPANSION_VS_CANNIBALIZATION", "Does a new product change TAM or merely cannibalize?"),
    ("AI_COMPLEMENT_VS_SUBSTITUTE", "Is AI/automation complementary rather than substitutive?"),
    ("MARGIN_INVESTMENT_VS_DETERIORATION", "Is current margin pressure investment ahead of growth or structural deterioration?"),
    ("BACKLOG_QUALITY", "Does backlog represent real future revenue or low-quality/nonbinding demand?"),
    ("REGULATORY_NONLINEARITY", "Is a regulatory change creating a nonlinear payoff?"),
    ("EXTRAPOLATION_TOO_FAR", "Is the market extrapolating current economics too far?"),
)

_DISALLOWED_FREE_TEXT_TERMS = frozenset(
    {"buy", "sell", "hold", "undervalued", "overvalued", "recommendation", "conviction", "attractive",
     "investment signal", "price target", "should exit", "should sell", "should buy"}
)
_DISALLOWED_FREE_TEXT_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(term) for term in _DISALLOWED_FREE_TEXT_TERMS) + r")\b", re.IGNORECASE
)

_TOP_LEVEL_ALLOWED_KEYS = frozenset({"hypotheses", "unknowns"})
_HYPOTHESIS_ALLOWED_KEYS = frozenset({
    "statement", "mechanism", "challenged_consensus_assumption",
    "supporting_evidence_claim_ids", "contradicting_evidence_claim_ids", "source_change_candidate_id",
    "required_assumptions", "expected_observable_consequences", "falsifiers",
    "catalysts_and_timing", "valuation_consequence_if_true", "reflected_in_price", "confidence",
})


def _contains_disallowed_term(*texts: Optional[str]) -> bool:
    return any(text and _DISALLOWED_FREE_TEXT_PATTERN.search(text) for text in texts)


def _validate_confidence(value: Any) -> tuple[bool, Optional[float]]:
    if value is None:
        return True, None
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False, None
    value = float(value)
    if not (0.0 <= value <= 1.0):
        return False, None
    return True, value


class AlternativeHypothesisSemanticFn(Protocol):
    """A caller-injected, opaque LLM-calling function. Its return value is
    completely untrusted."""

    def __call__(self, inputs: "AlternativeHypothesisGenerationInputs") -> Any: ...


@dataclass(frozen=True)
class AlternativeHypothesisGenerationInputs:
    """The complete, explicit input set passed to the semantic function.
    `change_context` is a plain, opaque (id, family, summary) tuple rather
    than a real `ChangeCandidate` — this package stays decoupled from
    `change_discovery` exactly like `ResearchClaim.change_candidate_id`
    already does; a caller wiring in real change-discovery output passes
    its own summary text here."""

    company_id: str
    security_id: Optional[str]
    claims: tuple[ResearchClaim, ...]
    expectations_interpretation: Optional[ExpectationsInterpretation]
    change_context: tuple[tuple[str, str, str], ...] = ()  # (change_candidate_id, change_family, change_summary)
    structural_questions_considered: tuple[str, ...] = tuple(q for q, _ in STRUCTURAL_QUESTIONS)


class AlternativeHypothesisRejectionReason(Enum):
    UNKNOWN_FIELD = "UNKNOWN_FIELD"
    INVALID_FIELD_TYPE = "INVALID_FIELD_TYPE"
    MISSING_REQUIRED_FIELD = "MISSING_REQUIRED_FIELD"
    INVENTED_CLAIM_ID = "INVENTED_CLAIM_ID"
    INVENTED_CHANGE_REFERENCE = "INVENTED_CHANGE_REFERENCE"
    DISALLOWED_FREE_TEXT = "DISALLOWED_FREE_TEXT"
    CONFIDENCE_OUT_OF_RANGE = "CONFIDENCE_OUT_OF_RANGE"


@dataclass(frozen=True)
class RejectedItem:
    index: int
    field: Optional[str]
    reason: AlternativeHypothesisRejectionReason
    detail: str


@dataclass(frozen=True)
class AlternativeHypothesisGenerationResult:
    hypotheses: tuple[AlternativeHypothesis, ...]
    rejected_items: tuple[RejectedItem, ...]
    unknowns: tuple[str, ...]

    model_name: str
    model_version: str
    prompt_version: str
    input_hash: str
    latency_ms: float


def _validate_top_level(raw_output: Any) -> dict[str, Any]:
    if not isinstance(raw_output, Mapping):
        raise AlternativeHypothesisValidationError(f"output must be a mapping, got {type(raw_output).__name__}")
    unknown = set(raw_output.keys()) - _TOP_LEVEL_ALLOWED_KEYS
    if unknown:
        raise AlternativeHypothesisValidationError(
            f"output has unrecognized top-level field(s) {sorted(unknown)}; only {sorted(_TOP_LEVEL_ALLOWED_KEYS)} "
            "are permitted — there is no recommendation/score field"
        )
    hypotheses_raw = raw_output.get("hypotheses")
    if not isinstance(hypotheses_raw, list):
        raise AlternativeHypothesisValidationError(f"'hypotheses' must be a list, got {type(hypotheses_raw).__name__}")
    unknowns = raw_output.get("unknowns", [])
    if not isinstance(unknowns, list) or not all(isinstance(u, str) and u for u in unknowns):
        raise AlternativeHypothesisValidationError("'unknowns' must be a list of non-empty strings")
    return {"hypotheses_raw": hypotheses_raw, "unknowns": tuple(unknowns)}


def _validate_string_list(value: Any) -> Optional[list[str]]:
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(v, str) and v.strip() for v in value):
        return None
    return [v.strip() for v in value]


def _validate_hypothesis(
    raw: Any, *, index: int, claims_by_id: Mapping[str, ResearchClaim], valid_change_ids: set,
) -> tuple[Optional[dict], list[RejectedItem]]:
    rejections: list[RejectedItem] = []

    def reject(field: Optional[str], reason: AlternativeHypothesisRejectionReason, detail: str) -> tuple[None, list[RejectedItem]]:
        rejections.append(RejectedItem(index=index, field=field, reason=reason, detail=detail))
        return None, rejections

    if not isinstance(raw, Mapping):
        return reject(None, AlternativeHypothesisRejectionReason.INVALID_FIELD_TYPE, f"hypothesis must be a mapping, got {type(raw).__name__}")
    unknown = set(raw.keys()) - _HYPOTHESIS_ALLOWED_KEYS
    if unknown:
        return reject(None, AlternativeHypothesisRejectionReason.UNKNOWN_FIELD, f"unrecognized field(s) {sorted(unknown)}")

    required_text_fields: dict[str, str] = {}
    for field_name in ("statement", "mechanism", "challenged_consensus_assumption", "valuation_consequence_if_true"):
        value = raw.get(field_name)
        if not isinstance(value, str) or not value.strip():
            return reject(field_name, AlternativeHypothesisRejectionReason.MISSING_REQUIRED_FIELD, "must be a non-empty string")
        required_text_fields[field_name] = value.strip()

    catalysts_and_timing = raw.get("catalysts_and_timing")
    if catalysts_and_timing is not None and (not isinstance(catalysts_and_timing, str) or not catalysts_and_timing.strip()):
        return reject("catalysts_and_timing", AlternativeHypothesisRejectionReason.INVALID_FIELD_TYPE, "must be a non-empty string or null")

    required_assumptions = _validate_string_list(raw.get("required_assumptions"))
    if required_assumptions is None:
        return reject("required_assumptions", AlternativeHypothesisRejectionReason.INVALID_FIELD_TYPE, "must be a list of non-empty strings")
    expected_observable_consequences = _validate_string_list(raw.get("expected_observable_consequences"))
    if expected_observable_consequences is None:
        return reject("expected_observable_consequences", AlternativeHypothesisRejectionReason.INVALID_FIELD_TYPE, "must be a list of non-empty strings")
    falsifiers = _validate_string_list(raw.get("falsifiers"))
    if falsifiers is None:
        return reject("falsifiers", AlternativeHypothesisRejectionReason.INVALID_FIELD_TYPE, "must be a list of non-empty strings")

    reflected_in_price = raw.get("reflected_in_price")
    if reflected_in_price is not None and not isinstance(reflected_in_price, bool):
        return reject("reflected_in_price", AlternativeHypothesisRejectionReason.INVALID_FIELD_TYPE, "must be a bool or null")

    source_change_candidate_id = raw.get("source_change_candidate_id")
    if source_change_candidate_id is not None:
        if not isinstance(source_change_candidate_id, str) or not source_change_candidate_id:
            return reject("source_change_candidate_id", AlternativeHypothesisRejectionReason.INVALID_FIELD_TYPE, "must be a non-empty string or null")
        if source_change_candidate_id not in valid_change_ids:
            return reject("source_change_candidate_id", AlternativeHypothesisRejectionReason.INVENTED_CHANGE_REFERENCE, f"{source_change_candidate_id!r} not among the explicitly supplied change_context")

    if _contains_disallowed_term(
        required_text_fields["statement"], required_text_fields["mechanism"],
        required_text_fields["challenged_consensus_assumption"], required_text_fields["valuation_consequence_if_true"],
        catalysts_and_timing, *required_assumptions, *expected_observable_consequences, *falsifiers,
    ):
        return reject(None, AlternativeHypothesisRejectionReason.DISALLOWED_FREE_TEXT, "contains a disallowed investment-conclusion-shaped term")

    supporting_ids: list[str] = []
    for claim_id in raw.get("supporting_evidence_claim_ids", []) or []:
        if not isinstance(claim_id, str) or claim_id not in claims_by_id:
            rejections.append(RejectedItem(index=index, field="supporting_evidence_claim_ids", reason=AlternativeHypothesisRejectionReason.INVENTED_CLAIM_ID, detail=f"{claim_id!r} not among the explicitly supplied input claims"))
            continue
        supporting_ids.append(claim_id)

    contradicting_ids: list[str] = []
    for claim_id in raw.get("contradicting_evidence_claim_ids", []) or []:
        if not isinstance(claim_id, str) or claim_id not in claims_by_id:
            rejections.append(RejectedItem(index=index, field="contradicting_evidence_claim_ids", reason=AlternativeHypothesisRejectionReason.INVENTED_CLAIM_ID, detail=f"{claim_id!r} not among the explicitly supplied input claims"))
            continue
        contradicting_ids.append(claim_id)

    is_valid_confidence, confidence = _validate_confidence(raw.get("confidence"))
    if not is_valid_confidence:
        rejections.append(RejectedItem(index=index, field="confidence", reason=AlternativeHypothesisRejectionReason.CONFIDENCE_OUT_OF_RANGE, detail="must be null or a number in [0, 1]"))
        confidence = None

    return {
        **required_text_fields,
        "catalysts_and_timing": catalysts_and_timing,
        "required_assumptions": tuple(required_assumptions),
        "expected_observable_consequences": tuple(expected_observable_consequences),
        "falsifiers": tuple(falsifiers),
        "reflected_in_price": reflected_in_price,
        "supporting_evidence_claim_ids": tuple(supporting_ids),
        "contradicting_evidence_claim_ids": tuple(contradicting_ids),
        "source_change_candidate_id": source_change_candidate_id,
        "confidence": confidence,
    }, rejections


class AlternativeHypothesisAnalyst:
    """Same stage separation as every other Phase 5 role, mirroring
    `AdversarialAnalyst`'s own shape exactly:

        EXPLICIT VALIDATED INPUTS (real ResearchClaims / an optional real
                                    ExpectationsInterpretation, both
                                    eagerly checked for PIT ordering and
                                    company/security association before
                                    the model ever sees them)
        -> LLM GENERATION          (self._semantic_fn -- opaque, untrusted)
        -> STRICT DETERMINISTIC VALIDATION (this module's helpers)
        -> TYPED ALTERNATIVE HYPOTHESES    (AlternativeHypothesis)

    Never calls the semantic function with anything the caller has not
    already proven is real, in-scope, and not from the future; never
    invents a hypothesis of its own."""

    def __init__(self, *, hypotheses: AlternativeHypothesisRepository, semantic_fn: AlternativeHypothesisSemanticFn) -> None:
        self._hypotheses = hypotheses
        self._semantic_fn = semantic_fn

    def generate(
        self,
        *,
        company_id: str,
        security_id: Optional[str],
        claims: Sequence[ResearchClaim] = (),
        expectations_interpretation: Optional[ExpectationsInterpretation] = None,
        change_context: Sequence[tuple[str, str, str]] = (),
        as_of: dt.datetime,
        detected_at: dt.datetime,
        run_id: str,
        methodology_version: str,
        model_name: str,
        model_version: str,
        prompt_version: str,
    ) -> AlternativeHypothesisGenerationResult:
        require_timezone_aware("as_of", as_of)
        require_timezone_aware("detected_at", detected_at)

        for claim in claims:
            if claim.publicly_available_at > as_of:
                raise AlternativeHypothesisValidationError(
                    f"ResearchClaim {claim.claim_id!r} is not publicly available until "
                    f"{claim.publicly_available_at}, which is after as_of={as_of}"
                )
            if claim.company_id is not None and claim.company_id != company_id:
                raise AlternativeHypothesisValidationError(
                    f"ResearchClaim {claim.claim_id!r} belongs to company {claim.company_id!r}, not the "
                    f"targeted company {company_id!r}"
                )

        if expectations_interpretation is not None:
            if expectations_interpretation.as_of_time > as_of:
                raise AlternativeHypothesisValidationError(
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
                raise AlternativeHypothesisValidationError(mismatch)

        sorted_claims = tuple(sorted(claims, key=lambda c: c.claim_id))
        sorted_change_context = tuple(sorted(change_context, key=lambda c: c[0]))
        claims_by_id = {c.claim_id: c for c in sorted_claims}
        valid_change_ids = {cid for cid, _, _ in sorted_change_context}
        expectations_interpretation_id = (
            expectations_interpretation.interpretation_id if expectations_interpretation is not None else None
        )

        input_hash = canonical_hash({
            "company_id": company_id, "security_id": security_id,
            "claim_ids": [c.claim_id for c in sorted_claims],
            "expectations_interpretation_id": expectations_interpretation_id,
            "change_context": [list(c) for c in sorted_change_context],
        })

        inputs = AlternativeHypothesisGenerationInputs(
            company_id=company_id, security_id=security_id, claims=sorted_claims,
            expectations_interpretation=expectations_interpretation, change_context=sorted_change_context,
        )
        started = time.perf_counter()
        raw_output = self._semantic_fn(inputs)
        latency_ms = (time.perf_counter() - started) * 1000.0

        top = _validate_top_level(raw_output)

        hypotheses: list[AlternativeHypothesis] = []
        all_rejections: list[RejectedItem] = []
        for index, raw_hypothesis in enumerate(top["hypotheses_raw"]):
            validated, rejections = _validate_hypothesis(
                raw_hypothesis, index=index, claims_by_id=claims_by_id, valid_change_ids=valid_change_ids,
            )
            all_rejections.extend(rejections)
            if validated is None:
                continue
            hypothesis = AlternativeHypothesis(
                hypothesis_id=f"{run_id}-alt-hyp-{index + 1}",
                run_id=run_id, methodology_version=methodology_version,
                company_id=company_id, security_id=security_id,
                statement=validated["statement"], mechanism=validated["mechanism"],
                challenged_consensus_assumption=validated["challenged_consensus_assumption"],
                expectations_interpretation_id=expectations_interpretation_id,
                supporting_evidence_claim_ids=validated["supporting_evidence_claim_ids"],
                contradicting_evidence_claim_ids=validated["contradicting_evidence_claim_ids"],
                supporting_adversarial_challenge_ids=(),
                source_change_candidate_id=validated["source_change_candidate_id"],
                required_assumptions=validated["required_assumptions"],
                expected_observable_consequences=validated["expected_observable_consequences"],
                falsifiers=validated["falsifiers"],
                catalysts_and_timing=validated["catalysts_and_timing"],
                valuation_consequence_if_true=validated["valuation_consequence_if_true"],
                reflected_in_price=validated["reflected_in_price"],
                status=AlternativeHypothesisStatus.OPEN,
                confidence=validated["confidence"],
                as_of_time=as_of, detected_at=detected_at, ingested_at=detected_at, recorded_at=detected_at,
                model_name=model_name, model_version=model_version, prompt_version=prompt_version,
                input_hash=input_hash, latency_ms=latency_ms,
            )
            self._hypotheses.add(hypothesis)
            hypotheses.append(hypothesis)

        return AlternativeHypothesisGenerationResult(
            hypotheses=tuple(hypotheses), rejected_items=tuple(all_rejections), unknowns=top["unknowns"],
            model_name=model_name, model_version=model_version, prompt_version=prompt_version,
            input_hash=input_hash, latency_ms=latency_ms,
        )
