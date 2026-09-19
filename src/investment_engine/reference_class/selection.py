"""Phase 6: deterministic reference-class matching, selection, and
outside-view statistics, per docs/ENGINE_SPEC.md §28, §81.8, §81.17. See
specification.py for the preregistered query this consumes and cases.py
for the historical case/outcome contracts.

EXPLICIT VALIDATED TYPED INPUTS -> DETERMINISTIC MATCHING -> DETERMINISTIC
STATISTICS -> TYPED SELECTION RESULT. There is deliberately no LLM/
semantic-function stage anywhere in this module. The kickoff's own §17
instruction is "use an LLM only if there is a genuinely semantic task
that cannot be represented by preregistered deterministic rules" — every
task this first Phase 6 slice performs (matching against preregistered
criteria, walking a preregistered fallback hierarchy, computing sample
size / success rate / median / dispersion) already has a complete
deterministic representation. Introducing a semantic_fn stage here, with
nothing genuinely semantic for it to do, would violate CLAUDE.md's "do
not use an agent merely because an agent can perform the task."

Cherry-picking is prevented structurally, not by process discipline
alone: `_evaluate_candidate` evaluates `MatchingCriterion.matches()`
against `HistoricalCase.matching_inputs` ONLY — a `CaseOutcome` is looked
up only AFTER a case has already passed matching, and never influences
whether it passed. There is no code path by which an outcome value could
affect inclusion, because the matching step is never given one to
inspect.
"""

from __future__ import annotations

import datetime as dt
import statistics as _statistics
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Mapping, Optional, Sequence

from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.reference_class.cases import CaseOutcomeRepository, HistoricalCaseRepository
from investment_engine.reference_class.specification import (
    ReferenceClassCandidateDefinition,
    ReferenceClassSpecification,
    ReferenceClassSpecificationRepository,
)

__all__ = [
    "ExclusionReason",
    "SelectionStatus",
    "CandidateClassResult",
    "ReferenceClassSelectionResult",
    "ReferenceClassSelectionResultRepository",
    "InMemoryReferenceClassSelectionResultRepository",
    "ReferenceClassSelector",
]

# §9: "do not choose a specific statistical dispersion estimator unless a
# simple conventional definition already exists... or the choice is
# explicit and recorded." Population standard deviation is chosen as that
# simple, conventional definition, and is recorded on every result
# (`CandidateClassResult.dispersion_definition`) rather than left
# implicit — a future methodology review may revisit this.
_DISPERSION_DEFINITION = "POPULATION_STANDARD_DEVIATION"


class ExclusionReason(Enum):
    """Every exclusion is rule-grounded and typed — never a bare drop.
    `MATCHING_INPUT_NOT_PIT_VALID` and `OUTCOME_NOT_YET_RESOLVED` are the
    two structural point-in-time gates §81.8/§6 require; `FAILS_CRITERION`
    is the ordinary "does not belong to this candidate class" outcome."""

    CASE_NOT_FOUND = "CASE_NOT_FOUND"
    MATCHING_INPUT_NOT_PIT_VALID = "MATCHING_INPUT_NOT_PIT_VALID"
    FAILS_CRITERION = "FAILS_CRITERION"
    OUTCOME_MISSING = "OUTCOME_MISSING"
    OUTCOME_NOT_YET_RESOLVED = "OUTCOME_NOT_YET_RESOLVED"


class SelectionStatus(Enum):
    """`INSUFFICIENT_REFERENCE_CLASS` is a legitimate, first-class result
    — never forced away merely because a number was wanted (§8)."""

    SELECTED = "SELECTED"
    INSUFFICIENT_REFERENCE_CLASS = "INSUFFICIENT_REFERENCE_CLASS"


