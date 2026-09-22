"""Deterministic thesis-version comparison assembly for `HumanDecision`
(Slice 2), per docs/ENGINE_SPEC.md §40-41 and
docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md.

Assembles the decision-relevant change context between the two real,
already-stored `ThesisVersion`s a `HumanDecision` references -- by
following each version's own `validated_asymmetry_assessment_id` to its
real `ValidatedAsymmetryAssessment`, `scenario_set_id` to its real
`ScenarioSet` (and, transitively, that `ScenarioSet`'s own
`expectations_interpretation_id`, when cited, to its real
`ExpectationsInterpretation` and that interpretation's own
`expectations_gap_id` to its real `ExpectationsGap`), and
`research_synthesis_id` to its real `ResearchSynthesis` -- then diffs
the resulting stored state. No LLM involvement anywhere in this module:
every value compared here already exists as a stored, deterministic
fact one or more reference-hops away; this module only reads and diffs
it, per the user's explicit Slice 2 instruction ("do not use an LLM to
infer deltas that can be obtained from the version chain") and the
second pre-merge correction's explicit instruction not to infer which
evidence is "important."

`OLD PROBABILITIES`/`NEW PROBABILITIES` are surfaced as
`ScenarioProbabilities`, built strictly from each referenced
`ScenarioSet`'s own `branches`.

`OLD IMPLIED EXPECTATIONS`/`NEW IMPLIED EXPECTATIONS` are surfaced as
`ImpliedExpectationsSnapshot`, which carries both the
`ExpectationsInterpretation`'s own copied-and-verified classification
fields (`identifiability_status`/`model_applicability`/
`consensus_status`/`treated_as_meaningful_market_expectation`) AND the
actual reverse-implied-expectation scalars from the real, referenced
`ExpectationsGap` (`target_variable`/`gap_status`/`solved_variable`/
`implied_revenue_growth`/`implied_margin`/`implied_terminal_growth`/
`other_implied_variables`/`consensus_forecast`/`internal_base_case`/
`implied_vs_consensus`/`implied_vs_internal`) -- the second pre-merge
correction's fix for a gap in which the first implementation carried
only classification metadata, never the actual implied expectation
itself. It deliberately omits `ExpectationsInterpretation.interpretation_text`/
`potential_mismatch_note` (LLM-authored narrative fields on that
record) and surfaces only fields that are copied-and-verified facts,
never LLM-authored. A `ScenarioSet` with no `expectations_interpretation_id`
on file yields an honest `None`, not a fabricated placeholder.
`interpretation_id`/`expectations_gap_id` are kept for audit
traceability only and excluded from `implied_expectations_changed`'s
own comparison (see `_implied_expectations_substance`): two different
records that reach the identical substantive state are unchanged, not
changed, merely because a new record id exists.

`NEW INFORMATION` (§40) / Definition of Done item 19 ("decisions
explicitly identify what new evidence caused the change") is surfaced
as `NewInformationSnapshot`/`NewInformationDelta`, built strictly from
each `ThesisVersion`'s own `change_candidate_id`/`research_synthesis_id`
references and, when a `ResearchSynthesis` exists, its own already-
stored `findings`/`contradicting_evidence_claim_ids`/`disagreements`/
`unknowns`/`resolution_conditions` -- reduced to `SynthesisFindingSnapshot`/
`SynthesisDisagreementSnapshot` (each finding/disagreement's own
supporting reference ids, never `SynthesisFinding.finding_text`/
`SynthesisDisagreement.description`/`ResearchSynthesis.synthesis_narrative`,
which are LLM-authored narrative) plus the two already-atomic string
tuples. No new evidence ontology is invented: every field here already
exists on `ResearchSynthesis`/`ThesisVersion` today. `NewInformationDelta`
is a pure difference over that evidence -- which findings/
contradicting-claims/disagreements/unknowns/resolution-conditions are
new versus removed between the two thesis versions -- never a judgment
about which evidence matters. Findings/disagreements are compared by
their own supporting-reference content
(`_finding_content_key`/`_disagreement_content_key`), not by
`finding_id`/`disagreement_id`/`research_synthesis_id`, since
`ResearchSynthesizer` mints fresh ids on every synthesis run even when
the same grounded evidence is cited again.

For a root decision (`HumanDecision.previous_thesis_version_id is
None`), `assemble_thesis_version_comparison` returns the explicit
no-predecessor state (`has_predecessor=False`, every `previous_*`/
`*_changed`/`*_delta` field `None`) rather than synthesizing or
guessing a prior thesis -- per the user's explicit decision #3 on root
decisions.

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
from typing import Mapping, Optional

from investment_engine.decision.human_decision import HumanDecision
from investment_engine.expectations.enums import GapStatus, TargetVariable
from investment_engine.expectations.expectations_gap import ExpectationsGapRepository
from investment_engine.expectations.identifiability import IdentifiabilityStatus, ModelApplicabilityStatus
from investment_engine.forecasts.mispricing import MispricingState
from investment_engine.forecasts.validated_asymmetry import ValidatedAsymmetryAssessmentRepository, ValidatedAsymmetryOutcome
from investment_engine.repricing.enums import ValuationConsensusStatus
from investment_engine.research.expectations import ExpectationsInterpretationRepository
from investment_engine.research.survival import SurvivalStatus
from investment_engine.research.synthesis import ResearchSynthesisRepository
from investment_engine.thesis.thesis_version import ThesisVersion, ThesisVersionRepository
from investment_engine.underwriting.payoff import PayoffState
from investment_engine.underwriting.scenarios import ScenarioLabel, ScenarioSet, ScenarioSetRepository

__all__ = [
    "ScenarioProbabilities",
    "ImpliedExpectationsSnapshot",
    "SynthesisFindingSnapshot",
    "SynthesisDisagreementSnapshot",
    "SynthesisEvidenceSnapshot",
    "NewInformationSnapshot",
    "NewInformationDelta",
    "ThesisVersionComparison",
    "assemble_thesis_version_comparison",
]


def _require_non_blank_optional(name: str, value: Optional[str]) -> None:
    if value is not None and not value.strip():
        raise ValueError(f"{name} must be a non-empty string when present")


def _require_non_blank_tuple(name: str, values) -> None:
    if any(not v or not v.strip() for v in values):
        raise ValueError(f"{name} must contain only non-empty strings, got {values!r}")


def _require_finite_optional(name: str, value) -> None:
    if value is not None and (not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value)):
        raise ValueError(f"{name} must be None or a finite number, got {value!r}")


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
    """A `ScenarioSet`'s referenced `ExpectationsInterpretation` AND the
    real `ExpectationsGap` it in turn references -- §40's `OLD/NEW
    IMPLIED EXPECTATIONS`. Carries both halves of the real Phase 4
    result: the interpretation's own copied-and-verified classification
    (`identifiability_status`/`model_applicability`/`consensus_status`/
    `treated_as_meaningful_market_expectation`) and the gap's own actual
    implied-expectation scalars (`target_variable`/`gap_status`/
    `solved_variable`/`implied_revenue_growth`/`implied_margin`/
    `implied_terminal_growth`/`other_implied_variables`/
    `consensus_forecast`/`internal_base_case`/`implied_vs_consensus`/
    `implied_vs_internal`). `interpretation_text`/`potential_mismatch_note`
    -- genuinely LLM-authored narrative fields on `ExpectationsInterpretation`
    -- are deliberately not surfaced here; this module diffs structured
    state, never narrative."""

    interpretation_id: str
    identifiability_status: Optional[IdentifiabilityStatus]
    model_applicability: Optional[ModelApplicabilityStatus]
    consensus_status: ValuationConsensusStatus
    treated_as_meaningful_market_expectation: bool

    expectations_gap_id: str
    target_variable: TargetVariable
    gap_status: GapStatus
    solved_variable: Optional[TargetVariable]
    implied_revenue_growth: Optional[float]
    implied_margin: Optional[float]
    implied_terminal_growth: Optional[float]
    other_implied_variables: Mapping[str, float]
    consensus_forecast: Optional[float]
    internal_base_case: Optional[float]
    implied_vs_consensus: Optional[float]
    implied_vs_internal: Optional[float]

    def __post_init__(self) -> None:
        object.__setattr__(self, "other_implied_variables", dict(self.other_implied_variables))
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

    if not snapshot.expectations_gap_id or not snapshot.expectations_gap_id.strip():
        raise ValueError("expectations_gap_id must be a non-empty string")
    if not isinstance(snapshot.target_variable, TargetVariable):
        raise ValueError(f"target_variable must be a TargetVariable member, got {snapshot.target_variable!r}")
    if not isinstance(snapshot.gap_status, GapStatus):
        raise ValueError(f"gap_status must be a GapStatus member, got {snapshot.gap_status!r}")
    if snapshot.solved_variable is not None and not isinstance(snapshot.solved_variable, TargetVariable):
        raise ValueError(f"solved_variable must be None or a TargetVariable member, got {snapshot.solved_variable!r}")
    for name, value in (
        ("implied_revenue_growth", snapshot.implied_revenue_growth),
        ("implied_margin", snapshot.implied_margin),
        ("implied_terminal_growth", snapshot.implied_terminal_growth),
        ("consensus_forecast", snapshot.consensus_forecast),
        ("internal_base_case", snapshot.internal_base_case),
        ("implied_vs_consensus", snapshot.implied_vs_consensus),
        ("implied_vs_internal", snapshot.implied_vs_internal),
    ):
        _require_finite_optional(name, value)
    if not isinstance(snapshot.other_implied_variables, Mapping):
        raise ValueError(f"other_implied_variables must be a Mapping, got {type(snapshot.other_implied_variables).__name__}")
    for key, value in snapshot.other_implied_variables.items():
        if not isinstance(key, str) or not key.strip():
            raise ValueError(f"other_implied_variables keys must be non-empty strings, got {key!r}")
        _require_finite_optional(f"other_implied_variables[{key!r}]", value)


def _implied_expectations_substance(snapshot: Optional[ImpliedExpectationsSnapshot]):
    """The comparison-relevant content of a snapshot, excluding its own
    `interpretation_id`/`expectations_gap_id` -- two different records
    (e.g. Phase 4 re-run between thesis versions) that reach the
    identical classification AND the identical implied-expectation
    scalars represent an UNCHANGED implied-expectations state, not a
    changed one; the ids are kept on the snapshot itself only for audit
    traceability, never as part of what counts as "changed." Two
    records with the same classification but DIFFERENT implied scalars
    (e.g. `implied_revenue_growth`) DO count as changed -- the scalars
    are included here precisely so that case is caught."""
    if snapshot is None:
        return None
    return (
        snapshot.identifiability_status,
        snapshot.model_applicability,
        snapshot.consensus_status,
        snapshot.treated_as_meaningful_market_expectation,
        snapshot.target_variable,
        snapshot.gap_status,
        snapshot.solved_variable,
        snapshot.implied_revenue_growth,
        snapshot.implied_margin,
        snapshot.implied_terminal_growth,
        tuple(sorted(snapshot.other_implied_variables.items())),
        snapshot.consensus_forecast,
        snapshot.internal_base_case,
        snapshot.implied_vs_consensus,
        snapshot.implied_vs_internal,
    )


def _require_entity_match(
    *, company_id: str, security_id: Optional[str], other_company_id: str, other_security_id: Optional[str],
    subject_label: str, other_label: str,
) -> None:
    """The same Optional-tolerant entity-matching rule used throughout
    this codebase's repositories (e.g. `ScenarioSetRepository`'s own
    `_require_matching_entity`), inlined here because this module is a
    read-only assembly function, not a repository -- but the same
    defense-in-depth discipline applies: a resolved reference is
    re-verified against the real object it points to every time it is
    read, not merely trusted because an upstream repository already
    checked it once at storage time (which would not catch tampering
    applied to an already-stored object afterward)."""
    if company_id != other_company_id:
        raise ValueError(
            f"{subject_label} has company_id {company_id!r}, which does not match its referenced {other_label}'s "
            f"company_id {other_company_id!r}"
        )
    if security_id is not None and other_security_id is not None and security_id != other_security_id:
        raise ValueError(
            f"{subject_label} has security_id {security_id!r}, which does not match its referenced {other_label}'s "
            f"security_id {other_security_id!r}"
        )


def _implied_expectations(
    scenario_set: ScenarioSet, *, expectations_interpretations: ExpectationsInterpretationRepository,
    expectations_gaps: ExpectationsGapRepository,
) -> Optional[ImpliedExpectationsSnapshot]:
    if scenario_set.expectations_interpretation_id is None:
        return None
    interpretation = expectations_interpretations.get(scenario_set.expectations_interpretation_id)
    if interpretation is None:
        raise ValueError(
            f"ScenarioSet {scenario_set.scenario_set_id!r} references expectations_interpretation_id "
            f"{scenario_set.expectations_interpretation_id!r}, which does not exist"
        )
    gap = expectations_gaps.get(interpretation.expectations_gap_id)
    if gap is None:
        raise ValueError(
            f"ExpectationsInterpretation {interpretation.interpretation_id!r} references expectations_gap_id "
            f"{interpretation.expectations_gap_id!r}, which does not exist"
        )
    # Defense-in-depth: InMemoryExpectationsInterpretationRepository.add()
    # already enforces interpretation-vs-gap entity matching at storage
    # time (a pre-merge integrity fix), and InMemoryScenarioSetRepository.add()
    # already enforces scenario_set-vs-interpretation entity matching --
    # but this function reads both objects fresh from their repositories
    # on every call, so it re-verifies the full chain itself rather than
    # trusting that neither was tampered (e.g. via object.__setattr__)
    # after being stored.
    _require_entity_match(
        company_id=interpretation.company_id, security_id=interpretation.security_id,
        other_company_id=gap.company_id, other_security_id=gap.security_id,
        subject_label=f"ExpectationsInterpretation {interpretation.interpretation_id!r}",
        other_label=f"its referenced ExpectationsGap {gap.expectations_gap_id!r}",
    )
    _require_entity_match(
        company_id=scenario_set.company_id, security_id=scenario_set.security_id,
        other_company_id=gap.company_id, other_security_id=gap.security_id,
        subject_label=f"ScenarioSet {scenario_set.scenario_set_id!r}",
        other_label=f"its transitively referenced ExpectationsGap {gap.expectations_gap_id!r}",
    )
    return ImpliedExpectationsSnapshot(
        interpretation_id=interpretation.interpretation_id,
        identifiability_status=interpretation.identifiability_status,
        model_applicability=interpretation.model_applicability,
        consensus_status=interpretation.consensus_status,
        treated_as_meaningful_market_expectation=interpretation.treated_as_meaningful_market_expectation,
        expectations_gap_id=gap.expectations_gap_id,
        target_variable=gap.target_variable,
        gap_status=gap.gap_status,
        solved_variable=gap.solved_variable,
        implied_revenue_growth=gap.implied_revenue_growth,
        implied_margin=gap.implied_margin,
        implied_terminal_growth=gap.implied_terminal_growth,
        other_implied_variables=dict(gap.other_implied_variables),
        consensus_forecast=gap.consensus_forecast,
        internal_base_case=gap.internal_base_case,
        implied_vs_consensus=gap.implied_vs_consensus,
        implied_vs_internal=gap.implied_vs_internal,
    )


@dataclass(frozen=True)
class SynthesisFindingSnapshot:
    """One `SynthesisFinding`, reduced to its own supporting reference
    id tuples -- never `finding_text` (LLM-authored narrative).
    `finding_id` is kept for audit traceability only and deliberately
    excluded from the content-based equality `_finding_content_key`
    uses for comparison: `ResearchSynthesizer` mints a fresh
    `finding_id` (`f"{run_id}-finding-{n}"`) every time synthesis runs,
    even when the same grounded evidence is cited again, so comparing
    by `finding_id` would falsely report unchanged evidence as new."""

    finding_id: str
    supporting_claim_ids: tuple[str, ...]
    supporting_causal_edge_ids: tuple[str, ...]
    supporting_validator_relationship_ids: tuple[str, ...]
    supporting_challenge_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        for name in ("supporting_claim_ids", "supporting_causal_edge_ids", "supporting_validator_relationship_ids", "supporting_challenge_ids"):
            object.__setattr__(self, name, tuple(getattr(self, name)))
        if not self.finding_id or not self.finding_id.strip():
            raise ValueError("finding_id must be a non-empty string")
        for name in ("supporting_claim_ids", "supporting_causal_edge_ids", "supporting_validator_relationship_ids", "supporting_challenge_ids"):
            _require_non_blank_tuple(name, getattr(self, name))


def _finding_content_key(finding: SynthesisFindingSnapshot):
    return (
        tuple(sorted(finding.supporting_claim_ids)),
        tuple(sorted(finding.supporting_causal_edge_ids)),
        tuple(sorted(finding.supporting_validator_relationship_ids)),
        tuple(sorted(finding.supporting_challenge_ids)),
    )


@dataclass(frozen=True)
class SynthesisDisagreementSnapshot:
    """One `SynthesisDisagreement`, reduced to the two edges it
    connects -- never `description` (LLM-authored narrative).
    `disagreement_id` is kept for audit traceability only and excluded
    from `_disagreement_content_key`'s comparison, for the same
    fresh-id-per-run reason as `SynthesisFindingSnapshot.finding_id`."""

    disagreement_id: str
    causal_edge_id: str
    challenge_id: str

    def __post_init__(self) -> None:
        if not self.disagreement_id or not self.disagreement_id.strip():
            raise ValueError("disagreement_id must be a non-empty string")
        if not self.causal_edge_id or not self.causal_edge_id.strip():
            raise ValueError("causal_edge_id must be a non-empty string")
        if not self.challenge_id or not self.challenge_id.strip():
            raise ValueError("challenge_id must be a non-empty string")


def _disagreement_content_key(disagreement: SynthesisDisagreementSnapshot):
    return (disagreement.causal_edge_id, disagreement.challenge_id)


@dataclass(frozen=True)
class SynthesisEvidenceSnapshot:
    """A `ResearchSynthesis`'s own structured evidence -- never
    `SynthesisFinding.finding_text`, `SynthesisDisagreement.description`,
    or `ResearchSynthesis.synthesis_narrative`, all of which are
    LLM-authored narrative this module does not duplicate or
    reinterpret. `research_synthesis_id` is kept for audit traceability
    only and excluded from any "changed" comparison (mirrors
    `ImpliedExpectationsSnapshot.interpretation_id`)."""

    research_synthesis_id: str
    findings: tuple[SynthesisFindingSnapshot, ...]
    contradicting_evidence_claim_ids: tuple[str, ...]
    disagreements: tuple[SynthesisDisagreementSnapshot, ...]
    unknowns: tuple[str, ...]
    resolution_conditions: tuple[str, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "findings", tuple(self.findings))
        object.__setattr__(self, "contradicting_evidence_claim_ids", tuple(self.contradicting_evidence_claim_ids))
        object.__setattr__(self, "disagreements", tuple(self.disagreements))
        object.__setattr__(self, "unknowns", tuple(self.unknowns))
        object.__setattr__(self, "resolution_conditions", tuple(self.resolution_conditions))
        _validate_synthesis_evidence_snapshot_invariants(self)


def _validate_synthesis_evidence_snapshot_invariants(snapshot: SynthesisEvidenceSnapshot) -> None:
    if not snapshot.research_synthesis_id or not snapshot.research_synthesis_id.strip():
        raise ValueError("research_synthesis_id must be a non-empty string")
    for finding in snapshot.findings:
        if not isinstance(finding, SynthesisFindingSnapshot):
            raise ValueError(f"every entry in findings must be a SynthesisFindingSnapshot, got {type(finding).__name__}")
    for disagreement in snapshot.disagreements:
        if not isinstance(disagreement, SynthesisDisagreementSnapshot):
            raise ValueError(f"every entry in disagreements must be a SynthesisDisagreementSnapshot, got {type(disagreement).__name__}")
    _require_non_blank_tuple("contradicting_evidence_claim_ids", snapshot.contradicting_evidence_claim_ids)
    _require_non_blank_tuple("unknowns", snapshot.unknowns)
    _require_non_blank_tuple("resolution_conditions", snapshot.resolution_conditions)


def _synthesis_evidence(research_synthesis_id: str, *, research_syntheses: ResearchSynthesisRepository) -> SynthesisEvidenceSnapshot:
    synthesis = research_syntheses.get(research_synthesis_id)
    if synthesis is None:
        raise ValueError(f"research_synthesis_id {research_synthesis_id!r} does not exist")
    return SynthesisEvidenceSnapshot(
        research_synthesis_id=synthesis.synthesis_id,
        findings=tuple(
            SynthesisFindingSnapshot(
                finding_id=finding.finding_id,
                supporting_claim_ids=finding.supporting_claim_ids,
                supporting_causal_edge_ids=finding.supporting_causal_edge_ids,
                supporting_validator_relationship_ids=finding.supporting_validator_relationship_ids,
                supporting_challenge_ids=finding.supporting_challenge_ids,
            )
            for finding in synthesis.findings
        ),
        contradicting_evidence_claim_ids=tuple(synthesis.contradicting_evidence_claim_ids),
        disagreements=tuple(
            SynthesisDisagreementSnapshot(
                disagreement_id=disagreement.disagreement_id,
                causal_edge_id=disagreement.causal_edge_id,
                challenge_id=disagreement.challenge_id,
            )
            for disagreement in synthesis.disagreements
        ),
        unknowns=tuple(synthesis.unknowns),
        resolution_conditions=tuple(synthesis.resolution_conditions),
    )


@dataclass(frozen=True)
class NewInformationSnapshot:
    """§40's `NEW INFORMATION`, per Definition of Done item 19
    ("decisions explicitly identify what new evidence caused the
    change") -- built strictly from a `ThesisVersion`'s own
    `change_candidate_id`/`research_synthesis_id` references. No new
    evidence ontology is invented: both fields already exist on
    `ThesisVersion` today."""

    change_candidate_id: Optional[str]
    synthesis_evidence: Optional[SynthesisEvidenceSnapshot]

    def __post_init__(self) -> None:
        _require_non_blank_optional("change_candidate_id", self.change_candidate_id)
        if self.synthesis_evidence is not None and not isinstance(self.synthesis_evidence, SynthesisEvidenceSnapshot):
            raise ValueError(f"synthesis_evidence must be None or a SynthesisEvidenceSnapshot, got {type(self.synthesis_evidence).__name__}")


def _new_information(thesis: ThesisVersion, *, research_syntheses: ResearchSynthesisRepository) -> NewInformationSnapshot:
    synthesis_evidence = None
    if thesis.research_synthesis_id is not None:
        synthesis_evidence = _synthesis_evidence(thesis.research_synthesis_id, research_syntheses=research_syntheses)
    return NewInformationSnapshot(change_candidate_id=thesis.change_candidate_id, synthesis_evidence=synthesis_evidence)


@dataclass(frozen=True)
class NewInformationDelta:
    """The deterministic view of what changed between two
    `NewInformationSnapshot`s. Never a judgment about which evidence is
    "important" -- purely which items are present on one side and not
    the other. A missing `ResearchSynthesis` on either side is treated
    as an empty evidence set for this diff (an honest reflection of "no
    evidence recorded there," not an inferred value).
    `new_findings`/`removed_findings` and
    `new_disagreements`/`removed_disagreements` are compared by their
    own underlying supporting-reference content
    (`_finding_content_key`/`_disagreement_content_key`), never by
    `finding_id`/`disagreement_id` or by `research_synthesis_id` --
    `ResearchSynthesizer` mints fresh ids every synthesis run, so
    id-based comparison would falsely report unchanged evidence as new
    whenever a new (but content-identical) synthesis is stored."""

    change_candidate_id_changed: bool
    new_findings: tuple[SynthesisFindingSnapshot, ...]
    removed_findings: tuple[SynthesisFindingSnapshot, ...]
    new_contradicting_evidence_claim_ids: tuple[str, ...]
    removed_contradicting_evidence_claim_ids: tuple[str, ...]
    new_disagreements: tuple[SynthesisDisagreementSnapshot, ...]
    removed_disagreements: tuple[SynthesisDisagreementSnapshot, ...]
    new_unknowns: tuple[str, ...]
    resolved_unknowns: tuple[str, ...]
    new_resolution_conditions: tuple[str, ...]
    removed_resolution_conditions: tuple[str, ...]

    def __post_init__(self) -> None:
        for name in (
            "new_findings", "removed_findings",
            "new_contradicting_evidence_claim_ids", "removed_contradicting_evidence_claim_ids",
            "new_disagreements", "removed_disagreements",
            "new_unknowns", "resolved_unknowns",
            "new_resolution_conditions", "removed_resolution_conditions",
        ):
            object.__setattr__(self, name, tuple(getattr(self, name)))
        if not isinstance(self.change_candidate_id_changed, bool):
            raise ValueError(f"change_candidate_id_changed must be a bool, got {self.change_candidate_id_changed!r}")
        for finding in self.new_findings + self.removed_findings:
            if not isinstance(finding, SynthesisFindingSnapshot):
                raise ValueError(f"new_findings/removed_findings must contain only SynthesisFindingSnapshot, got {type(finding).__name__}")
        for disagreement in self.new_disagreements + self.removed_disagreements:
            if not isinstance(disagreement, SynthesisDisagreementSnapshot):
                raise ValueError(
                    f"new_disagreements/removed_disagreements must contain only SynthesisDisagreementSnapshot, got "
                    f"{type(disagreement).__name__}"
                )


def _new_and_removed(current_items, previous_items, content_key):
    previous_keys = {content_key(item) for item in previous_items}
    current_keys = {content_key(item) for item in current_items}
    new_items = tuple(item for item in current_items if content_key(item) not in previous_keys)
    removed_items = tuple(item for item in previous_items if content_key(item) not in current_keys)
    return new_items, removed_items


def _new_information_delta(current: NewInformationSnapshot, previous: NewInformationSnapshot) -> NewInformationDelta:
    current_evidence = current.synthesis_evidence
    previous_evidence = previous.synthesis_evidence

    current_findings = current_evidence.findings if current_evidence is not None else ()
    previous_findings = previous_evidence.findings if previous_evidence is not None else ()
    new_findings, removed_findings = _new_and_removed(current_findings, previous_findings, _finding_content_key)

    current_disagreements = current_evidence.disagreements if current_evidence is not None else ()
    previous_disagreements = previous_evidence.disagreements if previous_evidence is not None else ()
    new_disagreements, removed_disagreements = _new_and_removed(current_disagreements, previous_disagreements, _disagreement_content_key)

    current_contradicting = set(current_evidence.contradicting_evidence_claim_ids) if current_evidence is not None else set()
    previous_contradicting = set(previous_evidence.contradicting_evidence_claim_ids) if previous_evidence is not None else set()
    current_unknowns = set(current_evidence.unknowns) if current_evidence is not None else set()
    previous_unknowns = set(previous_evidence.unknowns) if previous_evidence is not None else set()
    current_resolution_conditions = set(current_evidence.resolution_conditions) if current_evidence is not None else set()
    previous_resolution_conditions = set(previous_evidence.resolution_conditions) if previous_evidence is not None else set()

    return NewInformationDelta(
        change_candidate_id_changed=current.change_candidate_id != previous.change_candidate_id,
        new_findings=new_findings, removed_findings=removed_findings,
        new_contradicting_evidence_claim_ids=tuple(sorted(current_contradicting - previous_contradicting)),
        removed_contradicting_evidence_claim_ids=tuple(sorted(previous_contradicting - current_contradicting)),
        new_disagreements=new_disagreements, removed_disagreements=removed_disagreements,
        new_unknowns=tuple(sorted(current_unknowns - previous_unknowns)),
        resolved_unknowns=tuple(sorted(previous_unknowns - current_unknowns)),
        new_resolution_conditions=tuple(sorted(current_resolution_conditions - previous_resolution_conditions)),
        removed_resolution_conditions=tuple(sorted(previous_resolution_conditions - current_resolution_conditions)),
    )


@dataclass(frozen=True)
class ThesisVersionComparison:
    """The deterministic diff between a `HumanDecision`'s
    `current_thesis_version_id` and its optional
    `previous_thesis_version_id`, both resolved to their real, stored
    `ThesisVersion`/`ValidatedAsymmetryAssessment`/`ScenarioSet`/
    `ExpectationsInterpretation`/`ExpectationsGap`/`ResearchSynthesis`
    objects.

    Three fields may legitimately be `None` even when `has_predecessor`
    is `True`: `previous_payoff_state` (a stored
    `ValidatedAsymmetryAssessment` may itself have `payoff_state=None`
    -- a `PAYOFF_INDETERMINATE_OR_MISSING` refusal is a valid, stored
    outcome), `previous_implied_expectations`/`current_implied_expectations`
    (a `ScenarioSet` may legitimately have no `expectations_interpretation_id`
    on file at all -- this is independent of whether a predecessor
    exists), and `NewInformationSnapshot.synthesis_evidence` nested
    inside `current_new_information`/`previous_new_information` (a
    `ThesisVersion` may legitimately have no `research_synthesis_id`).
    Every other `previous_*`/`*_changed`/`*_delta` field is `None` if
    and only if `has_predecessor` is `False`.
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

    current_new_information: NewInformationSnapshot
    previous_new_information: Optional[NewInformationSnapshot]
    new_information_delta: Optional[NewInformationDelta]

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
    if not isinstance(comparison.current_new_information, NewInformationSnapshot):
        raise ValueError(
            f"current_new_information must be a NewInformationSnapshot, got {type(comparison.current_new_information).__name__}"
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

    if comparison.previous_new_information is not None and not isinstance(comparison.previous_new_information, NewInformationSnapshot):
        raise ValueError(
            f"previous_new_information must be None or a NewInformationSnapshot, got "
            f"{type(comparison.previous_new_information).__name__}"
        )
    if comparison.new_information_delta is not None and not isinstance(comparison.new_information_delta, NewInformationDelta):
        raise ValueError(
            f"new_information_delta must be None or a NewInformationDelta, got {type(comparison.new_information_delta).__name__}"
        )

    required_when_has_predecessor = (
        ("previous_thesis_version_id", comparison.previous_thesis_version_id),
        ("previous_validated_asymmetry_outcome", comparison.previous_validated_asymmetry_outcome),
        ("previous_mispricing_state", comparison.previous_mispricing_state),
        ("previous_survival_state", comparison.previous_survival_state),
        ("previous_scenario_probabilities", comparison.previous_scenario_probabilities),
        ("previous_new_information", comparison.previous_new_information),
        ("new_information_delta", comparison.new_information_delta),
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
    expectations_gaps: ExpectationsGapRepository,
    research_syntheses: ResearchSynthesisRepository,
) -> ThesisVersionComparison:
    """Pure and deterministic: resolves `decision`'s two `ThesisVersion`
    references and each one's own referenced `ValidatedAsymmetryAssessment`,
    `ScenarioSet` (and, transitively, that `ScenarioSet`'s own
    `ExpectationsInterpretation`/`ExpectationsGap`, when cited), and
    `ResearchSynthesis` (when cited), then diffs the resulting real,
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
    current_scenario_set = scenario_sets.get(current_thesis.scenario_set_id)
    if current_scenario_set is None:
        raise ValueError(
            f"ThesisVersion {current_thesis.thesis_version_id!r} references scenario_set_id "
            f"{current_thesis.scenario_set_id!r}, which does not exist"
        )
    current_probabilities = _scenario_probabilities(current_scenario_set)
    current_implied = _implied_expectations(
        current_scenario_set, expectations_interpretations=expectations_interpretations, expectations_gaps=expectations_gaps,
    )
    current_new_information = _new_information(current_thesis, research_syntheses=research_syntheses)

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
            current_new_information=current_new_information,
            previous_new_information=None,
            new_information_delta=None,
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
    previous_implied = _implied_expectations(
        previous_scenario_set, expectations_interpretations=expectations_interpretations, expectations_gaps=expectations_gaps,
    )
    previous_new_information = _new_information(previous_thesis, research_syntheses=research_syntheses)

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
        current_new_information=current_new_information,
        previous_new_information=previous_new_information,
        new_information_delta=_new_information_delta(current_new_information, previous_new_information),
        current_invalidation_conditions=current_conditions,
        previous_invalidation_conditions=previous_conditions,
        invalidation_conditions_added=tuple(sorted(set(current_conditions) - set(previous_conditions))),
        invalidation_conditions_removed=tuple(sorted(set(previous_conditions) - set(current_conditions))),
    )
