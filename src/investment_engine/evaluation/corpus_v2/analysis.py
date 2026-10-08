"""The frozen Corpus V2 -003 primary analysis, computed once at study close.

Every figure is a count with its denominator (`n/d`), reported overall, per
company and for the COMPLETE-companies-only sensitivity. No composite score,
no significance test, no investment-edge claim, never pooled with
DEVELOPMENT. Two documents of one company are never treated as independent:
the company is the cluster, so per-company figures are always reported
beside the totals.

- In-scope recall: the primary labeller's attested RELEVANT_INTERESTING
  reference developments of a materialized type (the raw detector's frozen
  scope) that a SCREENED_IN candidate of the same target and metric type
  matches.
- All-scope recall: the same numerator over every attested reference
  development, including claim-only types and OUT_OF_SCOPE.
- Screen precision: SCREENED_IN candidates whose effective primary label is
  RELEVANT_INTERESTING, over SCREENED_IN candidates with an effective label.
- Extraction accuracy: effective labels with extraction_correct TRUE, over
  TRUE plus FALSE.
- Benchmark B: repricing vectors grouped by the candidate's label, descriptive
  only (counts and medians).
- Completeness: COMPLETE / PARTIAL / NO_EVALUABLE_DOCUMENT; all selected
  companies stay in the denominator.

The study closes 5 NYSE sessions after the last slot's announcement once
every company is COMPLETE, otherwise 5 sessions after the window end. The
label lock must be at or after that close, and the analysis after the lock.

**The primary analysis takes no study contents from its caller (-004 A4-A6).**
`compute_corpus_v2_primary_results` takes caller-held lists, so it serves
non-primary work only. `compute_primary_results(binding, store)` derives
every input from the frozen record and the canonical records repository:

- the companies, from the frozen draw;
- the window, from the frozen record;
- the calendar, the frozen NYSE one;
- slots and unavailabilities, from the canonical acquisition streams;
- cases, from the CASE_RUN records;
- labels and the lock, from the canonical label stream;
- outcomes, from the OUTCOME records;
- the runtime, the one verified now;
- the computation time, now.

Before computing anything it proves the history complete and consistent
(A5), and it refuses rather than analyse a subset:

- exactly the frozen companies, each with the frozen rule's final slots;
- one CASE_RUN for every evaluable slot, and none for any other slot;
- each case's announcement, cutoff, target, documents and extractions
  re-derived from the canonical acquisition and extraction records;
- every label naming a canonical case and candidate, and exactly one lock,
  at or after the study close;
- exactly one OUTCOME for every SCREENED_IN candidate, each recomputed from
  the canonical case, slot, lock and price bundle.

It then publishes one PRIMARY_RESULTS record. A rerun from the same history,
on any clone, must reproduce it exactly, or it is refused; a second,
divergent result is never recorded."""

from __future__ import annotations

import datetime as dt
import json
import statistics
from dataclasses import dataclass, field
from typing import Any, Mapping, Optional, Sequence

from investment_engine.evaluation.corpus_v2.acquisition.collector import acquired_case_documents
from investment_engine.evaluation.corpus_v2.availability import (
    CompanyCompleteness,
    SlotRecord,
    SlotUnavailability,
    company_completeness,
)
from investment_engine.evaluation.corpus_v2.binding import (
    PreregistrationBinding,
    require_binding,
    require_primary_store,
    require_runtime,
    verified_runtime,
)
from investment_engine.evaluation.corpus_v2.cases import CorpusV2CaseRun
from investment_engine.evaluation.corpus_v2.extraction import MATERIALIZED_METRIC_TYPES, derive_validated_extraction
from investment_engine.evaluation.corpus_v2.labels import CandidateLabel, LabelLedger, RelevanceLabel, TriState, canonical_labels
from investment_engine.evaluation.corpus_v2.outcomes import (
    CorpusV2OutcomeMeasurement,
    OutcomeStatus,
    PrimaryOutcome,
    primary_outcome_streams,
    read_primary_outcomes,
    verify_primary_outcome,
)
from investment_engine.evaluation.corpus_v2.prices import PriceAcquisitionBundle, primary_price_bundle
from investment_engine.evaluation.corpus_v2.primary_case import (
    PrimaryCaseRun,
    _documents as _case_documents,
    case_slot,
    primary_case_streams,
    read_primary_case_run,
)
from investment_engine.evaluation.corpus_v2.primary_records import (
    PrimaryRecordError,
    append_primary_record,
    read_primary_stream,
    to_plain,
)
from investment_engine.evaluation.corpus_v2.primary_study import canonical_study, study_close_at
from investment_engine.evaluation.corpus_v2.records import RecordStore, protect_stream_prefix
from investment_engine.evaluation.corpus_v2.runtime import RuntimeAttestation
from investment_engine.evaluation.corpus_v2.screening import ScreenDisposition
from investment_engine.repricing.trading_calendar import TradingCalendar

