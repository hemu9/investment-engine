"""One Corpus V2 case: a fresh repository bundle holding only the chosen target
body and its baseline bodies, replayed through the real pipeline at
`as_of = T_eval` with no materiality rule.

**The engine run never calls a model, and never accepts an extraction from a
caller (-004 F2).** For each document, `run_corpus_v2_case_engine`:

1. recomputes the document's frozen extraction identity from its exact
   content, the frozen prompt and the -004 extractor;
2. reads that identity's terminal record from the extraction `RecordStore`;
3. re-verifies the recorded attempt against every frozen field;
4. derives the validated extraction itself, from the attempt's recorded
   parsed output.

**Primary cases (-004 F8/F9).** `run_corpus_v2_case_engine` takes documents
from its caller, so it serves DEVELOPMENT and tests only and refuses every
primary binding. A primary case is run only by
`primary_case.run_primary_case`, which:

- takes no document and no text;
- reads its issued `AcquiredCase` itself, with every document re-verified
  against its published acquisition chain;
- derives each extraction from the binding's primary namespace, which only
  `primary_extract_document` writes, through the frozen provider.

**Outcomes.** A target whose terminal extraction is EXTRACTION_FAILED is
recorded as that outcome, with no candidates. A failed baseline is left out
of the bundle, and its terminal record is still referenced.

**Timestamps.** Operational timestamps are the real processing time, never
backdated. Under `RESEARCH` mode, only public availability decides what the
run can see."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from typing import Optional, Sequence

from investment_engine.change_discovery.change_candidate import ChangeCandidateRepository
from investment_engine.evaluation.corpus_v2.binding import (
    PreregistrationBinding,
    require_binding,
    require_primary_store,
    require_runtime,
)
from investment_engine.evaluation.corpus_v2.engine_repositories import fresh_engine_repositories
from investment_engine.evaluation.corpus_v2.extraction import (
    EXTRACTION_PROMPT_003,
    EXTRACTOR_CONFIG_004,
    ExtractionProvenance,
    ExtractionStatus,
    derive_validated_extraction,
)
from investment_engine.evaluation.corpus_v2.records import RecordStore
from investment_engine.evaluation.corpus_v2.runtime import RuntimeAttestation
from investment_engine.evaluation.corpus_v2.screening import (
    CorpusV2BenchmarkA,
    RawChangeScreening,
    corpus_v2_benchmark_a,
    screen_run,
)
from investment_engine.evaluation.historical_case import (
    CaseEvidenceProvenance,
    EvaluationPartition,
    HistoricalCaseRunResult,
    HistoricalEvaluationCase,
    ThesisProvenance,
)
from investment_engine.evaluation.runner import run_historical_case
from investment_engine.point_in_time.documents import RawDocumentContent, SourceDocument
from investment_engine.point_in_time.metrics import MetricDefinition
from investment_engine.point_in_time.temporal import AsOfMode, require_timezone_aware

__all__ = [
    "METHODOLOGY_VERSION",
    "METRIC_DEFINITIONS_AVAILABLE_AT",
    "FROZEN_METRIC_DEFINITIONS",
    "CaseDocument",
    "CorpusV2CaseEngineRun",
    "run_corpus_v2_case_engine",
    "CorpusV2CaseRun",
    "record_case_run",
]

METHODOLOGY_VERSION = "methodology_v2.4"
METRIC_DEFINITIONS_AVAILABLE_AT = dt.datetime(2000, 1, 1, tzinfo=dt.timezone.utc)
"""Engine-internal methodology constants, so knowable before any baseline."""

FROZEN_METRIC_DEFINITIONS: tuple[tuple[str, str, str], ...] = (
    ("ORDERS", "Orders",
     "Company-total (consolidated) figure the issuer's own release labels orders, order intake or new orders. "
     "The unit, comparison basis, value kind and period scope of each value are carried per observation by its "
     "typed document-derived fact, never by this definition."),
    ("BACKLOG", "Backlog",
     "Company-total (consolidated) figure the issuer's own release labels backlog. The unit, comparison basis, "
     "value kind and period scope of each value are carried per observation by its typed document-derived fact."),
    ("COMPARABLE_SALES", "Comparable sales",
     "Company-total (consolidated) comparable, comparable-store or same-store sales growth as the issuer's own "
     "release labels it (an issuer-specific definition). Semantics are carried per observation by its typed fact."),
    ("PRICING", "Pricing",
     "Company-total (consolidated) change in price or pricing as the issuer's own release states it. Semantics are "
     "carried per observation by its typed document-derived fact."),
)


@dataclass(frozen=True)
class CaseDocument:
    """One body the case may read: a target or baseline copy, available to
    the engine at its own representation availability `available_at`."""

    document_version_id: str
    company_id: str
    source_type: str
    source_locator: str
    text: str
    available_at: dt.datetime
    capture_record_hash: Optional[str] = None
    """The acquisition BODY_CAPTURE record this text was derived from
    (required under a primary binding)."""

    def __post_init__(self) -> None:
        require_timezone_aware("available_at", self.available_at)
        for name in ("document_version_id", "company_id", "source_type", "source_locator"):
            if not getattr(self, name) or not getattr(self, name).strip():
                raise ValueError(f"{name} must be a non-empty string")
        if not self.text:
            raise ValueError("a case document must carry its text")

    @property
    def content_hash(self) -> str:
        return RawDocumentContent(self.text).content_hash()


_ISSUED = object()


@dataclass(frozen=True)
class CorpusV2CaseEngineRun:
    """Issued only by `run_corpus_v2_case_engine`."""

    binding: PreregistrationBinding
    case_id: str
    company_id: str
    t_eval: dt.datetime
    target: CaseDocument
    baselines: tuple[CaseDocument, ...]
    extraction_provenance: tuple[ExtractionProvenance, ...]
    target_extraction_status: ExtractionStatus
    run_result: Optional[HistoricalCaseRunResult]
    change_candidates: Optional[ChangeCandidateRepository]
    acquired: Optional[object] = field(default=None, repr=False, compare=False)
    """The issued `AcquiredCase` a primary run was built from."""
    issued_by: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self.issued_by is not _ISSUED:
            raise ValueError("a case engine run is issued only by run_corpus_v2_case_engine")
        require_binding("CorpusV2CaseEngineRun", self.binding)
        if self.binding.is_primary and self.acquired is None:
            raise ValueError("a primary case engine run is built only from an issued acquired case")


def run_corpus_v2_case_engine(
    *, binding: PreregistrationBinding, case_id: str, company_id: str, target: CaseDocument, baselines: Sequence[CaseDocument],
    t_eval: dt.datetime, extraction_store: RecordStore, processed_at: dt.datetime,
    partition: EvaluationPartition = EvaluationPartition.VALIDATION,
    evidence_provenance: CaseEvidenceProvenance = CaseEvidenceProvenance.GENUINE_HISTORICAL,
) -> CorpusV2CaseEngineRun:
    """A case from caller-supplied documents: DEVELOPMENT and tests only."""
    require_binding("run_corpus_v2_case_engine", binding)
    if binding.is_primary:
        raise ValueError("a primary case is run only by primary_case.run_primary_case, from issued acquisition records")
    return _run_engine(
        binding=binding, case_id=case_id, company_id=company_id, target=target, baselines=tuple(baselines), t_eval=t_eval,
        extraction_store=extraction_store, processed_at=processed_at, partition=partition,
        evidence_provenance=evidence_provenance, acquired=None,
    )


def _run_engine(
    *, binding: PreregistrationBinding, case_id: str, company_id: str, target: CaseDocument, baselines: tuple[CaseDocument, ...],
    t_eval: dt.datetime, extraction_store: RecordStore, processed_at: dt.datetime, partition: EvaluationPartition,
    evidence_provenance: CaseEvidenceProvenance, acquired,
) -> CorpusV2CaseEngineRun:
    require_binding("case engine", binding)
    require_timezone_aware("t_eval", t_eval)
    require_timezone_aware("processed_at", processed_at)
    if binding.is_primary:
        from investment_engine.evaluation.corpus_v2.acquisition.collector import AcquiredCase

        require_primary_store("primary case engine", binding, extraction_store)

        if not isinstance(acquired, AcquiredCase) or acquired.binding != binding or acquired.company_id != company_id:
            raise ValueError("a primary case is built only from its own issued acquired case")
        if target is not acquired.target.document or len(baselines) != len(acquired.baselines) or any(
            b is not a.document for b, a in zip(baselines, acquired.baselines)
        ) or t_eval != acquired.t_eval:
            raise ValueError("a primary case consumes exactly the documents and cutoff of its acquired case")
        if partition is not EvaluationPartition.VALIDATION or evidence_provenance is not CaseEvidenceProvenance.GENUINE_HISTORICAL:
            raise ValueError("a primary case is a genuine historical VALIDATION case")
    documents = (*baselines, target)
    for document in documents:
        if document.company_id != company_id:
            raise ValueError(f"document {document.document_version_id!r} belongs to {document.company_id!r}, not {company_id!r}")
        if document.available_at > t_eval:
            raise ValueError(
                f"document {document.document_version_id!r} is not available until {document.available_at.isoformat()}, "
                f"after this case's cutoff {t_eval.isoformat()}"
            )

    derived = {
        document.document_version_id: derive_validated_extraction(
            store=extraction_store, document_version_id=document.document_version_id, document_text=document.text,
            binding=binding,
        )
        for document in documents
    }
    provenance = tuple(derived[d.document_version_id].provenance for d in documents)
    target_status = derived[target.document_version_id].provenance.status

    def issue(run_result, candidates) -> CorpusV2CaseEngineRun:
        return CorpusV2CaseEngineRun(
            binding=binding, case_id=case_id, company_id=company_id, t_eval=t_eval, target=target,
            baselines=tuple(baselines), extraction_provenance=provenance, target_extraction_status=target_status,
            run_result=run_result, change_candidates=candidates, acquired=acquired, issued_by=_ISSUED,
        )

    if target_status is ExtractionStatus.EXTRACTION_FAILED:
        return issue(None, None)

    usable = [d for d in documents if derived[d.document_version_id].validated is not None]
    developments_by_hash = {d.content_hash: derived[d.document_version_id].validated.developments for d in usable}

    repos = fresh_engine_repositories()
    for metric_id, name, description in FROZEN_METRIC_DEFINITIONS:
        repos.definitions.add(MetricDefinition(
            metric_id=metric_id, name=name, unit=None, description=description,
            publicly_available_at=METRIC_DEFINITIONS_AVAILABLE_AT, ingested_at=METRIC_DEFINITIONS_AVAILABLE_AT,
            recorded_at=METRIC_DEFINITIONS_AVAILABLE_AT,
        ))
    source_documents = []
    for document in usable:
        source = SourceDocument(
            document_version_id=document.document_version_id, source_id=document.document_version_id,
            source_type=document.source_type, document_location=document.source_locator,
            raw_content=RawDocumentContent(document.text), content_hash=document.content_hash,
            publicly_available_at=document.available_at, ingested_at=processed_at, recorded_at=processed_at,
        )
        repos.documents.add(source)
        source_documents.append(source)

    def replay_derived_extraction(raw_content: RawDocumentContent) -> dict:
        developments = developments_by_hash.get(raw_content.content_hash())
        if developments is None:
            raise ValueError("no derived extraction for this document's exact content")
        return {"developments": [dict(d) for d in developments]}

    case = HistoricalEvaluationCase(
        case_id=case_id, company_id=company_id, security_id=company_id, evaluation_date=t_eval,
        methodology_version=METHODOLOGY_VERSION, thesis_version_id=None, human_decision_id=None,
        partition=partition, thesis_provenance=ThesisProvenance.NOT_APPLICABLE, evidence_provenance=evidence_provenance,
    )
    run_result = run_historical_case(
        case, repos=repos, recorded_at=processed_at, ingested_at=processed_at, new_documents=tuple(source_documents),
        document_company_ids={d.document_version_id: company_id for d in usable},
        document_security_ids={d.document_version_id: company_id for d in usable},
        quantitative_development_extraction_fn=replay_derived_extraction, materiality_rule=None, max_baseline_periods=8,
        mode=AsOfMode.RESEARCH, extraction_model_name="anthropic", extraction_model_version=EXTRACTOR_CONFIG_004.model_id,
        extraction_prompt_version=f"{EXTRACTION_PROMPT_003.prompt_id}@{EXTRACTION_PROMPT_003.prompt_sha256}",
        company_securities={company_id: company_id},
    )
    return issue(run_result, repos.change_candidates)


@dataclass(frozen=True)
class CorpusV2CaseRun:
    """The primary record of one case run. It carries its governing
    preregistration binding, the runtime that produced it, the acquisition
    capture of every document, and the terminal extraction record every
    document was derived from."""

    binding: PreregistrationBinding
    case_id: str
    company_id: str
    slot_number: int
    announcement_id: str
    t_eval: dt.datetime
    target_document_version_id: str
    baseline_document_version_ids: tuple[str, ...]
    document_capture_record_hashes: tuple[tuple[str, Optional[str]], ...]
    extraction_provenance: tuple[ExtractionProvenance, ...]
    target_extraction_status: ExtractionStatus
    screenings: tuple[RawChangeScreening, ...]
    benchmark_a: CorpusV2BenchmarkA
    processed_at: dt.datetime
    runtime: RuntimeAttestation
    slot_record_hash: Optional[str] = None
    baseline_selection_record_hash: Optional[str] = None

    def __post_init__(self) -> None:
        require_runtime("CorpusV2CaseRun", self.binding, self.runtime)
        require_timezone_aware("t_eval", self.t_eval)
        require_timezone_aware("processed_at", self.processed_at)
        if self.benchmark_a.binding != self.binding or any(s.binding != self.binding for s in self.screenings):
            raise ValueError("every artifact of a case run must carry the same preregistration binding")
        if self.binding.is_primary and not (
            all(p.published and p.primary for p in self.extraction_provenance)
            and self.slot_record_hash and self.baseline_selection_record_hash
            and all(capture for _, capture in self.document_capture_record_hashes)
        ):
            raise ValueError(
                "a primary case run references only published primary extraction records and its acquisition chain"
            )


def record_case_run(
    *, engine_run: CorpusV2CaseEngineRun, slot_number: int, announcement_id: str, processed_at: dt.datetime,
    runtime: RuntimeAttestation,
) -> CorpusV2CaseRun:
    binding = engine_run.binding
    if binding.is_primary and (slot_number, announcement_id) != (engine_run.acquired.slot_number, engine_run.acquired.announcement_id):
        raise ValueError("a primary case run is recorded only under the slot and announcement of its acquired case")
    if engine_run.run_result is not None:
        screenings = screen_run(binding, engine_run.run_result, engine_run.change_candidates)
    else:
        screenings = ()
    documents = (*engine_run.baselines, engine_run.target)
    return CorpusV2CaseRun(
        binding=binding, case_id=engine_run.case_id, company_id=engine_run.company_id, slot_number=slot_number,
        announcement_id=announcement_id, t_eval=engine_run.t_eval,
        target_document_version_id=engine_run.target.document_version_id,
        baseline_document_version_ids=tuple(b.document_version_id for b in engine_run.baselines),
        document_capture_record_hashes=tuple((d.document_version_id, d.capture_record_hash) for d in documents),
        extraction_provenance=engine_run.extraction_provenance, target_extraction_status=engine_run.target_extraction_status,
        screenings=screenings, benchmark_a=corpus_v2_benchmark_a(binding, engine_run.case_id, screenings),
        processed_at=processed_at, runtime=runtime,
        slot_record_hash=engine_run.acquired.slot_record_hash if engine_run.acquired is not None else None,
        baseline_selection_record_hash=(
            engine_run.acquired.baseline_selection_record_hash if engine_run.acquired is not None else None
        ),
    )
