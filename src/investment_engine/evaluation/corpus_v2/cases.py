"""One Corpus V2 -003 case: a fresh repository bundle holding only the chosen
target body and its baseline bodies, replayed through the real pipeline at
`as_of = T_eval` with no materiality rule.

The engine run never calls a model. Each document's extraction was made
beforehand by `extraction.extract_document` (content-addressed and
recorded); the run only replays the validated, materialized developments
for each document's exact content hash, and refuses any document whose
content has no recorded extraction. Operational timestamps are the real
processing time, never backdated; under `RESEARCH` mode only public
availability decides what the run can see."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import Mapping, Sequence

from investment_engine.change_discovery.change_candidate import ChangeCandidateRepository
from investment_engine.evaluation.corpus_v2.binding import PreregistrationBinding, require_binding
from investment_engine.evaluation.corpus_v2.engine_repositories import fresh_engine_repositories
from investment_engine.evaluation.corpus_v2.extraction import (
    EXTRACTION_PROMPT_003,
    EXTRACTOR_CONFIG_003,
    ValidatedExtraction,
    extraction_identity,
)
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


@dataclass(frozen=True)
class CorpusV2CaseEngineRun:
    run_result: HistoricalCaseRunResult
    change_candidates: ChangeCandidateRepository


def run_corpus_v2_case_engine(
    *, case_id: str, company_id: str, target: CaseDocument, baselines: Sequence[CaseDocument], t_eval: dt.datetime,
    validated_by_content_hash: Mapping[str, ValidatedExtraction], processed_at: dt.datetime,
    extraction_model_version: str, extraction_prompt_version: str,
    partition: EvaluationPartition = EvaluationPartition.VALIDATION,
    evidence_provenance: CaseEvidenceProvenance = CaseEvidenceProvenance.GENUINE_HISTORICAL,
) -> CorpusV2CaseEngineRun:
    require_timezone_aware("t_eval", t_eval)
    require_timezone_aware("processed_at", processed_at)
    documents = (*baselines, target)
    for document in documents:
        if document.company_id != company_id:
            raise ValueError(f"document {document.document_version_id!r} belongs to {document.company_id!r}, not {company_id!r}")
        if document.available_at > t_eval:
            raise ValueError(
                f"document {document.document_version_id!r} is not available until {document.available_at.isoformat()}, "
                f"after this case's cutoff {t_eval.isoformat()}"
            )
        if document.content_hash not in validated_by_content_hash:
            raise ValueError(f"document {document.document_version_id!r} has no recorded extraction for its exact content")
        frozen_identity = extraction_identity(
            document_content_sha256=document.content_hash, prompt=EXTRACTION_PROMPT_003, config=EXTRACTOR_CONFIG_003,
        )
        if validated_by_content_hash[document.content_hash].identity != frozen_identity:
            raise ValueError(
                f"document {document.document_version_id!r}'s extraction was not made by the frozen -003 extractor "
                "(prompt, schema, model and parameters)"
            )

    repos = fresh_engine_repositories()
    for metric_id, name, description in FROZEN_METRIC_DEFINITIONS:
        repos.definitions.add(MetricDefinition(
            metric_id=metric_id, name=name, unit=None, description=description,
            publicly_available_at=METRIC_DEFINITIONS_AVAILABLE_AT, ingested_at=METRIC_DEFINITIONS_AVAILABLE_AT,
            recorded_at=METRIC_DEFINITIONS_AVAILABLE_AT,
        ))
    source_documents = []
    for document in documents:
        source = SourceDocument(
            document_version_id=document.document_version_id, source_id=document.document_version_id,
            source_type=document.source_type, document_location=document.source_locator,
            raw_content=RawDocumentContent(document.text), content_hash=document.content_hash,
            publicly_available_at=document.available_at, ingested_at=processed_at, recorded_at=processed_at,
        )
        repos.documents.add(source)
        source_documents.append(source)

    def replay_recorded_extraction(raw_content: RawDocumentContent) -> dict:
        validated = validated_by_content_hash.get(raw_content.content_hash())
        if validated is None:
            raise ValueError("no recorded extraction for this document's exact content")
        return {"developments": [dict(d) for d in validated.developments]}

    case = HistoricalEvaluationCase(
        case_id=case_id, company_id=company_id, security_id=company_id, evaluation_date=t_eval,
        methodology_version=METHODOLOGY_VERSION, thesis_version_id=None, human_decision_id=None,
        partition=partition, thesis_provenance=ThesisProvenance.NOT_APPLICABLE, evidence_provenance=evidence_provenance,
    )
    run_result = run_historical_case(
        case, repos=repos, recorded_at=processed_at, ingested_at=processed_at, new_documents=tuple(source_documents),
        document_company_ids={d.document_version_id: company_id for d in documents},
        document_security_ids={d.document_version_id: company_id for d in documents},
        quantitative_development_extraction_fn=replay_recorded_extraction, materiality_rule=None, max_baseline_periods=8,
        mode=AsOfMode.RESEARCH, extraction_model_name="anthropic", extraction_model_version=extraction_model_version,
        extraction_prompt_version=extraction_prompt_version, company_securities={company_id: company_id},
    )
    return CorpusV2CaseEngineRun(run_result=run_result, change_candidates=repos.change_candidates)


@dataclass(frozen=True)
class CorpusV2CaseRun:
    """The primary record of one case run, carrying its governing
    preregistration binding."""

    binding: PreregistrationBinding
    case_id: str
    company_id: str
    slot_number: int
    announcement_id: str
    t_eval: dt.datetime
    target_document_version_id: str
    baseline_document_version_ids: tuple[str, ...]
    extraction_identity_by_document: tuple[tuple[str, str], ...]
    screenings: tuple[RawChangeScreening, ...]
    benchmark_a: CorpusV2BenchmarkA
    processed_at: dt.datetime

    def __post_init__(self) -> None:
        require_binding("CorpusV2CaseRun", self.binding)
        require_timezone_aware("t_eval", self.t_eval)
        require_timezone_aware("processed_at", self.processed_at)
        if self.benchmark_a.binding != self.binding or any(s.binding != self.binding for s in self.screenings):
            raise ValueError("every artifact of a case run must carry the same preregistration binding")


def record_case_run(
    binding: PreregistrationBinding, *, engine_run: CorpusV2CaseEngineRun, slot_number: int, announcement_id: str,
    target: CaseDocument, baselines: Sequence[CaseDocument], validated_by_content_hash: Mapping[str, ValidatedExtraction],
    processed_at: dt.datetime,
) -> CorpusV2CaseRun:
    run_result = engine_run.run_result
    screenings = screen_run(binding, run_result, engine_run.change_candidates)
    case_id = run_result.case.case_id
    return CorpusV2CaseRun(
        binding=binding, case_id=case_id, company_id=run_result.case.company_id, slot_number=slot_number,
        announcement_id=announcement_id, t_eval=run_result.case.evaluation_date,
        target_document_version_id=target.document_version_id,
        baseline_document_version_ids=tuple(b.document_version_id for b in baselines),
        extraction_identity_by_document=tuple(
            (d.document_version_id, validated_by_content_hash[d.content_hash].identity) for d in (*baselines, target)
        ),
        screenings=screenings, benchmark_a=corpus_v2_benchmark_a(binding, case_id, screenings), processed_at=processed_at,
    )
