"""S0b-5 debt and cash components, their complete representations of total debt, and the shared assessment
of one filing's components. Used by both:
- the SEC XBRL producer (`point_in_time.market_data`): N1′ and P0;
- the reverse DCF's consumer validation (`expectations.reverse_dcf`): C1 and N1b.

Both therefore apply one definition (`docs/METHOD_CHANGE_RFC_NET_DEBT_COMBINED_TOTAL_SCOPE.md`; owner
authorization 2026-10-12, §11).

Pure definitions and functions only: no network access, no I/O and no repository. That keeps the deterministic
engine independent of the network-fetching acquisition module. The definitions are those S0b-5 approved
(D13 item 5); nothing here changes which concepts are debt or cash.

**N1′.** A combined total (R1) is never the sole basis for net debt. A derivation's basis is a complete
**component** representation: R2, otherwise R3, in S0b-5's existing order. Where R1 is also complete for the
same filing and date, it must agree exactly. That agreement is a same-filing **consistency check**, never
independent corroboration.

N2 (owner approval 2026-10-13, `docs/METHOD_CHANGE_RFC_NET_DEBT_N2_COMPONENT_VARIANTS.md` §11): the concept map
lives here as well, so that the reverse DCF can verify a component variant's concept without importing the
acquisition module. The exact counterpart of `assess_component_values` is
`net_debt_variants.assess_component_quantities`; the float version below is unchanged.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping, Optional

__all__ = [
    "CASH_AND_EQUIVALENTS",
    "CASH_AND_EQUIVALENTS_INCL_DISCONTINUED_OPERATIONS",
    "CASH_PRIORITY",
    "COMPONENT_CONCEPT_METRIC_IDS",
    "COMPONENT_METRIC_IDS",
    "DEBT_COMPONENT_IDS",
    "DEBT_CURRENT",
    "DEBT_REPRESENTATIONS",
    "DEBT_TOTAL_LONGTERM_AND_SHORTTERM",
    "LONG_TERM_DEBT",
    "LONG_TERM_DEBT_CROSS_CHECK",
    "LONG_TERM_DEBT_CROSS_CHECK_LABEL",
    "LONG_TERM_DEBT_CURRENT",
    "LONG_TERM_DEBT_NONCURRENT",
    "R1_COMBINED_TOTAL",
    "RepresentationAssessment",
    "RepresentationOutcome",
    "SHORT_TERM_BORROWINGS",
    "assess_component_values",
    "is_finite_number",
]

LONG_TERM_DEBT_NONCURRENT = "LONG_TERM_DEBT_NONCURRENT"
LONG_TERM_DEBT = "LONG_TERM_DEBT"
DEBT_CURRENT = "DEBT_CURRENT"
SHORT_TERM_BORROWINGS = "SHORT_TERM_BORROWINGS"
LONG_TERM_DEBT_CURRENT = "LONG_TERM_DEBT_CURRENT"
DEBT_TOTAL_LONGTERM_AND_SHORTTERM = "DEBT_TOTAL_LONGTERM_AND_SHORTTERM"
CASH_AND_EQUIVALENTS = "CASH_AND_EQUIVALENTS"
CASH_AND_EQUIVALENTS_INCL_DISCONTINUED_OPERATIONS = "CASH_AND_EQUIVALENTS_INCL_DISCONTINUED_OPERATIONS"

R1_COMBINED_TOTAL = "R1_COMBINED_TOTAL"

# S0b-5: the only COMPLETE representations of total debt. Each needs every member reported for the same filing
# and balance-sheet date; none assumes a missing member is zero; none adds concepts that may contain one another.
# "Complete" is relative to the us-gaap definitions only. Debt a filer reports under other tags is invisible here
# (investigation report, ND2), and is never added by assumption.
DEBT_REPRESENTATIONS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (R1_COMBINED_TOTAL, (DEBT_TOTAL_LONGTERM_AND_SHORTTERM,)),
    ("R2_NONCURRENT_PLUS_DEBT_CURRENT", (LONG_TERM_DEBT_NONCURRENT, DEBT_CURRENT)),
    ("R3_NONCURRENT_PLUS_CURRENT_MATURITIES_PLUS_SHORT_TERM",
     (LONG_TERM_DEBT_NONCURRENT, LONG_TERM_DEBT_CURRENT, SHORT_TERM_BORROWINGS)),
)
# Cash: a priority, never a sum. Restricted-cash-inclusive concepts are deliberately not used.
CASH_PRIORITY: tuple[str, ...] = (CASH_AND_EQUIVALENTS, CASH_AND_EQUIVALENTS_INCL_DISCONTINUED_OPERATIONS)
DEBT_COMPONENT_IDS: frozenset[str] = frozenset({
    LONG_TERM_DEBT_NONCURRENT, LONG_TERM_DEBT, DEBT_CURRENT, SHORT_TERM_BORROWINGS, LONG_TERM_DEBT_CURRENT,
    DEBT_TOTAL_LONGTERM_AND_SHORTTERM,
})
COMPONENT_METRIC_IDS: frozenset[str] = DEBT_COMPONENT_IDS | frozenset(CASH_PRIORITY)
# A reported `LongTermDebt` must equal noncurrent + current maturities whenever all three are present.
LONG_TERM_DEBT_CROSS_CHECK: tuple[str, str, str] = (LONG_TERM_DEBT, LONG_TERM_DEBT_NONCURRENT, LONG_TERM_DEBT_CURRENT)
LONG_TERM_DEBT_CROSS_CHECK_LABEL = "LONG_TERM_DEBT == LONG_TERM_DEBT_NONCURRENT + LONG_TERM_DEBT_CURRENT"

# S0b-5: every debt/cash concept is stored under its OWN metric id. Before S0b-5 a first-match pick stored
# `LongTermDebt` facts under LONG_TERM_DEBT_NONCURRENT, `ShortTermBorrowings` under DEBT_CURRENT and the
# discontinued-operations cash variant under CASH_AND_EQUIVALENTS -- different quantities under one name.
# `point_in_time.market_data.DEBT_COMPONENT_METRIC_IDS` is this same mapping.
COMPONENT_CONCEPT_METRIC_IDS: Mapping[tuple[str, str], str] = {
    ("us-gaap", "LongTermDebtNoncurrent"): LONG_TERM_DEBT_NONCURRENT,
    ("us-gaap", "LongTermDebt"): LONG_TERM_DEBT,
    ("us-gaap", "DebtCurrent"): DEBT_CURRENT,
    ("us-gaap", "ShortTermBorrowings"): SHORT_TERM_BORROWINGS,
    ("us-gaap", "LongTermDebtCurrent"): LONG_TERM_DEBT_CURRENT,
    ("us-gaap", "DebtLongtermAndShorttermCombinedAmount"): DEBT_TOTAL_LONGTERM_AND_SHORTTERM,
    ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): CASH_AND_EQUIVALENTS,
    ("us-gaap", "CashAndCashEquivalentsAtCarryingValueIncludingDiscontinuedOperations"):
        CASH_AND_EQUIVALENTS_INCL_DISCONTINUED_OPERATIONS,
}
assert set(COMPONENT_CONCEPT_METRIC_IDS.values()) == COMPONENT_METRIC_IDS


def is_finite_number(value: Any) -> bool:
    """The engine's numeric acceptance rule: an int or float, not a bool, and finite."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


