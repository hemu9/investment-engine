"""Every evaluation artifact names the materiality rule that governed its
run (independent audit M3, `investment_engine.evaluation.materiality_provenance`).

Most DEVELOPMENT comparisons run under a 10% relative-magnitude TEST
CONVENTION (`corpus_cases.TEN_PERCENT_TEST_MATERIALITY_RULE`) -- neither the
production default (no rule: `NEEDS_RESEARCH`, nothing MATERIAL) nor a
canonical rule (none exists). Before this correction `run_historical_case()`
took a bare callable and no artifact recorded it, so a result produced under
the test convention was indistinguishable from one produced under the
production default."""

from __future__ import annotations

import dataclasses
import unittest

from investment_engine.change_discovery import CandidateStatus, ChangeFamily
from investment_engine.evaluation import (
    ThesisProvenance,
    CaseEvidenceProvenance,
    EvaluationPartition,
    HistoricalEvaluationCase,
    IdentifiedMaterialityRule,
    MaterialityRuleDescriptor,
    compare_benchmark_a_to_full_engine,
    compute_benchmark_b_repricings,
    compute_evaluation_metrics,
    run_historical_case,
)
from investment_engine.orchestration.daily_engine import ChangeDiscoveryRequest

from tests.evaluation.corpus_cases import TEN_PERCENT_TEST_MATERIALITY_RULE, build_corpus
from tests.orchestration.fixtures import (
    build_grounded_thesis_version,
    new_daily_engine_bundle,
    repos_from_bundle,
    seed_two_quarters,
    ten_percent_materiality_rule,
    utc,
)
from tests.repricing.fixtures import new_engine_bundle as new_repricing_engine_bundle
from tests.categories import requires_corpus_v1

_TEST_CONVENTION = TEN_PERCENT_TEST_MATERIALITY_RULE.descriptor
_REQUEST = ChangeDiscoveryRequest(company_id="CO-1", security_id="SEC-1", metric_id="REVENUE", change_family=ChangeFamily.DEMAND)


def _bundle():
    """One comparable REVENUE change, 100 -> 150 (+50%): MATERIAL under the
    test convention, NEEDS_RESEARCH under the production default."""
    bundle = new_daily_engine_bundle()
    build_grounded_thesis_version(
        bundle, "TV-1", grounding_metric_id="REVENUE", grounding_change_family=ChangeFamily.DEMAND,
        as_of=utc(2025, 1, 10), company_id="CO-1", security_id="SEC-1",
    )
    seed_two_quarters(
        bundle, metric_id="REVENUE", company_id="CO-1", q1_value=100.0, q2_value=150.0,
        q1_at=utc(2025, 2, 1), q2_at=utc(2025, 5, 1),
    )
    return bundle


def _run(bundle, materiality_rule, *, case_id="CASE-M3"):
    case = HistoricalEvaluationCase(
        case_id=case_id, company_id="CO-1", security_id="SEC-1", evaluation_date=utc(2025, 5, 2),
        methodology_version="methodology_v2.4", thesis_version_id="TV-1", human_decision_id=None,
        partition=EvaluationPartition.DEVELOPMENT, thesis_provenance=ThesisProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
        evidence_provenance=CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
    )
    return run_historical_case(
        case, repos=repos_from_bundle(bundle), recorded_at=utc(2025, 5, 2),
        additional_change_discovery_requests=(_REQUEST,), materiality_rule=materiality_rule,
    )


def _benchmark_b(run_result, bundle):
    return compute_benchmark_b_repricings(
        run_result, change_candidates=bundle["change_candidates"], repricing_engine=new_repricing_engine_bundle()["engine"],
        real_world_identity_security_ids=frozenset(), bridge_security_mappings={}, real_evidence_lookup=lambda source_id: None,
    )


class EveryArtifactNamesItsRuleTests(unittest.TestCase):
    def test_a_run_under_the_test_convention_names_it_on_every_artifact(self) -> None:
        bundle = _bundle()
        result = _run(bundle, TEN_PERCENT_TEST_MATERIALITY_RULE)
        self.assertEqual(result.materiality_rule, _TEST_CONVENTION)

        benchmark_a = compare_benchmark_a_to_full_engine(result)
        self.assertEqual(benchmark_a.benchmark_a_candidate_ids, ("CASE-M3-1",))  # MATERIAL -> PROMOTED
        self.assertEqual(benchmark_a.materiality_rule, _TEST_CONVENTION)

        benchmark_b = _benchmark_b(result, bundle)
        self.assertEqual(benchmark_b.candidate_ids, ("CASE-M3-1",))
        self.assertEqual(benchmark_b.materiality_rule, _TEST_CONVENTION)

        metrics = compute_evaluation_metrics([result], judgments=[], failures=[])
        self.assertEqual(metrics.materiality_rule_by_case, (("CASE-M3", _TEST_CONVENTION),))

    def test_the_same_run_without_a_rule_reports_none_and_promotes_nothing(self) -> None:
        # The production default: the identical comparison is NEEDS_RESEARCH, never MATERIAL --
        # and the artifacts say "no rule", so the two runs can never be mistaken for each other.
        bundle = _bundle()
        result = _run(bundle, None)
        self.assertIsNone(result.materiality_rule)
        candidate = bundle["change_candidates"].get("CASE-M3-1")
        self.assertEqual(candidate.magnitude, 50.0)  # the same +50% comparison ...
        self.assertEqual(candidate.materiality_status.value, "NEEDS_RESEARCH")  # ... never decided MATERIAL
        self.assertIs(candidate.status, CandidateStatus.PENDING)

        benchmark_a = compare_benchmark_a_to_full_engine(result)
        self.assertEqual(benchmark_a.benchmark_a_candidate_ids, ())
        self.assertIsNone(benchmark_a.materiality_rule)
        self.assertIsNone(_benchmark_b(result, bundle).materiality_rule)
        metrics = compute_evaluation_metrics([result], judgments=[], failures=[])
        self.assertEqual(metrics.materiality_rule_by_case, (("CASE-M3", None),))

    def test_artifacts_carry_the_descriptor_never_the_callable(self) -> None:
        self.assertEqual({f.name: f.type for f in dataclasses.fields(MaterialityRuleDescriptor)}, {"rule_id": "str", "semantics": "str"})
        result = _run(_bundle(), TEN_PERCENT_TEST_MATERIALITY_RULE)
        self.assertIs(type(result.materiality_rule), MaterialityRuleDescriptor)
        with self.assertRaisesRegex(ValueError, "MaterialityRuleDescriptor"):
            dataclasses.replace(result, materiality_rule=TEN_PERCENT_TEST_MATERIALITY_RULE)

    def test_the_test_convention_states_it_is_not_canonical(self) -> None:
        self.assertTrue(_TEST_CONVENTION.rule_id.startswith("TEST-CONVENTION-"))
        self.assertIn("not a validated, approved or canonical", _TEST_CONVENTION.semantics)


