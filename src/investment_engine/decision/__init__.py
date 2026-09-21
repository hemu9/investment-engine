"""Decision Discipline / Human Decision (project-local naming), per
docs/ENGINE_SPEC.md §40-41 and docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md.

No canonical ENGINE_SPEC.md roadmap phase number is assigned or
renamed by this work -- see the design doc §0 for the documented,
unresolved conflict between ENGINE_SPEC.md's own canonical phase
numbering and docs/IMPLEMENTATION_PLAN.md's architecture diagram.

Slice 1 (this slice) implements:

    DecisionAction                       -- §41's closed, verbatim taxonomy
    HumanDecision                        -- the frozen, append-only record
    HumanDecisionRepository /
    InMemoryHumanDecisionRepository      -- schema + referential/PIT
                                             invariants only

Deliberately NOT implemented in this slice: the deterministic thesis-
comparison assembly (Slice 2); golden-case tests (Slice 3); Decision
Journal, Counterfactual Ledger, Opportunity Cost (§42-43); Portfolio
Risk (§44-45); Thesis Watch (§46); any expected-value methodology; any
position-sizing or automated-recommendation behavior.

This is the one package permitted to import from `investment_engine.thesis`
for referential validation -- it does not reach into `research.*`/
`underwriting.*`/`forecasts.*` directly in this slice (Slice 2 will,
for the comparison-assembly re-derivation, mirroring
`forecasts/validated_asymmetry.py`'s own precedent of being the
integration point one layer down).
"""

from investment_engine.decision.human_decision import (
    DecisionAction,
    HumanDecision,
    HumanDecisionRepository,
    InMemoryHumanDecisionRepository,
)

__all__ = [
    "DecisionAction",
    "HumanDecision",
    "HumanDecisionRepository",
    "InMemoryHumanDecisionRepository",
]
