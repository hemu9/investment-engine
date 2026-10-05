"""The Corpus V2 label protocol and outcome measurement:

- labels first, then one global lock;
- prices only after the lock, and only through a sealed acquisition bundle
  derived from captures (-004 F6);
- outcomes at the close of S+5, with the same-session rule.

Invented prices and documents only."""

from __future__ import annotations

import dataclasses
import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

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
from investment_engine.evaluation.corpus_v2.outcomes import OutcomeStatus, measure_outcome
from investment_engine.evaluation.corpus_v2.prices import (
    PriceAcquisitionBundle,
    bundle_from_captures,
    capture_price_series,
)
from investment_engine.evaluation.corpus_v2.records import RecordStore
from investment_engine.evaluation.corpus_v2.acquisition.transport import TransportResponse
from investment_engine.evaluation.corpus_v2.screening import screen_candidate
from investment_engine.research_timing.timing import EvidenceAvailabilityPrecision

from tests.evaluation.corpus_v2.fixtures import BINDING, OTHER_BINDING, TEST_RUNTIME, utc
from tests.evaluation.corpus_v2.test_cases_and_screening import T_EVAL, _comparable_sales, _run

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
LOCKED_AT = utc(2026, 12, 1)


def _chart(base):
    timestamps = [int(dt.datetime.combine(d, dt.time(14, 30), tzinfo=dt.timezone.utc).timestamp()) for d in _SESSIONS]
    return json.dumps({"chart": {"result": [{"timestamp": timestamps, "indicators": {"quote": [
        {"close": [base + i for i in range(len(_SESSIONS))]}]}}], "error": None}}).encode()


class PriceTransport:
    def __init__(self, retrieved_at):
        self.retrieved_at = retrieved_at

    def get(self, url):
        base = 500.0 if "/SPY?" in url else 100.0
        return TransportResponse(url=url, status=200, headers=(("content-type", "application/json"),), body=_chart(base),
                                 retrieved_at=self.retrieved_at)


def _slot(earliest, latest=T_EVAL):
    return SlotRecord(
        binding=BINDING, company_id="ACME", slot_number=1, announcement_id="Q3", edgar_accession="0000000000-26-000003",
        announcement_earliest=earliest, announcement_latest=latest, announcement_precision=EvidenceAvailabilityPrecision.BOUNDED,
        status=SlotStatus.BODY_SELECTED, t_eval=T_EVAL, body_representation_id="EX", body_source_type="SEC_8K_ITEM_2_02_EXHIBIT",
        representation_latest=(("EX", T_EVAL),), recorded_at=utc(2026, 10, 27, 21),
    )


def _lock():
    ledger = LabelLedger(BINDING, primary_labeller_id=LABELLER)
    ledger.complete_reference_step(_step())
    return ledger.lock(LOCKED_AT)


def _bundle(store, lock, retrieved_at=utc(2026, 12, 2)):
    transport = PriceTransport(retrieved_at)
    captures = [
        (security, capture_price_series(binding=lock.binding, label_lock=lock, store=store, transport=transport,
                                        security_id=security, ticker=security, period1=1, period2=2))
        for security in ("ACME", "SPY")
    ]
    return bundle_from_captures(binding=lock.binding, label_lock=lock, store=store, captures=captures,
                                split_history_verified={"ACME": True, "SPY": True}, calendar=nyse_trading_calendar())


class OutcomeMeasurementTests(unittest.TestCase):
    def setUp(self) -> None:
        engine_run, *_ = _run()
        self.case_run = record_case_run(engine_run=engine_run, slot_number=1, announcement_id="Q3",
                                        processed_at=utc(2026, 10, 28), runtime=TEST_RUNTIME)
        self.candidate = _comparable_sales(engine_run)
        self.screening = screen_candidate(BINDING, self.case_run.case_id, self.candidate)
        self.lock = _lock()
        self._directory = tempfile.TemporaryDirectory()
        self.addCleanup(self._directory.cleanup)
        self.store = RecordStore(Path(self._directory.name))
        self.prices = _bundle(self.store, self.lock)
        self.calendar = nyse_trading_calendar()

    def _measure(self, slot, **overrides):
        kwargs = dict(binding=BINDING, slot=slot, case_run=self.case_run, candidate=self.candidate, screening=self.screening,
                      calendar=self.calendar, label_lock=self.lock, prices=self.prices, runtime=TEST_RUNTIME)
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
        self.assertEqual(outcome.price_bundle_hash, self.prices.bundle_hash)
        bundle_ids = {r.observation_id for r in self.prices.observations}
        self.assertTrue(outcome.visible_price_observation_ids)
        self.assertTrue(set(outcome.visible_price_observation_ids) <= bundle_ids)

    def test_an_envelope_spanning_a_close_is_kept_without_a_vector(self) -> None:
        outcome = self._measure(_slot(earliest=utc(2026, 10, 27, 19, 55)))  # before the 20:00Z close
        self.assertIs(outcome.status, OutcomeStatus.EVENT_SESSION_AMBIGUOUS)
        self.assertIsNone(outcome.event_repricing)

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


