"""Self-review reproduction: four integration defects against pipeline.py and writers.py as committed at 0e23884
(loaded from git into temporary modules beside the current files). Synthetic only; network blocked.

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/reproduce_selfreview.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import netblock  # noqa: E402,F401

import hashlib  # noqa: E402
import json  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
COMMIT = "0e23884"
import synthetic_campaign as CAMP  # noqa: E402

OLD = {}
for name in ("pipeline.py", "writers.py"):
    OLD[name] = subprocess.run(["git", "-C", REPO, "show", f"{COMMIT}:diagnostics/comparison_metadata_snapshot/{name}"],
                               capture_output=True, check=True).stdout
# The old pipeline imports `writers`; give it the old writers under a temporary name.
TMP_W, TMP_P = os.path.join(HERE, "tmp_sr_writers.py"), os.path.join(HERE, "tmp_sr_pipeline.py")
LINES, OK, roots = [], [], []


def item(label, ok, observed):
    OK.append(ok)
    LINES.append(f"{'REPRODUCED' if ok else 'NOT REPRODUCED'}  {label}")
    LINES.extend(f"    {x}" for x in observed)


def pipe(*args):
    p = subprocess.run([sys.executable, "-I", TMP_P] + [str(a) for a in args], capture_output=True, text=True,
                       timeout=600)
    return p.returncode, (json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else None)


def ledger(root):
    with open(os.path.join(root, "diagnostics", "comparison_metadata_snapshot", "ledger.jsonl"), "rb") as f:
        return [json.loads(x) for x in f.read().split(b"\n") if x]


try:
    # The renderer is the old writers plus one comment line, so its bytes differ from the writers.py the run's
    # binding pins (the pipeline pins the file on disk). R3 asks whether the artifacts record which code rendered them.
    RENDERER = OLD["writers.py"] + b"\n# renderer variant for the R3 reproduction\n"
    with open(TMP_W, "wb") as f:
        f.write(RENDERER)
    with open(TMP_P, "wb") as f:
        f.write(OLD["pipeline.py"].replace(b"import writers as W", b"import tmp_sr_writers as W"))
    # R1 a reused input altered between sessions
    root = tempfile.mkdtemp(prefix="tmp_selfreview_", dir=HERE)
    roots.append(root)
    prereg, script = CAMP.build(root)
    pipe("run", "--root", root, "--prereg", prereg, "--session", "S1", "--synthetic", script, "--stop-after", 10)
    pr = json.load(open(prereg))
    e = next(e for c in pr["census"]["cases"] if c["case"] == "SYN02" for e in c["reuse"]["submissions"])
    with open(os.path.join(root, e["local_path"]), "ab") as f:
        f.write(b" ")
    t0 = [r["t"] for r in ledger(root) if r["type"] == "session_stop"][-1]
    rc, res = pipe("run", "--root", root, "--prereg", prereg, "--session", "S2", "--t0", t0, "--synthetic", script)
    states = [(r["session"], r["state"]) for r in ledger(root) if r["type"] == "reused" and r["url"] == e["url"]]
    rrc, rres = pipe("render", "--root", root, "--prereg", prereg)
    item("R1 a reused input changed between sessions: the next session proceeds and dispatches; the run then "
         "cannot be rendered",
         rc == 0 and res["session_requests"] > 0 and states == [("S1", "REUSED_BODY"), ("S2", "REUSE_REFUSED")]
         and rrc == 3 and any(x.startswith("REUSE_INPUT_MISMATCH") for x in rres["refused"]),
         [f"session 2: rc {rc}, requests {res['session_requests']}; recorded reuse states {states}",
          f"render: rc {rrc}, refused {rres['refused']}"])
    # R2 a resumed session starting before the ledger's last recorded time
    root = tempfile.mkdtemp(prefix="tmp_selfreview_", dir=HERE)
    roots.append(root)
    prereg, script = CAMP.build(root)
    pipe("run", "--root", root, "--prereg", prereg, "--session", "S1", "--synthetic", script, "--stop-after", 10)
    last = max(r["t"] for r in ledger(root) if r.get("t") is not None)
    rc, res = pipe("run", "--root", root, "--prereg", prereg, "--session", "S2", "--t0", 0, "--synthetic", script,
                   "--stop-after", 1)
    s2 = next(r for r in ledger(root) if r["type"] == "session_start" and r["session"] == "S2")
    item("R2 a session may start before the ledger's last recorded time (timeline regression)",
         rc == 0 and s2["t"] == 0.0 and last > 0,
         [f"ledger's last recorded time {last}; session 2 accepted with start {s2['t']}"])
    # R3 / R4 the artifacts do not identify their renderer; the marker omits run completeness
    pipe("render", "--root", root, "--prereg", prereg)
    d = os.path.join(root, "diagnostics", "comparison_metadata_snapshot")
    man = json.load(open(os.path.join(d, "manifest.json")))
    mk = json.load(open(os.path.join(d, "artifacts.complete.json")))
    item("R3 the artifacts record the run-time writers pin, not the code that actually rendered them",
         "rendered_by" not in man and hashlib.sha256(RENDERER).hexdigest() not in json.dumps(man) + json.dumps(mk)
         and man["run"]["code_pins"]["writers.py"] != hashlib.sha256(RENDERER).hexdigest(),
         [f"binding writers pin equals the renderer: "
          f"{man['run']['code_pins']['writers.py'] == hashlib.sha256(RENDERER).hexdigest()}; renderer "
          f"{hashlib.sha256(RENDERER).hexdigest()[:16]}; renderer hash anywhere in the artifacts: "
          f"{hashlib.sha256(RENDERER).hexdigest() in json.dumps(man) + json.dumps(mk)}"])
    item("R4 the completion marker of an incomplete run does not say the run is incomplete",
         man["run_completeness"]["status"] == "INCOMPLETE_RUN" and sorted(mk) == ["artifacts", "format",
                                                                                  "source_ledger_sha256"],
         [f"run completeness {man['run_completeness']['status']}; marker keys {sorted(mk)}"])
finally:
    for p in (TMP_W, TMP_P):
        if os.path.exists(p):
            os.remove(p)
    for r in roots:
        shutil.rmtree(r, ignore_errors=True)

out = [f"Self-review reproduction against pipeline.py and writers.py at {COMMIT} (loaded from git). Synthetic only.",
       f"pipeline.py {hashlib.sha256(OLD['pipeline.py']).hexdigest()[:16]}, writers.py "
       f"{hashlib.sha256(OLD['writers.py']).hexdigest()[:16]}", ""]
out += LINES + ["", f"{sum(OK)} of {len(OK)} defects reproduced."]
sys.stdout.write("\n".join(out) + "\n")
sys.exit(0 if all(OK) else 1)
