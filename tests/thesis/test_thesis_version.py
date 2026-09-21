"""Tests for `ThesisVersion`/`InMemoryThesisVersionRepository` (Slice 1
only), per docs/ENGINE_SPEC.md §39 and
docs/PHASE_9_THESIS_OBJECT_DESIGN.md. No version-chain behavior and no
golden cases here -- see the module docstrings for why those are
Slice 2/3.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.research import SurvivalStatus
from investment_engine.research.validation import ValidationDimension, resolve_validation_profile
from investment_engine.forecasts import CatalystAlignmentState, ConfirmabilityState, MispricingState, ValidatedAsymmetryAssessment
from investment_engine.forecasts.validated_asymmetry import classify_validated_asymmetry
from investment_engine.thesis import HorizonSpec, ThesisVersion
from investment_engine.underwriting import PayoffState
from tests.thesis.fixtures import make_change_candidate, make_thesis_version, new_thesis_bundle, utc
from tests.underwriting.fixtures import make_completeness_assessment, make_payoff_assessment, make_ready_causal_analysis, make_scenario_set
from tests.forecasts.fixtures_validated_asymmetry import make_survival_assessment
from tests.inside_outside_view.fixtures import make_minimal_synthesis
from investment_engine.research import ResearchSynthesizer


def _empty_profile():
    return resolve_validation_profile(None, [])


def _build_minimal_thesis_ingredients(
    bundle, *, ca_id="CA-1", ss_id="SS-1", survival_id="SURV-1", vaa_id="VAA-1", as_of=None,
    company_id="COMPANY-1", security_id="SEC-1",
):
    """The smallest real object graph a ThesisVersion can legally
    reference: an UNKNOWN-survival ValidatedAsymmetryAssessment (refuses
    at classify_validated_asymmetry's first gate, so no payoff/
    validation/mispricing/confirmability/catalyst evidence is needed to
    make it internally consistent) over an otherwise-real ScenarioSet.
    Slice 1 does not care WHAT the classification is, only that the
    reference resolves and is self-consistent -- see test_validated_
    asymmetry_assessment.py for the equivalent precedent."""
    as_of = as_of or utc(2025, 6, 1)
    make_ready_causal_analysis(bundle, ca_id, company_id=company_id, security_id=security_id, as_of=utc(2025, 1, 1))
    scenario_set = make_scenario_set(
        bundle, ss_id, causal_analysis_id=ca_id, company_id=company_id, security_id=security_id, as_of=utc(2025, 1, 2),
    )
    payoff = make_payoff_assessment(
        bundle, f"{ss_id}-PA", scenario_set_id=ss_id, as_of=utc(2025, 1, 3),
        state=PayoffState.INDETERMINATE_INSUFFICIENT_EVIDENCE,
        compared_branch_valuation_ranges={}, scenario_completeness_assessment_id=None,
        rationale="No completeness review on file yet.",
    )
    survival = make_survival_assessment(
        bundle, survival_id, company_id=company_id, security_id=security_id,
        as_of_time=utc(2025, 1, 4), survival_status=SurvivalStatus.UNKNOWN,
    )
    outcome = classify_validated_asymmetry(
        survival_state=SurvivalStatus.UNKNOWN, is_self_funding=None, payoff_state=payoff.state,
        omitted_risk_cap_applies=False, required_validation_dimensions=frozenset({ValidationDimension.COMMERCIAL_DEMAND}),
        validation_profile=_empty_profile(), mispricing_state=MispricingState.NOT_ASSESSED,
        confirmability_state=ConfirmabilityState.NO_CONFIRMATION_PATH_RECORDED,
        catalyst_alignment_state=CatalystAlignmentState.NOT_ESTABLISHED,
    )
    vaa = ValidatedAsymmetryAssessment(
        assessment_id=vaa_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id,
        survival_assessment_id=survival.assessment_id, payoff_assessment_id=payoff.payoff_assessment_id,
        external_validation_assessment_id=None, expectations_interpretation_id=None,
        required_validation_dimensions=frozenset({ValidationDimension.COMMERCIAL_DEMAND}),
        validation_dimension_rationale="Thesis depends on continued enterprise demand.",
        survival_state=SurvivalStatus.UNKNOWN, is_self_funding=None, payoff_state=payoff.state,
        omitted_risk_cap_applies=False, validation_profile=_empty_profile(), mispricing_state=MispricingState.NOT_ASSESSED,
        confirmability_state=ConfirmabilityState.NO_CONFIRMATION_PATH_RECORDED, contributing_forecast_ids=(),
        contributing_expected_event_ids=(), catalyst_alignment_state=CatalystAlignmentState.NOT_ESTABLISHED,
        outcome=outcome, as_of_time=utc(2025, 1, 5), detected_at=utc(2025, 1, 5), ingested_at=utc(2025, 1, 5), recorded_at=utc(2025, 1, 5),
    )
    bundle["validated_asymmetry_assessments"].add(vaa)
    return dict(scenario_set=scenario_set, payoff=payoff, survival=survival, vaa=vaa, as_of=as_of)


def _horizon(**overrides) -> HorizonSpec:
    defaults = dict(start=utc(2026, 1, 1), end=utc(2026, 6, 1))
    defaults.update(overrides)
    return HorizonSpec(**defaults)


class HorizonSpecTests(unittest.TestCase):
    def test_valid_horizon_is_accepted(self) -> None:
        horizon = _horizon()
        self.assertEqual(horizon.start, utc(2026, 1, 1))

    def test_start_only_is_accepted(self) -> None:
        horizon = _horizon(end=None)
        self.assertIsNone(horizon.end)

    def test_end_only_is_accepted(self) -> None:
        horizon = _horizon(start=None)
        self.assertIsNone(horizon.start)

    def test_neither_bound_is_accepted(self) -> None:
        horizon = HorizonSpec(start=None, end=None)
        self.assertIsNone(horizon.start)
        self.assertIsNone(horizon.end)

    def test_inverted_order_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _horizon(start=utc(2026, 6, 1), end=utc(2026, 1, 1))

    def test_naive_start_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _horizon(start=dt.datetime(2026, 1, 1))

    def test_naive_end_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _horizon(end=dt.datetime(2026, 6, 1))


class ThesisVersionConstructionTests(unittest.TestCase):
    def _kwargs(self, **overrides) -> dict:
        defaults = dict(
            thesis_version_id="TV-1", thesis_id="TV-1", previous_thesis_version_id=None,
            run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1",
            change_candidate_id=None, scenario_set_id="SS-1", research_synthesis_id=None,
            validated_asymmetry_assessment_id="VAA-1",
            primary_thesis_horizon=None, expected_catalyst_window=None,
            expected_fundamental_realization_period=None, thesis_horizon_rationale=None,
            invalidation_conditions=("A second hyperscaler customer fails to materialize.",),
            as_of_time=utc(2025, 6, 1), detected_at=utc(2025, 6, 1), ingested_at=utc(2025, 6, 1), recorded_at=utc(2025, 6, 1),
        )
        defaults.update(overrides)
        return defaults

    def test_valid_minimal_thesis_is_accepted(self) -> None:
        thesis = ThesisVersion(**self._kwargs())
        self.assertEqual(thesis.thesis_version_id, "TV-1")
        self.assertIsNone(thesis.primary_thesis_horizon)

    def test_blank_thesis_version_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ThesisVersion(**self._kwargs(thesis_version_id="  "))

    def test_blank_thesis_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ThesisVersion(**self._kwargs(thesis_id=""))

    def test_blank_previous_thesis_version_id_is_rejected_when_present(self) -> None:
        with self.assertRaises(ValueError):
            ThesisVersion(**self._kwargs(previous_thesis_version_id="   "))

    def test_none_previous_thesis_version_id_is_accepted(self) -> None:
        thesis = ThesisVersion(**self._kwargs(previous_thesis_version_id=None))
        self.assertIsNone(thesis.previous_thesis_version_id)

    def test_non_blank_previous_thesis_version_id_is_accepted(self) -> None:
        thesis = ThesisVersion(**self._kwargs(previous_thesis_version_id="TV-0"))
        self.assertEqual(thesis.previous_thesis_version_id, "TV-0")

    def test_blank_company_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ThesisVersion(**self._kwargs(company_id=""))

    def test_blank_scenario_set_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ThesisVersion(**self._kwargs(scenario_set_id=""))

    def test_blank_validated_asymmetry_assessment_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ThesisVersion(**self._kwargs(validated_asymmetry_assessment_id="   "))

    def test_blank_change_candidate_id_is_rejected_when_present(self) -> None:
        with self.assertRaises(ValueError):
            ThesisVersion(**self._kwargs(change_candidate_id=""))

    def test_none_change_candidate_id_is_accepted(self) -> None:
        thesis = ThesisVersion(**self._kwargs(change_candidate_id=None))
        self.assertIsNone(thesis.change_candidate_id)

    def test_blank_research_synthesis_id_is_rejected_when_present(self) -> None:
        with self.assertRaises(ValueError):
            ThesisVersion(**self._kwargs(research_synthesis_id="  "))

    def test_naive_as_of_time_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ThesisVersion(**self._kwargs(as_of_time=dt.datetime(2025, 6, 1)))

    def test_naive_recorded_at_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ThesisVersion(**self._kwargs(recorded_at=dt.datetime(2025, 6, 1)))

    # --- horizon fields ---

    def test_all_horizons_none_with_no_rationale_is_accepted(self) -> None:
        thesis = ThesisVersion(**self._kwargs())
        self.assertIsNone(thesis.thesis_horizon_rationale)

    def test_horizon_set_without_rationale_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ThesisVersion(**self._kwargs(primary_thesis_horizon=_horizon(), thesis_horizon_rationale=None))

    def test_horizon_set_with_blank_rationale_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ThesisVersion(**self._kwargs(primary_thesis_horizon=_horizon(), thesis_horizon_rationale="   "))

    def test_horizon_set_with_rationale_is_accepted(self) -> None:
        thesis = ThesisVersion(
            **self._kwargs(primary_thesis_horizon=_horizon(), thesis_horizon_rationale="Catalyst expected within two quarters.")
        )
        self.assertEqual(thesis.primary_thesis_horizon, _horizon())

    def test_catalyst_window_alone_requires_rationale(self) -> None:
        with self.assertRaises(ValueError):
            ThesisVersion(**self._kwargs(expected_catalyst_window=_horizon(), thesis_horizon_rationale=None))

    def test_realization_period_alone_requires_rationale(self) -> None:
        with self.assertRaises(ValueError):
            ThesisVersion(**self._kwargs(expected_fundamental_realization_period=_horizon(), thesis_horizon_rationale=None))

    def test_rationale_without_any_horizon_is_accepted(self) -> None:
        # Nothing forbids an explanatory note even with no horizon
        # asserted -- only the reverse (a horizon with no explanation)
        # is rejected.
        thesis = ThesisVersion(**self._kwargs(thesis_horizon_rationale="No horizon asserted yet; too early to say."))
        self.assertIsNone(thesis.primary_thesis_horizon)

    def test_blank_rationale_without_any_horizon_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ThesisVersion(**self._kwargs(thesis_horizon_rationale="   "))

    def test_non_horizonspec_value_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ThesisVersion(**self._kwargs(primary_thesis_horizon=(utc(2026, 1, 1), utc(2026, 6, 1)), thesis_horizon_rationale="x"))

    # --- invalidation_conditions ---

    def test_empty_invalidation_conditions_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ThesisVersion(**self._kwargs(invalidation_conditions=()))

    def test_blank_invalidation_condition_entry_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ThesisVersion(**self._kwargs(invalidation_conditions=("Real condition.", "   ")))

    def test_multiple_invalidation_conditions_are_accepted(self) -> None:
        thesis = ThesisVersion(
            **self._kwargs(invalidation_conditions=("Condition A.", "Condition B."))
        )
        self.assertEqual(len(thesis.invalidation_conditions), 2)


class ThesisVersionRepositoryHappyPathTests(unittest.TestCase):
    def test_minimal_valid_thesis_persists_and_is_retrievable(self) -> None:
        bundle = new_thesis_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)
        thesis = make_thesis_version(
            bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=ingredients["as_of"],
        )
        self.assertIs(bundle["thesis_versions"].get("TV-1"), thesis)

    def test_for_company_returns_only_that_companys_theses(self) -> None:
        bundle = new_thesis_bundle()
        _build_minimal_thesis_ingredients(bundle, ca_id="CA-1", ss_id="SS-1", survival_id="SURV-1", vaa_id="VAA-1")
        _build_minimal_thesis_ingredients(
            bundle, ca_id="CA-2", ss_id="SS-2", survival_id="SURV-2", vaa_id="VAA-2",
            company_id="COMPANY-OTHER", security_id="SEC-OTHER",
        )
        first = make_thesis_version(bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=utc(2025, 6, 1))
        second = make_thesis_version(
            bundle, "TV-2", scenario_set_id="SS-2", validated_asymmetry_assessment_id="VAA-2", as_of=utc(2025, 6, 1),
            company_id="COMPANY-OTHER", security_id="SEC-OTHER",
        )
        self.assertEqual({t.thesis_version_id for t in bundle["thesis_versions"].for_company("COMPANY-1")}, {"TV-1"})
        self.assertEqual({t.thesis_version_id for t in bundle["thesis_versions"].for_company("COMPANY-OTHER")}, {"TV-2"})

    def test_duplicate_thesis_version_id_is_rejected(self) -> None:
        bundle = new_thesis_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)
        make_thesis_version(bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=ingredients["as_of"])
        with self.assertRaises(ValueError):
            make_thesis_version(bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=ingredients["as_of"])

    def test_optional_change_candidate_reference_is_accepted(self) -> None:
        bundle = new_thesis_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)
        candidate = make_change_candidate("CC-1", evaluation_as_of=utc(2025, 1, 1))
        bundle["change_candidates"].add(candidate)
        thesis = make_thesis_version(
            bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1",
            change_candidate_id="CC-1", as_of=ingredients["as_of"],
        )
        self.assertEqual(thesis.change_candidate_id, "CC-1")

    def test_optional_research_synthesis_reference_sharing_the_same_causal_analysis_is_accepted(self) -> None:
        bundle = new_thesis_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)
        analysis = bundle["analyses"].get("CA-1")
        claim = bundle["claims"].get("CA-1-CLAIM-1")
        synthesizer = ResearchSynthesizer(
            syntheses=bundle["syntheses"],
            semantic_fn=lambda inputs: {
                "findings": [], "disagreements": [], "unknowns": [], "resolution_conditions": [],
                "contradicting_evidence_claim_ids": [], "synthesis_narrative": None,
            },
        )
        result = synthesizer.synthesize(
            analysis, claims=[claim], as_of=utc(2025, 1, 2), detected_at=utc(2025, 1, 2), run_id="RS-1",
            methodology_version="methodology_v2.2", model_name="test-llm", model_version="v1", prompt_version="p1",
        )
        thesis = make_thesis_version(
            bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1",
            research_synthesis_id=result.synthesis.synthesis_id, as_of=ingredients["as_of"],
        )
        self.assertEqual(thesis.research_synthesis_id, result.synthesis.synthesis_id)


class ThesisVersionReferentialIntegrityTests(unittest.TestCase):
    def test_missing_scenario_set_is_rejected(self) -> None:
        bundle = new_thesis_bundle()
        _build_minimal_thesis_ingredients(bundle)
        with self.assertRaises(ValueError):
            make_thesis_version(bundle, "TV-1", scenario_set_id="DOES-NOT-EXIST", validated_asymmetry_assessment_id="VAA-1", as_of=utc(2025, 6, 1))

    def test_missing_validated_asymmetry_assessment_is_rejected(self) -> None:
        bundle = new_thesis_bundle()
        _build_minimal_thesis_ingredients(bundle)
        with self.assertRaises(ValueError):
            make_thesis_version(bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="DOES-NOT-EXIST", as_of=utc(2025, 6, 1))

    def test_scenario_set_company_mismatch_is_rejected(self) -> None:
        bundle = new_thesis_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)
        with self.assertRaises(ValueError):
            make_thesis_version(
                bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1",
                company_id="COMPANY-OTHER", as_of=ingredients["as_of"],
            )

    def test_scenario_set_mismatch_between_the_two_required_references_is_rejected(self) -> None:
        # ThesisVersion.scenario_set_id must equal the scenario_set_id
        # transitively reachable via validated_asymmetry_assessment_id ->
        # PayoffAssessment.scenario_set_id -- a second, unrelated
        # ScenarioSet must not silently substitute.
        bundle = new_thesis_bundle()
        _build_minimal_thesis_ingredients(bundle, ca_id="CA-1", ss_id="SS-1", survival_id="SURV-1", vaa_id="VAA-1")
        make_ready_causal_analysis(bundle, "CA-2", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-2", causal_analysis_id="CA-2", as_of=utc(2025, 1, 2))
        with self.assertRaises(ValueError):
            make_thesis_version(bundle, "TV-1", scenario_set_id="SS-2", validated_asymmetry_assessment_id="VAA-1", as_of=utc(2025, 6, 1))

    def test_missing_research_synthesis_is_rejected_when_cited(self) -> None:
        bundle = new_thesis_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)
        with self.assertRaises(ValueError):
            make_thesis_version(
                bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1",
                research_synthesis_id="DOES-NOT-EXIST", as_of=ingredients["as_of"],
            )

    def test_research_synthesis_referencing_a_different_causal_analysis_is_rejected(self) -> None:
        bundle = new_thesis_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)
        # make_minimal_synthesis builds its OWN, unrelated CausalAnalysis --
        # a real ResearchSynthesis, but about a different causal chain than
        # the ScenarioSet's own causal_analysis_id.
        synthesis = make_minimal_synthesis(bundle, "RS-OTHER", as_of=utc(2025, 1, 2))
        with self.assertRaises(ValueError):
            make_thesis_version(
                bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1",
                research_synthesis_id=synthesis.synthesis_id, as_of=ingredients["as_of"],
            )

    def test_missing_change_candidate_is_rejected_when_cited(self) -> None:
        bundle = new_thesis_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)
        with self.assertRaises(ValueError):
            make_thesis_version(
                bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1",
                change_candidate_id="DOES-NOT-EXIST", as_of=ingredients["as_of"],
            )

    def test_change_candidate_company_mismatch_is_rejected(self) -> None:
        bundle = new_thesis_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)
        candidate = make_change_candidate("CC-1", company_id="COMPANY-OTHER", evaluation_as_of=utc(2025, 1, 1))
        bundle["change_candidates"].add(candidate)
        with self.assertRaises(ValueError):
            make_thesis_version(
                bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1",
                change_candidate_id="CC-1", as_of=ingredients["as_of"],
            )

    def test_change_candidate_security_mismatch_is_rejected(self) -> None:
        bundle = new_thesis_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)
        candidate = make_change_candidate("CC-1", security_id="SEC-OTHER", evaluation_as_of=utc(2025, 1, 1))
        bundle["change_candidates"].add(candidate)
        with self.assertRaises(ValueError):
            make_thesis_version(
                bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1",
                change_candidate_id="CC-1", as_of=ingredients["as_of"],
            )

    def test_pit_violation_before_scenario_set_is_rejected(self) -> None:
        bundle = new_thesis_bundle()
        _build_minimal_thesis_ingredients(bundle)
        with self.assertRaises(ValueError):
            make_thesis_version(
                bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=utc(2024, 1, 1),
            )

    def test_pit_violation_before_validated_asymmetry_assessment_is_rejected(self) -> None:
        bundle = new_thesis_bundle()
        _build_minimal_thesis_ingredients(bundle)
        # scenario_set as_of is utc(2025,1,2); vaa as_of is utc(2025,1,5) --
        # pick a thesis as_of between the two to isolate the VAA check.
        with self.assertRaises(ValueError):
            make_thesis_version(
                bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=utc(2025, 1, 3),
            )

    def test_pit_violation_before_change_candidate_is_rejected(self) -> None:
        bundle = new_thesis_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)
        candidate = make_change_candidate("CC-1", evaluation_as_of=utc(2025, 12, 1))
        bundle["change_candidates"].add(candidate)
        with self.assertRaises(ValueError):
            make_thesis_version(
                bundle, "TV-1", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1",
                change_candidate_id="CC-1", as_of=ingredients["as_of"],
            )


class ThesisVersionRepositoryTamperingTests(unittest.TestCase):
    def test_repository_rejects_a_scenario_set_id_tampered_after_construction(self) -> None:
        bundle = new_thesis_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)
        thesis = ThesisVersion(
            thesis_version_id="TV-1", thesis_id="TV-1", previous_thesis_version_id=None,
            run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1",
            change_candidate_id=None, scenario_set_id="SS-1", research_synthesis_id=None,
            validated_asymmetry_assessment_id="VAA-1",
            primary_thesis_horizon=None, expected_catalyst_window=None,
            expected_fundamental_realization_period=None, thesis_horizon_rationale=None,
            invalidation_conditions=("Real condition.",),
            as_of_time=ingredients["as_of"], detected_at=ingredients["as_of"],
            ingested_at=ingredients["as_of"], recorded_at=ingredients["as_of"],
        )
        object.__setattr__(thesis, "scenario_set_id", "DOES-NOT-EXIST")
        with self.assertRaises(ValueError):
            bundle["thesis_versions"].add(thesis)

    def test_repository_rejects_invalidation_conditions_tampered_to_empty(self) -> None:
        bundle = new_thesis_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)
        thesis = ThesisVersion(
            thesis_version_id="TV-1", thesis_id="TV-1", previous_thesis_version_id=None,
            run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1",
            change_candidate_id=None, scenario_set_id="SS-1", research_synthesis_id=None,
            validated_asymmetry_assessment_id="VAA-1",
            primary_thesis_horizon=None, expected_catalyst_window=None,
            expected_fundamental_realization_period=None, thesis_horizon_rationale=None,
            invalidation_conditions=("Real condition.",),
            as_of_time=ingredients["as_of"], detected_at=ingredients["as_of"],
            ingested_at=ingredients["as_of"], recorded_at=ingredients["as_of"],
        )
        object.__setattr__(thesis, "invalidation_conditions", ())
        with self.assertRaises(ValueError):
            bundle["thesis_versions"].add(thesis)

    def test_repository_rejects_a_nested_horizon_tampered_to_invalid_ordering(self) -> None:
        bundle = new_thesis_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)
        horizon = _horizon()
        thesis = ThesisVersion(
            thesis_version_id="TV-1", thesis_id="TV-1", previous_thesis_version_id=None,
            run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1",
            change_candidate_id=None, scenario_set_id="SS-1", research_synthesis_id=None,
            validated_asymmetry_assessment_id="VAA-1",
            primary_thesis_horizon=horizon, expected_catalyst_window=None,
            expected_fundamental_realization_period=None, thesis_horizon_rationale="Explained.",
            invalidation_conditions=("Real condition.",),
            as_of_time=ingredients["as_of"], detected_at=ingredients["as_of"],
            ingested_at=ingredients["as_of"], recorded_at=ingredients["as_of"],
        )
        object.__setattr__(thesis.primary_thesis_horizon, "start", utc(2027, 1, 1))
        object.__setattr__(thesis.primary_thesis_horizon, "end", utc(2020, 1, 1))
        with self.assertRaises(ValueError):
            bundle["thesis_versions"].add(thesis)

    def test_repository_rejects_company_id_tampered_after_construction(self) -> None:
        bundle = new_thesis_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)
        thesis = ThesisVersion(
            thesis_version_id="TV-1", thesis_id="TV-1", previous_thesis_version_id=None,
            run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1",
            change_candidate_id=None, scenario_set_id="SS-1", research_synthesis_id=None,
            validated_asymmetry_assessment_id="VAA-1",
            primary_thesis_horizon=None, expected_catalyst_window=None,
            expected_fundamental_realization_period=None, thesis_horizon_rationale=None,
            invalidation_conditions=("Real condition.",),
            as_of_time=ingredients["as_of"], detected_at=ingredients["as_of"],
            ingested_at=ingredients["as_of"], recorded_at=ingredients["as_of"],
        )
        object.__setattr__(thesis, "company_id", "COMPANY-OTHER")
        with self.assertRaises(ValueError):
            bundle["thesis_versions"].add(thesis)


class ThesisVersionChainTests(unittest.TestCase):
    """Slice 2: previous_thesis_version_id resolution and for_thesis()."""

    def test_root_version_with_no_previous_is_accepted(self) -> None:
        bundle = new_thesis_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)
        thesis = make_thesis_version(
            bundle, "TV-1", thesis_id="THESIS-A", previous_thesis_version_id=None,
            scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=ingredients["as_of"],
        )
        self.assertIsNone(thesis.previous_thesis_version_id)

    def test_second_version_referencing_a_real_root_is_accepted(self) -> None:
        bundle = new_thesis_bundle()
        _build_minimal_thesis_ingredients(bundle, ca_id="CA-1", ss_id="SS-1", survival_id="SURV-1", vaa_id="VAA-1", as_of=utc(2025, 6, 1))
        _build_minimal_thesis_ingredients(bundle, ca_id="CA-2", ss_id="SS-2", survival_id="SURV-2", vaa_id="VAA-2", as_of=utc(2025, 9, 1))
        root = make_thesis_version(
            bundle, "TV-1", thesis_id="THESIS-A", scenario_set_id="SS-1",
            validated_asymmetry_assessment_id="VAA-1", as_of=utc(2025, 6, 1),
        )
        second = make_thesis_version(
            bundle, "TV-2", thesis_id="THESIS-A", previous_thesis_version_id="TV-1",
            scenario_set_id="SS-2", validated_asymmetry_assessment_id="VAA-2", as_of=utc(2025, 9, 1),
        )
        self.assertEqual(second.previous_thesis_version_id, root.thesis_version_id)

    def test_equal_timestamps_between_versions_is_accepted(self) -> None:
        # require_dependent_not_before_dependency rejects STRICTLY
        # earlier, not equal -- a same-instant second version is legal.
        bundle = new_thesis_bundle()
        _build_minimal_thesis_ingredients(bundle, ca_id="CA-1", ss_id="SS-1", survival_id="SURV-1", vaa_id="VAA-1", as_of=utc(2025, 6, 1))
        _build_minimal_thesis_ingredients(bundle, ca_id="CA-2", ss_id="SS-2", survival_id="SURV-2", vaa_id="VAA-2", as_of=utc(2025, 6, 1))
        make_thesis_version(bundle, "TV-1", thesis_id="THESIS-A", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=utc(2025, 6, 1))
        second = make_thesis_version(
            bundle, "TV-2", thesis_id="THESIS-A", previous_thesis_version_id="TV-1",
            scenario_set_id="SS-2", validated_asymmetry_assessment_id="VAA-2", as_of=utc(2025, 6, 1),
        )
        self.assertEqual(second.as_of_time, utc(2025, 6, 1))

    def test_missing_previous_version_is_rejected(self) -> None:
        bundle = new_thesis_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)
        with self.assertRaises(ValueError):
            make_thesis_version(
                bundle, "TV-1", thesis_id="THESIS-A", previous_thesis_version_id="DOES-NOT-EXIST",
                scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=ingredients["as_of"],
            )

    def test_self_reference_is_rejected(self) -> None:
        # TV-1 cannot reference itself as its own predecessor -- it does
        # not exist yet at the moment add() resolves the reference, so
        # this is caught by the ordinary "predecessor does not exist"
        # path, with no special-case code required.
        bundle = new_thesis_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle)
        with self.assertRaises(ValueError):
            make_thesis_version(
                bundle, "TV-1", thesis_id="THESIS-A", previous_thesis_version_id="TV-1",
                scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=ingredients["as_of"],
            )

    def test_previous_version_with_mismatched_thesis_id_is_rejected(self) -> None:
        bundle = new_thesis_bundle()
        _build_minimal_thesis_ingredients(bundle, ca_id="CA-1", ss_id="SS-1", survival_id="SURV-1", vaa_id="VAA-1", as_of=utc(2025, 6, 1))
        _build_minimal_thesis_ingredients(bundle, ca_id="CA-2", ss_id="SS-2", survival_id="SURV-2", vaa_id="VAA-2", as_of=utc(2025, 9, 1))
        make_thesis_version(bundle, "TV-1", thesis_id="THESIS-A", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=utc(2025, 6, 1))
        with self.assertRaises(ValueError):
            make_thesis_version(
                bundle, "TV-2", thesis_id="THESIS-B", previous_thesis_version_id="TV-1",
                scenario_set_id="SS-2", validated_asymmetry_assessment_id="VAA-2", as_of=utc(2025, 9, 1),
            )

    def test_previous_version_company_mismatch_is_rejected(self) -> None:
        bundle = new_thesis_bundle()
        _build_minimal_thesis_ingredients(bundle, ca_id="CA-1", ss_id="SS-1", survival_id="SURV-1", vaa_id="VAA-1", as_of=utc(2025, 6, 1))
        _build_minimal_thesis_ingredients(
            bundle, ca_id="CA-2", ss_id="SS-2", survival_id="SURV-2", vaa_id="VAA-2", as_of=utc(2025, 9, 1),
            company_id="COMPANY-OTHER", security_id="SEC-OTHER",
        )
        make_thesis_version(bundle, "TV-1", thesis_id="THESIS-A", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=utc(2025, 6, 1))
        with self.assertRaises(ValueError):
            make_thesis_version(
                bundle, "TV-2", thesis_id="THESIS-A", previous_thesis_version_id="TV-1",
                company_id="COMPANY-OTHER", security_id="SEC-OTHER",
                scenario_set_id="SS-2", validated_asymmetry_assessment_id="VAA-2", as_of=utc(2025, 9, 1),
            )

    def test_previous_version_security_mismatch_is_rejected(self) -> None:
        bundle = new_thesis_bundle()
        _build_minimal_thesis_ingredients(bundle, ca_id="CA-1", ss_id="SS-1", survival_id="SURV-1", vaa_id="VAA-1", as_of=utc(2025, 6, 1))
        _build_minimal_thesis_ingredients(
            bundle, ca_id="CA-2", ss_id="SS-2", survival_id="SURV-2", vaa_id="VAA-2", as_of=utc(2025, 9, 1),
            security_id="SEC-OTHER",
        )
        make_thesis_version(bundle, "TV-1", thesis_id="THESIS-A", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=utc(2025, 6, 1))
        with self.assertRaises(ValueError):
            make_thesis_version(
                bundle, "TV-2", thesis_id="THESIS-A", previous_thesis_version_id="TV-1",
                security_id="SEC-OTHER",
                scenario_set_id="SS-2", validated_asymmetry_assessment_id="VAA-2", as_of=utc(2025, 9, 1),
            )

    def test_pit_violation_before_previous_version_is_rejected(self) -> None:
        bundle = new_thesis_bundle()
        _build_minimal_thesis_ingredients(bundle, ca_id="CA-1", ss_id="SS-1", survival_id="SURV-1", vaa_id="VAA-1", as_of=utc(2025, 9, 1))
        _build_minimal_thesis_ingredients(bundle, ca_id="CA-2", ss_id="SS-2", survival_id="SURV-2", vaa_id="VAA-2", as_of=utc(2025, 1, 6))
        make_thesis_version(bundle, "TV-1", thesis_id="THESIS-A", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=utc(2025, 9, 1))
        with self.assertRaises(ValueError):
            make_thesis_version(
                bundle, "TV-2", thesis_id="THESIS-A", previous_thesis_version_id="TV-1",
                scenario_set_id="SS-2", validated_asymmetry_assessment_id="VAA-2", as_of=utc(2025, 1, 6),
            )

    def test_two_versions_may_share_the_same_previous_version(self) -> None:
        # No no-fork/single-head constraint is implemented -- see the
        # Slice 2 checkpoint's unresolved policy question. Two
        # independent "child" versions off the same root must both be
        # accepted.
        bundle = new_thesis_bundle()
        _build_minimal_thesis_ingredients(bundle, ca_id="CA-1", ss_id="SS-1", survival_id="SURV-1", vaa_id="VAA-1", as_of=utc(2025, 6, 1))
        _build_minimal_thesis_ingredients(bundle, ca_id="CA-2", ss_id="SS-2", survival_id="SURV-2", vaa_id="VAA-2", as_of=utc(2025, 9, 1))
        _build_minimal_thesis_ingredients(bundle, ca_id="CA-3", ss_id="SS-3", survival_id="SURV-3", vaa_id="VAA-3", as_of=utc(2025, 9, 2))
        make_thesis_version(bundle, "TV-1", thesis_id="THESIS-A", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=utc(2025, 6, 1))
        child_a = make_thesis_version(
            bundle, "TV-2A", thesis_id="THESIS-A", previous_thesis_version_id="TV-1",
            scenario_set_id="SS-2", validated_asymmetry_assessment_id="VAA-2", as_of=utc(2025, 9, 1),
        )
        child_b = make_thesis_version(
            bundle, "TV-2B", thesis_id="THESIS-A", previous_thesis_version_id="TV-1",
            scenario_set_id="SS-3", validated_asymmetry_assessment_id="VAA-3", as_of=utc(2025, 9, 2),
        )
        self.assertEqual(child_a.previous_thesis_version_id, child_b.previous_thesis_version_id)

    def test_for_thesis_returns_all_versions_sharing_thesis_id_ordered_by_as_of_time(self) -> None:
        bundle = new_thesis_bundle()
        _build_minimal_thesis_ingredients(bundle, ca_id="CA-1", ss_id="SS-1", survival_id="SURV-1", vaa_id="VAA-1", as_of=utc(2025, 9, 1))
        _build_minimal_thesis_ingredients(bundle, ca_id="CA-2", ss_id="SS-2", survival_id="SURV-2", vaa_id="VAA-2", as_of=utc(2025, 6, 1))
        # Constructed out of chronological order to prove for_thesis()
        # sorts by as_of_time rather than insertion order; the earlier
        # ingredient (SS-2/VAA-2, as_of 2025-06-01) is stored as the
        # LATER-inserted thesis version, referencing the root by id.
        root = make_thesis_version(bundle, "TV-EARLY", thesis_id="THESIS-A", scenario_set_id="SS-2", validated_asymmetry_assessment_id="VAA-2", as_of=utc(2025, 6, 1))
        later = make_thesis_version(
            bundle, "TV-LATE", thesis_id="THESIS-A", previous_thesis_version_id="TV-EARLY",
            scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=utc(2025, 9, 1),
        )
        ordered = bundle["thesis_versions"].for_thesis("THESIS-A")
        self.assertEqual([t.thesis_version_id for t in ordered], ["TV-EARLY", "TV-LATE"])

    def test_for_thesis_excludes_versions_of_a_different_thesis_id(self) -> None:
        bundle = new_thesis_bundle()
        _build_minimal_thesis_ingredients(bundle, ca_id="CA-1", ss_id="SS-1", survival_id="SURV-1", vaa_id="VAA-1")
        _build_minimal_thesis_ingredients(bundle, ca_id="CA-2", ss_id="SS-2", survival_id="SURV-2", vaa_id="VAA-2")
        make_thesis_version(bundle, "TV-1", thesis_id="THESIS-A", scenario_set_id="SS-1", validated_asymmetry_assessment_id="VAA-1", as_of=utc(2025, 6, 1))
        make_thesis_version(bundle, "TV-2", thesis_id="THESIS-B", scenario_set_id="SS-2", validated_asymmetry_assessment_id="VAA-2", as_of=utc(2025, 6, 1))
        self.assertEqual([t.thesis_version_id for t in bundle["thesis_versions"].for_thesis("THESIS-A")], ["TV-1"])

    def test_for_thesis_with_no_matches_returns_empty(self) -> None:
        bundle = new_thesis_bundle()
        self.assertEqual(bundle["thesis_versions"].for_thesis("DOES-NOT-EXIST"), ())


class ThesisVersionChainTamperingTests(unittest.TestCase):
    def _real_root(self, bundle, ingredients) -> None:
        make_thesis_version(
            bundle, "TV-1", thesis_id="THESIS-A", scenario_set_id="SS-1",
            validated_asymmetry_assessment_id="VAA-1", as_of=ingredients["as_of"],
        )

    def test_repository_rejects_previous_thesis_version_id_tampered_to_a_nonexistent_id(self) -> None:
        bundle = new_thesis_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle, ca_id="CA-1", ss_id="SS-1", survival_id="SURV-1", vaa_id="VAA-1", as_of=utc(2025, 6, 1))
        self._real_root(bundle, ingredients)
        _build_minimal_thesis_ingredients(bundle, ca_id="CA-2", ss_id="SS-2", survival_id="SURV-2", vaa_id="VAA-2", as_of=utc(2025, 9, 1))
        thesis = ThesisVersion(
            thesis_version_id="TV-2", thesis_id="THESIS-A", previous_thesis_version_id="TV-1",
            run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1",
            change_candidate_id=None, scenario_set_id="SS-2", research_synthesis_id=None,
            validated_asymmetry_assessment_id="VAA-2",
            primary_thesis_horizon=None, expected_catalyst_window=None,
            expected_fundamental_realization_period=None, thesis_horizon_rationale=None,
            invalidation_conditions=("Real condition.",),
            as_of_time=utc(2025, 9, 1), detected_at=utc(2025, 9, 1), ingested_at=utc(2025, 9, 1), recorded_at=utc(2025, 9, 1),
        )
        object.__setattr__(thesis, "previous_thesis_version_id", "DOES-NOT-EXIST")
        with self.assertRaises(ValueError):
            bundle["thesis_versions"].add(thesis)

    def test_repository_rejects_thesis_id_tampered_to_mismatch_its_previous_version(self) -> None:
        bundle = new_thesis_bundle()
        ingredients = _build_minimal_thesis_ingredients(bundle, ca_id="CA-1", ss_id="SS-1", survival_id="SURV-1", vaa_id="VAA-1", as_of=utc(2025, 6, 1))
        self._real_root(bundle, ingredients)
        _build_minimal_thesis_ingredients(bundle, ca_id="CA-2", ss_id="SS-2", survival_id="SURV-2", vaa_id="VAA-2", as_of=utc(2025, 9, 1))
        thesis = ThesisVersion(
            thesis_version_id="TV-2", thesis_id="THESIS-A", previous_thesis_version_id="TV-1",
            run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1",
            change_candidate_id=None, scenario_set_id="SS-2", research_synthesis_id=None,
            validated_asymmetry_assessment_id="VAA-2",
            primary_thesis_horizon=None, expected_catalyst_window=None,
            expected_fundamental_realization_period=None, thesis_horizon_rationale=None,
            invalidation_conditions=("Real condition.",),
            as_of_time=utc(2025, 9, 1), detected_at=utc(2025, 9, 1), ingested_at=utc(2025, 9, 1), recorded_at=utc(2025, 9, 1),
        )
        object.__setattr__(thesis, "thesis_id", "THESIS-B")
        with self.assertRaises(ValueError):
            bundle["thesis_versions"].add(thesis)


if __name__ == "__main__":
    unittest.main()
