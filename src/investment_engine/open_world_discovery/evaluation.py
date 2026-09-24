"""Prospective evaluation harness for Open-World Discovery V1, per
docs/OPEN_WORLD_DISCOVERY_EVALUATION_DESIGN.md.

Compares the existing, UNMODIFIED structured producer
(`state_inception.extract_state_inception_leads`) against a strong,
simple, generic-prompt baseline (`extract_baseline_observations`, this
module) over the exact same PIT-valid `SourceDocument`/`SourceChunk`
content, and provides a small, explicit judgment/metrics vocabulary for
recording -- never automatically deciding -- how good each process's
outputs actually were.

This is evaluation-only: nothing here is a production record.
`BaselineObservation` is a deliberately separate type from
`OpenWorldDiscoveryLead` so a benchmark artifact can never be mistaken
for one; every judgment type is its own small, immutable record, never
written back onto a lead or a baseline observation (docs/data_model.md
§1's JUDGMENT category, kept structurally apart from the FACT/INFERENCE
evidence and observations it judges). No validation/promotion/rejection
methodology, no Attention routing, no causal-propagation infrastructure,
and no universal score exist anywhere in this module -- see the design
doc's own §17 non-goals list.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from enum import Enum
from typing import Any, Optional, Protocol, Sequence

from investment_engine._immutable import canonical_hash
from investment_engine.open_world_discovery.lead import OpenWorldDiscoveryLead
from investment_engine.open_world_discovery.state_inception import StateInceptionSemanticFn, extract_state_inception_leads
from investment_engine.point_in_time.documents import SourceChunk, SourceChunkRepository, SourceDocument, SourceDocumentRepository
from investment_engine.point_in_time.errors import ProvenanceError
from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.research.claims import EvidenceReference

__all__ = [
    "EvaluationProcess",
    "JudgmentValue",
    "MatchJudgmentValue",
    "ImmediateQualityDimension",
    "MissAttribution",
    "EvaluationCase",
    "BaselineSemanticFn",
    "BaselineExtractionInputs",
    "BaselineObservation",
    "ComparisonRun",
    "ImmediateQualityJudgment",
    "DelayedOutcomeJudgment",
    "CrossProcessMatchJudgment",
    "MissAttributionRecord",
    "FunnelMetrics",
    "extract_baseline_observations",
    "run_comparison_case",
    "compute_funnel_metrics",
]


class EvaluationProcess(Enum):
    STRUCTURED = "STRUCTURED"
    BASELINE = "BASELINE"


class JudgmentValue(Enum):
    """TRUE/FALSE/NOT_EVALUABLE -- never coerced. NOT_EVALUABLE is a
    genuine, preserved outcome (mirrors docs/ENGINE_SPEC.md §3.3's
    "UNKNOWN is legitimate output"), not silently treated as FALSE."""

    TRUE = "TRUE"
    FALSE = "FALSE"
    NOT_EVALUABLE = "NOT_EVALUABLE"


class MatchJudgmentValue(Enum):
    MATCH = "MATCH"
    DISTINCT = "DISTINCT"
    UNCERTAIN = "UNCERTAIN"


class ImmediateQualityDimension(Enum):
    """The five Layer A dimensions (design doc §7). Covers "obvious
    hallucination" (SUPPORTED_BY_SOURCE's inverse), "trivial/known metric
    movement" (ACTUALLY_NEW_OR_STATE_INCEPTION's inverse), and "redundant
    within the same output set" (DUPLICATE_OF_ANOTHER_OUTPUT) without a
    separate dimension for each."""

    SUPPORTED_BY_SOURCE = "SUPPORTED_BY_SOURCE"
    ACTUALLY_NEW_OR_STATE_INCEPTION = "ACTUALLY_NEW_OR_STATE_INCEPTION"
    OUTSIDE_EXISTING_CLOSED_WORLD_REPRESENTATION = "OUTSIDE_EXISTING_CLOSED_WORLD_REPRESENTATION"
    PLAUSIBLE_ECONOMIC_RELEVANCE = "PLAUSIBLE_ECONOMIC_RELEVANCE"
    DUPLICATE_OF_ANOTHER_OUTPUT = "DUPLICATE_OF_ANOTHER_OUTPUT"


class MissAttribution(Enum):
    SOURCE_NOT_PRESENT = "SOURCE_NOT_PRESENT"
    SOURCE_PRESENT_NOT_SURFACED = "SOURCE_PRESENT_NOT_SURFACED"
    SURFACED_BUT_UNSUPPORTED = "SURFACED_BUT_UNSUPPORTED"
    SURFACED_AND_VALID = "SURFACED_AND_VALID"
    BASELINE_ONLY = "BASELINE_ONLY"
    STRUCTURED_ONLY = "STRUCTURED_ONLY"
    BOTH = "BOTH"
    UNKNOWN = "UNKNOWN"


def _require_non_blank(name: str, value: str) -> None:
    if not value or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


def _require_non_blank_optional(name: str, value: Optional[str]) -> None:
    if value is not None and not value.strip():
        raise ValueError(f"{name} must be a non-empty string when present")


@dataclass(frozen=True)
class EvaluationCase:
    """The frozen evaluation unit (design doc §1/§2): one SourceDocument
    version, a fixed offered chunk set, one PIT cutoff, and both
    processes' own configuration. Deliberately does NOT duplicate
    publicly_available_at/ingested_at/recorded_at -- those already exist,
    permanently, on the real SourceDocument/SourceChunk this case
    references, and are read from there, never copied."""

    case_id: str
    document_version_id: str
    offered_chunk_ids: tuple[str, ...]
    pit_cutoff: dt.datetime
    methodology_version: str

    structured_model_name: str
    structured_model_version: str
    structured_prompt_version: str

    baseline_model_name: str
    baseline_model_version: str
    baseline_prompt_version: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "offered_chunk_ids", tuple(self.offered_chunk_ids))
        _require_non_blank("case_id", self.case_id)
        _require_non_blank("document_version_id", self.document_version_id)
        _require_non_blank("methodology_version", self.methodology_version)
        for name in (
            "structured_model_name", "structured_model_version", "structured_prompt_version",
            "baseline_model_name", "baseline_model_version", "baseline_prompt_version",
        ):
            _require_non_blank(name, getattr(self, name))
        require_timezone_aware("pit_cutoff", self.pit_cutoff)


BASELINE_QUESTION = (
    "Identify the most important new developments, states, behaviors, relationships, "
    "workloads, market conditions, or mechanisms in this source that an investor should "
    "investigate further. Propose zero or more distinct observations. For each: state only "
    "what is observed (never expected return, who benefits, whether it is priced in, "
    "portfolio action, causal certainty, or a confidence/novelty score)."
)


@dataclass(frozen=True)
class BaselineExtractionInputs:
    """Mirrors StateInceptionExtractionInputs exactly -- the same input
    shape, a different (generic, not state-inception-specific) question,
    per docs/OPEN_WORLD_DISCOVERY_EVALUATION_DESIGN.md §6."""

    document: SourceDocument
    chunks: tuple[SourceChunk, ...]


class BaselineSemanticFn(Protocol):
    """A caller-injected, opaque LLM-calling function. Its return value is
    completely untrusted, identically to StateInceptionSemanticFn."""

    def __call__(self, inputs: BaselineExtractionInputs) -> Any: ...


@dataclass(frozen=True)
class BaselineObservation:
    """Evaluation-only counterpart to OpenWorldDiscoveryLead -- never
    persisted as one, never confused with one (design doc §6). Required
    to carry real evidence grounding, exactly like the structured lead,
    so the comparison is never unfair to the structured process on this
    dimension."""

    baseline_observation_id: str
    methodology_version: str

    company_id: Optional[str]
    security_id: Optional[str]

    claimed_development: str
    supporting_evidence: tuple[EvidenceReference, ...]

    publicly_available_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    model_name: str
    model_version: str
    prompt_version: str
    input_hash: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "supporting_evidence", tuple(self.supporting_evidence))
        _require_non_blank("baseline_observation_id", self.baseline_observation_id)
        _require_non_blank("methodology_version", self.methodology_version)
        _require_non_blank_optional("company_id", self.company_id)
        _require_non_blank_optional("security_id", self.security_id)
        _require_non_blank("claimed_development", self.claimed_development)
        _require_non_blank("model_name", self.model_name)
        _require_non_blank("model_version", self.model_version)
        _require_non_blank("prompt_version", self.prompt_version)
        _require_non_blank("input_hash", self.input_hash)
        if not self.supporting_evidence:
            raise ValueError(
                "supporting_evidence must be non-empty -- the baseline is required to ground its own claims "
                "exactly like the structured process, never given an unearned evidentiary pass"
            )
        require_timezone_aware("publicly_available_at", self.publicly_available_at)
        require_timezone_aware("ingested_at", self.ingested_at)
        require_timezone_aware("recorded_at", self.recorded_at)


def _clean_optional_str(value: Any) -> Optional[str]:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def _resolve_chunk_reference(raw_chunk_id: Any, chunks_by_id: dict[str, SourceChunk]) -> Optional[SourceChunk]:
    if not isinstance(raw_chunk_id, str):
        return None
    return chunks_by_id.get(raw_chunk_id)


def extract_baseline_observations(
    document: SourceDocument,
    *,
    chunks: Sequence[SourceChunk] = (),
    semantic_fn: BaselineSemanticFn,
    methodology_version: str,
    recorded_at: dt.datetime,
    model_name: str,
    model_version: str,
    prompt_version: str,
) -> tuple[BaselineObservation, ...]:
    """The strong, simple baseline (design doc §6): identical stage
    separation, PIT handling, evidence-grounding, and malformed-item
    handling as `extract_state_inception_leads`, over the generic
    `BASELINE_QUESTION` rather than the narrow state-inception one. Does
    not persist -- returns constructed objects, mirroring the structured
    producer's own pure-construction/separate-persistence split."""
    require_timezone_aware("recorded_at", recorded_at)

    chunks_tuple = tuple(chunks)
    chunks_by_id = {chunk.chunk_id: chunk for chunk in chunks_tuple}

    input_hash = canonical_hash(
        {
            "document_version_id": document.document_version_id,
            "chunk_ids": sorted(chunks_by_id),
            "model_name": model_name,
            "model_version": model_version,
            "prompt_version": prompt_version,
            "methodology_version": methodology_version,
        }
    )

    raw_output = semantic_fn(BaselineExtractionInputs(document=document, chunks=chunks_tuple))

    if not isinstance(raw_output, dict) or not isinstance(raw_output.get("observations"), list):
        raise ValueError(
            "extract_baseline_observations: semantic_fn must return a dict with an 'observations' list; "
            f"got {raw_output!r}"
        )

    observations: list[BaselineObservation] = []
    for index, raw_item in enumerate(raw_output["observations"]):
        if not isinstance(raw_item, dict):
            continue
        claimed_development = _clean_optional_str(raw_item.get("claimed_development"))
        if claimed_development is None:
            continue

        chunk = _resolve_chunk_reference(raw_item.get("chunk_id"), chunks_by_id)
        evidence = EvidenceReference(
            source_id=document.document_version_id,
            source_chunk_id=chunk.chunk_id if chunk is not None else None,
            source_content_hash=chunk.content_hash if chunk is not None else document.content_hash,
        )

        observations.append(
            BaselineObservation(
                baseline_observation_id=f"{input_hash}-{index}",
                methodology_version=methodology_version,
                company_id=_clean_optional_str(raw_item.get("company_id")),
                security_id=_clean_optional_str(raw_item.get("security_id")),
                claimed_development=claimed_development,
                supporting_evidence=(evidence,),
                publicly_available_at=document.publicly_available_at,
                ingested_at=recorded_at,
                recorded_at=recorded_at,
                model_name=model_name,
                model_version=model_version,
                prompt_version=prompt_version,
                input_hash=input_hash,
            )
        )

    return tuple(observations)


