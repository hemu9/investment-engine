"""Demo scenarios for the metadata/snapshot slice (SYNTHETIC ONLY; presentation of existing tooling, adds no behaviour).

Each scenario builds the invented 13-case synthetic campaign in a fresh temporary root outside the repository, drives
the committed `pipeline.py` in fresh processes (each of which imports `netblock`, so no network connection is
possible), reads back the rendered artifacts, and deletes the temporary root. Nothing is written to the repository or
to the real run locations. Values are shown as the writers rendered them; nothing is re-interpreted.

The candidate view reads only the committed candidate preregistration and input-verification files (metadata and
hashes; no response body is opened).
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SLICE = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(SLICE, "..", ".."))
PIPE = os.path.join(SLICE, "pipeline.py")
OUT = os.path.join("diagnostics", "comparison_metadata_snapshot")
BANNER = ("SYNTHETIC DEMO. Invented cases SYN01-SYN13 and invented responses; no real issuer data, no collection, "
          "no network. Authorizes nothing.")


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


class Root:
    """A fresh temporary run root outside the repository, removed afterwards."""

    def __enter__(self):
        self.path = tempfile.mkdtemp(prefix="slice_demo_")
        code = ("import sys; sys.path.insert(0, sys.argv[1]); import netblock, synthetic_campaign as C; "
                "print(repr(C.build(sys.argv[2])))")
        subprocess.run([sys.executable, "-I", "-c", code, SLICE, self.path], check=True, capture_output=True)
        self.prereg = os.path.join(self.path, "synthetic_prereg.json")
        self.script = os.path.join(self.path, "script.json")
        self.steps = []
        return self

    def __exit__(self, *exc):
        shutil.rmtree(self.path, ignore_errors=True)

    def shown(self, x):
        s = str(x)
        return s.replace(self.path, "<tmp>").replace(REPO, "<repository>")

    def pipe(self, label, *args, expect=None):
        args = [str(a) for a in args]
        p = subprocess.run([sys.executable, "-I", PIPE] + args, capture_output=True, text=True, timeout=600)
        lines = p.stdout.strip().splitlines()
        try:
            result = json.loads(lines[-1]) if lines else None
        except ValueError:
            result = {"unparsed_output": p.stdout[-400:]}
        if isinstance(result, dict) and "requests_by_url" in result:      # long; the ledger view carries it
            result = dict(result, requests_by_url=f"{len(result['requests_by_url'])} URLs")
        step = {"label": label, "command": "pipeline.py " + " ".join(self.shown(a) for a in args),
                "exit": p.returncode, "result": json.loads(self.shown(json.dumps(result))) if result else None,
                "expected": expect}
        if p.returncode not in (0, 2, 3, 4) and not result:
            step["stderr_tail"] = self.shown(p.stderr[-400:])
        self.steps.append(step)
        return p.returncode, result or {}

    def run(self, label, session, *extra, expect=None):
        return self.pipe(label, "run", "--root", self.path, "--prereg", self.prereg, "--session", session,
                         "--synthetic", self.script, *extra, expect=expect)

    def render(self, label="render the artifacts"):
        return self.pipe(label, "render", "--root", self.path, "--prereg", self.prereg)

    def ledger_bytes(self):
        p = os.path.join(self.path, OUT, "ledger.jsonl")
        return open(p, "rb").read() if os.path.isfile(p) else b""

    def artifacts(self):
        d = os.path.join(self.path, OUT)
        out = {}
        for n in ("manifest.json", "facts.jsonl", "report.md", "artifacts.complete.json"):
            p = os.path.join(d, n)
            if os.path.isfile(p):
                with open(p, "rb") as f:
                    out[n] = f.read()
        return out


def sections(report):
    out = {}
    for part in report.split("\n### ")[1:]:
        out[part.split(" ", 1)[0]] = "### " + part.rstrip()
    return out


def line_of(section, prefix):
    for ln in section.splitlines():
        if ln.startswith(prefix):
            return ln[len(prefix):].strip()
    return None


def summarize(arts):
    """The rendered artifacts, as rendered: run record, per-case items, and each case's report section verbatim."""
    if "manifest.json" not in arts:
        return None
    man = json.loads(arts["manifest.json"])
    report = arts.get("report.md", b"").decode()
    secs = sections(report)
    cases = []
    for c in man["cases"]:
        sec = secs.get(c["case"], "")
        items = [{"url": i["url"], "kind": i.get("kind"), "concept": i.get("concept"), "origin": i.get("origin"),
                  "state": i.get("state"), "reason": i.get("reason"), "attempts": len(i.get("attempts") or []),
                  "bytes": sum(a.get("bytes") or 0 for a in i.get("attempts") or []),
                  "stops": [s.get("reason") for s in i.get("recorded_stops") or []]} for i in c["items"]]
        cases.append({"case": c["case"], "cik": c["cik"], "case_work": c.get("case_work"),
                      "final_selection": line_of(sec, "- Final selection:"),
                      "run_incomplete_flag": line_of(sec, "- RUN INCOMPLETE FOR THIS CASE:"),
                      "items": items, "report_section": sec})
    facts = [ln for ln in arts.get("facts.jsonl", b"").decode().splitlines() if ln.strip()]
    marker = json.loads(arts["artifacts.complete.json"]) if "artifacts.complete.json" in arts else None
    return {"status": man.get("status"), "run_completeness": man.get("run_completeness"),
            "accounting": man.get("accounting"), "sessions": man.get("sessions"), "orphans": man.get("orphans"),
            "ledger": man.get("ledger"), "timing_note": man.get("timing_note"),
            "authorization": man["run"].get("authorization"), "T": man["run"].get("T"),
            "configuration": man["run"].get("configuration"),
            "fact_rows": len(facts), "facts_sample": [json.loads(x) for x in facts[:3]],
            "marker": marker, "artifact_sha256": {k: sha_bytes(v) for k, v in arts.items()},
            "cases": cases, "report_md": report}


