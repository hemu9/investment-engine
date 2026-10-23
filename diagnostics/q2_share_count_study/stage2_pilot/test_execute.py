"""Mocked checks for the Q2 Stage 2 pilot invocation harness (no network, no credential, no model).

Run from the repository root:
    .venv/bin/python -m unittest diagnostics/q2_share_count_study/stage2_pilot/test_execute.py
"""

from __future__ import annotations

import copy
import json
import os
import shutil
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

import anthropic
import httpx2

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import checks  # noqa: E402
import execute  # noqa: E402
import packets  # noqa: E402

RULES, _ = packets.load_rules()
CONFIG, _ = execute.load_config()
TEXTS = {c: f"PACKET {c}\n" for c in RULES["cases"]}
URL = "https://api.anthropic.com/v1/messages"


class Raw:
    def __init__(self, body: dict | bytes, status: int = 200):
        self.body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.status_code = status
        self.headers = {"request-id": "req_test"}

    def read(self) -> bytes:
        return self.body


def message(stop="end_turn", usage=None, text='{"x": 1}', model="claude-opus-5-5"):
    body = {"id": "msg_test", "type": "message", "role": "assistant", "model": model, "stop_reason": stop,
            "content": [{"type": "thinking", "thinking": "", "signature": "sig"}, {"type": "text", "text": text}]}
    if usage is not False:
        body["usage"] = usage or {"input_tokens": 41000, "output_tokens": 2000}
    return Raw(body)


def http_error(status: int):
    req = httpx2.Request("POST", URL)
    return anthropic.APIStatusError("err", response=httpx2.Response(status, request=req, content=b'{"type":"error"}'),
                                    body=None)


class Crash(BaseException):
    """Simulates the process dying while a request is in flight."""


class FakeClient:
    def __init__(self, counts=None, messages=None):
        self.counts, self.msgs = list(counts or []), list(messages or [])
        self.count_calls: list[dict] = []
        self.message_calls: list[dict] = []
        outer = self

        class WithRaw:
            def count_tokens(self, **kw):
                outer.count_calls.append(kw)
                return outer._next(outer.counts, lambda: Raw({"input_tokens": 40000}))

            def create(self, **kw):
                outer.message_calls.append(kw)
                return outer._next(outer.msgs, message)

        class Messages:
            with_raw_response = WithRaw()
        self.messages = Messages()

    @staticmethod
    def _next(queue, default):
        item = queue.pop(0) if queue else default()
        if isinstance(item, BaseException):
            raise item
        return item


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.config = copy.deepcopy(CONFIG)
        self.requests = execute.build_requests(RULES, self.config, TEXTS)
        self.shas = {f"{c}_{r}": execute.sha_json(q) for (c, r), q in self.requests.items()}
        self.t = [1_000_000.0]

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def clock(self):
        self.t[0] += 1
        return self.t[0]

    def run_pilot(self, client, shas=None):
        return execute.run_pilot(client, self.config, self.requests, shas or self.shas, self.tmp, clock=self.clock)

    def events(self, kind=None):
        led = execute.Ledger(self.tmp / "ledger.jsonl", self.config, self.clock)
        return [e for e in led.events if kind is None or e["event"] == kind]


class TestRequests(Base):
    def test_request_construction_and_complete_count(self):
        client = FakeClient()
        self.run_pilot(client)
        self.assertEqual(len(client.message_calls), 6)
        for (case, role), call, count in zip(self.config["order"], client.message_calls, client.count_calls):
            self.assertEqual(set(call), set(execute.MESSAGE_KEYS))
            self.assertFalse({"temperature", "top_p", "top_k", "tools", "inference_geo", "stream"} & set(call))
            self.assertEqual(call["model"], "claude-opus-5-5")
            self.assertEqual(call["max_tokens"], 16000)
            self.assertEqual(call["thinking"], {"type": "adaptive"})
            self.assertEqual(call["output_config"], {"effort": "high", "format": {
                "type": "json_schema", "schema": RULES["output_schemas"][case]}})
            self.assertEqual(call["system"], RULES["prompts"][role])
            plain = packets.build_request(RULES, case, role, TEXTS[case])["messages"][0]["content"]
            self.assertEqual(call["messages"][0]["content"], self.config["execution_notice"] + "\n\n" + plain)
            self.assertIn("naming convention prefix_LocalName", call["messages"][0]["content"])
            self.assertEqual(set(count), set(execute.COUNT_KEYS))
            self.assertEqual(count, {k: call[k] for k in execute.COUNT_KEYS})   # the complete request is counted

    def test_verifier_request_never_contains_reader_output(self):
        client = FakeClient(messages=[message(text='{"READER_SECRET": 1}')] + [message() for _ in range(5)])
        self.run_pilot(client)
        self.assertNotIn("READER_SECRET", json.dumps(client.message_calls[1]))

    def test_request_differing_from_freeze_is_not_sent(self):
        shas = dict(self.shas, MCD_INITIAL_READER="0" * 64)
        client = FakeClient()
        led = self.run_pilot(client, shas)
        self.assertEqual((client.count_calls, client.message_calls), ([], []))
        self.assertTrue(led.stopped.startswith("REQUEST_DIFFERS_FROM_FREEZE"))