@dataclass(frozen=True)
class ComparisonRun:
    """One executed EvaluationCase's raw results -- no judgment of any
    kind yet (design doc §7/§8: judgment is a separate, later step)."""

    case: EvaluationCase
    structured_leads: tuple[OpenWorldDiscoveryLead, ...]
    baseline_observations: tuple[BaselineObservation, ...]


def run_comparison_case(
    case: EvaluationCase,
    *,
    documents: SourceDocumentRepository,
    chunks: SourceChunkRepository,
    structured_semantic_fn: StateInceptionSemanticFn,
    baseline_semantic_fn: BaselineSemanticFn,
    recorded_at: dt.datetime,
) -> ComparisonRun:
    """Resolves `case`'s document/chunks ONCE, enforces the PIT cutoff
    structurally (design doc §3), then hands the exact same real objects
    to both processes -- there is no path for one process to see
    something the other does not, or for either to see anything not yet
    public as of `case.pit_cutoff`."""
    require_timezone_aware("recorded_at", recorded_at)

    document = documents.get_version(case.document_version_id)
    if document is None:
        raise ProvenanceError(
            f"EvaluationCase {case.case_id!r} references document_version_id "
            f"{case.document_version_id!r}, which does not exist"
        )
    if document.publicly_available_at > case.pit_cutoff:
        raise ProvenanceError(
            f"EvaluationCase {case.case_id!r}'s pit_cutoff ({case.pit_cutoff}) precedes its own "
            f"document {document.document_version_id!r}'s publicly_available_at "
            f"({document.publicly_available_at}) -- this case would leak hindsight information"
        )

    resolved_chunks: list[SourceChunk] = []
    for chunk_id in case.offered_chunk_ids:
        chunk = chunks.get(chunk_id)
        if chunk is None:
            raise ProvenanceError(f"EvaluationCase {case.case_id!r} references chunk_id {chunk_id!r}, which does not exist")
        if chunk.document_version_id != case.document_version_id:
            raise ProvenanceError(
                f"EvaluationCase {case.case_id!r}'s chunk_id {chunk_id!r} belongs to document_version_id "
                f"{chunk.document_version_id!r}, not the case's own {case.document_version_id!r}"
            )
        if chunk.publicly_available_at > case.pit_cutoff:
            raise ProvenanceError(
                f"EvaluationCase {case.case_id!r}'s pit_cutoff ({case.pit_cutoff}) precedes offered chunk "
                f"{chunk_id!r}'s publicly_available_at ({chunk.publicly_available_at}) -- this case would "
                "leak hindsight information"
            )
        resolved_chunks.append(chunk)
    resolved_chunks_tuple = tuple(resolved_chunks)

    structured_leads = extract_state_inception_leads(
        document, chunks=resolved_chunks_tuple, semantic_fn=structured_semantic_fn,
        run_id=case.case_id, methodology_version=case.methodology_version, recorded_at=recorded_at,
        model_name=case.structured_model_name, model_version=case.structured_model_version,
        prompt_version=case.structured_prompt_version,
    )
    baseline_observations = extract_baseline_observations(
        document, chunks=resolved_chunks_tuple, semantic_fn=baseline_semantic_fn,
        methodology_version=case.methodology_version, recorded_at=recorded_at,
        model_name=case.baseline_model_name, model_version=case.baseline_model_version,
        prompt_version=case.baseline_prompt_version,
    )

    return ComparisonRun(case=case, structured_leads=structured_leads, baseline_observations=baseline_observations)


