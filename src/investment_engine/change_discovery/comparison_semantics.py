"""Typed comparison semantics an observation carries IN ADDITION to its
`metric_id`'s registered `MetricDefinition` (independent audit M3).

**Why this exists.** Change Discovery's comparability check (§19: "No fake
comparison") resolves each observation's `MetricDefinition` and compares
definitions period by period. That suffices for a definition-governed
observation -- e.g. an XBRL fact, whose meaning IS its metric's registered
definition. It does not suffice for a document-derived observation
(`research.document_derived_facts`): one extracted development carries its
own `unit` and `comparison_basis` (year-over-year vs. sequential, percent vs.
percentage points, ...), which a single `metric_id` such as `"PRICING"` does
not pin -- the same release can state both a -8% year-over-year and a -3%
sequential price change. `materialize_metric_observation()` deliberately
keeps `MetricObservation`'s schema unchanged (that bridge's own design
decision), so those semantics live on the `DocumentDerivedMetricFact`, and
the engine reaches them at comparison time through a
`ComparisonSemanticsLookup` -- never through text heuristics.

**Compatibility rule (fail closed).** Two observations are an ordinary
comparable pair only when BOTH are definition-governed (lookup returns
`None` for both -- the existing definition check alone applies) or BOTH carry
complete, identical semantics (same `unit` and same, stated
`comparison_basis`). Different semantics are a MISMATCH; one side with
explicit semantics and the other without -- or an unstated basis on either
side -- is UNKNOWN: compatibility was never established, so the comparison
is never made."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from investment_engine.point_in_time.metrics import MetricObservation

__all__ = [
    "ObservationComparisonSemantics",
    "ComparisonSemanticsLookup",
    "definition_governed_only",
    "comparison_semantics_compatibility",
]


@dataclass(frozen=True)
class ObservationComparisonSemantics:
    """`unit`/`comparison_basis` exactly as the observation's own typed
    source record states them -- compared by exact equality, never
    normalized or interpreted."""

    unit: str
    comparison_basis: Optional[str]

    def __post_init__(self) -> None:
        if not self.unit or not self.unit.strip():
            raise ValueError("unit must be a non-empty string")
        if self.comparison_basis is not None and not self.comparison_basis.strip():
            raise ValueError("comparison_basis must be a non-empty string when present")


ComparisonSemanticsLookup = Callable[[MetricObservation], Optional[ObservationComparisonSemantics]]
"""`None` means the observation is definition-governed: it carries no
semantics beyond its metric's registered `MetricDefinition`."""


def definition_governed_only(observation: MetricObservation) -> Optional[ObservationComparisonSemantics]:
    """The explicit lookup for a caller whose observations are ALL
    definition-governed (e.g. XBRL-only) -- a stated choice, never a silent
    default: `ChangeDiscoveryEngine` requires a lookup."""
    return None


def comparison_semantics_compatibility(
    a: Optional[ObservationComparisonSemantics], b: Optional[ObservationComparisonSemantics],
) -> str:
    """`"MATCH"`, `"MISMATCH"` or `"UNKNOWN"` (module docstring)."""
    if a is None and b is None:
        return "MATCH"
    if a is None or b is None or a.comparison_basis is None or b.comparison_basis is None:
        return "UNKNOWN"
    return "MATCH" if (a.unit, a.comparison_basis) == (b.unit, b.comparison_basis) else "MISMATCH"
