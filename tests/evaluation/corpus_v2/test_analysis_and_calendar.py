"""The frozen Corpus V2 -003 analysis (computed once, after the lock and study
close) and the frozen NYSE calendar. Invented data only."""

from __future__ import annotations

import dataclasses
import datetime as dt
import unittest

from investment_engine.evaluation.corpus_v2 import nyse_calendar
from investment_engine.evaluation.corpus_v2.analysis import Ratio, compute_corpus_v2_primary_results, study_close_at
from investment_engine.evaluation.corpus_v2.availability import CompanyCompleteness
from investment_engine.evaluation.corpus_v2.cases import record_case_run
from investment_engine.evaluation.corpus_v2.labels import LabelLedger, RelevanceLabel
from investment_engine.evaluation.corpus_v2.outcomes import OutcomeStatus, PriceAcquisitionRecord, measure_outcome
from investment_engine.evaluation.corpus_v2.screening import screen_candidate

from tests.evaluation.corpus_v2.fixtures import BINDING, OTHER_BINDING, utc
from tests.evaluation.corpus_v2.test_cases_and_screening import _comparable_sales, _run
from tests.evaluation.corpus_v2.test_outcomes_and_labels import (
    LABELLER,
    _candidate_label,
    _price_bundle,
    _reference,
    _slot,
    _step,
)
from tests.categories import EXPERIMENTAL

# Integrity checks on a specific preregistered research record (Corpus V2); see tests/categories.py.
__test_category__ = EXPERIMENTAL

WINDOW_END = utc(2027, 6, 30, 12)


class AnalysisTests(unittest.TestCase):
    def setUp(self) -> None:
        engine_run, baseline, target, validated = _run()
        self.case_run = record_case_run(BINDING, engine_run=engine_run, slot_number=1, announcement_id="Q3", target=target,
                                        baselines=(baseline,), validated_by_content_hash=validated, processed_at=utc(2026, 10, 28))
        candidate = _comparable_sales(engine_run)
        self.ledger = LabelLedger(BINDING, primary_labeller_id=LABELLER)
        self.ledger.add_reference(_reference("R1"))  # matched by the SCREENED_IN comparable-sales change
        self.ledger.add_reference(_reference("R2", metric="GUIDANCE", at=utc(2026, 11, 1, 0, 30)))  # claim-only: all-scope only
        self.ledger.complete_reference_step(_step())
        self.ledger.add_candidate_label(_candidate_label("C1", candidate.candidate_id))
        self.slot = _slot(earliest=utc(2026, 10, 27, 20, 5))
        self.candidate = candidate

    def _outcomes(self, lock):
        bundle, calendar = _price_bundle()
        screening = screen_candidate(BINDING, self.case_run.case_id, self.candidate)
        return (measure_outcome(
            binding=BINDING, slot=self.slot, case_run=self.case_run, candidate=self.candidate, screening=screening,
            repricing_engine=bundle["engine"], calendar=calendar, label_lock=lock,
            price_acquisition=PriceAcquisitionRecord(BINDING, lock.locked_at + dt.timedelta(days=1), "test", ("ACME", "SPY")),
        ),)

    def _compute(self, **overrides):
        kwargs = dict(binding=BINDING, selected_company_ids=("ACME", "BETA"), slot_records=(self.slot,), unavailabilities=(),
                      case_runs=(self.case_run,), ledger=self.ledger, outcomes=(), window_end=WINDOW_END,
                      calendar=nyse_calendar.nyse_trading_calendar(), computed_at=utc(2027, 7, 10))
        kwargs.update(overrides)
        return compute_corpus_v2_primary_results(**kwargs)

    def test_nothing_is_computed_before_the_label_lock(self) -> None:
        with self.assertRaises(ValueError):
            self._compute()

    def test_nothing_is_computed_before_the_study_close(self) -> None:
        # Not every company is complete, so the study closes 5 sessions after the window end:
        # 2027-06-30 12:00Z -> session 2027-06-30 -> +5 sessions = 2027-07-08 (Jul 5 holiday), 20:00Z.
        closes = study_close_at(calendar=nyse_calendar.nyse_trading_calendar(), selected_company_ids=("ACME", "BETA"),
                                slot_records=(self.slot,), unavailabilities=(), window_end=WINDOW_END)
        self.assertEqual(closes, utc(2027, 7, 8, 20))
        self.ledger.lock(closes - dt.timedelta(seconds=1))
        with self.assertRaises(ValueError):
            self._compute()

    def test_with_every_company_complete_the_study_closes_five_sessions_after_the_last_slot(self) -> None:
        closes = study_close_at(calendar=nyse_calendar.nyse_trading_calendar(), selected_company_ids=("ACME",),
                                slot_records=(self.slot, dataclasses.replace(self.slot, slot_number=2)), unavailabilities=(),
                                window_end=WINDOW_END)
        self.assertEqual(closes, utc(2026, 11, 4, 21))

    def test_primary_figures_are_counts_with_denominators_and_keep_every_company(self) -> None:
        lock = self.ledger.lock(utc(2027, 7, 9))
        results = self._compute(outcomes=self._outcomes(lock))
        self.assertEqual(results.binding, BINDING)
        self.assertEqual(results.overall.in_scope_recall, Ratio(1, 1))
        self.assertEqual(results.overall.all_scope_recall, Ratio(1, 2))
        self.assertEqual(results.overall.screen_precision, Ratio(1, 1))
        self.assertEqual(results.overall.extraction_accuracy, Ratio(1, 1))
        self.assertEqual(dict(results.completeness), {"ACME": CompanyCompleteness.PARTIAL, "BETA": CompanyCompleteness.NO_EVALUABLE_DOCUMENT})
        self.assertEqual(results.companies_selected, 2)
        self.assertEqual(results.per_company["BETA"].document_cases, 0)
        self.assertEqual(results.complete_companies_only.document_cases, 0)
        self.assertEqual(results.outcome_status_counts, {OutcomeStatus.MEASURED.value: 1})
        self.assertIn(RelevanceLabel.RELEVANT_INTERESTING.value, results.repricing_by_label)
        self.assertEqual(results.label_set_hash, lock.label_set_hash)

    def test_inputs_under_another_binding_or_company_are_refused(self) -> None:
        self.ledger.lock(utc(2027, 7, 9))
        with self.assertRaises(ValueError):
            self._compute(slot_records=(dataclasses.replace(self.slot, binding=OTHER_BINDING),))
        with self.assertRaises(ValueError):
            self._compute(selected_company_ids=("BETA",))


