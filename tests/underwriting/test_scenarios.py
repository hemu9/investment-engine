"""Tests for `ScenarioBranch`/`ScenarioSet`, per docs/ENGINE_SPEC.md
§36, §81.9, §81.13, and the approved Phase 8 design note.
"""

from __future__ import annotations

import unittest

from investment_engine.underwriting import ScenarioBranch, ScenarioLabel, ScenarioSet
from tests.underwriting.fixtures import (
    make_bull_base_bear_branches,
    make_insufficient_comparison,
    make_insufficient_reference_class_result,
    make_minimal_synthesis,
    make_ready_causal_analysis,
    make_scenario_set,
    new_underwriting_bundle,
    utc,
)


def _branch(**overrides) -> ScenarioBranch:
    defaults = dict(
        scenario_branch_id="BRANCH-1", label=ScenarioLabel.BASE, probability=0.5,
        key_assumptions=("Demand holds steady.",), conditions_required=("Pipeline converts on schedule.",),
        revenue_range=(100.0, 110.0), margin_range=(0.15, 0.2), fcf_range=(5.0, 10.0),
        capital_needs=None, valuation_method="reverse_dcf_forward", valuation_range=(30.0, 35.0),
        horizon_start=utc(2025, 6, 1), horizon_end=utc(2025, 12, 31),
    )
    defaults.update(overrides)
    return ScenarioBranch(**defaults)


class ScenarioBranchTests(unittest.TestCase):
    def test_valid_branch_is_accepted(self) -> None:
        branch = _branch()
        self.assertEqual(branch.label, ScenarioLabel.BASE)

    def test_branch_with_all_ranges_absent_is_accepted(self) -> None:
        # CLAUDE.md: never substitute a fabricated value when data is
        # unavailable -- every numeric range must be Optional.
        branch = _branch(revenue_range=None, margin_range=None, fcf_range=None, valuation_range=None, valuation_method=None, capital_needs=None)
        self.assertIsNone(branch.revenue_range)

    def test_probability_out_of_range_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _branch(probability=1.5)
        with self.assertRaises(ValueError):
            _branch(probability=-0.1)

    def test_probability_bool_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _branch(probability=True)

    def test_empty_key_assumptions_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _branch(key_assumptions=())

    def test_blank_key_assumption_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _branch(key_assumptions=("   ",))

    def test_empty_conditions_required_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _branch(conditions_required=())

    def test_inverted_revenue_range_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _branch(revenue_range=(110.0, 100.0))

    def test_inverted_valuation_range_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _branch(valuation_range=(35.0, 30.0))

    def test_degenerate_range_is_accepted(self) -> None:
        # Deliberately not rejected -- judging "false precision" is left
        # to analyst/reviewer judgment, not a numeric threshold this
        # module invents (see module docstring).
        branch = _branch(revenue_range=(100.0, 100.0))
        self.assertEqual(branch.revenue_range, (100.0, 100.0))

    def test_valuation_range_without_method_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _branch(valuation_method=None, valuation_range=(30.0, 35.0))

    def test_valuation_method_without_range_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _branch(valuation_method="reverse_dcf_forward", valuation_range=None)

    def test_blank_valuation_method_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _branch(valuation_method="   ", valuation_range=(30.0, 35.0))

    def test_inverted_horizon_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _branch(horizon_start=utc(2025, 12, 31), horizon_end=utc(2025, 6, 1))

    def test_naive_horizon_datetime_is_rejected(self) -> None:
        import datetime as dt
        with self.assertRaises(ValueError):
            _branch(horizon_start=dt.datetime(2025, 6, 1), horizon_end=utc(2025, 12, 31))

    def test_empty_scenario_branch_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _branch(scenario_branch_id="")

    def test_non_enum_label_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _branch(label="BASE")


