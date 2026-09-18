"""Phase 4: deterministic Reverse Expectations, per docs/ENGINE_SPEC.md §§24-25.

Built on top of the frozen Phase 1 (metrics) and Phase 3 (prices)
foundations — reused directly, never modified. Entirely decoupled from
`investment_engine.change_discovery` (Phase 2), matching the established
cross-phase decoupling convention.
"""

from investment_engine.expectations.enums import GapStatus, TargetVariable
from investment_engine.expectations.errors import ReverseDCFConfigurationError
from investment_engine.expectations.expectations_gap import (
    ExpectationsGap,
    ExpectationsGapRepository,
    InMemoryExpectationsGapRepository,
    SensitivityPoint,
    SolverDiagnostics,
)
from investment_engine.expectations.identifiability import (
    IdentifiabilityAssessment,
    IdentifiabilityStatus,
    ModelApplicabilityStatus,
    assess_identifiability,
)
from investment_engine.expectations.reverse_dcf import (
    MODEL_NAME,
    ReverseDCFAssumptions,
    ReverseDCFEngine,
)

__all__ = [
    "GapStatus",
    "TargetVariable",
    "ReverseDCFConfigurationError",
    "ExpectationsGap",
    "ExpectationsGapRepository",
    "InMemoryExpectationsGapRepository",
    "SensitivityPoint",
    "SolverDiagnostics",
    "IdentifiabilityAssessment",
    "IdentifiabilityStatus",
    "ModelApplicabilityStatus",
    "assess_identifiability",
    "MODEL_NAME",
    "ReverseDCFAssumptions",
    "ReverseDCFEngine",
]
