"""AcceptanceSuite: the typed mechanism for defining, freezing, and running
component acceptance criteria, per docs/open_source_policy.md §2-2.1 and
docs/ENGINE_SPEC.md §12.

This module does not define what any candidate-specific threshold should
be — no universal numeric thresholds are invented here. It defines the
*lifecycle* (define -> freeze -> run ->, if needed, version a new set of
criteria) that any real evaluation must follow.

Corrected per Phase 0.5 review point 1: a Criterion no longer embeds an
arbitrary callable. A callable can close over mutable state (e.g. a
`threshold` variable), which would let a criterion's actual pass/fail
behavior change after CriteriaSet.freeze() without ever creating a new
criteria version — silently defeating the pre-registration guarantee.
Instead, a Criterion carries only immutable, versioned *data*:
(criterion_id, dimension, description, evaluator_id, evaluator_version,
parameters). The evaluation logic itself is a pure function registered
once, permanently, under (evaluator_id, evaluator_version) via
register_evaluator() — re-registering the same version with a different
function is rejected, so a given (evaluator_id, evaluator_version) can
never be redefined to mean something else after the fact. A real behavior
change requires a new evaluator_version and, in turn, a new CriteriaSet
version (via CriteriaSet.revise()).
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Mapping, Optional, Sequence

from investment_engine.external_components._immutable import canonical_hash, deep_freeze
from investment_engine.external_components.errors import (
    CriteriaFrozenError,
    CriteriaNotFrozenError,
    EvaluatorAlreadyRegisteredError,
    EvaluatorNotFoundError,
)


class AcceptanceDimension(Enum):
    """The evaluation dimensions required by docs/ENGINE_SPEC.md §12 and
    restated in docs/open_source_policy.md §2. The dimensions themselves
    are fixed by the spec; candidate-specific criteria are attached to them
    by the caller, not invented here."""

    CORRECTNESS = "correctness"
    TEST_COVERAGE = "test_coverage"
    MAINTENANCE = "maintenance"
    POINT_IN_TIME_BEHAVIOR = "point_in_time_behavior"
    HISTORICAL_LEAKAGE = "historical_leakage"
    DATA_PROVENANCE = "data_provenance"
    ERROR_HANDLING = "error_handling"
    SILENT_FALLBACK_BEHAVIOR = "silent_fallback_behavior"
    API_STABILITY = "api_stability"
    DEPENDENCY_RISK = "dependency_risk"
    LICENSING = "licensing"
    PERFORMANCE = "performance"


class EvaluationOutcome(Enum):
    """A dimension's evaluation must land in exactly one of these four
    states — never silently coerced to PASS/FAIL alone."""

    PASS = "PASS"
    FAIL = "FAIL"
    ERROR = "ERROR"
    MISSING = "MISSING"


# An evaluator is a pure function of (parameters, evidence). It must not
# close over mutable state — parameters is the ONLY place criterion-specific
# configuration may live, and parameters is deep-frozen (see Criterion
# below), so an evaluator that only reads its `parameters` argument cannot
# be affected by anything the caller mutates after the Criterion is built.
EvaluatorFn = Callable[[Mapping[str, Any], Any], EvaluationOutcome]

_EVALUATOR_REGISTRY: dict[tuple[str, str], EvaluatorFn] = {}


def register_evaluator(evaluator_id: str, evaluator_version: str, fn: EvaluatorFn) -> None:
    """Register the pure function that implements (evaluator_id,
    evaluator_version). Registering the same (id, version) again with a
    *different* function object is rejected — this is what pins a frozen
    Criterion's behavior: nothing can silently redefine what an already-
    referenced evaluator version means."""
    key = (evaluator_id, evaluator_version)
    existing = _EVALUATOR_REGISTRY.get(key)
    if existing is not None and existing is not fn:
        raise EvaluatorAlreadyRegisteredError(
            f"evaluator {evaluator_id!r} v{evaluator_version!r} is already registered with a "
            "different function; register a new evaluator_version instead of redefining an "
            "existing one"
        )
    _EVALUATOR_REGISTRY[key] = fn


def get_evaluator(evaluator_id: str, evaluator_version: str) -> EvaluatorFn:
    try:
        return _EVALUATOR_REGISTRY[(evaluator_id, evaluator_version)]
    except KeyError:
        raise EvaluatorNotFoundError(
            f"no evaluator registered for {evaluator_id!r} v{evaluator_version!r}"
        ) from None


@dataclass(frozen=True)
class DimensionResult:
    dimension: AcceptanceDimension
    outcome: EvaluationOutcome
    criterion_id: str
    detail: str = ""


@dataclass(frozen=True)
class Criterion:
    """One candidate-specific check for one dimension, as immutable,
    versioned data — never a callable.

    `parameters` is deep-frozen at construction time into a new,
    independent structure (see _immutable.deep_freeze), so mutating the
    caller's original dict/list after building a Criterion has no effect on
    this Criterion's behavior. `parameters` must be JSON-like
    (str/int/float/bool/None/dict/list) — this also makes the Criterion's
    content fingerprintable (see CriteriaSet.fingerprint).
    """

    criterion_id: str
    dimension: AcceptanceDimension
    description: str
    evaluator_id: str
    evaluator_version: str
    parameters: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "parameters", deep_freeze(self.parameters))

    def fingerprint(self) -> str:
        """A stable content hash of everything that defines this
        criterion's behavior."""
        return canonical_hash(
            {
                "criterion_id": self.criterion_id,
                "dimension": self.dimension.value,
                "description": self.description,
                "evaluator_id": self.evaluator_id,
                "evaluator_version": self.evaluator_version,
                "parameters": self.parameters,
            }
        )


