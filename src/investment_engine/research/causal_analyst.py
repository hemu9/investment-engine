"""The Causal Analyst, per docs/ENGINE_SPEC.md §26, §27, §33.2.

Enforces the same stage separation as the Evidence Extractor
(evidence_extractor.py), with typed inputs instead of raw text:

    TYPED INPUTS (ChangeCandidate?, ResearchClaims, EventRepricing?)
    -> LLM CAUSAL INTERPRETATION   (self._semantic_fn — opaque, untrusted)
    -> STRICT SCHEMA VALIDATION    (this module — deterministic, no LLM)
    -> TYPED CAUSAL OUTPUT         (CausalAnalysis, causal.py)

The inputs themselves are never recomputed — this module takes an already
-resolved `ChangeCandidate` (Phase 2), an explicit, caller-curated list of
`ResearchClaim`s (Phase 5's own Evidence Extractor output), and an
already-resolved `EventRepricing` (Phase 3), exactly as given. Nothing
here queries "every claim about this company" or re-derives a return.

Critical epistemic rule (docs/ENGINE_SPEC.md §3.3, and the explicit
instruction not to convert "event happened + stock moved" into "event
caused stock move" merely because both are true): an edge's
`repricing_evidence.economic_interpretability` and
`overlapping_event_reference_ids` are ALWAYS copied from the real,
caller-supplied `EventRepricing` object — an LLM-proposed value for
either is never read, let alone trusted. An LLM may only propose which
`RepricingEvidenceRole` it wants; `_build_repricing_evidence` decides
whether that role is actually permitted given the real interpretability
status, and rejects the edge outright (never silently downgrades it) if
not — see causal.py's `RepricingEvidenceRef` for why CLEAN_SUPPORTIVE
_EVIDENCE is structurally unreachable except when genuinely CLEAN.
"""

from __future__ import annotations

import datetime as dt
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping, Optional, Protocol, Sequence

from investment_engine._immutable import canonical_hash
from investment_engine.change_discovery.change_candidate import ChangeCandidate
from investment_engine.change_discovery.enums import Direction
from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.repricing.enums import EconomicInterpretabilityStatus
from investment_engine.repricing.event_repricing import EventRepricing
from investment_engine.research.causal import (
    CausalAnalysis,
    CausalAnalysisRepository,
    CausalEdge,
    PossibleCause,
    RepricingEvidenceRef,
    RepricingEvidenceRole,
)
from investment_engine.research.claims import ResearchClaim
from investment_engine.research.errors import CausalAnalysisValidationError

_TOP_LEVEL_ALLOWED_KEYS = frozenset(
    {"observed_change", "possible_causes", "preferred_cause_id", "preferred_explanation_rationale",
     "persistence", "financial_consequences", "unknowns"}
)
_CAUSE_ALLOWED_KEYS = frozenset({"cause_id", "description", "edges"})
_EDGE_ALLOWED_KEYS = frozenset(
    {"from_node", "to_node", "relationship", "direction", "evidence_ids", "contradictory_evidence_ids",
     "confidence", "horizon", "falsification_condition", "repricing_evidence"}
)
_REPRICING_EVIDENCE_ALLOWED_KEYS = frozenset({"role"})
_VALID_DIRECTIONS = {member.value for member in Direction}
_VALID_REPRICING_ROLES = {member.value for member in RepricingEvidenceRole}


@dataclass(frozen=True)
class CausalAnalysisInputs:
    """The complete, explicit, already-point-in-time-valid input set
    passed to the semantic function. Never assembled by querying "every
    claim about this company" — the caller chooses exactly what goes in."""

    change_candidate: Optional[ChangeCandidate]
    claims: tuple[ResearchClaim, ...]
    event_repricing: Optional[EventRepricing]


class CausalSemanticFn(Protocol):
    """A caller-injected, opaque LLM-calling function. Its return value is
    completely untrusted."""

    def __call__(self, inputs: CausalAnalysisInputs) -> Any: ...