@dataclass(frozen=True)
class ImmediateQualityJudgment:
    """Layer A (design doc §7): evaluable at source time. JUDGMENT
    category (docs/data_model.md §1) -- a human or LLM-assisted
    evaluation call, never production truth, never written back onto the
    observation it judges."""

    judgment_id: str
    case_id: str
    process: EvaluationProcess
    observation_id: str
    dimension: ImmediateQualityDimension
    value: JudgmentValue
    rationale: Optional[str]
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        _require_non_blank("judgment_id", self.judgment_id)
        _require_non_blank("case_id", self.case_id)
        _require_non_blank("observation_id", self.observation_id)
        if not isinstance(self.process, EvaluationProcess):
            raise ValueError(f"process must be an EvaluationProcess member, got {self.process!r}")
        if not isinstance(self.dimension, ImmediateQualityDimension):
            raise ValueError(f"dimension must be an ImmediateQualityDimension member, got {self.dimension!r}")
        if not isinstance(self.value, JudgmentValue):
            raise ValueError(f"value must be a JudgmentValue member, got {self.value!r}")
        _require_non_blank_optional("rationale", self.rationale)
        require_timezone_aware("recorded_at", self.recorded_at)


@dataclass(frozen=True)
class DelayedOutcomeJudgment:
    """Layer B (design doc §7/§8): evaluable only after real, later time
    has passed. Structurally separate from ImmediateQualityJudgment --
    nothing here can rewrite one."""

    judgment_id: str
    case_id: str
    process: EvaluationProcess
    observation_id: str
    later_proved_material: JudgmentValue
    rationale: Optional[str]
    evaluated_at: dt.datetime

    def __post_init__(self) -> None:
        _require_non_blank("judgment_id", self.judgment_id)
        _require_non_blank("case_id", self.case_id)
        _require_non_blank("observation_id", self.observation_id)
        if not isinstance(self.process, EvaluationProcess):
            raise ValueError(f"process must be an EvaluationProcess member, got {self.process!r}")
        if not isinstance(self.later_proved_material, JudgmentValue):
            raise ValueError(f"later_proved_material must be a JudgmentValue member, got {self.later_proved_material!r}")
        _require_non_blank_optional("rationale", self.rationale)
        require_timezone_aware("evaluated_at", self.evaluated_at)


