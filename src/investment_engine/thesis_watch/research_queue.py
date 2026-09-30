"""`research_queue()`: a purely-derived §31 Research Queue producer.

**§31, read in full before writing this module.** `docs/ENGINE_SPEC.md`
§31 gives a field list (`candidate`/`next_question`/`why_question_matters`/
`evidence_needed`/`research_cost`/`decision_impact`) and exactly one
worked example. It says nothing about persistence, closure, ordering, or
deduplication -- confirmed by direct search, no implementation of it
exists anywhere in this codebase.

**Scope decision, made explicitly rather than either inventing
everything or refusing the whole task.** §31's own base text is, if
anything, THINNER than §46 Thesis Watch's own base text was before its
dedicated §46.1 RFC (which had a 16-category monitored-variable list and
a full trigger-flow diagram, and still required its own RFC to decide
"the one genuinely hard step": which signal counts as relevant enough).
By that same standard, INVENTING a new judgment about which structural
gaps are important enough to raise, a new closure policy, or a new
cross-dimension priority weighting would be exactly the kind of
methodology invention this codebase's governance history gates behind
an RFC. This module does NOT do that. It is scoped to the narrow,
already-authorized subset of the task: mechanically surfacing structural
facts §31-relevant callers already need, using ONLY vocabulary and
relationships already approved elsewhere (`AttentionSeverity`'s own
`UNKNOWN_RELEVANCE`/`AMBIGUOUS_EVIDENCE` classifications, and
`ThesisVariantPerceptionAssessment.unaddressed_alternative_hypothesis_ids`,
itself already an approved, stored field). No new investment-relevance
judgment is made anywhere in this module that was not already made by
`attention_queue()` or `ThesisVariantPerceptionAssessment` itself.

**One source explicitly declined, and why.** The task's own candidate
list includes "a hypothesis depends on assumption A but no supporting
evidence exists" and "the hypothesis has falsifier F but no evidence has
evaluated it." Direct inspection of `AlternativeHypothesis`
(`research/alternative_hypothesis.py`) confirms `required_assumptions`/
`expected_observable_consequences`/`falsifiers` are plain, unstructured
string tuples with NO per-item linkage to
`supporting_evidence_claim_ids`/`contradicting_evidence_claim_ids` --
those citations exist only at the whole-hypothesis level. There is
structurally no way to determine "does assumption A specifically have
evidence" versus "does the hypothesis as a whole have any evidence at
all" -- the first is what a genuinely useful question would need, and
the schema cannot support it today. Generating a per-assumption/
per-falsifier question anyway would mean guessing from free text
(exactly what the task's own instruction forbids: "Do not hallucinate a
research task from prose if the underlying structures do not support
one"). This module does NOT generate this source. Adding a per-item
evidence-linkage field to `AlternativeHypothesis` would be new schema on
an already-shipped Phase 5 object and is out of this slice's scope.

**Stored vs. derived: derived.** §31 authorizes no persisted schema
(gives none at all), so this module introduces none -- the same
discipline `attention_queue()`/`daily_brief.py` already established.
`ResearchQuestion` is a transient return value, never given a
repository.

**Three source types, all already-approved facts, never re-judged:**

    UNADDRESSED_ALTERNATIVE_HYPOTHESIS -- a `ThesisVariantPerceptionAssessment`
        explicitly leaves an `AlternativeHypothesis` in its own
        `unaddressed_alternative_hypothesis_ids` (an existing,
        already-approved field -- never a new judgment).
    AMBIGUOUS_EXPECTED_EVENT_RESOLUTION -- reused directly from
        `attention_queue()`'s own `AttentionSeverity.AMBIGUOUS_EVIDENCE`
        classification (composition, not re-derivation).
    UNKNOWN_THESIS_WATCH_RELEVANCE -- reused directly from
        `attention_queue()`'s own `AttentionSeverity.UNKNOWN_RELEVANCE`
        classification.

**Closure, structural only.** A question is open iff the fact that
generated it still holds as of the query's own `as_of`:

    UNADDRESSED_ALTERNATIVE_HYPOTHESIS -- open iff the thesis version is
        still a CURRENT STRUCTURAL HEAD (`select_current_thesis_heads`,
        reused verbatim, same as `attention_queue()`'s own `ADDRESSED`
        check) AND the most recent `ThesisVariantPerceptionAssessment`
        (PIT-valid as of `as_of`) that mentions this hypothesis at all
        still lists it as unaddressed (a LATER assessment classifying it
        closes the question -- multiple assessments per thesis version
        are legitimately allowed, per that repository's own lack of a
        uniqueness constraint on `thesis_version_id`).
    AMBIGUOUS_EXPECTED_EVENT_RESOLUTION / UNKNOWN_THESIS_WATCH_RELEVANCE
        -- open iff `attention_queue()`'s own re-derived-fresh
        classification, as of the SAME `as_of`, still says so. Since
        `attention_queue()` is itself always re-computed, this is
        automatically PIT-correct with zero extra bookkeeping.

**Closure of an `AMBIGUOUS_EXPECTED_EVENT_RESOLUTION` question via
lineage convergence itself.** `forecasts.expected_event_resolution.
ExpectedEventResolution.supersedes_resolution_ids` is a tuple (the
"Fix the resolution-lineage limitation" task made it multi-parent,
replacing the original singular `supersedes_resolution_id` field): a
single new resolution can now explicitly cite two or more competing
heads at once and converge them into one authoritative state. Once such
a convergence resolution becomes PIT-visible, `attention_queue()`'s own
fresh re-read of `effective_resolution()` reports `RESOLVED`, this
module's own `AMBIGUOUS_EXPECTED_EVENT_RESOLUTION` question source stops
matching, and the question closes automatically -- no closure logic
specific to this source was added; it falls out of composing
`attention_queue()`'s own already-correct re-derivation. The other
closure path this module also supports, unchanged: the affected
`ThesisVersion` itself being superseded by a newer one, exactly
`attention_queue()`'s own `SUPERSEDED` mechanism.

**Ordering: recency only, source types unranked** (revised per
docs/METHOD_CHANGE_RFC_ATTENTION_RESEARCH_QUEUE_SURFACING.md, applying
the same methodology `attention_queue()` itself implements) -- most
recent change first, with a stable, non-semantic `(source_type,
source_artifact_ids)` tiebreak for an exact timestamp tie. Decision
linkage (`ResearchQuestion.decision_linked`) is surfaced as metadata
only and is never a sort input. No source type is treated as more
urgent than another.

**Deduplication.** Identity is `(company_id, source_type,
affected_thesis_version_id, the specific hypothesis_id/signal_id)` --
the same one underlying artifact never produces two questions."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.decision.decision_thesis_context import DecisionThesisContextRepository
from investment_engine.decision.human_decision import HumanDecisionRepository
from investment_engine.forecasts.expected_event_resolution import EffectiveResolutionStatus, ExpectedEventResolutionRepository, effective_resolution
from investment_engine.point_in_time.temporal import AsOfMode, require_timezone_aware
from investment_engine.thesis.thesis_version import ThesisVersionRepository
from investment_engine.thesis.variant_perception import ThesisVariantPerceptionAssessmentRepository
from investment_engine.thesis_watch.attention_queue import AttentionSeverity, decision_linkage_for_thesis_version, attention_queue
from investment_engine.thesis_watch.evaluation import ThesisWatchEvaluationRepository, ThesisWatchSignalType
from investment_engine.thesis_watch.head_selection import select_current_thesis_heads, thesis_version_timestamp_for_mode

__all__ = ["ResearchQuestionSourceType", "ResearchQuestion", "research_queue"]


class ResearchQuestionSourceType(Enum):
    """Closed, small vocabulary of three UNRANKED source types -- never a
    numeric score, and never a cross-source importance claim (per
    docs/METHOD_CHANGE_RFC_ATTENTION_RESEARCH_QUEUE_SURFACING.md, the
    same "unranked categories" methodology applied to attention_queue()'s
    own `AttentionSeverity`). See module docstring for exactly why each
    of these three, and only these three, is authorized."""

    UNKNOWN_THESIS_WATCH_RELEVANCE = "UNKNOWN_THESIS_WATCH_RELEVANCE"
    AMBIGUOUS_EXPECTED_EVENT_RESOLUTION = "AMBIGUOUS_EXPECTED_EVENT_RESOLUTION"
    UNADDRESSED_ALTERNATIVE_HYPOTHESIS = "UNADDRESSED_ALTERNATIVE_HYPOTHESIS"


@dataclass(frozen=True)
class ResearchQuestion:
    """§31's own field list (`candidate`->`question`, `why_question_matters`
    ->`why_it_matters`, `evidence_needed`, kept verbatim where §31 named
    them; `research_cost`/`decision_impact` are free text since §31 gives
    no vocabulary for either and this module does not invent one --
    `decision_impact` is instead represented structurally via
    `linked_decision_ids`/`linked_decision_thesis_context_ids`, which
    says WHETHER a live decision depends on this, never a magnitude of
    "how much"). Always fully populated; `is_open` is `True` for every
    instance `research_queue()` returns (closed questions are filtered
    out, never returned with `is_open=False`) -- the field exists so the
    contract is self-documenting even though this module's own query
    function only ever returns open ones today."""

    company_id: str
    security_id: Optional[str]

    source_type: ResearchQuestionSourceType
    question: str
    why_it_matters: str
    evidence_needed: str

    affected_thesis_version_id: Optional[str]
    related_alternative_hypothesis_id: Optional[str]
    related_expected_event_id: Optional[str]

    source_artifact_ids: tuple[str, ...]
    linked_decision_ids: tuple[str, ...]
    linked_decision_thesis_context_ids: tuple[str, ...]

    is_open: bool

    first_detected_at: dt.datetime
    most_recent_change_at: dt.datetime

    def __post_init__(self) -> None:
        require_timezone_aware("first_detected_at", self.first_detected_at)
        require_timezone_aware("most_recent_change_at", self.most_recent_change_at)
        object.__setattr__(self, "source_artifact_ids", tuple(self.source_artifact_ids))
        object.__setattr__(self, "linked_decision_ids", tuple(self.linked_decision_ids))
        object.__setattr__(self, "linked_decision_thesis_context_ids", tuple(self.linked_decision_thesis_context_ids))
        for name, value in (
            ("question", self.question), ("why_it_matters", self.why_it_matters), ("evidence_needed", self.evidence_needed),
        ):
            if not value or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")

    @property
    def decision_linked(self) -> bool:
        return bool(self.linked_decision_ids)


def _latest_mention_is_unaddressed(
    thesis_version_id: str, hypothesis_id: str, *, variant_perception_assessments: ThesisVariantPerceptionAssessmentRepository,
    as_of: dt.datetime,
) -> tuple[bool, Optional[str], Optional[dt.datetime]]:
    """Among every `ThesisVariantPerceptionAssessment` on file for this
    thesis version, PIT-valid as of `as_of`, that mentions `hypothesis_id`
    at all (classified OR unaddressed), returns whether the MOST RECENT
    such mention still leaves it unaddressed, plus that assessment's own
    id/`as_of_time` -- a later assessment classifying it closes the
    question (module docstring)."""
    assessments = [
        a for a in variant_perception_assessments.for_thesis_version(thesis_version_id)
        if a.as_of_time <= as_of
    ]
    mentioning = [
        a for a in assessments
        if hypothesis_id in a.unaddressed_alternative_hypothesis_ids
        or any(r.alternative_hypothesis_id == hypothesis_id for r in a.alternative_relationships)
    ]
    if not mentioning:
        return False, None, None
    latest = max(mentioning, key=lambda a: (a.as_of_time, a.assessment_id))
    return hypothesis_id in latest.unaddressed_alternative_hypothesis_ids, latest.assessment_id, latest.as_of_time


def research_queue(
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
) -> tuple[ResearchQuestion, ...]:
    """Full current queue when `company_id` is `None`; a single
    company's otherwise. Deterministic ordering: most recent change
    first, source types unranked -- see module docstring. Only OPEN
    questions are returned."""
    require_timezone_aware("as_of", as_of)

    questions: list[ResearchQuestion] = []

    # Sources 1/2: reuse attention_queue()'s own already-derived classification directly.
    queue_items = attention_queue(
        as_of=as_of, company_id=company_id, mode=mode,
        thesis_versions=thesis_versions, thesis_watch_evaluations=thesis_watch_evaluations,
        human_decisions=human_decisions, decision_thesis_contexts=decision_thesis_contexts,
        resolutions=resolutions, original_expected_event_ids=original_expected_event_ids,
    )
    original_expected_event_ids = original_expected_event_ids or {}
    for item in queue_items:
        if item.severity is AttentionSeverity.UNKNOWN_RELEVANCE:
            questions.append(ResearchQuestion(
                company_id=item.company_id, security_id=item.security_id,
                source_type=ResearchQuestionSourceType.UNKNOWN_THESIS_WATCH_RELEVANCE,
                question=(
                    f"What missing relationship/evidence determines whether {item.signal_type.value} "
                    f"{item.signal_id} affects ThesisVersion(s) {', '.join(item.affected_thesis_version_ids)}?"
                ),
                why_it_matters=item.reason,
                evidence_needed="A resolvable causal-grounding chain (a CausalAnalysis whose change_candidate_id "
                                "links to a real ChangeCandidate) that lets Thesis Watch's deterministic relevance "
                                "rule evaluate this signal.",
                affected_thesis_version_id=item.affected_thesis_version_ids[0] if item.affected_thesis_version_ids else None,
                related_alternative_hypothesis_id=None,
                related_expected_event_id=original_expected_event_ids.get(item.signal_id) if item.signal_type is ThesisWatchSignalType.EXPECTED_EVENT else None,
                source_artifact_ids=item.thesis_watch_evaluation_ids,
                linked_decision_ids=item.linked_decision_ids, linked_decision_thesis_context_ids=item.linked_decision_thesis_context_ids,
                is_open=True, first_detected_at=item.first_detected_at, most_recent_change_at=item.most_recent_change_at,
            ))
        elif item.severity is AttentionSeverity.AMBIGUOUS_EVIDENCE:
            original_event_id = original_expected_event_ids.get(item.signal_id)
            questions.append(ResearchQuestion(
                company_id=item.company_id, security_id=item.security_id,
                source_type=ResearchQuestionSourceType.AMBIGUOUS_EXPECTED_EVENT_RESOLUTION,
                question=(
                    f"Which evidence resolves the contradiction between the competing resolutions of "
                    f"ExpectedEvent {original_event_id or item.signal_id}?"
                ),
                why_it_matters=item.reason,
                evidence_needed="Evidence that either supersedes every competing resolution branch or otherwise "
                                "establishes which branch reflects reality.",
                affected_thesis_version_id=item.affected_thesis_version_ids[0] if item.affected_thesis_version_ids else None,
                related_alternative_hypothesis_id=None, related_expected_event_id=original_event_id,
                source_artifact_ids=item.thesis_watch_evaluation_ids,
                linked_decision_ids=item.linked_decision_ids, linked_decision_thesis_context_ids=item.linked_decision_thesis_context_ids,
                is_open=True, first_detected_at=item.first_detected_at, most_recent_change_at=item.most_recent_change_at,
            ))

    # Source 3: unaddressed AlternativeHypothesis -- attention_queue() has no concept of this; derived independently here.
    if variant_perception_assessments is not None:
        company_ids = [company_id] if company_id is not None else sorted({
            tv.company_id for tv in thesis_versions.all()
            if thesis_version_timestamp_for_mode(tv, mode) <= as_of
        })
        for cid in company_ids:
            all_versions = [
                tv for tv in thesis_versions.for_company(cid)
                if thesis_version_timestamp_for_mode(tv, mode) <= as_of
            ]
            security_ids = sorted({tv.security_id for tv in all_versions if tv.security_id is not None}) or [None]
            current_head_ids: set = set()
            for sec_id in security_ids:
                heads = select_current_thesis_heads(thesis_versions, company_id=cid, security_id=sec_id, as_of=as_of, mode=mode)
                current_head_ids.update(h.thesis_version_id for h in heads)

            for tv in all_versions:
                if tv.thesis_version_id not in current_head_ids:
                    continue
                assessments = [a for a in variant_perception_assessments.for_thesis_version(tv.thesis_version_id) if a.as_of_time <= as_of]
                candidate_hypothesis_ids: set = set()
                for a in assessments:
                    candidate_hypothesis_ids.update(a.unaddressed_alternative_hypothesis_ids)
                for hypothesis_id in sorted(candidate_hypothesis_ids):
                    still_unaddressed, assessment_id, mention_as_of = _latest_mention_is_unaddressed(
                        tv.thesis_version_id, hypothesis_id, variant_perception_assessments=variant_perception_assessments, as_of=as_of,
                    )
                    if not still_unaddressed:
                        continue
                    decision_ids, context_ids = decision_linkage_for_thesis_version(
                        tv.thesis_version_id, cid, human_decisions=human_decisions,
                        decision_thesis_contexts=decision_thesis_contexts, as_of=as_of,
                    )
                    questions.append(ResearchQuestion(
                        company_id=cid, security_id=tv.security_id,
                        source_type=ResearchQuestionSourceType.UNADDRESSED_ALTERNATIVE_HYPOTHESIS,
                        question=f"What evidence determines whether AlternativeHypothesis {hypothesis_id} is relevant to ThesisVersion {tv.thesis_version_id}?",
                        why_it_matters="This alternative hypothesis was explicitly left unaddressed in the most recent variant-perception assessment of this thesis.",
                        evidence_needed="Evidence classifying this hypothesis's relationship to the thesis "
                                        "(ALIGNED/PARTIAL_OVERLAP/CONFLICTS/CONSIDERED_NOT_RELEVANT), recorded via "
                                        "a new ThesisVariantPerceptionAssessment.",
                        affected_thesis_version_id=tv.thesis_version_id, related_alternative_hypothesis_id=hypothesis_id,
                        related_expected_event_id=None, source_artifact_ids=(assessment_id,) if assessment_id else (),
                        linked_decision_ids=decision_ids, linked_decision_thesis_context_ids=context_ids,
                        is_open=True, first_detected_at=mention_as_of, most_recent_change_at=mention_as_of,
                    ))

    def sort_key(q: ResearchQuestion):
        # Recency only; source types are unranked and decision linkage is
        # metadata only (module docstring) -- neither is a sort input here.
        return (-q.most_recent_change_at.timestamp(), q.source_type.value, tuple(sorted(q.source_artifact_ids)))

    return tuple(sorted(questions, key=sort_key))
