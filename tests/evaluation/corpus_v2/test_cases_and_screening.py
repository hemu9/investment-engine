"""A Corpus V2 case end to end, on invented documents:

1. a fresh bundle holding only the target body and its baselines;
2. a replay through the real pipeline at `as_of = T_eval`, with no
   materiality rule;
3. the evaluation-only raw-change screen and the Corpus V2 Benchmark A.

Extractions reach a case only through persisted terminal records (-004 F2)."""

from __future__ import annotations

import dataclasses
import datetime as dt
import inspect
import json
import tempfile
import unittest
from pathlib import Path

from investment_engine.change_discovery import CandidateStatus, ComparabilityStatus, MaterialityStatus
from investment_engine.evaluation.corpus_v2.binding import PreregistrationBinding
from investment_engine.evaluation.corpus_v2.cases import (
    CaseDocument,
    CorpusV2CaseEngineRun,
    record_case_run,
    run_corpus_v2_case_engine,
)
from investment_engine.evaluation.corpus_v2.extraction import (
    EXTRACTOR_CONFIG_004,
    ExtractionStatus,
    ProviderOutcome,
    ProviderResult,
)
from investment_engine.evaluation.corpus_v2.records import RecordIntegrityError, RecordStore
from investment_engine.evaluation.corpus_v2.screening import (
    SCREEN_ID,
    RawChangeScreening,
    ScreenDisposition,
    ScreenReason,
    screen_candidate,
    screen_run,
)
from investment_engine.evaluation.historical_case import EvaluationPartition, ThesisProvenance
from investment_engine.evaluation.materiality_provenance import MaterialityRuleDescriptor

from tests.evaluation.corpus_v2.fixtures import (
    BINDING,
    OTHER_BINDING,
    TEST_RUNTIME,
    comparable_sales_item,
    record_extraction,
    utc,
)

PRIOR_TEXT = "ACME REPORTS SECOND QUARTER RESULTS. Comparable sales increased 5.7% in the quarter."
CURRENT_TEXT = "ACME REPORTS THIRD QUARTER RESULTS. Comparable sales increased 3.8% in the quarter."
SAME_TEXT = "ACME REPORTS THIRD QUARTER RESULTS. Comparable sales increased 5.7% this quarter."
PRIOR_AT = utc(2026, 7, 28, 20, 30)
T_EVAL = utc(2026, 10, 27, 20, 30)


def _doc(doc_id, text, available_at, source_type="SEC_8K_ITEM_2_02_EXHIBIT"):
    return CaseDocument(
        document_version_id=doc_id, company_id="ACME", source_type=source_type,
        source_locator=f"https://www.sec.gov/Archives/edgar/data/0/{doc_id}.htm", text=text, available_at=available_at,
    )


def _new_store():
    directory = tempfile.TemporaryDirectory()
    return directory, RecordStore(Path(directory.name))


_STORES = []


def _run(current_text=CURRENT_TEXT, current_value=3.8, current_quote="Comparable sales increased 3.8% in the quarter.",
         source_type="SEC_8K_ITEM_2_02_EXHIBIT", current_items=None, current_result=None, binding=BINDING, store=None):
    if store is None:
        directory, store = _new_store()
        _STORES.append(directory)
    baseline = _doc("ACME-Q2", PRIOR_TEXT, PRIOR_AT, source_type)
    target = _doc("ACME-Q3", current_text, T_EVAL, source_type)
    record_extraction(store, PRIOR_TEXT, [comparable_sales_item(5.7, "Comparable sales increased 5.7% in the quarter.")])
    items = current_items if current_items is not None else [comparable_sales_item(current_value, current_quote)]
    record_extraction(store, current_text, items, result=current_result)
    engine_run = run_corpus_v2_case_engine(
        binding=binding, case_id="CASE-ACME-1", company_id="ACME", target=target, baselines=(baseline,), t_eval=T_EVAL,
        extraction_store=store, processed_at=utc(2026, 10, 28),
    )
    return engine_run, baseline, target, store


