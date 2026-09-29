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
independent, permanent records, never edits. `supersedes_resolution_ids`
(a tuple, possibly empty) lets a caller explicitly mark "this corrects
that/those earlier one(s)" for audit clarity; `for_event()` returns the
full history in `as_of_time` order so a reader can always see what was
known when, including two contradictory resolutions sitting side by
side when evidence genuinely conflicts -- this module never arbitrates
between them or silently prefers one.

**Multi-parent convergence (this field was originally
`supersedes_resolution_id: Optional[str]`, singular).** Branching is
permitted (`R1 -> R2` and `R1 -> R3`, both citing new evidence that
disagrees), which correctly produces `AMBIGUOUS`. Under the original
singular-parent field, once two independent heads existed, NO sequence
of further single-parent supersessions could ever reduce the head count
back to one: superseding one head removes it but adds its own successor
as a replacement head, so the count never drops below two. This was a
genuine, permanent structural gap (surfaced and documented, not silently
patched, in the original ExpectedEvent-resolution-lineage-hardening
task), closed here by making `supersedes_resolution_ids` a tuple: a
single new resolution may cite two or more competing heads at once and
explicitly converge them into one authoritative state (`R4` superseding
`{R2, R3}`). Partial convergence (citing some but not all currently
competing heads) is allowed and correctly leaves the event `AMBIGUOUS`
between the new head and whichever head was not cited -- this module
never infers "the rest must also be resolved" from a partial citation.
An empty tuple means "does not supersede anything" (a fresh, first
determination), exactly the old field's `None`.

**Idempotency (identical inputs).** `add()` rejects an exact duplicate
of `(expected_event_id, sorted evidence_claim_ids,
resolving_change_candidate_id, result, sorted supersedes_resolution_ids)`
-- asserting the identical determination from the identical evidence a
second time is a no-op, not a new fact. A different evidence set, a
different result, or an explicit `supersedes_resolution_ids` all produce
a genuinely new, independent record.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.change_discovery.change_candidate import ChangeCandidateRepository
from investment_engine.forecasts.calendar import EventResolutionStatus, ExpectationCalendarRepository
from investment_engine.point_in_time.temporal import AsOfMode, require_dependent_not_before_dependency, require_timezone_aware
from investment_engine.research.adversarial import context_association_mismatch_reason
from investment_engine.research.claims import ResearchClaimRepository

