"""`research_queue()` -- a narrow, purely-derived §31 producer scoped to
three already-approved structural facts. Critical distinction under test
throughout: a question closes only when the structural fact that
generated it no longer holds as of the query's own `as_of` -- never by
mutating any source artifact."""

from __future__ import annotations

import dataclasses
import unittest

from investment_engine.forecasts import EventResolutionStatus
from investment_engine.point_in_time.temporal import AsOfMode
from investment_engine.thesis.variant_perception import ThesisAlternativeRelationship, ThesisAlternativeRelationshipType
from investment_engine.thesis_watch import ResearchQuestion, ResearchQuestionSourceType, research_queue
from tests.thesis_watch.attention_queue_fixtures import (
    add_fact_claim,
    build_grounded_thesis_version,
    build_next_thesis_version,
    build_ungrounded_thesis_version,
    make_assessment,
    make_change_candidate,
    make_expectations_map,
    make_human_decision,
    make_hypothesis,
    new_attention_queue_bundle,
    record_resolution,
    utc,
)

_REL = ThesisAlternativeRelationshipType


def _queue(bundle, *, as_of, company_id=None, mode=AsOfMode.RESEARCH):
    return research_queue(
        as_of=as_of, company_id=company_id, mode=mode,
        thesis_versions=bundle["thesis_versions"], thesis_watch_evaluations=bundle["thesis_watch_evaluations"],
        human_decisions=bundle["human_decisions"], decision_thesis_contexts=bundle["decision_thesis_contexts"],
        resolutions=bundle["resolutions"], original_expected_event_ids=bundle["original_event_ids"],
        variant_perception_assessments=bundle["variant_perception_assessments"],
    )


class Case1UnaddressedAlternativeTests(unittest.TestCase):
    def test_unaddressed_hypothesis_produces_a_question(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis = build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="c", as_of=utc(2025, 1, 1))
        make_expectations_map(bundle, "EM-1", alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 2))
        make_assessment(bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="EM-1", unaddressed_alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 15))

        questions = _queue(bundle, as_of=utc(2025, 2, 1))
        self.assertEqual(len(questions), 1)
        q = questions[0]
        self.assertEqual(q.source_type, ResearchQuestionSourceType.UNADDRESSED_ALTERNATIVE_HYPOTHESIS)
        self.assertEqual(q.related_alternative_hypothesis_id, "HYP-A")
        self.assertEqual(q.affected_thesis_version_id, "TV-1")
        self.assertEqual(q.source_artifact_ids, ("VPA-1",))
        self.assertTrue(q.is_open)


class Case2RequiredAssumptionClosureTests(unittest.TestCase):
    """A later assessment classifying the previously-unaddressed
    hypothesis closes the question -- the closest structurally-supported
    analog to "later relevant evidence resolves it" (per this module's
    own documented decision not to generate per-assumption/per-falsifier
    questions, since no per-item evidence linkage exists on
    AlternativeHypothesis)."""

    def test_later_classification_closes_the_question(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis = build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="c", as_of=utc(2025, 1, 1))
        make_expectations_map(bundle, "EM-1", alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 2))
        make_assessment(bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="EM-1", unaddressed_alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 15))

        questions_before = _queue(bundle, as_of=utc(2025, 2, 1))
        self.assertEqual(len(questions_before), 1)

        rel = ThesisAlternativeRelationship(alternative_hypothesis_id="HYP-A", relationship=_REL.ALIGNED, rationale="Now classified.")
        make_assessment(bundle, "VPA-2", thesis_version_id="TV-1", expectations_map_id="EM-1", alternative_relationships=(rel,), as_of=utc(2025, 3, 1))

        questions_after = _queue(bundle, as_of=utc(2025, 3, 2))
        self.assertEqual(questions_after, ())

        # Historical replay before the closing assessment still shows it open.
        questions_replay = _queue(bundle, as_of=utc(2025, 2, 1))
        self.assertEqual(len(questions_replay), 1)


