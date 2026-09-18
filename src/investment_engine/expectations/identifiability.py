"""Identifiability and valuation-model applicability, per
docs/ENGINE_SPEC.md §81.6/§81.16 (V2.2, approved as `methodology_v2.2`).

The reverse-DCF engine (reverse_dcf.py) always solves for exactly ONE of
{revenue_growth, fcf_margin, terminal_growth} while holding the other two
FIXED at caller-supplied assumptions (a deliberate round-1 scoping
decision — see PHASE_4_CHECKPOINT.md §1.1: a free joint solve over all
three is an ill-posed inverse problem, explicitly out of scope). That
means a `SOLVED` scalar is always a CONDITIONAL numerical solution, never
an unconditional, uniquely identified market expectation — this module
exists so that fact is represented explicitly on every `ExpectationsGap`,
instead of the Phase 5 Expectations Analyst having to infer it from an
ordinary-looking `SOLVED` status.

Deliberately NOT built here: a multidimensional/joint optimizer, an
automatic rule for which companies a DCF is "appropriate" for, or any
invented materiality threshold. Model applicability is, for this smallest
correct first implementation, a caller-supplied assertion (with an
optional rationale) — never inferred from company characteristics this
module does not have access to and would otherwise have to guess at.
Whether a sensitivity result counts as "materially different" is likewise
governed by a caller-supplied threshold, never an invented default; if no
threshold is supplied, the engine simply does not attempt that
comparison rather than silently picking a number.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.expectations.enums import TargetVariable
from investment_engine.expectations.expectations_gap import SensitivityPoint

_FIXED_RATIONALE_TEMPLATE = (
    "{target} is solved via bisection against market_price, holding {fixed_a} and {fixed_b} "
    "fixed at caller-supplied assumptions (this model always fixes 2 of the 3 target variables "
    "to remain a well-posed one-equation solve; see docs/PHASE_4_CHECKPOINT.md §1.1). The "
    "result is a scalar CONDITIONAL on those two fixed values, not an unconditional, uniquely "
    "identified market expectation."
)


class ModelApplicabilityStatus(Enum):
    """Whether the two-stage flat-margin reverse DCF is an appropriate
    model for this company/security at all — a question this module
    never answers itself (see module docstring)."""

    APPLICABLE = "APPLICABLE"
    INAPPLICABLE = "INAPPLICABLE"
    NOT_ASSESSED = "NOT_ASSESSED"


class IdentifiabilityStatus(Enum):
    """Whether a SOLVED scalar may be treated as pinning down an economic
    market expectation, and how strongly.

    IDENTIFIED             Reserved for a future model that does not need
                            to externally fix other economically material
                            variables to solve. The current one-variable-
                            fixed-two reverse DCF can never reach this
                            status — it is included for the contract's
                            forward compatibility, not because this
                            engine can produce it (see PARTIALLY_IDENTIFIED
                            below, which is this engine's best case).
    PARTIALLY_IDENTIFIED   The engine's normal best case: a scalar was
                            solved, conditional on the two fixed
                            assumptions, and no materially different
                            alternative combination was found (either
                            because sensitivity wasn't run, or because it
                            was run and stayed within the caller's own
                            materiality threshold).
    UNDERIDENTIFIED         A materially different fixed-assumption
                            combination (per the caller's own sensitivity
                            perturbations and materiality threshold) also
                            explains the same market price — the scalar
                            does not meaningfully pin down the implied
                            expectation.
    MODEL_INAPPLICABLE      The caller has explicitly asserted the
                            underlying valuation model is not appropriate
                            for this company/security. Takes precedence
                            over everything else, including a technically
                            successful solve.
    """

    IDENTIFIED = "IDENTIFIED"
    PARTIALLY_IDENTIFIED = "PARTIALLY_IDENTIFIED"
    UNDERIDENTIFIED = "UNDERIDENTIFIED"
    MODEL_INAPPLICABLE = "MODEL_INAPPLICABLE"


@dataclass(frozen=True)
class IdentifiabilityAssessment:
    """Everything needed to know how much a SOLVED scalar actually means,
    without having to re-derive it from `assumptions`/`sensitivity_ranges`
    by hand."""

    status: IdentifiabilityStatus
    fixed_variables: tuple[TargetVariable, ...]
    rationale: str
    model_applicability: ModelApplicabilityStatus
    model_applicability_rationale: Optional[str]
    materiality_threshold: Optional[float]
    materially_different_alternatives: tuple[SensitivityPoint, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.status, IdentifiabilityStatus):
            raise ValueError(f"status must be an IdentifiabilityStatus member, got {self.status!r}")
        if not isinstance(self.model_applicability, ModelApplicabilityStatus):
            raise ValueError(
                f"model_applicability must be a ModelApplicabilityStatus member, got "
                f"{self.model_applicability!r}"
            )
        if self.status is IdentifiabilityStatus.MODEL_INAPPLICABLE:
            if self.model_applicability is not ModelApplicabilityStatus.INAPPLICABLE:
                raise ValueError(
                    "status may only be MODEL_INAPPLICABLE when model_applicability is INAPPLICABLE"
                )
        elif self.model_applicability is ModelApplicabilityStatus.INAPPLICABLE:
            raise ValueError("status must be MODEL_INAPPLICABLE when model_applicability is INAPPLICABLE")
        if self.status is IdentifiabilityStatus.UNDERIDENTIFIED and not self.materially_different_alternatives:
            raise ValueError(
                "status may only be UNDERIDENTIFIED when at least one materially different "
                "alternative was actually found"
            )
        if self.status is IdentifiabilityStatus.PARTIALLY_IDENTIFIED and self.materially_different_alternatives:
            raise ValueError(
                "status must be UNDERIDENTIFIED, not PARTIALLY_IDENTIFIED, when a materially "
                "different alternative was found"
            )
        object.__setattr__(self, "fixed_variables", tuple(self.fixed_variables))
        object.__setattr__(self, "materially_different_alternatives", tuple(self.materially_different_alternatives))


def assess_identifiability(
    *,
    target_variable: TargetVariable,
    solved: bool,
    solved_x: Optional[float],
    model_applicability_assessment: Optional[bool],
    model_applicability_rationale: Optional[str],
    materiality_threshold: Optional[float],
    sensitivity_ranges: tuple[SensitivityPoint, ...],
) -> Optional[IdentifiabilityAssessment]:
    """Returns `None` only when there is genuinely nothing to assess: no
    scalar was solved AND the model was not asserted inapplicable (there
    is no identifiability question to answer about a non-result, and no
    applicability problem was flagged either). Otherwise always returns a
    real assessment — including when the model is asserted inapplicable
    even though the underlying evaluation didn't solve for an unrelated
    reason (a caller should learn the model doesn't apply regardless of
    whether data happened to resolve)."""
    if model_applicability_assessment is False:
        model_applicability = ModelApplicabilityStatus.INAPPLICABLE
    elif model_applicability_assessment is True:
        model_applicability = ModelApplicabilityStatus.APPLICABLE
    else:
        model_applicability = ModelApplicabilityStatus.NOT_ASSESSED

    fixed_variables = tuple(v for v in TargetVariable if v is not target_variable)
    fixed_a, fixed_b = (v.value for v in fixed_variables)
    rationale = _FIXED_RATIONALE_TEMPLATE.format(target=target_variable.value, fixed_a=fixed_a, fixed_b=fixed_b)

    if model_applicability is ModelApplicabilityStatus.INAPPLICABLE:
        return IdentifiabilityAssessment(
            status=IdentifiabilityStatus.MODEL_INAPPLICABLE,
            fixed_variables=fixed_variables,
            rationale=rationale,
            model_applicability=model_applicability,
            model_applicability_rationale=model_applicability_rationale,
            materiality_threshold=materiality_threshold,
            materially_different_alternatives=(),
        )

    if not solved:
        return None

    alternatives: tuple[SensitivityPoint, ...] = ()
    if materiality_threshold is not None and solved_x is not None:
        alternatives = tuple(
            point
            for point in sensitivity_ranges
            if point.resulting_solved_value is not None
            and abs(point.resulting_solved_value - solved_x) > materiality_threshold
        )

    status = IdentifiabilityStatus.UNDERIDENTIFIED if alternatives else IdentifiabilityStatus.PARTIALLY_IDENTIFIED
    return IdentifiabilityAssessment(
        status=status,
        fixed_variables=fixed_variables,
        rationale=rationale,
        model_applicability=model_applicability,
        model_applicability_rationale=model_applicability_rationale,
        materiality_threshold=materiality_threshold,
        materially_different_alternatives=alternatives,
    )
