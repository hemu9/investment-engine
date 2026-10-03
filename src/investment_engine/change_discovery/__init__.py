"""Phase 2: deterministic Change Discovery, per docs/ENGINE_SPEC.md §§18-23, 63.

Built entirely on top of the frozen Phase 1 point-in-time foundation
(`investment_engine.point_in_time`) — this package adds no new temporal
resolution mechanism of its own; it reuses `research_as_of` /
`operational_replay_as_of` / `AmbiguousRevisionError` as-is.
"""

from investment_engine.change_discovery.change_candidate import (
    ChangeCandidate,
    ChangeCandidateRepository,
    ExcludedPriorPeriod,
    InMemoryChangeCandidateRepository,
)
from investment_engine.change_discovery.comparison_semantics import (
    ComparisonSemanticsLookup,
    ObservationComparisonSemantics,
    PeriodScope,
    ValueKind,
    comparison_semantics_compatibility,
    definition_governed_only,
)
from investment_engine.change_discovery.discovery_engine import ChangeDiscoveryEngine
from investment_engine.change_discovery.errors import MaterialityRuleContractError
from investment_engine.change_discovery.enums import (
    CandidateStatus,
    ChangeFamily,
    ComparabilityStatus,
    Direction,
    EvidenceQuality,
    MaterialityStatus,
    NoveltyStatus,
    PersistenceHypothesis,
    RepricingStatus,
)
from investment_engine.change_discovery.materiality import (
    SOURCE_TYPE_EVIDENCE_TIER,
    MaterialityInputs,
    MaterialityRuleFn,
    evidence_quality_for_source_type,
    weakest_evidence_quality,
)
from investment_engine.change_discovery.rejection_memory import (
    InMemoryRejectionMemoryRepository,
    RejectionMemoryRepository,
    RejectionRecord,
)

__all__ = [
    "ChangeCandidate",
    "ChangeCandidateRepository",
    "ExcludedPriorPeriod",
    "InMemoryChangeCandidateRepository",
    "ChangeDiscoveryEngine",
    "ComparisonSemanticsLookup",
    "ObservationComparisonSemantics",
    "PeriodScope",
    "ValueKind",
    "comparison_semantics_compatibility",
    "definition_governed_only",
    "MaterialityRuleContractError",
    "CandidateStatus",
    "ChangeFamily",
    "ComparabilityStatus",
    "Direction",
    "EvidenceQuality",
    "MaterialityStatus",
    "NoveltyStatus",
    "PersistenceHypothesis",
    "RepricingStatus",
    "SOURCE_TYPE_EVIDENCE_TIER",
    "MaterialityInputs",
    "MaterialityRuleFn",
    "evidence_quality_for_source_type",
    "weakest_evidence_quality",
    "InMemoryRejectionMemoryRepository",
    "RejectionMemoryRepository",
    "RejectionRecord",
]