class Case3AmbiguousExpectedEventTests(unittest.TestCase):
    """Two closure mechanisms are exercised: (1) a later
    `ExpectedEventResolution` whose own `supersedes_resolution_ids`
    explicitly cites both competing heads at once (multi-parent
    convergence, added by the "fix the resolution-lineage limitation"
    task -- `effective_resolution()` then reports `RESOLVED`, and this
    module's `AMBIGUOUS_EXPECTED_EVENT_RESOLUTION` source stops matching
    with zero source-specific closure logic, since it only composes
    `attention_queue()`'s own fresh re-derivation); and (2) the affected
    `ThesisVersion` itself being superseded by a newer one, exactly
    `attention_queue()`'s own `ADDRESSED` classification -- unchanged
    from before, still the right closure path when no convergence
    evidence exists yet."""

    def test_ambiguous_event_produces_a_question(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis = build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        import tests.thesis_watch.attention_queue_fixtures as fx
        event = fx.make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirms.", publicly_available_at=utc(2025, 6, 5))
        record_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Denies.", publicly_available_at=utc(2025, 6, 7))
        record_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-2",), as_of=utc(2025, 6, 7))

        questions_ambiguous = _queue(bundle, as_of=utc(2025, 6, 8))
        self.assertEqual(len(questions_ambiguous), 1)
        q = questions_ambiguous[0]
        self.assertEqual(q.source_type, ResearchQuestionSourceType.AMBIGUOUS_EXPECTED_EVENT_RESOLUTION)
        self.assertEqual(q.related_expected_event_id, "EVT-1")
        self.assertIn("contradiction", q.question)

    def test_ambiguous_question_closes_once_the_thesis_itself_is_superseded(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis_v1 = build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        import tests.thesis_watch.attention_queue_fixtures as fx
        fx.make_expected_event(bundle, "EVT-1", scenario_set_id=thesis_v1.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirms.", publicly_available_at=utc(2025, 6, 5))
        record_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Denies.", publicly_available_at=utc(2025, 6, 7))
        record_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-2",), as_of=utc(2025, 6, 7))

        self.assertEqual(len(_queue(bundle, as_of=utc(2025, 6, 8))), 1)

        build_next_thesis_version(bundle, "TV-2", previous_thesis=thesis_v1, as_of=utc(2025, 7, 1))

        questions_after = _queue(bundle, as_of=utc(2025, 7, 2))
        self.assertEqual(questions_after, ())

    def test_ambiguous_question_closes_once_a_convergence_resolution_is_recorded(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis = build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        import tests.thesis_watch.attention_queue_fixtures as fx
        fx.make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirms.", publicly_available_at=utc(2025, 6, 5))
        record_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Denies.", publicly_available_at=utc(2025, 6, 7))
        record_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-2",), as_of=utc(2025, 6, 7))

        self.assertEqual(len(_queue(bundle, as_of=utc(2025, 6, 8))), 1)

        # A later resolution, citing evidence that resolves the contradiction, converges both
        # competing heads (RES-1, RES-2) into one authoritative state -- no ThesisVersion supersession needed.
        claim3 = add_fact_claim(bundle, "CLAIM-3", "DOC-3", "Independent audit confirms the milestone occurred; the earlier denial was based on stale data.", publicly_available_at=utc(2025, 8, 1))
        record_resolution(
            bundle, "RES-3", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED,
            evidence_claim_ids=("CLAIM-3",), supersedes_resolution_ids=("RES-1", "RES-2"), as_of=utc(2025, 8, 2),
        )

        questions_after = _queue(bundle, as_of=utc(2025, 8, 3))
        self.assertEqual(questions_after, ())

        # Historical replay before the convergence still shows the ambiguity as open.
        questions_replay = _queue(bundle, as_of=utc(2025, 6, 8))
        self.assertEqual(len(questions_replay), 1)

    def test_partial_convergence_leaves_the_question_open(self) -> None:
        """Three competing heads; a new resolution converges only two of
        them -- the event must remain AMBIGUOUS (between the new
        resolution and the uncited survivor), so the question must
        remain open."""
        bundle = new_attention_queue_bundle()
        thesis = build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        import tests.thesis_watch.attention_queue_fixtures as fx
        fx.make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirms.", publicly_available_at=utc(2025, 6, 5))
        record_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Denies.", publicly_available_at=utc(2025, 6, 7))
        record_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-2",), as_of=utc(2025, 6, 7))
        claim3 = add_fact_claim(bundle, "CLAIM-3", "DOC-3", "Delays.", publicly_available_at=utc(2025, 6, 7))
        record_resolution(bundle, "RES-5", expected_event_id="EVT-1", result=EventResolutionStatus.DELAYED, evidence_claim_ids=("CLAIM-3",), as_of=utc(2025, 6, 7))

        claim4 = add_fact_claim(bundle, "CLAIM-4", "DOC-4", "Resolves RES-1 vs RES-2 only.", publicly_available_at=utc(2025, 8, 1))
        record_resolution(
            bundle, "RES-6", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED,
            evidence_claim_ids=("CLAIM-4",), supersedes_resolution_ids=("RES-1", "RES-2"), as_of=utc(2025, 8, 2),
        )

        questions_after = _queue(bundle, as_of=utc(2025, 8, 3))
        self.assertEqual(len(questions_after), 1)
        self.assertEqual(questions_after[0].source_type, ResearchQuestionSourceType.AMBIGUOUS_EXPECTED_EVENT_RESOLUTION)


class Case4UnknownRelevanceTests(unittest.TestCase):
    def test_unknown_relevance_produces_a_question(self) -> None:
        from investment_engine.point_in_time.temporal import AsOfMode
        bundle = new_attention_queue_bundle()
        thesis = build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        candidate = make_change_candidate(bundle, "CAND-1", metric_id="ORDERS", evaluation_as_of=utc(2025, 2, 1))
        bundle["promotion_integration"].evaluate_promoted_candidate(
            candidate, change_candidates=bundle["change_candidates"], as_of=utc(2025, 2, 2), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 2, 2),
        )
        questions = _queue(bundle, as_of=utc(2025, 2, 3))
        self.assertEqual(len(questions), 1)
        self.assertEqual(questions[0].source_type, ResearchQuestionSourceType.UNKNOWN_THESIS_WATCH_RELEVANCE)
        self.assertIn("determines whether", questions[0].question)


class Case5AlreadyAnsweredTests(unittest.TestCase):
    def test_no_duplicate_or_open_question_remains_once_closed(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis = build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="c", as_of=utc(2025, 1, 1))
        make_expectations_map(bundle, "EM-1", alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 2))
        rel = ThesisAlternativeRelationship(alternative_hypothesis_id="HYP-A", relationship=_REL.CONFLICTS, rationale="Already classified from the start.")
        make_assessment(bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="EM-1", alternative_relationships=(rel,), as_of=utc(2025, 1, 15))

        questions = _queue(bundle, as_of=utc(2025, 2, 1))
        self.assertEqual(questions, ())


class Case6NoThesisTriggerTests(unittest.TestCase):
    """A legitimate open research question (unaddressed hypothesis) can
    appear without any Thesis Watch trigger existing at all."""

    def test_open_question_appears_with_zero_thesis_watch_evaluations(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis = build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="c", as_of=utc(2025, 1, 1))
        make_expectations_map(bundle, "EM-1", alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 2))
        make_assessment(bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="EM-1", unaddressed_alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 15))

        questions = _queue(bundle, as_of=utc(2025, 2, 1))
        self.assertEqual(len(questions), 1)
        # Confirmed no ThesisWatchEvaluation exists anywhere in the bundle.
        self.assertEqual(bundle["thesis_watch_evaluations"].for_thesis_version("TV-1"), ())


