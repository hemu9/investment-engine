"""Offline checks for the metadata/snapshot slice harness (synthetic preparation only; D9).

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/checks.py
Network access is blocked before anything is imported. Inputs are synthetic. The only real file read is the s0b3
manifest, and only to hash it; its entries are not parsed. Temporary reuse fixtures are written under this directory
and removed. Expected results come from fixtures.py and the literals below, never from the evaluator under test.
"""
import contextlib
import copy
import json
import os
import re
import shutil
import socket
import sys
import tempfile
import urllib.request


def _blocked(*a, **k):
    raise RuntimeError("network access is blocked in these offline checks")


socket.socket = socket.create_connection = socket.getaddrinfo = _blocked
urllib.request.urlopen = _blocked

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fixtures as FX  # noqa: E402
import harness as H  # noqa: E402

EPS = 1e-9


class Checker:
    def __init__(self):
        self.n, self.failures = 0, []

    def eq(self, name, actual, expected):
        self.n += 1
        if actual != expected:
            self.failures.append(f"{name}: got {actual!r}, expected {expected!r}")

    def true(self, name, cond, detail=""):
        self.n += 1
        if not cond:
            self.failures.append(f"{name}: {detail or 'condition does not hold'}")


def starts(run, case=None, session=None):
    return [e for e in run.ledger if e["type"] == "attempt_start" and (case is None or e["case"] == case)
            and (session is None or e["session"] == session)]


def run_sc(sc, *, ledger=None, store=None, session="S1", t0=0.0, stop_after=None, reuse=None, specs=None,
           config=None):
    tr = H.Transport(specs or sc["specs"], latency=sc.get("latency", 0.05))
    run = H.Run(sc["cases"], tr, [] if ledger is None else ledger, store or H.RawStore(), session=session, t0=t0,
                config=config if config is not None else sc.get("config"), reuse=reuse,
                stop_after_requests=stop_after).run()
    return run, tr


def rows_by_id(rows):
    return {r["id"]: r for r in rows}


def check_case(ck, tag, run, tr, name, exp):
    res, m = run.results[name], run.meta[name]
    fin = res["final"]
    for key, val in exp.items():
        k = f"{tag} {name} {key}"
        if key == "final":
            ck.eq(k, (fin["outcome"], fin["E"], fin["label"]), val)
        elif key == "candidate":
            ck.eq(k, fin["candidate"], val)
        elif key == "pass1":
            ck.eq(k, res["pass1"]["outcome"], val)
        elif key == "W":
            ck.eq(k, res["W"], val)
        elif key == "notion_a":
            ck.eq(k, res["notion_a"]["outcome"], val)
        elif key == "notion_label":
            ck.eq(k, res["notion_a"].get("label"), val)
        elif key == "notion_reasons":
            ck.eq(k, res["notion_a"]["reasons"], val)
        elif key == "U_s":
            ck.eq(k, res["U_s"], val)
        elif key in ("requests", "requests_case"):
            ck.eq(k, len(starts(run, name)), val)
        elif key == "filed_only":
            ck.eq(k, res.get("FILED_ONLY_support"), val)
        elif key in ("pass1_basis", "pass2_basis"):
            label = key.split("_")[0]
            e = res[label]["E"]
            ck.eq(k, sorted({r["basis"] for r in res[label + "_rows"]
                             if r["primary"] == "CANDIDATE_SUPPORT" and r["end"] == e}), [val])
        elif key == "step1_cap":
            ck.eq(k, m["step1_cap"], val)
        elif key == "step2":
            ck.eq(k, m["step2"], val)
        elif key in ("blocker_reason", "pass1_blocker"):
            rows = rows_by_id(res["pass2_rows" if key == "blocker_reason" else "pass1_rows"])
            r = rows.get(val[0], {})
            ck.eq(k, (r.get("primary"), val[1] in r.get("reasons", [])), ("POTENTIAL_BLOCKER", True))
        elif key in ("blockers_at_C", "support_at_C"):
            ck.eq(k, res["pass2"][key], val)
        elif key == "validation":
            ck.eq(k, [res["validation"][x] for x in ("VALUE_CONFLICT", "MISSING_PERIOD_IDENTITY",
                                                       "REPORTED_IDENTITY_CONFLICT", "UNSUITABLE_BASIS")], [val] * 4)
        elif key == "no_calls":
            ck.eq(k, [tr.calls.get(u, 0) for u in val], [0] * len(val))
        elif key == "concept_state":
            ck.eq(k, res["concept_states"][val[0]], val[1])
        elif key == "attempts":
            ck.eq(k, len([e for e in starts(run) if e["url"] == val[0]]), val[1])
        elif key == "page_states":
            ck.eq(k, {n: m["page_state"].get(n) for n in val}, val)
        elif key == "attempt_counts":
            ck.eq(k, {u: len([e for e in starts(run) if e["url"] == u]) for u in val}, val)
        elif key == "backoff":
            url, b1, b2 = val
            st = [e["t"] for e in run.ledger if e["type"] == "attempt_start" and e["url"] == url]
            en = [e["t"] for e in run.ledger if e["type"] == "attempt_end" and e["url"] == url]
            ck.true(k, len(st) == 3 and st[1] - en[0] >= b1 - EPS and st[2] - en[1] >= b2 - EPS, f"{st} {en}")
        elif key == "bindings":
            ck.eq(k, res["binding_conflicts"], val)
        elif key == "overshoot_at_most_one_response":
            ends = [e for e in run.ledger if e["type"] == "attempt_end" and e["case"] == name]
            total, cap = sum(e["bytes"] for e in ends), run.cfg["case_bytes"]
            ck.true(k, total >= cap and total - ends[-1]["bytes"] < cap, f"total {total}, threshold {cap}")
        else:
            raise KeyError(key)


