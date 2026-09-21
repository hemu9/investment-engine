"""`ScenarioSet` (Bull/Base/Bear), per docs/ENGINE_SPEC.md §36, §81.9,
§81.13.

Deliberately deterministic and schema-only in this slice: nothing here
runs an LLM call or proposes scenario content. A future Scenario
Builder function (§36: "Hybrid: LLM assumptions under schema, Det
valuation math/checks") would assemble a caller-curated
`ScenarioBranch` triple and hand it to `ScenarioSet`/its repository —
exactly the same "typed input, schema-validated typed output" shape
every LLM-facing role in this codebase already follows — but no such
function is built here (see the Phase 8 design note and checkpoint for
why: this slice covers only the methodology-unblocked deterministic
core).

Per docs/ENGINE_SPEC.md §77 and the approved Phase 8 design/checkpoint,
this module makes no attempt to compute a canonical valuation
methodology (ambiguity #4, `docs/IMPLEMENTATION_PLAN.md` §9) or to
decide when a range is "false precision" — `valuation_method` is
caller-asserted free text, and a degenerate (`low == high`) range is
accepted structurally; judging whether a specific range is honestly
precise is left to analyst/reviewer judgment, not enforced here as a
numeric threshold this module would have to invent.
"""

from __future__ import annotations

import datetime as dt
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.inside_outside_view.comparison import InsideOutsideComparisonRepository
from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, require_timezone_aware
from investment_engine.reference_class.selection import ReferenceClassSelectionResultRepository
from investment_engine.research.causal import CausalAnalysisRepository
from investment_engine.research.expectations import ExpectationsInterpretationRepository

__all__ = [
    "ScenarioLabel",
    "ScenarioBranch",
    "ScenarioSet",
    "ScenarioSetRepository",
    "InMemoryScenarioSetRepository",
]

# Pure floating-point-arithmetic tolerance for the probability-sums-to-1
# check -- not an economic/methodology threshold. Mirrors the exact-
# equality discipline `derive_delay_status` established in Phase 7: no
# silent fuzziness beyond what floating-point representation itself
# requires.
_PROBABILITY_SUM_TOLERANCE = 1e-9


class ScenarioLabel(Enum):
    """§36's exactly-three named branches. Closed: this is verbatim
    ENGINE_SPEC.md vocabulary ("Bull / Base / Bear scenarios"), not an
    invented enumeration."""

    BULL = "BULL"
    BASE = "BASE"
    BEAR = "BEAR"


def _require_ordered_range(name: str, value: Optional[tuple[float, float]]) -> None:
    if value is None:
        return
    if not (isinstance(value, tuple) and len(value) == 2):
        raise ValueError(f"{name} must be a (low, high) tuple or None, got {value!r}")
    low, high = value
    if not (isinstance(low, (int, float)) and isinstance(high, (int, float))):
        raise ValueError(f"{name} bounds must be numbers, got {value!r}")
    if isinstance(low, bool) or isinstance(high, bool):
        raise ValueError(f"{name} bounds must be numbers, not bool, got {value!r}")
    if not (math.isfinite(low) and math.isfinite(high)):
        raise ValueError(f"{name} bounds must be finite, got {value!r}")
    if low > high:
        raise ValueError(f"{name} low ({low}) must not be greater than high ({high})")


@dataclass(frozen=True)
class ScenarioBranch:
    """One Bull/Base/Bear branch, per §36's field list. Every numeric
    range is `Optional` — this module never fabricates a revenue/
    margin/FCF/valuation figure when the caller has none to give
    (`CLAUDE.md`: "Do not substitute fabricated values when data is
    unavailable"). `key_assumptions`/`conditions_required` are required
    non-empty: a branch asserting a probability and a valuation range
    with zero stated assumptions or resolution conditions behind it is
    not an auditable scenario (mirrors `SynthesisFinding`'s "must cite
    something" rule from Phase 5).

    `horizon_start`/`horizon_end` are this slice's answer to §81.13's
    duration-aware requirement at the per-branch level: an honest,
    optional realization window, never a forced single date. The exact
    annualization/return-comparison convention across horizons remains
    an explicitly deferred, phase-local decision (§81.13) and is not
    computed here.
    """

    scenario_branch_id: str
    label: ScenarioLabel
    probability: float

    key_assumptions: tuple[str, ...]
    conditions_required: tuple[str, ...]

    revenue_range: Optional[tuple[float, float]]
    margin_range: Optional[tuple[float, float]]
    fcf_range: Optional[tuple[float, float]]
    capital_needs: Optional[str]

    valuation_method: Optional[str]
    valuation_range: Optional[tuple[float, float]]

    horizon_start: Optional[dt.datetime]
    horizon_end: Optional[dt.datetime]

    def __post_init__(self) -> None:
        _validate_scenario_branch_invariants(self)
        object.__setattr__(self, "key_assumptions", tuple(self.key_assumptions))
        object.__setattr__(self, "conditions_required", tuple(self.conditions_required))