class NoUnnamedRuleTests(unittest.TestCase):
    """Adversarial: no path lets a run execute a rule its artifact does not name."""

    def test_a_bare_callable_is_refused_before_anything_runs(self) -> None:
        bundle = _bundle()
        with self.assertRaisesRegex(TypeError, "IdentifiedMaterialityRule"):
            _run(bundle, ten_percent_materiality_rule)
        self.assertIsNone(bundle["change_candidates"].get("CASE-M3-1"))

    def test_replaying_a_case_on_the_same_repositories_is_refused(self) -> None:
        # The replay would REUSE CASE-M3-1, whose MATERIAL status the test convention decided,
        # under an artifact claiming the production default (or any other rule).
        bundle = _bundle()
        _run(bundle, TEN_PERCENT_TEST_MATERIALITY_RULE)
        for replay_rule in (None, TEN_PERCENT_TEST_MATERIALITY_RULE):
            with self.subTest(replay_rule=replay_rule), self.assertRaisesRegex(ValueError, r"reused Change Discovery candidate\(s\) \['CASE-M3-1'\]"):
                _run(bundle, replay_rule)

    def test_one_rule_id_stated_with_two_semantics_is_refused(self) -> None:
        first = _run(_bundle(), TEN_PERCENT_TEST_MATERIALITY_RULE, case_id="CASE-A")
        second = _run(_bundle(), TEN_PERCENT_TEST_MATERIALITY_RULE, case_id="CASE-B")
        restated = dataclasses.replace(
            second, materiality_rule=MaterialityRuleDescriptor(rule_id=_TEST_CONVENTION.rule_id, semantics="MATERIAL iff |magnitude| >= 5%"),
        )
        with self.assertRaisesRegex(ValueError, "different semantics"):
            compute_evaluation_metrics([first, restated], judgments=[], failures=[])
        # The same id with the same semantics is one rule, reported per case.
        metrics = compute_evaluation_metrics([second, first], judgments=[], failures=[])
        self.assertEqual(metrics.materiality_rule_by_case, (("CASE-A", _TEST_CONVENTION), ("CASE-B", _TEST_CONVENTION)))

    def test_descriptor_and_rule_are_validated(self) -> None:
        for rule_id, semantics in (("", "s"), ("  ", "s"), ("ID", ""), ("ID", None)):
            with self.subTest(rule_id=rule_id, semantics=semantics), self.assertRaises(ValueError):
                MaterialityRuleDescriptor(rule_id=rule_id, semantics=semantics)
        with self.assertRaises(ValueError):
            IdentifiedMaterialityRule(_TEST_CONVENTION, rule="not callable")
        with self.assertRaises(ValueError):
            IdentifiedMaterialityRule(descriptor="ID", rule=ten_percent_materiality_rule)


@requires_corpus_v1
class DevelopmentCorpusRuleReportTests(unittest.TestCase):
    def test_the_metrics_report_which_development_cases_ran_under_the_test_convention(self) -> None:
        # Pre-correction these nine cases' metrics carried no trace of the fact that five of
        # them ran under the test convention and four under the production default.
        results = [r for _, r in build_corpus()]
        metrics = compute_evaluation_metrics(results, judgments=[], failures=[])
        self.assertEqual(
            dict(metrics.materiality_rule_by_case),
            {
                "CASE-AAPL-FISCAL-CALENDAR": _TEST_CONVENTION,
                "CASE-SMG-CONCEPT-TRANSITION": _TEST_CONVENTION,
                "CASE-MERCK-SUCCESS": _TEST_CONVENTION,
                "CASE-DOW-NARRATIVE-NUANCE": _TEST_CONVENTION,
                "CASE-WMT-HUMAN-DECISION": _TEST_CONVENTION,
                "CASE-TRV-SOURCE-MISSING": None,
                "CASE-AMGN-QUIET-DAY": None,
                "CASE-MCD-COMP-SALES-DECELERATION": None,
                "CASE-HON-BACKLOG-GAP": None,
            },
        )


if __name__ == "__main__":
    unittest.main()