def check_pacing(ck, tag, run):
    by_session = {}
    for e in starts(run):
        by_session.setdefault(e["session"], []).append(e["t"])
    gaps = [b - a for ts in by_session.values() for a, b in zip(ts, ts[1:])]
    ck.true(f"{tag} pacing >= 0.2 s between request starts", all(g >= 0.2 - EPS for g in gaps), str(min(gaps or [1])))


# ------------------------------------------------------------------------------------------------------------
def unit_checks(ck):
    import datetime as dt
    d = dt.date.fromisoformat
    av = H.availability
    ck.eq("U1 filed 2026-09-29 visible", av({d("2026-09-29")}, set())["state"], "VISIBLE")
    ck.eq("U1 filed 2026-09-30 unresolved", av({d("2026-09-30")}, set())["state"], "AVAILABILITY_UNRESOLVED")
    ck.eq("U1 filed 2026-10-20 unresolved, never 'after T'", av({d("2026-10-20")}, set())["state"],
          "AVAILABILITY_UNRESOLVED")
    ck.eq("U1 filed and listing agree: cross-checked", av({d("2025-02-12")}, {d("2025-02-12")})["basis"],
          "CROSS_CHECKED")
    ck.eq("U1 filed and listing differ: conflict", av({d("2026-02-10")}, {d("2026-02-11")})["state"],
          "AVAILABILITY_CONFLICT")
    ck.eq("U1 no date: no bound", av(set(), set())["state"], "NO_AVAILABILITY_BOUND")

    def one(fact, listings=()):
        return H.classify_rows([("r", fact)], [("p", x) for x in listings])[0]

    vis = dict(accn="A", filed="2025-02-12")
    r = one(dict(end="2026-03-31", val=1, **vis))
    ck.eq("U2 missing start: membership uncertain", (r["duration"], r["primary"], "START_MISSING" in r["reasons"]),
          ("DURATION_UNKNOWN", "POTENTIAL_BLOCKER", True))
    r = one(dict(start="2025-01-01", end="2025-13-31", val=1, **vis))
    ck.eq("U2 unparseable end: unplaceable blocker", (r["duration"], r["primary"], r["end"]),
          ("DURATION_UNKNOWN", "POTENTIAL_BLOCKER", None))
    r = one(dict(start="2026-01-01", end="2025-01-01", val=1, **vis))
    ck.eq("U2 start after end: uncertain", (r["duration"], "START_AFTER_END" in r["reasons"]),
          ("DURATION_UNKNOWN", True))
    r = one(dict(start="2026-01-01", end="2026-03-31", val="abc", filed="2026-09-30"))
    ck.eq("U2 known quarter with refused value, no accession, unresolved availability: outside, reasons kept",
          (r["primary"], r["kind"], sorted(x for x in r["reasons"] if not x.startswith("FILED"))),
          ("OUTSIDE_DEFINITION", "QUARTER", ["ACCESSION_MISSING", "AVAILABILITY_UNRESOLVED",
                                             "VALUE_REFUSED:STRING_VALUE"]))
    r = one(dict(start="2025-01-01", end="2026-02-05", val=1, **vis))
    ck.eq("U2 400-day span: outside the definition (OTHER)", (r["primary"], r["kind"]), ("OUTSIDE_DEFINITION", "OTHER"))
    nan = H.decode_sec_json(b'{"v": NaN}')["v"]
    r = one(dict(start="2025-01-01", end="2025-12-31", val=nan, **vis))
    ck.eq("U2 annual NaN: refused value blocks", (r["primary"], "VALUE_REFUSED:NON_FINITE_VALUE" in r["reasons"]),
          ("POTENTIAL_BLOCKER", True))
    r = one(dict(start="2025-01-01", end="2026-01-06", val=1, accn="A", filed="2026-02-10"))
    ck.eq("U2 370-day span counts for selection", (r["primary"], r["elapsed_days"]), ("CANDIDATE_SUPPORT", 370))
    r = one(dict(start="2025-01-01", end="2025-12-31", val=None, **vis))
    ck.eq("U2 missing value blocks", (r["primary"], "VALUE_MISSING" in r["reasons"]), ("POTENTIAL_BLOCKER", True))

    P = "PARSED"
    both = {"Revenues": P, "RFC": "NO_SUCH_CONCEPT"}

    def sel(facts, states=both, listings=()):
        return H.select(states, H.classify_rows([(f"r{i}", f) for i, f in enumerate(facts)],
                                                [("p", x) for x in listings]))

    old = dict(start="2025-01-01", end="2025-12-31", val=100, accn="A1", filed="2026-02-10")
    new = dict(start="2025-07-01", end="2026-06-30", val=120, accn="A2", filed="2026-09-30")
    s = sel([old, new])
    ck.eq("U3 newer row filed 2026-09-30 blocks the older date", (s["outcome"], s["candidate"]),
          ("SELECTION_UNRESOLVED", "2025-12-31"))
    s = sel([old, dict(new, filed="2026-09-29")])
    ck.eq("U3 newer row filed 2026-09-29 is selected", (s["outcome"], s["E"]), ("E_SELECTED", "2026-06-30"))
    s = sel([old, dict(old, accn="A9", val="n/a")])
    ck.eq("U3 a blocker at C does not prevent E = C", (s["outcome"], s["E"], s["blockers_at_C"]),
          ("E_SELECTED", "2025-12-31", ["r1"]))
    s = sel([old, dict(start="2026-01-01", end="2026-03-31", val="x", filed="2026-10-02")])
    ck.eq("U3 a newer known non-annual row with defects does not block", (s["outcome"], s["E"]),
          ("E_SELECTED", "2025-12-31"))
    s = sel([old, dict(end="2026-03-31", val=1, accn="A3", filed="2026-05-01")])
    ck.eq("U3 a newer row with missing start blocks", s["outcome"], "SELECTION_UNRESOLVED")
    s = sel([], {"Revenues": "NO_SUCH_CONCEPT", "RFC": "NO_SUCH_CONCEPT"})
    ck.eq("U3 two recorded 404s: bounded NO_VISIBLE", s["outcome"], "NO_VISIBLE_ANNUAL_REVENUE")
    s = sel([old], {"Revenues": P, "RFC": "UNAVAILABLE"})
    ck.eq("U3 failed second concept: provisional only", (s["outcome"], s["E"], s["candidate"]),
          ("SELECTION_UNRESOLVED", None, "2025-12-31"))
    s = sel([new])
    ck.eq("U3 only a blocker: unresolved, no candidate", (s["outcome"], s["candidate"]), ("SELECTION_UNRESOLVED", None))
    s = sel([dict(start="2026-01-01", end="2026-03-31", val=1, accn="Q", filed="2026-05-01")])
    ck.eq("U3 only known non-annual rows: bounded NO_VISIBLE", s["outcome"], "NO_VISIBLE_ANNUAL_REVENUE")

    f = H.finalize
    nv = {"outcome": "NO_VISIBLE_ANNUAL_REVENUE", "E": None, "candidate": None}
    e25 = {"outcome": "E_SELECTED", "E": "2025-12-31", "candidate": "2025-12-31"}
    e24 = {"outcome": "E_SELECTED", "E": "2024-12-31", "candidate": "2024-12-31"}
    un = {"outcome": "SELECTION_UNRESOLVED", "E": None, "candidate": "2024-12-31"}
    ck.eq("U4 NO_VISIBLE preserved with absent W", f(nv, nv, None)["outcome"], "NO_VISIBLE_ANNUAL_REVENUE")
    ck.eq("U4 defensive order check", f(e25, e24, "2025-12-31")["label"], "ORDER_CHECK_FAILED")
    ck.eq("U4 late resolution", f(un, e25, "2024-12-31")["label"], "LATE_RESOLUTION")
    ck.eq("U4 late evidence change", f(e25, un, "2025-12-31")["label"], "LATE_EVIDENCE_CHANGE")

    st = H.RawStore()
    name = st.put("https://x/u/x.json", b"a")
    st.put("https://x/u/x.json", b"a")                     # identical bytes under the same name: no change
    st.files[name] = b"tampered"                          # simulate an existing file with different bytes
    try:
        st.put("https://x/u/x.json", b"a")
        ok = False
    except RuntimeError:
        ok = True
    ck.true("U5 raw store refuses to overwrite a file with different bytes", ok)

    ck.eq("U6 helper pins", sorted(H.verify_pins()), sorted(H.PINNED_HELPERS))
    ck.eq("U6 concepts equal the engine's", H.CONCEPTS, tuple(H.ENGINE_REVENUE_CONCEPTS))
    ck.eq("U6 D6 configuration", {k: H.D6_CONFIG[k] for k in ("step1_cap", "step2_cap", "headers",
                                                               "per_case_requests", "aggregate_requests",
                                                               "case_bytes", "aggregate_bytes", "elapsed_seconds",
                                                               "max_attempts", "backoff", "min_interval")},
          {"step1_cap": 20, "step2_cap": 6, "headers": 0, "per_case_requests": 35, "aggregate_requests": 400,
           "case_bytes": 15_000_000, "aggregate_bytes": 200_000_000, "elapsed_seconds": 7200.0, "max_attempts": 3,
           "backoff": (2.0, 4.0), "min_interval": 0.2})
    with open(os.path.join(H.REPO, H.S0B3_MANIFEST), "rb") as fh:
        ck.eq("U6 s0b3 manifest file hash (hash only; entries not read)", H.sha256_bytes(fh.read()),
              H.S0B3_MANIFEST_SHA256)
    for label, fn in (("socket", lambda: socket.socket()), ("urlopen", lambda: urllib.request.urlopen("https://x"))):
        try:
            fn()
            ck.true(f"U7 network blocked ({label})", False)
        except RuntimeError:
            ck.true(f"U7 network blocked ({label})", True)


