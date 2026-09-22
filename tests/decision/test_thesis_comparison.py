"""Tests for `assemble_thesis_version_comparison`/`ThesisVersionComparison`
(Slice 2), per docs/ENGINE_SPEC.md §40-41. Golden-case tests using the
shipped Phase 8/9 builders are Slice 3's job (test_decision_golden_cases.py);
these tests exercise the comparison-assembly function and its own
construction invariants directly.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.decision import (
    DecisionAction,
    ImpliedExpectationsSnapshot,
    NewInformationDelta,
    NewInformationSnapshot,
    ScenarioProbabilities,
    SynthesisEvidenceSnapshot,
    ThesisVersionComparison,
    assemble_thesis_version_comparison,
)
from investment_engine.expectations.enums import GapStatus, TargetVariable
from investment_engine.forecasts import CatalystAlignmentState, ConfirmabilityState, MispricingState, ValidatedAsymmetryAssessment
from investment_engine.forecasts.validated_asymmetry import ClassificationRefusalReason, ValidatedAsymmetryClass, ValidatedAsymmetryOutcome, classify_validated_asymmetry
from investment_engine.repricing.enums import ValuationConsensusStatus
from investment_engine.research import ResearchSynthesizer, SurvivalStatus
from investment_engine.research.validation import ValidationDimension, resolve_validation_profile
from investment_engine.underwriting import PayoffState
from tests.decision.fixtures import make_human_decision, new_decision_bundle, utc
from tests.expectations.fixtures import add_metric, add_price
from tests.forecasts.fixtures_validated_asymmetry import make_survival_assessment
from tests.forecasts.test_validated_asymmetry_assessment import _build_full_validated_asymmetry_case, _make_assessment
from tests.research.adversarial_fixtures import _assumptions, make_expectations_interpretation, solve_gap
from tests.research.causal_fixtures import add_fact_claim
from tests.thesis.fixtures import make_thesis_version
from tests.thesis.test_thesis_version import _build_minimal_thesis_ingredients
from tests.underwriting.fixtures import make_bull_base_bear_branches, make_payoff_assessment, make_ready_causal_analysis, make_scenario_set


def _synthesize(bundle, run_id, *, causal_analysis_id, claims, as_of, findings=(), contradicting_evidence_claim_ids=(), unknowns=(), resolution_conditions=()):
    """Builds a real `ResearchSynthesis` via the real `ResearchSynthesizer`
    -- never a hand-built stand-in -- with a semantic_fn that returns
    exactly the caller-supplied raw findings/contradicting-evidence/
    unknowns/resolution-conditions, matching
    tests/thesis/test_thesis_golden_cases.py's own `_synthesize`
    precedent, parameterized here so tests can inject real, grounded
    evidence."""
    analysis = bundle["analyses"].get(causal_analysis_id)
    synthesizer = ResearchSynthesizer(
        syntheses=bundle["syntheses"],
        semantic_fn=lambda inputs: {
            "findings": list(findings), "disagreements": [], "unknowns": list(unknowns),
            "resolution_conditions": list(resolution_conditions),
            "contradicting_evidence_claim_ids": list(contradicting_evidence_claim_ids),
            "synthesis_narrative": None,
        },
    )
    result = synthesizer.synthesize(
        analysis, claims=claims, as_of=as_of, detected_at=as_of, run_id=run_id,
        methodology_version="methodology_v2.2", model_name="test-llm", model_version="v1", prompt_version="p1",
    )
    assert not result.rejected_items, f"unexpected rejections in test fixture: {result.rejected_items!r}"
    return result.synthesis


def _minimal_implied_expectations_snapshot(**overrides) -> ImpliedExpectationsSnapshot:
    defaults = dict(
        interpretation_id="EI-1", identifiability_status=None, model_applicability=None,
        consensus_status=ValuationConsensusStatus.NOT_YET_ASSESSED, treated_as_meaningful_market_expectation=False,
        expectations_gap_id="GAP-1", target_variable=TargetVariable.REVENUE_GROWTH, gap_status=GapStatus.INSUFFICIENT_EVIDENCE,
        solved_variable=None, implied_revenue_growth=None, implied_margin=None, implied_terminal_growth=None,
        other_implied_variables={}, consensus_forecast=None, internal_base_case=None,
        implied_vs_consensus=None, implied_vs_internal=None,
    )
    defaults.update(overrides)
    return ImpliedExpectationsSnapshot(**defaults)


def _assemble(bundle, decision):
    return assemble_thesis_version_comparison(
        decision, thesis_versions=bundle["thesis_versions"], validated_asymmetry_assessments=bundle["validated_asymmetry_assessments"],
        scenario_sets=bundle["scenario_sets"], expectations_interpretations=bundle["interpretations"],
        expectations_gaps=bundle["expectations_gaps"], research_syntheses=bundle["syntheses"],
    )


def _build_refused_thesis_ingredients(
    bundle, *, ca_id, ss_id, survival_id, vaa_id, as_of,
    probabilities=(0.25, 0.5, 0.25), expectations_interpretation_id=None, base_as_of=utc(2025, 1, 1),
):
    """The same UNKNOWN-survival refused recipe as
    `_build_minimal_thesis_ingredients` (tests/thesis/test_thesis_version.py),
    duplicated locally only because that shared helper has no way to
    override `branches`/`expectations_interpretation_id` on the
    `ScenarioSet` it builds -- needed here to isolate §40's
    OLD/NEW PROBABILITIES and IMPLIED EXPECTATIONS fields from a
    classification change, which is not this module's job to modify.
    `base_as_of` shifts the whole internal CA/SS/PA/Survival/VAA
    sequence (each one day apart, matching the shared helper's own
    fixed spacing) -- needed only when `expectations_interpretation_id`
    references a real interpretation dated later than the default
    January-2025 sequence, since the ScenarioSet must not precede what
    it references."""
    ca_as_of = base_as_of
    ss_as_of = base_as_of + dt.timedelta(days=1)
    payoff_as_of = base_as_of + dt.timedelta(days=2)
    survival_as_of = base_as_of + dt.timedelta(days=3)
    vaa_as_of = base_as_of + dt.timedelta(days=4)

    make_ready_causal_analysis(bundle, ca_id, as_of=ca_as_of)
    scenario_set = make_scenario_set(
        bundle, ss_id, causal_analysis_id=ca_id, as_of=ss_as_of,
        branches=make_bull_base_bear_branches(id_prefix=ss_id, probabilities=probabilities),
        expectations_interpretation_id=expectations_interpretation_id,
    )
    payoff = make_payoff_assessment(
        bundle, f"{ss_id}-PA", scenario_set_id=ss_id, as_of=payoff_as_of,
        state=PayoffState.INDETERMINATE_INSUFFICIENT_EVIDENCE,
        compared_branch_valuation_ranges={}, scenario_completeness_assessment_id=None,
        rationale="No completeness review on file yet.",
    )
    survival = make_survival_assessment(bundle, survival_id, as_of_time=survival_as_of, survival_status=SurvivalStatus.UNKNOWN)
    empty_profile = resolve_validation_profile(None, [])
    outcome = classify_validated_asymmetry(
        survival_state=SurvivalStatus.UNKNOWN, is_self_funding=None, payoff_state=payoff.state,
        omitted_risk_cap_applies=False, required_validation_dimensions=frozenset({ValidationDimension.COMMERCIAL_DEMAND}),
        validation_profile=empty_profile, mispricing_state=MispricingState.NOT_ASSESSED,
        confirmability_state=ConfirmabilityState.NO_CONFIRMATION_PATH_RECORDED,
        catalyst_alignment_state=CatalystAlignmentState.NOT_ESTABLISHED,
    )
    vaa = ValidatedAsymmetryAssessment(
        assessment_id=vaa_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id="COMPANY-1", security_id="SEC-1",
        survival_assessment_id=survival.assessment_id, payoff_assessment_id=payoff.payoff_assessment_id,
        external_validation_assessment_id=None, expectations_interpretation_id=None,
        required_validation_dimensions=frozenset({ValidationDimension.COMMERCIAL_DEMAND}),
        validation_dimension_rationale="Thesis depends on continued enterprise demand.",
        survival_state=SurvivalStatus.UNKNOWN, is_self_funding=None, payoff_state=payoff.state,
        omitted_risk_cap_applies=False, validation_profile=empty_profile, mispricing_state=MispricingState.NOT_ASSESSED,
        confirmability_state=ConfirmabilityState.NO_CONFIRMATION_PATH_RECORDED, contributing_forecast_ids=(),
        contributing_expected_event_ids=(), catalyst_alignment_state=CatalystAlignmentState.NOT_ESTABLISHED,
        outcome=outcome, as_of_time=vaa_as_of, detected_at=vaa_as_of, ingested_at=vaa_as_of, recorded_at=vaa_as_of,
    )
    bundle["validated_asymmetry_assessments"].add(vaa)
    return dict(scenario_set=scenario_set, payoff=payoff, survival=survival, vaa=vaa, as_of=as_of)


def _build_root_ingredients(
    bundle, *, as_of=utc(2025, 7, 1), probabilities=(0.25, 0.5, 0.25), expectations_interpretation_id=None,
    base_as_of=utc(2025, 1, 1),
):
    """A refused (UNKNOWN-survival) ThesisVersion, distinct ids from the
    default `_build_minimal_thesis_ingredients()` call so it can coexist
    in the same bundle as a second, richer thesis."""
    _build_refused_thesis_ingredients(
        bundle, ca_id="CA-OLD", ss_id="SS-OLD", survival_id="SURV-OLD", vaa_id="VAA-OLD", as_of=as_of,
        probabilities=probabilities, expectations_interpretation_id=expectations_interpretation_id, base_as_of=base_as_of,
    )
    thesis = make_thesis_version(
        bundle, "TV-OLD", thesis_id="THESIS-1",
        scenario_set_id="SS-OLD", validated_asymmetry_assessment_id="VAA-OLD",
        invalidation_conditions=("Demand does not materialize.",),
        as_of=as_of,
    )
    return thesis


def _build_validated_ingredients(bundle, *, as_of=utc(2025, 8, 1)):
    """A real VALIDATED_ASYMMETRY-classified ThesisVersion, per
    `_build_full_validated_asymmetry_case`'s own default outcome."""
    full_ingredients = _build_full_validated_asymmetry_case(bundle)
    assessment = _make_assessment(bundle, "VAA-NEW", full_ingredients)
    thesis = make_thesis_version(
        bundle, "TV-NEW", thesis_id="THESIS-1",
        scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-NEW",
        invalidation_conditions=("Demand does not materialize.", "A key customer relationship lapses."),
        as_of=as_of,
    )
    return thesis, assessment