__all__ = [
    "Ratio",
    "HeadlineMetrics",
    "CorpusV2PrimaryResults",
    "study_close_at",
    "compute_corpus_v2_primary_results",
    "results_stream",
    "PrimaryResults",
    "compute_primary_results",
]


@dataclass(frozen=True)
class Ratio:
    numerator: int
    denominator: int

    def __str__(self) -> str:
        return f"{self.numerator}/{self.denominator}"


@dataclass(frozen=True)
class HeadlineMetrics:
    document_cases: int
    in_scope_recall: Ratio
    all_scope_recall: Ratio
    screen_precision: Ratio
    extraction_accuracy: Ratio


@dataclass(frozen=True)
class CorpusV2PrimaryResults:
    binding: PreregistrationBinding
    computed_at: dt.datetime
    label_set_hash: str
    companies_selected: int
    completeness: Mapping[str, CompanyCompleteness]
    overall: HeadlineMetrics
    per_company: Mapping[str, HeadlineMetrics]
    complete_companies_only: HeadlineMetrics
    outcome_status_counts: Mapping[str, int]
    repricing_by_label: Mapping[str, Mapping[str, Optional[float]]]
    exposed_label_records: int
    second_labeller_relevance_agreement: Optional[Ratio]
    runtime: RuntimeAttestation

    def __post_init__(self) -> None:
        if isinstance(self.binding, PreregistrationBinding) and self.binding.is_primary:
            raise ValueError("primary results exist only as the canonical PRIMARY_RESULTS record (analysis.PrimaryResults)")
        require_runtime("CorpusV2PrimaryResults", self.binding, self.runtime)


def _headline(case_runs: Sequence[CorpusV2CaseRun], ledger: LabelLedger) -> HeadlineMetrics:
    labels = ledger.effective_candidate_labels()
    in_scope = all_scope = matched_in = matched_all = 0
    precision_n = precision_d = accuracy_n = accuracy_d = 0
    for run in case_runs:
        screened_in_metrics = {s.metric_id for s in run.screenings if s.disposition is ScreenDisposition.SCREENED_IN}
        for reference in ledger.effective_reference_developments(run.case_id):
            matched = reference.metric_type in screened_in_metrics
            all_scope += 1
            matched_all += matched
            if reference.metric_type in MATERIALIZED_METRIC_TYPES:
                in_scope += 1
                matched_in += matched
        for screening in run.screenings:
            label = labels.get(screening.candidate_id)
            if label is None:
                continue
            if screening.disposition is ScreenDisposition.SCREENED_IN:
                precision_d += 1
                precision_n += label.relevance is RelevanceLabel.RELEVANT_INTERESTING
            if label.extraction_correct in (TriState.TRUE, TriState.FALSE):
                accuracy_d += 1
                accuracy_n += label.extraction_correct is TriState.TRUE
    return HeadlineMetrics(
        document_cases=len(case_runs), in_scope_recall=Ratio(matched_in, in_scope), all_scope_recall=Ratio(matched_all, all_scope),
        screen_precision=Ratio(precision_n, precision_d), extraction_accuracy=Ratio(accuracy_n, accuracy_d),
    )