__all__ = [
    "ExpectedEventResolution",
    "ExpectedEventResolutionRepository",
    "InMemoryExpectedEventResolutionRepository",
    "EffectiveResolutionStatus",
    "EffectiveResolution",
    "effective_resolution",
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
    supersedes_resolution_ids: tuple[str, ...]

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
        object.__setattr__(self, "supersedes_resolution_ids", tuple(self.supersedes_resolution_ids))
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
    if any(not p or not p.strip() for p in resolution.supersedes_resolution_ids):
        raise ValueError("supersedes_resolution_ids must contain only non-empty strings")
    if len(set(resolution.supersedes_resolution_ids)) != len(resolution.supersedes_resolution_ids):
        raise ValueError(
            f"ExpectedEventResolution {resolution.resolution_id!r}: supersedes_resolution_ids contains a duplicate "
            f"parent id ({resolution.supersedes_resolution_ids!r}) -- citing the same predecessor twice is not a "
            "second, independent supersession"
        )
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

    if resolution.resolution_id in resolution.supersedes_resolution_ids:
        raise ValueError(
            f"ExpectedEventResolution {resolution.resolution_id!r} cannot supersede itself "
            f"(resolution_id appears in supersedes_resolution_ids)"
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
        (reaffirmation, correction/convergence via `supersedes_resolution_ids`,
        or genuinely contradictory evidence); this accessor never picks a
        single "current" one for the caller."""

    @abstractmethod
    def all(self) -> tuple[ExpectedEventResolution, ...]:
        """Every stored resolution, across every `ExpectedEvent`, in
        `(as_of_time, resolution_id)` order -- added for the daily
        orchestrator (`orchestration.daily_engine`), which needs to
        derive the full `{resolved_event_id: original_expected_event_id}`
        mapping `attention_queue()`/`research_queue()` require WITHOUT a
        caller-maintained side dict (mirrors `ThesisVersionRepository.
        all()`'s own identical precedent and rationale)."""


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
            resolution.resolving_change_candidate_id, resolution.result, tuple(sorted(resolution.supersedes_resolution_ids)),
        )
        if natural_key in self._by_natural_key:
            raise ValueError(
                f"an identical resolution (expected_event_id={resolution.expected_event_id!r}, "
                f"evidence_claim_ids={sorted(resolution.evidence_claim_ids)}, "
                f"resolving_change_candidate_id={resolution.resolving_change_candidate_id!r}, "
                f"result={resolution.result.value}, "
                f"supersedes_resolution_ids={sorted(resolution.supersedes_resolution_ids)}) "
                "already exists -- asserting the identical determination from the identical evidence (and the "
                "identical supersession claim) a second time is a no-op, not a new fact"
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

        for parent_id in resolution.supersedes_resolution_ids:
            predecessor = self._by_id.get(parent_id)
            if predecessor is None:
                raise ValueError(
                    f"ExpectedEventResolution {resolution.resolution_id!r} references supersedes_resolution_ids "
                    f"entry {parent_id!r}, which does not exist"
                )
            if predecessor.expected_event_id != resolution.expected_event_id:
                raise ValueError(
                    f"ExpectedEventResolution {resolution.resolution_id!r} references supersedes_resolution_ids "
                    f"entry {predecessor.resolution_id!r}, which is about a different expected_event_id "
                    f"({predecessor.expected_event_id!r} != {resolution.expected_event_id!r})"
                )
            mismatch = context_association_mismatch_reason(
                context_company_id=predecessor.company_id, context_security_id=predecessor.security_id,
                target_company_id=resolution.company_id, target_security_id=resolution.security_id,
                context_label=f"predecessor ExpectedEventResolution {predecessor.resolution_id!r}",
            )
            if mismatch is not None:
                raise ValueError(f"ExpectedEventResolution {resolution.resolution_id!r}: {mismatch}")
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

    def all(self) -> tuple[ExpectedEventResolution, ...]:
        return tuple(sorted(self._by_id.values(), key=lambda r: (r.as_of_time, r.resolution_id)))


class EffectiveResolutionStatus(Enum):
    """The one, unambiguous source-of-truth classification for an
    `ExpectedEvent`'s current resolution state, per this module's own
    "one unambiguous source-of-truth rule" (see `effective_resolution`'s
    own docstring for the full reasoning)."""

    NO_RESOLUTION = "NO_RESOLUTION"
    RESOLVED = "RESOLVED"
    AMBIGUOUS = "AMBIGUOUS"


@dataclass(frozen=True)
class EffectiveResolution:
    """The result of asking "what is the effective resolution state of
    this `ExpectedEvent`, as of this instant" -- never itself stored;
    always computed fresh from the real, permanent `ExpectedEventResolution`
    history via `effective_resolution()` below. `resolution` is set if
    and only if `status is RESOLVED`; `competing_resolutions` (at least
    two entries, sorted deterministically) is set if and only if
    `status is AMBIGUOUS`."""

    expected_event_id: str
    as_of: dt.datetime
    status: EffectiveResolutionStatus
    resolution: Optional[ExpectedEventResolution]
    competing_resolutions: tuple[ExpectedEventResolution, ...]

    def __post_init__(self) -> None:
        require_timezone_aware("as_of", self.as_of)
        object.__setattr__(self, "competing_resolutions", tuple(self.competing_resolutions))
        if self.status is EffectiveResolutionStatus.RESOLVED:
            if self.resolution is None:
                raise ValueError("resolution must be set when status is RESOLVED")
        elif self.resolution is not None:
            raise ValueError(f"resolution must be None when status is {self.status.value}")
        if self.status is EffectiveResolutionStatus.AMBIGUOUS:
            if len(self.competing_resolutions) < 2:
                raise ValueError("competing_resolutions must have at least two entries when status is AMBIGUOUS")
        elif self.competing_resolutions:
            raise ValueError(f"competing_resolutions must be empty when status is {self.status.value}")


def effective_resolution(
    expected_event_id: str, as_of: dt.datetime, *,
    resolutions: ExpectedEventResolutionRepository, mode: AsOfMode = AsOfMode.RESEARCH,
) -> EffectiveResolution:
    """The authoritative, as-of-T view of one `ExpectedEvent`'s
    resolution state -- computed fresh every call, never itself stored,
    from the real `ExpectedEventResolution` history alone.

    **PIT mode (correctness fix; this function previously had no `mode`
    parameter at all and always filtered on `as_of_time` regardless of
    caller intent).** Per docs/data_model.md §2.1 /
    docs/THESIS_VERSION_SELECTION_DESIGN.md §9's identical mapping for
    `ThesisVersion`: `RESEARCH_AS_OF(T)` uses each resolution's own
    `as_of_time` (what a diligent researcher could have known); `mode is
    AsOfMode.RESEARCH` is the default, matching this function's own prior
    (mode-blind) behavior exactly. `OPERATIONAL_REPLAY_AS_OF(T)` uses
    each resolution's own `recorded_at` (what this engine had actually
    recorded by T) -- a resolution recorded after `as_of` must not affect
    an operational replay at `as_of`, even if its own `as_of_time` is
    earlier.

    **The one unambiguous source-of-truth rule this module establishes:**
    `ExpectedEvent.resolution_status` reflects only the value the event
    was CREATED with (per `calendar.py`'s own convention, almost always
    `UNKNOWN` for a newly-discovered milestone) and is NEVER treated as
    authoritative once even one `ExpectedEventResolution` exists for
    that event -- this function, not that field, is the single source of
    truth from that point on. `ExpectedEvent` itself is never mutated to
    "synchronize" the two; there is nothing to synchronize, because only
    one of them is ever authoritative for a given moment (before any
    resolution exists: the event's own field, honestly `UNKNOWN`; after:
    this function, exclusively).

    **PIT correctness (select-then-resolve, matching `head_selection.
    select_current_thesis_heads`'s own identical precedent):** filtering
    every resolution to `resolution.as_of_time <= as_of` happens FIRST;
    "which of these is still a head" (not referenced anywhere in
    `supersedes_resolution_ids` by another resolution INSIDE that same
    already-filtered set) is computed only within that filtered view. A
    resolution recorded after `as_of` can therefore never make an
    earlier one look superseded in a replay at an earlier time, and a
    correction/convergence only takes effect from the moment it itself
    becomes knowable, never retroactively.

    **Active-head derivation (multi-parent).** A PIT-visible resolution
    is an active head iff no PIT-visible resolution's own
    `supersedes_resolution_ids` names it -- exactly the same rule as the
    original singular-parent model, generalized from "referenced by
    exactly one field" to "referenced anywhere in a tuple." This is what
    makes convergence possible: one new resolution can name two or more
    currently-competing heads in its own `supersedes_resolution_ids`,
    removing all of them as heads at once and leaving only itself. Citing
    fewer than every competing head (partial convergence) removes only
    the cited ones -- any head left uncited remains a head, and the event
    correctly remains `AMBIGUOUS` between the new resolution and that
    uncited survivor. No insertion-order or timestamp tie-breaking is
    used anywhere in this derivation.

    **Three outcomes, deliberately not collapsed into one:**

    - `NO_RESOLUTION` -- no `ExpectedEventResolution` exists yet as of
      `as_of` (nobody has reviewed this event yet at this point in time;
      distinct from an explicit `UNKNOWN` resolution -- see below).
    - `RESOLVED` -- exactly one head resolution exists. Its own `result`
      may itself be `EventResolutionStatus.UNKNOWN` (a caller explicitly
      reviewed the event and recorded "still not known," a real,
      terminal-for-now judgment, distinct from `NO_RESOLUTION`'s "no one
      has looked" -- including a convergence resolution that reviews two
      contradictory heads and honestly concludes only uncertainty is
      established, not a preference for either side) or a genuine
      terminal value.
    - `AMBIGUOUS` -- two or more competing, unsuperseded head resolutions
      exist as of `as_of` (e.g. `R1 -> R2` and `R1 -> R3`, both
      superseding the same predecessor; two independent resolutions
      neither of which supersedes the other; or a partial convergence
      that left one competing head uncited). Never arbitrated here by
      "latest timestamp wins" or any other implicit tie-break --
      `competing_resolutions` lists every head so a human/caller can
      resolve the conflict explicitly (e.g. by recording a further
      resolution that supersedes all of them at once).
    """
    require_timezone_aware("as_of", as_of)
    history = resolutions.for_event(expected_event_id)
    if mode is AsOfMode.RESEARCH:
        pit_eligible = [r for r in history if r.as_of_time <= as_of]
    else:
        pit_eligible = [r for r in history if r.recorded_at <= as_of]

    if not pit_eligible:
        return EffectiveResolution(
            expected_event_id=expected_event_id, as_of=as_of, status=EffectiveResolutionStatus.NO_RESOLUTION,
            resolution=None, competing_resolutions=(),
        )

    superseded_ids: set = set()
    for r in pit_eligible:
        superseded_ids.update(r.supersedes_resolution_ids)
    heads = [r for r in pit_eligible if r.resolution_id not in superseded_ids]

    if len(heads) == 1:
        return EffectiveResolution(
            expected_event_id=expected_event_id, as_of=as_of, status=EffectiveResolutionStatus.RESOLVED,
            resolution=heads[0], competing_resolutions=(),
        )

    sorted_heads = tuple(sorted(heads, key=lambda r: (r.as_of_time, r.resolution_id)))
    return EffectiveResolution(
        expected_event_id=expected_event_id, as_of=as_of, status=EffectiveResolutionStatus.AMBIGUOUS,
        resolution=None, competing_resolutions=sorted_heads,
    )