@dataclass(frozen=True)
class CrossProcessMatchJudgment:
    """Design doc §10 -- evaluation-time-only matching. At least one side
    must be present; both may be, to represent a genuine match."""

    judgment_id: str
    case_id: str
    structured_lead_id: Optional[str]
    baseline_observation_id: Optional[str]
    match: MatchJudgmentValue
    rationale: Optional[str]
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        _require_non_blank("judgment_id", self.judgment_id)
        _require_non_blank("case_id", self.case_id)
        _require_non_blank_optional("structured_lead_id", self.structured_lead_id)
        _require_non_blank_optional("baseline_observation_id", self.baseline_observation_id)
        if self.structured_lead_id is None and self.baseline_observation_id is None:
            raise ValueError("at least one of structured_lead_id/baseline_observation_id must be present")
        if not isinstance(self.match, MatchJudgmentValue):
            raise ValueError(f"match must be a MatchJudgmentValue member, got {self.match!r}")
        _require_non_blank_optional("rationale", self.rationale)
        require_timezone_aware("recorded_at", self.recorded_at)


@dataclass(frozen=True)
class MissAttributionRecord:
    """Design doc §11 -- the central "where did we fail" record, one per
    named later-important development."""

    record_id: str
    case_id: str
    later_important_development: str
    attribution: MissAttribution
    rationale: Optional[str]
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        _require_non_blank("record_id", self.record_id)
        _require_non_blank("case_id", self.case_id)
        _require_non_blank("later_important_development", self.later_important_development)
        if not isinstance(self.attribution, MissAttribution):
            raise ValueError(f"attribution must be a MissAttribution member, got {self.attribution!r}")
        _require_non_blank_optional("rationale", self.rationale)
        require_timezone_aware("recorded_at", self.recorded_at)


