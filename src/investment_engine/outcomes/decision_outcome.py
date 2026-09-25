"""`DecisionOutcome` (schema + repository), per
docs/OUTCOME_POSTMORTEM_V1_DESIGN.md §2-5 and docs/ENGINE_SPEC.md §56.

One permanent, immutable FACT/DERIVED record of what actually happened
by one evaluation horizon after one real `HumanDecision` -- never a
judgment about whether that was good (see `postmortem.py` for the
JUDGMENT-tier record that consumes this one). Natural unit is
`(decision_id, horizon_label)`, not `decision_id` alone: §56/
`docs/data_model.md`'s own `outcome_snapshots` row ("`effective_at
(30/90/180d horizon)`") gives this exact closed 30/90/180-day
vocabulary verbatim, so `OutcomeHorizon` is a closed enum, matching the
same closure test already applied to `DecisionAction`/
`EventResolutionStatus`. Many `DecisionOutcome` rows may exist for one
decision (one per horizon); the natural key
`(decision_id, horizon_label)` is unique, mirroring
`ThesisWatchEvaluationRepository`'s own composite-natural-key
precedent for `(thesis_version_id, signal_type, signal_id)` exactly.

Only FACT/DERIVED-by-reference content lives here: `PriceObservation`/
`Forecast`/`ExpectedEvent`/`ThesisVersion` are referenced by id, never
copied. `absolute_return`/`market_relative_return` are the one
genuinely DERIVED-for-this-record computation, and are never accepted
as an arbitrary caller-supplied number: `InMemoryDecisionOutcomeRepository.add()`
independently recomputes each from the referenced `PriceObservation`s
using this codebase's own established simple-return convention
(`later.close_price / earlier.close_price - 1.0`, `repricing_engine.py`'s
`_excess_return`/event-day-return formula, reused verbatim) and rejects
a value that does not match within float tolerance -- the same
"re-derive fresh, never trust a caller-supplied derived value" discipline
this codebase already applies everywhere a DERIVED field exists
(e.g. `ScenarioSet`'s own branch-probability-sum check).

No judgment, score, or "good/bad" field exists anywhere on this record.
"""

from __future__ import annotations

import datetime as dt
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.decision.human_decision import HumanDecisionRepository
from investment_engine.forecasts.calendar import ExpectationCalendarRepository
from investment_engine.forecasts.ledger import ForecastRepository
from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, require_timezone_aware
from investment_engine.repricing.prices import PriceObservationRepository
from investment_engine.thesis.thesis_version import ThesisVersionRepository

__all__ = [
    "OutcomeHorizon",
    "NOMINAL_HORIZON_DAYS",
    "DecisionOutcome",
    "DecisionOutcomeRepository",
    "InMemoryDecisionOutcomeRepository",
]


class OutcomeHorizon(Enum):
    """§56/`data_model.md`'s exhaustive, verbatim "30d/90d/180d" set --
    not an event-defined or custom horizon; adding a fourth value is
    itself a methodology question, not a schema extension to make
    casually (mirrors `ThesisWatchSignalType`'s own closed-vocabulary
    discipline)."""

    HORIZON_30D = "HORIZON_30D"
    HORIZON_90D = "HORIZON_90D"
    HORIZON_180D = "HORIZON_180D"


NOMINAL_HORIZON_DAYS: dict[OutcomeHorizon, int] = {
    OutcomeHorizon.HORIZON_30D: 30,
    OutcomeHorizon.HORIZON_90D: 90,
    OutcomeHorizon.HORIZON_180D: 180,
}

_RETURN_TOLERANCE = 1e-9


def _require_non_blank(name: str, value: str) -> None:
    if not value or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


def _require_non_blank_optional(name: str, value: Optional[str]) -> None:
    if value is not None and not value.strip():
        raise ValueError(f"{name} must be a non-empty string when present")


def _require_non_blank_tuple(name: str, values) -> None:
    if any(not v or not v.strip() for v in values):
        raise ValueError(f"{name} must contain only non-empty strings, got {values!r}")


def _require_finite_optional_float(name: str, value: Optional[float]) -> None:
    if value is None:
        return
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
        raise ValueError(f"{name} must be None or a finite number, got {value!r}")