@dataclass(frozen=True)
class CandidateClassResult:
    """The full, auditable outcome of evaluating ONE preregistered
    candidate — computed for EVERY candidate in the hierarchy, not only
    the one ultimately selected (§11: "sensitivity to other reasonable
    classes"). `historical_distribution` and the four statistics are
    computed by plain Python arithmetic over eligible, outcome-resolved
    cases only — never by an LLM (§9)."""

    class_id: str
    included_case_ids: tuple[str, ...]
    excluded_case_ids: tuple[str, ...]
    exclusion_reasons: Mapping[str, ExclusionReason]
    sample_size: int
    success_rate: Optional[float]
    median_outcome: Optional[float]
    dispersion: Optional[float]
    dispersion_definition: str
    historical_distribution: tuple[float, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "included_case_ids", tuple(self.included_case_ids))
        object.__setattr__(self, "excluded_case_ids", tuple(self.excluded_case_ids))
        object.__setattr__(self, "exclusion_reasons", dict(self.exclusion_reasons))
        object.__setattr__(self, "historical_distribution", tuple(self.historical_distribution))
        if self.sample_size != len(self.included_case_ids):
            raise ValueError(
                f"sample_size ({self.sample_size}) must equal len(included_case_ids) ({len(self.included_case_ids)})"
            )
        for case_id in self.excluded_case_ids:
            if case_id not in self.exclusion_reasons:
                raise ValueError(f"excluded case {case_id!r} has no entry in exclusion_reasons — every exclusion must be rule-grounded")


@dataclass(frozen=True)
class ReferenceClassSelectionResult:
    """The complete, auditable result of one preregistered selection run.
    Answers every question §12 lists: which classes were considered
    (`candidate_results`, in hierarchy order), why one was selected
    (`selection_rationale` — deterministic, never LLM free text), what
    was excluded and why (`CandidateClassResult.exclusion_reasons`),
    whether a fallback was used (`fallback_used`), and what the
    reasonable alternatives showed (the other entries in
    `candidate_results`, inspectable via `alternative_results()`)."""

    selection_result_id: str
    reference_class_query_id: str
    run_id: str
    methodology_version: str

    company_id: Optional[str]
    security_id: Optional[str]

    candidate_results: tuple[CandidateClassResult, ...]
    selected_class_id: Optional[str]
    fallback_used: bool
    status: SelectionStatus
    selection_rationale: str
    known_selection_biases: tuple[str, ...]

    as_of_time: dt.datetime
    detected_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        require_timezone_aware("as_of_time", self.as_of_time)
        require_timezone_aware("detected_at", self.detected_at)
        require_timezone_aware("ingested_at", self.ingested_at)
        require_timezone_aware("recorded_at", self.recorded_at)
        if not isinstance(self.status, SelectionStatus):
            raise ValueError(f"status must be a SelectionStatus member, got {self.status!r}")
        object.__setattr__(self, "candidate_results", tuple(self.candidate_results))
        object.__setattr__(self, "known_selection_biases", tuple(self.known_selection_biases))
        candidate_class_ids = {r.class_id for r in self.candidate_results}
        if self.status is SelectionStatus.SELECTED:
            if self.selected_class_id is None:
                raise ValueError("selected_class_id is required when status is SELECTED")
            if self.selected_class_id not in candidate_class_ids:
                raise ValueError(f"selected_class_id {self.selected_class_id!r} is not among candidate_results")
        elif self.selected_class_id is not None:
            raise ValueError("selected_class_id must be None when status is INSUFFICIENT_REFERENCE_CLASS")
        if not self.selection_rationale or not self.selection_rationale.strip():
            raise ValueError("selection_rationale must be a non-empty string")

    def candidate_result(self, class_id: str) -> Optional[CandidateClassResult]:
        for result in self.candidate_results:
            if result.class_id == class_id:
                return result
        return None

    def alternative_results(self) -> tuple[CandidateClassResult, ...]:
        return tuple(r for r in self.candidate_results if r.class_id != self.selected_class_id)

    def alternative_differs_materially(self, class_id: str, *, materiality_threshold: Optional[float]) -> Optional[bool]:
        """§11: never invent a numerical definition of "materially
        different." Returns `None` (not "immaterial") whenever no
        `materiality_threshold` is supplied, or either side's
        `success_rate` is unavailable to compare — the caller must
        explicitly supply an approved threshold to get a boolean answer
        at all. Deliberately not stored on the result itself: the
        comparison is a reporting lens over already-computed statistics,
        recomputable at any threshold without needing a new specification
        version."""
        if materiality_threshold is None or self.selected_class_id is None:
            return None
        selected = self.candidate_result(self.selected_class_id)
        alternative = self.candidate_result(class_id)
        if selected is None or alternative is None:
            return None
        if selected.success_rate is None or alternative.success_rate is None:
            return None
        return abs(selected.success_rate - alternative.success_rate) > materiality_threshold


