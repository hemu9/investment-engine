"""Phase 6: Reference-class preregistration and selection integrity, per
docs/ENGINE_SPEC.md §28 (outside-view/base-rate engine), §29 (inside vs
outside view), §81.8 (reference-class selection integrity), and §81.17's
required adversarial test family "reference-class conclusion changed by
reasonable alternatives."

This first Phase 6 slice builds only the trustworthy reference-class
selection contract: a preregistered `ReferenceClassSpecification`
(specification.py), point-in-time-separated `HistoricalCase`/`CaseOutcome`
facts (cases.py), and a fully deterministic `ReferenceClassSelector`
producing an auditable `ReferenceClassSelectionResult` (selection.py).

Intentionally NOT built here: §36/Phase 8 scenarios, §35.3 Validated-
Asymmetry classification, and the explicit §29 inside-view/outside-view
semantic comparison (AGREEMENT/DISAGREEMENT/INSUFFICIENT_REFERENCE_CLASS)
— per the kickoff's explicit permission to stop this slice at "preregistered
reference-class specification + auditable deterministic reference-class
result + alternative-class sensitivity" and build the inside/outside
comparison in the next coherent slice.

Entirely decoupled from `investment_engine.research` (Phase 5):
`ReferenceClassSpecification.context_research_synthesis_id` is a bare,
opaque string reference for audit linkage only — this package does not
import Phase 5 at all, matching every prior phase's decoupled-identity
convention, and never derives a matching feature/criterion from a
`ResearchSynthesis` automatically.
"""

from investment_engine.reference_class.cases import (
    CaseOutcome,
    CaseOutcomeRepository,
    HistoricalCase,
    HistoricalCaseRepository,
    InMemoryCaseOutcomeRepository,
    InMemoryHistoricalCaseRepository,
)
from investment_engine.reference_class.selection import (
    CandidateClassResult,
    ExclusionReason,
    InMemoryReferenceClassSelectionResultRepository,
    ReferenceClassSelectionResult,
    ReferenceClassSelectionResultRepository,
    ReferenceClassSelector,
    SelectionStatus,
)
from investment_engine.reference_class.specification import (
    InMemoryReferenceClassSpecificationRepository,
    MatchingCriterion,
    MatchOperator,
    ReferenceClassCandidateDefinition,
    ReferenceClassSpecification,
    ReferenceClassSpecificationRepository,
)

__all__ = [
    "HistoricalCase",
    "HistoricalCaseRepository",
    "InMemoryHistoricalCaseRepository",
    "CaseOutcome",
    "CaseOutcomeRepository",
    "InMemoryCaseOutcomeRepository",
    "MatchOperator",
    "MatchingCriterion",
    "ReferenceClassCandidateDefinition",
    "ReferenceClassSpecification",
    "ReferenceClassSpecificationRepository",
    "InMemoryReferenceClassSpecificationRepository",
    "ExclusionReason",
    "SelectionStatus",
    "CandidateClassResult",
    "ReferenceClassSelectionResult",
    "ReferenceClassSelectionResultRepository",
    "InMemoryReferenceClassSelectionResultRepository",
    "ReferenceClassSelector",
]