class TestRun(Base):
    def test_full_run_records_reservations_before_raw_responses(self):
        led = self.run_pilot(FakeClient())
        ev = self.events()
        self.assertEqual((led.counts, led.messages, led.stopped), (6, 6, None))
        for c in [e for e in ev if e["event"] == "complete"]:
            r = next(e for e in ev if e["seq"] == c["reservation"])
            self.assertLess(r["seq"], c["seq"])
            raw = (self.tmp / "responses" / c["raw"]["file"]).read_bytes()
            self.assertEqual(packets.sha256_bytes(raw), c["raw"]["sha256"])
        per_call = (Decimal(41000) * 4 + Decimal(2000) * 20) / Decimal(1_000_000)
        self.assertEqual(led.money.charged(), per_call * 6)

    def test_refusal_truncation_and_missing_usage(self):
        client = FakeClient(messages=[message(stop="refusal", text="I can't"), message(stop="max_tokens", text='{"ca'),
                                      message(usage=False)])
        led = self.run_pilot(client)
        self.assertEqual(led.messages, 6)
        completes = {(e["case"], e["role"]): e for e in self.events("complete") if e["kind"] == "message"}
        states = []
        for key in [("MCD", "INITIAL_READER"), ("MCD", "BLINDED_VERIFIER")]:
            rec = execute.response_record(*key, completes[key], self.tmp)
            states.append(checks.response_state(rec, RULES["output_schemas"][key[0]], *key)[0])
        self.assertEqual(states, ["REFUSED", "TRUNCATED"])
        missing = next(e for e in led.money.entries if e["label"] == "WMT/INITIAL_READER")
        self.assertEqual(missing["basis"], "MISSING_USAGE_UPPER_ESTIMATE")
        self.assertEqual(missing["charge_usd"], led.money.upper_estimate(40000))

    def test_timeout_is_charged_not_repeated_and_run_continues(self):
        req = httpx2.Request("POST", URL)
        led = self.run_pilot(FakeClient(messages=[anthropic.APITimeoutError(request=req)]))
        first = next(e for e in self.events("complete") if e["kind"] == "message")
        self.assertEqual((first["transport"], first["raw"]), ("TIMEOUT", None))
        self.assertEqual(led.money.entries[0]["basis"], "MISSING_USAGE_UPPER_ESTIMATE")
        self.assertEqual(led.messages, 6)
        rec = execute.response_record("MCD", "INITIAL_READER", first, self.tmp)
        self.assertEqual(checks.response_state(rec, RULES["output_schemas"]["MCD"], "MCD", "INITIAL_READER")[0],
                         "NO_RESPONSE")

    def test_interrupted_attempt_counts_and_restart_cannot_reset(self):
        with self.assertRaises(Crash):
            self.run_pilot(FakeClient(messages=[Crash()]))
        self.assertEqual(len(self.events("reserve")), 2)          # count + message reserved, message uncertain
        client = FakeClient()
        led = self.run_pilot(client)
        self.assertEqual(len(client.message_calls), 5)             # MCD reader is never re-sent
        self.assertEqual(led.messages, 6)
        self.assertEqual(led.money.entries[0]["basis"], "MISSING_USAGE_UPPER_ESTIMATE")
        self.assertEqual(self.run_pilot(FakeClient()).messages, 6)  # a third start finds nothing left to send

    def test_uncertain_count_is_not_repeated(self):
        with self.assertRaises(Crash):
            self.run_pilot(FakeClient(counts=[Crash()]))
        client = FakeClient()
        led = self.run_pilot(client)
        self.assertEqual(led.pairs[("MCD", "INITIAL_READER")]["not_run"], "COUNT_ATTEMPT_FAILED_OR_UNCERTAIN")
        self.assertEqual((led.counts, len(client.message_calls)), (6, 5))


