"""Acceptance checks for the self-review repairs SR-1..SR-5 (current pipeline.py and writers.py). Synthetic only;
network blocked. Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/selfreview_checks.py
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
import storage_checks as SC  # noqa: E402
import synthetic_chain as CAMP  # noqa: E402  (2026-11-02: the freeze chain)

PIPE = os.path.join(HERE, "pipeline.py")
OUT = os.path.join("diagnostics", "comparison_metadata_snapshot")
MUTANT = None                                                # set by a negative control: a wrapper source snippet


class Checker:
    def __init__(self):
        self.n, self.failures = 0, []

    def eq(self, name, actual, expected):
        self.n += 1
        if actual != expected:
            self.failures.append(f"{name}: got {actual!r}, expected {expected!r}")


def pipe(*args):
    args = [str(a) for a in args]                  # 2026-11-02: pass the synthetic authorization record to run
    if args and args[0] in ("run", "prepare") and "--authorization-record" not in args:
        auth = CAMP.auth_path(args[args.index("--prereg") + 1])
        if os.path.isfile(auth):
            args += ["--authorization-record", auth]
    if MUTANT:
        code = ("import sys, os; sys.path.insert(0, %r); import netblock, pipeline as PL, writers as W\n" % HERE
                + MUTANT + "\nsys.exit(PL.main(sys.argv[1:]))")
        cmd = [sys.executable, "-I", "-c", code] + [str(a) for a in args]
    else:
        cmd = [sys.executable, "-I", PIPE] + [str(a) for a in args]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    try:
        return p.returncode, json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else {}
    except ValueError:
        return p.returncode, {}


def ledger(root):
    return SC.independent_ledger(root)[0]


def suite(ck):
    roots = []
    try:
        # SR-1 a reused input altered between sessions: the next session is refused before writing anything.
        root = tempfile.mkdtemp(prefix="tmp_srchecks_", dir=HERE)
        roots.append(root)
        prereg, script = CAMP.build(root)
        pipe("run", "--root", root, "--prereg", prereg, "--session", "S1", "--synthetic", script, "--stop-after", 10)
        pr = json.load(open(prereg))
        e = next(e for c in pr["candidate"]["census"]["cases"] if c["case"] == "SYN02"     # 2026-11-02: freeze
                 for e in c["reuse"]["submissions"])
        with open(os.path.join(root, e["local_path"]), "ab") as f:
            f.write(b" ")
        snap = SC.snapshot(root)
        rc, res = pipe("run", "--root", root, "--prereg", prereg, "--session", "S2", "--synthetic", script)
        ck.eq("SR1 changed reuse input refused; nothing written", (rc, res.get("refused"), SC.snapshot(root) == snap),
              (3, [f"REUSE_INPUT_CHANGED {e['url']}"], True))
        # SR-2 t0 defaults to the recorded timeline; an earlier t0 is refused.
        root = tempfile.mkdtemp(prefix="tmp_srchecks_", dir=HERE)
        roots.append(root)
        prereg, script = CAMP.build(root)
        pipe("run", "--root", root, "--prereg", prereg, "--session", "S1", "--synthetic", script, "--stop-after", 10)
        last = max(r["t"] for r in ledger(root) if isinstance(r.get("t"), (int, float)))
        snap = SC.snapshot(root)
        rc, res = pipe("run", "--root", root, "--prereg", prereg, "--session", "S2", "--t0", 0, "--synthetic", script)
        ck.eq("SR2 earlier t0 refused; nothing written", (rc, res.get("refused"), SC.snapshot(root) == snap),
              (3, [f"TIMELINE_REGRESSION: t0 0.0 < last recorded {last}"], True))
        rc, res = pipe("run", "--root", root, "--prereg", prereg, "--session", "S2", "--synthetic", script, "--stop-after", 1)
        s2 = next(r for r in ledger(root) if r["type"] == "session_start" and r["session"] == "S2")
        ck.eq("SR2 default t0 continues the recorded timeline", (rc, s2["t"]), (0, last))
        # SR-3 / SR-4 renderer identity and run completeness in the manifest and the marker.
        pipe("render", "--root", root, "--prereg", prereg)
        d = os.path.join(root, OUT)
        man = json.load(open(os.path.join(d, "manifest.json")))
        mk = json.load(open(os.path.join(d, "artifacts.complete.json")))
        own = hashlib.sha256(open(os.path.join(HERE, "writers.py"), "rb").read()).hexdigest()
        ck.eq("SR3 renderer identity recorded in manifest and marker",
              ((man.get("rendered_by") or {}).get("diagnostics/comparison_metadata_snapshot/writers.py"), (mk.get("rendered_by") or {}).get("diagnostics/comparison_metadata_snapshot/writers.py")),
              (own, own))
        # SR-5 an interrupted run's case whose step-2 work never ran is flagged beside its selection.
        root5 = tempfile.mkdtemp(prefix="tmp_srchecks_", dir=HERE)
        roots.append(root5)
        prereg5, script5 = CAMP.build(root5)
        ref = tempfile.mkdtemp(prefix="tmp_srchecks_", dir=HERE)
        roots.append(ref)
        pr_ref, sc_ref = CAMP.build(ref)
        pipe("run", "--root", ref, "--prereg", pr_ref, "--session", "S1", "--synthetic", sc_ref)
        page21 = "https://data.sec.gov/submissions/CIK0000009005-submissions-021.json"
        k = next(i for i, r in enumerate((r for r in ledger(ref) if r["type"] == "attempt_start"), start=1)
                 if r["url"] == page21)
        pipe("run", "--root", root5, "--prereg", prereg5, "--session", "S1", "--synthetic", script5, "--storage-fault",
             f"ledger:before:attempt_start:{k}")
        pipe("render", "--root", root5, "--prereg", prereg5)
        rep5 = open(os.path.join(root5, OUT, "report.md")).read()
        sec = rep5.split("### SYN05")[1].split("\n### ")[0].splitlines()
        fi = next(i for i, x in enumerate(sec) if x.startswith("- Final selection"))
        man5 = json.load(open(os.path.join(root5, OUT, "manifest.json")))
        ck.eq("SR5 unfinished case flagged beside its selection, and in the manifest",
              (sec[fi], sec[fi + 1].startswith("- RUN INCOMPLETE FOR THIS CASE: 1 item(s) unfinished"),
               next(c["case_work"] for c in man5["cases"] if c["case"] == "SYN05"),
               next(c["case_work"] for c in man5["cases"] if c["case"] == "SYN01")),
              ("- Final selection: ESTABLISHED E = 2025-12-31 (CONFIRMED)", True, "UNFINISHED", "RECORDED_OUTCOMES_ONLY"))
        ck.eq("SR4 marker carries run completeness and request permission",
              ((mk.get("run_completeness") or {}).get("status"), mk.get("permits_requests")), ("INCOMPLETE_RUN", True))
    finally:
        for r in roots:
            shutil.rmtree(r, ignore_errors=True)


CONTROLS = [
    ("NSR1 reuse-change refusal removed", "PL.reuse_changes = lambda records, verified: []", ["SR1"]),
    ("NSR2 timeline regression accepted", "orig = PL.cmd_run\n"
     "def run(a):\n    a.t0 = 0.0 if a.t0 is None else a.t0\n    PL.recorded_ledger = lambda root: None\n    return orig(a)\n"
     "PL.cmd_run = run", ["SR2"]),
    ("NSR3 renderer identity dropped", "W.rendered_by = lambda: {}", ["SR3"]),
    ("NSR5 unfinished-case warning dropped", "W.unfinished_work = lambda c: []", ["SR5"]),
    ("NSR4 marker without run completeness", "orig = W.render\n"
     "def render(root, ri=None, **kw):\n    r = orig(root, ri, **kw)\n    import json as J\n"
     "    if r.get('marker'):\n        m = J.loads(r['marker']); m.pop('run_completeness', None); m.pop('permits_requests', None)\n"
     "        r['marker'] = (J.dumps(m, sort_keys=True, separators=(',', ':')) + '\\n').encode()\n    return r\n"
     "W.render = render", ["SR4"]),
]


def main():
    global MUTANT
    ck = Checker()
    suite(ck)
    lines, ok = [], True
    for label, mutant, intended in CONTROLS:
        MUTANT, c2, exc = mutant, Checker(), None
        try:
            suite(c2)
        except Exception as e:
            exc = f"{type(e).__name__}: {e}"
        finally:
            MUTANT = None
        hits = [f for f in c2.failures if any(f.startswith(p) for p in intended)]
        good = exc is None and bool(hits)
        ok = ok and good
        lines.append(f"  {label}: {'caught on its intended check' if good else 'NOT CAUGHT AS INTENDED'} "
                     f"({len(hits)} intended, {len(c2.failures) - len(hits)} other; "
                     f"{'exception ' + exc[:90] if exc else 'no exception'})")
    ck.eq("no temporary root left behind", [d for d in os.listdir(HERE) if d.startswith("tmp_srchecks_")], [])
    out = ["Self-review repair checks SR-1..SR-5 (synthetic only; network blocked).", "",
           f"Expectations checked: {ck.n}; not holding: {len(ck.failures)}"]
    out += [f"  NOT HOLDING {x}" for x in ck.failures]
    out += ["Negative controls:"] + lines
    good = ok and not ck.failures
    out += ["", "All expectations hold and every negative control is caught as intended." if good else "CHECKS DO NOT HOLD."]
    sys.stdout.write("\n".join(out) + "\n")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
