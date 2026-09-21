"""Decision Discipline / Human Decision (project-local naming), per
docs/ENGINE_SPEC.md §40-41 and docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md.

No canonical ENGINE_SPEC.md roadmap phase number is assigned or
renamed by this work -- see the design doc §0 for the documented,
unresolved conflict between ENGINE_SPEC.md's own canonical phase
numbering and docs/IMPLEMENTATION_PLAN.md's architecture diagram.

Slice 1 implements:

    DecisionAction                       -- §41's closed, verbatim taxonomy
    DecisionExecutionContext              -- §9.3/§81.3's decision-and-
                                             execution-context field group
                                             (added in the pre-merge
                                             consistency correction; see
                                             docs/DECISION_DISCIPLINE_CHECKPOINT.md)
    HumanDecision                        -- the frozen, append-only record
    HumanDecisionRepository /
    InMemoryHumanDecisionRepository      -- schema + referential/PIT
                                             invariants only

Slice 2 adds:

    ScenarioProbabilities                -- §40's OLD/NEW PROBABILITIES,
                                             read verbatim off a
                                             ThesisVersion's own
                                             referenced ScenarioSet
    ImpliedExpectationsSnapshot          -- §40's OLD/NEW IMPLIED
                                             EXPECTATIONS, read verbatim
                                             off that ScenarioSet's own
                                             referenced
                                             ExpectationsInterpretation
                                             (honestly None when absent)
    ThesisVersionComparison              -- the deterministic diff between
                                             a decision's two referenced
                                             ThesisVersions (via their own
                                             ValidatedAsymmetryAssessment/
                                             ScenarioSet references)
    assemble_thesis_version_comparison   -- pure function producing it;
                                             no LLM; returns an explicit
                                             no-predecessor state for root
                                             decisions rather than
                                             synthesizing one

Deliberately NOT implemented: golden-case tests (Slice 3); Decision
Journal, Counterfactual Ledger, Opportunity Cost (§42-43); Portfolio
Risk (§44-45); Thesis Watch (§46); any expected-value methodology; any
position-sizing or automated-recommendation behavior; any real
producer for market-session detection, execution-price methodology, or
liquidity assessment (`DecisionExecutionContext`'s corresponding
fields remain `Optional`/`None`).

`investment_engine.thesis` is used for referential validation
(Slice 1) and version resolution (Slice 2); Slice 2 additionally reaches
into `investment_engine.forecasts.validated_asymmetry`/`.mispricing`,
`investment_engine.research.survival`/`investment_engine.underwriting.payoff`,
`investment_engine.underwriting.scenarios`, and
`investment_engine.research.expectations`/`investment_engine.expectations.identifiability`/
`investment_engine.repricing.enums` purely to read already-stored,
already-classified/verified state off each referenced
`ValidatedAsymmetryAssessment`/`ScenarioSet`/`ExpectationsInterpretation`
-- it does not re-derive, infer, or second-guess any of it.
"""

from investment_engine.decision.human_decision import (
    DecisionAction,
    DecisionExecutionContext,
    HumanDecision,
    HumanDecisionRepository,
    InMemoryHumanDecisionRepository,
)
from investment_engine.decision.thesis_comparison import (
    ImpliedExpectationsSnapshot,
    ScenarioProbabilities,
    ThesisVersionComparison,
    assemble_thesis_version_comparison,
)

__all__ = [
    "DecisionAction",
    "DecisionExecutionContext",
    "HumanDecision",
    "HumanDecisionRepository",
    "InMemoryHumanDecisionRepository",
    "ImpliedExpectationsSnapshot",
    "ScenarioProbabilities",
    "ThesisVersionComparison",
    "assemble_thesis_version_comparison",
]
