"""Thesis Watch V1 trigger/materiality gate, per docs/ENGINE_SPEC.md
§46.1 and docs/THESIS_WATCH_EVALUATION_DESIGN.md.

A deterministic gate deciding whether an already-upstream-qualified
signal (a `PROMOTED` `ChangeCandidate`, or a resolved `ExpectedEvent`)
is relevant to a specific, already-open, immutable `ThesisVersion`.

    ThesisWatchSignalType                     -- CHANGE_CANDIDATE |
                                                  EXPECTED_EVENT
    ThesisWatchOutcome                        -- TRIGGER_REEVALUATION |
                                                  NO_TRIGGER |
                                                  UNKNOWN_RELEVANCE
    ThesisWatchReasonCode                     -- the seven-member,
                                                  per-branch audit
                                                  vocabulary
    ThesisWatchEvaluation                     -- one permanent,
                                                  immutable evaluation
                                                  record
    ThesisWatchEvaluationRepository /
    InMemoryThesisWatchEvaluationRepository   -- add(evaluation)/
                                                  get(id) only; enforces
                                                  referential integrity,
                                                  composite-key
                                                  idempotency, and PIT
                                                  ordering

    evaluate_change_candidate /
    evaluate_expected_event                   -- pure, deterministic
                                                  decision functions; no
                                                  LLM, no learned model,
                                                  no confidence score,
                                                  no I/O beyond the
                                                  read-only repository
                                                  lookups needed to
                                                  resolve the causal-
                                                  grounding chain
    record_change_candidate_evaluation /
    record_expected_event_evaluation          -- thin persistence
                                                  wrappers over the
                                                  repository above
    select_current_thesis_heads               -- derives CURRENT
                                                  STRUCTURAL HEAD(s)
                                                  only, never OPEN/LIVE
                                                  status (see
                                                  head_selection.py's
                                                  own module docstring
                                                  and
                                                  docs/THESIS_VERSION_SELECTION_DESIGN.md)
    ThesisWatchPromotionIntegration            -- Slice C
                                                  (ChangeCandidate path
                                                  only): wires a
                                                  PROMOTED
                                                  ChangeCandidate to
                                                  every current
                                                  structural head via
                                                  the two functions
                                                  above, idempotently
    ThesisWatchResolutionIntegration            -- Slice D (ExpectedEvent
                                                  path): wires a real,
                                                  non-UNKNOWN
                                                  `investment_engine.
                                                  forecasts.expected_event_resolution.
                                                  ExpectedEventResolution`
                                                  to every current
                                                  structural head whose
                                                  own `scenario_set_id`
                                                  matches, via the same
                                                  two functions above,
                                                  idempotently -- the
                                                  upstream resolution
                                                  mechanism this slice
                                                  was previously blocked
                                                  on now exists
                                                  (`forecasts.
                                                  expected_event_resolution`)

Deliberately NOT implemented, and why (see each module's own docstring
for full detail): `discovery_engine.py` is not modified by this
package -- `ThesisWatchPromotionIntegration`/`ThesisWatchResolutionIntegration`
are optional collaborators a caller may wire in, not something this
package injects itself; any thesis lifecycle/open-closed state (a
confirmed, separate design gap --
docs/THESIS_VERSION_SELECTION_DESIGN.md §5/§14 -- deliberately not
filled in with `is_active`/`is_open`/`closed_at` or similar); any
Attention/`AnalysisTask`/CognitionAssignment/portfolio/LLM component;
`for_thesis_version()` query method on the repository (no real caller
needs one yet); any broadening of §46.1's own signal universe or
output vocabulary (unchanged, still exactly ChangeCandidate/ExpectedEvent
and TRIGGER_REEVALUATION/NO_TRIGGER/UNKNOWN_RELEVANCE).
"""

from investment_engine.thesis_watch.caller_integration import ThesisWatchPromotionIntegration
from investment_engine.thesis_watch.evaluation import (
    InMemoryThesisWatchEvaluationRepository,
    ThesisWatchEvaluation,
    ThesisWatchEvaluationRepository,
    ThesisWatchOutcome,
    ThesisWatchReasonCode,
    ThesisWatchSignalType,
    evaluate_change_candidate,
    evaluate_expected_event,
    record_change_candidate_evaluation,
    record_expected_event_evaluation,
)
from investment_engine.thesis_watch.head_selection import select_current_thesis_heads
from investment_engine.thesis_watch.resolution_integration import ThesisWatchResolutionIntegration
from investment_engine.thesis_watch.review_service import ExpectedEventResolutionOutcome, ExpectedEventReviewService
from investment_engine.thesis_watch.attention_queue import (
    AttentionQueueItem,
    AttentionSeverity,
    attention_queue,
    decision_linkage_for_thesis_version,
)
from investment_engine.thesis_watch.research_queue import ResearchQuestion, ResearchQuestionSourceType, research_queue
from investment_engine.thesis_watch.daily_brief import (
    DailyAttentionBrief,
    DailyAttentionItem,
    OpenResearchItem,
    build_daily_attention_brief,
    render_daily_attention_brief,
)

__all__ = [
    "InMemoryThesisWatchEvaluationRepository",
    "ThesisWatchEvaluation",
    "ThesisWatchEvaluationRepository",
    "ThesisWatchOutcome",
    "ThesisWatchReasonCode",
    "ThesisWatchSignalType",
    "ThesisWatchPromotionIntegration",
    "ThesisWatchResolutionIntegration",
    "ExpectedEventReviewService",
    "ExpectedEventResolutionOutcome",
    "evaluate_change_candidate",
    "evaluate_expected_event",
    "record_change_candidate_evaluation",
    "record_expected_event_evaluation",
    "select_current_thesis_heads",
    "AttentionSeverity",
    "AttentionQueueItem",
    "attention_queue",
    "decision_linkage_for_thesis_version",
    "ResearchQuestionSourceType",
    "ResearchQuestion",
    "research_queue",
    "OpenResearchItem",
    "DailyAttentionItem",
    "DailyAttentionBrief",
    "build_daily_attention_brief",
    "render_daily_attention_brief",
]
