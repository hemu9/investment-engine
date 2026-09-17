"""Tests for investment_engine.external_components.acceptance.

Covers Phase 0.5 required behaviors:
  #2 evaluation results distinguish pass/fail/error/missing states
  #4 acceptance criteria can be frozen before evaluation
  #5 attempts to modify frozen criteria after results are observed are
     rejected or require a new evaluation version
  #8 malformed provider outputs fail validation explicitly rather than
     silently falling back

Plus the Phase 0.5 review's point 1: frozen criteria must actually freeze
the decision rule. A Criterion no longer embeds a callable that could close
over mutable state; it references an immutable, versioned, registered
evaluator instead.
"""

from __future__ import annotations

import unittest
import uuid

from investment_engine.external_components.acceptance import (
    AcceptanceDimension,
    AcceptanceSuite,
    Criterion,
    CriteriaSet,
    EvaluationOutcome,
    register_evaluator,
)
from investment_engine.external_components.errors import (
    CriteriaFrozenError,
    CriteriaNotFrozenError,
    EvaluatorAlreadyRegisteredError,
)


def _uid(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def _passing(parameters, evidence):
    return EvaluationOutcome.PASS


def _failing(parameters, evidence):
    return EvaluationOutcome.FAIL


def _explosive(parameters, evidence):
    raise ValueError("malformed evidence")


def _threshold(parameters, evidence):
    return EvaluationOutcome.PASS if evidence <= parameters["threshold"] else EvaluationOutcome.FAIL


def _register(name_hint, fn) -> tuple[str, str]:
    evaluator_id = _uid(name_hint)
    register_evaluator(evaluator_id, "1", fn)
    return evaluator_id, "1"


def _criterion(dimension, fn, *, criterion_id=None, parameters=None) -> Criterion:
    evaluator_id, version = _register(fn.__name__, fn)
    return Criterion(
        criterion_id=criterion_id or _uid("crit"),
        dimension=dimension,
        description=fn.__name__,
        evaluator_id=evaluator_id,
        evaluator_version=version,
        parameters=parameters or {},
    )


class EvaluatorRegistryTests(unittest.TestCase):
    def test_re_registering_same_id_version_with_a_different_function_is_rejected(self) -> None:
        evaluator_id = _uid("dupe")
        register_evaluator(evaluator_id, "1", _passing)
        with self.assertRaises(EvaluatorAlreadyRegisteredError):
            register_evaluator(evaluator_id, "1", _failing)

    def test_registering_the_same_function_object_twice_is_a_no_op(self) -> None:
        evaluator_id = _uid("idempotent")
        register_evaluator(evaluator_id, "1", _passing)
        register_evaluator(evaluator_id, "1", _passing)  # same fn object -> fine


class CriteriaSetTests(unittest.TestCase):
    def test_requires_at_least_one_criterion(self) -> None:
        with self.assertRaises(ValueError):
            CriteriaSet("demo", [])

    def test_rejects_duplicate_criterion_ids(self) -> None:
        c1 = _criterion(AcceptanceDimension.CORRECTNESS, _passing, criterion_id="dup")
        c2 = _criterion(AcceptanceDimension.TEST_COVERAGE, _passing, criterion_id="dup")
        with self.assertRaises(ValueError):
            CriteriaSet("demo", [c1, c2])

    def test_cannot_build_suite_before_freezing(self) -> None:
        criteria = CriteriaSet("demo", [_criterion(AcceptanceDimension.CORRECTNESS, _passing)])
        with self.assertRaises(CriteriaNotFrozenError):
            AcceptanceSuite(criteria)

    def test_freezing_twice_is_rejected(self) -> None:
        criteria = CriteriaSet("demo", [_criterion(AcceptanceDimension.CORRECTNESS, _passing)])
        criteria.freeze()
        with self.assertRaises(CriteriaFrozenError):
            criteria.freeze()

    def test_criteria_cannot_be_reassigned_after_construction(self) -> None:
        criteria = CriteriaSet("demo", [_criterion(AcceptanceDimension.CORRECTNESS, _passing)])
        with self.assertRaises(AttributeError):
            criteria.criteria = ()  # type: ignore[misc]

    def test_criterion_parameters_cannot_be_mutated_directly(self) -> None:
        criterion = _criterion(AcceptanceDimension.CORRECTNESS, _passing, parameters={"a": 1})
        with self.assertRaises(TypeError):
            criterion.parameters["a"] = 2  # type: ignore[index]

    def test_revise_requires_frozen_source_and_a_reason_and_changes_fingerprint(self) -> None:
        original = _criterion(AcceptanceDimension.CORRECTNESS, _passing)
        criteria = CriteriaSet("demo", [original])
        new_criterion = _criterion(AcceptanceDimension.CORRECTNESS, _failing)

        with self.assertRaises(ValueError):
            criteria.revise([new_criterion], reason="tightening")

        criteria.freeze()
        original_fingerprint = criteria.fingerprint

        with self.assertRaises(ValueError):
            criteria.revise([new_criterion], reason="")

        revised = criteria.revise([new_criterion], reason="tightening after review")
        self.assertEqual(revised.version, 2)
        self.assertIs(revised.supersedes, criteria)
        self.assertFalse(revised.is_frozen)
        self.assertNotEqual(revised.fingerprint, original_fingerprint)
        # the original is untouched:
        self.assertEqual(criteria.version, 1)
        self.assertEqual(criteria.fingerprint, original_fingerprint)

    def test_mutating_caller_owned_parameters_after_construction_cannot_change_frozen_behavior(
        self,
    ) -> None:
        """Reproduces the exact attack scenario from the Phase 0.5 review:
        freeze criteria v1, mutate the state a check function would have
        closed over, rerun v1, and prove the outcome is unchanged."""
        params = {"threshold": 0.5}
        evaluator_id, version = _register("threshold", _threshold)
        criterion = Criterion(
            criterion_id="perf",
            dimension=AcceptanceDimension.PERFORMANCE,
            description="latency under threshold",
            evaluator_id=evaluator_id,
            evaluator_version=version,
            parameters=params,
        )
        cs = CriteriaSet("demo", [criterion])
        cs.freeze()
        suite = AcceptanceSuite(cs)
        result_before = suite.run({AcceptanceDimension.PERFORMANCE: 0.6})
        self.assertEqual(result_before.dimension_results[0].outcome, EvaluationOutcome.FAIL)

        # Mutate the caller-owned dict that was passed in, after freeze().
        params["threshold"] = 0.9

        # Rerun the SAME frozen criteria version.
        suite_again = AcceptanceSuite(cs)
        result_after = suite_again.run({AcceptanceDimension.PERFORMANCE: 0.6})

        self.assertEqual(result_after.dimension_results[0].outcome, EvaluationOutcome.FAIL)
        self.assertEqual(cs.criteria[0].parameters["threshold"], 0.5)
        self.assertEqual(result_before.criteria_fingerprint, result_after.criteria_fingerprint)
        self.assertEqual(cs.version, 1)  # no new version was needed nor created


class AcceptanceSuiteRunTests(unittest.TestCase):
    @staticmethod
    def _frozen(criteria: list[Criterion]) -> CriteriaSet:
        cs = CriteriaSet("demo", criteria)
        cs.freeze()
        return cs

    def test_pass_fail_error_missing_are_distinguished(self) -> None:
        c1 = _criterion(AcceptanceDimension.CORRECTNESS, _passing)
        c2 = _criterion(AcceptanceDimension.TEST_COVERAGE, _failing)
        c3 = _criterion(AcceptanceDimension.ERROR_HANDLING, _explosive)
        c4 = _criterion(AcceptanceDimension.LICENSING, _passing)
        cs = self._frozen([c1, c2, c3, c4])
        suite = AcceptanceSuite(cs)
        result = suite.run(
            {
                AcceptanceDimension.CORRECTNESS: object(),
                AcceptanceDimension.TEST_COVERAGE: object(),
                AcceptanceDimension.ERROR_HANDLING: object(),
                # LICENSING evidence deliberately omitted -> MISSING
            }
        )
        outcomes = {r.dimension: r.outcome for r in result.dimension_results}
        self.assertEqual(outcomes[AcceptanceDimension.CORRECTNESS], EvaluationOutcome.PASS)
        self.assertEqual(outcomes[AcceptanceDimension.TEST_COVERAGE], EvaluationOutcome.FAIL)
        self.assertEqual(outcomes[AcceptanceDimension.ERROR_HANDLING], EvaluationOutcome.ERROR)
        self.assertEqual(outcomes[AcceptanceDimension.LICENSING], EvaluationOutcome.MISSING)
        self.assertEqual(result.pass_count, 1)
        self.assertEqual(result.fail_count, 1)
        self.assertEqual(result.error_count, 1)
        self.assertEqual(result.missing_count, 1)
        criterion_ids = {r.criterion_id for r in result.dimension_results}
        self.assertEqual(criterion_ids, {c1.criterion_id, c2.criterion_id, c3.criterion_id, c4.criterion_id})

    def test_malformed_evidence_fails_explicitly_not_silently(self) -> None:
        cs = self._frozen([_criterion(AcceptanceDimension.CORRECTNESS, _explosive)])
        suite = AcceptanceSuite(cs)
        result = suite.run({AcceptanceDimension.CORRECTNESS: object()})
        self.assertEqual(result.dimension_results[0].outcome, EvaluationOutcome.ERROR)
        self.assertIn("malformed evidence", result.dimension_results[0].detail)

    def test_check_returning_non_outcome_raises_typeerror(self) -> None:
        bad_id, bad_version = _register("bad", lambda parameters, evidence: "PASS")
        criterion = Criterion(
            criterion_id="bad",
            dimension=AcceptanceDimension.CORRECTNESS,
            description="bad",
            evaluator_id=bad_id,
            evaluator_version=bad_version,
        )
        cs = self._frozen([criterion])
        suite = AcceptanceSuite(cs)
        with self.assertRaises(TypeError):
            suite.run({AcceptanceDimension.CORRECTNESS: object()})

    def test_result_is_bound_to_frozen_criteria_version_and_fingerprint(self) -> None:
        cs = self._frozen([_criterion(AcceptanceDimension.CORRECTNESS, _passing)])
        suite = AcceptanceSuite(cs)
        result = suite.run({AcceptanceDimension.CORRECTNESS: object()})
        self.assertEqual(result.criteria_version, 1)
        self.assertEqual(result.criteria_frozen_at, cs.frozen_at)
        self.assertEqual(result.criteria_fingerprint, cs.fingerprint)


if __name__ == "__main__":
    unittest.main()