def _comparable_sales(engine_run):
    outcomes = engine_run.run_result.run_result.change_discovery_outcomes
    candidates = [engine_run.change_candidates.get(o.candidate_id) for o in outcomes if o.candidate_id]
    (candidate,) = [c for c in candidates if c.metric_id == "COMPARABLE_SALES"]
    return candidate


def tearDownModule():
    for directory in _STORES:
        directory.cleanup()


class CaseEngineTests(unittest.TestCase):
    def test_a_changed_comparable_high_evidence_value_is_screened_in_and_nothing_claims_materiality(self) -> None:
        engine_run, *_ = _run()
        candidate = _comparable_sales(engine_run)
        self.assertIs(candidate.comparability_status, ComparabilityStatus.COMPARABLE)
        self.assertEqual((candidate.prior_state.reported_value, candidate.current_state.reported_value), (5.7, 3.8))
        self.assertIs(candidate.materiality_status, MaterialityStatus.NEEDS_RESEARCH)
        self.assertIs(candidate.status, CandidateStatus.PENDING)
        screening = screen_candidate(BINDING, "CASE-ACME-1", candidate)
        self.assertIs(screening.disposition, ScreenDisposition.SCREENED_IN)
        self.assertEqual(screening.screen_id, SCREEN_ID)

    def test_the_case_is_thesis_free_genuine_validation_at_t_eval_with_no_rule(self) -> None:
        engine_run, *_ = _run()
        result = engine_run.run_result
        self.assertIsNone(result.materiality_rule)
        self.assertIs(result.case.partition, EvaluationPartition.VALIDATION)
        self.assertIs(result.case.thesis_provenance, ThesisProvenance.NOT_APPLICABLE)
        self.assertEqual(result.case.evaluation_date, T_EVAL)
        self.assertEqual(result.recorded_at, utc(2026, 10, 28))  # processing time, never backdated

    def test_legacy_role_less_source_types_are_screening_unknown(self) -> None:
        engine_run, *_ = _run(source_type="SEC_EXHIBIT")
        screening = screen_candidate(BINDING, "CASE-ACME-1", _comparable_sales(engine_run))
        self.assertEqual((screening.disposition, screening.reason), (ScreenDisposition.SCREENING_UNKNOWN, ScreenReason.EVIDENCE_NOT_HIGH))

    def test_an_unchanged_value_is_screened_out(self) -> None:
        engine_run, *_ = _run(current_text=SAME_TEXT, current_value=5.7, current_quote="Comparable sales increased 5.7% this quarter.")
        screening = screen_candidate(BINDING, "CASE-ACME-1", _comparable_sales(engine_run))
        self.assertEqual((screening.disposition, screening.reason), (ScreenDisposition.SCREENED_OUT, ScreenReason.UNCHANGED))

    def test_a_different_canonical_form_is_never_compared(self) -> None:
        text = "ACME REPORTS THIRD QUARTER RESULTS. Comparable sales increased 3.8% in constant currency in the quarter."
        item = dict(comparable_sales_item(3.8, "Comparable sales increased 3.8% in constant currency"),
                    comparison_basis="YOY_CONSTANT_CURRENCY")
        engine_run, *_ = _run(current_text=text, current_items=[item])
        candidate = _comparable_sales(engine_run)
        self.assertIsNot(candidate.comparability_status, ComparabilityStatus.COMPARABLE)
        screening = screen_candidate(BINDING, "CASE-ACME-1", candidate)
        self.assertEqual((screening.disposition, screening.reason), (ScreenDisposition.SCREENING_UNKNOWN, ScreenReason.NOT_COMPARABLE))

    def test_a_document_public_after_the_cutoff_is_refused(self) -> None:
        directory, store = _new_store()
        self.addCleanup(directory.cleanup)
        late = _doc("ACME-Q3", CURRENT_TEXT, T_EVAL + dt.timedelta(seconds=1))
        record_extraction(store, CURRENT_TEXT, [comparable_sales_item(3.8, "Comparable sales increased 3.8% in the quarter.")])
        with self.assertRaises(ValueError):
            run_corpus_v2_case_engine(
                binding=BINDING, case_id="C", company_id="ACME", target=late, baselines=(), t_eval=T_EVAL,
                extraction_store=store, processed_at=utc(2026, 10, 28),
            )

    def test_the_engine_run_never_calls_a_model(self) -> None:
        self.assertNotIn("provider", inspect.signature(run_corpus_v2_case_engine).parameters)