class CausalRejectionReason(Enum):
    MISSING_REQUIRED_FIELD = "MISSING_REQUIRED_FIELD"
    UNKNOWN_FIELD = "UNKNOWN_FIELD"
    INVALID_FIELD_TYPE = "INVALID_FIELD_TYPE"
    INVALID_DIRECTION = "INVALID_DIRECTION"
    INVENTED_EVIDENCE_ID = "INVENTED_EVIDENCE_ID"
    CONFIDENCE_OUT_OF_RANGE = "CONFIDENCE_OUT_OF_RANGE"
    REPRICING_NOT_PROVIDED = "REPRICING_NOT_PROVIDED"
    REPRICING_ROLE_MISMATCH = "REPRICING_ROLE_MISMATCH"
    NO_VALID_EDGES = "NO_VALID_EDGES"


@dataclass(frozen=True)
class RejectedItem:
    location: str
    reason: CausalRejectionReason
    detail: str


@dataclass(frozen=True)
class CausalAnalysisResult:
    """Everything one Causal Analyst call produced, successes and
    rejections alike (CLAUDE.md: preserve negative evidence)."""

    analysis: CausalAnalysis
    rejected_items: tuple[RejectedItem, ...]
    preferred_cause_downgrade_reason: Optional[str]

    model_name: str
    model_version: str
    prompt_version: str
    input_hash: str
    latency_ms: float
    run_id: str
    methodology_version: str


def _reject(location: str, reason: CausalRejectionReason, detail: str) -> RejectedItem:
    return RejectedItem(location=location, reason=reason, detail=detail)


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
        raise CausalAnalysisValidationError(
            f"causal interpretation output must be a mapping, got {type(raw_output).__name__}"
        )
    unknown = set(raw_output.keys()) - _TOP_LEVEL_ALLOWED_KEYS
    if unknown:
        raise CausalAnalysisValidationError(
            f"causal interpretation output has unrecognized top-level field(s) {sorted(unknown)}; only "
            f"{sorted(_TOP_LEVEL_ALLOWED_KEYS)} are permitted"
        )
    observed_change = raw_output.get("observed_change")
    if not isinstance(observed_change, str) or not observed_change.strip():
        raise CausalAnalysisValidationError("'observed_change' must be a non-empty string")

    possible_causes = raw_output.get("possible_causes", [])
    if not isinstance(possible_causes, list):
        raise CausalAnalysisValidationError(f"'possible_causes' must be a list, got {type(possible_causes).__name__}")

    unknowns = raw_output.get("unknowns", [])
    if not isinstance(unknowns, list) or not all(isinstance(u, str) and u for u in unknowns):
        raise CausalAnalysisValidationError("'unknowns' must be a list of non-empty strings")

    for name in ("preferred_cause_id", "preferred_explanation_rationale", "persistence", "financial_consequences"):
        value = raw_output.get(name)
        if value is not None and not isinstance(value, str):
            raise CausalAnalysisValidationError(f"{name!r} must be a string or null")

    return {
        "observed_change": observed_change.strip(),
        "possible_causes": possible_causes,
        "preferred_cause_id": raw_output.get("preferred_cause_id"),
        "preferred_explanation_rationale": raw_output.get("preferred_explanation_rationale"),
        "persistence": raw_output.get("persistence"),
        "financial_consequences": raw_output.get("financial_consequences"),
        "unknowns": tuple(unknowns),
    }


