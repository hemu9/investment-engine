"""ChangeCandidate promotion -> Thesis Watch caller integration (Slice
C, ChangeCandidate path only), per docs/ENGINE_SPEC.md §46.1 and
docs/THESIS_VERSION_SELECTION_DESIGN.md.

The narrowest correct boundary: `discovery_engine.py`'s
`_build_and_store()` already computes `CandidateStatus.PROMOTED` and
already, deterministically, persists exactly one `ChangeCandidate` per
call -- Change Discovery's own company-level materiality decision is
already final by that point. This module does not repeat, re-derive,
or second-guess that decision; `evaluate_promoted_candidate` requires
an already-`PROMOTED` candidate as a precondition (raises otherwise --
a caller-contract violation, matching `evaluate_change_candidate`'s
own identical precondition one layer down).

For the promoted candidate:

    1. resolve its company/security scope using its own typed,
       required `company_id`/`security_id` fields (no fuzzy inference);
    2. select every current structural ThesisVersion head for that
       scope (`select_current_thesis_heads`, `head_selection.py`) --
       explicitly the CURRENT STRUCTURAL HEAD notion only, never
       OPEN/LIVE (see that module's own docstring; this integration
       adds no lifecycle filtering of its own);
    3. evaluate the candidate against each selected head independently,
       via the existing pure `evaluate_change_candidate` (unchanged);
    4. persist the result via the existing
       `record_change_candidate_evaluation` thin wrapper (unchanged) --
       but only when no evaluation for that exact
       `(thesis_version_id, CHANGE_CANDIDATE, candidate_id)` natural
       key already exists (`ThesisWatchEvaluationRepository.get_by_signal`,
       added alongside this module), so that invoking this integration
       twice for the same promotion (a legitimate replay/re-entry, per
       this module's own instruction) returns the SAME persisted
       evaluations rather than raising or duplicating -- idempotent by
       construction, not by catching `add()`'s own duplicate-key
       rejection as control flow.

This module never mutates a `ThesisVersion`, never constructs a new
one, never performs downstream thesis re-evaluation, and never touches
portfolio state of any kind (no ownership, weight, opportunity-cost, or
BUY/SELL/HOLD input is read or produced anywhere here) -- a persisted
`ThesisWatchEvaluation` with `result = TRIGGER_REEVALUATION` is merely
a signal for a later, separate consumer (docs/ENGINE_SPEC.md §46.1);
nothing here acts on it.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from investment_engine.change_discovery.change_candidate import ChangeCandidate, ChangeCandidateRepository
from investment_engine.change_discovery.enums import CandidateStatus
from investment_engine.point_in_time.temporal import AsOfMode
from investment_engine.research.causal import CausalAnalysisRepository
from investment_engine.thesis.thesis_version import ThesisVersionRepository
from investment_engine.thesis_watch.evaluation import (
    ThesisWatchEvaluation,
    ThesisWatchEvaluationRepository,
    ThesisWatchSignalType,
    record_change_candidate_evaluation,
)
from investment_engine.thesis_watch.head_selection import select_current_thesis_heads
from investment_engine.underwriting.scenarios import ScenarioSetRepository

__all__ = ["ThesisWatchPromotionIntegration"]


@dataclass(frozen=True)
class ThesisWatchPromotionIntegration:
    """Bundles exactly the collaborators `evaluate_promoted_candidate`
    needs -- kept as one small, concretely-typed object so a caller
    (e.g. `ChangeDiscoveryEngine`) gains a single optional constructor
    parameter instead of four separate repository parameters. Not a
    generic service locator: every field is a specific repository this
    integration actually calls, and the object has exactly one public
    method."""

    thesis_versions: ThesisVersionRepository
    scenario_sets: ScenarioSetRepository
    causal_analyses: CausalAnalysisRepository
    thesis_watch_evaluations: ThesisWatchEvaluationRepository

    def evaluate_promoted_candidate(
        self,
        candidate: ChangeCandidate,
        *,
        change_candidates: ChangeCandidateRepository,
        as_of: dt.datetime,
        mode: AsOfMode,
        recorded_at: dt.datetime,
    ) -> tuple[ThesisWatchEvaluation, ...]:
        """Selects every current structural head for `candidate`'s own
        company/security at `as_of` (under `mode`), evaluates the
        candidate against each independently, and persists the result
        -- reusing an already-persisted evaluation instead of
        re-computing/re-raising when this exact
        `(thesis_version_id, signal)` pair was already evaluated
        (idempotent replay, per this module's own docstring).

        `as_of`/`recorded_at` are caller-supplied, deterministic inputs
        -- no `datetime.now()` anywhere in this method or in anything
        it calls."""
        if candidate.status is not CandidateStatus.PROMOTED:
            raise ValueError(
                f"evaluate_promoted_candidate requires a PROMOTED ChangeCandidate; {candidate.candidate_id!r} "
                f"has status {candidate.status.value} -- Change Discovery's own materiality gate is not repeated "
                "or second-guessed here"
            )

        heads = select_current_thesis_heads(
            self.thesis_versions, company_id=candidate.company_id, security_id=candidate.security_id,
            as_of=as_of, mode=mode,
        )

        results: list[ThesisWatchEvaluation] = []
        for head in heads:
            existing = self.thesis_watch_evaluations.get_by_signal(
                head.thesis_version_id, ThesisWatchSignalType.CHANGE_CANDIDATE, candidate.candidate_id,
            )
            if existing is not None:
                results.append(existing)
                continue
            evaluation = record_change_candidate_evaluation(
                head, candidate,
                thesis_watch_evaluations=self.thesis_watch_evaluations,
                scenario_sets=self.scenario_sets, causal_analyses=self.causal_analyses,
                change_candidates=change_candidates,
                thesis_watch_evaluation_id=f"{candidate.candidate_id}-TW-{head.thesis_version_id}",
                recorded_at=recorded_at, methodology_version=candidate.methodology_version,
            )
            results.append(evaluation)
        return tuple(results)
