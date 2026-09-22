"""Slice 3: end-to-end golden-case tests for `HumanDecision`/
`InMemoryHumanDecisionRepository`/`assemble_thesis_version_comparison`,
per docs/ENGINE_SPEC.md §40-41 and docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md.

Slices 1 (tests/decision/test_human_decision.py) and 2
(tests/decision/test_thesis_comparison.py) already give exhaustive,
unit-level coverage of every construction/referential/PIT/tampering
invariant using the smallest object graph that can exercise each one.
This file does not re-derive that coverage. Its job, mirroring
tests/thesis/test_thesis_golden_cases.py's own relationship to Phase 9
Slices 1-2, is to prove the same invariants hold when a decision is
made against the FULL, real, richly-classified Phase 8/9 object graph
(`_build_full_validated_asymmetry_case`/`_make_assessment`, reused
directly and not reimplemented) rather than only the minimal one, and
to compose a few representative, realistic decision narratives end to
end: an initial BUY on a real VALIDATED_ASYMMETRY thesis, a decision
chain that tracks a real classification change, and a WATCH decision
that reaffirms an unchanged thesis (§40's own worked example).

Every object graph here is real and stored through its own real
repository -- no mocks, no simplified stand-in models.
"""

from __future__ import annotations

import unittest

from investment_engine.decision import DecisionAction, DecisionExecutionContext, HumanDecision, assemble_thesis_version_comparison
from investment_engine.forecasts import MispricingState
from investment_engine.forecasts.validated_asymmetry import ValidatedAsymmetryClass
from investment_engine.research import SurvivalStatus
from tests.decision.fixtures import make_human_decision, new_decision_bundle, utc
from tests.forecasts.test_validated_asymmetry_assessment import _build_full_validated_asymmetry_case, _make_assessment
from tests.thesis.fixtures import make_thesis_version
from tests.thesis.test_thesis_version import _build_minimal_thesis_ingredients


def _assemble(bundle, decision):
    return assemble_thesis_version_comparison(
        decision, thesis_versions=bundle["thesis_versions"], validated_asymmetry_assessments=bundle["validated_asymmetry_assessments"],
        scenario_sets=bundle["scenario_sets"], expectations_interpretations=bundle["interpretations"],
        expectations_gaps=bundle["expectations_gaps"], research_syntheses=bundle["syntheses"],
    )


def _build_real_validated_asymmetry_thesis(bundle, thesis_version_id, *, thesis_id=None, as_of=utc(2025, 6, 2), **overrides):
    """The same real VALIDATED_ASYMMETRY object graph Phase 8/9 already
    proved out, wrapped in a ThesisVersion -- reused verbatim, not
    reimplemented."""
    ingredients = _build_full_validated_asymmetry_case(bundle)
    vaa = _make_assessment(bundle, f"{thesis_version_id}-VAA", ingredients)
    thesis = make_thesis_version(
        bundle, thesis_version_id, thesis_id=thesis_id,
        scenario_set_id=ingredients["scenario_set"].scenario_set_id,
        validated_asymmetry_assessment_id=vaa.assessment_id,
        as_of=as_of, **overrides,
    )
    return thesis, vaa


class InitialDecisionGoldenCaseTests(unittest.TestCase):
    def test_initial_buy_decision_on_a_real_validated_asymmetry_thesis(self) -> None:
        bundle = new_decision_bundle()
        thesis, vaa = _build_real_validated_asymmetry_thesis(bundle, "TV-1", thesis_id="THESIS-1")
        self.assertEqual(vaa.outcome.classification, ValidatedAsymmetryClass.VALIDATED_ASYMMETRY)

        decision = make_human_decision(
            bundle, "HD-1", current_thesis_version_id=thesis.thesis_version_id,
            decision_action=DecisionAction.BUY,
            decision_reason="Validated asymmetry confirmed: survival passes, payoff is favorable, and required "
            "commercial-demand validation is multi-source and meaningful.",
            decision_rule_invoked="Initiate on first VALIDATED_ASYMMETRY classification.",
            as_of=utc(2025, 6, 3),
        )

        self.assertIs(bundle["human_decisions"].get("HD-1"), decision)
        self.assertIsNone(decision.previous_decision_id)
        self.assertIsNone(decision.previous_thesis_version_id)
        self.assertIsNone(decision.expected_value_old)
        self.assertIsNone(decision.expected_value_new)
        self.assertIsNone(decision.portfolio_impact)

        comparison = _assemble(bundle, decision)
        self.assertFalse(comparison.has_predecessor)
        self.assertEqual(comparison.current_validated_asymmetry_outcome.classification, ValidatedAsymmetryClass.VALIDATED_ASYMMETRY)


