"""`ExpectedEventReviewService`: the production entry point missing from
the previous slice -- a caller (a human, or a reviewed upstream process
that has already made the semantic judgment) supplies a resolution
determination; this service validates/persists it, derives the
authoritative effective state, and invokes existing Thesis Watch when,
and only when, that state is eligible under the approved §46.1 rule.

This is **not** an AI resolver (it makes no judgment about whether an
event occurred -- see `forecasts.expected_event_resolution`'s own
docstring for why no such judgment can be made from this schema at all)
and **not** a scheduler (it runs once, synchronously, for exactly the
one caller-supplied determination -- nothing here polls, waits, or
re-runs on its own).

    record ExpectedEventResolution
    -> validate / persist        (ExpectedEventResolutionRepository.add())
    -> derive effective state    (forecasts.expected_event_resolution.effective_resolution)
    -> if eligible under §46.1   (ThesisWatchResolutionIntegration.evaluate_resolution
       -> invoke existing            already re-derives this same effective view itself,
          Thesis Watch                so this service's own eligibility read and the
                                       integration's own gate can never disagree)
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import Optional

from investment_engine.forecasts.calendar import EventResolutionStatus
from investment_engine.forecasts.expected_event_resolution import (
    EffectiveResolution,
    EffectiveResolutionStatus,
    ExpectedEventResolution,
    ExpectedEventResolutionRepository,
    effective_resolution,
)
from investment_engine.point_in_time.temporal import AsOfMode
from investment_engine.thesis_watch.evaluation import ThesisWatchEvaluation
from investment_engine.thesis_watch.resolution_integration import ThesisWatchResolutionIntegration

__all__ = ["ExpectedEventResolutionOutcome", "ExpectedEventReviewService"]


@dataclass(frozen=True)
class ExpectedEventResolutionOutcome:
    """Everything a caller needs from one review call: the permanent
    resolution record it just created, the authoritative effective
    classification computed immediately afterward, and whatever Thesis
    Watch evaluations that classification made eligible (empty when not
    eligible -- `NO_RESOLUTION` cannot occur here since `resolution`
    itself was just added, `AMBIGUOUS` or `UNKNOWN` are legitimate,
    non-error outcomes with zero evaluations)."""

    resolution: ExpectedEventResolution
    effective: EffectiveResolution
    thesis_watch_evaluations: tuple[ThesisWatchEvaluation, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "thesis_watch_evaluations", tuple(self.thesis_watch_evaluations))


@dataclass(frozen=True)
class ExpectedEventReviewService:
    """Bundles exactly the collaborators `record_expected_event_resolution`
    needs -- mirrors `ThesisWatchPromotionIntegration`/
    `ThesisWatchResolutionIntegration`'s own shape (one small,
    concretely-typed object, one public method)."""

    resolutions: ExpectedEventResolutionRepository
    thesis_watch_integration: ThesisWatchResolutionIntegration

    def record_expected_event_resolution(
        self,
        *,
        resolution_id: str,
        expected_event_id: str,
        result: EventResolutionStatus,
        evidence_claim_ids: tuple[str, ...] = (),
        resolving_change_candidate_id: Optional[str] = None,
        supersedes_resolution_ids: tuple[str, ...] = (),
        rationale: str,
        run_id: str,
        methodology_version: str,
        company_id: str,
        security_id: Optional[str],
        as_of_time: dt.datetime,
        detected_at: dt.datetime,
        ingested_at: dt.datetime,
        recorded_at: dt.datetime,
        mode: AsOfMode,
    ) -> ExpectedEventResolutionOutcome:
        """The caller has already made the semantic judgment
        (`result`/`rationale`/cited evidence) -- this method never
        infers, guesses, or overrides any of it; it only validates
        structure (via `ExpectedEventResolutionRepository.add()`),
        derives the resulting effective state, and forwards to Thesis
        Watch when eligible. `as_of_time`/`recorded_at`/`mode` are
        caller-supplied, deterministic inputs -- no `datetime.now()`
        anywhere in this method or in anything it calls."""
        resolution = ExpectedEventResolution(
            resolution_id=resolution_id, expected_event_id=expected_event_id,
            supersedes_resolution_ids=supersedes_resolution_ids,
            run_id=run_id, methodology_version=methodology_version,
            company_id=company_id, security_id=security_id,
            result=result, evidence_claim_ids=evidence_claim_ids,
            resolving_change_candidate_id=resolving_change_candidate_id, rationale=rationale,
            as_of_time=as_of_time, detected_at=detected_at, ingested_at=ingested_at, recorded_at=recorded_at,
        )
        self.resolutions.add(resolution)

        effective = effective_resolution(expected_event_id, as_of_time, resolutions=self.resolutions, mode=mode)

        evaluations: tuple[ThesisWatchEvaluation, ...] = ()
        if effective.status is EffectiveResolutionStatus.RESOLVED and effective.resolution.result is not EventResolutionStatus.UNKNOWN:
            evaluations = self.thesis_watch_integration.evaluate_resolution(
                expected_event_id, as_of=as_of_time, mode=mode, recorded_at=recorded_at,
            )

        return ExpectedEventResolutionOutcome(resolution=resolution, effective=effective, thesis_watch_evaluations=evaluations)
