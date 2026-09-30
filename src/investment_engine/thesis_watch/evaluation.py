"""`ThesisWatchEvaluation` (Slice A: schema + repository), per
docs/ENGINE_SPEC.md §46.1 and docs/THESIS_WATCH_EVALUATION_DESIGN.md.

One permanent, immutable record of evaluating exactly one qualifying V1
signal (a `PROMOTED` `ChangeCandidate`, or a resolved `ExpectedEvent`)
against exactly one frozen `ThesisVersion`, per the approved trigger/
materiality methodology
(docs/METHOD_CHANGE_RFC_THESIS_WATCH_TRIGGER_MATERIALITY.md). This
module is schema + repository ONLY -- no evaluator logic (Slice B, a
separate addition to this same module).

Deliberately has no `as_of_time`/`detected_at`/`ingested_at`/
`publicly_available_at`: this record describes an internal
deterministic computation over already-recorded internal objects, not
a new fact about the world with its own public-availability timestamp
-- the same reasoning that gives `MethodologyVersion`
(`investment_engine.methodology.versions`) only a `recorded_at`, not
the full FACT/DERIVED four-field timing bundle (design doc §3, fact 9).

PIT invariant (design doc §5): `evaluation.recorded_at` must be `>=`
both the referenced `ThesisVersion.recorded_at` and the referenced
signal's own system-time-equivalent field. This is NOT implemented via
`point_in_time.temporal.require_dependent_not_before_dependency` --
that helper requires a `publicly_available_at` value on each side,
which `ThesisWatchEvaluation` has no equivalent of. The direct
precedent is `InMemoryMethodologyVersionRepository.add()`'s own
hand-written `recorded_at`-only monotonicity check.

For a `CHANGE_CANDIDATE` signal, the system-time-equivalent field is
`ChangeCandidate.detected_at` -- NOT a genuine, independent system-time
timestamp (verified against `discovery_engine.py`: it defaults to, and
in every exercised code path today equals, the RESEARCH_AS_OF cutoff
`as_of`/`evaluation_as_of`, not a wall-clock ingestion time;
`ChangeCandidate` carries no `ingested_at`/`recorded_at` at all -- a
genuine, pre-existing schema gap, already documented in
`thesis.thesis_version`'s own repository docstring). `detected_at` is
used here anyway because it is the exact same substitution two other
shipped repositories (`ThesisVersion.add()`, `CausalAnalysis.add()`)
already make for this identical object -- using anything else would
make this repository LESS consistent with the rest of the codebase,
not more correct. This is a documented, inherited limitation on the
strength of the `CHANGE_CANDIDATE`-path PIT guarantee, not fixed here
(fixing it would mean adding real `ingested_at`/`recorded_at` fields to
`ChangeCandidate` itself, a Phase 2 schema change out of this slice's
scope, with review implications for those two other repositories too).

For an `EXPECTED_EVENT` signal, `ExpectedEvent.recorded_at` IS a
genuine, independently-settable system-time field (verified against
`tests/forecasts/test_calendar.py`'s own fixture) and needs no such
caveat.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.change_discovery.change_candidate import ChangeCandidate, ChangeCandidateRepository
from investment_engine.change_discovery.enums import CandidateStatus
from investment_engine.forecasts.calendar import EventResolutionStatus, ExpectedEvent, ExpectationCalendarRepository
from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.research.causal import CausalAnalysisRepository
from investment_engine.thesis.thesis_version import ThesisVersion, ThesisVersionRepository
from investment_engine.underwriting.scenarios import ScenarioSetRepository

__all__ = [
    "ThesisWatchSignalType",
    "ThesisWatchOutcome",
    "ThesisWatchReasonCode",
    "ThesisWatchEvaluation",
    "ThesisWatchEvaluationRepository",
    "InMemoryThesisWatchEvaluationRepository",
    "evaluate_change_candidate",
    "evaluate_expected_event",
    "record_change_candidate_evaluation",
    "record_expected_event_evaluation",
]


class ThesisWatchSignalType(Enum):
    """Closed, V1-only vocabulary (docs/ENGINE_SPEC.md §46.1). Not a
    generic signal/event registry -- adding a third value is itself a
    methodology question, not a schema extension to make casually."""

    CHANGE_CANDIDATE = "CHANGE_CANDIDATE"
    EXPECTED_EVENT = "EXPECTED_EVENT"


class ThesisWatchOutcome(Enum):
    """§46.1's exactly-three output states. No more may be added without
    a Method Change RFC."""

    TRIGGER_REEVALUATION = "TRIGGER_REEVALUATION"
    NO_TRIGGER = "NO_TRIGGER"
    UNKNOWN_RELEVANCE = "UNKNOWN_RELEVANCE"


class ThesisWatchReasonCode(Enum):
    """The smallest set of reasons that makes each §46.1 deterministic
    branch independently inspectable and testable -- one code per real,
    reachable branch, no more. `MISSING_REQUIRED_SIGNAL_FIELD` is
    deliberately NOT included: `ChangeCandidate.metric_id`/
    `change_family` are both required, non-Optional fields, so that
    branch has no constructible firing condition against the real
    schema (docs/THESIS_WATCH_EVALUATION_DESIGN.md §1 facts 4/5, §3)."""

    METRIC_MATCH = "METRIC_MATCH"
    GROUNDING_FAMILY_MATCH = "GROUNDING_FAMILY_MATCH"
    NO_GROUNDING_OVERLAP = "NO_GROUNDING_OVERLAP"
    GROUNDING_UNRESOLVABLE = "GROUNDING_UNRESOLVABLE"
    EXPECTED_EVENT_OCCURRED = "EXPECTED_EVENT_OCCURRED"
    EXPECTED_EVENT_DELAYED = "EXPECTED_EVENT_DELAYED"
    EXPECTED_EVENT_FAILED_TO_OCCUR = "EXPECTED_EVENT_FAILED_TO_OCCUR"


_REASON_TO_RESULT = {
    ThesisWatchReasonCode.METRIC_MATCH: ThesisWatchOutcome.TRIGGER_REEVALUATION,
    ThesisWatchReasonCode.GROUNDING_FAMILY_MATCH: ThesisWatchOutcome.TRIGGER_REEVALUATION,
    ThesisWatchReasonCode.NO_GROUNDING_OVERLAP: ThesisWatchOutcome.NO_TRIGGER,
    ThesisWatchReasonCode.GROUNDING_UNRESOLVABLE: ThesisWatchOutcome.UNKNOWN_RELEVANCE,
    ThesisWatchReasonCode.EXPECTED_EVENT_OCCURRED: ThesisWatchOutcome.TRIGGER_REEVALUATION,
    ThesisWatchReasonCode.EXPECTED_EVENT_DELAYED: ThesisWatchOutcome.TRIGGER_REEVALUATION,
    ThesisWatchReasonCode.EXPECTED_EVENT_FAILED_TO_OCCUR: ThesisWatchOutcome.TRIGGER_REEVALUATION,
}


def _require_consistent_result_and_reason(result: ThesisWatchOutcome, reason_code: ThesisWatchReasonCode) -> None:
    expected = _REASON_TO_RESULT[reason_code]
    if result is not expected:
        raise ValueError(
            f"result {result.value} is inconsistent with reason_code {reason_code.value}, which always implies "
            f"{expected.value} -- this pairing can never legitimately occur"
        )


@dataclass(frozen=True)
class ThesisWatchEvaluation:
    """One permanent, immutable evaluation record. Never mutated; a
    later re-evaluation of the same signal against a LATER ThesisVersion
    is a new, independent record (a different thesis_version_id), never
    a revision of this one -- see this module's own docstring and the
    repository's own composite-uniqueness enforcement below."""

    thesis_watch_evaluation_id: str

    thesis_version_id: str
    signal_type: ThesisWatchSignalType
    signal_id: str

    result: ThesisWatchOutcome
    reason_code: ThesisWatchReasonCode

    methodology_version: str
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        _validate_thesis_watch_evaluation_invariants(self)


