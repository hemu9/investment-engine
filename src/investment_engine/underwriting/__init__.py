"""Phase 8 (Underwriting/Forecasts), underwriting half, per
docs/ENGINE_SPEC.md §36, §81.9, §81.13, and the approved Phase 8 design
note (`docs/PHASE_8_UNDERWRITING_FORECASTS_DESIGN.md`).

This slice implements only the methodology-unblocked deterministic
core:

    ScenarioSet / ScenarioBranch          (scenarios.py)
    ScenarioCompletenessAssessment        (completeness.py)
    PayoffAssessment                      (payoff.py)              -- per
        docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md §5

Explicitly NOT implemented here (see the Phase 8 checkpoint report for
the full reasoning): `ValidatedAsymmetryAssessment` or any
classification behavior (§35.3) -- the decision procedure mapping
survival/validation/mispricing/payoff/confirmability states onto one
of the five output classes does not exist anywhere in the canonical
spec and requires a Method Change RFC (§77) before it can be
implemented. Also not built: the `Thesis` aggregate object (§39, out
of scope per the approved boundary decision -- Phase 9 work), the
Scenario Builder's LLM-facing function (schema/storage only this
slice), and any canonical valuation methodology beyond a caller-
asserted `valuation_method`/`valuation_range` per branch.
"""

from investment_engine.underwriting.completeness import (
    InMemoryScenarioCompletenessAssessmentRepository,
    OmittedRiskResolutionStatus,
    OmittedRiskReview,
    ScenarioCompletenessAssessment,
    ScenarioCompletenessAssessmentRepository,
    has_unresolved_applicable_omitted_risk,
)
from investment_engine.underwriting.payoff import (
    BranchValuationCitation,
    InMemoryPayoffAssessmentRepository,
    PayoffAssessment,
    PayoffAssessmentRepository,
    PayoffState,
)
from investment_engine.underwriting.scenarios import (
    InMemoryScenarioSetRepository,
    ScenarioBranch,
    ScenarioLabel,
    ScenarioSet,
    ScenarioSetRepository,
)

__all__ = [
    "ScenarioLabel",
    "ScenarioBranch",
    "ScenarioSet",
    "ScenarioSetRepository",
    "InMemoryScenarioSetRepository",
    "OmittedRiskResolutionStatus",
    "OmittedRiskReview",
    "ScenarioCompletenessAssessment",
    "ScenarioCompletenessAssessmentRepository",
    "InMemoryScenarioCompletenessAssessmentRepository",
    "has_unresolved_applicable_omitted_risk",
    "PayoffState",
    "BranchValuationCitation",
    "PayoffAssessment",
    "PayoffAssessmentRepository",
    "InMemoryPayoffAssessmentRepository",
]