class Case7DecisionLinkageTests(unittest.TestCase):
    def test_decision_relationship_surfaces_without_implying_buy_sell(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis = build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 1, 20))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="c", as_of=utc(2025, 1, 1))
        make_expectations_map(bundle, "EM-1", alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 2))
        make_assessment(bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="EM-1", unaddressed_alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 15))

        questions = _queue(bundle, as_of=utc(2025, 2, 1))
        self.assertEqual(len(questions), 1)
        self.assertEqual(questions[0].linked_decision_ids, ("D-1",))
        self.assertTrue(questions[0].decision_linked)

        field_names = {f.name for f in dataclasses.fields(ResearchQuestion)}
        for forbidden in ("buy", "sell", "size", "quantity", "action", "score", "rank"):
            self.assertFalse(any(forbidden in name for name in field_names), field_names)


class Case8HistoricalReplayTests(unittest.TestCase):
    def test_t1_open_t2_closed_replay_t1_still_open(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis = build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="c", as_of=utc(2025, 1, 1))
        make_expectations_map(bundle, "EM-1", alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 2))
        make_assessment(bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="EM-1", unaddressed_alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 15))

        t1 = _queue(bundle, as_of=utc(2025, 2, 1))
        self.assertEqual(len(t1), 1)

        rel = ThesisAlternativeRelationship(alternative_hypothesis_id="HYP-A", relationship=_REL.ALIGNED, rationale="Classified.")
        make_assessment(bundle, "VPA-2", thesis_version_id="TV-1", expectations_map_id="EM-1", alternative_relationships=(rel,), as_of=utc(2025, 3, 1))
        t2 = _queue(bundle, as_of=utc(2025, 3, 2))
        self.assertEqual(t2, ())

        replay_t1 = _queue(bundle, as_of=utc(2025, 2, 1))
        self.assertEqual(len(replay_t1), 1)