def _validate_thesis_watch_evaluation_invariants(evaluation: ThesisWatchEvaluation) -> None:
    """Every LOCAL (construction-time-checkable) invariant, re-derived
    fresh from `evaluation`'s own current field values. Shared by
    `__post_init__` and the repository's `add()` so a tampered instance
    is still caught at storage time. Does NOT check anything requiring
    the real referenced ThesisVersion/signal (existence, PIT ordering,
    composite-key uniqueness) -- that is
    `InMemoryThesisWatchEvaluationRepository.add()`'s job alone."""
    if not evaluation.thesis_watch_evaluation_id or not evaluation.thesis_watch_evaluation_id.strip():
        raise ValueError("thesis_watch_evaluation_id must be a non-empty string")
    if not evaluation.thesis_version_id or not evaluation.thesis_version_id.strip():
        raise ValueError("thesis_version_id must be a non-empty string")
    if not evaluation.signal_id or not evaluation.signal_id.strip():
        raise ValueError("signal_id must be a non-empty string")
    if not evaluation.methodology_version or not evaluation.methodology_version.strip():
        raise ValueError("methodology_version must be a non-empty string")

    if not isinstance(evaluation.signal_type, ThesisWatchSignalType):
        raise ValueError(f"signal_type must be a ThesisWatchSignalType member, got {evaluation.signal_type!r}")
    if not isinstance(evaluation.result, ThesisWatchOutcome):
        raise ValueError(f"result must be a ThesisWatchOutcome member, got {evaluation.result!r}")
    if not isinstance(evaluation.reason_code, ThesisWatchReasonCode):
        raise ValueError(f"reason_code must be a ThesisWatchReasonCode member, got {evaluation.reason_code!r}")
    _require_consistent_result_and_reason(evaluation.result, evaluation.reason_code)

    require_timezone_aware("recorded_at", evaluation.recorded_at)


