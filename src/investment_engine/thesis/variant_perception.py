"""`ThesisVariantPerceptionAssessment`, per
docs/THESIS_VARIANT_PERCEPTION_WIRING_DESIGN.md.

Realizes the design's "ThesisComparison = structured comparison between
thesis and alternatives/expectations" role WITHOUT repurposing
`decision.thesis_comparison.ThesisVersionComparison` (a different,
already-shipped object: a version-over-version diff between two
`ThesisVersion`s sharing a `thesis_id`, with no concept of alternatives
at all). This module is new, small, and purely additive -- it does not
modify `ThesisVersion`, `ExpectationsMap`, `AlternativeHypothesis`, or
`ThesisVersionComparison`.

Two independent axes are kept structurally separate, per the design's
§5/§9:

    Axis A -- the CAUSAL relationship between the human's thesis and one
              specific `AlternativeHypothesis`'s mechanism. This is the
              only thing this module lets a caller assert
              (`ThesisAlternativeRelationshipType`): ALIGNED,
              PARTIAL_OVERLAP, CONFLICTS, CONSIDERED_NOT_RELEVANT. It is
              a JUDGMENT/ASSESSMENT field (docs/data_model.md §1), never
              inferred by this module from text similarity or anything
              else -- a caller (a human, or a future reviewed
              orchestration step) asserts it explicitly, and this module
              only validates structure, never content.

    Axis B -- whether that alternative is already reflected in the
              market's price. This module carries NO field for it at
              all: `AlternativeHypothesis.reflected_in_price` already
              exists, is already `Optional[bool]` (honestly `None` when
              unassessed), and is the real, upstream, single source of
              truth. A reader answers "is this a live variant
              perception, or already priced in" by following
              `alternative_hypothesis_id` to the real object and reading
              its current `reflected_in_price` -- this module never
              copies, recomputes, or overwrites that value, so it can
              never go stale relative to the real object, and it can
              never be asserted twice in two different places.

This is what lets `ALIGNED + reflected_in_price=False` ("a live variant
perception") and `ALIGNED + reflected_in_price=True` ("the thesis may be
causally sound, but variant perception may be weak -- already priced in")
both be represented without contradiction: the two axes are never merged
into one field, and this module stores only Axis A.

Never auto-selects a "best"/"preferred" alternative (no such field
exists anywhere on this object); never creates a `ThesisVersion` (this
module only ever REFERENCES an already-existing one, and `add()` fails
loudly if it does not already exist); never turns disagreement-with-
consensus into a correctness claim (no scoring/ranking field of any
kind here, matching the disallowed-conclusion discipline already
established in `research.alternative_hypothesis_analyst`).

Audit invariant (design §6/§8, "no silent cherry-picking"): whenever an
`expectations_map_id` is cited, the UNION of every classified
`alternative_hypothesis_id` (in `alternative_relationships`) and every
`unaddressed_alternative_hypothesis_id` must equal EXACTLY that map's
own `alternative_hypothesis_ids` -- no alternative the map made
available may be silently omitted, and no alternative outside the
cited map may be referenced instead. Without a cited map, there is no
defined universe of "available" alternatives, so
`unaddressed_alternative_hypothesis_ids` must be empty in that case
(there is nothing to be "unaddressed" relative to).
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, require_timezone_aware
from investment_engine.research.adversarial import context_association_mismatch_reason
from investment_engine.research.alternative_hypothesis import AlternativeHypothesisRepository
from investment_engine.research.expectations_map import ExpectationsMapRepository
from investment_engine.thesis.thesis_version import ThesisVersionRepository

__all__ = [
    "ThesisAlternativeRelationshipType",
    "ThesisAlternativeRelationship",
    "ThesisVariantPerceptionAssessment",
    "ThesisVariantPerceptionAssessmentRepository",
    "InMemoryThesisVariantPerceptionAssessmentRepository",
]


class ThesisAlternativeRelationshipType(Enum):
    """Axis A only -- see module docstring. A closed, directionless
    vocabulary: none of these four values says anything about whether
    the alternative is bullish/bearish, likely/unlikely, or already
    priced in -- only how the thesis's own causal reasoning relates to
    the alternative's mechanism."""

    ALIGNED = "ALIGNED"
    PARTIAL_OVERLAP = "PARTIAL_OVERLAP"
    CONFLICTS = "CONFLICTS"
    CONSIDERED_NOT_RELEVANT = "CONSIDERED_NOT_RELEVANT"


