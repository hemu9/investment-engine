"""The §29 inside-view/outside-view comparison's typed output contract,
per docs/ENGINE_SPEC.md §29, §33.7, §81.18. See comparator.py for the
role itself; this module is the schema only.

§29's core principle, made structural: `INSIDE_VIEW` is an existing,
already-persisted Phase 5 `ResearchSynthesis` (§33.5), referenced by its
`synthesis_id`; `OUTSIDE_VIEW` is an existing, already-persisted Phase 6
`ReferenceClassSelectionResult` (§28, §81.8), referenced by its
`selection_result_id`. This comparison NEVER copies, recomputes, or
restates either source record's underlying reasoning, findings,
disagreements, statistics, or exclusion reasons — it only references
them by id and cites their already-computed content. It does not
recompute the outside view's semantic meaning either: the exact
`ReferenceClassSpecification` a `ReferenceClassSelectionResult`
references via `reference_class_query_id` is resolved deterministically
(never selected, substituted, invented, or altered by this role or by
any model output) purely to interpret the outside view's
`reference_question`/`outcome_definition`/`success_definition`/
`success_rule_id`/`outcome_horizon_description`/`outcome_resolution_rule`
— that specification's own fields are never persisted onto this record.

`comparison_state = INSUFFICIENT_REFERENCE_CLASS` is a DETERMINISTIC
pass-through of the outside view's own already-determined
`ReferenceClassSelectionResult.status` — never independently inferred,
never upgraded to `AGREEMENT`/`DISAGREEMENT`, and never produced by a
model call (there is nothing to compare when the outside view itself
found no eligible historical case). `AGREEMENT`/`DISAGREEMENT` are the
only two states the narrow §33.7 semantic comparator role may ever
produce.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, require_timezone_aware
from investment_engine.reference_class import ReferenceClassSelectionResultRepository, ReferenceClassSpecificationRepository, SelectionStatus
from investment_engine.research import ResearchSynthesisRepository

__all__ = [
    "ComparisonState",
    "ComparisonDisagreement",
    "InsideOutsideComparison",
    "InsideOutsideComparisonRepository",
    "InMemoryInsideOutsideComparisonRepository",
]


class ComparisonState(Enum):
    """`INSUFFICIENT_REFERENCE_CLASS` is determined SOLELY by the
    referenced `ReferenceClassSelectionResult.status` (§81.18) — the
    §33.7 comparator role never produces this value itself; it may only
    ever return `AGREEMENT` or `DISAGREEMENT`."""

    AGREEMENT = "AGREEMENT"
    DISAGREEMENT = "DISAGREEMENT"
    INSUFFICIENT_REFERENCE_CLASS = "INSUFFICIENT_REFERENCE_CLASS"


@dataclass(frozen=True)
class ComparisonDisagreement:
    """One preserved, unresolved tension between the inside view and the
    outside view — never a resolution. §29: "each cites a specific
    inside-view finding/edge id and a specific outside-view candidate-
    class/statistic, never freestanding prose." `inside_reference_id`
    must be a real id already on the referenced `ResearchSynthesis`
    (its own `synthesis_id`, a `SynthesisFinding.finding_id`, or a
    `SynthesisDisagreement.disagreement_id`); `outside_reference_id` must
    be a real id already on the referenced `ReferenceClassSelectionResult`
    /its resolved `ReferenceClassSpecification` (the result's own
    `selection_result_id`, a `CandidateClassResult.class_id`, the
    specification's `reference_class_query_id`, or its `success_rule_id`)
    — both membership checks are enforced by `comparator.py` before this
    object is ever constructed, and re-verified at repository storage
    (defense-in-depth)."""

    disagreement_id: str
    description: str
    inside_reference_id: str
    outside_reference_id: str

    def __post_init__(self) -> None:
        if not self.description or not self.description.strip():
            raise ValueError("description must be a non-empty string")
        if not self.inside_reference_id or not self.inside_reference_id.strip():
            raise ValueError("inside_reference_id must be a non-empty string")
        if not self.outside_reference_id or not self.outside_reference_id.strip():
            raise ValueError("outside_reference_id must be a non-empty string")


@dataclass(frozen=True)
class InsideOutsideComparison:
    """The complete §29 comparison record, per the `INSIDE_OUTSIDE_COMPARISON`
    typed output contract. References its two source records by id only
    — `research_synthesis_id`/`reference_class_selection_result_id` — and
    never carries a duplicated finding, statistic, or exclusion reason of
    its own. `company_id` is always populated from the referenced
    `ResearchSynthesis` (a causal thesis is always company-specific);
    `security_id` may be `None`, matching `ResearchSynthesis` itself.

    Model metadata (`model_name`/`model_version`/`prompt_version`/
    `input_hash`) is present if and only if `comparison_state` is
    `AGREEMENT` or `DISAGREEMENT` — the one narrow path the §33.7
    comparator role actually runs on. It is always absent for
    `INSUFFICIENT_REFERENCE_CLASS`, which is a deterministic pass-through
    with no model call (§29, §81.18).
    """

    comparison_id: str
    run_id: str
    methodology_version: str

    company_id: str
    security_id: Optional[str]

    research_synthesis_id: str
    reference_class_selection_result_id: str

    comparison_state: ComparisonState
    rationale: str
    disagreements: tuple[ComparisonDisagreement, ...]
    unresolved_questions: tuple[str, ...]

    # §29: "exact set of ids, drawn only from the two referenced records,
    # actually cited by rationale/disagreements." Fine-grained ids only
    # (finding_id/disagreement_id/class_id/reference_class_query_id/
    # success_rule_id) — the two top-level record ids already have their
    # own dedicated fields above and are not duplicated here.
    grounded_source_ids: tuple[str, ...]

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
        require_timezone_aware("as_of_time", self.as_of_time)
        require_timezone_aware("detected_at", self.detected_at)
        require_timezone_aware("ingested_at", self.ingested_at)
        require_timezone_aware("recorded_at", self.recorded_at)
        if not isinstance(self.comparison_state, ComparisonState):
            raise ValueError(f"comparison_state must be a ComparisonState member, got {self.comparison_state!r}")
        if not self.company_id or not self.company_id.strip():
            raise ValueError("company_id must be a non-empty string")
        if not self.research_synthesis_id or not self.research_synthesis_id.strip():
            raise ValueError("research_synthesis_id must be a non-empty string")
        if not self.reference_class_selection_result_id or not self.reference_class_selection_result_id.strip():
            raise ValueError("reference_class_selection_result_id must be a non-empty string")
        if not self.rationale or not self.rationale.strip():
            raise ValueError("rationale must be a non-empty string")

        object.__setattr__(self, "disagreements", tuple(self.disagreements))
        object.__setattr__(self, "unresolved_questions", tuple(self.unresolved_questions))
        object.__setattr__(self, "grounded_source_ids", tuple(self.grounded_source_ids))

        # §29/§81.18: AGREEMENT/DISAGREEMENT describe only the relationship
        # between the two views -- exact biconditional between state and
        # whether any disagreement is actually recorded, so a state can
        # never silently drift from what it is backed by.
        if self.comparison_state is ComparisonState.DISAGREEMENT and not self.disagreements:
            raise ValueError("comparison_state=DISAGREEMENT requires at least one recorded disagreement")
        if self.comparison_state is not ComparisonState.DISAGREEMENT and self.disagreements:
            raise ValueError(f"comparison_state={self.comparison_state.value} must not carry any disagreements")

        # §29/§81.18: INSUFFICIENT_REFERENCE_CLASS is a deterministic
        # pass-through -- no model call occurs, so no model metadata may
        # be attached. AGREEMENT/DISAGREEMENT are only ever produced BY
        # the §33.7 semantic comparator role, so model metadata must be
        # present -- this exact biconditional is what makes "which path
        # actually ran" auditable from the record alone, never inferred.
        model_metadata_present = self.model_name is not None or self.model_version is not None or self.prompt_version is not None or self.input_hash is not None
        if self.comparison_state is ComparisonState.INSUFFICIENT_REFERENCE_CLASS and model_metadata_present:
            raise ValueError(
                "comparison_state=INSUFFICIENT_REFERENCE_CLASS is a deterministic pass-through and must not carry "
                "model_name/model_version/prompt_version/input_hash -- no model call occurs on this path (§29, §81.18)"
            )
        if self.comparison_state is not ComparisonState.INSUFFICIENT_REFERENCE_CLASS and not (
            self.model_name is not None and self.model_version is not None and self.prompt_version is not None and self.input_hash is not None
        ):
            raise ValueError(
                f"comparison_state={self.comparison_state.value} requires model_name, model_version, "
                "prompt_version, and input_hash to all be present -- the §33.7 comparator role must have "
                "actually run to produce AGREEMENT/DISAGREEMENT"
            )


class InsideOutsideComparisonRepository(ABC):
    @abstractmethod
    def add(self, comparison: InsideOutsideComparison) -> None: ...

    @abstractmethod
    def get(self, comparison_id: str) -> Optional[InsideOutsideComparison]: ...


class InMemoryInsideOutsideComparisonRepository(InsideOutsideComparisonRepository):
    """Keyed by permanent `comparison_id` — comparisons are permanent,
    matching every other derived-analysis-object repository in this
    codebase. `add()` independently re-verifies, against the ACTUAL
    referenced records (never trusting a copied id/company_id/security_id/
    timestamp from model output or the caller alone, §81.18): both source
    records exist; the resolved `ReferenceClassSpecification` (via the
    result's own `reference_class_query_id`) exists; entity/security
    correspondence across all three; point-in-time integrity against both
    source records; and that `comparison_state` is an exact biconditional
    of the referenced `ReferenceClassSelectionResult.status` (never an
    independently-inferred or upgraded `INSUFFICIENT_REFERENCE_CLASS`
    determination)."""

    def __init__(
        self, *, syntheses: ResearchSynthesisRepository,
        specifications: ReferenceClassSpecificationRepository, results: ReferenceClassSelectionResultRepository,
    ) -> None:
        self._syntheses = syntheses
        self._specifications = specifications
        self._results = results
        self._by_id: dict[str, InsideOutsideComparison] = {}

    def add(self, comparison: InsideOutsideComparison) -> None:
        if comparison.comparison_id in self._by_id:
            raise ValueError(f"comparison_id {comparison.comparison_id!r} already exists; comparisons are permanent")

        synthesis = self._syntheses.get(comparison.research_synthesis_id)
        if synthesis is None:
            raise ValueError(
                f"InsideOutsideComparison {comparison.comparison_id!r} references research_synthesis_id "
                f"{comparison.research_synthesis_id!r}, which does not exist"
            )
        result = self._results.get(comparison.reference_class_selection_result_id)
        if result is None:
            raise ValueError(
                f"InsideOutsideComparison {comparison.comparison_id!r} references "
                f"reference_class_selection_result_id {comparison.reference_class_selection_result_id!r}, which "
                "does not exist"
            )
        specification = self._specifications.get(result.reference_class_query_id)
        if specification is None:
            raise ValueError(
                f"InsideOutsideComparison {comparison.comparison_id!r}'s referenced ReferenceClassSelectionResult "
                f"{result.selection_result_id!r} itself references reference_class_query_id "
                f"{result.reference_class_query_id!r}, which does not exist"
            )

        if synthesis.company_id != comparison.company_id:
            raise ValueError(
                f"InsideOutsideComparison {comparison.comparison_id!r} has company_id {comparison.company_id!r}, "
                f"which does not match its referenced ResearchSynthesis {synthesis.synthesis_id!r}'s company_id "
                f"{synthesis.company_id!r}"
            )
        if synthesis.security_id is not None and comparison.security_id is not None and synthesis.security_id != comparison.security_id:
            raise ValueError(
                f"InsideOutsideComparison {comparison.comparison_id!r} has security_id {comparison.security_id!r}, "
                f"which does not match its referenced ResearchSynthesis {synthesis.synthesis_id!r}'s security_id "
                f"{synthesis.security_id!r}"
            )
        if result.company_id is not None and result.company_id != comparison.company_id:
            raise ValueError(
                f"InsideOutsideComparison {comparison.comparison_id!r} has company_id {comparison.company_id!r}, "
                f"which does not match its referenced ReferenceClassSelectionResult {result.selection_result_id!r}'s "
                f"company_id {result.company_id!r} -- a cross-company comparison is invalid (§81.18)"
            )
        if result.security_id is not None and comparison.security_id is not None and result.security_id != comparison.security_id:
            raise ValueError(
                f"InsideOutsideComparison {comparison.comparison_id!r} has security_id {comparison.security_id!r}, "
                f"which does not match its referenced ReferenceClassSelectionResult {result.selection_result_id!r}'s "
                f"security_id {result.security_id!r} -- a cross-security comparison is invalid (§81.18)"
            )

        require_dependent_not_before_dependency(
            dependent_publicly_available_at=comparison.as_of_time, dependent_recorded_at=comparison.recorded_at,
            dependency_publicly_available_at=synthesis.as_of_time, dependency_recorded_at=synthesis.recorded_at,
            dependent_label=f"InsideOutsideComparison {comparison.comparison_id!r}",
            dependency_label=f"its referenced ResearchSynthesis {synthesis.synthesis_id!r}",
        )
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=comparison.as_of_time, dependent_recorded_at=comparison.recorded_at,
            dependency_publicly_available_at=result.as_of_time, dependency_recorded_at=result.recorded_at,
            dependent_label=f"InsideOutsideComparison {comparison.comparison_id!r}",
            dependency_label=f"its referenced ReferenceClassSelectionResult {result.selection_result_id!r}",
        )

        # §29/§81.18: comparison_state=INSUFFICIENT_REFERENCE_CLASS is
        # determined SOLELY by the referenced result's own status -- never
        # independently inferred or upgraded. Re-derived here, exactly,
        # rather than trusted from the constructed object.
        if result.status is SelectionStatus.INSUFFICIENT_REFERENCE_CLASS:
            if comparison.comparison_state is not ComparisonState.INSUFFICIENT_REFERENCE_CLASS:
                raise ValueError(
                    f"InsideOutsideComparison {comparison.comparison_id!r} has comparison_state="
                    f"{comparison.comparison_state.value}, but its referenced ReferenceClassSelectionResult "
                    f"{result.selection_result_id!r} has status=INSUFFICIENT_REFERENCE_CLASS -- this comparison "
                    "state must be a deterministic pass-through of the outside view's own status, never "
                    "independently inferred or upgraded"
                )
        else:
            if comparison.comparison_state is ComparisonState.INSUFFICIENT_REFERENCE_CLASS:
                raise ValueError(
                    f"InsideOutsideComparison {comparison.comparison_id!r} has comparison_state="
                    "INSUFFICIENT_REFERENCE_CLASS, but its referenced ReferenceClassSelectionResult "
                    f"{result.selection_result_id!r} has status={result.status.value} -- INSUFFICIENT_REFERENCE_CLASS "
                    "may only be recorded when the outside view itself reported it"
                )

        # Defense-in-depth: every fine-grained id this comparison cites
        # (each disagreement's inside_reference_id/outside_reference_id,
        # and every grounded_source_id) must actually belong to the real,
        # referenced records -- never trusted from the constructed object
        # alone.
        valid_inside_ids = {synthesis.synthesis_id} | {f.finding_id for f in synthesis.findings} | {d.disagreement_id for d in synthesis.disagreements}
        valid_outside_ids = {result.selection_result_id} | {c.class_id for c in result.candidate_results} | {specification.reference_class_query_id, specification.success_rule_id}
        for disagreement in comparison.disagreements:
            if disagreement.inside_reference_id not in valid_inside_ids:
                raise ValueError(
                    f"InsideOutsideComparison {comparison.comparison_id!r} disagreement "
                    f"{disagreement.disagreement_id!r} cites inside_reference_id "
                    f"{disagreement.inside_reference_id!r}, which is not part of the referenced ResearchSynthesis "
                    f"{synthesis.synthesis_id!r}"
                )
            if disagreement.outside_reference_id not in valid_outside_ids:
                raise ValueError(
                    f"InsideOutsideComparison {comparison.comparison_id!r} disagreement "
                    f"{disagreement.disagreement_id!r} cites outside_reference_id "
                    f"{disagreement.outside_reference_id!r}, which is not part of the referenced "
                    f"ReferenceClassSelectionResult {result.selection_result_id!r} or its specification"
                )
        valid_grounded_ids = valid_inside_ids | valid_outside_ids
        for source_id in comparison.grounded_source_ids:
            if source_id not in valid_grounded_ids:
                raise ValueError(
                    f"InsideOutsideComparison {comparison.comparison_id!r} cites grounded_source_id "
                    f"{source_id!r}, which is not part of the referenced ResearchSynthesis, "
                    "ReferenceClassSelectionResult, or its resolved ReferenceClassSpecification"
                )

        self._by_id[comparison.comparison_id] = comparison

    def get(self, comparison_id: str) -> Optional[InsideOutsideComparison]:
        return self._by_id.get(comparison_id)
