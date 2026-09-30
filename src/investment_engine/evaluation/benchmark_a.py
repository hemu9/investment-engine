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
label in this harness.

**Filtering vs. enrichment -- a real distinction found by independent
review, corrected here.** `BenchmarkAComparison` alone answers only
"which signals survived" (filtering). It cannot answer whether the full
engine attached anything further to a signal that survived on BOTH
sides -- identical candidate visibility does NOT imply the downstream
engine added no value. `ChangeCandidateEnrichment` (below) reports that
second, separate dimension for exactly the candidates in
`surfaced_by_both_ids`: what additional thesis/decision/context/
alternative-hypothesis structure accompanies a surviving candidate.
Neither dimension is scored, and neither is automatically "valuable"
merely because it is non-empty -- this module reports the structural
fact; a human decides whether it mattered. `CaseResearchOutputs` reports
`research_queue()`'s/`OpenResearchItem`'s own output at the case level,
deliberately never force-matched to a `ChangeCandidate` id -- inspected
`ResearchQuestion`'s own fields (`source_artifact_ids`, a tuple; no
single `signal_id`) and `OpenResearchItem`'s (a plain caller-supplied
value object with no id field of any kind) and used the smallest
deterministic structural key each already offers, rather than inventing
a new persisted id neither object has."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from investment_engine.change_discovery import CandidateStatus
from investment_engine.evaluation.historical_case import EvaluationPartition, HistoricalCaseRunResult
from investment_engine.thesis_watch.daily_brief import DailyAttentionItem
from investment_engine.thesis_watch.evaluation import ThesisWatchSignalType

__all__ = [
    "BenchmarkAComparison",
    "ChangeCandidateEnrichment",
    "CaseResearchOutputs",
    "benchmark_a_promoted_candidate_ids",
    "compare_benchmark_a_to_full_engine",
    "compare_benchmark_a_across_cases",
    "change_candidate_enrichment",
    "case_research_outputs",
]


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


def _daily_attention_items_for_signal_id(run_result: HistoricalCaseRunResult, candidate_id: str) -> tuple[DailyAttentionItem, ...]:
    """Every `DailyAttentionItem` in the brief whose own `queue_item.
    signal_id` matches -- ordinarily at most one, but the approved
    multi-category grouping fix (a signal may legitimately produce
    separate items in more than one unranked section) means more than
    one is possible; enrichment below unions across all of them rather
    than assuming exactly one."""
    brief = run_result.run_result.daily_attention_brief
    all_items = (*brief.unresolved_trigger_items, *brief.unknown_relevance_items, *brief.ambiguous_evidence_items, *brief.superseded_items)
    return tuple(item for item in all_items if item.queue_item.signal_id == candidate_id)


@dataclass(frozen=True)
class ChangeCandidateEnrichment:
    """Structural attribution only, for one `candidate_id` already known
    (via `BenchmarkAComparison.surfaced_by_both_ids`) to have survived
    into the full engine. Every field is an id tuple or a plain boolean
    -- never a score, never a judgment of whether the enrichment is
    useful. `linked_context_claim_ids` reports the real `claim_id` of
    each rendered `RenderedContextClaim` the brief actually attached
    (never `claim_text`, per "do not copy large prose blobs merely for
    comparison")."""

    candidate_id: str
    affected_thesis_version_ids: tuple[str, ...]
    linked_decision_ids: tuple[str, ...]
    linked_decision_thesis_context_ids: tuple[str, ...]
    linked_alternative_hypothesis_ids: tuple[str, ...]
    linked_context_claim_ids: tuple[str, ...]
    has_next_step: bool

    def __post_init__(self) -> None:
        object.__setattr__(self, "affected_thesis_version_ids", tuple(self.affected_thesis_version_ids))
        object.__setattr__(self, "linked_decision_ids", tuple(self.linked_decision_ids))
        object.__setattr__(self, "linked_decision_thesis_context_ids", tuple(self.linked_decision_thesis_context_ids))
        object.__setattr__(self, "linked_alternative_hypothesis_ids", tuple(self.linked_alternative_hypothesis_ids))
        object.__setattr__(self, "linked_context_claim_ids", tuple(self.linked_context_claim_ids))