def compute_corpus_v2_primary_results(
    *, binding: PreregistrationBinding, selected_company_ids: Sequence[str], slot_records: Sequence[SlotRecord],
    unavailabilities: Sequence[SlotUnavailability], case_runs: Sequence[CorpusV2CaseRun], ledger: LabelLedger,
    outcomes: Sequence[CorpusV2OutcomeMeasurement], window_end: dt.datetime, calendar: TradingCalendar,
    computed_at: dt.datetime, runtime: RuntimeAttestation, second_labeller_id: Optional[str] = None,
) -> CorpusV2PrimaryResults:
    """The analysis over caller-held inputs: non-primary work only."""
    if binding.is_primary:
        raise ValueError(
            "primary results are computed only by compute_primary_results(binding, store), from the canonical records"
        )
    lock = ledger.lock_record
    if lock is None:
        raise ValueError("primary results are computed only after the label lock")
    closes_at = study_close_at(calendar=calendar, selected_company_ids=selected_company_ids, slot_records=slot_records,
                               unavailabilities=unavailabilities, window_end=window_end)
    if lock.locked_at < closes_at:
        raise ValueError(f"the label lock ({lock.locked_at.isoformat()}) precedes the study close ({closes_at.isoformat()})")
    if computed_at < lock.locked_at:
        raise ValueError("primary results cannot be computed before the label lock")
    completeness = {c: company_completeness(c, slot_records, unavailabilities) for c in selected_company_ids}
    for artifact in (*slot_records, *unavailabilities, *case_runs, *outcomes, lock):
        if artifact.binding != binding:
            raise ValueError("every input must carry the governing preregistration binding")
    for artifact in (*case_runs, *outcomes):
        require_runtime(type(artifact).__name__, binding, artifact.runtime)
    if any(o.label_set_hash != lock.label_set_hash for o in outcomes):
        raise ValueError("an outcome was measured against a different label set")
    unknown = {r.company_id for r in case_runs} - set(selected_company_ids)
    if unknown:
        raise ValueError(f"case runs for companies outside the frozen draw: {sorted(unknown)}")

    labels = ledger.effective_candidate_labels()
    by_label: dict[str, dict[str, list[float]]] = {}
    status_counts: dict[str, int] = {}
    for outcome in outcomes:
        status_counts[outcome.status.value] = status_counts.get(outcome.status.value, 0) + 1
        if outcome.status is not OutcomeStatus.MEASURED:
            continue
        label = labels.get(outcome.candidate_id)
        key = label.relevance.value if label is not None else "UNLABELLED"
        bucket = by_label.setdefault(key, {})
        for field_name in ("event_day_return", "one_day_return", "five_day_return", "market_excess_return"):
            value = getattr(outcome.event_repricing, field_name)
            if value is not None:
                bucket.setdefault(field_name, []).append(value)
    repricing_by_label = {
        key: {f"{name}_n": float(len(values)) for name, values in fields.items()}
        | {f"{name}_median": statistics.median(values) for name, values in fields.items()}
        for key, fields in by_label.items()
    }

    agreement = None
    if second_labeller_id is not None:
        second = ledger.effective_candidate_labels(second_labeller_id)
        both = [cid for cid in labels if cid in second]
        agreement = Ratio(sum(labels[c].relevance is second[c].relevance for c in both), len(both))

    complete = {c for c, v in completeness.items() if v is CompanyCompleteness.COMPLETE}
    return CorpusV2PrimaryResults(
        binding=binding, computed_at=computed_at, label_set_hash=lock.label_set_hash,
        companies_selected=len(selected_company_ids), completeness=completeness,
        overall=_headline(case_runs, ledger),
        per_company={c: _headline([r for r in case_runs if r.company_id == c], ledger) for c in selected_company_ids},
        complete_companies_only=_headline([r for r in case_runs if r.company_id in complete], ledger),
        outcome_status_counts=status_counts, repricing_by_label=repricing_by_label,
        exposed_label_records=ledger.exposed_record_count(), second_labeller_relevance_agreement=agreement, runtime=runtime,
    )


# --- The canonical primary analysis (-004 A4-A6) -------------------------------------------------