class RootDecisionComparisonTests(unittest.TestCase):
    def test_root_decision_has_no_predecessor_state(self):
        bundle = new_decision_bundle()
        thesis = _build_root_ingredients(bundle)
        decision = make_human_decision(
            bundle, "DEC-1", current_thesis_version_id=thesis.thesis_version_id,
            decision_action=DecisionAction.WATCH, as_of=utc(2025, 7, 2),
        )

        comparison = _assemble(bundle, decision)

        self.assertFalse(comparison.has_predecessor)
        self.assertIsNone(comparison.previous_thesis_version_id)
        self.assertIsNone(comparison.previous_validated_asymmetry_outcome)
        self.assertIsNone(comparison.previous_mispricing_state)
        self.assertIsNone(comparison.previous_survival_state)
        self.assertIsNone(comparison.previous_payoff_state)
        self.assertIsNone(comparison.previous_scenario_probabilities)
        self.assertIsNone(comparison.previous_implied_expectations)
        self.assertIsNone(comparison.previous_invalidation_conditions)
        self.assertIsNone(comparison.validated_asymmetry_outcome_changed)
        self.assertIsNone(comparison.mispricing_state_changed)
        self.assertIsNone(comparison.survival_state_changed)
        self.assertIsNone(comparison.payoff_state_changed)
        self.assertIsNone(comparison.scenario_probabilities_changed)
        self.assertIsNone(comparison.implied_expectations_changed)
        self.assertIsNone(comparison.invalidation_conditions_added)
        self.assertIsNone(comparison.invalidation_conditions_removed)

        self.assertEqual(comparison.current_thesis_version_id, thesis.thesis_version_id)
        self.assertEqual(comparison.current_survival_state, SurvivalStatus.UNKNOWN)
        self.assertEqual(comparison.current_mispricing_state, MispricingState.NOT_ASSESSED)
        self.assertEqual(
            comparison.current_validated_asymmetry_outcome,
            ValidatedAsymmetryOutcome(classification=None, refusal_reason=ClassificationRefusalReason.SURVIVAL_UNKNOWN),
        )
        self.assertEqual(comparison.current_scenario_probabilities, ScenarioProbabilities(0.25, 0.5, 0.25))
        self.assertIsNone(comparison.current_implied_expectations)
        self.assertEqual(comparison.current_invalidation_conditions, ("Demand does not materialize.",))

        self.assertIsNone(comparison.previous_new_information)
        self.assertIsNone(comparison.new_information_delta)
        self.assertIsNone(comparison.current_new_information.change_candidate_id)
        self.assertIsNone(comparison.current_new_information.synthesis_evidence)


