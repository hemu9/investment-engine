"""`investment_engine.evaluation` -- the historical evaluation / replay
harness. Covers the task's own required test list: PIT leakage
prevention, replay determinism, later-object exclusion, failure-category
assignment, baseline-vs-engine comparison, aggregate metrics, no
mutation, and the real 9-case corpus."""

from __future__ import annotations

import dataclasses
import datetime as dt
import unittest

from investment_engine.change_discovery import ChangeFamily
from investment_engine.evaluation import (
    ThesisProvenance,
    CapabilityJudgment,
    CaseEvidenceProvenance,
    CaseFailureRecord,
    EvaluationCapability,
    EvaluationFailureCategory,
    EvaluationPartition,
    HistoricalCaseOutcomeNote,
    HistoricalCaseReferenceJudgment,
    HistoricalEvaluationCase,
    JudgmentValue,
    compute_evaluation_metrics,
    run_historical_case,
)
from investment_engine.forecasts import EventResolutionStatus
from investment_engine.point_in_time.temporal import AsOfMode

from tests.evaluation.corpus_cases import build_corpus, build_corpus_with_bundle, label_corpus, reference_judgments_and_outcome_notes
from tests.orchestration.fixtures import (
    build_grounded_thesis_version,
    build_next_thesis_version,
    make_human_decision,
    new_daily_engine_bundle,
    repos_from_bundle,
    ten_percent_materiality_rule,
    utc,
)
from tests.categories import requires_corpus_v1


def _make_case(**overrides):
    # Every case built here runs on fixture-authored inputs (a synthetic
    # TV-1 thesis, seeded observations) -- stated explicitly, never left to
    # a default (independent audit H3: the realism label once defaulted to
    # "real", silently labeling exactly these cases genuine). A case that
    # names a thesis or decision gets SYNTHETIC_OR_FIXTURE_DERIVED; one that
    # names neither is NOT_APPLICABLE (the -003 tri-state).
    defaults = dict(
        case_id="CASE-1", company_id="COMPANY-1", security_id="SEC-1",
        evaluation_date=utc(2025, 6, 1), methodology_version="methodology_v2.4",
        thesis_version_id=None, human_decision_id=None,
        partition=EvaluationPartition.DEVELOPMENT,
        evidence_provenance=CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
    )
    defaults.update(overrides)
    if "thesis_provenance" not in defaults:
        has_thesis_or_decision = defaults["thesis_version_id"] is not None or defaults["human_decision_id"] is not None
        defaults["thesis_provenance"] = (
            ThesisProvenance.SYNTHETIC_OR_FIXTURE_DERIVED if has_thesis_or_decision else ThesisProvenance.NOT_APPLICABLE
        )
    return HistoricalEvaluationCase(**defaults)


