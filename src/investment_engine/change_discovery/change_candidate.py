"""ChangeCandidate, per docs/ENGINE_SPEC.md §20.

Reuses Phase 1's MetricObservation directly for current_state/prior_state/
historical_baselines rather than duplicating fields — a candidate's
evidence anchors (source_id, source_chunk_id, source_content_hash) are
therefore always the exact same ones Phase 1 already validated, keeping
the "derived result -> observations -> exact source evidence" chain intact
without inventing a parallel representation.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from investment_engine.change_discovery.enums import (
    CandidateStatus,
    ChangeFamily,
    ComparabilityStatus,
    Direction,
    EvidenceQuality,
    MaterialityStatus,
    NoveltyStatus,
    PersistenceHypothesis,
    RepricingStatus,
)
from investment_engine.point_in_time.data_health import DataHealthStatus
from investment_engine.point_in_time.metrics import MetricObservation
from investment_engine.point_in_time.temporal import require_timezone_aware


@dataclass(frozen=True)
class ExcludedPriorPeriod:
    """One prior period the engine considered as a baseline candidate but
    could NOT use — named explicitly, with exactly which observations were
    involved and why, so that a candidate which had to stop its baseline
    scan early can never present its result as an ordinary, unqualified
    comparison (independent review, round 3): "do not silently substitute
    an older baseline." `reason` is one of "CONFLICTING_EVIDENCE" (the
    period's own independent claims disagree), "DEFINITION_MISMATCH" (the
    period uses a different, registered metric definition than the current
    period), "DEFINITION_UNKNOWN" (the current period's or this period's
    metric definition is not registered at all, so compatibility cannot be
    determined either way), or "INCONSISTENT_DEFINITION_WITHIN_PERIOD" (the
    period's own corroborating claims do not even agree on which metric
    definition applies to them). Audit M3 adds the same three outcomes for
    an observation's own typed comparison semantics (unit / comparison
    basis, `comparison_semantics.py`): "COMPARISON_SEMANTICS_MISMATCH"
    (both periods state their semantics, and they differ),
    "COMPARISON_SEMANTICS_UNKNOWN" (one period states them and the other
    does not, or a comparison basis is unstated -- compatibility was never
    established), and "INCONSISTENT_COMPARISON_SEMANTICS_WITHIN_PERIOD".
    Annual-period RFC stage 1 adds the period-identity outcomes for governed
    (SEC XBRL duration) observations: "PERIOD_IDENTITY_MISSING" (no verified
    identity on one or both sides), "MIXED_PERIOD_IDENTITY_GOVERNANCE",
    "INCONSISTENT_PERIOD_IDENTITY_WITHIN_PERIOD",
    "GOVERNED_OBSERVATION_LOOKUP_SEMANTICS", "TTM_COMPARISON_NOT_APPROVED",
    "PERIOD_KIND_MISMATCH", "UNIT_MISMATCH" and
    "ANNUAL_LENGTH_CLASS_NOT_COMPARABLE"."""

    effective_at: dt.datetime
    observation_ids: tuple[str, ...]
    reason: str

    def __post_init__(self) -> None:
        require_timezone_aware("effective_at", self.effective_at)
        if not self.observation_ids:
            raise ValueError("an ExcludedPriorPeriod must name at least one observation_id")
        if not self.reason:
            raise ValueError("an ExcludedPriorPeriod must carry a non-empty reason")


@dataclass(frozen=True)
class ChangeCandidate:
    """The complete record of one deterministic Change Discovery
    evaluation — PROMOTED, REJECTED, or PENDING (assessment blocked or
    inconclusive; see CandidateStatus). A REJECTED candidate is preserved
    exactly like a PROMOTED one (negative evidence is not discarded, per
    docs/ENGINE_SPEC.md's Mission and Principle 1: "The engine must be
    designed to discover when it is wrong"); a PENDING candidate is
    likewise preserved, but is not a rejection and is never written to
    rejection memory."""

    candidate_id: str
    run_id: str
    methodology_version: str

    company_id: str
    security_id: str
    metric_id: str
    change_family: ChangeFamily
    change_summary: str

    detected_at: dt.datetime
    event_time: dt.datetime
    publicly_available_at: dt.datetime
    # The RESEARCH_AS_OF cutoff this evaluation itself used — distinct from
    # `detected_at` (which may coincide with it by default, but is
    # conceptually "when detection happened," not "which point-in-time
    # perspective was queried"). Needed so history-dependent computations
    # (novelty; future, rejection-memory reopening) can filter strictly by
    # research perspective rather than by wall-clock run order
    # (independent review, round 3).
    evaluation_as_of: dt.datetime

    current_state: Optional[MetricObservation]
    prior_state: Optional[MetricObservation]
    historical_baselines: tuple[MetricObservation, ...]

    comparability_status: ComparabilityStatus
    magnitude: Optional[float]
    direction: Optional[Direction]
    persistence_hypothesis: PersistenceHypothesis
    novelty: NoveltyStatus

    primary_source_ids: tuple[str, ...]
    secondary_source_ids: tuple[str, ...]
    evidence_quality: EvidenceQuality

    materiality_status: MaterialityStatus
    data_health_status: Optional[DataHealthStatus]

    status: CandidateStatus
    repricing_status: RepricingStatus = RepricingStatus.NOT_YET_ASSESSED
    rejection_reason: Optional[str] = None
    # Any prior period the engine considered but could not use as (part of)
    # the baseline. Empty when the baseline scan never had to skip
    # anything. See ExcludedPriorPeriod.
    excluded_prior_periods: tuple[ExcludedPriorPeriod, ...] = ()

    def __post_init__(self) -> None:
        require_timezone_aware("detected_at", self.detected_at)
        require_timezone_aware("event_time", self.event_time)
        require_timezone_aware("publicly_available_at", self.publicly_available_at)
        require_timezone_aware("evaluation_as_of", self.evaluation_as_of)
        if self.status is CandidateStatus.REJECTED and not self.rejection_reason:
            raise ValueError("a REJECTED candidate must carry a rejection_reason")
        if self.status is not CandidateStatus.REJECTED and self.rejection_reason:
            raise ValueError(
                f"a {self.status.value} candidate must not carry a rejection_reason — only a "
                "REJECTED candidate (an actual negative determination) does"
            )


class ChangeCandidateRepository(ABC):
    @abstractmethod
    def add(self, candidate: ChangeCandidate) -> None: ...

    @abstractmethod
    def get(self, candidate_id: str) -> Optional[ChangeCandidate]:
        """Exact, immutable lookup — mirrors the pattern established for
        document versions and observations in Phase 1."""

    @abstractmethod
    def for_company(self, company_id: str) -> tuple[ChangeCandidate, ...]: ...

    @abstractmethod
    def for_company_as_of(self, company_id: str, as_of: dt.datetime) -> tuple[ChangeCandidate, ...]:
        """Point-in-time-aware: only candidates whose OWN `evaluation_as_of`
        is strictly earlier than `as_of`. Used for novelty/history checks so
        the order evaluations happen to be RUN in (wall-clock) can never
        change the result — only their logical `evaluation_as_of` ordering
        can (independent review, round 3)."""


class InMemoryChangeCandidateRepository(ChangeCandidateRepository):
    def __init__(self) -> None:
        self._by_id: dict[str, ChangeCandidate] = {}

    def add(self, candidate: ChangeCandidate) -> None:
        if candidate.candidate_id in self._by_id:
            raise ValueError(
                f"candidate_id {candidate.candidate_id!r} already exists; candidates are "
                "immutable once recorded"
            )
        self._by_id[candidate.candidate_id] = candidate

    def get(self, candidate_id: str) -> Optional[ChangeCandidate]:
        return self._by_id.get(candidate_id)

    def for_company(self, company_id: str) -> tuple[ChangeCandidate, ...]:
        return tuple(c for c in self._by_id.values() if c.company_id == company_id)

    def for_company_as_of(self, company_id: str, as_of: dt.datetime) -> tuple[ChangeCandidate, ...]:
        return tuple(
            c for c in self._by_id.values() if c.company_id == company_id and c.evaluation_as_of < as_of
        )
