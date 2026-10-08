"""The persisted canonical primary study (-004 A1-A6), end to end and under
attack.

One invented study runs once, through the whole primary chain:

    acquisition -> extraction -> CASE_RUN -> labels and LABEL_LOCK
    -> prices -> OUTCOME -> PRIMARY_RESULTS

It has one company, ACME, and two slots in a past window. Slot 1 is released
before the open, so its outcome is MEASURED. Slot 2 is released after the
close, so its outcome is EVENT_SESSION_AMBIGUOUS. The canonical history is
snapshotted after each stage. Every adversarial test forks the stage it
needs into a canonical repository of its own.

The frozen study frame, acquisition plan and price plan are replaced by
invented ones for ACME. The network is faked under the frozen transport and
the frozen provider's SDK client. Every check runs as in production."""

from __future__ import annotations

import dataclasses
import datetime as dt
import inspect
import json
import subprocess
import unittest
from unittest import mock

from investment_engine.evaluation.corpus_v2 import analysis as analysis_module
from investment_engine.evaluation.corpus_v2 import labels as labels_module
from investment_engine.evaluation.corpus_v2 import outcomes as outcomes_module
from investment_engine.evaluation.corpus_v2 import preregistration_004 as p4
from investment_engine.evaluation.corpus_v2 import primary_case as primary_case_module
from investment_engine.evaluation.corpus_v2.acquisition.collector import (
    AcquisitionPlan,
    acquired_case_documents,
    capture_bodies,
    capture_metadata,
    load_slots,
    record_baseline_selection,
    record_slots,
    record_unavailability,
)
from investment_engine.evaluation.corpus_v2.acquisition.transport import TransportResponse
from investment_engine.evaluation.corpus_v2.analysis import (
    CorpusV2PrimaryResults,
    compute_corpus_v2_primary_results,
    compute_primary_results,
    results_stream,
)
from investment_engine.evaluation.corpus_v2.availability import UnavailabilityReason
from investment_engine.evaluation.corpus_v2.cases import CorpusV2CaseRun
from investment_engine.evaluation.corpus_v2.extraction import primary_extract_document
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
    canonical_labels,
    label_stream,
    lock_primary_labels,
    record_primary_label,
    register_second_labeller,
)
from investment_engine.evaluation.corpus_v2.nyse_calendar import nyse_trading_calendar
from investment_engine.evaluation.corpus_v2.outcomes import (
    CorpusV2OutcomeMeasurement,
    measure_primary_outcomes,
    outcome_stream,
    read_primary_outcomes,
)
from investment_engine.evaluation.corpus_v2.prices import (
    PrimaryPricePlan,
    acquire_primary_prices,
    capture_price_series,
    derive_price_window,
    primary_price_bundle,
)
from investment_engine.evaluation.corpus_v2.primary_case import (
    PrimaryCaseRun,
    case_stream,
    read_primary_case_run,
    run_primary_case,
)
from investment_engine.evaluation.corpus_v2.primary_records import PrimaryRecordError, append_primary_record
from investment_engine.evaluation.corpus_v2.primary_study import canonical_study
from investment_engine.evaluation.corpus_v2.records import RecordDestinationError, RecordStore

from tests.evaluation.corpus_v2.acquisition_fixtures import CIK, FakeEdgarTransport, Filing
from tests.evaluation.corpus_v2.fixtures import utc
from tests.evaluation.corpus_v2.git_fixtures import BRANCH
from tests.evaluation.corpus_v2.primary_fixtures import VerifiedPrimary, frozen_provider_stub, network
from tests.evaluation.corpus_v2.test_primary_path import items_for

WINDOW_START, WINDOW_END = utc(2026, 1, 5, 12), utc(2026, 6, 1, 12)
FRAME = p4.StudyFrame(company_ids=("ACME",), window_start=WINDOW_START, window_end=WINDOW_END)
PLAN = AcquisitionPlan(company_id="ACME", issuer_cik=CIK, window_start=WINDOW_START, window_end=WINDOW_END)
STAGES = ("extracted", "cases", "locked", "priced", "measured", "final")


