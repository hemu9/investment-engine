"""The canonical primary case (-004 F8, F9, A1).

A primary case is not a caller-held object. It is one persisted record
history per selected slot, in the frozen records repository:

    cases/<preregistration id>/<company>/slot-<n>
        CASE_STARTED   the frozen processing time, published before execution
        CASE_RUN       the one result, terminal

`run_primary_case` takes no document, no text, no extraction and no time.
It:

1. requires a primary binding verified in this process, and a clone of the
   frozen records repository;
2. reads the slot's issued `AcquiredCase`, re-verifying the target and every
   baseline against their published acquisition chain and the frozen plan;
3. records and publishes CASE_STARTED with the processing time, unless it
   already exists. A rerun after an interruption reuses that time, so the
   execution is identical: case and candidate ids are deterministic, and the
   engine reads no clock;
4. derives every extraction from the binding's primary namespace, and runs
   the engine at the slot's own cutoff;
5. records and publishes the CASE_RUN, which holds everything needed to
   audit the case.

Once a CASE_RUN exists, every later call replays it. No slot can have a
second, alternative case. A slot recorded UNAVAILABLE is not evaluable, so
it is never given a case; the analysis would refuse one.

Every read (`read_primary_case_run`) re-verifies the stream:

- its shape and its links;
- its binding and publication;
- that every persisted screening is re-derived from its candidate by the
  frozen screen;
- that the Benchmark A sets come from those screenings;
- that the runtime was verified against both frozen identities."""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from typing import Any, Mapping, Optional

from investment_engine._immutable import canonical_hash
from investment_engine.change_discovery import ChangeCandidate
from investment_engine.evaluation.corpus_v2 import cases
from investment_engine.evaluation.corpus_v2.acquisition.captures import acquisition_stream
from investment_engine.evaluation.corpus_v2.acquisition.collector import AcquiredCase, acquired_case_documents
from investment_engine.evaluation.corpus_v2.binding import (
    PreregistrationBinding,
    require_binding,
    require_primary_store,
    verified_runtime,
)
from investment_engine.evaluation.corpus_v2.extraction import ExtractionStatus
from investment_engine.evaluation.corpus_v2.primary_records import (
    PrimaryRecordError,
    append_primary_record,
    read_primary_stream,
    require_verified_runtime_record,
    to_plain,
)
from investment_engine.evaluation.corpus_v2.records import RecordStore, StoredRecord, protect_stream_prefix
from investment_engine.evaluation.corpus_v2.screening import (
    CorpusV2BenchmarkA,
    RawChangeScreening,
    corpus_v2_benchmark_a,
    screen_run,
    screen_summary,
)
from investment_engine.evaluation.historical_case import CaseEvidenceProvenance, EvaluationPartition

__all__ = [
    "primary_case_id",
    "case_stream",
    "case_slot",
    "primary_case_streams",
    "PrimaryCaseRun",
    "run_primary_case",
    "read_primary_case_run",
]

_NAMESPACE = "cases"
_CAPABILITY = object()
protect_stream_prefix(f"{_NAMESPACE}/", _CAPABILITY)
_STARTED, _RUN = "CASE_STARTED", "CASE_RUN"


def primary_case_id(binding: PreregistrationBinding, company_id: str, slot_number: int) -> str:
    return f"{binding.preregistration_id}/{company_id}/slot-{slot_number}"


def case_stream(binding: PreregistrationBinding, company_id: str, slot_number: int) -> str:
    return f"{_NAMESPACE}/{binding.preregistration_id}/{company_id}/slot-{slot_number}"


def case_slot(binding: PreregistrationBinding, case_id_or_stream: str) -> tuple[str, int]:
    """The (company, slot) a primary case id or case stream names."""
    pattern = rf"(?:{_NAMESPACE}/)?{re.escape(binding.preregistration_id)}/([A-Za-z0-9][A-Za-z0-9_.\-]*)/slot-([0-9]+)"
    match = re.fullmatch(pattern, case_id_or_stream)
    if match is None:
        raise PrimaryRecordError(f"{case_id_or_stream!r} names no primary case of {binding.preregistration_id}")
    return match.group(1), int(match.group(2))


def primary_case_streams(binding: PreregistrationBinding, store: RecordStore) -> tuple[str, ...]:
    """Every case stream this clone holds for the binding."""
    return store.streams(f"{_NAMESPACE}/{binding.preregistration_id}/")


