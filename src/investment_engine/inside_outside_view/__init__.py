"""Phase 6, second slice: the §29 inside-view/outside-view comparison, per
docs/ENGINE_SPEC.md §29 (inside view vs outside view), §33.7 (Inside/
Outside View Comparator), and §81.18 (comparison integrity).

Deliberately a NEW top-level package rather than living inside
`investment_engine.reference_class` or `investment_engine.research`: it
is the one place in the codebase that is SUPPOSED to depend on both —
`investment_engine.reference_class` explicitly does not import
`investment_engine.research` at all (§11 of its own checkpoint), and this
package must not compromise that decoupling for either Phase-5-only or
Phase-6-only consumers. `comparison.py` is the typed output contract;
`comparator.py` is the role that produces it.

Structural boundary, matching §29/§33.7/§81.18 exactly:

    OUTSIDE VIEW STATUS = INSUFFICIENT_REFERENCE_CLASS
        -> DETERMINISTIC PASS-THROUGH (no model call; comparator.py's
           `.compare()` never even builds an `InsideOutsideComparisonInputs`
           or invokes the semantic function on this path)

    OUTSIDE VIEW STATUS = SELECTED
        -> resolve the exact `ReferenceClassSpecification` via the
           result's own `reference_class_query_id` (never a parameter a
           caller or model can substitute)
        -> LLM SEMANTIC COMPARISON (opaque, untrusted)
        -> STRICT DETERMINISTIC VALIDATION (grounding, denylist,
           comparison_state/disagreement-count coherence)
        -> TYPED `InsideOutsideComparison`

Both source records (`ResearchSynthesis`, `ReferenceClassSelectionResult`)
remain immutable and independently visible — this package never mutates
either, and `InsideOutsideComparison` never copies, recomputes, or
restates their underlying reasoning, findings, disagreements, statistics,
or exclusion reasons; it only cites them by id.

Out of scope, per the kickoff and §29/§81.18 themselves: §35.3
Validated-Asymmetry classification, §36 scenarios/scenario probabilities,
§30 expected value, position sizing, and any trading decision. No schema
in this package has a field for any of them.
"""

from investment_engine.inside_outside_view.comparator import (
    ComparisonRejectionReason,
    InsideOutsideComparisonInputs,
    InsideOutsideComparisonResult,
    InsideOutsideComparisonSemanticFn,
    InsideOutsideViewComparator,
    RejectedItem,
)
from investment_engine.inside_outside_view.comparison import (
    ComparisonDisagreement,
    ComparisonState,
    InMemoryInsideOutsideComparisonRepository,
    InsideOutsideComparison,
    InsideOutsideComparisonRepository,
    OutsideStatistic,
)
from investment_engine.inside_outside_view.errors import InsideOutsideComparisonError, InsideOutsideComparisonValidationError

__all__ = [
    "ComparisonState",
    "OutsideStatistic",
    "ComparisonDisagreement",
    "InsideOutsideComparison",
    "InsideOutsideComparisonRepository",
    "InMemoryInsideOutsideComparisonRepository",
    "InsideOutsideComparisonError",
    "InsideOutsideComparisonValidationError",
    "InsideOutsideComparisonSemanticFn",
    "InsideOutsideComparisonInputs",
    "ComparisonRejectionReason",
    "RejectedItem",
    "InsideOutsideComparisonResult",
    "InsideOutsideViewComparator",
]
