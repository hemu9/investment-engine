"""`RawChangeScreening` and the Corpus V2 Benchmark A (-003 RFC, §1).

Evaluation-only. Corpus V2 runs Change Discovery with **no materiality
rule** (the production default), so every comparable change is stored
truthfully as `materiality_status=NEEDS_RESEARCH`, `status=PENDING`: no
§21 claim is ever made. This module then reads those candidates' own
comparison fields and classifies each one as a raw change, in its own
record type, never written onto the candidate or into any production
repository. `SCREENED_IN` is not "material"; `SCREENED_OUT` is not a §63
rejection.

Decision, first matching row:

    comparability_status != COMPARABLE -> SCREENING_UNKNOWN (reason: that status)
    evidence_quality     != HIGH       -> SCREENING_UNKNOWN (EVIDENCE_NOT_HIGH)
    direction == UNCHANGED             -> SCREENED_OUT      (no change at reported precision)
    direction in {INCREASE, DECREASE}  -> SCREENED_IN

The Corpus V2 Benchmark A is the SCREENED_IN set: §51's "raw change
detector". The DEVELOPMENT, promotion-based Benchmark A is unchanged and
never used for Corpus V2."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.change_discovery import (
    CandidateStatus,
    ChangeCandidate,
    ChangeCandidateRepository,
    ComparabilityStatus,
    Direction,
    EvidenceQuality,
    MaterialityStatus,
)
from investment_engine.evaluation.corpus_v2.binding import PreregistrationBinding, require_binding
from investment_engine.evaluation.historical_case import HistoricalCaseRunResult

__all__ = [
    "SCREEN_ID",
    "ScreenDisposition",
    "ScreenReason",
    "RawChangeScreening",
    "screen_candidate",
    "screen_run",
    "CorpusV2BenchmarkA",
    "corpus_v2_benchmark_a",
]

SCREEN_ID = "CORPUS_V2_RAW_CHANGE_SCREEN_V1"


class ScreenDisposition(Enum):
    SCREENED_IN = "SCREENED_IN"
    SCREENED_OUT = "SCREENED_OUT"
    SCREENING_UNKNOWN = "SCREENING_UNKNOWN"


class ScreenReason(Enum):
    CHANGED_COMPARABLE_HIGH_EVIDENCE = "CHANGED_COMPARABLE_HIGH_EVIDENCE"
    UNCHANGED = "UNCHANGED"
    NOT_COMPARABLE = "NOT_COMPARABLE"
    EVIDENCE_NOT_HIGH = "EVIDENCE_NOT_HIGH"


@dataclass(frozen=True)
class RawChangeScreening:
    binding: PreregistrationBinding
    case_id: str
    candidate_id: str
    metric_id: str
    disposition: ScreenDisposition
    reason: ScreenReason
    comparability_status: ComparabilityStatus
    screen_id: str = SCREEN_ID

    def __post_init__(self) -> None:
        require_binding("RawChangeScreening", self.binding)
        if self.screen_id != SCREEN_ID:
            raise ValueError(f"screen_id must be {SCREEN_ID!r}")


def _refuse_materiality_claims(candidate: ChangeCandidate) -> None:
    if candidate.materiality_status in (MaterialityStatus.MATERIAL, MaterialityStatus.NOT_MATERIAL) or candidate.status in (
        CandidateStatus.PROMOTED, CandidateStatus.REJECTED,
    ):
        raise ValueError(
            f"candidate {candidate.candidate_id!r} carries a materiality determination "
            f"({candidate.materiality_status.value}/{candidate.status.value}); the raw-change screen is defined only "
            "for runs where §21 materiality was not assessed"
        )


def screen_candidate(binding: PreregistrationBinding, case_id: str, candidate: ChangeCandidate) -> RawChangeScreening:
    _refuse_materiality_claims(candidate)
    if candidate.comparability_status is not ComparabilityStatus.COMPARABLE:
        disposition, reason = ScreenDisposition.SCREENING_UNKNOWN, ScreenReason.NOT_COMPARABLE
    elif candidate.evidence_quality is not EvidenceQuality.HIGH:
        disposition, reason = ScreenDisposition.SCREENING_UNKNOWN, ScreenReason.EVIDENCE_NOT_HIGH
    elif candidate.direction is Direction.UNCHANGED:
        disposition, reason = ScreenDisposition.SCREENED_OUT, ScreenReason.UNCHANGED
    elif candidate.direction in (Direction.INCREASE, Direction.DECREASE):
        disposition, reason = ScreenDisposition.SCREENED_IN, ScreenReason.CHANGED_COMPARABLE_HIGH_EVIDENCE
    else:
        raise ValueError(f"candidate {candidate.candidate_id!r} is COMPARABLE but has no direction")
    return RawChangeScreening(
        binding=binding, case_id=case_id, candidate_id=candidate.candidate_id, metric_id=candidate.metric_id,
        disposition=disposition, reason=reason, comparability_status=candidate.comparability_status,
    )


def screen_run(
    binding: PreregistrationBinding, run_result: HistoricalCaseRunResult, change_candidates: ChangeCandidateRepository,
) -> tuple[RawChangeScreening, ...]:
    if run_result.materiality_rule is not None:
        raise ValueError(
            f"case {run_result.case.case_id!r} ran under materiality rule {run_result.materiality_rule.rule_id!r}; "
            "Corpus V2 screening requires a run with no materiality rule"
        )
    screenings = []
    for outcome in run_result.run_result.change_discovery_outcomes:
        if outcome.candidate_id is None:
            continue
        candidate: Optional[ChangeCandidate] = change_candidates.get(outcome.candidate_id)
        if candidate is None:
            raise ValueError(f"candidate {outcome.candidate_id!r} is not in the run's own repository")
        screenings.append(screen_candidate(binding, run_result.case.case_id, candidate))
    return tuple(sorted(screenings, key=lambda s: s.candidate_id))


@dataclass(frozen=True)
class CorpusV2BenchmarkA:
    """One case's raw-change arm: ids only, never a score."""

    binding: PreregistrationBinding
    case_id: str
    screened_in_candidate_ids: tuple[str, ...]
    screened_out_candidate_ids: tuple[str, ...]
    screening_unknown_candidate_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        require_binding("CorpusV2BenchmarkA", self.binding)


def corpus_v2_benchmark_a(
    binding: PreregistrationBinding, case_id: str, screenings: tuple[RawChangeScreening, ...],
) -> CorpusV2BenchmarkA:
    def ids(disposition: ScreenDisposition) -> tuple[str, ...]:
        return tuple(sorted(s.candidate_id for s in screenings if s.disposition is disposition and s.case_id == case_id))

    return CorpusV2BenchmarkA(
        binding=binding, case_id=case_id,
        screened_in_candidate_ids=ids(ScreenDisposition.SCREENED_IN),
        screened_out_candidate_ids=ids(ScreenDisposition.SCREENED_OUT),
        screening_unknown_candidate_ids=ids(ScreenDisposition.SCREENING_UNKNOWN),
    )