class ReferenceClassSelectionResultRepository(ABC):
    @abstractmethod
    def add(self, result: ReferenceClassSelectionResult) -> None: ...

    @abstractmethod
    def get(self, selection_result_id: str) -> Optional[ReferenceClassSelectionResult]: ...


class InMemoryReferenceClassSelectionResultRepository(ReferenceClassSelectionResultRepository):
    """Keyed by permanent `selection_result_id` — a later, better-informed
    run against the SAME specification is always a new record, never a
    mutation, matching every Phase 5 derived-analysis-object repository.
    This is what makes "later knowledge does not alter an earlier frozen
    reference-class result" automatic."""

    def __init__(self, specifications: ReferenceClassSpecificationRepository) -> None:
        self._specifications = specifications
        self._by_id: dict[str, ReferenceClassSelectionResult] = {}

    def add(self, result: ReferenceClassSelectionResult) -> None:
        if result.selection_result_id in self._by_id:
            raise ValueError(f"selection_result_id {result.selection_result_id!r} already exists; results are permanent")
        specification = self._specifications.get(result.reference_class_query_id)
        if specification is None:
            raise ValueError(
                f"ReferenceClassSelectionResult {result.selection_result_id!r} references "
                f"reference_class_query_id {result.reference_class_query_id!r}, which does not exist"
            )
        if result.as_of_time < specification.preregistered_at:
            raise ValueError(
                f"ReferenceClassSelectionResult {result.selection_result_id!r} has as_of_time "
                f"{result.as_of_time}, which is before its own specification's preregistered_at "
                f"{specification.preregistered_at} — selection cannot occur before the specification it "
                "uses was preregistered"
            )
        self._by_id[result.selection_result_id] = result

    def get(self, selection_result_id: str) -> Optional[ReferenceClassSelectionResult]:
        return self._by_id.get(selection_result_id)


def _evaluate_candidate(
    candidate: ReferenceClassCandidateDefinition, *, candidate_case_ids: Sequence[str],
    cases: HistoricalCaseRepository, outcomes: CaseOutcomeRepository, as_of: dt.datetime,
) -> CandidateClassResult:
    included: list[str] = []
    excluded: list[str] = []
    reasons: dict[str, ExclusionReason] = {}
    successes: list[bool] = []
    metric_values: list[float] = []

    for case_id in candidate_case_ids:
        case = cases.get(case_id)
        if case is None:
            excluded.append(case_id)
            reasons[case_id] = ExclusionReason.CASE_NOT_FOUND
            continue

        # Structural PIT rule (§6): matching inputs must have been
        # knowable no later than the historical case's own event_time —
        # a later disclosure must never retroactively qualify it.
        if case.matching_input_publicly_available_at > case.event_time:
            excluded.append(case_id)
            reasons[case_id] = ExclusionReason.MATCHING_INPUT_NOT_PIT_VALID
            continue

        # Outcome-blind matching (§5): only matching_inputs are consulted.
        if not candidate.matches(case.matching_inputs):
            excluded.append(case_id)
            reasons[case_id] = ExclusionReason.FAILS_CRITERION
            continue

        outcome = outcomes.get(case_id)
        if outcome is None:
            excluded.append(case_id)
            reasons[case_id] = ExclusionReason.OUTCOME_MISSING
            continue
        if outcome.outcome_resolved_at > as_of:
            excluded.append(case_id)
            reasons[case_id] = ExclusionReason.OUTCOME_NOT_YET_RESOLVED
            continue

        included.append(case_id)
        successes.append(outcome.is_success)
        if outcome.outcome_metric_value is not None:
            metric_values.append(outcome.outcome_metric_value)

    sample_size = len(included)
    success_rate = (sum(successes) / len(successes)) if successes else None
    median_outcome = _statistics.median(metric_values) if metric_values else None
    dispersion = _statistics.pstdev(metric_values) if len(metric_values) >= 1 else None

    return CandidateClassResult(
        class_id=candidate.class_id,
        included_case_ids=tuple(included),
        excluded_case_ids=tuple(excluded),
        exclusion_reasons=reasons,
        sample_size=sample_size,
        success_rate=success_rate,
        median_outcome=median_outcome,
        dispersion=dispersion,
        dispersion_definition=_DISPERSION_DEFINITION,
        historical_distribution=tuple(sorted(metric_values)),
    )