def study_filings() -> list[Filing]:
    def filing(accession, filed, accepted, quarter, value):
        return Filing(accession, "8-K", filed, accepted, ("2.02", "9.01"),
                      body=f"ACME REPORTS {quarter} RESULTS. Comparable sales increased {value}% in the quarter.")

    return [
        filing("0001000001-25-000004", dt.date(2025, 4, 29), "2025-04-29 16:30:05", "FIRST QUARTER", "6.1"),
        filing("0001000001-25-000007", dt.date(2025, 7, 29), "2025-07-29 16:30:05", "SECOND QUARTER", "5.7"),
        filing("0001000001-25-000012", dt.date(2025, 10, 28), "2025-10-28 16:30:05", "THIRD QUARTER", "3.8"),
        filing("0001000001-26-000002", dt.date(2026, 1, 27), "2026-01-27 08:00:05", "FOURTH QUARTER", "4.4"),  # before the open
        filing("0001000001-26-000004", dt.date(2026, 4, 28), "2026-04-28 16:30:05", "FIRST QUARTER", "2.9"),  # after the close
    ]


def _price_plan(calendar) -> PrimaryPricePlan:
    window = derive_price_window(window_start=WINDOW_START, window_end=WINDOW_END, calendar=calendar, horizon_sessions=5)
    return PrimaryPricePlan(securities=("ACME", "SPY"), tickers=(("ACME", "ACME"), ("SPY", "SPY")), window=window)


class StudyPrices:
    """Invented daily closes for every session of the frozen request window,
    and split evidence (no split) through the latest session closed now."""

    def __init__(self, calendar, plan: PrimaryPricePlan) -> None:
        self.calendar, self.plan = calendar, plan

    def _sessions(self, first: dt.date, last: dt.date) -> list[dt.date]:
        days, day = [], first
        while day is not None and day <= last:
            days.append(day)
            day = self.calendar.session_offset(day, 1)
        return days

    def __call__(self, url: str) -> TransportResponse:
        ticker = url.split("/chart/", 1)[1].split("?", 1)[0]
        if "events=split" in url:
            last = self.calendar.session_before(self.calendar.first_session_at_or_after(dt.datetime.now(dt.timezone.utc)))
            days = self._sessions(self.plan.window.first_session, last)
        else:
            days = self._sessions(self.plan.window.first_session, self.plan.window.last_session)
        base, step = (500.0, 0.25) if ticker == "SPY" else (100.0, 0.5)
        chart = {"meta": {"symbol": ticker},
                 "timestamp": [int(dt.datetime.combine(d, dt.time(15), tzinfo=dt.timezone.utc).timestamp()) for d in days],
                 "indicators": {"quote": [{"close": [base + step * i for i in range(len(days))]}]}}
        return TransportResponse(url=url, status=200, headers=(("content-type", "application/json"),),
                                 body=json.dumps({"chart": {"result": [chart], "error": None}}).encode(),
                                 retrieved_at=dt.datetime.now(dt.timezone.utc))


def _labels(binding, case_1: PrimaryCaseRun, case_2: PrimaryCaseRun):
    now = dt.datetime.now(dt.timezone.utc)
    (in_1,) = case_1.benchmark_a.screened_in_candidate_ids
    (in_2,) = case_2.benchmark_a.screened_in_candidate_ids

    def candidate(label_id, case, candidate_id, relevance):
        return CandidateLabel(
            binding=binding, label_id=label_id, case_id=case.case_id, candidate_id=candidate_id, labeller_id="hemu9",
            relevance=relevance, action=ActionLabel.WATCH, extraction_correct=TriState.TRUE, comparison_valid=TriState.TRUE,
            reason_codes=(ReasonCode.ECONOMICALLY_SIGNIFICANT,), free_text="", confidence=0.7, recorded_at=now,
            attested_no_outcome_exposure=True,
        )

    return (
        ReferenceDevelopmentLabel(binding=binding, label_id="REF-1", case_id=case_1.case_id, labeller_id="hemu9",
                                  metric_type="COMPARABLE_SALES", direction=ReferenceDirection.INCREASE, free_text="comps up",
                                  confidence=0.8, recorded_at=now, attested_no_outcome_exposure=True),
        ReferenceStepCompleted(binding, case_1.case_id, "hemu9", now, True),
        candidate("CAND-1", case_1, in_1, RelevanceLabel.RELEVANT_INTERESTING),
        ReferenceStepCompleted(binding, case_2.case_id, "hemu9", now, True),
        candidate("CAND-2", case_2, in_2, RelevanceLabel.RELEVANT_NOT_INTERESTING),
    )