_NAMESPACE = "results"
_CAPABILITY = object()
protect_stream_prefix(f"{_NAMESPACE}/", _CAPABILITY)
_RESULTS = "PRIMARY_RESULTS"
_NOT_SUBSTANTIVE = ("binding", "runtime", "computed_at")


def results_stream(binding: PreregistrationBinding) -> str:
    return f"{_NAMESPACE}/{binding.preregistration_id}"


_ISSUED = object()


def _ratio(value: Mapping[str, int]) -> Ratio:
    return Ratio(value["numerator"], value["denominator"])


def _metrics(value: Mapping[str, Any]) -> HeadlineMetrics:
    return HeadlineMetrics(
        document_cases=value["document_cases"], in_scope_recall=_ratio(value["in_scope_recall"]),
        all_scope_recall=_ratio(value["all_scope_recall"]), screen_precision=_ratio(value["screen_precision"]),
        extraction_accuracy=_ratio(value["extraction_accuracy"]),
    )


@dataclass(frozen=True)
class PrimaryResults:
    """The one persisted PRIMARY_RESULTS record. Issued only by `compute_primary_results`."""

    binding: PreregistrationBinding
    record_hash: str
    payload: Mapping[str, Any] = field(repr=False)
    issued_by: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self.issued_by is not _ISSUED:
            raise ValueError("primary results are issued only by compute_primary_results, from the canonical PRIMARY_RESULTS record")
        require_binding("PrimaryResults", self.binding)

    @property
    def substantive(self) -> Mapping[str, Any]:
        return {k: v for k, v in self.payload.items() if k not in _NOT_SUBSTANTIVE}

    @property
    def overall(self) -> HeadlineMetrics:
        return _metrics(self.payload["overall"])

    @property
    def per_company(self) -> Mapping[str, HeadlineMetrics]:
        return {c: _metrics(m) for c, m in self.payload["per_company"].items()}

    @property
    def complete_companies_only(self) -> HeadlineMetrics:
        return _metrics(self.payload["complete_companies_only"])

    @property
    def completeness(self) -> Mapping[str, CompanyCompleteness]:
        return {c: CompanyCompleteness(v) for c, v in self.payload["completeness"].items()}

    @property
    def computed_at(self) -> dt.datetime:
        return dt.datetime.fromisoformat(self.payload["computed_at"])


def _verified_cases(binding: PreregistrationBinding, store: RecordStore, study) -> list[PrimaryCaseRun]:
    """Exactly one canonical CASE_RUN per evaluable slot, none for any other
    slot, each re-verified against its canonical acquisition and extraction
    records."""
    evaluable = set(study.evaluable)
    for stream in primary_case_streams(binding, store):
        if case_slot(binding, stream) not in evaluable:
            raise PrimaryRecordError(f"{stream} holds a case for a slot that is not an evaluable selected slot")
    cases: list[PrimaryCaseRun] = []
    for company_id, slot_number in study.evaluable:
        case = read_primary_case_run(binding=binding, store=store, company_id=company_id, slot_number=slot_number)
        if case is None:
            raise PrimaryRecordError(f"{company_id} slot {slot_number} is evaluable but has no canonical CASE_RUN")
        if case.slot_record_hash != study.slot_record_hashes[(company_id, slot_number)]:
            raise PrimaryRecordError(f"{case.case_id} does not name its canonical SLOT record")
        acquired = acquired_case_documents(binding=binding, store=store, company_id=company_id, slot_number=slot_number)
        if (case.announcement_id, case.t_eval, case.target_document_version_id) != (
            acquired.announcement_id, acquired.t_eval, acquired.target.document.document_version_id,
        ):
            raise PrimaryRecordError(f"{case.case_id} does not name its canonical announcement, cutoff and target")
        if (case.baseline_selection_record_hash, list(case.documents)) != (acquired.baseline_selection_record_hash,
                                                                           _case_documents(acquired)):
            raise PrimaryRecordError(f"{case.case_id}'s documents are not those of its canonical acquisition chain")
        persisted = {e["document_version_id"]: e for e in case.extractions}
        for document in (acquired.target.document, *(b.document for b in acquired.baselines)):
            derived = derive_validated_extraction(store=store, document_version_id=document.document_version_id,
                                                  document_text=document.text, binding=binding)
            if persisted.get(document.document_version_id) != to_plain(derived.provenance):
                raise PrimaryRecordError(f"{case.case_id}'s extraction of {document.document_version_id} is not the canonical one")
        if set(persisted) != {d["document_version_id"] for d in case.documents}:
            raise PrimaryRecordError(f"{case.case_id} records extractions of documents that are not its own")
        cases.append(case)
    return cases