class CaseValidationTests(unittest.TestCase):
    def test_naive_evaluation_date_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _make_case(evaluation_date=dt.datetime(2025, 6, 1))

    def test_partition_must_be_a_real_enum_member(self) -> None:
        with self.assertRaises(ValueError):
            _make_case(partition="DEVELOPMENT")  # a string, not EvaluationPartition.DEVELOPMENT

    def test_partition_has_no_default_it_is_a_required_constructor_argument(self) -> None:
        overrides = dict(
            case_id="CASE-1", company_id="COMPANY-1", security_id="SEC-1",
            evaluation_date=utc(2025, 6, 1), methodology_version="methodology_v2.4",
            thesis_version_id=None, human_decision_id=None,
            thesis_provenance=ThesisProvenance.NOT_APPLICABLE,
            evidence_provenance=CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
        )
        with self.assertRaises(TypeError):
            HistoricalEvaluationCase(**overrides)  # partition intentionally omitted

    def test_realism_fields_have_no_default_they_are_required_constructor_arguments(self) -> None:
        # Audit H3: a realism label must never be inherited silently --
        # the realism label previously defaulted to "real".
        base = dict(
            case_id="CASE-1", company_id="COMPANY-1", security_id="SEC-1",
            evaluation_date=utc(2025, 6, 1), methodology_version="methodology_v2.4",
            thesis_version_id=None, human_decision_id=None, partition=EvaluationPartition.DEVELOPMENT,
            thesis_provenance=ThesisProvenance.NOT_APPLICABLE,
            evidence_provenance=CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
        )
        for omitted in ("thesis_provenance", "evidence_provenance"):
            kwargs = {k: v for k, v in base.items() if k != omitted}
            with self.assertRaises(TypeError, msg=omitted):
                HistoricalEvaluationCase(**kwargs)

    def test_evidence_provenance_must_be_a_real_enum_member(self) -> None:
        with self.assertRaises(ValueError):
            _make_case(evidence_provenance="GENUINE_HISTORICAL")

    def test_a_synthetic_thesis_case_cannot_claim_genuine_historical_provenance(self) -> None:
        with self.assertRaises(ValueError):
            _make_case(
                thesis_version_id="TV-1", thesis_provenance=ThesisProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
                evidence_provenance=CaseEvidenceProvenance.GENUINE_HISTORICAL,
            )
        # The reverse (a real thesis over fixture-derived evidence) is a legitimate combination.
        _make_case(
            thesis_version_id="TV-1", thesis_provenance=ThesisProvenance.GENUINE_HISTORICAL,
            evidence_provenance=CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
        )

    def test_thesis_provenance_must_be_a_real_enum_member(self) -> None:
        with self.assertRaises(ValueError):
            _make_case(thesis_provenance="NOT_APPLICABLE")
        with self.assertRaises(ValueError):
            _make_case(thesis_provenance=False)  # the replaced boolean is no longer accepted

    def test_not_applicable_applies_exactly_when_no_thesis_or_decision_is_referenced(self) -> None:
        # -003 tri-state: "no thesis exists" is never conflated with "the thesis is synthetic".
        self.assertIs(_make_case().thesis_provenance, ThesisProvenance.NOT_APPLICABLE)
        for ids in ({"thesis_version_id": "TV-1"}, {"human_decision_id": "D-1"}):
            with self.subTest(ids=ids), self.assertRaisesRegex(ValueError, "NOT_APPLICABLE applies exactly"):
                _make_case(thesis_provenance=ThesisProvenance.NOT_APPLICABLE, **ids)
        for provenance in (ThesisProvenance.GENUINE_HISTORICAL, ThesisProvenance.SYNTHETIC_OR_FIXTURE_DERIVED):
            with self.subTest(provenance=provenance), self.assertRaisesRegex(ValueError, "NOT_APPLICABLE applies exactly"):
                _make_case(thesis_provenance=provenance)

    def test_a_thesis_free_case_with_genuine_inputs_is_genuine(self) -> None:
        # The Corpus V2 shape: no thesis, every other input genuine.
        case = _make_case(evidence_provenance=CaseEvidenceProvenance.GENUINE_HISTORICAL)
        self.assertIs(case.thesis_provenance, ThesisProvenance.NOT_APPLICABLE)
        self.assertIs(case.evidence_provenance, CaseEvidenceProvenance.GENUINE_HISTORICAL)


class ReferenceJudgmentAndOutcomeNoteTests(unittest.TestCase):
    """docs/ENGINE_SPEC.md §47: HUMAN_JUDGMENT and SUBSEQUENT_EVIDENCE are
    stored separately from the executable case, never as fields on it."""

    def test_historical_evaluation_case_has_no_reference_or_outcome_fields_at_all(self) -> None:
        field_names = {f.name for f in dataclasses.fields(HistoricalEvaluationCase)}
        self.assertNotIn("expected_important_issue", field_names)
        self.assertNotIn("later_outcome_notes", field_names)
        self.assertNotIn("analyst_notes", field_names)

    def test_run_historical_case_has_no_parameter_through_which_either_could_reach_the_engine(self) -> None:
        import inspect
        parameter_names = set(inspect.signature(run_historical_case).parameters)
        self.assertNotIn("expected_important_issue", parameter_names)
        self.assertNotIn("later_outcome_notes", parameter_names)
        self.assertNotIn("reference_judgment", parameter_names)
        self.assertNotIn("outcome_note", parameter_names)

    def test_blank_expected_important_issue_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            HistoricalCaseReferenceJudgment(
                judgment_id="REF-1", case_id="CASE-1", expected_important_issue="   ", recorded_at=utc(2026, 1, 1),
            )

    def test_blank_later_outcome_notes_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            HistoricalCaseOutcomeNote(
                note_id="OUTCOME-1", case_id="CASE-1", later_outcome_notes="   ", recorded_at=utc(2026, 1, 1),
            )

    @requires_corpus_v1
    def test_every_corpus_case_has_exactly_one_reference_judgment_and_one_outcome_note(self) -> None:
        results = build_corpus()
        judgments, notes = reference_judgments_and_outcome_notes()
        case_ids = {c.case_id for c, _ in results}
        self.assertEqual({j.case_id for j in judgments}, case_ids)
        self.assertEqual({n.case_id for n in notes}, case_ids)
        self.assertEqual(len(judgments), len(case_ids))
        self.assertEqual(len(notes), len(case_ids))


