"""`HumanDecision` (Slice 1: schema + repository), per docs/ENGINE_SPEC.md
§40-41 and docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md.

Per that design doc's own recommendation and the approval that followed
it: this is the "Decision Discipline / Human Decision" component,
project-local naming, distinct from ENGINE_SPEC.md's own canonical
phase numbering (which folds "decision reason" into its own Phase 9
text alongside Counterfactual Ledger/Opportunity Cost, and does not
number Decision Discipline as its own phase at all -- see the design
doc §0). No canonical roadmap phase number is assigned or renamed by
this work.

Naming note (docs/data_model.md's own inconsistency, documented rather
than silently reconciled): the persistent-state table is named
`decisions` in one place (line 206, matching ENGINE_SPEC.md §67's own
table list verbatim) and `human_decisions` in another (line 253). This
module names the class `HumanDecision` -- matching
`docs/IMPLEMENTATION_PLAN.md`'s own component-table entry ("Human
Decision | §40-41") and emphasizing the JUDGMENT-category, human-owned
nature of the record -- while the underlying table/module concept is
the same one ENGINE_SPEC.md §67 calls `decisions`. `docs/ENGINE_SPEC.md`
itself was not modified to reconcile this.

Slice 1 scope only: schema, repository, and referential/PIT invariants
for the decision itself and its two independent optional chains
(`previous_decision_id`, a decision-to-decision history chain; and the
current/previous `ThesisVersion` references this decision reviews).
Deliberately does NOT include: the deterministic thesis-comparison
assembly (`ThesisVersionComparison`, Slice 2), golden-case tests
(Slice 3), Decision Journal, Counterfactual Ledger, Portfolio, Thesis
Watch, expected-value methodology, or position sizing -- none of that
is built here.

`expected_value_old`/`expected_value_new`/`portfolio_impact` are
present in the schema (per §40's own field list: `OLD/NEW EXPECTED
VALUE`, `PORTFOLIO IMPACT`) but are enforced to be exactly `None` in
this slice -- not merely documented as unpopulated, but a real
construction-time invariant, because no expected-value formula or
Portfolio component exists anywhere in this codebase, and inventing
either now would be exactly the unilateral methodology invention
CLAUDE.md and ENGINE_SPEC.md §35 both forbid. Relaxing this invariant
is itself a future methodology decision, not something this module
should silently allow by merely typing the fields `Optional`.

`execution_context` (`DecisionExecutionContext`, added in this
pre-merge correction) is `docs/data_model.md` §9.3 / ENGINE_SPEC.md
§81.3's decision-and-execution-context field group. Only
`decision_timestamp` is required -- "trivially available, the moment
the human decision was recorded"
(`docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md` §7 item 5's own proposed
minimal disposition). `decision_timestamp` is a distinct field from
`as_of_time`/`recorded_at` (per the same §81.3 text, which lists
`analysis_started_at`/`decision_timestamp`/`earliest_executable_timestamp`
as three independently meaningful instants) and is never silently
assumed from either. Every other field on `DecisionExecutionContext`
remains `Optional`/`None` because no real producer exists yet for
market-session detection, execution-price methodology, or liquidity
assessment anywhere in this codebase -- populating them with
placeholder values would be exactly the fabrication CLAUDE.md and
ENGINE_SPEC.md §35 forbid, and no execution-price methodology is
invented here. Deliberately structured as its own frozen dataclass,
not inlined onto `HumanDecision`, because §9.3 requires the identical
field group on both `decisions` and a future `decision_counterfactuals`
record.

`portfolio_context` (`PortfolioContext`, per
docs/DECISION_PORTFOLIO_LINKAGE_V1_DESIGN.md, Gap 2 of
docs/OPERATIONAL_V1_COMPLETION_REVIEW.md's three MUST_BUILD_BEFORE_V1
items) is the Decision <-> Portfolio-state linkage: an `Optional`,
defaulted field naming the contemporaneous `PortfolioSnapshot`/`Position`
this decision was made against and the human's own stated intention --
never an assertion that anything was executed. Added the same way
`execution_context` itself was added: a nested, frozen value-object
field group bolted onto this already-shipped record, not a new
top-level persisted record with its own repository (the design doc's
own Q9: `HumanDecisionRepository.add()`/`.get()` already are that
record's writer/reader; no second one is needed). `intended_target_quantity`
is caller-asserted intent only, mirroring `Position.quantity`'s own
"real, honest, never computed" convention -- this module does not
compute, size, or optimize it. No cash/capital field exists on
`PortfolioContext` at all: `PortfolioSnapshot`/`Position` have no cash
representation anywhere in this codebase, and inventing one here would
be exactly the capital/sizing methodology invention this slice must
not perform (see `PortfolioContext`'s own docstring).
"""