def _verified_labels(binding: PreregistrationBinding, store: RecordStore, cases: Sequence[PrimaryCaseRun], study):
    labels = canonical_labels(binding, store)
    if labels.lock is None:
        raise PrimaryRecordError("the primary labels are not locked; there are no primary results before the label lock")
    by_case = {c.case_id: c for c in cases}
    for label in labels.labels:
        case = by_case.get(label.case_id)
        if case is None:
            raise PrimaryRecordError(f"a label names {label.case_id!r}, which is not a canonical case")
        if isinstance(label, CandidateLabel):
            case.candidate(label.candidate_id)
    if labels.lock.locked_at < study.closes_at:
        raise PrimaryRecordError(f"the label lock ({labels.lock.locked_at.isoformat()}) precedes the study close ({study.closes_at.isoformat()})")
    return labels


def _verified_outcomes(
    binding: PreregistrationBinding, store: RecordStore, cases: Sequence[PrimaryCaseRun],
) -> tuple[list[PrimaryOutcome], "PriceAcquisitionBundle"]:
    """Exactly one OUTCOME for every SCREENED_IN candidate, none elsewhere,
    each recomputed from the canonical records."""
    case_streams = {f"outcomes/{binding.preregistration_id}/{c.company_id}/slot-{c.slot_number}" for c in cases}
    for stream in primary_outcome_streams(binding, store):
        if stream not in case_streams:
            raise PrimaryRecordError(f"{stream} holds outcomes for a slot without a canonical case")
    prices = primary_price_bundle(binding=binding, store=store)
    outcomes: list[PrimaryOutcome] = []
    for case in cases:
        recorded = read_primary_outcomes(binding=binding, store=store, company_id=case.company_id, slot_number=case.slot_number)
        missing = sorted(set(case.benchmark_a.screened_in_candidate_ids) - set(recorded))
        if missing:
            raise PrimaryRecordError(f"{case.case_id} has SCREENED_IN candidates without a canonical OUTCOME: {missing}")
        for candidate_id in sorted(recorded):
            verify_primary_outcome(binding=binding, store=store, outcome=recorded[candidate_id], prices=prices)
            outcomes.append(recorded[candidate_id])
    return outcomes, prices


def _benchmark_b(outcomes: Sequence[PrimaryOutcome], labels: Mapping[str, CandidateLabel]) -> tuple[dict, dict]:
    by_label: dict[str, dict[str, list[float]]] = {}
    status_counts: dict[str, int] = {}
    for outcome in outcomes:
        status_counts[outcome.status.value] = status_counts.get(outcome.status.value, 0) + 1
        if outcome.status is not OutcomeStatus.MEASURED:
            continue
        label = labels.get(outcome.candidate_id)
        key = label.relevance.value if label is not None else "UNLABELLED"
        bucket = by_label.setdefault(key, {})
        for field_name in ("event_day_return", "one_day_return", "five_day_return", "market_excess_return"):
            value = outcome.event_repricing[field_name]
            if value is not None:
                bucket.setdefault(field_name, []).append(value)
    repricing_by_label = {
        key: {f"{name}_n": float(len(values)) for name, values in fields.items()}
        | {f"{name}_median": statistics.median(values) for name, values in fields.items()}
        for key, fields in by_label.items()
    }
    return status_counts, repricing_by_label


