"""Phase 0.5: external-component evaluation framework.

See docs/open_source_policy.md for the policy this package implements, and
docs/IMPLEMENTATION_PLAN.md for what Phase 0.5 does and does not include.
No real external library, data provider, or investment methodology is
implemented in this package.
"""

from investment_engine.external_components.acceptance import (
    AcceptanceDimension,
    AcceptanceResult,
    AcceptanceSuite,
    Criterion,
    CriteriaSet,
    DimensionResult,
    EvaluationOutcome,
    EvaluatorFn,
    get_evaluator,
    register_evaluator,
)
from investment_engine.external_components.contracts import (
    RESERVED_METHODOLOGY_KEYS,
    ComponentRequest,
    ComponentResponse,
    ContractPayload,
    ContractSchema,
    ExternalComponentAdapter,
    ResponseStatus,
    assert_no_methodology_leakage,
    invoke_via_contract,
)
from investment_engine.external_components.errors import (
    ContractViolationError,
    CriteriaFrozenError,
    CriteriaNotFrozenError,
    EvaluatorAlreadyRegisteredError,
    EvaluatorNotFoundError,
    ExternalComponentError,
    InvalidReportError,
    MethodologyLeakageError,
)
from investment_engine.external_components.report import (
    ComponentDecision,
    ComponentEvaluationReport,
    RiskLevel,
    build_report,
)
from investment_engine.external_components.shadow import (
    ComparisonRecord,
    ShadowComparator,
    ShadowComparisonResult,
)

__all__ = [
    "AcceptanceDimension",
    "AcceptanceResult",
    "AcceptanceSuite",
    "Criterion",
    "CriteriaSet",
    "DimensionResult",
    "EvaluationOutcome",
    "EvaluatorFn",
    "get_evaluator",
    "register_evaluator",
    "RESERVED_METHODOLOGY_KEYS",
    "ComponentRequest",
    "ComponentResponse",
    "ContractPayload",
    "ContractSchema",
    "ExternalComponentAdapter",
    "ResponseStatus",
    "assert_no_methodology_leakage",
    "invoke_via_contract",
    "ContractViolationError",
    "CriteriaFrozenError",
    "CriteriaNotFrozenError",
    "EvaluatorAlreadyRegisteredError",
    "EvaluatorNotFoundError",
    "ExternalComponentError",
    "InvalidReportError",
    "MethodologyLeakageError",
    "ComponentDecision",
    "ComponentEvaluationReport",
    "RiskLevel",
    "build_report",
    "ComparisonRecord",
    "ShadowComparator",
    "ShadowComparisonResult",
]
