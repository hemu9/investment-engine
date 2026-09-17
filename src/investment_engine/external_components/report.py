"""ComponentEvaluationReport: the structured evaluation report required by
docs/open_source_policy.md §4 (docs/ENGINE_SPEC.md §14).

The framework (build_report) assembles everything except the final
promotion/rejection decision. That decision is only ever attached by
ComponentEvaluationReport.with_human_decision, called from a human-driven
code path — never inferred automatically from acceptance/shadow results.

Corrected per Phase 0.5 review point 6:
  - with_human_decision() now refuses to run on a report that already has a
    decision recorded, rather than silently replacing it. A changed
    decision requires a new report (typically from a new/revised
    evaluation run — see acceptance.CriteriaSet.revise()), not an edit to
    the existing one.
  - The decision-validity invariants (do_not_use_for required for
    USE/WRAP; decided_by/reason/decided_at required together; none of them
    present when there is no decision) are enforced in __post_init__, so a
    caller cannot bypass with_human_decision's checks by constructing
    ComponentEvaluationReport directly with decision fields already filled
    in.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, replace
from enum import Enum
from typing import Optional, Sequence

from investment_engine.external_components.acceptance import AcceptanceResult
from investment_engine.external_components.errors import InvalidReportError


class RiskLevel(Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class ComponentDecision(Enum):
    USE = "USE"
    WRAP = "WRAP"
    EXTRACT_SELECTED_COMPONENT = "EXTRACT_SELECTED_COMPONENT"
    REIMPLEMENT = "REIMPLEMENT"
    REJECT = "REJECT"


_DECISIONS_REQUIRING_EXCLUSIONS = frozenset({ComponentDecision.USE, ComponentDecision.WRAP})


@dataclass(frozen=True)
class ComponentEvaluationReport:
    component: str
    purpose: str
    criteria_version: int
    criteria_frozen_at: dt.datetime
    tests: int
    passes: int
    failures: int
    failure_types: tuple[str, ...]
    risk: RiskLevel
    proposed_use: str
    do_not_use_for: tuple[str, ...]
    decision: Optional[ComponentDecision] = None
    decided_by: Optional[str] = None
    decided_at: Optional[dt.datetime] = None
    decision_reason: str = ""

    def __post_init__(self) -> None:
        # These invariants apply regardless of how the object was built —
        # direct construction, build_report(), or with_human_decision()'s
        # replace() — so none of them can be bypassed by skipping
        # with_human_decision.
        if self.decision is None:
            if self.decided_by is not None or self.decided_at is not None or self.decision_reason:
                raise InvalidReportError(
                    "decided_by, decided_at, and decision_reason must be empty when decision is None"
                )
            return
        if not self.decided_by:
            raise InvalidReportError("a decided report must record who decided it (decided_by)")
        if not self.decision_reason:
            raise InvalidReportError("a decided report must record why (decision_reason)")
        if self.decided_at is None:
            raise InvalidReportError("a decided report must record when (decided_at)")
        if self.decision in _DECISIONS_REQUIRING_EXCLUSIONS and not self.do_not_use_for:
            raise InvalidReportError(
                f"{self.decision.value} requires at least one DO NOT USE FOR restriction "
                "(docs/open_source_policy.md §4)"
            )

    def with_human_decision(
        self,
        decision: ComponentDecision,
        *,
        decided_by: str,
        reason: str,
        decided_at: Optional[dt.datetime] = None,
    ) -> "ComponentEvaluationReport":
        """Return a new report with a human promotion/rejection decision
        attached. Refuses to run if this report already has a decision —
        a finalized decision is never silently replaced; a changed
        decision requires building and deciding a new report (docs/open_source_policy.md
        §3: "Promotion is a human sign-off, not an automatic outcome"; the
        immutability of the record of that sign-off is the point)."""
        if self.decision is not None:
            raise InvalidReportError(
                f"this report already has a recorded decision "
                f"({self.decision.value} by {self.decided_by!r} at {self.decided_at}); "
                "a finalized decision cannot be overwritten — build a new report from a "
                "new (or revised) evaluation run to record a different decision"
            )
        return replace(
            self,
            decision=decision,
            decided_by=decided_by,
            decided_at=decided_at or dt.datetime.now(dt.timezone.utc),
            decision_reason=reason,
        )


def build_report(
    *,
    component: str,
    purpose: str,
    acceptance_result: AcceptanceResult,
    risk: RiskLevel,
    proposed_use: str,
    do_not_use_for: Sequence[str],
) -> ComponentEvaluationReport:
    """Assemble an undecided ComponentEvaluationReport from an
    AcceptanceResult. Never sets `decision` — see
    ComponentEvaluationReport.with_human_decision.

    `risk` is a required, human/caller-supplied input, not computed here:
    inventing a formula that maps failure counts to a risk level would be
    exactly the kind of universal numeric threshold docs/open_source_policy.md
    §7 says not to invent.
    """
    tests = len(acceptance_result.dimension_results)
    passes = acceptance_result.pass_count
    failures = tests - passes
    return ComponentEvaluationReport(
        component=component,
        purpose=purpose,
        criteria_version=acceptance_result.criteria_version,
        criteria_frozen_at=acceptance_result.criteria_frozen_at,
        tests=tests,
        passes=passes,
        failures=failures,
        failure_types=acceptance_result.failure_types,
        risk=risk,
        proposed_use=proposed_use,
        do_not_use_for=tuple(do_not_use_for),
    )