@dataclass(frozen=True)
class DecisionOutcome:
    """One permanent, immutable evaluation of a real `HumanDecision` at
    one `OutcomeHorizon`. See module docstring for the FACT/DERIVED-only
    scope and the natural-key discipline.

    `entry_price_observation_id`/`horizon_price_observation_id` must be
    both `None` or both present -- `absolute_return` requires both and
    is otherwise honestly `None`, never fabricated. The four
    `benchmark_*`/`market_relative_return` fields must likewise be all
    `None` or all present together: a missing benchmark is `None`,
    never silently treated as zero excess return (§56.4/Q3 of the
    approved design)."""

    decision_outcome_id: str
    decision_id: str
    horizon_label: OutcomeHorizon

    run_id: str
    methodology_version: str

    entry_price_observation_id: Optional[str]
    horizon_price_observation_id: Optional[str]
    absolute_return: Optional[float]

    benchmark_security_id: Optional[str]
    benchmark_entry_price_observation_id: Optional[str]
    benchmark_horizon_price_observation_id: Optional[str]
    market_relative_return: Optional[float]

    referenced_forecast_ids: tuple[str, ...]
    referenced_expected_event_ids: tuple[str, ...]
    later_thesis_version_id: Optional[str]

    as_of_time: dt.datetime
    detected_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        object.__setattr__(self, "referenced_forecast_ids", tuple(self.referenced_forecast_ids))
        object.__setattr__(self, "referenced_expected_event_ids", tuple(self.referenced_expected_event_ids))
        _validate_decision_outcome_invariants(self)


def _validate_decision_outcome_invariants(outcome: DecisionOutcome) -> None:
    """Every LOCAL (construction-time-checkable) invariant, re-derived
    fresh from `outcome`'s own current field values. Shared by
    `__post_init__` and the repository's `add()` so a tampered instance
    is still caught at storage time. Does NOT check anything requiring
    the real referenced objects (existence, return-value recomputation,
    PIT ordering) -- that is `InMemoryDecisionOutcomeRepository.add()`'s
    job alone."""
    require_timezone_aware("as_of_time", outcome.as_of_time)
    require_timezone_aware("detected_at", outcome.detected_at)
    require_timezone_aware("ingested_at", outcome.ingested_at)
    require_timezone_aware("recorded_at", outcome.recorded_at)

    _require_non_blank("decision_outcome_id", outcome.decision_outcome_id)
    _require_non_blank("decision_id", outcome.decision_id)
    if not isinstance(outcome.horizon_label, OutcomeHorizon):
        raise ValueError(f"horizon_label must be an OutcomeHorizon member, got {outcome.horizon_label!r}")
    _require_non_blank("run_id", outcome.run_id)
    _require_non_blank("methodology_version", outcome.methodology_version)

    _require_non_blank_optional("entry_price_observation_id", outcome.entry_price_observation_id)
    _require_non_blank_optional("horizon_price_observation_id", outcome.horizon_price_observation_id)
    has_price_pair = outcome.entry_price_observation_id is not None or outcome.horizon_price_observation_id is not None
    if has_price_pair and (outcome.entry_price_observation_id is None or outcome.horizon_price_observation_id is None):
        raise ValueError(
            "entry_price_observation_id and horizon_price_observation_id must both be present or both be None, got "
            f"entry={outcome.entry_price_observation_id!r}, horizon={outcome.horizon_price_observation_id!r}"
        )
    _require_finite_optional_float("absolute_return", outcome.absolute_return)
    if outcome.absolute_return is not None and not has_price_pair:
        raise ValueError(
            "absolute_return must be None when entry_price_observation_id/horizon_price_observation_id are not "
            "both present -- a return can never be fabricated without both real price references"
        )

    _require_non_blank_optional("benchmark_security_id", outcome.benchmark_security_id)
    _require_non_blank_optional("benchmark_entry_price_observation_id", outcome.benchmark_entry_price_observation_id)
    _require_non_blank_optional("benchmark_horizon_price_observation_id", outcome.benchmark_horizon_price_observation_id)
    _require_finite_optional_float("market_relative_return", outcome.market_relative_return)

    benchmark_fields = (
        outcome.benchmark_security_id,
        outcome.benchmark_entry_price_observation_id,
        outcome.benchmark_horizon_price_observation_id,
        outcome.market_relative_return,
    )
    benchmark_present = any(f is not None for f in benchmark_fields)
    if benchmark_present and any(f is None for f in benchmark_fields):
        raise ValueError(
            "benchmark_security_id, benchmark_entry_price_observation_id, benchmark_horizon_price_observation_id, "
            "and market_relative_return must all be present together or all be None -- a missing benchmark must "
            f"never silently produce a zero excess return, got {benchmark_fields!r}"
        )
    if benchmark_present and outcome.absolute_return is None:
        raise ValueError(
            "a benchmark comparison requires absolute_return (and therefore both real security price references) "
            "to already be present -- market_relative_return cannot be computed without the security's own return"
        )

    _require_non_blank_tuple("referenced_forecast_ids", outcome.referenced_forecast_ids)
    _require_non_blank_tuple("referenced_expected_event_ids", outcome.referenced_expected_event_ids)
    _require_non_blank_optional("later_thesis_version_id", outcome.later_thesis_version_id)


