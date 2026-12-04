"""Reproduction of writer defects against writers.py as committed at 7ab273e (loaded from git; synthetic only).

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/reproduce_writers_r1.py
Network blocked. The 7ab273e writers source is read with `git show`, written to a temporary module in this
directory (removed afterwards) and imported, so the reproduction is independent of later edits. Runs are built in
temporary roots with harness_r3 and storage_r2 (and storage_driver_r2.py for a fresh-process crash).
"""
import hashlib
import importlib.util
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import urllib.request


def _blocked(*a, **k):
    raise RuntimeError("network access is blocked in this offline reproduction")


socket.socket = socket.create_connection = socket.getaddrinfo = _blocked
urllib.request.urlopen = _blocked

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
COMMIT = "7ab273ed9e6c7617f19745505e3605d78438006e"
sys.path.insert(0, HERE)
import slice_fixtures_r2 as FX2  # noqa: E402
import harness_r3 as H3  # noqa: E402
import storage_r2 as ST2  # noqa: E402

src = subprocess.run(["git", "-C", REPO, "show", f"{COMMIT}:diagnostics/comparison_metadata_snapshot/writers.py"],
                     capture_output=True, check=True).stdout
TMP_MOD = os.path.join(HERE, "tmp_writers_7ab273e.py")
with open(TMP_MOD, "wb") as f:
    f.write(src)
try:
    spec = importlib.util.spec_from_file_location("tmp_writers_7ab273e", TMP_MOD)
    W = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(W)
finally:
    os.remove(TMP_MOD)

LINES, OK = [], []


def item(label, ok, observed):
    OK.append(ok)
    LINES.append(f"{'REPRODUCED' if ok else 'NOT REPRODUCED'}  {label}")
    LINES.extend(f"    {x}" for x in observed)


def make_run(root, sc, *, config=None, stop_after=None):
    binding = {"run_id": "RUN-REPRO-W", "authorization": "AUTH-SYNTHETIC", "config": dict(H3.D6_CONFIG, **(config or {})),
               "T": H3.T.isoformat(), "cases": [[c["name"], c["cik"]] for c in sc["cases"]],
               "code_pins": dict({"harness_r3.py": W.sha_file("harness_r3.py"), "storage_r2.py": W.sha_file("storage_r2.py")},
                                 **H3.verify_pins()), "input_pins": {"fixtures": "synthetic"}}
    opened = ST2.open_run(root, binding, H3.accounting, "S1")
    H3.Run(sc["cases"], H3.Transport(sc["specs"]), opened["ledger"], opened["store"], session="S1",
           authorization="AUTH-SYNTHETIC", config=config, stop_after_requests=stop_after).run()


def rendered(root):
    r = W.render(root)
    man = json.loads(r["artifacts"]["manifest.json"])
    return man, r["artifacts"]["report.md"].decode()


def page_item(man, name):
    return next(i for i in man["cases"][0]["items"] if i.get("name") == name)


roots = []
try:
    c, specs = FX2.restart_case()
    p1 = FX2.pname(31, 1)
    # 1 one completed 503 on page 1, then the per-case limit (2) stops its retry: a recorded LIMIT stop.
    root = tempfile.mkdtemp(prefix="tmp_repro_writers_", dir=HERE)
    roots.append(root)
    make_run(root, {"cases": [c], "specs": dict(specs, **{FX2.purl(p1): [(503, b"")]})}, config={"per_case_requests": 2})
    man, rep = rendered(root)
    it = page_item(man, p1)
    item("1 a completed attempt whose retry was stopped by a recorded LIMIT is labelled INTERRUPTED_ATTEMPT",
         it["state"] == "INTERRUPTED_ATTEMPT" and [a["completion"] for a in it["attempts"]] == ["RECORDED"]
         and it["recorded_stops"][0]["reason"] == "LIMIT: PER_CASE_REQUESTS"
         and man["run_completeness"]["status"] == "INCOMPLETE_RUN",
         [f"page 1 state {it['state']}; attempt completions {[a['completion'] for a in it['attempts']]}; "
          f"recorded stops {[s['reason'] for s in it['recorded_stops']]}",
          f"run completeness {man['run_completeness']}"])
    # 2 a clean stop between retries: the attempt completed (503) and retries remain.
    root = tempfile.mkdtemp(prefix="tmp_repro_writers_", dir=HERE)
    roots.append(root)
    make_run(root, {"cases": [c], "specs": dict(specs, **{FX2.purl(p1): [(503, b""), specs[FX2.purl(p1)][0]]})},
             stop_after=2)
    man, rep = rendered(root)
    it = page_item(man, p1)
    item("2 a completed attempt with retries remaining after a clean stop is labelled INTERRUPTED_ATTEMPT",
         it["state"] == "INTERRUPTED_ATTEMPT" and [a["completion"] for a in it["attempts"]] == ["RECORDED"]
         and "INTERRUPTED_ATTEMPT" in rep,
         [f"page 1 state {it['state']}; attempt completions {[a['completion'] for a in it['attempts']]}"])
    # 3 a body stored but unsettled at a crash (storage case 4) is settled at render time without disclosure.
    root = tempfile.mkdtemp(prefix="tmp_repro_writers_", dir=HERE)
    roots.append(root)
    subprocess.run([sys.executable, "-I", os.path.join(HERE, "storage_driver_r2.py"), "--root", root, "--fault",
                    "ledger:after:attempt_end:3"], capture_output=True, timeout=120)
    man, rep = rendered(root)
    it = next(i for i in man["cases"][0]["items"] if i.get("name") == FX2.pname(14, 2))
    item("3 a stored-but-unsettled body is reported as parsed with no disclosure that the run never recorded it",
         (it["state"], it["route"], it["recorded_states"]) == ("PARSED", "STORED_UNSETTLED", [])
         and "STORED_UNSETTLED" not in rep and "settled at render" not in rep.lower(),
         [f"page 2 state {it['state']}, route {it['route']}, recorded states {it['recorded_states']}",
          "report mentions render-time settlement: " + str("STORED_UNSETTLED" in rep)])
finally:
    for r in roots:
        shutil.rmtree(r, ignore_errors=True)

out = [f"Reproduction against writers.py at {COMMIT[:7]} (loaded from git). Synthetic only; network blocked.",
       f"writers.py at {COMMIT[:7]}: sha256 {hashlib.sha256(src).hexdigest()}", ""]
out += LINES + ["", f"{sum(OK)} of {len(OK)} defects reproduced."]
sys.stdout.write("\n".join(out) + "\n")
sys.exit(0 if all(OK) else 1)