class _CanonicalStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.primary = VerifiedPrimary().__enter__()
        cls.addClassCleanup(cls.primary.__exit__, None, None, None)
        cls.binding = cls.primary.binding
        cls.calendar = nyse_trading_calendar()
        cls.price_plan = _price_plan(cls.calendar)
        cls.enterClassContext(mock.patch.object(p4, "study_frame", lambda: FRAME))
        cls.enterClassContext(mock.patch.object(p4, "acquisition_plans", lambda: {"ACME": PLAN}))
        cls.enterClassContext(mock.patch.object(p4, "price_plan", lambda: cls.price_plan))
        cls.snapshots = {}
        store = cls.primary.durable_store("study")
        cls._run(store)

    @classmethod
    def _snapshot(cls, stage: str) -> None:
        path = cls.primary.git.root / f"snapshot-{stage}.git"
        subprocess.run(["git", "clone", "-q", "--bare", str(cls.primary.canonical), str(path)], check=True)
        cls.snapshots[stage] = path

    @classmethod
    def _run(cls, store: RecordStore) -> None:
        binding = cls.binding
        with network(FakeEdgarTransport(study_filings(), now=utc(2026, 10, 5)).get):
            capture_metadata(binding=binding, plan=PLAN, store=store)
            record_slots(binding=binding, plan=PLAN, store=store, recorded_at=dt.datetime.now(dt.timezone.utc))
            for slot_number in sorted(load_slots(store, "ACME", binding)):
                record_baseline_selection(binding=binding, plan=PLAN, store=store, slot_number=slot_number)
            capture_bodies(binding=binding, plan=PLAN, store=store)
        with frozen_provider_stub(items_for):
            for slot_number in (1, 2):
                acquired = acquired_case_documents(binding=binding, store=store, company_id="ACME", slot_number=slot_number)
                for document in (acquired.target.document, *(b.document for b in acquired.baselines)):
                    primary_extract_document(binding=binding, document_text=document.text, store=store)
        cls._snapshot("extracted")
        cls.case_1 = run_primary_case(binding=binding, store=store, company_id="ACME", slot_number=1)
        cls.case_2 = run_primary_case(binding=binding, store=store, company_id="ACME", slot_number=2)
        cls._snapshot("cases")
        for label in _labels(binding, cls.case_1, cls.case_2):
            record_primary_label(binding=binding, store=store, label=label)
        lock_primary_labels(binding=binding, store=store)
        cls._snapshot("locked")
        with network(StudyPrices(cls.calendar, cls.price_plan)):
            acquire_primary_prices(binding=binding, store=store)
        cls._snapshot("priced")
        for slot_number in (1, 2):
            measure_primary_outcomes(binding=binding, store=store, company_id="ACME", slot_number=slot_number)
        cls._snapshot("measured")
        cls.results = compute_primary_results(binding=binding, store=store)
        cls._snapshot("final")

    def fork(self, stage: str, name: str = "fork") -> RecordStore:
        """A clone of a new canonical repository holding the study as it was at `stage`."""
        remote = self.primary.git.root / f"fork-{self._testMethodName}-{name}.git"
        subprocess.run(["git", "clone", "-q", "--bare", str(self.snapshots[stage]), str(remote)], check=True)
        self.primary.canonical = remote
        return self.primary.clone(f"fork-{self._testMethodName}-{name}-clone", remote=remote)

    def second_clone(self, name: str = "second") -> RecordStore:
        return self.primary.clone(f"{self._testMethodName}-{name}", remote=self.primary.canonical)

    def forge(self, store: RecordStore, module, namespace: str, stream: str, kind: str, payload: dict):
        """A forgery through the owning module's own writer, published to the canonical repository."""
        with store.lease(stream):
            record = append_primary_record(store, self.binding, stream, kind, payload, namespace=namespace,
                                           capability=module._CAPABILITY)
            store.publish("forged")
        return record

    def case_payload(self, store: RecordStore, slot_number: int) -> tuple[dict, dict]:
        records = store.records(case_stream(self.binding, "ACME", slot_number))
        return ({k: v for k, v in records[0].payload.items() if k != "binding"},
                {k: v for k, v in records[1].payload.items() if k != "binding"})


