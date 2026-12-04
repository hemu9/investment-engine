"""End-to-end integration checks: preparation -> simulated acquisition/reuse -> durable storage -> selection and
metadata -> artifacts, every step a fresh `pipeline.py` process (synthetic only; network blocked).

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/integration_checks.py
Expectations are hand-stated from synthetic_campaign.py's fixtures. Assertions read the ledger bytes with an
independent reader (storage_checks.independent_ledger, which re-verifies every line), hash whole roots, and parse the
rendered artifacts. Temporary roots under this directory are removed; nothing is written at the real run locations.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import netblock  # noqa: E402

import hashlib  # noqa: E402
import json  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
import storage_checks as SC  # noqa: E402  (independent ledger reader; verifies earlier artifacts on import)
import slice_fixtures_r2 as FX2  # noqa: E402
import synthetic_chain as CAMP  # noqa: E402  (2026-11-02: the freeze chain)
import writers_checks as WC  # noqa: E402  (strip_sessions)

PIPE = os.path.join(HERE, "pipeline.py")
MUT = os.path.join(HERE, "pipeline_mutants.py")
OUT = os.path.join("diagnostics", "comparison_metadata_snapshot")
ARTS = ("manifest.json", "facts.jsonl", "report.md", "artifacts.complete.json")
FINALS = {"SYN01": "ESTABLISHED E = 2025-12-31 (CONFIRMED)", "SYN02": "ESTABLISHED E = 2025-12-31 (CONFIRMED)",
          "SYN03": "ESTABLISHED E = 2025-12-31 (CONFIRMED)",
          "SYN04": "GAP: SELECTION_UNRESOLVED (REMAINED_UNRESOLVED); provisional candidate only: None",
          "SYN05": "GAP: SELECTION_UNRESOLVED (LATE_EVIDENCE_CHANGE); provisional candidate only: 2024-12-31",
          "SYN06": "GAP: SELECTION_UNRESOLVED (REMAINED_UNRESOLVED); provisional candidate only: 2025-12-31",
          "SYN07": "ESTABLISHED E = 2025-12-31 (CONFIRMED)", "SYN08": "ESTABLISHED E = 2025-12-31 (CONFIRMED)",
          "SYN09": "GAP: SELECTION_UNRESOLVED (REMAINED_UNRESOLVED); provisional candidate only: None",
          "SYN10": "ESTABLISHED E = 2025-12-31 (CONFIRMED)",
          "SYN11": "GAP: SELECTION_UNRESOLVED (REMAINED_UNRESOLVED); provisional candidate only: None",
          "SYN12": "ESTABLISHED E = 2025-12-31 (CONFIRMED)", "SYN13": "ESTABLISHED E = 2025-12-31 (CONFIRMED)"}
REQUESTS = {"SYN01": 3, "SYN02": 0, "SYN03": 2, "SYN04": 2, "SYN05": 24, "SYN06": 3, "SYN07": 4, "SYN08": 3,
            "SYN09": 3, "SYN10": 13, "SYN11": 35, "SYN12": 29, "SYN13": 3}
FACT_ROWS = {"SYN01": 2, "SYN02": 1, "SYN03": 1, "SYN04": 0, "SYN05": 3, "SYN06": 2, "SYN07": 1, "SYN08": 1,
             "SYN09": 0, "SYN10": 1, "SYN11": 0, "SYN12": 1, "SYN13": 1}
ORDER = [f"SYN{i:02d}" for i in range(1, 14)]


class Checker:
    def __init__(self):
        self.n, self.failures = 0, []

    def eq(self, name, actual, expected):
        self.n += 1
        if actual != expected:
            self.failures.append(f"{name}: got {actual!r}, expected {expected!r}")


def with_authorization(args):
    """Revision of 2026-11-02: `run` needs the authorization record naming the freeze. A synthetic root holds one
    beside its freeze (synthetic_chain.build); it is passed explicitly unless the call names its own."""
    args = [str(a) for a in args]
    if args and args[0] in ("run", "prepare") and "--prereg" in args and "--authorization-record" not in args:
        auth = CAMP.auth_path(args[args.index("--prereg") + 1])
        if os.path.isfile(auth):
            args += ["--authorization-record", auth]
    return args


def pipe(*args, mutant=None):
    cmd = [sys.executable, "-I"] + ([MUT, mutant] if mutant else [PIPE]) + with_authorization(args)
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    try:
        return p.returncode, json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else None
    except ValueError:
        return p.returncode, {"unparsed": p.stdout[-300:], "stderr": p.stderr[-300:]}


def tmp():
    return tempfile.mkdtemp(prefix="tmp_integration_", dir=HERE)


def fresh(kind="main"):
    d = tmp()
    prereg, script = CAMP.build(d, kind)
    return d, prereg, script


def ledger(root):
    return SC.independent_ledger(root)


def starts(recs, **kw):
    return [r for r in recs if r["type"] == "attempt_start" and all(r.get(k) == v for k, v in kw.items())]


def sessions(root, prereg, script, *, stop_every=None, first=1, t0=0.0, mutant=None, limit=20):
    """Fresh process per session; each resumes at the previous session_stop time read from the ledger file."""
    n, statuses, res = first, [], None
    while n - first < limit:
        args = ["run", "--root", root, "--prereg", prereg, "--session", f"S{n}", "--t0", t0, "--synthetic", script]
        if stop_every:
            args += ["--stop-after", stop_every]
        rc, res = pipe(*args, mutant=mutant)
        statuses.append((rc, res.get("status") if res else None))
        if rc != 0 or not res or res.get("status") != "STOPPED_CLEANLY":
            break
        t0, n = [r["t"] for r in ledger(root)[0] if r["type"] == "session_stop"][-1], n + 1
    return statuses


def read_out(root):
    d, out = os.path.join(root, OUT), {}
    for n in ARTS:
        if os.path.isfile(os.path.join(d, n)):
            with open(os.path.join(d, n), "rb") as f:
                out[n] = f.read()
    return out


def sections(report):
    out = {}
    for part in report.split("\n### ")[1:]:
        out[part.split(" ", 1)[0]] = part
    return out


def source_snapshot(root):
    return {k: v for k, v in SC.snapshot(root).items()
            if os.path.basename(k) not in ARTS and ".partial." not in os.path.basename(k)}


def complete(root):
    out = read_out(root)
    if "artifacts.complete.json" not in out:
        return "INCOMPLETE"
    mk = json.loads(out["artifacts.complete.json"])
    return "COMPLETE" if all(n in out and hashlib.sha256(out[n]).hexdigest() == h for n, h in mk["artifacts"].items()) \
        else "INCOMPLETE"


# ------------------------------------------------------------------------------------------------------------
def ic1_main(ck, mutant=None, keep=False):
    root, prereg, script = fresh()
    statuses = sessions(root, prereg, script, mutant=mutant if mutant in ("fresh_fallback", "default_authorization")
                        else None)
    ck.eq("IC1 single fresh-process session completes", statuses, [(0, "COMPLETED")])
    recs, problems, _ = ledger(root)
    pre_render = copy_root(root) if keep else None
    before = source_snapshot(root)
    rc, res = pipe("render", "--root", root, "--prereg", prereg,
                   mutant=mutant if mutant == "render_via_durable_ledger" else None)
    out = read_out(root)
    ck.eq("IC1 ledger intact; render writes a complete set and leaves the source unchanged",
          (problems, rc, complete(root), source_snapshot(root) == before), ([], 0, "COMPLETE", True))
    if "report.md" not in out:
        return root, pre_render, out
    rep, man = out["report.md"].decode(), json.loads(out["manifest.json"])
    secs = sections(rep)
    ck.eq("IC1 cases in census order (report and manifest)", (list(secs), [c["case"] for c in man["cases"]]),
          (ORDER, ORDER))
    ck.eq("IC1 final selection per case", {c: next((ln[len("- Final selection: "):] for ln in secs.get(c, "").splitlines()
                                                    if ln.startswith("- Final selection: ")), None) for c in ORDER}, FINALS)
    ck.eq("IC1 requests per case from the ledger", {c: len(starts(recs, case=c)) for c in ORDER}, REQUESTS)
    items = {(c["case"], i.get("name") or i.get("concept") or "sub"): i for c in man["cases"] for i in c["items"]}
    rev4 = items.get(("SYN04", "us-gaap:Revenues"), {"state": None, "origin": None, "attempts": None})
    ck.eq("IC1 SYN04 refused reuse: no attempt in the ledger, none dispatched",
          (rev4["state"], rev4["origin"], rev4["attempts"], len(starts(recs, url=FX2.curl(9004, FX2.REV)))),
          ("REUSE_REFUSED", "reused", [], 0))
    ck.eq("IC1 SYN02 fully reused incl. a bodyless 404; SYN03 mixed delivery",
          ([items.get(("SYN02", k), {}).get("origin") for k in ("sub", "us-gaap:Revenues", "us-gaap:" + FX2.RFC)],
           items.get(("SYN02", "us-gaap:" + FX2.RFC), {}).get("state"),
           [items.get(("SYN03", k), {}).get("origin") for k in ("sub", FX2.pname(9003, 1), FX2.pname(9003, 2),
                                                               "us-gaap:Revenues", "us-gaap:" + FX2.RFC)]),
          (["reused"] * 3, "NO_SUCH_CONCEPT", ["reused", "reused", "fresh", "reused", "fresh"]))
    q = lambda i: items.get(("SYN10", FX2.pname(9010, i)), {})  # noqa: E731
    hdr = lambda i, h: ((q(i).get("transport_observations") or [{}])[0].get("headers") or {}).get(h)  # noqa: E731
    ck.eq("IC1 SYN10 transport behaviours through the whole path",
          ([q(i).get("state") for i in range(1, 7)], [len(q(i).get("attempts", [])) for i in range(1, 7)],
           hdr(1, "Retry-After"), hdr(2, "Location"),
           [a["outcome"] for a in q(3).get("attempts", [])], [a["outcome"] for a in q(4).get("attempts", [])],
           (q(4).get("attempts") or [{}])[0].get("bytes")),
          (["PARSED", "UNAVAILABLE", "PARSED", "PARSED", "UNPARSEABLE", "UNAVAILABLE"], [3, 1, 2, 2, 1, 1], "60",
           "https://data.sec.gov/submissions/elsewhere.json", ["timeout", "ok"], ["connection", "ok"], 10))
    body4 = dict(CAMP.main_cases()[9][1])[FX2.purl(FX2.pname(9010, 4))][0][1]
    ck.eq("IC1 the interrupted SYN10 page-4 bytes are preserved as an orphan, never evidence",
          [(o["kind"], o["sha256"], o["use"]) for o in man["orphans"]],
          [("PARTIAL_BODY", hashlib.sha256(body4[:10]).hexdigest(), "PRESERVED_NOT_EVIDENCE")])
    s11 = [items.get(("SYN11", FX2.pname(9011, i)), {}).get("state") for i in (1, 11, 12, 13, 20, 21, 22)]
    ck.eq("IC1 SYN11 retry exhaustion then the approved 35-request per-case limit; step-1 caps",
          (s11, items.get(("SYN11", "us-gaap:Revenues"), {}).get("state")),
          (["UNAVAILABLE", "UNAVAILABLE", "LIMIT: PER_CASE_REQUESTS", "LIMIT: PER_CASE_REQUESTS",
            "LIMIT: PER_CASE_REQUESTS", "CAP", "CAP"], "LIMIT: PER_CASE_REQUESTS"))
    ck.eq("IC1 run completeness and accounting", (man["run_completeness"], man["accounting"]["permits_requests"],
                                                  man["accounting"]["known"]["aggregate_requests"]),
          ({"status": "STOPPED_BY_LIMITS", "reasons": ["RECORDED_LIMIT_STOPS:11"]}, True, 124))
    facts = [json.loads(x) for x in out["facts.jsonl"].decode().splitlines()]
    ck.eq("IC1 fact rows per case (none invented for refused, mismatched or limited responses)",
          {c: sum(1 for f in facts if f["case"] == c) for c in ORDER}, FACT_ROWS)
    want = ["U_s membership UNRESOLVED 9007-Q1: ['AVAILABILITY_UNRESOLVED@2026-09-30']",
            "U_s membership UNRESOLVED 9007-X: ['CONFLICTING_LISTINGS']",
            "NO LISTING CROSS-CHECK: submissions record UNUSABLE_IDENTITY (MISMATCHED_CIK)",
            "U_s determination: INCOMPLETE ['UNRESOLVED_MEMBERSHIP:1', 'UNIDENTIFIED_LISTINGS:1']",
            "Census E: UNRESOLVED in the binding (Q-CE (synthetic run)) (disclosure only)",
            "- Metadata enumeration, notion (a): INCOMPLETE ['CAP:CIK0000009012-submissions-027.json', "
            "'CAP:CIK0000009012-submissions-028.json']"]
    ck.eq("IC1 report distinctions", [w for w in want if w not in rep], [])
    ck.eq("IC1 SYN09 concept identity mismatch is UNPARSEABLE", (items.get(("SYN09", "us-gaap:Revenues"), {}).get("state"),
                                                                 items.get(("SYN09", "us-gaap:Revenues"), {}).get("reason")),
          ("UNPARSEABLE", "MISMATCHED_CIK"))
    return root, pre_render, out


def normalized(obj):
    """Session-scoped history removed for comparing equivalent runs: session IDs (writers_checks.strip_sessions,
    which also collapses per-session reuse events), and recorded stops repeated by every later session, collapsed to
    their distinct reasons. Everything else is compared."""
    obj = WC.strip_sessions(obj)

    def walk(x):
        if isinstance(x, dict):
            y = {k: walk(v) for k, v in x.items()}
            if isinstance(y.get("recorded_stops"), list):
                y["recorded_stops"] = sorted({json.dumps(r, sort_keys=True) for r in y["recorded_stops"]})
            return y
        if isinstance(x, list):
            return [walk(v) for v in x]
        return x
    return walk(obj)


def copy_root(root):
    d = tmp()
    shutil.copytree(root, os.path.join(d, "r"))
    return os.path.join(d, "r")


def ic2_resumed(ck, base_out, base_root, mutant=None):
    root, prereg, script = fresh()
    statuses = sessions(root, prereg, script, stop_every=25, mutant=mutant)
    recs = ledger(root)[0]
    base = ledger(base_root)[0]
    ck.eq("IC2 five fresh-process sessions of 25, 25, 25, 25 and 24 requests",
          (statuses, [len(starts(recs, session=f"S{i}")) for i in range(1, 6)]),
          ([(0, "STOPPED_CLEANLY")] * 4 + [(0, "COMPLETED")], [25, 25, 25, 25, 24]))
    ck.eq("IC2 dispatch URLs and times equal the uninterrupted run",
          ([(s["url"], s["t"]) for s in starts(recs)]) == [(s["url"], s["t"]) for s in starts(base)], True)
    import harness_r3 as H3
    ck.eq("IC2 cumulative elapsed equals the uninterrupted run",
          round(H3.accounting(recs, "X")["closed_elapsed"], 6), round(H3.accounting(base, "X")["closed_elapsed"], 6))
    rc, _ = pipe("render", "--root", root, "--prereg", prereg)
    out = read_out(root)
    if "manifest.json" not in out:
        ck.eq("IC2 render", rc, 0)
        return
    ck.eq("IC2 artifacts equal the uninterrupted run's apart from session-scoped history",
          (normalized(json.loads(out["manifest.json"])["cases"]) ==
           normalized(json.loads(base_out["manifest.json"])["cases"]),
           [WC.strip_sessions(json.loads(x)) for x in out["facts.jsonl"].decode().splitlines()] ==
           [WC.strip_sessions(json.loads(x)) for x in base_out["facts.jsonl"].decode().splitlines()],
           out["report.md"].decode().split("## Cases")[1] == base_out["report.md"].decode().split("## Cases")[1]),
          (True, True, True))


def ic3_determinism(ck, base_root, base_out):
    root, prereg, script = fresh()
    sessions(root, prereg, script)
    pipe("render", "--root", root, "--prereg", prereg)
    with open(os.path.join(root, OUT, "ledger.jsonl"), "rb") as f, \
            open(os.path.join(base_root, OUT, "ledger.jsonl"), "rb") as g:
        same_ledger = f.read() == g.read()
    ck.eq("IC3 an independent rerun gives byte-identical ledger and artifacts", (same_ledger, read_out(root) == base_out),
          (True, True))


def ic4_persistence_crash(ck):
    root, prereg, script = fresh()
    rc, _ = pipe("run", "--root", root, "--prereg", prereg, "--session", "S1", "--synthetic", script,
                 "--storage-fault", "store:partial:40")
    recs1, _, bytes1 = ledger(root)
    other = os.path.join(root, "other_authorization.json")         # a second record, written before the snapshot
    with open(prereg, "rb") as f:
        fb = f.read()
    with open(other, "wb") as f:
        f.write(CAMP.P.dump(CAMP.authorization_record(fb, json.loads(fb)["run_id"], "AUTH-OTHER")))
    snap = SC.snapshot(root)
    ck.eq("IC4 session 1 killed during the 40th body write", (rc, [r["type"] for r in recs1].count("session_stop")), (77, 0))
    rc, res = pipe("run", "--root", root, "--prereg", prereg, "--session", "S1", "--t0", 1000, "--synthetic", script)
    ck.eq("IC4 reusing session ID S1 refused; no byte changed", (rc, res.get("refused"), SC.snapshot(root) == snap),
          (3, ["SESSION_ID_REUSED S1"], True))
    rc, res = pipe("run", "--root", root, "--prereg", prereg, "--session", "S2", "--t0", 1000, "--synthetic", script,
                   "--authorization-record", other)
    ck.eq("IC4 mismatched authorization refused; no byte changed", (rc, res.get("refused"), SC.snapshot(root) == snap),
          (3, ["INCOMPATIBLE_RUN: authorization", "INCOMPATIBLE_RUN: input_pins"], True))
    rc, res = pipe("run", "--root", root, "--prereg", prereg, "--session", "S2", "--t0", 1000, "--synthetic", script)
    recs2, problems, bytes2 = ledger(root)
    ck.eq("IC4 a new session dispatches nothing; session-1 bytes an unchanged prefix",
          (rc, res.get("session_requests"), bytes2[:len(bytes1)] == bytes1, problems), (0, 0, True, []))
    pipe("render", "--root", root, "--prereg", prereg)
    out = read_out(root)
    man = json.loads(out["manifest.json"])
    open_attempts = [(c["case"], i["url"]) for c in man["cases"] for i in c["items"]
                     if any(a["completion"] == "NO_ATTEMPT_END" for a in i["attempts"])]
    partial = [o for o in man["orphans"] if o["kind"] == "PARTIAL_BODY" and o["name"].endswith(".part")]
    ck.eq("IC4 render: one interrupted attempt, its partial body an orphan, unknowns kept, no request permitted",
          (len(open_attempts), len(partial), bool(partial) and partial[0]["name"].split("_", 1)[1][:-5] ==
           open_attempts[0][1].rsplit("/", 1)[-1] if open_attempts else None,
           man["accounting"]["permits_requests"], len(man["accounting"]["unknown_bytes"]),
           man["accounting"]["unknown_elapsed"], man["run_completeness"]["status"]),
          (1, 1, True, False, 1, ["session S1: no session_stop"], "INCOMPLETE_RUN"))
    ck.eq("IC4 report shows the unknowns", "- New requests permitted under this authorization: NO" in out["report.md"].decode(),
          True)


def ic5_output_crash(ck, pre_render, base_out):
    prereg = os.path.join(pre_render, "synthetic_freeze.json")
    rc, _ = pipe("render", "--root", pre_render, "--prereg", prereg, "--writer-fault", "writer:after_artifact:1")
    ck.eq("IC5 render killed after one artifact: no marker, set incomplete",
          (rc, sorted(read_out(pre_render)), complete(pre_render)), (77, ["manifest.json"], "INCOMPLETE"))
    rc, res = pipe("render", "--root", pre_render, "--prereg", prereg)
    ck.eq("IC5 rerun reuses the finished artifact and completes; bytes equal the uninterrupted render",
          (rc, res["reused"], complete(pre_render), read_out(pre_render) == base_out),
          (0, ["manifest.json"], "COMPLETE", True))


def ic6_budgets(ck):
    import harness_r3 as H3
    for kind, check in (
            ("agg_requests", lambda recs, man: (
                len(starts(recs)),
                [next(i["state"] for i in man["cases"][12]["items"] if i.get("name") == FX2.pname(9113, n))
                 for n in (21, 23, 24, 26, 27)],
                next(i["state"] for i in man["cases"][11]["items"] if i.get("name") == FX2.pname(9112, 26)))),
            ("case_bytes", lambda recs, man: (
                [i["state"] for i in man["cases"][0]["items"] if i.get("kind") == "page"],
                (lambda b: (b > 15_000_000, b - [e for e in recs if e["type"] == "attempt_end"][-1]["bytes"] < 15_000_000))(
                    sum(e["bytes"] for e in recs if e["type"] == "attempt_end")))),
            ("agg_bytes_reduced", lambda recs, man: (
                [[i["state"] for i in c["items"] if i["kind"] in ("submissions", "page")] for c in man["cases"]],
                man["run"]["config"]["aggregate_bytes"])),
            ("elapsed", lambda recs, man: (
                len(starts(recs)), round(H3.accounting(recs, "X")["closed_elapsed"], 6),
                next(i["state"] for i in man["cases"][11]["items"] if i.get("name") == FX2.pname(9312, 17)),
                next(i["state"] for i in man["cases"][11]["items"] if i.get("name") == FX2.pname(9312, 18)),
                man["cases"][12]["items"][0]["state"]))):
        root, prereg, script = fresh(kind)
        try:
            sessions(root, prereg, script)
            pipe("render", "--root", root, "--prereg", prereg)
            out = read_out(root)
            got = check(ledger(root)[0], json.loads(out["manifest.json"])) if "manifest.json" in out else None
            want = {"agg_requests": (400, ["PARSED", "PARSED", "LIMIT: AGGREGATE_REQUESTS", "LIMIT: AGGREGATE_REQUESTS",
                                           "CAP"], "PARSED"),
                    "case_bytes": (["PARSED"] * 4 + ["LIMIT: CASE_BYTES"] * 2, (True, True)),
                    "agg_bytes_reduced": ([["PARSED", "PARSED", "PARSED"],
                                           ["PARSED", "PARSED", "LIMIT: AGGREGATE_BYTES"],
                                           ["LIMIT: AGGREGATE_BYTES"]], 2_500_000),
                    "elapsed": (249, 7221.0, "PARSED", "LIMIT: ELAPSED", "LIMIT: ELAPSED")}[kind]
            ck.eq(f"IC6 {kind} threshold", got, want)
        finally:
            shutil.rmtree(root, ignore_errors=True)


def real_shaped_test_freeze(root):
    import prereg as P
    with open(P.CANDIDATE, "rb") as f:
        fz = P.dump(P.make_freeze(f.read(), "RUN-TEST-NOT-AUTHORIZED", CAMP.UA))
    path, auth = os.path.join(root, "test_real_shaped_freeze.json"), os.path.join(root, "test_authorization.json")
    with open(path, "wb") as f:
        f.write(fz)
    rec = dict(CAMP.authorization_record(fz, "RUN-TEST-NOT-AUTHORIZED", "TEST-NOT-AN-OWNER-DECISION"), synthetic=False)
    with open(auth, "wb") as f:
        f.write(P.dump(rec))
    return path, auth


# SR10-1 (2026-11-03): IC7 reaches the real live I/O with the REAL candidate at the repository root, so it runs in a
# driver that replaces netblock.lift and storage_r2.open_run with a raising sentinel. Nothing can be sent or written at
# the real run location, whatever transport.LIVE_EXECUTION_AVAILABLE says. IC7 checks the committed state of the flag
# (its expectation follows that state, so the owner's E-1 change needs no change here); IC7b and IC7c force each state
# in-process, so both are always exercised.
IC7_DRIVER = r"""
import contextlib, io, json, sys
SLICE, MODE = sys.argv[1], sys.argv[2]
sys.path.insert(0, SLICE)
import netblock, pipeline as PL
class Sentinel(RuntimeError):
    pass
