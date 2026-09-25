"""`PostmortemAssessment` (schema + repository), per
docs/OUTCOME_POSTMORTEM_V1_DESIGN.md §6-9/§15 and docs/ENGINE_SPEC.md
§33.6/§56.6.

The INFERENCE/JUDGMENT counterpart to `decision_outcome.DecisionOutcome`
(the FACT/DERIVED record). Every field here is a human-authored (at
most LLM-assisted, per this codebase's existing "cognition is not
evidence" discipline, §82.3) categorical judgment plus a required
rationale -- never a numeric score, never inferred automatically from
`DecisionOutcome`'s own return figures. §33.6's own text: the
Postmortem Analyst "does not judge merely from price outcome."

`docs/data_model.md` tags `postmortems` as INFERENCE with PIT anchor
`(recorded_at only)` -- confirming this record describes an internal
judgment over already-recorded objects, not a new fact about the world
with its own public-availability timestamp, exactly like
`ThesisWatchEvaluation`/`MethodologyVersion`. `recorded_at` is this
record's only timing field.

No numeric skill/luck split, no automatic attribution percentage, no
universal score: `attribution_status` is a closed four-value status
(§9 of the approved design), and `counterfactual_comparison_ids` are
references-plus-rationale only -- this module never computes
`actual - counterfactual`.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.counterfactuals.ledger import DecisionCounterfactualRepository
from investment_engine.open_world_discovery.evaluation import JudgmentValue
from investment_engine.outcomes.decision_outcome import DecisionOutcomeRepository
from investment_engine.point_in_time.temporal import require_timezone_aware

__all__ = [
    "OutcomeQualityJudgment",
    "DirectionalJudgment",
    "AttributionStatus",
    "PostmortemAssessment",
    "PostmortemAssessmentRepository",
    "InMemoryPostmortemAssessmentRepository",
]


class OutcomeQualityJudgment(Enum):
    """Plain reading of the referenced `DecisionOutcome`'s own facts --
    never a computed threshold on `absolute_return`; a human judges
    this, exactly as §33.6 requires judgment "not merely from price
    outcome" (e.g. a small positive return achieved by taking on far
    more risk than the thesis justified may still be judged `MIXED`)."""

    FAVORABLE = "FAVORABLE"
    UNFAVORABLE = "UNFAVORABLE"
    MIXED = "MIXED"
    NOT_EVALUABLE = "NOT_EVALUABLE"


class DirectionalJudgment(Enum):
    """§56.1 (fundamental outcome) / §56.3 (expectations outcome), and
    reused for §56.2 (forecast calibration): did reality/expectations/
    forecasts move as the thesis predicted. `PARTIALLY_CONFIRMED` is a
    real, common, non-degenerate case for a multi-part business thesis
    -- forcing a boolean here would hide genuine partial evidence,
    which CLAUDE.md's "do not hide missing data" discipline forbids."""

    CONFIRMED = "CONFIRMED"
    CONTRADICTED = "CONTRADICTED"
    PARTIALLY_CONFIRMED = "PARTIALLY_CONFIRMED"
    NOT_EVALUABLE = "NOT_EVALUABLE"


class AttributionStatus(Enum):
    """Whether the observed outcome can actually be traced to the
    thesis mechanism -- a status, never a computed skill/luck percentage
    split. `IDENTIFIED` is itself a human/inferential judgment under
    V1, not a formula's output."""

    IDENTIFIED = "IDENTIFIED"
    PARTIALLY_IDENTIFIED = "PARTIALLY_IDENTIFIED"
    UNDERIDENTIFIED = "UNDERIDENTIFIED"
    NOT_EVALUABLE = "NOT_EVALUABLE"


def _require_non_blank(name: str, value: str) -> None:
    if not value or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


def _require_non_blank_optional(name: str, value: Optional[str]) -> None:
    if value is not None and not value.strip():
        raise ValueError(f"{name} must be a non-empty string when present")


def _require_non_blank_tuple(name: str, values) -> None:
    if any(not v or not v.strip() for v in values):
        raise ValueError(f"{name} must contain only non-empty strings, got {values!r}")