def _substantive_results(binding: PreregistrationBinding, store: RecordStore) -> dict:
    """The deterministic primary analysis over the proven-complete canonical
    history, in plain form."""
    study = canonical_study(binding, store)
    cases = _verified_cases(binding, store, study)
    labels = _verified_labels(binding, store, cases, study)
    outcomes, prices = _verified_outcomes(binding, store, cases)
    ledger = labels.ledger
    effective = ledger.effective_candidate_labels()
    status_counts, repricing_by_label = _benchmark_b(outcomes, effective)
    agreement = None
    if labels.second_labeller_id is not None:
        second = ledger.effective_candidate_labels(labels.second_labeller_id)
        both = [cid for cid in effective if cid in second]
        agreement = Ratio(sum(effective[c].relevance is second[c].relevance for c in both), len(both))
    complete = {c for c, v in study.completeness.items() if v is CompanyCompleteness.COMPLETE}
    results = {
        "company_ids": list(study.company_ids), "companies_selected": len(study.company_ids),
        "window_start": study.window_start.isoformat(), "window_end": study.window_end.isoformat(),
        "study_closes_at": study.closes_at.isoformat(), "completeness": {c: v.value for c, v in study.completeness.items()},
        "inputs": {
            "slot_record_hashes": sorted(study.slot_record_hashes.values()),
            "unavailability_record_hashes": list(study.unavailability_record_hashes),
            "case_run_record_hashes": sorted(c.record_hash for c in cases),
            "label_record_hashes": list(labels.label_record_hashes),
            "label_lock_record_hash": labels.lock_record.record_hash,
            "price_bundle_hash": prices.bundle_hash,
            "outcome_record_hashes": sorted(o.record_hash for o in outcomes),
        },
        "label_set_hash": labels.lock.label_set_hash, "labelled_record_count": labels.lock.record_count,
        "overall": _headline(cases, ledger),
        "per_company": {c: _headline([r for r in cases if r.company_id == c], ledger) for c in study.company_ids},
        "complete_companies_only": _headline([r for r in cases if r.company_id in complete], ledger),
        "outcome_status_counts": status_counts, "repricing_by_label": repricing_by_label,
        "exposed_label_records": ledger.exposed_record_count(),
        "second_labeller_id": labels.second_labeller_id, "second_labeller_relevance_agreement": agreement,
    }
    return json.loads(json.dumps(to_plain(results), sort_keys=True))


def compute_primary_results(*, binding: PreregistrationBinding, store: RecordStore) -> PrimaryResults:
    """The primary results of the frozen study, from the canonical records
    alone. It takes no companies, slots, cases, labels, lock, outcomes,
    window, calendar, time or runtime from its caller. The one
    PRIMARY_RESULTS record is published once; every later call must
    reproduce it exactly."""
    require_binding("compute_primary_results", binding)
    if not binding.is_primary:
        raise ValueError("compute_primary_results serves the primary study only")
    runtime = verified_runtime(binding)
    require_primary_store("compute_primary_results", binding, store)
    store.sync()
    substantive = _substantive_results(binding, store)
    computed_at = dt.datetime.now(dt.timezone.utc)
    labels_locked_at = dt.datetime.fromisoformat(
        canonical_labels(binding, store).lock_record.payload["locked_at"]
    )
    if computed_at < labels_locked_at:
        raise PrimaryRecordError("primary results cannot be computed before the label lock")
    stream = results_stream(binding)
    with store.lease(stream):
        store.sync()
        records = read_primary_stream(store, binding, stream, namespace=_NAMESPACE)
        if len(records) > 1 or any(r.kind != _RESULTS for r in records):
            raise PrimaryRecordError("the results stream holds more than the one PRIMARY_RESULTS record")
        if records:
            existing = PrimaryResults(binding=binding, record_hash=records[0].record_hash, payload=records[0].payload,
                                      issued_by=_ISSUED)
            if dict(existing.substantive) != substantive:
                raise PrimaryRecordError(
                    "the canonical history no longer reproduces the persisted PRIMARY_RESULTS; a divergent result is never recorded"
                )
            return existing
        record = append_primary_record(store, binding, stream, _RESULTS, {
            **substantive, "runtime": runtime.to_json_dict(), "computed_at": computed_at.isoformat(),
        }, namespace=_NAMESPACE, capability=_CAPABILITY)
        store.publish("Primary results")
    return PrimaryResults(binding=binding, record_hash=record.record_hash, payload=record.payload, issued_by=_ISSUED)
