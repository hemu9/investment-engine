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
from typing import Sequence

from investment_engine.evaluation.historical_case import (
    CapabilityJudgment,
    CaseFailureRecord,
    EvaluationCapability,
    EvaluationFailureCategory,
    HistoricalCaseRunResult,
    JudgmentValue,
)

__all__ = ["EvaluationMetrics", "compute_evaluation_metrics"]


@dataclass(frozen=True)
class EvaluationMetrics:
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
    def _count(capability: EvaluationCapability, value: JudgmentValue) -> int:
        return sum(1 for j in judgments if j.capability is capability and j.value is value)

    failure_category_counts = {category: 0 for category in EvaluationFailureCategory}
    for record in failures:
        failure_category_counts[record.category] += 1

    return EvaluationMetrics(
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