def _validate_scenario_branch_invariants(branch: ScenarioBranch) -> None:
    """Every canonical `ScenarioBranch` invariant, re-derived fresh from
    `branch`'s own current field values. Shared by
    `ScenarioBranch.__post_init__` and `ScenarioSet`/its repository (both
    of which re-run this over every nested branch) so a branch tampered
    via `object.__setattr__` after construction — including one nested
    inside an already-validated `ScenarioSet` — is still caught."""
    require_timezone_aware("horizon_start", branch.horizon_start)
    require_timezone_aware("horizon_end", branch.horizon_end)

    if not branch.scenario_branch_id or not branch.scenario_branch_id.strip():
        raise ValueError("scenario_branch_id must be a non-empty string")
    if not isinstance(branch.label, ScenarioLabel):
        raise ValueError(f"label must be a ScenarioLabel member, got {branch.label!r}")

    if (
        not isinstance(branch.probability, (int, float))
        or isinstance(branch.probability, bool)
        or not math.isfinite(branch.probability)
        or not (0.0 <= branch.probability <= 1.0)
    ):
        raise ValueError(f"probability must be a finite number in [0, 1], got {branch.probability!r}")

    key_assumptions = tuple(branch.key_assumptions)
    if not key_assumptions or any(not a or not a.strip() for a in key_assumptions):
        raise ValueError(f"key_assumptions must be a non-empty tuple of non-empty strings, got {branch.key_assumptions!r}")
    conditions_required = tuple(branch.conditions_required)
    if not conditions_required or any(not c or not c.strip() for c in conditions_required):
        raise ValueError(f"conditions_required must be a non-empty tuple of non-empty strings, got {branch.conditions_required!r}")

    _require_ordered_range("revenue_range", branch.revenue_range)
    _require_ordered_range("margin_range", branch.margin_range)
    _require_ordered_range("fcf_range", branch.fcf_range)
    _require_ordered_range("valuation_range", branch.valuation_range)

    if branch.capital_needs is not None and not branch.capital_needs.strip():
        raise ValueError("capital_needs must be a non-empty string when present")

    # "Show your work": a valuation_range with no stated method is an
    # unexplained number; a method with no range is a dangling label.
    # Neither is fabricated here -- both sides are simply required to be
    # present together or absent together.
    if (branch.valuation_range is None) != (branch.valuation_method is None):
        raise ValueError(
            "valuation_method and valuation_range must both be present or both be None "
            f"(got valuation_method={branch.valuation_method!r}, valuation_range={branch.valuation_range!r})"
        )
    if branch.valuation_method is not None and not branch.valuation_method.strip():
        raise ValueError("valuation_method must be a non-empty string when present")

    if branch.horizon_start is not None and branch.horizon_end is not None:
        if branch.horizon_start > branch.horizon_end:
            raise ValueError(
                f"horizon_start ({branch.horizon_start}) must not be after horizon_end ({branch.horizon_end})"
            )


@dataclass(frozen=True)
class ScenarioSet:
    """The complete Bull/Base/Bear set for one company/security, per
    §36. References its upstream inputs by id, never copies their
    fields — `causal_analysis_id` is required (a scenario set always
    has a causal chain behind it); `reference_class_selection_result_id`/
    `inside_outside_comparison_id`/`expectations_interpretation_id` are
    each `Optional` (a scenario set may legitimately exist before an
    outside view or a resolved mispricing interpretation is available).
    """

    scenario_set_id: str
    run_id: str
    methodology_version: str

    company_id: str
    security_id: Optional[str]

    causal_analysis_id: str
    reference_class_selection_result_id: Optional[str]
    inside_outside_comparison_id: Optional[str]
    expectations_interpretation_id: Optional[str]

    branches: tuple[ScenarioBranch, ScenarioBranch, ScenarioBranch]

    as_of_time: dt.datetime
    detected_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    model_name: Optional[str] = None
    model_version: Optional[str] = None
    prompt_version: Optional[str] = None
    input_hash: Optional[str] = None
    latency_ms: Optional[float] = None
    token_usage: Optional[int] = None
    cost: Optional[float] = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "branches", tuple(self.branches))
        _validate_scenario_set_invariants(self)

    def branch(self, label: ScenarioLabel) -> ScenarioBranch:
        return next(b for b in self.branches if b.label is label)


