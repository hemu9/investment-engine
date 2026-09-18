"""Phase 1: point-in-time data foundation.

Provides stable identity, dated universe snapshots, raw source-document
storage with evidence anchors, the RESEARCH_AS_OF / OPERATIONAL_REPLAY_AS_OF
temporal query modes, metric definitions/observations, and the data-health
framework. No Change Discovery, materiality, repricing, valuation, causal
analysis, research agents, scenario generation, portfolio decisions, or
regime/crash methodology is implemented here — see docs/IMPLEMENTATION_PLAN.md.
"""

from investment_engine.point_in_time.data_health import (
    DataHealthCondition,
    DataHealthFinding,
    DataHealthInvalidError,
    DataHealthRun,
    DataHealthRunRepository,
    DataHealthStatus,
    InMemoryDataHealthRunRepository,
)
from investment_engine.point_in_time.documents import (
    InMemorySourceChunkRepository,
    InMemorySourceDocumentRepository,
    RawDocumentContent,
    SourceChunk,
    SourceChunkRepository,
    SourceDocument,
    SourceDocumentRepository,
)
from investment_engine.point_in_time.errors import (
    AmbiguousRevisionError,
    EvidenceLineageCycleError,
    PointInTimeError,
    ProvenanceError,
    TemporalIntegrityError,
)
from investment_engine.point_in_time.evidence_lineage import (
    ClaimDirectness,
    EvidenceLineageRecord,
    EvidenceLineageRepository,
    IndependenceAssessment,
    InMemoryEvidenceLineageRepository,
    assess_independence,
    resolve_independence_group,
)
from investment_engine.point_in_time.identity import (
    Company,
    CompanyRepository,
    CorporateAction,
    CorporateActionRepository,
    CorporateActionType,
    InMemoryCompanyRepository,
    InMemoryCorporateActionRepository,
    InMemorySecurityRepository,
    Security,
    SecurityRepository,
)
from investment_engine.point_in_time.metrics import (
    DerivationInfo,
    InMemoryMetricDefinitionRepository,
    InMemoryMetricObservationRepository,
    MetricDefinition,
    MetricDefinitionRepository,
    MetricObservation,
    MetricObservationRepository,
    MetricValueCategory,
)
from investment_engine.point_in_time.storage_jsonl import JsonlSourceDocumentRepository
from investment_engine.point_in_time.temporal import (
    AppendOnlyStore,
    AsOfMode,
    TemporalRecord,
    require_dependent_not_before_dependency,
    require_timezone_aware,
    resolve_current_per_key,
    resolve_current_state_per_key,
    timestamp_for_mode,
    validate_temporal_fields,
)
from investment_engine.point_in_time.universe import (
    InMemoryUniverseSnapshotRepository,
    UniverseSnapshot,
    UniverseSnapshotRepository,
)

__all__ = [
    "AppendOnlyStore",
    "AsOfMode",
    "TemporalRecord",
    "resolve_current_per_key",
    "resolve_current_state_per_key",
    "timestamp_for_mode",
    "validate_temporal_fields",
    "require_timezone_aware",
    "require_dependent_not_before_dependency",
    "PointInTimeError",
    "ProvenanceError",
    "TemporalIntegrityError",
    "AmbiguousRevisionError",
    "EvidenceLineageCycleError",
    "ClaimDirectness",
    "EvidenceLineageRecord",
    "EvidenceLineageRepository",
    "InMemoryEvidenceLineageRepository",
    "IndependenceAssessment",
    "resolve_independence_group",
    "assess_independence",
    "Company",
    "CompanyRepository",
    "InMemoryCompanyRepository",
    "Security",
    "SecurityRepository",
    "InMemorySecurityRepository",
    "CorporateAction",
    "CorporateActionType",
    "CorporateActionRepository",
    "InMemoryCorporateActionRepository",
    "UniverseSnapshot",
    "UniverseSnapshotRepository",
    "InMemoryUniverseSnapshotRepository",
    "RawDocumentContent",
    "SourceDocument",
    "SourceDocumentRepository",
    "InMemorySourceDocumentRepository",
    "JsonlSourceDocumentRepository",
    "SourceChunk",
    "SourceChunkRepository",
    "InMemorySourceChunkRepository",
    "MetricDefinition",
    "MetricDefinitionRepository",
    "InMemoryMetricDefinitionRepository",
    "MetricObservation",
    "MetricObservationRepository",
    "InMemoryMetricObservationRepository",
    "MetricValueCategory",
    "DerivationInfo",
    "DataHealthStatus",
    "DataHealthCondition",
    "DataHealthFinding",
    "DataHealthRun",
    "DataHealthInvalidError",
    "DataHealthRunRepository",
    "InMemoryDataHealthRunRepository",
]
