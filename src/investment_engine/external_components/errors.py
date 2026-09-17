"""Exceptions for the Phase 0.5 external-component evaluation framework.

Each error corresponds to a specific rule from docs/open_source_policy.md.
"""

from __future__ import annotations


class ExternalComponentError(Exception):
    """Base class for all errors raised by the external_components framework."""


class ContractViolationError(ExternalComponentError):
    """Raised when something that is not a valid ExternalComponentAdapter is
    used where the contract requires one, or when an adapter's return value
    does not conform to the typed contract.

    Enforces docs/open_source_policy.md §1: external components must sit
    behind our adapter contract; nothing else is a sanctioned entry point.
    """


class MethodologyLeakageError(ExternalComponentError):
    """Raised when a component response carries a field that would let an
    external component's own scoring/classification/investment logic pass
    itself off as our methodology output (materiality, ranking, a decision,
    etc.). See docs/open_source_policy.md §1: "external code may not
    silently define" these concepts.
    """


class CriteriaFrozenError(ExternalComponentError):
    """Raised on any attempt to re-freeze an already-frozen CriteriaSet.

    See docs/open_source_policy.md §2.1: criteria are frozen before results
    are viewed and are never edited afterward.
    """


class CriteriaNotFrozenError(ExternalComponentError):
    """Raised when an AcceptanceSuite is constructed against criteria that
    have not been frozen yet.

    See docs/open_source_policy.md §2.1's required sequence: criteria must
    be frozen before a candidate is run.
    """


class InvalidReportError(ExternalComponentError):
    """Raised when a ComponentEvaluationReport would violate a structural
    rule from docs/open_source_policy.md §4, e.g. a USE/WRAP decision with
    no DO NOT USE FOR restrictions recorded, a decision with no recorded
    human owner/reason, or an attempt to attach a second decision to an
    already-decided report.
    """


class EvaluatorAlreadyRegisteredError(ExternalComponentError):
    """Raised when register_evaluator() is called for an (evaluator_id,
    evaluator_version) pair that is already registered with a *different*
    function.

    This is what makes a frozen Criterion's behavior actually pinned: an
    evaluator version, once registered, cannot be silently redefined to
    change what already-frozen criteria referencing it will do. A real
    behavior change requires a new evaluator_version (and, in turn, a new
    CriteriaSet version referencing it).
    """


class EvaluatorNotFoundError(ExternalComponentError):
    """Raised when a Criterion references an (evaluator_id, evaluator_version)
    that has not been registered."""
