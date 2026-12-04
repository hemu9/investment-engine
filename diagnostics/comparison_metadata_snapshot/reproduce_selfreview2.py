"""Self-review reproduction, second pass: an interrupted run's report states 'ESTABLISHED E' for a case whose required
step-2 work never ran, with the selection line unqualified (the unfinished page appears only in the case's item list),
although the completed run leaves that case unresolved.
Against writers.py at a9739ac (loaded from git). Synthetic only; network blocked.

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/reproduce_selfreview2.py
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
COMMIT = "a9739ac"
import slice_fixtures_r2 as FX2  # noqa: E402
import synthetic_campaign as CAMP  # noqa: E402

src = subprocess.run(["git", "-C", REPO, "show", f"{COMMIT}:diagnostics/comparison_metadata_snapshot/writers.py"],
                     capture_output=True, check=True).stdout
TMP = os.path.join(HERE, "tmp_sr2_writers.py")
roots = []


def pipe(*args):
    p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "pipeline.py")] + [str(a) for a in args],
                       capture_output=True, text=True, timeout=600)
    return p.returncode


def ledger(root):
    with open(os.path.join(root, "diagnostics", "comparison_metadata_snapshot", "ledger.jsonl"), "rb") as f:
        return [json.loads(x) for x in f.read().split(b"\n") if x]


try:
    with open(TMP, "wb") as f:
        f.write(src)
    spec = importlib.util.spec_from_file_location("tmp_sr2_writers", TMP)
    W = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(W)
    ref = tempfile.mkdtemp(prefix="tmp_selfreview2_", dir=HERE)
    roots.append(ref)
    prereg, script = CAMP.build(ref)
    pipe("run", "--root", ref, "--prereg", prereg, "--session", "S1", "--synthetic", script)
    page21 = FX2.purl(FX2.pname(9005, 21))
    starts = [r for r in ledger(ref) if r["type"] == "attempt_start"]
    k = next(i for i, r in enumerate(starts, start=1) if r["url"] == page21)
    root = tempfile.mkdtemp(prefix="tmp_selfreview2_", dir=HERE)
    roots.append(root)
    prereg, script = CAMP.build(root)
    pipe("run", "--root", root, "--prereg", prereg, "--session", "S1", "--synthetic", script, "--storage-fault",
         f"ledger:before:attempt_start:{k}")
    ri = json.load(open(prereg))["reuse_source"]
    pr = json.load(open(prereg))
    reuse_input = {"manifest_path": os.path.join(root, ri["manifest"]), "manifest_sha256": ri["manifest_sha256"],
                   "entries": [e for c in pr["census"]["cases"] for es in c["reuse"].values() for e in es], "root": root}
    rep = W.render(root, reuse_input)["artifacts"]["report.md"].decode()
    sec = rep.split("### SYN05")[1].split("\n### ")[0]
    ref_ri = dict(reuse_input, manifest_path=os.path.join(ref, ri["manifest"]), root=ref)
    ref_rep = W.render(ref, ref_ri)["artifacts"]["report.md"].decode()
    ref_sec = ref_rep.split("### SYN05")[1].split("\n### ")[0]
    final = next(x for x in sec.splitlines() if x.startswith("- Final selection"))
    ref_final = next(x for x in ref_sec.splitlines() if x.startswith("- Final selection"))
    near = sec.splitlines()[:sec.splitlines().index(final) + 3]
    item_line = next((x for x in sec.splitlines() if x.startswith("- Items not completed")), "")
    ok = ("INCOMPLETE_RUN" in rep and final.startswith("- Final selection: ESTABLISHED E")
          and ref_final.startswith("- Final selection: GAP: SELECTION_UNRESOLVED")
          and not any("unfinished" in x.lower() or "incomplete" in x.lower() for x in near)
          and "UNFINISHED: NOT_REACHED" in item_line)
    lines = [f"{'REPRODUCED' if ok else 'NOT REPRODUCED'}  an interrupted run reports ESTABLISHED E for SYN05 with the "
             f"selection line unqualified; the unfinished page appears only in the item list; the completed run leaves "
             f"SYN05 unresolved",
             f"    killed before attempt {k} (SYN05 step-2 page 21); run completeness INCOMPLETE_RUN: "
             f"{'INCOMPLETE_RUN' in rep}",
             f"    interrupted run, SYN05: {final[2:]}",
             f"    completed run, SYN05:   {ref_final[2:]}"]
finally:
    if os.path.exists(TMP):
        os.remove(TMP)
    for r in roots:
        shutil.rmtree(r, ignore_errors=True)
out = [f"Self-review reproduction (second pass) against writers.py at {COMMIT} "
       f"({hashlib.sha256(src).hexdigest()[:16]}). Synthetic only.", ""] + lines
sys.stdout.write("\n".join(out) + "\n")
sys.exit(0 if ok else 1)
