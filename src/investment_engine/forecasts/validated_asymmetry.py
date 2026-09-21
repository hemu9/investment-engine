"""The Validated-Asymmetry classifier, per §35.3 and
docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md
(Revision 7, approved for implementation).

Two layers:

  classify_validated_asymmetry()   A pure, deterministic decision
                                    function over already-resolved
                                    state values (RFC §4). No
                                    repository access, no I/O -- every
                                    branch is a direct transcription of
                                    one row of the RFC's per-class
                                    assertion table (§2) or its decision
                                    table (§11). This is what makes an
                                    exhaustive decision-table test
                                    practical: every input combination
                                    can be constructed directly, without
                                    building a full object graph.

  ValidatedAsymmetryAssessment /   The persisted, auditable record.
  InMemoryValidatedAsymmetryAssessmentRepository
                                    References every upstream input by
                                    id, stores the full resolved-state
                                    snapshot used to reach the outcome
                                    (never only the bare classification
                                    -- CLAUDE.md: "store enough
                                    information to reproduce historical
                                    decisions"), and re-derives
                                    everything from the real referenced
                                    objects at `add()` time, rejecting
                                    any mismatch -- the same defense-in-
                                    depth discipline every other Phase 8
                                    repository already applies.

`required_validation_dimensions` and `validation_dimension_rationale`
are ALWAYS caller-supplied, never derived here (RFC §3.5): Phase 8 does
not determine which validation dimension(s) a thesis's claim depends
on, and this module does not build the Phase 9 `Thesis` object or any
dimension-selection logic. In real, end-to-end use, Phase 9's `Thesis`
is expected to be the canonical producer of this input; until Phase 9
exists, callers (tests, or a human-in-the-loop process) supply it
directly. A missing, empty, or otherwise malformed
`required_validation_dimensions` is never silently defaulted or
inferred -- it is a REFUSAL, an explicit, recorded outcome (see
`ClassificationRefusalReason.MALFORMED_REQUIRED_VALIDATION_DIMENSIONS`),
not a raised exception -- because "an attempt was made with a malformed
input" is itself meaningful audit history, unlike most other Phase 8
invariant violations (which remain ordinary constructor `ValueError`s).

The self-funding disjunction on `CatalystAlignmentState` (RFC §15) is
narrow and additive only: `is_self_funding is True` may substitute for
`CatalystAlignmentState = GROUNDED_CONSISTENT` in the VALIDATED_ASYMMETRY
conjunct ONLY when the alignment mechanism could not otherwise be
established (`NOT_ESTABLISHED`) -- it never substitutes for
`GROUNDED_INCONSISTENT`/`GROUNDED_INDETERMINATE`/`REFERENCE_UNRESOLVED`,
and it never substitutes for `SurvivalState`, which remains an
independent, mandatory conjunct (`SurvivalState = PASS` exactly) --
self-funding removes the need for a finite cash-runway comparison; it
does not, by itself, assert that the company survives.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.forecasts.calendar import ExpectationCalendarRepository
from investment_engine.forecasts.catalyst_alignment import CatalystAlignmentState, resolve_catalyst_alignment
from investment_engine.forecasts.confirmability import ConfirmabilityState, resolve_confirmability
from investment_engine.forecasts.ledger import ForecastRepository
from investment_engine.forecasts.mispricing import MispricingState, resolve_mispricing_state
from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, require_timezone_aware
from investment_engine.research.expectations import ExpectationsInterpretationRepository
from investment_engine.research.survival import SurvivalAssessmentRepository, SurvivalStatus
from investment_engine.research.validation import (
    ExternalValidationAssessmentRepository,
    ExternalValidationProfile,
    ValidationDimension,
    ValidationState,
    ValidatorRelationshipRepository,
    resolve_validation_profile,
)
from investment_engine.underwriting.completeness import ScenarioCompletenessAssessmentRepository, has_unresolved_applicable_omitted_risk
from investment_engine.underwriting.payoff import PayoffAssessmentRepository, PayoffState
from investment_engine.underwriting.scenarios import ScenarioSetRepository

__all__ = [
    "ValidatedAsymmetryClass",
    "ClassificationRefusalReason",
    "ValidatedAsymmetryOutcome",
    "classify_validated_asymmetry",
    "ValidatedAsymmetryAssessment",
    "ValidatedAsymmetryAssessmentRepository",
    "InMemoryValidatedAsymmetryAssessmentRepository",
]

# RFC §3.5: FINANCING_CAPITAL can never be a required dimension -- it is
# structurally incapable of exceeding WEAK (research.validation.qualifies),
# so requiring it would make every non-BROKEN class permanently
# unreachable. Requiring it is a malformed classification attempt, not a
# dimension silently dropped.
_ALLOWED_REQUIRED_DIMENSIONS = frozenset(
    {ValidationDimension.COMMERCIAL_DEMAND, ValidationDimension.TECHNICAL_PRODUCT, ValidationDimension.REGULATORY_CERTIFICATION}
)
_WEAK_OR_ZERO = frozenset({ValidationState.ASSESSED_ZERO_RELATIONSHIPS, ValidationState.WEAK})
_MEANINGFUL = frozenset({ValidationState.MEANINGFUL_SINGLE_SOURCE, ValidationState.MEANINGFUL_MULTI_SOURCE})


class ValidatedAsymmetryClass(Enum):
    """§35.3's five canonical, exhaustive output classes. A
    classification, never a trade instruction."""

    VALIDATED_ASYMMETRY = "VALIDATED_ASYMMETRY"
    EMERGING_VALIDATION = "EMERGING_VALIDATION"
    UNVALIDATED_OPTIONALITY = "UNVALIDATED_OPTIONALITY"
    LOTTERY_NARRATIVE = "LOTTERY_NARRATIVE"
    BROKEN_OR_UNDERMINED = "BROKEN_OR_UNDERMINED"


class ClassificationRefusalReason(Enum):
    """Every way `classify_validated_asymmetry` can decline to emit a
    class, per RFC §4/§11 -- a refusal is always explicit and named,
    never a silent `None` with no explanation."""

    SURVIVAL_UNKNOWN = "SURVIVAL_UNKNOWN"
    PAYOFF_INDETERMINATE_OR_MISSING = "PAYOFF_INDETERMINATE_OR_MISSING"
    PAYOFF_UNFAVORABLE = "PAYOFF_UNFAVORABLE"
    MALFORMED_REQUIRED_VALIDATION_DIMENSIONS = "MALFORMED_REQUIRED_VALIDATION_DIMENSIONS"
    REQUIRED_DIMENSION_NOT_ASSESSED = "REQUIRED_DIMENSION_NOT_ASSESSED"
    MIXED_VALIDATION_BAND = "MIXED_VALIDATION_BAND"


@dataclass(frozen=True)
class ValidatedAsymmetryOutcome:
    """Exactly one of `classification`/`refusal_reason` is set -- never
    both, never neither. A refusal is a legitimate, first-class outcome
    (§4: "no record is constructed... never a forced weakest-class
    default"), not an error signaled by an exception."""

    classification: Optional[ValidatedAsymmetryClass]
    refusal_reason: Optional[ClassificationRefusalReason]

    def __post_init__(self) -> None:
        if self.classification is not None and not isinstance(self.classification, ValidatedAsymmetryClass):
            raise ValueError(f"classification must be None or a ValidatedAsymmetryClass member, got {self.classification!r}")
        if self.refusal_reason is not None and not isinstance(self.refusal_reason, ClassificationRefusalReason):
            raise ValueError(f"refusal_reason must be None or a ClassificationRefusalReason member, got {self.refusal_reason!r}")
        if (self.classification is None) == (self.refusal_reason is None):
            raise ValueError(
                "exactly one of classification/refusal_reason must be set, got "
                f"classification={self.classification!r}, refusal_reason={self.refusal_reason!r}"
            )


def _classified(classification: ValidatedAsymmetryClass) -> ValidatedAsymmetryOutcome:
    return ValidatedAsymmetryOutcome(classification=classification, refusal_reason=None)


def _refused(reason: ClassificationRefusalReason) -> ValidatedAsymmetryOutcome:
    return ValidatedAsymmetryOutcome(classification=None, refusal_reason=reason)


def classify_validated_asymmetry(
    *,
    survival_state: SurvivalStatus,
    is_self_funding: Optional[bool],
    payoff_state: Optional[PayoffState],
    omitted_risk_cap_applies: bool,
    required_validation_dimensions: frozenset[ValidationDimension],
    validation_profile: ExternalValidationProfile,
    mispricing_state: MispricingState,
    confirmability_state: ConfirmabilityState,
    catalyst_alignment_state: CatalystAlignmentState,
) -> ValidatedAsymmetryOutcome:
    """Pure, total, deterministic -- a direct transcription of RFC §4.
    Every branch either returns a class or a refusal; there is no path
    that falls through without one.
    """
    # Step 1: BROKEN_OR_UNDERMINED needs only survival; SurvivalState
    # unknown blocks everything, including BROKEN_OR_UNDERMINED itself.
    if survival_state is SurvivalStatus.FAIL:
        return _classified(ValidatedAsymmetryClass.BROKEN_OR_UNDERMINED)
    if survival_state is SurvivalStatus.UNKNOWN:
        return _refused(ClassificationRefusalReason.SURVIVAL_UNKNOWN)
    # survival_state is PASS or WATCH from here on.

    # Step 2: PayoffAssessment gate.
    if payoff_state is None or payoff_state is PayoffState.INDETERMINATE_INSUFFICIENT_EVIDENCE:
        return _refused(ClassificationRefusalReason.PAYOFF_INDETERMINATE_OR_MISSING)
    if payoff_state is PayoffState.SYMMETRIC_OR_UNFAVORABLE:
        return _refused(ClassificationRefusalReason.PAYOFF_UNFAVORABLE)
    # payoff_state is FAVORABLE_ASYMMETRY from here on.

    # Step 3: RequiredValidationDimensions well-formedness.
    if not required_validation_dimensions or not (required_validation_dimensions <= _ALLOWED_REQUIRED_DIMENSIONS):
        return _refused(ClassificationRefusalReason.MALFORMED_REQUIRED_VALIDATION_DIMENSIONS)

    # Step 4: resolve ValidationState for every required dimension.
    dimension_states = {dimension: validation_profile.for_dimension(dimension) for dimension in required_validation_dimensions}
    if any(state is ValidationState.NOT_ASSESSED for state in dimension_states.values()):
        return _refused(ClassificationRefusalReason.REQUIRED_DIMENSION_NOT_ASSESSED)

    all_zero = all(state is ValidationState.ASSESSED_ZERO_RELATIONSHIPS for state in dimension_states.values())
    if all_zero:
        return _classified(ValidatedAsymmetryClass.LOTTERY_NARRATIVE)

    all_weak_or_zero = all(state in _WEAK_OR_ZERO for state in dimension_states.values())
    if all_weak_or_zero:
        return _classified(ValidatedAsymmetryClass.UNVALIDATED_OPTIONALITY)

    all_meaningful = all(state in _MEANINGFUL for state in dimension_states.values())
    if all_meaningful:
        all_multi_source = all(state is ValidationState.MEANINGFUL_MULTI_SOURCE for state in dimension_states.values())
        # RFC §15: self-funding may satisfy this ONE subcondition only
        # when the mechanism could not otherwise be established -- never
        # a substitute for an established INCONSISTENT/INDETERMINATE/
        # UNRESOLVED reading, and never a substitute for SurvivalState,
        # which is checked independently below.
        catalyst_ok = catalyst_alignment_state is CatalystAlignmentState.GROUNDED_CONSISTENT or (
            catalyst_alignment_state is CatalystAlignmentState.NOT_ESTABLISHED and is_self_funding is True
        )
        if (
            survival_state is SurvivalStatus.PASS
            and all_multi_source
            and not omitted_risk_cap_applies
            and mispricing_state is MispricingState.APPEARS_MISPRICED
            and confirmability_state is ConfirmabilityState.CONFIRMATION_PATH_RECORDED
            and catalyst_ok
        ):
            return _classified(ValidatedAsymmetryClass.VALIDATED_ASYMMETRY)
        return _classified(ValidatedAsymmetryClass.EMERGING_VALIDATION)

    # Required dimensions mix the weak/zero band with the meaningful
    # band -- a genuinely mixed evidentiary picture no single class
    # honestly describes (RFC §3.5's own worked example).
    return _refused(ClassificationRefusalReason.MIXED_VALIDATION_BAND)


@dataclass(frozen=True)
class ValidatedAsymmetryAssessment:
    """The persisted, auditable Validated-Asymmetry classification for
    one company/security as of one point in time. References every
    input by id (never duplicates their fields) and stores the full
    resolved-state snapshot that produced `outcome`, so a stored
    classification can always be reproduced and audited without
    re-running the whole evidence chain.

    `external_validation_assessment_id`/`expectations_interpretation_id`
    are `Optional`: a legitimate classification attempt may have no
    external-validation run at all (`ValidationState.NOT_ASSESSED` for
    every dimension -- which will itself refuse, per step 4, but that is
    a REFUSAL outcome to construct and store, not a construction-time
    error) or no `ExpectationsInterpretation` on file
    (`MispricingState.NOT_ASSESSED`).
    """

    assessment_id: str
    run_id: str
    methodology_version: str

    company_id: str
    security_id: Optional[str]

    survival_assessment_id: str
    payoff_assessment_id: str
    external_validation_assessment_id: Optional[str]
    expectations_interpretation_id: Optional[str]

    required_validation_dimensions: frozenset[ValidationDimension]
    validation_dimension_rationale: str

    survival_state: SurvivalStatus
    is_self_funding: Optional[bool]
    payoff_state: PayoffState
    omitted_risk_cap_applies: bool
    validation_profile: ExternalValidationProfile
    mispricing_state: MispricingState
    confirmability_state: ConfirmabilityState
    contributing_forecast_ids: tuple[str, ...]
    contributing_expected_event_ids: tuple[str, ...]
    catalyst_alignment_state: CatalystAlignmentState

    outcome: ValidatedAsymmetryOutcome

    as_of_time: dt.datetime
    detected_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        object.__setattr__(self, "required_validation_dimensions", frozenset(self.required_validation_dimensions))
        object.__setattr__(self, "contributing_forecast_ids", tuple(self.contributing_forecast_ids))
        object.__setattr__(self, "contributing_expected_event_ids", tuple(self.contributing_expected_event_ids))
        _validate_assessment_invariants(self)


def _validate_assessment_invariants(assessment: ValidatedAsymmetryAssessment) -> None:
    """Every LOCAL (construction-time-checkable) invariant, including
    re-running `classify_validated_asymmetry` on the assessment's own
    stored resolved-state fields and verifying it reproduces the stored
    `outcome` -- this needs no repository access, so it belongs here,
    shared by `__post_init__` and the repository's `add()`, exactly like
    every other Phase 8 record's invariant function. Does NOT check
    anything requiring the real referenced objects (existence,
    cross-consistency, re-derivation of the resolved-state fields FROM
    those objects) -- that is `InMemoryValidatedAsymmetryAssessmentRepository
    .add()`'s job alone.
    """
    require_timezone_aware("as_of_time", assessment.as_of_time)
    require_timezone_aware("detected_at", assessment.detected_at)
    require_timezone_aware("ingested_at", assessment.ingested_at)
    require_timezone_aware("recorded_at", assessment.recorded_at)

    if not assessment.assessment_id or not assessment.assessment_id.strip():
        raise ValueError("assessment_id must be a non-empty string")
    if not assessment.company_id or not assessment.company_id.strip():
        raise ValueError("company_id must be a non-empty string")
    if not assessment.survival_assessment_id or not assessment.survival_assessment_id.strip():
        raise ValueError("survival_assessment_id must be a non-empty string")
    if not assessment.payoff_assessment_id or not assessment.payoff_assessment_id.strip():
        raise ValueError("payoff_assessment_id must be a non-empty string")
    if assessment.external_validation_assessment_id is not None and not assessment.external_validation_assessment_id.strip():
        raise ValueError("external_validation_assessment_id must be a non-empty string when present")
    if assessment.expectations_interpretation_id is not None and not assessment.expectations_interpretation_id.strip():
        raise ValueError("expectations_interpretation_id must be a non-empty string when present")

    for dimension in assessment.required_validation_dimensions:
        if not isinstance(dimension, ValidationDimension):
            raise ValueError(f"required_validation_dimensions must contain only ValidationDimension members, got {dimension!r}")
    if not assessment.validation_dimension_rationale or not assessment.validation_dimension_rationale.strip():
        raise ValueError("validation_dimension_rationale must be a non-empty string")

    if not isinstance(assessment.survival_state, SurvivalStatus):
        raise ValueError(f"survival_state must be a SurvivalStatus member, got {assessment.survival_state!r}")
    if assessment.is_self_funding is not None and not isinstance(assessment.is_self_funding, bool):
        raise ValueError(f"is_self_funding must be None or a bool, got {assessment.is_self_funding!r}")
    if assessment.payoff_state is not None and not isinstance(assessment.payoff_state, PayoffState):
        raise ValueError(f"payoff_state must be None or a PayoffState member, got {assessment.payoff_state!r}")
    if not isinstance(assessment.omitted_risk_cap_applies, bool):
        raise ValueError(f"omitted_risk_cap_applies must be a bool, got {assessment.omitted_risk_cap_applies!r}")
    if not isinstance(assessment.validation_profile, ExternalValidationProfile):
        raise ValueError(f"validation_profile must be an ExternalValidationProfile, got {type(assessment.validation_profile).__name__}")
    if not isinstance(assessment.mispricing_state, MispricingState):
        raise ValueError(f"mispricing_state must be a MispricingState member, got {assessment.mispricing_state!r}")
    if not isinstance(assessment.confirmability_state, ConfirmabilityState):
        raise ValueError(f"confirmability_state must be a ConfirmabilityState member, got {assessment.confirmability_state!r}")
    if not isinstance(assessment.catalyst_alignment_state, CatalystAlignmentState):
        raise ValueError(f"catalyst_alignment_state must be a CatalystAlignmentState member, got {assessment.catalyst_alignment_state!r}")
    if not isinstance(assessment.outcome, ValidatedAsymmetryOutcome):
        raise ValueError(f"outcome must be a ValidatedAsymmetryOutcome, got {type(assessment.outcome).__name__}")

    recomputed = classify_validated_asymmetry(
        survival_state=assessment.survival_state,
        is_self_funding=assessment.is_self_funding,
        payoff_state=assessment.payoff_state,
        omitted_risk_cap_applies=assessment.omitted_risk_cap_applies,
        required_validation_dimensions=assessment.required_validation_dimensions,
        validation_profile=assessment.validation_profile,
        mispricing_state=assessment.mispricing_state,
        confirmability_state=assessment.confirmability_state,
        catalyst_alignment_state=assessment.catalyst_alignment_state,
    )
    if recomputed != assessment.outcome:
        raise ValueError(
            f"ValidatedAsymmetryAssessment {assessment.assessment_id!r}'s stored outcome {assessment.outcome!r} does "
            f"not match what classify_validated_asymmetry recomputes from its own stored resolved-state fields "
            f"({recomputed!r})"
        )


class ValidatedAsymmetryAssessmentRepository(ABC):
    @abstractmethod
    def add(self, assessment: ValidatedAsymmetryAssessment) -> None: ...

    @abstractmethod
    def get(self, assessment_id: str) -> Optional[ValidatedAsymmetryAssessment]: ...

    @abstractmethod
    def for_company(self, company_id: str) -> tuple[ValidatedAsymmetryAssessment, ...]: ...


class InMemoryValidatedAsymmetryAssessmentRepository(ValidatedAsymmetryAssessmentRepository):
    """Keyed by permanent `assessment_id` -- a classification is a
    point-in-time fact, never mutated; a later re-classification is a
    new, independent record. `add()` independently re-validates every
    local invariant (including outcome recomputation, via
    `_validate_assessment_invariants`), then independently:

      - verifies every referenced id exists and belongs to the same
        company/security;
      - verifies point-in-time ordering against every referenced input;
      - RE-DERIVES `validation_profile`/`mispricing_state`/
        `confirmability_state`/`catalyst_alignment_state`/
        `omitted_risk_cap_applies` from the real referenced objects
        (never trusting the caller's stored snapshot at face value) and
        rejects any mismatch;
      - re-runs `classify_validated_asymmetry` on the now-verified
        values and rejects a stored outcome that does not match.

    This is the same defense-in-depth every other Phase 8 repository in
    this codebase already applies, extended across a wider input graph
    because this is the one module that integrates all of it.
    """

    def __init__(
        self,
        *,
        survival_assessments: SurvivalAssessmentRepository,
        payoff_assessments: PayoffAssessmentRepository,
        scenario_sets: ScenarioSetRepository,
        completeness_assessments: ScenarioCompletenessAssessmentRepository,
        external_validation_assessments: ExternalValidationAssessmentRepository,
        validator_relationships: ValidatorRelationshipRepository,
        expectations_interpretations: ExpectationsInterpretationRepository,
        forecasts: ForecastRepository,
        calendar: ExpectationCalendarRepository,
    ) -> None:
        self._survival_assessments = survival_assessments
        self._payoff_assessments = payoff_assessments
        self._scenario_sets = scenario_sets
        self._completeness_assessments = completeness_assessments
        self._external_validation_assessments = external_validation_assessments
        self._validator_relationships = validator_relationships
        self._expectations_interpretations = expectations_interpretations
        self._forecasts = forecasts
        self._calendar = calendar
        self._by_id: dict[str, ValidatedAsymmetryAssessment] = {}

    def add(self, assessment: ValidatedAsymmetryAssessment) -> None:
        if assessment.assessment_id in self._by_id:
            raise ValueError(f"assessment_id {assessment.assessment_id!r} already exists; classifications are permanent")

        _validate_assessment_invariants(assessment)

        survival_assessment = self._survival_assessments.get(assessment.survival_assessment_id)
        if survival_assessment is None:
            raise ValueError(
                f"ValidatedAsymmetryAssessment {assessment.assessment_id!r} references survival_assessment_id "
                f"{assessment.survival_assessment_id!r}, which does not exist"
            )
        self._require_matching_entity(assessment, survival_assessment, label="SurvivalAssessment")
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=assessment.as_of_time, dependent_recorded_at=assessment.recorded_at,
            dependency_publicly_available_at=survival_assessment.as_of_time, dependency_recorded_at=survival_assessment.recorded_at,
            dependent_label=f"ValidatedAsymmetryAssessment {assessment.assessment_id!r}",
            dependency_label=f"its referenced SurvivalAssessment {survival_assessment.assessment_id!r}",
        )
        if assessment.survival_state is not survival_assessment.survival_status:
            raise ValueError(
                f"ValidatedAsymmetryAssessment {assessment.assessment_id!r} stores survival_state "
                f"{assessment.survival_state!r}, which does not match its referenced SurvivalAssessment "
                f"{survival_assessment.assessment_id!r}'s survival_status {survival_assessment.survival_status!r}"
            )
        if assessment.is_self_funding != survival_assessment.is_self_funding:
            raise ValueError(
                f"ValidatedAsymmetryAssessment {assessment.assessment_id!r} stores is_self_funding "
                f"{assessment.is_self_funding!r}, which does not match its referenced SurvivalAssessment "
                f"{survival_assessment.assessment_id!r}'s is_self_funding {survival_assessment.is_self_funding!r}"
            )

        payoff_assessment = self._payoff_assessments.get(assessment.payoff_assessment_id)
        if payoff_assessment is None:
            raise ValueError(
                f"ValidatedAsymmetryAssessment {assessment.assessment_id!r} references payoff_assessment_id "
                f"{assessment.payoff_assessment_id!r}, which does not exist"
            )
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=assessment.as_of_time, dependent_recorded_at=assessment.recorded_at,
            dependency_publicly_available_at=payoff_assessment.as_of_time, dependency_recorded_at=payoff_assessment.recorded_at,
            dependent_label=f"ValidatedAsymmetryAssessment {assessment.assessment_id!r}",
            dependency_label=f"its referenced PayoffAssessment {payoff_assessment.payoff_assessment_id!r}",
        )
        if assessment.payoff_state is not payoff_assessment.state:
            raise ValueError(
                f"ValidatedAsymmetryAssessment {assessment.assessment_id!r} stores payoff_state "
                f"{assessment.payoff_state!r}, which does not match its referenced PayoffAssessment "
                f"{payoff_assessment.payoff_assessment_id!r}'s state {payoff_assessment.state!r}"
            )

        scenario_set = self._scenario_sets.get(payoff_assessment.scenario_set_id)
        if scenario_set is None:
            raise ValueError(
                f"ValidatedAsymmetryAssessment {assessment.assessment_id!r}'s referenced PayoffAssessment "
                f"{payoff_assessment.payoff_assessment_id!r} references scenario_set_id "
                f"{payoff_assessment.scenario_set_id!r}, which does not exist"
            )
        self._require_matching_entity(assessment, scenario_set, label="ScenarioSet")
        self._require_matching_entity(assessment, survival_assessment, label="SurvivalAssessment")

        omitted_risk_cap_applies = False
        if payoff_assessment.scenario_completeness_assessment_id is not None:
            completeness_assessment = self._completeness_assessments.get(payoff_assessment.scenario_completeness_assessment_id)
            if completeness_assessment is None:
                raise ValueError(
                    f"ValidatedAsymmetryAssessment {assessment.assessment_id!r}'s referenced PayoffAssessment "
                    f"{payoff_assessment.payoff_assessment_id!r} references scenario_completeness_assessment_id "
                    f"{payoff_assessment.scenario_completeness_assessment_id!r}, which does not exist"
                )
            omitted_risk_cap_applies = has_unresolved_applicable_omitted_risk(completeness_assessment)
        if assessment.omitted_risk_cap_applies != omitted_risk_cap_applies:
            raise ValueError(
                f"ValidatedAsymmetryAssessment {assessment.assessment_id!r} stores omitted_risk_cap_applies "
                f"{assessment.omitted_risk_cap_applies!r}, which does not match the recomputed value "
                f"{omitted_risk_cap_applies!r} from its referenced ScenarioCompletenessAssessment"
            )

        external_validation_assessment = None
        relationships: list = []
        if assessment.external_validation_assessment_id is not None:
            external_validation_assessment = self._external_validation_assessments.get(assessment.external_validation_assessment_id)
            if external_validation_assessment is None:
                raise ValueError(
                    f"ValidatedAsymmetryAssessment {assessment.assessment_id!r} references "
                    f"external_validation_assessment_id {assessment.external_validation_assessment_id!r}, which does "
                    "not exist"
                )
            if external_validation_assessment.company_id != assessment.company_id:
                raise ValueError(
                    f"ValidatedAsymmetryAssessment {assessment.assessment_id!r} has company_id "
                    f"{assessment.company_id!r}, which does not match its referenced ExternalValidationAssessment "
                    f"{external_validation_assessment.assessment_id!r}'s company_id "
                    f"{external_validation_assessment.company_id!r}"
                )
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=assessment.as_of_time, dependent_recorded_at=assessment.recorded_at,
                dependency_publicly_available_at=external_validation_assessment.as_of_time,
                dependency_recorded_at=external_validation_assessment.recorded_at,
                dependent_label=f"ValidatedAsymmetryAssessment {assessment.assessment_id!r}",
                dependency_label=f"its referenced ExternalValidationAssessment {external_validation_assessment.assessment_id!r}",
            )
            for relationship_id in external_validation_assessment.relationship_ids:
                relationship = self._validator_relationships.get(relationship_id)
                if relationship is None:
                    raise ValueError(
                        f"ValidatedAsymmetryAssessment {assessment.assessment_id!r}'s referenced "
                        f"ExternalValidationAssessment {external_validation_assessment.assessment_id!r} references "
                        f"relationship_id {relationship_id!r}, which does not exist"
                    )
                relationships.append(relationship)

        recomputed_profile = resolve_validation_profile(external_validation_assessment, relationships)
        if recomputed_profile != assessment.validation_profile:
            raise ValueError(
                f"ValidatedAsymmetryAssessment {assessment.assessment_id!r} stores a validation_profile that does "
                "not match the value recomputed from its referenced ExternalValidationAssessment/relationships"
            )

        expectations_interpretation = None
        if assessment.expectations_interpretation_id is not None:
            expectations_interpretation = self._expectations_interpretations.get(assessment.expectations_interpretation_id)
            if expectations_interpretation is None:
                raise ValueError(
                    f"ValidatedAsymmetryAssessment {assessment.assessment_id!r} references "
                    f"expectations_interpretation_id {assessment.expectations_interpretation_id!r}, which does not "
                    "exist"
                )
            if expectations_interpretation.company_id != assessment.company_id:
                raise ValueError(
                    f"ValidatedAsymmetryAssessment {assessment.assessment_id!r} has company_id "
                    f"{assessment.company_id!r}, which does not match its referenced ExpectationsInterpretation "
                    f"{expectations_interpretation.interpretation_id!r}'s company_id "
                    f"{expectations_interpretation.company_id!r}"
                )
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=assessment.as_of_time, dependent_recorded_at=assessment.recorded_at,
                dependency_publicly_available_at=expectations_interpretation.as_of_time,
                dependency_recorded_at=expectations_interpretation.recorded_at,
                dependent_label=f"ValidatedAsymmetryAssessment {assessment.assessment_id!r}",
                dependency_label=f"its referenced ExpectationsInterpretation {expectations_interpretation.interpretation_id!r}",
            )

        recomputed_mispricing = resolve_mispricing_state(expectations_interpretation)
        if recomputed_mispricing is not assessment.mispricing_state:
            raise ValueError(
                f"ValidatedAsymmetryAssessment {assessment.assessment_id!r} stores mispricing_state "
                f"{assessment.mispricing_state!r}, which does not match the recomputed value {recomputed_mispricing!r}"
            )

        confirmability = resolve_confirmability(
            scenario_set.scenario_set_id, as_of=assessment.as_of_time, forecasts=self._forecasts, calendar=self._calendar,
        )
        if confirmability.state is not assessment.confirmability_state:
            raise ValueError(
                f"ValidatedAsymmetryAssessment {assessment.assessment_id!r} stores confirmability_state "
                f"{assessment.confirmability_state!r}, which does not match the recomputed value "
                f"{confirmability.state!r}"
            )
        if (
            confirmability.contributing_forecast_ids != assessment.contributing_forecast_ids
            or confirmability.contributing_expected_event_ids != assessment.contributing_expected_event_ids
        ):
            raise ValueError(
                f"ValidatedAsymmetryAssessment {assessment.assessment_id!r} stores contributing confirmability "
                "record ids that do not match the recomputed resolution"
            )

        recomputed_catalyst_alignment = resolve_catalyst_alignment(survival_assessment, calendar=self._calendar)
        if recomputed_catalyst_alignment is not assessment.catalyst_alignment_state:
            raise ValueError(
                f"ValidatedAsymmetryAssessment {assessment.assessment_id!r} stores catalyst_alignment_state "
                f"{assessment.catalyst_alignment_state!r}, which does not match the recomputed value "
                f"{recomputed_catalyst_alignment!r}"
            )

        recomputed_outcome = classify_validated_asymmetry(
            survival_state=assessment.survival_state,
            is_self_funding=assessment.is_self_funding,
            payoff_state=assessment.payoff_state,
            omitted_risk_cap_applies=assessment.omitted_risk_cap_applies,
            required_validation_dimensions=assessment.required_validation_dimensions,
            validation_profile=assessment.validation_profile,
            mispricing_state=assessment.mispricing_state,
            confirmability_state=assessment.confirmability_state,
            catalyst_alignment_state=assessment.catalyst_alignment_state,
        )
        if recomputed_outcome != assessment.outcome:
            raise ValueError(
                f"ValidatedAsymmetryAssessment {assessment.assessment_id!r}'s stored outcome {assessment.outcome!r} "
                f"does not match the outcome recomputed from its (now independently re-verified) resolved-state "
                f"fields ({recomputed_outcome!r})"
            )

        self._by_id[assessment.assessment_id] = assessment

    @staticmethod
    def _require_matching_entity(assessment: ValidatedAsymmetryAssessment, referenced, *, label: str) -> None:
        referenced_company_id = getattr(referenced, "company_id", None)
        if referenced_company_id is not None and referenced_company_id != assessment.company_id:
            raise ValueError(
                f"ValidatedAsymmetryAssessment {assessment.assessment_id!r} has company_id "
                f"{assessment.company_id!r}, which does not match its referenced {label}'s company_id "
                f"{referenced_company_id!r}"
            )
        referenced_security_id = getattr(referenced, "security_id", None)
        if referenced_security_id is not None and assessment.security_id is not None and referenced_security_id != assessment.security_id:
            raise ValueError(
                f"ValidatedAsymmetryAssessment {assessment.assessment_id!r} has security_id "
                f"{assessment.security_id!r}, which does not match its referenced {label}'s security_id "
                f"{referenced_security_id!r}"
            )

    def get(self, assessment_id: str) -> Optional[ValidatedAsymmetryAssessment]:
        return self._by_id.get(assessment_id)

    def for_company(self, company_id: str) -> tuple[ValidatedAsymmetryAssessment, ...]:
        return tuple(a for a in self._by_id.values() if a.company_id == company_id)