def scenario_checks(ck, collect_reports=None):
    for sc in FX.scenarios() + FX.limit_scenarios():
        run, tr = run_sc(sc)
        ck.eq(f"{sc['id']} completes", run.status, "COMPLETED")
        for name, exp in sc["expect"].items():
            if name == "_aggregate":
                ck.eq(f"{sc['id']} aggregate requests", len(starts(run)), exp)
            elif name == "_order":
                ck.eq(f"{sc['id']} phase-by-phase census order", [(e["case"], e["url"]) for e in starts(run)], exp)
            else:
                check_case(ck, sc["id"].split()[0], run, tr, name, exp)
        check_pacing(ck, sc["id"].split()[0], run)
        if collect_reports is not None:
            collect_reports.append((sc["id"], H.report(run)))


def restart_checks(ck):
    c, specs = FX.restart_case()
    sc = {"cases": [c], "specs": specs}
    p2 = FX.purl(FX.pname(31, 2))
    # R1 interrupted mid-attempt: no attempt_end, no session_stop.
    s1 = dict(specs, **{p2: ["interrupt"]})
    ledger, store = [], H.RawStore()
    r1, _ = run_sc(sc, ledger=ledger, store=store, session="S1", specs=s1)
    ck.eq("R1 session 1 interrupted", r1.status, "INTERRUPTED")
    r2, t2 = run_sc(sc, ledger=ledger, store=store, session="S2", t0=1000.0)
    a = r2.acct()
    ck.eq("R1 resumed session makes no request", (len(starts(r2, session="S2")), sum(t2.calls.values())), (0, 0))
    ck.eq("R1 interrupted attempt counted; totals carried", (a["aggregate_requests"], a["attempts"].get(p2)), (3, 1))
    ck.eq("R1 unknowns preserved", (len(a["unknown_bytes"]), len(a["unknown_elapsed"])), (1, 1))
    ck.eq("R1 remaining work stopped", (r2.meta["R"]["page_state"].get(FX.pname(31, 3)),
                                        r2.results["R"]["concept_states"]["Revenues"]),
          ("STOPPED: ACCOUNTING_UNKNOWN", "STOPPED: ACCOUNTING_UNKNOWN"))
    # R2 clean stop after one failed attempt; the item resumes with exactly two attempts.
    p1 = FX.purl(FX.pname(31, 1))
    ledger, store = [], H.RawStore()
    r1, _ = run_sc(sc, ledger=ledger, store=store, session="S1", specs=dict(specs, **{p1: [(503, b"")]}),
                   stop_after=2)
    ck.eq("R2 session 1 stopped cleanly", r1.status, "STOPPED_CLEANLY")
    r2, t2 = run_sc(sc, ledger=ledger, store=store, session="S2", t0=1000.0, specs=dict(specs, **{p1: [(503, b"")]}))
    ck.eq("R2 item with one failed attempt receives exactly two more",
          len([e for e in starts(r2, session="S2") if e["url"] == p1]), 2)
    ck.eq("R2 exhausted after three attempts in total",
          (len([e for e in starts(r2) if e["url"] == p1]), r2.meta["R"]["page_state"][FX.pname(31, 1)]),
          (3, "UNAVAILABLE"))
    ck.eq("R2 final item not re-attempted (submissions record)", t2.calls.get(FX.surl(31), 0), 0)
    ck.true("R2 elapsed of the closed session carried", r2.acct()["closed_elapsed"] > 0)
    ck.eq("R2 step-1 plan and caps unchanged across sessions", (r1.meta["R"]["step1"], r1.meta["R"]["step1_cap"]),
          (r2.meta["R"]["step1"], r2.meta["R"]["step1_cap"]))
    # R2b a body stored but never settled (process ended between attempt_end and item_state) is not re-requested.
    ledger, store = [], H.RawStore()
    r1, _ = run_sc(sc, ledger=ledger, store=store, session="S1")
    unsettled = [e for e in ledger if not (e["type"] == "item_state" and e["url"] == p1)]
    unsettled = [dict(e) for e in unsettled]
    r2, t2 = run_sc(sc, ledger=unsettled, store=store, session="S2", t0=1000.0)
    ck.eq("R2b stored but unsettled body is settled from the raw store, not re-requested",
          (t2.calls.get(p1, 0), r2.meta["R"]["page_state"][FX.pname(31, 1)]), (0, "PARSED"))
    # R3 a limit stop does not resume under the same authorization.
    ledger, store = [], H.RawStore()
    run_sc(sc, ledger=ledger, store=store, session="S1", config={"per_case_requests": 3})
    r2, t2 = run_sc(sc, ledger=ledger, store=store, session="S2", t0=1000.0, config={"per_case_requests": 3})
    ck.eq("R3 no request after a limit stop", (len(starts(r2, session="S2")), sum(t2.calls.values())), (0, 0))
    ck.eq("R3 limit state preserved", r2.results["R"]["concept_states"]["Revenues"], "LIMIT: PER_CASE_REQUESTS")


