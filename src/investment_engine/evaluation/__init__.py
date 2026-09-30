"""Historical evaluation / replay harness for `DailyAttentionBrief` and
its upstream pipeline -- an evaluation subsystem, never investment
methodology. See `historical_case.py`'s own module docstring for the
full architecture, PIT-leakage discipline, and precedent audit."""

from investment_engine.evaluation.historical_case import (
    CapabilityJudgment,
    CaseFailureRecord,
    EvaluationCapability,
    EvaluationFailureCategory,
    EvaluationPartition,
    HistoricalCaseOutcomeNote,
    HistoricalCaseReferenceJudgment,
    HistoricalCaseRunResult,
    HistoricalEvaluationCase,
    JudgmentValue,
)
from investment_engine.evaluation.metrics import EvaluationMetrics, compute_evaluation_metrics
from investment_engine.evaluation.runner import run_historical_case
from investment_engine.evaluation.benchmark_a import (
    BenchmarkAComparison,
    CaseResearchOutputs,
    ChangeCandidateEnrichment,
    benchmark_a_promoted_candidate_ids,
    case_research_outputs,
    change_candidate_enrichment,
    compare_benchmark_a_across_cases,
    compare_benchmark_a_to_full_engine,
)
from investment_engine.evaluation.validation_selection import (
    ManifestPopulationMember,
    ValidationSelectionDraw,
    ValidationSelectionSample,
    construct_validation_selection_draw,
    derive_eligible_population_from_manifest,
)

__all__ = [
    "JudgmentValue",
    "EvaluationCapability",
    "EvaluationFailureCategory",
    "EvaluationPartition",
    "HistoricalEvaluationCase",
    "HistoricalCaseRunResult",
    "HistoricalCaseReferenceJudgment",
    "HistoricalCaseOutcomeNote",
    "CapabilityJudgment",
    "CaseFailureRecord",
    "run_historical_case",
    "EvaluationMetrics",
    "compute_evaluation_metrics",
    "BenchmarkAComparison",
    "ChangeCandidateEnrichment",
    "CaseResearchOutputs",
    "benchmark_a_promoted_candidate_ids",
    "compare_benchmark_a_to_full_engine",
    "compare_benchmark_a_across_cases",
    "change_candidate_enrichment",
    "case_research_outputs",
    "ManifestPopulationMember",
    "ValidationSelectionSample",
    "ValidationSelectionDraw",
    "derive_eligible_population_from_manifest",
    "construct_validation_selection_draw",
]