from __future__ import annotations

import datetime as dt
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, require_timezone_aware
from investment_engine.portfolio.snapshot import PortfolioSnapshotRepository, PositionRepository
from investment_engine.thesis.thesis_version import ThesisVersionRepository

__all__ = [
    "DecisionAction",
    "DecisionExecutionContext",
    "HumanDecision",
    "HumanDecisionRepository",
    "InMemoryHumanDecisionRepository",
    "PortfolioContext",
    "validate_decision_execution_context",
    "validate_portfolio_context",
]


class DecisionAction(Enum):
    """§41's own exhaustive, verbatim decision taxonomy -- a closed
    enum is not inventing methodology here, since ENGINE_SPEC.md gives
    this exact eight-value list with no caveat about it being
    illustrative (the same closure test already applied to
    `EventResolutionStatus`, §38, in Phase 8)."""

    BUY = "BUY"
    ADD = "ADD"
    HOLD = "HOLD"
    TRIM = "TRIM"
    EXIT = "EXIT"
    WATCH = "WATCH"
    AVOID = "AVOID"
    NO_ACTION = "NO_ACTION"


def _require_non_blank_optional(name: str, value: Optional[str]) -> None:
    if value is not None and not value.strip():
        raise ValueError(f"{name} must be a non-empty string when present")


def _require_finite_optional_price(name: str, value: Optional[float]) -> None:
    if value is None:
        return
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be None or a finite positive number, got {value!r}")


@dataclass(frozen=True)
class DecisionExecutionContext:
    """§9.3/§81.3's decision-and-execution-context fields, frozen with
    the decision at construction time -- see module docstring for which
    fields are required vs. honestly absent in this slice."""

    decision_timestamp: dt.datetime
    market_session_state: Optional[str]
    earliest_executable_timestamp: Optional[dt.datetime]
    evaluation_entry_price: Optional[float]
    execution_price_method: Optional[str]
    reference_execution_price: Optional[float]
    spread_slippage_assumption: Optional[str]
    liquidity_state: Optional[str]

    def __post_init__(self) -> None:
        validate_decision_execution_context(self)


def validate_decision_execution_context(context: DecisionExecutionContext) -> None:
    """Every LOCAL invariant, re-derived fresh from `context`'s own
    current field values -- shared by `__post_init__` and (via
    `_validate_human_decision_invariants`) `HumanDecisionRepository`'s
    `add()`, so a nested `DecisionExecutionContext` tampered via
    `object.__setattr__` after construction is still caught at storage
    time (mirroring `HorizonSpec`'s own nested-tampering precedent,
    Phase 9 Slice 1). Public (not module-private) because §9.3 requires
    the identical `DecisionExecutionContext` field group on both
    `decisions` and `decision_counterfactuals` records --
    `investment_engine.counterfactuals.ledger` reuses this exact
    function rather than re-deriving the same invariant a second time."""
    require_timezone_aware("decision_timestamp", context.decision_timestamp)
    require_timezone_aware("earliest_executable_timestamp", context.earliest_executable_timestamp)
    _require_non_blank_optional("market_session_state", context.market_session_state)
    _require_non_blank_optional("execution_price_method", context.execution_price_method)
    _require_non_blank_optional("spread_slippage_assumption", context.spread_slippage_assumption)
    _require_non_blank_optional("liquidity_state", context.liquidity_state)
    _require_finite_optional_price("evaluation_entry_price", context.evaluation_entry_price)
    _require_finite_optional_price("reference_execution_price", context.reference_execution_price)


def _require_finite_optional_non_negative(name: str, value: Optional[float]) -> None:
    if value is None:
        return
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be None or a finite non-negative number, got {value!r}")


