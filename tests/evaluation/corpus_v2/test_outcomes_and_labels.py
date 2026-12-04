"""Corpus V2 -003 label protocol and outcome measurement: labels first,
one global lock, prices only after it, outcomes at the close of S+5 with
the same-session rule. Invented prices and documents only."""

from __future__ import annotations

import dataclasses
import datetime as dt
import unittest

from investment_engine.evaluation.corpus_v2.availability import SlotRecord, SlotStatus
from investment_engine.evaluation.corpus_v2.cases import record_case_run
from investment_engine.evaluation.corpus_v2.labels import (
    ActionLabel,
    CandidateLabel,
    LabelLedger,
    ReasonCode,
    ReferenceDevelopmentLabel,
    ReferenceDirection,
    ReferenceStepCompleted,
    RelevanceLabel,
    TriState,
)
from investment_engine.evaluation.corpus_v2.nyse_calendar import nyse_trading_calendar
from investment_engine.evaluation.corpus_v2.outcomes import (
    MARKET_BENCHMARK_SECURITY_ID,
    OutcomeStatus,
    PriceAcquisitionRecord,
    measure_outcome,
)
from investment_engine.evaluation.corpus_v2.screening import screen_candidate
from investment_engine.research_timing.timing import EvidenceAvailabilityPrecision

from tests.evaluation.corpus_v2.fixtures import BINDING, OTHER_BINDING, utc
from tests.evaluation.corpus_v2.test_cases_and_screening import T_EVAL, _comparable_sales, _run
from tests.repricing.fixtures import add_price, new_engine_bundle
from tests.categories import EXPERIMENTAL

# Integrity checks on a specific preregistered research record (Corpus V2); see tests/categories.py.
__test_category__ = EXPERIMENTAL

LABELLER = "primary-labeller"
SECOND = "second-labeller"


def _reference(label_id, metric="COMPARABLE_SALES", at=utc(2026, 11, 1), attested=True, supersedes=None, retracted=False,
               labeller=LABELLER, case="CASE-ACME-1"):
    return ReferenceDevelopmentLabel(
        binding=BINDING, label_id=label_id, case_id=case, labeller_id=labeller, metric_type=metric,
        direction=ReferenceDirection.DECREASE, free_text="comp growth slowed", confidence=0.8, recorded_at=at,
        attested_no_outcome_exposure=attested, supersedes_label_id=supersedes, retracted=retracted,
    )


def _step(at=utc(2026, 11, 1, 1), labeller=LABELLER, case="CASE-ACME-1"):
    return ReferenceStepCompleted(BINDING, case, labeller, at, True)


def _candidate_label(label_id, candidate_id, at=utc(2026, 11, 2), relevance=RelevanceLabel.RELEVANT_INTERESTING,
                     attested=True, supersedes=None, labeller=LABELLER, case="CASE-ACME-1"):
    return CandidateLabel(
        binding=BINDING, label_id=label_id, case_id=case, candidate_id=candidate_id, labeller_id=labeller,
        relevance=relevance, action=ActionLabel.WATCH, extraction_correct=TriState.TRUE, comparison_valid=TriState.TRUE,
        reason_codes=(ReasonCode.ECONOMICALLY_SIGNIFICANT,), free_text="", confidence=0.7, recorded_at=at,
        attested_no_outcome_exposure=attested, supersedes_label_id=supersedes,
    )


