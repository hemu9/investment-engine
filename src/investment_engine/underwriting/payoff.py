"""`PayoffAssessment`, per
docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md §5
(approved for this slice; the full classifier decision procedure
remains unapproved).

Payoff asymmetry (ENGINE_SPEC.md §35: "How attractive is the outcome
distribution if the thesis is correct?") is treated here as an
explicit, auditable QUALITATIVE judgment, never a numeric formula: this
module introduces no expected-value calculation, no asymmetry ratio,
and no threshold on `valuation_range` width.

Audit finding (see the RFC's own audit record): earlier revisions of
this module's documentation asserted "BASE is the fixed reference
point" for judging asymmetry. ENGINE_SPEC.md §35/§36 establishes no
such convention -- it names Bull/Base/Bear as scenario labels and
requires a `valuation_range` on each, but nowhere designates a
reference point for comparison. That claim has been withdrawn and is
not replaced by any other reference-point methodology here; this
module does not require, and never enforces, that asymmetry be judged
relative to any one particular branch. What IS enforced -- unaffected
by the withdrawal -- is that a determinate judgment must be grounded in
ALL THREE branches' real `valuation_range`s (see below); whichever
comparison an analyst actually draws among them is exercised through
`rationale` and is not fixed by this module.

What IS deterministic, and enforced by `InMemoryPayoffAssessmentRepository
.add()` rather than left to caller discipline, is the EVIDENTIARY FLOOR:
a caller may always assert `INDETERMINATE_INSUFFICIENT_EVIDENCE` (a
genuinely uncertain judgment is always legitimate), but may assert
`FAVORABLE_ASYMMETRY` or `SYMMETRIC_OR_UNFAVORABLE` only when (a) every
one of the referenced ScenarioSet's three branches actually has a
populated `valuation_range`, and (b) a real `ScenarioCompletenessAssessment`
for that same `scenario_set_id` is cited. Missing either prerequisite
does not silently downgrade the caller's asserted state to
INDETERMINATE -- it is rejected outright (`ValueError`), so a caller
can never construct a determinate-looking record the evidence does not
support; this mirrors every other repository in this codebase raising
on a violated invariant rather than coercing the input.

Branch citations are resolved by `ScenarioLabel` (BULL/BASE/BEAR), the
one branch identifier `ScenarioSet` itself structurally guarantees is
unique (exactly one branch per label) -- never by the caller-supplied
`scenario_branch_id` string alone, which `ScenarioSet` does not
guarantee is unique across, or even within, a scenario set. A citation
naming a `scenario_branch_id`/`valuation_range` that does not exactly
match the real branch at that label, in the real referenced
`ScenarioSet`, is rejected at `add()` time -- the `scenario_branch_id`
field exists purely as a redundant, cross-checked audit value, never as
the lookup key.
"""

from __future__ import annotations

import datetime as dt
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Mapping, Optional

from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, require_timezone_aware
from investment_engine.underwriting.completeness import ScenarioCompletenessAssessmentRepository
from investment_engine.underwriting.scenarios import ScenarioLabel, ScenarioSetRepository


def _require_valuation_range(value: tuple[float, float]) -> None:
    """Same ordered-numeric-range check `ScenarioBranch.valuation_range`
    itself already enforces -- re-derived locally rather than importing
    `scenarios.py`'s module-private helper, so this module owns its own
    validation independent of that module's internal structure."""
    if not (isinstance(value, tuple) and len(value) == 2):
        raise ValueError(f"valuation_range must be a (low, high) tuple, got {value!r}")
    low, high = value
    if not (isinstance(low, (int, float)) and isinstance(high, (int, float))) or isinstance(low, bool) or isinstance(high, bool):
        raise ValueError(f"valuation_range bounds must be numbers, got {value!r}")
    if not (math.isfinite(low) and math.isfinite(high)):
        raise ValueError(f"valuation_range bounds must be finite, got {value!r}")
    if low > high:
        raise ValueError(f"valuation_range low ({low}) must not be greater than high ({high})")