def _validate_repricing_evidence(
    raw_ref: Any, *, location: str, event_repricing: Optional[EventRepricing],
) -> RejectedItem | Optional[RepricingEvidenceRef]:
    """Returns None if no repricing_evidence was requested at all (a
    perfectly valid edge). An LLM may only propose a `role`; every other
    field is copied from the real EventRepricing, never accepted from
    `raw_ref`."""
    if raw_ref is None:
        return None
    if not isinstance(raw_ref, Mapping):
        return _reject(location, CausalRejectionReason.INVALID_FIELD_TYPE, "repricing_evidence must be a mapping")
    unknown = set(raw_ref.keys()) - _REPRICING_EVIDENCE_ALLOWED_KEYS
    if unknown:
        return _reject(
            location, CausalRejectionReason.UNKNOWN_FIELD,
            f"repricing_evidence has unrecognized field(s) {sorted(unknown)}",
        )
    role_value = raw_ref.get("role")
    if role_value not in _VALID_REPRICING_ROLES:
        return _reject(
            location, CausalRejectionReason.INVALID_FIELD_TYPE,
            f"repricing_evidence.role must be one of {sorted(_VALID_REPRICING_ROLES)}, got {role_value!r}",
        )
    if event_repricing is None:
        return _reject(
            location, CausalRejectionReason.REPRICING_NOT_PROVIDED,
            "repricing_evidence was requested but no EventRepricing was supplied as an input",
        )
    role = RepricingEvidenceRole(role_value)
    if role is RepricingEvidenceRole.CLEAN_SUPPORTIVE_EVIDENCE and (
        event_repricing.economic_interpretability is not EconomicInterpretabilityStatus.CLEAN
    ):
        return _reject(
            location, CausalRejectionReason.REPRICING_ROLE_MISMATCH,
            "requested CLEAN_SUPPORTIVE_EVIDENCE but the real EventRepricing's economic_interpretability is "
            f"{event_repricing.economic_interpretability.value}, not CLEAN",
        )
    return RepricingEvidenceRef(
        event_repricing_id=event_repricing.event_repricing_id,
        economic_interpretability=event_repricing.economic_interpretability,
        overlapping_event_reference_ids=event_repricing.overlapping_event_reference_ids,
        role=role,
    )


def _validate_edge(
    raw_edge: Any, *, location: str, claims_by_id: Mapping[str, ResearchClaim],
    event_repricing: Optional[EventRepricing], run_id: str, methodology_version: str, edge_id: str,
) -> RejectedItem | CausalEdge:
    if not isinstance(raw_edge, Mapping):
        return _reject(location, CausalRejectionReason.INVALID_FIELD_TYPE, f"edge must be a mapping, got {type(raw_edge).__name__}")
    unknown = set(raw_edge.keys()) - _EDGE_ALLOWED_KEYS
    if unknown:
        return _reject(location, CausalRejectionReason.UNKNOWN_FIELD, f"unrecognized field(s) {sorted(unknown)}")

    for name in ("from_node", "to_node", "relationship"):
        value = raw_edge.get(name)
        if not isinstance(value, str) or not value.strip():
            return _reject(location, CausalRejectionReason.MISSING_REQUIRED_FIELD, f"{name!r} is missing, empty, or not a string")

    direction_raw = raw_edge.get("direction")
    if direction_raw is not None and direction_raw not in _VALID_DIRECTIONS:
        return _reject(location, CausalRejectionReason.INVALID_DIRECTION, f"direction must be null or one of {sorted(_VALID_DIRECTIONS)}, got {direction_raw!r}")
    direction = Direction(direction_raw) if direction_raw is not None else None

    evidence_ids = raw_edge.get("evidence_ids", [])
    contradictory_ids = raw_edge.get("contradictory_evidence_ids", [])
    if not isinstance(evidence_ids, list) or not isinstance(contradictory_ids, list):
        return _reject(location, CausalRejectionReason.INVALID_FIELD_TYPE, "evidence_ids/contradictory_evidence_ids must be lists")
    for claim_id in (*evidence_ids, *contradictory_ids):
        if not isinstance(claim_id, str) or claim_id not in claims_by_id:
            return _reject(
                location, CausalRejectionReason.INVENTED_EVIDENCE_ID,
                f"evidence id {claim_id!r} was not among the explicitly supplied input claims",
            )

    is_valid, confidence = _validate_confidence(raw_edge.get("confidence"))
    if not is_valid:
        return _reject(location, CausalRejectionReason.CONFIDENCE_OUT_OF_RANGE, f"confidence must be null or a number in [0, 1], got {raw_edge.get('confidence')!r}")

    horizon = raw_edge.get("horizon")
    if horizon is not None and not isinstance(horizon, str):
        return _reject(location, CausalRejectionReason.INVALID_FIELD_TYPE, "horizon must be a string or null")

    falsifier = raw_edge.get("falsification_condition")
    if falsifier is not None and not isinstance(falsifier, str):
        return _reject(location, CausalRejectionReason.INVALID_FIELD_TYPE, "falsification_condition must be a string or null")

    repricing_outcome = _validate_repricing_evidence(
        raw_edge.get("repricing_evidence"), location=location, event_repricing=event_repricing,
    )
    if isinstance(repricing_outcome, RejectedItem):
        return repricing_outcome

    return CausalEdge(
        edge_id=edge_id, run_id=run_id, methodology_version=methodology_version,
        from_node=raw_edge["from_node"].strip(), to_node=raw_edge["to_node"].strip(),
        relationship=raw_edge["relationship"].strip(), direction=direction,
        evidence_ids=tuple(evidence_ids), contradictory_evidence_ids=tuple(contradictory_ids),
        confidence=confidence, horizon=horizon, falsification_condition=falsifier,
        repricing_evidence=repricing_outcome,
    )


