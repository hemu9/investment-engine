"""`build_daily_attention_brief()`: the production-facing entry point a
future scheduled workflow can call once to get today's research agenda.

**Methodology compatibility (verified before writing this module, not
assumed).** Re-read docs/ENGINE_SPEC.md §82.9/§82.10 (Attention
architectural boundaries: "no new persisted schema, learned model, or
scoring formula") and §31 (Research Queue: candidate/next_question/
why_question_matters/evidence_needed/research_cost/decision_impact,
unimplemented anywhere in this codebase -- confirmed by direct search).
Conclusion: `attention_queue()`'s existing ordering (decision-linked ->
severity rank -> recency, over the closed `AttentionSeverity` vocabulary)
is a plain lexicographic tuple sort over categorical/structural facts --
no numeric magnitude is ever computed, no dimension is ever traded off
against another via arithmetic, and the full ordering rule is stated in
one sentence and verifiable by inspection. This is categorically
different from the "learned attention allocation" / "expected-value-of-
information formula" / "exploration-percentage target" §82.9 actually
names as unauthorized, all of which would compute or learn a NUMBER
representing relative importance. A sort key is not a score. This
module reuses that same ordering and introduces no new one of its own
(see `_bucket_order` below, which is a partition, not a re-ranking).
This module itself introduces NO new persisted schema either -- see
below.

**Relationship to §31 Research Queue.** A narrow, purely-derived §31
producer now exists (`thesis_watch.research_queue.research_queue()`,
scoped to three already-approved structural facts -- see that module's
own docstring for the full methodology-compatibility reasoning and the
one source it explicitly declines to generate). This module wires it in
automatically: `derived_research_questions` is populated by calling it
with the same repositories/collaborators this function already receives,
whenever `thesis_watch_evaluations` is supplied (it always is). Callers
no longer need to construct these by hand. `open_research_items` remains
a SEPARATE, plain, caller-supplied `Sequence[OpenResearchItem]` (default
empty) for externally-sourced questions this module cannot derive
itself (e.g. a genuinely open-ended research candidate with no
structural Thesis Watch/variant-perception artifact behind it yet) --
the two are never merged into one field, since they carry different
provenance guarantees (derived-and-reproducible vs. caller-asserted).
`render_daily_attention_brief()` shows both under one "Open Research"
heading for a reader, without conflating their underlying types.

**Composition, not duplication.** This entire module is a thin
re-organizer over `thesis_watch.attention_queue.attention_queue()`
(unchanged, reused verbatim) -- it adds exactly two things
`AttentionQueueItem` does not already carry: (1) `linked_alternative_hypothesis_ids`,
read via the real `ThesisVariantPerceptionAssessmentRepository.for_thesis_version()`
(already shipped; never re-derived here), and (2) `next_step`, a
deterministic, structural sentence assembled from already-typed fields
only (`AttentionSeverity`/`ThesisWatchSignalType`/whether an alternative
hypothesis is linked) -- never invented from free text, and explicitly
`"No structural next step..."` when none can be derived (the `ADDRESSED`
case), per the task's own instruction not to hallucinate one.

**No persisted schema.** Exactly the same discipline `attention_queue()`
itself already established (see that module's own docstring): no
repository, no `add()`, computed fresh every call.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import Optional, Sequence

from investment_engine.decision.decision_thesis_context import DecisionThesisContextRepository
from investment_engine.decision.human_decision import HumanDecisionRepository
from investment_engine.forecasts.expected_event_resolution import ExpectedEventResolutionRepository
from investment_engine.point_in_time.temporal import AsOfMode, require_timezone_aware
from investment_engine.thesis.thesis_version import ThesisVersionRepository
from investment_engine.thesis.variant_perception import ThesisVariantPerceptionAssessmentRepository
from investment_engine.thesis_watch.attention_queue import AttentionQueueItem, AttentionSeverity, attention_queue
from investment_engine.thesis_watch.evaluation import ThesisWatchEvaluationRepository, ThesisWatchSignalType
from investment_engine.thesis_watch.research_queue import ResearchQuestion, research_queue

__all__ = [
    "OpenResearchItem", "DailyAttentionItem", "DailyAttentionBrief",
    "build_daily_attention_brief", "render_daily_attention_brief", "held_companies",
]


@dataclass(frozen=True)
class OpenResearchItem:
    """§31's own field list, verbatim -- a plain, caller-supplied value
    object. No repository, no identity beyond what the caller supplies;
    this module never constructs one itself (module docstring)."""

    company_id: str
    security_id: Optional[str]
    candidate: str
    next_question: str
    why_question_matters: str
    evidence_needed: str
    research_cost: str
    decision_impact: str

    def __post_init__(self) -> None:
        for name, value in (
            ("candidate", self.candidate), ("next_question", self.next_question),
            ("why_question_matters", self.why_question_matters), ("evidence_needed", self.evidence_needed),
            ("research_cost", self.research_cost), ("decision_impact", self.decision_impact),
        ):
            if not value or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")


@dataclass(frozen=True)
class DailyAttentionItem:
    """One `AttentionQueueItem`, enriched with brief-specific structural
    context. Every field on `queue_item` remains the single source of
    truth for company/security/signal/severity/reason/decision-linkage/
    timestamps/drill-down ids -- this wrapper never restates or
    duplicates any of it."""

    queue_item: AttentionQueueItem
    linked_alternative_hypothesis_ids: tuple[str, ...]
    next_step: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "linked_alternative_hypothesis_ids", tuple(self.linked_alternative_hypothesis_ids))
        if not self.next_step or not self.next_step.strip():
            raise ValueError("next_step must be a non-empty string")


@dataclass(frozen=True)
class DailyAttentionBrief:
    """The four conceptually-separate sections the task requires,
    deliberately never flattened into one ranked list or one severity
    score. Each section preserves `attention_queue()`'s own deterministic
    ordering internally (a stable partition, never a re-sort)."""

    as_of: dt.datetime
    company_id: Optional[str]

    thesis_or_decision_items: tuple[DailyAttentionItem, ...]
    ambiguous_evidence_items: tuple[DailyAttentionItem, ...]
    addressed_items: tuple[DailyAttentionItem, ...]
    derived_research_questions: tuple[ResearchQuestion, ...]
    open_research_items: tuple[OpenResearchItem, ...]

    def __post_init__(self) -> None:
        require_timezone_aware("as_of", self.as_of)
        object.__setattr__(self, "thesis_or_decision_items", tuple(self.thesis_or_decision_items))
        object.__setattr__(self, "ambiguous_evidence_items", tuple(self.ambiguous_evidence_items))
        object.__setattr__(self, "addressed_items", tuple(self.addressed_items))
        object.__setattr__(self, "derived_research_questions", tuple(self.derived_research_questions))
        object.__setattr__(self, "open_research_items", tuple(self.open_research_items))


def _linked_alternative_hypothesis_ids(
    item: AttentionQueueItem, variant_perception_assessments: Optional[ThesisVariantPerceptionAssessmentRepository],
) -> tuple[str, ...]:
    if variant_perception_assessments is None:
        return ()
    hypothesis_ids: set = set()
    for thesis_version_id in item.affected_thesis_version_ids:
        for assessment in variant_perception_assessments.for_thesis_version(thesis_version_id):
            hypothesis_ids.update(r.alternative_hypothesis_id for r in assessment.alternative_relationships)
    return tuple(sorted(hypothesis_ids))


def _next_step(item: AttentionQueueItem, linked_alternative_hypothesis_ids: tuple[str, ...]) -> str:
    if item.severity is AttentionSeverity.ADDRESSED:
        return "No structural next step -- a newer ThesisVersion already exists in this thesis's own lineage."
    if item.severity is AttentionSeverity.AMBIGUOUS_EVIDENCE:
        base = "Inspect the conflicting ExpectedEvent resolution evidence before treating this signal as settled."
    elif item.severity is AttentionSeverity.UNKNOWN_RELEVANCE:
        base = "Investigate why this signal's relevance to the thesis could not be established deterministically."
    elif item.signal_type is ThesisWatchSignalType.CHANGE_CANDIDATE:
        base = "Inspect the new ChangeCandidate and reassess the thesis's causal grounding in light of it."
    else:
        base = "Reassess the thesis's operating assumptions in light of the resolved expected event."
    if linked_alternative_hypothesis_ids:
        base += f" Compare the new evidence against AlternativeHypothesis {', '.join(linked_alternative_hypothesis_ids)}."
    return base


def held_companies(
    as_of: dt.datetime, *, portfolio_snapshots, positions,
) -> set:
    """Company ids held per the latest `PortfolioSnapshot` PIT-valid as of
    `as_of` -- a small, shared, public helper (this module's own
    `holdings_only` use, and `orchestration.daily_input_acquisition`'s own
    identical need for universe assembly) so the two modules never
    re-derive the same structural fact two different ways (mirrors
    `thesis_watch.attention_queue.decision_linkage_for_thesis_version`'s
    own identical precedent for being made public)."""
    snapshots = [s for s in portfolio_snapshots.all_snapshots() if s.publicly_available_at <= as_of]
    if not snapshots:
        return set()
    latest = max(snapshots, key=lambda s: (s.publicly_available_at, s.portfolio_snapshot_id))
    return {p.company_id for p in positions.for_snapshot(latest.portfolio_snapshot_id)}


def build_daily_attention_brief(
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
    variant_perception_assessments: Optional[ThesisVariantPerceptionAssessmentRepository] = None,
    open_research_items: Sequence[OpenResearchItem] = (),
    holdings_only: bool = False,
    portfolio_snapshots=None,
    positions=None,
) -> DailyAttentionBrief:
    """Full universe when `company_id` is `None`; a single company's
    brief otherwise; `holdings_only=True` (requires `portfolio_snapshots`/
    `positions`) additionally restricts to companies held in the latest
    `PortfolioSnapshot` PIT-valid as of `as_of` -- a plain company-scope
    filter, never a priority signal (module docstring: no portfolio-based
    priority scoring is introduced).

    Deterministic: for the same repository contents and `as_of`, output
    is always identical, since every step is either a pure filter, a
    stable partition, or a lookup against already-immutable records.
    """
    require_timezone_aware("as_of", as_of)

    currently_held_company_ids: Optional[set] = None
    if holdings_only:
        if portfolio_snapshots is None or positions is None:
            raise ValueError("holdings_only=True requires both portfolio_snapshots and positions to be supplied")
        currently_held_company_ids = held_companies(as_of, portfolio_snapshots=portfolio_snapshots, positions=positions)
        if company_id is not None:
            currently_held_company_ids &= {company_id}

    queue_items = attention_queue(
        as_of=as_of, company_id=None if holdings_only else company_id, mode=mode,
        thesis_versions=thesis_versions, thesis_watch_evaluations=thesis_watch_evaluations,
        human_decisions=human_decisions, decision_thesis_contexts=decision_thesis_contexts,
        resolutions=resolutions, original_expected_event_ids=original_expected_event_ids,
    )
    if holdings_only:
        queue_items = tuple(i for i in queue_items if i.company_id in currently_held_company_ids)

    derived_questions = research_queue(
        as_of=as_of, company_id=None if holdings_only else company_id, mode=mode,
        thesis_versions=thesis_versions, thesis_watch_evaluations=thesis_watch_evaluations,
        human_decisions=human_decisions, decision_thesis_contexts=decision_thesis_contexts,
        resolutions=resolutions, original_expected_event_ids=original_expected_event_ids,
        variant_perception_assessments=variant_perception_assessments,
    )
    if holdings_only:
        derived_questions = tuple(q for q in derived_questions if q.company_id in currently_held_company_ids)

    thesis_or_decision: list[DailyAttentionItem] = []
    ambiguous: list[DailyAttentionItem] = []
    addressed: list[DailyAttentionItem] = []
    for item in queue_items:
        linked_hypotheses = _linked_alternative_hypothesis_ids(item, variant_perception_assessments)
        wrapped = DailyAttentionItem(
            queue_item=item, linked_alternative_hypothesis_ids=linked_hypotheses,
            next_step=_next_step(item, linked_hypotheses),
        )
        if item.severity is AttentionSeverity.AMBIGUOUS_EVIDENCE:
            ambiguous.append(wrapped)
        elif item.severity is AttentionSeverity.ADDRESSED:
            addressed.append(wrapped)
        else:
            thesis_or_decision.append(wrapped)

    return DailyAttentionBrief(
        as_of=as_of, company_id=company_id,
        thesis_or_decision_items=tuple(thesis_or_decision),
        ambiguous_evidence_items=tuple(ambiguous),
        addressed_items=tuple(addressed),
        derived_research_questions=derived_questions,
        open_research_items=tuple(open_research_items),
    )


def render_daily_attention_brief(brief: DailyAttentionBrief) -> str:
    """A plain, deterministic text rendering of the structured brief --
    formatting only, never additional reasoning or content the brief
    itself does not already carry."""
    lines = [f"Daily Attention Brief -- as of {brief.as_of.isoformat()}"]
    if brief.company_id is not None:
        lines.append(f"Scope: {brief.company_id}")

    def _render_section(title: str, items: tuple[DailyAttentionItem, ...]) -> None:
        lines.append(f"\n{title} ({len(items)})")
        for item in items:
            q = item.queue_item
            lines.append(f"  - [{q.company_id}] {q.signal_type.value} {q.signal_id}: {q.reason}")
            if q.decision_linked:
                lines.append(f"      Decision(s): {', '.join(q.linked_decision_ids)}")
            if item.linked_alternative_hypothesis_ids:
                lines.append(f"      AlternativeHypothesis: {', '.join(item.linked_alternative_hypothesis_ids)}")
            lines.append(f"      Next step: {item.next_step}")

    _render_section("Thesis / Decision Attention", brief.thesis_or_decision_items)
    _render_section("Evidence Ambiguity", brief.ambiguous_evidence_items)
    lines.append(f"\nOpen Research ({len(brief.derived_research_questions) + len(brief.open_research_items)})")
    for question in brief.derived_research_questions:
        lines.append(f"  - [{question.company_id}] ({question.source_type.value}) {question.question}")
        if question.decision_linked:
            lines.append(f"      Decision(s): {', '.join(question.linked_decision_ids)}")
        lines.append(f"      Evidence needed: {question.evidence_needed}")
    for research_item in brief.open_research_items:
        lines.append(f"  - [{research_item.company_id}] {research_item.candidate}: {research_item.next_question}")
    _render_section("Already Addressed", brief.addressed_items)
    return "\n".join(lines)