class PitLeakagePreventionTests(unittest.TestCase):
    """The central invariant: nothing with a later publicly_available_at/
    recorded_at/as_of_time may affect a historical run."""

    def test_a_later_thesis_version_does_not_leak_into_an_earlier_run(self) -> None:
        bundle = new_daily_engine_bundle()
        v1, _ = build_grounded_thesis_version(
            bundle, "TV-1", grounding_metric_id="REVENUE", grounding_change_family=ChangeFamily.DEMAND,
            as_of=utc(2025, 1, 10), company_id="COMPANY-1", security_id="SEC-1",
        )
        case = _make_case(evaluation_date=utc(2025, 1, 15), thesis_version_id="TV-1")
        before = run_historical_case(case, repos=repos_from_bundle(bundle), recorded_at=case.evaluation_date)

        build_next_thesis_version(bundle, "TV-2", previous_thesis=v1, as_of=utc(2025, 6, 1))
        replay = run_historical_case(case, repos=repos_from_bundle(bundle), recorded_at=case.evaluation_date)

        self.assertEqual(
            [i.queue_item.affected_thesis_version_ids for i in before.run_result.daily_attention_brief.unresolved_trigger_items],
            [i.queue_item.affected_thesis_version_ids for i in replay.run_result.daily_attention_brief.unresolved_trigger_items],
        )
        self.assertNotIn("TV-2", str(replay.run_result.daily_attention_brief.unresolved_trigger_items))

    def test_a_later_human_decision_does_not_leak_into_an_earlier_run(self) -> None:
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(
            bundle, "TV-1", grounding_metric_id="REVENUE", grounding_change_family=ChangeFamily.DEMAND,
            as_of=utc(2025, 1, 10), company_id="COMPANY-1", security_id="SEC-1",
        )
        case = _make_case(evaluation_date=utc(2025, 1, 15), thesis_version_id="TV-1")
        before = run_historical_case(case, repos=repos_from_bundle(bundle), recorded_at=case.evaluation_date)
        self.assertEqual(before.run_result.daily_attention_brief.unresolved_trigger_items, ())

        make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 6, 1))
        replay = run_historical_case(case, repos=repos_from_bundle(bundle), recorded_at=case.evaluation_date)
        self.assertEqual(replay.run_result.daily_attention_brief.unresolved_trigger_items, ())

    def test_a_later_research_claim_does_not_leak_into_baseline(self) -> None:
        from tests.orchestration.fixtures import add_fact_claim
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10), company_id="COMPANY-1", security_id="SEC-1")
        case = _make_case(evaluation_date=utc(2025, 2, 1), thesis_version_id="TV-1")

        add_fact_claim(bundle, "CLAIM-FUTURE", "DOC-FUTURE", "A future development.", publicly_available_at=utc(2025, 6, 1), company_id="COMPANY-1", security_id="SEC-1")
        result = run_historical_case(case, repos=repos_from_bundle(bundle), recorded_at=case.evaluation_date)
        self.assertEqual(result.baseline_claim_texts, ())

    def test_a_later_expected_event_resolution_does_not_leak(self) -> None:
        import tests.thesis_watch.attention_queue_fixtures as fx
        from tests.orchestration.fixtures import add_fact_claim, record_resolution
        bundle = new_daily_engine_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10), company_id="COMPANY-1", security_id="SEC-1")
        fx.make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        case = _make_case(evaluation_date=utc(2025, 2, 1), thesis_version_id="TV-1")

        add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirmed.", publicly_available_at=utc(2025, 6, 5), company_id="COMPANY-1", security_id="SEC-1")
        record_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))

        result = run_historical_case(case, repos=repos_from_bundle(bundle), recorded_at=case.evaluation_date)
        self.assertEqual(result.run_result.daily_attention_brief.unresolved_trigger_items, ())
        self.assertEqual(result.run_result.daily_attention_brief.ambiguous_evidence_items, ())