@dataclass(frozen=True)
class PortfolioContext:
    """The contemporaneous portfolio state a `HumanDecision` was made
    against, and the human's own stated intention -- never an assertion
    that anything was executed (see module docstring). Mirrors
    `DecisionExecutionContext`'s own nested-value-object-bolted-onto-
    `HumanDecision` pattern exactly.

    `existing_position_id` is `Optional`: `None` is a fully legitimate
    value, meaning either the security is not currently held (an
    initiate/`BUY` decision) or the decision is company-level only
    (`HumanDecision.security_id is None` -- `Position.security_id` is a
    required field, so no position can ever be resolved by company
    alone; see `InMemoryHumanDecisionRepository.add()`'s own referential
    check).

    `intended_target_quantity` is caller-asserted intent only, mirroring
    `Position.quantity`'s own "real, honest, never computed" convention
    -- this module never computes, sizes, or optimizes it, and it is
    honestly `None` when the human has not settled on a specific
    share/unit count (e.g. a percentage- or dollar-framed intention,
    fully expressible in `intended_change_description` instead). No
    cash/capital field exists here at all: `PortfolioSnapshot`/`Position`
    have no cash representation anywhere in this codebase (no
    "CASH" pseudo-security, no `available_capital` field), and inventing
    one now -- under what accounting convention: settled cash?
    margin-adjusted? -- would be exactly the capital/sizing methodology
    invention `Position.portfolio_weight`'s own docstring already
    refused to perform. A human's own knowledge of available cash
    remains outside this record, exactly like execution itself.
    """

    portfolio_snapshot_id: str
    existing_position_id: Optional[str]
    intended_change_description: str
    intended_target_quantity: Optional[float]

    def __post_init__(self) -> None:
        validate_portfolio_context(self)


def validate_portfolio_context(context: PortfolioContext) -> None:
    """Every LOCAL invariant, re-derived fresh from `context`'s own
    current field values -- shared by `__post_init__` and (via
    `_validate_human_decision_invariants`) `HumanDecisionRepository`'s
    `add()`, so a nested `PortfolioContext` tampered via
    `object.__setattr__` after construction is still caught at storage
    time (mirroring `validate_decision_execution_context`'s own
    identical precedent)."""
    if not context.portfolio_snapshot_id or not context.portfolio_snapshot_id.strip():
        raise ValueError("portfolio_snapshot_id must be a non-empty string")
    _require_non_blank_optional("existing_position_id", context.existing_position_id)
    if not context.intended_change_description or not context.intended_change_description.strip():
        raise ValueError("intended_change_description must be a non-empty string")
    _require_finite_optional_non_negative("intended_target_quantity", context.intended_target_quantity)


@dataclass(frozen=True)
class HumanDecision:
    """One structured, human-owned capital decision, per §40-41.
    `decision_action`/`decision_reason` are always human-supplied
    JUDGMENT (docs/data_model.md §1) -- this module never infers,
    defaults, or auto-generates either. `decision_reason` is required
    even when no underlying thesis-variable changed at all: §40's own
    worked example ("No material thesis variable changed. User wants
    to trim because of recent volatility... That does not forbid the
    decision. It makes the reason explicit.") is a legitimate,
    expected case, never treated as invalid.

    `previous_thesis_version_id` need not be the *immediate*
    predecessor of `current_thesis_version_id` in the Thesis version
    chain -- only that it shares the same `thesis_id` and point-in-time
    precedes the current version (mirroring exactly the chain
    invariant `ThesisVersion.previous_thesis_version_id` itself already
    enforces, one layer up). A human may legitimately compare against
    an earlier point in the thesis's history, not only the most recent
    prior version.
    """

    decision_id: str
    previous_decision_id: Optional[str]

    run_id: str
    methodology_version: str

    company_id: str
    security_id: Optional[str]

    current_thesis_version_id: str
    previous_thesis_version_id: Optional[str]

    decision_action: DecisionAction
    decision_reason: str
    decision_rule_invoked: Optional[str]

    expected_value_old: Optional[float]
    expected_value_new: Optional[float]
    portfolio_impact: Optional[str]

    execution_context: DecisionExecutionContext

    as_of_time: dt.datetime
    detected_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    portfolio_context: Optional[PortfolioContext] = None

    def __post_init__(self) -> None:
        _validate_human_decision_invariants(self)


