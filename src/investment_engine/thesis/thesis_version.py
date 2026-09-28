"""`ThesisVersion` (Slice 1 only), per docs/ENGINE_SPEC.md §39 and
docs/PHASE_9_THESIS_OBJECT_DESIGN.md.

This is the deterministic Thesis Object manager -- a purely
orchestration/aggregation record, per the design doc's own confirmed
finding: no scoring, no classification, no heuristic dimension
selection, no LLM behavior, no policy judgment. Every upstream Phase
5-8 fact is referenced by id, never copied:

    ChangeCandidate                 (change_discovery, §20) -- Optional,
                                     the material-change entry point.
    ScenarioSet                     (underwriting, §36)     -- required,
                                     Bull/Base/Bear; CausalAnalysis is
                                     reachable transitively via its own
                                     causal_analysis_id.
    ResearchSynthesis               (research, §33.5)       -- Optional,
                                     `disagreements` is this design's
                                     confirmed source for §39's
                                     `variant_view` (see the design doc
                                     §4/§9 item 1) -- no other,
                                     independent source of variant/
                                     disagreement information is
                                     introduced here.
    ValidatedAsymmetryAssessment    (forecasts, §35.3)      -- required;
                                     survival, external-validation,
                                     mispricing, payoff, confirmability
                                     and catalyst-alignment state are
                                     ALL reachable transitively through
                                     this one reference and are never
                                     restated here. In particular,
                                     `required_validation_dimensions`/
                                     `validation_dimension_rationale`
                                     remain exactly where Phase 8 put
                                     them -- caller-supplied fields on
                                     `ValidatedAsymmetryAssessment`
                                     itself -- and are not duplicated,
                                     re-derived, or second-guessed here.

`primary_thesis_horizon`/`expected_catalyst_window`/
`expected_fundamental_realization_period` (docs/data_model.md §5) and
`invalidation_conditions` are the only genuinely NEW, thesis-owned
fields this slice introduces -- both are explicit, caller-asserted
JUDGMENT fields (per docs/data_model.md §1's FACT/DERIVED/INFERENCE/
JUDGMENT categorization -- every other field on this record is either
DERIVED/FACT-by-reference (the four ids above) or a plain identity
field), never a computed aggregate over the underlying per-branch/
per-forecast horizons.

`HorizonSpec` mirrors `underwriting.scenarios.ScenarioBranch.horizon_start`/
`horizon_end` as closely as the existing schema allows (same field
names' semantics, same `Optional[dt.datetime]` typing, same
"ordering checked only when both are present" invariant) -- deliberately
not a new horizon ontology.

Slice 2 adds versioning-chain behavior: `previous_thesis_version_id`
resolution (existence, `thesis_id` continuity, company/security
match, point-in-time ordering) and a `for_thesis(thesis_id)` accessor.
`previous_thesis_version_id=None` remains valid -- a thesis's first
("root") version never references a predecessor, and nothing here
infers one. Deliberately NOT introduced: a no-fork/single-head
constraint (two versions may share the same predecessor -- no
canonical document requires otherwise; see the Slice 2 checkpoint's
"unresolved policy question"), a current/head-version concept,
active/closed thesis state, optimistic locking, or any Decision
Discipline behavior. Golden-case tests remain Slice 3's job.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from investment_engine.change_discovery.change_candidate import ChangeCandidateRepository
from investment_engine.forecasts.validated_asymmetry import ValidatedAsymmetryAssessmentRepository
from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, require_timezone_aware
from investment_engine.research.synthesis import ResearchSynthesisRepository
from investment_engine.underwriting.payoff import PayoffAssessmentRepository
from investment_engine.underwriting.scenarios import ScenarioSetRepository

__all__ = [
    "HorizonSpec",
    "ThesisVersion",
    "ThesisVersionRepository",
    "InMemoryThesisVersionRepository",
]


@dataclass(frozen=True)
class HorizonSpec:
    """Mirrors `ScenarioBranch.horizon_start`/`horizon_end` exactly:
    both bounds independently `Optional[dt.datetime]`, ordering checked
    only when both are present. Not a new ontology -- the same shape,
    reused, because §39's three thesis-level horizon fields
    (docs/data_model.md §5) need the identical "an honest, optional
    realization window" semantics `ScenarioBranch` already established,
    just asserted once at the thesis level instead of once per branch."""

    start: Optional[dt.datetime]
    end: Optional[dt.datetime]

    def __post_init__(self) -> None:
        _validate_horizon_spec_invariants(self)


def _validate_horizon_spec_invariants(horizon: HorizonSpec) -> None:
    require_timezone_aware("start", horizon.start)
    require_timezone_aware("end", horizon.end)
    if horizon.start is not None and horizon.end is not None:
        if horizon.start > horizon.end:
            raise ValueError(f"start ({horizon.start}) must not be after end ({horizon.end})")


def _require_non_blank_optional(name: str, value: Optional[str]) -> None:
    if value is not None and not value.strip():
        raise ValueError(f"{name} must be a non-empty string when present")


@dataclass(frozen=True)
class ThesisVersion:
    """One point-in-time Thesis assembly, per §39. Slice 1: schema only
    -- see module docstring for exactly which fields are new here vs.
    reference-only.

    `thesis_horizon_rationale` is required (non-empty) whenever at
    least one of the three horizon fields is populated -- "show your
    work," the same discipline `PayoffAssessment.rationale` and
    `OmittedRiskReview.rationale` already established: an asserted
    horizon must always be explained. It may also be present with no
    horizon field set at all (e.g. "no horizon asserted yet; too early
    to say") -- only the reverse (a horizon with no explanation) is
    rejected.

    `invalidation_conditions` is required non-empty -- "what would
    prove this thesis wrong" is not optional at the thesis level, the
    same "must state something" discipline `ScenarioBranch.key_assumptions`/
    `conditions_required` already established at the branch level.
    """

    thesis_version_id: str
    thesis_id: str
    previous_thesis_version_id: Optional[str]

    run_id: str
    methodology_version: str

    company_id: str
    security_id: Optional[str]

    change_candidate_id: Optional[str]
    scenario_set_id: str
    research_synthesis_id: Optional[str]
    validated_asymmetry_assessment_id: str

    primary_thesis_horizon: Optional[HorizonSpec]
    expected_catalyst_window: Optional[HorizonSpec]
    expected_fundamental_realization_period: Optional[HorizonSpec]
    thesis_horizon_rationale: Optional[str]

    invalidation_conditions: tuple[str, ...]

    as_of_time: dt.datetime
    detected_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        object.__setattr__(self, "invalidation_conditions", tuple(self.invalidation_conditions))
        _validate_thesis_version_invariants(self)


def _validate_thesis_version_invariants(thesis: ThesisVersion) -> None:
    """Every LOCAL (construction-time-checkable) invariant, re-derived
    fresh from `thesis`'s own current field values. Shared by
    `__post_init__` and the repository's `add()` so a tampered instance
    is still caught at storage time. Does NOT check anything requiring
    the real referenced objects (existence, cross-consistency,
    point-in-time ordering) -- that is
    `InMemoryThesisVersionRepository.add()`'s job alone."""
    require_timezone_aware("as_of_time", thesis.as_of_time)
    require_timezone_aware("detected_at", thesis.detected_at)
    require_timezone_aware("ingested_at", thesis.ingested_at)
    require_timezone_aware("recorded_at", thesis.recorded_at)

    if not thesis.thesis_version_id or not thesis.thesis_version_id.strip():
        raise ValueError("thesis_version_id must be a non-empty string")
    if not thesis.thesis_id or not thesis.thesis_id.strip():
        raise ValueError("thesis_id must be a non-empty string")
    _require_non_blank_optional("previous_thesis_version_id", thesis.previous_thesis_version_id)

    if not thesis.company_id or not thesis.company_id.strip():
        raise ValueError("company_id must be a non-empty string")

    _require_non_blank_optional("change_candidate_id", thesis.change_candidate_id)
    if not thesis.scenario_set_id or not thesis.scenario_set_id.strip():
        raise ValueError("scenario_set_id must be a non-empty string")
    _require_non_blank_optional("research_synthesis_id", thesis.research_synthesis_id)
    if not thesis.validated_asymmetry_assessment_id or not thesis.validated_asymmetry_assessment_id.strip():
        raise ValueError("validated_asymmetry_assessment_id must be a non-empty string")

    for name, value in (
        ("primary_thesis_horizon", thesis.primary_thesis_horizon),
        ("expected_catalyst_window", thesis.expected_catalyst_window),
        ("expected_fundamental_realization_period", thesis.expected_fundamental_realization_period),
    ):
        if value is not None:
            if not isinstance(value, HorizonSpec):
                raise ValueError(f"{name} must be None or a HorizonSpec, got {type(value).__name__}")
            _validate_horizon_spec_invariants(value)

    any_horizon_set = any(
        value is not None
        for value in (thesis.primary_thesis_horizon, thesis.expected_catalyst_window, thesis.expected_fundamental_realization_period)
    )
    if any_horizon_set:
        if not thesis.thesis_horizon_rationale or not thesis.thesis_horizon_rationale.strip():
            raise ValueError(
                "thesis_horizon_rationale must be a non-empty string whenever any of primary_thesis_horizon/"
                "expected_catalyst_window/expected_fundamental_realization_period is set"
            )
    elif thesis.thesis_horizon_rationale is not None and not thesis.thesis_horizon_rationale.strip():
        raise ValueError("thesis_horizon_rationale must be a non-empty string when present")

    invalidation_conditions = tuple(thesis.invalidation_conditions)
    if not invalidation_conditions or any(not c or not c.strip() for c in invalidation_conditions):
        raise ValueError(
            f"invalidation_conditions must be a non-empty tuple of non-empty strings, got {thesis.invalidation_conditions!r}"
        )


class ThesisVersionRepository(ABC):
    @abstractmethod
    def add(self, thesis: ThesisVersion) -> None: ...

    @abstractmethod
    def get(self, thesis_version_id: str) -> Optional[ThesisVersion]: ...

    @abstractmethod
    def for_company(self, company_id: str) -> tuple[ThesisVersion, ...]: ...

    @abstractmethod
    def for_thesis(self, thesis_id: str) -> tuple[ThesisVersion, ...]: ...

    @abstractmethod
    def all(self) -> tuple[ThesisVersion, ...]:
        """Every stored `ThesisVersion`, across every company -- needed
        by a company-unscoped reader (e.g. a full, cross-company
        attention view) that has no other way to discover which
        companies exist at all. Read-only; no new persisted schema or
        invariant is introduced by this accessor."""


class InMemoryThesisVersionRepository(ThesisVersionRepository):
    """Keyed by permanent `thesis_version_id`. `add()` independently
    re-validates every local invariant `__post_init__` already checked,
    then independently re-verifies:

      - the referenced `ScenarioSet` and `ValidatedAsymmetryAssessment`
        both exist, belong to the same company/security, and
        point-in-time precede this thesis version;
      - the referenced `ValidatedAsymmetryAssessment`'s own
        `payoff_assessment_id` resolves to a real `PayoffAssessment`
        whose `scenario_set_id` EQUALS this thesis version's own
        `scenario_set_id` -- otherwise the two required references
        would silently describe two different scenario sets;
      - the optional `ResearchSynthesis`, when cited, exists, belongs
        to the same company/security, point-in-time precedes this
        thesis version, and its own `causal_analysis_id` equals the
        referenced `ScenarioSet`'s `causal_analysis_id` -- the same
        "no silently inconsistent pair of references" check, one hop
        further;
      - the optional `ChangeCandidate`, when cited, exists, belongs to
        the same company/security (`ChangeCandidate.security_id` is a
        required, non-Optional field -- see the exact-match note below),
        and point-in-time precedes this thesis version;
      - the optional `previous_thesis_version_id` (Slice 2), when
        cited, resolves to a real, already-stored `ThesisVersion` that
        shares this version's own `thesis_id`, matches company/
        security, and point-in-time precedes this version.

    `ChangeCandidate` carries no `recorded_at` field (a genuine,
    pre-existing schema difference from every other Phase 1-8 record --
    see docs/PHASE_9_THESIS_OBJECT_DESIGN.md's own "stop and report,
    don't silently redesign the upstream model" instruction). Its own
    `detected_at` -- "when detection happened" -- is the closest
    existing field to the "when this engine came to possess the
    record" role `recorded_at` plays everywhere else, and is used here
    for that half of the point-in-time check; `publicly_available_at`
    is used directly for the other half, unchanged.

    Cycles in the `previous_thesis_version_id` chain cannot be created
    through normal repository operations under append-only usage: a
    `previous_thesis_version_id` must already exist in `_by_id` at the
    moment `add()` resolves it (this same method, above, rejects a
    not-yet-existing predecessor), and `add()` offers no update/replace
    operation to later change a stored record's own references. For a
    cycle A -> B -> A to arise through `add()` calls alone, B would have
    to exist before A does (so A can reference B) AND A would have to
    exist before B does (so B can reference A) -- impossible given a
    single, strictly-ordered sequence of `add()` calls. This is a
    guarantee about the repository's own API, not about the Python
    object graph: nothing here prevents a caller who has kept a direct
    reference to an already-stored `ThesisVersion` from mutating it in
    place afterward (e.g. via `object.__setattr__`, the same mechanism
    every tampering test in this codebase already uses to bypass a
    frozen dataclass) -- a `dict` holds that object by reference, not by
    copy, so such a mutation would be visible through the repository too.
    No graph-cycle check or defensive copy is added for this: every
    other Phase 1-8 repository in this codebase carries the identical
    exposure and relies on the same discipline (repositories are not
    handed to adversarial callers who mutate stored objects directly).
    """

    def __init__(
        self,
        *,
        change_candidates: ChangeCandidateRepository,
        scenario_sets: ScenarioSetRepository,
        research_syntheses: ResearchSynthesisRepository,
        validated_asymmetry_assessments: ValidatedAsymmetryAssessmentRepository,
        payoff_assessments: PayoffAssessmentRepository,
    ) -> None:
        self._change_candidates = change_candidates
        self._scenario_sets = scenario_sets
        self._research_syntheses = research_syntheses
        self._validated_asymmetry_assessments = validated_asymmetry_assessments
        self._payoff_assessments = payoff_assessments
        self._by_id: dict[str, ThesisVersion] = {}

    def add(self, thesis: ThesisVersion) -> None:
        if thesis.thesis_version_id in self._by_id:
            raise ValueError(f"thesis_version_id {thesis.thesis_version_id!r} already exists; thesis versions are permanent")

        _validate_thesis_version_invariants(thesis)

        scenario_set = self._scenario_sets.get(thesis.scenario_set_id)
        if scenario_set is None:
            raise ValueError(
                f"ThesisVersion {thesis.thesis_version_id!r} references scenario_set_id {thesis.scenario_set_id!r}, "
                "which does not exist"
            )
        self._require_matching_entity(thesis, scenario_set, label="ScenarioSet")
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=thesis.as_of_time, dependent_recorded_at=thesis.recorded_at,
            dependency_publicly_available_at=scenario_set.as_of_time, dependency_recorded_at=scenario_set.recorded_at,
            dependent_label=f"ThesisVersion {thesis.thesis_version_id!r}",
            dependency_label=f"its referenced ScenarioSet {scenario_set.scenario_set_id!r}",
        )

        validated_asymmetry_assessment = self._validated_asymmetry_assessments.get(thesis.validated_asymmetry_assessment_id)
        if validated_asymmetry_assessment is None:
            raise ValueError(
                f"ThesisVersion {thesis.thesis_version_id!r} references validated_asymmetry_assessment_id "
                f"{thesis.validated_asymmetry_assessment_id!r}, which does not exist"
            )
        self._require_matching_entity(thesis, validated_asymmetry_assessment, label="ValidatedAsymmetryAssessment")
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=thesis.as_of_time, dependent_recorded_at=thesis.recorded_at,
            dependency_publicly_available_at=validated_asymmetry_assessment.as_of_time,
            dependency_recorded_at=validated_asymmetry_assessment.recorded_at,
            dependent_label=f"ThesisVersion {thesis.thesis_version_id!r}",
            dependency_label=f"its referenced ValidatedAsymmetryAssessment {validated_asymmetry_assessment.assessment_id!r}",
        )

        payoff_assessment = self._payoff_assessments.get(validated_asymmetry_assessment.payoff_assessment_id)
        if payoff_assessment is None:
            raise ValueError(
                f"ThesisVersion {thesis.thesis_version_id!r}'s referenced ValidatedAsymmetryAssessment "
                f"{validated_asymmetry_assessment.assessment_id!r} references payoff_assessment_id "
                f"{validated_asymmetry_assessment.payoff_assessment_id!r}, which does not exist"
            )
        if payoff_assessment.scenario_set_id != thesis.scenario_set_id:
            raise ValueError(
                f"ThesisVersion {thesis.thesis_version_id!r} references scenario_set_id {thesis.scenario_set_id!r}, "
                f"but its referenced ValidatedAsymmetryAssessment {validated_asymmetry_assessment.assessment_id!r}'s "
                f"own PayoffAssessment {payoff_assessment.payoff_assessment_id!r} references a different "
                f"scenario_set_id {payoff_assessment.scenario_set_id!r} -- these two required references must "
                "describe the same scenario set"
            )

        if thesis.research_synthesis_id is not None:
            research_synthesis = self._research_syntheses.get(thesis.research_synthesis_id)
            if research_synthesis is None:
                raise ValueError(
                    f"ThesisVersion {thesis.thesis_version_id!r} references research_synthesis_id "
                    f"{thesis.research_synthesis_id!r}, which does not exist"
                )
            self._require_matching_entity(thesis, research_synthesis, label="ResearchSynthesis")
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=thesis.as_of_time, dependent_recorded_at=thesis.recorded_at,
                dependency_publicly_available_at=research_synthesis.as_of_time,
                dependency_recorded_at=research_synthesis.recorded_at,
                dependent_label=f"ThesisVersion {thesis.thesis_version_id!r}",
                dependency_label=f"its referenced ResearchSynthesis {research_synthesis.synthesis_id!r}",
            )
            if research_synthesis.causal_analysis_id != scenario_set.causal_analysis_id:
                raise ValueError(
                    f"ThesisVersion {thesis.thesis_version_id!r}'s referenced ResearchSynthesis "
                    f"{research_synthesis.synthesis_id!r} has causal_analysis_id "
                    f"{research_synthesis.causal_analysis_id!r}, which does not match its referenced ScenarioSet "
                    f"{scenario_set.scenario_set_id!r}'s own causal_analysis_id {scenario_set.causal_analysis_id!r}"
                )

        if thesis.change_candidate_id is not None:
            change_candidate = self._change_candidates.get(thesis.change_candidate_id)
            if change_candidate is None:
                raise ValueError(
                    f"ThesisVersion {thesis.thesis_version_id!r} references change_candidate_id "
                    f"{thesis.change_candidate_id!r}, which does not exist"
                )
            if change_candidate.company_id != thesis.company_id:
                raise ValueError(
                    f"ThesisVersion {thesis.thesis_version_id!r} has company_id {thesis.company_id!r}, which does "
                    f"not match its referenced ChangeCandidate {change_candidate.candidate_id!r}'s company_id "
                    f"{change_candidate.company_id!r}"
                )
            if thesis.security_id is not None and change_candidate.security_id != thesis.security_id:
                raise ValueError(
                    f"ThesisVersion {thesis.thesis_version_id!r} has security_id {thesis.security_id!r}, which "
                    f"does not match its referenced ChangeCandidate {change_candidate.candidate_id!r}'s security_id "
                    f"{change_candidate.security_id!r}"
                )
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=thesis.as_of_time, dependent_recorded_at=thesis.recorded_at,
                dependency_publicly_available_at=change_candidate.publicly_available_at,
                dependency_recorded_at=change_candidate.detected_at,
                dependent_label=f"ThesisVersion {thesis.thesis_version_id!r}",
                dependency_label=f"its referenced ChangeCandidate {change_candidate.candidate_id!r}",
            )

        if thesis.previous_thesis_version_id is not None:
            previous = self._by_id.get(thesis.previous_thesis_version_id)
            if previous is None:
                raise ValueError(
                    f"ThesisVersion {thesis.thesis_version_id!r} references previous_thesis_version_id "
                    f"{thesis.previous_thesis_version_id!r}, which does not exist"
                )
            if previous.thesis_id != thesis.thesis_id:
                raise ValueError(
                    f"ThesisVersion {thesis.thesis_version_id!r} has thesis_id {thesis.thesis_id!r}, which does not "
                    f"match its referenced previous ThesisVersion {previous.thesis_version_id!r}'s thesis_id "
                    f"{previous.thesis_id!r}"
                )
            self._require_matching_entity(thesis, previous, label="previous ThesisVersion")
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=thesis.as_of_time, dependent_recorded_at=thesis.recorded_at,
                dependency_publicly_available_at=previous.as_of_time, dependency_recorded_at=previous.recorded_at,
                dependent_label=f"ThesisVersion {thesis.thesis_version_id!r}",
                dependency_label=f"its referenced previous ThesisVersion {previous.thesis_version_id!r}",
            )

        self._by_id[thesis.thesis_version_id] = thesis

    @staticmethod
    def _require_matching_entity(thesis: ThesisVersion, referenced, *, label: str) -> None:
        referenced_company_id = getattr(referenced, "company_id", None)
        if referenced_company_id is not None and referenced_company_id != thesis.company_id:
            raise ValueError(
                f"ThesisVersion {thesis.thesis_version_id!r} has company_id {thesis.company_id!r}, which does not "
                f"match its referenced {label}'s company_id {referenced_company_id!r}"
            )
        referenced_security_id = getattr(referenced, "security_id", None)
        if referenced_security_id is not None and thesis.security_id is not None and referenced_security_id != thesis.security_id:
            raise ValueError(
                f"ThesisVersion {thesis.thesis_version_id!r} has security_id {thesis.security_id!r}, which does "
                f"not match its referenced {label}'s security_id {referenced_security_id!r}"
            )

    def get(self, thesis_version_id: str) -> Optional[ThesisVersion]:
        return self._by_id.get(thesis_version_id)

    def for_company(self, company_id: str) -> tuple[ThesisVersion, ...]:
        return tuple(t for t in self._by_id.values() if t.company_id == company_id)

    def for_thesis(self, thesis_id: str) -> tuple[ThesisVersion, ...]:
        """All versions sharing `thesis_id`, ordered by `as_of_time` for
        caller convenience -- this is a sort, not a "current version"
        or "head" concept: every matching version is returned, and
        nothing here decides which one is authoritative."""
        matches = [t for t in self._by_id.values() if t.thesis_id == thesis_id]
        return tuple(sorted(matches, key=lambda t: t.as_of_time))

    def all(self) -> tuple[ThesisVersion, ...]:
        return tuple(sorted(self._by_id.values(), key=lambda t: (t.company_id, t.as_of_time, t.thesis_version_id)))
