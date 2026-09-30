"""Production orchestration layer: composes already-existing,
already-tested investment-engine subsystems into one daily run entry
point (`daily_engine.run_daily_engine`), fed by the daily input
acquisition layer immediately upstream of it
(`daily_input_acquisition.assemble_daily_engine_inputs`). See each
module's own docstring for its full pipeline inventory, scope decisions,
and non-goals.
"""

from investment_engine.orchestration.daily_engine import (
    ChangeDiscoveryOutcome,
    ChangeDiscoveryRequest,
    DailyEngineRepositories,
    DailyEngineRunResult,
    ExpectedEventResolutionOutcomeRecord,
    ExpectedEventResolutionRequest,
    FailureCategory,
    RequestOutcomeStatus,
    ResearchClaimIngestionOutcome,
    StageExecutionRecord,
    StageName,
    StageStatus,
    run_daily_engine,
)
from investment_engine.orchestration.daily_input_acquisition import (
    CandidateExpectedEventEvidence,
    DailyEngineInputBundle,
    LiveXbrlFetcher,
    StructuredMetricAcquisitionOutcome,
    UnstructuredEvidenceOutcome,
    UnstructuredEvidenceOutcomeStatus,
    XbrlFetcher,
    acquire_document_derived_change_evidence,
    acquire_structured_metrics,
    acquire_unstructured_evidence,
    assemble_daily_engine_inputs,
    assemble_universe,
    change_discovery_requests_from_new_observations,
    surface_candidate_expected_event_evidence,
)

__all__ = [
    "ChangeDiscoveryOutcome",
    "ChangeDiscoveryRequest",
    "DailyEngineRepositories",
    "DailyEngineRunResult",
    "ExpectedEventResolutionOutcomeRecord",
    "ExpectedEventResolutionRequest",
    "FailureCategory",
    "RequestOutcomeStatus",
    "ResearchClaimIngestionOutcome",
    "StageExecutionRecord",
    "StageName",
    "StageStatus",
    "run_daily_engine",
    "XbrlFetcher",
    "LiveXbrlFetcher",
    "assemble_universe",
    "StructuredMetricAcquisitionOutcome",
    "acquire_structured_metrics",
    "change_discovery_requests_from_new_observations",
    "UnstructuredEvidenceOutcomeStatus",
    "UnstructuredEvidenceOutcome",
    "acquire_unstructured_evidence",
    "acquire_document_derived_change_evidence",
    "CandidateExpectedEventEvidence",
    "surface_candidate_expected_event_evidence",
    "DailyEngineInputBundle",
    "assemble_daily_engine_inputs",
]
