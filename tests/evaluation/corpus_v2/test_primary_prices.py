"""Adversarial regressions for the -004 primary price boundary (F10, P1-P5),
under a genuinely verified primary binding (`primary_fixtures.VerifiedPrimary`)
and the frozen price plan. T4 is declared in-process only, to compute that
plan.

Only the network under the frozen `HttpTransport` is faked. Every price is
invented and no request leaves the machine."""

from __future__ import annotations

import dataclasses
import datetime as dt
import inspect
import json
import subprocess
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

from investment_engine.evaluation.corpus_v2 import prices as prices_module
from investment_engine.evaluation.corpus_v2 import preregistration_004 as p4
from investment_engine.evaluation.corpus_v2.acquisition import captures as captures_module
from investment_engine.evaluation.corpus_v2.acquisition.captures import CaptureKind, RawCapture
from investment_engine.evaluation.corpus_v2.acquisition.transport import PRICE_USER_AGENT, HttpTransport, TransportResponse
from investment_engine.evaluation.corpus_v2 import labels as labels_module
from investment_engine.evaluation.corpus_v2.labels import LabelLedger, canonical_label_lock
from investment_engine.evaluation.corpus_v2.nyse_calendar import nyse_trading_calendar
from investment_engine.evaluation.corpus_v2.outcomes import measure_outcome
from investment_engine.evaluation.corpus_v2.prices import (
    PriceWindow,
    acquire_primary_prices,
    bundle_from_captures,
    capture_price_series,
    capture_split_history,
    declare_price_attempt_interrupted,
    price_stream,
    primary_price_bundle,
    split_history_status,
)
from investment_engine.evaluation.corpus_v2.records import ConcurrentWriterError, GitPublisher, RecordStore

from tests.evaluation.corpus_v2.fixtures import BINDING, utc
from tests.evaluation.corpus_v2.git_fixtures import BRANCH
from tests.evaluation.corpus_v2.primary_fixtures import (
    T4,
    NeverPublishes,
    VerifiedPrimary,
    canonical_test_lock,
    hidden_remote_view,
    network,
)

_BARS = (dt.date(2026, 9, 21), dt.date(2026, 9, 22), dt.date(2026, 9, 23), dt.date(2026, 9, 24), dt.date(2026, 9, 25),
         dt.date(2026, 9, 28), dt.date(2026, 9, 29), dt.date(2026, 9, 30))
"""Invented bars on past sessions, so the frozen transport's real clock is after them."""
_KINDS = (CaptureKind.PRICE_SERIES, CaptureKind.SPLIT_HISTORY)


def _stamp(day: dt.date) -> int:
    return int(dt.datetime.combine(day, dt.time(13, 30), tzinfo=dt.timezone.utc).timestamp())


def _chart(ticker: str, days, *, base: float = 100.0, events=None) -> dict:
    chart = {"meta": {"symbol": ticker}, "timestamp": [_stamp(d) for d in days],
             "indicators": {"quote": [{"close": [base + i for i in range(len(days))]}]}}
    if events is not None:
        chart["events"] = events
    return chart


def _sessions_through_now(calendar, first: dt.date) -> list[dt.date]:
    """The provider answers an open-ended request through its latest session:
    every session from `first` to the last one closed now."""
    last = calendar.session_before(calendar.first_session_at_or_after(dt.datetime.now(dt.timezone.utc)))
    days, day = [], first
    while day is not None and day <= last:
        days.append(day)
        day = calendar.session_offset(day, 1)
    return days


