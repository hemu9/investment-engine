"""Tests for investment_engine.external_components.report.

Covers Phase 0.5 required behaviors:
  #6 the evaluation report preserves explicit DO NOT USE FOR restrictions
  #7 promotion cannot occur automatically from test results

Plus the Phase 0.5 review's point 6: a finalized human decision must be
immutable, and direct construction of ComponentEvaluationReport must not be
able to bypass the same invariants with_human_decision enforces.
"""

from __future__ import annotations

import datetime as dt
import unittest
import uuid

from investment_engine.external_components.acceptance import (
    AcceptanceDimension,
    AcceptanceResult,
    AcceptanceSuite,
    Criterion,
    CriteriaSet,
    EvaluationOutcome,
    register_evaluator,
)
from investment_engine.external_components.errors import InvalidReportError
from investment_engine.external_components.report import (
    ComponentDecision,
    ComponentEvaluationReport,
    RiskLevel,
    build_report,
)


def _pass(parameters, evidence):
    return EvaluationOutcome.PASS


class ReportTests(unittest.TestCase):
    @staticmethod
    def _acceptance_result() -> AcceptanceResult:
        evaluator_id = f"pass-{uuid.uuid4().hex[:8]}"
        register_evaluator(evaluator_id, "1", _pass)
        cs = CriteriaSet(
            "demo",
            [
                Criterion(
                    criterion_id="c1",
                    dimension=AcceptanceDimension.CORRECTNESS,
                    description="c1",
                    evaluator_id=evaluator_id,
                    evaluator_version="1",
                )
            ],
        )
        cs.freeze()
        suite = AcceptanceSuite(cs)
        return suite.run({AcceptanceDimension.CORRECTNESS: object()})

    def _built_report(self, do_not_use_for=()) -> ComponentEvaluationReport:
        result = self._acceptance_result()
        return build_report(
            component="demo-lib",
            purpose="document parsing",
            acceptance_result=result,
            risk=RiskLevel.LOW,
            proposed_use="document retrieval",
            do_not_use_for=do_not_use_for,
        )

    def test_build_report_never_sets_a_decision_even_when_everything_passes(self) -> None:
        report = self._built_report(do_not_use_for=("temporal truth / restatement precedence",))
        self.assertIsNone(report.decision)
        self.assertIsNone(report.decided_by)
        self.assertIsNone(report.decided_at)

    def test_use_decision_requires_do_not_use_for(self) -> None:
        report = self._built_report(do_not_use_for=())
        with self.assertRaises(InvalidReportError):
            report.with_human_decision(ComponentDecision.USE, decided_by="sam", reason="looks solid")

    def test_human_decision_is_recorded_explicitly_and_originals_are_untouched(self) -> None:
        report = self._built_report(do_not_use_for=("temporal truth",))
        decided = report.with_human_decision(
            ComponentDecision.WRAP, decided_by="sam", reason="acceptable with a correction layer"
        )
        self.assertEqual(decided.decision, ComponentDecision.WRAP)
        self.assertEqual(decided.decided_by, "sam")
        self.assertEqual(decided.do_not_use_for, ("temporal truth",))
        self.assertIsNone(report.decision)  # original report object is untouched

    def test_decision_requires_decided_by_and_reason(self) -> None:
        report = self._built_report(do_not_use_for=("temporal truth",))
        with self.assertRaises(InvalidReportError):
            report.with_human_decision(ComponentDecision.WRAP, decided_by="", reason="fine")
        with self.assertRaises(InvalidReportError):
            report.with_human_decision(ComponentDecision.WRAP, decided_by="sam", reason="")

    def test_reject_does_not_require_do_not_use_for(self) -> None:
        report = self._built_report(do_not_use_for=())
        decided = report.with_human_decision(ComponentDecision.REJECT, decided_by="sam", reason="too many failures")
        self.assertEqual(decided.decision, ComponentDecision.REJECT)

    def test_finalized_decision_cannot_be_overwritten(self) -> None:
        report = self._built_report(do_not_use_for=("temporal truth",))
        decided = report.with_human_decision(ComponentDecision.WRAP, decided_by="sam", reason="acceptable")

        with self.assertRaises(InvalidReportError):
            decided.with_human_decision(ComponentDecision.USE, decided_by="sam", reason="changed my mind")

        # the original decision is preserved exactly as it was:
        self.assertEqual(decided.decision, ComponentDecision.WRAP)
        self.assertEqual(decided.decided_by, "sam")
        self.assertEqual(decided.decision_reason, "acceptable")

    def test_direct_construction_cannot_bypass_use_wrap_do_not_use_for_requirement(self) -> None:
        result = self._acceptance_result()
        with self.assertRaises(InvalidReportError):
            ComponentEvaluationReport(
                component="demo-lib",
                purpose="document parsing",
                criteria_version=result.criteria_version,
                criteria_frozen_at=result.criteria_frozen_at,
                tests=result.dimension_results.__len__(),
                passes=result.pass_count,
                failures=0,
                failure_types=(),
                risk=RiskLevel.LOW,
                proposed_use="document retrieval",
                do_not_use_for=(),  # empty, but decision is USE below
                decision=ComponentDecision.USE,
                decided_by="sam",
                decided_at=dt.datetime.now(dt.timezone.utc),
                decision_reason="looks fine",
            )

    def test_direct_construction_cannot_bypass_decided_by_requirement(self) -> None:
        result = self._acceptance_result()
        with self.assertRaises(InvalidReportError):
            ComponentEvaluationReport(
                component="demo-lib",
                purpose="document parsing",
                criteria_version=result.criteria_version,
                criteria_frozen_at=result.criteria_frozen_at,
                tests=result.dimension_results.__len__(),
                passes=result.pass_count,
                failures=0,
                failure_types=(),
                risk=RiskLevel.LOW,
                proposed_use="document retrieval",
                do_not_use_for=("temporal truth",),
                decision=ComponentDecision.WRAP,
                decided_by="",  # empty
                decided_at=dt.datetime.now(dt.timezone.utc),
                decision_reason="looks fine",
            )

    def test_direct_construction_cannot_leave_decision_metadata_dangling_without_a_decision(
        self,
    ) -> None:
        result = self._acceptance_result()
        with self.assertRaises(InvalidReportError):
            ComponentEvaluationReport(
                component="demo-lib",
                purpose="document parsing",
                criteria_version=result.criteria_version,
                criteria_frozen_at=result.criteria_frozen_at,
                tests=result.dimension_results.__len__(),
                passes=result.pass_count,
                failures=0,
                failure_types=(),
                risk=RiskLevel.LOW,
                proposed_use="document retrieval",
                do_not_use_for=(),
                decision=None,
                decided_by="sam",  # dangling metadata with no decision
            )


if __name__ == "__main__":
    unittest.main()