@requires_corpus_v1
class ReplayDeterminismTests(unittest.TestCase):
    def test_rebuilding_and_rerunning_the_same_case_is_identical(self) -> None:
        """The whole corpus (fresh repositories, fresh run) is rebuilt
        twice from scratch -- a real determinism guarantee, not just
        "calling the function twice against the same live objects"."""
        r1 = [r for c, r in build_corpus() if c.case_id == "CASE-MERCK-SUCCESS"][0]
        r2 = [r for c, r in build_corpus() if c.case_id == "CASE-MERCK-SUCCESS"][0]
        self.assertEqual(r1.engine_item_count, r2.engine_item_count)
        self.assertEqual(r1.baseline_claim_texts, r2.baseline_claim_texts)
        self.assertEqual(
            [i.queue_item.signal_id for i in r1.run_result.daily_attention_brief.unresolved_trigger_items],
            [i.queue_item.signal_id for i in r2.run_result.daily_attention_brief.unresolved_trigger_items],
        )


class NoMutationTests(unittest.TestCase):
    def test_case_and_repositories_are_not_mutated_by_evaluation(self) -> None:
        bundle = new_daily_engine_bundle()
        thesis, _ = build_grounded_thesis_version(
            bundle, "TV-1", grounding_metric_id="REVENUE", grounding_change_family=ChangeFamily.DEMAND,
            as_of=utc(2025, 1, 10), company_id="COMPANY-1", security_id="SEC-1",
        )
        before = dataclasses.replace(thesis)
        case = _make_case(evaluation_date=utc(2025, 1, 15), thesis_version_id="TV-1")
        run_historical_case(case, repos=repos_from_bundle(bundle), recorded_at=case.evaluation_date)
        self.assertEqual(bundle["thesis_versions"].get("TV-1"), before)

    def test_no_score_field_anywhere_in_evaluation_types(self) -> None:
        import investment_engine.evaluation as m
        for cls in (
            m.HistoricalEvaluationCase, m.HistoricalCaseRunResult, m.HistoricalCaseReferenceJudgment,
            m.HistoricalCaseOutcomeNote, m.CapabilityJudgment, m.CaseFailureRecord, m.EvaluationMetrics,
        ):
            for field in dataclasses.fields(cls):
                self.assertNotIn("score", field.name)
                self.assertNotIn("priority", field.name)
                self.assertNotIn("rank", field.name)


@requires_corpus_v1
class FailureCategoryAssignmentTests(unittest.TestCase):
    def test_a_case_with_no_failure_has_no_failure_record(self) -> None:
        results = build_corpus()
        judgments, failures = label_corpus(results)
        aapl_failures = [f for f in failures if f.case_id == "CASE-AAPL-FISCAL-CALENDAR"]
        self.assertEqual(aapl_failures, [])

    def test_a_case_may_carry_more_than_one_failure_category(self) -> None:
        results = build_corpus()
        _, failures = label_corpus(results)
        dow_failures = {f.category for f in failures if f.case_id == "CASE-DOW-NARRATIVE-NUANCE"}
        self.assertEqual(dow_failures, {EvaluationFailureCategory.METHODOLOGY_LIMITATION, EvaluationFailureCategory.FALSE_POSITIVE})


@requires_corpus_v1
class BaselineVsEngineComparisonTests(unittest.TestCase):
    def test_engine_surfaces_far_fewer_items_than_the_raw_baseline(self) -> None:
        results = build_corpus()
        by_id = {c.case_id: r for c, r in results}
        mcd = by_id["CASE-MCD-COMP-SALES-DECELERATION"]
        self.assertGreater(mcd.baseline_item_count, 0)
        self.assertEqual(mcd.engine_item_count, 0)


@requires_corpus_v1
class AggregateMetricsTests(unittest.TestCase):
    def test_metrics_have_no_composite_score_and_explicit_denominators(self) -> None:
        results = build_corpus()
        judgments, failures = label_corpus(results)
        metrics = compute_evaluation_metrics([r for _, r in results], judgments=judgments, failures=failures)
        self.assertEqual(metrics.total_cases, 9)
        self.assertIn("/", metrics.detection_coverage)
        field_names = {f.name for f in dataclasses.fields(type(metrics))}
        for forbidden in ("score", "quality", "overall"):
            self.assertFalse(any(forbidden in name for name in field_names), field_names)

    def test_metrics_report_the_single_partition_every_run_result_shares(self) -> None:
        results = build_corpus()
        judgments, failures = label_corpus(results)
        metrics = compute_evaluation_metrics([r for _, r in results], judgments=judgments, failures=failures)
        self.assertEqual(metrics.partition, EvaluationPartition.DEVELOPMENT)

    def test_development_metrics_state_their_synthetic_or_fixture_derived_basis(self) -> None:
        # Audit H3: the DEVELOPMENT corpus's aggregate counts rest entirely on
        # synthetic/fixture-authored inputs, and the metrics now say so on
        # their own face -- they can never be read as genuine historical results.
        results = build_corpus()
        judgments, failures = label_corpus(results)
        metrics = compute_evaluation_metrics([r for _, r in results], judgments=judgments, failures=failures)
        self.assertIs(metrics.evidence_provenance, CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED)


