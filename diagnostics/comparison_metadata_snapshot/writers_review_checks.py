"""Review checks for the repaired writers (current writers.py): unfinished-item states, render-time settlement,
census-E disclosure. Synthetic only; network blocked.

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/writers_review_checks.py
Expectations are hand-stated from the fixtures and read from the rendered files and the ledger.
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import urllib.request


def _blocked(*a, **k):
    raise RuntimeError("network access is blocked in these offline checks")


socket.socket = socket.create_connection = socket.getaddrinfo = _blocked
urllib.request.urlopen = _blocked

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import slice_fixtures_r2 as FX2  # noqa: E402
import harness_r3 as H3  # noqa: E402
import storage_r2 as ST2  # noqa: E402
import writers as W  # noqa: E402


class Checker:
    def __init__(self):
        self.n, self.failures = 0, []

    def eq(self, name, actual, expected):
        self.n += 1
        if actual != expected:
            self.failures.append(f"{name}: got {actual!r}, expected {expected!r}")


def make_run(root, sc, *, config=None, stop_after=None, census_E=None):
    binding = {"run_id": "RUN-REVIEW-W", "authorization": "AUTH-SYNTHETIC", "config": dict(H3.D6_CONFIG, **(config or {})),
               "T": H3.T.isoformat(), "cases": [[c["name"], c["cik"]] for c in sc["cases"]],
               "code_pins": dict({"harness_r3.py": W.sha_file("harness_r3.py"), "storage_r2.py": W.sha_file("storage_r2.py")},
                                 **H3.verify_pins()), "input_pins": {"fixtures": "synthetic"}}
    if census_E is not None:
        binding["census_E"] = census_E
    opened = ST2.open_run(root, binding, H3.accounting, "S1")
    H3.Run(sc["cases"], H3.Transport(sc["specs"]), opened["ledger"], opened["store"], session="S1",
           authorization="AUTH-SYNTHETIC", config=config, stop_after_requests=stop_after).run()


def render(root):
    W.write_artifacts(root, W.render(root))
    d = W.out_dir(root)
    with open(os.path.join(d, "manifest.json"), "rb") as f:
        man = json.loads(f.read())
    with open(os.path.join(d, "report.md"), "rb") as f:
        rep = f.read().decode()
    return man, rep


def items(man, case=0):
    return {i.get("name") or i.get("concept") or "submissions record": i for i in man["cases"][case]["items"]}


def suite(ck):
    roots = []
    try:
        c, specs = FX2.restart_case()
        p1 = FX2.pname(31, 1)
        # RV1 a completed 503 whose retry the per-case limit (2) stopped: its recorded stop is shown.
        root = tempfile.mkdtemp(prefix="tmp_wreview_", dir=HERE)
        roots.append(root)
        make_run(root, {"cases": [c], "specs": dict(specs, **{FX2.purl(p1): [(503, b"")]})}, config={"per_case_requests": 2})
        man, rep = render(root)
        it = items(man)
        ck.eq("RV1 recorded LIMIT shown for a completed attempt; run stopped by limits",
              (it[p1]["state"], man["run_completeness"]["status"], it["us-gaap:Revenues"]["state"]),
              ("LIMIT: PER_CASE_REQUESTS", "STOPPED_BY_LIMITS", "LIMIT: PER_CASE_REQUESTS"))
        # RV2 a clean stop between retries: completed attempt, retries remaining.
        root = tempfile.mkdtemp(prefix="tmp_wreview_", dir=HERE)
        roots.append(root)
        make_run(root, {"cases": [c], "specs": dict(specs, **{FX2.purl(p1): [(503, b""), specs[FX2.purl(p1)][0]]})},
                 stop_after=2)
        man, rep = render(root)
        it = items(man)
        want = "UNFINISHED: RETRIES_REMAINING (1 of 3 attempts recorded)"
        ck.eq("RV2 completed attempt with retries remaining", (it[p1]["state"], want in rep,
                                                               man["run_completeness"]["status"]),
              (want, True, "INCOMPLETE_RUN"))
        # RV3 stored but unsettled at a crash (storage case 4): settled at render, and disclosed.
        root = tempfile.mkdtemp(prefix="tmp_wreview_", dir=HERE)
        roots.append(root)
        subprocess.run([sys.executable, "-I", os.path.join(HERE, "storage_driver_r2.py"), "--root", root, "--fault",
                        "ledger:after:attempt_end:3"], capture_output=True, timeout=120)
        man, rep = render(root)
        p2 = FX2.pname(14, 2)
        it = items(man)
        ck.eq("RV3 render-time settlement in the manifest", (it[p2]["state"], it[p2]["route"], it[p2]["recorded_states"],
                                                             "settled_at_render" in it[p2]),
              ("PARSED", "STORED_UNSETTLED", [], True))
        ck.eq("RV3 render-time settlement in the report and in completeness",
              (f"the run recorded no parsed state: ['{p2}']" in rep, man["run_completeness"]["reasons"][:1],
               "SETTLED_AT_RENDER:1" in man["run_completeness"]["reasons"]),
              (True, ["UNCLOSED_SESSIONS:1"], True))
        # RV4 an open attempt later stopped by a recovery session stays INTERRUPTED_ATTEMPT (unknown consumption).
        root = tempfile.mkdtemp(prefix="tmp_wreview_", dir=HERE)
        roots.append(root)
        drv = os.path.join(HERE, "storage_driver_r2.py")
        subprocess.run([sys.executable, "-I", drv, "--root", root, "--fault", "ledger:after:attempt_start:3"],
                       capture_output=True, timeout=120)
        subprocess.run([sys.executable, "-I", drv, "--root", root, "--session", "S2", "--t0", "1000"],
                       capture_output=True, timeout=120)
        man, rep = render(root)
        it = items(man)
        ck.eq("RV4 open attempt stays interrupted despite a later recorded stop",
              (it[p2]["state"], [s["reason"] for s in it[p2]["recorded_stops"]]),
              ("INTERRUPTED_ATTEMPT", ["STOPPED: ACCOUNTING_UNKNOWN"]))
        # RV5 census E: absent, unresolved, and recorded (disclosure only; never substituted for the selected E).
        s01 = next(s for s in FX2.scenarios() if s["id"].startswith("S01"))
        for label, ce, want in (
                ("absent", None, "- Census E: not recorded (disclosure only)"),
                ("unresolved", {"status": "UNRESOLVED", "question": "Q-CE: census E source not fixed"},
                 "- Census E: UNRESOLVED in the binding (Q-CE: census E source not fixed) (disclosure only)"),
                ("recorded", {"values": {"S01": "2024-12-31"}, "source": "synthetic-table sha256 0000"},
                 "- Census E: 2024-12-31 (source synthetic-table sha256 0000) (disclosure only)")):
            root = tempfile.mkdtemp(prefix="tmp_wreview_", dir=HERE)
            roots.append(root)
            make_run(root, s01, census_E=ce)
            man, rep = render(root)
            ck.eq(f"RV5 census E {label} rendered and never substituted",
                  (want in rep, "- Final selection: ESTABLISHED E = 2025-12-31 (CONFIRMED)" in rep,
                   man["cases"][0]["census_E"] == want.split("Census E: ")[1].rsplit(" (disclosure only)", 1)[0]),
                  (True, True, True))
    finally:
        for r in roots:
            shutil.rmtree(r, ignore_errors=True)


def old_acquire(o):
    def acquire(self, case, url, kind):                     # the 7ab273e rule, for the negative control
        prior = self.acct()
        stored = url in self.raw_names and any(
            e["type"] == "attempt_end" and e["url"] == url and e["outcome"] == "ok" for e in self.ledger)
        if url in self.reuse or url in prior["final"] or stored:
            return H3.Run.acquire(self, case, url, kind)
        if prior["attempts"].get(url):
            return "INTERRUPTED_ATTEMPT", None, None
        stops = [e["reason"] for e in self.ledger if e["type"] == "not_attempted" and e["url"] == url]
        return (stops[-1] if stops else "UNFINISHED: NOT_REACHED"), None, None
    return acquire


CONTROLS = [
    ("NWR1 7ab273e unfinished-item rule restored", W.RenderRun, "acquire", old_acquire, ["RV1", "RV2"]),
    ("NWR2 render-time settlement not disclosed", W, "settled_at_render", lambda o: lambda run: [], ["RV3"]),
    ("NWR3 census E from the binding ignored", W, "census_e_text", lambda o: lambda b, c: "not recorded", ["RV5"]),
]


def main():
    ck = Checker()
    suite(ck)
    lines, ok = [], True
    for label, owner, name, mutant, intended in CONTROLS:
        orig = getattr(owner, name)
        setattr(owner, name, mutant(orig))
        c2, exc = Checker(), None
        try:
            suite(c2)
        except Exception as e:
            exc = f"{type(e).__name__}: {e}"
        finally:
            setattr(owner, name, orig)
        hits = [f for f in c2.failures if any(f.startswith(p) for p in intended)]
        good = exc is None and bool(hits)
        ok = ok and good
        lines.append(f"  {label}: {'caught on its intended check' if good else 'NOT CAUGHT AS INTENDED'} "
                     f"({len(hits)} intended, {len(c2.failures) - len(hits)} other; "
                     f"{'exception ' + exc[:80] if exc else 'no exception'})")
    ck.eq("no temporary root left behind", [d for d in os.listdir(HERE) if d.startswith("tmp_wreview_")], [])
    out = ["Writers review checks (current writers.py; synthetic only; network blocked).", "",
           f"Expectations checked: {ck.n}; not holding: {len(ck.failures)}"]
    out += [f"  NOT HOLDING {x}" for x in ck.failures]
    out += ["Negative controls:"] + lines
    good = ok and not ck.failures
    out += ["", "All expectations hold and every negative control is caught as intended." if good else "CHECKS DO NOT HOLD."]
    sys.stdout.write("\n".join(out) + "\n")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
