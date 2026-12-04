"""Checks for transport.py with mocked I/O only (no SEC, no external service, no local HTTP server).

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/transport_checks.py
Revision of 2026-11-02: the run is clocked.ClockedRun (harness_r3.Run's rules, time from the clock) over durable
storage_r2 and SecTransport revision 2; the socket layer is replaced by transport_fakes.ScriptHandler inside a real
urllib opener; time is a FakeClock, with an optional oversleeping sleeper and storage delays. Expectations are
hand-stated from the scripts and checked against the ledger, the raw/partial files and the handler's request log.
Changed results against dec43ae (output_transport.txt): T4 now compares scheduled and observed dispatch times; T14 and
T14b account an overrun in full (R-TO repaired); T15-T19 and controls NT5, NT8-NT10 are new.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import netblock  # noqa: E402  (first: blocks connections, keeps ssl importable)

import json  # noqa: E402
import shutil  # noqa: E402
import tempfile  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
import slice_fixtures_r2 as FX2  # noqa: E402
import harness_r3 as H3  # noqa: E402
import storage_r2 as ST2  # noqa: E402
import transport as TR  # noqa: E402
import transport_fakes as F  # noqa: E402
import clocked as CL  # noqa: E402
from investment_engine.point_in_time import market_data  # noqa: E402

UA = "Synthetic Transport Check synthetic-contact@invalid.test"     # an invented, clearly non-routable test value
FOLLOW_REDIRECTS = False


class Checker:
    def __init__(self):
        self.n, self.failures = 0, []

    def eq(self, name, actual, expected):
        self.n += 1
        if actual != expected:
            self.failures.append(f"{name}: got {actual!r}, expected {expected!r}")


def to_script(specs, latency=0.05):
    out = {}
    for url, seq in specs.items():
        beh = []
        for r in seq:
            if r == "timeout":
                beh.append(("connect_timeout", latency))
            elif r == "connection":
                beh.append(("connect_refused",))
            elif r[0] == "ok":
                beh.append(("ok", r[1], {}, latency))
            else:
                beh.append(("status", r[0], r[1], {}, latency))
        out[url] = beh
    return out


def run(root, cases, script, *, session="S1", t0=0.0, config=None, reuse=None, stop_after=None, ua=UA, overshoot=0.0,
        store_delay=0.0, ledger_delay=None):
    clock = F.FakeClock(t0)
    sleeper = F.FakeSleeper(clock, overshoot)
    opener, handler = F.scripted_opener(script, clock, follow_redirects=FOLLOW_REDIRECTS)
    tr = TR.SecTransport(opener=opener, user_agent=ua, clock=clock)
    binding = {"run_id": "RUN-TRANSPORT", "authorization": "AUTH-SYNTHETIC", "config": dict(H3.D6_CONFIG, **(config or {})),
               "T": H3.T.isoformat(), "cases": [[c["name"], c["cik"]] for c in cases], "code_pins": {},
               "input_pins": {"fixtures": "synthetic"}}
    opened = ST2.open_run(root, binding, H3.accounting, session)
    assert opened["ok"], opened
    tr.partial_dir = opened["store"].partial
    if store_delay or ledger_delay:
        import pipeline as PL
        PL.apply_synthetic_delays({"store_delay": store_delay, "ledger_delay": ledger_delay or {}}, clock,
                                  opened["ledger"], opened["store"])
    r = CL.ClockedRun(cases, tr, opened["ledger"], opened["store"], clock=clock, sleeper=sleeper, session=session,
                      authorization="AUTH-SYNTHETIC", t0=t0, config=config, reuse=reuse, stop_after_requests=stop_after)
    try:
        r.run()
    except SystemExit:                                       # a simulated process death inside a request
        pass
    return r, tr, handler, clock


def recs(r, t):
    return [e for e in r.ledger if e["type"] == t]


def for_url(rs, url):
    return [e for e in rs if e.get("url") == url]


def tmp():
    return tempfile.mkdtemp(prefix="tmp_transport_", dir=HERE)


def suite(ck):
    roots = []

    def new():
        roots.append(tmp())
        return roots[-1]
    try:
        # T1 allow-list
        good = ["https://data.sec.gov/submissions/CIK0000320193.json",
                "https://data.sec.gov/submissions/CIK0000320193-submissions-001.json",
                "https://data.sec.gov/api/xbrl/companyconcept/CIK0000320193/us-gaap/Revenues.json",
                "https://data.sec.gov/api/xbrl/companyconcept/CIK0000320193/us-gaap/"
                "RevenueFromContractWithCustomerExcludingAssessedTax.json"]
        bad = ["http://data.sec.gov/submissions/CIK0000320193.json", "https://www.sec.gov/cgi-bin/browse-edgar",
               "https://data.sec.gov/api/xbrl/companyconcept/CIK0000320193/us-gaap/Assets.json",
               "https://data.sec.gov/submissions/../x.json", "https://data.sec.gov/submissions/CIK0000320193.json?a=1",
               "https://data.sec.gov.example.invalid/submissions/CIK0000320193.json",
               "https://www.sec.gov/Archives/edgar/data/320193/000032019325000079.txt"]
        ck.eq("T1 approved endpoints only", ([TR.approved_url(u) for u in good], [TR.approved_url(u) for u in bad]),
              ([True] * 4, [False] * 7))
        clock = F.FakeClock()
        opener, handler = F.scripted_opener({}, clock)
        tr = TR.SecTransport(opener=opener, user_agent=UA, clock=clock)
        resp, obs = tr.get(bad[1])
        ck.eq("T1 a refused URL is never dispatched", (resp, obs["dispatched"], len(handler.requests)),
              (("SOURCE_RESTRICTED", b""), False, 0))
        # T2 User-Agent
        outcomes = []
        for ua in ("", "investment-engine-research contact@example.com", "a\nb", market_data.SEC_USER_AGENT):
            try:
                TR.validate_user_agent(ua)
                outcomes.append("ACCEPTED")
            except TR.UserAgentRefused as e:
                outcomes.append(str(e))
        ck.eq("T2 missing, placeholder (incl. the engine's SEC_USER_AGENT) and malformed User-Agents refused", outcomes,
              ["USER_AGENT_MISSING", "USER_AGENT_PLACEHOLDER", "USER_AGENT_MALFORMED", "USER_AGENT_PLACEHOLDER"])
        s01 = next(s for s in FX2.scenarios() if s["id"].startswith("S01"))
        sub1 = FX2.surl(1)
        root = new()
        r, tr, h, clock = run(root, s01["cases"], to_script(s01["specs"]))
        ck.eq("T2 configured User-Agent sent on every request; identity encoding",
              sorted({(hd.get("User-agent"), hd.get("Accept-encoding")) for _, hd in h.requests}), [(UA, "identity")])
        # T3 a redirect is returned as its status and never followed
        sc = dict(to_script(s01["specs"]), **{sub1: [("status", 301, b"", {"Location": FX2.surl(2)}, 0.05)]})
        root = new()
        r, tr, h, clock = run(root, s01["cases"], sc)
        obs = for_url(recs(r, "transport_observation"), sub1)
        ck.eq("T3 redirect not followed: one request, final UNAVAILABLE, Location recorded",
              ([u for u, _ in h.requests].count(sub1), FX2.surl(2) in [u for u, _ in h.requests],
               r.meta["S01"]["recent_state"], obs[0]["headers"].get("Location") if obs else None),
              (1, False, "UNAVAILABLE", FX2.surl(2)))
        # T4 statuses, retries, backoff; Retry-After recorded but not obeyed
        s15 = next(s for s in FX2.scenarios() if s["id"].startswith("S15"))
        p = lambda i: FX2.purl(FX2.pname(15, i))  # noqa: E731
        sc = to_script(s15["specs"])
        sc[p(1)] = [("status", 503, b"busy", {"Retry-After": "120"}, 0.05)] * 2 + [sc[p(1)][-1]]
        root = new()
        r, tr, h, clock = run(root, s15["cases"], sc)
        st = for_url(recs(r, "attempt_start"), p(1))
        en = for_url(recs(r, "attempt_end"), p(1))
        ck.eq("T4 503 retried with the approved 2 s and 4 s backoff, not Retry-After's 120 s",
              (len(st), round(st[1]["t"] - en[0]["t"], 6), round(st[2]["t"] - en[1]["t"], 6),
               round(st[1]["t"] - st[0]["t"], 6), round(st[2]["t"] - st[1]["t"], 6),
               r.meta["S15"]["page_state"][FX2.pname(15, 1)],
               [o["headers"].get("Retry-After") for o in for_url(recs(r, "transport_observation"), p(1))]),
              (3, 2.0, 4.0, 2.05, 4.05, "PARSED", ["120", "120", None]))
        ck.eq("T4 final statuses: 429 x3, 403, page 404 and concept 404",
              ([len(for_url(recs(r, "attempt_start"), p(i))) for i in (2, 3)], r.meta["S15"]["page_state"][FX2.pname(15, 2)],
               r.meta["S15"]["page_state"][FX2.pname(15, 3)], r.results["S15"]["concept_states"][FX2.RFC]),
              ([3, 1], "UNAVAILABLE", "UNAVAILABLE", "NO_SUCH_CONCEPT"))
        ck.eq("T4 with no lateness, observed dispatch times equal the scheduled times and the recorded starts",
              ([round(t, 6) for _, t in tr.dispatches], [o["dispatch_t"] for o in recs(r, "transport_observation")]),
              ([e["scheduled_t"] for e in recs(r, "attempt_start")], [e["t"] for e in recs(r, "attempt_start")]))
        gaps = [round(b - a, 6) for (_, a), (_, b) in zip(tr.dispatches, tr.dispatches[1:])]
        ck.eq("T8 pacing: at least 0.2 s between dispatches, across URLs", min(gaps) >= 0.2, True)
        # T5 timeouts: a connection timeout, then a slow body cut at 30 s with its partial preserved and counted
        body = s01["specs"][sub1][0][1]
        sc = dict(to_script(s01["specs"]),
                  **{sub1: [("connect_timeout", 0.05), ("ok", body, {}, 0.05, 10.0, 50), ("ok", body, {}, 0.05)]})
        root = new()
        r, tr, h, clock = run(root, s01["cases"], sc)
        en = for_url(recs(r, "attempt_end"), sub1)
        obs = for_url(recs(r, "transport_observation"), sub1)
        pdir = ST2.layout(root, "RUN-TRANSPORT")["partial"]
        parts = sorted(os.listdir(pdir)) if os.path.isdir(pdir) else []
        pbytes = open(os.path.join(pdir, parts[0]), "rb").read() if parts else b""
        ck.eq("T5 connect timeout and slow-body timeout retried; third attempt parses",
              ([e["outcome"] for e in en], r.meta["S01"]["recent_state"]), (["timeout", "timeout", "ok"], "PARSED"))
        ck.eq("T5 slow body: 150 bytes counted, preserved as a partial, never evidence",
              (en[1]["bytes"], pbytes, obs[1].get("partial") == (parts[0] if parts else None)),
              (150, body[:150], True))
        # T6 interrupted reads: reset, IncompleteRead, short Content-Length
        for label, beh, want in (("reset", ("reset", body, 4, {}, 0.05), body[:4]),
                                 ("incomplete", ("incomplete", body[:9], {}), body[:9]),
                                 ("short", ("short", body[:20], 9999), body[:20])):
            root = new()
            r, tr, h, clock = run(root, s01["cases"], dict(to_script(s01["specs"]), **{sub1: [beh, ("ok", body, {}, 0.05)]}))
            en = for_url(recs(r, "attempt_end"), sub1)
            pdir = ST2.layout(root, "RUN-TRANSPORT")["partial"]
            parts = sorted(os.listdir(pdir)) if os.path.isdir(pdir) else []
            got = open(os.path.join(pdir, parts[0]), "rb").read() if parts else None
            ck.eq(f"T6 {label}: connection outcome, received bytes counted and preserved, retry parses",
                  (en[0]["outcome"], en[0]["bytes"], got, r.meta["S01"]["recent_state"]),
                  ("connection", len(want), want, "PARSED"))
        # T7 accounting: ledger bytes equal transport bytes; closed elapsed equals the clock span
        a = H3.accounting(r.ledger, "AFTER")
        ck.eq("T7 bytes in attempt_end equal bytes read; elapsed equals the clock span",
              (sum(e["bytes"] for e in recs(r, "attempt_end")), round(a["closed_elapsed"], 6)),
              (sum(o["bytes"] for o in recs(r, "transport_observation")), round(clock() - 0.0, 6)))
        # T9 limits checked immediately before dispatch: the backoff wait crosses a 1 s threshold
        root = new()
        r, tr, h, clock = run(root, s01["cases"], dict(to_script(s01["specs"]),
                                                       **{sub1: [("status", 503, b"", {}, 0.05), ("ok", body, {}, 0.05)]}),
                              config={"elapsed_seconds": 1.0})
        ck.eq("T9 no dispatch after the wait crosses the threshold", ([u for u, _ in h.requests], r.meta["S01"]["recent_state"]),
              ([sub1], "LIMIT: ELAPSED"))
        # T10 in-flight overshoot: a 5000-byte body under a 1000-byte case threshold is read whole, then the case stops
        big = json.dumps({"cik": "000000001", "filings": {"recent": FX2.cols([FX2.L("1-A1", "2026-02-10")]), "files": []},
                          "pad": "x" * 5000}).encode()
        root = new()
        r, tr, h, clock = run(root, s01["cases"], dict(to_script(s01["specs"]), **{sub1: [("ok", big, {}, 0.05)]}),
                              config={"case_bytes": 1000})
        en = recs(r, "attempt_end")
        ck.eq("T10 in-flight response completes (overshoot) and the next request is refused",
              (en[0]["bytes"], len(big), r.meta["S01"]["recent_state"], r.results["S01"]["concept_states"]["Revenues"]),
              (len(big), len(big), "PARSED", "LIMIT: CASE_BYTES"))
        # T11 process death inside a request; a later session sends nothing (unknown consumption)
        root = new()

        class Die:
            def __init__(self):
                self.calls = 0

            def open(self, req, timeout=None):
                raise SystemExit(99)
        clock = F.FakeClock()
        tr = TR.SecTransport(opener=Die(), user_agent=UA, clock=clock)
        binding = {"run_id": "RUN-TRANSPORT", "authorization": "AUTH-SYNTHETIC", "config": dict(H3.D6_CONFIG),
                   "T": H3.T.isoformat(), "cases": [["S01", 1]], "code_pins": {}, "input_pins": {"fixtures": "synthetic"}}
        opened = ST2.open_run(root, binding, H3.accounting, "S1")
        tr.partial_dir = opened["store"].partial
        r = CL.ClockedRun(s01["cases"], tr, opened["ledger"], opened["store"], clock=clock,
                          sleeper=F.FakeSleeper(clock), session="S1", authorization="AUTH-SYNTHETIC")
        try:
            r.run()
        except SystemExit:
            pass
        r2, tr2, h2, _ = run(root, s01["cases"], to_script(s01["specs"]), session="S2", t0=1000.0)
        ck.eq("T11 after a death mid-request the next session dispatches nothing",
              (len(h2.requests), r2.meta["S01"]["recent_state"], len(H3.accounting(r2.ledger, "X")["unknown_bytes"])),
              (0, "STOPPED: ACCOUNTING_UNKNOWN", 1))
        # T12 refused reuse is never replaced by a fresh request
        root = new()
        reuse = {FX2.curl(1, FX2.REV): {"state": "REUSE_REFUSED", "reason": "HASH_MISMATCH", "body": None}}
        r, tr, h, clock = run(root, s01["cases"], to_script(s01["specs"]), reuse=reuse)
        ck.eq("T12 refused reuse not fetched fresh", ([u for u, _ in h.requests].count(FX2.curl(1, FX2.REV)),
                                                      r.results["S01"]["concept_states"]["Revenues"]), (0, "REUSE_REFUSED"))
        # T13 the live opener refuses without a D10 record, and outright while live execution is unavailable (E-1);
        # imports and these checks open no connection. The expectation follows the committed state of the flag, so the
        # owner's E-1 change needs no change here (2026-11-03).
        flag0 = TR.LIVE_EXECUTION_AVAILABLE
        try:
            TR.build_live_opener({"D7": "x", "D10": "y"})
            live = "BUILT"
        except TR.LiveExecutionUnavailable as e:
            live = str(e)
        ck.eq("T13 the live opener refuses without a D10 record (outright while live execution is unavailable); network "
              "entry points blocked", (live, [b for _, b in netblock.proof()]),
              ("LIVE_EXECUTION_UNAVAILABLE: " + ("no D10 authorization record supplied" if flag0 else
                                                 "; ".join(TR.LIVE_BLOCKERS)), [True] * 4))
        # T13b the enabled branch, exercised in this process only by flipping the flag around the call (no request
        # is made: the opener is built, inspected and discarded; network entry points stay blocked)
        undo = patch(TR, "LIVE_EXECUTION_AVAILABLE", True)
        try:
            try:
                TR.build_live_opener(None)
                no_record = "BUILT"
            except TR.LiveExecutionUnavailable as e:
                no_record = str(e)
            op = TR.build_live_opener({"decision": "D10"})
            kinds = sorted(type(h).__name__ for h in op.handlers)
            proxies = [h.proxies for h in op.handlers if isinstance(h, TR.urllib.request.ProxyHandler)]
        finally:
            undo()
        # An empty ProxyHandler suppresses urllib's default (environment-reading) ProxyHandler and installs nothing.
        # T13c SR-N1: the live I/O lifts the network block only after the enabled opener is built. lift() is replaced by
        # a recorder here, so the block is never actually lifted in this check.
        import pipeline as PL
        calls, orig_build = [], TR.build_live_opener
        undo = [patch(TR, "build_live_opener", lambda a: (calls.append("opener"), orig_build(a))[1]),
                patch(netblock, "lift", lambda: calls.append("lift")), patch(TR, "LIVE_EXECUTION_AVAILABLE", False)]
        try:
            try:
                PL.live_io({"decision": "D10"})
                disabled = "RETURNED"
            except TR.LiveExecutionUnavailable:
                disabled = list(calls)
            calls.clear()
            undo.append(patch(TR, "LIVE_EXECUTION_AVAILABLE", True))
            op, clock_, sleeper_, label = PL.live_io({"decision": "D10"})
            enabled = list(calls)
        finally:
            for u in reversed(undo):
                u()
        ck.eq("T13c live I/O: with the flag off nothing is lifted; enabled, the block is lifted after the opener is built",
              (disabled, enabled, netblock.is_blocked(), TR.LIVE_EXECUTION_AVAILABLE), (["opener"], ["opener", "lift"],
                                                                                       True, flag0))
        # T13d lift() restores the standard entry points and block() re-applies the block (nothing is called between)
        saved_cc = netblock._ORIGINAL["create_connection"]
        netblock.lift()
        restored = socket_module().create_connection is saved_cc and not netblock.is_blocked()
        netblock.block()
        ck.eq("T13d lift restores and block re-applies, without any connection", (restored, netblock.is_blocked()),
              (True, True))
        ck.eq("T13b once enabled: refused without an authorization record; otherwise NoRedirect and no proxy handler",
              (no_record, "NoRedirect" in kinds, "HTTPRedirectHandler" in kinds, proxies, TR.LIVE_EXECUTION_AVAILABLE),
              ("LIVE_EXECUTION_UNAVAILABLE: no D10 authorization record supplied", True, False, [], flag0))
        # T14 an attempt that overruns 30 s in one read: timed out (Q-TO reading A), its actual elapsed time
        # recorded and accounted; the retry follows the approved backoff from the attempt's actual end.
        root = new()
        r, tr, h, clock = run(root, s01["cases"], dict(to_script(s01["specs"]),
                                                       **{sub1: [("ok", body, {}, 0.05, 40.0), ("ok", body, {}, 0.05)]}))
        obs = for_url(recs(r, "transport_observation"), sub1)
        a = H3.accounting(r.ledger, "AFTER")
        st = for_url(recs(r, "attempt_start"), sub1)
        ck.eq("T14 overrun followed by another attempt: accounted in full; retry 2 s after the actual end",
              (obs[0]["outcome"], obs[0]["elapsed_s"], obs[0]["exceeded_timeout"], round(clock() - a["closed_elapsed"], 6),
               [e["t"] for e in st], obs[1]["dispatch_t"]),
              ("timeout", 40.05, True, 0.0, [0.0, 42.05], 42.05))
        # T14b the overrun is the session's last request (a clean stop follows): accounted in full (R-TO repaired;
        # dec43ae accounted 30 s and left 10.05 s uncounted).
        root = new()
        r, tr, h, clock = run(root, s01["cases"], dict(to_script(s01["specs"]), **{sub1: [("ok", body, {}, 0.05, 40.0)]}),
                              stop_after=1)
        obs = for_url(recs(r, "transport_observation"), sub1)
        a = H3.accounting(r.ledger, "AFTER")
        ck.eq("T14b overrun as the last request: accounted in full",
              (obs[0]["elapsed_s"], round(a["closed_elapsed"], 6), round(clock() - a["closed_elapsed"], 6)),
              (40.05, 40.05, 0.0))
        # T15 counterexample 1: a 40 s body read, then a normal retry, under a 35 s elapsed threshold
        root = new()
        r, tr, h, clock = run(root, s01["cases"], dict(to_script(s01["specs"]),
                                                       **{sub1: [("ok", body, {}, 0.05, 40.0), ("ok", body, {}, 0.05)]}),
                              config={"elapsed_seconds": 35.0})
        ck.eq("T15 slow read under a 35 s threshold: the second request never starts",
              ([round(t, 6) for _, t in tr.dispatches], r.meta["S01"]["recent_state"],
               [e["reason"] for e in for_url(recs(r, "not_attempted"), sub1)]),
              ([0.0], "LIMIT: ELAPSED", ["LIMIT: ELAPSED"]))
        # T16 counterexample 2: every wait oversleeps by 1 s, under a 0.5 s threshold
        root = new()
        r, tr, h, clock = run(root, s01["cases"], to_script(s01["specs"]), config={"elapsed_seconds": 0.5}, overshoot=1.0)
        na = recs(r, "not_attempted")
        ck.eq("T16 late wake-up under a 0.5 s threshold: the second request never starts; scheduled 0.2, observed 1.2",
              ([round(t, 6) for _, t in tr.dispatches], na[0]["reason"] if na else None,
               na[0].get("scheduled_t") if na else None, na[0]["t"] if na else None),
              ([0.0], "LIMIT: ELAPSED", 0.2, 1.2))
        # T17 pacing and backoff follow actual events when every wait oversleeps by 0.3 s
        root = new()
        sc = to_script(s15["specs"])
        sc[p(1)] = [("status", 503, b"", {}, 0.05)] * 2 + [sc[p(1)][-1]]
        r, tr, h, clock = run(root, s15["cases"], sc, overshoot=0.3)
        obs = recs(r, "transport_observation")
        gaps = [round(b["dispatch_t"] - a_["dispatch_t"], 6) for a_, b in zip(obs, obs[1:])]
        en, ob1 = for_url(recs(r, "attempt_end"), p(1)), for_url(obs, p(1))
        ck.eq("T17 actual spacing >= 0.2 s between dispatches; backoff >= 2 s and 4 s from each actual attempt end",
              (min(gaps) >= 0.2, round(ob1[1]["dispatch_t"] - en[0]["t"], 6) >= 2.0,
               round(ob1[2]["dispatch_t"] - en[1]["t"], 6) >= 4.0, round(clock() - H3.accounting(r.ledger, "X")
                                                                       ["closed_elapsed"], 6)),
              (True, True, True, 0.0))
        st = recs(r, "attempt_start")
        ck.eq("T19 scheduled and observed times kept apart: every start is observed after its schedule, by the "
              "oversleep", sorted({round(e["t"] - e["scheduled_t"], 6) for e in st if e["t"] != e["scheduled_t"]}),
              [0.3])
        # T18 storage and preparation delays: 3 s of storage per body, and a 2 s write of attempt_start that crosses a
        # threshold after the attempt was recorded
        root = new()
        r, tr, h, clock = run(root, s01["cases"], to_script(s01["specs"]), store_delay=3.0)
        ck.eq("T18 storage time is consumed elapsed time", round(H3.accounting(r.ledger, "X")["closed_elapsed"], 6),
              round(clock(), 6))
        root = new()
        r, tr, h, clock = run(root, s01["cases"], to_script(s01["specs"]), config={"elapsed_seconds": 1.0},
                              ledger_delay={"attempt_start": 1.5})
        en, ob = recs(r, "attempt_end"), recs(r, "transport_observation")
        ck.eq("T18 a threshold crossed while attempt_start is written: withdrawn before dispatch, nothing sent",
              (len(h.requests), [(e["outcome"], e["bytes"]) for e in en], [o["dispatched"] for o in ob],
               r.meta["S01"]["recent_state"], [e["reason"] for e in recs(r, "not_attempted")][:1]),
              (0, [("WITHDRAWN_BEFORE_DISPATCH", 0)], [False], "LIMIT: ELAPSED", ["LIMIT: ELAPSED"]))
    finally:
        for d in roots:
            shutil.rmtree(d, ignore_errors=True)


def live_io_without_lift():
    import pipeline as PL

    def live_io(authorization):
        clock, label = PL.live_clock()
        return TR.build_live_opener(authorization), clock, PL.time.sleep, label
    return patch(PL, "live_io", live_io)


def socket_module():
    import socket
    return socket


def set_global(name, value):
    old = globals()[name]
    globals()[name] = value
    return lambda: globals().__setitem__(name, old)


def patch(obj, name, value):
    old = getattr(obj, name)
    setattr(obj, name, value)
    return lambda: setattr(obj, name, old)


def obey_retry_after(orig):
    """What a Retry-After-obeying transport would do: wait inside the attempt, so the wait is part of the attempt."""
    def get(self, url, attempt=1, gate=None):
        resp, obs = orig(self, url, attempt, gate)
        ra = (obs.get("headers") or {}).get("Retry-After")
        if ra and ra.isdigit():
            self.clock.advance(float(ra))
            obs = dict(obs, end_clock=self.clock())
        return resp, obs
    return get


def drop_partial_bytes(orig):
    def get(self, url, attempt=1, gate=None):
        resp, obs = orig(self, url, attempt, gate)
        if isinstance(resp, tuple) and resp[0] in ("timeout", "connection"):
            return (resp[0], b""), obs
        return resp, obs
    return get


def simulated_time(cls):
    """The dec43ae accounting: time advances only by the schedule and by at most the 30 s timeout per attempt."""
    def observe(self):
        return self.now

    def wait_until(self, target):
        self.now = max(self.now, target)
    undo = [patch(cls, "observe", observe), patch(cls, "wait_until", wait_until)]
    orig_log = cls.log

    def log(self, type_, **kw):
        if type_ == "transport_observation" and kw.get("dispatched"):
            self.now += min(kw.get("elapsed_s") or 0.0, self.cfg["timeout"])
        orig_log(self, type_, **kw)
    undo.append(patch(cls, "log", log))
    return lambda: [u() for u in reversed(undo)]


CONTROLS = [
    ("NT1 endpoint allow-list disabled", lambda: patch(TR, "approved_url", lambda u: True), ["T1"]),
    ("NT2 redirects followed", lambda: set_global("FOLLOW_REDIRECTS", True), ["T3"]),
    ("NT3 interrupted bodies not preserved", lambda: patch(TR.SecTransport, "_keep_partial", lambda self, u, a, d: None),
     ["T5 slow body", "T6"]),
    ("NT4 placeholder User-Agent accepted", lambda: patch(TR, "validate_user_agent", lambda ua: ua), ["T2"]),
    ("NT5 pacing and backoff not waited for", lambda: patch(CL.ClockedRun, "wait_until", lambda self, t: None),
     ["T4 503 retried", "T4 with no lateness", "T8"]),
    ("NT6 Retry-After obeyed (a policy change)", lambda: patch(TR.SecTransport, "get", obey_retry_after(TR.SecTransport.get)),
     ["T4 503 retried"]),
    ("NT7 received bytes of interrupted bodies not counted",
     lambda: patch(TR.SecTransport, "get", drop_partial_bytes(TR.SecTransport.get)), ["T5 slow body", "T6", "T7"]),
    ("NT8 time from the simulated schedule, capped at 30 s per attempt (dec43ae)", lambda: simulated_time(CL.ClockedRun),
     ["T14b", "T15", "T16"]),
    ("NT9 no limit recheck after the wait", lambda: patch(CL, "RECHECK_AFTER_WAIT", False), ["T16"]),
    ("NT10 no gate immediately before dispatch", lambda: patch(CL, "GATE_BEFORE_DISPATCH", False),
     ["T18 a threshold crossed"]),
    ("NT11 live I/O never lifts the network block (SR-N1 reverted)", lambda: live_io_without_lift(), ["T13c"]),
]


def main():
    ck = Checker()
    suite(ck)
    lines, ok = [], True
    for label, apply, intended in CONTROLS:
        undo = apply()
        c2, exc = Checker(), None
        try:
            suite(c2)
        except Exception as e:
            exc = f"{type(e).__name__}: {e}"
        finally:
            undo()
        hits = [f for f in c2.failures if any(f.startswith(p) for p in intended)]
        good = exc is None and bool(hits)
        ok = ok and good
        lines.append(f"  {label}: {'caught on its intended check' if good else 'NOT CAUGHT AS INTENDED'} "
                     f"({len(hits)} intended, {len(c2.failures) - len(hits)} other; "
                     f"{'exception ' + exc[:90] if exc else 'no exception'})")
    ck.eq("no temporary root left behind", [d for d in os.listdir(HERE) if d.startswith("tmp_transport_")], [])
    out = ["Transport checks (mocked I/O only; network blocked; fake clock).", "",
           f"Expectations checked: {ck.n}; not holding: {len(ck.failures)}"]
    out += [f"  NOT HOLDING {x}" for x in ck.failures]
    out += ["Negative controls (each must fail on its intended check, without an unrelated exception):"] + lines
    good = ok and not ck.failures
    out += ["", "Limits: urllib runs for real above the socket layer; TLS, DNS, real servers, proxies and real",
            "timing are not exercised. Under the decided timeout reading (Q-TO A, 2026-11-03) a read that blocks past",
            "30 s is cut afterwards; whatever the reading, the actual elapsed time is accounted in full (T14, T14b).", "",
            "All expectations hold and every negative control is caught as intended." if good else "CHECKS DO NOT HOLD."]
    sys.stdout.write("\n".join(out) + "\n")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