_ISSUED = object()


@dataclass(frozen=True)
class PrimaryCaseRun:
    """A verified, persisted CASE_RUN. Issued only by this module."""

    binding: PreregistrationBinding
    record_hash: str
    started_record_hash: str
    case_id: str
    company_id: str
    slot_number: int
    announcement_id: str
    slot_record_hash: str
    baseline_selection_record_hash: str
    t_eval: dt.datetime
    processed_at: dt.datetime
    target_document_version_id: str
    documents: tuple[Mapping[str, Any], ...]
    extractions: tuple[Mapping[str, Any], ...]
    target_extraction_status: ExtractionStatus
    candidates: tuple[Mapping[str, Any], ...]
    screenings: tuple[RawChangeScreening, ...]
    benchmark_a: CorpusV2BenchmarkA
    runtime: Mapping[str, Any]
    issued_by: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self.issued_by is not _ISSUED:
            raise ValueError("a primary case run is issued only by primary_case, from its canonical CASE_RUN record")
        require_binding("PrimaryCaseRun", self.binding)

    def candidate(self, candidate_id: str) -> Mapping[str, Any]:
        found = next((c for c in self.candidates if c["candidate_id"] == candidate_id), None)
        if found is None:
            raise PrimaryRecordError(f"candidate {candidate_id!r} is not a candidate of {self.case_id}")
        return found

    def screening(self, candidate_id: str) -> RawChangeScreening:
        found = next((s for s in self.screenings if s.candidate_id == candidate_id), None)
        if found is None:
            raise PrimaryRecordError(f"candidate {candidate_id!r} has no screening in {self.case_id}")
        return found


def _observation(observation) -> Optional[dict]:
    if observation is None:
        return None
    return {
        "observation_id": observation.observation_id, "metric_id": observation.metric_id,
        "reported_value": to_plain(observation.reported_value), "source_id": observation.source_id,
        "claim_id": observation.claim_id, "effective_at": observation.effective_at.isoformat(),
        "publicly_available_at": observation.publicly_available_at.isoformat(),
    }


def _candidate_summary(candidate: ChangeCandidate) -> dict:
    """What every later step reads: the screen, the labels and the outcome."""
    return {
        "candidate_id": candidate.candidate_id, "metric_id": candidate.metric_id, "status": candidate.status.value,
        "materiality_status": candidate.materiality_status.value,
        "comparability_status": candidate.comparability_status.value,
        "evidence_quality": candidate.evidence_quality.value,
        "direction": candidate.direction.value if candidate.direction is not None else None,
        "magnitude": candidate.magnitude, "change_summary": candidate.change_summary,
        "current": _observation(candidate.current_state), "prior": _observation(candidate.prior_state),
        "candidate_sha256": canonical_hash(to_plain(candidate)),
    }


def _screening_plain(screening: RawChangeScreening) -> dict:
    return {
        "case_id": screening.case_id, "candidate_id": screening.candidate_id, "metric_id": screening.metric_id,
        "disposition": screening.disposition.value, "reason": screening.reason.value,
        "comparability_status": screening.comparability_status.value, "screen_id": screening.screen_id,
    }


def _benchmark_plain(benchmark: CorpusV2BenchmarkA) -> dict:
    return {
        "screened_in": list(benchmark.screened_in_candidate_ids), "screened_out": list(benchmark.screened_out_candidate_ids),
        "screening_unknown": list(benchmark.screening_unknown_candidate_ids),
    }


def _documents(acquired: AcquiredCase) -> list[dict]:
    return [
        {"role": d.role, "document_version_id": d.document.document_version_id, "content_sha256": d.document.content_hash,
         "available_at": d.document.available_at.isoformat(), "announcement_id": d.announcement_id,
         "authorizing_record_hash": d.authorizing_record_hash, "body_capture_record_hash": d.body_capture_record_hash,
         "capture_record_hash": d.capture_record_hash, "body_sha256": d.body_sha256, "text_sha256": d.text_sha256}
        for d in (acquired.target, *acquired.baselines)
    ]