@contextlib.contextmanager
def reuse_dir():
    d = tempfile.mkdtemp(prefix="tmp_reuse_", dir=HERE)
    try:
        yield d
    finally:
        shutil.rmtree(d)


def write_reuse(d, manifest, bodies, name="manifest.json"):
    os.makedirs(os.path.join(d, "raw"), exist_ok=True)
    for e in manifest["entries"]:
        if e["local_path"] and e["url"] in bodies:
            with open(os.path.join(d, e["local_path"]), "wb") as f:
                f.write(bodies[e["url"]])
            e["sha256"] = H.sha256_bytes(bodies[e["url"]])
    path = os.path.join(d, name)
    with open(path, "wb") as f:
        f.write(json.dumps(manifest, sort_keys=True).encode())
    with open(path, "rb") as f:
        return path, H.sha256_bytes(f.read())


def reuse_checks(ck):
    cik = 41
    c, specs = FX.case("RU", cik, [FX.L("41-A1", "2026-02-10")], rev=[FX.F(*FX.FY25, 7, "41-A1", "2026-02-10")],
                       rfc=None)
    bodies = {FX.surl(cik): specs[FX.surl(cik)][0][1], FX.curl(cik, FX.REV): specs[FX.curl(cik, FX.REV)][0][1]}
    sc = {"cases": [c], "specs": specs}
    rev, rfc = FX.curl(cik, FX.REV), FX.curl(cik, FX.RFC)
    with reuse_dir() as d:
        man = FX.reuse_manifest(cik, bodies[FX.surl(cik)], bodies[rev])
        path, mh = write_reuse(d, man, bodies)
        frozen = copy.deepcopy(man["entries"])
        v = H.verify_reuse(path, mh, frozen, d)
        ck.eq("RU1 verified states", [v[e["url"]]["state"] for e in frozen], ["REUSED_BODY", "REUSED_BODY",
                                                                             "NO_SUCH_CONCEPT"])
        ck.eq("RU1 the recorded 404 has no body file", os.listdir(os.path.join(d, "raw")), sorted(["rev.json",
                                                                                                    "sub.json"]))
        run, tr = run_sc(sc, reuse=v)
        ck.eq("RU2 reuse makes no request", (len(starts(run)), sum(tr.calls.values())), (0, 0))
        ck.eq("RU2 selection from reused inputs", (run.results["RU"]["final"]["outcome"],
                                                   run.results["RU"]["final"]["E"]), ("E_SELECTED", "2025-12-31"))
        # Two recorded 404s: both concepts without body files.
        man2 = copy.deepcopy(man)
        man2["entries"][1].update(http_status=404, local_path=None, sha256=None, bytes=None, note="attempt 1: HTTP 404")
        path2, mh2 = write_reuse(d, man2, {FX.surl(cik): bodies[FX.surl(cik)]}, "manifest2.json")
        v2 = H.verify_reuse(path2, mh2, copy.deepcopy(man2["entries"]), d)
        ck.eq("RU3 two recorded 404s verified without body files", [v2[rev]["state"], v2[rfc]["state"]],
              ["NO_SUCH_CONCEPT", "NO_SUCH_CONCEPT"])
        run, tr = run_sc(sc, reuse=v2)
        ck.eq("RU3 two recorded 404s: NO_VISIBLE, no request",
              (run.results["RU"]["final"]["outcome"], len(starts(run))), ("NO_VISIBLE_ANNUAL_REVENUE", 0))
        # Failures, each refused and never replaced by a fresh response.
        cases = []
        bad = dict(frozen[1], retrieved_at="2026-10-11T01:00:09+00:00")
        cases.append(("RU4 differing entry", path, mh, [frozen[0], bad, frozen[2]], None, "ENTRY_MISMATCH"))
        cases.append(("RU5 changed manifest", path, "0" * 64, frozen, None, "MANIFEST_HASH_MISMATCH"))
        cases.append(("RU6 frozen entry differs in its body hash", path, mh, [frozen[0], dict(frozen[1], sha256=None),
                                                                        frozen[2]], None, "ENTRY_MISMATCH"))
        for label, p, h, fz, _, want in cases:
            vv = H.verify_reuse(p, h, fz, d)
            ck.eq(f"{label}: refused", (vv[rev]["state"], vv[rev]["reason"]), ("REUSE_REFUSED", want))
        with open(os.path.join(d, "raw", "rev.json"), "ab") as f:
            f.write(b" ")
        vv = H.verify_reuse(path, mh, frozen, d)
        ck.eq("RU7 body hash mismatch: refused", (vv[rev]["state"], vv[rev]["reason"]), ("REUSE_REFUSED", "HASH_MISMATCH"))
        run, tr = run_sc(sc, reuse=vv)
        ck.eq("RU7 no fresh substitution", (tr.calls.get(rev, 0), run.results["RU"]["concept_states"]["Revenues"],
                                            run.results["RU"]["final"]["outcome"]),
              (0, "REUSE_REFUSED", "SELECTION_UNRESOLVED"))
        os.remove(os.path.join(d, "raw", "rev.json"))
        vv = H.verify_reuse(path, mh, frozen, d)
        ck.eq("RU8 missing body file: refused", (vv[rev]["state"], vv[rev]["reason"]), ("REUSE_REFUSED", "MISSING_FILE"))
        # Body-record rules on manifests that themselves record incomplete or escaping bodies.
        man3 = copy.deepcopy(man)
        man3["entries"][1].update(sha256=None, local_path=None)
        man3["entries"][2].update(sha256="ab" * 32)
        man3["entries"][0].update(local_path="../escape.json", sha256="cd" * 32)
        p3, h3 = write_reuse(d, man3, {}, "manifest3.json")
        v3 = H.verify_reuse(p3, h3, copy.deepcopy(man3["entries"]), d)
        ck.eq("RU9 body-record rules", [v3[e["url"]]["reason"] for e in man3["entries"]],
              ["PATH_OUTSIDE_ROOT", "BODY_RECORD_INCOMPLETE", "BODY_RECORD_INCOMPLETE"])
    # RU10 a reused page consumes the step-1 cap but no request.
    descs, pages = FX.filler(42, 21)
    c, specs = FX.case("RP", 42, [FX.L("42-A1", "2026-02-10")], descs, pages,
                       rev=[FX.F(*FX.FY25, 1, "42-A1", "2026-02-10")], rfc=None)
    p1 = FX.purl(FX.pname(42, 1))
    with reuse_dir() as d:
        man = {"entries": [{"bytes": 1, "cik": 42, "concept": None, "http_status": 200, "kind": "submissions_page",
                            "local_path": "raw/p1.json", "note": "attempt 1",
                            "retrieved_at": "2026-10-11T01:00:00+00:00", "sha256": None, "ticker": "SYN", "url": p1}]}
        path, mh = write_reuse(d, man, {p1: pages[p1][0][1]})
        v = H.verify_reuse(path, mh, copy.deepcopy(man["entries"]), d)
        run, tr = run_sc({"cases": [c], "specs": specs}, reuse=v)
        m = run.meta["RP"]
        ck.eq("RU10 reused page: no request, still within the step-1 plan, page 21 capped",
              (tr.calls.get(p1, 0), p1 in [FX.purl(n) for n in m["step1"]], m["step1_cap"]),
              (0, True, [FX.pname(42, 21)]))


