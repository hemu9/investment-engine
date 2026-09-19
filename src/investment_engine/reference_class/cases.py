"""Phase 6: historical case / outcome contracts, per docs/ENGINE_SPEC.md
§81.8. Structurally separates CASE MATCHING INPUTS from CASE OUTCOME —
two entirely different classes stored in two entirely different
repositories — so a matcher/selector given only `HistoricalCase` objects
has no way to see outcome data even if it wanted to. This is the
kickoff's explicit "this separation should be structural where
practical, not merely a prompt instruction" — `selection.py`'s matching
step is never even handed a `CaseOutcome`.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Mapping, Optional

from investment_engine._immutable import deep_freeze
from investment_engine.point_in_time.temporal import require_timezone_aware

__all__ = [
    "HistoricalCase",
    "HistoricalCaseRepository",
    "InMemoryHistoricalCaseRepository",
    "CaseOutcome",
    "CaseOutcomeRepository",
    "InMemoryCaseOutcomeRepository",
]


@dataclass(frozen=True)
class HistoricalCase:
    """One historical case's MATCHING INPUTS only — never an outcome
    field of any kind. `matching_input_publicly_available_at` is the
    point-in-time anchor §81.8's historical-integrity rule hinges on: a
    case is only eligible for a reference class if its matching inputs
    were themselves knowable no later than its own `event_time` (enforced
    in `selection.py`) — information disclosed well after the event (e.g.
    two years later) must never retroactively qualify or disqualify it.
    """

    case_id: str
    event_time: dt.datetime
    matching_inputs: Mapping[str, Any]
    matching_input_publicly_available_at: dt.datetime
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        require_timezone_aware("event_time", self.event_time)
        require_timezone_aware("matching_input_publicly_available_at", self.matching_input_publicly_available_at)
        require_timezone_aware("recorded_at", self.recorded_at)
        if not self.case_id or not self.case_id.strip():
            raise ValueError("case_id must be a non-empty string")
        object.__setattr__(self, "matching_inputs", deep_freeze(dict(self.matching_inputs)))


class HistoricalCaseRepository(ABC):
    @abstractmethod
    def add(self, case: HistoricalCase) -> None: ...

    @abstractmethod
    def get(self, case_id: str) -> Optional[HistoricalCase]: ...


class InMemoryHistoricalCaseRepository(HistoricalCaseRepository):
    """Keyed by permanent `case_id` — a correction to a case's matching
    inputs is a new case record (a new `case_id`), never a mutation of an
    existing one, matching every Phase 1-5 fact repository's
    append-only-by-identity convention."""

    def __init__(self) -> None:
        self._by_id: dict[str, HistoricalCase] = {}

    def add(self, case: HistoricalCase) -> None:
        if case.case_id in self._by_id:
            raise ValueError(f"case_id {case.case_id!r} already exists; historical cases are permanent")
        self._by_id[case.case_id] = case

    def get(self, case_id: str) -> Optional[HistoricalCase]:
        return self._by_id.get(case_id)


@dataclass(frozen=True)
class CaseOutcome:
    """One historical case's OUTCOME only — a structurally separate
    object from `HistoricalCase`. `is_success` is NEVER computed by this
    package: it is the caller's/an upstream deterministic process's
    already-applied result of the specification's own, ex-ante
    `success_definition` (§81.8/§10) — this package only ever aggregates
    already-determined outcomes, never defines or re-defines success.

    `success_rule_id` binds this outcome determination to the exact
    preregistered success-rule identity it was evaluated under (§81.8,
    V2.2 integrity gap 2) — it is valid evidence only for a
    `ReferenceClassSpecification` whose own `success_rule_id` matches.
    The same historical case may carry multiple `CaseOutcome` records
    under different `success_rule_id`s (e.g. two specifications with
    different success definitions evaluating the same case); these are
    structurally distinct records, keyed together with `case_id`.

    `outcome_resolved_at` is the second point-in-time anchor §81.8
    requires: an outcome must have resolved and been knowable by an
    engine run's `as_of` before it may enter that run's outside-view
    statistics (enforced in `selection.py`). A case with no `CaseOutcome`
    record at all — or one whose `outcome_resolved_at` postdates a given
    run's `as_of` — is honestly excluded from that run's statistics,
    never estimated.
    """

    case_id: str
    success_rule_id: str
    is_success: bool
    outcome_metric_value: Optional[float]
    outcome_resolved_at: dt.datetime
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        require_timezone_aware("outcome_resolved_at", self.outcome_resolved_at)
        require_timezone_aware("recorded_at", self.recorded_at)
        if not self.case_id or not self.case_id.strip():
            raise ValueError("case_id must be a non-empty string")
        if not self.success_rule_id or not self.success_rule_id.strip():
            raise ValueError(
                "success_rule_id must be a non-empty string — an outcome determination is valid evidence "
                "only for the specification whose success-rule identity it was evaluated under (§81.8)"
            )
        if not isinstance(self.is_success, bool):
            raise ValueError(f"is_success must be a bool, got {self.is_success!r}")
        if self.outcome_metric_value is not None:
            if not isinstance(self.outcome_metric_value, (int, float)) or isinstance(self.outcome_metric_value, bool):
                raise ValueError(f"outcome_metric_value must be None or a number, got {self.outcome_metric_value!r}")


class CaseOutcomeRepository(ABC):
    @abstractmethod
    def add(self, outcome: CaseOutcome) -> None: ...

    @abstractmethod
    def get(self, case_id: str, success_rule_id: str) -> Optional[CaseOutcome]: ...


class InMemoryCaseOutcomeRepository(CaseOutcomeRepository):
    """Keyed by permanent `(case_id, success_rule_id)` — one outcome
    record per historical case PER preregistered success rule it was
    evaluated under (§81.8, V2.2 integrity gap 2). The same case may
    legitimately carry multiple outcome records, one per distinct
    `success_rule_id` — that is a different determination, not a
    correction, so it is a different key rather than an overwrite.
    Validated against a real `HistoricalCaseRepository` so an outcome
    can never be asserted for a case that does not exist, and never
    resolved before the case's own `event_time` (an outcome cannot
    predate the event it describes)."""

    def __init__(self, cases: HistoricalCaseRepository) -> None:
        self._cases = cases
        self._by_key: dict[tuple[str, str], CaseOutcome] = {}

    def add(self, outcome: CaseOutcome) -> None:
        key = (outcome.case_id, outcome.success_rule_id)
        if key in self._by_key:
            raise ValueError(
                f"case_id {outcome.case_id!r} already has an outcome recorded under success_rule_id "
                f"{outcome.success_rule_id!r}; outcomes are permanent"
            )
        case = self._cases.get(outcome.case_id)
        if case is None:
            raise ValueError(f"CaseOutcome references case_id {outcome.case_id!r}, which does not exist")
        if outcome.outcome_resolved_at < case.event_time:
            raise ValueError(
                f"CaseOutcome for case {outcome.case_id!r} resolved at {outcome.outcome_resolved_at}, which is "
                f"before the case's own event_time {case.event_time} — an outcome cannot predate the event it "
                "describes"
            )
        self._by_key[key] = outcome

    def get(self, case_id: str, success_rule_id: str) -> Optional[CaseOutcome]:
        return self._by_key.get((case_id, success_rule_id))