def scenario_full_run():
    with Root() as r:
        r.pipe("check the reuse inputs (hashes only; writes nothing)", "prepare", "--root", r.path, "--prereg",
               r.prereg, expect="exit 0, PREPARED")
        r.run("run one session to the end", "S1", expect="exit 0, COMPLETED")
        r.render()
        return {"steps": r.steps, "run": summarize(r.artifacts()), "checks": []}


def scenario_stop_resume(every=40):
    with Root() as base:
        base.run("baseline: one uninterrupted session", "S1")
        base.render()
        base_secs = sections(base.artifacts()["report.md"].decode())
    with Root() as r:
        n = 1
        while n <= 20:
            rc, res = r.run(f"session S{n}: stop cleanly after {every} requests (t0 continues the recorded timeline)",
                            f"S{n}", "--stop-after", every, expect="STOPPED_CLEANLY, then COMPLETED")
            if rc != 0 or res.get("status") != "STOPPED_CLEANLY":
                break
            n += 1
        r.render()
        arts = r.artifacts()
        secs = sections(arts["report.md"].decode())
        checks = [{"check": f"{c}: report section equals the uninterrupted run's", "holds": secs.get(c) == base_secs.get(c)}
                  for c in sorted(base_secs)]
        return {"steps": r.steps, "run": summarize(arts), "checks": checks}


def scenario_crash_recover(point="ledger:after:attempt_end:110"):
    with Root() as base:
        base.run("baseline: one uninterrupted session", "S1")
        base.render()
        base_secs = sections(base.artifacts()["report.md"].decode())
    with Root() as r:
        r.run(f"session S1: the process is killed by an injected fault ({point})", "S1", "--storage-fault", point,
              expect="killed (exit 77)")
        before = r.ledger_bytes()
        rc, res = r.run("session S2: a new session after the crash", "S2", expect="exit 0; no request dispatched")
        after = r.ledger_bytes()
        r.render()
        run = summarize(r.artifacts())
        checks = [
            {"check": "the new session dispatched no request (accounting unknown: fail-closed)",
             "holds": res.get("session_requests") == 0},
            {"check": "the ledger recorded before the crash is kept as an unchanged prefix",
             "holds": after[:len(before)] == before and len(before) > 0},
            {"check": "the rendered run is marked INCOMPLETE_RUN and permits no further request",
             "holds": bool(run) and run["run_completeness"]["status"] == "INCOMPLETE_RUN"
             and run["accounting"]["permits_requests"] is False},
        ]
        secs = sections(r.artifacts().get("report.md", b"").decode())
        unflagged = [c for c in sorted(base_secs) if "RUN INCOMPLETE FOR THIS CASE" not in secs.get(c, "")]
        checks.append({"check": f"every case without the flag ({', '.join(unflagged) or 'none'}) has the same report "
                                f"section as the uninterrupted run",
                       "holds": all(secs.get(c) == base_secs.get(c) for c in unflagged)})
        return {"steps": r.steps, "run": run, "checks": checks}