def report_checks(ck, reports):
    banned = re.compile(r"\bPASS\b|\bFAIL\b|eligib|\bexcluded\b|no candidate exists|classified as", re.I)
    for sid, lines in reports:
        text = "\n".join(lines)
        ck.true(f"REP {sid.split()[0]} no eligibility, classification, PASS/FAIL or absence wording",
                not banned.search(text), banned.search(text).group(0) if banned.search(text) else "")
        finished = [x for x in lines if "| final:" in x]
        ck.true(f"REP {sid.split()[0]} K unestablished and snapshot not validated on every case",
                text.count("K_COVERAGE_UNESTABLISHED") == len(finished) and text.count("not validated") ==
                len(finished))
    a = [ln for sc in FX.scenarios()[:3] for ln in H.report(run_sc(sc)[0])]
    b = [ln for sc in FX.scenarios()[:3] for ln in H.report(run_sc(sc)[0])]
    ck.eq("REP deterministic output", a, b)


# ------------------------------------------------------------------------------------------------------------
@contextlib.contextmanager
def patched(name, fn):
    orig = getattr(H, name)
    setattr(H, name, fn(orig))
    try:
        yield
    finally:
        setattr(H, name, orig)


def negative_controls():
    controls = [
        ("NC1 selector drops a newer blocker", "select",
         lambda o: lambda st, rows: o(st, [r for r in rows if r["primary"] != "POTENTIAL_BLOCKER"]),
         [unit_checks, scenario_checks]),
        ("NC2 accounting resets totals on restart", "accounting",
         lambda o: lambda entries, s: o([e for e in entries if e["session"] == s], s), [restart_checks]),
        ("NC3 missing start treated as a known non-annual duration", "duration_status",
         lambda o: lambda f: (("KNOWN_NON_ANNUAL",) + o(f)[1:]) if f.get("start") is None and f.get("end") else o(f),
         [unit_checks]),
        ("NC4 a recorded 404 required to have a body file", "verify_reuse",
         lambda o: lambda *a: {u: (dict(r, state="REUSE_REFUSED", reason="MISSING_FILE")
                                   if r["state"] == "NO_SUCH_CONCEPT" else r) for u, r in o(*a).items()},
         [reuse_checks]),
        ("NC5 unknown bytes and elapsed treated as zero", "accounting",
         lambda o: lambda entries, s: dict(o(entries, s), unknown_bytes=[], unknown_elapsed=[]), [restart_checks]),
        ("NC6 U(D) > T treated as publication after T (row dropped)", "classify_row",
         lambda o: lambda rid, f, ev: (lambda r: dict(r, primary="PUBLISHED_AFTER_T")
                                       if r["primary"] == "POTENTIAL_BLOCKER"
                                       and r["availability"]["state"] == "AVAILABILITY_UNRESOLVED" else r)(o(rid, f, ev)),
         [unit_checks, scenario_checks]),
    ]
    lines = []
    for label, name, mutant, suites in controls:
        ck = Checker()
        with patched(name, mutant):
            for suite in suites:
                try:
                    suite(ck)
                except Exception as exc:                       # a crash also counts as detection
                    ck.failures.append(f"raised {type(exc).__name__}: {exc}")
        lines.append(f"  {label}: caught ({len(ck.failures)} expectation(s) fail; first: {ck.failures[0][:110]})"
                     if ck.failures else f"  {label}: NOT CAUGHT")
    return lines


