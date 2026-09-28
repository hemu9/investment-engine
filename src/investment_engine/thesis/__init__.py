"""Phase 9 (project-local numbering -- see
docs/PHASE_9_THESIS_OBJECT_DESIGN.md §0 for why this diverges from
ENGINE_SPEC.md's own canonical "Phase 9 -- Decision Journal/
Counterfactuals"): the Thesis Object manager, §39.

Slices 1-2 implement:

    HorizonSpec                          -- mirrors ScenarioBranch's own
                                             horizon_start/horizon_end shape
    ThesisVersion                        -- the frozen, versioned record
    ThesisVersionRepository /
    InMemoryThesisVersionRepository      -- schema + referential/PIT
                                             invariants (Slice 1), plus
                                             previous_thesis_version_id
                                             chain resolution and
                                             for_thesis() (Slice 2)

Deliberately NOT implemented: golden-case tests (Slice 3); a no-fork/
single-head constraint (two versions may legitimately share the same
predecessor -- see the Slice 2 checkpoint's unresolved policy
question); a current/head-version concept; active/closed thesis
state; optimistic locking; Decision Discipline or Thesis Watch
behavior.

This is the one package permitted to import across `change_discovery`,
`research`, `underwriting`, and `forecasts` at once -- it is the final
integration point in the pipeline, sitting after all four. It
introduces no new classification, scoring, heuristic dimension
selection, or LLM role: every survival/validation/mispricing/payoff/
confirmability/catalyst-alignment fact, and `required_validation_
dimensions`/`validation_dimension_rationale` themselves, are reached
purely by referencing the already-built `ValidatedAsymmetryAssessment`
by id -- never duplicated, never re-derived, never second-guessed here.
"""

from investment_engine.thesis.thesis_version import (
    HorizonSpec,
    InMemoryThesisVersionRepository,
    ThesisVersion,
    ThesisVersionRepository,
)
from investment_engine.thesis.variant_perception import (
    InMemoryThesisVariantPerceptionAssessmentRepository,
    ThesisAlternativeRelationship,
    ThesisAlternativeRelationshipType,
    ThesisVariantPerceptionAssessment,
    ThesisVariantPerceptionAssessmentRepository,
)

__all__ = [
    "HorizonSpec",
    "ThesisVersion",
    "ThesisVersionRepository",
    "InMemoryThesisVersionRepository",
    "ThesisAlternativeRelationshipType",
    "ThesisAlternativeRelationship",
    "ThesisVariantPerceptionAssessment",
    "ThesisVariantPerceptionAssessmentRepository",
    "InMemoryThesisVariantPerceptionAssessmentRepository",
]