__all__ = [
    "PayoffState",
    "BranchValuationCitation",
    "PayoffAssessment",
    "PayoffAssessmentRepository",
    "InMemoryPayoffAssessmentRepository",
]


class PayoffState(Enum):
    """Three distinct states, per the RFC's own adversarial-review
    finding: a binary favorable/unfavorable `PayoffState` hides a real,
    honest third case (insufficient evidence to judge at all).
    `INDETERMINATE_INSUFFICIENT_EVIDENCE` is never a default fallback
    silently substituted for a missing judgment -- it is the only state
    a caller may legitimately assert when the deterministic prerequisites
    below are not met, and remains available even when they are (a
    reviewer may always honestly decline to judge)."""

    FAVORABLE_ASYMMETRY = "FAVORABLE_ASYMMETRY"
    SYMMETRIC_OR_UNFAVORABLE = "SYMMETRIC_OR_UNFAVORABLE"
    INDETERMINATE_INSUFFICIENT_EVIDENCE = "INDETERMINATE_INSUFFICIENT_EVIDENCE"


@dataclass(frozen=True)
class BranchValuationCitation:
    """One branch's `valuation_range`, as cited by a `PayoffAssessment`.
    `scenario_branch_id` is carried for audit only -- see module
    docstring for why it is never trusted as a lookup key on its own;
    `InMemoryPayoffAssessmentRepository.add()` independently verifies it
    against the real, resolved `ScenarioSet`."""

    scenario_branch_id: str
    valuation_range: tuple[float, float]

    def __post_init__(self) -> None:
        _validate_branch_valuation_citation_invariants(self)


def _validate_branch_valuation_citation_invariants(citation: BranchValuationCitation) -> None:
    if not citation.scenario_branch_id or not citation.scenario_branch_id.strip():
        raise ValueError("scenario_branch_id must be a non-empty string")
    _require_valuation_range(citation.valuation_range)


@dataclass(frozen=True)
class PayoffAssessment:
    """One point-in-time payoff-asymmetry judgment for a `ScenarioSet`,
    per RFC §5. Multiple assessments may reference the same
    `scenario_set_id` over time (a re-judgment as new evidence arrives is
    not a correction to a prior one), matching
    `ScenarioCompletenessAssessment`'s own append-only-per-scenario-set
    convention -- this module does not enforce "at most one assessment
    per scenario set."

    `rationale` is required non-empty regardless of `state` -- an
    honest "insufficient evidence because the BEAR branch has no
    valuation_range" is exactly as much a reasoned conclusion as a
    determinate judgment, and neither may be silently blank.

    No model/run provenance fields (`model_name` etc.): like
    `ScenarioCompletenessAssessment`, this is an analyst/reviewer
    judgment record, not a semantic-function output.
    """

    payoff_assessment_id: str
    scenario_set_id: str

    state: PayoffState
    compared_branch_valuation_ranges: Mapping[ScenarioLabel, BranchValuationCitation]
    scenario_completeness_assessment_id: Optional[str]
    rationale: str

    as_of_time: dt.datetime
    detected_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "compared_branch_valuation_ranges", MappingProxyType(dict(self.compared_branch_valuation_ranges))
        )
        _validate_payoff_assessment_invariants(self)