def _require_non_blank(name: str, value: str) -> None:
    if not value or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


def _require_non_blank_optional(name: str, value: Optional[str]) -> None:
    if value is not None and not value.strip():
        raise ValueError(f"{name} must be a non-empty string when present")


@dataclass(frozen=True)
class ThesisAlternativeRelationship:
    """One (thesis, alternative) classification. `rationale` is required
    non-empty -- "show your work," the same discipline
    `ThesisVersion.thesis_horizon_rationale`/`ScenarioBranch.key_assumptions`
    already established: an asserted relationship must always be
    explained, never a bare label."""

    alternative_hypothesis_id: str
    relationship: ThesisAlternativeRelationshipType
    rationale: str

    def __post_init__(self) -> None:
        _require_non_blank("alternative_hypothesis_id", self.alternative_hypothesis_id)
        if not isinstance(self.relationship, ThesisAlternativeRelationshipType):
            raise ValueError(f"relationship must be a ThesisAlternativeRelationshipType member, got {self.relationship!r}")
        _require_non_blank("rationale", self.rationale)


@dataclass(frozen=True)
class ThesisVariantPerceptionAssessment:
    """One assessment of how a single, already-authored `ThesisVersion`
    relates to the alternative causal models and (optionally) the
    inferred market expectations available at the time of assessment.
    Always fully populated whether or not any alternative was addressed
    or any `ExpectationsMap` existed -- a company with zero alternatives
    and no map yet is a legitimate, auditable, empty assessment, not an
    error.

    `expectations_map_id` is `Optional`: this assessment can legitimately
    exist purely as a causal-relationship record against known
    alternatives, with no market-expectations context at all (the design
    doc's "expectations remain underidentified"/absent case).
    """

    assessment_id: str
    run_id: str
    methodology_version: str

    company_id: str
    security_id: Optional[str]

    thesis_version_id: str
    expectations_map_id: Optional[str]

    alternative_relationships: tuple[ThesisAlternativeRelationship, ...]
    unaddressed_alternative_hypothesis_ids: tuple[str, ...]

    as_of_time: dt.datetime
    detected_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        object.__setattr__(self, "alternative_relationships", tuple(self.alternative_relationships))
        object.__setattr__(self, "unaddressed_alternative_hypothesis_ids", tuple(self.unaddressed_alternative_hypothesis_ids))
        _validate_variant_perception_invariants(self)


def _validate_variant_perception_invariants(assessment: ThesisVariantPerceptionAssessment) -> None:
    """Every LOCAL (construction-time-checkable) invariant, re-derived
    fresh from `assessment`'s own current field values. Shared by
    `__post_init__` and the repository's `add()` so a tampered instance
    is still caught at storage time, matching every other Phase 1-9
    record's own precedent. Does NOT check anything requiring the real
    referenced objects (existence, cross-consistency, point-in-time
    ordering, or the map-cherry-picking audit invariant) -- that is
    `InMemoryThesisVariantPerceptionAssessmentRepository.add()`'s job
    alone."""
    require_timezone_aware("as_of_time", assessment.as_of_time)
    require_timezone_aware("detected_at", assessment.detected_at)
    require_timezone_aware("ingested_at", assessment.ingested_at)
    require_timezone_aware("recorded_at", assessment.recorded_at)

    _require_non_blank("assessment_id", assessment.assessment_id)
    _require_non_blank("company_id", assessment.company_id)
    _require_non_blank("thesis_version_id", assessment.thesis_version_id)
    _require_non_blank_optional("expectations_map_id", assessment.expectations_map_id)

    for relationship in assessment.alternative_relationships:
        if not isinstance(relationship, ThesisAlternativeRelationship):
            raise ValueError(
                f"every entry in alternative_relationships must be a ThesisAlternativeRelationship, got "
                f"{type(relationship).__name__}"
            )

    classified_ids = [r.alternative_hypothesis_id for r in assessment.alternative_relationships]
    if len(classified_ids) != len(set(classified_ids)):
        raise ValueError(
            f"alternative_relationships references the same alternative_hypothesis_id more than once: "
            f"{sorted({i for i in classified_ids if classified_ids.count(i) > 1})} -- no duplicate classifications"
        )

    unaddressed_ids = list(assessment.unaddressed_alternative_hypothesis_ids)
    if any(not i or not i.strip() for i in unaddressed_ids):
        raise ValueError("unaddressed_alternative_hypothesis_ids must contain only non-empty strings")
    if len(unaddressed_ids) != len(set(unaddressed_ids)):
        raise ValueError(
            f"unaddressed_alternative_hypothesis_ids contains duplicates: "
            f"{sorted({i for i in unaddressed_ids if unaddressed_ids.count(i) > 1})}"
        )

    overlap = set(classified_ids) & set(unaddressed_ids)
    if overlap:
        raise ValueError(
            f"alternative_hypothesis_id(s) {sorted(overlap)} appear in both alternative_relationships and "
            "unaddressed_alternative_hypothesis_ids -- an alternative cannot be both classified and unaddressed"
        )

    if assessment.expectations_map_id is None and unaddressed_ids:
        raise ValueError(
            "unaddressed_alternative_hypothesis_ids must be empty when expectations_map_id is None -- there is "
            "no cited ExpectationsMap defining a universe of available alternatives to be 'unaddressed' "
            "relative to"
        )


