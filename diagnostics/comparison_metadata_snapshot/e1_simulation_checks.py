"""E-1 simulation (2026-11-03): what running the current check suites would do once live execution is enabled.
Offline; nothing can be sent. Not an E-1 change and not an approval: the repository itself is never modified.

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/e1_simulation_checks.py [COMMIT]

The given commit (default: HEAD) is checked out into a temporary git worktree. There only:
  - transport.LIVE_EXECUTION_AVAILABLE is set True (E-1 simulated);
  - netblock.lift() is replaced by a marker that reports each call and restores nothing (a safety net), so the network
    block stays in place whatever a suite does, and every suite runs to its end;
  - the candidate is rebuilt (pins cover both files), and the s0b3 reuse bodies (git-ignored data/, 23 MB) are
    copied in, to be hashed, never parsed. From version 8 on, the version follows the flag, so `build` writes version 9
    beside version 8 with no other change; for an earlier commit the latest candidate is replaced, as before;
  - (round 11) `prereg.py freeze` is tried once, to a temporary path, with a reserved-domain test contact: it must
    refuse, and must not name LIVE_EXECUTION_UNAVAILABLE_IN_CODE. The report lists what it refused.
Then every current suite runs there, unchanged. The report lists, for each suite, its result and the expectations that
no longer hold: the checks that the E-1 change must revise. It also counts calls of the marker. The checks that reach
the real live I/O install their own sentinel (round 10, SR10-1), so the marker should be called only where a check calls
netblock.lift() directly by design: transport_checks T13d, once per run of its scenario (the negative controls rerun
it). Each call is attributed to its caller's file and line; a call from anywhere else marks a test path that would
lift the network block after E-1.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
MARKER = "E1SIM MARKER: netblock.lift() called; nothing restored"
SUITES = ("transport_checks.py", "prereg_checks.py", "writers_review_checks.py", "writers_checks.py",
          "selfreview_checks.py", "invariant_checks.py", "integration_checks.py", "acceptance_checks.py")
ALLOWED_CALLER = ("transport_checks.py", "netblock.lift()")   # T13d: a direct call, then block() at once
MARKER_ARTIFACTS = ("T13d ",)       # holds only with the real lift(), which the simulation's marker replaces


def simulate(wt):
    sl = os.path.join(wt, "diagnostics", "comparison_metadata_snapshot")
    shutil.copytree(os.path.join(REPO, "data", "s0b3_restatement_incidence"),
                    os.path.join(wt, "data", "s0b3_restatement_incidence"))
    tp = os.path.join(sl, "transport.py")
    with open(tp) as f:
        t = f.read()
    assert t.count("LIVE_EXECUTION_AVAILABLE = False\n") == 1
    with open(tp, "w") as f:
        f.write(t.replace("LIVE_EXECUTION_AVAILABLE = False\n", "LIVE_EXECUTION_AVAILABLE = True   # E-1 simulated\n"))
    nb = os.path.join(sl, "netblock.py")
    with open(nb) as f:
        n = f.read()
    head, rest = n.split("def lift():", 1)
    marker_lift = ("def lift():\n    import linecache, os, sys\n    f = sys._getframe(1)\n"
                   "    sys.stderr.write(%r + ' | ' + os.path.basename(f.f_code.co_filename) + ':' + str(f.f_lineno)"
                   " + ' | ' + linecache.getline(f.f_code.co_filename, f.f_lineno).strip() + '\\n')\n\n" % MARKER)
    with open(nb, "w") as f:
        f.write(head + marker_lift + rest[rest.index("\ndef is_blocked"):])
    build = [sys.executable, "-I", os.path.join(sl, "prereg.py"), "build"]
    if subprocess.run(build, cwd=wt, capture_output=True).returncode != 0:      # before version 8: replace the latest
        cands = [x for x in os.listdir(sl) if re.fullmatch(r"candidate_preregistration_v\d+\.json", x)]
        latest = max(cands, key=lambda x: int(re.search(r"_v(\d+)\.json", x).group(1)))
        v = latest[len("candidate_preregistration_"):-len(".json")]
        for name in (latest, f"input_verification_{v}.json", f"input_verification_{v}.md"):
            os.remove(os.path.join(sl, name))
        subprocess.run(build, check=True, cwd=wt, capture_output=True)
    return sl


def try_freeze(sl, wt, tmpd):
    """Round 11: what `prereg.py freeze` refuses once E-1 is made, before anything is committed (temporary output)."""
    uaf, out = os.path.join(tmpd, "ua.txt"), os.path.join(tmpd, "freeze.json")
    with open(uaf, "w") as f:
        f.write("E1 Simulation e1sim@invalid.test")
    p = subprocess.run([sys.executable, "-I", os.path.join(sl, "prereg.py"), "freeze", "--run-id", "RUN-E1SIM-TEST",
                        "--user-agent-file", uaf, "--out", out], capture_output=True, text=True, cwd=wt)
    res = json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else {}
    return p.returncode, res.get("refused"), os.path.exists(out)


def main(argv):
    commit = argv[1] if len(argv) > 1 else "HEAD"
    rev = subprocess.run(["git", "-C", REPO, "rev-parse", "--short", commit], capture_output=True, text=True,
                         check=True).stdout.strip()
    tmpd = tempfile.mkdtemp(prefix="e1sim_")
    wt = os.path.join(tmpd, "wt")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "SSL_CERT"))}
    lines = [f"E-1 simulation against {rev}: LIVE_EXECUTION_AVAILABLE set True, and netblock.lift() replaced by a marker "
             "that restores nothing, in a temporary worktree only. Nothing could be sent; the repository was not "
             "modified.", ""]
    ok, to_revise = True, []
    try:
        subprocess.run(["git", "-C", REPO, "worktree", "add", "-q", "--detach", wt, rev], check=True)
        sl = simulate(wt)
        frz = try_freeze(sl, wt, tmpd) if os.path.isfile(os.path.join(sl, "candidate_preregistration_v9.json")) else None
        for suite in SUITES:
            p = subprocess.run([sys.executable, "-I", os.path.join(sl, suite)], capture_output=True, text=True,
                               cwd=wt, timeout=3600, env=env)
            m = re.search(r"Expectations checked: (\d+); not holding: (\d+)", p.stdout)
            failing = sorted({re.sub(r": got .*", "", ln.strip()[len("NOT HOLDING "):])[:150]
                              for ln in p.stdout.splitlines() if ln.strip().startswith("NOT HOLDING")})
            calls = [ln.split(" | ")[1:] for ln in p.stderr.splitlines() if ln.startswith(MARKER)]
            by = {}
            for where, text in calls:
                by[(where, text)] = by.get((where, text), 0) + 1
            other = {k: n for k, n in by.items() if (k[0].split(":")[0], k[1]) != ALLOWED_CALLER}
            lines.append(f"{suite}: exit {p.returncode}; "
                         + (f"{m.group(1)} expectations, {m.group(2)} not holding" if m else "no summary line")
                         + f"; netblock.lift() called {len(calls)} time(s)"
                         + (f", all from {sorted(k[0] for k in by)} (`{ALLOWED_CALLER[1]}`)" if calls and not other else ""))
            lines += [f"    no longer holds: {f}" for f in failing if not f.startswith(MARKER_ARTIFACTS)]
            lines += [f"    does not hold here only because the marker restores nothing (holds under a real E-1): {f}"
                      for f in failing if f.startswith(MARKER_ARTIFACTS)]
            to_revise += [f"{suite}: {f}" for f in failing if not f.startswith(MARKER_ARTIFACTS)]
            if not m:
                ok = False
                lines += [f"    output ends: {ln[:160]}" for ln in (p.stdout + p.stderr).strip().splitlines()[-2:]]
            if other:
                ok = False
                lines += [f"    netblock.lift() CALLED FROM {w} ({t!r}) x{n}: a test path that would lift the network "
                          f"block after E-1" for (w, t), n in sorted(other.items())]
        leftovers = [p_ for p_ in (os.path.join(wt, "diagnostics", "comparison_metadata_snapshot", "ledger.jsonl"),
                                   os.path.join(wt, "data", "comparison_metadata_snapshot")) if os.path.exists(p_)]
        ok = ok and not leftovers
        if frz is not None:
            fz_ok = frz[0] == 3 and not frz[2] and "LIVE_EXECUTION_UNAVAILABLE_IN_CODE" not in (frz[1] or [])
            ok = ok and fz_ok
            lines += ["", "Candidate built with the flag set: candidate_preregistration_v9.json, beside version 8, with no other "
                      "change",
                      f"prereg.py freeze, tried with a reserved-domain test contact before any commit: exit {frz[0]}, "
                      f"file written: {frz[2]}; refused:"] + [f"    {r}" for r in (frz[1] or [])] + [
                      "    (expected: the test contact, and the simulation's uncommitted files: transport.py, netblock.py's "
                      "marker and version 9; never the flag)"
                      if fz_ok else "    UNEXPECTED: the freeze was not refused as expected"]
        lines += ["", f"Checks the E-1 change must revise: {len(to_revise)}" + ("" if to_revise else " (none)")]
        lines += ["", f"Created at the (worktree's) real run locations: {leftovers or 'nothing'}", "",
                  "Every suite ran to its end; netblock.lift() was called only by transport_checks T13d; nothing was "
                  "written at a real run location." if ok else
                  "A SUITE DID NOT FINISH, A TEST PATH CALLED netblock.lift(), OR A REAL RUN LOCATION WAS WRITTEN."]
        sys.stdout.write("\n".join(lines) + "\n")
        return 0 if ok else 1
    finally:
        subprocess.run(["git", "-C", REPO, "worktree", "remove", "--force", wt], capture_output=True)
        shutil.rmtree(tmpd, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
