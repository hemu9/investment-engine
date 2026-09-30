"""A purely-derived, non-persisted "what deserves human attention now"
view, per docs/ENGINE_SPEC.md §82.9 ("Attention, distinct from
Discovery... architectural boundaries only... No new persisted schema,
learned model, or scoring formula is authorized").

**Why this is a function, not a schema.** §82.9/§82.10 explicitly makes
Attention first-class at the architectural/vocabulary level only and
explicitly lists `AnalysisTask`, `CognitionAssignment`, and "learned
attention allocation" as NOT authorized -- persisted schema for this
domain requires its own future Method Change RFC. This module introduces
NO repository, NO `add()`, and NO stored record: `attention_queue()` is a
pure, read-only aggregation computed fresh on every call from
already-approved, already-persisted artifacts (`ThesisWatchEvaluation`,
`ThesisVersion`, `HumanDecision`, `DecisionThesisContext`,
`ExpectedEventResolution`), exactly the same shape as
`decision.thesis_comparison.assemble_thesis_version_comparison` or
`forecasts.expected_event_resolution.effective_resolution` -- both
already-shipped precedents for "compute a view over frozen records,
store nothing new." `AttentionQueueItem` is a transient return value,
never given a repository, mirroring `ThesisVersionComparison`/
`EffectiveResolution`'s own identical precedent.

**No scoring formula, no cross-category ranking.**
`AttentionSeverity` is a small, closed vocabulary of four UNRANKED
semantic categories (never a numeric score, and never an implicit
importance order across categories -- per
docs/METHOD_CHANGE_RFC_ATTENTION_RESEARCH_QUEUE_SURFACING.md).
`sort_key` orders purely by recency; `(signal_type, signal_id)` are
mechanical, non-semantic tiebreaks for an exact timestamp tie, and
`thesis_watch_evaluation_ids` is the final stable, non-semantic tiebreak
when two distinct-category items for the same signal still tie on all
three -- lexicographic, transparent, and reproducible by inspection.
Severity is never a sort input (see "No scoring formula" above).
Decision linkage (`AttentionQueueItem.linked_decision_ids`/
`decision_linked`) is surfaced as metadata only and is never read by
`sort_key`.

**Source selection -- already-structured conclusions only.** This module
never reads a raw `ResearchClaim`/`ChangeCandidate` directly as a queue
source; it is built entirely from `ThesisWatchEvaluation` records with
`result in (TRIGGER_REEVALUATION, UNKNOWN_RELEVANCE)` -- `NO_TRIGGER`
evaluations, and any `ChangeCandidate`/`ExpectedEvent` that never reached
a live thesis at all, are structurally excluded (per docs/ENGINE_SPEC.md
§46.1, a `ChangeCandidate` review by `ThesisWatchPromotionIntegration`
already happens against every current thesis head; if it never touched
one, no evaluation exists, and this view correctly shows nothing).

**Historical event vs. current attention state -- the module's central
distinction.** A `ThesisWatchEvaluation` is permanent and never
reinterpreted; this module NEVER edits or reads it as if it could
change. Instead, for each evaluation this module independently computes
what its CURRENT significance is, as of the caller's own `as_of`:

  - `SUPERSEDED` -- the evaluated `ThesisVersion` is no longer a CURRENT
    STRUCTURAL HEAD (`thesis_watch.head_selection.select_current_thesis_heads`,
    reused verbatim -- a newer version in the same lineage now exists).
    Purely structural: this module never inspects whether the newer
    version's own content actually discusses the original issue, exactly
    as Thesis Watch's own `TRIGGER_REEVALUATION` never claims to know
    what a downstream re-evaluation concluded. Communicates only this
    structural fact -- never that the issue was reviewed or resolved.
  - `AMBIGUOUS_EVIDENCE` -- an `EXPECTED_EVENT`-signaled evaluation whose
    underlying `ExpectedEvent`'s CURRENT `effective_resolution` (re-read
    fresh at the caller's own `as_of`, via
    `forecasts.expected_event_resolution.effective_resolution`) is now
    `AMBIGUOUS` -- a later, competing resolution has emerged since the
    evaluation was recorded. The original evaluation record is untouched;
    only this module's own CURRENT read of it changes.
  - `UNRESOLVED_TRIGGER` -- a live, unaddressed `TRIGGER_REEVALUATION`
    whose underlying evidence remains (as far as this module can tell,
    structurally) exactly as it was when recorded.
  - `UNKNOWN_RELEVANCE` -- carried straight from the evaluation's own
    result; genuinely unresolved relevance, never coerced to a verdict.

**Grouping.** One `(signal_type, signal_id)` pair -- one `ChangeCandidate`
or one resolved `ExpectedEvent` -- may legitimately produce several
`ThesisWatchEvaluation`s (one per current thesis head in a forked
lineage, or one now-superseded plus one still-live across two versions
of the same lineage), and those several evaluations do not always share
one severity: two simultaneous current heads (`select_current_thesis_heads`
explicitly returns "0, 1, or N" heads) can independently produce
genuinely different `ThesisWatchOutcome`s for the identical signal. The
grouping key is therefore `(signal_type, signal_id, severity)`, not
`(signal_type, signal_id)` alone -- evaluations sharing all three are
grouped into ONE `AttentionQueueItem` (never flooding the queue with what
is structurally one underlying signal within one category), while
evaluations for the same signal that land in *different* categories
correctly produce separate items, one per category. A signal may
therefore legitimately appear in more than one section of the queue at
once (e.g. a live category item and a `SUPERSEDED` item) -- this is never
arbitrated by a category-precedence rule. `thesis_watch_evaluation_ids`/
`affected_thesis_version_ids` preserve full traceability back to every
grouped source, scoped to that item's own category.

**Decision linkage, never an action.** For each affected `ThesisVersion`,
this module looks up every `HumanDecision` whose own
`current_thesis_version_id` matches (via the real, already-shipped
`HumanDecisionRepository.for_company`) and, when one exists, its
`DecisionThesisContext` if any. This is surfaced as a structural fact
("decision D was made on exactly this thesis version") -- never a
buy/sell/hold inference, and never a claim that the decision is "still
active" (this codebase has no open/closed concept for either
`ThesisVersion` or `HumanDecision`, and none is invented here)."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Sequence

from investment_engine.change_discovery.change_candidate import ChangeCandidateRepository
from investment_engine.decision.decision_thesis_context import DecisionThesisContextRepository
from investment_engine.decision.human_decision import HumanDecisionRepository
from investment_engine.forecasts.expected_event_resolution import EffectiveResolutionStatus, ExpectedEventResolutionRepository, effective_resolution
from investment_engine.point_in_time.temporal import AsOfMode, require_timezone_aware
from investment_engine.research.document_derived_facts import DocumentDerivedMetricFactRepository
from investment_engine.thesis.thesis_version import ThesisVersionRepository
from investment_engine.thesis_watch.evaluation import ThesisWatchEvaluation, ThesisWatchEvaluationRepository, ThesisWatchOutcome, ThesisWatchReasonCode, ThesisWatchSignalType
from investment_engine.thesis_watch.head_selection import select_current_thesis_heads, thesis_version_timestamp_for_mode

__all__ = [
    "AttentionSeverity", "AttentionQueueItem", "attention_queue", "decision_linkage_for_thesis_version",
    "linked_context_claim_ids_for_change_candidate", "document_derived_fact_for_change_candidate",
]


class AttentionSeverity(Enum):
    """A small, closed vocabulary of four UNRANKED semantic categories
    (docs/METHOD_CHANGE_RFC_ATTENTION_RESEARCH_QUEUE_SURFACING.md) --
    never a numeric score, and never a cross-category importance claim.
    Adding a fifth value is a real design decision, not a casual schema
    extension."""

    AMBIGUOUS_EVIDENCE = "AMBIGUOUS_EVIDENCE"
    UNRESOLVED_TRIGGER = "UNRESOLVED_TRIGGER"
    UNKNOWN_RELEVANCE = "UNKNOWN_RELEVANCE"
    SUPERSEDED = "SUPERSEDED"


@dataclass(frozen=True)
class AttentionQueueItem:
    """One grouped attention topic -- never persisted (module docstring).
    `reason` is deterministic, plain-language text assembled from typed
    fields only (`ThesisWatchReasonCode`/`AttentionSeverity`/
    `ThesisWatchSignalType`) -- never LLM-authored, never a claim this
    module cannot structurally support."""

    company_id: str
    security_id: Optional[str]

    signal_type: ThesisWatchSignalType
    signal_id: str

    thesis_watch_evaluation_ids: tuple[str, ...]
    affected_thesis_version_ids: tuple[str, ...]

    severity: AttentionSeverity
    reason: str

    superseded_thesis_version_ids: tuple[str, ...]

    linked_decision_ids: tuple[str, ...]
    linked_decision_thesis_context_ids: tuple[str, ...]

    first_detected_at: dt.datetime
    most_recent_change_at: dt.datetime

    linked_context_claim_ids: tuple[str, ...] = ()
    """Real, already-persisted `ResearchClaim` ids structurally linked to
    the triggering observation/fact via `research.document_derived_facts.
    DocumentDerivedMetricFact` (its own `grounding_claim_id`/
    `attribution_claim_ids`) -- context surfacing only, never a severity/
    trigger input (module docstring's own "reason is deterministic,
    assembled from typed fields only" still holds: this field is
    additive, read by the RENDERER, never by `_reason_text`/`sort_key`).
    Empty when the signal has no document-derived grounding at all (an
    XBRL-only ChangeCandidate, or no `change_candidates`/
    `document_derived_facts` repository was supplied) -- absent context
    stays absent, never fabricated."""

    def __post_init__(self) -> None:
        require_timezone_aware("first_detected_at", self.first_detected_at)
        require_timezone_aware("most_recent_change_at", self.most_recent_change_at)
        object.__setattr__(self, "thesis_watch_evaluation_ids", tuple(self.thesis_watch_evaluation_ids))
        object.__setattr__(self, "affected_thesis_version_ids", tuple(self.affected_thesis_version_ids))
        object.__setattr__(self, "superseded_thesis_version_ids", tuple(self.superseded_thesis_version_ids))
        object.__setattr__(self, "linked_decision_ids", tuple(self.linked_decision_ids))
        object.__setattr__(self, "linked_decision_thesis_context_ids", tuple(self.linked_decision_thesis_context_ids))
        object.__setattr__(self, "linked_context_claim_ids", tuple(self.linked_context_claim_ids))

    @property
    def decision_linked(self) -> bool:
        return bool(self.linked_decision_ids)


def _reason_text(*, signal_type: ThesisWatchSignalType, reason_code: ThesisWatchReasonCode, severity: AttentionSeverity) -> str:
    base = {
        ThesisWatchReasonCode.METRIC_MATCH: "A promoted ChangeCandidate directly matches this thesis's own causal-grounding metric.",
        ThesisWatchReasonCode.GROUNDING_FAMILY_MATCH: "A promoted ChangeCandidate matches this thesis's own causal-grounding change family.",
        ThesisWatchReasonCode.NO_GROUNDING_OVERLAP: "A promoted ChangeCandidate was evaluated with no established overlap.",
        ThesisWatchReasonCode.GROUNDING_UNRESOLVABLE: "This thesis's own causal grounding could not be resolved, so relevance of the new signal could not be established deterministically.",
        ThesisWatchReasonCode.EXPECTED_EVENT_OCCURRED: "An expected milestone tied to this thesis's own scenario resolved as OCCURRED.",
        ThesisWatchReasonCode.EXPECTED_EVENT_DELAYED: "An expected milestone tied to this thesis's own scenario resolved as DELAYED.",
        ThesisWatchReasonCode.EXPECTED_EVENT_FAILED_TO_OCCUR: "An expected milestone tied to this thesis's own scenario resolved as FAILED_TO_OCCUR.",
    }[reason_code]
    if severity is AttentionSeverity.AMBIGUOUS_EVIDENCE:
        return base + " Since then, a competing resolution has emerged and the current evidence is contested -- review the ambiguity, not the original conclusion."
    if severity is AttentionSeverity.SUPERSEDED:
        return base + " A newer ThesisVersion now exists in this thesis's own lineage; this issue was raised against an earlier version."
    return base


def decision_linkage_for_thesis_version(
    thesis_version_id: str, company_id: str, *, human_decisions: HumanDecisionRepository,
    decision_thesis_contexts: Optional[DecisionThesisContextRepository], as_of: dt.datetime,
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Every `HumanDecision` whose own `current_thesis_version_id` matches
    `thesis_version_id`, PIT-valid as of `as_of`, plus each one's
    `DecisionThesisContext` id when one exists -- a small, shared,
    public helper (this module's own use, and
    `thesis_watch.research_queue`'s own identical need) so the two
    modules never re-derive the same structural fact two different ways."""
    decisions = [
        d for d in human_decisions.for_company(company_id)
        if d.current_thesis_version_id == thesis_version_id and d.recorded_at <= as_of
    ]
    decision_ids = tuple(sorted(d.decision_id for d in decisions))
    context_ids: list[str] = []
    if decision_thesis_contexts is not None:
        for decision_id in decision_ids:
            context = decision_thesis_contexts.for_decision(decision_id)
            if context is not None and context.recorded_at <= as_of:
                context_ids.append(context.context_id)
    return decision_ids, tuple(sorted(context_ids))