def stop(*a, **k):
    raise Sentinel("TEST_SENTINEL: the network block would be lifted, or the run location written")
netblock.lift = stop
PL.ST2.open_run = stop
if MODE in ("flag_on", "flag_off"):                 # in this process only; the file is unchanged
    PL.TR.LIVE_EXECUTION_AVAILABLE = MODE == "flag_on"
buf = io.StringIO()
try:
    with contextlib.redirect_stdout(buf):
        rc = PL.main(sys.argv[3:])
    res, stopped = json.loads(buf.getvalue().strip().splitlines()[-1]), None
except Sentinel as e:
    rc, res, stopped = None, {}, str(e)
print(json.dumps({"rc": rc, "refused": res.get("refused"), "stopped": stopped, "blocked": netblock.is_blocked()}))
"""


def ic7_live(mode, *args):
    p = subprocess.run([sys.executable, "-I", "-c", IC7_DRIVER, HERE, mode] + [str(a) for a in args],
                       capture_output=True, text=True, timeout=900)
    return json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else {"stderr": p.stderr[-300:]}


def ic7_guards(ck, mutant=None):
    root, prereg, script = fresh()
    try:
        before = sorted(os.listdir(root))
        rc, res = pipe("run", "--root", root, "--prereg", prereg, "--session", "S1", "--live")
        ck.eq("IC7 a synthetic freeze cannot run live; nothing written",
              (rc, res.get("refused"), sorted(os.listdir(root))), (3, ["SYNTHETIC_FREEZE_CANNOT_RUN_LIVE"], before))
        # A real-shaped TEST freeze: the current candidate with an invented, non-routable User-Agent, and a TEST
        # authorization record naming it. Temporary; never committed; not an owner decision.
        nonsyn, nonsyn_auth = real_shaped_test_freeze(root)
        before = sorted(os.listdir(root))
        args = ["run", "--root", REPO, "--prereg", nonsyn, "--authorization-record", nonsyn_auth, "--session", "S1",
                "--live"]
        sentinel = "TEST_SENTINEL: the network block would be lifted, or the run location written"
        import transport as TR
        enabled = TR.LIVE_EXECUTION_AVAILABLE

        def observed(res):
            return (res.get("rc"), (res.get("refused") or [""])[0].split(":")[0], res.get("stopped"), res.get("blocked"),
                    sorted(os.listdir(root)), os.path.exists(os.path.join(REPO, OUT, "ledger.jsonl")),
                    os.path.exists(os.path.join(REPO, "data", "comparison_metadata_snapshot")))
        refused_off = (4, "LIVE_EXECUTION_UNAVAILABLE", None, True, before, False, False)
        stopped_on = (None, "", sentinel, True, before, False, False)
        ck.eq("IC7 a consistent real-shaped freeze passes every check and reaches the live I/O, which refuses while live "
              "execution is unavailable (exit 4) and otherwise stops at the sentinel; nothing sent or written at the real "
              "run location (committed state of the flag)", observed(ic7_live("as_committed", *args)),
              stopped_on if enabled else refused_off)
        ck.eq("IC7b with live execution forced on in-process (E-1), the same check stops at the sentinel: nothing sent "
              "or written at the real run location", observed(ic7_live("flag_on", *args)), stopped_on)
        ck.eq("IC7c with live execution forced off in-process, the same check is refused by the opener (exit 4); "
              "nothing written", observed(ic7_live("flag_off", *args)), refused_off)
        rc, res = pipe("run", "--root", root, "--prereg", nonsyn, "--authorization-record", nonsyn_auth, "--session",
                       "S1", "--synthetic", script, mutant=mutant)
        ck.eq("IC7 synthetic mode refuses a non-synthetic preregistration",
              (rc, (res or {}).get("refused"), os.path.exists(os.path.join(root, OUT, "ledger.jsonl"))),
              (3, ["SYNTHETIC_MODE_REQUIRES_A_SYNTHETIC_FREEZE"], False))
        real_before = [p_ for p_ in (os.path.join(REPO, OUT, "ledger.jsonl"), os.path.join(REPO, "data",
                                                                                           "comparison_metadata_snapshot"))
                       if os.path.exists(p_)]
        rc1, res1 = pipe("run", "--root", REPO, "--prereg", prereg, "--session", "S1", "--synthetic", script)
        rc2, res2 = pipe("render", "--root", REPO, "--prereg", prereg)
        ck.eq("IC7 the repository's real run locations refused for run and render; nothing created there",
              (rc1, res1.get("refused"), rc2, res2.get("refused"),
               [p_ for p_ in (os.path.join(REPO, OUT, "ledger.jsonl"), os.path.join(REPO, "data",
                                                                                    "comparison_metadata_snapshot"))
                if os.path.exists(p_)]),
              (3, ["INPUT_PIN_MISSING_FILE reuse/manifest.json", "REAL_RUN_LOCATION"], 3,
               ["INPUT_PIN_MISSING_FILE reuse/manifest.json", "REAL_RUN_LOCATION"], real_before))
        ck.eq("IC7 network entry points blocked in this process", [b for _, b in netblock.proof()], [True] * 4)
    finally:
        shutil.rmtree(root, ignore_errors=True)


CONTROLS = [   # (label, mutant, scenario, intended prefixes)
    ("NI1 synthetic-mode guard off (a non-synthetic preregistration run)", "synthetic_guard_off", "ic7",
     ["IC7 synthetic mode refuses"]),
    ("NI2 fresh fallback for a refused reuse input", "fresh_fallback", "ic1", ["IC1 SYN04 refused reuse"]),
    ("NI3 render through the durable source ledger", "render_via_durable_ledger", "ic1",
     ["IC1 ledger intact; render writes a complete set and leaves the source unchanged"]),
    ("NI4 session authorization not taken from the preregistration", "default_authorization", "ic1",
     ["IC1 single fresh-process session completes"]),
    ("NI5 resumed sessions restart the clock at 0", "t0_reset", "ic2", ["IC2 cumulative elapsed"]),
]


def main():
    real = [os.path.join(REPO, OUT, n) for n in ("preregistration.json", "manifest.json", "ledger.jsonl", "facts.jsonl",
                                                 "report.md")] + [os.path.join(REPO, "data", "comparison_metadata_snapshot")]
    real_before = [p for p in real if os.path.exists(p)]
    ck = Checker()
    base_root, pre_render, base_out = ic1_main(ck, keep=True)
    ic2_resumed(ck, base_out, base_root)
    ic3_determinism(ck, base_root, base_out)
    ic4_persistence_crash(ck)
    ic5_output_crash(ck, pre_render, base_out)
    ic6_budgets(ck)
    ic7_guards(ck)
    lines, ok = [], True
    for label, mutant, scen, intended in CONTROLS:
        c2, exc = Checker(), None
        try:
            if scen == "ic1":
                ic1_main(c2, mutant=mutant)
            elif scen == "ic2":
                ic2_resumed(c2, base_out, base_root, mutant=mutant)
            else:
                ic7_guards(c2, mutant=mutant)
        except Exception as e:
            exc = f"{type(e).__name__}: {e}"
        hits = [f for f in c2.failures if any(f.startswith(p) for p in intended)]
        good = exc is None and bool(hits)
        ok = ok and good
        lines.append(f"  {label}: {'caught on its intended check' if good else 'NOT CAUGHT AS INTENDED'} "
                     f"({len(hits)} intended, {len(c2.failures) - len(hits)} other; "
                     f"{'exception ' + exc[:90] if exc else 'no exception'})")
    for d in os.listdir(HERE):
        if d.startswith("tmp_integration_"):
            shutil.rmtree(os.path.join(HERE, d), ignore_errors=True)
    ck.eq("nothing created at the real run locations", [p for p in real if os.path.exists(p)], real_before)
    out = ["End-to-end integration checks (synthetic 13-case campaign; fresh pipeline.py processes; network blocked).",
           "No real issuer, CIK or fact. Not collection; not a preregistration freeze.", "",
           f"Expectations checked: {ck.n}; not holding: {len(ck.failures)}"]
    out += [f"  NOT HOLDING {x}" for x in ck.failures]
    out += ["Negative controls (each must fail on its intended check, without an unrelated exception):"] + lines
    good = ok and not ck.failures
    out += ["", "Limits: mocked I/O and a fake clock; one local filesystem; the aggregate-byte threshold is exercised here",
            "at reduced scale (2.5 MB, labelled) and at full scale in acceptance_checks.py; no real transport, TLS,",
            "server behaviour or real data.", "",
            "All expectations hold and every negative control is caught as intended." if good else "CHECKS DO NOT HOLD."]
    sys.stdout.write("\n".join(out) + "\n")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
