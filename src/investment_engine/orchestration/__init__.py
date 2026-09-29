"""Production orchestration layer: composes already-existing,
already-tested investment-engine subsystems into one daily run entry
point (`daily_engine.run_daily_engine`). See that module's own docstring
for the full pipeline inventory, scope decisions, and non-goals.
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
]