class PriceProvider:
    """Invented answers to the frozen requests. `overrides[(ticker, kind)]`
    replaces one answer:

    - an int sends that HTTP status;
    - an exception is raised under the transport;
    - a function maps the normal chart to the one sent."""

    def __init__(self, calendar, overrides=None) -> None:
        self.calendar, self.overrides = calendar, dict(overrides or {})

    def __call__(self, url: str) -> TransportResponse:
        ticker = url.split("/chart/", 1)[1].split("?", 1)[0]
        kind = CaptureKind.SPLIT_HISTORY if "events=split" in url else CaptureKind.PRICE_SERIES
        override = self.overrides.get((ticker, kind))
        if isinstance(override, Exception):
            raise override
        if isinstance(override, int):
            return self._response(url, override, b"provider error")
        if kind is CaptureKind.PRICE_SERIES:
            chart = _chart(ticker, _BARS, base=500.0 if ticker == "SPY" else 100.0)
        else:
            chart = _chart(ticker, _sessions_through_now(self.calendar, _BARS[0]))
        if callable(override):
            chart = override(chart)
        return self._response(url, 200, json.dumps({"chart": {"result": [chart], "error": None}}).encode())

    @staticmethod
    def _response(url, status, body) -> TransportResponse:
        return TransportResponse(url=url, status=status, headers=(("content-type", "application/json"),), body=body,
                                 retrieved_at=dt.datetime.now(dt.timezone.utc))