def _validate_payoff_assessment_invariants(assessment: PayoffAssessment) -> None:
    """Every LOCAL (construction-time-checkable) `PayoffAssessment`
    invariant, re-derived fresh from `assessment`'s own current field
    values. Shared by `__post_init__` and the repository's `add()` so a
    tampered instance is still caught at storage time. Does NOT check
    anything requiring the real referenced `ScenarioSet`/
    `ScenarioCompletenessAssessment` -- that cross-referential check is
    `InMemoryPayoffAssessmentRepository.add()`'s job alone, since a bare
    dataclass has no repository access."""
    require_timezone_aware("as_of_time", assessment.as_of_time)
    require_timezone_aware("detected_at", assessment.detected_at)
    require_timezone_aware("ingested_at", assessment.ingested_at)
    require_timezone_aware("recorded_at", assessment.recorded_at)

    if not assessment.payoff_assessment_id or not assessment.payoff_assessment_id.strip():
        raise ValueError("payoff_assessment_id must be a non-empty string")
    if not assessment.scenario_set_id or not assessment.scenario_set_id.strip():
        raise ValueError("scenario_set_id must be a non-empty string")
    if not isinstance(assessment.state, PayoffState):
        raise ValueError(f"state must be a PayoffState member, got {assessment.state!r}")
    if not assessment.rationale or not assessment.rationale.strip():
        raise ValueError("rationale must be a non-empty string")

    citations = assessment.compared_branch_valuation_ranges
    for label, citation in citations.items():
        if not isinstance(label, ScenarioLabel):
            raise ValueError(f"compared_branch_valuation_ranges keys must be ScenarioLabel members, got {label!r}")
        if not isinstance(citation, BranchValuationCitation):
            raise ValueError(
                f"compared_branch_valuation_ranges values must be BranchValuationCitation, got {type(citation).__name__}"
            )
        _validate_branch_valuation_citation_invariants(citation)

    if assessment.scenario_completeness_assessment_id is not None and not assessment.scenario_completeness_assessment_id.strip():
        raise ValueError("scenario_completeness_assessment_id must be a non-empty string when present")

    if assessment.state is not PayoffState.INDETERMINATE_INSUFFICIENT_EVIDENCE:
        missing_labels = set(ScenarioLabel) - set(citations)
        if missing_labels:
            raise ValueError(
                f"PayoffAssessment {assessment.payoff_assessment_id!r} asserts {assessment.state.value}, which "
                "requires all three branches (BULL, BASE, BEAR) to be cited in compared_branch_valuation_ranges; "
                f"missing {sorted(l.value for l in missing_labels)}"
            )
        if assessment.scenario_completeness_assessment_id is None:
            raise ValueError(
                f"PayoffAssessment {assessment.payoff_assessment_id!r} asserts {assessment.state.value}, which "
                "requires a scenario_completeness_assessment_id -- a determinate payoff judgment cannot be made "
                "without an on-file completeness/omitted-risk review"
            )


class PayoffAssessmentRepository(ABC):
    @abstractmethod
    def add(self, assessment: PayoffAssessment) -> None: ...

    @abstractmethod
    def get(self, payoff_assessment_id: str) -> Optional[PayoffAssessment]: ...

    @abstractmethod
    def for_scenario_set(self, scenario_set_id: str) -> tuple[PayoffAssessment, ...]: ...