class TestLimits(Base):
    def test_gate_leaves_request_not_run(self):
        client = FakeClient(counts=[Raw({"input_tokens": 120001})])
        led = self.run_pilot(client)
        self.assertEqual(led.pairs[("MCD", "INITIAL_READER")]["not_run"], "INPUT_GATE_EXCEEDED")
        self.assertEqual(len(client.message_calls), 5)

    def test_threshold_stops_before_the_next_call(self):
        self.config["limits"]["stop_threshold_usd"] = "1.2"
        client = FakeClient()
        led = self.run_pilot(client)
        self.assertEqual(led.stopped, "BUDGET_THRESHOLD")
        # each call costs 0.204 (reported usage); the next call's upper estimate is 0.516:
        # 0.816 + 0.516 > 1.2 after four calls
        self.assertEqual(len(client.message_calls), 4)
        self.assertGreater(led.money.charged() + led.money.upper_estimate(40000), Decimal("1.2"))
        self.assertLessEqual(led.money.charged(), Decimal("1.2"))

    def test_input_above_estimate_stops(self):
        client = FakeClient(messages=[message(usage={"input_tokens": 49001, "output_tokens": 10})])
        led = self.run_pilot(client)
        self.assertTrue(led.stopped.startswith("ACCOUNTING"))
        self.assertEqual(len(client.message_calls), 1)
        self.assertEqual(self.events("stop")[-1]["reason"], led.stopped)

    def test_window_expiry_stops(self):
        client = FakeClient()
        orig = self.clock

        def jump():
            t = orig()
            if client.message_calls:
                self.t[0] += 3600
            return t
        led = execute.run_pilot(client, self.config, self.requests, self.shas, self.tmp, clock=jump)
        self.assertEqual(led.stopped, "START_WINDOW_EXPIRED")
        self.assertEqual(len(client.message_calls), 1)

    def test_configuration_errors_stop_and_transient_errors_do_not(self):
        led = self.run_pilot(FakeClient(counts=[http_error(400)]))
        self.assertEqual((led.stopped, led.messages), ("HTTP_ERROR_400_ON_COUNT MCD_INITIAL_READER", 0))
        shutil.rmtree(self.tmp)
        self.tmp.mkdir()
        led = self.run_pilot(FakeClient(messages=[http_error(401)]))
        self.assertEqual((led.stopped, led.messages), ("HTTP_ERROR_401_ON_MESSAGE MCD_INITIAL_READER", 1))
        shutil.rmtree(self.tmp)
        self.tmp.mkdir()
        led = self.run_pilot(FakeClient(counts=[http_error(429)], messages=[http_error(529)]))
        self.assertEqual(led.pairs[("MCD", "INITIAL_READER")]["not_run"], "COUNT_FAILED")
        self.assertIsNone(led.stopped)
        self.assertEqual(led.messages, 5)

    def test_client_exception_stops(self):
        led = self.run_pilot(FakeClient(messages=[ValueError("bad")]))
        self.assertEqual(led.stopped, "CLIENT_EXCEPTION_None_ON_MESSAGE MCD_INITIAL_READER")

    def test_count_attempt_limit(self):
        led = self.run_pilot(FakeClient(counts=[http_error(503) for _ in range(6)]))
        self.assertEqual((led.counts, led.messages), (6, 0))
        self.assertEqual(len([p for p in led.pairs.values() if p.get("not_run")]), 6)

    def test_credential_is_never_recorded(self):
        os.environ["Q2_TEST_SENTINEL_KEY"] = "sk-ant-SENTINEL-not-a-key"
        try:
            self.run_pilot(FakeClient(messages=[http_error(503)]))
            for p in self.tmp.rglob("*"):
                if p.is_file():
                    self.assertNotIn(b"SENTINEL", p.read_bytes())
        finally:
            del os.environ["Q2_TEST_SENTINEL_KEY"]


class TestAnnotations(unittest.TestCase):
    def test_mapping_and_single_source(self):
        packet = {"excerpts": [{"id": "X-CL-001", "part": "CL", "family": "f1", "origin_key": None},
                               {"id": "X-A-001", "part": "A", "family": "f2", "origin_key": "fact:a|c"},
                               {"id": "X-B1F-001", "part": "B1F", "family": "f3", "origin_key": "fact:a|c"}]}
        chk = {"statements": {"s1": {"excerpt_id": "X-CL-001"}, "s2": {"excerpt_id": "X-A-001"},
                              "s3": {"excerpt_id": "X-B1F-001"}},
               "answers": {"Q-1": {"checked_kind": "SUBSTANTIVE", "surviving_support": ["s1", "s2"]},
                           "Q-2": {"checked_kind": "SUBSTANTIVE", "surviving_support": ["s2", "s3"]},
                           "Q-3": {"checked_kind": "UNRESOLVED", "surviving_support": []}}}
        ann = execute.annotate(chk, packet)
        self.assertEqual(ann["Q-1"]["annotations"], ["QUALIFIED_UNVERIFIED_MAPPING"])
        self.assertEqual(ann["Q-1"]["non_mapping_support"], ["X-A-001"])
        self.assertEqual(ann["Q-2"]["annotations"], ["SINGLE_SOURCE_SUPPORT"])   # same tagged fact twice
        self.assertNotIn("Q-3", ann)
        self.assertEqual(execute.reading_class(chk["answers"]["Q-1"], ann["Q-1"]), "QUALIFIED")
        self.assertEqual(execute.reading_class(chk["answers"]["Q-2"], ann["Q-2"]), "SUPPORTED_BY_CHECKS")


if __name__ == "__main__":
    unittest.main()