def _validate_human_decision_invariants(decision: HumanDecision) -> None:
    """Every LOCAL (construction-time-checkable) invariant, re-derived
    fresh from `decision`'s own current field values. Shared by
    `__post_init__` and the repository's `add()` so a tampered instance
    is still caught at storage time. Does NOT check anything requiring
    the real referenced objects (existence, cross-consistency,
    point-in-time ordering) -- that is
    `InMemoryHumanDecisionRepository.add()`'s job alone."""
    require_timezone_aware("as_of_time", decision.as_of_time)
    require_timezone_aware("detected_at", decision.detected_at)
    require_timezone_aware("ingested_at", decision.ingested_at)
    require_timezone_aware("recorded_at", decision.recorded_at)

    if not decision.decision_id or not decision.decision_id.strip():
        raise ValueError("decision_id must be a non-empty string")
    _require_non_blank_optional("previous_decision_id", decision.previous_decision_id)

    if not decision.company_id or not decision.company_id.strip():
        raise ValueError("company_id must be a non-empty string")

    if not decision.current_thesis_version_id or not decision.current_thesis_version_id.strip():
        raise ValueError("current_thesis_version_id must be a non-empty string")
    _require_non_blank_optional("previous_thesis_version_id", decision.previous_thesis_version_id)

    if not isinstance(decision.decision_action, DecisionAction):
        raise ValueError(f"decision_action must be a DecisionAction member, got {decision.decision_action!r}")
    if not decision.decision_reason or not decision.decision_reason.strip():
        raise ValueError("decision_reason must be a non-empty string")
    _require_non_blank_optional("decision_rule_invoked", decision.decision_rule_invoked)

    if decision.expected_value_old is not None:
        raise ValueError(
            "expected_value_old must be None in this slice -- no expected-value formula exists anywhere in "
            "this codebase, and one is not fabricated here"
        )
    if decision.expected_value_new is not None:
        raise ValueError(
            "expected_value_new must be None in this slice -- no expected-value formula exists anywhere in "
            "this codebase, and one is not fabricated here"
        )
    if decision.portfolio_impact is not None:
        raise ValueError(
            "portfolio_impact must be None in this slice -- Portfolio Risk (§44-45) does not exist yet, and "
            "no placeholder value is fabricated here"
        )

    if not isinstance(decision.execution_context, DecisionExecutionContext):
        raise ValueError(f"execution_context must be a DecisionExecutionContext, got {type(decision.execution_context).__name__}")
    validate_decision_execution_context(decision.execution_context)

    if decision.portfolio_context is not None:
        if not isinstance(decision.portfolio_context, PortfolioContext):
            raise ValueError(f"portfolio_context must be None or a PortfolioContext, got {type(decision.portfolio_context).__name__}")
        validate_portfolio_context(decision.portfolio_context)


class HumanDecisionRepository(ABC):
    @abstractmethod
    def add(self, decision: HumanDecision) -> None: ...

    @abstractmethod
    def get(self, decision_id: str) -> Optional[HumanDecision]: ...

    @abstractmethod
    def for_company(self, company_id: str) -> tuple[HumanDecision, ...]: ...