class ThesisWatchEvaluationRepository(ABC):
    @abstractmethod
    def add(self, evaluation: ThesisWatchEvaluation) -> None: ...

    @abstractmethod
    def get(self, thesis_watch_evaluation_id: str) -> Optional[ThesisWatchEvaluation]: ...

    @abstractmethod
    def get_by_signal(
        self, thesis_version_id: str, signal_type: ThesisWatchSignalType, signal_id: str,
    ) -> Optional[ThesisWatchEvaluation]:
        """Look up by the natural `(thesis_version_id, signal_type,
        signal_id)` key rather than the permanent id -- added
        specifically so a caller (e.g. Slice C's caller integration)
        can check "has this exact signal already been evaluated against
        this exact thesis version" BEFORE calling `add()`, and thereby
        behave idempotently on replay without relying on catching
        `add()`'s own duplicate-natural-key rejection as control flow
        (docs/THESIS_WATCH_EVALUATION_DESIGN.md §4's own anticipated
        caller pattern)."""

    @abstractmethod
    def for_thesis_version(self, thesis_version_id: str) -> tuple[ThesisWatchEvaluation, ...]:
        """Every evaluation on file for one `ThesisVersion` -- needed by
        a reader that must enumerate what has already been evaluated
        against a specific version (e.g. an attention/current-state
        view), rather than checking one known `(signal_type, signal_id)`
        pair at a time via `get_by_signal`. Read-only; no new persisted
        schema or invariant is introduced by this accessor."""