def _validate_scenario_set_invariants(scenario_set: ScenarioSet) -> None:
    """Every canonical `ScenarioSet` invariant, re-derived fresh from
    `scenario_set`'s own current field values (including re-running
    `_validate_scenario_branch_invariants` over every nested branch).
    Shared by `ScenarioSet.__post_init__` and
    `InMemoryScenarioSetRepository.add()` so a set -- or any branch
    nested inside it -- tampered via `object.__setattr__` after
    construction is still caught at storage time, not only at
    construction time."""
    require_timezone_aware("as_of_time", scenario_set.as_of_time)
    require_timezone_aware("detected_at", scenario_set.detected_at)
    require_timezone_aware("ingested_at", scenario_set.ingested_at)
    require_timezone_aware("recorded_at", scenario_set.recorded_at)

    if not scenario_set.scenario_set_id or not scenario_set.scenario_set_id.strip():
        raise ValueError("scenario_set_id must be a non-empty string")
    if not scenario_set.company_id or not scenario_set.company_id.strip():
        raise ValueError("company_id must be a non-empty string")
    if not scenario_set.causal_analysis_id or not scenario_set.causal_analysis_id.strip():
        raise ValueError("causal_analysis_id must be a non-empty string")

    branches = tuple(scenario_set.branches)
    if len(branches) != 3:
        raise ValueError(f"branches must contain exactly 3 entries (BULL, BASE, BEAR), got {len(branches)}")
    for branch in branches:
        if not isinstance(branch, ScenarioBranch):
            raise ValueError(f"every entry in branches must be a ScenarioBranch, got {type(branch).__name__}")
        _validate_scenario_branch_invariants(branch)

    labels = [b.label for b in branches]
    if sorted(labels, key=lambda label: label.value) != sorted(ScenarioLabel, key=lambda label: label.value):
        raise ValueError(
            f"branches must cover exactly one BULL, one BASE and one BEAR entry, got labels {[l.value for l in labels]}"
        )

    probability_sum = sum(b.probability for b in branches)
    if not math.isclose(probability_sum, 1.0, rel_tol=0.0, abs_tol=_PROBABILITY_SUM_TOLERANCE):
        raise ValueError(
            f"branch probabilities must sum to 1 (within {_PROBABILITY_SUM_TOLERANCE}), got {probability_sum} "
            f"from {[(b.label.value, b.probability) for b in branches]}"
        )


class ScenarioSetRepository(ABC):
    @abstractmethod
    def add(self, scenario_set: ScenarioSet) -> None: ...

    @abstractmethod
    def get(self, scenario_set_id: str) -> Optional[ScenarioSet]: ...