def change_candidate_enrichment(run_result: HistoricalCaseRunResult, candidate_id: str) -> ChangeCandidateEnrichment:
    """The full engine's additional structure for one candidate already
    known to be in `surfaced_by_both_ids` -- callers should only ever
    call this for ids from that tuple; called for an id with no matching
    brief item, every field is honestly empty/`False`, never fabricated."""
    items = _daily_attention_items_for_signal_id(run_result, candidate_id)

    affected_thesis_version_ids: set = set()
    linked_decision_ids: set = set()
    linked_decision_thesis_context_ids: set = set()
    linked_alternative_hypothesis_ids: set = set()
    linked_context_claim_ids: set = set()
    has_next_step = False

    for item in items:
        affected_thesis_version_ids.update(item.queue_item.affected_thesis_version_ids)
        linked_decision_ids.update(item.queue_item.linked_decision_ids)
        linked_decision_thesis_context_ids.update(item.queue_item.linked_decision_thesis_context_ids)
        linked_alternative_hypothesis_ids.update(item.linked_alternative_hypothesis_ids)
        linked_context_claim_ids.update(c.claim_id for c in item.linked_context)
        has_next_step = has_next_step or item.next_step is not None

    return ChangeCandidateEnrichment(
        candidate_id=candidate_id,
        affected_thesis_version_ids=tuple(sorted(affected_thesis_version_ids)),
        linked_decision_ids=tuple(sorted(linked_decision_ids)),
        linked_decision_thesis_context_ids=tuple(sorted(linked_decision_thesis_context_ids)),
        linked_alternative_hypothesis_ids=tuple(sorted(linked_alternative_hypothesis_ids)),
        linked_context_claim_ids=tuple(sorted(linked_context_claim_ids)),
        has_next_step=has_next_step,
    )


@dataclass(frozen=True)
class CaseResearchOutputs:
    """`research_queue()`'s/`daily_brief`'s own research-output surface,
    reported at the CASE level only -- never force-matched to a
    `ChangeCandidate` id (`ResearchQuestion` has no single `signal_id`;
    `OpenResearchItem` has no id field of any kind). Each identity tuple
    below is the smallest deterministic structural key already available
    on the real object -- not a newly invented persisted id:

      ResearchQuestion  -> (company_id, security_id, source_type.value,
                             affected_thesis_version_id,
                             related_alternative_hypothesis_id,
                             related_expected_event_id,
                             sorted(source_artifact_ids))
      OpenResearchItem  -> (company_id, security_id, candidate)

    The first three ResearchQuestion fields alone are not sufficient:
    `research_queue()`'s own construction (confirmed by direct
    inspection before this fix) builds distinct questions for distinct
    `affected_thesis_version_id`/`related_alternative_hypothesis_id`/
    `related_expected_event_id` combinations, and `source_artifact_ids`
    can legitimately be `()` for more than one such question at once
    (e.g. an `UNADDRESSED_ALTERNATIVE_HYPOTHESIS` question with no
    `assessment_id`) -- omitting these three fields let two
    structurally distinct questions collapse onto one identical
    signature. None of §31/ResearchQuestion's own schema was changed to
    fix this; the correction is entirely in how this evaluation-only
    module reads it."""

    case_id: str
    derived_research_question_identities: tuple[tuple, ...]
    open_research_item_identities: tuple[tuple, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "derived_research_question_identities", tuple(self.derived_research_question_identities))
        object.__setattr__(self, "open_research_item_identities", tuple(self.open_research_item_identities))

    @property
    def has_any_research_output(self) -> bool:
        return bool(self.derived_research_question_identities) or bool(self.open_research_item_identities)


def case_research_outputs(run_result: HistoricalCaseRunResult) -> CaseResearchOutputs:
    brief = run_result.run_result.daily_attention_brief
    question_identities = [
        (
            q.company_id, q.security_id, q.source_type.value,
            q.affected_thesis_version_id, q.related_alternative_hypothesis_id, q.related_expected_event_id,
            tuple(sorted(q.source_artifact_ids)),
        )
        for q in brief.derived_research_questions
    ]
    # Three of the seven fields are Optional[str]; Python 3 cannot compare None to
    # str, so a plain sorted() crashes the instant two questions share every
    # preceding field but differ on whether one of these is populated (a real,
    # confirmed-reachable case: two UNADDRESSED_ALTERNATIVE_HYPOTHESIS questions,
    # one with a related_alternative_hypothesis_id and one without). Sort on a
    # None-safe key; the returned tuples themselves keep the real None values.
    question_ids = tuple(sorted(question_identities, key=lambda t: tuple((x is None, x) if x is not None else (True, "") for x in t[:6]) + (t[6],)))
    open_item_ids = tuple(sorted(
        (i.company_id, i.security_id, i.candidate)
        for i in brief.open_research_items
    ))
    return CaseResearchOutputs(
        case_id=run_result.case.case_id,
        derived_research_question_identities=question_ids,
        open_research_item_identities=open_item_ids,
    )