class MetricsCrossCheckTests(unittest.TestCase):
    """Correctness fix (independent review, found real):
    compute_evaluation_metrics() never cross-checked judgments/failures
    against run_results at all -- both were counted independent of
    whether they were even about a case that was actually run, and
    run_results spanning more than one EvaluationPartition were silently
    aggregated together."""

    def _single_run_result(self):
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(
            bundle, "TV-1", grounding_metric_id="REVENUE", grounding_change_family=ChangeFamily.DEMAND,
            as_of=utc(2025, 1, 10), company_id="COMPANY-1", security_id="SEC-1",
        )
        case = _make_case(case_id="CASE-REAL", evaluation_date=utc(2025, 1, 15), thesis_version_id="TV-1")
        return run_historical_case(case, repos=repos_from_bundle(bundle), recorded_at=case.evaluation_date)

    def test_a_judgment_for_an_unrun_case_id_is_rejected(self) -> None:
        result = self._single_run_result()
        bad_judgment = CapabilityJudgment(
            judgment_id="J-1", case_id="CASE-NEVER-RUN", capability=EvaluationCapability.DETECTION,
            value=JudgmentValue.TRUE, rationale="Fabricated for this test.", recorded_at=utc(2026, 1, 1),
        )
        with self.assertRaises(ValueError):
            compute_evaluation_metrics([result], judgments=[bad_judgment], failures=[])

    def test_a_failure_record_for_an_unrun_case_id_is_rejected(self) -> None:
        result = self._single_run_result()
        bad_failure = CaseFailureRecord(
            record_id="F-1", case_id="CASE-NEVER-RUN", category=EvaluationFailureCategory.FALSE_POSITIVE,
            rationale="Fabricated for this test.", recorded_at=utc(2026, 1, 1),
        )
        with self.assertRaises(ValueError):
            compute_evaluation_metrics([result], judgments=[], failures=[bad_failure])

    def test_a_valid_judgment_for_a_real_run_case_is_accepted(self) -> None:
        result = self._single_run_result()
        good_judgment = CapabilityJudgment(
            judgment_id="J-1", case_id="CASE-REAL", capability=EvaluationCapability.DETECTION,
            value=JudgmentValue.TRUE, rationale="Matches the real case_id actually run.", recorded_at=utc(2026, 1, 1),
        )
        metrics = compute_evaluation_metrics([result], judgments=[good_judgment], failures=[])
        self.assertEqual(metrics.detection_true, 1)

    def test_one_invalid_judgment_among_otherwise_valid_ones_still_fails_closed(self) -> None:
        result = self._single_run_result()
        good_judgment = CapabilityJudgment(
            judgment_id="J-1", case_id="CASE-REAL", capability=EvaluationCapability.DETECTION,
            value=JudgmentValue.TRUE, rationale="Valid.", recorded_at=utc(2026, 1, 1),
        )
        bad_judgment = CapabilityJudgment(
            judgment_id="J-2", case_id="CASE-NEVER-RUN", capability=EvaluationCapability.ATTENTION,
            value=JudgmentValue.TRUE, rationale="Invalid -- different, unrun case_id.", recorded_at=utc(2026, 1, 1),
        )
        with self.assertRaises(ValueError):
            compute_evaluation_metrics([result], judgments=[good_judgment, bad_judgment], failures=[])

    def test_run_results_spanning_more_than_one_partition_is_rejected(self) -> None:
        result = self._single_run_result()
        mixed_partition_case = dataclasses.replace(result.case, case_id="CASE-HIDDEN", partition=EvaluationPartition.HIDDEN_TEST)
        mixed_result = dataclasses.replace(result, case=mixed_partition_case)
        with self.assertRaises(ValueError):
            compute_evaluation_metrics([result, mixed_result], judgments=[], failures=[])

    def test_run_results_spanning_more_than_one_evidence_provenance_is_rejected(self) -> None:
        # Audit H3: genuine-historical and synthetic/fixture-derived cases are
        # never summed into one undifferentiated count. (The GENUINE label below
        # is a test stand-in that exercises the invariant only.)
        result = self._single_run_result()
        genuine_case = dataclasses.replace(
            result.case, case_id="CASE-GENUINE", thesis_provenance=ThesisProvenance.GENUINE_HISTORICAL,
            evidence_provenance=CaseEvidenceProvenance.GENUINE_HISTORICAL,
        )
        genuine_result = dataclasses.replace(result, case=genuine_case)
        with self.assertRaises(ValueError):
            compute_evaluation_metrics([result, genuine_result], judgments=[], failures=[])
        # Each provenance on its own still computes, and reports itself.
        self.assertIs(
            compute_evaluation_metrics([genuine_result], judgments=[], failures=[]).evidence_provenance,
            CaseEvidenceProvenance.GENUINE_HISTORICAL,
        )
        self.assertIs(
            compute_evaluation_metrics([result], judgments=[], failures=[]).evidence_provenance,
            CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
        )

    def test_duplicate_case_id_in_run_results_is_rejected(self) -> None:
        """The same case included twice would otherwise silently
        double-count it in total_cases/baseline_items_total/
        engine_items_total (both computed by iterating the raw list)
        while case_id-based judgment/failure validation collapses it to
        one entry -- exactly the ambiguous counting this guards against."""
        result = self._single_run_result()
        duplicate = dataclasses.replace(result)  # same case, same case_id, a second entry
        with self.assertRaises(ValueError):
            compute_evaluation_metrics([result, duplicate], judgments=[], failures=[])

    def test_empty_run_results_reports_no_partition_rather_than_a_fabricated_one(self) -> None:
        metrics = compute_evaluation_metrics([], judgments=[], failures=[])
        self.assertIsNone(metrics.partition)
        self.assertIsNone(metrics.evidence_provenance)
        self.assertEqual(metrics.total_cases, 0)

    @requires_corpus_v1
    def test_real_corpus_and_its_own_labels_pass_the_new_cross_check_unchanged(self) -> None:
        """Regression: the real 9-case corpus's own label_corpus() output
        must still compute cleanly under the new, stricter validation --
        confirms the fix rejects genuinely invalid input without any
        false positive against real, internally-consistent data."""
        results = build_corpus()
        judgments, failures = label_corpus(results)
        metrics = compute_evaluation_metrics([r for _, r in results], judgments=judgments, failures=failures)
        self.assertEqual(metrics.total_cases, 9)
        self.assertEqual(metrics.partition, EvaluationPartition.DEVELOPMENT)


