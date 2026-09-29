"""`ExpectedEventResolution` lineage -> Thesis Watch caller integration
(Slice D, the counterpart to `caller_integration.py`'s ChangeCandidate-
path integration), per docs/ENGINE_SPEC.md §46.1 and
docs/THESIS_WATCH_EVALUATION_DESIGN.md's own "Slice D / Later" note.

Does NOT change `evaluate_expected_event`/`record_expected_event_evaluation`
(`thesis_watch/evaluation.py`) at all -- both remain exactly as approved.

**Hardened to read from the authoritative effective-resolution view, not
an arbitrary caller-constructed record.** The first version of this
module took a single `ExpectedEventResolution` object directly and
trusted its own `result` field. That is no longer correct once a
resolution can be superseded or can sit in an ambiguous, multi-head
lineage (`forecasts.expected_event_resolution.effective_resolution`):
feeding Thesis Watch from whichever resolution happened to be passed in
-- rather than from the CURRENT effective state -- could silently act on
an already-superseded determination, or silently pick one side of a
genuine, unresolved ambiguity. This module now always re-derives
`effective_resolution(expected_event_id, as_of, resolutions=...)` itself
and only proceeds when that view is unambiguous and non-`UNKNOWN`:

    NO_RESOLUTION -> not yet a signal (nothing has been reviewed) -> no evaluation
    AMBIGUOUS     -> competing, unresolved lineage heads -> no evaluation;
                     never silently picks one (docs/ENGINE_SPEC.md §46.1
                     spirit: never fabricate certainty this engine does
                     not have)
    RESOLVED, result=UNKNOWN -> an explicit "reviewed, still unresolved"
                     judgment -> not yet a signal, mirrors
                     `evaluate_expected_event`'s own identical
                     precondition on a raw `ExpectedEvent`
    RESOLVED, result != UNKNOWN -> the only eligible case -> proceeds
                     exactly as before

**Bridging the two append-only conventions.** `ExpectedEvent` remains
immutable; the effective, non-`UNKNOWN` resolution causes construction
of exactly one new, additional resolved `ExpectedEvent` calendar entry
(copying the original event's own company/security/subject/
scenario_set_id/timing/importance/source), matching `calendar.py`'s own
documented convention verbatim. The resolved event's own id is derived
from the EFFECTIVE resolution's own permanent id
(`f"{effective.resolution.resolution_id}-EVENT"`) -- never from whatever
resolution the caller happened to pass in -- so Thesis Watch is always
invoked against the CURRENT authoritative state, even if a caller
supplies a stale, since-superseded `expected_event_id` lookup.

**Idempotency.** Re-invoking this integration for the same effective
resolution reuses the same resolved calendar entry and the same Thesis
Watch evaluation, exactly as before. A genuinely new effective
resolution (a correction that resolves an ambiguity, or a fresh
determination) has its own resolution id and therefore its own
resolved-event id and its own Thesis Watch `signal_id` -- independently
eligible to trigger review again, intentionally."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from investment_engine.forecasts.calendar import EventResolutionStatus, ExpectationCalendarRepository, ExpectedEvent
from investment_engine.forecasts.expected_event_resolution import (
    EffectiveResolutionStatus,
    ExpectedEventResolutionRepository,
    effective_resolution,
)
from investment_engine.point_in_time.temporal import AsOfMode
from investment_engine.thesis.thesis_version import ThesisVersionRepository
from investment_engine.thesis_watch.evaluation import (
    ThesisWatchEvaluation,
    ThesisWatchEvaluationRepository,
    ThesisWatchSignalType,
    record_expected_event_evaluation,
)
from investment_engine.thesis_watch.head_selection import select_current_thesis_heads

__all__ = ["ThesisWatchResolutionIntegration"]


@dataclass(frozen=True)
class ThesisWatchResolutionIntegration:
    """Bundles exactly the collaborators `evaluate_resolution` needs --
    mirrors `ThesisWatchPromotionIntegration`'s own shape (one small,
    concretely-typed object, one public method) for the `ExpectedEvent`
    resolution path."""

    thesis_versions: ThesisVersionRepository
    expected_events: ExpectationCalendarRepository
    resolutions: ExpectedEventResolutionRepository
    thesis_watch_evaluations: ThesisWatchEvaluationRepository

    def evaluate_resolution(
        self,
        expected_event_id: str,
        *,
        as_of: dt.datetime,
        mode: AsOfMode,
        recorded_at: dt.datetime,
    ) -> tuple[ThesisWatchEvaluation, ...]:
        """Re-derives the authoritative `effective_resolution` for
        `expected_event_id` as of `as_of` and proceeds only when it is
        unambiguous and non-`UNKNOWN` (module docstring). Returns an
        empty tuple -- never an error -- for `NO_RESOLUTION`, `AMBIGUOUS`,
        or a `RESOLVED` view whose own `result` is `UNKNOWN`: none of
        these is a Thesis Watch signal (docs/ENGINE_SPEC.md §46.1).
        `as_of`/`recorded_at` are caller-supplied, deterministic inputs
        -- no `datetime.now()` anywhere in this method or in anything it
        calls."""
        effective = effective_resolution(expected_event_id, as_of, resolutions=self.resolutions, mode=mode)
        if effective.status is EffectiveResolutionStatus.NO_RESOLUTION:
            return ()
        if effective.status is EffectiveResolutionStatus.AMBIGUOUS:
            return ()
        resolution = effective.resolution
        if resolution.result is EventResolutionStatus.UNKNOWN:
            return ()

        resolved_event_id = f"{resolution.resolution_id}-EVENT"
        resolved_event = self.expected_events.get(resolved_event_id)
        if resolved_event is None:
            original = self.expected_events.get(expected_event_id)
            if original is None:
                raise ValueError(
                    f"effective_resolution for expected_event_id {expected_event_id!r} resolved to a real "
                    f"ExpectedEventResolution, but the original ExpectedEvent itself does not exist -- this should "
                    "be impossible for a validly-stored ExpectedEventResolution (its own repository guarantees "
                    "this reference resolves)"
                )
            resolved_event = ExpectedEvent(
                expected_event_id=resolved_event_id,
                company_id=original.company_id, security_id=original.security_id,
                subject_kind=original.subject_kind, subject_id=original.subject_id,
                scenario_set_id=original.scenario_set_id,
                expected_event=original.expected_event,
                expected_date=original.expected_date,
                expected_window_start=original.expected_window_start, expected_window_end=original.expected_window_end,
                importance=original.importance, source=original.source,
                resolution_status=resolution.result,
                as_of_time=resolution.as_of_time, detected_at=resolution.as_of_time,
                ingested_at=resolution.as_of_time, recorded_at=recorded_at,
            )
            self.expected_events.add(resolved_event)

        if resolved_event.scenario_set_id is None:
            return ()

        heads = select_current_thesis_heads(
            self.thesis_versions, company_id=resolved_event.company_id, security_id=resolved_event.security_id,
            as_of=as_of, mode=mode,
        )
        matching_heads = [h for h in heads if h.scenario_set_id == resolved_event.scenario_set_id]

        results: list[ThesisWatchEvaluation] = []
        for head in matching_heads:
            existing = self.thesis_watch_evaluations.get_by_signal(
                head.thesis_version_id, ThesisWatchSignalType.EXPECTED_EVENT, resolved_event.expected_event_id,
            )
            if existing is not None:
                results.append(existing)
                continue
            evaluation = record_expected_event_evaluation(
                head, resolved_event,
                thesis_watch_evaluations=self.thesis_watch_evaluations,
                thesis_watch_evaluation_id=f"{resolved_event.expected_event_id}-TW-{head.thesis_version_id}",
                recorded_at=recorded_at, methodology_version=resolution.methodology_version,
            )
            results.append(evaluation)
        return tuple(results)
