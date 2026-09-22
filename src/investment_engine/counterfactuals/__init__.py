"""Counterfactual Ledger (project-local slicing), per docs/ENGINE_SPEC.md
§42 and docs/COUNTERFACTUAL_LEDGER_CHECKPOINT.md.

No canonical ENGINE_SPEC.md roadmap phase number is assigned or
renamed by this work -- see docs/DECISION_DISCIPLINE_CHECKPOINT.md §0
for the already-documented, still-unresolved conflict between
ENGINE_SPEC.md's own canonical Phase 9 numbering and
docs/IMPLEMENTATION_PLAN.md's architecture diagram; this component
inherits that same conflict without resolving it.

Slice 1 (this slice) implements:

    DecisionCounterfactual                -- the frozen, append-only
                                              record: one real
                                              HumanDecision's own
                                              considered alternative
                                              paths (free text, per
                                              §42's own two different
                                              context-specific worked
                                              examples), plus a reused
                                              DecisionExecutionContext
    DecisionCounterfactualRepository /
    InMemoryDecisionCounterfactualRepository -- schema + referential/
                                              PIT invariants only

Deliberately NOT implemented: any 30/90/180-day outcome-tracking field
or computation (§42's own "Track: 30d / 90d / 180d" -- genuinely
blocked; see ledger.py's own module docstring for exactly why no field
shape can be honestly represented yet, even as an Optional placeholder);
Opportunity Cost (§43 -- depends on an opportunity-set/portfolio
ranking mechanism, §61/§30-31/§44, none of which exist); Portfolio Risk
(§44-45); Thesis Watch (§46); any expected-value, opportunity-cost,
execution-price, or position-sizing methodology.

Reaches into `investment_engine.decision.human_decision` for
`HumanDecisionRepository` (referential validation against the real,
already-recorded decision each counterfactual set responds to) and for
`DecisionExecutionContext`/`validate_decision_execution_context`,
reused verbatim rather than redefined, per §9.3's own requirement that
`decisions` and `decision_counterfactuals` carry the identical
decision-and-execution-context field group.
"""

from investment_engine.counterfactuals.ledger import (
    DecisionCounterfactual,
    DecisionCounterfactualRepository,
    InMemoryDecisionCounterfactualRepository,
)

__all__ = [
    "DecisionCounterfactual",
    "DecisionCounterfactualRepository",
    "InMemoryDecisionCounterfactualRepository",
]