def _fact_visible_at(fact, *, as_of: dt.datetime, mode: AsOfMode) -> bool:
    """The SAME RESEARCH/OPERATIONAL_REPLAY dispatch `point_in_time.temporal`'s
    own `resolve_current_per_key` already uses (RESEARCH ->
    `publicly_available_at`, OPERATIONAL_REPLAY -> `recorded_at`) --
    reused here, not reinvented, for one fact's own visibility. A source
    publicly available before `as_of` but not RECORDED by this engine
    until after it must stay invisible under OPERATIONAL_REPLAY ("what
    did the engine actually know") while remaining correctly visible
    under RESEARCH ("what could a diligent researcher have known") --
    the exact scenario a prior version of this module's own
    `document_derived_fact_for_change_candidate`/`_render_claim`
    (daily_brief.py) ignored entirely by checking only
    `publicly_available_at`, regardless of `mode`."""
    timestamp = fact.publicly_available_at if mode is AsOfMode.RESEARCH else fact.recorded_at
    return timestamp <= as_of


def document_derived_fact_for_change_candidate(
    candidate_id: str, *, change_candidates: Optional[ChangeCandidateRepository],
    document_derived_facts: Optional[DocumentDerivedMetricFactRepository],
    as_of: dt.datetime, mode: AsOfMode = AsOfMode.RESEARCH,
):
    """The exact context-loss point this task's own audit found, closed:
    `ChangeCandidate.current_state` already reuses the real
    `MetricObservation` directly (change_candidate.py's own "Reuses
    Phase 1's MetricObservation directly... rather than duplicating
    fields" design) -- so given only the real, already-persisted
    `ChangeCandidate`, its own `current_state.observation_id` is exactly
    the key `DocumentDerivedMetricFactRepository.for_observation_id`
    needs. No new field on `ChangeCandidate`/`MetricObservation` at all;
    this is a pure read-side join over two already-real, unmodified
    repositories. Returns `None` (never fabricated) whenever either
    repository is absent, the candidate has no `current_state`, that
    observation did not come from the document-derived bridge (an
    XBRL-sourced candidate correctly has no linked context), or the
    fact itself is not yet visible as of `as_of` under `mode`
    (`_fact_visible_at`) -- the review's own "exposed claim IDs must
    also respect operational-replay timing" finding, fixed at the join
    itself so no caller can bypass it. The ONE canonical join --
    `linked_context_claim_ids_for_change_candidate` (this module's own
    flat-id view) and `thesis_watch.daily_brief`'s own rendered/labeled
    view both call this, never re-deriving it."""
    require_timezone_aware("as_of", as_of)
    if change_candidates is None or document_derived_facts is None:
        return None
    candidate = change_candidates.get(candidate_id)
    if candidate is None or candidate.current_state is None:
        return None
    fact = document_derived_facts.for_observation_id(candidate.current_state.observation_id)
    if fact is None or not _fact_visible_at(fact, as_of=as_of, mode=mode):
        return None
    return fact