class _PrimaryPrices(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.primary = VerifiedPrimary().__enter__()
        cls.addClassCleanup(cls.primary.__exit__, None, None, None)
        cls.binding = cls.primary.binding
        cls.enterClassContext(mock.patch.object(p4, "PREREGISTERED_AT", T4))  # the frozen price plan needs T4
        cls.plan = p4.price_plan()
        cls.calendar = nyse_trading_calendar()

    def store(self, name: str = "store", *, locked: bool = True) -> RecordStore:
        """A new study's canonical store, with its canonical label lock unless `locked` is False."""
        store = self.primary.durable_store(f"{self._testMethodName}-{name}")
        if locked:
            canonical_test_lock(self.binding, store)
        return store

    def lock_of(self, store):
        return canonical_label_lock(self.binding, store)[0]

    def acquire(self, store, provider=None):
        with network(provider or PriceProvider(self.calendar)) as requested:
            acquire_primary_prices(binding=self.binding, store=store)
        return requested

    def forge(self, store, kind: str, payload: dict):
        """An in-process forgery through the package-private writer."""
        stream = price_stream(self.binding, self.lock_of(store))
        with store.lease(stream):
            record = captures_module._append(store, self.binding, stream, kind, payload)
            store.publish("forged")
        return record

    def status(self, bundle, security_id):
        return next(s for s in bundle.security_statuses if s.security_id == security_id)

    def backdated(self, bundle, security_id) -> set:
        observations = [bundle._prices.get(r.observation_id) for r in bundle.observations if r.security_id == security_id]
        return {o.publicly_available_at == self.calendar.session_close_at(o.trading_date) for o in observations}


class FrozenPriceSetTests(_PrimaryPrices):
    """The valid frozen set builds normally (P1, P4, P5)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.shared = cls.primary.durable_store("frozen-set")
        cls.lock = canonical_test_lock(cls.binding, cls.shared)
        with network(PriceProvider(cls.calendar)) as cls.requested:
            acquire_primary_prices(binding=cls.binding, store=cls.shared)
        cls.bundle = primary_price_bundle(binding=cls.binding, store=cls.shared)

    def test_the_valid_frozen_security_set_builds_normally(self):
        self.assertEqual(self.plan.securities, ("AXP", "BA", "CSCO", "DIS", "GS", "IBM", "MMM", "MSFT", "PG", "V", "SPY"))
        self.assertEqual(dict(self.plan.tickers), dict(p4.PRICE_TICKERS))
        frozen = [(self.plan.url(s, k), PRICE_USER_AGENT) for s in self.plan.securities for k in _KINDS]
        self.assertEqual(self.requested, frozen)  # exactly the frozen requests, in the frozen order
        self.assertEqual([s.security_id for s in self.bundle.security_statuses], list(self.plan.securities))
        for status in self.bundle.security_statuses:
            self.assertEqual((status.price_series_status, status.split_history_verified, status.split_history_reason,
                              status.observation_count), ("CAPTURED", True, "ZERO_SPLITS_VERIFIED", len(_BARS)))
            self.assertEqual(self.backdated(self.bundle, status.security_id), {True})  # backdated only once verified
        self.assertEqual(self.bundle.acquisition.security_ids, self.plan.securities)
        self.assertEqual(dict(self.bundle.split_history_verified), {s: True for s in self.plan.securities})
        captured = [r for r in self.shared.records(price_stream(self.binding, self.lock)) if r.kind == "CAPTURE"]
        self.assertEqual({r.payload["transport_manifest_sha256"] for r in captured}, {self.binding.transport_identity})
        repricing = self.bundle.repricing_engine.evaluate_event_repricing(
            company_id="MSFT", security_id="MSFT", event_time=utc(2026, 9, 22, 19),
            as_of=self.calendar.session_close_at(dt.date(2026, 9, 29)), detected_at=self.calendar.session_close_at(dt.date(2026, 9, 29)),
            event_reference_id="EVENT",
        )
        self.assertAlmostEqual(repricing.event_day_return, 101.0 / 100.0 - 1.0)
        self.assertAlmostEqual(repricing.five_day_return, 106.0 / 101.0 - 1.0)
        self.assertIsNotNone(repricing.market_excess_return)

    def test_the_request_window_is_derived_from_the_frozen_window_and_calendar(self):
        self.assertEqual(self.plan.window, PriceWindow(
            first_session=dt.date(2026, 10, 9), last_session=dt.date(2027, 7, 14),
            period1=int(dt.datetime(2026, 10, 9, 4, tzinfo=dt.timezone.utc).timestamp()),  # 00:00 EDT
            period2=int(dt.datetime(2027, 7, 15, 4, tzinfo=dt.timezone.utc).timestamp()),
        ))
        with mock.patch.object(p4, "PREREGISTERED_AT", T4 + dt.timedelta(days=7)):
            shifted = p4.price_plan().window
        self.assertEqual((shifted.first_session, shifted.last_session), (dt.date(2026, 10, 16), dt.date(2027, 7, 21)))
        self.assertTrue(all(f"period1={self.plan.window.period1}&" in url for url, _ in self.requested))

    def test_rerunning_the_acquisition_never_resamples(self):
        self.assertEqual(self.acquire(self.shared), [])

    def test_a_duplicate_capture_is_refused(self):
        before = self.shared.records(price_stream(self.binding, self.lock))
        for capture_one in (capture_price_series, capture_split_history):
            with self.subTest(capture=capture_one.__name__), network(PriceProvider(self.calendar)) as requested:
                with self.assertRaisesRegex(ValueError, "captured once and never re-sampled"):
                    capture_one(binding=self.binding, store=self.shared, security_id="MSFT")
                self.assertEqual(requested, [])
        self.assertEqual(self.shared.records(price_stream(self.binding, self.lock)), before)

    def test_no_ticker_window_transport_or_other_security_can_be_supplied(self):
        for supplied in ({"ticker": "AAPL"}, {"ticker": "MSFT"}, {"period1": 0}, {"period2": 2_000_000_000},
                         {"transport": HttpTransport()}):
            with self.subTest(supplied=supplied), network(PriceProvider(self.calendar)) as requested:
                with self.assertRaisesRegex(ValueError, "takes no .*the ticker, request window and transport are frozen"):
                    capture_price_series(binding=self.binding, store=self.shared, security_id="MSFT",
                                         **supplied)
                self.assertEqual(requested, [])
        for security_id in ("AAPL", "WMT"):
            with self.subTest(security=security_id), network(PriceProvider(self.calendar)) as requested:
                with self.assertRaisesRegex(ValueError, "not a security of the frozen primary price plan"):
                    capture_price_series(binding=self.binding, store=self.shared, security_id=security_id)
                self.assertEqual(requested, [])

    def test_no_caller_pairing_or_split_history_truth_is_accepted(self):
        self.assertEqual(set(inspect.signature(primary_price_bundle).parameters), {"binding", "store"})
        captured = {(r.payload["purpose"]): r for r in self.shared.records(price_stream(self.binding, self.lock)) if r.kind == "CAPTURE"}
        with self.assertRaisesRegex(ValueError, "built only by primary_price_bundle"):
            bundle_from_captures(binding=self.binding, label_lock=self.lock, store=self.shared,
                                 captures=[("MSFT", captured["price-series:V"])], split_history_verified={"MSFT": True},
                                 calendar=self.calendar)
        with self.assertRaisesRegex(ValueError, "only for primary results"):
            capture_split_history(binding=BINDING, store=self.shared, security_id="MSFT")

    def test_an_unpublished_record_blob_or_lock_refuses_the_bundle(self):
        store = self.shared
        capture_files = {r.record_hash: store.record_path(r).relative_to(store.root).as_posix()
                         for r in store.records(price_stream(self.binding, self.lock_of(store))) if r.kind == "CAPTURE"}
        one_capture = next(iter(capture_files.values()))
        for name, hidden, reason in (
            ("a capture record", lambda rel: rel == one_capture, "is not durably published"),
            ("the captured bytes", lambda rel: rel.startswith("blobs/"), "bytes of capture .* are not durably published"),
            ("the label lock", lambda rel: rel.endswith("-LABEL_LOCK.json"), "is not published to the canonical repository"),
        ):
            with self.subTest(hidden=name), hidden_remote_view(store, hidden) as view:
                with self.assertRaisesRegex(ValueError, reason):
                    primary_price_bundle(binding=self.binding, store=view)

    def test_primary_outcomes_use_the_bundles_frozen_calendar(self):
        with self.assertRaisesRegex(ValueError, "never a caller's calendar"):
            measure_outcome(binding=self.binding, slot=None, case_run=None, candidate=None, screening=None,
                            label_lock=self.lock, prices=self.bundle, runtime=None, calendar=nyse_trading_calendar())


class CanonicalLabelLockTests(_PrimaryPrices):
    """Prices take their label lock only from the canonical label stream (A2)."""

    def test_only_the_canonical_label_lock_counts(self):
        caller_lock = LabelLedger(self.binding, primary_labeller_id="hemu9").lock(dt.datetime.now(dt.timezone.utc))
        locked = self.store("locked")
        with network(PriceProvider(self.calendar)) as requested, self.assertRaisesRegex(ValueError, "takes no label_lock"):
            capture_price_series(binding=self.binding, store=locked, security_id="MSFT", label_lock=caller_lock)
        self.assertEqual(requested, [])

        def locked_twice():
            twice = self.store("locked-twice")
            stream = labels_module.label_stream(self.binding)
            with twice.lease(stream):  # a second LABEL_LOCK, through the labels module's own writer
                labels_module.append_primary_record(twice, self.binding, stream, "LABEL_LOCK", {
                    "locked_at": caller_lock.locked_at.isoformat(), "label_set_hash": caller_lock.label_set_hash,
                    "record_count": 0,
                }, namespace="labels", capability=labels_module._CAPABILITY)
                twice.publish("forged second lock")
            return twice

        for name, make, reason in (("no canonical lock yet", lambda: self.store("unlocked", locked=False), "not locked"),
                                   ("a second lock", locked_twice, "follows the LABEL_LOCK")):
            store = make()  # each its own study, made just before use
            with self.subTest(store=name), network(PriceProvider(self.calendar)) as requested:
                for call in (lambda: capture_price_series(binding=self.binding, store=store, security_id="MSFT"),
                             lambda: acquire_primary_prices(binding=self.binding, store=store),
                             lambda: primary_price_bundle(binding=self.binding, store=store)):
                    with self.assertRaisesRegex(ValueError, reason):
                        call()
                self.assertEqual(requested, [])


class PriceStreamIntegrityTests(_PrimaryPrices):
    """Nothing missing, extra or re-paired can be chosen at bundle time (P2, P3)."""

    def locked_store(self, name="store"):
        return self.store(name)

    def started(self, security_id, kind, url=None):
        return {"security_id": security_id, "kind": kind.value, "url": url or self.plan.url(security_id, kind)}

    def test_a_missing_capture_or_absent_split_evidence_refuses_the_bundle(self):
        store = self.locked_store()
        with network(PriceProvider(self.calendar)):
            for security_id in ("AXP", "MSFT"):
                capture_price_series(binding=self.binding, store=store, security_id=security_id)
            capture_split_history(binding=self.binding, store=store, security_id="AXP")
        with self.assertRaises(ValueError) as refused:
            primary_price_bundle(binding=self.binding, store=store)
        missing = str(refused.exception)
        self.assertIn("incomplete", missing)
        self.assertIn("MSFT SPLIT_HISTORY", missing)  # absent split evidence never becomes True
        self.assertIn("V PRICE_SERIES", missing)
        self.assertNotIn("AXP", missing)
        with network(PriceProvider(self.calendar)), self.assertRaisesRegex(ValueError, "only after its price series"):
            capture_split_history(binding=self.binding, store=store, security_id="V")

    def test_an_extra_second_or_re_paired_record_refuses_the_whole_stream(self):
        forgeries = (
            ("a second attempt for one security", [("PRICE_ATTEMPT_STARTED", self.started("MSFT", CaptureKind.PRICE_SERIES))] * 2,
             "attempted more than once; nothing is chosen"),
            ("an attempt for a security outside the plan",
             [("PRICE_ATTEMPT_STARTED", {"security_id": "AAPL", "kind": "PRICE_SERIES", "url": "https://example.invalid/AAPL"})],
             "outside the frozen price plan"),
            ("MSFT's attempt requesting V's series", [("PRICE_ATTEMPT_STARTED", self.started(
                "MSFT", CaptureKind.PRICE_SERIES, url=self.plan.url("V", CaptureKind.PRICE_SERIES)))],
             "requested another URL than the frozen one"),
            ("another request window", [("PRICE_ATTEMPT_STARTED", self.started(
                "MSFT", CaptureKind.PRICE_SERIES, url=self.plan.url("MSFT", CaptureKind.PRICE_SERIES).replace("period1=", "period1=1")))],
             "requested another URL than the frozen one"),
            ("a capture closing no attempt", [("CAPTURE", RawCapture(
                kind=CaptureKind.PRICE_SERIES, url=self.plan.url("MSFT", CaptureKind.PRICE_SERIES), purpose="price-series:MSFT",
                retrieved_at=dt.datetime.now(dt.timezone.utc), http_status=200, content_type="application/json",
                body_sha256="0" * 64, body_length=0, transport_component_id="CORPUS-V2-ACQUISITION-TRANSPORT",
                transport_manifest_sha256=self.binding.transport_identity).to_payload())],
             "closes no open PRICE_SERIES attempt of MSFT"),
        )
        for index, (name, records, reason) in enumerate(forgeries):
            with self.subTest(forgery=name):
                store = self.locked_store(f"forged-{index}")
                for kind, payload in records:
                    self.forge(store, kind, payload)
                with self.assertRaisesRegex(ValueError, reason):
                    primary_price_bundle(binding=self.binding, store=store)

    def test_a_capture_paired_with_another_security_is_refused(self):
        store = self.locked_store()
        self.forge(store, "PRICE_ATTEMPT_STARTED", self.started("MSFT", CaptureKind.PRICE_SERIES))
        with store.lease(price_stream(self.binding, self.lock_of(store))):
            body = json.dumps({"chart": {"result": [_chart("V", _BARS)], "error": None}}).encode()
            raw = RawCapture(
                kind=CaptureKind.PRICE_SERIES, url=self.plan.url("V", CaptureKind.PRICE_SERIES), purpose="price-series:MSFT",
                retrieved_at=dt.datetime.now(dt.timezone.utc), http_status=200, content_type="application/json",
                body_sha256=store.put_blob(body), body_length=len(body), transport_component_id="CORPUS-V2-ACQUISITION-TRANSPORT",
                transport_manifest_sha256=self.binding.transport_identity,
            )
            captures_module._append(store, self.binding, price_stream(self.binding, self.lock_of(store)), "CAPTURE", raw.to_payload())
            store.publish("forged pairing")
        with self.assertRaisesRegex(ValueError, "fetched another URL than the frozen one"):
            primary_price_bundle(binding=self.binding, store=store)


class FailedAcquisitionTests(_PrimaryPrices):
    """One acquisition in which some members fail: each failure is kept
    explicitly, never re-sampled, and unusable split evidence fails closed
    (P2, P3, P5)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.shared = cls.primary.durable_store("failures")
        cls.lock = canonical_test_lock(cls.binding, cls.shared)
        split_on_a_bar = {str(_stamp(_BARS[3])): {"date": _stamp(_BARS[3]), "numerator": 2.0, "denominator": 1.0,
                                                   "splitRatio": "2:1"}}
        provider = PriceProvider(cls.calendar, {
            ("MSFT", CaptureKind.PRICE_SERIES): 404,
            ("V", CaptureKind.PRICE_SERIES): urllib.error.URLError("connection reset"),
            ("DIS", CaptureKind.PRICE_SERIES): lambda c: dict(c, meta={"symbol": "DISX"}),
            ("IBM", CaptureKind.SPLIT_HISTORY): 503,
            ("CSCO", CaptureKind.SPLIT_HISTORY): lambda c: dict(c, events={"splits": split_on_a_bar}),
            ("GS", CaptureKind.SPLIT_HISTORY): lambda c: dict(c, meta={"symbol": "GSX"}),
            ("PG", CaptureKind.SPLIT_HISTORY): lambda c: _chart("PG", _BARS[:3]),
            ("MMM", CaptureKind.SPLIT_HISTORY): lambda c: _chart("MMM", _sessions_through_now(cls.calendar, _BARS[2])),
        })
        with network(provider):
            acquire_primary_prices(binding=cls.binding, store=cls.shared)
        cls.bundle = primary_price_bundle(binding=cls.binding, store=cls.shared)

    def test_failed_captures_are_kept_as_explicit_failures(self):
        bundle = self.bundle
        self.assertEqual(self.status(bundle, "MSFT").price_series_status, "FAILED: HTTP_404")
        self.assertTrue(self.status(bundle, "V").price_series_status.startswith("FAILED: TRANSPORT_ERROR"))
        self.assertEqual(self.status(bundle, "DIS").price_series_status, "FAILED: SYMBOL_MISMATCH: 'DISX'")
        for security_id in ("MSFT", "V", "DIS"):
            self.assertEqual((self.status(bundle, security_id).observation_count,
                              self.status(bundle, security_id).split_history_verified), (0, False))
        self.assertEqual([s.security_id for s in bundle.security_statuses], list(self.plan.securities))  # nobody omitted
        with network(PriceProvider(self.calendar)) as requested:
            for security_id in ("MSFT", "V"):
                with self.assertRaisesRegex(ValueError, "captured once and never re-sampled"):
                    capture_price_series(binding=self.binding, store=self.shared, security_id=security_id)
            acquire_primary_prices(binding=self.binding, store=self.shared)
        self.assertEqual(requested, [])

    def test_mismatched_unusable_or_split_evidence_fails_closed(self):
        expected = {
            "IBM": "SPLIT_EVIDENCE_HTTP_503",
            "CSCO": f"SPLIT_IN_INTERVAL: 1 split event(s) at {_stamp(_BARS[3])}",
            "GS": "SPLIT_EVIDENCE_SYMBOL_MISMATCH: 'GSX'",
            "PG": "SPLIT_EVIDENCE_DOES_NOT_REACH_THE_PRICE_CAPTURE",
            "MMM": "SPLIT_EVIDENCE_STARTS_AFTER_THE_FIRST_BAR",
        }
        for security_id, reason in expected.items():
            with self.subTest(security=security_id):
                status = self.status(self.bundle, security_id)
                self.assertEqual((status.price_series_status, status.split_history_verified, status.split_history_reason),
                                 ("CAPTURED", False, reason))
                self.assertEqual(self.backdated(self.bundle, security_id), {False})  # only available from ingestion
        for security_id in ("AXP", "BA", "SPY"):
            self.assertEqual(self.backdated(self.bundle, security_id), {True})


class FailurePreservationTests(_PrimaryPrices):
    """An interrupted attempt is kept as a failure and never re-requested (P2)."""

    def locked_store(self, store):
        self.forge(store, "PRICE_ATTEMPT_STARTED", {"security_id": "AXP", "kind": "PRICE_SERIES",
                                                    "url": self.plan.url("AXP", CaptureKind.PRICE_SERIES)})
        return store

    def test_this_stores_unfinished_attempt_is_closed_as_interrupted(self):
        store = self.locked_store(self.store())
        with network(PriceProvider(self.calendar)) as requested:
            failed = capture_price_series(binding=self.binding, store=store, security_id="AXP")
            with self.assertRaisesRegex(ValueError, "captured once and never re-sampled"):
                capture_price_series(binding=self.binding, store=store, security_id="AXP")
        self.assertEqual(requested, [])
        self.assertEqual(failed.kind, "PRICE_ATTEMPT_FAILED")
        self.assertTrue(failed.payload["reason"].startswith("INTERRUPTED"))

    def test_another_hosts_open_attempt_stops_until_declared(self):
        # Two hosts: two clones of the one canonical records repository.
        first = self.primary.durable_store(f"{self._testMethodName}-a")
        canonical_test_lock(self.binding, first)
        second = self.primary.durable_store(f"{self._testMethodName}-b", fresh=False)
        self.locked_store(first)
        with network(PriceProvider(self.calendar)) as requested:
            with self.assertRaises(ConcurrentWriterError):
                capture_price_series(binding=self.binding, store=second, security_id="AXP")
            failed = declare_price_attempt_interrupted(binding=self.binding, store=second, security_id="AXP",
                                                       kind=CaptureKind.PRICE_SERIES, operator="hemu9", evidence="host a was lost")
            with self.assertRaisesRegex(ValueError, "captured once and never re-sampled"):
                capture_price_series(binding=self.binding, store=second, security_id="AXP")
        self.assertEqual(requested, [])
        self.assertIn("host a was lost", failed.payload["reason"])


class SplitHistoryEvidenceTests(_PrimaryPrices):
    """Split history is derived from the provider's own evidence; mismatched or
    absent evidence fails closed (P5)."""

    def _raw(self, kind, body, retrieved_at, status=200):
        return RawCapture(kind=kind, url="u", purpose="p", retrieved_at=retrieved_at, http_status=status,
                          content_type="application/json", body_sha256="0" * 64, body_length=len(body),
                          transport_component_id="CORPUS-V2-ACQUISITION-TRANSPORT", transport_manifest_sha256="0" * 64)

    def test_the_status_is_derived_only_from_the_evidence(self):
        retrieved = utc(2026, 10, 5, 22)  # after Monday's close: the evidence must reach 2026-10-05
        price_body = json.dumps({"chart": {"result": [_chart("MSFT", _BARS)], "error": None}}).encode()
        reaching = [*_BARS, dt.date(2026, 10, 1), dt.date(2026, 10, 2), dt.date(2026, 10, 5)]

        def status(evidence_chart, *, evidence_at=retrieved + dt.timedelta(minutes=1), http=200, price_at=retrieved, raw=None):
            body = raw if raw is not None else json.dumps({"chart": {"result": [evidence_chart], "error": None}}).encode()
            return split_history_status(
                ticker="MSFT", price=self._raw(CaptureKind.PRICE_SERIES, price_body, price_at), price_body=price_body,
                evidence=self._raw(CaptureKind.SPLIT_HISTORY, body, evidence_at, http), evidence_body=body, calendar=self.calendar,
            )

        cases = (
            ("zero splits, events absent", status(_chart("MSFT", reaching)), (True, "ZERO_SPLITS_VERIFIED")),
            ("zero splits, only dividends", status(_chart("MSFT", reaching, events={"dividends": {"1": {}}})),
             (True, "ZERO_SPLITS_VERIFIED")),
            ("an empty split list", status(_chart("MSFT", reaching, events={"splits": {}})), (True, "ZERO_SPLITS_VERIFIED")),
            ("a split", status(_chart("MSFT", reaching, events={"splits": {"1790000000": {}}})),
             (False, "SPLIT_IN_INTERVAL: 1 split event(s) at 1790000000")),
            ("evidence older than the price capture", status(_chart("MSFT", reaching), evidence_at=retrieved - dt.timedelta(minutes=1)),
             (False, "SPLIT_EVIDENCE_PREDATES_THE_PRICE_CAPTURE")),
            ("an HTTP failure", status(None, http=503, raw=b"x"), (False, "SPLIT_EVIDENCE_HTTP_503")),
            ("malformed bytes", status(None, raw=b"not json"), (False, "SPLIT_EVIDENCE_MALFORMED")),
            ("a provider error", status(None, raw=json.dumps({"chart": {"result": None, "error": {"code": "x"}}}).encode()),
             (False, "SPLIT_EVIDENCE_MALFORMED")),
            ("another symbol", status(dict(_chart("MSFT", reaching), meta={"symbol": "MSFT2"})),
             (False, "SPLIT_EVIDENCE_SYMBOL_MISMATCH: 'MSFT2'")),
            ("no bars", status(_chart("MSFT", [])), (False, "SPLIT_EVIDENCE_NO_BARS")),
            ("stale evidence", status(_chart("MSFT", _BARS)), (False, "SPLIT_EVIDENCE_DOES_NOT_REACH_THE_PRICE_CAPTURE")),
            ("a capture beyond the frozen calendar", status(_chart("MSFT", reaching), price_at=utc(2029, 1, 2),
                                                             evidence_at=utc(2029, 1, 2, 1)),
             (False, "SPLIT_EVIDENCE_COVERAGE_UNVERIFIABLE")),
        )
        for name, actual, expected in cases:
            with self.subTest(case=name):
                self.assertEqual(actual, expected)


class DurablePriceTests(_PrimaryPrices):
    """F10/F11: a local, unpublished or non-frozen-transport capture never serves primary results."""

    def test_a_local_post_lock_capture_is_refused_for_primary_results(self):
        self.primary.new_study(self._testMethodName)  # a frozen destination exists; the local store is not a clone of it
        with tempfile.TemporaryDirectory() as directory:
            local = RecordStore(Path(directory))
            for call in (lambda: acquire_primary_prices(binding=self.binding, store=local),
                         lambda: capture_price_series(binding=self.binding, store=local, security_id="MSFT"),
                         lambda: primary_price_bundle(binding=self.binding, store=local)):
                with self.subTest(), self.assertRaisesRegex(ValueError, "durable"):
                    call()
        never = RecordStore(self.store("never-published").root, publisher=NeverPublishes())
        with network(PriceProvider(self.calendar)) as requested, self.assertRaisesRegex(ValueError, "destination cannot be established"):
            acquire_primary_prices(binding=self.binding, store=never)
        self.assertEqual(requested, [])

    def test_changed_transport_code_never_captures_primary_prices(self):
        store = self.store()
        changed = type("Manifest", (), {"sha256": "0" * 64})()
        with mock.patch.object(prices_module, "transport_manifest", lambda: changed), network(PriceProvider(self.calendar)) as requested:
            with self.assertRaisesRegex(ValueError, "can never produce a primary capture"):
                capture_price_series(binding=self.binding, store=store, security_id="MSFT")
        self.assertEqual((requested, store.records(price_stream(self.binding, self.lock_of(store)))), ([], ()))


if __name__ == "__main__":
    unittest.main()