class InMemoryPayoffAssessmentRepository(PayoffAssessmentRepository):
    """Keyed by permanent `payoff_assessment_id`. `add()` independently
    re-validates every local invariant `__post_init__` already checked,
    then independently re-verifies:

      - the referenced `ScenarioSet` exists and point-in-time precedes
        this assessment;
      - for a determinate `state`, every cited branch's
        `scenario_branch_id`/`valuation_range` EXACTLY matches the real
        branch at that label in the real, resolved `ScenarioSet` --
        never trusting the caller's citation at face value;
      - for a determinate `state`, the cited
        `scenario_completeness_assessment_id` resolves to a real
        `ScenarioCompletenessAssessment` whose own `scenario_set_id`
        matches this assessment's `scenario_set_id`, and that it
        point-in-time precedes this assessment.

    A caller attempting to tamper a stored instance via
    `object.__setattr__` after construction is still caught, since every
    check above is re-run fresh from the object's current field values,
    not cached from construction time.
    """

    def __init__(
        self, *, scenario_sets: ScenarioSetRepository, completeness_assessments: ScenarioCompletenessAssessmentRepository,
    ) -> None:
        self._scenario_sets = scenario_sets
        self._completeness_assessments = completeness_assessments
        self._by_id: dict[str, PayoffAssessment] = {}

    def add(self, assessment: PayoffAssessment) -> None:
        if assessment.payoff_assessment_id in self._by_id:
            raise ValueError(
                f"payoff_assessment_id {assessment.payoff_assessment_id!r} already exists; payoff assessments are permanent"
            )

        _validate_payoff_assessment_invariants(assessment)

        scenario_set = self._scenario_sets.get(assessment.scenario_set_id)
        if scenario_set is None:
            raise ValueError(
                f"PayoffAssessment {assessment.payoff_assessment_id!r} references scenario_set_id "
                f"{assessment.scenario_set_id!r}, which does not exist"
            )
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=assessment.as_of_time, dependent_recorded_at=assessment.recorded_at,
            dependency_publicly_available_at=scenario_set.as_of_time, dependency_recorded_at=scenario_set.recorded_at,
            dependent_label=f"PayoffAssessment {assessment.payoff_assessment_id!r}",
            dependency_label=f"its referenced ScenarioSet {scenario_set.scenario_set_id!r}",
        )

        for label, citation in assessment.compared_branch_valuation_ranges.items():
            real_branch = scenario_set.branch(label)
            if citation.scenario_branch_id != real_branch.scenario_branch_id:
                raise ValueError(
                    f"PayoffAssessment {assessment.payoff_assessment_id!r} cites scenario_branch_id "
                    f"{citation.scenario_branch_id!r} for {label.value}, but its referenced ScenarioSet "
                    f"{scenario_set.scenario_set_id!r}'s real {label.value} branch has scenario_branch_id "
                    f"{real_branch.scenario_branch_id!r}"
                )
            if citation.valuation_range != real_branch.valuation_range:
                raise ValueError(
                    f"PayoffAssessment {assessment.payoff_assessment_id!r} cites valuation_range "
                    f"{citation.valuation_range!r} for {label.value}, but its referenced ScenarioSet "
                    f"{scenario_set.scenario_set_id!r}'s real {label.value} branch has valuation_range "
                    f"{real_branch.valuation_range!r}"
                )

        if assessment.state is not PayoffState.INDETERMINATE_INSUFFICIENT_EVIDENCE:
            for label in ScenarioLabel:
                if scenario_set.branch(label).valuation_range is None:
                    raise ValueError(
                        f"PayoffAssessment {assessment.payoff_assessment_id!r} asserts {assessment.state.value}, but "
                        f"its referenced ScenarioSet {scenario_set.scenario_set_id!r}'s {label.value} branch has no "
                        "valuation_range -- a determinate payoff judgment requires all three branches to carry one"
                    )

            completeness_assessment = self._completeness_assessments.get(assessment.scenario_completeness_assessment_id)
            if completeness_assessment is None:
                raise ValueError(
                    f"PayoffAssessment {assessment.payoff_assessment_id!r} references "
                    f"scenario_completeness_assessment_id {assessment.scenario_completeness_assessment_id!r}, which "
                    "does not exist"
                )
            if completeness_assessment.scenario_set_id != assessment.scenario_set_id:
                raise ValueError(
                    f"PayoffAssessment {assessment.payoff_assessment_id!r}'s cited ScenarioCompletenessAssessment "
                    f"{completeness_assessment.completeness_assessment_id!r} has scenario_set_id "
                    f"{completeness_assessment.scenario_set_id!r}, which does not match this assessment's own "
                    f"scenario_set_id {assessment.scenario_set_id!r}"
                )
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=assessment.as_of_time, dependent_recorded_at=assessment.recorded_at,
                dependency_publicly_available_at=completeness_assessment.as_of_time,
                dependency_recorded_at=completeness_assessment.recorded_at,
                dependent_label=f"PayoffAssessment {assessment.payoff_assessment_id!r}",
                dependency_label=f"its referenced ScenarioCompletenessAssessment "
                f"{completeness_assessment.completeness_assessment_id!r}",
            )

        self._by_id[assessment.payoff_assessment_id] = assessment

    def get(self, payoff_assessment_id: str) -> Optional[PayoffAssessment]:
        return self._by_id.get(payoff_assessment_id)

    def for_scenario_set(self, scenario_set_id: str) -> tuple[PayoffAssessment, ...]:
        return tuple(a for a in self._by_id.values() if a.scenario_set_id == scenario_set_id)