class PrimaryStudyTests(_CanonicalStudy):
    def test_the_study_reaches_its_one_canonical_result(self):
        results = self.results
        self.assertEqual(results.payload["company_ids"], ["ACME"])
        self.assertEqual(results.payload["completeness"], {"ACME": "COMPLETE"})
        self.assertEqual(results.payload["outcome_status_counts"], {"MEASURED": 1, "EVENT_SESSION_AMBIGUOUS": 1})
        overall = results.overall
        self.assertEqual((overall.document_cases, str(overall.in_scope_recall), str(overall.screen_precision),
                          str(overall.extraction_accuracy)), (2, "1/1", "1/2", "2/2"))
        self.assertEqual(set(results.payload["repricing_by_label"]), {"RELEVANT_INTERESTING"})
        self.assertEqual(results.payload["exposed_label_records"], 0)
        inputs = results.payload["inputs"]
        self.assertEqual(sorted(inputs["case_run_record_hashes"]), sorted([self.case_1.record_hash, self.case_2.record_hash]))
        self.assertEqual(len(inputs["outcome_record_hashes"]), 2)

    def test_a_fresh_second_clone_reconstructs_the_same_results_without_llm_calls_or_selection(self):
        store = self.fork("final")
        fresh = self.second_clone("fresh")
        with frozen_provider_stub(items_for) as stub, network(lambda url: self.fail(f"a request was made: {url}")):
            again = compute_primary_results(binding=self.binding, store=fresh)
        self.assertEqual(stub.calls, 0)
        self.assertEqual((again.record_hash, dict(again.substantive)), (self.results.record_hash, dict(self.results.substantive)))
        self.assertEqual(len(fresh.records(results_stream(self.binding))), 1)  # replayed, never recorded twice
        self.assertIsNotNone(store)

    def test_the_primary_analysis_takes_only_the_binding_and_the_store(self):
        self.assertEqual(set(inspect.signature(compute_primary_results).parameters), {"binding", "store"})
        for name in ("selected_company_ids", "slot_records", "unavailabilities", "case_runs", "ledger", "outcomes",
                     "window_end", "calendar", "computed_at", "runtime"):
            with self.subTest(caller_input=name), self.assertRaises(TypeError):
                compute_primary_results(binding=self.binding, store=self.fork("final", name), **{name: None})
        with self.assertRaisesRegex(ValueError, "only by compute_primary_results"):
            compute_corpus_v2_primary_results(
                binding=self.binding, selected_company_ids=["ACME"], slot_records=[], unavailabilities=[], case_runs=[],
                ledger=LabelLedger(self.binding, primary_labeller_id="hemu9"), outcomes=[], window_end=WINDOW_END,
                calendar=self.calendar, computed_at=dt.datetime.now(dt.timezone.utc), runtime=None,
            )

    def test_caller_built_primary_objects_are_refused(self):
        fabricated = {
            "a CASE_RUN object": (PrimaryCaseRun, "issued only by primary_case"),
            "a legacy case run": (CorpusV2CaseRun, "exists only as its canonical CASE_RUN"),
            "an outcome object": (outcomes_module.PrimaryOutcome, "issued only by outcomes"),
            "a legacy outcome": (CorpusV2OutcomeMeasurement, "exists only as its canonical OUTCOME"),
            "a results object": (analysis_module.PrimaryResults, "issued only by compute_primary_results"),
            "legacy results": (CorpusV2PrimaryResults, "exist only as the canonical PRIMARY_RESULTS"),
            "canonical labels": (labels_module.CanonicalLabels, "issued only by canonical_labels"),
        }
        for name, (cls, reason) in fabricated.items():
            with self.subTest(fabricated=name), self.assertRaisesRegex(ValueError, reason):
                kwargs = {f.name: None for f in dataclasses.fields(cls) if f.default is dataclasses.MISSING
                          and f.default_factory is dataclasses.MISSING}
                cls(**{**kwargs, "binding": self.binding})

    def test_an_omitted_real_case_is_refused(self):
        store = self.fork("extracted")
        run_primary_case(binding=self.binding, store=store, company_id="ACME", slot_number=1)  # slot 2 is never run
        with self.assertRaisesRegex(PrimaryRecordError, "without a canonical CASE_RUN"):
            lock_primary_labels(binding=self.binding, store=store)
        with self.assertRaisesRegex(PrimaryRecordError, "slot 2 is evaluable but has no canonical CASE_RUN"):
            compute_primary_results(binding=self.binding, store=store)

    def test_an_extra_or_duplicate_case_is_refused(self):
        store = self.fork("final", "extra")
        started, run = self.case_payload(store, 1)
        for stream in (case_stream(self.binding, "ACME", 3), case_stream(self.binding, "OTHER", 1)):
            self.forge(store, primary_case_module, "cases", stream, "CASE_STARTED", started)
        with self.assertRaisesRegex(PrimaryRecordError, "not an evaluable selected slot"):
            compute_primary_results(binding=self.binding, store=store)
        store = self.fork("final", "duplicate")
        started, run = self.case_payload(store, 1)
        self.forge(store, primary_case_module, "cases", case_stream(self.binding, "ACME", 1), "CASE_RUN", run)
        with self.assertRaisesRegex(PrimaryRecordError, "at most one CASE_RUN"):
            compute_primary_results(binding=self.binding, store=store)
        with self.assertRaisesRegex(PrimaryRecordError, "at most one CASE_RUN"):
            run_primary_case(binding=self.binding, store=store, company_id="ACME", slot_number=1)

    def test_a_fabricated_or_modified_screening_is_refused(self):
        genuine = self.fork("cases", "genuine")
        started, run = self.case_payload(genuine, 1)
        flipped = [dict(s, disposition="SCREENED_OUT", reason="UNCHANGED") for s in run["screenings"]]
        cases = {
            "a flipped disposition": dict(run, screenings=flipped),
            "a screening of a candidate that is not there": dict(run, screenings=run["screenings"] + [
                dict(run["screenings"][0], candidate_id="FABRICATED-1")]),
            "a Benchmark A that is not the screen's": dict(run, benchmark_a={"screened_in": [], "screened_out": [],
                                                                            "screening_unknown": []}),
        }
        for index, (name, forged) in enumerate(cases.items()):
            with self.subTest(forgery=name):
                store = self.fork("extracted", f"screening-{index}")
                stream = case_stream(self.binding, "ACME", 1)
                started_record = self.forge(store, primary_case_module, "cases", stream, "CASE_STARTED", started)
                self.forge(store, primary_case_module, "cases", stream, "CASE_RUN",
                           dict(forged, case_started_record_hash=started_record.record_hash))
                with self.assertRaisesRegex(PrimaryRecordError, "not the frozen screen|not that of its screenings"):
                    read_primary_case_run(binding=self.binding, store=store, company_id="ACME", slot_number=1)

    def test_a_case_run_naming_another_announcement_or_cutoff_is_refused(self):
        genuine = self.fork("cases", "genuine")
        started, run = self.case_payload(genuine, 1)
        _, other = self.case_payload(genuine, 2)
        cases = {
            "another slot's announcement": dict(run, announcement_id=other["announcement_id"]),
            "another slot's cutoff": dict(run, t_eval=other["t_eval"]),
        }
        for index, (name, forged) in enumerate(cases.items()):
            with self.subTest(forgery=name):
                store = self.fork("extracted", f"chain-{index}")
                stream = case_stream(self.binding, "ACME", 1)
                started_record = self.forge(store, primary_case_module, "cases", stream, "CASE_STARTED", started)
                self.forge(store, primary_case_module, "cases", stream, "CASE_RUN",
                           dict(forged, case_started_record_hash=started_record.record_hash))
                run_primary_case(binding=self.binding, store=store, company_id="ACME", slot_number=2)
                with self.assertRaisesRegex(PrimaryRecordError, "does not name its canonical announcement, cutoff and target"):
                    compute_primary_results(binding=self.binding, store=store)

    def test_a_slot_recorded_unavailable_is_never_given_a_case(self):
        store = self.fork("extracted")
        record_unavailability(binding=self.binding, store=store, company_id="ACME", slot_number=2,
                              reason=UnavailabilityReason.TEXT_CORRUPT, evidence="converted text is corrupt",
                              recorded_at=dt.datetime.now(dt.timezone.utc))
        self.assertEqual(canonical_study(self.binding, store).evaluable, (("ACME", 1),))
        with self.assertRaisesRegex(PrimaryRecordError, "recorded UNAVAILABLE"):
            run_primary_case(binding=self.binding, store=store, company_id="ACME", slot_number=2)
        self.assertEqual(store.records(case_stream(self.binding, "ACME", 2)), ())  # nothing that would block the analysis

    def test_caller_built_label_ledgers_and_locks_and_post_lock_labels_are_refused(self):
        store = self.fork("locked")
        late = ReferenceStepCompleted(self.binding, self.case_1.case_id, "hemu9", dt.datetime.now(dt.timezone.utc), True)
        with self.assertRaisesRegex(PrimaryRecordError, "locked; no label can be added"):
            record_primary_label(binding=self.binding, store=store, label=late)
        caller_lock = LabelLedger(self.binding, primary_labeller_id="hemu9").lock(dt.datetime.now(dt.timezone.utc))
        with self.assertRaisesRegex(ValueError, "takes no label_lock"):
            capture_price_series(binding=self.binding, store=store, security_id="ACME", label_lock=caller_lock)
        payload = labels_module._label_payload(dataclasses.replace(late, case_id=self.case_2.case_id))
        self.forge(store, labels_module, "labels", label_stream(self.binding), "REFERENCE_STEP_COMPLETED", payload)
        with self.assertRaisesRegex(PrimaryRecordError, "follows the LABEL_LOCK"):
            canonical_labels(self.binding, store)
        with self.assertRaisesRegex(PrimaryRecordError, "follows the LABEL_LOCK"):
            compute_primary_results(binding=self.binding, store=store)
        store = self.fork("cases", "wrong-lock")
        self.forge(store, labels_module, "labels", label_stream(self.binding), "LABEL_LOCK", {
            "locked_at": caller_lock.locked_at.isoformat(), "label_set_hash": "0" * 64, "record_count": 0,
        })
        with self.assertRaisesRegex(PrimaryRecordError, "does not commit to the persisted label set"):
            canonical_labels(self.binding, store)

    def test_labels_must_name_canonical_cases_and_candidates(self):
        store = self.fork("cases")
        now = dt.datetime.now(dt.timezone.utc)
        for name, label, reason in (
            ("a case that does not exist", ReferenceStepCompleted(self.binding, f"{self.binding.preregistration_id}/ACME/slot-3",
                                                                  "hemu9", now, True), "no canonical CASE_RUN"),
            ("a candidate that is not the case's", CandidateLabel(
                binding=self.binding, label_id="X", case_id=self.case_1.case_id, candidate_id="FABRICATED-1", labeller_id="hemu9",
                relevance=RelevanceLabel.IRRELEVANT, action=ActionLabel.REJECT, extraction_correct=TriState.TRUE,
                comparison_valid=TriState.TRUE, reason_codes=(), free_text="", confidence=0.5, recorded_at=now,
                attested_no_outcome_exposure=True), "not a candidate of"),
        ):
            with self.subTest(label=name), self.assertRaisesRegex(PrimaryRecordError, reason):
                record_primary_label(binding=self.binding, store=store, label=label)

    def test_a_fabricated_omitted_or_duplicate_outcome_is_refused(self):
        genuine = self.fork("measured", "genuine")
        (outcome_1,) = read_primary_outcomes(binding=self.binding, store=genuine, company_id="ACME", slot_number=1).values()
        measured = {k: v for k, v in genuine.records(outcome_stream(self.binding, "ACME", 1))[0].payload.items() if k != "binding"}
        fabricated = dict(measured, event_repricing=dict(measured["event_repricing"], five_day_return=0.5))
        store = self.fork("priced", "fabricated")
        self.forge(store, outcomes_module, "outcomes", outcome_stream(self.binding, "ACME", 1), "OUTCOME", fabricated)
        measure_primary_outcomes(binding=self.binding, store=store, company_id="ACME", slot_number=2)
        with self.assertRaisesRegex(PrimaryRecordError, "is not the measurement the canonical records give"):
            compute_primary_results(binding=self.binding, store=store)
        store = self.fork("priced", "omitted")
        measure_primary_outcomes(binding=self.binding, store=store, company_id="ACME", slot_number=2)  # slot 1 never measured
        with self.assertRaisesRegex(PrimaryRecordError, "without a canonical OUTCOME"):
            compute_primary_results(binding=self.binding, store=store)
        store = self.fork("measured", "duplicate")
        self.forge(store, outcomes_module, "outcomes", outcome_stream(self.binding, "ACME", 1), "OUTCOME", measured)
        with self.assertRaisesRegex(PrimaryRecordError, "duplicate"):
            compute_primary_results(binding=self.binding, store=store)
        self.assertEqual(outcome_1.status.value, "MEASURED")

    def test_an_outcome_with_another_slots_timing_or_another_case_or_candidate_is_refused(self):
        genuine = self.fork("measured", "genuine")
        measured_1 = {k: v for k, v in genuine.records(outcome_stream(self.binding, "ACME", 1))[0].payload.items() if k != "binding"}
        measured_2 = {k: v for k, v in genuine.records(outcome_stream(self.binding, "ACME", 2))[0].payload.items() if k != "binding"}
        timing = ("status", "anchor_instant", "event_session", "outcome_as_of", "event_repricing", "visible_price_observations")
        forgeries = {
            "slot 2's timing on slot 1's candidate": (1, dict(measured_1, **{k: measured_2[k] for k in timing}),
                                                       "is not the measurement the canonical records give"),
            "slot 2's SLOT record": (1, dict(measured_1, slot_record_hash=measured_2["slot_record_hash"]),
                                      "does not belong to"),
            "slot 2's CASE_RUN": (1, dict(measured_1, case_run_record_hash=measured_2["case_run_record_hash"]), "does not belong to"),
            "slot 2's candidate in slot 1's stream": (1, measured_2, "not a SCREENED_IN candidate of"),
        }
        for index, (name, (slot_number, payload, reason)) in enumerate(forgeries.items()):
            with self.subTest(forgery=name):
                store = self.fork("priced", f"timing-{index}")
                self.forge(store, outcomes_module, "outcomes", outcome_stream(self.binding, "ACME", slot_number), "OUTCOME", payload)
                with self.assertRaisesRegex(PrimaryRecordError, reason):
                    for n in (1, 2):
                        measure_primary_outcomes(binding=self.binding, store=store, company_id="ACME", slot_number=n)
                    compute_primary_results(binding=self.binding, store=store)

    def test_no_caller_selected_company_subset_window_or_calendar(self):
        store = self.fork("final")
        widened = p4.StudyFrame(company_ids=("ACME", "BETA"), window_start=WINDOW_START, window_end=WINDOW_END)
        with mock.patch.object(p4, "study_frame", lambda: widened), \
                mock.patch.object(p4, "acquisition_plans", lambda: {"ACME": PLAN, "BETA": dataclasses.replace(PLAN, company_id="BETA")}):
            with self.assertRaisesRegex(PrimaryRecordError, "no submissions view of BETA"):
                compute_primary_results(binding=self.binding, store=store)  # a frozen company is never silently left out
        shifted = p4.StudyFrame(company_ids=("ACME",), window_start=WINDOW_START, window_end=utc(2026, 9, 1, 12))
        with mock.patch.object(p4, "study_frame", lambda: shifted), \
                mock.patch.object(p4, "acquisition_plans", lambda: {"ACME": dataclasses.replace(PLAN, window_end=shifted.window_end)}):
            with self.assertRaises(PrimaryRecordError):
                compute_primary_results(binding=self.binding, store=store)  # records made under another window do not fit

    def test_copied_canonical_looking_records_are_refused(self):
        self.fork("final")
        copy = self.primary.git.root / "copy-of-the-study.git"
        subprocess.run(["git", "clone", "-q", "--bare", str(self.primary.canonical), str(copy)], check=True)
        copied = self.primary.clone("copy-of-the-study-clone", remote=copy)
        held = sorted(p.relative_to(copied.root).as_posix() for p in copied.root.rglob("*.json"))
        label = _labels(self.binding, self.case_1, self.case_2)[0]
        slot = {"binding": self.binding, "store": copied, "company_id": "ACME", "slot_number": 1}
        operations = (
            ("canonical_study", lambda: canonical_study(self.binding, copied)),
            ("run_primary_case", lambda: run_primary_case(**slot)),
            ("read_primary_case_run", lambda: read_primary_case_run(**slot)),
            ("register_second_labeller", lambda: register_second_labeller(binding=self.binding, store=copied,
                                                                          labeller_id="second")),
            ("record_primary_label", lambda: record_primary_label(binding=self.binding, store=copied, label=label)),
            ("lock_primary_labels", lambda: lock_primary_labels(binding=self.binding, store=copied)),
            ("canonical_labels", lambda: canonical_labels(self.binding, copied)),
            ("acquire_primary_prices", lambda: acquire_primary_prices(binding=self.binding, store=copied)),
            ("primary_price_bundle", lambda: primary_price_bundle(binding=self.binding, store=copied)),
            ("measure_primary_outcomes", lambda: measure_primary_outcomes(**slot)),
            ("read_primary_outcomes", lambda: read_primary_outcomes(**slot)),
            ("compute_primary_results", lambda: compute_primary_results(binding=self.binding, store=copied)),
        )
        with frozen_provider_stub(items_for) as stub, network(lambda url: self.fail(f"a request was made: {url}")):
            for name, call in operations:
                with self.subTest(operation=name), self.assertRaisesRegex(RecordDestinationError,
                                                                          "not only the frozen records repository"):
                    call()
        self.assertEqual(stub.calls, 0)
        self.assertEqual(sorted(p.relative_to(copied.root).as_posix() for p in copied.root.rglob("*.json")), held)

    def test_a_divergent_second_primary_results_record_is_refused(self):
        store = self.fork("measured")
        divergent = dict(self.results.payload, overall=dict(self.results.payload["overall"], document_cases=99))
        self.forge(store, analysis_module, "results", results_stream(self.binding), "PRIMARY_RESULTS",
                   {k: v for k, v in divergent.items() if k != "binding"})
        with self.assertRaisesRegex(PrimaryRecordError, "a divergent result is never recorded"):
            compute_primary_results(binding=self.binding, store=store)
        store = self.fork("final", "twice")
        self.forge(store, analysis_module, "results", results_stream(self.binding), "PRIMARY_RESULTS",
                   {k: v for k, v in self.results.payload.items() if k != "binding"})
        with self.assertRaisesRegex(PrimaryRecordError, "more than the one PRIMARY_RESULTS"):
            compute_primary_results(binding=self.binding, store=store)


if __name__ == "__main__":
    unittest.main()