class ChangedThesisComparisonTests(unittest.TestCase):
    def test_changed_classification_and_invalidation_conditions_are_detected(self):
        bundle = new_decision_bundle()
        old_thesis = _build_root_ingredients(bundle)
        new_thesis, _ = _build_validated_ingredients(bundle)
        decision = make_human_decision(
            bundle, "DEC-1", current_thesis_version_id=new_thesis.thesis_version_id,
            previous_thesis_version_id=old_thesis.thesis_version_id,
            decision_action=DecisionAction.ADD, as_of=utc(2025, 8, 2),
        )

        comparison = _assemble(bundle, decision)

        self.assertTrue(comparison.has_predecessor)
        self.assertEqual(comparison.previous_thesis_version_id, old_thesis.thesis_version_id)

        self.assertEqual(comparison.previous_survival_state, SurvivalStatus.UNKNOWN)
        self.assertEqual(comparison.current_survival_state, SurvivalStatus.PASS)
        self.assertTrue(comparison.survival_state_changed)

        self.assertEqual(comparison.previous_mispricing_state, MispricingState.NOT_ASSESSED)
        self.assertEqual(comparison.current_mispricing_state, MispricingState.APPEARS_MISPRICED)
        self.assertTrue(comparison.mispricing_state_changed)

        self.assertIsNone(comparison.previous_validated_asymmetry_outcome.classification)
        self.assertEqual(comparison.current_validated_asymmetry_outcome.classification, ValidatedAsymmetryClass.VALIDATED_ASYMMETRY)
        self.assertTrue(comparison.validated_asymmetry_outcome_changed)

        self.assertEqual(comparison.invalidation_conditions_added, ("A key customer relationship lapses.",))
        self.assertEqual(comparison.invalidation_conditions_removed, ())

    def test_unchanged_thesis_reports_no_deltas(self):
        bundle = new_decision_bundle()
        first = _build_root_ingredients(bundle, as_of=utc(2025, 7, 1))
        _build_minimal_thesis_ingredients(bundle, ca_id="CA-OLD-2", ss_id="SS-OLD-2", survival_id="SURV-OLD-2", vaa_id="VAA-OLD-2")
        second = make_thesis_version(
            bundle, "TV-OLD-2", thesis_id="THESIS-1", previous_thesis_version_id="TV-OLD",
            scenario_set_id="SS-OLD-2", validated_asymmetry_assessment_id="VAA-OLD-2",
            invalidation_conditions=("Demand does not materialize.",), as_of=utc(2025, 7, 5),
        )
        decision = make_human_decision(
            bundle, "DEC-1", current_thesis_version_id=second.thesis_version_id,
            previous_thesis_version_id=first.thesis_version_id,
            decision_action=DecisionAction.WATCH,
            decision_reason="No material thesis variable changed; monitoring only.",
            as_of=utc(2025, 7, 6),
        )

        comparison = _assemble(bundle, decision)

        self.assertTrue(comparison.has_predecessor)
        self.assertFalse(comparison.validated_asymmetry_outcome_changed)
        self.assertFalse(comparison.mispricing_state_changed)
        self.assertFalse(comparison.survival_state_changed)
        self.assertFalse(comparison.payoff_state_changed)
        self.assertFalse(comparison.scenario_probabilities_changed)
        self.assertFalse(comparison.implied_expectations_changed)
        self.assertEqual(comparison.current_scenario_probabilities, comparison.previous_scenario_probabilities)
        self.assertIsNone(comparison.current_implied_expectations)
        self.assertIsNone(comparison.previous_implied_expectations)
        self.assertEqual(comparison.invalidation_conditions_added, ())
        self.assertEqual(comparison.invalidation_conditions_removed, ())


