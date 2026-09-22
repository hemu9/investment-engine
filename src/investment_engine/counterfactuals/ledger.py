"""Counterfactual Ledger (`DecisionCounterfactual`, Slice 1: schema +
repository), per docs/ENGINE_SPEC.md §42 and
docs/COUNTERFACTUAL_LEDGER_CHECKPOINT.md.

Canonical `ENGINE_SPEC.md` Phase 9 bundles Decision Discipline's own
"decision reason" together with Counterfactual Ledger (§42) and
Opportunity Cost (§43) into one roadmap bullet (see
docs/DECISION_DISCIPLINE_CHECKPOINT.md §0 for that already-documented,
still-unresolved numbering conflict). No canonical roadmap phase
number is assigned or renamed by this work either. This package is
named `investment_engine.counterfactuals`, not nested inside
`investment_engine.decision`, because §68's own suggested repository
structure lists `decisions/` and `counterfactuals/` as two separate
top-level packages under `src/investment_engine/` -- the one place in
this codebase's naming history where canonical `ENGINE_SPEC.md`
guidance is unambiguous and directly followed, rather than needing a
project-local naming decision the way `HumanDecision`/`decisions` did.

§42's own text: "Every capital decision produces counterfactual paths."
Two worked examples are given -- for a trim: `hold, exit fully, trim
25%, benchmark alternative`; for a purchase: `hold cash, buy benchmark,
buy next-best opportunity` -- two DIFFERENT, context-specific lists,
not one shared exhaustive taxonomy. `DecisionCounterfactual.counterfactual_path`
is therefore free text (a single non-blank string), never a closed
enum -- the same "open concept, free text, never closed prematurely"
precedent already established for `HumanDecision.decision_rule_invoked`
and, one layer further back, `Forecast.status`/`OmittedRiskReview.risk_category`
in Phase 8. No position/quantity/execution representation is required
by §42's own text either: the worked examples are human-readable
labels a person supplies (e.g. "trim 25%"), never a numeric field this
module computes -- Portfolio/Position (§44) does not exist, and
inventing one here to make "25%" a real quantity would be exactly the
position-sizing/portfolio-risk methodology invention this slice must
not perform.

**Cardinality (corrected):** `DecisionCounterfactual` represents ONE
atomic counterfactual path, not the entire set §42's worked examples
list. `ENGINE_SPEC.md` §42 says a decision produces multiple
counterfactual paths but never says they must be bundled into one row.
§81.3 requires every evaluated counterfactual to have its own frozen,
realistically executable entry convention -- "hold" and "buy benchmark"
may legitimately need different `DecisionExecutionContext`s (different
executable times, prices, liquidity assumptions), which a single
shared context per decision could not represent. A future 30/90/180
evaluation also needs a stable identity for each individual path to
attach outcomes to, not to a set. Multiple `DecisionCounterfactual`
records may therefore reference the same `decision_id`; uniqueness is
by `counterfactual_id` alone. `for_decision(decision_id)` returns all
of them.

§42 also says: "Track: 30d / 90d / 180d" -- `docs/data_model.md`'s own
persistent-state table confirms `decision_counterfactuals` is
"tracked at 30/90/180d." This slice deliberately does NOT add any
outcome/tracking field to the schema at all, not even as an `Optional`
placeholder: unlike `HumanDecision.expected_value_old` (a well-specified
scalar whose absence is honestly `None`), "tracked at 30/90/180d" names
no concrete field shape anywhere in `ENGINE_SPEC.md`/`data_model.md` --
return? price? benchmark-relative? risk-adjusted, after which cost
assumptions? `docs/IMPLEMENTATION_PLAN.md`'s own "Deferred methodology
decisions" list names "exact execution/trading-cost assumptions" as
explicitly open and "must not be filled in by convention." Inventing a
specific field shape now, even one typed `Optional`, would still be
fabricating a methodology decision no canonical document has made.
Recording each counterfactual path itself at decision time requires no
such invention and is fully specified; evaluating it at 30/90/180d
later is a separate, genuinely blocked concern -- see the checkpoint's
own "explicit blocker" section for exactly what would need to be
decided first (see also `docs/DECISION_DISCIPLINE_CHECKPOINT.md` §11.1
items 6-7, which name Opportunity Cost/Portfolio Risk as the
legitimately-downstream components this slice does not reach into
either).

`execution_context: DecisionExecutionContext` is reused verbatim from
`investment_engine.decision.human_decision` (not redefined here):
`docs/data_model.md` §9.3 explicitly requires the identical
decision-and-execution-context field group on BOTH `decisions` and
`decision_counterfactuals` records, and that class's own docstring
already anticipated this exact reuse when it was first added.
`validate_decision_execution_context` (made public in that same
correction for exactly this reason) is reused here rather than
re-derived. Each `DecisionCounterfactual` carries its OWN
`execution_context` (never a context shared across paths), but
`decision_timestamp` specifically must equal the referenced
`HumanDecision.execution_context.decision_timestamp` -- a counterfactual
is an alternative to what could have been done AT the moment the real
decision was made, so that one instant is anchored, while every other
execution-context field (market session, executable time, prices,
liquidity) is free to differ per path and remains honestly `None`
until a real producer exists, exactly as it does on `HumanDecision`
itself.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from investment_engine.decision.human_decision import DecisionExecutionContext, HumanDecisionRepository, validate_decision_execution_context
from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, require_timezone_aware

__all__ = [
    "DecisionCounterfactual",
    "DecisionCounterfactualRepository",
    "InMemoryDecisionCounterfactualRepository",
]


def _require_non_blank_optional(name: str, value: Optional[str]) -> None:
    if value is not None and not value.strip():
        raise ValueError(f"{name} must be a non-empty string when present")


@dataclass(frozen=True)
class DecisionCounterfactual:
    """One atomic alternative path considered alongside a real,
    already-recorded `HumanDecision` (the ACTUAL path), per §42. Many
    `DecisionCounterfactual`s may reference the same `decision_id` --
    one per alternative (e.g. "hold", "exit fully", "trim 25%",
    "benchmark alternative" would be four separate records for one
    trim decision), each with its own permanent `counterfactual_id`
    and its own `execution_context`.

    No expected-value, opportunity-cost, or outcome-tracking field
    exists on this record -- see the module docstring for exactly why
    each is deferred.
    """

    counterfactual_id: str
    decision_id: str

    run_id: str
    methodology_version: str

    company_id: str
    security_id: Optional[str]

    counterfactual_path: str

    execution_context: DecisionExecutionContext

    as_of_time: dt.datetime
    detected_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        _validate_decision_counterfactual_invariants(self)


def _validate_decision_counterfactual_invariants(counterfactual: DecisionCounterfactual) -> None:
    """Every LOCAL (construction-time-checkable) invariant, re-derived
    fresh from `counterfactual`'s own current field values. Shared by
    `__post_init__` and the repository's `add()` so a tampered instance
    is still caught at storage time. Does NOT check anything requiring
    the real referenced `HumanDecision` (existence, cross-consistency,
    point-in-time ordering, decision_timestamp anchoring) -- that is
    `InMemoryDecisionCounterfactualRepository.add()`'s job alone."""
    require_timezone_aware("as_of_time", counterfactual.as_of_time)
    require_timezone_aware("detected_at", counterfactual.detected_at)
    require_timezone_aware("ingested_at", counterfactual.ingested_at)
    require_timezone_aware("recorded_at", counterfactual.recorded_at)

    if not counterfactual.counterfactual_id or not counterfactual.counterfactual_id.strip():
        raise ValueError("counterfactual_id must be a non-empty string")
    if not counterfactual.decision_id or not counterfactual.decision_id.strip():
        raise ValueError("decision_id must be a non-empty string")
    if not counterfactual.company_id or not counterfactual.company_id.strip():
        raise ValueError("company_id must be a non-empty string")

    if not counterfactual.counterfactual_path or not counterfactual.counterfactual_path.strip():
        raise ValueError("counterfactual_path must be a non-empty string")

    if not isinstance(counterfactual.execution_context, DecisionExecutionContext):
        raise ValueError(
            f"execution_context must be a DecisionExecutionContext, got {type(counterfactual.execution_context).__name__}"
        )
    validate_decision_execution_context(counterfactual.execution_context)


