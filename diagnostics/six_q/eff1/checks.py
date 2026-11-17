"""EFF-1 part 4: every check, one line each (EFF1_PLAN.md §4). Detail only on failure; exit 1 on any failure.

    python3 -I -B diagnostics/six_q/eff1/checks.py [--extra TEST_FILE ...]
"""

import datetime as dt
import json
import random
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
REPO = SQ.parent.parent
SUITES = ["test_sixq.py", "test_sixq2.py", "test_sixq3.py", "test_sixq4.py", "uwb/test_uwb.py", "fx1/test_fx2.py", "vm/test_vm.py",
          "bt1/test_bt1.py", "an1/test_an1_am2.py", "wl1/test_wl1.py", "qv1/test_qv1.py", "eff1/test_eff1.py", "fx3/test_fx3.py", "sb1/test_sb1.py", "al1/test_al1.py", "wl1/test_alert.py"]


def run(label, fn):
    t0 = time.time()
    try:
        ok, detail = fn()
    except Exception as exc:  # a crashing check is a failure, shown
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    print(f"{'PASS' if ok else 'FAIL'}  {label:40} {time.time() - t0:6.1f}s" + ("" if ok else f"\n      {detail}"), flush=True)
    return ok


def suite(path):
    def fn():
        r = subprocess.run([sys.executable, "-I", "-B", str(path)], capture_output=True, text=True, cwd=SQ, timeout=1800)
        tail = (r.stdout + r.stderr).strip().splitlines()
        ran = next((x for x in reversed(tail) if x.startswith("Ran ")), "")
        if r.returncode == 0:
            return True, ran
        fails = [x for x in tail if x.startswith(("FAIL:", "ERROR:", "AssertionError"))][:4]
        return False, " | ".join(fails + [ran, tail[-1] if tail else ""])
    return fn


def privacy():
    r = subprocess.run([sys.executable, "-I", "-B", str(REPO / "tools" / "privacy_guard.py"), "--worktree", "--repo", str(REPO)], capture_output=True, text=True)
    return r.returncode == 0, r.stdout.strip().replace("\n", " ")


def catalog_links():
    links = json.loads((SQ / "catalog" / "page_links.json").read_text())
    bad = [k for k, v in links.items() if not re.fullmatch(r"https://claude\.ai/artifact/[A-Za-z0-9]{22}", v) or not (SQ / "uwb" / "runs" / k).exists()]
    return not bad, f"{len(bad)} bad links: {bad[:5]}"


def cpi():
    sys.path[:0] = [str(SQ / "qv1"), str(HERE), str(SQ), str(SQ / "bt1"), str(SQ.parent / "net_pilot")]
    import qv1_fetch
    import sanity
    gaps = sanity.cpi_gaps(qv1_fetch.cpi_months(), 2006, dt.date.today().year - 1)
    return not gaps, f"inflation series missing years {gaps}"


def manifest_sample():
    sys.path[:0] = [str(SQ), str(SQ.parent / "net_pilot")]
    import sixq as s1
    m = [e for e in s1.manifest() if e["http_status"] == 200 and e["bytes"] < 50_000_000 and (REPO / e["local_file"]).exists()]
    random.seed(len(m))
    for e in random.sample(m, min(25, len(m))):
        s1.load_verified(e["local_file"])  # raises on a hash mismatch
    return True, ""


def main():
    extra = sys.argv[sys.argv.index("--extra") + 1:] if "--extra" in sys.argv else []
    ok = True
    for s in SUITES:
        ok &= run(f"tests {s}", suite(SQ / s))
    for e in extra:
        ok &= run(f"tests {Path(e).name} (extra)", suite(Path(e).resolve()))
    ok &= run("privacy guard (worktree)", privacy)
    ok &= run("catalog page links", catalog_links)
    ok &= run("inflation series coverage", cpi)
    ok &= run("raw files match manifest (25 sampled)", manifest_sample)
    print("ALL PASS" if ok else "SOME CHECKS FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