class ComparisonReferentialIntegrityTests(unittest.TestCase):
    def test_missing_current_thesis_version_raises(self):
        bundle = new_decision_bundle()
        thesis = _build_root_ingredients(bundle)
        decision = make_human_decision(
            bundle, "DEC-1", current_thesis_version_id=thesis.thesis_version_id, as_of=utc(2025, 7, 2),
        )
        object.__setattr__(decision, "current_thesis_version_id", "DOES-NOT-EXIST")

        with self.assertRaises(ValueError):
            _assemble(bundle, decision)

    def test_missing_previous_thesis_version_raises(self):
        bundle = new_decision_bundle()
        thesis = _build_root_ingredients(bundle)
        decision = make_human_decision(
            bundle, "DEC-1", current_thesis_version_id=thesis.thesis_version_id, as_of=utc(2025, 7, 2),
        )
        object.__setattr__(decision, "previous_thesis_version_id", "DOES-NOT-EXIST")

        with self.assertRaises(ValueError):
            _assemble(bundle, decision)


class ScenarioProbabilitiesComparisonTests(unittest.TestCase):
    def test_changed_probabilities_are_detected_with_no_other_change(self):
        bundle = new_decision_bundle()
        old_thesis = _build_root_ingredients(bundle, as_of=utc(2025, 7, 1), probabilities=(0.25, 0.5, 0.25))
        _build_refused_thesis_ingredients(
            bundle, ca_id="CA-NEW", ss_id="SS-NEW", survival_id="SURV-NEW", vaa_id="VAA-NEW", as_of=utc(2025, 7, 4),
            probabilities=(0.4, 0.4, 0.2),
        )
        new_thesis = make_thesis_version(
            bundle, "TV-NEW", thesis_id="THESIS-1", previous_thesis_version_id="TV-OLD",
            scenario_set_id="SS-NEW", validated_asymmetry_assessment_id="VAA-NEW",
            invalidation_conditions=("Demand does not materialize.",), as_of=utc(2025, 7, 4),
        )
        decision = make_human_decision(
            bundle, "DEC-1", current_thesis_version_id=new_thesis.thesis_version_id,
            previous_thesis_version_id=old_thesis.thesis_version_id,
            decision_action=DecisionAction.WATCH, as_of=utc(2025, 7, 5),
        )

        comparison = _assemble(bundle, decision)

        self.assertEqual(comparison.previous_scenario_probabilities, ScenarioProbabilities(0.25, 0.5, 0.25))
        self.assertEqual(comparison.current_scenario_probabilities, ScenarioProbabilities(0.4, 0.4, 0.2))
        self.assertTrue(comparison.scenario_probabilities_changed)
        # Isolated: nothing else about the (still refused) classification changed.
        self.assertFalse(comparison.validated_asymmetry_outcome_changed)
        self.assertFalse(comparison.mispricing_state_changed)
        self.assertFalse(comparison.survival_state_changed)

    def test_unchanged_probabilities_are_reported_as_unchanged(self):
        # Already covered end-to-end by ChangedThesisComparisonTests's own
        # test_unchanged_thesis_reports_no_deltas; this test isolates the
        # exact probability values for clarity.
        bundle = new_decision_bundle()
        old_thesis = _build_root_ingredients(bundle, as_of=utc(2025, 7, 1))
        _build_minimal_thesis_ingredients(bundle, ca_id="CA-OLD-2", ss_id="SS-OLD-2", survival_id="SURV-OLD-2", vaa_id="VAA-OLD-2")
        new_thesis = make_thesis_version(
            bundle, "TV-OLD-2", thesis_id="THESIS-1", previous_thesis_version_id="TV-OLD",
            scenario_set_id="SS-OLD-2", validated_asymmetry_assessment_id="VAA-OLD-2",
            invalidation_conditions=("Demand does not materialize.",), as_of=utc(2025, 7, 5),
        )
        decision = make_human_decision(
            bundle, "DEC-1", current_thesis_version_id=new_thesis.thesis_version_id,
            previous_thesis_version_id=old_thesis.thesis_version_id,
            decision_action=DecisionAction.WATCH, as_of=utc(2025, 7, 6),
        )

        comparison = _assemble(bundle, decision)

        self.assertEqual(comparison.previous_scenario_probabilities, ScenarioProbabilities(0.25, 0.5, 0.25))
        self.assertEqual(comparison.current_scenario_probabilities, ScenarioProbabilities(0.25, 0.5, 0.25))
        self.assertFalse(comparison.scenario_probabilities_changed)