class InMemoryHumanDecisionRepository(HumanDecisionRepository):
    """Keyed by permanent `decision_id` -- append-only, per
    docs/data_model.md §3 ("a later decision is a new row, not an edit
    to the prior one"), exactly like every other Phase 1-9 record.
    `add()` independently re-validates every local invariant, then
    independently re-verifies:

      - the referenced `current_thesis_version_id` exists, matches
        company/security, and point-in-time precedes this decision;
      - the optional `previous_thesis_version_id`, when cited, exists,
        shares the SAME `thesis_id` as `current_thesis_version_id`'s
        own `ThesisVersion`, matches company/security, and
        point-in-time precedes this decision (not merely the current
        thesis version -- see below);
      - the optional `previous_decision_id`, when cited, resolves to a
        real, already-stored `HumanDecision` that matches company/
        security and point-in-time precedes this decision;
      - the optional `portfolio_context`, when cited, names a real
        `PortfolioSnapshot` that this decision's own `as_of_time`/
        `recorded_at` do not precede (`require_dependent_not_before_dependency`,
        unchanged), and, when `existing_position_id` is also cited, a
        real `Position` belonging to that EXACT snapshot (not merely
        some snapshot), matching this decision's own `company_id`/
        `security_id` exactly (never Optional-tolerant on `security_id`
        the way `_require_matching_entity` is elsewhere: `Position.security_id`
        is always a real string, so a company-only decision --
        `security_id is None` -- can never legitimately cite one), whose
        own `recorded_at` this decision's `recorded_at` does not precede
        (a hand-written, `recorded_at`-only check, mirroring
        `PositionRepository.add()`'s own identical precedent for a
        record with no `publicly_available_at` of its own).

    Cycles in the `previous_decision_id` chain cannot be created
    through normal repository operations under append-only usage, for
    exactly the same reason established for `ThesisVersion`'s own
    chain (docs/PHASE_9_THESIS_OBJECT_SLICE_2_CHECKPOINT.md §3): `add()`
    requires a predecessor to already exist and offers no update/
    replace operation.

    `portfolio_snapshots`/`positions` are both `Optional`, defaulted
    collaborators -- every existing call site that constructs this
    repository with only `thesis_versions` continues to work unchanged
    (docs/DECISION_PORTFOLIO_LINKAGE_V1_DESIGN.md §5). A decision that
    carries a `portfolio_context` but is added to a repository instance
    configured without these collaborators is rejected outright, never
    silently unvalidated.
    """

    def __init__(
        self,
        *,
        thesis_versions: ThesisVersionRepository,
        portfolio_snapshots: Optional[PortfolioSnapshotRepository] = None,
        positions: Optional[PositionRepository] = None,
    ) -> None:
        self._thesis_versions = thesis_versions
        self._portfolio_snapshots = portfolio_snapshots
        self._positions = positions
        self._by_id: dict[str, HumanDecision] = {}

    def add(self, decision: HumanDecision) -> None:
        if decision.decision_id in self._by_id:
            raise ValueError(f"decision_id {decision.decision_id!r} already exists; decisions are permanent")

        _validate_human_decision_invariants(decision)

        current_thesis = self._thesis_versions.get(decision.current_thesis_version_id)
        if current_thesis is None:
            raise ValueError(
                f"HumanDecision {decision.decision_id!r} references current_thesis_version_id "
                f"{decision.current_thesis_version_id!r}, which does not exist"
            )
        self._require_matching_entity(decision, current_thesis, label="current ThesisVersion")
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=decision.as_of_time, dependent_recorded_at=decision.recorded_at,
            dependency_publicly_available_at=current_thesis.as_of_time, dependency_recorded_at=current_thesis.recorded_at,
            dependent_label=f"HumanDecision {decision.decision_id!r}",
            dependency_label=f"its referenced current ThesisVersion {current_thesis.thesis_version_id!r}",
        )

        if decision.previous_thesis_version_id is not None:
            previous_thesis = self._thesis_versions.get(decision.previous_thesis_version_id)
            if previous_thesis is None:
                raise ValueError(
                    f"HumanDecision {decision.decision_id!r} references previous_thesis_version_id "
                    f"{decision.previous_thesis_version_id!r}, which does not exist"
                )
            if previous_thesis.thesis_id != current_thesis.thesis_id:
                raise ValueError(
                    f"HumanDecision {decision.decision_id!r}'s previous_thesis_version_id "
                    f"{previous_thesis.thesis_version_id!r} has thesis_id {previous_thesis.thesis_id!r}, which "
                    f"does not match its current_thesis_version_id {current_thesis.thesis_version_id!r}'s own "
                    f"thesis_id {current_thesis.thesis_id!r}"
                )
            self._require_matching_entity(decision, previous_thesis, label="previous ThesisVersion")
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=decision.as_of_time, dependent_recorded_at=decision.recorded_at,
                dependency_publicly_available_at=previous_thesis.as_of_time, dependency_recorded_at=previous_thesis.recorded_at,
                dependent_label=f"HumanDecision {decision.decision_id!r}",
                dependency_label=f"its referenced previous ThesisVersion {previous_thesis.thesis_version_id!r}",
            )

        if decision.previous_decision_id is not None:
            previous_decision = self._by_id.get(decision.previous_decision_id)
            if previous_decision is None:
                raise ValueError(
                    f"HumanDecision {decision.decision_id!r} references previous_decision_id "
                    f"{decision.previous_decision_id!r}, which does not exist"
                )
            self._require_matching_entity(decision, previous_decision, label="previous HumanDecision")
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=decision.as_of_time, dependent_recorded_at=decision.recorded_at,
                dependency_publicly_available_at=previous_decision.as_of_time, dependency_recorded_at=previous_decision.recorded_at,
                dependent_label=f"HumanDecision {decision.decision_id!r}",
                dependency_label=f"its referenced previous HumanDecision {previous_decision.decision_id!r}",
            )

        if decision.portfolio_context is not None:
            self._validate_portfolio_context_references(decision)

        self._by_id[decision.decision_id] = decision

    def _validate_portfolio_context_references(self, decision: HumanDecision) -> None:
        context = decision.portfolio_context
        if self._portfolio_snapshots is None or self._positions is None:
            raise ValueError(
                f"HumanDecision {decision.decision_id!r} carries a portfolio_context, but this repository was "
                "constructed without portfolio_snapshots/positions collaborators -- a portfolio link can never be "
                "silently left unvalidated"
            )

        snapshot = self._portfolio_snapshots.get(context.portfolio_snapshot_id)
        if snapshot is None:
            raise ValueError(
                f"HumanDecision {decision.decision_id!r}'s portfolio_context references portfolio_snapshot_id "
                f"{context.portfolio_snapshot_id!r}, which does not exist"
            )
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=decision.as_of_time, dependent_recorded_at=decision.recorded_at,
            dependency_publicly_available_at=snapshot.publicly_available_at, dependency_recorded_at=snapshot.recorded_at,
            dependent_label=f"HumanDecision {decision.decision_id!r}",
            dependency_label=f"its referenced PortfolioSnapshot {snapshot.portfolio_snapshot_id!r}",
        )

        if context.existing_position_id is not None:
            position = self._positions.get(context.existing_position_id)
            if position is None:
                raise ValueError(
                    f"HumanDecision {decision.decision_id!r}'s portfolio_context references existing_position_id "
                    f"{context.existing_position_id!r}, which does not exist"
                )
            if position.portfolio_snapshot_id != context.portfolio_snapshot_id:
                raise ValueError(
                    f"HumanDecision {decision.decision_id!r}'s portfolio_context references existing_position_id "
                    f"{context.existing_position_id!r}, which belongs to PortfolioSnapshot "
                    f"{position.portfolio_snapshot_id!r}, not the referenced portfolio_snapshot_id "
                    f"{context.portfolio_snapshot_id!r} -- a position must belong to the EXACT snapshot named"
                )
            if position.company_id != decision.company_id:
                raise ValueError(
                    f"HumanDecision {decision.decision_id!r} has company_id {decision.company_id!r}, which does "
                    f"not match its referenced existing_position_id {context.existing_position_id!r}'s own "
                    f"company_id {position.company_id!r}"
                )
            if position.security_id != decision.security_id:
                raise ValueError(
                    f"HumanDecision {decision.decision_id!r} has security_id {decision.security_id!r}, which does "
                    f"not match its referenced existing_position_id {context.existing_position_id!r}'s own "
                    f"security_id {position.security_id!r} -- Position.security_id is always a real, required "
                    "string, so a company-only decision (security_id=None) can never legitimately cite one"
                )
            if decision.recorded_at < position.recorded_at:
                raise ValueError(
                    f"HumanDecision {decision.decision_id!r} has recorded_at ({decision.recorded_at}) which "
                    f"precedes its referenced existing_position_id {context.existing_position_id!r}'s own "
                    f"recorded_at ({position.recorded_at}); this engine cannot have recorded a decision before it "
                    "recorded the position it depends on"
                )

    @staticmethod
    def _require_matching_entity(decision: HumanDecision, referenced, *, label: str) -> None:
        referenced_company_id = getattr(referenced, "company_id", None)
        if referenced_company_id is not None and referenced_company_id != decision.company_id:
            raise ValueError(
                f"HumanDecision {decision.decision_id!r} has company_id {decision.company_id!r}, which does not "
                f"match its referenced {label}'s company_id {referenced_company_id!r}"
            )
        referenced_security_id = getattr(referenced, "security_id", None)
        if referenced_security_id is not None and decision.security_id is not None and referenced_security_id != decision.security_id:
            raise ValueError(
                f"HumanDecision {decision.decision_id!r} has security_id {decision.security_id!r}, which does "
                f"not match its referenced {label}'s security_id {referenced_security_id!r}"
            )

    def get(self, decision_id: str) -> Optional[HumanDecision]:
        return self._by_id.get(decision_id)

    def for_company(self, company_id: str) -> tuple[HumanDecision, ...]:
        return tuple(d for d in self._by_id.values() if d.company_id == company_id)