def scenario_refusals():
    with Root() as r:
        r.run("live mode", "S1", "--live", expect="exit 4, LIVE_EXECUTION_UNAVAILABLE")
        r.run("a normal synthetic session", "S1", expect="exit 0, COMPLETED")
        before = r.ledger_bytes()
        r.run("reuse the session ID S1", "S1", expect="exit 3, SESSION_ID_REUSED")
        r.run("a different authorization", "S2", "--authorization", "AUTH-OTHER", expect="exit 3, INCOMPATIBLE_RUN")
        r.run("a start time before the recorded timeline", "S2", "--t0", 0, expect="exit 3, TIMELINE_REGRESSION")
        r.pipe("the real candidate preregistration in synthetic mode", "run", "--root", r.path, "--prereg",
               os.path.join(SLICE, "candidate_preregistration.json"), "--session", "S2", "--synthetic", r.script,
               expect="exit 3, SYNTHETIC_MODE_REQUIRES_A_SYNTHETIC_PREREGISTRATION")
        r.pipe("a synthetic run aimed at the repository's run locations", "run", "--root", REPO, "--prereg", r.prereg,
               "--session", "S2", "--synthetic", r.script, expect="exit 3, REAL_RUN_LOCATION")
        after = r.ledger_bytes()
        checks = [{"check": "every refusal wrote nothing: the ledger is byte-identical before and after",
                   "holds": before == after and len(before) > 0}]
        for s in r.steps:
            exp = s["expected"] or ""
            if exp.startswith("exit "):
                code = int(exp.split(",")[0].split()[1])
                token = exp.split(", ", 1)[1] if ", " in exp else ""
                text = json.dumps(s["result"])
                checks.append({"check": f"{s['label']}: {exp}", "holds": s["exit"] == code and token in text})
        return {"steps": r.steps, "run": None, "checks": checks}


SCENARIOS = {
    "full_run": ("One complete synthetic run", scenario_full_run,
                 "13 invented cases through prepare, run and render: fresh and reused delivery, refused reuse, "
                 "unresolved availability and membership, identity mismatches, transport failures, retries, caps "
                 "and limits."),
    "stop_resume": ("Clean stops and restarts", scenario_stop_resume,
                    "The same run, stopped cleanly every 40 requests and resumed in new processes with new session "
                    "IDs. Each case's report section is compared with an uninterrupted run."),
    "crash_recover": ("Crash and fail-closed recovery", scenario_crash_recover,
                      "The process is killed mid-run. A new session sends nothing because consumption is unknown; "
                      "completed work is still rendered and affected cases are flagged."),
    "refusals": ("Refusals", scenario_refusals,
                 "Live mode, session-ID reuse, an authorization mismatch, a timeline regression, a real "
                 "preregistration in synthetic mode and the real run locations: each refused, writing nothing."),
}


def run_scenario(name):
    title, fn, about = SCENARIOS[name]
    res = fn()
    return dict(res, name=name, title=title, about=about, banner=BANNER)


def candidate():
    """The committed candidate preregistration and input verification: metadata and hashes only."""
    with open(os.path.join(SLICE, "candidate_preregistration.json"), "rb") as f:
        raw = f.read()
    c = json.loads(raw)
    with open(os.path.join(SLICE, "input_verification.json"), "rb") as f:
        v = json.loads(f.read())
    by_case = {}
    for e in v["entries"]:
        g = by_case.setdefault(e["case"], {}).setdefault(e["group"], {})
        g[e["status"]] = g.get(e["status"], 0) + 1
    return {
        "sha256": sha_bytes(raw), "status": c["status"], "authorizes_run": c["authorizes_run"], "T": c["T"],
        "slice": c["slice"], "decisions": c["decisions"], "selection": c["selection"],
        "configuration": c["configuration"], "census_E": c["census_E"], "unresolved": c["unresolved"],
        "code_pins": c["code_pins"], "input_pins": c["input_pins"], "reuse_source": c["reuse_source"],
        "census": [{"position": x["position"], "case": x["case"], "cik": x["cik"],
                    "verification": by_case.get(x["case"], {})} for x in c["census"]["cases"]],
        "verification": {"status": v["status"], "counts": v["counts"],
                         "manifest_sha256_matches": v["manifest_sha256_matches"],
                         "disagreements_with_harness_verifier": v["disagreements_with_harness_verifier"]},
    }