class InMemoryThesisWatchEvaluationRepository(ThesisWatchEvaluationRepository):
    """Keyed by permanent `thesis_watch_evaluation_id` -- append-only,
    matching every other Phase 1-9/Governance record. `add()`
    independently re-validates every local invariant `__post_init__`
    already checked, then independently re-verifies:

      - the referenced `ThesisVersion` exists;
      - the referenced signal (`ChangeCandidate` or `ExpectedEvent`,
        per `signal_type`) exists;
      - no other stored evaluation already shares this evaluation's own
        `(thesis_version_id, signal_type, signal_id)` -- a genuinely new
        pattern in this codebase (no existing repository enforces a
        *composite* natural-key uniqueness today; every single-field
        identity repository's "reject a duplicate outright, zero
        partial mutation" discipline is applied here to a composite key
        instead, per docs/THESIS_WATCH_EVALUATION_DESIGN.md §4);
      - `evaluation.recorded_at >= thesis_version.recorded_at`;
      - `evaluation.recorded_at >= <the signal's own system-time-
        equivalent field>` -- `ExpectedEvent.recorded_at` (a true system-
        time guarantee) or `ChangeCandidate.detected_at` (a documented,
        weaker, inherited guarantee -- see this module's own docstring).

    A rejected `add()` writes nothing: every check above runs before
    `self._by_id`/`self._by_natural_key` is touched.
    """

    def __init__(
        self,
        *,
        thesis_versions: ThesisVersionRepository,
        change_candidates: ChangeCandidateRepository,
        expected_events: ExpectationCalendarRepository,
    ) -> None:
        self._thesis_versions = thesis_versions
        self._change_candidates = change_candidates
        self._expected_events = expected_events
        self._by_id: dict[str, ThesisWatchEvaluation] = {}
        self._by_natural_key: dict[tuple[str, ThesisWatchSignalType, str], ThesisWatchEvaluation] = {}

    def add(self, evaluation: ThesisWatchEvaluation) -> None:
        if evaluation.thesis_watch_evaluation_id in self._by_id:
            raise ValueError(
                f"thesis_watch_evaluation_id {evaluation.thesis_watch_evaluation_id!r} already exists; "
                "thesis watch evaluations are permanent"
            )

        _validate_thesis_watch_evaluation_invariants(evaluation)

        natural_key = (evaluation.thesis_version_id, evaluation.signal_type, evaluation.signal_id)
        if natural_key in self._by_natural_key:
            raise ValueError(
                f"an evaluation for (thesis_version_id={evaluation.thesis_version_id!r}, "
                f"signal_type={evaluation.signal_type.value}, signal_id={evaluation.signal_id!r}) already exists; "
                "the same signal cannot repeatedly generate distinct evaluations for the same frozen ThesisVersion "
                "(docs/ENGINE_SPEC.md §46.1 idempotency requirement)"
            )

        thesis_version = self._thesis_versions.get(evaluation.thesis_version_id)
        if thesis_version is None:
            raise ValueError(
                f"ThesisWatchEvaluation {evaluation.thesis_watch_evaluation_id!r} references thesis_version_id "
                f"{evaluation.thesis_version_id!r}, which does not exist"
            )
        if evaluation.recorded_at < thesis_version.recorded_at:
            raise ValueError(
                f"ThesisWatchEvaluation {evaluation.thesis_watch_evaluation_id!r}'s recorded_at "
                f"({evaluation.recorded_at}) precedes its referenced ThesisVersion "
                f"{thesis_version.thesis_version_id!r}'s own recorded_at ({thesis_version.recorded_at}); this "
                "engine cannot have recorded an evaluation before it recorded the thesis version it depends on"
            )

        if evaluation.signal_type is ThesisWatchSignalType.CHANGE_CANDIDATE:
            candidate = self._change_candidates.get(evaluation.signal_id)
            if candidate is None:
                raise ValueError(
                    f"ThesisWatchEvaluation {evaluation.thesis_watch_evaluation_id!r} references signal_id "
                    f"{evaluation.signal_id!r} as a CHANGE_CANDIDATE, which does not exist"
                )
            if evaluation.recorded_at < candidate.detected_at:
                raise ValueError(
                    f"ThesisWatchEvaluation {evaluation.thesis_watch_evaluation_id!r}'s recorded_at "
                    f"({evaluation.recorded_at}) precedes its referenced ChangeCandidate "
                    f"{candidate.candidate_id!r}'s detected_at ({candidate.detected_at}) -- the closest available "
                    "system-time substitute for this object (see this module's own docstring); this engine cannot "
                    "have recorded an evaluation before it possessed the signal it depends on"
                )
        else:
            event = self._expected_events.get(evaluation.signal_id)
            if event is None:
                raise ValueError(
                    f"ThesisWatchEvaluation {evaluation.thesis_watch_evaluation_id!r} references signal_id "
                    f"{evaluation.signal_id!r} as an EXPECTED_EVENT, which does not exist"
                )
            if evaluation.recorded_at < event.recorded_at:
                raise ValueError(
                    f"ThesisWatchEvaluation {evaluation.thesis_watch_evaluation_id!r}'s recorded_at "
                    f"({evaluation.recorded_at}) precedes its referenced ExpectedEvent "
                    f"{event.expected_event_id!r}'s own recorded_at ({event.recorded_at}); this engine cannot "
                    "have recorded an evaluation before it recorded the signal it depends on"
                )

        self._by_id[evaluation.thesis_watch_evaluation_id] = evaluation
        self._by_natural_key[natural_key] = evaluation

    def get(self, thesis_watch_evaluation_id: str) -> Optional[ThesisWatchEvaluation]:
        return self._by_id.get(thesis_watch_evaluation_id)

    def get_by_signal(
        self, thesis_version_id: str, signal_type: ThesisWatchSignalType, signal_id: str,
    ) -> Optional[ThesisWatchEvaluation]:
        return self._by_natural_key.get((thesis_version_id, signal_type, signal_id))

    def for_thesis_version(self, thesis_version_id: str) -> tuple[ThesisWatchEvaluation, ...]:
        matches = [e for e in self._by_id.values() if e.thesis_version_id == thesis_version_id]
        return tuple(sorted(matches, key=lambda e: (e.recorded_at, e.thesis_watch_evaluation_id)))


