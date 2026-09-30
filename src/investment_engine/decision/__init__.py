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
                                             (added in the first pre-merge
                                             correction; see
                                             docs/DECISION_DISCIPLINE_CHECKPOINT.md)
    HumanDecision                        -- the frozen, append-only record
    HumanDecisionRepository /
    InMemoryHumanDecisionRepository      -- schema + referential/PIT
                                             invariants only

Slice 2 adds (extended by two pre-merge corrections -- see
docs/DECISION_DISCIPLINE_CHECKPOINT.md §9/§10):

    ScenarioProbabilities                -- §40's OLD/NEW PROBABILITIES,
                                             read verbatim off a
                                             ThesisVersion's own
                                             referenced ScenarioSet
    ImpliedExpectationsSnapshot          -- §40's OLD/NEW IMPLIED
                                             EXPECTATIONS: both the
                                             referenced
                                             ExpectationsInterpretation's
                                             own classification AND the
                                             actual reverse-implied
                                             scalars from the real
                                             referenced ExpectationsGap
                                             (second pre-merge
                                             correction; honestly None
                                             when no interpretation is
                                             on file)
    SynthesisEvidenceSnapshot /
    NewInformationSnapshot /
    NewInformationDelta                  -- §40's NEW INFORMATION /
                                             Definition of Done item 19:
                                             a ThesisVersion's own
                                             change_candidate_id and,
                                             when a ResearchSynthesis
                                             exists, its own finding/
                                             contradicting-evidence/
                                             disagreement/unknown/
                                             resolution-condition
                                             reference ids, plus a pure
                                             set-difference delta
                                             between the two thesis
                                             versions (second pre-merge
                                             correction)
    ThesisVersionComparison              -- the deterministic diff between
                                             a decision's two referenced
                                             ThesisVersions (via their own
                                             ValidatedAsymmetryAssessment/
                                             ScenarioSet/ExpectationsGap/
                                             ResearchSynthesis references)
    assemble_thesis_version_comparison   -- pure function producing it;
                                             no LLM; returns an explicit
                                             no-predecessor state for root
                                             decisions rather than
                                             synthesizing one

Deliberately NOT implemented: golden-case tests (Slice 3, though
extended by the second pre-merge correction's own new tests); Decision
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
`investment_engine.underwriting.scenarios`,
`investment_engine.research.expectations`/`investment_engine.research.synthesis`,
`investment_engine.expectations.identifiability`/`.enums`/`.expectations_gap`,
and `investment_engine.repricing.enums` purely to read already-stored,
already-classified/verified state off each referenced
`ValidatedAsymmetryAssessment`/`ScenarioSet`/`ExpectationsInterpretation`/
`ExpectationsGap`/`ResearchSynthesis` -- it does not re-derive, infer,
or second-guess any of it, and never touches any of their LLM-authored
narrative fields (`interpretation_text`, `finding_text`,
`synthesis_narrative`, etc.).
"""

from investment_engine.decision.human_decision import (
    DecisionAction,
    DecisionExecutionContext,
    HumanDecision,
    HumanDecisionRepository,
    InMemoryHumanDecisionRepository,
    validate_decision_execution_context,
)
from investment_engine.decision.decision_thesis_context import (
    DecisionThesisContext,
    DecisionThesisContextRepository,
    InMemoryDecisionThesisContextRepository,
    resolve_decision_thesis_context,
)
from investment_engine.decision.thesis_comparison import (
    ImpliedExpectationsSnapshot,
    NewInformationDelta,
    NewInformationSnapshot,
    ScenarioProbabilities,
    SynthesisDisagreementSnapshot,
    SynthesisEvidenceSnapshot,
    SynthesisFindingSnapshot,
    ThesisVersionComparison,
    assemble_thesis_version_comparison,
)

__all__ = [
    "DecisionAction",
    "DecisionExecutionContext",
    "HumanDecision",
    "HumanDecisionRepository",
    "InMemoryHumanDecisionRepository",
    "DecisionThesisContext",
    "DecisionThesisContextRepository",
    "InMemoryDecisionThesisContextRepository",
    "resolve_decision_thesis_context",
    "ImpliedExpectationsSnapshot",
    "NewInformationDelta",
    "NewInformationSnapshot",
    "ScenarioProbabilities",
    "SynthesisDisagreementSnapshot",
    "SynthesisEvidenceSnapshot",
    "SynthesisFindingSnapshot",
    "ThesisVersionComparison",
    "assemble_thesis_version_comparison",
    "validate_decision_execution_context",
]