@dataclass(frozen=True)
class FunnelMetrics:
    """Design doc §9 -- named counts with explicit denominators, never a
    single score. `raw_observations_surfaced` is the denominator for
    every *_observations/*_burden field below unless stated otherwise;
    `NOT_EVALUABLE` judgments are counted in `unresolved_by_dimension`
    and remain part of `raw_observations_surfaced`, never silently
    dropped from it."""

    process: EvaluationProcess
    documents_processed: int
    raw_observations_surfaced: int
    evidence_supported_observations: int
    state_inception_valid_observations: int
    unmodeled_observations: int
    duplicate_burden: int
    unsupported_burden: int
    unresolved_by_dimension: dict[ImmediateQualityDimension, int]
    later_material_observations: Optional[int]
    later_material_not_yet_evaluable: Optional[int]


def compute_funnel_metrics(
    process: EvaluationProcess,
    *,
    document_version_ids: Sequence[str],
    observation_ids: Sequence[str],
    immediate_judgments: Sequence[ImmediateQualityJudgment] = (),
    delayed_judgments: Sequence[DelayedOutcomeJudgment] = (),
) -> FunnelMetrics:
    """Pure, deterministic. `document_version_ids`/`observation_ids` are
    the caller's own already-known universe (typically gathered from one
    or more `ComparisonRun`s) -- this function never re-derives them from
    judgments, so an un-judged observation still counts toward
    `raw_observations_surfaced` (design doc §9's own explicit
    requirement)."""
    relevant_immediate = [j for j in immediate_judgments if j.process is process and j.observation_id in set(observation_ids)]
    relevant_delayed = [j for j in delayed_judgments if j.process is process and j.observation_id in set(observation_ids)]

    def _count(dimension: ImmediateQualityDimension, value: JudgmentValue) -> int:
        return sum(1 for j in relevant_immediate if j.dimension is dimension and j.value is value)

    unresolved_by_dimension = {
        dimension: _count(dimension, JudgmentValue.NOT_EVALUABLE) for dimension in ImmediateQualityDimension
    }

    later_material_observations: Optional[int] = None
    later_material_not_yet_evaluable: Optional[int] = None
    if delayed_judgments:
        later_material_observations = sum(1 for j in relevant_delayed if j.later_proved_material is JudgmentValue.TRUE)
        later_material_not_yet_evaluable = sum(1 for j in relevant_delayed if j.later_proved_material is JudgmentValue.NOT_EVALUABLE)

    return FunnelMetrics(
        process=process,
        documents_processed=len(set(document_version_ids)),
        raw_observations_surfaced=len(set(observation_ids)),
        evidence_supported_observations=_count(ImmediateQualityDimension.SUPPORTED_BY_SOURCE, JudgmentValue.TRUE),
        state_inception_valid_observations=_count(ImmediateQualityDimension.ACTUALLY_NEW_OR_STATE_INCEPTION, JudgmentValue.TRUE),
        unmodeled_observations=_count(ImmediateQualityDimension.OUTSIDE_EXISTING_CLOSED_WORLD_REPRESENTATION, JudgmentValue.TRUE),
        duplicate_burden=_count(ImmediateQualityDimension.DUPLICATE_OF_ANOTHER_OUTPUT, JudgmentValue.TRUE),
        unsupported_burden=_count(ImmediateQualityDimension.SUPPORTED_BY_SOURCE, JudgmentValue.FALSE),
        unresolved_by_dimension=unresolved_by_dimension,
        later_material_observations=later_material_observations,
        later_material_not_yet_evaluable=later_material_not_yet_evaluable,
    )