class LabelLedgerTests(unittest.TestCase):
    def test_the_reference_step_must_be_completed_before_any_candidate_label(self) -> None:
        ledger = LabelLedger(BINDING, primary_labeller_id=LABELLER)
        ledger.add_reference(_reference("R1"))
        with self.assertRaises(ValueError):
            ledger.add_candidate_label(_candidate_label("C1", "CAND-1"))
        ledger.complete_reference_step(_step())
        ledger.add_candidate_label(_candidate_label("C1", "CAND-1"))
        with self.assertRaises(ValueError):  # the reference list is closed; only revisions may follow
            ledger.add_reference(_reference("R2", at=utc(2026, 11, 3)))

    def test_revisions_supersede_and_effective_labels_skip_exposed_records(self) -> None:
        ledger = LabelLedger(BINDING, primary_labeller_id=LABELLER)
        ledger.add_reference(_reference("R1"))
        ledger.complete_reference_step(_step())
        ledger.add_candidate_label(_candidate_label("C1", "CAND-1"))
        ledger.add_candidate_label(_candidate_label("C2", "CAND-1", at=utc(2026, 11, 3), relevance=RelevanceLabel.IRRELEVANT,
                                                    attested=False, supersedes="C1"))
        self.assertIs(ledger.effective_candidate_labels()["CAND-1"].relevance, RelevanceLabel.RELEVANT_INTERESTING)
        self.assertEqual(ledger.exposed_record_count(), 1)
        with self.assertRaises(ValueError):  # C1 is already superseded
            ledger.add_candidate_label(_candidate_label("C3", "CAND-1", at=utc(2026, 11, 4), supersedes="C1"))

    def test_a_reference_development_can_be_retracted_by_revision(self) -> None:
        ledger = LabelLedger(BINDING, primary_labeller_id=LABELLER)
        ledger.add_reference(_reference("R1"))
        ledger.complete_reference_step(_step())
        ledger.add_reference(_reference("R1b", at=utc(2026, 11, 2), supersedes="R1", retracted=True))
        self.assertEqual(ledger.effective_reference_developments("CASE-ACME-1"), ())

    def test_ledger_admission_rules(self) -> None:
        ledger = LabelLedger(BINDING, primary_labeller_id=LABELLER)
        with self.assertRaises(ValueError):  # unregistered labeller
            ledger.add_reference(_reference("R1", labeller="someone-else"))
        with self.assertRaises(ValueError):  # foreign binding
            ledger.add_reference(dataclasses.replace(_reference("R1"), binding=OTHER_BINDING))
        ledger.add_reference(_reference("R1", at=utc(2026, 11, 2)))
        with self.assertRaises(ValueError):  # out of time order
            ledger.add_reference(_reference("R2", at=utc(2026, 11, 1)))
        with self.assertRaises(ValueError):  # duplicate id
            ledger.add_reference(_reference("R1", at=utc(2026, 11, 3)))

    def test_the_lock_hashes_the_label_set_and_closes_it(self) -> None:
        ledger = LabelLedger(BINDING, primary_labeller_id=LABELLER)
        ledger.add_reference(_reference("R1"))
        ledger.complete_reference_step(_step())
        with self.assertRaises(ValueError):  # a lock cannot predate the last label
            ledger.lock(utc(2026, 10, 31))
        lock = ledger.lock(utc(2026, 12, 1))
        self.assertEqual((lock.record_count, lock.binding, len(lock.label_set_hash)), (2, BINDING, 64))
        with self.assertRaises(ValueError):
            ledger.complete_reference_step(_step(at=utc(2026, 12, 2), case="CASE-2"))
        with self.assertRaises(ValueError):
            ledger.lock(utc(2026, 12, 3))

    def test_labels_are_per_labeller_and_never_averaged(self) -> None:
        ledger = LabelLedger(BINDING, primary_labeller_id=LABELLER, second_labeller_id=SECOND)
        ledger.complete_reference_step(_step())
        ledger.complete_reference_step(_step(labeller=SECOND, at=utc(2026, 11, 1, 2)))
        ledger.add_candidate_label(_candidate_label("C1", "CAND-1"))
        ledger.add_candidate_label(_candidate_label("C2", "CAND-1", relevance=RelevanceLabel.IRRELEVANT, labeller=SECOND,
                                                    at=utc(2026, 11, 3)))
        self.assertIs(ledger.effective_candidate_labels()["CAND-1"].relevance, RelevanceLabel.RELEVANT_INTERESTING)
        self.assertIs(ledger.effective_candidate_labels(SECOND)["CAND-1"].relevance, RelevanceLabel.IRRELEVANT)

    def test_label_fields_are_closed(self) -> None:
        with self.assertRaises(ValueError):
            _reference("R1", metric="REVENUE")
        with self.assertRaises(ValueError):
            dataclasses.replace(_candidate_label("C1", "CAND-1"), relevance="RELEVANT_INTERESTING")
        with self.assertRaises(ValueError):
            dataclasses.replace(_candidate_label("C1", "CAND-1"), confidence=1.5)


# --- Outcome measurement ----------------------------------------------------

# Release after the 16:00 EDT (20:00Z) close on Tue 2026-10-27, so S = Wed
# 2026-10-28 and S+5 = Wed 2026-11-04, after the DST change (close 21:00Z).
_SESSIONS = (dt.date(2026, 10, 27), dt.date(2026, 10, 28), dt.date(2026, 10, 29), dt.date(2026, 10, 30),
             dt.date(2026, 11, 2), dt.date(2026, 11, 3), dt.date(2026, 11, 4), dt.date(2026, 11, 5))


def _price_bundle():
    calendar = nyse_trading_calendar()
    bundle = new_engine_bundle(trading_calendar=calendar, market_benchmark_security_id=MARKET_BENCHMARK_SECURITY_ID)
    for index, session in enumerate(_SESSIONS):
        available_at = calendar.session_close_at(session)
        add_price(bundle, f"ACME-{session}", "ACME", session, 100.0 + index, publicly_available_at=available_at)
        add_price(bundle, f"SPY-{session}", "SPY", session, 500.0 + index, publicly_available_at=available_at)
    return bundle, calendar