class ExtractionProvenanceTests(unittest.TestCase):
    """F2: a case consumes only extractions derived from a persisted SUCCEEDED
    attempt for the exact frozen identity, never a caller-authored object."""

    def test_no_caller_supplied_extraction_is_accepted_at_all(self) -> None:
        parameters = set(inspect.signature(run_corpus_v2_case_engine).parameters)
        self.assertFalse({p for p in parameters if "validated" in p or "extraction" in p and p != "extraction_store"})

    def test_a_document_without_a_terminal_record_is_refused(self) -> None:
        directory, store = _new_store()
        self.addCleanup(directory.cleanup)
        target = _doc("ACME-Q3", CURRENT_TEXT, T_EVAL)
        with self.assertRaisesRegex(ValueError, "no terminal extraction"):
            run_corpus_v2_case_engine(
                binding=BINDING, case_id="C", company_id="ACME", target=target, baselines=(), t_eval=T_EVAL,
                extraction_store=store, processed_at=utc(2026, 10, 28),
            )

    def test_an_extraction_made_by_another_extractor_does_not_count(self) -> None:
        directory, store = _new_store()
        self.addCleanup(directory.cleanup)
        target = _doc("ACME-Q3", CURRENT_TEXT, T_EVAL)
        other = dataclasses.replace(EXTRACTOR_CONFIG_004, effort="medium")
        record_extraction(store, CURRENT_TEXT, [comparable_sales_item(3.8, "Comparable sales increased 3.8% in the quarter.")],
                          config=other)
        with self.assertRaisesRegex(ValueError, "no terminal extraction"):
            run_corpus_v2_case_engine(
                binding=BINDING, case_id="C", company_id="ACME", target=target, baselines=(), t_eval=T_EVAL,
                extraction_store=store, processed_at=utc(2026, 10, 28),
            )

    def test_an_edited_recorded_attempt_is_detected_not_consumed(self) -> None:
        directory, store = _new_store()
        self.addCleanup(directory.cleanup)
        outcome = record_extraction(store, CURRENT_TEXT, [comparable_sales_item(3.8, "Comparable sales increased 3.8% in the quarter.")])
        path = store.record_path(outcome.succeeded_attempt_record)
        data = json.loads(path.read_text())
        data["payload"]["attempt"]["parsed_output"]["developments"][0]["value"] = 9.9
        path.write_text(json.dumps(data))
        with self.assertRaises(RecordIntegrityError):
            run_corpus_v2_case_engine(
                binding=BINDING, case_id="C", company_id="ACME", target=_doc("ACME-Q3", CURRENT_TEXT, T_EVAL), baselines=(),
                t_eval=T_EVAL, extraction_store=store, processed_at=utc(2026, 10, 28),
            )

    def test_an_engine_run_cannot_be_hand_built(self) -> None:
        engine_run, *_ = _run()
        with self.assertRaises(ValueError):
            dataclasses.replace(engine_run, issued_by=None)
        with self.assertRaises(ValueError):
            CorpusV2CaseEngineRun(**{f.name: getattr(engine_run, f.name) for f in dataclasses.fields(engine_run) if f.name != "issued_by"})

    def test_the_case_record_references_the_terminal_records_it_consumed(self) -> None:
        engine_run, baseline, target, store = _run()
        run = record_case_run(engine_run=engine_run, slot_number=1, announcement_id="Q3", processed_at=utc(2026, 10, 28),
                              runtime=TEST_RUNTIME)
        by_doc = {p.document_version_id: p for p in run.extraction_provenance}
        self.assertEqual(set(by_doc), {"ACME-Q2", "ACME-Q3"})
        for provenance in by_doc.values():
            terminal = store.find(f"extraction/{provenance.identity}", provenance.terminal_record_hash)
            self.assertEqual(terminal.kind, "TERMINAL")
            self.assertEqual(provenance.request_id, "msg_test")
            self.assertIs(provenance.status, ExtractionStatus.SUCCEEDED)
        self.assertEqual(run.runtime, TEST_RUNTIME)

    def test_a_failed_target_extraction_is_an_outcome_with_no_candidates(self) -> None:
        rejected = ProviderResult(outcome=ProviderOutcome.HTTP_ERROR, http_status=400)
        engine_run, *_ = _run(current_result=rejected)
        self.assertIs(engine_run.target_extraction_status, ExtractionStatus.EXTRACTION_FAILED)
        self.assertIsNone(engine_run.run_result)
        run = record_case_run(engine_run=engine_run, slot_number=1, announcement_id="Q3", processed_at=utc(2026, 10, 28),
                              runtime=TEST_RUNTIME)
        self.assertEqual((run.screenings, run.benchmark_a.screened_in_candidate_ids), ((), ()))
        self.assertIs(run.target_extraction_status, ExtractionStatus.EXTRACTION_FAILED)

    def test_a_hand_built_primary_binding_is_refused(self) -> None:
        forged = PreregistrationBinding("CORPUS-V2-PREREGISTRATION-004", "a" * 40, "b" * 64, "e" * 64, "9" * 64)
        with self.assertRaisesRegex(ValueError, "not issued and verified"):
            _run(binding=forged)


