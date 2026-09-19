"""Phase 5: Structured Research, per docs/ENGINE_SPEC.md §§16, 26-27, 33,
34, 35, 81.5, 81.10.

This pass builds only the shared structured-research contract
(`ResearchClaim`) and the first of seven Phase 5 roles, the Evidence
Extractor. The remaining six roles (Causal Analyst, Expectations Analyst,
External Validation Analyst, Survival / Reality Assessor, Adversarial
Analyst, Research Synthesizer) are intentionally not built here — see
docs/PHASE_5_EVIDENCE_EXTRACTOR_CHECKPOINT.md.

Built on the frozen Phase 1 point-in-time foundation
(`investment_engine.point_in_time`, including the corrected evidence-
lineage module) — reused directly, never modified. Entirely decoupled
from `investment_engine.change_discovery`/`repricing`/`expectations`:
none of those modules are imported here, and `change_candidate_id` is an
opaque, caller-supplied correlation string, matching every prior phase's
decoupled-identity convention.
"""

from investment_engine.research.causal import (
    CausalAnalysis,
    CausalAnalysisRepository,
    CausalEdge,
    InMemoryCausalAnalysisRepository,
    ObservedChange,
    ObservedChangeProvenance,
    PossibleCause,
    RepricingEvidenceRef,
    RepricingEvidenceRole,
    event_association_mismatch_reason,
)
from investment_engine.research.causal_analyst import (
    CausalAnalysisInputs,
    CausalAnalysisResult,
    CausalAnalyst,
    CausalRejectionReason,
    CausalSemanticFn,
)
from investment_engine.research.causal_analyst import RejectedItem as CausalRejectedItem
from investment_engine.research.claims import (
    EvidenceReference,
    InMemoryResearchClaimRepository,
    ResearchClaim,
    ResearchClaimRepository,
)
from investment_engine.research.errors import (
    AdversarialAnalysisValidationError,
    CausalAnalysisValidationError,
    ExpectationsInterpretationValidationError,
    ResearchError,
    ResearchExtractionValidationError,
    ResearchSynthesisValidationError,
    SurvivalAssessmentValidationError,
    ValidationAssessmentValidationError,
)
from investment_engine.research.evidence_extractor import (
    EvidenceExtractor,
    ExtractionResult,
    ExtractionRejectionReason,
    RawExtractionFn,
    RejectedExtractionItem,
)
from investment_engine.research.expectations import (
    ExpectationsInterpretation,
    ExpectationsInterpretationRepository,
    InMemoryExpectationsInterpretationRepository,
)
from investment_engine.research.expectations_analyst import (
    ExpectationsAnalysisInputs,
    ExpectationsAnalyst,
    ExpectationsInterpretationResult,
    ExpectationsRejectionReason,
    ExpectationsSemanticFn,
    RejectedReference,
)
from investment_engine.research.validation import (
    AssessmentLevel,
    ExternalValidationAssessment,
    ExternalValidationAssessmentRepository,
    InMemoryExternalValidationAssessmentRepository,
    InMemoryValidatorRelationshipRepository,
    RelationshipCurrentStatus,
    ValidatorIdentityStatus,
    ValidatorIndependenceAssessment,
    ValidatorRelationship,
    ValidatorRelationshipRepository,
    assess_source_independence,
    assess_validator_independence,
    resolve_validator_independence_group,
)
from investment_engine.research.validation_analyst import (
    ExternalValidationAnalyst,
    RejectedRelationship,
    ValidationAnalysisInputs,
    ValidationAssessmentResult,
    ValidationRejectionReason,
    ValidationSemanticFn,
)
from investment_engine.research.survival import (
    ConcernLevel,
    DebtMaturity,
    DimensionAssessment,
    InMemorySurvivalAssessmentRepository,
    RunwayVsCatalystStatus,
    SurvivalAssessment,
    SurvivalAssessmentRepository,
    SurvivalDimension,
    SurvivalFinancialFacts,
    SurvivalStatus,
    compute_cash_runway_months,
    compute_near_term_debt_maturities,
    compute_runway_vs_catalyst,
    is_self_funding,
)
from investment_engine.research.survival_analyst import (
    RejectedReference as SurvivalRejectedReference,
    SurvivalAnalysisInputs,
    SurvivalAssessmentResult,
    SurvivalRealityAssessor,
    SurvivalRejectionReason,
    SurvivalSemanticFn,
)
from investment_engine.research.adversarial import (
    AdversarialAssessment,
    AdversarialAssessmentRepository,
    AdversarialChallenge,
    AdversarialChallengeRepository,
    ChallengeEvidenceStatus,
    ChallengeType,
    InMemoryAdversarialAssessmentRepository,
    InMemoryAdversarialChallengeRepository,
    context_association_mismatch_reason,
)
from investment_engine.research.adversarial_analyst import (
    AdversarialAnalysisInputs,
    AdversarialAnalysisResult,
    AdversarialAnalyst,
    AdversarialRejectionReason,
    AdversarialSemanticFn,
)
from investment_engine.research.adversarial_analyst import RejectedItem as AdversarialRejectedItem
from investment_engine.research.synthesis import (
    ComponentStatus,
    InMemoryResearchSynthesisRepository,
    ResearchSynthesis,
    ResearchSynthesisRepository,
    SynthesisDisagreement,
    SynthesisFinding,
)
from investment_engine.research.research_synthesizer import (
    ResearchSynthesisInputs,
    ResearchSynthesisResult,
    ResearchSynthesisSemanticFn,
    ResearchSynthesizer,
    SynthesisRejectionReason,
)
from investment_engine.research.research_synthesizer import RejectedItem as SynthesisRejectedItem

