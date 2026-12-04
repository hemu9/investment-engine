"""Self-review reproduction, round 11 (2026-11-03, against 29a983b). Offline; the network stays blocked; nothing sent.

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/reproduce_selfreview11.py

The code at 29a983b is checked out into a temporary git worktree, and the real candidate's reuse bodies (git-ignored
data/s0b3_restatement_incidence, 23 MB) are copied in, to be hashed by `prereg.py verify`, never parsed. The
repository itself is not touched; every freeze is written to a temporary directory.

  SR11-1 Pins hash source files, but the interpreter runs a module's cached bytecode whenever the cache records the
         source's current modification time and size; it never compares content. An edit of the same size, made and
         undone within the same second with the module imported in between (or any copy that keeps modification
         times), leaves bytecode compiled from other source. The point-of-use pin check then passes while that other
         code runs. Shown with clocked.py's Q-CB stop, SYSTEMIC_ITEMS = 3, cached as 9 (the times are set explicitly).
  SR11-2 `prereg.py freeze` builds a freeze of code in which live execution is unavailable (E-1 not made). A D10
         record citing it could only be refused at run time, and a new freeze and D10 would be needed.
  SR11-3 `prereg.py freeze` builds a freeze of pinned files that differ from the commit: the frozen bytes need never
         be committed, so the code a reviewer reads for D10 need not be the code the freeze pins.
  SR11-4 `prereg.py freeze` accepts a D7 User-Agent with no e-mail address, or with an address at a domain reserved
         for documentation or testing (RFC 2606, RFC 6761), which nobody can monitor.
"""
import importlib.util
import json
import os
import py_compile
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
COMMIT = "29a983b"
REL = "diagnostics/comparison_metadata_snapshot"

DRIVER_PINS = r'''
import json, os, sys
SLICE, WT = sys.argv[1], sys.argv[2]
sys.path.insert(0, SLICE)
import pipeline, pins as PN, clocked
with open(os.path.join(SLICE, "candidate_preregistration_v7.json")) as f:
    cand = json.load(f)
with open(clocked.__file__) as f:
    line = [ln for ln in f.read().splitlines() if ln.startswith("SYSTEMIC_ITEMS")]
print(json.dumps({"problems": PN.check_code(cand["code_pins"], WT), "loaded": clocked.SYSTEMIC_ITEMS, "source": line}))
'''


def freeze(sl, wt, out, ua):
    uaf = out + ".ua"
    with open(uaf, "w") as f:
        f.write(ua)
    p = subprocess.run([sys.executable, "-I", os.path.join(sl, "prereg.py"), "freeze", "--run-id", "RUN-SR11-TEST",
                        "--user-agent-file", uaf, "--out", out], capture_output=True, text=True, cwd=wt, timeout=1800)
    res = json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else {"stderr": p.stderr[-300:]}
    return p.returncode, res.get("status"), os.path.exists(out)


