"""The Expectations Analyst, per docs/ENGINE_SPEC.md §33.3.

Enforces the same stage separation as the Evidence Extractor and Causal
Analyst:

    TYPED INPUT (ExpectationsGap, CausalAnalysis?, ResearchClaims)
    -> LLM INTERPRETATION      (self._semantic_fn — opaque, untrusted)
    -> STRICT SCHEMA VALIDATION (this module — deterministic, no LLM)
    -> TYPED OUTPUT            (ExpectationsInterpretation, expectations.py)

Critical boundary (docs/ENGINE_SPEC.md §33.3: "Does not create implied
expectations from imagination"): the raw-output schema this module
accepts (`_TOP_LEVEL_ALLOWED_KEYS`) has NO field for a numeric implied
value, a market price, a sensitivity range, a consensus figure, an
identifiability/applicability status, or a recommendation/trade action.
Every one of those is either read exclusively from the real
`ExpectationsGap`/`IdentifiabilityAssessment` objects (never from
`raw_output`) or does not exist as a concept this module represents at
all. An LLM literally has no field to put such a value in — this is a
schema-allowlist guarantee, not a runtime content check.
"""

from __future__ import annotations

import datetime as dt
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping, Optional, Protocol, Sequence

from investment_engine._immutable import canonical_hash
from investment_engine.expectations.expectations_gap import ExpectationsGap
from investment_engine.expectations.identifiability import IdentifiabilityStatus, ModelApplicabilityStatus
from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.research.causal import CausalAnalysis
from investment_engine.research.claims import ResearchClaim
from investment_engine.research.errors import ExpectationsInterpretationValidationError
from investment_engine.research.expectations import (
    ExpectationsInterpretation,
    ExpectationsInterpretationRepository,
)

_TOP_LEVEL_ALLOWED_KEYS = frozenset(
    {"interpretation_text", "business_evidence_claim_ids", "evidence_against_interpretation",
     "supporting_causal_edge_ids", "unknowns", "falsifier", "confidence", "potential_mismatch_note"}
)
_MEANINGFUL_IDENTIFIABILITY = frozenset({IdentifiabilityStatus.IDENTIFIED, IdentifiabilityStatus.PARTIALLY_IDENTIFIED})


@dataclass(frozen=True)
class ExpectationsAnalysisInputs:
    """The complete, explicit, already-point-in-time-valid input set
    passed to the semantic function. `expectations_gap` and its
    `identifiability` are read-only here — nothing in this module ever
    writes back into Phase 4's objects."""

    expectations_gap: ExpectationsGap
    causal_analysis: Optional[CausalAnalysis]
    claims: tuple[ResearchClaim, ...]


class ExpectationsSemanticFn(Protocol):
    """A caller-injected, opaque LLM-calling function. Its return value is
    completely untrusted."""

    def __call__(self, inputs: ExpectationsAnalysisInputs) -> Any: ...


class ExpectationsRejectionReason(Enum):
    INVENTED_CLAIM_ID = "INVENTED_CLAIM_ID"
    INVENTED_CAUSAL_EDGE_ID = "INVENTED_CAUSAL_EDGE_ID"
    CONFIDENCE_OUT_OF_RANGE = "CONFIDENCE_OUT_OF_RANGE"
    MISMATCH_NOTE_NOT_MEANINGFUL = "MISMATCH_NOTE_NOT_MEANINGFUL"
    MISMATCH_NOTE_WITHOUT_BUSINESS_SUPPORT = "MISMATCH_NOTE_WITHOUT_BUSINESS_SUPPORT"


@dataclass(frozen=True)
class RejectedReference:
    field: str
    value: str
    reason: ExpectationsRejectionReason
    detail: str


@dataclass(frozen=True)
class ExpectationsInterpretationResult:
    """Everything one interpretation call produced, including anything
    dropped along the way (CLAUDE.md: preserve negative evidence)."""

    interpretation: ExpectationsInterpretation
    rejected_references: tuple[RejectedReference, ...]

    model_name: str
    model_version: str
    prompt_version: str
    input_hash: str
    latency_ms: float
    run_id: str
    methodology_version: str