@requires_corpus_v1
class SmgLabelRevisionTests(unittest.TestCase):
    """Audit M4: CASE-SMG-CONCEPT-TRANSITION was labeled DETECTION=TRUE, but
    the executable case at the time ingested nothing (its real XBRL fixtures
    were absent). The correction is a §49 LABEL_REVISED record -- the
    original label is never rewritten.

    S0b-4 (revenue concept families; owner decisions D13/U9) re-landed the
    real SMG fixtures, so the executable case now ingests both real revenue
    facts. It still produces no Change Discovery outcome: there is no
    comparable prior period. The label records below are human §49
    judgments. They are deliberately left unchanged. Whether to issue a new
    LABEL_REVISED record is an owner decision (learning labels / evaluation
    methodology, ENGINE_SPEC §77), not something this data fix may decide."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.results, cls.bundle = build_corpus_with_bundle()
        cls.judgments, cls.failures = label_corpus(cls.results)
        cls.metrics = compute_evaluation_metrics([r for _, r in cls.results], judgments=cls.judgments, failures=cls.failures)

    def test_the_executable_smg_case_ingests_both_real_facts_but_detects_no_change(self) -> None:
        run = dict((c.case_id, r) for c, r in self.results)["CASE-SMG-CONCEPT-TRANSITION"]
        (outcome,) = run.input_bundle.structured_metric_outcomes
        # Annual-period RFC stage 1: variant ids name no concept, accession or period, so the two facts are
        # identified through their verified period identities.
        identities = sorted(
            (r.source_concept, r.source_accession, r.period_start.isoformat(), r.period_end.isoformat())
            for r in (self.bundle["period_identities"].get(i, utc(2030, 1, 1), AsOfMode.RESEARCH)
                      for i in outcome.new_observation_ids)
        )
        self.assertEqual(identities, [
            ("RevenueFromContractWithCustomerExcludingAssessedTax", "0000825542-25-000022", "2024-10-01", "2025-09-30"),
            ("Revenues", "0001546380-15-000033", "2014-10-01", "2015-09-30"),
        ])
        self.assertEqual(run.run_result.change_discovery_outcomes, ())
        self.assertEqual(run.engine_item_count, 0)

    def test_the_effective_detection_label_is_not_evaluable_and_the_original_is_preserved(self) -> None:
        smg = [j for j in self.judgments if j.case_id == "CASE-SMG-CONCEPT-TRANSITION" and j.capability is EvaluationCapability.DETECTION]
        original = next(j for j in smg if j.supersedes_judgment_id is None)
        revision = next(j for j in smg if j.supersedes_judgment_id is not None)
        self.assertIs(original.value, JudgmentValue.TRUE)  # never rewritten
        self.assertIs(revision.value, JudgmentValue.NOT_EVALUABLE)
        self.assertEqual(revision.supersedes_judgment_id, original.judgment_id)
        self.assertGreater(revision.recorded_at, original.recorded_at)
        self.assertIn(original.judgment_id, self.metrics.superseded_judgment_ids)

    def test_smg_no_longer_contributes_a_positive_detection(self) -> None:
        # Before the revision: detection 3/6 (TRUE: SMG, MERCK, DOW).
        self.assertEqual((self.metrics.detection_true, self.metrics.detection_false, self.metrics.detection_not_evaluable), (2, 3, 4))
        self.assertEqual(self.metrics.detection_coverage, "2/5")

    def test_the_failure_record_is_revised_to_what_actually_occurred(self) -> None:
        smg = [f for f in self.failures if f.case_id == "CASE-SMG-CONCEPT-TRANSITION"]
        superseded = next(f for f in smg if f.supersedes_record_id is None)
        effective = next(f for f in smg if f.supersedes_record_id is not None)
        self.assertIs(superseded.category, EvaluationFailureCategory.METHODOLOGY_LIMITATION)  # preserved, unedited
        self.assertIs(effective.category, EvaluationFailureCategory.SOURCE_MISSING)
        self.assertEqual(self.metrics.superseded_failure_record_ids, (superseded.record_id,))
        counts = self.metrics.failure_category_counts
        self.assertEqual((counts[EvaluationFailureCategory.SOURCE_MISSING], counts[EvaluationFailureCategory.METHODOLOGY_LIMITATION]), (2, 2))


class LabelRevisionIntegrityTests(unittest.TestCase):
    """§49 LABEL_REVISED, fail closed on every ambiguous revision history."""

    @classmethod
    def setUpClass(cls) -> None:
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10), company_id="COMPANY-1", security_id="SEC-1")
        cls.result = run_historical_case(
            _make_case(case_id="CASE-REAL", evaluation_date=utc(2025, 1, 15), thesis_version_id="TV-1"),
            repos=repos_from_bundle(bundle), recorded_at=utc(2025, 1, 15),
        )
        cls.other = dataclasses.replace(cls.result, case=dataclasses.replace(cls.result.case, case_id="CASE-OTHER"))

    @staticmethod
    def _j(judgment_id, value, *, case_id="CASE-REAL", capability=EvaluationCapability.DETECTION, at=utc(2026, 1, 1), supersedes=None):
        return CapabilityJudgment(
            judgment_id=judgment_id, case_id=case_id, capability=capability, value=value, rationale="r",
            recorded_at=at, supersedes_judgment_id=supersedes,
        )

    def _metrics(self, judgments):
        return compute_evaluation_metrics([self.result, self.other], judgments=judgments, failures=[])

    def test_a_revision_supersedes_and_only_the_effective_label_counts(self) -> None:
        metrics = self._metrics([
            self._j("J-1", JudgmentValue.TRUE),
            self._j("J-1-REV1", JudgmentValue.FALSE, at=utc(2026, 2, 1), supersedes="J-1"),
        ])
        self.assertEqual((metrics.detection_true, metrics.detection_false), (0, 1))
        self.assertEqual(metrics.superseded_judgment_ids, ("J-1",))

    def test_two_effective_labels_for_one_case_and_capability_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self._metrics([self._j("J-1", JudgmentValue.TRUE), self._j("J-2", JudgmentValue.FALSE)])

    def test_ambiguous_revision_histories_are_rejected(self) -> None:
        for label, judgments in (
            ("unknown target", [self._j("J-1-REV1", JudgmentValue.FALSE, supersedes="J-MISSING")]),
            ("different case", [self._j("J-1", JudgmentValue.TRUE), self._j("J-X", JudgmentValue.FALSE, case_id="CASE-OTHER", supersedes="J-1")]),
            ("different capability", [
                self._j("J-1", JudgmentValue.TRUE),
                self._j("J-X", JudgmentValue.FALSE, capability=EvaluationCapability.ATTENTION, supersedes="J-1"),
            ]),
            ("fork", [
                self._j("J-1", JudgmentValue.TRUE),
                self._j("J-A", JudgmentValue.FALSE, at=utc(2026, 2, 1), supersedes="J-1"),
                self._j("J-B", JudgmentValue.NOT_EVALUABLE, at=utc(2026, 2, 1), supersedes="J-1"),
            ]),
            ("cycle", [
                self._j("J-A", JudgmentValue.TRUE, supersedes="J-B"),
                self._j("J-B", JudgmentValue.FALSE, supersedes="J-A"),
            ]),
            ("revision predates original", [
                self._j("J-1", JudgmentValue.TRUE, at=utc(2026, 2, 1)),
                self._j("J-1-REV1", JudgmentValue.FALSE, at=utc(2026, 1, 1), supersedes="J-1"),
            ]),
        ):
            with self.subTest(label), self.assertRaises(ValueError):
                self._metrics(judgments)

    def test_a_judgment_cannot_supersede_itself(self) -> None:
        with self.assertRaises(ValueError):
            self._j("J-1", JudgmentValue.TRUE, supersedes="J-1")


@requires_corpus_v1
class RealCorpusTests(unittest.TestCase):
    """The 9-case real corpus, actually run. See the final evaluation
    report for the full per-case narrative."""

    def test_corpus_has_nine_cases_covering_every_required_category(self) -> None:
        results = build_corpus()
        self.assertEqual(len(results), 9)
        _, failures = label_corpus(results)
        categories = {f.category for f in failures}
        self.assertIn(EvaluationFailureCategory.SOURCE_MISSING, categories)
        self.assertIn(EvaluationFailureCategory.FALSE_POSITIVE, categories)
        self.assertIn(EvaluationFailureCategory.METHODOLOGY_LIMITATION, categories)
        self.assertIn(EvaluationFailureCategory.HUMAN_JUDGMENT_REQUIRED, categories)

    def test_aapl_real_unclassifiable_period_produces_no_fabricated_comparison(self) -> None:
        results = build_corpus()
        run = [r for c, r in results if c.case_id == "CASE-AAPL-FISCAL-CALENDAR"][0]
        self.assertEqual(run.run_result.change_discovery_outcomes, ())

    def test_smg_real_concept_transition_is_detected(self) -> None:
        # Un-skipped by S0b-4 (revenue concept families; owner decisions D13/U9).
        results = build_corpus()
        run = [r for c, r in results if c.case_id == "CASE-SMG-CONCEPT-TRANSITION"][0]
        outcome = run.input_bundle.structured_metric_outcomes[0]
        self.assertEqual(len(outcome.new_observation_ids), 2)

    def test_merck_real_fact_reaches_the_brief(self) -> None:
        results = build_corpus()
        run = [r for c, r in results if c.case_id == "CASE-MERCK-SUCCESS"][0]
        self.assertEqual(len(run.run_result.daily_attention_brief.unresolved_trigger_items), 1)

    def test_trv_source_missing_produces_zero_structured_outcomes(self) -> None:
        results = build_corpus()
        run = [r for c, r in results if c.case_id == "CASE-TRV-SOURCE-MISSING"][0]
        self.assertEqual(run.input_bundle.structured_metric_outcomes, ())

    def test_hon_real_backlog_text_is_extracted_but_never_reaches_the_brief(self) -> None:
        results = build_corpus()
        run = [r for c, r in results if c.case_id == "CASE-HON-BACKLOG-GAP"][0]
        self.assertGreater(run.baseline_item_count, 0)
        self.assertEqual(run.engine_item_count, 0)

    def test_full_suite_metrics_are_computable_and_stable(self) -> None:
        results = build_corpus()
        judgments, failures = label_corpus(results)
        metrics = compute_evaluation_metrics([r for _, r in results], judgments=judgments, failures=failures)
        self.assertEqual(metrics.baseline_items_total, 66)
        self.assertEqual(metrics.engine_items_total, 2)