def evaluate_change_candidate(
    thesis: ThesisVersion,
    candidate: ChangeCandidate,
    *,
    scenario_sets: ScenarioSetRepository,
    causal_analyses: CausalAnalysisRepository,
    change_candidates: ChangeCandidateRepository,
) -> tuple[ThesisWatchOutcome, ThesisWatchReasonCode]:
    """Pure decision function (docs/ENGINE_SPEC.md §46.1) -- no I/O
    beyond the read-only repository lookups needed to resolve the
    thesis's own causal-grounding chain, no timestamps, no identity, no
    persistence, no mutation of anything it reads.

    Resolves `thesis.scenario_set_id -> ScenarioSet.causal_analysis_id
    -> CausalAnalysis.change_candidate_id` and reads the resolved
    grounding `ChangeCandidate`'s own required, non-Optional `metric_id`/
    `change_family` directly -- the structurally guaranteed source,
    never `CausalAnalysis.observed_change`'s copied, Optional fields
    (docs/THESIS_WATCH_EVALUATION_DESIGN.md §1 fact 3).

    Deliberately does NOT use `ThesisVersion.change_candidate_id` (a
    separate, direct field this object also carries) -- the RFC's own
    grounding reference is the `scenario_set_id -> causal_analysis_id`
    chain exclusively (design doc §1 fact 2).
    """
    if candidate.status is not CandidateStatus.PROMOTED:
        raise ValueError(
            f"evaluate_change_candidate requires a PROMOTED ChangeCandidate; {candidate.candidate_id!r} has "
            f"status {candidate.status.value} -- an unpromoted candidate is not a V1 signal at all "
            "(docs/ENGINE_SPEC.md §46.1's V1 signal universe)"
        )

    scenario_set = scenario_sets.get(thesis.scenario_set_id)
    if scenario_set is None:
        raise ValueError(
            f"ThesisVersion {thesis.thesis_version_id!r} references scenario_set_id {thesis.scenario_set_id!r}, "
            "which does not exist -- cannot resolve its causal-grounding chain (this should be impossible for a "
            "validly-stored ThesisVersion, whose own repository guarantees this reference resolves)"
        )
    causal_analysis = causal_analyses.get(scenario_set.causal_analysis_id)
    if causal_analysis is None:
        raise ValueError(
            f"ScenarioSet {scenario_set.scenario_set_id!r} references causal_analysis_id "
            f"{scenario_set.causal_analysis_id!r}, which does not exist -- cannot resolve its causal-grounding "
            "chain (this should be impossible for a validly-stored ScenarioSet)"
        )

    if causal_analysis.change_candidate_id is None:
        return ThesisWatchOutcome.UNKNOWN_RELEVANCE, ThesisWatchReasonCode.GROUNDING_UNRESOLVABLE

    grounding = change_candidates.get(causal_analysis.change_candidate_id)
    if grounding is None:
        raise ValueError(
            f"CausalAnalysis {causal_analysis.analysis_id!r} references change_candidate_id "
            f"{causal_analysis.change_candidate_id!r}, which does not exist -- this should be impossible for a "
            "validly-stored CausalAnalysis (its own repository guarantees this reference resolves)"
        )

    if candidate.metric_id == grounding.metric_id:
        return ThesisWatchOutcome.TRIGGER_REEVALUATION, ThesisWatchReasonCode.METRIC_MATCH
    if candidate.change_family == grounding.change_family:
        return ThesisWatchOutcome.TRIGGER_REEVALUATION, ThesisWatchReasonCode.GROUNDING_FAMILY_MATCH
    return ThesisWatchOutcome.NO_TRIGGER, ThesisWatchReasonCode.NO_GROUNDING_OVERLAP