def _validate_top_level(raw_output: Any) -> dict[str, Any]:
    if not isinstance(raw_output, Mapping):
        raise ExpectationsInterpretationValidationError(
            f"interpretation output must be a mapping, got {type(raw_output).__name__}"
        )
    unknown = set(raw_output.keys()) - _TOP_LEVEL_ALLOWED_KEYS
    if unknown:
        raise ExpectationsInterpretationValidationError(
            f"interpretation output has unrecognized top-level field(s) {sorted(unknown)}; only "
            f"{sorted(_TOP_LEVEL_ALLOWED_KEYS)} are permitted — there is no field for a restated Phase 4 "
            "number, a consensus figure, or a recommendation/trade action"
        )

    interpretation_text = raw_output.get("interpretation_text")
    if not isinstance(interpretation_text, str) or not interpretation_text.strip():
        raise ExpectationsInterpretationValidationError("'interpretation_text' must be a non-empty string")

    for name in ("business_evidence_claim_ids", "evidence_against_interpretation", "supporting_causal_edge_ids", "unknowns"):
        value = raw_output.get(name, [])
        if not isinstance(value, list) or not all(isinstance(v, str) and v for v in value):
            raise ExpectationsInterpretationValidationError(f"{name!r} must be a list of non-empty strings")

    falsifier = raw_output.get("falsifier")
    if falsifier is not None and not isinstance(falsifier, str):
        raise ExpectationsInterpretationValidationError("'falsifier' must be a string or null")

    confidence = raw_output.get("confidence")
    if confidence is not None and (not isinstance(confidence, (int, float)) or isinstance(confidence, bool)):
        raise ExpectationsInterpretationValidationError("'confidence' must be a number or null")

    mismatch_note = raw_output.get("potential_mismatch_note")
    if mismatch_note is not None and (not isinstance(mismatch_note, str) or not mismatch_note.strip()):
        raise ExpectationsInterpretationValidationError("'potential_mismatch_note' must be a non-empty string or null")

    return {
        "interpretation_text": interpretation_text.strip(),
        "business_evidence_claim_ids": tuple(raw_output.get("business_evidence_claim_ids", [])),
        "evidence_against_interpretation": tuple(raw_output.get("evidence_against_interpretation", [])),
        "supporting_causal_edge_ids": tuple(raw_output.get("supporting_causal_edge_ids", [])),
        "unknowns": tuple(raw_output.get("unknowns", [])),
        "falsifier": falsifier,
        "confidence": float(confidence) if confidence is not None else None,
        "potential_mismatch_note": mismatch_note,
    }


