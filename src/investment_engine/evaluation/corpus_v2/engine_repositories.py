"""A fresh, empty, fully-wired set of engine repositories for one Corpus V2
case run (Corpus V2 -003 RFC: "a fresh bundle holding only the chosen target
body and its baseline bodies").

The graph mirrors the production repository dependencies exactly; Corpus
V2 is thesis-free, so every thesis-, research- and decision-side repository
stays empty -- they exist only because the daily engine's own repository
contract requires them."""

from __future__ import annotations

from investment_engine.change_discovery import InMemoryChangeCandidateRepository, InMemoryRejectionMemoryRepository
from investment_engine.decision.decision_thesis_context import InMemoryDecisionThesisContextRepository
from investment_engine.decision.human_decision import InMemoryHumanDecisionRepository
from investment_engine.expectations.expectations_gap import InMemoryExpectationsGapRepository
from investment_engine.forecasts.calendar import InMemoryExpectationCalendarRepository
from investment_engine.forecasts.expected_event_resolution import InMemoryExpectedEventResolutionRepository
from investment_engine.forecasts.ledger import InMemoryForecastRepository
from investment_engine.forecasts.validated_asymmetry import InMemoryValidatedAsymmetryAssessmentRepository
from investment_engine.inside_outside_view.comparison import InMemoryInsideOutsideComparisonRepository
from investment_engine.orchestration import DailyEngineRepositories
from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository
from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
from investment_engine.point_in_time.metrics import InMemoryMetricDefinitionRepository, InMemoryMetricObservationRepository
from investment_engine.reference_class.selection import InMemoryReferenceClassSelectionResultRepository
from investment_engine.reference_class.specification import InMemoryReferenceClassSpecificationRepository
from investment_engine.repricing.event_repricing import InMemoryEventRepricingRepository
from investment_engine.research.adversarial import InMemoryAdversarialAssessmentRepository, InMemoryAdversarialChallengeRepository
from investment_engine.research.alternative_hypothesis import InMemoryAlternativeHypothesisRepository
from investment_engine.research.causal import InMemoryCausalAnalysisRepository
from investment_engine.research.claims import InMemoryResearchClaimRepository
from investment_engine.research.document_derived_facts import InMemoryDocumentDerivedMetricFactRepository
from investment_engine.research.expectations import InMemoryExpectationsInterpretationRepository
from investment_engine.research.expectations_map import InMemoryExpectationsMapRepository
from investment_engine.research.survival import InMemorySurvivalAssessmentRepository
from investment_engine.research.synthesis import InMemoryResearchSynthesisRepository
from investment_engine.research.validation import (
    InMemoryExternalValidationAssessmentRepository,
    InMemoryValidatorRelationshipRepository,
)
from investment_engine.thesis.thesis_version import InMemoryThesisVersionRepository
from investment_engine.thesis.variant_perception import InMemoryThesisVariantPerceptionAssessmentRepository
from investment_engine.thesis_watch.evaluation import InMemoryThesisWatchEvaluationRepository
from investment_engine.underwriting.completeness import InMemoryScenarioCompletenessAssessmentRepository
from investment_engine.underwriting.payoff import InMemoryPayoffAssessmentRepository
from investment_engine.underwriting.scenarios import InMemoryScenarioSetRepository

__all__ = ["fresh_engine_repositories"]