class DecisionCounterfactualRepository(ABC):
    @abstractmethod
    def add(self, counterfactual: DecisionCounterfactual) -> None: ...

    @abstractmethod
    def get(self, counterfactual_id: str) -> Optional[DecisionCounterfactual]: ...

    @abstractmethod
    def for_decision(self, decision_id: str) -> tuple[DecisionCounterfactual, ...]: ...

    @abstractmethod
    def for_company(self, company_id: str) -> tuple[DecisionCounterfactual, ...]: ...


class InMemoryDecisionCounterfactualRepository(DecisionCounterfactualRepository):
    """Keyed by permanent `counterfactual_id` -- append-only, matching
    every other Phase 1-9 record and `HumanDecision`'s own precedent.
    Many records may share the same `decision_id`: uniqueness is by
    `counterfactual_id` alone, never by `decision_id`. `add()`
    independently re-validates every local invariant (including the
    nested `execution_context`'s own invariants, catching a tampered
    nested `DecisionExecutionContext` exactly as `HumanDecisionRepository`
    already does for `HumanDecision`), then independently re-verifies:

      - the referenced `decision_id` exists in the real
        `HumanDecisionRepository`;
      - the counterfactual's own `company_id`/`security_id` match the
        referenced `HumanDecision`'s (Optional-tolerant on
        `security_id`, exact on `company_id`, mirroring every
        `_require_matching_entity`-style check elsewhere in this
        codebase);
      - the counterfactual does not predate the real decision it is
        about (`require_dependent_not_before_dependency`);
      - `execution_context.decision_timestamp` EQUALS the referenced
        `HumanDecision.execution_context.decision_timestamp` exactly --
        a counterfactual is an alternative to what could have been done
        at the moment the real decision was made, so that one instant
        is anchored to the real decision's own; every other
        `execution_context` field is free to differ per path and is
        not compared here.
    """

    def __init__(self, *, human_decisions: HumanDecisionRepository) -> None:
        self._human_decisions = human_decisions
        self._by_id: dict[str, DecisionCounterfactual] = {}

    def add(self, counterfactual: DecisionCounterfactual) -> None:
        if counterfactual.counterfactual_id in self._by_id:
            raise ValueError(
                f"counterfactual_id {counterfactual.counterfactual_id!r} already exists; counterfactuals are permanent"
            )

        _validate_decision_counterfactual_invariants(counterfactual)

        decision = self._human_decisions.get(counterfactual.decision_id)
        if decision is None:
            raise ValueError(
                f"DecisionCounterfactual {counterfactual.counterfactual_id!r} references decision_id "
                f"{counterfactual.decision_id!r}, which does not exist"
            )
        self._require_matching_entity(counterfactual, decision)
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=counterfactual.as_of_time, dependent_recorded_at=counterfactual.recorded_at,
            dependency_publicly_available_at=decision.as_of_time, dependency_recorded_at=decision.recorded_at,
            dependent_label=f"DecisionCounterfactual {counterfactual.counterfactual_id!r}",
            dependency_label=f"its referenced HumanDecision {decision.decision_id!r}",
        )
        if counterfactual.execution_context.decision_timestamp != decision.execution_context.decision_timestamp:
            raise ValueError(
                f"DecisionCounterfactual {counterfactual.counterfactual_id!r} has execution_context.decision_timestamp "
                f"{counterfactual.execution_context.decision_timestamp!r}, which does not match its referenced "
                f"HumanDecision {decision.decision_id!r}'s own execution_context.decision_timestamp "
                f"{decision.execution_context.decision_timestamp!r} -- a counterfactual is an alternative to what "
                "could have been done at the moment the real decision was made, so that instant must match exactly"
            )

        self._by_id[counterfactual.counterfactual_id] = counterfactual

    @staticmethod
    def _require_matching_entity(counterfactual: DecisionCounterfactual, decision) -> None:
        if decision.company_id != counterfactual.company_id:
            raise ValueError(
                f"DecisionCounterfactual {counterfactual.counterfactual_id!r} has company_id "
                f"{counterfactual.company_id!r}, which does not match its referenced HumanDecision "
                f"{decision.decision_id!r}'s company_id {decision.company_id!r}"
            )
        if (
            decision.security_id is not None
            and counterfactual.security_id is not None
            and decision.security_id != counterfactual.security_id
        ):
            raise ValueError(
                f"DecisionCounterfactual {counterfactual.counterfactual_id!r} has security_id "
                f"{counterfactual.security_id!r}, which does not match its referenced HumanDecision "
                f"{decision.decision_id!r}'s security_id {decision.security_id!r}"
            )

    def get(self, counterfactual_id: str) -> Optional[DecisionCounterfactual]:
        return self._by_id.get(counterfactual_id)

    def for_decision(self, decision_id: str) -> tuple[DecisionCounterfactual, ...]:
        return tuple(c for c in self._by_id.values() if c.decision_id == decision_id)

    def for_company(self, company_id: str) -> tuple[DecisionCounterfactual, ...]:
        return tuple(c for c in self._by_id.values() if c.company_id == company_id)
