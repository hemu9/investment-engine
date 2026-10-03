"""Historical evaluation / replay harness for `DailyAttentionBrief` and
its upstream pipeline -- an evaluation subsystem, never investment
methodology. See `historical_case.py`'s own module docstring for the
full architecture, PIT-leakage discipline, and precedent audit."""

from investment_engine.evaluation.historical_case import (
    CapabilityJudgment,
    CaseEvidenceProvenance,
    CaseFailureRecord,
    EvaluationCapability,
    EvaluationFailureCategory,
    EvaluationPartition,
    HistoricalCaseOutcomeNote,
    HistoricalCaseReferenceJudgment,
    HistoricalCaseRunResult,
    HistoricalEvaluationCase,
    JudgmentValue,
    ThesisProvenance,
)
from investment_engine.evaluation.materiality_provenance import IdentifiedMaterialityRule, MaterialityRuleDescriptor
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
from investment_engine.evaluation.benchmark_b import (
    BenchmarkBComparison,
    BenchmarkBRepricing,
    RepricingAnchorStatus,
    compute_benchmark_b_repricings,
    compute_benchmark_b_repricings_across_cases,
)
from investment_engine.evaluation.bridge_security_mapping import (
    BridgeCandidateSecurityMapping,
    DisclosureRole,
    EvidenceRealismStatus,
    RealEvidenceSource,
    construct_bridge_candidate_security_mapping,
)
from investment_engine.evaluation.validation_selection import (
    ManifestPopulationMember,
    ValidationSelectionDraw,
    ValidationSelectionSample,
    construct_validation_selection_draw,
    derive_eligible_population_from_manifest,
    hash_manifest_file,
)
from investment_engine.evaluation.corpus_v2_preregistration import (
    CORPUS_V1_EXPOSED_COMPANY_IDS,
    DJIA_30_AS_OF_2023_12_31,
    CorpusV2Preregistration,
    CorpusV2SelectionDraw,
    construct_corpus_v2_selection_draw,
    eligible_djia30_company_ids,
)

__all__ = [
    "JudgmentValue",
    "EvaluationCapability",
    "EvaluationFailureCategory",
    "EvaluationPartition",
    "CaseEvidenceProvenance",
    "ThesisProvenance",
    "HistoricalEvaluationCase",
    "HistoricalCaseRunResult",
    "HistoricalCaseReferenceJudgment",
    "HistoricalCaseOutcomeNote",
    "CapabilityJudgment",
    "CaseFailureRecord",
    "run_historical_case",
    "MaterialityRuleDescriptor",
    "IdentifiedMaterialityRule",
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
    "BenchmarkBComparison",
    "BenchmarkBRepricing",
    "RepricingAnchorStatus",
    "compute_benchmark_b_repricings",
    "compute_benchmark_b_repricings_across_cases",
    "BridgeCandidateSecurityMapping",
    "DisclosureRole",
    "EvidenceRealismStatus",
    "RealEvidenceSource",
    "construct_bridge_candidate_security_mapping",
    "ManifestPopulationMember",
    "ValidationSelectionSample",
    "ValidationSelectionDraw",
    "derive_eligible_population_from_manifest",
    "construct_validation_selection_draw",
    "hash_manifest_file",
    "DJIA_30_AS_OF_2023_12_31",
    "CORPUS_V1_EXPOSED_COMPANY_IDS",
    "eligible_djia30_company_ids",
    "CorpusV2Preregistration",
    "CorpusV2SelectionDraw",
    "construct_corpus_v2_selection_draw",
]