class PriceAcquisitionTests(unittest.TestCase):
    """F6: every price used was demonstrably ingested after the label lock."""

    def setUp(self) -> None:
        self._directory = tempfile.TemporaryDirectory()
        self.addCleanup(self._directory.cleanup)
        self.store = RecordStore(Path(self._directory.name))
        self.lock = _lock()

    def test_prices_preloaded_before_the_lock_are_refused_whatever_the_acquisition_record_claims(self) -> None:
        # The series was really fetched before the lock; nothing later can re-date it.
        with self.assertRaisesRegex(ValueError, "preloaded prices are never used"):
            _bundle(self.store, self.lock, retrieved_at=utc(2026, 11, 30))
        bundle = _bundle(self.store, self.lock)
        early = dataclasses.replace(bundle.observations[0], ingested_at=utc(2026, 11, 30), recorded_at=utc(2026, 11, 30))
        with self.assertRaisesRegex(ValueError, "not after the label lock"):
            dataclasses.replace(bundle, observations=(early, *bundle.observations[1:]))  # a later acquisition record does not help
        with self.assertRaises(ValueError):
            dataclasses.replace(bundle, acquisition=dataclasses.replace(bundle.acquisition, acquired_at=utc(2026, 11, 30)))

    def test_a_bundle_cannot_be_hand_built_and_no_engine_can_be_supplied(self) -> None:
        bundle = _bundle(self.store, self.lock)
        with self.assertRaises(ValueError):
            PriceAcquisitionBundle(**{f.name: getattr(bundle, f.name) for f in dataclasses.fields(bundle) if f.name != "issued_by"})
        engine_run, *_ = _run()
        case_run = record_case_run(engine_run=engine_run, slot_number=1, announcement_id="Q3", processed_at=utc(2026, 10, 28),
                                   runtime=TEST_RUNTIME)
        candidate = _comparable_sales(engine_run)
        with self.assertRaises(TypeError):
            measure_outcome(binding=BINDING, slot=_slot(earliest=utc(2026, 10, 27, 20, 5)), case_run=case_run, candidate=candidate,
                            screening=screen_candidate(BINDING, case_run.case_id, candidate), calendar=nyse_trading_calendar(),
                            label_lock=self.lock, prices=bundle, runtime=TEST_RUNTIME, repricing_engine=object())

    def test_the_bundle_is_sealed_against_later_additions(self) -> None:
        bundle = _bundle(self.store, self.lock)
        with self.assertRaises(ValueError):
            bundle.repricing_engine._prices.add(None)
        from investment_engine.repricing import PriceAdjustmentBasis, PriceObservation
        inner = bundle._prices._inner  # simulate tampering with the private repository
        some = inner.get(bundle.observations[0].observation_id)
        inner._by_id["SMUGGLED"] = dataclasses.replace(some, observation_id="SMUGGLED", adjustment_basis=PriceAdjustmentBasis.SPLIT_ADJUSTED_ONLY)
        with self.assertRaisesRegex(ValueError, "no longer holds exactly"):
            bundle.repricing_engine

    def test_a_bundle_belongs_to_one_label_lock(self) -> None:
        bundle = _bundle(self.store, self.lock)
        other_ledger = LabelLedger(BINDING, primary_labeller_id=LABELLER)
        other_lock = other_ledger.lock(utc(2026, 12, 1, 1))
        engine_run, *_ = _run()
        case_run = record_case_run(engine_run=engine_run, slot_number=1, announcement_id="Q3", processed_at=utc(2026, 10, 28),
                                   runtime=TEST_RUNTIME)
        candidate = _comparable_sales(engine_run)
        with self.assertRaisesRegex(ValueError, "different label lock"):
            measure_outcome(binding=BINDING, slot=_slot(earliest=utc(2026, 10, 27, 20, 5)), case_run=case_run, candidate=candidate,
                            screening=screen_candidate(BINDING, case_run.case_id, candidate), calendar=nyse_trading_calendar(),
                            label_lock=other_lock, prices=bundle, runtime=TEST_RUNTIME)

    def test_every_observation_is_traceable_to_a_capture_after_the_lock(self) -> None:
        bundle = _bundle(self.store, self.lock)
        self.assertEqual(len(bundle.observations), 2 * len(_SESSIONS))
        for ref in bundle.observations:
            self.assertGreater(ref.ingested_at, LOCKED_AT)
            self.assertIn(ref.capture_record_hash, bundle.capture_record_hashes)
        self.assertGreater(bundle.acquisition.acquired_at, LOCKED_AT)


if __name__ == "__main__":
    unittest.main()
