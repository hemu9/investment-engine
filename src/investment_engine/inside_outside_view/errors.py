"""Exceptions for the §29 inside-view/outside-view comparison."""

from __future__ import annotations


class InsideOutsideComparisonError(Exception):
    """Base class for all errors raised by the inside_outside_view package."""


class InsideOutsideComparisonValidationError(InsideOutsideComparisonError, ValueError):
    """Raised when either (a) a caller-supplied `research_synthesis_id`/
    `reference_class_selection_result_id` does not resolve to a real,
    already-stored record, the `ReferenceClassSpecification` resolved via
    the result's own `reference_class_query_id` does not exist, the two
    primary records' `company_id`/`security_id` do not correspond, or
    either record is not yet knowable as of the comparison's own `as_of`
    cutoff — or (b) raw semantic-comparator output does not have the
    minimum required top-level shape (not a mapping, an invalid/missing
    `comparison_state`, a non-list `disagreements`/`unresolved_questions`/
    `cited_source_ids` field, an unrecognized top-level field — including
    any field shaped like a recommendation, score, or sizing decision,
    since none is ever allowlisted — disallowed investment-conclusion-
    shaped text anywhere in a narrative-level field, or a
    `comparison_state`/`disagreements`-count mismatch). An individual
    invented inside-/outside-reference id, an invented `cited_source_id`,
    or a disallowed term within one disagreement's own `description` is
    NOT raised as this exception — see `ComparisonRejectionReason` for
    that itemized, non-fatal path.
    """