def main():
    ck, reports = Checker(), []
    unit_checks(ck)
    scenario_checks(ck, reports)
    restart_checks(ck)
    reuse_checks(ck)
    report_checks(ck, reports)
    out = ["Comparison metadata/snapshot slice: offline preparation checks (synthetic only; network blocked).",
           "Not collection, not phase P, not analysis of any real issuer fact. Expected results are stated "
           "independently in fixtures.py and checks.py.", ""]
    out.append(f"Pinned helpers: {', '.join(f'{k} {v[:12]}' for k, v in H.verify_pins().items())}")
    out.append(f"Approved D6 configuration: {H.D6_CONFIG}")
    out.append("")
    out.append("Synthetic scenario reports:")
    for sid, lines in reports:
        out.append(f"[{sid}]")
        out += lines
    out.append("")
    out.append(f"Expectations checked: {ck.n}; not holding: {len(ck.failures)}")
    out += [f"  NOT HOLDING {x}" for x in ck.failures]
    out.append("Negative controls (each mutant must be caught):")
    nc = negative_controls()
    out += nc
    ok = not ck.failures and all("NOT CAUGHT" not in x for x in nc)
    out.append("")
    out.append("All expectations hold and every negative control is caught." if ok else "CHECKS DO NOT HOLD.")
    sys.stdout.write("\n".join(out) + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