class ImpliedExpectationsComparisonTests(unittest.TestCase):
    def test_implied_expectations_absent_on_both_sides_for_a_root_decision(self):
        bundle = new_decision_bundle()
        thesis = _build_root_ingredients(bundle)
        decision = make_human_decision(bundle, "DEC-1", current_thesis_version_id=thesis.thesis_version_id, as_of=utc(2025, 7, 2))

        comparison = _assemble(bundle, decision)

        self.assertIsNone(comparison.current_implied_expectations)
        self.assertIsNone(comparison.implied_expectations_changed)

    def test_implied_expectations_present_on_both_sides_with_the_same_verdict_is_unchanged(self):
        bundle = new_decision_bundle()
        # One real ExpectationsGap, solved once (solve_gap's own document
        # ids are fixed and cannot be ingested twice into one bundle),
        # wrapped in two distinct ExpectationsInterpretation records --
        # two real analyses that happen to reach the identical verdict.
        gap = solve_gap(bundle, as_of=utc(2025, 3, 3))
        old_interpretation = make_expectations_interpretation(bundle, "EI-OLD", gap, as_of_time=utc(2025, 3, 3))
        new_interpretation = make_expectations_interpretation(bundle, "EI-NEW", gap, as_of_time=utc(2025, 3, 4))

        old_thesis = _build_root_ingredients(
            bundle, as_of=utc(2025, 3, 10), expectations_interpretation_id="EI-OLD", base_as_of=utc(2025, 3, 5),
        )
        _build_refused_thesis_ingredients(
            bundle, ca_id="CA-NEW", ss_id="SS-NEW", survival_id="SURV-NEW", vaa_id="VAA-NEW", as_of=utc(2025, 3, 16),
            expectations_interpretation_id="EI-NEW", base_as_of=utc(2025, 3, 11),
        )
        new_thesis = make_thesis_version(
            bundle, "TV-NEW", thesis_id="THESIS-1", previous_thesis_version_id="TV-OLD",
            scenario_set_id="SS-NEW", validated_asymmetry_assessment_id="VAA-NEW",
            invalidation_conditions=("Demand does not materialize.",), as_of=utc(2025, 3, 16),
        )
        decision = make_human_decision(
            bundle, "DEC-1", current_thesis_version_id=new_thesis.thesis_version_id,
            previous_thesis_version_id=old_thesis.thesis_version_id, as_of=utc(2025, 3, 17),
        )

        comparison = _assemble(bundle, decision)

        self.assertIsNotNone(comparison.previous_implied_expectations)
        self.assertIsNotNone(comparison.current_implied_expectations)
        # Different underlying interpretation_ids (two separate solves)...
        self.assertNotEqual(comparison.previous_implied_expectations.interpretation_id, comparison.current_implied_expectations.interpretation_id)
        self.assertEqual(comparison.previous_implied_expectations.interpretation_id, old_interpretation.interpretation_id)
        self.assertEqual(comparison.current_implied_expectations.interpretation_id, new_interpretation.interpretation_id)
        # ...but the same identifiability/applicability/consensus/meaningfulness verdict -> unchanged.
        self.assertEqual(
            comparison.previous_implied_expectations.identifiability_status, comparison.current_implied_expectations.identifiability_status,
        )
        self.assertFalse(comparison.implied_expectations_changed)

    def test_implied_expectations_absent_on_previous_side_only(self):
        bundle = new_decision_bundle()
        gap = solve_gap(bundle, as_of=utc(2025, 3, 3))
        new_interpretation = make_expectations_interpretation(bundle, "EI-NEW", gap, as_of_time=utc(2025, 3, 4))

        old_thesis = _build_root_ingredients(bundle, as_of=utc(2025, 3, 5))  # no expectations_interpretation_id; default Jan-2025 dates
        _build_refused_thesis_ingredients(
            bundle, ca_id="CA-NEW", ss_id="SS-NEW", survival_id="SURV-NEW", vaa_id="VAA-NEW", as_of=utc(2025, 3, 10),
            expectations_interpretation_id="EI-NEW", base_as_of=utc(2025, 3, 5),
        )
        new_thesis = make_thesis_version(
            bundle, "TV-NEW", thesis_id="THESIS-1", previous_thesis_version_id="TV-OLD",
            scenario_set_id="SS-NEW", validated_asymmetry_assessment_id="VAA-NEW",
            invalidation_conditions=("Demand does not materialize.",), as_of=utc(2025, 3, 10),
        )
        decision = make_human_decision(
            bundle, "DEC-1", current_thesis_version_id=new_thesis.thesis_version_id,
            previous_thesis_version_id=old_thesis.thesis_version_id, as_of=utc(2025, 3, 11),
        )

        comparison = _assemble(bundle, decision)

        self.assertIsNone(comparison.previous_implied_expectations)
        self.assertIsNotNone(comparison.current_implied_expectations)
        self.assertEqual(comparison.current_implied_expectations.interpretation_id, new_interpretation.interpretation_id)
        self.assertTrue(comparison.implied_expectations_changed)

    def test_tampered_expectations_interpretation_reference_raises(self):
        # ScenarioSetRepository.add() already refuses a dangling
        # expectations_interpretation_id at construction time (it cannot
        # be built in the first place), so this exercises the same
        # defense-in-depth re-verification via post-construction
        # tampering, mirroring every other tampering test in this file.
        bundle = new_decision_bundle()
        thesis = _build_root_ingredients(bundle)
        decision = make_human_decision(bundle, "DEC-1", current_thesis_version_id=thesis.thesis_version_id, as_of=utc(2025, 7, 2))

        scenario_set = bundle["scenario_sets"].get("SS-OLD")
        object.__setattr__(scenario_set, "expectations_interpretation_id", "DOES-NOT-EXIST")

        with self.assertRaises(ValueError):
            _assemble(bundle, decision)

    def test_same_classification_different_implied_scalar_is_reported_as_changed(self):
        # The regression case the first implementation of this
        # correction would have missed if implied_expectations_changed
        # compared only identifiability/applicability/consensus: two
        # real ExpectationsGaps that reach the IDENTICAL classification
        # but solve to a genuinely DIFFERENT implied_revenue_growth must
        # still be reported as changed.
        bundle = new_decision_bundle()
        gap1 = solve_gap(bundle, as_of=utc(2025, 3, 3))
        old_interpretation = make_expectations_interpretation(bundle, "EI-OLD", gap1, as_of_time=utc(2025, 3, 3))

        engine_bundle = bundle["engine_bundle"]
        add_metric(engine_bundle, "OBS-REVENUE-2", "REVENUE", "COMPANY-2", 1050.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(engine_bundle, "OBS-NET-DEBT-2", "NET_DEBT", "COMPANY-2", 500.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(engine_bundle, "OBS-SHARES-2", "DILUTED_SHARES_OUTSTANDING", "COMPANY-2", 100.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_price(engine_bundle, "OBS-PRICE-2", "SEC-2", dt.date(2025, 3, 1), 34.42857142857142, publicly_available_at=utc(2025, 3, 1, 21))
        gap2 = bundle["reverse_dcf_engine"].evaluate(company_id="COMPANY-2", security_id="SEC-2", as_of=utc(2025, 3, 3), assumptions=_assumptions())
        # A second, real, independently-solved gap -- deliberately
        # wrapped in an interpretation for COMPANY-1/SEC-1 (the
        # ExpectationsInterpretationRepository does not require an
        # interpretation's company/security to match its own cited
        # gap's) purely so it can be referenced by a COMPANY-1
        # ScenarioSet in this test; the reverse-DCF solve itself is
        # entirely real.
        new_interpretation = make_expectations_interpretation(
            bundle, "EI-NEW", gap2, as_of_time=utc(2025, 3, 4), company_id="COMPANY-1", security_id="SEC-1",
        )
        self.assertEqual(old_interpretation.identifiability_status, new_interpretation.identifiability_status)
        self.assertEqual(old_interpretation.model_applicability, new_interpretation.model_applicability)
        self.assertEqual(old_interpretation.consensus_status, new_interpretation.consensus_status)
        self.assertNotEqual(gap1.implied_revenue_growth, gap2.implied_revenue_growth)

        old_thesis = _build_root_ingredients(
            bundle, as_of=utc(2025, 3, 10), expectations_interpretation_id="EI-OLD", base_as_of=utc(2025, 3, 5),
        )
        _build_refused_thesis_ingredients(
            bundle, ca_id="CA-NEW", ss_id="SS-NEW", survival_id="SURV-NEW", vaa_id="VAA-NEW", as_of=utc(2025, 3, 16),
            expectations_interpretation_id="EI-NEW", base_as_of=utc(2025, 3, 11),
        )
        new_thesis = make_thesis_version(
            bundle, "TV-NEW", thesis_id="THESIS-1",
            scenario_set_id="SS-NEW", validated_asymmetry_assessment_id="VAA-NEW",
            invalidation_conditions=("Demand does not materialize.",), as_of=utc(2025, 3, 16),
        )
        decision = make_human_decision(
            bundle, "DEC-1", current_thesis_version_id=new_thesis.thesis_version_id,
            previous_thesis_version_id=old_thesis.thesis_version_id, as_of=utc(2025, 3, 17),
        )

        comparison = _assemble(bundle, decision)

        self.assertEqual(comparison.previous_implied_expectations.implied_revenue_growth, gap1.implied_revenue_growth)
        self.assertEqual(comparison.current_implied_expectations.implied_revenue_growth, gap2.implied_revenue_growth)
        self.assertEqual(
            comparison.previous_implied_expectations.identifiability_status,
            comparison.current_implied_expectations.identifiability_status,
        )
        self.assertTrue(comparison.implied_expectations_changed)


class NewInformationComparisonTests(unittest.TestCase):
    """§40's `NEW INFORMATION` / Definition of Done item 19."""

    def _finding(self, text: str, claim_id: str) -> dict:
        return {
            "finding_text": text, "supporting_claim_ids": [claim_id],
            "supporting_causal_edge_ids": [], "supporting_validator_relationship_ids": [], "supporting_challenge_ids": [],
        }

    def test_new_grounded_finding_and_contradicting_evidence_are_surfaced(self):
        bundle = new_decision_bundle()
        _build_refused_thesis_ingredients(
            bundle, ca_id="CA-EVID", ss_id="SS-EVID", survival_id="SURV-EVID", vaa_id="VAA-EVID",
            as_of=utc(2025, 4, 8), base_as_of=utc(2025, 4, 1),
        )
        claim1 = bundle["claims"].get("CA-EVID-CLAIM-1")
        claim2 = add_fact_claim(bundle, "CA-EVID-CLAIM-2", "CA-EVID-DOC-2", "Contradicting evidence text.", publicly_available_at=utc(2025, 4, 6))
        claim3 = add_fact_claim(bundle, "CA-EVID-CLAIM-3", "CA-EVID-DOC-3", "New grounded finding text.", publicly_available_at=utc(2025, 4, 6))

        rs_old = _synthesize(
            bundle, "RS-OLD", causal_analysis_id="CA-EVID", claims=[claim1], as_of=utc(2025, 4, 7),
            findings=[self._finding("Initial finding.", claim1.claim_id)],
            unknowns=["Whether demand persists."], resolution_conditions=["Confirm next quarter's bookings."],
        )
        rs_new = _synthesize(
            bundle, "RS-NEW", causal_analysis_id="CA-EVID", claims=[claim1, claim2, claim3], as_of=utc(2025, 4, 9),
            findings=[self._finding("Initial finding.", claim1.claim_id), self._finding("New grounded finding.", claim3.claim_id)],
            contradicting_evidence_claim_ids=[claim2.claim_id],
            unknowns=["Whether demand persists.", "New unknown."], resolution_conditions=["Confirm next quarter's bookings."],
        )
        # Same ScenarioSet/ValidatedAsymmetryAssessment on both sides --
        # isolates the NEW INFORMATION delta from any classification/
        # probability change.
        tv_old = make_thesis_version(
            bundle, "TV-OLD", thesis_id="THESIS-EVID", scenario_set_id="SS-EVID", validated_asymmetry_assessment_id="VAA-EVID",
            research_synthesis_id=rs_old.synthesis_id, as_of=utc(2025, 4, 8),
        )
        tv_new = make_thesis_version(
            bundle, "TV-NEW", thesis_id="THESIS-EVID", scenario_set_id="SS-EVID", validated_asymmetry_assessment_id="VAA-EVID",
            research_synthesis_id=rs_new.synthesis_id, as_of=utc(2025, 4, 10),
        )
        decision = make_human_decision(
            bundle, "DEC-1", current_thesis_version_id=tv_new.thesis_version_id, previous_thesis_version_id=tv_old.thesis_version_id,
            as_of=utc(2025, 4, 11),
        )

        comparison = _assemble(bundle, decision)
        delta = comparison.new_information_delta

        self.assertFalse(comparison.validated_asymmetry_outcome_changed)
        self.assertFalse(comparison.scenario_probabilities_changed)

        self.assertEqual(len(delta.new_findings), 1)
        self.assertEqual(delta.new_findings[0].supporting_claim_ids, (claim3.claim_id,))
        self.assertEqual(delta.removed_findings, ())
        self.assertEqual(delta.new_contradicting_evidence_claim_ids, (claim2.claim_id,))
        self.assertEqual(delta.removed_contradicting_evidence_claim_ids, ())
        self.assertEqual(delta.new_unknowns, ("New unknown.",))
        self.assertEqual(delta.new_resolution_conditions, ())

    def test_unchanged_evidence_is_not_falsely_reported_changed_despite_a_new_synthesis_id(self):
        bundle = new_decision_bundle()
        _build_refused_thesis_ingredients(
            bundle, ca_id="CA-SAME", ss_id="SS-SAME", survival_id="SURV-SAME", vaa_id="VAA-SAME",
            as_of=utc(2025, 5, 8), base_as_of=utc(2025, 5, 1),
        )
        claim1 = bundle["claims"].get("CA-SAME-CLAIM-1")

        rs_a = _synthesize(
            bundle, "RS-A", causal_analysis_id="CA-SAME", claims=[claim1], as_of=utc(2025, 5, 7),
            findings=[self._finding("F.", claim1.claim_id)],
        )
        rs_b = _synthesize(
            bundle, "RS-B", causal_analysis_id="CA-SAME", claims=[claim1], as_of=utc(2025, 5, 9),
            findings=[self._finding("F, rephrased -- same underlying claim.", claim1.claim_id)],
        )
        self.assertNotEqual(rs_a.synthesis_id, rs_b.synthesis_id)
        self.assertNotEqual(rs_a.findings[0].finding_id, rs_b.findings[0].finding_id)

        tv_old = make_thesis_version(
            bundle, "TV-OLD", thesis_id="THESIS-SAME", scenario_set_id="SS-SAME", validated_asymmetry_assessment_id="VAA-SAME",
            research_synthesis_id=rs_a.synthesis_id, as_of=utc(2025, 5, 8),
        )
        tv_new = make_thesis_version(
            bundle, "TV-NEW", thesis_id="THESIS-SAME", scenario_set_id="SS-SAME", validated_asymmetry_assessment_id="VAA-SAME",
            research_synthesis_id=rs_b.synthesis_id, as_of=utc(2025, 5, 10),
        )
        decision = make_human_decision(
            bundle, "DEC-1", current_thesis_version_id=tv_new.thesis_version_id, previous_thesis_version_id=tv_old.thesis_version_id,
            as_of=utc(2025, 5, 11),
        )

        comparison = _assemble(bundle, decision)

        self.assertNotEqual(
            comparison.current_new_information.synthesis_evidence.research_synthesis_id,
            comparison.previous_new_information.synthesis_evidence.research_synthesis_id,
        )
        self.assertEqual(comparison.new_information_delta.new_findings, ())
        self.assertEqual(comparison.new_information_delta.removed_findings, ())

    def test_synthesis_absent_on_current_side_only_is_handled_honestly(self):
        bundle = new_decision_bundle()
        _build_refused_thesis_ingredients(
            bundle, ca_id="CA-ABS", ss_id="SS-ABS", survival_id="SURV-ABS", vaa_id="VAA-ABS",
            as_of=utc(2025, 6, 8), base_as_of=utc(2025, 6, 1),
        )
        claim1 = bundle["claims"].get("CA-ABS-CLAIM-1")
        rs = _synthesize(
            bundle, "RS-ABS", causal_analysis_id="CA-ABS", claims=[claim1], as_of=utc(2025, 6, 7),
            findings=[self._finding("F.", claim1.claim_id)],
        )
        tv_old = make_thesis_version(
            bundle, "TV-OLD", thesis_id="THESIS-ABS", scenario_set_id="SS-ABS", validated_asymmetry_assessment_id="VAA-ABS",
            research_synthesis_id=rs.synthesis_id, as_of=utc(2025, 6, 8),
        )
        tv_new = make_thesis_version(
            bundle, "TV-NEW", thesis_id="THESIS-ABS", scenario_set_id="SS-ABS", validated_asymmetry_assessment_id="VAA-ABS",
            research_synthesis_id=None, as_of=utc(2025, 6, 10),
        )
        decision = make_human_decision(
            bundle, "DEC-1", current_thesis_version_id=tv_new.thesis_version_id, previous_thesis_version_id=tv_old.thesis_version_id,
            as_of=utc(2025, 6, 11),
        )

        comparison = _assemble(bundle, decision)

        self.assertIsNone(comparison.current_new_information.synthesis_evidence)
        self.assertIsNotNone(comparison.previous_new_information.synthesis_evidence)
        self.assertEqual(comparison.new_information_delta.new_findings, ())
        self.assertEqual(len(comparison.new_information_delta.removed_findings), 1)
        self.assertEqual(comparison.new_information_delta.removed_findings[0].supporting_claim_ids, (claim1.claim_id,))

    def test_synthesis_absent_on_both_sides_is_handled_honestly(self):
        bundle = new_decision_bundle()
        old_thesis = _build_root_ingredients(bundle, as_of=utc(2025, 6, 20), base_as_of=utc(2025, 6, 15))
        _build_refused_thesis_ingredients(
            bundle, ca_id="CA-ABS3", ss_id="SS-ABS3", survival_id="SURV-ABS3", vaa_id="VAA-ABS3",
            as_of=utc(2025, 6, 25), base_as_of=utc(2025, 6, 21),
        )
        new_thesis = make_thesis_version(
            bundle, "TV-NEW3", thesis_id="THESIS-1", scenario_set_id="SS-ABS3", validated_asymmetry_assessment_id="VAA-ABS3",
            as_of=utc(2025, 6, 25),
        )
        decision = make_human_decision(
            bundle, "DEC-1", current_thesis_version_id=new_thesis.thesis_version_id, previous_thesis_version_id=old_thesis.thesis_version_id,
            as_of=utc(2025, 6, 26),
        )

        comparison = _assemble(bundle, decision)

        self.assertIsNone(comparison.current_new_information.synthesis_evidence)
        self.assertIsNone(comparison.previous_new_information.synthesis_evidence)
        delta = comparison.new_information_delta
        self.assertEqual(delta.new_findings, ())
        self.assertEqual(delta.removed_findings, ())
        self.assertEqual(delta.new_contradicting_evidence_claim_ids, ())
        self.assertEqual(delta.new_unknowns, ())
        self.assertEqual(delta.new_resolution_conditions, ())
        self.assertFalse(delta.change_candidate_id_changed)


class ThesisVersionComparisonConstructionTests(unittest.TestCase):
    def _minimal_no_predecessor_kwargs(self):
        return dict(
            current_thesis_version_id="TV-1", previous_thesis_version_id=None, has_predecessor=False,
            current_validated_asymmetry_outcome=ValidatedAsymmetryOutcome(
                classification=None, refusal_reason=ClassificationRefusalReason.SURVIVAL_UNKNOWN
            ),
            previous_validated_asymmetry_outcome=None, validated_asymmetry_outcome_changed=None,
            current_mispricing_state=MispricingState.NOT_ASSESSED, previous_mispricing_state=None, mispricing_state_changed=None,
            current_survival_state=SurvivalStatus.UNKNOWN, previous_survival_state=None, survival_state_changed=None,
            current_payoff_state=None, previous_payoff_state=None, payoff_state_changed=None,
            current_scenario_probabilities=ScenarioProbabilities(0.25, 0.5, 0.25),
            previous_scenario_probabilities=None, scenario_probabilities_changed=None,
            current_implied_expectations=None, previous_implied_expectations=None, implied_expectations_changed=None,
            current_new_information=NewInformationSnapshot(change_candidate_id=None, synthesis_evidence=None),
            previous_new_information=None, new_information_delta=None,
            current_invalidation_conditions=("A condition.",), previous_invalidation_conditions=None,
            invalidation_conditions_added=None, invalidation_conditions_removed=None,
        )

    def test_valid_no_predecessor_comparison_constructs(self):
        ThesisVersionComparison(**self._minimal_no_predecessor_kwargs())

    def test_has_predecessor_false_with_a_populated_previous_field_is_rejected(self):
        kwargs = self._minimal_no_predecessor_kwargs()
        kwargs["previous_thesis_version_id"] = "TV-0"
        with self.assertRaises(ValueError):
            ThesisVersionComparison(**kwargs)

    def test_has_predecessor_true_with_a_missing_previous_field_is_rejected(self):
        kwargs = self._minimal_no_predecessor_kwargs()
        kwargs["has_predecessor"] = True
        kwargs["previous_thesis_version_id"] = "TV-0"
        # previous_validated_asymmetry_outcome intentionally left None
        with self.assertRaises(ValueError):
            ThesisVersionComparison(**kwargs)

    def test_blank_current_thesis_version_id_is_rejected(self):
        kwargs = self._minimal_no_predecessor_kwargs()
        kwargs["current_thesis_version_id"] = "   "
        with self.assertRaises(ValueError):
            ThesisVersionComparison(**kwargs)

    def test_empty_current_invalidation_conditions_is_rejected(self):
        kwargs = self._minimal_no_predecessor_kwargs()
        kwargs["current_invalidation_conditions"] = ()
        with self.assertRaises(ValueError):
            ThesisVersionComparison(**kwargs)

    def test_previous_implied_expectations_populated_while_has_predecessor_is_false_is_rejected(self):
        kwargs = self._minimal_no_predecessor_kwargs()
        kwargs["previous_implied_expectations"] = _minimal_implied_expectations_snapshot()
        with self.assertRaises(ValueError):
            ThesisVersionComparison(**kwargs)

    def test_previous_scenario_probabilities_populated_while_has_predecessor_is_false_is_rejected(self):
        kwargs = self._minimal_no_predecessor_kwargs()
        kwargs["previous_scenario_probabilities"] = ScenarioProbabilities(0.3, 0.4, 0.3)
        with self.assertRaises(ValueError):
            ThesisVersionComparison(**kwargs)

    def test_previous_new_information_populated_while_has_predecessor_is_false_is_rejected(self):
        kwargs = self._minimal_no_predecessor_kwargs()
        kwargs["previous_new_information"] = NewInformationSnapshot(change_candidate_id=None, synthesis_evidence=None)
        with self.assertRaises(ValueError):
            ThesisVersionComparison(**kwargs)

    def test_new_information_delta_populated_while_has_predecessor_is_false_is_rejected(self):
        kwargs = self._minimal_no_predecessor_kwargs()
        kwargs["new_information_delta"] = NewInformationDelta(
            change_candidate_id_changed=False, new_findings=(), removed_findings=(),
            new_contradicting_evidence_claim_ids=(), removed_contradicting_evidence_claim_ids=(),
            new_disagreements=(), removed_disagreements=(), new_unknowns=(), resolved_unknowns=(),
            new_resolution_conditions=(), removed_resolution_conditions=(),
        )
        with self.assertRaises(ValueError):
            ThesisVersionComparison(**kwargs)


if __name__ == "__main__":
    unittest.main()