def _validate_cause(
    raw_cause: Any, *, index: int, claims_by_id: Mapping[str, ResearchClaim],
    event_repricing: Optional[EventRepricing], run_id: str, methodology_version: str, seq_start: int,
) -> tuple[Optional[PossibleCause], list[RejectedItem], int]:
    """Returns (cause_or_none, rejections, next_seq)."""
    location = f"possible_causes[{index}]"
    rejections: list[RejectedItem] = []
    if not isinstance(raw_cause, Mapping):
        return None, [_reject(location, CausalRejectionReason.INVALID_FIELD_TYPE, f"cause must be a mapping, got {type(raw_cause).__name__}")], seq_start
    unknown = set(raw_cause.keys()) - _CAUSE_ALLOWED_KEYS
    if unknown:
        return None, [_reject(location, CausalRejectionReason.UNKNOWN_FIELD, f"unrecognized field(s) {sorted(unknown)}")], seq_start

    description = raw_cause.get("description")
    if not isinstance(description, str) or not description.strip():
        return None, [_reject(location, CausalRejectionReason.MISSING_REQUIRED_FIELD, "'description' is missing, empty, or not a string")], seq_start

    raw_cause_id = raw_cause.get("cause_id")
    cause_id = raw_cause_id if isinstance(raw_cause_id, str) and raw_cause_id.strip() else f"cause-{index}"

    raw_edges = raw_cause.get("edges", [])
    if not isinstance(raw_edges, list):
        return None, [_reject(location, CausalRejectionReason.INVALID_FIELD_TYPE, "'edges' must be a list")], seq_start

    seq = seq_start
    valid_edges: list[CausalEdge] = []
    for edge_index, raw_edge in enumerate(raw_edges):
        seq += 1
        edge_location = f"{location}.edges[{edge_index}]"
        outcome = _validate_edge(
            raw_edge, location=edge_location, claims_by_id=claims_by_id, event_repricing=event_repricing,
            run_id=run_id, methodology_version=methodology_version, edge_id=f"{run_id}-edge-{seq}",
        )
        if isinstance(outcome, RejectedItem):
            rejections.append(outcome)
            continue
        valid_edges.append(outcome)

    if not valid_edges:
        rejections.append(_reject(location, CausalRejectionReason.NO_VALID_EDGES, "no edge in this cause survived validation"))
        return None, rejections, seq

    return PossibleCause(cause_id=cause_id, description=description.strip(), edges=tuple(valid_edges)), rejections, seq