class ThesisVariantPerceptionAssessmentRepository(ABC):
    @abstractmethod
    def add(self, assessment: ThesisVariantPerceptionAssessment) -> None: ...

    @abstractmethod
    def get(self, assessment_id: str) -> Optional[ThesisVariantPerceptionAssessment]: ...

    @abstractmethod
    def for_thesis_version(self, thesis_version_id: str) -> tuple[ThesisVariantPerceptionAssessment, ...]: ...


class InMemoryThesisVariantPerceptionAssessmentRepository(ThesisVariantPerceptionAssessmentRepository):
    """Validates every reference against the real objects it names, and
    every temporal reference against the real PIT rule -- exactly the
    same enforcement boundary every other Phase 5-9 repository in this
    codebase already establishes. This is also the sole enforcement
    point for the map-cherry-picking audit invariant (module docstring):
    no caller-side discipline is trusted for it."""

    def __init__(
        self,
        thesis_versions: ThesisVersionRepository,
        alternative_hypotheses: AlternativeHypothesisRepository,
        expectations_maps: Optional[ExpectationsMapRepository] = None,
    ) -> None:
        self._thesis_versions = thesis_versions
        self._alternative_hypotheses = alternative_hypotheses
        self._expectations_maps = expectations_maps
        self._by_id: dict[str, ThesisVariantPerceptionAssessment] = {}

    def add(self, assessment: ThesisVariantPerceptionAssessment) -> None:
        if assessment.assessment_id in self._by_id:
            raise ValueError(f"assessment_id {assessment.assessment_id!r} already exists; assessments are permanent")
        _validate_variant_perception_invariants(assessment)

        thesis = self._thesis_versions.get(assessment.thesis_version_id)
        if thesis is None:
            raise ValueError(
                f"ThesisVariantPerceptionAssessment {assessment.assessment_id!r} references thesis_version_id "
                f"{assessment.thesis_version_id!r}, which does not exist"
            )
        mismatch = context_association_mismatch_reason(
            context_company_id=thesis.company_id, context_security_id=thesis.security_id,
            target_company_id=assessment.company_id, target_security_id=assessment.security_id,
            context_label=f"ThesisVersion {thesis.thesis_version_id!r}",
        )
        if mismatch is not None:
            raise ValueError(f"ThesisVariantPerceptionAssessment {assessment.assessment_id!r}: {mismatch}")
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=assessment.as_of_time, dependent_recorded_at=assessment.recorded_at,
            dependency_publicly_available_at=thesis.as_of_time, dependency_recorded_at=thesis.recorded_at,
            dependent_label=f"ThesisVariantPerceptionAssessment {assessment.assessment_id!r}",
            dependency_label=f"its referenced ThesisVersion {thesis.thesis_version_id!r}",
        )

        expectations_map = None
        if assessment.expectations_map_id is not None:
            if self._expectations_maps is None:
                raise ValueError(
                    f"ThesisVariantPerceptionAssessment {assessment.assessment_id!r} references an "
                    "expectations_map_id but no ExpectationsMapRepository was supplied to validate it against"
                )
            expectations_map = self._expectations_maps.get(assessment.expectations_map_id)
            if expectations_map is None:
                raise ValueError(
                    f"ThesisVariantPerceptionAssessment {assessment.assessment_id!r} references "
                    f"expectations_map_id {assessment.expectations_map_id!r}, which does not exist"
                )
            mismatch = context_association_mismatch_reason(
                context_company_id=expectations_map.company_id, context_security_id=expectations_map.security_id,
                target_company_id=assessment.company_id, target_security_id=assessment.security_id,
                context_label=f"ExpectationsMap {expectations_map.map_id!r}",
            )
            if mismatch is not None:
                raise ValueError(f"ThesisVariantPerceptionAssessment {assessment.assessment_id!r}: {mismatch}")
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=assessment.as_of_time, dependent_recorded_at=assessment.recorded_at,
                dependency_publicly_available_at=expectations_map.as_of_time, dependency_recorded_at=expectations_map.recorded_at,
                dependent_label=f"ThesisVariantPerceptionAssessment {assessment.assessment_id!r}",
                dependency_label=f"its referenced ExpectationsMap {expectations_map.map_id!r}",
            )

        classified_ids = {r.alternative_hypothesis_id for r in assessment.alternative_relationships}
        unaddressed_ids = set(assessment.unaddressed_alternative_hypothesis_ids)
        all_referenced_ids = classified_ids | unaddressed_ids

        for hypothesis_id in all_referenced_ids:
            hypothesis = self._alternative_hypotheses.get(hypothesis_id)
            if hypothesis is None:
                raise ValueError(
                    f"ThesisVariantPerceptionAssessment {assessment.assessment_id!r} references "
                    f"alternative_hypothesis_id {hypothesis_id!r}, which does not exist"
                )
            mismatch = context_association_mismatch_reason(
                context_company_id=hypothesis.company_id, context_security_id=hypothesis.security_id,
                target_company_id=assessment.company_id, target_security_id=assessment.security_id,
                context_label=f"AlternativeHypothesis {hypothesis.hypothesis_id!r}",
            )
            if mismatch is not None:
                raise ValueError(f"ThesisVariantPerceptionAssessment {assessment.assessment_id!r}: {mismatch}")
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=assessment.as_of_time, dependent_recorded_at=assessment.recorded_at,
                dependency_publicly_available_at=hypothesis.as_of_time, dependency_recorded_at=hypothesis.recorded_at,
                dependent_label=f"ThesisVariantPerceptionAssessment {assessment.assessment_id!r}",
                dependency_label=f"its referenced AlternativeHypothesis {hypothesis.hypothesis_id!r}",
            )

        if expectations_map is not None:
            map_ids = set(expectations_map.alternative_hypothesis_ids)
            if all_referenced_ids != map_ids:
                missing = sorted(map_ids - all_referenced_ids)
                extra = sorted(all_referenced_ids - map_ids)
                raise ValueError(
                    f"ThesisVariantPerceptionAssessment {assessment.assessment_id!r} does not exactly account "
                    f"for its cited ExpectationsMap {expectations_map.map_id!r}'s own alternative_hypothesis_ids "
                    f"-- every alternative the map made available must be either classified in "
                    "alternative_relationships or explicitly listed in unaddressed_alternative_hypothesis_ids "
                    f"(no silent cherry-picking): missing={missing}, unexpected_extra={extra}"
                )

        self._by_id[assessment.assessment_id] = assessment

    def get(self, assessment_id: str) -> Optional[ThesisVariantPerceptionAssessment]:
        return self._by_id.get(assessment_id)

    def for_thesis_version(self, thesis_version_id: str) -> tuple[ThesisVariantPerceptionAssessment, ...]:
        return tuple(a for a in self._by_id.values() if a.thesis_version_id == thesis_version_id)
