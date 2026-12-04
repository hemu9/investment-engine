"""Self-review reproduction (2026-11-02, against fd5abfc): an operator interrupt during a request permanently stops the
run (SR-S1). Synthetic only; network blocked; fresh pipeline.py processes.

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/reproduce_selfreview6.py
pipeline.py and clocked.py as committed at fd5abfc are run from a temporary git worktree (removed afterwards), so this
reproduction is independent of later edits. The 13-case synthetic chain is built in that worktree; SYN05's third
archive page delivers SIGINT (an operator's Ctrl-C) to the process inside the request, after dispatch, and then
answers normally. At fd5abfc no handler is installed: KeyboardInterrupt ends the process inside the attempt, the
attempt has no end, and every later session is STOPPED: ACCOUNTING_UNKNOWN. A routine operator stop thus becomes
unknown consumption that no disposition exists to clear.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
COMMIT = "fd5abfc"
DRIVER = r'''
import json, os, sys, subprocess
SLICE = sys.argv[1]
sys.path.insert(0, SLICE)
import netblock, synthetic_chain as C, slice_fixtures_r2 as FX2
root = sys.argv[2]
body = dict(C.main_cases()[4][1])[FX2.purl(FX2.pname(9005, 3))][0][1]
fz, sc = C.build(root, script_over={FX2.purl(FX2.pname(9005, 3)): [("ok_after_signal", "SIGINT", body, {}, 0.05)]})
auth = C.auth_path(fz)
def pipe(*a):
    p = subprocess.run([sys.executable, "-I", os.path.join(SLICE, "pipeline.py")] + [str(x) for x in a],
                       capture_output=True, text=True, timeout=600)
    last = p.stdout.strip().splitlines()[-1] if p.stdout.strip() else "{}"
    return p.returncode, json.loads(last), p.stderr.strip().splitlines()[-1:] if p.stderr.strip() else []
r1 = pipe("run", "--root", root, "--prereg", fz, "--authorization-record", auth, "--session", "S1", "--synthetic", sc)
r2 = pipe("run", "--root", root, "--prereg", fz, "--authorization-record", auth, "--session", "S2", "--synthetic", sc)
import harness_r3 as H3, storage_r2 as ST2
recs, _, _ = ST2.read_ledger(os.path.join(root, "diagnostics", "comparison_metadata_snapshot", "ledger.jsonl"))
a = H3.accounting(recs, "X")
print(json.dumps({"s1": r1, "s2": r2, "unknown_bytes": a["unknown_bytes"], "unknown_elapsed": a["unknown_elapsed"]}))
'''


if __name__ == "__main__":
    tmpd = tempfile.mkdtemp(prefix="repro_sr6_")
    wt = os.path.join(tmpd, "wt")
    try:
        subprocess.run(["git", "-C", REPO, "worktree", "add", "-q", "--detach", wt, COMMIT], check=True)
        # The signal-delivering fake behaviour is test tooling added after fd5abfc; the worktree's own transport_fakes
        # lacks it, so the current transport_fakes.py is copied in (the product code under test stays at fd5abfc).
        shutil.copy2(os.path.join(HERE, "transport_fakes.py"),
                     os.path.join(wt, "diagnostics", "comparison_metadata_snapshot", "transport_fakes.py"))
        root = os.path.join(tmpd, "root")
        os.makedirs(root)
        p = subprocess.run([sys.executable, "-I", "-c", DRIVER, os.path.join(wt, "diagnostics", "comparison_metadata_snapshot"),
                            root], capture_output=True, text=True, timeout=1200)
        res = json.loads(p.stdout.strip().splitlines()[-1])
        rc1, out1, err1 = res["s1"]
        rc2, out2, _ = res["s2"]
        ok = rc1 != 0 and "KeyboardInterrupt" in " ".join(err1) and out2.get("dispatched") == 0 and \
            len(res["unknown_bytes"]) == 1 and res["unknown_elapsed"] == ["session S1: no session_stop"]
        lines = [f"Self-review reproduction SR-S1 against pipeline.py at {COMMIT} (temporary worktree). Synthetic only; "
                 "network blocked.", "",
                 f"{'REPRODUCED' if ok else 'NOT REPRODUCED'}  SR-S1 a SIGINT delivered inside a request ends the process "
                 "inside the attempt; the run then permanently sends nothing",
                 f"    session S1: exit {rc1}; last stderr line {err1}",
                 f"    session S2: exit {rc2}; status {out2.get('status')}; dispatched {out2.get('dispatched')}",
                 f"    unknown bytes {res['unknown_bytes']}; unknown elapsed {res['unknown_elapsed']}"]
        sys.stdout.write("\n".join(lines) + "\n")
        sys.exit(0 if ok else 1)
    finally:
        subprocess.run(["git", "-C", REPO, "worktree", "remove", "--force", wt], capture_output=True)
        shutil.rmtree(tmpd, ignore_errors=True)
