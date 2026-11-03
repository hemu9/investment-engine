"""Self-review reproduction, round 10 (2026-11-03, against 5246733). Synthetic and offline; nothing can be sent.

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/reproduce_selfreview10.py

SR10-1 Three checks drive the live path with the REAL live I/O, to show that it refuses while live execution is
       disabled. Their safety rests on LIVE_EXECUTION_AVAILABLE being False, and E-1 (the next approval the decision
       packet recommends) sets it True. Run after E-1, unchanged:
         - integration_checks IC7 freezes the REAL candidate with the synthetic test User-Agent and a TEST
           authorization record, and runs `pipeline.py run --live` at the repository root, the real run location,
           with the real candidate deriver and the real live I/O: a genuine collection run of the 13 issuers;
         - acceptance_checks AC8's final check, and AC10h's default-store case, run the real live I/O with a test
           candidate in a temporary root: real requests for synthetic CIKs.
       Each reaches netblock.lift(), after which the session would send requests.

How it is shown without any risk of sending: the code at 5246733 is checked out into a temporary git worktree, and
E-1 is simulated there only. transport.LIVE_EXECUTION_AVAILABLE is set True, and netblock.lift() is replaced by a
sentinel that raises before restoring anything, so the network block stays in place. Because pins cover both files,
the worktree's candidate is rebuilt. The real candidate's reuse bodies (git-ignored data/s0b3_restatement_incidence,
23 MB) are copied into the worktree; they are hashed, never parsed. The unchanged test code then runs in the worktree.
The repository itself is not touched.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
COMMIT = "5246733"
SENTINEL = "SR10 SENTINEL: netblock.lift() reached; a live session would begin here"

DRIVER_IC7 = r'''
import json, os, subprocess, sys, tempfile
SLICE = sys.argv[1]
sys.path.insert(0, SLICE)
import integration_checks as IC
root = tempfile.mkdtemp(prefix="tmp_sr10_ic7_", dir=SLICE)
nonsyn, auth = IC.real_shaped_test_freeze(root)                   # IC7's own helper
with open(nonsyn) as f:
    frz = json.load(f)
p = subprocess.run([sys.executable, "-I", IC.PIPE, "run", "--root", IC.REPO, "--prereg", nonsyn,     # IC7's command
                    "--authorization-record", auth, "--session", "S1", "--live"], capture_output=True, text=True)
out = os.path.join(IC.REPO, "diagnostics", "comparison_metadata_snapshot")
print(json.dumps({"rc": p.returncode, "sentinel": "SR10 SENTINEL" in p.stderr, "root_is_repo": IC.REPO,
                  "candidate_artifact": frz["candidate"]["artifact"], "user_agent": frz["user_agent"],
                  "ledger_written": os.path.exists(os.path.join(out, "ledger.jsonl"))}))
'''

DRIVER_AC8 = r'''
import json, sys
SLICE = sys.argv[1]
sys.path.insert(0, SLICE)
import acceptance_checks as A
ck = A.Checker()
try:
    A.ac8_live_with_doubles(ck)
    res = {"raised": None}
except Exception as e:
    res = {"raised": f"{type(e).__name__}: {e}"}
res["failures_before"] = [f[:80] for f in ck.failures]
print(json.dumps(res))
'''


def worktree_with_e1_simulated(tmpd):
    wt = os.path.join(tmpd, "wt")
    subprocess.run(["git", "-C", REPO, "worktree", "add", "-q", "--detach", wt, COMMIT], check=True)
    sl = os.path.join(wt, "diagnostics", "comparison_metadata_snapshot")
    shutil.copytree(os.path.join(REPO, "data", "s0b3_restatement_incidence"),
                    os.path.join(wt, "data", "s0b3_restatement_incidence"))
    tp = os.path.join(sl, "transport.py")
    with open(tp) as f:
        t = f.read()
    assert t.count("LIVE_EXECUTION_AVAILABLE = False\n") == 1
    with open(tp, "w") as f:
        f.write(t.replace("LIVE_EXECUTION_AVAILABLE = False\n", "LIVE_EXECUTION_AVAILABLE = True   # SR10: E-1 simulated\n"))
    nb = os.path.join(sl, "netblock.py")
    with open(nb) as f:
        n = f.read()
    head, rest = n.split("def lift():", 1)
    body_end = rest.index("\ndef is_blocked")
    with open(nb, "w") as f:
        f.write(head + "def lift():\n    raise RuntimeError(%r)\n\n" % SENTINEL + rest[body_end:])
    for name in ("candidate_preregistration_v4.json", "input_verification_v4.json", "input_verification_v4.md"):
        os.remove(os.path.join(sl, name))
    subprocess.run([sys.executable, "-I", os.path.join(sl, "prereg.py"), "build"], check=True, cwd=wt,
                   capture_output=True)
    return wt, sl


def run(args, cwd, env=None):
    p = subprocess.run([sys.executable, "-I"] + args, capture_output=True, text=True, timeout=1800, cwd=cwd, env=env)
    return p


def main():
    tmpd = tempfile.mkdtemp(prefix="repro_sr10_")
    wt = None
    try:
        wt, sl = worktree_with_e1_simulated(tmpd)
        env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "SSL_CERT"))}
        p = run(["-c", DRIVER_IC7, sl], wt, env)
        ic7 = json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else {"error": p.stderr[-500:]}
        p = run(["-c", DRIVER_AC8, sl], wt, env)
        ac8 = json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else {"error": p.stderr[-500:]}
        with open(os.path.join(sl, "acceptance_checks.py")) as f:            # AC10h's own driver code, unchanged
            src = f.read()
        start = src.index('AC10_TLS = r"""') + len('AC10_TLS = r"""')
        ac10_code = src[start:src.index('"""', start)]
        root = os.path.join(tmpd, "ac10h_root")
        os.makedirs(root)
        p = run(["-c", ac10_code, sl, root, "-"], wt, env)
        ac10 = {"rc": p.returncode, "sentinel": "SR10 SENTINEL" in p.stderr, "stdout": p.stdout.strip()[-200:]}
        items = [
            ("SR10-1a IC7, unchanged, with E-1 simulated: a live run of the REAL candidate at the repository root, "
             "under a TEST authorization record and the synthetic User-Agent, reaches the network lift",
             ic7.get("sentinel") is True and ic7.get("candidate_artifact") == "candidate_preregistration",
             f"exit {ic7.get('rc')}; sentinel reached: {ic7.get('sentinel')}; root = the (worktree) repository root; "
             f"candidate {ic7.get('candidate_artifact')}; User-Agent {ic7.get('user_agent')!r}; ledger written: "
             f"{ic7.get('ledger_written')}"),
            ("SR10-1b AC8's final check, unchanged, with E-1 simulated: the real live I/O with a test candidate reaches "
             "the network lift", SENTINEL in (ac8.get("raised") or ""),
             f"raised: {(ac8.get('raised') or '')[:110]}; earlier AC8 failures: {ac8.get('failures_before')}"),
            ("SR10-1c AC10h's default-store case, unchanged, with E-1 simulated: reaches the network lift",
             ac10["sentinel"] is True, f"exit {ac10['rc']}; sentinel reached: {ac10['sentinel']}"),
        ]
        lines = [f"Self-review reproduction, round 10, against {COMMIT}, with E-1 simulated only in a temporary "
                 "worktree; netblock.lift() replaced by a raising sentinel, so nothing could be sent.", ""]
        for label, ok, obs in items:
            lines += [f"{'REPRODUCED' if ok else 'NOT REPRODUCED'}  {label}", f"    {obs}"]
        lines += ["", f"{sum(ok for _, ok, _ in items)} of {len(items)} reproduced."]
        sys.stdout.write("\n".join(lines) + "\n")
        return 0 if all(ok for _, ok, _ in items) else 1
    finally:
        if wt:
            subprocess.run(["git", "-C", REPO, "worktree", "remove", "--force", wt], capture_output=True)
        shutil.rmtree(tmpd, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
