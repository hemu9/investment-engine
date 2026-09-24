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

Deliberately NOT implemented, and why (see evaluation.py's own module
docstring for full detail): the deterministic evaluator functions
(`evaluate_change_candidate`/`evaluate_expected_event`, a separate
addition to this module); any caller integration with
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
)

__all__ = [
    "InMemoryThesisWatchEvaluationRepository",
    "ThesisWatchEvaluation",
    "ThesisWatchEvaluationRepository",
    "ThesisWatchOutcome",
    "ThesisWatchReasonCode",
    "ThesisWatchSignalType",
]
