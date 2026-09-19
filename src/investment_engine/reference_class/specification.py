"""Phase 6: reference-class preregistration, per docs/ENGINE_SPEC.md
§28-29, §81.8, §81.17. This module is the PREREGISTERED SPECIFICATION
contract only — see selection.py for the deterministic matching/
selection engine and cases.py for the historical case/outcome contracts
it consumes.

§81.8's core discipline, made structural rather than a process
convention: "Reference-class queries must record the ex-ante matching
methodology, hierarchy/fallback rules, candidate classes considered...
before selecting a class." A `ReferenceClassSpecification` is therefore
built and stored BEFORE any historical case is examined, and its identity
is permanent — `InMemoryReferenceClassSpecificationRepository.add()`
refuses a duplicate `reference_class_query_id`, so there is no code path
that mutates an already-used specification. Changing a matching rule, a
success definition, a candidate hierarchy, a time window, or anything
else about how a reference class is built requires constructing an
entirely NEW specification (a new `reference_class_query_id`, typically
also a new `matching_rule_version`) — never an edit in place.

Deliberately un-opinionated about matching methodology itself: V2.2
explicitly leaves "the exact matching method and any shrinkage rule...
unresolved" (§81.8). This module does not invent nearest-neighbor
distances, ML embeddings, propensity scores, Bayesian shrinkage,
similarity scores, hand-tuned feature weights, or a minimum-sample-size
policy. The only matching primitive it offers is `MatchingCriterion` — a
plain, deterministic EQUALS/IN/RANGE rule over a named, caller-declared
feature — and `ReferenceClassCandidateDefinition` composes a set of these
into one candidate class. Both are entirely preregistered inputs;
nothing about either is inferred, learned, or chosen after the fact.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping, Optional

from investment_engine._immutable import deep_freeze
from investment_engine.point_in_time.temporal import require_timezone_aware

__all__ = [
    "MatchOperator",
    "MatchingCriterion",
    "ReferenceClassCandidateDefinition",
    "ReferenceClassSpecification",
    "ReferenceClassSpecificationRepository",
    "InMemoryReferenceClassSpecificationRepository",
]


class MatchOperator(Enum):
    """A deliberately minimal, closed vocabulary of deterministic
    matching operators — never a distance metric, a similarity score, or
    a learned weight (§81.8/kickoff §13: those remain unresolved
    methodology)."""

    EQUALS = "EQUALS"
    IN = "IN"
    RANGE = "RANGE"


@dataclass(frozen=True)
class MatchingCriterion:
    """One deterministic rule over one named, caller-declared feature.
    `feature_name` is free text — this module defines no closed
    vocabulary of matching features (industry, sector, event type, etc.);
    inventing one would itself be an uncontrolled methodology decision,
    matching `claims.py`'s `claim_type`/`causal.py`'s `relationship`
    precedent of leaving spec-silent vocabulary as free text. `value`
    must be JSON-like (str/int/float/bool, or a tuple of these for
    IN/RANGE) — frozen via `deep_freeze`, the same caller-supplied-
    configuration precedent `acceptance.py`/`contracts.py` already use.
    """

    feature_name: str
    operator: MatchOperator
    value: Any

    def __post_init__(self) -> None:
        if not self.feature_name or not self.feature_name.strip():
            raise ValueError("feature_name must be a non-empty string")
        if not isinstance(self.operator, MatchOperator):
            raise ValueError(f"operator must be a MatchOperator member, got {self.operator!r}")
        object.__setattr__(self, "value", deep_freeze(self.value))
        if self.operator is MatchOperator.RANGE:
            if not isinstance(self.value, tuple) or len(self.value) != 2:
                raise ValueError("a RANGE criterion's value must be a (min, max) pair")
            low, high = self.value
            if (
                not isinstance(low, (int, float)) or not isinstance(high, (int, float))
                or isinstance(low, bool) or isinstance(high, bool)
            ):
                raise ValueError("a RANGE criterion's (min, max) values must both be numbers")
            if low > high:
                raise ValueError(f"a RANGE criterion's min ({low}) must not exceed max ({high})")
        if self.operator is MatchOperator.IN and not isinstance(self.value, tuple):
            raise ValueError("an IN criterion's value must be a tuple of candidate values")
        if self.operator is MatchOperator.EQUALS and isinstance(self.value, (tuple, dict)):
            raise ValueError("an EQUALS criterion's value must be a single scalar, not a collection")

    def matches(self, matching_inputs: Mapping[str, Any]) -> bool:
        """Pure, deterministic evaluation against one case's matching
        inputs. Deliberately takes ONLY `matching_inputs` — never a
        `CaseOutcome` — so eligibility can never depend on an outcome by
        construction, not merely by convention (§5)."""
        if self.feature_name not in matching_inputs:
            return False
        actual = matching_inputs[self.feature_name]
        if self.operator is MatchOperator.EQUALS:
            return actual == self.value
        if self.operator is MatchOperator.IN:
            return actual in self.value
        if self.operator is MatchOperator.RANGE:
            low, high = self.value
            return isinstance(actual, (int, float)) and not isinstance(actual, bool) and low <= actual <= high
        raise AssertionError(f"unhandled MatchOperator: {self.operator!r}")  # pragma: no cover — exhaustive enum


@dataclass(frozen=True)
class ReferenceClassCandidateDefinition:
    """One preregistered candidate reference class in the fallback
    hierarchy (§7/§81.8). `hierarchy_position` is an explicit,
    caller-assigned ordering (lower = tried first) — never inferred from
    tuple order alone, so a specification's fallback order is auditable
    independent of storage/iteration order.

    Examples of progressively broader fallbacks (same event type + same
    industry -> same event type + same sector -> same event type across
    market) are exactly that — examples from the kickoff, not methodology
    this module hardcodes. The actual candidates and their criteria are
    entirely caller-preregistered.
    """

    class_id: str
    definition: str
    matching_criteria: tuple[MatchingCriterion, ...]
    hierarchy_position: int
    rationale: str

    def __post_init__(self) -> None:
        if not self.class_id or not self.class_id.strip():
            raise ValueError("class_id must be a non-empty string")
        if not self.definition or not self.definition.strip():
            raise ValueError("definition must be a non-empty string")
        if not self.rationale or not self.rationale.strip():
            raise ValueError(
                "rationale must be a non-empty string — a candidate class's place in the fallback hierarchy "
                "must be explained, not merely asserted"
            )
        object.__setattr__(self, "matching_criteria", tuple(self.matching_criteria))

    def matches(self, matching_inputs: Mapping[str, Any]) -> bool:
        return all(criterion.matches(matching_inputs) for criterion in self.matching_criteria)


@dataclass(frozen=True)
class ReferenceClassSpecification:
    """The complete, ex-ante reference-class query, per §81.8. Preregistered
    and frozen BEFORE any historical case is examined; permanent once
    stored. Every field §81.8 requires is represented here or in
    `selection.ReferenceClassSelectionResult` (sample sizes, selected
    class, sensitivity to alternatives — all computed at selection time,
    never invented here in advance of seeing real cases).

    `context_research_synthesis_id` is an OPTIONAL, opaque reference to
    the Phase 5 `ResearchSynthesis` this reference-class request may be
    in service of — preserved purely for audit linkage. It is never used
    to derive a matching feature or criterion automatically (§15): a
    matching feature enters `candidate_classes` only because a human/
    upstream process explicitly preregistered it, never because "the
    current thesis looks like X." This module does not even import
    `investment_engine.research` — the reference is a bare string, and
    Phase 5 machinery is neither read nor mutated.
    """

    reference_class_query_id: str
    run_id: str
    methodology_version: str

    company_id: Optional[str]
    security_id: Optional[str]
    context_research_synthesis_id: Optional[str]

    reference_question: str
    event_family: str

    matching_methodology: str
    matching_rule_version: str
    candidate_classes: tuple[ReferenceClassCandidateDefinition, ...]

    # §81.8 (V2.2 integrity gap 1): the historical case universe a query
    # draws from must be DEFINED AND FROZEN as part of the ex-ante query
    # itself — never arbitrarily assembled, extended, or narrowed at
    # selection time. `ReferenceClassSelector.select()` reads this field
    # directly; it no longer accepts a caller-supplied case-id list.
    candidate_case_universe: tuple[str, ...]

    # Free-text rationale, preserved for human audit — NOT the
    # enforceable rule itself (see `inclusion_rules`/`exclusion_rules`
    # below, which close V2.2 integrity gap 3).
    inclusion_criteria: tuple[str, ...]
    exclusion_criteria: tuple[str, ...]

    # §81.8 (V2.2 integrity gap 3): any inclusion/exclusion rule that
    # affects selection must have a typed, enforceable representation —
    # descriptive text alone does not satisfy this requirement. Reuses
    # the same `MatchingCriterion` primitive as candidate matching
    # criteria. Semantics applied in selection.py: a case must satisfy
    # ALL `inclusion_rules` (if any are preregistered) and must satisfy
    # NONE of `exclusion_rules` to remain eligible.
    inclusion_rules: tuple[MatchingCriterion, ...]
    exclusion_rules: tuple[MatchingCriterion, ...]

    time_window_start: Optional[dt.date]
    time_window_end: Optional[dt.date]

    outcome_definition: str
    success_definition: str

    # §81.8 (V2.2 integrity gap 2): success/failure evaluation must be
    # bound to this specification's own preregistered success
    # definition via an immutable identity — an outcome determination is
    # valid evidence only for the specification whose success-rule
    # identity it was evaluated under. Paired with `CaseOutcome.
    # success_rule_id` in cases.py; the selector only ever looks up an
    # outcome recorded under THIS id.
    success_rule_id: str

    outcome_horizon_description: str
    outcome_resolution_rule: str

    # §81.8 (V2.2 integrity gap 3): the typed minimum-data rule — a case
    # is ineligible unless its `matching_inputs` contain every named
    # feature here. `minimum_data_requirements` below remains free-text
    # rationale, not the enforceable rule.
    required_matching_input_features: tuple[str, ...]

    minimum_data_requirements: Optional[str]
    known_limitations: tuple[str, ...]
    anticipated_biases: tuple[str, ...]

    # §11: never invent a numerical definition of "materially different."
    # None (the default) means no materiality threshold has been
    # approved — alternative-class statistics are then reported without
    # any immateriality judgment attached (see selection.py).
    materiality_threshold: Optional[float]

    preregistered_at: dt.datetime
    as_of_time: dt.datetime
    detected_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        require_timezone_aware("preregistered_at", self.preregistered_at)
        require_timezone_aware("as_of_time", self.as_of_time)
        require_timezone_aware("detected_at", self.detected_at)
        require_timezone_aware("ingested_at", self.ingested_at)
        require_timezone_aware("recorded_at", self.recorded_at)
        if not self.reference_question or not self.reference_question.strip():
            raise ValueError("reference_question must be a non-empty string")
        if not self.event_family or not self.event_family.strip():
            raise ValueError("event_family must be a non-empty string")
        if not self.matching_methodology or not self.matching_methodology.strip():
            raise ValueError("matching_methodology must be a non-empty string")
        if not self.matching_rule_version or not self.matching_rule_version.strip():
            raise ValueError("matching_rule_version must be a non-empty string")

        object.__setattr__(self, "candidate_classes", tuple(self.candidate_classes))
        if not self.candidate_classes:
            raise ValueError(
                "candidate_classes must be non-empty — a reference class cannot be selected without at "
                "least one preregistered candidate"
            )
        class_ids = [c.class_id for c in self.candidate_classes]
        if len(set(class_ids)) != len(class_ids):
            raise ValueError(f"candidate_classes must have unique class_id values, got {class_ids}")
        positions = [c.hierarchy_position for c in self.candidate_classes]
        if len(set(positions)) != len(positions):
            raise ValueError(f"candidate_classes must have unique hierarchy_position values, got {positions}")

        object.__setattr__(self, "candidate_case_universe", tuple(self.candidate_case_universe))
        if not self.candidate_case_universe:
            raise ValueError(
                "candidate_case_universe must be non-empty — the historical case universe a query draws from "
                "must be defined and frozen as part of the ex-ante query (§81.8)"
            )
        if len(set(self.candidate_case_universe)) != len(self.candidate_case_universe):
            raise ValueError(
                f"candidate_case_universe must have unique case ids, got {self.candidate_case_universe}"
            )

        object.__setattr__(self, "inclusion_rules", tuple(self.inclusion_rules))
        object.__setattr__(self, "exclusion_rules", tuple(self.exclusion_rules))
        object.__setattr__(self, "required_matching_input_features", tuple(self.required_matching_input_features))

        if not self.outcome_definition or not self.outcome_definition.strip():
            raise ValueError("outcome_definition must be a non-empty string")
        if not self.success_definition or not self.success_definition.strip():
            raise ValueError(
                "success_definition must be a non-empty string — success_rate is meaningless unless success "
                "was defined ex ante, before any case was examined (§81.8)"
            )
        if not self.success_rule_id or not self.success_rule_id.strip():
            raise ValueError(
                "success_rule_id must be a non-empty string — success/failure evaluation must be bound to "
                "this specification's own preregistered success rule via an immutable identity (§81.8)"
            )
        if not self.outcome_horizon_description or not self.outcome_horizon_description.strip():
            raise ValueError("outcome_horizon_description must be a non-empty string")
        if not self.outcome_resolution_rule or not self.outcome_resolution_rule.strip():
            raise ValueError("outcome_resolution_rule must be a non-empty string")

        if (
            self.time_window_start is not None and self.time_window_end is not None
            and self.time_window_start > self.time_window_end
        ):
            raise ValueError("time_window_start must not be after time_window_end")
        if self.materiality_threshold is not None and self.materiality_threshold < 0:
            raise ValueError("materiality_threshold must be None or a non-negative number")
        if self.preregistered_at > self.as_of_time:
            raise ValueError("preregistered_at must not be after as_of_time — a specification cannot be preregistered in its own future")

        object.__setattr__(self, "inclusion_criteria", tuple(self.inclusion_criteria))
        object.__setattr__(self, "exclusion_criteria", tuple(self.exclusion_criteria))
        object.__setattr__(self, "known_limitations", tuple(self.known_limitations))
        object.__setattr__(self, "anticipated_biases", tuple(self.anticipated_biases))

    def candidates_by_hierarchy(self) -> tuple[ReferenceClassCandidateDefinition, ...]:
        return tuple(sorted(self.candidate_classes, key=lambda c: c.hierarchy_position))

    def success_rule_signature(self) -> tuple[str, str, str, str]:
        """§81.8: `success_rule_id` identifies one immutable success-rule
        definition / outcome-resolution semantics — not merely an
        arbitrary label. This is the exact content that identity is bound
        to: the same `success_rule_id` may only be reused by another
        specification when this signature is identical (enforced by
        `InMemoryReferenceClassSpecificationRepository.add()`)."""
        return (self.success_definition, self.outcome_definition, self.outcome_horizon_description, self.outcome_resolution_rule)


class ReferenceClassSpecificationRepository(ABC):
    @abstractmethod
    def add(self, specification: ReferenceClassSpecification) -> None: ...

    @abstractmethod
    def get(self, reference_class_query_id: str) -> Optional[ReferenceClassSpecification]: ...


class InMemoryReferenceClassSpecificationRepository(ReferenceClassSpecificationRepository):
    """Keyed by permanent `reference_class_query_id` — no revision
    concept at all: `add()` unconditionally refuses a duplicate id, which
    is what makes "a specification is immutable after use" and "changing
    rules requires a new specification/version" structural rather than a
    convention callers must remember to honor.

    Also tracks, across every specification ever added, which
    `success_rule_id` values are already bound to which success-rule
    definition (§81.8, §0.1 gap 5): a `success_rule_id` identifies one
    immutable success-rule definition, so reuse of the same id by a
    later specification is only permitted when its own
    `success_rule_signature()` matches exactly what that id was first
    bound to — never a conflicting definition under the same identity.
    """

    def __init__(self) -> None:
        self._by_id: dict[str, ReferenceClassSpecification] = {}
        self._success_rule_signatures: dict[str, tuple[str, str, str, str]] = {}

    def add(self, specification: ReferenceClassSpecification) -> None:
        if specification.reference_class_query_id in self._by_id:
            raise ValueError(
                f"reference_class_query_id {specification.reference_class_query_id!r} already exists; "
                "specifications are permanent and immutable — construct a new specification (a new id) to "
                "change any matching rule, candidate hierarchy, time window, or success definition"
            )
        new_signature = specification.success_rule_signature()
        existing_signature = self._success_rule_signatures.get(specification.success_rule_id)
        if existing_signature is not None and existing_signature != new_signature:
            raise ValueError(
                f"success_rule_id {specification.success_rule_id!r} is already bound to a different "
                "success-rule definition (success_definition/outcome_definition/outcome_horizon_description/"
                "outcome_resolution_rule) by another specification — a success_rule_id identifies one "
                "immutable success-rule definition (§81.8) and must not be reused for conflicting semantics; "
                "preregister a new success_rule_id instead"
            )
        self._by_id[specification.reference_class_query_id] = specification
        self._success_rule_signatures[specification.success_rule_id] = new_signature

    def get(self, reference_class_query_id: str) -> Optional[ReferenceClassSpecification]:
        return self._by_id.get(reference_class_query_id)
