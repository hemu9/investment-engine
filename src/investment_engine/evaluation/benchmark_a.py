"""Benchmark A (`docs/ENGINE_SPEC.md` §51: "raw change detector") --
a deliberately simpler comparison surface the full engine must earn
incremental value over.

**Exact definition (owner-directed interpretation, verified against
current code before implementation):** the existing Change Discovery
layer's own qualified/promoted `ChangeCandidate` output, before Thesis
Watch, thesis-specific relevance, Research Queue, or Attention filtering
-- i.e. every `candidate_id` for which `ChangeDiscoveryOutcome.
candidate_status is CandidateStatus.PROMOTED` in one
`HistoricalCaseRunResult`. This is not a new detector: it is a read of a
field the real, unmodified pipeline already produced, one stage earlier
than the full engine's own final output.

**Same-run guarantee.** Both functions below take one already-produced
`HistoricalCaseRunResult` and read two different fields off it
(`run_result.change_discovery_outcomes` and
`run_result.daily_attention_brief`) -- never a second acquisition run,
never a second call to `run_historical_case()`. Whatever PIT correctness
`run_historical_case()` already established for that one run (module
docstring of `historical_case.py`: "no future leakage... relies entirely
on the same point-in-time discipline every other query in this codebase
already enforces") therefore applies identically to both sides of this
comparison -- there is no additional PIT surface for Benchmark A to get
wrong, because it introduces no new data read.

**No scoring, no ranking.** `BenchmarkAComparison` holds only sets of
ids. Fewer full-engine items is never treated as better than more
Benchmark A items, or vice versa -- a Benchmark-A-only candidate may
represent correct downstream filtering (no thesis existed to evaluate it
against, or Thesis Watch correctly returned `NO_TRIGGER`, which is
suppressed from every Attention surface by the already-approved
methodology) or a genuine downstream miss; this module does not decide
which -- that is a human judgment, exactly like every other evaluation
label in this harness."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from investment_engine.change_discovery import CandidateStatus
from investment_engine.evaluation.historical_case import EvaluationPartition, HistoricalCaseRunResult
from investment_engine.thesis_watch.evaluation import ThesisWatchSignalType

__all__ = ["BenchmarkAComparison", "benchmark_a_promoted_candidate_ids", "compare_benchmark_a_to_full_engine", "compare_benchmark_a_across_cases"]


def benchmark_a_promoted_candidate_ids(run_result: HistoricalCaseRunResult) -> tuple[str, ...]:
    """Benchmark A's own output for one case: every `candidate_id` this
    run's real Change Discovery stage promoted. Takes no repository, no
    `ThesisVersionRepository`, no `HumanDecisionRepository`, nothing
    Attention-related -- by construction, not by convention, exactly
    `run_historical_case()`'s own "no parameter through which reference/
    outcome data could enter" discipline, mirrored here for the opposite
    direction (no downstream-only dependency can enter a benchmark that
    is defined to sit upstream of it)."""
    ids = [
        outcome.candidate_id
        for outcome in run_result.run_result.change_discovery_outcomes
        if outcome.candidate_status is CandidateStatus.PROMOTED
    ]
    for outcome in run_result.run_result.change_discovery_outcomes:
        if outcome.candidate_status is CandidateStatus.PROMOTED and outcome.candidate_id is None:
            raise ValueError(
                "a ChangeDiscoveryOutcome reports candidate_status=PROMOTED with candidate_id=None -- "
                "this is an invariant violation elsewhere in the pipeline, not something Benchmark A "
                "silently papers over"
            )
    return tuple(sorted(ids))


def _brief_signal_ids(run_result: HistoricalCaseRunResult) -> tuple[str, ...]:
    """Every `signal_id` surfaced across the brief's four unranked
    Attention sections, regardless of `signal_type`. Deliberately not
    filtered to `ThesisWatchSignalType.CHANGE_CANDIDATE` only: honestly
    capturing "everything Benchmark A did not produce" requires comparing
    against every signal-bearing item, not an assumption about which
    signal types could appear there.

    Deliberately excludes `derived_research_questions`: inspected before
    writing this (`ResearchQuestion`'s own field list) and confirmed it
    has no single `signal_id`/`signal_type` at all -- it carries
    `source_artifact_ids` (a tuple, potentially several sources) plus
    separate optional `related_expected_event_id`/
    `affected_thesis_version_id` fields, a structurally different kind of
    record than a surfaced signal. Comparing it against Benchmark A's
    single-id-per-candidate shape would require inventing a mapping
    §51 does not specify and this task did not ask for -- out of scope
    for this comparison, not silently folded in."""
    brief = run_result.run_result.daily_attention_brief
    ids = {
        item.queue_item.signal_id
        for item in (*brief.unresolved_trigger_items, *brief.unknown_relevance_items, *brief.ambiguous_evidence_items, *brief.superseded_items)
    }
    return tuple(sorted(ids))


def _change_candidate_signal_ids(run_result: HistoricalCaseRunResult) -> set:
    brief = run_result.run_result.daily_attention_brief
    return {
        item.queue_item.signal_id
        for item in (*brief.unresolved_trigger_items, *brief.unknown_relevance_items, *brief.ambiguous_evidence_items, *brief.superseded_items)
        if item.queue_item.signal_type is ThesisWatchSignalType.CHANGE_CANDIDATE
    }


@dataclass(frozen=True)
class BenchmarkAComparison:
    """One case's structural comparison. Every field is a tuple of ids
    -- never a count alone, never a score, never a rank. `total_*`
    properties below are simple `len()`s for convenience; they are not
    persisted fields and cannot be constructed independently of the id
    tuples they describe."""

    case_id: str
    partition: EvaluationPartition

    benchmark_a_candidate_ids: tuple[str, ...]
    surfaced_by_both_ids: tuple[str, ...]
    benchmark_a_only_ids: tuple[str, ...]
    full_engine_only_signal_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "benchmark_a_candidate_ids", tuple(self.benchmark_a_candidate_ids))
        object.__setattr__(self, "surfaced_by_both_ids", tuple(self.surfaced_by_both_ids))
        object.__setattr__(self, "benchmark_a_only_ids", tuple(self.benchmark_a_only_ids))
        object.__setattr__(self, "full_engine_only_signal_ids", tuple(self.full_engine_only_signal_ids))

    @property
    def neither_surfaced_anything(self) -> bool:
        """Case-level fact, not a per-id category: true only when
        Benchmark A promoted nothing AND the brief surfaced nothing at
        all -- the "neither system surfaces anything" case named
        explicitly in the task's own required inspection list."""
        return not self.benchmark_a_candidate_ids and not self.full_engine_only_signal_ids and not self.surfaced_by_both_ids


def compare_benchmark_a_to_full_engine(run_result: HistoricalCaseRunResult) -> BenchmarkAComparison:
    """Structurally compares Benchmark A's output against the SAME run's
    full-engine output, reading both off the one supplied `run_result`.
    `surfaced_by_both_ids` uses exact candidate_id identity -- never a
    heuristic or a fuzzy match."""
    benchmark_a_ids = set(benchmark_a_promoted_candidate_ids(run_result))
    change_candidate_signal_ids = _change_candidate_signal_ids(run_result)
    all_brief_signal_ids = set(_brief_signal_ids(run_result))

    both = benchmark_a_ids & change_candidate_signal_ids
    benchmark_a_only = benchmark_a_ids - change_candidate_signal_ids
    full_engine_only = all_brief_signal_ids - benchmark_a_ids

    return BenchmarkAComparison(
        case_id=run_result.case.case_id,
        partition=run_result.case.partition,
        benchmark_a_candidate_ids=tuple(sorted(benchmark_a_ids)),
        surfaced_by_both_ids=tuple(sorted(both)),
        benchmark_a_only_ids=tuple(sorted(benchmark_a_only)),
        full_engine_only_signal_ids=tuple(sorted(full_engine_only)),
    )


def compare_benchmark_a_across_cases(run_results: Sequence[HistoricalCaseRunResult]) -> tuple[BenchmarkAComparison, ...]:
    """One `BenchmarkAComparison` per case -- never blended into an
    aggregate. Mirrors `compute_evaluation_metrics()`'s own hard
    single-partition invariant exactly: mixing `DEVELOPMENT` and
    `VALIDATION` (or `HIDDEN_TEST`) results in one call would silently
    conflate methodologically distinct evaluation sets the same way it
    would for metrics, so it is rejected here too, not merely possible to
    avoid by caller discipline."""
    partitions = {r.case.partition for r in run_results}
    if len(partitions) > 1:
        raise ValueError(
            "compare_benchmark_a_across_cases() received run_results spanning more than one partition "
            f"({sorted(p.value for p in partitions)}) -- comparisons must be computed within a single "
            "partition at a time; mixing partitions would silently conflate methodologically distinct "
            "evaluation sets."
        )
    return tuple(compare_benchmark_a_to_full_engine(r) for r in run_results)
