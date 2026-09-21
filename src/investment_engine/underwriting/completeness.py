"""`ScenarioCompletenessAssessment`, per docs/ENGINE_SPEC.md §81.9,
data_model.md §9.7.

§81.9's own list of omitted-risk states ("financing failure, unexpected
dilution, fraud or accounting failure, regulatory change, litigation,
customer loss or concentration, supply constraints, competitive
disruption, timing delay, technological failure and macro/regime
shocks") is explicitly introduced with "such as" -- it is illustrative,
not an exhaustive, spec-closed vocabulary. Per the Phase 8 kickoff's
explicit instruction not to silently turn an open concept into a closed
enum, `OmittedRiskReview.risk_category` is a free-text field, never an
`Enum` -- a caller/analyst may name any risk category, including ones
not on §81.9's illustrative list. This module enforces only STRUCTURAL
completeness (every review is well-formed and reasoned; no duplicate
category is silently reviewed twice) -- it does not decide, and cannot
decide without inventing economic methodology, WHICH risk categories
"should" be reviewed for a given company. That determination -- how
many categories, which ones are material, what "OTHER/TAIL" should
contain -- is analyst/model judgment, exercised by whatever caller
assembles the `reviews` tuple, not by this deterministic layer.

`OmittedRiskReview.resolution_status` (added per the classifier RFC's
audited gap) closes a separate hole: `applicable=True` alone could not
say whether a risk remained a live concern or was since mitigated,
making the classifier's own "no unresolved applicable omitted risk"
gate impossible to evaluate mechanically. `has_unresolved_applicable_omitted_risk()`
is the exact, reusable test for that gate.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, require_timezone_aware
from investment_engine.reference_class.selection import ReferenceClassSelectionResultRepository
from investment_engine.underwriting.scenarios import ScenarioSetRepository

__all__ = [
    "OmittedRiskResolutionStatus",
    "OmittedRiskReview",
    "ScenarioCompletenessAssessment",
    "ScenarioCompletenessAssessmentRepository",
    "InMemoryScenarioCompletenessAssessmentRepository",
    "has_unresolved_applicable_omitted_risk",
]


class OmittedRiskResolutionStatus(Enum):
    """Resolves an audited gap: `applicable=True` alone cannot say
    whether a risk remains a live concern or was since mitigated.
    THREE values, not two -- `NOT_ASSESSED` is a distinct, honest state
    from `UNRESOLVED`, never collapsed into it structurally, even
    though both currently cap `VALIDATED_ASYMMETRY` identically (see
    `has_unresolved_applicable_omitted_risk`): "still a live concern"
    and "never re-checked whether it was addressed" are different
    facts, and only an affirmative `RESOLVED` may ever lift the cap --
    absence of confirmation is never treated as if it were resolved."""

    NOT_ASSESSED = "NOT_ASSESSED"
    RESOLVED = "RESOLVED"
    UNRESOLVED = "UNRESOLVED"


@dataclass(frozen=True)
class OmittedRiskReview:
    """One reviewed omitted-risk category. `applicable` records whether
    the analyst/model judged this category materially applicable to
    this company/scenario set; `rationale` is required regardless of
    the answer -- "not applicable because..." is exactly as much a
    reasoned conclusion as "applicable because...", and neither may be
    silently blank (§81.9: "document why a material omitted state is
    not applicable").

    `resolution_status` is required (non-`None`) exactly when
    `applicable` is `True`, and must be `None` when `applicable` is
    `False` -- there is nothing to resolve for a risk judged not
    applicable in the first place; that is its own epistemic state, not
    a degenerate case of `RESOLVED`/`UNRESOLVED`/`NOT_ASSESSED`."""

    risk_category: str
    applicable: bool
    rationale: str
    resolution_status: Optional[OmittedRiskResolutionStatus] = None

    def __post_init__(self) -> None:
        _validate_omitted_risk_review_invariants(self)


def _validate_omitted_risk_review_invariants(review: OmittedRiskReview) -> None:
    """Every canonical `OmittedRiskReview` invariant, re-derived fresh
    from `review`'s own current field values. Shared by
    `OmittedRiskReview.__post_init__` and
    `ScenarioCompletenessAssessment`/its repository (both of which
    re-run this over every nested review) so a review tampered via
    `object.__setattr__` after construction -- including one nested
    inside an already-validated assessment -- is still caught."""
    if not review.risk_category or not review.risk_category.strip():
        raise ValueError("risk_category must be a non-empty string")
    if not isinstance(review.applicable, bool):
        raise ValueError(f"applicable must be a bool, got {review.applicable!r}")
    if not review.rationale or not review.rationale.strip():
        raise ValueError("rationale must be a non-empty string")
    if review.applicable:
        if not isinstance(review.resolution_status, OmittedRiskResolutionStatus):
            raise ValueError(
                f"resolution_status must be an OmittedRiskResolutionStatus member when applicable is True, "
                f"got {review.resolution_status!r}"
            )
    elif review.resolution_status is not None:
        raise ValueError(
            f"resolution_status must be None when applicable is False, got {review.resolution_status!r} -- there "
            "is nothing to resolve for a risk judged not applicable"
        )


def has_unresolved_applicable_omitted_risk(assessment: ScenarioCompletenessAssessment) -> bool:
    """The §7 ceiling gate's exact mechanical test: `True` iff any
    review is `applicable=True` and its `resolution_status` is anything
    other than an affirmative `RESOLVED` -- `UNRESOLVED` and
    `NOT_ASSESSED` both cap identically; only `RESOLVED` lifts the cap.
    Never the reverse: absence of a confirmed resolution is not treated
    as confirmation that none was needed."""
    return any(
        review.applicable and review.resolution_status is not OmittedRiskResolutionStatus.RESOLVED
        for review in assessment.reviews
    )


@dataclass(frozen=True)
class ScenarioCompletenessAssessment:
    """The §81.9 completeness/omitted-risk check for one `ScenarioSet`.
    Multiple assessments may reference the same `scenario_set_id` over
    time (a re-review as new omitted risks are identified is not a
    correction to a prior one, matching `data_model.md`'s own "append-
    only per scenario set" note) -- this module does not enforce "at
    most one assessment per scenario set."

    `probability_anchor_notes`/`company_specific_adjustment_notes`/
    `probability_uncertainty_note`/`tail_loss_mechanism_note` are each
    required, non-empty free text -- §81.9: "must preserve probability
    anchors, reference-class priors, company-specific adjustments,
    probability uncertainty and tail-loss mechanisms." "Preserve" means
    the information must always be present and explicit, never that a
    specific numeric form is mandated; an honest "no material tail-loss
    mechanism identified" is a legitimate, required statement, not an
    omission.
    """

    completeness_assessment_id: str
    scenario_set_id: str

    reviews: tuple[OmittedRiskReview, ...]

    probability_anchor_notes: str
    reference_class_selection_result_id: Optional[str]
    company_specific_adjustment_notes: str
    probability_uncertainty_note: str
    tail_loss_mechanism_note: str

    as_of_time: dt.datetime
    detected_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        object.__setattr__(self, "reviews", tuple(self.reviews))
        _validate_completeness_assessment_invariants(self)


def _validate_completeness_assessment_invariants(assessment: ScenarioCompletenessAssessment) -> None:
    """Every canonical `ScenarioCompletenessAssessment` invariant,
    re-derived fresh from `assessment`'s own current field values.
    Shared by `__post_init__` and the repository's `add()`."""
    require_timezone_aware("as_of_time", assessment.as_of_time)
    require_timezone_aware("detected_at", assessment.detected_at)
    require_timezone_aware("ingested_at", assessment.ingested_at)
    require_timezone_aware("recorded_at", assessment.recorded_at)

    if not assessment.completeness_assessment_id or not assessment.completeness_assessment_id.strip():
        raise ValueError("completeness_assessment_id must be a non-empty string")
    if not assessment.scenario_set_id or not assessment.scenario_set_id.strip():
        raise ValueError("scenario_set_id must be a non-empty string")

    reviews = tuple(assessment.reviews)
    if not reviews:
        raise ValueError("reviews must be a non-empty tuple of OmittedRiskReview")
    for review in reviews:
        if not isinstance(review, OmittedRiskReview):
            raise ValueError(f"every entry in reviews must be an OmittedRiskReview, got {type(review).__name__}")
        _validate_omitted_risk_review_invariants(review)
    seen_categories = [r.risk_category.strip().casefold() for r in reviews]
    if len(set(seen_categories)) != len(seen_categories):
        raise ValueError(f"reviews must not review the same risk_category more than once, got {[r.risk_category for r in reviews]}")

    for name, value in (
        ("probability_anchor_notes", assessment.probability_anchor_notes),
        ("company_specific_adjustment_notes", assessment.company_specific_adjustment_notes),
        ("probability_uncertainty_note", assessment.probability_uncertainty_note),
        ("tail_loss_mechanism_note", assessment.tail_loss_mechanism_note),
    ):
        if not value or not value.strip():
            raise ValueError(f"{name} must be a non-empty string")


class ScenarioCompletenessAssessmentRepository(ABC):
    @abstractmethod
    def add(self, assessment: ScenarioCompletenessAssessment) -> None: ...

    @abstractmethod
    def get(self, completeness_assessment_id: str) -> Optional[ScenarioCompletenessAssessment]: ...

    @abstractmethod
    def for_scenario_set(self, scenario_set_id: str) -> tuple[ScenarioCompletenessAssessment, ...]: ...


class InMemoryScenarioCompletenessAssessmentRepository(ScenarioCompletenessAssessmentRepository):
    """Keyed by permanent `completeness_assessment_id`. `add()`
    independently re-validates every invariant `__post_init__` already
    checked, and independently re-verifies the referenced `ScenarioSet`
    (and, when cited, `ReferenceClassSelectionResult`) exist and are
    point-in-time consistent."""

    def __init__(
        self, *, scenario_sets: ScenarioSetRepository, reference_class_selection_results: ReferenceClassSelectionResultRepository,
    ) -> None:
        self._scenario_sets = scenario_sets
        self._reference_class_selection_results = reference_class_selection_results
        self._by_id: dict[str, ScenarioCompletenessAssessment] = {}

    def add(self, assessment: ScenarioCompletenessAssessment) -> None:
        if assessment.completeness_assessment_id in self._by_id:
            raise ValueError(
                f"completeness_assessment_id {assessment.completeness_assessment_id!r} already exists; "
                "completeness assessments are permanent"
            )

        _validate_completeness_assessment_invariants(assessment)

        scenario_set = self._scenario_sets.get(assessment.scenario_set_id)
        if scenario_set is None:
            raise ValueError(
                f"ScenarioCompletenessAssessment {assessment.completeness_assessment_id!r} references "
                f"scenario_set_id {assessment.scenario_set_id!r}, which does not exist"
            )
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=assessment.as_of_time, dependent_recorded_at=assessment.recorded_at,
            dependency_publicly_available_at=scenario_set.as_of_time, dependency_recorded_at=scenario_set.recorded_at,
            dependent_label=f"ScenarioCompletenessAssessment {assessment.completeness_assessment_id!r}",
            dependency_label=f"its referenced ScenarioSet {scenario_set.scenario_set_id!r}",
        )

        if assessment.reference_class_selection_result_id is not None:
            rc_result = self._reference_class_selection_results.get(assessment.reference_class_selection_result_id)
            if rc_result is None:
                raise ValueError(
                    f"ScenarioCompletenessAssessment {assessment.completeness_assessment_id!r} references "
                    f"reference_class_selection_result_id {assessment.reference_class_selection_result_id!r}, which "
                    "does not exist"
                )
            if rc_result.company_id is not None and rc_result.company_id != scenario_set.company_id:
                raise ValueError(
                    f"ScenarioCompletenessAssessment {assessment.completeness_assessment_id!r}'s referenced "
                    f"ReferenceClassSelectionResult {rc_result.selection_result_id!r} has company_id "
                    f"{rc_result.company_id!r}, which does not match the referenced ScenarioSet's company_id "
                    f"{scenario_set.company_id!r}"
                )
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=assessment.as_of_time, dependent_recorded_at=assessment.recorded_at,
                dependency_publicly_available_at=rc_result.as_of_time, dependency_recorded_at=rc_result.recorded_at,
                dependent_label=f"ScenarioCompletenessAssessment {assessment.completeness_assessment_id!r}",
                dependency_label=f"its referenced ReferenceClassSelectionResult {rc_result.selection_result_id!r}",
            )

        self._by_id[assessment.completeness_assessment_id] = assessment

    def get(self, completeness_assessment_id: str) -> Optional[ScenarioCompletenessAssessment]:
        return self._by_id.get(completeness_assessment_id)

    def for_scenario_set(self, scenario_set_id: str) -> tuple[ScenarioCompletenessAssessment, ...]:
        return tuple(a for a in self._by_id.values() if a.scenario_set_id == scenario_set_id)