class CriteriaSet:
    """A versioned, freezable bundle of Criterion objects for one component.

    Lifecycle (docs/open_source_policy.md §2.1):
        1. construct with criteria (unfrozen)
        2. freeze() — records frozen_at; from this point the object's
           criteria can never change
        3. hand to AcceptanceSuite, which refuses to run against an unfrozen
           CriteriaSet
        4. if criteria must change after results exist, call revise() on the
           frozen set to get a new, unfrozen, incremented-version CriteriaSet
           that must itself be frozen and (re)run — the original is
           untouched.
    """

    def __init__(
        self,
        component_name: str,
        criteria: Sequence[Criterion],
        *,
        version: int = 1,
        supersedes: Optional["CriteriaSet"] = None,
        revision_reason: str = "",
    ) -> None:
        if not criteria:
            raise ValueError("CriteriaSet requires at least one Criterion")
        ids = [c.criterion_id for c in criteria]
        if len(ids) != len(set(ids)):
            raise ValueError(f"CriteriaSet({component_name!r}) has duplicate criterion_id values: {ids}")
        self._component_name = component_name
        self._criteria: tuple[Criterion, ...] = tuple(criteria)
        self._version = version
        self._supersedes = supersedes
        self._revision_reason = revision_reason
        self._frozen_at: Optional[dt.datetime] = None

    @property
    def component_name(self) -> str:
        return self._component_name

    @property
    def criteria(self) -> tuple[Criterion, ...]:
        return self._criteria

    @property
    def version(self) -> int:
        return self._version

    @property
    def supersedes(self) -> Optional["CriteriaSet"]:
        return self._supersedes

    @property
    def revision_reason(self) -> str:
        return self._revision_reason

    @property
    def frozen_at(self) -> Optional[dt.datetime]:
        return self._frozen_at

    @property
    def is_frozen(self) -> bool:
        return self._frozen_at is not None

    @property
    def fingerprint(self) -> str:
        """A stable content hash of the full frozen definition — proves
        which exact criteria definition (not just which version number)
        produced a given AcceptanceResult. Computable at any time, but only
        meaningful as an identity once paired with frozen_at."""
        return canonical_hash(
            {
                "component_name": self._component_name,
                "version": self._version,
                "criteria": [c.fingerprint() for c in self._criteria],
            }
        )

    def freeze(self, *, now: Optional[dt.datetime] = None) -> None:
        if self.is_frozen:
            raise CriteriaFrozenError(
                f"CriteriaSet({self._component_name!r}, v{self._version}) is "
                f"already frozen at {self._frozen_at.isoformat()}; freezing "
                "again is not permitted (docs/open_source_policy.md §2.1)"
            )
        self._frozen_at = now or dt.datetime.now(dt.timezone.utc)

    def revise(self, new_criteria: Sequence[Criterion], *, reason: str) -> "CriteriaSet":
        """Produce a new, unfrozen CriteriaSet version.

        Only callable on an already-frozen set, and only with a recorded
        reason — this is the sole sanctioned path for changing criteria
        once frozen; the original CriteriaSet object is never mutated
        (docs/open_source_policy.md §2.1: "record the change and rerun the
        evaluation rather than applying the new threshold retroactively").
        """
        if not self.is_frozen:
            raise ValueError(
                "revise() only applies to an already-frozen CriteriaSet; "
                "an unfrozen set can simply be constructed fresh"
            )
        if not reason:
            raise ValueError("revise() requires a non-empty reason, for the audit trail")
        return CriteriaSet(
            self._component_name,
            new_criteria,
            version=self._version + 1,
            supersedes=self,
            revision_reason=reason,
        )