class DeduplicationTests(unittest.TestCase):
    def test_same_hypothesis_across_multiple_assessments_produces_one_question(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis = build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="c", as_of=utc(2025, 1, 1))
        make_expectations_map(bundle, "EM-1", alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 2))
        make_assessment(bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="EM-1", unaddressed_alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 15))
        make_assessment(bundle, "VPA-2", thesis_version_id="TV-1", expectations_map_id="EM-1", unaddressed_alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 20))

        questions = _queue(bundle, as_of=utc(2025, 2, 1))
        self.assertEqual(len(questions), 1)
        self.assertEqual(questions[0].source_artifact_ids, ("VPA-2",))  # points to the MOST RECENT mentioning assessment

    def test_genuinely_different_hypotheses_are_not_merged(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis = build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="c", as_of=utc(2025, 1, 1))
        make_hypothesis(bundle, "HYP-B", statement="B", mechanism="m2", challenged_consensus_assumption="c2", as_of=utc(2025, 1, 1))
        make_expectations_map(bundle, "EM-1", alternative_hypothesis_ids=("HYP-A", "HYP-B"), as_of=utc(2025, 1, 2))
        make_assessment(bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="EM-1", unaddressed_alternative_hypothesis_ids=("HYP-A", "HYP-B"), as_of=utc(2025, 1, 15))

        questions = _queue(bundle, as_of=utc(2025, 2, 1))
        self.assertEqual(len(questions), 2)
        self.assertEqual({q.related_alternative_hypothesis_id for q in questions}, {"HYP-A", "HYP-B"})