class ScenarioSetTests(unittest.TestCase):
    def test_valid_scenario_set_is_accepted(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        scenario_set = make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        self.assertEqual(scenario_set.branch(ScenarioLabel.BULL).label, ScenarioLabel.BULL)
        self.assertIs(bundle["scenario_sets"].get("SS-1"), scenario_set)

    def test_wrong_branch_count_is_rejected(self) -> None:
        branches = make_bull_base_bear_branches(id_prefix="X")[:2]
        with self.assertRaises(ValueError):
            _scenario_set(branches=branches)

    def test_duplicate_label_is_rejected(self) -> None:
        bull, base, bear = make_bull_base_bear_branches(id_prefix="X")
        duplicate_bull = ScenarioBranch(
            scenario_branch_id="X-BULL-2", label=ScenarioLabel.BULL, probability=bear.probability,
            key_assumptions=bear.key_assumptions, conditions_required=bear.conditions_required,
            revenue_range=None, margin_range=None, fcf_range=None, capital_needs=None,
            valuation_method=None, valuation_range=None, horizon_start=None, horizon_end=None,
        )
        with self.assertRaises(ValueError):
            _scenario_set(branches=(bull, base, duplicate_bull))

    def test_probabilities_not_summing_to_one_is_rejected(self) -> None:
        branches = make_bull_base_bear_branches(id_prefix="X", probabilities=(0.3, 0.3, 0.3))
        with self.assertRaises(ValueError):
            _scenario_set(branches=branches)

    def test_probabilities_summing_to_one_within_float_tolerance_is_accepted(self) -> None:
        branches = make_bull_base_bear_branches(id_prefix="X", probabilities=(0.1, 0.2, 0.7))
        scenario_set = _scenario_set(branches=branches)
        self.assertEqual(len(scenario_set.branches), 3)

    def test_naive_datetime_is_rejected(self) -> None:
        import datetime as dt
        with self.assertRaises(ValueError):
            _scenario_set(as_of_time=dt.datetime(2025, 1, 2))

    def test_empty_causal_analysis_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _scenario_set(causal_analysis_id="")

    def test_non_scenario_branch_entry_is_rejected(self) -> None:
        bull, base, bear = make_bull_base_bear_branches(id_prefix="X")
        with self.assertRaises(ValueError):
            _scenario_set(branches=(bull, base, "not-a-branch"))


class ScenarioSetRepositoryReferentialIntegrityTests(unittest.TestCase):
    def test_duplicate_scenario_set_id_is_rejected(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        with self.assertRaises(ValueError):
            make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))

    def test_missing_causal_analysis_is_rejected(self) -> None:
        bundle = new_underwriting_bundle()
        with self.assertRaises(ValueError):
            make_scenario_set(bundle, "SS-1", causal_analysis_id="DOES-NOT-EXIST", as_of=utc(2025, 1, 2))

    def test_mismatched_company_id_against_causal_analysis_is_rejected(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", company_id="COMPANY-1", as_of=utc(2025, 1, 1))
        with self.assertRaises(ValueError):
            make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", company_id="COMPANY-2", as_of=utc(2025, 1, 2))

    def test_mismatched_security_id_against_causal_analysis_is_rejected(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", security_id="SEC-1", as_of=utc(2025, 1, 1))
        with self.assertRaises(ValueError):
            make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", security_id="SEC-2", as_of=utc(2025, 1, 2))

    def test_pit_violation_before_causal_analysis_is_rejected(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 10))
        with self.assertRaises(ValueError):
            make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 1))

    def test_missing_reference_class_selection_result_is_rejected(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        with self.assertRaises(ValueError):
            make_scenario_set(
                bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2),
                reference_class_selection_result_id="DOES-NOT-EXIST",
            )

    def test_reference_class_selection_result_company_mismatch_is_rejected(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", company_id="COMPANY-1", as_of=utc(2025, 1, 1))
        rc = make_insufficient_reference_class_result(bundle, "RCQ-1", company_id="COMPANY-2", as_of=utc(2025, 1, 1))
        with self.assertRaises(ValueError):
            make_scenario_set(
                bundle, "SS-1", causal_analysis_id="CA-1", company_id="COMPANY-1", as_of=utc(2025, 1, 2),
                reference_class_selection_result_id=rc.selection_result_id,
            )

    def test_valid_reference_class_selection_result_is_accepted(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        rc = make_insufficient_reference_class_result(bundle, "RCQ-1", as_of=utc(2025, 1, 1))
        scenario_set = make_scenario_set(
            bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2),
            reference_class_selection_result_id=rc.selection_result_id,
        )
        self.assertEqual(scenario_set.reference_class_selection_result_id, rc.selection_result_id)

    def test_missing_inside_outside_comparison_is_rejected(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        with self.assertRaises(ValueError):
            make_scenario_set(
                bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2),
                inside_outside_comparison_id="DOES-NOT-EXIST",
            )

    def test_valid_inside_outside_comparison_is_accepted(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        rc = make_insufficient_reference_class_result(bundle, "RCQ-1", as_of=utc(2025, 1, 1))
        synthesis = make_minimal_synthesis(bundle, "SYN-1", as_of=utc(2025, 1, 1))
        comparison = make_insufficient_comparison(
            bundle, "CMP-1", research_synthesis_id=synthesis.synthesis_id,
            reference_class_selection_result_id=rc.selection_result_id, as_of=utc(2025, 1, 2),
        )
        scenario_set = make_scenario_set(
            bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 3),
            inside_outside_comparison_id=comparison.comparison_id,
        )
        self.assertEqual(scenario_set.inside_outside_comparison_id, comparison.comparison_id)

    def test_missing_expectations_interpretation_is_rejected(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        with self.assertRaises(ValueError):
            make_scenario_set(
                bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2),
                expectations_interpretation_id="DOES-NOT-EXIST",
            )


class ScenarioSetRepositoryTamperingTests(unittest.TestCase):
    """Proves `InMemoryScenarioSetRepository.add()` independently
    re-validates -- including every nested `ScenarioBranch` -- rather
    than trusting that `__post_init__` already ran successfully at
    construction, matching the shared-validator defense-in-depth
    pattern finalized in Phase 7 (commit 9483bf9)."""

    def test_repository_rejects_a_branch_probability_tampered_after_construction(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        branches = make_bull_base_bear_branches(id_prefix="X")
        scenario_set = ScenarioSet(
            scenario_set_id="SS-1", run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1", causal_analysis_id="CA-1",
            reference_class_selection_result_id=None, inside_outside_comparison_id=None, expectations_interpretation_id=None,
            branches=branches, as_of_time=utc(2025, 1, 2), detected_at=utc(2025, 1, 2), ingested_at=utc(2025, 1, 2), recorded_at=utc(2025, 1, 2),
        )
        # Valid at construction; tamper a NESTED branch's probability
        # after the fact so the set's own probabilities no longer sum
        # to 1 -- only the repository's own re-validation (which
        # re-walks every branch) can catch this.
        object.__setattr__(scenario_set.branches[0], "probability", 0.99)
        with self.assertRaises(ValueError):
            bundle["scenario_sets"].add(scenario_set)

    def test_repository_rejects_a_branch_label_tampered_into_a_duplicate(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        branches = make_bull_base_bear_branches(id_prefix="X")
        scenario_set = ScenarioSet(
            scenario_set_id="SS-1", run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1", causal_analysis_id="CA-1",
            reference_class_selection_result_id=None, inside_outside_comparison_id=None, expectations_interpretation_id=None,
            branches=branches, as_of_time=utc(2025, 1, 2), detected_at=utc(2025, 1, 2), ingested_at=utc(2025, 1, 2), recorded_at=utc(2025, 1, 2),
        )
        object.__setattr__(scenario_set.branches[2], "label", ScenarioLabel.BULL)  # BEAR -> BULL, now two BULLs
        with self.assertRaises(ValueError):
            bundle["scenario_sets"].add(scenario_set)

    def test_repository_rejects_a_company_id_tampered_after_construction(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", company_id="COMPANY-1", as_of=utc(2025, 1, 1))
        branches = make_bull_base_bear_branches(id_prefix="X")
        scenario_set = ScenarioSet(
            scenario_set_id="SS-1", run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1", causal_analysis_id="CA-1",
            reference_class_selection_result_id=None, inside_outside_comparison_id=None, expectations_interpretation_id=None,
            branches=branches, as_of_time=utc(2025, 1, 2), detected_at=utc(2025, 1, 2), ingested_at=utc(2025, 1, 2), recorded_at=utc(2025, 1, 2),
        )
        object.__setattr__(scenario_set, "company_id", "COMPANY-TAMPERED")
        with self.assertRaises(ValueError):
            bundle["scenario_sets"].add(scenario_set)


class ScopeTests(unittest.TestCase):
    def test_no_scenario_level_recommendation_or_score_field_exists(self) -> None:
        import dataclasses
        field_names = {f.name for f in dataclasses.fields(ScenarioSet)} | {f.name for f in dataclasses.fields(ScenarioBranch)}
        disallowed = {"recommendation", "buy", "sell", "hold", "action", "sizing", "expected_value", "classification", "validated_asymmetry_class"}
        self.assertFalse(field_names & disallowed, field_names & disallowed)

    def test_underwriting_package_does_not_import_forecasts_package(self) -> None:
        import ast
        import investment_engine.underwriting.scenarios as scenarios_module
        import investment_engine.underwriting.completeness as completeness_module

        for module in (scenarios_module, completeness_module):
            with open(module.__file__) as f:
                tree = ast.parse(f.read())
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module:
                    self.assertNotIn("investment_engine.forecasts", node.module)


def _scenario_set(**overrides) -> ScenarioSet:
    defaults = dict(
        scenario_set_id="SS-STANDALONE", run_id="r", methodology_version="methodology_v2.2",
        company_id="COMPANY-1", security_id="SEC-1", causal_analysis_id="CA-STANDALONE",
        reference_class_selection_result_id=None, inside_outside_comparison_id=None, expectations_interpretation_id=None,
        branches=make_bull_base_bear_branches(id_prefix="STANDALONE"),
        as_of_time=utc(2025, 1, 2), detected_at=utc(2025, 1, 2), ingested_at=utc(2025, 1, 2), recorded_at=utc(2025, 1, 2),
    )
    defaults.update(overrides)
    return ScenarioSet(**defaults)


if __name__ == "__main__":
    unittest.main()
