"""Deterministic thesis-version comparison assembly for `HumanDecision`
(Slice 2), per docs/ENGINE_SPEC.md §40-41 and
docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md.

Assembles the decision-relevant change context between the two real,
already-stored `ThesisVersion`s a `HumanDecision` references -- by
following each version's own `validated_asymmetry_assessment_id` to its
real `ValidatedAsymmetryAssessment` and diffing the resulting stored
state. No LLM involvement: every value compared here
(`ValidatedAsymmetryOutcome`, `MispricingState`, `SurvivalStatus`,
`PayoffState`, `invalidation_conditions`) already exists as a stored,
deterministic fact one or two reference-hops away; this module only
reads and diffs it, per the user's explicit Slice 2 instruction ("do
not use an LLM to infer deltas that can be obtained from the version
chain").

For a root decision (`HumanDecision.previous_thesis_version_id is
None`), `assemble_thesis_version_comparison` returns the explicit
no-predecessor state (`has_predecessor=False`, every `previous_*`/
`*_changed` field `None`) rather than synthesizing or guessing a prior
thesis -- per the user's explicit decision #3 on root decisions.

Deliberately excludes anything that is not already a stored fact: no
expected-value delta (Slice 1 already enforces
`HumanDecision.expected_value_old/new` are always `None`), no
portfolio-impact delta, no LLM-authored narrative summary of "what
changed." A future component may add a qualitative synthesis layer on
top of this deterministic diff; this module does not attempt one.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from investment_engine.decision.human_decision import HumanDecision
from investment_engine.forecasts.mispricing import MispricingState
from investment_engine.forecasts.validated_asymmetry import ValidatedAsymmetryAssessmentRepository, ValidatedAsymmetryOutcome
from investment_engine.research.survival import SurvivalStatus
from investment_engine.thesis.thesis_version import ThesisVersionRepository
from investment_engine.underwriting.payoff import PayoffState

__all__ = ["ThesisVersionComparison", "assemble_thesis_version_comparison"]


@dataclass(frozen=True)
class ThesisVersionComparison:
    """The deterministic diff between a `HumanDecision`'s
    `current_thesis_version_id` and its optional
    `previous_thesis_version_id`, both resolved to their real, stored
    `ThesisVersion`/`ValidatedAsymmetryAssessment` objects.

    `previous_payoff_state` is the one field that may legitimately be
    `None` even when `has_predecessor` is `True`: a stored
    `ValidatedAsymmetryAssessment` may itself have `payoff_state=None`
    (a `PAYOFF_INDETERMINATE_OR_MISSING` refusal is a valid, stored
    outcome -- see `forecasts/validated_asymmetry.py`). Every other
    `previous_*`/`*_changed` field is `None` if and only if
    `has_predecessor` is `False`.
    """

    current_thesis_version_id: str
    previous_thesis_version_id: Optional[str]
    has_predecessor: bool

    current_validated_asymmetry_outcome: ValidatedAsymmetryOutcome
    previous_validated_asymmetry_outcome: Optional[ValidatedAsymmetryOutcome]
    validated_asymmetry_outcome_changed: Optional[bool]

    current_mispricing_state: MispricingState
    previous_mispricing_state: Optional[MispricingState]
    mispricing_state_changed: Optional[bool]

    current_survival_state: SurvivalStatus
    previous_survival_state: Optional[SurvivalStatus]
    survival_state_changed: Optional[bool]

    current_payoff_state: Optional[PayoffState]
    previous_payoff_state: Optional[PayoffState]
    payoff_state_changed: Optional[bool]

    current_invalidation_conditions: tuple[str, ...]
    previous_invalidation_conditions: Optional[tuple[str, ...]]
    invalidation_conditions_added: Optional[tuple[str, ...]]
    invalidation_conditions_removed: Optional[tuple[str, ...]]

    def __post_init__(self) -> None:
        object.__setattr__(self, "current_invalidation_conditions", tuple(self.current_invalidation_conditions))
        if self.previous_invalidation_conditions is not None:
            object.__setattr__(self, "previous_invalidation_conditions", tuple(self.previous_invalidation_conditions))
        if self.invalidation_conditions_added is not None:
            object.__setattr__(self, "invalidation_conditions_added", tuple(self.invalidation_conditions_added))
        if self.invalidation_conditions_removed is not None:
            object.__setattr__(self, "invalidation_conditions_removed", tuple(self.invalidation_conditions_removed))
        _validate_comparison_invariants(self)


def _validate_comparison_invariants(comparison: ThesisVersionComparison) -> None:
    if not comparison.current_thesis_version_id or not comparison.current_thesis_version_id.strip():
        raise ValueError("current_thesis_version_id must be a non-empty string")
    if not isinstance(comparison.current_validated_asymmetry_outcome, ValidatedAsymmetryOutcome):
        raise ValueError(
            f"current_validated_asymmetry_outcome must be a ValidatedAsymmetryOutcome, got "
            f"{type(comparison.current_validated_asymmetry_outcome).__name__}"
        )
    if not isinstance(comparison.current_mispricing_state, MispricingState):
        raise ValueError(f"current_mispricing_state must be a MispricingState member, got {comparison.current_mispricing_state!r}")
    if not isinstance(comparison.current_survival_state, SurvivalStatus):
        raise ValueError(f"current_survival_state must be a SurvivalStatus member, got {comparison.current_survival_state!r}")
    if comparison.current_payoff_state is not None and not isinstance(comparison.current_payoff_state, PayoffState):
        raise ValueError(f"current_payoff_state must be None or a PayoffState member, got {comparison.current_payoff_state!r}")
    if not comparison.current_invalidation_conditions or any(
        not c or not c.strip() for c in comparison.current_invalidation_conditions
    ):
        raise ValueError(
            f"current_invalidation_conditions must be a non-empty tuple of non-empty strings, got "
            f"{comparison.current_invalidation_conditions!r}"
        )

    required_when_has_predecessor = (
        ("previous_thesis_version_id", comparison.previous_thesis_version_id),
        ("previous_validated_asymmetry_outcome", comparison.previous_validated_asymmetry_outcome),
        ("previous_mispricing_state", comparison.previous_mispricing_state),
        ("previous_survival_state", comparison.previous_survival_state),
        ("previous_invalidation_conditions", comparison.previous_invalidation_conditions),
        ("validated_asymmetry_outcome_changed", comparison.validated_asymmetry_outcome_changed),
        ("mispricing_state_changed", comparison.mispricing_state_changed),
        ("survival_state_changed", comparison.survival_state_changed),
        ("payoff_state_changed", comparison.payoff_state_changed),
        ("invalidation_conditions_added", comparison.invalidation_conditions_added),
        ("invalidation_conditions_removed", comparison.invalidation_conditions_removed),
    )
    if comparison.has_predecessor:
        for name, value in required_when_has_predecessor:
            if value is None:
                raise ValueError(f"{name} must not be None when has_predecessor is True")
        if not comparison.previous_thesis_version_id.strip():
            raise ValueError("previous_thesis_version_id must be a non-empty string when has_predecessor is True")
    else:
        for name, value in required_when_has_predecessor:
            if value is not None:
                raise ValueError(f"{name} must be None when has_predecessor is False, got {value!r}")
        if comparison.previous_payoff_state is not None:
            raise ValueError("previous_payoff_state must be None when has_predecessor is False")


def assemble_thesis_version_comparison(
    decision: HumanDecision,
    *,
    thesis_versions: ThesisVersionRepository,
    validated_asymmetry_assessments: ValidatedAsymmetryAssessmentRepository,
) -> ThesisVersionComparison:
    """Pure and deterministic: resolves `decision`'s two `ThesisVersion`
    references and each one's own referenced
    `ValidatedAsymmetryAssessment`, then diffs the resulting real,
    stored state. Independently re-verifies existence of every
    reference it resolves rather than assuming `decision` was
    constructed through a repository that already checked this --
    mirroring every other cross-reference resolution in this codebase.
    """
    current_thesis = thesis_versions.get(decision.current_thesis_version_id)
    if current_thesis is None:
        raise ValueError(
            f"HumanDecision {decision.decision_id!r} references current_thesis_version_id "
            f"{decision.current_thesis_version_id!r}, which does not exist"
        )
    current_vaa = validated_asymmetry_assessments.get(current_thesis.validated_asymmetry_assessment_id)
    if current_vaa is None:
        raise ValueError(
            f"ThesisVersion {current_thesis.thesis_version_id!r} references validated_asymmetry_assessment_id "
            f"{current_thesis.validated_asymmetry_assessment_id!r}, which does not exist"
        )

    if decision.previous_thesis_version_id is None:
        return ThesisVersionComparison(
            current_thesis_version_id=current_thesis.thesis_version_id,
            previous_thesis_version_id=None,
            has_predecessor=False,
            current_validated_asymmetry_outcome=current_vaa.outcome,
            previous_validated_asymmetry_outcome=None,
            validated_asymmetry_outcome_changed=None,
            current_mispricing_state=current_vaa.mispricing_state,
            previous_mispricing_state=None,
            mispricing_state_changed=None,
            current_survival_state=current_vaa.survival_state,
            previous_survival_state=None,
            survival_state_changed=None,
            current_payoff_state=current_vaa.payoff_state,
            previous_payoff_state=None,
            payoff_state_changed=None,
            current_invalidation_conditions=current_thesis.invalidation_conditions,
            previous_invalidation_conditions=None,
            invalidation_conditions_added=None,
            invalidation_conditions_removed=None,
        )

    previous_thesis = thesis_versions.get(decision.previous_thesis_version_id)
    if previous_thesis is None:
        raise ValueError(
            f"HumanDecision {decision.decision_id!r} references previous_thesis_version_id "
            f"{decision.previous_thesis_version_id!r}, which does not exist"
        )
    previous_vaa = validated_asymmetry_assessments.get(previous_thesis.validated_asymmetry_assessment_id)
    if previous_vaa is None:
        raise ValueError(
            f"ThesisVersion {previous_thesis.thesis_version_id!r} references validated_asymmetry_assessment_id "
            f"{previous_thesis.validated_asymmetry_assessment_id!r}, which does not exist"
        )

    current_conditions = tuple(current_thesis.invalidation_conditions)
    previous_conditions = tuple(previous_thesis.invalidation_conditions)

    return ThesisVersionComparison(
        current_thesis_version_id=current_thesis.thesis_version_id,
        previous_thesis_version_id=previous_thesis.thesis_version_id,
        has_predecessor=True,
        current_validated_asymmetry_outcome=current_vaa.outcome,
        previous_validated_asymmetry_outcome=previous_vaa.outcome,
        validated_asymmetry_outcome_changed=current_vaa.outcome != previous_vaa.outcome,
        current_mispricing_state=current_vaa.mispricing_state,
        previous_mispricing_state=previous_vaa.mispricing_state,
        mispricing_state_changed=current_vaa.mispricing_state != previous_vaa.mispricing_state,
        current_survival_state=current_vaa.survival_state,
        previous_survival_state=previous_vaa.survival_state,
        survival_state_changed=current_vaa.survival_state != previous_vaa.survival_state,
        current_payoff_state=current_vaa.payoff_state,
        previous_payoff_state=previous_vaa.payoff_state,
        payoff_state_changed=current_vaa.payoff_state != previous_vaa.payoff_state,
        current_invalidation_conditions=current_conditions,
        previous_invalidation_conditions=previous_conditions,
        invalidation_conditions_added=tuple(sorted(set(current_conditions) - set(previous_conditions))),
        invalidation_conditions_removed=tuple(sorted(set(previous_conditions) - set(current_conditions))),
    )
