"""`ExpectedEventResolution`, per docs/ENGINE_SPEC.md §38 and the
"Build the ExpectedEvent resolution mechanism" task -- the missing
upstream capability `thesis_watch/evaluation.py`'s own module docstring
already deferred to a "monitor" ("The deterministic MONITOR that would
watch real evidence over time and transition a stored event's
`resolution_status`... is Thesis Watch (§46) territory" -- a slight
misnomer since Thesis Watch itself only ever CONSUMES an already-resolved
`ExpectedEvent`, per §46.1's own approved rule, and never resolves one;
this module is that actual monitor).

**Separate object, not a mutated `ExpectedEvent`.** `ExpectedEvent` is
immutable and append-only (calendar.py's own docstring: "a later,
better-informed record about the same milestone is a new, independent
`ExpectedEvent`, matching every other append-only record"). Mutating
`resolution_status` in place would violate that. This module instead
adds `ExpectedEventResolution`: a permanent, append-only ASSESSMENT
record that REFERENCES an `ExpectedEvent` by id and never touches it.

**Deterministic vs. judgment-based -- stated honestly, not invented.**
`ExpectedEvent.expected_event` is unstructured free text (confirmed by
direct schema reading, calendar.py); there is no typed target/threshold
field anywhere on it. This means NO resolution in the current schema can
be a pure, content-free function of typed fields the way Thesis Watch's
own §46.1 gate is -- every resolution is necessarily a caller-asserted
judgment (a human, or a reviewed upstream process, reading real evidence
against the event's own free text and asserting an outcome), mirroring
`ThesisAlternativeRelationship.relationship`'s own identical precedent
(a JUDGMENT-category field this codebase validates structurally but
never infers). No fake "deterministic" enum value is introduced here to
claim otherwise. What IS structurally enforced, deterministically:

  - a non-UNKNOWN `result` requires at least one real, cited piece of
    structured evidence (`evidence_claim_ids` and/or
    `resolving_change_candidate_id`) -- the deadline alone, with zero
    cited evidence, can never produce `FAILED_TO_OCCUR`/`OCCURRED`/
    `DELAYED`, because there is no code path anywhere in this module
    that inspects `expected_date`/`expected_window_end` at all. Passage
    of a deadline is not evidence; it is the absence of a stated reason
    to conclude anything;
  - every cited evidence reference (`ResearchClaim`/`ChangeCandidate`)
    must actually exist, match company/security, and be PIT-valid as of
    this resolution's own `as_of_time` -- future evidence cannot
    resolve a historical assessment.

**Result reuses `EventResolutionStatus` verbatim** (§38's own closed,
exhaustive four-value vocabulary) -- "insufficient evidence" and "not
yet resolved" are both honestly `UNKNOWN`; no fifth state is invented,
per the task's own "use existing terminology" instruction and this
codebase's "closed vocabulary stays closed absent a Method Change RFC"
discipline (mirroring `ThesisWatchOutcome`'s own identical "exactly
three, no V1 expansion" rule).

**Supersession, not silent overwrite.** Multiple `ExpectedEventResolution`s
may legitimately exist for the same `expected_event_id` -- a resolution
is not a deterministic pure function of its inputs the way Thesis
Watch's own gate is (there is no single "correct" output to enforce
idempotently), so genuinely new evidence, a later reaffirmation, or an
explicit correction of an earlier resolution are all legitimate,
independent, permanent records, never edits. `supersedes_resolution_id`
(Optional) lets a caller explicitly mark "this corrects that earlier
one" for audit clarity; `for_event()` returns the full history in
`as_of_time` order so a reader can always see what was known when,
including two contradictory resolutions sitting side by side when
evidence genuinely conflicts -- this module never arbitrates between
them or silently prefers one.

**Idempotency (identical inputs).** `add()` rejects an exact duplicate
of `(expected_event_id, sorted evidence_claim_ids,
resolving_change_candidate_id, result)` -- asserting the identical
determination from the identical evidence a second time is a no-op, not
a new fact. A different evidence set, a different result, or an
explicit `supersedes_resolution_id` all produce a genuinely new,
independent record.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from investment_engine.change_discovery.change_candidate import ChangeCandidateRepository
from investment_engine.forecasts.calendar import EventResolutionStatus, ExpectationCalendarRepository
from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, require_timezone_aware
from investment_engine.research.adversarial import context_association_mismatch_reason
from investment_engine.research.claims import ResearchClaimRepository

__all__ = [
    "ExpectedEventResolution",
    "ExpectedEventResolutionRepository",
    "InMemoryExpectedEventResolutionRepository",
]


def _require_non_blank(name: str, value: str) -> None:
    if not value or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


def _require_non_blank_optional(name: str, value: Optional[str]) -> None:
    if value is not None and not value.strip():
        raise ValueError(f"{name} must be a non-empty string when present")


@dataclass(frozen=True)
class ExpectedEventResolution:
    """One assessment of whether/how an `ExpectedEvent` resolved, as of
    `as_of_time`. Always fully populated whether the result is terminal
    or `UNKNOWN` -- "insufficient evidence to conclude anything yet" is
    a legitimate, auditable, permanent record, not a draft state."""

    resolution_id: str
    expected_event_id: str
    supersedes_resolution_id: Optional[str]

    run_id: str
    methodology_version: str

    company_id: str
    security_id: Optional[str]

    result: EventResolutionStatus
    evidence_claim_ids: tuple[str, ...]
    resolving_change_candidate_id: Optional[str]
    rationale: str

    as_of_time: dt.datetime
    detected_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        object.__setattr__(self, "evidence_claim_ids", tuple(self.evidence_claim_ids))
        _validate_expected_event_resolution_invariants(self)


def _validate_expected_event_resolution_invariants(resolution: ExpectedEventResolution) -> None:
    """Every LOCAL (construction-time-checkable) invariant, re-derived
    fresh from `resolution`'s own current field values. Shared by
    `__post_init__` and the repository's `add()` so a tampered instance
    is still caught at storage time. Does NOT check anything requiring
    the real referenced `ExpectedEvent`/evidence/predecessor (existence,
    cross-consistency, point-in-time ordering, or the composite-key
    idempotency rule) -- that is
    `InMemoryExpectedEventResolutionRepository.add()`'s job alone."""
    require_timezone_aware("as_of_time", resolution.as_of_time)
    require_timezone_aware("detected_at", resolution.detected_at)
    require_timezone_aware("ingested_at", resolution.ingested_at)
    require_timezone_aware("recorded_at", resolution.recorded_at)

    _require_non_blank("resolution_id", resolution.resolution_id)
    _require_non_blank("expected_event_id", resolution.expected_event_id)
    _require_non_blank_optional("supersedes_resolution_id", resolution.supersedes_resolution_id)
    _require_non_blank("company_id", resolution.company_id)
    _require_non_blank_optional("resolving_change_candidate_id", resolution.resolving_change_candidate_id)
    _require_non_blank("rationale", resolution.rationale)

    if not isinstance(resolution.result, EventResolutionStatus):
        raise ValueError(f"result must be an EventResolutionStatus member, got {resolution.result!r}")
    if any(not c or not c.strip() for c in resolution.evidence_claim_ids):
        raise ValueError("evidence_claim_ids must contain only non-empty strings")

    if resolution.result is not EventResolutionStatus.UNKNOWN:
        if not resolution.evidence_claim_ids and resolution.resolving_change_candidate_id is None:
            raise ValueError(
                f"result {resolution.result.value} requires at least one cited evidence_claim_id or a "
                "resolving_change_candidate_id -- the passage of a deadline alone, with no cited evidence, can "
                "never justify a non-UNKNOWN result"
            )