def linked_context_claim_ids_for_change_candidate(
    candidate_id: str, *, change_candidates: Optional[ChangeCandidateRepository],
    document_derived_facts: Optional[DocumentDerivedMetricFactRepository],
    as_of: dt.datetime, mode: AsOfMode = AsOfMode.RESEARCH,
) -> tuple[str, ...]:
    """The flat, PIT-safe id view `AttentionQueueItem` itself carries --
    see `document_derived_fact_for_change_candidate` for the actual join
    and its own mode-aware visibility gate."""
    fact = document_derived_fact_for_change_candidate(
        candidate_id, change_candidates=change_candidates, document_derived_facts=document_derived_facts,
        as_of=as_of, mode=mode,
    )
    if fact is None:
        return ()
    return tuple(sorted({fact.grounding_claim_id, *fact.attribution_claim_ids}))


def attention_queue(
    *,
    as_of: dt.datetime,
    company_id: Optional[str] = None,
    mode: AsOfMode = AsOfMode.RESEARCH,
    thesis_versions: ThesisVersionRepository,
    thesis_watch_evaluations: ThesisWatchEvaluationRepository,
    human_decisions: HumanDecisionRepository,
    decision_thesis_contexts: Optional[DecisionThesisContextRepository] = None,
    resolutions: Optional[ExpectedEventResolutionRepository] = None,
    original_expected_event_ids: Optional[dict] = None,
    change_candidates: Optional[ChangeCandidateRepository] = None,
    document_derived_facts: Optional[DocumentDerivedMetricFactRepository] = None,
) -> tuple[AttentionQueueItem, ...]:
    """Full current queue when `company_id` is `None`; a single
    company's queue otherwise. Deterministic ordering: most recent change
    first; `(signal_type, signal_id)` are mechanical, non-semantic
    tiebreaks for an exact timestamp tie, followed by
    `thesis_watch_evaluation_ids` as the final stable tiebreak when two
    distinct-category items for the same signal still tie -- a plain
    lexicographic tuple sort, no numeric score anywhere. Severity and
    decision linkage are never sort inputs (the four `AttentionSeverity`
    categories are unranked; decision linkage is metadata only, via
    `AttentionQueueItem.decision_linked`).
    UNCHANGED by `change_candidates`/`document_derived_facts` being
    supplied -- both are read-only additions that populate
    `AttentionQueueItem.linked_context_claim_ids` alone; neither
    parameter is read by `sort_key`/severity resolution anywhere in this
    function (this task's own explicit "no trigger or severity change"
    requirement).

    `original_expected_event_ids`: `{resolved_expected_event_id:
    original_expected_event_id}`. Needed because a `ThesisWatchEvaluation`'s
    own `signal_id` for the `EXPECTED_EVENT` path is the RESOLVED
    calendar entry `ThesisWatchResolutionIntegration` constructed
    (`f"{resolution_id}-EVENT"`), not the original, still-`UNKNOWN`
    `ExpectedEvent` this module needs to re-check `effective_resolution`
    against. A caller that used `ThesisWatchResolutionIntegration` already
    has this mapping (it is exactly `{f"{resolution.resolution_id}-EVENT":
    resolution.expected_event_id}` for every resolution it has recorded);
    this module does not invent a second, competing lookup mechanism for
    it. Ambiguity re-checking is skipped (not an error) for any signal
    this mapping does not cover -- an honest, structural limitation, not
    a silent guess.
    """
    require_timezone_aware("as_of", as_of)
    original_expected_event_ids = original_expected_event_ids or {}

    if company_id is not None:
        company_ids = [company_id]
    else:
        company_ids = sorted({
            tv.company_id for tv in thesis_versions.all()
            if thesis_version_timestamp_for_mode(tv, mode) <= as_of
        })

    groups: dict[tuple[ThesisWatchSignalType, str, AttentionSeverity], dict] = {}

    for cid in company_ids:
        all_versions = [
            tv for tv in thesis_versions.for_company(cid)
            if thesis_version_timestamp_for_mode(tv, mode) <= as_of
        ]
        if not all_versions:
            continue
        security_ids = sorted({tv.security_id for tv in all_versions if tv.security_id is not None})
        head_scopes = security_ids or [None]
        current_head_ids: set = set()
        for sec_id in head_scopes:
            heads = select_current_thesis_heads(thesis_versions, company_id=cid, security_id=sec_id, as_of=as_of, mode=mode)
            current_head_ids.update(h.thesis_version_id for h in heads)

        for tv in all_versions:
            evaluations = [e for e in thesis_watch_evaluations.for_thesis_version(tv.thesis_version_id) if e.recorded_at <= as_of]
            for evaluation in evaluations:
                if evaluation.result is ThesisWatchOutcome.NO_TRIGGER:
                    continue

                if tv.thesis_version_id not in current_head_ids:
                    severity = AttentionSeverity.SUPERSEDED
                elif evaluation.result is ThesisWatchOutcome.UNKNOWN_RELEVANCE:
                    severity = AttentionSeverity.UNKNOWN_RELEVANCE
                elif evaluation.signal_type is ThesisWatchSignalType.EXPECTED_EVENT and evaluation.signal_id in original_expected_event_ids and resolutions is not None:
                    original_event_id = original_expected_event_ids[evaluation.signal_id]
                    current_effective = effective_resolution(original_event_id, as_of, resolutions=resolutions, mode=mode)
                    severity = AttentionSeverity.AMBIGUOUS_EVIDENCE if current_effective.status is EffectiveResolutionStatus.AMBIGUOUS else AttentionSeverity.UNRESOLVED_TRIGGER
                else:
                    severity = AttentionSeverity.UNRESOLVED_TRIGGER

                # Grouping key includes severity (Finding 1 fix): two simultaneous current
                # ThesisVersion heads (a documented, legitimate state -- select_current_thesis_heads
                # explicitly returns "0, 1, or N" heads) can produce genuinely DIFFERENT
                # ThesisWatchOutcomes for the same signal. Collapsing them into one item under a
                # single severity previously depended on repository insertion order to break a
                # recorded_at tie. Now each distinct (signal_type, signal_id, severity) combination
                # gets its own item -- a signal may legitimately appear in more than one section at
                # once (e.g. a live category item AND a SUPERSEDED item), never arbitrated by a
                # category-precedence rule.
                key = (evaluation.signal_type, evaluation.signal_id, severity)
                group = groups.setdefault(key, {
                    "company_id": cid, "security_id": tv.security_id,
                    "evaluations": [],
                })
                group["evaluations"].append(evaluation)

    items: list[AttentionQueueItem] = []
    for (signal_type, signal_id, group_severity), group in groups.items():
        evaluations: list[ThesisWatchEvaluation] = group["evaluations"]
        # Every evaluation in this group already shares group_severity (the key itself).
        # Deduplicating multiple evaluations of the same (signal_type, signal_id, severity) still
        # happens here exactly as before -- only the representative-selection tie-break is purely
        # non-semantic now (recorded_at, then the evaluation's own stable id): there is no more
        # SUPERSEDED-vs-live distinction to arbitrate within one, now-homogeneous group.
        best_index = max(range(len(evaluations)), key=lambda i: (evaluations[i].recorded_at, evaluations[i].thesis_watch_evaluation_id))
        representative = evaluations[best_index]

        affected_thesis_ids = tuple(sorted({e.thesis_version_id for e in evaluations}))
        superseded_thesis_version_ids = affected_thesis_ids if group_severity is AttentionSeverity.SUPERSEDED else ()

        linked_decision_ids: set = set()
        linked_context_ids: set = set()
        for thesis_version_id in affected_thesis_ids:
            decision_ids, context_ids = decision_linkage_for_thesis_version(
                thesis_version_id, group["company_id"], human_decisions=human_decisions,
                decision_thesis_contexts=decision_thesis_contexts, as_of=as_of,
            )
            linked_decision_ids.update(decision_ids)
            linked_context_ids.update(context_ids)

        first_detected_at = min(e.recorded_at for e in evaluations)
        most_recent_change_at = max(e.recorded_at for e in evaluations)
        if group_severity is AttentionSeverity.AMBIGUOUS_EVIDENCE:
            original_event_id = original_expected_event_ids.get(representative.signal_id)
            if original_event_id is not None and resolutions is not None:
                competing = effective_resolution(original_event_id, as_of, resolutions=resolutions, mode=mode).competing_resolutions
                if competing:
                    # Finding 2 fix: this previously always read r.as_of_time regardless of mode,
                    # even though effective_resolution(..., mode=mode) just above is already
                    # correct. Same RESEARCH->as_of_time / OPERATIONAL_REPLAY->recorded_at mapping,
                    # inline (matching effective_resolution()'s own internal dispatch).
                    most_recent_change_at = max(
                        most_recent_change_at,
                        max((r.as_of_time if mode is AsOfMode.RESEARCH else r.recorded_at) for r in competing),
                    )

        context_claim_ids: tuple[str, ...] = ()
        if signal_type is ThesisWatchSignalType.CHANGE_CANDIDATE:
            context_claim_ids = linked_context_claim_ids_for_change_candidate(
                signal_id, change_candidates=change_candidates, document_derived_facts=document_derived_facts,
                as_of=as_of, mode=mode,
            )

        items.append(AttentionQueueItem(
            company_id=group["company_id"], security_id=group["security_id"],
            signal_type=signal_type, signal_id=signal_id,
            thesis_watch_evaluation_ids=tuple(sorted(e.thesis_watch_evaluation_id for e in evaluations)),
            affected_thesis_version_ids=affected_thesis_ids,
            severity=group_severity,
            reason=_reason_text(signal_type=signal_type, reason_code=representative.reason_code, severity=group_severity),
            superseded_thesis_version_ids=superseded_thesis_version_ids,
            linked_decision_ids=tuple(sorted(linked_decision_ids)),
            linked_decision_thesis_context_ids=tuple(sorted(linked_context_ids)),
            first_detected_at=first_detected_at, most_recent_change_at=most_recent_change_at,
            linked_context_claim_ids=context_claim_ids,
        ))

    def sort_key(item: AttentionQueueItem):
        # Recency only (docs/METHOD_CHANGE_RFC_ATTENTION_RESEARCH_QUEUE_SURFACING.md):
        # decision linkage is never a sort input (metadata only, via item.decision_linked/
        # linked_decision_ids), and severity is never used here either -- the four
        # sections are unranked, so cross-severity order in this flat return value is
        # deliberately not meaningful; a caller partitioning by item.severity (e.g.
        # thesis_watch.daily_brief) gets each partition already in recency order for
        # free. (signal_type.value, signal_id) is the deterministic, non-semantic tiebreak
        # for an exact most_recent_change_at tie -- never severity or decision-linkage.
        # Since the (signal_type, signal_id, severity) grouping key can now legitimately
        # produce more than one item for the same (signal_type, signal_id) pair (one per
        # category), (signal_type, signal_id) alone can genuinely tie between two DIFFERENT
        # items -- item.thesis_watch_evaluation_ids (already sorted at construction) is
        # appended as one further non-semantic, non-severity tiebreak, since it is unique
        # per item by construction (disjoint across an item's own siblings, which each hold
        # a different category's own evaluations).
        return (-item.most_recent_change_at.timestamp(), item.signal_type.value, item.signal_id, item.thesis_watch_evaluation_ids)

    return tuple(sorted(items, key=sort_key))