class ScreenTests(unittest.TestCase):
    def test_the_screen_refuses_candidates_carrying_a_materiality_determination(self) -> None:
        engine_run, *_ = _run()
        candidate = _comparable_sales(engine_run)
        for status, materiality in ((CandidateStatus.PROMOTED, MaterialityStatus.MATERIAL),
                                    (CandidateStatus.REJECTED, MaterialityStatus.NOT_MATERIAL),
                                    (CandidateStatus.PROMOTED, MaterialityStatus.NEEDS_RESEARCH)):
            with self.subTest(status=status, materiality=materiality), self.assertRaises(ValueError):
                screen_candidate(BINDING, "C", dataclasses.replace(candidate, status=status, materiality_status=materiality))

    def test_screening_a_run_requires_that_no_materiality_rule_ran(self) -> None:
        engine_run, *_ = _run()
        ruled = dataclasses.replace(engine_run.run_result, materiality_rule=MaterialityRuleDescriptor("R", "some rule"))
        with self.assertRaises(ValueError):
            screen_run(BINDING, ruled, engine_run.change_candidates)

    def test_a_screening_requires_a_binding_and_the_frozen_screen_id(self) -> None:
        with self.assertRaises(ValueError):
            RawChangeScreening(None, "C", "X", "M", ScreenDisposition.SCREENED_IN, ScreenReason.UNCHANGED, ComparabilityStatus.COMPARABLE)
        with self.assertRaises(ValueError):
            RawChangeScreening(BINDING, "C", "X", "M", ScreenDisposition.SCREENED_IN, ScreenReason.UNCHANGED,
                               ComparabilityStatus.COMPARABLE, screen_id="OTHER")


class CaseRunRecordTests(unittest.TestCase):
    def test_the_case_record_binds_the_screen_and_benchmark_a(self) -> None:
        engine_run, *_ = _run()
        run = record_case_run(engine_run=engine_run, slot_number=1, announcement_id="Q3", processed_at=utc(2026, 10, 28),
                              runtime=TEST_RUNTIME)
        self.assertEqual(run.binding, BINDING)
        self.assertEqual(run.t_eval, T_EVAL)
        (screening,) = [s for s in run.screenings if s.metric_id == "COMPARABLE_SALES"]
        self.assertIn(screening.candidate_id, run.benchmark_a.screened_in_candidate_ids)

    def test_mixed_bindings_cannot_form_one_case_record(self) -> None:
        engine_run, *_ = _run()
        run = record_case_run(engine_run=engine_run, slot_number=1, announcement_id="Q3", processed_at=utc(2026, 10, 28),
                              runtime=TEST_RUNTIME)
        with self.assertRaises(ValueError):
            dataclasses.replace(run, binding=OTHER_BINDING)


if __name__ == "__main__":
    unittest.main()
