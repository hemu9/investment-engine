"""`build_daily_attention_brief()`: the production-facing entry point a
future scheduled workflow can call once to get today's research agenda.

**Methodology compatibility (verified before writing this module, not
assumed).** Re-read docs/ENGINE_SPEC.md §82.9/§82.10 (Attention
architectural boundaries: "no new persisted schema, learned model, or
scoring formula") and §31 (Research Queue: candidate/next_question/
why_question_matters/evidence_needed/research_cost/decision_impact).
At the time this was first verified, no §31 implementation existed. One
now does, but only narrowly: `thesis_watch.research_queue` is a purely
derived producer scoped to three already-approved structural sources (see
"Relationship to §31 Research Queue" below). Broader §31 capabilities --
persisted queue state, a closure policy of its own, priority weighting,
and any research-cost or decision-impact vocabulary or scoring -- remain
unimplemented; scoring and learned allocation are also unauthorized
(§82.9-82.10).
Conclusion: `attention_queue()`'s existing ordering (recency only within
each unranked semantic section, with a stable, non-semantic `signal_id`
tiebreak for identical timestamps; severity and decision linkage are never
sort inputs -- docs/METHOD_CHANGE_RFC_ATTENTION_RESEARCH_QUEUE_SURFACING.md
items 1-2, and `attention_queue.py`'s own `sort_key`) is a plain tuple sort
over structural facts -- no numeric magnitude is ever computed, no
dimension is ever traded off against another via arithmetic, and the full
ordering rule is stated in one sentence and verifiable by inspection. This is categorically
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
(already shipped; never re-derived here), and (2) `next_step`, drawn
from a closed, deterministic, non-LLM vocabulary keyed only on
`AttentionSeverity` (docs/METHOD_CHANGE_RFC_ATTENTION_RESEARCH_QUEUE_SURFACING.md)
-- research-process guidance only, never buy/sell/sizing/portfolio-action
language, and `None` for `SUPERSEDED` (no generated next-step text at
all -- generating one would risk implying the issue was reviewed, which
`SUPERSEDED`'s own structural meaning explicitly forbids).

**No persisted schema.** Exactly the same discipline `attention_queue()`
itself already established (see that module's own docstring): no
repository, no `add()`, computed fresh every call.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Sequence

from investment_engine.change_discovery.change_candidate import ChangeCandidateRepository
from investment_engine.decision.decision_thesis_context import DecisionThesisContextRepository
from investment_engine.decision.human_decision import HumanDecisionRepository
from investment_engine.forecasts.expected_event_resolution import ExpectedEventResolutionRepository
from investment_engine.point_in_time.temporal import AsOfMode, require_timezone_aware
from investment_engine.research.claims import ResearchClaimRepository
from investment_engine.research.document_derived_facts import DocumentDerivedMetricFactRepository
from investment_engine.thesis.thesis_version import ThesisVersionRepository
from investment_engine.thesis.variant_perception import ThesisVariantPerceptionAssessmentRepository
from investment_engine.thesis_watch.attention_queue import (
    AttentionQueueItem,
    AttentionSeverity,
    attention_queue,
    document_derived_fact_for_change_candidate,
)
from investment_engine.thesis_watch.evaluation import ThesisWatchEvaluationRepository, ThesisWatchSignalType
from investment_engine.thesis_watch.research_queue import ResearchQuestion, research_queue

__all__ = [
    "OpenResearchItem", "DailyAttentionItem", "DailyAttentionBrief", "ContextClaimRelationship", "RenderedContextClaim",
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


class ContextClaimRelationship(Enum):
    """A small, closed, honest vocabulary -- never SUPPORTS/REFUTES
    (this module never infers semantic stance from prose). Each value
    corresponds to a relationship that already exists STRUCTURALLY on a
    real, already-persisted object; none is inferred here:

      OBSERVED_FACT_QUOTE     -- the real `research.document_derived_facts.
                                  DocumentDerivedMetricFact.grounding_claim_id`
                                  -- the exact quote the numeric change
                                  itself was extracted from.
      ATTRIBUTED_EXPLANATION  -- one of that same fact's own
                                  `attribution_claim_ids` -- a real quote
                                  the source document offers as context/
                                  explanation for the change. A CLAIM
                                  the source made, never engine-established
                                  causation (module docstring's own
                                  central semantic boundary).
      CONTRADICTING_EVIDENCE  -- reuses `research.claims.ResearchClaim.
                                  contradicting_claim_ids`, an existing,
                                  already-approved field -- surfaced only
                                  when that structural relationship
                                  already exists on one of the linked
                                  claims, never inferred fresh here."""

    OBSERVED_FACT_QUOTE = "OBSERVED_FACT_QUOTE"
    ATTRIBUTED_EXPLANATION = "ATTRIBUTED_EXPLANATION"
    CONTRADICTING_EVIDENCE = "CONTRADICTING_EVIDENCE"


@dataclass(frozen=True)
class RenderedContextClaim:
    """A real, already-persisted `ResearchClaim`, resolved for display --
    never a copy that could drift from its own source of truth (this
    dataclass carries no field `ResearchClaim` doesn't already have,
    except the relationship label itself, which is a fact ABOUT the
    link, not about the claim's own content)."""

    claim_id: str
    relationship: ContextClaimRelationship
    claim_text: str
    source_document_id: Optional[str]
    publicly_available_at: dt.datetime
    company_id: Optional[str]
    security_id: Optional[str]

    def __post_init__(self) -> None:
        require_timezone_aware("publicly_available_at", self.publicly_available_at)
        if not self.claim_text or not self.claim_text.strip():
            raise ValueError("claim_text must be a non-empty string")


@dataclass(frozen=True)
class DailyAttentionItem:
    """One `AttentionQueueItem`, enriched with brief-specific structural
    context. Every field on `queue_item` remains the single source of
    truth for company/security/signal/severity/reason/decision-linkage/
    timestamps/drill-down ids -- this wrapper never restates or
    duplicates any of it. `linked_context` is purely additive context
    surfacing (module docstring's own central task: "preserve relevant
    linked explanatory/contradictory evidence... without treating those
    explanations as established truth") -- it never feeds `queue_item.
    severity`/`reason`/ordering, which remain computed exactly as before
    by `attention_queue()` alone."""

    queue_item: AttentionQueueItem
    linked_alternative_hypothesis_ids: tuple[str, ...]
    next_step: Optional[str]
    linked_context: tuple[RenderedContextClaim, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "linked_alternative_hypothesis_ids", tuple(self.linked_alternative_hypothesis_ids))
        object.__setattr__(self, "linked_context", tuple(self.linked_context))
        # None is the only accepted "no next step" value (SUPERSEDED items) --
        # an empty/whitespace-only string is never a legitimate substitute for it.
        if self.next_step is not None and not self.next_step.strip():
            raise ValueError("next_step must be a non-empty string when present, or None")


@dataclass(frozen=True)
class DailyAttentionBrief:
    """The four unranked semantic sections
    (docs/METHOD_CHANGE_RFC_ATTENTION_RESEARCH_QUEUE_SURFACING.md),
    deliberately never flattened into one ranked list or one severity
    score, and never presented as if one category were more important
    than another. Each section preserves `attention_queue()`'s own
    deterministic (recency-first) ordering internally (a stable
    partition, never a re-sort)."""

    as_of: dt.datetime
    company_id: Optional[str]

    unresolved_trigger_items: tuple[DailyAttentionItem, ...]
    unknown_relevance_items: tuple[DailyAttentionItem, ...]
    ambiguous_evidence_items: tuple[DailyAttentionItem, ...]
    superseded_items: tuple[DailyAttentionItem, ...]
    derived_research_questions: tuple[ResearchQuestion, ...]
    open_research_items: tuple[OpenResearchItem, ...]

    def __post_init__(self) -> None:
        require_timezone_aware("as_of", self.as_of)
        object.__setattr__(self, "unresolved_trigger_items", tuple(self.unresolved_trigger_items))
        object.__setattr__(self, "unknown_relevance_items", tuple(self.unknown_relevance_items))
        object.__setattr__(self, "ambiguous_evidence_items", tuple(self.ambiguous_evidence_items))
        object.__setattr__(self, "superseded_items", tuple(self.superseded_items))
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


# Closed, deterministic, non-LLM vocabulary -- exactly one fixed string per
# AttentionSeverity, approved by the owner
# (docs/METHOD_CHANGE_RFC_ATTENTION_RESEARCH_QUEUE_SURFACING.md). Research-process
# guidance only: never buy/sell/sizing/portfolio-action language, never signal-type-
# dependent branching, never appended free text (e.g. linked-hypothesis ids) -- each
# string follows directly and only from the structural state, nothing else.
_NEXT_STEP_TEXT: dict = {
    AttentionSeverity.UNRESOLVED_TRIGGER: "Review this signal against the current thesis version.",
    AttentionSeverity.UNKNOWN_RELEVANCE: "Determine whether this signal is relevant to the thesis.",
    AttentionSeverity.AMBIGUOUS_EVIDENCE: "Review the competing resolutions of this expected event before treating it as settled.",
    # SUPERSEDED: deliberately absent -- see _next_step below.
}


def _next_step(item: AttentionQueueItem) -> Optional[str]:
    """`None` for `SUPERSEDED` -- no generated next-step text at all
    (module docstring); every other severity returns its one fixed,
    approved string from `_NEXT_STEP_TEXT`, unconditionally."""
    if item.severity is AttentionSeverity.SUPERSEDED:
        return None
    return _NEXT_STEP_TEXT[item.severity]


def _render_claim(
    claim_id: str, relationship: ContextClaimRelationship, *,
    claims: ResearchClaimRepository, company_id: str, as_of: dt.datetime, mode: AsOfMode = AsOfMode.RESEARCH,
) -> Optional[RenderedContextClaim]:
    claim = claims.get(claim_id)
    if claim is None:
        return None
    # No existing repository validates a company match for contradicting_claim_ids the way
    # supporting_evidence/counterevidence already are (evidence_extractor.py's own
    # _validate_evidence_ref) -- this module never surfaces a claim about a different
    # company as if it were context for THIS item, regardless of how it got linked.
    if claim.company_id is not None and claim.company_id != company_id:
        return None
    # PIT, mode-aware (review's own finding: this previously checked ONLY
    # publicly_available_at, regardless of mode). RESEARCH -- "what could a diligent
    # researcher have known" -- gates on publicly_available_at alone; OPERATIONAL_REPLAY --
    # "what did this engine actually know" -- gates on recorded_at, reusing the exact
    # dispatch point_in_time.temporal's own resolve_current_per_key already uses. A claim
    # this engine had not yet recorded as of `as_of` must never surface under replay, even
    # if it was already publicly available and is already sitting in the repository.
    gating_timestamp = claim.publicly_available_at if mode is AsOfMode.RESEARCH else claim.recorded_at
    if gating_timestamp > as_of:
        return None
    source_document_id = claim.supporting_evidence[0].source_id if claim.supporting_evidence else None
    return RenderedContextClaim(
        claim_id=claim.claim_id, relationship=relationship, claim_text=claim.claim_text,
        source_document_id=source_document_id, publicly_available_at=claim.publicly_available_at,
        company_id=claim.company_id, security_id=claim.security_id,
    )


def _linked_context(
    item: AttentionQueueItem, *,
    change_candidates: Optional[ChangeCandidateRepository],
    document_derived_facts: Optional[DocumentDerivedMetricFactRepository],
    claims: Optional[ResearchClaimRepository],
    as_of: dt.datetime,
    mode: AsOfMode = AsOfMode.RESEARCH,
) -> tuple[RenderedContextClaim, ...]:
    """Resolves `item.linked_context_claim_ids` into concise,
    provenance-carrying, explicitly-labeled entries -- module docstring's
    own "the Daily Attention renderer may resolve those IDs into concise
    text/provenance for display." Absent context stays absent: `()`
    whenever no repository was supplied, the signal isn't a
    `ChangeCandidate`, it has no document-derived grounding at all (an
    XBRL-sourced candidate correctly resolves to nothing here), or the
    fact/claim is not yet visible as of `as_of` under `mode`
    (`attention_queue.document_derived_fact_for_change_candidate`'s own
    mode-aware gate, and `_render_claim`'s own per-claim gate below --
    applied at both the fact join AND every individual claim, since
    `CONTRADICTING_EVIDENCE` claims can be entirely independent records
    with their own, unrelated timing)."""
    if claims is None or item.signal_type is not ThesisWatchSignalType.CHANGE_CANDIDATE:
        return ()
    fact = document_derived_fact_for_change_candidate(
        item.signal_id, change_candidates=change_candidates, document_derived_facts=document_derived_facts,
        as_of=as_of, mode=mode,
    )
    if fact is None:
        return ()

    rendered: list[RenderedContextClaim] = []
    seen_claim_ids: set = set()

    def _add(claim_id: str, relationship: ContextClaimRelationship) -> None:
        if claim_id in seen_claim_ids:
            return
        entry = _render_claim(claim_id, relationship, claims=claims, company_id=item.company_id, as_of=as_of, mode=mode)
        if entry is not None:
            rendered.append(entry)
            seen_claim_ids.add(claim_id)

    _add(fact.grounding_claim_id, ContextClaimRelationship.OBSERVED_FACT_QUOTE)
    for attribution_claim_id in fact.attribution_claim_ids:
        _add(attribution_claim_id, ContextClaimRelationship.ATTRIBUTED_EXPLANATION)

    # CONTRADICTING_EVIDENCE: reuses ResearchClaim.contradicting_claim_ids, an existing,
    # already-approved field -- surfaced only where that structural relationship already
    # exists on one of the claims already linked above, never inferred fresh here.
    already_linked_ids = tuple(seen_claim_ids)
    for claim_id in already_linked_ids:
        claim = claims.get(claim_id)
        if claim is None:
            continue
        for contradicting_id in claim.contradicting_claim_ids:
            _add(contradicting_id, ContextClaimRelationship.CONTRADICTING_EVIDENCE)

    return tuple(rendered)


def held_companies(
    as_of: dt.datetime, *, portfolio_snapshots, positions, mode: AsOfMode = AsOfMode.RESEARCH,
) -> set:
    """Company ids held per the latest `PortfolioSnapshot` PIT-valid as of
    `as_of` -- a small, shared, public helper (this module's own
    `holdings_only` use, and `orchestration.daily_input_acquisition`'s own
    identical need for universe assembly) so the two modules never
    re-derive the same structural fact two different ways (mirrors
    `thesis_watch.attention_queue.decision_linkage_for_thesis_version`'s
    own identical precedent for being made public).

    Mode-aware per docs/data_model.md §10.4, re-read directly for this
    fix rather than relying on a paraphrase: `PortfolioSnapshot` owns
    `publicly_available_at` (a research-side world-time envelope);
    `Position` carries NO `publicly_available_at` of its own, only its
    own independent `recorded_at`. §10.4's own words: "A future 'as known
    at system time T' portfolio reconstruction must independently filter
    BOTH `snapshot.recorded_at <= T` AND `position.recorded_at <= T' --
    one is never inferred from the other." Under `RESEARCH` there is no
    position-level world-time field to filter on at all, so only the
    snapshot's own `publicly_available_at` gates (unchanged prior
    behavior). Under `OPERATIONAL_REPLAY`, both the snapshot AND every
    position are independently gated on their own `recorded_at`, exactly
    as §10.4 requires -- a position recorded by this engine after `as_of`
    must not appear in an operational replay at `as_of`, even if its
    snapshot was recorded earlier."""
    if mode is AsOfMode.RESEARCH:
        snapshots = [s for s in portfolio_snapshots.all_snapshots() if s.publicly_available_at <= as_of]
    else:
        snapshots = [s for s in portfolio_snapshots.all_snapshots() if s.recorded_at <= as_of]
    if not snapshots:
        return set()
    if mode is AsOfMode.RESEARCH:
        latest = max(snapshots, key=lambda s: (s.publicly_available_at, s.portfolio_snapshot_id))
    else:
        latest = max(snapshots, key=lambda s: (s.recorded_at, s.portfolio_snapshot_id))
    snapshot_positions = positions.for_snapshot(latest.portfolio_snapshot_id)
    if mode is AsOfMode.OPERATIONAL_REPLAY:
        snapshot_positions = [p for p in snapshot_positions if p.recorded_at <= as_of]
    return {p.company_id for p in snapshot_positions}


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
    claims: Optional[ResearchClaimRepository] = None,
    change_candidates: Optional[ChangeCandidateRepository] = None,
    document_derived_facts: Optional[DocumentDerivedMetricFactRepository] = None,
) -> DailyAttentionBrief:
    """Full universe when `company_id` is `None`; a single company's
    brief otherwise; `holdings_only=True` (requires `portfolio_snapshots`/
    `positions`) additionally restricts to companies held in the latest
    `PortfolioSnapshot` PIT-valid as of `as_of` -- a plain company-scope
    filter, never a priority signal (module docstring: no portfolio-based
    priority scoring is introduced).

    `claims`/`change_candidates`/`document_derived_facts` (all optional,
    all `None` by default -- exact prior behavior, no regression):
    populate each `DailyAttentionItem.linked_context` -- context
    surfacing only, per this module's own "never treat explanations as
    established truth" boundary. NEVER read by severity/ordering/section
    assignment below, which are computed from `queue_item` exactly as
    before.

    Deterministic: for the same repository contents and `as_of`, output
    is always identical, since every step is either a pure filter, a
    stable partition, or a lookup against already-immutable records.
    """
    require_timezone_aware("as_of", as_of)

    currently_held_company_ids: Optional[set] = None
    if holdings_only:
        if portfolio_snapshots is None or positions is None:
            raise ValueError("holdings_only=True requires both portfolio_snapshots and positions to be supplied")
        currently_held_company_ids = held_companies(as_of, portfolio_snapshots=portfolio_snapshots, positions=positions, mode=mode)
        if company_id is not None:
            currently_held_company_ids &= {company_id}

    queue_items = attention_queue(
        as_of=as_of, company_id=None if holdings_only else company_id, mode=mode,
        thesis_versions=thesis_versions, thesis_watch_evaluations=thesis_watch_evaluations,
        human_decisions=human_decisions, decision_thesis_contexts=decision_thesis_contexts,
        resolutions=resolutions, original_expected_event_ids=original_expected_event_ids,
        change_candidates=change_candidates, document_derived_facts=document_derived_facts,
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

    # Four unranked sections, each a stable partition of queue_items -- preserving
    # attention_queue()'s own recency-first order within each, never re-sorted here
    # and never given a cross-section priority (docs/METHOD_CHANGE_RFC_ATTENTION_RESEARCH_QUEUE_SURFACING.md).
    unresolved_trigger: list[DailyAttentionItem] = []
    unknown_relevance: list[DailyAttentionItem] = []
    ambiguous: list[DailyAttentionItem] = []
    superseded: list[DailyAttentionItem] = []
    for item in queue_items:
        linked_hypotheses = _linked_alternative_hypothesis_ids(item, variant_perception_assessments)
        context = _linked_context(
            item, change_candidates=change_candidates, document_derived_facts=document_derived_facts,
            claims=claims, as_of=as_of, mode=mode,
        )
        wrapped = DailyAttentionItem(
            queue_item=item, linked_alternative_hypothesis_ids=linked_hypotheses,
            next_step=_next_step(item), linked_context=context,
        )
        if item.severity is AttentionSeverity.AMBIGUOUS_EVIDENCE:
            ambiguous.append(wrapped)
        elif item.severity is AttentionSeverity.SUPERSEDED:
            superseded.append(wrapped)
        elif item.severity is AttentionSeverity.UNKNOWN_RELEVANCE:
            unknown_relevance.append(wrapped)
        else:
            unresolved_trigger.append(wrapped)

    return DailyAttentionBrief(
        as_of=as_of, company_id=company_id,
        unresolved_trigger_items=tuple(unresolved_trigger),
        unknown_relevance_items=tuple(unknown_relevance),
        ambiguous_evidence_items=tuple(ambiguous),
        superseded_items=tuple(superseded),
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
            for context_claim in item.linked_context:
                lines.append(
                    f"      [{context_claim.relationship.value}, source claim, not established causation] "
                    f"{context_claim.claim_text} (claim {context_claim.claim_id}, source "
                    f"{context_claim.source_document_id}, public {context_claim.publicly_available_at.isoformat()})"
                )
            if item.next_step is not None:
                lines.append(f"      Next step: {item.next_step}")

    # Four unranked sections, rendered in a fixed, stable, purely mechanical order --
    # the order below carries no importance claim (docs/METHOD_CHANGE_RFC_ATTENTION_RESEARCH_QUEUE_SURFACING.md).
    _render_section("Unresolved Triggers", brief.unresolved_trigger_items)
    _render_section("Unknown Relevance", brief.unknown_relevance_items)
    _render_section("Evidence Ambiguity", brief.ambiguous_evidence_items)
    lines.append(f"\nOpen Research ({len(brief.derived_research_questions) + len(brief.open_research_items)})")
    for question in brief.derived_research_questions:
        lines.append(f"  - [{question.company_id}] ({question.source_type.value}) {question.question}")
        if question.decision_linked:
            lines.append(f"      Decision(s): {', '.join(question.linked_decision_ids)}")
        lines.append(f"      Evidence needed: {question.evidence_needed}")
    for research_item in brief.open_research_items:
        lines.append(f"  - [{research_item.company_id}] {research_item.candidate}: {research_item.next_question}")
    _render_section("Superseded", brief.superseded_items)
    return "\n".join(lines)