class ThesisChangeGoldenCaseTests(unittest.TestCase):
    def test_add_decision_chain_tracks_a_real_classification_strengthening(self) -> None:
        bundle = new_decision_bundle()
        old_ingredients = _build_minimal_thesis_ingredients(
            bundle, ca_id="CA-OLD", ss_id="SS-OLD", survival_id="SURV-OLD", vaa_id="VAA-OLD", as_of=utc(2025, 3, 1),
        )
        old_thesis = make_thesis_version(
            bundle, "TV-OLD", thesis_id="THESIS-A", scenario_set_id="SS-OLD", validated_asymmetry_assessment_id="VAA-OLD",
            as_of=old_ingredients["as_of"],
        )
        first_decision = make_human_decision(
            bundle, "HD-1", current_thesis_version_id="TV-OLD",
            decision_action=DecisionAction.WATCH,
            decision_reason="Survival state not yet established; monitoring for commercial validation.",
            as_of=utc(2025, 3, 2),
        )

        new_thesis, new_vaa = _build_real_validated_asymmetry_thesis(bundle, "TV-NEW", thesis_id="THESIS-A", as_of=utc(2025, 6, 2))

        second_decision = make_human_decision(
            bundle, "HD-2", previous_decision_id="HD-1",
            current_thesis_version_id="TV-NEW", previous_thesis_version_id="TV-OLD",
            decision_action=DecisionAction.ADD,
            decision_reason="Classification strengthened from refused (survival unknown) to VALIDATED_ASYMMETRY.",
            as_of=utc(2025, 6, 3),
        )

        self.assertEqual(second_decision.previous_decision_id, first_decision.decision_id)
        self.assertEqual(second_decision.previous_thesis_version_id, old_thesis.thesis_version_id)

        comparison = _assemble(bundle, second_decision)
        self.assertTrue(comparison.has_predecessor)
        self.assertEqual(comparison.previous_survival_state, SurvivalStatus.UNKNOWN)
        self.assertEqual(comparison.current_survival_state, SurvivalStatus.PASS)
        self.assertTrue(comparison.survival_state_changed)
        self.assertIsNone(comparison.previous_validated_asymmetry_outcome.classification)
        self.assertEqual(comparison.current_validated_asymmetry_outcome.classification, ValidatedAsymmetryClass.VALIDATED_ASYMMETRY)
        self.assertTrue(comparison.validated_asymmetry_outcome_changed)


class ReaffirmedThesisGoldenCaseTests(unittest.TestCase):
    def test_watch_decision_reaffirms_an_unchanged_thesis(self) -> None:
        # §40's own worked example: no material thesis variable changed,
        # but the decision (and its reason) is still explicit and real.
        bundle = new_decision_bundle()
        conditions = ("A second hyperscaler customer fails to materialize within 4 quarters.",)
        first_ingredients = _build_minimal_thesis_ingredients(
            bundle, ca_id="CA-1", ss_id="SS-1", survival_id="SURV-1", vaa_id="VAA-1", as_of=utc(2025, 4, 1),
        )
        second_ingredients = _build_minimal_thesis_ingredients(
            bundle, ca_id="CA-2", ss_id="SS-2", survival_id="SURV-2", vaa_id="VAA-2", as_of=utc(2025, 7, 1),
        )
        first_thesis = make_thesis_version(
            bundle, "TV-1", thesis_id="THESIS-A", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1",
            invalidation_conditions=conditions, as_of=first_ingredients["as_of"],
        )
        second_thesis = make_thesis_version(
            bundle, "TV-2", thesis_id="THESIS-A", previous_thesis_version_id="TV-1",
            scenario_set_id="SS-2", validated_asymmetry_assessment_id="VAA-2",
            invalidation_conditions=conditions, as_of=second_ingredients["as_of"],
        )

        decision = make_human_decision(
            bundle, "HD-1", current_thesis_version_id=second_thesis.thesis_version_id,
            previous_thesis_version_id=first_thesis.thesis_version_id,
            decision_action=DecisionAction.WATCH,
            decision_reason="No material thesis variable changed. User wants to keep watching; no volatility-driven action needed.",
            as_of=utc(2025, 7, 2),
        )

        comparison = _assemble(bundle, decision)
        self.assertTrue(comparison.has_predecessor)
        self.assertFalse(comparison.validated_asymmetry_outcome_changed)
        self.assertFalse(comparison.mispricing_state_changed)
        self.assertFalse(comparison.survival_state_changed)
        self.assertFalse(comparison.payoff_state_changed)
        self.assertEqual(comparison.invalidation_conditions_added, ())
        self.assertEqual(comparison.invalidation_conditions_removed, ())
        self.assertIn("No material thesis variable changed", decision.decision_reason)