def _slot(earliest, latest=T_EVAL):
    return SlotRecord(
        binding=BINDING, company_id="ACME", slot_number=1, announcement_id="Q3", edgar_accession="0000000000-26-000003",
        announcement_earliest=earliest, announcement_latest=latest, announcement_precision=EvidenceAvailabilityPrecision.BOUNDED,
        status=SlotStatus.BODY_SELECTED, t_eval=T_EVAL, body_representation_id="EX", body_source_type="SEC_8K_ITEM_2_02_EXHIBIT",
        representation_latest=(("EX", T_EVAL),), recorded_at=utc(2026, 10, 27, 21),
    )


class OutcomeMeasurementTests(unittest.TestCase):
    def setUp(self) -> None:
        engine_run, baseline, target, validated = _run()
        self.case_run = record_case_run(BINDING, engine_run=engine_run, slot_number=1, announcement_id="Q3", target=target,
                                        baselines=(baseline,), validated_by_content_hash=validated, processed_at=utc(2026, 10, 28))
        self.candidate = _comparable_sales(engine_run)
        self.screening = screen_candidate(BINDING, self.case_run.case_id, self.candidate)
        ledger = LabelLedger(BINDING, primary_labeller_id=LABELLER)
        ledger.complete_reference_step(_step())
        self.lock = ledger.lock(utc(2026, 12, 1))
        self.prices = PriceAcquisitionRecord(BINDING, utc(2026, 12, 2), "test price source", ("ACME", "SPY"))
        self.bundle, self.calendar = _price_bundle()

    def _measure(self, slot, **overrides):
        kwargs = dict(binding=BINDING, slot=slot, case_run=self.case_run, candidate=self.candidate, screening=self.screening,
                      repricing_engine=self.bundle["engine"], calendar=self.calendar, label_lock=self.lock,
                      price_acquisition=self.prices)
        kwargs.update(overrides)
        return measure_outcome(**kwargs)

    def test_a_same_session_envelope_is_measured_at_the_close_of_s_plus_5(self) -> None:
        outcome = self._measure(_slot(earliest=utc(2026, 10, 27, 20, 5)))
        self.assertIs(outcome.status, OutcomeStatus.MEASURED)
        self.assertEqual(outcome.event_session, dt.date(2026, 10, 28))
        self.assertEqual(outcome.outcome_as_of, utc(2026, 11, 4, 21))  # 16:00 EST
        self.assertEqual(outcome.anchor_instant, T_EVAL)
        repricing = outcome.event_repricing
        self.assertEqual(repricing.five_day_session_date, dt.date(2026, 11, 4))
        self.assertAlmostEqual(repricing.event_day_return, 101.0 / 100.0 - 1.0)
        self.assertAlmostEqual(repricing.five_day_return, 106.0 / 101.0 - 1.0)
        self.assertEqual(repricing.market_benchmark_security_id, "SPY")
        self.assertIsNotNone(repricing.market_excess_return)
        self.assertEqual(outcome.label_set_hash, self.lock.label_set_hash)

    def test_an_envelope_spanning_a_close_is_kept_without_a_vector(self) -> None:
        outcome = self._measure(_slot(earliest=utc(2026, 10, 27, 19, 55)))  # before the 20:00Z close
        self.assertIs(outcome.status, OutcomeStatus.EVENT_SESSION_AMBIGUOUS)
        self.assertIsNone(outcome.event_repricing)

    def test_prices_acquired_before_the_label_lock_are_refused(self) -> None:
        early = PriceAcquisitionRecord(BINDING, utc(2026, 12, 1), "test price source", ("ACME",))
        with self.assertRaises(ValueError):
            self._measure(_slot(earliest=utc(2026, 10, 27, 20, 5)), price_acquisition=early)

    def test_only_screened_in_changes_are_measured(self) -> None:
        unknown = dataclasses.replace(self.screening, disposition=type(self.screening.disposition).SCREENING_UNKNOWN)
        with self.assertRaises(ValueError):
            self._measure(_slot(earliest=utc(2026, 10, 27, 20, 5)), screening=unknown)

    def test_the_candidate_must_come_from_the_slots_own_body(self) -> None:
        foreign = dataclasses.replace(self.candidate, current_state=dataclasses.replace(self.candidate.current_state, source_id="OTHER"))
        with self.assertRaises(ValueError):
            self._measure(_slot(earliest=utc(2026, 10, 27, 20, 5)), candidate=foreign)
        with self.assertRaises(ValueError):
            self._measure(dataclasses.replace(_slot(earliest=utc(2026, 10, 27, 20, 5)), announcement_id="Q4"))

    def test_every_input_must_share_the_binding(self) -> None:
        with self.assertRaises(ValueError):
            self._measure(_slot(earliest=utc(2026, 10, 27, 20, 5)), binding=OTHER_BINDING)


if __name__ == "__main__":
    unittest.main()
