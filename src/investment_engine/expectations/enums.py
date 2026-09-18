"""Phase 4 shared vocabulary, per docs/ENGINE_SPEC.md §§24-25.

None of these enums encode a valuation THRESHOLD or judgment about whether
an implied assumption is "reasonable" — they are vocabulary only. Whether a
50% implied growth rate is aggressive is an interpretation question for a
future Expectations Analyst (LLM, §33.3), never decided here.
"""

from __future__ import annotations

from enum import Enum


class TargetVariable(Enum):
    """Which single unknown the reverse-DCF solver backs out. Exactly one
    per evaluation (round-1 slice) — the other two ExpectationsGap
    implied_* fields are then FIXED ASSUMPTIONS echoed back, not solved
    values; `ExpectationsGap.solved_variable` disambiguates which is
    which."""

    REVENUE_GROWTH = "REVENUE_GROWTH"
    FCF_MARGIN = "FCF_MARGIN"
    TERMINAL_GROWTH = "TERMINAL_GROWTH"


class GapStatus(Enum):
    """The top-level outcome of one ExpectationsGap evaluation.

    SOLVED is the only outcome where the target implied_* field is
    populated. Every other member is a legitimate non-answer
    (docs/ENGINE_SPEC.md §3.3) — the engine never fabricates a numeric
    result to avoid reporting one of these."""

    SOLVED = "SOLVED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    CONFLICTING_EVIDENCE = "CONFLICTING_EVIDENCE"
    DATA_UNHEALTHY = "DATA_UNHEALTHY"
    INFEASIBLE_ASSUMPTIONS = "INFEASIBLE_ASSUMPTIONS"
    NO_SOLUTION_BELOW_LOWER_BOUND = "NO_SOLUTION_BELOW_LOWER_BOUND"
    NO_SOLUTION_ABOVE_UPPER_BOUND = "NO_SOLUTION_ABOVE_UPPER_BOUND"
    AMBIGUOUS_SOLUTION = "AMBIGUOUS_SOLUTION"
    NON_CONVERGENT = "NON_CONVERGENT"
    # Round-2 review: the valuation function itself raised (e.g. a
    # division by zero from an extreme intermediate value) or produced a
    # non-finite (NaN/inf) result at some point the solver needed to
    # evaluate. Distinct from NON_CONVERGENT (bisection ran to completion
    # but never met tolerance) — this means a single evaluation was
    # mathematically undefined or unrepresentable, never silently treated
    # as a valid number.
    NUMERICAL_ERROR = "NUMERICAL_ERROR"
    UNKNOWN = "UNKNOWN"
