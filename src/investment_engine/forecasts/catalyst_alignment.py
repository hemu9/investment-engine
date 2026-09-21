"""`CatalystAlignmentState`, per
docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md §8
(approved, Revision 4).

Answers a narrow question: does the company's already-computed cash
runway (`SurvivalAssessment.cash_runway_months`, Phase 5, unmodified)
reach a specific, real `ExpectedEvent`'s own dated milestone (Phase 8)?
It deliberately does **not** ask whether the original, free-floating
`catalyst_horizon_months` assumption was numerically accurate — that
assumption is superseded entirely once a real reference resolves; this
module never compares the two numbers against each other.

This module is the one place in this codebase permitted to import both
`investment_engine.research.survival` (Phase 5) and
`investment_engine.forecasts.calendar` (Phase 8) for this purpose —
`research/survival.py` itself must never import anything from Phase 8
(the existing phase-layering rule), which is exactly why
`SurvivalFinancialFacts.catalyst_subject_kind`/`catalyst_subject_id`
are opaque strings there, resolved here instead.

No arbitrary days-per-month conversion is introduced anywhere: adding a
*whole* number of calendar months to a date is a standard, parameter-
free operation (`_add_calendar_months`); converting a genuinely
fractional month count into an exact day is not attempted at all. The
floor/ceiling bracket this produces is compared against the event's
own required survival-through date, and the case that bracket cannot
resolve (`GROUNDED_INDETERMINATE`) is preserved as its own honest
state rather than folded into a positive or negative reading.
"""

from __future__ import annotations

import calendar as _calendar
import datetime as dt
import math
from enum import Enum
from typing import Optional

from investment_engine.forecasts.calendar import ExpectationCalendarRepository
from investment_engine.research.survival import SurvivalAssessment

__all__ = [
    "CatalystAlignmentState",
    "resolve_catalyst_alignment",
]

# The one currently-allowed value for SurvivalFinancialFacts.catalyst_subject_kind
# (docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md §8): a Forecast's
# target_date does not necessarily correspond to a real catalyst event, while an
# ExpectedEvent's entire purpose is representing one. Extending this set is a
# future methodology decision, not made here.
_ALLOWED_CATALYST_SUBJECT_KINDS = frozenset({"ExpectedEvent"})


class CatalystAlignmentState(Enum):
    """Five values -- see docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md
    §8 for the full rationale. `NOT_ESTABLISHED`/`REFERENCE_UNRESOLVED`
    are insufficient-evidence states, never negative evidence.
    `GROUNDED_INDETERMINATE` is a third, honestly-distinct grounded
    outcome for the genuine calendar-rounding band no canonical
    arithmetic can resolve -- never collapsed into `GROUNDED_CONSISTENT`
    or `GROUNDED_INCONSISTENT`."""

    NOT_ESTABLISHED = "NOT_ESTABLISHED"
    REFERENCE_UNRESOLVED = "REFERENCE_UNRESOLVED"
    GROUNDED_CONSISTENT = "GROUNDED_CONSISTENT"
    GROUNDED_INCONSISTENT = "GROUNDED_INCONSISTENT"
    GROUNDED_INDETERMINATE = "GROUNDED_INDETERMINATE"


def _add_calendar_months(start: dt.date, months: int) -> dt.date:
    """Adds a WHOLE number of calendar months to a date -- a standard,
    parameter-free operation (end-of-month clamping when the target
    month is shorter, e.g. Jan 31 + 1 month = Feb 28/29), never a
    days-per-month numeric conversion. `months` must be a non-negative
    integer; this function is never called with a fractional value."""
    month_index = start.month - 1 + months
    year = start.year + month_index // 12
    month = month_index % 12 + 1
    day = min(start.day, _calendar.monthrange(year, month)[1])
    return dt.date(year, month, day)


def _required_survival_through_date(expected_date: Optional[dt.datetime], expected_window_end: Optional[dt.datetime]) -> Optional[dt.date]:
    """`expected_date` if present; otherwise `expected_window_end` --
    never `expected_window_start`, since the event may legitimately
    occur any time up to the end of its stated window (§8's explicit,
    conservative choice)."""
    if expected_date is not None:
        return expected_date.date()
    if expected_window_end is not None:
        return expected_window_end.date()
    return None  # structurally unreachable given ExpectedEvent's own invariant


def resolve_catalyst_alignment(
    survival_assessment: SurvivalAssessment, *, calendar: ExpectationCalendarRepository,
) -> CatalystAlignmentState:
    """Pure, deterministic, read-only -- never mutates or stores
    anything. Reads `survival_assessment.financial_facts` (already
    persisted wholesale on `SurvivalAssessment`, per Phase 5's existing
    schema) for the opaque `catalyst_subject_kind`/`catalyst_subject_id`
    reference and `survival_assessment.cash_runway_months` for the
    already-computed runway; resolves the reference against the
    caller-supplied `ExpectationCalendarRepository`.

    Deliberately does not re-validate `survival_assessment`'s own
    internal consistency -- that is `InMemorySurvivalAssessmentRepository
    .add()`'s job, at storage time; this function trusts the object it
    is handed, matching every other pure reader in this codebase
    (e.g. `assess_validator_independence`)."""
    facts = survival_assessment.financial_facts
    if facts is None or facts.catalyst_horizon_months is None or facts.catalyst_subject_kind is None or facts.catalyst_subject_id is None:
        return CatalystAlignmentState.NOT_ESTABLISHED

    if facts.catalyst_subject_kind not in _ALLOWED_CATALYST_SUBJECT_KINDS:
        return CatalystAlignmentState.REFERENCE_UNRESOLVED

    event = calendar.get(facts.catalyst_subject_id)
    if event is None:
        return CatalystAlignmentState.REFERENCE_UNRESOLVED
    if event.company_id != survival_assessment.company_id:
        return CatalystAlignmentState.REFERENCE_UNRESOLVED
    if (
        event.security_id is not None
        and survival_assessment.security_id is not None
        and event.security_id != survival_assessment.security_id
    ):
        return CatalystAlignmentState.REFERENCE_UNRESOLVED

    required_date = _required_survival_through_date(event.expected_date, event.expected_window_end)
    if required_date is None:
        return CatalystAlignmentState.REFERENCE_UNRESOLVED

    cash_runway_months = survival_assessment.cash_runway_months
    if cash_runway_months is None:
        # No computed runway to compare (missing facts, or the company is
        # not burning cash at all per is_self_funding) -- this mechanism
        # narrowly answers "does the computed runway reach the event," and
        # has nothing computed to compare when there is no runway figure.
        return CatalystAlignmentState.NOT_ESTABLISHED

    floor_months = math.floor(cash_runway_months)
    ceil_months = math.ceil(cash_runway_months)
    runway_floor_date = _add_calendar_months(facts.facts_as_of, floor_months)
    runway_ceil_date = _add_calendar_months(facts.facts_as_of, ceil_months)

    if runway_floor_date >= required_date:
        return CatalystAlignmentState.GROUNDED_CONSISTENT
    if runway_ceil_date < required_date:
        return CatalystAlignmentState.GROUNDED_INCONSISTENT
    return CatalystAlignmentState.GROUNDED_INDETERMINATE
