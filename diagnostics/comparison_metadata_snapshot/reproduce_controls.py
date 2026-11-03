"""Reproduction of execution-control gaps against the reviewed checkpoint dec43ae (2026-11-02). Synthetic only;
network blocked; fresh processes.

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/reproduce_controls.py
dec43ae is checked out into a temporary git worktree (removed afterwards) and its own pipeline.py, writers.py and
synthetic_campaign.py run there, so this reproduction is independent of later edits.

  EC-1 a preregistration's pins are not checked at the point of use: a session runs with a preregistration that pins
       transport.py to a hash it does not have;
  EC-2 most loaded repository modules are unpinned: the run binding pins 8 files, while the entry point loads more;
  EC-4 render accepts a preregistration other than the run's, and the completion marker does not name one;
  EC-5 a session may append to a run whose artifacts are already published; the published set still reports COMPLETE;
  EC-6 a refusal raised after the run binding is written leaves a ledger behind (refusal with mutation).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
COMMIT = "dec43ae13be3cc5180115d2d36d398bf59d3c3ec"
DRIVER = r'''
import json, os, shutil, subprocess, sys
SLICE, TMP = sys.argv[1], sys.argv[2]
sys.path.insert(0, SLICE)
import netblock, synthetic_campaign as C, writers as W, pins_probe
def pipe(*a):
    p = subprocess.run([sys.executable, "-I", os.path.join(SLICE, "pipeline.py")] + [str(x) for x in a],
                       capture_output=True, text=True, timeout=600)
    last = p.stdout.strip().splitlines()[-1] if p.stdout.strip() else "{}"
    try:
        return p.returncode, json.loads(last), (p.stderr.strip().splitlines() or [""])[-1]
    except ValueError:
        return p.returncode, {}, (p.stderr.strip().splitlines() or [""])[-1]
def led(root):
    path = os.path.join(root, "diagnostics", "comparison_metadata_snapshot", "ledger.jsonl")
    return [json.loads(x) for x in open(path, "rb").read().split(b"\n") if x] if os.path.exists(path) else None
out = {}
# EC-1
r = os.path.join(TMP, "ec1"); os.makedirs(r)
pr, sc = C.build(r)
p = json.load(open(pr)); p["code_pins"] = {"diagnostics/comparison_metadata_snapshot/transport.py": "0" * 64}
json.dump(p, open(pr, "w"))
rc, res, _ = pipe("run", "--root", r, "--prereg", pr, "--session", "S1", "--synthetic", sc)
out["EC-1"] = [rc, res.get("status"), res.get("session_requests")]
# EC-2
b = led(r)[0]
out["EC-2"] = [sorted(b["code_pins"]), pins_probe.loaded()]
# EC-4
ra = os.path.join(TMP, "ec4a"); os.makedirs(ra)
pa, sa = C.build(ra)
pipe("run", "--root", ra, "--prereg", pa, "--session", "S1", "--synthetic", sa)
q = json.load(open(pa)); q["run_id"] = "RUN-SYNTHETIC-OTHER"; q["authorization"] = "AUTH-OTHER"
q["configuration"]["case_bytes"] = 1                     # another run's preregistration, same reuse inputs
pb = os.path.join(TMP, "other_prereg.json"); json.dump(q, open(pb, "w"))
rc, res, _ = pipe("render", "--root", ra, "--prereg", pb)
mk = json.load(open(os.path.join(ra, "diagnostics", "comparison_metadata_snapshot", "artifacts.complete.json")))
out["EC-4"] = [rc, res.get("status"), json.load(open(pa))["run_id"], json.load(open(pb))["run_id"], sorted(mk)]
# EC-5
r5 = os.path.join(TMP, "ec5"); os.makedirs(r5)
p5, s5 = C.build(r5)
pipe("run", "--root", r5, "--prereg", p5, "--session", "S1", "--synthetic", s5, "--stop-after", 10)
pipe("render", "--root", r5, "--prereg", p5)
rc, res, _ = pipe("run", "--root", r5, "--prereg", p5, "--session", "S2", "--synthetic", s5)
out["EC-5"] = [rc, res.get("status"), res.get("session_requests"), W.artifact_set_status(r5)]
# EC-6
r6 = os.path.join(TMP, "ec6"); os.makedirs(r6)
p6, s6 = C.build(r6)
q = json.load(open(p6)); q["synthetic_user_agent"] = "investment-engine-research contact@example.com"; json.dump(q, open(p6, "w"))
rc, res, err = pipe("run", "--root", r6, "--prereg", p6, "--session", "S1", "--synthetic", s6)
l6 = led(r6)
out["EC-6"] = [rc, err, [e["type"] for e in l6] if l6 else None]
print(json.dumps(out))
'''
PROBE = r'''
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
def loaded():
    code = ("import sys, json, os; sys.path.insert(0, %r); import pipeline; R = os.path.realpath(%r); "
            "print(json.dumps(sorted(os.path.relpath(os.path.realpath(m.__file__), R) for m in list(sys.modules.values()) "
            "if getattr(m, '__file__', None) and os.path.realpath(m.__file__).startswith(R + os.sep))))"
            % (HERE, os.path.join(HERE, "..", "..")))
    return json.loads(subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True,
                                     check=True).stdout)
'''


def main():
    tmpd = tempfile.mkdtemp(prefix="repro_controls_")
    wt = os.path.join(tmpd, "wt")
    try:
        subprocess.run(["git", "-C", REPO, "worktree", "add", "-q", "--detach", wt, COMMIT], check=True)
        slice_dir = os.path.join(wt, "diagnostics", "comparison_metadata_snapshot")
        with open(os.path.join(slice_dir, "pins_probe.py"), "w") as f:      # a probe beside dec43ae's code, not under test
            f.write(PROBE)
        work = os.path.join(tmpd, "work")
        os.makedirs(work)
        p = subprocess.run([sys.executable, "-I", "-c", DRIVER, slice_dir, work], capture_output=True, text=True,
                           timeout=1800)
        if not p.stdout.strip():
            sys.stdout.write("DRIVER FAILED\n" + p.stderr[-3000:] + "\n")
            return 1
        res = json.loads(p.stdout.strip().splitlines()[-1])
        ec1, (pinned, loaded), ec4, ec5, ec6 = res["EC-1"], res["EC-2"], res["EC-4"], res["EC-5"], res["EC-6"]
        unpinned = [m for m in loaded if not any(m.endswith(k) for k in pinned)]
        items = [
            ("EC-1 a preregistration pinning transport.py to a wrong hash still runs (pins not checked at use)",
             ec1[0] == 0 and ec1[1] == "COMPLETED", f"exit {ec1[0]}, status {ec1[1]}, requests {ec1[2]}"),
            ("EC-2 the run binding pins a few files while the entry point loads many unpinned repository modules",
             len(unpinned) > 0, f"binding pins {len(pinned)}: {pinned}; modules loaded {len(loaded)}; "
                                f"unpinned {len(unpinned)}, e.g. {unpinned[:4]}"),
            ("EC-4 render accepts another run's preregistration; the marker names no preregistration",
             ec4[0] == 0 and ec4[2] != ec4[3] and not any("prereg" in k or "run_id" in k for k in ec4[4]),
             f"render exit {ec4[0]} {ec4[1]}; run {ec4[2]} rendered with the preregistration of {ec4[3]}; "
             f"marker keys {ec4[4]}"),
            ("EC-5 a session appends after publication; the published set still reports COMPLETE",
             ec5[0] == 0 and (ec5[2] or 0) > 0 and ec5[3] == "COMPLETE",
             f"session S2 exit {ec5[0]} {ec5[1]} with {ec5[2]} requests; artifact_set_status {ec5[3]}"),
            ("EC-6 a User-Agent refusal raised after the binding is written leaves a ledger (refusal with mutation)",
             ec6[0] != 0 and ec6[2] == ["run_binding"], f"exit {ec6[0]}; {ec6[1]}; ledger records {ec6[2]}"),
        ]
        lines = [f"Reproduction of execution-control gaps against dec43ae ({COMMIT}), run in a temporary worktree.",
                 "Synthetic only; network blocked.", ""]
        for label, ok, obs in items:
            lines += [f"{'REPRODUCED' if ok else 'NOT REPRODUCED'}  {label}", f"    {obs}"]
        lines += ["", f"{sum(ok for _, ok, _ in items)} of {len(items)} reproduced."]
        sys.stdout.write("\n".join(lines) + "\n")
        return 0 if all(ok for _, ok, _ in items) else 1
    finally:
        subprocess.run(["git", "-C", REPO, "worktree", "remove", "--force", wt], capture_output=True)
        shutil.rmtree(tmpd, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