def fresh_engine_repositories() -> DailyEngineRepositories:
    documents = InMemorySourceDocumentRepository()
    chunks = InMemorySourceChunkRepository(document_repository=documents)
    claims = InMemoryResearchClaimRepository(document_repository=documents, chunk_repository=chunks)
    change_candidates = InMemoryChangeCandidateRepository()
    observations = InMemoryMetricObservationRepository(document_repository=documents, chunk_repository=chunks)
    causal_analyses = InMemoryCausalAnalysisRepository(
        claims=claims, event_repricings=InMemoryEventRepricingRepository(), change_candidates=change_candidates,
    )
    relationships = InMemoryValidatorRelationshipRepository(claims=claims)
    survival = InMemorySurvivalAssessmentRepository(
        claims=claims, validator_relationships=relationships, metric_observations=observations,
    )
    validation_assessments = InMemoryExternalValidationAssessmentRepository(relationships=relationships)
    gaps = InMemoryExpectationsGapRepository()
    interpretations = InMemoryExpectationsInterpretationRepository(
        expectations_gaps=gaps, claims=claims, causal_analyses=causal_analyses,
    )
    challenges = InMemoryAdversarialChallengeRepository(
        claims=claims, causal_analyses=causal_analyses, expectations_interpretations=interpretations,
        validator_relationships=relationships, survival_assessments=survival,
    )
    adversarial = InMemoryAdversarialAssessmentRepository(challenges=challenges, causal_analyses=causal_analyses)
    syntheses = InMemoryResearchSynthesisRepository(
        claims=claims, causal_analyses=causal_analyses, expectations_interpretations=interpretations,
        external_validation_assessments=validation_assessments, survival_assessments=survival,
        adversarial_assessments=adversarial, adversarial_challenges=challenges,
    )
    specifications = InMemoryReferenceClassSpecificationRepository()
    selection_results = InMemoryReferenceClassSelectionResultRepository(specifications=specifications)
    comparisons = InMemoryInsideOutsideComparisonRepository(
        syntheses=syntheses, specifications=specifications, results=selection_results,
    )
    scenario_sets = InMemoryScenarioSetRepository(
        causal_analyses=causal_analyses, reference_class_selection_results=selection_results,
        inside_outside_comparisons=comparisons, expectations_interpretations=interpretations,
    )
    completeness = InMemoryScenarioCompletenessAssessmentRepository(
        scenario_sets=scenario_sets, reference_class_selection_results=selection_results,
    )
    payoffs = InMemoryPayoffAssessmentRepository(scenario_sets=scenario_sets, completeness_assessments=completeness)
    forecasts = InMemoryForecastRepository(scenario_sets=scenario_sets)
    calendar = InMemoryExpectationCalendarRepository(scenario_sets=scenario_sets)
    validated_asymmetry = InMemoryValidatedAsymmetryAssessmentRepository(
        survival_assessments=survival, payoff_assessments=payoffs, scenario_sets=scenario_sets,
        completeness_assessments=completeness, external_validation_assessments=validation_assessments,
        validator_relationships=relationships, expectations_interpretations=interpretations, forecasts=forecasts,
        calendar=calendar,
    )
    thesis_versions = InMemoryThesisVersionRepository(
        change_candidates=change_candidates, scenario_sets=scenario_sets, research_syntheses=syntheses,
        validated_asymmetry_assessments=validated_asymmetry, payoff_assessments=payoffs,
    )
    human_decisions = InMemoryHumanDecisionRepository(thesis_versions=thesis_versions)
    hypotheses = InMemoryAlternativeHypothesisRepository(
        claims=claims, expectations_interpretations=interpretations, adversarial_challenges=challenges,
    )
    expectations_maps = InMemoryExpectationsMapRepository(
        expectations_interpretations=interpretations, expectations_gaps=gaps, research_syntheses=syntheses,
        alternative_hypotheses=hypotheses,
    )
    variant_perception = InMemoryThesisVariantPerceptionAssessmentRepository(
        thesis_versions=thesis_versions, alternative_hypotheses=hypotheses, expectations_maps=expectations_maps,
    )
    return DailyEngineRepositories(
        observations=observations, definitions=InMemoryMetricDefinitionRepository(), documents=documents,
        data_health=InMemoryDataHealthRunRepository(), change_candidates=change_candidates,
        rejections=InMemoryRejectionMemoryRepository(), claims=claims, expected_events=calendar,
        resolutions=InMemoryExpectedEventResolutionRepository(
            expected_events=calendar, claims=claims, change_candidates=change_candidates,
        ),
        thesis_versions=thesis_versions,
        thesis_watch_evaluations=InMemoryThesisWatchEvaluationRepository(
            thesis_versions=thesis_versions, change_candidates=change_candidates, expected_events=calendar,
        ),
        scenario_sets=scenario_sets, causal_analyses=causal_analyses, human_decisions=human_decisions,
        document_derived_facts=InMemoryDocumentDerivedMetricFactRepository(),
        decision_thesis_contexts=InMemoryDecisionThesisContextRepository(
            human_decisions=human_decisions, variant_perception_assessments=variant_perception,
            expectations_maps=expectations_maps,
        ),
        variant_perception_assessments=variant_perception,
    )
