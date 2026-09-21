"""`MispricingState`, per
docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md §10.

A trivial, deterministic mapping from an `ExpectationsInterpretation`
(Phase 5) onto the classifier's own four-value mispricing vocabulary --
no new judgment, no new numeric threshold. Reuses
`ExpectationsInterpretation.treated_as_meaningful_market_expectation`
(itself already a structural derivation, never LLM-authored) and
`identifiability_status`/`potential_mismatch_note` exactly as they are;
this module adds no field and no interpretation logic of its own.

`materiality_threshold is not None` was verified (RFC §10) NOT to be a
reliable indicator that sensitivity analysis was performed, so it plays
no role here. `UNDERIDENTIFIED` is read directly off
`IdentifiabilityStatus.UNDERIDENTIFIED` -- the one case where Phase 4/5
already has an exact, dedicated status for "a materially different
assumption combination explains the same price," so re-deriving it from
`treated_as_meaningful_market_expectation` (which is `False` for
`UNDERIDENTIFIED` too, but also for `MODEL_INAPPLICABLE`/`NOT_ASSESSED`/
"never assessed") would lose the distinction the classifier RFC
requires: `UNDERIDENTIFIED` and `NOT_ASSESSED` are different facts and
must not collapse into one value.
"""

from __future__ import annotations

from enum import Enum
from typing import Optional

from investment_engine.expectations.identifiability import IdentifiabilityStatus
from investment_engine.research.expectations import ExpectationsInterpretation

__all__ = [
    "MispricingState",
    "resolve_mispricing_state",
]


class MispricingState(Enum):
    """Four values, per RFC §10. `NOT_ASSESSED` covers every case where
    no meaningful market expectation was established at all (no
    interpretation on file, `MODEL_INAPPLICABLE`, un-assessed
    identifiability/applicability) -- an insufficient-evidence state,
    never treated as `APPEARS_PRICED_IN` (which asserts something
    positive: a meaningful expectation was established AND no mismatch
    was flagged against it)."""

    APPEARS_MISPRICED = "APPEARS_MISPRICED"
    APPEARS_PRICED_IN = "APPEARS_PRICED_IN"
    UNDERIDENTIFIED = "UNDERIDENTIFIED"
    NOT_ASSESSED = "NOT_ASSESSED"


def resolve_mispricing_state(interpretation: Optional[ExpectationsInterpretation]) -> MispricingState:
    """Pure, deterministic, read-only.

      - No interpretation on file                                -> NOT_ASSESSED.
      - identifiability_status is UNDERIDENTIFIED                -> UNDERIDENTIFIED
        (checked before treated_as_meaningful_market_expectation,
        which is already False for this case, so this is not a
        priority override -- it is the only way to reach this more
        specific, dedicated fact at all).
      - treated_as_meaningful_market_expectation is True:
          potential_mismatch_note is not None                    -> APPEARS_MISPRICED
          potential_mismatch_note is None                        -> APPEARS_PRICED_IN
      - Otherwise (MODEL_INAPPLICABLE, NOT_ASSESSED applicability,
        identifiability_status is None, or IDENTIFIED/PARTIALLY_IDENTIFIED
        paired with inapplicable/unassessed applicability)        -> NOT_ASSESSED
    """
    if interpretation is None:
        return MispricingState.NOT_ASSESSED
    if interpretation.identifiability_status is IdentifiabilityStatus.UNDERIDENTIFIED:
        return MispricingState.UNDERIDENTIFIED
    if interpretation.treated_as_meaningful_market_expectation:
        return MispricingState.APPEARS_MISPRICED if interpretation.potential_mismatch_note is not None else MispricingState.APPEARS_PRICED_IN
    return MispricingState.NOT_ASSESSED
