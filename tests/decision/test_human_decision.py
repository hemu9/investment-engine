"""Tests for `HumanDecision`/`InMemoryHumanDecisionRepository` (Slice 1
only), per docs/ENGINE_SPEC.md §40-41 and
docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md. No comparison-assembly
logic and no golden cases here -- see the module docstrings for why
those are Slice 2/3.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.decision import DecisionAction, DecisionExecutionContext, HumanDecision
from tests.decision.fixtures import make_human_decision, new_decision_bundle, utc
from tests.thesis.test_thesis_version import _build_minimal_thesis_ingredients


def _minimal_execution_context(**overrides) -> DecisionExecutionContext:
    defaults = dict(
        decision_timestamp=utc(2025, 6, 1), market_session_state=None, earliest_executable_timestamp=None,
        evaluation_entry_price=None, execution_price_method=None, reference_execution_price=None,
        spread_slippage_assumption=None, liquidity_state=None,
    )
    defaults.update(overrides)
    return DecisionExecutionContext(**defaults)


class DecisionActionTests(unittest.TestCase):
    def test_all_eight_canonical_values_are_constructible(self) -> None:
        self.assertEqual(
            {member.value for member in DecisionAction},
            {"BUY", "ADD", "HOLD", "TRIM", "EXIT", "WATCH", "AVOID", "NO_ACTION"},
        )


class DecisionExecutionContextTests(unittest.TestCase):
    def test_minimal_context_with_only_decision_timestamp_is_accepted(self) -> None:
        context = _minimal_execution_context()
        self.assertEqual(context.decision_timestamp, utc(2025, 6, 1))
        self.assertIsNone(context.market_session_state)
        self.assertIsNone(context.earliest_executable_timestamp)
        self.assertIsNone(context.evaluation_entry_price)
        self.assertIsNone(context.execution_price_method)
        self.assertIsNone(context.reference_execution_price)
        self.assertIsNone(context.spread_slippage_assumption)
        self.assertIsNone(context.liquidity_state)

    def test_fully_populated_context_preserves_all_available_fields(self) -> None:
        context = _minimal_execution_context(
            market_session_state="REGULAR_HOURS", earliest_executable_timestamp=utc(2025, 6, 2),
            evaluation_entry_price=123.45, execution_price_method="NEXT_OPEN",
            reference_execution_price=123.50, spread_slippage_assumption="10 bps assumed slippage",
            liquidity_state="NORMAL",
        )
        self.assertEqual(context.market_session_state, "REGULAR_HOURS")
        self.assertEqual(context.earliest_executable_timestamp, utc(2025, 6, 2))
        self.assertEqual(context.evaluation_entry_price, 123.45)
        self.assertEqual(context.execution_price_method, "NEXT_OPEN")
        self.assertEqual(context.reference_execution_price, 123.50)
        self.assertEqual(context.spread_slippage_assumption, "10 bps assumed slippage")
        self.assertEqual(context.liquidity_state, "NORMAL")

    def test_naive_decision_timestamp_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _minimal_execution_context(decision_timestamp=dt.datetime(2025, 6, 1))

    def test_naive_earliest_executable_timestamp_is_rejected_when_present(self) -> None:
        with self.assertRaises(ValueError):
            _minimal_execution_context(earliest_executable_timestamp=dt.datetime(2025, 6, 2))

    def test_blank_market_session_state_is_rejected_when_present(self) -> None:
        with self.assertRaises(ValueError):
            _minimal_execution_context(market_session_state="   ")

    def test_blank_execution_price_method_is_rejected_when_present(self) -> None:
        with self.assertRaises(ValueError):
            _minimal_execution_context(execution_price_method="")

    def test_blank_spread_slippage_assumption_is_rejected_when_present(self) -> None:
        with self.assertRaises(ValueError):
            _minimal_execution_context(spread_slippage_assumption="  ")

    def test_blank_liquidity_state_is_rejected_when_present(self) -> None:
        with self.assertRaises(ValueError):
            _minimal_execution_context(liquidity_state="")

    def test_non_positive_evaluation_entry_price_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _minimal_execution_context(evaluation_entry_price=0.0)

    def test_non_numeric_reference_execution_price_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _minimal_execution_context(reference_execution_price="123.45")


class HumanDecisionConstructionTests(unittest.TestCase):
    def _kwargs(self, **overrides) -> dict:
        defaults = dict(
            decision_id="HD-1", previous_decision_id=None,
            run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1",
            current_thesis_version_id="TV-1", previous_thesis_version_id=None,
            decision_action=DecisionAction.WATCH, decision_reason="Monitoring only.", decision_rule_invoked=None,
            expected_value_old=None, expected_value_new=None, portfolio_impact=None,
            execution_context=_minimal_execution_context(),
            as_of_time=utc(2025, 6, 1), detected_at=utc(2025, 6, 1), ingested_at=utc(2025, 6, 1), recorded_at=utc(2025, 6, 1),
        )
        defaults.update(overrides)
        return defaults

    def test_execution_context_must_be_a_decision_execution_context(self) -> None:
        with self.assertRaises(ValueError):
            HumanDecision(**self._kwargs(execution_context="not a context"))

    def test_valid_minimal_decision_is_accepted(self) -> None:
        decision = HumanDecision(**self._kwargs())
        self.assertEqual(decision.decision_action, DecisionAction.WATCH)
        self.assertIsNone(decision.previous_thesis_version_id)
        self.assertIsNone(decision.previous_decision_id)

    def test_blank_decision_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            HumanDecision(**self._kwargs(decision_id="  "))

    def test_blank_previous_decision_id_is_rejected_when_present(self) -> None:
        with self.assertRaises(ValueError):
            HumanDecision(**self._kwargs(previous_decision_id=""))

    def test_non_blank_previous_decision_id_is_accepted(self) -> None:
        decision = HumanDecision(**self._kwargs(previous_decision_id="HD-0"))
        self.assertEqual(decision.previous_decision_id, "HD-0")

    def test_blank_company_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            HumanDecision(**self._kwargs(company_id=""))

    def test_blank_current_thesis_version_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            HumanDecision(**self._kwargs(current_thesis_version_id="   "))

    def test_blank_previous_thesis_version_id_is_rejected_when_present(self) -> None:
        with self.assertRaises(ValueError):
            HumanDecision(**self._kwargs(previous_thesis_version_id=""))

    def test_non_decision_action_member_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            HumanDecision(**self._kwargs(decision_action="WATCH"))

    def test_blank_decision_reason_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            HumanDecision(**self._kwargs(decision_reason=""))

    def test_decision_reason_with_no_material_change_is_a_legitimate_case(self) -> None:
        # §40's own worked example -- explicitly not an invalid state.
        decision = HumanDecision(
            **self._kwargs(decision_reason="No material thesis variable changed. User wants to trim because of recent volatility.")
        )
        self.assertIn("volatility", decision.decision_reason)

    def test_blank_decision_rule_invoked_is_rejected_when_present(self) -> None:
        with self.assertRaises(ValueError):
            HumanDecision(**self._kwargs(decision_rule_invoked="   "))

    def test_none_decision_rule_invoked_is_accepted(self) -> None:
        decision = HumanDecision(**self._kwargs(decision_rule_invoked=None))
        self.assertIsNone(decision.decision_rule_invoked)

    def test_free_text_decision_rule_invoked_is_accepted(self) -> None:
        decision = HumanDecision(**self._kwargs(decision_rule_invoked="Stop-loss discipline: trim on drawdown > 20%."))
        self.assertEqual(decision.decision_rule_invoked, "Stop-loss discipline: trim on drawdown > 20%.")

    def test_expected_value_old_must_be_none(self) -> None:
        with self.assertRaises(ValueError):
            HumanDecision(**self._kwargs(expected_value_old=100.0))

    def test_expected_value_new_must_be_none(self) -> None:
        with self.assertRaises(ValueError):
            HumanDecision(**self._kwargs(expected_value_new=100.0))

    def test_portfolio_impact_must_be_none(self) -> None:
        with self.assertRaises(ValueError):
            HumanDecision(**self._kwargs(portfolio_impact="5% of book"))

    def test_naive_as_of_time_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            HumanDecision(**self._kwargs(as_of_time=dt.datetime(2025, 6, 1)))

    def test_naive_recorded_at_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            HumanDecision(**self._kwargs(recorded_at=dt.datetime(2025, 6, 1)))


class HumanDecisionRepositoryHappyPathTests(unittest.TestCase):
    def test_root_decision_with_no_predecessors_persists(self) -> None:
        bundle = new_decision_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)
        from tests.thesis.fixtures import make_thesis_version

        thesis = make_thesis_version(
            bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=ingredients["as_of"],
        )
        decision = make_human_decision(
            bundle, "HD-1", current_thesis_version_id=thesis.thesis_version_id, as_of=ingredients["as_of"],
        )
        self.assertIs(bundle["human_decisions"].get("HD-1"), decision)
        self.assertIsNone(decision.previous_thesis_version_id)
        self.assertIsNone(decision.previous_decision_id)

    def test_for_company_returns_only_that_companys_decisions(self) -> None:
        bundle = new_decision_bundle()
        from tests.thesis.fixtures import make_thesis_version

        ing1 = _build_minimal_thesis_ingredients(bundle, ca_id="CA-1", ss_id="SS-1", survival_id="SURV-1", vaa_id="VAA-1")
        ing2 = _build_minimal_thesis_ingredients(
            bundle, ca_id="CA-2", ss_id="SS-2", survival_id="SURV-2", vaa_id="VAA-2",
            company_id="COMPANY-OTHER", security_id="SEC-OTHER",
        )
        thesis1 = make_thesis_version(bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=ing1["as_of"])
        thesis2 = make_thesis_version(
            bundle, "TV-2", scenario_set_id="SS-2", validated_asymmetry_assessment_id="VAA-2", as_of=ing2["as_of"],
            company_id="COMPANY-OTHER", security_id="SEC-OTHER",
        )
        make_human_decision(bundle, "HD-1", current_thesis_version_id="TV-1", as_of=ing1["as_of"])
        make_human_decision(
            bundle, "HD-2", current_thesis_version_id="TV-2", as_of=ing2["as_of"],
            company_id="COMPANY-OTHER", security_id="SEC-OTHER",
        )
        self.assertEqual({d.decision_id for d in bundle["human_decisions"].for_company("COMPANY-1")}, {"HD-1"})
        self.assertEqual({d.decision_id for d in bundle["human_decisions"].for_company("COMPANY-OTHER")}, {"HD-2"})

    def test_duplicate_decision_id_is_rejected(self) -> None:
        bundle = new_decision_bundle()
        from tests.thesis.fixtures import make_thesis_version

        ingredients = _build_minimal_thesis_ingredients(bundle)
        make_thesis_version(bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=ingredients["as_of"])
        make_human_decision(bundle, "HD-1", current_thesis_version_id="TV-1", as_of=ingredients["as_of"])
        with self.assertRaises(ValueError):
            make_human_decision(bundle, "HD-1", current_thesis_version_id="TV-1", as_of=ingredients["as_of"])

    def test_decision_with_a_predecessor_thesis_version_and_predecessor_decision_persists(self) -> None:
        bundle = new_decision_bundle()
        from tests.thesis.fixtures import make_thesis_version

        ing_root = _build_minimal_thesis_ingredients(bundle, ca_id="CA-ROOT", ss_id="SS-ROOT", survival_id="SURV-ROOT", vaa_id="VAA-ROOT", as_of=utc(2025, 6, 1))
        ing_second = _build_minimal_thesis_ingredients(bundle, ca_id="CA-SECOND", ss_id="SS-SECOND", survival_id="SURV-SECOND", vaa_id="VAA-SECOND", as_of=utc(2025, 9, 1))
        root_thesis = make_thesis_version(bundle, "TV-ROOT", thesis_id="THESIS-A", scenario_set_id="SS-ROOT", validated_asymmetry_assessment_id="VAA-ROOT", as_of=ing_root["as_of"])
        second_thesis = make_thesis_version(
            bundle, "TV-SECOND", thesis_id="THESIS-A", previous_thesis_version_id="TV-ROOT",
            scenario_set_id="SS-SECOND", validated_asymmetry_assessment_id="VAA-SECOND", as_of=ing_second["as_of"],
        )
        first_decision = make_human_decision(bundle, "HD-1", current_thesis_version_id="TV-ROOT", as_of=ing_root["as_of"])
        second_decision = make_human_decision(
            bundle, "HD-2", previous_decision_id="HD-1",
            current_thesis_version_id="TV-SECOND", previous_thesis_version_id="TV-ROOT",
            decision_action=DecisionAction.ADD, decision_reason="Validation strengthened.",
            as_of=ing_second["as_of"],
        )
        self.assertEqual(second_decision.previous_decision_id, first_decision.decision_id)
        self.assertEqual(second_decision.previous_thesis_version_id, root_thesis.thesis_version_id)

    def test_previous_thesis_version_need_not_be_the_immediate_predecessor(self) -> None:
        # A human may compare against an earlier ancestor in the chain,
        # not only the thesis version immediately before the current one.
        bundle = new_decision_bundle()
        from tests.thesis.fixtures import make_thesis_version

        ing1 = _build_minimal_thesis_ingredients(bundle, ca_id="CA-1", ss_id="SS-1", survival_id="SURV-1", vaa_id="VAA-1", as_of=utc(2025, 2, 1))
        ing2 = _build_minimal_thesis_ingredients(bundle, ca_id="CA-2", ss_id="SS-2", survival_id="SURV-2", vaa_id="VAA-2", as_of=utc(2025, 6, 1))
        ing3 = _build_minimal_thesis_ingredients(bundle, ca_id="CA-3", ss_id="SS-3", survival_id="SURV-3", vaa_id="VAA-3", as_of=utc(2025, 9, 1))
        make_thesis_version(bundle, "TV-1", thesis_id="THESIS-A", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=ing1["as_of"])
        make_thesis_version(bundle, "TV-2", thesis_id="THESIS-A", previous_thesis_version_id="TV-1", scenario_set_id="SS-2", validated_asymmetry_assessment_id="VAA-2", as_of=ing2["as_of"])
        make_thesis_version(bundle, "TV-3", thesis_id="THESIS-A", previous_thesis_version_id="TV-2", scenario_set_id="SS-3", validated_asymmetry_assessment_id="VAA-3", as_of=ing3["as_of"])
        decision = make_human_decision(
            bundle, "HD-1", current_thesis_version_id="TV-3", previous_thesis_version_id="TV-1", as_of=ing3["as_of"],
        )
        self.assertEqual(decision.previous_thesis_version_id, "TV-1")


class HumanDecisionReferentialIntegrityTests(unittest.TestCase):
    def test_missing_current_thesis_version_is_rejected(self) -> None:
        bundle = new_decision_bundle()
        with self.assertRaises(ValueError):
            make_human_decision(bundle, "HD-1", current_thesis_version_id="DOES-NOT-EXIST", as_of=utc(2025, 6, 1))

    def test_current_thesis_version_company_mismatch_is_rejected(self) -> None:
        bundle = new_decision_bundle()
        from tests.thesis.fixtures import make_thesis_version

        ingredients = _build_minimal_thesis_ingredients(bundle)
        make_thesis_version(bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=ingredients["as_of"])
        with self.assertRaises(ValueError):
            make_human_decision(
                bundle, "HD-1", current_thesis_version_id="TV-1", company_id="COMPANY-OTHER", as_of=ingredients["as_of"],
            )

    def test_missing_previous_thesis_version_is_rejected_when_cited(self) -> None:
        bundle = new_decision_bundle()
        from tests.thesis.fixtures import make_thesis_version

        ingredients = _build_minimal_thesis_ingredients(bundle)
        make_thesis_version(bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=ingredients["as_of"])
        with self.assertRaises(ValueError):
            make_human_decision(
                bundle, "HD-1", current_thesis_version_id="TV-1", previous_thesis_version_id="DOES-NOT-EXIST",
                as_of=ingredients["as_of"],
            )

    def test_previous_thesis_version_with_mismatched_thesis_id_is_rejected(self) -> None:
        bundle = new_decision_bundle()
        from tests.thesis.fixtures import make_thesis_version

        ing1 = _build_minimal_thesis_ingredients(bundle, ca_id="CA-1", ss_id="SS-1", survival_id="SURV-1", vaa_id="VAA-1", as_of=utc(2025, 6, 1))
        ing2 = _build_minimal_thesis_ingredients(bundle, ca_id="CA-2", ss_id="SS-2", survival_id="SURV-2", vaa_id="VAA-2", as_of=utc(2025, 9, 1))
        make_thesis_version(bundle, "TV-A", thesis_id="THESIS-A", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=ing1["as_of"])
        make_thesis_version(bundle, "TV-B", thesis_id="THESIS-B", scenario_set_id="SS-2", validated_asymmetry_assessment_id="VAA-2", as_of=ing2["as_of"])
        with self.assertRaises(ValueError):
            make_human_decision(
                bundle, "HD-1", current_thesis_version_id="TV-B", previous_thesis_version_id="TV-A", as_of=ing2["as_of"],
            )

    def test_previous_thesis_version_security_mismatch_is_rejected(self) -> None:
        bundle = new_decision_bundle()
        from tests.thesis.fixtures import make_thesis_version

        ing1 = _build_minimal_thesis_ingredients(bundle, ca_id="CA-1", ss_id="SS-1", survival_id="SURV-1", vaa_id="VAA-1", as_of=utc(2025, 6, 1), security_id="SEC-OLD")
        ing2 = _build_minimal_thesis_ingredients(bundle, ca_id="CA-2", ss_id="SS-2", survival_id="SURV-2", vaa_id="VAA-2", as_of=utc(2025, 9, 1), security_id="SEC-OLD")
        make_thesis_version(bundle, "TV-A", thesis_id="THESIS-A", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=ing1["as_of"], security_id="SEC-OLD")
        make_thesis_version(bundle, "TV-B", thesis_id="THESIS-A", previous_thesis_version_id="TV-A", scenario_set_id="SS-2", validated_asymmetry_assessment_id="VAA-2", as_of=ing2["as_of"], security_id="SEC-OLD")
        with self.assertRaises(ValueError):
            make_human_decision(
                bundle, "HD-1", current_thesis_version_id="TV-B", previous_thesis_version_id="TV-A",
                security_id="SEC-NEW", as_of=ing2["as_of"],
            )

    def test_pit_violation_before_current_thesis_version_is_rejected(self) -> None:
        bundle = new_decision_bundle()
        from tests.thesis.fixtures import make_thesis_version

        ingredients = _build_minimal_thesis_ingredients(bundle, as_of=utc(2025, 9, 1))
        make_thesis_version(bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=utc(2025, 9, 1))
        with self.assertRaises(ValueError):
            make_human_decision(bundle, "HD-1", current_thesis_version_id="TV-1", as_of=utc(2025, 1, 1))

    def test_pit_violation_before_previous_thesis_version_is_rejected(self) -> None:
        bundle = new_decision_bundle()
        from tests.thesis.fixtures import make_thesis_version

        ing1 = _build_minimal_thesis_ingredients(bundle, ca_id="CA-1", ss_id="SS-1", survival_id="SURV-1", vaa_id="VAA-1", as_of=utc(2025, 9, 1))
        ing2 = _build_minimal_thesis_ingredients(bundle, ca_id="CA-2", ss_id="SS-2", survival_id="SURV-2", vaa_id="VAA-2", as_of=utc(2025, 1, 6))
        make_thesis_version(bundle, "TV-A", thesis_id="THESIS-A", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=ing1["as_of"])
        make_thesis_version(bundle, "TV-B", thesis_id="THESIS-A", scenario_set_id="SS-2", validated_asymmetry_assessment_id="VAA-2", as_of=ing2["as_of"])
        with self.assertRaises(ValueError):
            make_human_decision(
                bundle, "HD-1", current_thesis_version_id="TV-B", previous_thesis_version_id="TV-A", as_of=ing2["as_of"],
            )

    def test_missing_previous_decision_is_rejected_when_cited(self) -> None:
        bundle = new_decision_bundle()
        from tests.thesis.fixtures import make_thesis_version

        ingredients = _build_minimal_thesis_ingredients(bundle)
        make_thesis_version(bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=ingredients["as_of"])
        with self.assertRaises(ValueError):
            make_human_decision(
                bundle, "HD-1", current_thesis_version_id="TV-1", previous_decision_id="DOES-NOT-EXIST",
                as_of=ingredients["as_of"],
            )

    def test_self_reference_as_previous_decision_is_rejected(self) -> None:
        bundle = new_decision_bundle()
        from tests.thesis.fixtures import make_thesis_version

        ingredients = _build_minimal_thesis_ingredients(bundle)
        make_thesis_version(bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=ingredients["as_of"])
        with self.assertRaises(ValueError):
            make_human_decision(
                bundle, "HD-1", current_thesis_version_id="TV-1", previous_decision_id="HD-1", as_of=ingredients["as_of"],
            )

    def test_previous_decision_company_mismatch_is_rejected(self) -> None:
        bundle = new_decision_bundle()
        from tests.thesis.fixtures import make_thesis_version

        ing1 = _build_minimal_thesis_ingredients(bundle, ca_id="CA-1", ss_id="SS-1", survival_id="SURV-1", vaa_id="VAA-1", as_of=utc(2025, 6, 1))
        ing2 = _build_minimal_thesis_ingredients(
            bundle, ca_id="CA-2", ss_id="SS-2", survival_id="SURV-2", vaa_id="VAA-2", as_of=utc(2025, 9, 1),
            company_id="COMPANY-OTHER", security_id="SEC-OTHER",
        )
        make_thesis_version(bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=ing1["as_of"])
        make_thesis_version(
            bundle, "TV-2", scenario_set_id="SS-2", validated_asymmetry_assessment_id="VAA-2", as_of=ing2["as_of"],
            company_id="COMPANY-OTHER", security_id="SEC-OTHER",
        )
        make_human_decision(bundle, "HD-1", current_thesis_version_id="TV-1", as_of=ing1["as_of"])
        with self.assertRaises(ValueError):
            make_human_decision(
                bundle, "HD-2", current_thesis_version_id="TV-2", previous_decision_id="HD-1",
                company_id="COMPANY-OTHER", security_id="SEC-OTHER", as_of=ing2["as_of"],
            )

    def test_pit_violation_before_previous_decision_is_rejected(self) -> None:
        bundle = new_decision_bundle()
        from tests.thesis.fixtures import make_thesis_version

        ing1 = _build_minimal_thesis_ingredients(bundle, ca_id="CA-1", ss_id="SS-1", survival_id="SURV-1", vaa_id="VAA-1", as_of=utc(2025, 9, 1))
        ing2 = _build_minimal_thesis_ingredients(bundle, ca_id="CA-2", ss_id="SS-2", survival_id="SURV-2", vaa_id="VAA-2", as_of=utc(2025, 1, 6))
        make_thesis_version(bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=ing1["as_of"])
        make_thesis_version(bundle, "TV-2", scenario_set_id="SS-2", validated_asymmetry_assessment_id="VAA-2", as_of=ing2["as_of"])
        make_human_decision(bundle, "HD-1", current_thesis_version_id="TV-1", as_of=ing1["as_of"])
        with self.assertRaises(ValueError):
            make_human_decision(
                bundle, "HD-2", current_thesis_version_id="TV-2", previous_decision_id="HD-1", as_of=ing2["as_of"],
            )


class HumanDecisionRepositoryTamperingTests(unittest.TestCase):
    def _real_thesis(self, bundle, ingredients) -> None:
        from tests.thesis.fixtures import make_thesis_version

        make_thesis_version(bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=ingredients["as_of"])

    def test_repository_rejects_current_thesis_version_id_tampered_after_construction(self) -> None:
        bundle = new_decision_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)
        self._real_thesis(bundle, ingredients)
        decision = HumanDecision(
            decision_id="HD-1", previous_decision_id=None, run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1",
            current_thesis_version_id="TV-1", previous_thesis_version_id=None,
            decision_action=DecisionAction.WATCH, decision_reason="Monitoring.", decision_rule_invoked=None,
            expected_value_old=None, expected_value_new=None, portfolio_impact=None,
            execution_context=_minimal_execution_context(decision_timestamp=ingredients["as_of"]),
            as_of_time=ingredients["as_of"], detected_at=ingredients["as_of"],
            ingested_at=ingredients["as_of"], recorded_at=ingredients["as_of"],
        )
        object.__setattr__(decision, "current_thesis_version_id", "DOES-NOT-EXIST")
        with self.assertRaises(ValueError):
            bundle["human_decisions"].add(decision)

    def test_repository_rejects_company_id_tampered_after_construction(self) -> None:
        bundle = new_decision_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)
        self._real_thesis(bundle, ingredients)
        decision = HumanDecision(
            decision_id="HD-1", previous_decision_id=None, run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1",
            current_thesis_version_id="TV-1", previous_thesis_version_id=None,
            decision_action=DecisionAction.WATCH, decision_reason="Monitoring.", decision_rule_invoked=None,
            expected_value_old=None, expected_value_new=None, portfolio_impact=None,
            execution_context=_minimal_execution_context(decision_timestamp=ingredients["as_of"]),
            as_of_time=ingredients["as_of"], detected_at=ingredients["as_of"],
            ingested_at=ingredients["as_of"], recorded_at=ingredients["as_of"],
        )
        object.__setattr__(decision, "company_id", "COMPANY-OTHER")
        with self.assertRaises(ValueError):
            bundle["human_decisions"].add(decision)

    def test_repository_rejects_expected_value_tampered_to_a_number_after_construction(self) -> None:
        bundle = new_decision_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)
        self._real_thesis(bundle, ingredients)
        decision = HumanDecision(
            decision_id="HD-1", previous_decision_id=None, run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1",
            current_thesis_version_id="TV-1", previous_thesis_version_id=None,
            decision_action=DecisionAction.WATCH, decision_reason="Monitoring.", decision_rule_invoked=None,
            expected_value_old=None, expected_value_new=None, portfolio_impact=None,
            execution_context=_minimal_execution_context(decision_timestamp=ingredients["as_of"]),
            as_of_time=ingredients["as_of"], detected_at=ingredients["as_of"],
            ingested_at=ingredients["as_of"], recorded_at=ingredients["as_of"],
        )
        object.__setattr__(decision, "expected_value_new", 42.0)
        with self.assertRaises(ValueError):
            bundle["human_decisions"].add(decision)

    def test_repository_rejects_decision_action_tampered_to_a_non_member(self) -> None:
        bundle = new_decision_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)
        self._real_thesis(bundle, ingredients)
        decision = HumanDecision(
            decision_id="HD-1", previous_decision_id=None, run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1",
            current_thesis_version_id="TV-1", previous_thesis_version_id=None,
            decision_action=DecisionAction.WATCH, decision_reason="Monitoring.", decision_rule_invoked=None,
            expected_value_old=None, expected_value_new=None, portfolio_impact=None,
            execution_context=_minimal_execution_context(decision_timestamp=ingredients["as_of"]),
            as_of_time=ingredients["as_of"], detected_at=ingredients["as_of"],
            ingested_at=ingredients["as_of"], recorded_at=ingredients["as_of"],
        )
        object.__setattr__(decision, "decision_action", "WATCH")
        with self.assertRaises(ValueError):
            bundle["human_decisions"].add(decision)

    def test_repository_rejects_nested_execution_context_tampered_after_construction(self) -> None:
        # Mirrors HorizonSpec's own nested-tampering precedent (Phase 9
        # Slice 1): a frozen DecisionExecutionContext held inside an
        # already-constructed HumanDecision can still be mutated via
        # object.__setattr__, and must still be caught at add() time.
        bundle = new_decision_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)
        self._real_thesis(bundle, ingredients)
        decision = HumanDecision(
            decision_id="HD-1", previous_decision_id=None, run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1",
            current_thesis_version_id="TV-1", previous_thesis_version_id=None,
            decision_action=DecisionAction.WATCH, decision_reason="Monitoring.", decision_rule_invoked=None,
            expected_value_old=None, expected_value_new=None, portfolio_impact=None,
            execution_context=_minimal_execution_context(decision_timestamp=ingredients["as_of"]),
            as_of_time=ingredients["as_of"], detected_at=ingredients["as_of"],
            ingested_at=ingredients["as_of"], recorded_at=ingredients["as_of"],
        )
        object.__setattr__(decision.execution_context, "decision_timestamp", dt.datetime(2025, 6, 1))
        with self.assertRaises(ValueError):
            bundle["human_decisions"].add(decision)


if __name__ == "__main__":
    unittest.main()
