"""A Corpus V2 -003 case end to end, on invented documents: a fresh bundle
holding only the target body and its baselines, replayed through the real
pipeline at `as_of = T_eval` with no materiality rule, then the
evaluation-only raw-change screen and the Corpus V2 Benchmark A."""

from __future__ import annotations

import dataclasses
import datetime as dt
import unittest

from investment_engine.change_discovery import CandidateStatus, ComparabilityStatus, MaterialityStatus
from investment_engine.evaluation.corpus_v2.cases import CaseDocument, record_case_run, run_corpus_v2_case_engine
from investment_engine.evaluation.corpus_v2.extraction import (
    EXTRACTION_PROMPT_003,
    EXTRACTOR_CONFIG_003,
    ValidatedExtraction,
)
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

from tests.evaluation.corpus_v2.fixtures import BINDING, OTHER_BINDING, comparable_sales_item, utc, validated_extraction
from tests.categories import EXPERIMENTAL

# Integrity checks on a specific preregistered research record (Corpus V2); see tests/categories.py.
__test_category__ = EXPERIMENTAL

PRIOR_TEXT = "ACME REPORTS SECOND QUARTER RESULTS. Comparable sales increased 5.7% in the quarter."
CURRENT_TEXT = "ACME REPORTS THIRD QUARTER RESULTS. Comparable sales increased 3.8% in the quarter."
SAME_TEXT = "ACME REPORTS THIRD QUARTER RESULTS. Comparable sales increased 5.7% this quarter."
PRIOR_AT = utc(2026, 7, 28, 20, 30)
T_EVAL = utc(2026, 10, 27, 20, 30)


def _validated(text, value, quote):
    return validated_extraction(text, [comparable_sales_item(value, quote)])


def _doc(doc_id, text, available_at, source_type="SEC_8K_ITEM_2_02_EXHIBIT"):
    return CaseDocument(
        document_version_id=doc_id, company_id="ACME", source_type=source_type,
        source_locator=f"https://www.sec.gov/Archives/edgar/data/0/{doc_id}.htm", text=text, available_at=available_at,
    )


def _run(current_text=CURRENT_TEXT, current_value=3.8, current_quote="Comparable sales increased 3.8% in the quarter.",
         source_type="SEC_8K_ITEM_2_02_EXHIBIT", validated_override=None):
    baseline = _doc("ACME-Q2", PRIOR_TEXT, PRIOR_AT, source_type)
    target = _doc("ACME-Q3", current_text, T_EVAL, source_type)
    validated = {
        baseline.content_hash: _validated(PRIOR_TEXT, 5.7, "Comparable sales increased 5.7% in the quarter."),
        target.content_hash: _validated(current_text, current_value, current_quote),
    }
    if validated_override:
        validated.update(validated_override(baseline, target))
    engine_run = run_corpus_v2_case_engine(
        case_id="CASE-ACME-1", company_id="ACME", target=target, baselines=(baseline,), t_eval=T_EVAL,
        validated_by_content_hash=validated, processed_at=utc(2026, 10, 28),
        extraction_model_version=EXTRACTOR_CONFIG_003.model_id,
        extraction_prompt_version=f"{EXTRACTION_PROMPT_003.prompt_id}@{EXTRACTION_PROMPT_003.prompt_sha256}",
    )
    return engine_run, baseline, target, validated


def _comparable_sales(engine_run):
    outcomes = engine_run.run_result.run_result.change_discovery_outcomes
    candidates = [engine_run.change_candidates.get(o.candidate_id) for o in outcomes if o.candidate_id]
    (candidate,) = [c for c in candidates if c.metric_id == "COMPARABLE_SALES"]
    return candidate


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

        def constant_currency(baseline, target):
            item = dict(comparable_sales_item(3.8, "Comparable sales increased 3.8% in constant currency"),
                        comparison_basis="YOY_CONSTANT_CURRENCY")
            return {target.content_hash: validated_extraction(text, [item])}

        engine_run, *_ = _run(current_text=text, validated_override=constant_currency)
        candidate = _comparable_sales(engine_run)
        self.assertIsNot(candidate.comparability_status, ComparabilityStatus.COMPARABLE)
        screening = screen_candidate(BINDING, "CASE-ACME-1", candidate)
        self.assertEqual((screening.disposition, screening.reason), (ScreenDisposition.SCREENING_UNKNOWN, ScreenReason.NOT_COMPARABLE))

    def test_a_document_public_after_the_cutoff_is_refused(self) -> None:
        late = _doc("ACME-Q3", CURRENT_TEXT, T_EVAL + dt.timedelta(seconds=1))
        with self.assertRaises(ValueError):
            run_corpus_v2_case_engine(
                case_id="C", company_id="ACME", target=late, baselines=(), t_eval=T_EVAL,
                validated_by_content_hash={late.content_hash: _validated(CURRENT_TEXT, 3.8, "Comparable sales increased 3.8% in the quarter.")},
                processed_at=utc(2026, 10, 28), extraction_model_version="m", extraction_prompt_version="p",
            )

    def test_content_without_a_recorded_frozen_extraction_is_refused(self) -> None:
        target = _doc("ACME-Q3", CURRENT_TEXT, T_EVAL)
        with self.assertRaises(ValueError):
            run_corpus_v2_case_engine(
                case_id="C", company_id="ACME", target=target, baselines=(), t_eval=T_EVAL, validated_by_content_hash={},
                processed_at=utc(2026, 10, 28), extraction_model_version="m", extraction_prompt_version="p",
            )

    def test_an_extraction_not_made_by_the_frozen_extractor_is_refused(self) -> None:
        def foreign(baseline, target):
            validated = _validated(CURRENT_TEXT, 3.8, "Comparable sales increased 3.8% in the quarter.")
            return {target.content_hash: dataclasses.replace(validated, identity="f" * 64)}

        with self.assertRaises(ValueError):
            _run(validated_override=foreign)

    def test_the_engine_run_never_calls_a_model(self) -> None:
        # The run receives only recorded, validated extractions; no provider exists in its signature.
        import inspect
        self.assertNotIn("provider", inspect.signature(run_corpus_v2_case_engine).parameters)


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
    def test_the_case_record_binds_the_screen_benchmark_a_and_extraction_identities(self) -> None:
        engine_run, baseline, target, validated = _run()
        run = record_case_run(BINDING, engine_run=engine_run, slot_number=1, announcement_id="Q3", target=target,
                              baselines=(baseline,), validated_by_content_hash=validated, processed_at=utc(2026, 10, 28))
        self.assertEqual(run.binding, BINDING)
        self.assertEqual(run.t_eval, T_EVAL)
        (screening,) = [s for s in run.screenings if s.metric_id == "COMPARABLE_SALES"]
        self.assertIn(screening.candidate_id, run.benchmark_a.screened_in_candidate_ids)
        self.assertEqual(dict(run.extraction_identity_by_document),
                         {d.document_version_id: validated[d.content_hash].identity for d in (baseline, target)})

    def test_mixed_bindings_cannot_form_one_case_record(self) -> None:
        engine_run, baseline, target, validated = _run()
        run = record_case_run(BINDING, engine_run=engine_run, slot_number=1, announcement_id="Q3", target=target,
                              baselines=(baseline,), validated_by_content_hash=validated, processed_at=utc(2026, 10, 28))
        with self.assertRaises(ValueError):
            dataclasses.replace(run, binding=OTHER_BINDING)


if __name__ == "__main__":
    unittest.main()
