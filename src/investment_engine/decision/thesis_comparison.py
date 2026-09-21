"""Deterministic thesis-version comparison assembly for `HumanDecision`
(Slice 2), per docs/ENGINE_SPEC.md §40-41 and
docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md.

Assembles the decision-relevant change context between the two real,
already-stored `ThesisVersion`s a `HumanDecision` references -- by
following each version's own `validated_asymmetry_assessment_id` to its
real `ValidatedAsymmetryAssessment` and `scenario_set_id` to its real
`ScenarioSet` (and, transitively, that `ScenarioSet`'s own
`expectations_interpretation_id`, when cited, to its real
`ExpectationsInterpretation`) -- then diffs the resulting stored state.
No LLM involvement: every value compared here (`ValidatedAsymmetryOutcome`,
`MispricingState`, `SurvivalStatus`, `PayoffState`, `invalidation_conditions`,
per-branch scenario probabilities, and the `ExpectationsInterpretation`'s
own already-verified `identifiability_status`/`model_applicability`/
`consensus_status` fields) already exists as a stored, deterministic
fact one or two reference-hops away; this module only reads and diffs
it, per the user's explicit Slice 2 instruction ("do not use an LLM to
infer deltas that can be obtained from the version chain").

`OLD PROBABILITIES`/`NEW PROBABILITIES` and `OLD IMPLIED EXPECTATIONS`/
`NEW IMPLIED EXPECTATIONS` (ENGINE_SPEC.md §40's own field list; scoped
into this slice by docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md) are
surfaced as `ScenarioProbabilities`/`ImpliedExpectationsSnapshot`
below, built strictly from each referenced `ScenarioSet`'s own
`branches`/`expectations_interpretation_id` -- never inferred,
estimated, or LLM-summarized. `ImpliedExpectationsSnapshot` deliberately
omits `ExpectationsInterpretation.interpretation_text`/
`potential_mismatch_note` (LLM-authored narrative fields on that
record) and surfaces only the structured fields that record's own
module docstring confirms are copied-and-verified facts, never
LLM-authored, on `ExpectationsInterpretation` itself. A `ScenarioSet`
with no `expectations_interpretation_id` on file yields an honest
`None`, not a fabricated placeholder.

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

import math
from dataclasses import dataclass
from typing import Optional

from investment_engine.decision.human_decision import HumanDecision
from investment_engine.expectations.identifiability import IdentifiabilityStatus, ModelApplicabilityStatus
from investment_engine.forecasts.mispricing import MispricingState
from investment_engine.forecasts.validated_asymmetry import ValidatedAsymmetryAssessmentRepository, ValidatedAsymmetryOutcome
from investment_engine.repricing.enums import ValuationConsensusStatus
from investment_engine.research.expectations import ExpectationsInterpretationRepository
from investment_engine.research.survival import SurvivalStatus
from investment_engine.thesis.thesis_version import ThesisVersionRepository
from investment_engine.underwriting.payoff import PayoffState
from investment_engine.underwriting.scenarios import ScenarioLabel, ScenarioSet, ScenarioSetRepository

__all__ = [
    "ScenarioProbabilities",
    "ImpliedExpectationsSnapshot",
    "ThesisVersionComparison",
    "assemble_thesis_version_comparison",
]


@dataclass(frozen=True)
class ScenarioProbabilities:
    """A `ScenarioSet`'s three branch probabilities, copied verbatim --
    §40's `OLD PROBABILITIES`/`NEW PROBABILITIES`. Always present on a
    real `ScenarioSet` (branch probabilities are required, non-Optional,
    and already verified to sum to 1 by `ScenarioSet`'s own invariants);
    this snapshot re-checks only that each value is still a finite
    number, not the sum-to-1 invariant, which is `ScenarioSet`'s job."""

    bull_probability: float
    base_probability: float
    bear_probability: float

    def __post_init__(self) -> None:
        _validate_scenario_probabilities_invariants(self)


def _validate_scenario_probabilities_invariants(probabilities: ScenarioProbabilities) -> None:
    for name, value in (
        ("bull_probability", probabilities.bull_probability),
        ("base_probability", probabilities.base_probability),
        ("bear_probability", probabilities.bear_probability),
    ):
        if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
            raise ValueError(f"{name} must be a finite number, got {value!r}")


def _scenario_probabilities(scenario_set: ScenarioSet) -> ScenarioProbabilities:
    return ScenarioProbabilities(
        bull_probability=scenario_set.branch(ScenarioLabel.BULL).probability,
        base_probability=scenario_set.branch(ScenarioLabel.BASE).probability,
        bear_probability=scenario_set.branch(ScenarioLabel.BEAR).probability,
    )


@dataclass(frozen=True)
class ImpliedExpectationsSnapshot:
    """A `ScenarioSet`'s referenced `ExpectationsInterpretation`,
    reduced to only the fields that record's own module docstring
    confirms are copied-and-verified facts (never LLM-authored):
    `identifiability_status`, `model_applicability`, `consensus_status`,
    and the derived `treated_as_meaningful_market_expectation` property.
    `interpretation_text`/`potential_mismatch_note` -- genuinely
    LLM-authored narrative fields on `ExpectationsInterpretation` --
    are deliberately not surfaced here; this module diffs structured
    state, never narrative."""

    interpretation_id: str
    identifiability_status: Optional[IdentifiabilityStatus]
    model_applicability: Optional[ModelApplicabilityStatus]
    consensus_status: ValuationConsensusStatus
    treated_as_meaningful_market_expectation: bool

    def __post_init__(self) -> None:
        _validate_implied_expectations_snapshot_invariants(self)


def _validate_implied_expectations_snapshot_invariants(snapshot: ImpliedExpectationsSnapshot) -> None:
    if not snapshot.interpretation_id or not snapshot.interpretation_id.strip():
        raise ValueError("interpretation_id must be a non-empty string")
    if snapshot.identifiability_status is not None and not isinstance(snapshot.identifiability_status, IdentifiabilityStatus):
        raise ValueError(f"identifiability_status must be None or an IdentifiabilityStatus member, got {snapshot.identifiability_status!r}")
    if snapshot.model_applicability is not None and not isinstance(snapshot.model_applicability, ModelApplicabilityStatus):
        raise ValueError(f"model_applicability must be None or a ModelApplicabilityStatus member, got {snapshot.model_applicability!r}")
    if not isinstance(snapshot.consensus_status, ValuationConsensusStatus):
        raise ValueError(f"consensus_status must be a ValuationConsensusStatus member, got {snapshot.consensus_status!r}")
    if not isinstance(snapshot.treated_as_meaningful_market_expectation, bool):
        raise ValueError(
            f"treated_as_meaningful_market_expectation must be a bool, got {snapshot.treated_as_meaningful_market_expectation!r}"
        )


def _implied_expectations_substance(snapshot: Optional[ImpliedExpectationsSnapshot]):
    """The comparison-relevant content of a snapshot, excluding its own
    `interpretation_id` -- two different `ExpectationsInterpretation`
    records (e.g. Phase 4 re-run between thesis versions) that reach the
    identical identifiability/applicability/consensus/meaningfulness
    verdict represent an UNCHANGED implied-expectations state, not a
    changed one; `interpretation_id` is kept on the snapshot itself only
    for audit traceability, never as part of what counts as "changed.\""""
    if snapshot is None:
        return None
    return (
        snapshot.identifiability_status,
        snapshot.model_applicability,
        snapshot.consensus_status,
        snapshot.treated_as_meaningful_market_expectation,
    )


def _implied_expectations(
    scenario_set: ScenarioSet, *, expectations_interpretations: ExpectationsInterpretationRepository
) -> Optional[ImpliedExpectationsSnapshot]:
    if scenario_set.expectations_interpretation_id is None:
        return None
    interpretation = expectations_interpretations.get(scenario_set.expectations_interpretation_id)
    if interpretation is None:
        raise ValueError(
            f"ScenarioSet {scenario_set.scenario_set_id!r} references expectations_interpretation_id "
            f"{scenario_set.expectations_interpretation_id!r}, which does not exist"
        )
    return ImpliedExpectationsSnapshot(
        interpretation_id=interpretation.interpretation_id,
        identifiability_status=interpretation.identifiability_status,
        model_applicability=interpretation.model_applicability,
        consensus_status=interpretation.consensus_status,
        treated_as_meaningful_market_expectation=interpretation.treated_as_meaningful_market_expectation,
    )


@dataclass(frozen=True)
class ThesisVersionComparison:
    """The deterministic diff between a `HumanDecision`'s
    `current_thesis_version_id` and its optional
    `previous_thesis_version_id`, both resolved to their real, stored
    `ThesisVersion`/`ValidatedAsymmetryAssessment`/`ScenarioSet`
    objects.

    Two fields may legitimately be `None` even when `has_predecessor`
    is `True`: `previous_payoff_state` (a stored
    `ValidatedAsymmetryAssessment` may itself have `payoff_state=None`
    -- a `PAYOFF_INDETERMINATE_OR_MISSING` refusal is a valid, stored
    outcome) and `previous_implied_expectations`/
    `current_implied_expectations` (a `ScenarioSet` may legitimately
    have no `expectations_interpretation_id` on file at all -- this is
    independent of whether a predecessor exists). Every other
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

    current_scenario_probabilities: ScenarioProbabilities
    previous_scenario_probabilities: Optional[ScenarioProbabilities]
    scenario_probabilities_changed: Optional[bool]

    current_implied_expectations: Optional[ImpliedExpectationsSnapshot]
    previous_implied_expectations: Optional[ImpliedExpectationsSnapshot]
    implied_expectations_changed: Optional[bool]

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
    if not isinstance(comparison.current_scenario_probabilities, ScenarioProbabilities):
        raise ValueError(
            f"current_scenario_probabilities must be a ScenarioProbabilities, got "
            f"{type(comparison.current_scenario_probabilities).__name__}"
        )
    if not comparison.current_invalidation_conditions or any(
        not c or not c.strip() for c in comparison.current_invalidation_conditions
    ):
        raise ValueError(
            f"current_invalidation_conditions must be a non-empty tuple of non-empty strings, got "
            f"{comparison.current_invalidation_conditions!r}"
        )

    # Independently Optional regardless of has_predecessor -- a
    # ScenarioSet may have no expectations_interpretation_id on file at
    # all, on either side of the comparison.
    for label, snapshot in (
        ("current_implied_expectations", comparison.current_implied_expectations),
        ("previous_implied_expectations", comparison.previous_implied_expectations),
    ):
        if snapshot is not None and not isinstance(snapshot, ImpliedExpectationsSnapshot):
            raise ValueError(f"{label} must be None or an ImpliedExpectationsSnapshot, got {type(snapshot).__name__}")

    if comparison.previous_scenario_probabilities is not None and not isinstance(
        comparison.previous_scenario_probabilities, ScenarioProbabilities
    ):
        raise ValueError(
            f"previous_scenario_probabilities must be None or a ScenarioProbabilities, got "
            f"{type(comparison.previous_scenario_probabilities).__name__}"
        )

    required_when_has_predecessor = (
        ("previous_thesis_version_id", comparison.previous_thesis_version_id),
        ("previous_validated_asymmetry_outcome", comparison.previous_validated_asymmetry_outcome),
        ("previous_mispricing_state", comparison.previous_mispricing_state),
        ("previous_survival_state", comparison.previous_survival_state),
        ("previous_scenario_probabilities", comparison.previous_scenario_probabilities),
        ("previous_invalidation_conditions", comparison.previous_invalidation_conditions),
        ("validated_asymmetry_outcome_changed", comparison.validated_asymmetry_outcome_changed),
        ("mispricing_state_changed", comparison.mispricing_state_changed),
        ("survival_state_changed", comparison.survival_state_changed),
        ("payoff_state_changed", comparison.payoff_state_changed),
        ("scenario_probabilities_changed", comparison.scenario_probabilities_changed),
        ("implied_expectations_changed", comparison.implied_expectations_changed),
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
        if comparison.previous_implied_expectations is not None:
            raise ValueError("previous_implied_expectations must be None when has_predecessor is False")


def assemble_thesis_version_comparison(
    decision: HumanDecision,
    *,
    thesis_versions: ThesisVersionRepository,
    validated_asymmetry_assessments: ValidatedAsymmetryAssessmentRepository,
    scenario_sets: ScenarioSetRepository,
    expectations_interpretations: ExpectationsInterpretationRepository,
) -> ThesisVersionComparison:
    """Pure and deterministic: resolves `decision`'s two `ThesisVersion`
    references and each one's own referenced `ValidatedAsymmetryAssessment`
    and `ScenarioSet` (and, transitively, that `ScenarioSet`'s own
    `ExpectationsInterpretation`, when cited), then diffs the resulting
    real, stored state. Independently re-verifies existence of every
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
    current_scenario_set = scenario_sets.get(current_thesis.scenario_set_id)
    if current_scenario_set is None:
        raise ValueError(
            f"ThesisVersion {current_thesis.thesis_version_id!r} references scenario_set_id "
            f"{current_thesis.scenario_set_id!r}, which does not exist"
        )
    current_probabilities = _scenario_probabilities(current_scenario_set)
    current_implied = _implied_expectations(current_scenario_set, expectations_interpretations=expectations_interpretations)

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
            current_scenario_probabilities=current_probabilities,
            previous_scenario_probabilities=None,
            scenario_probabilities_changed=None,
            current_implied_expectations=current_implied,
            previous_implied_expectations=None,
            implied_expectations_changed=None,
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
    previous_scenario_set = scenario_sets.get(previous_thesis.scenario_set_id)
    if previous_scenario_set is None:
        raise ValueError(
            f"ThesisVersion {previous_thesis.thesis_version_id!r} references scenario_set_id "
            f"{previous_thesis.scenario_set_id!r}, which does not exist"
        )
    previous_probabilities = _scenario_probabilities(previous_scenario_set)
    previous_implied = _implied_expectations(previous_scenario_set, expectations_interpretations=expectations_interpretations)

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
        current_scenario_probabilities=current_probabilities,
        previous_scenario_probabilities=previous_probabilities,
        scenario_probabilities_changed=current_probabilities != previous_probabilities,
        current_implied_expectations=current_implied,
        previous_implied_expectations=previous_implied,
        implied_expectations_changed=_implied_expectations_substance(current_implied) != _implied_expectations_substance(previous_implied),
        current_invalidation_conditions=current_conditions,
        previous_invalidation_conditions=previous_conditions,
        invalidation_conditions_added=tuple(sorted(set(current_conditions) - set(previous_conditions))),
        invalidation_conditions_removed=tuple(sorted(set(previous_conditions) - set(current_conditions))),
    )