class InvalidVersionChainGoldenCaseTests(unittest.TestCase):
    def test_previous_thesis_version_from_an_unrelated_thesis_is_rejected_against_a_real_current_thesis(self) -> None:
        bundle = new_decision_bundle()
        current_thesis, _ = _build_real_validated_asymmetry_thesis(bundle, "TV-CURRENT", thesis_id="THESIS-CURRENT")
        unrelated_ingredients = _build_minimal_thesis_ingredients(
            bundle, ca_id="CA-OTHER", ss_id="SS-OTHER", survival_id="SURV-OTHER", vaa_id="VAA-OTHER", as_of=utc(2025, 2, 1),
        )
        unrelated_thesis = make_thesis_version(
            bundle, "TV-OTHER", thesis_id="THESIS-OTHER", scenario_set_id="SS-OTHER", validated_asymmetry_assessment_id="VAA-OTHER",
            as_of=unrelated_ingredients["as_of"],
        )

        with self.assertRaises(ValueError):
            make_human_decision(
                bundle, "HD-1", current_thesis_version_id=current_thesis.thesis_version_id,
                previous_thesis_version_id=unrelated_thesis.thesis_version_id, as_of=utc(2025, 6, 3),
            )

    def test_missing_previous_thesis_version_is_rejected_against_a_real_current_thesis(self) -> None:
        bundle = new_decision_bundle()
        current_thesis, _ = _build_real_validated_asymmetry_thesis(bundle, "TV-CURRENT", thesis_id="THESIS-CURRENT")

        with self.assertRaises(ValueError):
            make_human_decision(
                bundle, "HD-1", current_thesis_version_id=current_thesis.thesis_version_id,
                previous_thesis_version_id="DOES-NOT-EXIST", as_of=utc(2025, 6, 3),
            )


class PitViolationGoldenCaseTests(unittest.TestCase):
    def test_decision_predating_its_own_real_referenced_thesis_version_is_rejected(self) -> None:
        bundle = new_decision_bundle()
        thesis, _ = _build_real_validated_asymmetry_thesis(bundle, "TV-1", thesis_id="THESIS-1", as_of=utc(2025, 6, 2))

        with self.assertRaises(ValueError):
            make_human_decision(bundle, "HD-1", current_thesis_version_id=thesis.thesis_version_id, as_of=utc(2025, 1, 1))


class TamperingGoldenCaseTests(unittest.TestCase):
    def test_repository_rejects_portfolio_impact_tampered_after_construction_on_a_real_graph(self) -> None:
        bundle = new_decision_bundle()
        thesis, _ = _build_real_validated_asymmetry_thesis(bundle, "TV-1", thesis_id="THESIS-1")
        decision = HumanDecision(
            decision_id="HD-1", previous_decision_id=None, run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1",
            current_thesis_version_id=thesis.thesis_version_id, previous_thesis_version_id=None,
            decision_action=DecisionAction.BUY, decision_reason="Validated asymmetry confirmed.", decision_rule_invoked=None,
            expected_value_old=None, expected_value_new=None, portfolio_impact=None,
            execution_context=DecisionExecutionContext(
                decision_timestamp=utc(2025, 6, 3), market_session_state=None, earliest_executable_timestamp=None,
                evaluation_entry_price=None, execution_price_method=None, reference_execution_price=None,
                spread_slippage_assumption=None, liquidity_state=None,
            ),
            as_of_time=utc(2025, 6, 3), detected_at=utc(2025, 6, 3), ingested_at=utc(2025, 6, 3), recorded_at=utc(2025, 6, 3),
        )
        object.__setattr__(decision, "portfolio_impact", "5% of book")
        with self.assertRaises(ValueError):
            bundle["human_decisions"].add(decision)


