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
label lock must be at or after that close, and the analysis after the lock."""

from __future__ import annotations

import datetime as dt
import statistics
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence

from investment_engine.evaluation.corpus_v2.availability import (
    CompanyCompleteness,
    SlotRecord,
    SlotUnavailability,
    company_completeness,
)
from investment_engine.evaluation.corpus_v2.binding import PreregistrationBinding, require_runtime
from investment_engine.evaluation.corpus_v2.cases import CorpusV2CaseRun
from investment_engine.evaluation.corpus_v2.extraction import MATERIALIZED_METRIC_TYPES
from investment_engine.evaluation.corpus_v2.labels import LabelLedger, RelevanceLabel, TriState
from investment_engine.evaluation.corpus_v2.outcomes import OUTCOME_HORIZON_SESSIONS, CorpusV2OutcomeMeasurement, OutcomeStatus
from investment_engine.evaluation.corpus_v2.runtime import RuntimeAttestation
from investment_engine.evaluation.corpus_v2.screening import ScreenDisposition
from investment_engine.repricing.trading_calendar import TradingCalendar

__all__ = ["Ratio", "HeadlineMetrics", "CorpusV2PrimaryResults", "study_close_at", "compute_corpus_v2_primary_results"]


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


def study_close_at(
    *, calendar: TradingCalendar, selected_company_ids: Sequence[str], slot_records: Sequence[SlotRecord],
    unavailabilities: Sequence[SlotUnavailability], window_end: dt.datetime,
) -> dt.datetime:
    completeness = [company_completeness(c, slot_records, unavailabilities) for c in selected_company_ids]
    if completeness and all(v is CompanyCompleteness.COMPLETE for v in completeness):
        anchor = max(r.announcement_latest for r in slot_records if r.company_id in set(selected_company_ids))
    else:
        anchor = window_end
    session = calendar.first_session_at_or_after(anchor)
    horizon = calendar.session_offset(session, OUTCOME_HORIZON_SESSIONS) if session is not None else None
    if horizon is None:
        raise ValueError("the frozen calendar does not cover the study close")
    return calendar.session_close_at(horizon)


def compute_corpus_v2_primary_results(
    *, binding: PreregistrationBinding, selected_company_ids: Sequence[str], slot_records: Sequence[SlotRecord],
    unavailabilities: Sequence[SlotUnavailability], case_runs: Sequence[CorpusV2CaseRun], ledger: LabelLedger,
    outcomes: Sequence[CorpusV2OutcomeMeasurement], window_end: dt.datetime, calendar: TradingCalendar,
    computed_at: dt.datetime, runtime: RuntimeAttestation, second_labeller_id: Optional[str] = None,
) -> CorpusV2PrimaryResults:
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
