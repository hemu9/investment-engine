"""Checks for the demo frontend (synthetic only). Run from the repository root:

  python3 -I diagnostics/comparison_metadata_snapshot/demo/demo_checks.py

Runs every scenario once, exports the static page to a temporary path, and confirms that the demo leaves the
repository and the candidate preregistration untouched. Network-blocked (this process imports netblock; the
scenario pipelines import it too). It does not test the browser rendering itself.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import netblock  # noqa: E402,F401

import json  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402

sys.path.insert(0, HERE)
import scenarios as SC  # noqa: E402
import server as SV  # noqa: E402


def git_status():
    return subprocess.run(["git", "-C", SC.REPO, "status", "--porcelain", "--untracked-files=all"],
                          capture_output=True, text=True, check=True).stdout


def leftover_roots():
    return sorted(d for d in os.listdir(tempfile.gettempdir()) if d.startswith("slice_demo_"))


def main():
    failures, n = [], 0

    def eq(name, actual, expected):
        nonlocal n
        n += 1
        if actual != expected:
            failures.append(f"{name}: got {actual!r}, expected {expected!r}")

    status0, roots0 = git_status(), leftover_roots()
    results = {k: SC.run_scenario(k) for k in SC.SCENARIOS}
    for k, r in results.items():
        eq(f"D1 {k}: every on-page check holds", [c["check"] for c in r["checks"] if not c["holds"]], [])
        eq(f"D1 {k}: carries the synthetic banner", r["banner"], SC.BANNER)
    full = results["full_run"]["run"]
    eq("D2 full run: 13 synthetic cases in binding order, rendered as written",
       ([c["case"] for c in full["cases"]], all(c["final_selection"] for c in full["cases"]),
        all(c["report_section"] in full["report_md"] for c in full["cases"])),
       ([f"SYN{i:02d}" for i in range(1, 14)], True, True))
    eq("D3 stop/resume: more than one session, the last COMPLETED",
       (len([s for s in results["stop_resume"]["steps"] if s["command"].startswith("pipeline.py run")]) > 1,
        [s["result"]["status"] for s in results["stop_resume"]["steps"] if s["command"].startswith("pipeline.py run")][-1]),
       (True, "COMPLETED"))
    crash = results["crash_recover"]["run"]
    eq("D4 crash: some cases flagged, some not", (any(c["run_incomplete_flag"] for c in crash["cases"]),
                                                 any(not c["run_incomplete_flag"] for c in crash["cases"])), (True, True))
    eq("D5 refusals: seven steps, the expected exit codes",
       [s["exit"] for s in results["refusals"]["steps"]], [4, 0, 3, 3, 3, 3, 3])
    cand = SC.candidate()
    eq("D6 candidate view: real metadata, authorizes no run",
       (cand["sha256"], cand["authorizes_run"], [c["case"] for c in cand["census"]], cand["verification"]["counts"]),
       ("874db81249fcc094590bb5bec79be78a528a7f00e1142131b877971a50d24bbb", False,
        ["AAPL", "AMGN", "DOW", "HD", "HON", "JNJ", "JPM", "MCD", "MRK", "SMG", "TRV", "UNH", "WMT"],
        {"VERIFIED": 78, "VERIFIED_NO_BODY": 6}))
    html = SV.page()
    eq("D7 page loads nothing remote (no src/href to http(s), no @import)",
       re.findall(r"""(?:src|href)\s*=\s*["']?https?:|@import|url\(\s*["']?https?:""", html), [])
    tmpd = tempfile.mkdtemp(prefix="slice_demo_export_")
    try:
        path = os.path.join(tmpd, "demo.html")
        first = subprocess.run([sys.executable, "-I", os.path.join(HERE, "server.py"), "--export", path],
                               capture_output=True, text=True, timeout=900)
        size = os.path.getsize(path) if os.path.isfile(path) else 0
        second = subprocess.run([sys.executable, "-I", os.path.join(HERE, "server.py"), "--export", path],
                                capture_output=True, text=True, timeout=900)
        exported = open(path, encoding="utf-8").read() if size else ""
        m = re.search(r"const EMBEDDED = (.*?);\nconst \$", exported, re.S)
        data = json.loads(m.group(1).replace("<\\/", "</")) if m else {}
        eq("D8 static export: written once with every scenario embedded; an existing path is refused unchanged",
           (first.returncode, sorted(data.get("results", {})), second.returncode, os.path.getsize(path) == size),
           (0, sorted(SC.SCENARIOS), 3, True))
    finally:
        shutil.rmtree(tmpd, ignore_errors=True)
    eq("D9 the repository is untouched (git status unchanged) and the candidate still verifies",
       (git_status() == status0, subprocess.run([sys.executable, "-I", os.path.join(SC.SLICE, "prereg.py"), "verify"],
                                               capture_output=True, text=True).stdout.startswith("UNCHANGED")),
       (True, True))
    eq("D10 every temporary run root removed", leftover_roots(), roots0)
    out = ["Demo frontend checks (synthetic scenarios; network blocked; browser rendering not tested).",
           f"Expectations checked: {n}; not holding: {len(failures)}"] + [f"  NOT HOLDING {f}" for f in failures]
    out.append("All expectations hold." if not failures else "CHECKS DO NOT HOLD.")
    sys.stdout.write("\n".join(out) + "\n")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