def evaluate_expected_event(
    thesis: ThesisVersion,
    event: ExpectedEvent,
) -> tuple[ThesisWatchOutcome, ThesisWatchReasonCode]:
    """Pure decision function (docs/ENGINE_SPEC.md §46.1). Requires
    `event.scenario_set_id == thesis.scenario_set_id` and
    `event.resolution_status is not UNKNOWN` -- both are caller-contract
    preconditions, enforced by raising, never by branching: an event
    that fails either is simply not dispatched to this evaluator at
    all, never a `NO_TRIGGER`/`UNKNOWN_RELEVANCE` verdict
    (docs/THESIS_WATCH_EVALUATION_DESIGN.md §1 fact 7). Given the
    precondition holds, this function is total and always returns
    `TRIGGER_REEVALUATION` -- no `UNKNOWN_RELEVANCE` case exists on
    this path."""
    if event.scenario_set_id != thesis.scenario_set_id:
        raise ValueError(
            f"evaluate_expected_event requires event.scenario_set_id == thesis.scenario_set_id; ExpectedEvent "
            f"{event.expected_event_id!r} has scenario_set_id {event.scenario_set_id!r}, thesis "
            f"{thesis.thesis_version_id!r} has scenario_set_id {thesis.scenario_set_id!r} -- an event not derived "
            "from this thesis's own scenario conditions is out of scope for this pair, not a NO_TRIGGER verdict "
            "(docs/ENGINE_SPEC.md §46.1)"
        )
    if event.resolution_status is EventResolutionStatus.UNKNOWN:
        raise ValueError(
            f"evaluate_expected_event requires a resolved event; ExpectedEvent {event.expected_event_id!r} is "
            "still UNKNOWN -- an unresolved event is not a trigger signal at all (docs/ENGINE_SPEC.md §46.1)"
        )

    if event.resolution_status is EventResolutionStatus.OCCURRED:
        return ThesisWatchOutcome.TRIGGER_REEVALUATION, ThesisWatchReasonCode.EXPECTED_EVENT_OCCURRED
    if event.resolution_status is EventResolutionStatus.DELAYED:
        return ThesisWatchOutcome.TRIGGER_REEVALUATION, ThesisWatchReasonCode.EXPECTED_EVENT_DELAYED
    if event.resolution_status is EventResolutionStatus.FAILED_TO_OCCUR:
        return ThesisWatchOutcome.TRIGGER_REEVALUATION, ThesisWatchReasonCode.EXPECTED_EVENT_FAILED_TO_OCCUR
    raise ValueError(f"unknown EventResolutionStatus: {event.resolution_status!r}")  # pragma: no cover - exhaustive enum


def record_change_candidate_evaluation(
    thesis: ThesisVersion,
    candidate: ChangeCandidate,
    *,
    thesis_watch_evaluations: ThesisWatchEvaluationRepository,
    scenario_sets: ScenarioSetRepository,
    causal_analyses: CausalAnalysisRepository,
    change_candidates: ChangeCandidateRepository,
    thesis_watch_evaluation_id: str,
    recorded_at: dt.datetime,
    methodology_version: str,
) -> ThesisWatchEvaluation:
    """Thin persistence wrapper: calls `evaluate_change_candidate`,
    builds the `ThesisWatchEvaluation` record from caller-supplied
    identity/timing inputs (never a hidden `datetime.now()` -- PIT
    determinism requires the caller to supply `recorded_at`
    explicitly), and persists it via `thesis_watch_evaluations.add()`
    (which independently re-validates everything, per this codebase's
    universal defense-in-depth convention). Mirrors the existing
    pure-decision-function/persisting-repository split already used in
    `methodology.versions` (`_validate_methodology_version_invariants`
    vs. `InMemoryMethodologyVersionRepository.add()`)."""
    result, reason_code = evaluate_change_candidate(
        thesis, candidate, scenario_sets=scenario_sets, causal_analyses=causal_analyses,
        change_candidates=change_candidates,
    )
    evaluation = ThesisWatchEvaluation(
        thesis_watch_evaluation_id=thesis_watch_evaluation_id,
        thesis_version_id=thesis.thesis_version_id, signal_type=ThesisWatchSignalType.CHANGE_CANDIDATE,
        signal_id=candidate.candidate_id, result=result, reason_code=reason_code,
        methodology_version=methodology_version, recorded_at=recorded_at,
    )
    thesis_watch_evaluations.add(evaluation)
    return evaluation


def record_expected_event_evaluation(
    thesis: ThesisVersion,
    event: ExpectedEvent,
    *,
    thesis_watch_evaluations: ThesisWatchEvaluationRepository,
    thesis_watch_evaluation_id: str,
    recorded_at: dt.datetime,
    methodology_version: str,
) -> ThesisWatchEvaluation:
    """Thin persistence wrapper for the `ExpectedEvent` path -- see
    `record_change_candidate_evaluation`'s own docstring for the shared
    rationale."""
    result, reason_code = evaluate_expected_event(thesis, event)
    evaluation = ThesisWatchEvaluation(
        thesis_watch_evaluation_id=thesis_watch_evaluation_id,
        thesis_version_id=thesis.thesis_version_id, signal_type=ThesisWatchSignalType.EXPECTED_EVENT,
        signal_id=event.expected_event_id, result=result, reason_code=reason_code,
        methodology_version=methodology_version, recorded_at=recorded_at,
    )
    thesis_watch_evaluations.add(evaluation)
    return evaluation