class DecisionOutcomeRepository(ABC):
    @abstractmethod
    def add(self, outcome: DecisionOutcome) -> None: ...

    @abstractmethod
    def get(self, decision_outcome_id: str) -> Optional[DecisionOutcome]: ...

    @abstractmethod
    def for_decision(self, decision_id: str) -> tuple[DecisionOutcome, ...]: ...


class InMemoryDecisionOutcomeRepository(DecisionOutcomeRepository):
    """Keyed by permanent `decision_outcome_id` -- append-only, matching
    every other Phase 1-9 record. Enforces the composite natural key
    `(decision_id, horizon_label)` exactly as
    `ThesisWatchEvaluationRepository` already enforces
    `(thesis_version_id, signal_type, signal_id)`: a second outcome for
    an already-evaluated horizon is rejected outright, zero partial
    mutation.

    `add()` independently re-validates every local invariant, then
    independently re-verifies:

      - the referenced `HumanDecision` exists, and
        `as_of_time/recorded_at` do not precede it
        (`require_dependent_not_before_dependency`);
      - `as_of_time` is not earlier than the decision's own
        `execution_context.decision_timestamp` plus the horizon's
        nominal day count -- an outcome cannot claim to represent a
        horizon that has not nominally elapsed yet;
      - when present, `entry_price_observation_id`/
        `horizon_price_observation_id` each resolve to a real
        `PriceObservation` matching the decision's own `security_id`,
        temporally ordered (entry at/before the decision date, horizon
        at/before this outcome's own `as_of_time`, entry strictly
        before horizon), sharing one `adjustment_basis`, and each not
        preceding this outcome under PIT ordering;
      - when present, `absolute_return` EXACTLY matches
        `horizon.close_price / entry.close_price - 1.0` (this
        codebase's own established simple-return convention, reused
        verbatim from `repricing_engine.py`), within float tolerance --
        a caller-supplied value that does not match is rejected, never
        silently accepted;
      - when a benchmark comparison is present, both benchmark price
        observations resolve, match `benchmark_security_id`, share the
        SAME trading dates as the security's own entry/horizon
        observations and the SAME `adjustment_basis` (mirroring
        `_excess_return`'s own `INCOMPATIBLE_ADJUSTMENT_BASIS` check),
        and `market_relative_return` EXACTLY matches
        `absolute_return - (benchmark_horizon.close_price /
        benchmark_entry.close_price - 1.0)`;
      - every id in `referenced_forecast_ids`/`referenced_expected_event_ids`
        resolves to a real `Forecast`/`ExpectedEvent` matching the
        decision's own company (Optional-tolerant on security), not
        preceding this outcome under PIT ordering;
      - when present, `later_thesis_version_id` resolves to a real
        `ThesisVersion` sharing the SAME `thesis_id` as the decision's
        own referenced thesis, genuinely later
        (`as_of_time` strictly after the original), and not preceding
        this outcome under PIT ordering.

    A rejected `add()` writes nothing: every check below runs before
    `self._by_id`/`self._by_natural_key` is touched.
    """

    def __init__(
        self,
        *,
        human_decisions: HumanDecisionRepository,
        prices: PriceObservationRepository,
        forecasts: ForecastRepository,
        expected_events: ExpectationCalendarRepository,
        thesis_versions: ThesisVersionRepository,
    ) -> None:
        self._human_decisions = human_decisions
        self._prices = prices
        self._forecasts = forecasts
        self._expected_events = expected_events
        self._thesis_versions = thesis_versions
        self._by_id: dict[str, DecisionOutcome] = {}
        self._by_natural_key: dict[tuple[str, OutcomeHorizon], DecisionOutcome] = {}

    def add(self, outcome: DecisionOutcome) -> None:
        if outcome.decision_outcome_id in self._by_id:
            raise ValueError(
                f"decision_outcome_id {outcome.decision_outcome_id!r} already exists; decision outcomes are permanent"
            )

        _validate_decision_outcome_invariants(outcome)

        natural_key = (outcome.decision_id, outcome.horizon_label)
        if natural_key in self._by_natural_key:
            raise ValueError(
                f"a DecisionOutcome for (decision_id={outcome.decision_id!r}, horizon_label="
                f"{outcome.horizon_label.value}) already exists; a second outcome for the same decision/horizon "
                "must not silently overwrite the first -- a different horizon is a different, independent record"
            )

        decision = self._human_decisions.get(outcome.decision_id)
        if decision is None:
            raise ValueError(
                f"DecisionOutcome {outcome.decision_outcome_id!r} references decision_id {outcome.decision_id!r}, "
                "which does not exist"
            )
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=outcome.as_of_time, dependent_recorded_at=outcome.recorded_at,
            dependency_publicly_available_at=decision.as_of_time, dependency_recorded_at=decision.recorded_at,
            dependent_label=f"DecisionOutcome {outcome.decision_outcome_id!r}",
            dependency_label=f"its referenced HumanDecision {decision.decision_id!r}",
        )

        nominal_days = NOMINAL_HORIZON_DAYS[outcome.horizon_label]
        earliest_as_of = decision.execution_context.decision_timestamp + dt.timedelta(days=nominal_days)
        if outcome.as_of_time < earliest_as_of:
            raise ValueError(
                f"DecisionOutcome {outcome.decision_outcome_id!r} has as_of_time ({outcome.as_of_time}) earlier "
                f"than its decision's own decision_timestamp ({decision.execution_context.decision_timestamp}) "
                f"plus the nominal {nominal_days} days for {outcome.horizon_label.value} ({earliest_as_of}) -- an "
                "outcome cannot represent a horizon that has not nominally elapsed yet"
            )

        entry_price = None
        horizon_price = None
        if outcome.entry_price_observation_id is not None:
            entry_price, horizon_price = self._resolve_and_check_price_pair(outcome, decision)
            if outcome.absolute_return is not None:
                expected_return = horizon_price.close_price / entry_price.close_price - 1.0
                if not math.isclose(outcome.absolute_return, expected_return, rel_tol=0.0, abs_tol=_RETURN_TOLERANCE):
                    raise ValueError(
                        f"DecisionOutcome {outcome.decision_outcome_id!r} has absolute_return "
                        f"{outcome.absolute_return!r}, which does not match the deterministic calculation "
                        f"horizon.close_price / entry.close_price - 1.0 = {expected_return!r} from its referenced "
                        "PriceObservations -- a caller-supplied return that does not match the real prices is "
                        "never accepted"
                    )

        if outcome.benchmark_security_id is not None:
            self._check_benchmark(outcome, entry_price, horizon_price)

        for forecast_id in outcome.referenced_forecast_ids:
            forecast = self._forecasts.get(forecast_id)
            if forecast is None:
                raise ValueError(
                    f"DecisionOutcome {outcome.decision_outcome_id!r} references forecast_id {forecast_id!r} in "
                    "referenced_forecast_ids, which does not exist"
                )
            self._require_matching_company(outcome, decision, forecast, label=f"Forecast {forecast_id!r}")
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=outcome.as_of_time, dependent_recorded_at=outcome.recorded_at,
                dependency_publicly_available_at=forecast.as_of_time, dependency_recorded_at=forecast.recorded_at,
                dependent_label=f"DecisionOutcome {outcome.decision_outcome_id!r}",
                dependency_label=f"its referenced Forecast {forecast_id!r}",
            )

        for event_id in outcome.referenced_expected_event_ids:
            event = self._expected_events.get(event_id)
            if event is None:
                raise ValueError(
                    f"DecisionOutcome {outcome.decision_outcome_id!r} references expected_event_id {event_id!r} in "
                    "referenced_expected_event_ids, which does not exist"
                )
            self._require_matching_company(outcome, decision, event, label=f"ExpectedEvent {event_id!r}")
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=outcome.as_of_time, dependent_recorded_at=outcome.recorded_at,
                dependency_publicly_available_at=event.as_of_time, dependency_recorded_at=event.recorded_at,
                dependent_label=f"DecisionOutcome {outcome.decision_outcome_id!r}",
                dependency_label=f"its referenced ExpectedEvent {event_id!r}",
            )

        if outcome.later_thesis_version_id is not None:
            self._check_later_thesis_version(outcome, decision)

        self._by_id[outcome.decision_outcome_id] = outcome
        self._by_natural_key[natural_key] = outcome

    def _resolve_and_check_price_pair(self, outcome: DecisionOutcome, decision):
        if decision.security_id is None:
            raise ValueError(
                f"DecisionOutcome {outcome.decision_outcome_id!r} references price observations, but its "
                f"HumanDecision {decision.decision_id!r} has no security_id to match them against"
            )
        entry_price = self._prices.get(outcome.entry_price_observation_id)
        if entry_price is None:
            raise ValueError(
                f"DecisionOutcome {outcome.decision_outcome_id!r} references entry_price_observation_id "
                f"{outcome.entry_price_observation_id!r}, which does not exist"
            )
        horizon_price = self._prices.get(outcome.horizon_price_observation_id)
        if horizon_price is None:
            raise ValueError(
                f"DecisionOutcome {outcome.decision_outcome_id!r} references horizon_price_observation_id "
                f"{outcome.horizon_price_observation_id!r}, which does not exist"
            )
        for label, price in (("entry_price_observation_id", entry_price), ("horizon_price_observation_id", horizon_price)):
            if price.security_id != decision.security_id:
                raise ValueError(
                    f"DecisionOutcome {outcome.decision_outcome_id!r}'s {label} references PriceObservation "
                    f"{price.observation_id!r} with security_id {price.security_id!r}, which does not match its "
                    f"referenced HumanDecision {decision.decision_id!r}'s own security_id {decision.security_id!r}"
                )
        decision_date = decision.execution_context.decision_timestamp.date()
        if entry_price.trading_date > decision_date:
            raise ValueError(
                f"DecisionOutcome {outcome.decision_outcome_id!r}'s entry PriceObservation "
                f"{entry_price.observation_id!r} has trading_date ({entry_price.trading_date}) after its "
                f"decision's own decision_timestamp date ({decision_date}) -- entry cannot be priced after the "
                "decision it represents"
            )
        if horizon_price.trading_date > outcome.as_of_time.date():
            raise ValueError(
                f"DecisionOutcome {outcome.decision_outcome_id!r}'s horizon PriceObservation "
                f"{horizon_price.observation_id!r} has trading_date ({horizon_price.trading_date}) after this "
                f"outcome's own as_of_time date ({outcome.as_of_time.date()}) -- future knowledge cannot be used "
                "to populate a historical horizon"
            )
        if entry_price.trading_date >= horizon_price.trading_date:
            raise ValueError(
                f"DecisionOutcome {outcome.decision_outcome_id!r}'s entry PriceObservation trading_date "
                f"({entry_price.trading_date}) must be strictly before its horizon PriceObservation trading_date "
                f"({horizon_price.trading_date})"
            )
        if entry_price.adjustment_basis != horizon_price.adjustment_basis:
            raise ValueError(
                f"DecisionOutcome {outcome.decision_outcome_id!r}'s entry PriceObservation adjustment_basis "
                f"({entry_price.adjustment_basis!r}) does not match its horizon PriceObservation's "
                f"({horizon_price.adjustment_basis!r}) -- a return must never be computed across incompatible "
                "adjustment bases"
            )
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=outcome.as_of_time, dependent_recorded_at=outcome.recorded_at,
            dependency_publicly_available_at=entry_price.publicly_available_at, dependency_recorded_at=entry_price.recorded_at,
            dependent_label=f"DecisionOutcome {outcome.decision_outcome_id!r}",
            dependency_label=f"its referenced entry PriceObservation {entry_price.observation_id!r}",
        )
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=outcome.as_of_time, dependent_recorded_at=outcome.recorded_at,
            dependency_publicly_available_at=horizon_price.publicly_available_at, dependency_recorded_at=horizon_price.recorded_at,
            dependent_label=f"DecisionOutcome {outcome.decision_outcome_id!r}",
            dependency_label=f"its referenced horizon PriceObservation {horizon_price.observation_id!r}",
        )
        return entry_price, horizon_price

    def _check_benchmark(self, outcome: DecisionOutcome, entry_price, horizon_price) -> None:
        benchmark_entry = self._prices.get(outcome.benchmark_entry_price_observation_id)
        if benchmark_entry is None:
            raise ValueError(
                f"DecisionOutcome {outcome.decision_outcome_id!r} references "
                f"benchmark_entry_price_observation_id {outcome.benchmark_entry_price_observation_id!r}, which "
                "does not exist"
            )
        benchmark_horizon = self._prices.get(outcome.benchmark_horizon_price_observation_id)
        if benchmark_horizon is None:
            raise ValueError(
                f"DecisionOutcome {outcome.decision_outcome_id!r} references "
                f"benchmark_horizon_price_observation_id {outcome.benchmark_horizon_price_observation_id!r}, "
                "which does not exist"
            )
        for label, price in (
            ("benchmark_entry_price_observation_id", benchmark_entry),
            ("benchmark_horizon_price_observation_id", benchmark_horizon),
        ):
            if price.security_id != outcome.benchmark_security_id:
                raise ValueError(
                    f"DecisionOutcome {outcome.decision_outcome_id!r}'s {label} references PriceObservation "
                    f"{price.observation_id!r} with security_id {price.security_id!r}, which does not match its "
                    f"own benchmark_security_id {outcome.benchmark_security_id!r}"
                )
        if benchmark_entry.trading_date != entry_price.trading_date:
            raise ValueError(
                f"DecisionOutcome {outcome.decision_outcome_id!r}'s benchmark entry trading_date "
                f"({benchmark_entry.trading_date}) must equal its security entry trading_date "
                f"({entry_price.trading_date}) -- a market-relative return compares the SAME window"
            )
        if benchmark_horizon.trading_date != horizon_price.trading_date:
            raise ValueError(
                f"DecisionOutcome {outcome.decision_outcome_id!r}'s benchmark horizon trading_date "
                f"({benchmark_horizon.trading_date}) must equal its security horizon trading_date "
                f"({horizon_price.trading_date}) -- a market-relative return compares the SAME window"
            )
        if not (benchmark_entry.adjustment_basis == benchmark_horizon.adjustment_basis == entry_price.adjustment_basis):
            raise ValueError(
                f"DecisionOutcome {outcome.decision_outcome_id!r}'s benchmark PriceObservations' adjustment_basis "
                f"({benchmark_entry.adjustment_basis!r}, {benchmark_horizon.adjustment_basis!r}) must match its "
                f"security PriceObservations' adjustment_basis ({entry_price.adjustment_basis!r}) -- a security "
                "return must never be diffed against a benchmark return on an incompatible adjustment basis"
            )
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=outcome.as_of_time, dependent_recorded_at=outcome.recorded_at,
            dependency_publicly_available_at=benchmark_entry.publicly_available_at, dependency_recorded_at=benchmark_entry.recorded_at,
            dependent_label=f"DecisionOutcome {outcome.decision_outcome_id!r}",
            dependency_label=f"its referenced benchmark entry PriceObservation {benchmark_entry.observation_id!r}",
        )
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=outcome.as_of_time, dependent_recorded_at=outcome.recorded_at,
            dependency_publicly_available_at=benchmark_horizon.publicly_available_at, dependency_recorded_at=benchmark_horizon.recorded_at,
            dependent_label=f"DecisionOutcome {outcome.decision_outcome_id!r}",
            dependency_label=f"its referenced benchmark horizon PriceObservation {benchmark_horizon.observation_id!r}",
        )
        benchmark_return = benchmark_horizon.close_price / benchmark_entry.close_price - 1.0
        expected_market_relative = outcome.absolute_return - benchmark_return
        if not math.isclose(outcome.market_relative_return, expected_market_relative, rel_tol=0.0, abs_tol=_RETURN_TOLERANCE):
            raise ValueError(
                f"DecisionOutcome {outcome.decision_outcome_id!r} has market_relative_return "
                f"{outcome.market_relative_return!r}, which does not match the deterministic calculation "
                f"absolute_return - benchmark_return = {expected_market_relative!r} -- a caller-supplied "
                "market-relative return that does not match the real prices is never accepted"
            )

    @staticmethod
    def _require_matching_company(outcome: DecisionOutcome, decision, referenced, *, label: str) -> None:
        if referenced.company_id != decision.company_id:
            raise ValueError(
                f"DecisionOutcome {outcome.decision_outcome_id!r}'s referenced {label} has company_id "
                f"{referenced.company_id!r}, which does not match its HumanDecision {decision.decision_id!r}'s "
                f"own company_id {decision.company_id!r}"
            )
        referenced_security_id = getattr(referenced, "security_id", None)
        if referenced_security_id is not None and decision.security_id is not None and referenced_security_id != decision.security_id:
            raise ValueError(
                f"DecisionOutcome {outcome.decision_outcome_id!r}'s referenced {label} has security_id "
                f"{referenced_security_id!r}, which does not match its HumanDecision {decision.decision_id!r}'s "
                f"own security_id {decision.security_id!r}"
            )

    def _check_later_thesis_version(self, outcome: DecisionOutcome, decision) -> None:
        original_thesis = self._thesis_versions.get(decision.current_thesis_version_id)
        if original_thesis is None:
            raise ValueError(
                f"DecisionOutcome {outcome.decision_outcome_id!r}'s referenced HumanDecision "
                f"{decision.decision_id!r} itself references current_thesis_version_id "
                f"{decision.current_thesis_version_id!r}, which does not exist -- this should be impossible for a "
                "validly-stored HumanDecision"
            )
        later_thesis = self._thesis_versions.get(outcome.later_thesis_version_id)
        if later_thesis is None:
            raise ValueError(
                f"DecisionOutcome {outcome.decision_outcome_id!r} references later_thesis_version_id "
                f"{outcome.later_thesis_version_id!r}, which does not exist"
            )
        if later_thesis.thesis_id != original_thesis.thesis_id:
            raise ValueError(
                f"DecisionOutcome {outcome.decision_outcome_id!r}'s later_thesis_version_id "
                f"{outcome.later_thesis_version_id!r} has thesis_id {later_thesis.thesis_id!r}, which does not "
                f"match its decision's own thesis_version {original_thesis.thesis_version_id!r}'s thesis_id "
                f"{original_thesis.thesis_id!r}"
            )
        if outcome.later_thesis_version_id == decision.current_thesis_version_id:
            raise ValueError(
                f"DecisionOutcome {outcome.decision_outcome_id!r}'s later_thesis_version_id must not be the same "
                f"as its decision's own current_thesis_version_id {decision.current_thesis_version_id!r} -- it "
                "must be genuinely later, not merely re-cited"
            )
        if later_thesis.as_of_time <= original_thesis.as_of_time:
            raise ValueError(
                f"DecisionOutcome {outcome.decision_outcome_id!r}'s later_thesis_version_id "
                f"{outcome.later_thesis_version_id!r} has as_of_time ({later_thesis.as_of_time}), which is not "
                f"strictly after its decision's own thesis_version as_of_time ({original_thesis.as_of_time}) -- "
                "it must be genuinely later"
            )
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=outcome.as_of_time, dependent_recorded_at=outcome.recorded_at,
            dependency_publicly_available_at=later_thesis.as_of_time, dependency_recorded_at=later_thesis.recorded_at,
            dependent_label=f"DecisionOutcome {outcome.decision_outcome_id!r}",
            dependency_label=f"its referenced later ThesisVersion {later_thesis.thesis_version_id!r}",
        )

    def get(self, decision_outcome_id: str) -> Optional[DecisionOutcome]:
        return self._by_id.get(decision_outcome_id)

    def for_decision(self, decision_id: str) -> tuple[DecisionOutcome, ...]:
        return tuple(o for o in self._by_id.values() if o.decision_id == decision_id)
