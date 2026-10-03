"""`compute_evaluation_metrics()`: pure, deterministic aggregation over a
corpus's own `CapabilityJudgment`/`CaseFailureRecord`/run results.

Named counts with explicit denominators -- mirrors
`open_world_discovery.evaluation.FunnelMetrics`'s own "never a single
score" discipline exactly. `NOT_EVALUABLE` judgments are counted
separately, never silently folded into TRUE or FALSE (module docstring
of `historical_case.py`: "do not force a failure category when evidence
is ambiguous" applies equally to capability judgments)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

from investment_engine.evaluation.historical_case import (
    CapabilityJudgment,
    CaseEvidenceProvenance,
    CaseFailureRecord,
    EvaluationCapability,
    EvaluationFailureCategory,
    EvaluationPartition,
    HistoricalCaseRunResult,
    JudgmentValue,
)

__all__ = ["EvaluationMetrics", "compute_evaluation_metrics"]


@dataclass(frozen=True)
class EvaluationMetrics:
    """`partition` is the single `EvaluationPartition` every supplied
    `run_results` entry shares -- `compute_evaluation_metrics()` now
    enforces this as a hard invariant (mixing partitions in one call is
    rejected), so the result reports the fact it already validated
    rather than discarding it. `None` only when `run_results` is empty
    (no cases means no partition to report -- honest, not fabricated;
    never a default value invented to fill the field)."""

    partition: Optional[EvaluationPartition]
    evidence_provenance: Optional[CaseEvidenceProvenance]
    """The single `CaseEvidenceProvenance` every supplied case shares --
    enforced exactly like `partition` (independent audit H3: counts from
    cases built on synthetic/fixture-authored inputs were previously summed
    together with any genuine-evidence cases into one undifferentiated
    figure). `None` only when `run_results` is empty."""
    total_cases: int

    detection_true: int
    detection_false: int
    detection_not_evaluable: int

    interpretation_true: int
    interpretation_false: int
    interpretation_not_evaluable: int

    attention_true: int
    attention_false: int
    attention_not_evaluable: int

    false_positive_count: int
    human_judgment_required_count: int
    failure_category_counts: dict

    baseline_items_total: int
    engine_items_total: int

    @property
    def detection_coverage(self) -> str:
        """A fraction expressed as `"n/d"`, never a bare float -- the
        denominator is load-bearing information (how many cases even had
        a labelable detection judgment), never hidden behind a ratio."""
        denominator = self.detection_true + self.detection_false
        return f"{self.detection_true}/{denominator}" if denominator else "0/0"

    @property
    def interpretation_accuracy(self) -> str:
        denominator = self.interpretation_true + self.interpretation_false
        return f"{self.interpretation_true}/{denominator}" if denominator else "0/0"


def compute_evaluation_metrics(
    run_results: Sequence[HistoricalCaseRunResult],
    *,
    judgments: Sequence[CapabilityJudgment],
    failures: Sequence[CaseFailureRecord],
) -> EvaluationMetrics:
    """Correctness fix (independent review, found real): this function
    previously never cross-checked `judgments`/`failures` against
    `run_results` at all -- `_count()`/`failure_category_counts` counted
    whatever was in `judgments`/`failures` independent of whether those
    records were about a case that was actually run, and `run_results`
    was used only for `total_cases`/`baseline_items_total`/
    `engine_items_total`. Now:

    1. Every case_id in `run_results` is collected (via
       `HistoricalCaseRunResult.case.case_id`) -- `run_results` itself
       must contain no duplicate `case_id` (below): a duplicate would
       silently double-count that case in `total_cases`/
       `baseline_items_total`/`engine_items_total` (all computed by
       iterating the raw list) while collapsing to one entry for
       judgment/failure validation -- exactly the "ambiguous counting"
       a duplicate case_id would cause, caught before any counting
       happens, not after.
    2. Every `run_results` entry's `case.partition` must be identical --
       computing metrics across a mix of partitions would silently
       conflate methodologically distinct evaluation sets (e.g.
       `DEVELOPMENT` and a future `HIDDEN_TEST` run). Likewise every
       entry's `case.evidence_provenance` (audit H3): genuine-historical
       and synthetic/fixture-derived cases are never summed together.
    3. Every judgment/failure's own `case_id` must be a member of that
       set -- a judgment or failure record about a case that was not
       actually run in this call is rejected, not silently counted."""
    case_ids = {r.case.case_id for r in run_results}
    if len(case_ids) != len(run_results):
        seen: set = set()
        duplicates = sorted({r.case.case_id for r in run_results if r.case.case_id in seen or seen.add(r.case.case_id)})
        raise ValueError(
            f"compute_evaluation_metrics() received run_results with duplicate case_id(s) {duplicates} -- "
            "each case must appear at most once, or total_cases/baseline_items_total/engine_items_total "
            "would silently double-count it while case_id-based judgment/failure validation collapses it "
            "to one entry."
        )

    partitions = {r.case.partition for r in run_results}
    if len(partitions) > 1:
        raise ValueError(
            "compute_evaluation_metrics() received run_results spanning more than one partition "
            f"({sorted(p.value for p in partitions)}) -- metrics must be computed within a single "
            "partition at a time; mixing partitions would silently conflate methodologically distinct "
            "evaluation sets."
        )
    partition = next(iter(partitions)) if partitions else None

    provenances = {r.case.evidence_provenance for r in run_results}
    if len(provenances) > 1:
        raise ValueError(
            "compute_evaluation_metrics() received run_results spanning more than one evidence_provenance "
            f"({sorted(p.value for p in provenances)}) -- metrics must be computed within a single provenance at a "
            "time; summing cases built on synthetic/fixture-authored inputs together with genuine-historical "
            "cases would present scaffolding-driven results as if they were equivalent real-world evidence."
        )
    evidence_provenance = next(iter(provenances)) if provenances else None

    for j in judgments:
        if j.case_id not in case_ids:
            raise ValueError(
                f"CapabilityJudgment {j.judgment_id!r} references case_id {j.case_id!r}, which is not "
                "present in the supplied run_results -- a judgment must be for a case that was actually run."
            )
    for record in failures:
        if record.case_id not in case_ids:
            raise ValueError(
                f"CaseFailureRecord {record.record_id!r} references case_id {record.case_id!r}, which is not "
                "present in the supplied run_results -- a failure record must be for a case that was actually run."
            )

    def _count(capability: EvaluationCapability, value: JudgmentValue) -> int:
        return sum(1 for j in judgments if j.capability is capability and j.value is value)

    failure_category_counts = {category: 0 for category in EvaluationFailureCategory}
    for record in failures:
        failure_category_counts[record.category] += 1

    return EvaluationMetrics(
        partition=partition,
        evidence_provenance=evidence_provenance,
        total_cases=len(run_results),
        detection_true=_count(EvaluationCapability.DETECTION, JudgmentValue.TRUE),
        detection_false=_count(EvaluationCapability.DETECTION, JudgmentValue.FALSE),
        detection_not_evaluable=_count(EvaluationCapability.DETECTION, JudgmentValue.NOT_EVALUABLE),
        interpretation_true=_count(EvaluationCapability.INTERPRETATION, JudgmentValue.TRUE),
        interpretation_false=_count(EvaluationCapability.INTERPRETATION, JudgmentValue.FALSE),
        interpretation_not_evaluable=_count(EvaluationCapability.INTERPRETATION, JudgmentValue.NOT_EVALUABLE),
        attention_true=_count(EvaluationCapability.ATTENTION, JudgmentValue.TRUE),
        attention_false=_count(EvaluationCapability.ATTENTION, JudgmentValue.FALSE),
        attention_not_evaluable=_count(EvaluationCapability.ATTENTION, JudgmentValue.NOT_EVALUABLE),
        false_positive_count=failure_category_counts[EvaluationFailureCategory.FALSE_POSITIVE],
        human_judgment_required_count=failure_category_counts[EvaluationFailureCategory.HUMAN_JUDGMENT_REQUIRED],
        failure_category_counts=failure_category_counts,
        baseline_items_total=sum(r.baseline_item_count for r in run_results),
        engine_items_total=sum(r.engine_item_count for r in run_results),
    )
