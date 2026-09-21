"""Phase 9 (project-local numbering -- see
docs/PHASE_9_THESIS_OBJECT_DESIGN.md §0 for why this diverges from
ENGINE_SPEC.md's own canonical "Phase 9 -- Decision Journal/
Counterfactuals"): the Thesis Object manager, §39.

This slice (Slice 1 only) implements:

    HorizonSpec                          -- mirrors ScenarioBranch's own
                                             horizon_start/horizon_end shape
    ThesisVersion                        -- the frozen, versioned record
    ThesisVersionRepository /
    InMemoryThesisVersionRepository      -- schema + referential/PIT
                                             invariants only

Deliberately NOT implemented in this slice (see
docs/PHASE_9_THESIS_OBJECT_DESIGN.md §14): version-chain BEHAVIOR
(`previous_thesis_version_id` resolution, `thesis_id` continuity
checks, a `for_thesis()` accessor) is Slice 2; golden-case tests are
Slice 3. `thesis_id`/`previous_thesis_version_id` exist as fields on
`ThesisVersion` now (the design's own MVP schema includes them), but
this repository does not resolve or cross-validate either.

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

__all__ = [
    "HorizonSpec",
    "ThesisVersion",
    "ThesisVersionRepository",
    "InMemoryThesisVersionRepository",
]