class ExpectedEventResolutionRepository(ABC):
    @abstractmethod
    def add(self, resolution: ExpectedEventResolution) -> None: ...

    @abstractmethod
    def get(self, resolution_id: str) -> Optional[ExpectedEventResolution]: ...

    @abstractmethod
    def for_event(self, expected_event_id: str) -> tuple[ExpectedEventResolution, ...]:
        """Full resolution history for one `ExpectedEvent`, ordered by
        `as_of_time` -- may legitimately contain more than one entry
        (reaffirmation, correction via `supersedes_resolution_id`, or
        genuinely contradictory evidence); this accessor never picks a
        single "current" one for the caller."""


class InMemoryExpectedEventResolutionRepository(ExpectedEventResolutionRepository):
    """Validates every reference against the real objects it names, and
    every temporal reference against the real PIT rule -- the actual
    enforcement boundary for this module."""

    def __init__(
        self,
        expected_events: ExpectationCalendarRepository,
        claims: ResearchClaimRepository,
        change_candidates: Optional[ChangeCandidateRepository] = None,
    ) -> None:
        self._expected_events = expected_events
        self._claims = claims
        self._change_candidates = change_candidates
        self._by_id: dict[str, ExpectedEventResolution] = {}
        self._by_event: dict[str, list[ExpectedEventResolution]] = {}
        self._by_natural_key: dict[tuple, ExpectedEventResolution] = {}

    def add(self, resolution: ExpectedEventResolution) -> None:
        if resolution.resolution_id in self._by_id:
            raise ValueError(f"resolution_id {resolution.resolution_id!r} already exists; resolutions are permanent")

        _validate_expected_event_resolution_invariants(resolution)

        natural_key = (
            resolution.expected_event_id, tuple(sorted(resolution.evidence_claim_ids)),
            resolution.resolving_change_candidate_id, resolution.result,
        )
        if natural_key in self._by_natural_key:
            raise ValueError(
                f"an identical resolution (expected_event_id={resolution.expected_event_id!r}, "
                f"evidence_claim_ids={sorted(resolution.evidence_claim_ids)}, "
                f"resolving_change_candidate_id={resolution.resolving_change_candidate_id!r}, "
                f"result={resolution.result.value}) already exists -- asserting the identical determination from "
                "the identical evidence a second time is a no-op, not a new fact"
            )

        event = self._expected_events.get(resolution.expected_event_id)
        if event is None:
            raise ValueError(
                f"ExpectedEventResolution {resolution.resolution_id!r} references expected_event_id "
                f"{resolution.expected_event_id!r}, which does not exist"
            )
        mismatch = context_association_mismatch_reason(
            context_company_id=event.company_id, context_security_id=event.security_id,
            target_company_id=resolution.company_id, target_security_id=resolution.security_id,
            context_label=f"ExpectedEvent {event.expected_event_id!r}",
        )
        if mismatch is not None:
            raise ValueError(f"ExpectedEventResolution {resolution.resolution_id!r}: {mismatch}")
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=resolution.as_of_time, dependent_recorded_at=resolution.recorded_at,
            dependency_publicly_available_at=event.as_of_time, dependency_recorded_at=event.recorded_at,
            dependent_label=f"ExpectedEventResolution {resolution.resolution_id!r}",
            dependency_label=f"its referenced ExpectedEvent {event.expected_event_id!r}",
        )

        if resolution.supersedes_resolution_id is not None:
            predecessor = self._by_id.get(resolution.supersedes_resolution_id)
            if predecessor is None:
                raise ValueError(
                    f"ExpectedEventResolution {resolution.resolution_id!r} references supersedes_resolution_id "
                    f"{resolution.supersedes_resolution_id!r}, which does not exist"
                )
            if predecessor.expected_event_id != resolution.expected_event_id:
                raise ValueError(
                    f"ExpectedEventResolution {resolution.resolution_id!r} references supersedes_resolution_id "
                    f"{predecessor.resolution_id!r}, which is about a different expected_event_id "
                    f"({predecessor.expected_event_id!r} != {resolution.expected_event_id!r})"
                )
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=resolution.as_of_time, dependent_recorded_at=resolution.recorded_at,
                dependency_publicly_available_at=predecessor.as_of_time, dependency_recorded_at=predecessor.recorded_at,
                dependent_label=f"ExpectedEventResolution {resolution.resolution_id!r}",
                dependency_label=f"its referenced predecessor ExpectedEventResolution {predecessor.resolution_id!r}",
            )

        for claim_id in resolution.evidence_claim_ids:
            claim = self._claims.get(claim_id)
            if claim is None:
                raise ValueError(
                    f"ExpectedEventResolution {resolution.resolution_id!r} references evidence_claim_id "
                    f"{claim_id!r}, which does not exist"
                )
            mismatch = context_association_mismatch_reason(
                context_company_id=claim.company_id, context_security_id=claim.security_id,
                target_company_id=resolution.company_id, target_security_id=resolution.security_id,
                context_label=f"ResearchClaim {claim.claim_id!r}",
            )
            if mismatch is not None:
                raise ValueError(f"ExpectedEventResolution {resolution.resolution_id!r}: {mismatch}")
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=resolution.as_of_time, dependent_recorded_at=resolution.recorded_at,
                dependency_publicly_available_at=claim.publicly_available_at, dependency_recorded_at=claim.recorded_at,
                dependent_label=f"ExpectedEventResolution {resolution.resolution_id!r}",
                dependency_label=f"its cited claim {claim_id!r}",
            )

        if resolution.resolving_change_candidate_id is not None:
            if self._change_candidates is None:
                raise ValueError(
                    f"ExpectedEventResolution {resolution.resolution_id!r} references a "
                    "resolving_change_candidate_id but no ChangeCandidateRepository was supplied to validate it against"
                )
            candidate = self._change_candidates.get(resolution.resolving_change_candidate_id)
            if candidate is None:
                raise ValueError(
                    f"ExpectedEventResolution {resolution.resolution_id!r} references resolving_change_candidate_id "
                    f"{resolution.resolving_change_candidate_id!r}, which does not exist"
                )
            mismatch = context_association_mismatch_reason(
                context_company_id=candidate.company_id, context_security_id=candidate.security_id,
                target_company_id=resolution.company_id, target_security_id=resolution.security_id,
                context_label=f"ChangeCandidate {candidate.candidate_id!r}",
            )
            if mismatch is not None:
                raise ValueError(f"ExpectedEventResolution {resolution.resolution_id!r}: {mismatch}")
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=resolution.as_of_time, dependent_recorded_at=resolution.recorded_at,
                dependency_publicly_available_at=candidate.publicly_available_at, dependency_recorded_at=candidate.detected_at,
                dependent_label=f"ExpectedEventResolution {resolution.resolution_id!r}",
                dependency_label=f"its cited ChangeCandidate {candidate.candidate_id!r}",
            )

        self._by_id[resolution.resolution_id] = resolution
        self._by_event.setdefault(resolution.expected_event_id, []).append(resolution)
        self._by_natural_key[natural_key] = resolution

    def get(self, resolution_id: str) -> Optional[ExpectedEventResolution]:
        return self._by_id.get(resolution_id)

    def for_event(self, expected_event_id: str) -> tuple[ExpectedEventResolution, ...]:
        matches = self._by_event.get(expected_event_id, [])
        return tuple(sorted(matches, key=lambda r: (r.as_of_time, r.resolution_id)))