class NyseCalendarTests(unittest.TestCase):
    def setUp(self) -> None:
        self.calendar = nyse_calendar.nyse_trading_calendar()

    def test_holidays_are_not_sessions_and_closes_follow_new_york_time(self) -> None:
        self.assertIsNone(self._session(dt.date(2026, 11, 26)))  # Thanksgiving
        self.assertEqual(self.calendar.session_close_at(dt.date(2026, 10, 28)), utc(2026, 10, 28, 20))  # EDT
        self.assertEqual(self.calendar.session_close_at(dt.date(2026, 11, 4)), utc(2026, 11, 4, 21))  # EST
        self.assertEqual(self.calendar.session_close_at(dt.date(2026, 11, 27)), utc(2026, 11, 27, 18))  # 13:00 early close

    def _session(self, day):
        start = dt.datetime.combine(day, dt.time(0, 0), tzinfo=dt.timezone.utc)
        found = self.calendar.first_session_at_or_after(start)
        return found if found == day else None

    def test_coverage_spans_the_whole_window_plus_outcome_horizon(self) -> None:
        self.assertLessEqual(nyse_calendar.COVERAGE_START, dt.date(2026, 10, 3))
        self.assertGreaterEqual(nyse_calendar.COVERAGE_END, dt.date(2027, 9, 30))

    def test_the_frozen_calendar_hash_is_stable(self) -> None:
        self.assertEqual(nyse_calendar.calendar_content_hash(), nyse_calendar.calendar_content_hash())
        self.assertEqual(len(nyse_calendar.calendar_content_hash()), 64)
        self.assertEqual(len(set(nyse_calendar.NYSE_HOLIDAYS)), len(nyse_calendar.NYSE_HOLIDAYS))
        self.assertTrue(all(d.weekday() < 5 for d in nyse_calendar.NYSE_HOLIDAYS + nyse_calendar.NYSE_EARLY_CLOSES))


if __name__ == "__main__":
    unittest.main()