class ExpectationsAnalyst:
    """Interprets one already-computed `ExpectationsGap`. Never
    recomputes the reverse DCF, never reads a Phase 4 numeric/status field
    from LLM output — those are always read from the real, typed
    `ExpectationsGap`/`IdentifiabilityAssessment` objects passed in."""

    def __init__(
        self, *, interpretations: ExpectationsInterpretationRepository, semantic_fn: ExpectationsSemanticFn,
    ) -> None:
        self._interpretations = interpretations
        self._semantic_fn = semantic_fn

    def interpret(
        self,
        expectations_gap: ExpectationsGap,
        *,
        causal_analysis: Optional[CausalAnalysis],
        claims: Sequence[ResearchClaim],
        as_of: dt.datetime,
        detected_at: dt.datetime,
        run_id: str,
        methodology_version: str,
        model_name: str,
        model_version: str,
        prompt_version: str,
    ) -> ExpectationsInterpretationResult:
        require_timezone_aware("as_of", as_of)
        require_timezone_aware("detected_at", detected_at)

        # Hard caller-contract checks, eager and loud (matches
        # CausalAnalyst's own convention): explicitly chosen inputs, so a
        # point-in-time violation is a caller bug, not a per-item defect.
        if expectations_gap.as_of_time > as_of:
            raise ExpectationsInterpretationValidationError(
                f"ExpectationsGap {expectations_gap.expectations_gap_id!r}'s own as_of_time "
                f"({expectations_gap.as_of_time}) is after this interpretation's as_of={as_of}"
            )
        if causal_analysis is not None and causal_analysis.as_of_time > as_of:
            raise ExpectationsInterpretationValidationError(
                f"CausalAnalysis {causal_analysis.analysis_id!r}'s own as_of_time "
                f"({causal_analysis.as_of_time}) is after this interpretation's as_of={as_of}"
            )
        # Round-2 correction: a CausalAnalysis about an unrelated company/
        # security is a caller-contract violation, not contextual evidence
        # — it must never be silently accepted merely because it exists.
        # Re-verified as defense-in-depth by
        # InMemoryExpectationsInterpretationRepository at storage time.
        if causal_analysis is not None and causal_analysis.company_id != expectations_gap.company_id:
            raise ExpectationsInterpretationValidationError(
                f"CausalAnalysis {causal_analysis.analysis_id!r}'s company_id {causal_analysis.company_id!r} "
                f"does not match the ExpectationsGap's company_id {expectations_gap.company_id!r}"
            )
        if (
            causal_analysis is not None
            and causal_analysis.security_id is not None
            and expectations_gap.security_id is not None
            and causal_analysis.security_id != expectations_gap.security_id
        ):
            raise ExpectationsInterpretationValidationError(
                f"CausalAnalysis {causal_analysis.analysis_id!r}'s security_id {causal_analysis.security_id!r} "
                f"does not match the ExpectationsGap's security_id {expectations_gap.security_id!r}"
            )
        for claim in claims:
            if claim.publicly_available_at > as_of:
                raise ExpectationsInterpretationValidationError(
                    f"ResearchClaim {claim.claim_id!r} is not publicly available until "
                    f"{claim.publicly_available_at}, which is after as_of={as_of}"
                )

        claims_by_id = {c.claim_id: c for c in claims}
        real_edge_ids = (
            {edge.edge_id for cause in causal_analysis.possible_causes for edge in cause.edges}
            if causal_analysis is not None
            else set()
        )

        # Always read from the real Phase 4 objects — never from raw_output.
        identifiability_status = expectations_gap.identifiability.status if expectations_gap.identifiability is not None else None
        model_applicability = (
            expectations_gap.identifiability.model_applicability if expectations_gap.identifiability is not None else None
        )
        treated_as_meaningful = (
            model_applicability is ModelApplicabilityStatus.APPLICABLE
            and identifiability_status in _MEANINGFUL_IDENTIFIABILITY
        )

        input_hash = canonical_hash(
            {
                "expectations_gap_id": expectations_gap.expectations_gap_id,
                "causal_analysis_id": causal_analysis.analysis_id if causal_analysis is not None else None,
                "claim_ids": sorted(claims_by_id),
            }
        )

        inputs = ExpectationsAnalysisInputs(
            expectations_gap=expectations_gap, causal_analysis=causal_analysis, claims=tuple(claims),
        )
        started = time.perf_counter()
        raw_output = self._semantic_fn(inputs)
        latency_ms = (time.perf_counter() - started) * 1000.0

        parsed = _validate_top_level(raw_output)

        rejected: list[RejectedReference] = []

        def _filter_ids(field_name: str, ids: tuple[str, ...], valid_ids, reason: ExpectationsRejectionReason) -> tuple[str, ...]:
            kept = []
            for candidate_id in ids:
                if candidate_id in valid_ids:
                    kept.append(candidate_id)
                else:
                    rejected.append(
                        RejectedReference(
                            field=field_name, value=candidate_id, reason=reason,
                            detail=f"{candidate_id!r} was not among the explicitly supplied inputs",
                        )
                    )
            return tuple(kept)

        business_evidence_ids = _filter_ids(
            "business_evidence_claim_ids", parsed["business_evidence_claim_ids"], claims_by_id,
            ExpectationsRejectionReason.INVENTED_CLAIM_ID,
        )
        evidence_against_ids = _filter_ids(
            "evidence_against_interpretation", parsed["evidence_against_interpretation"], claims_by_id,
            ExpectationsRejectionReason.INVENTED_CLAIM_ID,
        )
        supporting_causal_edge_ids = _filter_ids(
            "supporting_causal_edge_ids", parsed["supporting_causal_edge_ids"], real_edge_ids,
            ExpectationsRejectionReason.INVENTED_CAUSAL_EDGE_ID,
        )

        confidence = parsed["confidence"]
        if confidence is not None and not (0.0 <= confidence <= 1.0):
            rejected.append(
                RejectedReference(
                    field="confidence", value=repr(confidence), reason=ExpectationsRejectionReason.CONFIDENCE_OUT_OF_RANGE,
                    detail="confidence must be in [0, 1]",
                )
            )
            confidence = None

        mismatch_note = parsed["potential_mismatch_note"]
        if mismatch_note is not None and not treated_as_meaningful:
            rejected.append(
                RejectedReference(
                    field="potential_mismatch_note", value=mismatch_note,
                    reason=ExpectationsRejectionReason.MISMATCH_NOTE_NOT_MEANINGFUL,
                    detail=(
                        f"identifiability_status={identifiability_status}, model_applicability="
                        f"{model_applicability} — the underlying scalar is not treated as a meaningful "
                        "market expectation, so a mismatch cannot be flagged against it"
                    ),
                )
            )
            mismatch_note = None
        elif mismatch_note is not None and not business_evidence_ids and not supporting_causal_edge_ids:
            # Round-2 correction: a "mismatch" compares the valuation-implied
            # scalar against validated BUSINESS-SIDE evidence. A meaningful
            # Phase 4 scalar is only one side of that comparison; with no
            # surviving business_evidence_claim_id/supporting_causal_edge_id
            # (whether none were proposed, or all proposed ones were
            # themselves invented and filtered out above), there is nothing
            # validated on the business side to compare against. Never
            # manufacture business evidence to keep the note alive.
            rejected.append(
                RejectedReference(
                    field="potential_mismatch_note", value=mismatch_note,
                    reason=ExpectationsRejectionReason.MISMATCH_NOTE_WITHOUT_BUSINESS_SUPPORT,
                    detail=(
                        "no business_evidence_claim_ids or supporting_causal_edge_ids survived validation — a "
                        "mismatch note requires validated business-side support to compare against, not just a "
                        "meaningful Phase 4 scalar"
                    ),
                )
            )
            mismatch_note = None

        interpretation = ExpectationsInterpretation(
            interpretation_id=f"{run_id}-expint-1",
            run_id=run_id,
            methodology_version=methodology_version,
            expectations_gap_id=expectations_gap.expectations_gap_id,
            company_id=expectations_gap.company_id,
            security_id=expectations_gap.security_id,
            interpretation_text=parsed["interpretation_text"],
            identifiability_status=identifiability_status,
            model_applicability=model_applicability,
            consensus_status=expectations_gap.consensus_and_internal_status,
            business_evidence_claim_ids=business_evidence_ids,
            evidence_against_interpretation=evidence_against_ids,
            supporting_causal_edge_ids=supporting_causal_edge_ids,
            causal_analysis_id=causal_analysis.analysis_id if causal_analysis is not None else None,
            unknowns=parsed["unknowns"],
            falsifier=parsed["falsifier"],
            confidence=confidence,
            potential_mismatch_note=mismatch_note,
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
        self._interpretations.add(interpretation)

        return ExpectationsInterpretationResult(
            interpretation=interpretation,
            rejected_references=tuple(rejected),
            model_name=model_name,
            model_version=model_version,
            prompt_version=prompt_version,
            input_hash=input_hash,
            latency_ms=latency_ms,
            run_id=run_id,
            methodology_version=methodology_version,
        )
