"""`DecisionThesisContext`: reproduces what thesis/expectations/
alternative-view state supported a `HumanDecision` at decision time.

Closes the gap between:

    ExpectationsMap -> AlternativeHypothesis -> ThesisVersion
        -> ThesisVariantPerceptionAssessment

and:

    HumanDecision -> DecisionCounterfactual -> PortfolioSnapshot

`HumanDecision.current_thesis_version_id` ALREADY answers "which exact
ThesisVersion was being acted on" -- confirmed by direct reading of
`decision/human_decision.py` before writing this module. This module
does NOT duplicate that field. It adds exactly the one thing
`HumanDecision` does not already carry: a reference to the
`ThesisVariantPerceptionAssessment` (and, transitively/explicitly, the
`ExpectationsMap`) that was actually available and considered at the
moment the decision was made.

Cardinality (the design question this module answers): AT MOST ONE
`DecisionThesisContext` per `HumanDecision`. Not many-to-one:
`HumanDecision` has no superseding-record concept of its own (a
correction is a brand-new `HumanDecision`, chained via
`previous_decision_id` -- never a mutation of an old one, per
`decision/human_decision.py`'s own docstring), so there is no existing
architecture to hang multiple competing contexts off of one decision.
Enforced by keying the repository's internal index by `decision_id`
itself (`for_decision` returns `Optional[...]`, not a tuple -- a
deliberate signature difference from `DecisionCounterfactualRepository.
for_decision`, which legitimately returns many rows per decision because
multiple alternative PATHS coexist; there is only ever one true
decision-time RESEARCH STATE). Optional, not required: `variant_perception_
assessment_id` may legitimately be `None` -- for decisions made before
this artifact existed, or a decision where no formal alternative review
was performed -- and that absence is itself an honest, storable fact,
never silently filled in.

Anti-hindsight invariants (the important part -- enforced in `add()`,
not merely documented):

  1. Every referenced artifact (`HumanDecision`, and when cited,
     `ThesisVariantPerceptionAssessment`/`ExpectationsMap`) must exist.
  2. Company/security associations must match throughout
     (`context_association_mismatch_reason`, reused verbatim).
  3. The cited assessment/map must be PIT-valid AT THE DECISION'S OWN
     EFFECTIVE TIME, not merely before this context record was written.
     This is the crucial check: `require_dependent_not_before_dependency`
     is applied with the DECISION as the dependent and the
     assessment/map as the dependency -- i.e. the decision itself must
     not have been possible before the assessment/map existed. A
     context authored today citing a freshly-built assessment, then
     back-dated to look like it existed at decision time, is caught
     here regardless of what date the context record itself claims,
     because the check is anchored to the immutable `HumanDecision`'s
     own already-stored `as_of_time`/`recorded_at`, not to any field on
     the new context.
  4. The cited `ThesisVariantPerceptionAssessment` must actually belong
     to the SAME `ThesisVersion` the decision itself references
     (`assessment.thesis_version_id == decision.current_thesis_version_id`)
     -- citing an assessment of some other thesis version is rejected,
     not silently accepted.
  5. When both are cited, `expectations_map_id` must equal the cited
     assessment's own `expectations_map_id` exactly -- a context can
     never claim a different map than the one its own cited assessment
     was actually built against.
  6. At most one context per `decision_id` (see cardinality above) --
     a second, competing context for the same decision is rejected
     outright.
  7. This record is frozen and append-only like every other record in
     this codebase: there is no update/replace method anywhere on its
     repository. Later evidence produces a NEW `ThesisVersion`/
     `ThesisVariantPerceptionAssessment`/`HumanDecision` (and, if
     warranted, a NEW `DecisionThesisContext` for that new decision) --
     it can never mutate an existing one.

No scoring, ranking, or preferred-hypothesis field exists anywhere on
this schema -- the alternatives' own relationship labels and
`reflected_in_price` remain exactly where `ThesisVariantPerceptionAssessment`/
`AlternativeHypothesis` already put them; this module only makes them
reachable from a `HumanDecision`, never re-derives or re-judges them.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

from investment_engine.decision.human_decision import HumanDecisionRepository
from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, require_timezone_aware
from investment_engine.research.adversarial import context_association_mismatch_reason
from investment_engine.research.expectations_map import ExpectationsMapRepository
from investment_engine.thesis.variant_perception import ThesisVariantPerceptionAssessmentRepository

if TYPE_CHECKING:
    # Deferred to type-checking only: investment_engine.counterfactuals.ledger
    # itself imports investment_engine.decision.human_decision, which would
    # trigger this package's own __init__ mid-import if this were a real,
    # eager, module-level import -- a genuine circular dependency, not a
    # style preference. `resolve_decision_thesis_context` only ever reads
    # `counterfactual.decision_id`, so no runtime import of the real class
    # is actually needed.
    from investment_engine.counterfactuals.ledger import DecisionCounterfactual

__all__ = [
    "DecisionThesisContext",
    "DecisionThesisContextRepository",
    "InMemoryDecisionThesisContextRepository",
    "resolve_decision_thesis_context",
]


def _require_non_blank(name: str, value: str) -> None:
    if not value or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


def _require_non_blank_optional(name: str, value: Optional[str]) -> None:
    if value is not None and not value.strip():
        raise ValueError(f"{name} must be a non-empty string when present")


@dataclass(frozen=True)
class DecisionThesisContext:
    """The decision-time research state for one `HumanDecision`. Always
    fully populated whether or not a formal alternative-hypothesis
    review existed -- `variant_perception_assessment_id is None` is a
    legitimate, honest, auditable state, not an error.

    `decision_id` is the sole thing this record is about; it does NOT
    duplicate `HumanDecision.current_thesis_version_id` (a reader
    reaches the exact `ThesisVersion` acted on by following `decision_id`
    to the real `HumanDecision`, per the module docstring's own
    "do not duplicate what already exists" finding).
    """

    context_id: str
    decision_id: str

    run_id: str
    methodology_version: str

    company_id: str
    security_id: Optional[str]

    variant_perception_assessment_id: Optional[str]
    expectations_map_id: Optional[str]

    as_of_time: dt.datetime
    detected_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        _validate_decision_thesis_context_invariants(self)


def _validate_decision_thesis_context_invariants(context: DecisionThesisContext) -> None:
    """Every LOCAL (construction-time-checkable) invariant, re-derived
    fresh from `context`'s own current field values. Shared by
    `__post_init__` and the repository's `add()` so a tampered instance
    is still caught at storage time. Does NOT check anything requiring
    the real referenced objects (existence, cross-consistency,
    point-in-time ordering, or the at-most-one-per-decision invariant)
    -- that is `InMemoryDecisionThesisContextRepository.add()`'s job
    alone."""
    require_timezone_aware("as_of_time", context.as_of_time)
    require_timezone_aware("detected_at", context.detected_at)
    require_timezone_aware("ingested_at", context.ingested_at)
    require_timezone_aware("recorded_at", context.recorded_at)

    _require_non_blank("context_id", context.context_id)
    _require_non_blank("decision_id", context.decision_id)
    _require_non_blank("company_id", context.company_id)
    _require_non_blank_optional("variant_perception_assessment_id", context.variant_perception_assessment_id)
    _require_non_blank_optional("expectations_map_id", context.expectations_map_id)

    if context.expectations_map_id is not None and context.variant_perception_assessment_id is None:
        raise ValueError(
            "expectations_map_id may only be set together with variant_perception_assessment_id -- a map can "
            "only be cited in the context of the assessment that was actually built against it, never "
            "independently asserted"
        )


class DecisionThesisContextRepository(ABC):
    @abstractmethod
    def add(self, context: DecisionThesisContext) -> None: ...

    @abstractmethod
    def get(self, context_id: str) -> Optional[DecisionThesisContext]: ...

    @abstractmethod
    def for_decision(self, decision_id: str) -> Optional[DecisionThesisContext]:
        """Zero-or-one, never a tuple -- see module docstring on
        cardinality. Returns `None` when no context has been recorded
        for this decision, which is an honest, legitimate state, not an
        error."""
        ...


class InMemoryDecisionThesisContextRepository(DecisionThesisContextRepository):
    """Validates every reference against the real objects it names, and
    every temporal reference against the real anti-hindsight PIT rule
    (module docstring, invariant 3) -- the actual enforcement boundary
    for this whole component."""

    def __init__(
        self,
        human_decisions: HumanDecisionRepository,
        variant_perception_assessments: Optional[ThesisVariantPerceptionAssessmentRepository] = None,
        expectations_maps: Optional[ExpectationsMapRepository] = None,
    ) -> None:
        self._human_decisions = human_decisions
        self._variant_perception_assessments = variant_perception_assessments
        self._expectations_maps = expectations_maps
        self._by_id: dict[str, DecisionThesisContext] = {}
        self._by_decision_id: dict[str, DecisionThesisContext] = {}

    def add(self, context: DecisionThesisContext) -> None:
        if context.context_id in self._by_id:
            raise ValueError(f"context_id {context.context_id!r} already exists; decision thesis contexts are permanent")
        if context.decision_id in self._by_decision_id:
            existing = self._by_decision_id[context.decision_id]
            raise ValueError(
                f"decision_id {context.decision_id!r} already has a DecisionThesisContext "
                f"({existing.context_id!r}) -- at most one context is permitted per HumanDecision; there is no "
                "existing architecture that models a superseding decision-thesis-context record, so a second, "
                "competing one is rejected outright (see module docstring, invariant 6)"
            )

        _validate_decision_thesis_context_invariants(context)

        decision = self._human_decisions.get(context.decision_id)
        if decision is None:
            raise ValueError(
                f"DecisionThesisContext {context.context_id!r} references decision_id {context.decision_id!r}, "
                "which does not exist"
            )
        mismatch = context_association_mismatch_reason(
            context_company_id=decision.company_id, context_security_id=decision.security_id,
            target_company_id=context.company_id, target_security_id=context.security_id,
            context_label=f"HumanDecision {decision.decision_id!r}",
        )
        if mismatch is not None:
            raise ValueError(f"DecisionThesisContext {context.context_id!r}: {mismatch}")
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=context.as_of_time, dependent_recorded_at=context.recorded_at,
            dependency_publicly_available_at=decision.as_of_time, dependency_recorded_at=decision.recorded_at,
            dependent_label=f"DecisionThesisContext {context.context_id!r}",
            dependency_label=f"its referenced HumanDecision {decision.decision_id!r}",
        )

        assessment = None
        if context.variant_perception_assessment_id is not None:
            if self._variant_perception_assessments is None:
                raise ValueError(
                    f"DecisionThesisContext {context.context_id!r} references a variant_perception_assessment_id "
                    "but no ThesisVariantPerceptionAssessmentRepository was supplied to validate it against"
                )
            assessment = self._variant_perception_assessments.get(context.variant_perception_assessment_id)
            if assessment is None:
                raise ValueError(
                    f"DecisionThesisContext {context.context_id!r} references variant_perception_assessment_id "
                    f"{context.variant_perception_assessment_id!r}, which does not exist"
                )
            mismatch = context_association_mismatch_reason(
                context_company_id=assessment.company_id, context_security_id=assessment.security_id,
                target_company_id=context.company_id, target_security_id=context.security_id,
                context_label=f"ThesisVariantPerceptionAssessment {assessment.assessment_id!r}",
            )
            if mismatch is not None:
                raise ValueError(f"DecisionThesisContext {context.context_id!r}: {mismatch}")
            if assessment.thesis_version_id != decision.current_thesis_version_id:
                raise ValueError(
                    f"DecisionThesisContext {context.context_id!r} cites ThesisVariantPerceptionAssessment "
                    f"{assessment.assessment_id!r}, whose thesis_version_id {assessment.thesis_version_id!r} does "
                    f"not match its referenced HumanDecision {decision.decision_id!r}'s own "
                    f"current_thesis_version_id {decision.current_thesis_version_id!r} -- an assessment must "
                    "actually belong to the thesis version the decision was made on"
                )
            # Anti-hindsight: the DECISION (not merely this context record)
            # must not have been possible before the assessment existed --
            # anchored to the real HumanDecision's own already-stored,
            # immutable as_of_time/recorded_at, not to any field on this
            # new context, so back-dating the context cannot bypass it.
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=decision.as_of_time, dependent_recorded_at=decision.recorded_at,
                dependency_publicly_available_at=assessment.as_of_time, dependency_recorded_at=assessment.recorded_at,
                dependent_label=f"HumanDecision {decision.decision_id!r}",
                dependency_label=f"its cited ThesisVariantPerceptionAssessment {assessment.assessment_id!r}",
            )

        if context.expectations_map_id is not None:
            if self._expectations_maps is None:
                raise ValueError(
                    f"DecisionThesisContext {context.context_id!r} references an expectations_map_id but no "
                    "ExpectationsMapRepository was supplied to validate it against"
                )
            expectations_map = self._expectations_maps.get(context.expectations_map_id)
            if expectations_map is None:
                raise ValueError(
                    f"DecisionThesisContext {context.context_id!r} references expectations_map_id "
                    f"{context.expectations_map_id!r}, which does not exist"
                )
            mismatch = context_association_mismatch_reason(
                context_company_id=expectations_map.company_id, context_security_id=expectations_map.security_id,
                target_company_id=context.company_id, target_security_id=context.security_id,
                context_label=f"ExpectationsMap {expectations_map.map_id!r}",
            )
            if mismatch is not None:
                raise ValueError(f"DecisionThesisContext {context.context_id!r}: {mismatch}")
            if assessment.expectations_map_id != expectations_map.map_id:
                raise ValueError(
                    f"DecisionThesisContext {context.context_id!r} cites expectations_map_id "
                    f"{expectations_map.map_id!r}, which is not the map its own cited "
                    f"ThesisVariantPerceptionAssessment {assessment.assessment_id!r} was actually built against "
                    f"({assessment.expectations_map_id!r}) -- a context can never claim a different map than "
                    "the one its cited assessment represents"
                )
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=decision.as_of_time, dependent_recorded_at=decision.recorded_at,
                dependency_publicly_available_at=expectations_map.as_of_time, dependency_recorded_at=expectations_map.recorded_at,
                dependent_label=f"HumanDecision {decision.decision_id!r}",
                dependency_label=f"its cited ExpectationsMap {expectations_map.map_id!r}",
            )

        self._by_id[context.context_id] = context
        self._by_decision_id[context.decision_id] = context

    def get(self, context_id: str) -> Optional[DecisionThesisContext]:
        return self._by_id.get(context_id)

    def for_decision(self, decision_id: str) -> Optional[DecisionThesisContext]:
        return self._by_decision_id.get(decision_id)


def resolve_decision_thesis_context(
    counterfactual: DecisionCounterfactual,
    *,
    human_decisions: HumanDecisionRepository,
    decision_thesis_contexts: DecisionThesisContextRepository,
) -> Optional[DecisionThesisContext]:
    """Traverses `DecisionCounterfactual -> HumanDecision -> decision-time
    thesis context`, per the task's own explicit ask -- so a later
    postmortem can compare what was believed (this context's thesis/
    expectations/alternatives), what happened, and what would have
    happened under the counterfactual path, without needing its own
    parallel reference to the thesis context.

    Pure lookup; never modifies `DecisionCounterfactual`,
    `HumanDecision`, or the resolved context. Re-verifies the
    counterfactual's own `decision_id` resolves to a real, stored
    `HumanDecision` (the same defense-in-depth discipline used
    everywhere else in this codebase) rather than assuming the
    counterfactual was constructed through a repository that already
    checked this.
    """
    decision = human_decisions.get(counterfactual.decision_id)
    if decision is None:
        raise ValueError(
            f"DecisionCounterfactual {counterfactual.counterfactual_id!r} references decision_id "
            f"{counterfactual.decision_id!r}, which does not exist"
        )
    return decision_thesis_contexts.for_decision(decision.decision_id)