class ReferenceClassSelector:
    """Applies a preregistered `ReferenceClassSpecification` to an
    explicit, caller-curated universe of historical case ids — never
    queries "every historical case" automatically. Walks the
    specification's own hierarchy in order; the first candidate with
    `sample_size > 0` is selected — the deterministic fallback mechanism
    §7/§81.8 calls for. If NO candidate has any eligible, outcome-resolved
    case, the result is `INSUFFICIENT_REFERENCE_CLASS` — never a forced
    selection (§8)."""

    def __init__(
        self, *, specifications: ReferenceClassSpecificationRepository,
        cases: HistoricalCaseRepository, outcomes: CaseOutcomeRepository,
        results: ReferenceClassSelectionResultRepository,
    ) -> None:
        self._specifications = specifications
        self._cases = cases
        self._outcomes = outcomes
        self._results = results

    def select(
        self, specification: ReferenceClassSpecification, *, candidate_case_ids: Sequence[str],
        as_of: dt.datetime, detected_at: dt.datetime, run_id: str,
    ) -> ReferenceClassSelectionResult:
        require_timezone_aware("as_of", as_of)
        require_timezone_aware("detected_at", detected_at)
        if as_of < specification.preregistered_at:
            raise ValueError(
                f"as_of={as_of} is before specification {specification.reference_class_query_id!r}'s own "
                f"preregistered_at={specification.preregistered_at} — selection cannot occur before the "
                "specification it uses was preregistered"
            )

        ordered_candidates = specification.candidates_by_hierarchy()
        candidate_results = tuple(
            _evaluate_candidate(
                candidate, candidate_case_ids=candidate_case_ids,
                cases=self._cases, outcomes=self._outcomes, as_of=as_of,
            )
            for candidate in ordered_candidates
        )

        selected_index: Optional[int] = None
        for index, result in enumerate(candidate_results):
            if result.sample_size > 0:
                selected_index = index
                break

        if selected_index is not None:
            selected_result = candidate_results[selected_index]
            selected_class_id = selected_result.class_id
            fallback_used = selected_index > 0
            status = SelectionStatus.SELECTED
            selection_rationale = (
                f"Selected {selected_class_id!r} (hierarchy position "
                f"{ordered_candidates[selected_index].hierarchy_position}) — the first preregistered candidate, "
                f"in fallback order, with at least one eligible, outcome-resolved historical case "
                f"(sample_size={selected_result.sample_size})."
            )
            if fallback_used:
                selection_rationale += (
                    " A fallback candidate was used because every earlier, more specific candidate in the "
                    "hierarchy had zero eligible, outcome-resolved cases."
                )
        else:
            selected_class_id = None
            fallback_used = False
            status = SelectionStatus.INSUFFICIENT_REFERENCE_CLASS
            selection_rationale = (
                "No preregistered candidate class had any eligible, outcome-resolved historical case as of "
                f"{as_of} — reporting INSUFFICIENT_REFERENCE_CLASS rather than forcing a selection."
            )

        result = ReferenceClassSelectionResult(
            selection_result_id=f"{run_id}-selection",
            reference_class_query_id=specification.reference_class_query_id,
            run_id=run_id,
            methodology_version=specification.methodology_version,
            company_id=specification.company_id,
            security_id=specification.security_id,
            candidate_results=candidate_results,
            selected_class_id=selected_class_id,
            fallback_used=fallback_used,
            status=status,
            selection_rationale=selection_rationale,
            known_selection_biases=specification.known_limitations + specification.anticipated_biases,
            as_of_time=as_of,
            detected_at=detected_at,
            ingested_at=detected_at,
            recorded_at=detected_at,
        )
        self._results.add(result)
        return result