@dataclass(frozen=True)
class PostmortemAssessment:
    """One permanent, immutable JUDGMENT record over exactly one real,
    already-stored `DecisionOutcome`. See module docstring for the
    INFERENCE/JUDGMENT-only scope.

    `process_quality` (`JudgmentValue`, reused verbatim from
    `open_world_discovery.evaluation`) answers, using ONLY information
    available at the referenced decision's own decision time:

        TRUE            -- the decision process was judged reasonable/
                            good under information available at decision
                            time.
        FALSE           -- that proposition was judged false.
        NOT_EVALUABLE   -- there is not enough recorded information to
                            judge either way; a genuine, preserved
                            outcome, never coerced to FALSE.

    This judgment is INDEPENDENT of `outcome_quality`: a profitable
    `DecisionOutcome` may carry `process_quality=FALSE`, and a losing
    one may carry `process_quality=TRUE` -- see
    tests/outcomes/test_postmortem.py's own acceptance-example tests.

    `decision_id` is denormalized from the referenced `DecisionOutcome`
    (cross-checked at `add()` time) so `for_decision()` never requires a
    join, mirroring `Position.company_id`'s own denormalization
    precedent.
    """

    postmortem_assessment_id: str
    decision_outcome_id: str
    decision_id: str

    methodology_version: str

    outcome_quality: OutcomeQualityJudgment
    outcome_quality_rationale: str

    process_quality: JudgmentValue
    process_quality_basis: str

    fundamental_outcome_judgment: DirectionalJudgment
    forecast_calibration_judgment: DirectionalJudgment
    expectations_outcome_judgment: DirectionalJudgment
    thesis_forecast_rationale: str

    attribution_status: AttributionStatus
    attribution_rationale: str

    counterfactual_comparison_ids: tuple[str, ...]
    counterfactual_rationale: Optional[str]

    lesson_category: Optional[str]
    lesson_rationale: Optional[str]

    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        object.__setattr__(self, "counterfactual_comparison_ids", tuple(self.counterfactual_comparison_ids))
        _validate_postmortem_assessment_invariants(self)


def _validate_postmortem_assessment_invariants(assessment: PostmortemAssessment) -> None:
    """Every LOCAL (construction-time-checkable) invariant, re-derived
    fresh from `assessment`'s own current field values. Shared by
    `__post_init__` and the repository's `add()` so a tampered instance
    is still caught at storage time. Does NOT check anything requiring
    the real referenced `DecisionOutcome`/`DecisionCounterfactual`
    (existence, cross-consistency, PIT ordering) -- that is
    `InMemoryPostmortemAssessmentRepository.add()`'s job alone."""
    require_timezone_aware("recorded_at", assessment.recorded_at)

    _require_non_blank("postmortem_assessment_id", assessment.postmortem_assessment_id)
    _require_non_blank("decision_outcome_id", assessment.decision_outcome_id)
    _require_non_blank("decision_id", assessment.decision_id)
    _require_non_blank("methodology_version", assessment.methodology_version)

    if not isinstance(assessment.outcome_quality, OutcomeQualityJudgment):
        raise ValueError(f"outcome_quality must be an OutcomeQualityJudgment member, got {assessment.outcome_quality!r}")
    _require_non_blank("outcome_quality_rationale", assessment.outcome_quality_rationale)

    if not isinstance(assessment.process_quality, JudgmentValue):
        raise ValueError(f"process_quality must be a JudgmentValue member, got {assessment.process_quality!r}")
    _require_non_blank("process_quality_basis", assessment.process_quality_basis)

    for name, value in (
        ("fundamental_outcome_judgment", assessment.fundamental_outcome_judgment),
        ("forecast_calibration_judgment", assessment.forecast_calibration_judgment),
        ("expectations_outcome_judgment", assessment.expectations_outcome_judgment),
    ):
        if not isinstance(value, DirectionalJudgment):
            raise ValueError(f"{name} must be a DirectionalJudgment member, got {value!r}")
    _require_non_blank("thesis_forecast_rationale", assessment.thesis_forecast_rationale)

    if not isinstance(assessment.attribution_status, AttributionStatus):
        raise ValueError(f"attribution_status must be an AttributionStatus member, got {assessment.attribution_status!r}")
    _require_non_blank("attribution_rationale", assessment.attribution_rationale)

    _require_non_blank_tuple("counterfactual_comparison_ids", assessment.counterfactual_comparison_ids)
    if assessment.counterfactual_comparison_ids:
        if not assessment.counterfactual_rationale or not assessment.counterfactual_rationale.strip():
            raise ValueError("counterfactual_rationale must be a non-empty string when counterfactual_comparison_ids is non-empty")
    elif assessment.counterfactual_rationale is not None:
        raise ValueError("counterfactual_rationale must be None when counterfactual_comparison_ids is empty")

    _require_non_blank_optional("lesson_category", assessment.lesson_category)
    if assessment.lesson_category is not None:
        if not assessment.lesson_rationale or not assessment.lesson_rationale.strip():
            raise ValueError("lesson_rationale must be a non-empty string when lesson_category is present")
    elif assessment.lesson_rationale is not None:
        raise ValueError("lesson_rationale must be None when lesson_category is not present")


class PostmortemAssessmentRepository(ABC):
    @abstractmethod
    def add(self, assessment: PostmortemAssessment) -> None: ...

    @abstractmethod
    def get(self, postmortem_assessment_id: str) -> Optional[PostmortemAssessment]: ...

    @abstractmethod
    def for_decision(self, decision_id: str) -> tuple[PostmortemAssessment, ...]: ...