@dataclass(frozen=True)
class AcceptanceResult:
    component_name: str
    criteria_version: int
    criteria_fingerprint: str
    criteria_frozen_at: dt.datetime
    dimension_results: tuple[DimensionResult, ...]
    evaluated_at: dt.datetime

    @property
    def pass_count(self) -> int:
        return sum(1 for r in self.dimension_results if r.outcome is EvaluationOutcome.PASS)

    @property
    def fail_count(self) -> int:
        return sum(1 for r in self.dimension_results if r.outcome is EvaluationOutcome.FAIL)

    @property
    def error_count(self) -> int:
        return sum(1 for r in self.dimension_results if r.outcome is EvaluationOutcome.ERROR)

    @property
    def missing_count(self) -> int:
        return sum(1 for r in self.dimension_results if r.outcome is EvaluationOutcome.MISSING)

    @property
    def failure_types(self) -> tuple[str, ...]:
        """Dimensions that did not PASS, labeled with their outcome — feeds
        ComponentEvaluationReport's FAILURE TYPES field."""
        return tuple(
            f"{r.dimension.value}:{r.outcome.value}"
            for r in self.dimension_results
            if r.outcome is not EvaluationOutcome.PASS
        )


class AcceptanceSuite:
    """Runs a frozen CriteriaSet against caller-supplied evidence.

    Refuses to run against an unfrozen CriteriaSet (docs/open_source_policy.md
    §2.1's required sequence: freeze before run).
    """

    def __init__(self, criteria_set: CriteriaSet) -> None:
        if not criteria_set.is_frozen:
            raise CriteriaNotFrozenError(
                f"CriteriaSet({criteria_set.component_name!r}, v{criteria_set.version}) "
                "must be frozen before an AcceptanceSuite can run it "
                "(docs/open_source_policy.md §2.1)"
            )
        self._criteria_set = criteria_set

    @property
    def criteria_set(self) -> CriteriaSet:
        return self._criteria_set

    def run(self, evidence: Mapping[AcceptanceDimension, Any]) -> AcceptanceResult:
        results: list[DimensionResult] = []
        for criterion in self._criteria_set.criteria:
            if criterion.dimension not in evidence:
                results.append(
                    DimensionResult(
                        dimension=criterion.dimension,
                        outcome=EvaluationOutcome.MISSING,
                        criterion_id=criterion.criterion_id,
                        detail="no evidence supplied",
                    )
                )
                continue
            try:
                evaluator = get_evaluator(criterion.evaluator_id, criterion.evaluator_version)
                outcome = evaluator(criterion.parameters, evidence[criterion.dimension])
            except Exception as exc:  # noqa: BLE001 - deliberately broad
                # A failure inside evaluator lookup or execution must
                # surface as an explicit ERROR outcome rather than
                # propagate uncaught or be silently swallowed.
                results.append(
                    DimensionResult(
                        dimension=criterion.dimension,
                        outcome=EvaluationOutcome.ERROR,
                        criterion_id=criterion.criterion_id,
                        detail=f"{type(exc).__name__}: {exc}",
                    )
                )
                continue
            if not isinstance(outcome, EvaluationOutcome):
                raise TypeError(
                    f"Criterion {criterion.criterion_id!r} ({criterion.dimension}) returned "
                    f"{outcome!r}, which is not an EvaluationOutcome"
                )
            results.append(
                DimensionResult(
                    dimension=criterion.dimension,
                    outcome=outcome,
                    criterion_id=criterion.criterion_id,
                    detail="",
                )
            )
        return AcceptanceResult(
            component_name=self._criteria_set.component_name,
            criteria_version=self._criteria_set.version,
            criteria_fingerprint=self._criteria_set.fingerprint,
            criteria_frozen_at=self._criteria_set.frozen_at,  # type: ignore[arg-type]
            dimension_results=tuple(results),
            evaluated_at=dt.datetime.now(dt.timezone.utc),
        )