def _verified_case(
    binding: PreregistrationBinding, company_id: str, slot_number: int, records: tuple[StoredRecord, ...],
) -> Optional[PrimaryCaseRun]:
    """The verified case, or None while only CASE_STARTED exists."""
    case_id = primary_case_id(binding, company_id, slot_number)
    if not records or records[0].kind != _STARTED or any(r.kind not in (_STARTED, _RUN) for r in records) or len(records) > 2:
        raise PrimaryRecordError(f"the case stream of {case_id} is not exactly one CASE_STARTED and at most one CASE_RUN")
    started = records[0]
    if (started.payload.get("case_id"), started.payload.get("company_id"), started.payload.get("slot_number")) != (
        case_id, company_id, slot_number,
    ):
        raise PrimaryRecordError(f"CASE_STARTED {started.record_hash} names another case")
    if len(records) == 1:
        return None
    run = records[1]
    payload = run.payload
    if run.kind != _RUN:
        raise PrimaryRecordError(f"the case stream of {case_id} holds a second CASE_STARTED")
    linked = ("case_id", "company_id", "slot_number", "slot_record_hash", "baseline_selection_record_hash", "processed_at")
    if payload.get("case_started_record_hash") != started.record_hash or any(payload.get(k) != started.payload.get(k) for k in linked):
        raise PrimaryRecordError(f"CASE_RUN {run.record_hash} does not belong to its CASE_STARTED")
    require_verified_runtime_record(binding, payload["runtime"], f"CASE_RUN {run.record_hash}")
    status = ExtractionStatus(payload["target_extraction_status"])
    candidates = tuple(payload["candidates"])
    if status is ExtractionStatus.EXTRACTION_FAILED and candidates:
        raise PrimaryRecordError(f"CASE_RUN {run.record_hash} has candidates although its target extraction failed")
    target = payload["target_document_version_id"]
    if [c["candidate_id"] for c in candidates] != sorted({c["candidate_id"] for c in candidates}):
        raise PrimaryRecordError(f"CASE_RUN {run.record_hash} lists its candidates out of order or twice")
    for candidate in candidates:
        if candidate["current"] is not None and candidate["current"]["source_id"] != target:
            raise PrimaryRecordError(f"candidate {candidate['candidate_id']} was not read from {case_id}'s own target")
    rescreened = tuple(screen_summary(binding, case_id, c) for c in candidates)
    persisted = tuple(payload["screenings"])
    if [_screening_plain(s) for s in rescreened] != list(persisted):
        raise PrimaryRecordError(f"the screenings of CASE_RUN {run.record_hash} are not the frozen screen of its candidates")
    benchmark = corpus_v2_benchmark_a(binding, case_id, rescreened)
    if _benchmark_plain(benchmark) != payload["benchmark_a"]:
        raise PrimaryRecordError(f"the Benchmark A of CASE_RUN {run.record_hash} is not that of its screenings")
    return PrimaryCaseRun(
        binding=binding, record_hash=run.record_hash, started_record_hash=started.record_hash, case_id=case_id,
        company_id=company_id, slot_number=slot_number, announcement_id=payload["announcement_id"],
        slot_record_hash=payload["slot_record_hash"], baseline_selection_record_hash=payload["baseline_selection_record_hash"],
        t_eval=dt.datetime.fromisoformat(payload["t_eval"]), processed_at=dt.datetime.fromisoformat(payload["processed_at"]),
        target_document_version_id=target, documents=tuple(payload["documents"]), extractions=tuple(payload["extractions"]),
        target_extraction_status=status, candidates=candidates, screenings=rescreened, benchmark_a=benchmark,
        runtime=payload["runtime"], issued_by=_ISSUED,
    )


def read_primary_case_run(
    *, binding: PreregistrationBinding, store: RecordStore, company_id: str, slot_number: int,
) -> Optional[PrimaryCaseRun]:
    """The slot's canonical CASE_RUN, verified, or None if it has none yet."""
    require_binding("read_primary_case_run", binding)
    require_primary_store("read_primary_case_run", binding, store)
    records = read_primary_stream(store, binding, case_stream(binding, company_id, slot_number), namespace=_NAMESPACE)
    return _verified_case(binding, company_id, slot_number, records) if records else None


