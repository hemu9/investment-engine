"""Outcome & Learning V1 (project-local naming), per
docs/OUTCOME_POSTMORTEM_V1_DESIGN.md and docs/ENGINE_SPEC.md §56/§33.6.

Gap 3 (highest-priority `MUST_BUILD_BEFORE_V1` item) from
docs/OPERATIONAL_V1_COMPLETION_REVIEW.md. Six-domain classification
(§82.1): Outcome & Learning, strictly downstream of Decision &
Portfolio -- no upstream package (`research`/`underwriting`/`forecasts`/
`thesis`/`decision`/`counterfactuals`/`portfolio`) imports anything
from this package, and this package only ever reads those upstream
records by id reference, never mutates them.

One combined slice (schema + repositories only, no evaluator/
orchestration logic -- see the approved design's own §17):

    DecisionOutcome                        -- FACT/DERIVED: what
                                               actually happened by one
                                               evaluation horizon after
                                               one real HumanDecision.
                                               Natural unit:
                                               (decision_id, horizon_label).
    DecisionOutcomeRepository /
    InMemoryDecisionOutcomeRepository      -- schema + referential/PIT
                                               invariants, plus
                                               independent recomputation
                                               (never blind acceptance)
                                               of any caller-supplied
                                               return value

    PostmortemAssessment                   -- INFERENCE/JUDGMENT: a
                                               human's categorical
                                               assessment of one real,
                                               already-stored
                                               DecisionOutcome. Never
                                               inferred automatically
                                               from the outcome's own
                                               return figures.
    PostmortemAssessmentRepository /
    InMemoryPostmortemAssessmentRepository -- schema + referential
                                               invariants; at most one
                                               assessment per
                                               DecisionOutcome

Deliberately NOT implemented: any scheduler/trigger that automatically
creates a `DecisionOutcome`/`PostmortemAssessment`; any Discovery to
Research bridge or Decision to Portfolio-state linkage (the two other
`MUST_BUILD_BEFORE_V1` gaps, both untouched by this package); any
automatic PnL attribution, skill score, learned postmortem model,
portfolio optimizer, automated methodology change, or automatic thesis
reevaluation -- see the approved design's own V1 Non-Goals (§13).
"""

from investment_engine.outcomes.decision_outcome import (
    NOMINAL_HORIZON_DAYS,
    DecisionOutcome,
    DecisionOutcomeRepository,
    InMemoryDecisionOutcomeRepository,
    OutcomeHorizon,
)
from investment_engine.outcomes.postmortem import (
    AttributionStatus,
    DirectionalJudgment,
    InMemoryPostmortemAssessmentRepository,
    OutcomeQualityJudgment,
    PostmortemAssessment,
    PostmortemAssessmentRepository,
)

__all__ = [
    "NOMINAL_HORIZON_DAYS",
    "DecisionOutcome",
    "DecisionOutcomeRepository",
    "InMemoryDecisionOutcomeRepository",
    "OutcomeHorizon",
    "AttributionStatus",
    "DirectionalJudgment",
    "InMemoryPostmortemAssessmentRepository",
    "OutcomeQualityJudgment",
    "PostmortemAssessment",
    "PostmortemAssessmentRepository",
]