class CausalAnalyst:
    """Produces one `CausalAnalysis` from an explicit, caller-curated
    input set. No batch mode, no "fetch everything about this company" —
    the caller decides exactly what evidence and repricing context are in
    scope, per the instruction that inputs be explicit and reviewable."""

    def __init__(self, *, analyses: CausalAnalysisRepository, semantic_fn: CausalSemanticFn) -> None:
        self._analyses = analyses
        self._semantic_fn = semantic_fn

    def analyze(
        self,
        *,
        company_id: str,
        security_id: Optional[str],
        change_candidate: Optional[ChangeCandidate],
        claims: Sequence[ResearchClaim],
        event_repricing: Optional[EventRepricing],
        as_of: dt.datetime,
        detected_at: dt.datetime,
        run_id: str,
        methodology_version: str,
        model_name: str,
        model_version: str,
        prompt_version: str,
    ) -> CausalAnalysisResult:
        require_timezone_aware("as_of", as_of)
        require_timezone_aware("detected_at", detected_at)

        # Hard caller-contract checks, eager and loud — these are
        # explicitly chosen inputs, so a violation is a caller bug, not a
        # per-item defect (docs/ENGINE_SPEC.md §3.1: point-in-time
        # correctness). Never silently dropped or excluded.
        for claim in claims:
            if claim.publicly_available_at > as_of:
                raise CausalAnalysisValidationError(
                    f"ResearchClaim {claim.claim_id!r} is not publicly available until "
                    f"{claim.publicly_available_at}, which is after as_of={as_of}"
                )
        if change_candidate is not None and change_candidate.evaluation_as_of > as_of:
            raise CausalAnalysisValidationError(
                f"ChangeCandidate {change_candidate.candidate_id!r}'s own evaluation_as_of "
                f"({change_candidate.evaluation_as_of}) is after this analysis's as_of={as_of}"
            )
        if event_repricing is not None and event_repricing.evaluation_as_of > as_of:
            raise CausalAnalysisValidationError(
                f"EventRepricing {event_repricing.event_repricing_id!r}'s own evaluation_as_of "
                f"({event_repricing.evaluation_as_of}) is after this analysis's as_of={as_of}"
            )

        claims_tuple = tuple(claims)
        claims_by_id = {c.claim_id: c for c in claims_tuple}
        input_hash = canonical_hash(
            {
                "change_candidate_id": change_candidate.candidate_id if change_candidate else None,
                "claim_ids": sorted(claims_by_id),
                "event_repricing_id": event_repricing.event_repricing_id if event_repricing else None,
            }
        )

        inputs = CausalAnalysisInputs(change_candidate=change_candidate, claims=claims_tuple, event_repricing=event_repricing)
        started = time.perf_counter()
        raw_output = self._semantic_fn(inputs)
        latency_ms = (time.perf_counter() - started) * 1000.0

        parsed = _validate_top_level(raw_output)

        rejected: list[RejectedItem] = []
        possible_causes: list[PossibleCause] = []
        seq = 0
        for index, raw_cause in enumerate(parsed["possible_causes"]):
            cause, rejections, seq = _validate_cause(
                raw_cause, index=index, claims_by_id=claims_by_id, event_repricing=event_repricing,
                run_id=run_id, methodology_version=methodology_version, seq_start=seq,
            )
            rejected.extend(rejections)
            if cause is not None:
                possible_causes.append(cause)

        preferred_cause_id = parsed["preferred_cause_id"]
        rationale = parsed["preferred_explanation_rationale"]
        downgrade_reason: Optional[str] = None
        if preferred_cause_id is not None:
            preferred = next((c for c in possible_causes if c.cause_id == preferred_cause_id), None)
            if preferred is None:
                downgrade_reason = f"requested preferred_cause_id {preferred_cause_id!r} did not survive validation"
                preferred_cause_id, rationale = None, None
            elif not rationale or not rationale.strip():
                downgrade_reason = "a preferred_cause_id was requested without a preferred_explanation_rationale"
                preferred_cause_id, rationale = None, None
            elif any(e.confidence is None or e.falsification_condition is None for e in preferred.edges):
                downgrade_reason = (
                    f"preferred cause {preferred_cause_id!r} has at least one edge missing confidence or "
                    "falsification_condition"
                )
                preferred_cause_id, rationale = None, None

        analysis = CausalAnalysis(
            analysis_id=f"{run_id}-causal-1",
            run_id=run_id,
            methodology_version=methodology_version,
            company_id=company_id,
            security_id=security_id,
            change_candidate_id=change_candidate.candidate_id if change_candidate else None,
            event_repricing_id=event_repricing.event_repricing_id if event_repricing else None,
            observed_change=parsed["observed_change"],
            possible_causes=tuple(possible_causes),
            preferred_cause_id=preferred_cause_id,
            preferred_explanation_rationale=rationale,
            persistence=parsed["persistence"],
            financial_consequences=parsed["financial_consequences"],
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
        self._analyses.add(analysis)

        return CausalAnalysisResult(
            analysis=analysis,
            rejected_items=tuple(rejected),
            preferred_cause_downgrade_reason=downgrade_reason,
            model_name=model_name,
            model_version=model_version,
            prompt_version=prompt_version,
            input_hash=input_hash,
            latency_ms=latency_ms,
            run_id=run_id,
            methodology_version=methodology_version,
        )