def _case_payload(
    binding: PreregistrationBinding, acquired: AcquiredCase, engine_run: "cases.CorpusV2CaseEngineRun", started: StoredRecord,
    runtime,
) -> dict:
    case_id = engine_run.case_id
    candidates, screenings = [], ()
    if engine_run.run_result is not None:
        screenings = screen_run(binding, engine_run.run_result, engine_run.change_candidates)
        for outcome in engine_run.run_result.run_result.change_discovery_outcomes:
            if outcome.candidate_id is not None:
                candidates.append(_candidate_summary(engine_run.change_candidates.get(outcome.candidate_id)))
    candidates.sort(key=lambda c: c["candidate_id"])
    return {
        "case_id": case_id, "company_id": acquired.company_id, "slot_number": acquired.slot_number,
        "announcement_id": acquired.announcement_id, "case_started_record_hash": started.record_hash,
        "slot_record_hash": acquired.slot_record_hash, "baseline_selection_record_hash": acquired.baseline_selection_record_hash,
        "t_eval": acquired.t_eval.isoformat(), "processed_at": started.payload["processed_at"],
        "target_document_version_id": acquired.target.document.document_version_id, "documents": _documents(acquired),
        "extractions": [to_plain(p) for p in engine_run.extraction_provenance],
        "target_extraction_status": engine_run.target_extraction_status.value, "candidates": candidates,
        "screenings": [_screening_plain(s) for s in screenings],
        "benchmark_a": _benchmark_plain(corpus_v2_benchmark_a(binding, case_id, screenings)),
        "runtime": runtime.to_json_dict(),
    }


def run_primary_case(*, binding: PreregistrationBinding, store: RecordStore, company_id: str, slot_number: int) -> PrimaryCaseRun:
    """The slot's one canonical case: executed once, then always replayed."""
    require_binding("run_primary_case", binding)
    if not binding.is_primary:
        raise ValueError("run_primary_case runs only primary cases; use run_corpus_v2_case_engine otherwise")
    runtime = verified_runtime(binding)
    require_primary_store("run_primary_case", binding, store)
    store.sync()
    acquired = acquired_case_documents(binding=binding, store=store, company_id=company_id, slot_number=slot_number)
    stream = case_stream(binding, company_id, slot_number)
    case_id = primary_case_id(binding, company_id, slot_number)
    with store.lease(stream):
        store.sync()
        records = read_primary_stream(store, binding, stream, namespace=_NAMESPACE)
        existing = _verified_case(binding, company_id, slot_number, records) if records else None
        if existing is not None:
            return existing
        if any(r.kind == "UNAVAILABILITY" and r.payload.get("slot_number") == slot_number
               for r in store.records(acquisition_stream(binding, company_id))):
            raise PrimaryRecordError(f"{company_id} slot {slot_number} is recorded UNAVAILABLE, so it is not evaluable and has no case")
        if records:
            started = records[0]
        else:
            started = append_primary_record(store, binding, stream, _STARTED, {
                "case_id": case_id, "company_id": company_id, "slot_number": slot_number,
                "slot_record_hash": acquired.slot_record_hash, "baseline_selection_record_hash": acquired.baseline_selection_record_hash,
                "processed_at": dt.datetime.now(dt.timezone.utc).isoformat(), "runtime": runtime.to_json_dict(),
            }, namespace=_NAMESPACE, capability=_CAPABILITY)
            store.publish(f"Start primary case {case_id}")
        if (started.payload["slot_record_hash"], started.payload["baseline_selection_record_hash"]) != (
            acquired.slot_record_hash, acquired.baseline_selection_record_hash,
        ):
            raise PrimaryRecordError(f"the started case {case_id} names another acquisition chain")
        engine_run = cases._run_engine(
            binding=binding, case_id=case_id, company_id=company_id, target=acquired.target.document,
            baselines=tuple(b.document for b in acquired.baselines), t_eval=acquired.t_eval, extraction_store=store,
            processed_at=dt.datetime.fromisoformat(started.payload["processed_at"]), partition=EvaluationPartition.VALIDATION,
            evidence_provenance=CaseEvidenceProvenance.GENUINE_HISTORICAL, acquired=acquired,
        )
        record = append_primary_record(store, binding, stream, _RUN, _case_payload(binding, acquired, engine_run, started, runtime),
                                       namespace=_NAMESPACE, capability=_CAPABILITY)
        store.publish(f"Primary case {case_id}")
    case = read_primary_case_run(binding=binding, store=store, company_id=company_id, slot_number=slot_number)
    if case is None or case.record_hash != record.record_hash:
        raise PrimaryRecordError(f"the CASE_RUN of {case_id} was not durably published")
    return case