class RepresentationOutcome(Enum):
    DERIVABLE = "DERIVABLE"
    NO_DEBT_COMPONENT = "NO_DEBT_COMPONENT"
    NO_COMPLETE_REPRESENTATION = "NO_COMPLETE_REPRESENTATION"
    # N1′: R1 is the only complete representation, so no complete component representation exists.
    COMBINED_TOTAL_WITHOUT_COMPONENT_REPRESENTATION = "COMBINED_TOTAL_WITHOUT_COMPONENT_REPRESENTATION"
    NO_UNRESTRICTED_CASH = "NO_UNRESTRICTED_CASH"
    REPRESENTATIONS_DISAGREE = "REPRESENTATIONS_DISAGREE"
    # N2 (exact assessment only; `assess_component_values` never returns them): representations or the cross-check
    # in different recorded units (N2-E), or agreement that only float precision establishes (N2-C).
    MIXED_UNITS = "MIXED_UNITS"
    EXACT_AGREEMENT_UNESTABLISHED = "EXACT_AGREEMENT_UNESTABLISHED"


@dataclass(frozen=True)
class RepresentationAssessment:
    """One filing's components at one balance-sheet date, assessed under S0b-5 and N1′."""

    outcome: RepresentationOutcome
    complete: tuple[tuple[str, float], ...]          # every complete representation and its total, in S0b-5 order
    basis: Optional[str]                             # the first complete non-R1 representation (N1′)
    basis_members: tuple[str, ...]
    cash_metric: Optional[str]                       # the priority cash concept present
    cross_checks: tuple[tuple[str, bool], ...]
    debt_total: Optional[float]                      # the basis's total, when DERIVABLE


def assess_component_values(values: Mapping[str, Any]) -> RepresentationAssessment:
    """`values`: component metric id -> its single value for one filing and balance-sheet date. The caller must
    already have refused inconsistent values; this function never chooses among values."""
    complete = tuple((name, sum(values[m] for m in members)) for name, members in DEBT_REPRESENTATIONS
                     if all(m in values for m in members))
    cash_metric = next((m for m in CASH_PRIORITY if m in values), None)
    cross_checks: tuple[tuple[str, bool], ...] = ()
    if all(m in values for m in LONG_TERM_DEBT_CROSS_CHECK):
        ltd, noncurrent, current = (values[m] for m in LONG_TERM_DEBT_CROSS_CHECK)
        cross_checks = ((LONG_TERM_DEBT_CROSS_CHECK_LABEL, ltd == noncurrent + current),)
    basis = next((name for name, _total in complete if name != R1_COMBINED_TOTAL), None)
    members = dict(DEBT_REPRESENTATIONS)[basis] if basis is not None else ()

    def result(outcome: RepresentationOutcome) -> RepresentationAssessment:
        derivable = outcome is RepresentationOutcome.DERIVABLE
        return RepresentationAssessment(
            outcome=outcome, complete=complete, basis=basis if derivable else None,
            basis_members=members if derivable else (), cash_metric=cash_metric, cross_checks=cross_checks,
            debt_total=dict(complete)[basis] if derivable else None,
        )

    if not any(m in DEBT_COMPONENT_IDS for m in values):
        return result(RepresentationOutcome.NO_DEBT_COMPONENT)
    if not complete:
        return result(RepresentationOutcome.NO_COMPLETE_REPRESENTATION)
    if basis is None:
        return result(RepresentationOutcome.COMBINED_TOTAL_WITHOUT_COMPONENT_REPRESENTATION)
    if cash_metric is None:
        return result(RepresentationOutcome.NO_UNRESTRICTED_CASH)
    if len({total for _name, total in complete}) > 1 or not all(ok for _check, ok in cross_checks):
        return result(RepresentationOutcome.REPRESENTATIONS_DISAGREE)
    return result(RepresentationOutcome.DERIVABLE)
