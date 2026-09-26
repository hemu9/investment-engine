"""Tests for `PortfolioContext`/Decision <-> Portfolio-state linkage,
per docs/DECISION_PORTFOLIO_LINKAGE_V1_DESIGN.md and
docs/ENGINE_SPEC.md §40-41/§44.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.decision.human_decision import DecisionAction, HumanDecision, PortfolioContext
from tests.decision.fixtures_portfolio_linkage import make_portfolio_snapshot, make_position, new_portfolio_linked_bundle, utc
from tests.thesis.fixtures import make_thesis_version
from tests.thesis.test_thesis_version import _build_minimal_thesis_ingredients


def _build_real_decision_with_thesis(
    bundle, decision_id="HD-1", *, company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 6, 1), **overrides,
) -> HumanDecision:
    """The smallest real object graph a HumanDecision can legally
    reference -- reuses Phase 9's own minimal-ingredients builder,
    exactly like tests/counterfactuals/test_ledger.py's own
    _build_real_decision, plus whatever portfolio_context/decision_action
    overrides a test needs."""
    ingredients = _build_minimal_thesis_ingredients(
        bundle, ca_id=f"CA-{decision_id}", ss_id=f"SS-{decision_id}", survival_id=f"SURV-{decision_id}",
        vaa_id=f"VAA-{decision_id}", company_id=company_id, security_id=security_id,
    )
    thesis = make_thesis_version(
        bundle, f"TV-{decision_id}", scenario_set_id=f"SS-{decision_id}", validated_asymmetry_assessment_id=f"VAA-{decision_id}",
        company_id=company_id, security_id=security_id, as_of=ingredients["as_of"],
    )
    from tests.decision.fixtures_portfolio_linkage import make_human_decision

    return make_human_decision(
        bundle, decision_id, current_thesis_version_id=thesis.thesis_version_id,
        company_id=company_id, security_id=security_id, as_of=as_of, **overrides,
    )


class PortfolioContextConstructionTests(unittest.TestCase):
    def _kwargs(self, **overrides) -> dict:
        defaults = dict(
            portfolio_snapshot_id="PS-1", existing_position_id="POS-1",
            intended_change_description="Trim to approximately 50 shares.", intended_target_quantity=50.0,
        )
        defaults.update(overrides)
        return defaults

    def test_valid_context_is_accepted(self) -> None:
        context = PortfolioContext(**self._kwargs())
        self.assertEqual(context.intended_target_quantity, 50.0)

    def test_blank_portfolio_snapshot_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            PortfolioContext(**self._kwargs(portfolio_snapshot_id="  "))

    def test_blank_intended_change_description_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            PortfolioContext(**self._kwargs(intended_change_description=""))

    def test_no_existing_position_is_accepted(self) -> None:
        context = PortfolioContext(**self._kwargs(existing_position_id=None))
        self.assertIsNone(context.existing_position_id)

    def test_no_intended_target_quantity_is_accepted(self) -> None:
        context = PortfolioContext(**self._kwargs(intended_target_quantity=None))
        self.assertIsNone(context.intended_target_quantity)

    def test_negative_intended_target_quantity_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            PortfolioContext(**self._kwargs(intended_target_quantity=-1.0))

    def test_no_cash_or_capital_field_exists(self) -> None:
        import dataclasses

        field_names = {f.name for f in dataclasses.fields(PortfolioContext)}
        for forbidden in ("cash", "capital", "available_capital", "target_capital", "target_weight"):
            self.assertNotIn(forbidden, field_names)


class HumanDecisionPortfolioLinkageHappyPathTests(unittest.TestCase):
    def test_valid_existing_position_context_is_accepted(self) -> None:
        bundle = new_portfolio_linked_bundle()
        make_portfolio_snapshot(bundle, "PS-1", snapshot_date=dt.date(2025, 5, 1), as_of=utc(2025, 5, 1))
        make_position(bundle, "POS-1", portfolio_snapshot_id="PS-1", company_id="COMPANY-1", security_id="SEC-1", quantity=100.0)

        decision = _build_real_decision_with_thesis(
            bundle, "HD-1", as_of=utc(2025, 6, 1),
            portfolio_context=PortfolioContext(
                portfolio_snapshot_id="PS-1", existing_position_id="POS-1",
                intended_change_description="Trim to approximately 50 shares.", intended_target_quantity=50.0,
            ),
        )

        self.assertIs(bundle["human_decisions"].get("HD-1"), decision)
        self.assertEqual(decision.portfolio_context.existing_position_id, "POS-1")

    def test_valid_no_existing_position_context_is_accepted(self) -> None:
        bundle = new_portfolio_linked_bundle()
        make_portfolio_snapshot(bundle, "PS-1", snapshot_date=dt.date(2025, 5, 1), as_of=utc(2025, 5, 1))
        # No Position for COMPANY-1/SEC-1 in this snapshot at all.

        decision = _build_real_decision_with_thesis(
            bundle, "HD-1", as_of=utc(2025, 6, 1),
            portfolio_context=PortfolioContext(
                portfolio_snapshot_id="PS-1", existing_position_id=None,
                intended_change_description="Initiate a starter position, roughly 2% of the portfolio.",
                intended_target_quantity=None,
            ),
        )

        self.assertIsNone(decision.portfolio_context.existing_position_id)
        self.assertIsNone(decision.portfolio_context.intended_target_quantity)

    def test_hold_and_no_action_are_representable_without_an_intended_trade_quantity(self) -> None:
        bundle = new_portfolio_linked_bundle()
        make_portfolio_snapshot(bundle, "PS-1", snapshot_date=dt.date(2025, 5, 1), as_of=utc(2025, 5, 1))
        make_position(bundle, "POS-1", portfolio_snapshot_id="PS-1", company_id="COMPANY-1", security_id="SEC-1")

        for action in (DecisionAction.HOLD, DecisionAction.NO_ACTION, DecisionAction.WATCH):
            decision = _build_real_decision_with_thesis(
                bundle, f"HD-{action.value}", as_of=utc(2025, 6, 1), decision_action=action,
                portfolio_context=PortfolioContext(
                    portfolio_snapshot_id="PS-1", existing_position_id="POS-1",
                    intended_change_description="No change; continuing to monitor.", intended_target_quantity=None,
                ),
            )
            self.assertEqual(decision.decision_action, action)
            self.assertIsNone(decision.portfolio_context.intended_target_quantity)

    def test_intended_target_quantity_is_preserved_exactly_never_recomputed(self) -> None:
        bundle = new_portfolio_linked_bundle()
        make_portfolio_snapshot(bundle, "PS-1", snapshot_date=dt.date(2025, 5, 1), as_of=utc(2025, 5, 1))
        make_position(bundle, "POS-1", portfolio_snapshot_id="PS-1", company_id="COMPANY-1", security_id="SEC-1", quantity=137.0)

        decision = _build_real_decision_with_thesis(
            bundle, "HD-1", as_of=utc(2025, 6, 1),
            portfolio_context=PortfolioContext(
                portfolio_snapshot_id="PS-1", existing_position_id="POS-1",
                intended_change_description="Trim to an odd, specific number.", intended_target_quantity=41.5,
            ),
        )
        # Not derived from the existing position's own quantity (137.0) by
        # any formula (e.g. a fixed percentage) -- exactly the caller-
        # asserted value, byte for byte.
        self.assertEqual(decision.portfolio_context.intended_target_quantity, 41.5)

    def test_old_human_decision_construction_without_portfolio_context_remains_valid(self) -> None:
        bundle = new_portfolio_linked_bundle()
        decision = _build_real_decision_with_thesis(bundle, "HD-1", as_of=utc(2025, 6, 1))
        self.assertIsNone(decision.portfolio_context)

    def test_no_execution_artifact_is_created(self) -> None:
        bundle = new_portfolio_linked_bundle()
        make_portfolio_snapshot(bundle, "PS-1", snapshot_date=dt.date(2025, 5, 1), as_of=utc(2025, 5, 1))
        make_position(bundle, "POS-1", portfolio_snapshot_id="PS-1", company_id="COMPANY-1", security_id="SEC-1")

        decision = _build_real_decision_with_thesis(
            bundle, "HD-1", as_of=utc(2025, 6, 1),
            portfolio_context=PortfolioContext(
                portfolio_snapshot_id="PS-1", existing_position_id="POS-1",
                intended_change_description="Trim to approximately 50 shares.", intended_target_quantity=50.0,
            ),
        )
        # No new PortfolioSnapshot/Position was created by recording the
        # decision -- the repository's own contents are untouched beyond
        # what the test itself explicitly added.
        self.assertEqual(len(bundle["portfolio_snapshots"].all_snapshots()), 1)
        self.assertEqual(len(bundle["positions"].for_snapshot("PS-1")), 1)
        # And nothing on the decision itself asserts execution occurred.
        self.assertFalse(hasattr(decision, "executed_quantity"))
        self.assertFalse(hasattr(decision, "execution_status"))


class HumanDecisionPortfolioLinkageReferentialIntegrityTests(unittest.TestCase):
    def test_missing_snapshot_reference_is_rejected(self) -> None:
        bundle = new_portfolio_linked_bundle()
        with self.assertRaises(ValueError):
            _build_real_decision_with_thesis(
                bundle, "HD-1", as_of=utc(2025, 6, 1),
                portfolio_context=PortfolioContext(
                    portfolio_snapshot_id="DOES-NOT-EXIST", existing_position_id=None,
                    intended_change_description="Initiate.", intended_target_quantity=None,
                ),
            )

    def test_missing_position_reference_is_rejected(self) -> None:
        bundle = new_portfolio_linked_bundle()
        make_portfolio_snapshot(bundle, "PS-1", snapshot_date=dt.date(2025, 5, 1), as_of=utc(2025, 5, 1))
        with self.assertRaises(ValueError):
            _build_real_decision_with_thesis(
                bundle, "HD-1", as_of=utc(2025, 6, 1),
                portfolio_context=PortfolioContext(
                    portfolio_snapshot_id="PS-1", existing_position_id="DOES-NOT-EXIST",
                    intended_change_description="Trim.", intended_target_quantity=50.0,
                ),
            )

    def test_position_not_belonging_to_the_named_snapshot_is_rejected(self) -> None:
        bundle = new_portfolio_linked_bundle()
        make_portfolio_snapshot(bundle, "PS-1", snapshot_date=dt.date(2025, 5, 1), as_of=utc(2025, 5, 1))
        make_portfolio_snapshot(bundle, "PS-OTHER", snapshot_date=dt.date(2025, 4, 1), as_of=utc(2025, 4, 1))
        make_position(bundle, "POS-OTHER", portfolio_snapshot_id="PS-OTHER", company_id="COMPANY-1", security_id="SEC-1")

        with self.assertRaises(ValueError):
            _build_real_decision_with_thesis(
                bundle, "HD-1", as_of=utc(2025, 6, 1),
                portfolio_context=PortfolioContext(
                    # PS-1 is the named snapshot, but POS-OTHER belongs to PS-OTHER.
                    portfolio_snapshot_id="PS-1", existing_position_id="POS-OTHER",
                    intended_change_description="Trim.", intended_target_quantity=50.0,
                ),
            )

    def test_unrelated_security_position_is_rejected(self) -> None:
        bundle = new_portfolio_linked_bundle()
        make_portfolio_snapshot(bundle, "PS-1", snapshot_date=dt.date(2025, 5, 1), as_of=utc(2025, 5, 1))
        make_position(bundle, "POS-UNRELATED", portfolio_snapshot_id="PS-1", company_id="COMPANY-OTHER", security_id="SEC-OTHER")

        with self.assertRaises(ValueError):
            _build_real_decision_with_thesis(
                bundle, "HD-1", company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 6, 1),
                portfolio_context=PortfolioContext(
                    portfolio_snapshot_id="PS-1", existing_position_id="POS-UNRELATED",
                    intended_change_description="Trim.", intended_target_quantity=50.0,
                ),
            )

    def test_company_only_decision_citing_a_real_position_is_rejected(self) -> None:
        # HumanDecision.security_id=None (company-level only); the named
        # Position always has a real, required security_id -- these can
        # never legitimately match.
        bundle = new_portfolio_linked_bundle()
        make_portfolio_snapshot(bundle, "PS-1", snapshot_date=dt.date(2025, 5, 1), as_of=utc(2025, 5, 1))
        make_position(bundle, "POS-1", portfolio_snapshot_id="PS-1", company_id="COMPANY-1", security_id="SEC-1")

        with self.assertRaises(ValueError):
            _build_real_decision_with_thesis(
                bundle, "HD-1", company_id="COMPANY-1", security_id=None, as_of=utc(2025, 6, 1),
                portfolio_context=PortfolioContext(
                    portfolio_snapshot_id="PS-1", existing_position_id="POS-1",
                    intended_change_description="Trim.", intended_target_quantity=50.0,
                ),
            )

    def test_company_only_decision_with_no_existing_position_is_accepted(self) -> None:
        bundle = new_portfolio_linked_bundle()
        make_portfolio_snapshot(bundle, "PS-1", snapshot_date=dt.date(2025, 5, 1), as_of=utc(2025, 5, 1))

        decision = _build_real_decision_with_thesis(
            bundle, "HD-1", company_id="COMPANY-1", security_id=None, as_of=utc(2025, 6, 1),
            portfolio_context=PortfolioContext(
                portfolio_snapshot_id="PS-1", existing_position_id=None,
                intended_change_description="Watching the company broadly; no security identified yet.",
                intended_target_quantity=None,
            ),
        )
        self.assertIsNone(decision.security_id)
        self.assertIsNone(decision.portfolio_context.existing_position_id)

    def test_snapshot_recorded_after_the_decision_is_rejected(self) -> None:
        bundle = new_portfolio_linked_bundle()
        make_portfolio_snapshot(bundle, "PS-FUTURE", snapshot_date=dt.date(2025, 7, 1), as_of=utc(2025, 7, 1))

        with self.assertRaises(ValueError):
            _build_real_decision_with_thesis(
                bundle, "HD-1", as_of=utc(2025, 6, 1),
                portfolio_context=PortfolioContext(
                    portfolio_snapshot_id="PS-FUTURE", existing_position_id=None,
                    intended_change_description="Initiate.", intended_target_quantity=None,
                ),
            )

    def test_snapshot_recorded_exactly_at_the_decision_time_is_accepted(self) -> None:
        # Equality boundary: require_dependent_not_before_dependency
        # accepts >=, not only strictly-later.
        bundle = new_portfolio_linked_bundle()
        make_portfolio_snapshot(bundle, "PS-1", snapshot_date=dt.date(2025, 6, 1), as_of=utc(2025, 6, 1))

        decision = _build_real_decision_with_thesis(
            bundle, "HD-1", as_of=utc(2025, 6, 1),
            portfolio_context=PortfolioContext(
                portfolio_snapshot_id="PS-1", existing_position_id=None,
                intended_change_description="Initiate.", intended_target_quantity=None,
            ),
        )
        self.assertEqual(decision.portfolio_context.portfolio_snapshot_id, "PS-1")

    def test_position_recorded_after_the_decision_is_rejected(self) -> None:
        bundle = new_portfolio_linked_bundle()
        make_portfolio_snapshot(bundle, "PS-1", snapshot_date=dt.date(2025, 5, 1), as_of=utc(2025, 5, 1))
        make_position(
            bundle, "POS-LATE", portfolio_snapshot_id="PS-1", company_id="COMPANY-1", security_id="SEC-1",
            ingested_at=utc(2025, 7, 1), recorded_at=utc(2025, 7, 1),
        )

        with self.assertRaises(ValueError):
            _build_real_decision_with_thesis(
                bundle, "HD-1", as_of=utc(2025, 6, 1),
                portfolio_context=PortfolioContext(
                    portfolio_snapshot_id="PS-1", existing_position_id="POS-LATE",
                    intended_change_description="Trim.", intended_target_quantity=50.0,
                ),
            )

    def test_position_recorded_exactly_at_the_decision_time_is_accepted(self) -> None:
        bundle = new_portfolio_linked_bundle()
        make_portfolio_snapshot(bundle, "PS-1", snapshot_date=dt.date(2025, 5, 1), as_of=utc(2025, 5, 1))
        make_position(
            bundle, "POS-1", portfolio_snapshot_id="PS-1", company_id="COMPANY-1", security_id="SEC-1",
            ingested_at=utc(2025, 6, 1), recorded_at=utc(2025, 6, 1),
        )

        decision = _build_real_decision_with_thesis(
            bundle, "HD-1", as_of=utc(2025, 6, 1),
            portfolio_context=PortfolioContext(
                portfolio_snapshot_id="PS-1", existing_position_id="POS-1",
                intended_change_description="Trim.", intended_target_quantity=50.0,
            ),
        )
        self.assertEqual(decision.portfolio_context.existing_position_id, "POS-1")

    def test_portfolio_context_without_repository_collaborators_is_rejected(self) -> None:
        from investment_engine.decision.human_decision import InMemoryHumanDecisionRepository

        bundle = new_portfolio_linked_bundle()
        make_portfolio_snapshot(bundle, "PS-1", snapshot_date=dt.date(2025, 5, 1), as_of=utc(2025, 5, 1))
        # Swap in a repository constructed WITHOUT portfolio collaborators.
        bundle["human_decisions"] = InMemoryHumanDecisionRepository(thesis_versions=bundle["thesis_versions"])

        with self.assertRaises(ValueError):
            _build_real_decision_with_thesis(
                bundle, "HD-1", as_of=utc(2025, 6, 1),
                portfolio_context=PortfolioContext(
                    portfolio_snapshot_id="PS-1", existing_position_id=None,
                    intended_change_description="Initiate.", intended_target_quantity=None,
                ),
            )


class OutcomePostmortemUnaffectedTests(unittest.TestCase):
    def test_decision_outcome_and_postmortem_construction_is_unaffected_by_portfolio_context(self) -> None:
        # investment_engine.outcomes references decision_id only and
        # needs no change -- a HumanDecision carrying a real
        # portfolio_context must remain fully usable as an Outcome's
        # own decision_id target, unmodified.
        from investment_engine.outcomes import DecisionOutcome, InMemoryDecisionOutcomeRepository, OutcomeHorizon
        from investment_engine.outcomes import InMemoryPostmortemAssessmentRepository, PostmortemAssessment
        from investment_engine.outcomes import OutcomeQualityJudgment, DirectionalJudgment, AttributionStatus
        from investment_engine.open_world_discovery.evaluation import JudgmentValue
        from investment_engine.counterfactuals import InMemoryDecisionCounterfactualRepository
        from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
        from investment_engine.repricing import InMemoryPriceObservationRepository
        from investment_engine.forecasts import InMemoryForecastRepository, InMemoryExpectationCalendarRepository

        bundle = new_portfolio_linked_bundle()
        make_portfolio_snapshot(bundle, "PS-1", snapshot_date=dt.date(2025, 5, 1), as_of=utc(2025, 5, 1))
        make_position(bundle, "POS-1", portfolio_snapshot_id="PS-1", company_id="COMPANY-1", security_id="SEC-1")

        decision = _build_real_decision_with_thesis(
            bundle, "HD-1", as_of=utc(2025, 6, 1),
            portfolio_context=PortfolioContext(
                portfolio_snapshot_id="PS-1", existing_position_id="POS-1",
                intended_change_description="Trim to approximately 50 shares.", intended_target_quantity=50.0,
            ),
        )

        documents = InMemorySourceDocumentRepository()
        chunks = InMemorySourceChunkRepository(documents)
        prices = InMemoryPriceObservationRepository(documents, chunks)
        forecasts = InMemoryForecastRepository(scenario_sets=bundle["scenario_sets"])
        calendar = InMemoryExpectationCalendarRepository(scenario_sets=bundle["scenario_sets"])
        decision_counterfactuals = InMemoryDecisionCounterfactualRepository(human_decisions=bundle["human_decisions"])
        decision_outcomes = InMemoryDecisionOutcomeRepository(
            human_decisions=bundle["human_decisions"], prices=prices, forecasts=forecasts,
            expected_events=calendar, thesis_versions=bundle["thesis_versions"],
        )
        postmortems = InMemoryPostmortemAssessmentRepository(
            decision_outcomes=decision_outcomes, decision_counterfactuals=decision_counterfactuals,
        )

        outcome = DecisionOutcome(
            decision_outcome_id="DO-1", decision_id="HD-1", horizon_label=OutcomeHorizon.HORIZON_30D,
            run_id="r", methodology_version="methodology_v2.4",
            entry_price_observation_id=None, horizon_price_observation_id=None, absolute_return=None,
            benchmark_security_id=None, benchmark_entry_price_observation_id=None,
            benchmark_horizon_price_observation_id=None, market_relative_return=None,
            referenced_forecast_ids=(), referenced_expected_event_ids=(), later_thesis_version_id=None,
            as_of_time=utc(2025, 7, 1), detected_at=utc(2025, 7, 1), ingested_at=utc(2025, 7, 1), recorded_at=utc(2025, 7, 1),
        )
        decision_outcomes.add(outcome)

        assessment = PostmortemAssessment(
            postmortem_assessment_id="PM-1", decision_outcome_id="DO-1", decision_id="HD-1",
            methodology_version="methodology_v2.4",
            outcome_quality=OutcomeQualityJudgment.NOT_EVALUABLE, outcome_quality_rationale="n/a",
            process_quality=JudgmentValue.NOT_EVALUABLE, process_quality_basis="n/a",
            fundamental_outcome_judgment=DirectionalJudgment.NOT_EVALUABLE,
            forecast_calibration_judgment=DirectionalJudgment.NOT_EVALUABLE,
            expectations_outcome_judgment=DirectionalJudgment.NOT_EVALUABLE,
            thesis_forecast_rationale="n/a",
            attribution_status=AttributionStatus.NOT_EVALUABLE, attribution_rationale="n/a",
            counterfactual_comparison_ids=(), counterfactual_rationale=None,
            lesson_category=None, lesson_rationale=None,
            recorded_at=utc(2025, 7, 2),
        )
        postmortems.add(assessment)

        self.assertIs(decision_outcomes.get("DO-1"), outcome)
        self.assertIs(postmortems.get("PM-1"), assessment)
        # The outcome/postmortem records themselves gained no new field.
        import dataclasses
        outcome_field_names = {f.name for f in dataclasses.fields(DecisionOutcome)}
        postmortem_field_names = {f.name for f in dataclasses.fields(PostmortemAssessment)}
        self.assertNotIn("portfolio_context", outcome_field_names)
        self.assertNotIn("portfolio_context", postmortem_field_names)


if __name__ == "__main__":
    unittest.main()