class InMemoryPostmortemAssessmentRepository(PostmortemAssessmentRepository):
    """Keyed by permanent `postmortem_assessment_id` -- append-only,
    matching every other Phase 1-9 record. At most one
    `PostmortemAssessment` per `DecisionOutcome` (unique `decision_outcome_id`):
    a genuinely later re-review of the same horizon's facts needs a new
    `DecisionOutcome`/horizon to attach to, not a second postmortem
    contradicting the first -- keeps the append-only, never-silently-
    revised discipline intact without inventing a postmortem-versioning
    scheme nothing has asked for.

    `add()` independently re-validates every local invariant, then
    independently re-verifies:

      - the referenced `DecisionOutcome` exists;
      - `decision_id` equals that outcome's own `decision_id`
        (denormalized-field cross-check, mirroring every
        `_require_matching_entity`-style check elsewhere in this
        codebase);
      - `recorded_at >= outcome.recorded_at` (a hand-written,
        `recorded_at`-only monotonicity check -- the same precedent
        `ThesisWatchEvaluation.add()`/`InMemoryMethodologyVersionRepository.add()`
        already establish for a record with no `publicly_available_at`
        of its own);
      - every id in `counterfactual_comparison_ids` resolves to a real
        `DecisionCounterfactual` sharing this assessment's own
        `decision_id`.
    """

    def __init__(self, *, decision_outcomes: DecisionOutcomeRepository, decision_counterfactuals: DecisionCounterfactualRepository) -> None:
        self._decision_outcomes = decision_outcomes
        self._decision_counterfactuals = decision_counterfactuals
        self._by_id: dict[str, PostmortemAssessment] = {}
        self._by_outcome_id: dict[str, PostmortemAssessment] = {}

    def add(self, assessment: PostmortemAssessment) -> None:
        if assessment.postmortem_assessment_id in self._by_id:
            raise ValueError(
                f"postmortem_assessment_id {assessment.postmortem_assessment_id!r} already exists; postmortem "
                "assessments are permanent"
            )
        if assessment.decision_outcome_id in self._by_outcome_id:
            raise ValueError(
                f"a PostmortemAssessment for decision_outcome_id {assessment.decision_outcome_id!r} already "
                "exists; at most one postmortem assessment may reference a given DecisionOutcome"
            )

        _validate_postmortem_assessment_invariants(assessment)

        outcome = self._decision_outcomes.get(assessment.decision_outcome_id)
        if outcome is None:
            raise ValueError(
                f"PostmortemAssessment {assessment.postmortem_assessment_id!r} references decision_outcome_id "
                f"{assessment.decision_outcome_id!r}, which does not exist"
            )
        if outcome.decision_id != assessment.decision_id:
            raise ValueError(
                f"PostmortemAssessment {assessment.postmortem_assessment_id!r} has decision_id "
                f"{assessment.decision_id!r}, which does not match its referenced DecisionOutcome "
                f"{outcome.decision_outcome_id!r}'s own decision_id {outcome.decision_id!r}"
            )
        if assessment.recorded_at < outcome.recorded_at:
            raise ValueError(
                f"PostmortemAssessment {assessment.postmortem_assessment_id!r} has recorded_at "
                f"({assessment.recorded_at}) which precedes its referenced DecisionOutcome "
                f"{outcome.decision_outcome_id!r}'s own recorded_at ({outcome.recorded_at}); this engine cannot "
                "have recorded an assessment before it recorded the outcome it depends on"
            )

        for counterfactual_id in assessment.counterfactual_comparison_ids:
            counterfactual = self._decision_counterfactuals.get(counterfactual_id)
            if counterfactual is None:
                raise ValueError(
                    f"PostmortemAssessment {assessment.postmortem_assessment_id!r} references "
                    f"counterfactual_comparison_id {counterfactual_id!r}, which does not exist"
                )
            if counterfactual.decision_id != assessment.decision_id:
                raise ValueError(
                    f"PostmortemAssessment {assessment.postmortem_assessment_id!r}'s referenced "
                    f"DecisionCounterfactual {counterfactual_id!r} has decision_id {counterfactual.decision_id!r}, "
                    f"which does not match this assessment's own decision_id {assessment.decision_id!r}"
                )

        self._by_id[assessment.postmortem_assessment_id] = assessment
        self._by_outcome_id[assessment.decision_outcome_id] = assessment

    def get(self, postmortem_assessment_id: str) -> Optional[PostmortemAssessment]:
        return self._by_id.get(postmortem_assessment_id)

    def for_decision(self, decision_id: str) -> tuple[PostmortemAssessment, ...]:
        return tuple(a for a in self._by_id.values() if a.decision_id == decision_id)