__all__ = [
    "EvidenceReference",
    "ResearchClaim",
    "ResearchClaimRepository",
    "InMemoryResearchClaimRepository",
    "ResearchError",
    "ResearchExtractionValidationError",
    "EvidenceExtractor",
    "ExtractionResult",
    "ExtractionRejectionReason",
    "RejectedExtractionItem",
    "RawExtractionFn",
    "CausalAnalysisValidationError",
    "CausalEdge",
    "PossibleCause",
    "CausalAnalysis",
    "CausalAnalysisRepository",
    "InMemoryCausalAnalysisRepository",
    "RepricingEvidenceRef",
    "RepricingEvidenceRole",
    "ObservedChange",
    "ObservedChangeProvenance",
    "event_association_mismatch_reason",
    "CausalAnalyst",
    "CausalAnalysisInputs",
    "CausalAnalysisResult",
    "CausalRejectionReason",
    "CausalRejectedItem",
    "CausalSemanticFn",
    "ExpectationsInterpretationValidationError",
    "ExpectationsInterpretation",
    "ExpectationsInterpretationRepository",
    "InMemoryExpectationsInterpretationRepository",
    "ExpectationsAnalyst",
    "ExpectationsAnalysisInputs",
    "ExpectationsInterpretationResult",
    "ExpectationsRejectionReason",
    "ExpectationsSemanticFn",
    "RejectedReference",
    "ValidationAssessmentValidationError",
    "AssessmentLevel",
    "RelationshipCurrentStatus",
    "ValidatorIdentityStatus",
    "ValidatorRelationship",
    "ValidatorRelationshipRepository",
    "InMemoryValidatorRelationshipRepository",
    "ValidatorIndependenceAssessment",
    "assess_validator_independence",
    "resolve_validator_independence_group",
    "assess_source_independence",
    "ExternalValidationAnalyst",
    "ValidationAnalysisInputs",
    "ValidationAssessmentResult",
    "ValidationRejectionReason",
    "ValidationSemanticFn",
    "RejectedRelationship",
    "ExternalValidationAssessment",
    "ExternalValidationAssessmentRepository",
    "InMemoryExternalValidationAssessmentRepository",
    "SurvivalAssessmentValidationError",
    "ConcernLevel",
    "DebtMaturity",
    "DimensionAssessment",
    "SurvivalStatus",
    "SurvivalDimension",
    "RunwayVsCatalystStatus",
    "SurvivalFinancialFacts",
    "SurvivalAssessment",
    "SurvivalAssessmentRepository",
    "InMemorySurvivalAssessmentRepository",
    "compute_cash_runway_months",
    "is_self_funding",
    "compute_near_term_debt_maturities",
    "compute_runway_vs_catalyst",
    "SurvivalRealityAssessor",
    "SurvivalAnalysisInputs",
    "SurvivalAssessmentResult",
    "SurvivalRejectionReason",
    "SurvivalSemanticFn",
    "SurvivalRejectedReference",
    "AdversarialAnalysisValidationError",
    "AdversarialChallenge",
    "AdversarialChallengeRepository",
    "InMemoryAdversarialChallengeRepository",
    "ChallengeType",
    "ChallengeEvidenceStatus",
    "context_association_mismatch_reason",
    "AdversarialAnalyst",
    "AdversarialAnalysisInputs",
    "AdversarialAnalysisResult",
    "AdversarialRejectionReason",
    "AdversarialSemanticFn",
    "AdversarialRejectedItem",
    "AdversarialAssessment",
    "AdversarialAssessmentRepository",
    "InMemoryAdversarialAssessmentRepository",
    "ResearchSynthesisValidationError",
    "ComponentStatus",
    "SynthesisFinding",
    "SynthesisDisagreement",
    "ResearchSynthesis",
    "ResearchSynthesisRepository",
    "InMemoryResearchSynthesisRepository",
    "ResearchSynthesizer",
    "ResearchSynthesisInputs",
    "ResearchSynthesisResult",
    "ResearchSynthesisSemanticFn",
    "SynthesisRejectionReason",
    "SynthesisRejectedItem",
]
