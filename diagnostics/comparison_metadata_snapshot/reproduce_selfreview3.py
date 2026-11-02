"""Self-review reproduction, third pass (found by invariant_checks.py INV-C): against writers.py at fe2630c.
After a crash, the recovery session records 'STOPPED: ACCOUNTING_UNKNOWN' for items an earlier session had already
stopped at a LIMIT; the renderer shows the last recorded stop, so (1) SYN11 loses its governing LIMIT reason, and
(2) items stopped by unknown accounting are not counted as unfinished work, so SYN12 is not flagged.
Synthetic only; network blocked. Run from the repository root:
  python3 -I diagnostics/comparison_metadata_snapshot/reproduce_selfreview3.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import netblock  # noqa: E402,F401

import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
COMMIT = "fe2630c"
import synthetic_campaign as CAMP  # noqa: E402

src = subprocess.run(["git", "-C", REPO, "show", f"{COMMIT}:diagnostics/comparison_metadata_snapshot/writers.py"],
                     capture_output=True, check=True).stdout
TMP = os.path.join(HERE, "tmp_sr3_writers.py")
root = tempfile.mkdtemp(prefix="tmp_selfreview3_", dir=HERE)
try:
    with open(TMP, "wb") as f:
        f.write(src)
    spec = importlib.util.spec_from_file_location("tmp_sr3_writers", TMP)
    W = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(W)
    prereg, script = CAMP.build(root)
    run = lambda *a: subprocess.run([sys.executable, "-I", os.path.join(HERE, "pipeline.py")] + [str(x) for x in a],  # noqa
                                    capture_output=True, timeout=600)
    run("run", "--root", root, "--prereg", prereg, "--session", "S1", "--synthetic", script, "--storage-fault",
        "ledger:after:attempt_end:120")
    run("run", "--root", root, "--prereg", prereg, "--session", "S2", "--t0", 100000, "--synthetic", script)
    pr = json.load(open(prereg))
    ri = {"manifest_path": os.path.join(root, pr["reuse_source"]["manifest"]),
          "manifest_sha256": pr["reuse_source"]["manifest_sha256"],
          "entries": [e for c in pr["census"]["cases"] for es in c["reuse"].values() for e in es], "root": root}
    arts = W.render(root, ri)["artifacts"]
    man, rep = json.loads(arts["manifest.json"]), arts["report.md"].decode()
    s11 = next(c for c in man["cases"] if c["case"] == "SYN11")
    rev = next(i for i in s11["items"] if i.get("concept") == "us-gaap:Revenues")
    sec12 = rep.split("### SYN12")[1].split("\n### ")[0]
    stopped12 = sum(1 for c in man["cases"] if c["case"] == "SYN12" for i in c["items"]
                    if str(i["state"]).startswith("STOPPED"))
    ok1 = (rev["state"] == "STOPPED: ACCOUNTING_UNKNOWN"
           and [s["reason"] for s in rev["recorded_stops"]][0] == "LIMIT: PER_CASE_REQUESTS")
    ok2 = stopped12 > 0 and "RUN INCOMPLETE FOR THIS CASE" not in sec12
    lines = [f"{'REPRODUCED' if ok1 else 'NOT REPRODUCED'}  1 SYN11 Revenues shows the recovery session's stop and hides "
             f"its governing LIMIT", f"    state {rev['state']}; recorded stops {[s['reason'] for s in rev['recorded_stops']]}",
             f"{'REPRODUCED' if ok2 else 'NOT REPRODUCED'}  2 SYN12 has {stopped12} items stopped by unknown accounting "
             f"and no unfinished-work warning"]
finally:
    if os.path.exists(TMP):
        os.remove(TMP)
    shutil.rmtree(root, ignore_errors=True)
out = [f"Self-review reproduction (third pass) against writers.py at {COMMIT} ({hashlib.sha256(src).hexdigest()[:16]}). "
       "Synthetic only.", ""] + lines
sys.stdout.write("\n".join(out) + "\n")
sys.exit(0 if ok1 and ok2 else 1)
