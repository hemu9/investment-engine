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
is never made.

**Fiscal-period semantics (Corpus V2 -003).** `unit` and `comparison_basis`
alone cannot tell a quarterly amount from an annual or year-to-date one, or a
flow from a point-in-time level. A fact may therefore also state a closed
`value_kind` and `period_scope`. When BOTH sides state all four fields, the
pair is comparable only if all four are equal. When both sides state
neither new field (every pre--003 fact), the unit/basis rule above applies
unchanged. Any other mix -- one side typed, the other not, or a field stated
on one side only -- is UNKNOWN."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional

from investment_engine.point_in_time.metrics import MetricObservation

__all__ = [
    "ValueKind",
    "PeriodScope",
    "ObservationComparisonSemantics",
    "ComparisonSemanticsLookup",
    "definition_governed_only",
    "comparison_semantics_compatibility",
]


class ValueKind(Enum):
    """What kind of quantity a value is (closed, Corpus V2 -003)."""

    RATE_OF_CHANGE = "RATE_OF_CHANGE"
    """A percentage change against a stated comparison (e.g. orders up 23% YoY)."""
    FLOW_AMOUNT = "FLOW_AMOUNT"
    """An amount accumulated over a period (e.g. orders booked in the quarter)."""
    STOCK_LEVEL = "STOCK_LEVEL"
    """A level at a point in time (e.g. backlog at period end)."""


class PeriodScope(Enum):
    """The measurement period a value covers (closed, Corpus V2 -003)."""

    QUARTER = "QUARTER"
    FULL_YEAR = "FULL_YEAR"
    YEAR_TO_DATE = "YEAR_TO_DATE"
    POINT_IN_TIME = "POINT_IN_TIME"


@dataclass(frozen=True)
class ObservationComparisonSemantics:
    """`unit`/`comparison_basis` (and, when stated, `value_kind`/
    `period_scope`) exactly as the observation's own typed source record
    states them -- compared by exact equality, never normalized or
    interpreted."""

    unit: str
    comparison_basis: Optional[str]
    value_kind: Optional[ValueKind] = None
    period_scope: Optional[PeriodScope] = None

    def __post_init__(self) -> None:
        if not self.unit or not self.unit.strip():
            raise ValueError("unit must be a non-empty string")
        if self.comparison_basis is not None and not self.comparison_basis.strip():
            raise ValueError("comparison_basis must be a non-empty string when present")
        if self.value_kind is not None and not isinstance(self.value_kind, ValueKind):
            raise ValueError(f"value_kind must be a ValueKind member or None, got {self.value_kind!r}")
        if self.period_scope is not None and not isinstance(self.period_scope, PeriodScope):
            raise ValueError(f"period_scope must be a PeriodScope member or None, got {self.period_scope!r}")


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
    typed = [x.value_kind is not None and x.period_scope is not None for x in (a, b)]
    untyped = [x.value_kind is None and x.period_scope is None for x in (a, b)]
    if all(typed):
        key_a = (a.unit, a.comparison_basis, a.value_kind, a.period_scope)
        key_b = (b.unit, b.comparison_basis, b.value_kind, b.period_scope)
        return "MATCH" if key_a == key_b else "MISMATCH"
    if all(untyped):
        return "MATCH" if (a.unit, a.comparison_basis) == (b.unit, b.comparison_basis) else "MISMATCH"
    return "UNKNOWN"
