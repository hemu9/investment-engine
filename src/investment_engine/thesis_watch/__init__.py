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

Deliberately NOT implemented, and why (see evaluation.py's own module
docstring for full detail): any caller integration with
`discovery_engine.py`; any ThesisVersion current/open-version selection
(a confirmed, separate design gap -- docs/THESIS_WATCH_EVALUATION_DESIGN.md
§10); any Attention/`AnalysisTask`/CognitionAssignment/portfolio/LLM
component; `for_thesis_version()`/`for_signal()` query methods (no real
caller needs one yet).
"""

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

__all__ = [
    "InMemoryThesisWatchEvaluationRepository",
    "ThesisWatchEvaluation",
    "ThesisWatchEvaluationRepository",
    "ThesisWatchOutcome",
    "ThesisWatchReasonCode",
    "ThesisWatchSignalType",
    "evaluate_change_candidate",
    "evaluate_expected_event",
    "record_change_candidate_evaluation",
    "record_expected_event_evaluation",
]