class NoSourceMutationTests(unittest.TestCase):
    def test_assessment_and_thesis_unchanged_after_query(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis = build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="c", as_of=utc(2025, 1, 1))
        make_expectations_map(bundle, "EM-1", alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 2))
        assessment = make_assessment(bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="EM-1", unaddressed_alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 15))
        before_assessment = dataclasses.replace(assessment)
        before_thesis = dataclasses.replace(thesis)

        _queue(bundle, as_of=utc(2025, 2, 1))

        self.assertEqual(bundle["variant_perception_assessments"].get("VPA-1"), before_assessment)
        self.assertEqual(bundle["thesis_versions"].get("TV-1"), before_thesis)

    def test_no_repository_defined_in_this_module(self) -> None:
        import importlib
        module = importlib.import_module("investment_engine.thesis_watch.research_queue")
        with open(module.__file__) as f:
            source = f.read()
        self.assertNotIn("def add(", source)
        locally_defined = [
            name for name, value in vars(module).items()
            if isinstance(value, type) and getattr(value, "__module__", None) == module.__name__
        ]
        for name in locally_defined:
            self.assertNotIn("Repository", name)


class NoScoreOrRecommendationTests(unittest.TestCase):
    def test_source_type_vocabulary_is_closed_and_small(self) -> None:
        self.assertEqual(len(ResearchQuestionSourceType), 3)


class DailyAttentionBriefCompositionTests(unittest.TestCase):
    def test_research_queue_is_wired_into_the_brief_and_kept_separate_from_attention_severity(self) -> None:
        from investment_engine.thesis_watch import build_daily_attention_brief

        bundle = new_attention_queue_bundle()
        thesis = build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="c", as_of=utc(2025, 1, 1))
        make_expectations_map(bundle, "EM-1", alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 2))
        make_assessment(bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="EM-1", unaddressed_alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 15))

        brief = build_daily_attention_brief(
            as_of=utc(2025, 2, 1), thesis_versions=bundle["thesis_versions"], thesis_watch_evaluations=bundle["thesis_watch_evaluations"],
            human_decisions=bundle["human_decisions"], decision_thesis_contexts=bundle["decision_thesis_contexts"],
            resolutions=bundle["resolutions"], original_expected_event_ids=bundle["original_event_ids"],
            variant_perception_assessments=bundle["variant_perception_assessments"],
        )
        self.assertEqual(len(brief.derived_research_questions), 1)
        self.assertEqual(brief.unresolved_trigger_items, ())
        self.assertEqual(brief.unknown_relevance_items, ())
        self.assertEqual(brief.ambiguous_evidence_items, ())
        self.assertEqual(brief.superseded_items, ())


class PointInTimeModeTests(unittest.TestCase):
    """Correctness fix for Source 3's own independent company/version
    pre-filter (Sources 1/2 delegate to attention_queue() and inherit its
    already-fixed, already-tested behavior for free). Mirrors
    tests.thesis_watch.test_attention_queue.PointInTimeModeTests exactly:
    a successor version publicly knowable well before this engine
    actually recorded it must close Source 3's question under RESEARCH
    but not yet under OPERATIONAL_REPLAY."""

    def test_research_mode_uses_as_of_time_operational_replay_uses_recorded_at(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis1 = build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="c", as_of=utc(2025, 1, 1))
        make_expectations_map(bundle, "EM-1", alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 2))
        make_assessment(bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="EM-1", unaddressed_alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 15))

        tv2 = build_next_thesis_version(bundle, "TV-2", previous_thesis=thesis1, as_of=utc(2025, 3, 1))
        bundle["thesis_versions"]._by_id["TV-2"] = dataclasses.replace(
            tv2, as_of_time=utc(2025, 3, 1), recorded_at=utc(2025, 6, 1),
        )

        query_time = utc(2025, 4, 1)  # after TV-2's as_of_time, before its recorded_at

        questions_research = _queue(bundle, as_of=query_time, mode=AsOfMode.RESEARCH)
        self.assertEqual(questions_research, ())  # TV-1 no longer a current head under RESEARCH

        questions_replay = _queue(bundle, as_of=query_time, mode=AsOfMode.OPERATIONAL_REPLAY)
        self.assertEqual(len(questions_replay), 1)
        self.assertEqual(questions_replay[0].source_type, ResearchQuestionSourceType.UNADDRESSED_ALTERNATIVE_HYPOTHESIS)


if __name__ == "__main__":
    unittest.main()