class UnavailableExpectedValueAndPortfolioImpactGoldenCaseTests(unittest.TestCase):
    def test_a_fully_composed_real_decision_still_enforces_ev_and_portfolio_impact_are_none(self) -> None:
        bundle = new_decision_bundle()
        thesis, _ = _build_real_validated_asymmetry_thesis(bundle, "TV-1", thesis_id="THESIS-1")
        decision = make_human_decision(
            bundle, "HD-1", current_thesis_version_id=thesis.thesis_version_id,
            decision_action=DecisionAction.BUY, decision_reason="Validated asymmetry confirmed.", as_of=utc(2025, 6, 3),
        )
        self.assertIsNone(decision.expected_value_old)
        self.assertIsNone(decision.expected_value_new)
        self.assertIsNone(decision.portfolio_impact)

        with self.assertRaises(ValueError):
            HumanDecision(
                decision_id="HD-2", previous_decision_id=None, run_id="r", methodology_version="methodology_v2.2",
                company_id="COMPANY-1", security_id="SEC-1",
                current_thesis_version_id=thesis.thesis_version_id, previous_thesis_version_id=None,
                decision_action=DecisionAction.BUY, decision_reason="Validated asymmetry confirmed.", decision_rule_invoked=None,
                expected_value_old=1.5, expected_value_new=None, portfolio_impact=None,
                execution_context=DecisionExecutionContext(
                    decision_timestamp=utc(2025, 6, 3), market_session_state=None, earliest_executable_timestamp=None,
                    evaluation_entry_price=None, execution_price_method=None, reference_execution_price=None,
                    spread_slippage_assumption=None, liquidity_state=None,
                ),
                as_of_time=utc(2025, 6, 3), detected_at=utc(2025, 6, 3), ingested_at=utc(2025, 6, 3), recorded_at=utc(2025, 6, 3),
            )


class FreeTextDecisionRuleGoldenCaseTests(unittest.TestCase):
    def test_free_text_decision_rule_is_preserved_verbatim_on_a_real_decision(self) -> None:
        bundle = new_decision_bundle()
        thesis, _ = _build_real_validated_asymmetry_thesis(bundle, "TV-1", thesis_id="THESIS-1")
        decision = make_human_decision(
            bundle, "HD-1", current_thesis_version_id=thesis.thesis_version_id,
            decision_action=DecisionAction.TRIM, decision_reason="Position sizing discipline.",
            decision_rule_invoked="Trim on any single position exceeding 8% of book at cost.",
            as_of=utc(2025, 6, 3),
        )
        self.assertEqual(decision.decision_rule_invoked, "Trim on any single position exceeding 8% of book at cost.")

        with self.assertRaises(ValueError):
            make_human_decision(
                bundle, "HD-2", current_thesis_version_id=thesis.thesis_version_id,
                decision_action=DecisionAction.TRIM, decision_reason="Position sizing discipline.",
                decision_rule_invoked="   ", as_of=utc(2025, 6, 4),
            )


class CrossCompanySecurityMismatchGoldenCaseTests(unittest.TestCase):
    def test_decision_company_mismatch_against_a_real_thesis_is_rejected(self) -> None:
        bundle = new_decision_bundle()
        thesis, _ = _build_real_validated_asymmetry_thesis(bundle, "TV-1", thesis_id="THESIS-1")
        with self.assertRaises(ValueError):
            make_human_decision(
                bundle, "HD-1", current_thesis_version_id=thesis.thesis_version_id,
                company_id="COMPANY-OTHER", as_of=utc(2025, 6, 3),
            )

    def test_decision_security_mismatch_against_a_real_thesis_is_rejected(self) -> None:
        bundle = new_decision_bundle()
        thesis, _ = _build_real_validated_asymmetry_thesis(bundle, "TV-1", thesis_id="THESIS-1")
        with self.assertRaises(ValueError):
            make_human_decision(
                bundle, "HD-1", current_thesis_version_id=thesis.thesis_version_id,
                security_id="SEC-OTHER", as_of=utc(2025, 6, 3),
            )


if __name__ == "__main__":
    unittest.main()
