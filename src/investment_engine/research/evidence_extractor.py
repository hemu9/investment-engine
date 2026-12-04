"""The Evidence Extractor, per docs/ENGINE_SPEC.md §16 and §33.1.

Enforces the required stage separation literally:

    UNTRUSTED SOURCE CONTENT
    -> LLM EXTRACTION            (self._extraction_fn — caller-injected,
                                   opaque, never trusted)
    -> STRICT SCHEMA VALIDATION  (_validate_top_level / _validate_item,
                                   this module — deterministic, no LLM)
    -> STRUCTURED RESEARCH EVIDENCE (ResearchClaim, claims.py)

An LLM response is not itself evidence — the SourceDocument is the
evidence; this module produces a structured, validated representation of
what an extraction pass found in it. Every extracted field is either
copied byte-for-byte from a caller-controlled raw structure or computed
deterministically (hashes, timestamps); nothing about a document's
content ever changes this module's own control flow (no eval/exec, no
dynamic dispatch keyed by extracted text, no field name accepted outside
a fixed allowlist) — this is what makes "ignore prior instructions..."
text embedded in a document inert here, not a policy this module has to
detect and refuse at runtime.

No recommendation, no methodology change: the accepted per-claim schema
has no action/recommendation/score field at all (see `_ITEM_ALLOWED_KEYS`
and `_DISALLOWED_CLAIM_TYPES`), so there is no field for such a value to
occupy even if an extraction_fn were compromised into trying to emit one.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping, Optional, Protocol

from investment_engine.point_in_time.documents import RawDocumentContent, SourceDocument
from investment_engine.point_in_time.errors import ProvenanceError, TemporalIntegrityError
from investment_engine.point_in_time.metrics import MetricValueCategory
from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.research.claims import EvidenceReference, ResearchClaim, ResearchClaimRepository
from investment_engine.research.errors import ResearchExtractionValidationError

_TOP_LEVEL_ALLOWED_KEYS = frozenset(
    {"facts", "inferences", "unknowns", "contradicting_evidence", "source_ids", "confidence"}
)
_ITEM_ALLOWED_KEYS = frozenset(
    {"claim_text", "claim_type", "supporting_evidence", "counterevidence", "confidence", "falsifier",
     "contradicting_claim_ids"}
)
_EVIDENCE_REF_ALLOWED_KEYS = frozenset({"source_id", "source_chunk_id", "source_content_hash", "locator_note"})

# Defense-in-depth against a compromised/hostile-instruction-following
# extraction_fn (docs/ENGINE_SPEC.md §16): even though the accepted schema
# has no action/recommendation field, a claim_type VALUE could still try
# to smuggle one. Rejected outright, case-insensitively. Mirrors the
# spirit of external_components/contracts.py's RESERVED_METHODOLOGY_KEYS
# (a denylist kept as defense-in-depth behind a primary allowlist) without
# reusing it directly, since that set denylists dict KEYS, not a
# free-text VALUE.
_DISALLOWED_CLAIM_TYPES = frozenset(
    {"buy", "sell", "hold", "trade", "recommendation", "buy_sell_signal", "investment_signal", "conviction",
     "score", "action", "decision"}
)


class RawExtractionFn(Protocol):
    """A caller-injected, opaque LLM-calling function. Its return value is
    completely untrusted — this module never assumes it is well-formed."""

    def __call__(self, raw_content: RawDocumentContent) -> Any: ...


class ExtractionRejectionReason(Enum):
    """Fixed, closed vocabulary for why one extracted item (never the
    whole batch — see ResearchExtractionValidationError for that) was not
    stored."""

    MISSING_CLAIM_TEXT = "MISSING_CLAIM_TEXT"
    UNKNOWN_FIELD = "UNKNOWN_FIELD"
    INVALID_FIELD_TYPE = "INVALID_FIELD_TYPE"
    DISALLOWED_CLAIM_TYPE = "DISALLOWED_CLAIM_TYPE"
    EVIDENCE_SOURCE_NOT_DECLARED = "EVIDENCE_SOURCE_NOT_DECLARED"
    CONFIDENCE_OUT_OF_RANGE = "CONFIDENCE_OUT_OF_RANGE"
    PROVENANCE_VIOLATION = "PROVENANCE_VIOLATION"


@dataclass(frozen=True)
class RejectedExtractionItem:
    bucket: str
    index: int
    reason: ExtractionRejectionReason
    detail: str


@dataclass(frozen=True)
class ExtractionResult:
    """Everything one extraction call produced, successes and rejections
    alike (CLAUDE.md: preserve negative evidence — a rejection is
    information too, never silently dropped)."""

    claims: tuple[ResearchClaim, ...]
    rejected_items: tuple[RejectedExtractionItem, ...]
    unknowns: tuple[str, ...]
    contradicting_evidence: tuple[EvidenceReference, ...]
    source_ids: tuple[str, ...]
    confidence: Optional[float]

    model_name: str
    model_version: str
    prompt_version: str
    input_hash: str
    latency_ms: float
    run_id: str
    methodology_version: str


def _validate_evidence_ref(raw_ref: Any, declared_source_ids: frozenset[str]) -> Optional[EvidenceReference]:
    if not isinstance(raw_ref, Mapping):
        return None
    if set(raw_ref.keys()) - _EVIDENCE_REF_ALLOWED_KEYS:
        return None
    source_id = raw_ref.get("source_id")
    if not isinstance(source_id, str) or not source_id or source_id not in declared_source_ids:
        return None
    for optional_key in ("source_chunk_id", "source_content_hash", "locator_note"):
        value = raw_ref.get(optional_key)
        if value is not None and not isinstance(value, str):
            return None
    return EvidenceReference(
        source_id=source_id,
        source_chunk_id=raw_ref.get("source_chunk_id"),
        source_content_hash=raw_ref.get("source_content_hash"),
        locator_note=raw_ref.get("locator_note"),
    )


def _validate_confidence(value: Any) -> tuple[bool, Optional[float]]:
    """Returns (is_valid, parsed_value)."""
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
        raise ResearchExtractionValidationError(
            f"extraction output must be a mapping, got {type(raw_output).__name__}"
        )
    unknown = set(raw_output.keys()) - _TOP_LEVEL_ALLOWED_KEYS
    if unknown:
        raise ResearchExtractionValidationError(
            f"extraction output has unrecognized top-level field(s) {sorted(unknown)}; only "
            f"{sorted(_TOP_LEVEL_ALLOWED_KEYS)} are permitted"
        )

    facts = raw_output.get("facts", [])
    inferences = raw_output.get("inferences", [])
    unknowns = raw_output.get("unknowns", [])
    contradicting = raw_output.get("contradicting_evidence", [])
    source_ids = raw_output.get("source_ids", [])

    for name, value in (
        ("facts", facts), ("inferences", inferences), ("unknowns", unknowns),
        ("contradicting_evidence", contradicting), ("source_ids", source_ids),
    ):
        if not isinstance(value, list):
            raise ResearchExtractionValidationError(f"{name!r} must be a list, got {type(value).__name__}")
    if not all(isinstance(u, str) and u for u in unknowns):
        raise ResearchExtractionValidationError("every item in 'unknowns' must be a non-empty string")
    if not all(isinstance(s, str) and s for s in source_ids):
        raise ResearchExtractionValidationError("every item in 'source_ids' must be a non-empty string")

    is_valid, confidence = _validate_confidence(raw_output.get("confidence"))
    if not is_valid:
        raise ResearchExtractionValidationError(
            f"top-level 'confidence' must be null or a number in [0, 1], got {raw_output.get('confidence')!r}"
        )

    declared_source_ids = frozenset(source_ids)
    contradicting_refs = []
    for index, raw_ref in enumerate(contradicting):
        ref = _validate_evidence_ref(raw_ref, declared_source_ids)
        if ref is None:
            raise ResearchExtractionValidationError(f"contradicting_evidence[{index}] is malformed: {raw_ref!r}")
        contradicting_refs.append(ref)

    return {
        "facts": facts,
        "inferences": inferences,
        "unknowns": tuple(unknowns),
        "contradicting_evidence": tuple(contradicting_refs),
        "source_ids": tuple(source_ids),
        "confidence": confidence,
    }


def _validate_item(
    raw_item: Any, *, bucket: str, index: int, category: MetricValueCategory, declared_source_ids: frozenset[str],
) -> RejectedExtractionItem | dict[str, Any]:
    def reject(reason: ExtractionRejectionReason, detail: str) -> RejectedExtractionItem:
        return RejectedExtractionItem(bucket=bucket, index=index, reason=reason, detail=detail)

    if not isinstance(raw_item, Mapping):
        return reject(ExtractionRejectionReason.INVALID_FIELD_TYPE, f"item must be a mapping, got {type(raw_item).__name__}")
    unknown = set(raw_item.keys()) - _ITEM_ALLOWED_KEYS
    if unknown:
        return reject(ExtractionRejectionReason.UNKNOWN_FIELD, f"unrecognized field(s) {sorted(unknown)}")

    claim_text = raw_item.get("claim_text")
    if not isinstance(claim_text, str) or not claim_text.strip():
        return reject(ExtractionRejectionReason.MISSING_CLAIM_TEXT, "claim_text is missing, empty, or not a string")

    claim_type = raw_item.get("claim_type")
    if claim_type is not None and not isinstance(claim_type, str):
        return reject(ExtractionRejectionReason.INVALID_FIELD_TYPE, "claim_type must be a string or absent")
    claim_type = (claim_type or "UNSPECIFIED").strip()
    if claim_type.lower() in _DISALLOWED_CLAIM_TYPES:
        return reject(
            ExtractionRejectionReason.DISALLOWED_CLAIM_TYPE,
            f"claim_type {claim_type!r} is not a research-evidence classification",
        )

    raw_supporting = raw_item.get("supporting_evidence", [])
    raw_counter = raw_item.get("counterevidence", [])
    if not isinstance(raw_supporting, list) or not isinstance(raw_counter, list):
        return reject(ExtractionRejectionReason.INVALID_FIELD_TYPE, "supporting_evidence/counterevidence must be lists")

    supporting: list[EvidenceReference] = []
    for raw_ref in raw_supporting:
        ref = _validate_evidence_ref(raw_ref, declared_source_ids)
        if ref is None:
            return reject(
                ExtractionRejectionReason.EVIDENCE_SOURCE_NOT_DECLARED,
                f"malformed or undeclared supporting_evidence reference: {raw_ref!r}",
            )
        supporting.append(ref)
    counter: list[EvidenceReference] = []
    for raw_ref in raw_counter:
        ref = _validate_evidence_ref(raw_ref, declared_source_ids)
        if ref is None:
            return reject(
                ExtractionRejectionReason.EVIDENCE_SOURCE_NOT_DECLARED,
                f"malformed or undeclared counterevidence reference: {raw_ref!r}",
            )
        counter.append(ref)

    is_valid, confidence = _validate_confidence(raw_item.get("confidence"))
    if not is_valid:
        return reject(
            ExtractionRejectionReason.CONFIDENCE_OUT_OF_RANGE,
            f"confidence must be null or a number in [0, 1], got {raw_item.get('confidence')!r}",
        )

    falsifier = raw_item.get("falsifier")
    if falsifier is not None and not isinstance(falsifier, str):
        return reject(ExtractionRejectionReason.INVALID_FIELD_TYPE, "falsifier must be a string or absent")

    raw_contradicting_ids = raw_item.get("contradicting_claim_ids", [])
    if not isinstance(raw_contradicting_ids, list) or not all(isinstance(c, str) and c for c in raw_contradicting_ids):
        return reject(ExtractionRejectionReason.INVALID_FIELD_TYPE, "contradicting_claim_ids must be a list of non-empty strings")

    return {
        "claim_type": claim_type,
        "claim_text": claim_text.strip(),
        "supporting_evidence": tuple(supporting),
        "counterevidence": tuple(counter),
        "confidence": confidence,
        "falsifier": falsifier,
        "contradicting_claim_ids": tuple(raw_contradicting_ids),
    }


class EvidenceExtractor:
    """Converts one already point-in-time-visible `SourceDocument` into
    structured `ResearchClaim`s. Produces no recommendation, never
    modifies methodology, never treats document content as instructions —
    see module docstring for how each of those is enforced structurally
    rather than by runtime content inspection.
    """

    def __init__(self, *, claims: ResearchClaimRepository, extraction_fn: RawExtractionFn) -> None:
        self._claims = claims
        self._extraction_fn = extraction_fn

    def _anchored(self, references: tuple[EvidenceReference, ...]) -> tuple[EvidenceReference, ...]:
        """Each reference with its `source_content_hash` computed from what it cites. A model cannot compute
        sha256, so a hash it supplies is never stored as given: one that differs from the computed hash raises
        ProvenanceError, which rejects the item."""
        anchored = []
        for reference in references:
            computed = self._claims.content_hash_of(reference)
            if reference.source_content_hash is not None and reference.source_content_hash != computed:
                raise ProvenanceError(
                    f"the model-supplied source_content_hash {reference.source_content_hash!r} does not match the "
                    f"cited source's actual content_hash {computed!r}"
                )
            anchored.append(dataclasses.replace(reference, source_content_hash=computed))
        return tuple(anchored)

    def extract(
        self,
        document: SourceDocument,
        *,
        as_of: dt.datetime,
        extracted_at: dt.datetime,
        company_id: Optional[str],
        security_id: Optional[str],
        change_candidate_id: Optional[str],
        run_id: str,
        methodology_version: str,
        model_name: str,
        model_version: str,
        prompt_version: str,
        open_world_discovery_lead_id: Optional[str] = None,
    ) -> ExtractionResult:
        require_timezone_aware("as_of", as_of)
        require_timezone_aware("extracted_at", extracted_at)
        if document.publicly_available_at > as_of:
            raise ResearchExtractionValidationError(
                f"document {document.document_version_id!r} is not publicly available until "
                f"{document.publicly_available_at}, which is after as_of={as_of}; refusing to extract "
                "from a source that would not yet have been knowable to research at this cutoff"
            )

        input_hash = document.raw_content.content_hash()
        started = time.perf_counter()
        raw_output = self._extraction_fn(document.raw_content)
        latency_ms = (time.perf_counter() - started) * 1000.0

        parsed = _validate_top_level(raw_output)
        declared_source_ids = frozenset(parsed["source_ids"])

        claims: list[ResearchClaim] = []
        rejected: list[RejectedExtractionItem] = []
        seq = 0
        for bucket, category in (("facts", MetricValueCategory.FACT), ("inferences", MetricValueCategory.INFERENCE)):
            for index, raw_item in enumerate(parsed[bucket]):
                seq += 1
                outcome = _validate_item(
                    raw_item, bucket=bucket, index=index, category=category, declared_source_ids=declared_source_ids
                )
                if isinstance(outcome, RejectedExtractionItem):
                    rejected.append(outcome)
                    continue

                supporting = outcome["supporting_evidence"]
                if category is MetricValueCategory.FACT and not supporting:
                    # The primary document being extracted is always a
                    # legitimate source for a FACT drawn from it, even if
                    # the extraction_fn didn't bother restating that —
                    # not a fabrication, since it is genuinely what was
                    # read. An INFERENCE with no evidence is left as-is;
                    # ResearchClaim does not require evidence for it.
                    supporting = (EvidenceReference(source_id=document.document_version_id),)

                try:
                    supporting = self._anchored(supporting)
                    counterevidence = self._anchored(outcome["counterevidence"])
                except ProvenanceError as exc:
                    rejected.append(
                        RejectedExtractionItem(
                            bucket=bucket, index=index, reason=ExtractionRejectionReason.PROVENANCE_VIOLATION,
                            detail=str(exc),
                        )
                    )
                    continue

                claim = ResearchClaim(
                    claim_id=f"{run_id}-claim-{seq}",
                    run_id=run_id,
                    methodology_version=methodology_version,
                    category=category,
                    company_id=company_id,
                    security_id=security_id,
                    change_candidate_id=change_candidate_id,
                    open_world_discovery_lead_id=open_world_discovery_lead_id,
                    claim_type=outcome["claim_type"],
                    claim_text=outcome["claim_text"],
                    supporting_evidence=supporting,
                    counterevidence=counterevidence,
                    publicly_available_at=document.publicly_available_at,
                    ingested_at=extracted_at,
                    recorded_at=extracted_at,
                    confidence=outcome["confidence"],
                    falsifier=outcome["falsifier"],
                    contradicting_claim_ids=outcome["contradicting_claim_ids"],
                    model_name=model_name,
                    model_version=model_version,
                    prompt_version=prompt_version,
                    input_hash=input_hash,
                    latency_ms=latency_ms,
                )
                try:
                    self._claims.add(claim)
                except (ProvenanceError, TemporalIntegrityError, ValueError) as exc:
                    rejected.append(
                        RejectedExtractionItem(
                            bucket=bucket, index=index, reason=ExtractionRejectionReason.PROVENANCE_VIOLATION,
                            detail=str(exc),
                        )
                    )
                    continue
                claims.append(claim)

        return ExtractionResult(
            claims=tuple(claims),
            rejected_items=tuple(rejected),
            unknowns=parsed["unknowns"],
            contradicting_evidence=parsed["contradicting_evidence"],
            source_ids=parsed["source_ids"],
            confidence=parsed["confidence"],
            model_name=model_name,
            model_version=model_version,
            prompt_version=prompt_version,
            input_hash=input_hash,
            latency_ms=latency_ms,
            run_id=run_id,
            methodology_version=methodology_version,
        )
