"""Decision Discipline / Human Decision (project-local naming), per
docs/ENGINE_SPEC.md §40-41 and docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md.

No canonical ENGINE_SPEC.md roadmap phase number is assigned or
renamed by this work -- see the design doc §0 for the documented,
unresolved conflict between ENGINE_SPEC.md's own canonical phase
numbering and docs/IMPLEMENTATION_PLAN.md's architecture diagram.

Slice 1 implements:

    DecisionAction                       -- §41's closed, verbatim taxonomy
    HumanDecision                        -- the frozen, append-only record
    HumanDecisionRepository /
    InMemoryHumanDecisionRepository      -- schema + referential/PIT
                                             invariants only

Slice 2 (this slice) adds:

    ThesisVersionComparison              -- the deterministic diff between
                                             a decision's two referenced
                                             ThesisVersions (via their own
                                             ValidatedAsymmetryAssessment
                                             references)
    assemble_thesis_version_comparison   -- pure function producing it;
                                             no LLM; returns an explicit
                                             no-predecessor state for root
                                             decisions rather than
                                             synthesizing one

Deliberately NOT implemented: golden-case tests (Slice 3); Decision
Journal, Counterfactual Ledger, Opportunity Cost (§42-43); Portfolio
Risk (§44-45); Thesis Watch (§46); any expected-value methodology; any
position-sizing or automated-recommendation behavior.

`investment_engine.thesis` is used for referential validation
(Slice 1) and version resolution (Slice 2); Slice 2 additionally reaches
into `investment_engine.forecasts.validated_asymmetry`/`.mispricing` and
`investment_engine.research.survival`/`investment_engine.underwriting.payoff`
purely to read already-stored, already-classified state off each
referenced `ValidatedAsymmetryAssessment` -- it does not re-derive or
second-guess any of it.
"""

from investment_engine.decision.human_decision import (
    DecisionAction,
    HumanDecision,
    HumanDecisionRepository,
    InMemoryHumanDecisionRepository,
)
from investment_engine.decision.thesis_comparison import ThesisVersionComparison, assemble_thesis_version_comparison

__all__ = [
    "DecisionAction",
    "HumanDecision",
    "HumanDecisionRepository",
    "InMemoryHumanDecisionRepository",
    "ThesisVersionComparison",
    "assemble_thesis_version_comparison",
]