def main():
    tmpd = tempfile.mkdtemp(prefix="repro_sr11_")
    wt = os.path.join(tmpd, "wt")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "SSL_CERT"))}
    try:
        subprocess.run(["git", "-C", REPO, "worktree", "add", "-q", "--detach", wt, COMMIT], check=True)
        sl = os.path.join(wt, REL)
        shutil.copytree(os.path.join(REPO, "data", "s0b3_restatement_incidence"),
                        os.path.join(wt, "data", "s0b3_restatement_incidence"))
        flag = subprocess.run([sys.executable, "-I", "-c", "import sys; sys.path.insert(0, sys.argv[1]); import transport;"
                               " print(transport.LIVE_EXECUTION_AVAILABLE)", sl], capture_output=True, text=True,
                              env=env).stdout.strip()
        # SR11-2 and SR11-4, on the clean worktree
        f2 = freeze(sl, wt, os.path.join(tmpd, "freeze_sr11_2.json"), "Synthetic Reproduction synthetic-contact@invalid.test")
        f4a = freeze(sl, wt, os.path.join(tmpd, "freeze_sr11_4a.json"), "Synthetic Reproduction")
        f4b = freeze(sl, wt, os.path.join(tmpd, "freeze_sr11_4b.json"), "Synthetic Reproduction someone@example.com")
        # SR11-1: bytecode for clocked.py compiled from other source of the same size, with the same modification time
        cp = os.path.join(sl, "clocked.py")
        with open(cp, "rb") as f:
            src = f.read()
        assert src.count(b"\nSYSTEMIC_ITEMS = 3 ") == 1
        st = os.stat(cp)
        with open(cp, "wb") as f:
            f.write(src.replace(b"\nSYSTEMIC_ITEMS = 3 ", b"\nSYSTEMIC_ITEMS = 9 "))
        os.utime(cp, ns=(st.st_atime_ns, st.st_mtime_ns))
        py_compile.compile(cp, cfile=importlib.util.cache_from_source(cp), doraise=True,
                           invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
        with open(cp, "wb") as f:
            f.write(src)
        os.utime(cp, ns=(st.st_atime_ns, st.st_mtime_ns))
        p = subprocess.run([sys.executable, "-I", "-c", DRIVER_PINS, sl, wt], capture_output=True, text=True, env=env,
                           timeout=600)
        pins = json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else {"stderr": p.stderr[-300:]}
        shutil.rmtree(os.path.join(sl, "__pycache__"), ignore_errors=True)
        # SR11-3: a pinned file changed and not committed; the candidate rebuilt over it, then frozen
        with open(os.path.join(sl, "writers.py"), "ab") as f:
            f.write(b"\n# SR11-3: a change that is never committed\n")
        for n in ("candidate_preregistration_v7.json", "input_verification_v7.json", "input_verification_v7.md"):
            os.remove(os.path.join(sl, n))
        subprocess.run([sys.executable, "-I", os.path.join(sl, "prereg.py"), "build"], check=True, cwd=wt,
                       capture_output=True)
        f3 = freeze(sl, wt, os.path.join(tmpd, "freeze_sr11_3.json"), "Synthetic Reproduction synthetic-contact@invalid.test")
        dirty = subprocess.run(["git", "-C", wt, "status", "--porcelain", "--", REL], capture_output=True,
                               text=True).stdout.split("\n")
        dirty = sorted(ln[3:].rsplit("/", 1)[-1] for ln in dirty if ln.strip())
        items = [
            ("SR11-1 bytecode cached from other source of the same size and modification time passes the point-of-use "
             "pin check, and runs", pins.get("problems") == [] and pins.get("loaded") == 9,
             f"pin check problems: {pins.get('problems')}; clocked.SYSTEMIC_ITEMS as loaded: {pins.get('loaded')}; "
             f"source: {pins.get('source')}"),
            ("SR11-2 a freeze is built of code in which live execution is unavailable",
             flag == "False" and f2 == (0, "WRITTEN", True),
             f"transport.LIVE_EXECUTION_AVAILABLE in the frozen code: {flag}; freeze (exit, status, file): {f2}"),
            ("SR11-3 a freeze is built of pinned files that differ from the commit", f3 == (0, "WRITTEN", True) and
             "writers.py" in dirty, f"freeze (exit, status, file): {f3}; changed or new against {COMMIT}: {dirty}"),
            ("SR11-4 a D7 User-Agent with no e-mail address, or at a reserved domain, is accepted",
             f4a == (0, "WRITTEN", True) and f4b == (0, "WRITTEN", True) and f2 == (0, "WRITTEN", True),
             f"no address: {f4a}; @example.com: {f4b}; @invalid.test: {f2}"),
        ]
        lines = [f"Self-review reproduction, round 11, against {COMMIT} (temporary worktree; freezes written to a "
                 "temporary directory). Offline; network blocked; nothing sent.", ""]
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