class InMemoryScenarioSetRepository(ScenarioSetRepository):
    """Keyed by permanent `scenario_set_id` -- scenario sets are
    permanent facts about what was assumed at the time, never mutated;
    a revised view is a new set. `add()` independently re-validates
    every invariant `__post_init__` already checked (never trusting
    construction-time validation alone), and independently re-verifies
    every referenced upstream record: existence, `company_id` exact /
    `security_id` Optional-tolerant match, and point-in-time ordering."""

    def __init__(
        self,
        *,
        causal_analyses: CausalAnalysisRepository,
        reference_class_selection_results: ReferenceClassSelectionResultRepository,
        inside_outside_comparisons: InsideOutsideComparisonRepository,
        expectations_interpretations: ExpectationsInterpretationRepository,
    ) -> None:
        self._causal_analyses = causal_analyses
        self._reference_class_selection_results = reference_class_selection_results
        self._inside_outside_comparisons = inside_outside_comparisons
        self._expectations_interpretations = expectations_interpretations
        self._by_id: dict[str, ScenarioSet] = {}

    def add(self, scenario_set: ScenarioSet) -> None:
        if scenario_set.scenario_set_id in self._by_id:
            raise ValueError(f"scenario_set_id {scenario_set.scenario_set_id!r} already exists; scenario sets are permanent")

        _validate_scenario_set_invariants(scenario_set)

        causal_analysis = self._causal_analyses.get(scenario_set.causal_analysis_id)
        if causal_analysis is None:
            raise ValueError(
                f"ScenarioSet {scenario_set.scenario_set_id!r} references causal_analysis_id "
                f"{scenario_set.causal_analysis_id!r}, which does not exist"
            )
        self._require_matching_entity(scenario_set, causal_analysis, label="CausalAnalysis")
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=scenario_set.as_of_time, dependent_recorded_at=scenario_set.recorded_at,
            dependency_publicly_available_at=causal_analysis.as_of_time, dependency_recorded_at=causal_analysis.recorded_at,
            dependent_label=f"ScenarioSet {scenario_set.scenario_set_id!r}",
            dependency_label=f"its referenced CausalAnalysis {causal_analysis.analysis_id!r}",
        )

        if scenario_set.reference_class_selection_result_id is not None:
            rc_result = self._reference_class_selection_results.get(scenario_set.reference_class_selection_result_id)
            if rc_result is None:
                raise ValueError(
                    f"ScenarioSet {scenario_set.scenario_set_id!r} references reference_class_selection_result_id "
                    f"{scenario_set.reference_class_selection_result_id!r}, which does not exist"
                )
            self._require_matching_entity(scenario_set, rc_result, label="ReferenceClassSelectionResult")
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=scenario_set.as_of_time, dependent_recorded_at=scenario_set.recorded_at,
                dependency_publicly_available_at=rc_result.as_of_time, dependency_recorded_at=rc_result.recorded_at,
                dependent_label=f"ScenarioSet {scenario_set.scenario_set_id!r}",
                dependency_label=f"its referenced ReferenceClassSelectionResult {rc_result.selection_result_id!r}",
            )

        if scenario_set.inside_outside_comparison_id is not None:
            comparison = self._inside_outside_comparisons.get(scenario_set.inside_outside_comparison_id)
            if comparison is None:
                raise ValueError(
                    f"ScenarioSet {scenario_set.scenario_set_id!r} references inside_outside_comparison_id "
                    f"{scenario_set.inside_outside_comparison_id!r}, which does not exist"
                )
            self._require_matching_entity(scenario_set, comparison, label="InsideOutsideComparison")
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=scenario_set.as_of_time, dependent_recorded_at=scenario_set.recorded_at,
                dependency_publicly_available_at=comparison.as_of_time, dependency_recorded_at=comparison.recorded_at,
                dependent_label=f"ScenarioSet {scenario_set.scenario_set_id!r}",
                dependency_label=f"its referenced InsideOutsideComparison {comparison.comparison_id!r}",
            )

        if scenario_set.expectations_interpretation_id is not None:
            interpretation = self._expectations_interpretations.get(scenario_set.expectations_interpretation_id)
            if interpretation is None:
                raise ValueError(
                    f"ScenarioSet {scenario_set.scenario_set_id!r} references expectations_interpretation_id "
                    f"{scenario_set.expectations_interpretation_id!r}, which does not exist"
                )
            self._require_matching_entity(scenario_set, interpretation, label="ExpectationsInterpretation")
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=scenario_set.as_of_time, dependent_recorded_at=scenario_set.recorded_at,
                dependency_publicly_available_at=interpretation.as_of_time, dependency_recorded_at=interpretation.recorded_at,
                dependent_label=f"ScenarioSet {scenario_set.scenario_set_id!r}",
                dependency_label=f"its referenced ExpectationsInterpretation {interpretation.interpretation_id!r}",
            )

        self._by_id[scenario_set.scenario_set_id] = scenario_set

    @staticmethod
    def _require_matching_entity(scenario_set: ScenarioSet, referenced, *, label: str) -> None:
        referenced_company_id = getattr(referenced, "company_id", None)
        if referenced_company_id is not None and referenced_company_id != scenario_set.company_id:
            raise ValueError(
                f"ScenarioSet {scenario_set.scenario_set_id!r} has company_id {scenario_set.company_id!r}, which "
                f"does not match its referenced {label}'s company_id {referenced_company_id!r}"
            )
        referenced_security_id = getattr(referenced, "security_id", None)
        if referenced_security_id is not None and scenario_set.security_id is not None and referenced_security_id != scenario_set.security_id:
            raise ValueError(
                f"ScenarioSet {scenario_set.scenario_set_id!r} has security_id {scenario_set.security_id!r}, which "
                f"does not match its referenced {label}'s security_id {referenced_security_id!r}"
            )

    def get(self, scenario_set_id: str) -> Optional[ScenarioSet]:
        return self._by_id.get(scenario_set_id)
