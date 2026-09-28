"""`ExpectedEventResolution` -> Thesis Watch caller integration (Slice D,
the counterpart to `caller_integration.py`'s ChangeCandidate-path
integration), per docs/ENGINE_SPEC.md §46.1 and
docs/THESIS_WATCH_EVALUATION_DESIGN.md's own "Slice D / Later" note
("Out of scope until the Expectation Calendar's own resolution
mechanism is itself designed" -- `forecasts.expected_event_resolution`
is that mechanism).

Does NOT change `evaluate_expected_event`/`record_expected_event_evaluation`
(`thesis_watch/evaluation.py`) at all -- both remain exactly as approved.
This module only supplies what was missing: a real, resolved
`ExpectedEvent` for them to consume, plus the same caller-orchestration
shape `ThesisWatchPromotionIntegration` already established for the
ChangeCandidate path (select every current thesis head, evaluate
independently, persist idempotently).

**Bridging the two append-only conventions.** `ExpectedEventResolution`
(the new, separate assessment record) never mutates the original
`ExpectedEvent`, per that module's own docstring. But
`evaluate_expected_event`/Thesis Watch's approved gate reads
`ExpectedEvent.resolution_status` directly off an `ExpectedEvent`
object -- that boundary is NOT changed here. So a resolution that
reaches a non-`UNKNOWN` result causes this module to construct exactly
one new, additional `ExpectedEvent` calendar entry (copying the
original event's own company/security/subject/scenario_set_id/timing/
importance/source, with `resolution_status` set to the resolution's own
`result`) -- matching `calendar.py`'s own already-documented convention
verbatim ("a later, better-informed record about the same milestone is
a new, independent `ExpectedEvent`"). The ORIGINAL, still-`UNKNOWN`
calendar entry is never touched.

**Idempotency.** The resolved `ExpectedEvent`'s own id is deterministically
derived from the resolution's own permanent id
(`f"{resolution.resolution_id}-EVENT"`), so re-invoking this integration
for the same resolution reuses the same resolved calendar entry rather
than creating a duplicate -- mirroring
`ThesisWatchPromotionIntegration`'s own idempotent-replay discipline for
the ChangeCandidate path exactly. Thesis Watch's own
`(thesis_version_id, signal_type, signal_id)` composite key then
prevents duplicate evaluations the same way it already does for that
path.

**A genuinely new, later resolution of the same underlying `ExpectedEvent`
(e.g. a correction via `supersedes_resolution_id`, or fresh evidence)
produces its own, independent resolved calendar entry and independently
triggers Thesis Watch again** -- a different `resolution_id` means a
different deterministic resolved-event id, which is a different
`signal_id`, which Thesis Watch's own idempotency key does not consider
a duplicate of the earlier one. This is intentional: new information
about an event should be able to prompt review again, even against a
`ThesisVersion` that already saw an earlier resolution of the same
milestone.

**Scope.** An `ExpectedEvent` with no `scenario_set_id` can never match
any `ThesisVersion` under §46.1's own exact-identity rule -- this
integration simply evaluates against zero thesis heads in that case
(not an error; the resolution record itself is still independently
valid and stored by `expected_event_resolution.py`)."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from investment_engine.forecasts.calendar import EventResolutionStatus, ExpectationCalendarRepository, ExpectedEvent
from investment_engine.forecasts.expected_event_resolution import ExpectedEventResolution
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
    thesis_watch_evaluations: ThesisWatchEvaluationRepository

    def evaluate_resolution(
        self,
        resolution: ExpectedEventResolution,
        *,
        as_of: dt.datetime,
        mode: AsOfMode,
        recorded_at: dt.datetime,
    ) -> tuple[ThesisWatchEvaluation, ...]:
        """An `UNKNOWN` resolution is not yet a signal at all -- mirrors
        `evaluate_expected_event`'s own identical precondition on a raw
        `ExpectedEvent`, one layer up. `as_of`/`recorded_at` are
        caller-supplied, deterministic inputs -- no `datetime.now()`
        anywhere in this method or in anything it calls."""
        if resolution.result is EventResolutionStatus.UNKNOWN:
            raise ValueError(
                f"evaluate_resolution requires a resolved (non-UNKNOWN) ExpectedEventResolution; "
                f"{resolution.resolution_id!r} has result UNKNOWN -- an unresolved assessment is not a trigger "
                "signal at all (docs/ENGINE_SPEC.md §46.1)"
            )

        resolved_event_id = f"{resolution.resolution_id}-EVENT"
        resolved_event = self.expected_events.get(resolved_event_id)
        if resolved_event is None:
            original = self.expected_events.get(resolution.expected_event_id)
            if original is None:
                raise ValueError(
                    f"ExpectedEventResolution {resolution.resolution_id!r} references expected_event_id "
                    f"{resolution.expected_event_id!r}, which does not exist"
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
