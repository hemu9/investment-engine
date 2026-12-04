"""Integrated acceptance checks for the metadata/snapshot slice after the timing repair and execution controls
(2026-11-02; AC10 added 2026-11-03). Synthetic only; network blocked; every run and render a fresh `pipeline.py`
process, except AC8 and the restart check of AC10, which drive the live path in-process with injected test doubles.

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/acceptance_checks.py

What this adds to integration_checks.py (the 13-case workflow, resumes, determinism, crashes, budgets at reduced
scale, guards) and invariant_checks.py (generated restarts, delivery mixes, crash sweep):
  AC1 the approved 200 MB aggregate-byte threshold at full scale, with generated bodies, checked on the raw files;
  AC2 the timing counterexamples and timing doubles through the entry point: slow read, late wake-up, final-request
      overrun, storage and processing delays, a threshold crossed while attempt_start is written, pacing and
      backoff under oversleeping;
  AC3 clean stops and fresh-process resumes under oversleeping;
  AC4 a process death inside a request: unknown consumption blocks, completed work is preserved and reported;
  AC5 refusal without mutation: candidate, missing or mismatched authorization, inconsistent or changed freeze,
      changed input pin, changed and unpinned code (including a real code change in a copied tree), runtime, test
      options in live mode, an earlier standalone check, render with another preregistration;
  AC6 artifact publication: closing the run, interrupted publication, residue, stale artifact sets;
  AC7 the final reports and marker: provenance, binding, renderer, unknowns, stopped work, disclosures;
  AC8 the live path with test doubles (scripted opener, fake clock and sleeper, test candidate deriver, temporary
      approved root): every check of a real run runs unchanged; external network execution stays blocked;
  AC9 an operator's SIGINT or SIGTERM inside a request (SR-S1), and SIGHUP (SR7-6);
  AC10 self-review round 7 (2026-11-03): live --t0 refused and the backoff kept in actual time across an immediate
      live restart; run IDs that are not plain names, and duplicate JSON keys, refused; loaded modules of any file
      type or through a symbolic link counted; standard-library names in the repository's import directories refused;
      session and authorization IDs that would add lines to the report refused; and (round 9) a real document outside
      python3 -I, and a live run with an environment-set or empty TLS trust store, refused;
  AC11 the Q-CB systemic-failure stop (decided 2026-11-03 under the owner's delegation).
Expectations are hand-stated from the fixtures. Assertions read ledgers with storage_checks' independent reader,
hash raw files and whole roots, and parse the artifacts. Temporary roots are removed.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import netblock  # noqa: E402

import contextlib  # noqa: E402
import hashlib  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
import integration_checks as IC  # noqa: E402  (pipe, sessions, read_out, FINALS)
import storage_checks as SC  # noqa: E402
import slice_fixtures_r2 as FX2  # noqa: E402
import synthetic_chain as CAMP  # noqa: E402
import prereg as P  # noqa: E402
import writers as W  # noqa: E402

OUT = IC.OUT
pipe, read_out, ledger = IC.pipe, IC.read_out, IC.ledger
SYN01_SUB = FX2.surl(9001)
SYN01_BODY = dict(CAMP.main_cases()[0][1])[SYN01_SUB][0][1]


class Checker(IC.Checker):
    pass


def tmp():
    return tempfile.mkdtemp(prefix="tmp_acceptance_", dir=HERE)


def fresh(kind="main", **kw):
    d = tmp()
    fz, sc = CAMP.build(d, kind, **kw)
    return d, fz, sc


def recs_of(root, t, **kw):
    return [r for r in ledger(root)[0] if r["type"] == t and all(r.get(k) == v for k, v in kw.items())]


def run(root, fz, sc, session="S1", *extra, mutant=None):
    return pipe("run", "--root", root, "--prereg", fz, "--session", session, "--synthetic", sc, *extra, mutant=mutant)


def manifest(root):
    out = read_out(root)
    return json.loads(out["manifest.json"]) if "manifest.json" in out else None, \
        out.get("report.md", b"").decode()


def items(man):
    return {(c["case"], i.get("name") or i.get("concept") or "sub"): i for c in man["cases"] for i in c["items"]}


def final_selections(rep):
    secs = IC.sections(rep)
    return {c: next((ln[len("- Final selection: "):] for ln in secs.get(c, "").splitlines()
                     if ln.startswith("- Final selection: ")), None) for c in secs}


def write_json(path, obj):
    with open(path, "wb") as f:
        f.write(P.dump(obj))
    return path


def sha_file(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def refreeze(root, fz, change, name, auth_kw=None):
    """A consistent freeze whose embedded candidate is changed by `change`, with an authorization record naming it."""
    with open(fz, "rb") as f:
        freeze = json.loads(f.read())
    cand = json.loads(P.dump(freeze["candidate"]))
    change(cand)
    cb = P.dump(cand)
    new = P.make_freeze(cb, freeze["run_id"], freeze["user_agent"])
    path = write_json(os.path.join(root, f"{name}_freeze.json"), new)
    rec = CAMP.authorization_record(P.dump(new), freeze["run_id"])
    rec.update(auth_kw or {})
    return path, write_json(os.path.join(root, f"{name}_authorization.json"), rec)


# ------------------------------------------------------------------------------------------------------------
def ac1_full_scale_bytes(ck):
    root, fz, sc = fresh("agg_bytes_full")
    try:
        rc, res = run(root, fz, sc)
        rc2, _ = pipe("render", "--root", root, "--prereg", fz)
        recs = ledger(root)[0]
        ends = [r for r in recs if r["type"] == "attempt_end"]
        total = sum(e["bytes"] for e in ends)
        raw_dir = os.path.join(root, "data", "comparison_metadata_snapshot", "raw", "RUN-SYNTHETIC-AGG_BYTES_FULL")
        on_disk = {n: os.path.getsize(os.path.join(raw_dir, n)) for n in os.listdir(raw_dir)
                   if os.path.isfile(os.path.join(raw_dir, n))}
        hashes_ok = all(sha_file(os.path.join(raw_dir, e["raw"])) == e["sha256"] for e in ends if e.get("raw"))
        man, rep = manifest(root)
        it = items(man) if man else {}
        pages = lambda c, cik: [it[(c, FX2.pname(cik, i))]["state"] for i in range(1, 6)]  # noqa: E731
        ck.eq("AC1 the approved 200 MB threshold at full scale: the threshold is crossed by the last response",
              (rc, res.get("status"), rc2, man["run"]["config"]["aggregate_bytes"] if man else None,
               total >= 200_000_000, total - ends[-1]["bytes"] < 200_000_000, len(ends), res.get("dispatched")),
              (0, "COMPLETED", 0, 200_000_000, True, True, 63, 63))
        ck.eq("AC1 raw files on disk: one per stored body, sizes sum to the ledger's bytes, every hash matches",
              (len(on_disk), sum(on_disk.values()) == total, hashes_ok), (63, True, True))
        ck.eq("AC1 per-case 15 MB stops in cases 1-12; case 13 stops at the aggregate threshold; concepts limited",
              ([pages(f"FUL{n:02d}", 9400 + n) for n in (1, 12)], pages("FUL13", 9413),
               it[("FUL01", "us-gaap:Revenues")]["state"], it[("FUL13", "us-gaap:Revenues")]["state"]),
              ([["PARSED"] * 4 + ["LIMIT: CASE_BYTES"]] * 2, ["PARSED"] * 2 + ["LIMIT: AGGREGATE_BYTES"] * 3,
               "LIMIT: CASE_BYTES", "LIMIT: AGGREGATE_BYTES"))
        ck.eq("AC1 accounting in the manifest equals the ledger", man["accounting"]["known"]["aggregate_bytes"], total)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def ac2_timing(ck, mutant=None):
    slow = [("ok", SYN01_BODY, {}, 0.05, 40.0), ("ok", SYN01_BODY, {}, 0.05)]
    # (a) slow body read, then a normal retry, under a 35 s threshold
    root, fz, sc = fresh(script_over={SYN01_SUB: slow}, config={"elapsed_seconds": 35.0})
    try:
        rc, res = run(root, fz, sc, mutant=mutant)
        st, obs = recs_of(root, "attempt_start"), recs_of(root, "transport_observation")
        stop = recs_of(root, "session_stop")
        ck.eq("AC2a slow read (40.05 s) under a 35 s threshold: no second request; elapsed accounted in full",
              (rc, res.get("dispatched"), [(o["dispatch_t"], o["end_t"]) for o in obs], [e["t"] for e in st],
               stop[0]["t"] if stop else None),
              (0, 1, [(0.0, 40.05)], [0.0], 40.05))
        pipe("render", "--root", root, "--prereg", fz)
        man, rep = manifest(root)
        ck.eq("AC2a report: the overrun disclosed, the item limited, elapsed known",
              (items(man)[("SYN01", "sub")]["state"], "ran past the 30 s timeout under its decided reading (Q-TO A)" in rep,
               man["accounting"]["known"]["closed_elapsed"]), ("LIMIT: ELAPSED", True, 40.05))
    finally:
        shutil.rmtree(root, ignore_errors=True)
    # (b) every wait oversleeps by 1 s, under a 0.5 s threshold
    root, fz, sc = fresh(timing={"sleep_overshoot": 1.0}, config={"elapsed_seconds": 0.5})
    try:
        rc, res = run(root, fz, sc, mutant=mutant)
        na = recs_of(root, "not_attempted")
        ck.eq("AC2b late wake-up under a 0.5 s threshold: one request only; scheduled 0.2 s, observed 1.2 s",
              (rc, res.get("dispatched"), [(n.get("scheduled_t"), n["t"], n["reason"]) for n in na[:1]]),
              (0, 1, [(0.2, 1.2, "LIMIT: ELAPSED")]))
    finally:
        shutil.rmtree(root, ignore_errors=True)
    # (c) the overrun is the session's last request (a clean stop), then a fresh-process resume
    root, fz, sc = fresh(script_over={SYN01_SUB: slow})
    try:
        rc, res = run(root, fz, sc, "S1", "--stop-after", 1, mutant=mutant)
        rc2, res2 = run(root, fz, sc, "S2", mutant=mutant)
        ss = {r["session"]: r["t"] for r in recs_of(root, "session_start")}
        sp = {r["session"]: r["t"] for r in recs_of(root, "session_stop")}
        ck.eq("AC2c final-request overrun: session S1 spans 40.05 s (dec43ae accounted 30 s); S2 resumes after it",
              (rc, res.get("status"), sp.get("S1"), ss.get("S2"), rc2, res2.get("status")),
              (0, "STOPPED_CLEANLY", 40.05, 40.05, 0, "COMPLETED"))
    finally:
        shutil.rmtree(root, ignore_errors=True)
    # (d) storage and processing delays consume elapsed time
    roots = []
    try:
        counts = {}
        for label, timing in (("plain", None), ("delayed", {"store_delay": 1.0, "ledger_delay": {"item_state": 0.5}})):
            root, fz, sc = fresh(timing=timing, config={"elapsed_seconds": 20.0})
            roots.append(root)
            rc, res = run(root, fz, sc, mutant=mutant)
            stored = len([e for e in recs_of(root, "attempt_end") if e.get("raw")])
            states = len(recs_of(root, "item_state"))
            span = recs_of(root, "session_stop")[0]["t"] - recs_of(root, "session_start")[0]["t"]
            counts[label] = (res.get("dispatched"), stored, states, round(span, 6))
        d, s, n, span = counts["delayed"]
        ck.eq("AC2d storage (1 s per body) and processing (0.5 s per state) delays are consumed elapsed time: fewer "
              "requests before the 20 s threshold, and the session span covers every delay",
              (d < counts["plain"][0], span >= s * 1.0 + n * 0.5 + d * 0.05, span >= 20.0), (True, True, True))
    finally:
        for r in roots:
            shutil.rmtree(r, ignore_errors=True)
    # (e) the threshold is crossed while attempt_start is written: withdrawn before dispatch
    root, fz, sc = fresh(timing={"ledger_delay": {"attempt_start": 1.5}}, config={"elapsed_seconds": 1.0})
    try:
        rc, res = run(root, fz, sc, mutant=mutant)
        en = recs_of(root, "attempt_end")
        pipe("render", "--root", root, "--prereg", fz)
        man, rep = manifest(root)
        ck.eq("AC2e withdrawn before dispatch: nothing sent, 0 bytes, LIMIT recorded, disclosed and counted",
              (rc, res.get("dispatched"), [(e["outcome"], e["bytes"]) for e in en],
               items(man)[("SYN01", "sub")]["state"] if man else None,
               len((man or {}).get("accounting", {}).get("withdrawn_before_dispatch", [])),
               "withdrawn immediately before dispatch" in rep),
              (0, 0, [("WITHDRAWN_BEFORE_DISPATCH", 0)], "LIMIT: ELAPSED", 1, True))
    finally:
        shutil.rmtree(root, ignore_errors=True)
    # (f) pacing and backoff follow actual events when every wait oversleeps by 0.3 s; outcomes unchanged
    root, fz, sc = fresh(timing={"sleep_overshoot": 0.3})
    try:
        rc, res = run(root, fz, sc, mutant=mutant)
        obs = [o for o in recs_of(root, "transport_observation") if o.get("dispatched")]
        gaps = [round(b["dispatch_t"] - a["dispatch_t"], 6) for a, b in zip(obs, obs[1:])]
        q1 = FX2.purl(FX2.pname(9010, 1))
        en, o1 = recs_of(root, "attempt_end", url=q1), [o for o in obs if o["url"] == q1]
        pipe("render", "--root", root, "--prereg", fz)
        man, rep = manifest(root)
        ck.eq("AC2f actual spacing >= 0.2 s; backoff >= 2 s and 4 s after each actual end; outcomes as without delay",
              (rc, min(gaps) >= 0.2, round(o1[1]["dispatch_t"] - en[0]["t"], 6) >= 2.0,
               round(o1[2]["dispatch_t"] - en[1]["t"], 6) >= 4.0, final_selections(rep) == IC.FINALS),
              (0, True, True, True, True))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def ac3_resumes(ck):
    base, fzb, scb = fresh(timing={"sleep_overshoot": 0.3})
    root, fz, sc = fresh(timing={"sleep_overshoot": 0.3})
    try:
        IC.sessions(base, fzb, scb)
        statuses = IC.sessions(root, fz, sc, stop_every=25)
        recs = ledger(root)[0]
        per = [len([r for r in recs if r["type"] == "attempt_start" and r["session"] == f"S{i}"]) for i in range(1, 6)]
        obs = [r for r in recs if r["type"] == "transport_observation" and r.get("dispatched")]
        boundary = [round(b["dispatch_t"] - a["dispatch_t"], 6) for a, b in zip(obs, obs[1:])
                    if a["session"] != b["session"]]
        for r_ in (base, root):
            pipe("render", "--root", r_, "--prereg", os.path.join(r_, "synthetic_freeze.json"))
        mb, rb = manifest(base)
        mr, rr = manifest(root)
        ck.eq("AC3 five fresh-process sessions under oversleeping; spacing kept across every session boundary",
              (statuses, per, min(boundary) >= 0.2), ([(0, "STOPPED_CLEANLY")] * 4 + [(0, "COMPLETED")],
                                                       [25, 25, 25, 25, 24], True))
        ck.eq("AC3 the resumed run's outcomes and case sections equal the uninterrupted run's",
              (final_selections(rr) == IC.FINALS, rr.split("## Cases")[1] == rb.split("## Cases")[1],
               IC.normalized(mr["cases"]) == IC.normalized(mb["cases"])), (True, True, True))
    finally:
        shutil.rmtree(base, ignore_errors=True)
        shutil.rmtree(root, ignore_errors=True)


def ac4_death_in_request(ck):
    page3 = FX2.purl(FX2.pname(9005, 3))
    root, fz, sc = fresh(script_over={page3: [("die",)]})
    try:
        rc, res = run(root, fz, sc, "S1")
        recs1 = ledger(root)[0]
        ok_bodies = [e for e in recs1 if e["type"] == "attempt_end" and e["outcome"] == "ok"]
        rc2, res2 = run(root, fz, sc, "S2")
        rc3, _ = pipe("render", "--root", root, "--prereg", fz)
        man, rep = manifest(root)
        it = items(man)
        ck.eq("AC4 death inside a request: the next session sends nothing; the attempt stays without an end",
              (rc, rc2, res2.get("dispatched"), it[("SYN05", FX2.pname(9005, 3))]["state"],
               [a["completion"] for a in it[("SYN05", FX2.pname(9005, 3))]["attempts"]]),
              (77, 0, 0, "INTERRUPTED_ATTEMPT", ["NO_ATTEMPT_END"]))
        parsed_fresh = [i for i in it.values() if i["origin"] == "fresh" and i["state"] == "PARSED"]
        ck.eq("AC4 completed work preserved: every body stored before the death is rendered as parsed evidence",
              (rc3, len(parsed_fresh), len(ok_bodies),
               sorted(i["url"] for i in parsed_fresh) == sorted(e["url"] for e in ok_bodies)),
              (0, len(ok_bodies), len(ok_bodies), True))
        ck.eq("AC4 unknown consumption kept and blocking; the run is incomplete and says so (every case flagged except "
              "SYN02, which is delivered entirely by reuse)",
              (man["accounting"]["permits_requests"], len(man["accounting"]["unknown_bytes"]),
               man["accounting"]["unknown_elapsed"], man["run_completeness"]["status"],
               "- New requests permitted under this authorization: NO" in rep,
               sorted(set(IC.ORDER) - {c for c, sec in IC.sections(rep).items() if "- RUN INCOMPLETE FOR THIS CASE" in sec}),
               json.loads(read_out(root)["artifacts.complete.json"])["permits_requests"]),
              (False, 1, ["session S1: no session_stop"], "INCOMPLETE_RUN", True, ["SYN02"], False))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def copied_tree(modify):
    """A copy of this directory's sources beside symlinks to the rest of the repository, with one file modified
    (none when `modify` is None)."""
    d = tmp()
    rep = os.path.join(d, "repo")
    here = os.path.join(rep, "diagnostics", "comparison_metadata_snapshot")
    os.makedirs(here)
    for n in os.listdir(HERE):
        if n.endswith(".py") and not n.startswith("tmp_"):
            shutil.copy2(os.path.join(HERE, n), os.path.join(here, n))
    os.symlink(os.path.join(REPO, "src"), os.path.join(rep, "src"))
    os.symlink(os.path.join(REPO, "diagnostics", "comparison_feasibility_pilot"),
               os.path.join(rep, "diagnostics", "comparison_feasibility_pilot"))
    if modify is not None:
        with open(os.path.join(here, modify), "ab") as f:
            f.write(b"\n# a local change after the freeze was built\n")
    return d, os.path.join(here, "pipeline.py")


def ac5_refusals(ck, mutant=None):
    root, fz, sc = fresh()
    auth = CAMP.auth_path(fz)
    try:
        run(root, fz, sc, "S1", "--stop-after", 10)

        def refused(label, cmd, want_rc, want, *, mut=mutant):
            snap = SC.snapshot(root)
            rc, res = cmd(mut)
            ck.eq(f"AC5 {label}: refused, nothing written", (rc, (res or {}).get("refused"), SC.snapshot(root) == snap),
                  (want_rc, want, True))
        cand = os.path.join(root, "synthetic_candidate.json")
        refused("a candidate is not an execution freeze",
                lambda m: pipe("run", "--root", root, "--prereg", cand, "--session", "S2", "--synthetic", sc,
                               "--authorization-record", auth, mutant=m), 3, ["CANDIDATE_IS_NOT_AN_EXECUTION_FREEZE"])
        refused("no authorization record",
                lambda m: pipe("run", "--root", root, "--prereg", fz, "--session", "S2", "--synthetic", sc,
                               "--authorization-record", "", mutant=m), 3, ["AUTHORIZATION_RECORD_MISSING"])
        with open(fz, "rb") as f:
            fb = f.read()
        other = write_json(os.path.join(root, "x_auth_other_freeze.json"),
                           dict(CAMP.authorization_record(fb, "RUN-SYNTHETIC-MAIN"),
                                execution_freeze_sha256=sha_file(cand)))
        other_run = write_json(os.path.join(root, "x_auth_other_run.json"), CAMP.authorization_record(fb, "RUN-OTHER"))
        refused("an authorization record naming another freeze",
                lambda m: run(root, fz, sc, "S2", "--authorization-record", other, mutant=m), 3,
                ["AUTHORIZATION_NAMES_ANOTHER_FREEZE"])
        refused("an authorization record naming another run",
                lambda m: run(root, fz, sc, "S2", "--authorization-record", other_run, mutant=m), 3,
                ["AUTHORIZATION_NAMES_ANOTHER_RUN"])
        tampered = json.loads(fb)
        tampered["candidate"]["configuration"]["case_bytes"] = 99_000_000
        tp = write_json(os.path.join(root, "x_tampered_freeze.json"), tampered)
        refused("a freeze whose embedded candidate was edited",
                lambda m: run(root, tp, sc, "S2", "--authorization-record", auth, mutant=m), 3,
                ["FREEZE_INCONSISTENT: candidate_sha256"])
        cfz, cauth = refreeze(root, fz, lambda c: c["configuration"].update(case_bytes=99_000_000), "x_cfg")
        refused("a consistent new freeze (other configuration) against the existing run",
                lambda m: run(root, cfz, sc, "S2", "--authorization-record", cauth, mutant=m), 3,
                ["INCOMPATIBLE_RUN: config", "INCOMPATIBLE_RUN: input_pins"])
        rfz, rauth = refreeze(root, fz, lambda c: c.update(runtime={"implementation": "CPython", "version": "0.0.0"}),
                              "x_rt")
        refused("a pinned runtime that is not the running one",
                lambda m: run(root, rfz, sc, "S2", "--authorization-record", rauth, mutant=m), 3,
                [f"RUNTIME_MISMATCH pinned {{'implementation': 'CPython', 'version': '0.0.0'}} != running "
                 f"{CAMP.PN.runtime()}"])
        tr_rel = "diagnostics/comparison_metadata_snapshot/transport.py"
        kfz, kauth = refreeze(root, fz, lambda c: c["code_pins"].update({tr_rel: "0" * 64}), "x_code")
        refused("a code pin that does not match the file in use",
                lambda m: run(root, kfz, sc, "S2", "--authorization-record", kauth, mutant=m), 3,
                [f"CODE_PIN_MISMATCH {tr_rel}"])
        cl_rel = "diagnostics/comparison_metadata_snapshot/clocked.py"
        ufz, uauth = refreeze(root, fz, lambda c: c["code_pins"].pop(cl_rel), "x_unpinned")
        refused("a loaded module that the freeze does not pin",
                lambda m: run(root, ufz, sc, "S2", "--authorization-record", uauth, mutant=m), 3,
                [f"UNPINNED_MODULE_LOADED {cl_rel}"])
        refused("a test-only option in live mode (usage error, before any check)",
                lambda m: pipe("run", "--root", root, "--prereg", fz, "--session", "S2", "--live", "--storage-fault",
                               "store:partial:1", mutant=m), 2, ["TEST_OPTION_ONLY_IN_SYNTHETIC_MODE --storage-fault"])
        # a real code change, in a copied tree, after the freeze was built
        d, copy_pipe = copied_tree("transport.py")
        try:
            snap = SC.snapshot(root)
            p = subprocess.run([sys.executable, "-I", copy_pipe, "run", "--root", root, "--prereg", fz,
                                "--authorization-record", auth, "--session", "S2", "--synthetic", sc],
                               capture_output=True, text=True, timeout=600)
            res = json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else {}
            p2 = subprocess.run([sys.executable, "-I", copy_pipe, "render", "--root", root, "--prereg", fz],
                                capture_output=True, text=True, timeout=600)
            res2 = json.loads(p2.stdout.strip().splitlines()[-1]) if p2.stdout.strip() else {}
            ck.eq("AC5 a source file changed on disk after the freeze: run and render refused, nothing written",
                  (p.returncode, res.get("refused"), p2.returncode, res2.get("refused"), SC.snapshot(root) == snap),
                  (3, [f"CODE_PIN_MISMATCH {tr_rel}"], 3, [f"CODE_PIN_MISMATCH {tr_rel}"], True))
        finally:
            shutil.rmtree(d, ignore_errors=True)
        # an earlier standalone check cannot mask a later input change
        rc, res = pipe("prepare", "--root", root, "--prereg", fz, mutant=mutant)
        man_path = os.path.join(root, "reuse", "manifest.json")
        with open(man_path, "ab") as f:
            f.write(b" ")
        snap = SC.snapshot(root)
        rc2, res2 = run(root, fz, sc, "S2", mutant=mutant)
        ck.eq("AC5 prepare passed earlier; the reuse manifest then changed: the run refuses at the point of use",
              (rc, res.get("refusals_at_this_point"), rc2, res2.get("refused"), SC.snapshot(root) == snap),
              (0, [], 3, ["INPUT_PIN_MISMATCH reuse/manifest.json"], True))
    finally:
        shutil.rmtree(root, ignore_errors=True)
    # render with a preregistration that is not the run's
    root, fz, sc = fresh()
    try:
        run(root, fz, sc)
        ofz, _ = refreeze(root, fz, lambda c: c.update(status="SYNTHETIC TEST INPUT ONLY (another freeze)"), "x_other")
        snap = SC.snapshot(root)
        rc, res = pipe("render", "--root", root, "--prereg", ofz,
                       mutant="render_any_preregistration" if mutant == "render_any_preregistration" else None)
        ck.eq("AC5 render with a preregistration that is not the run's: refused, nothing written",
              (rc, res.get("refused"), SC.snapshot(root) == snap), (3, ["PREREGISTRATION_IS_NOT_THIS_RUNS"], True))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def ac6_publication(ck, mutant=None):
    a, fza, sca = fresh()
    b, fzb, scb = fresh()
    c, fzc, scc = fresh()
    try:
        run(a, fza, sca, "S1", "--stop-after", 10)
        rc, res = pipe("render", "--root", a, "--prereg", fza)
        snap = SC.snapshot(a)
        rc2, res2 = run(a, fza, sca, "S2", mutant=mutant)
        ck.eq("AC6 rendering closes the run: a later session is refused and nothing is written",
              (rc, res.get("status"), rc2, (res2.get("refused") or [""])[0][:20], SC.snapshot(a) == snap),
              (0, "WRITTEN", 3, "ARTIFACTS_PUBLISHED ", True))
        run(b, fzb, scb, "S1", "--stop-after", 10)
        run(b, fzb, scb, "S2")
        for n in IC.ARTS:
            shutil.copy2(os.path.join(a, OUT, n), os.path.join(b, OUT, n))
        ck.eq("AC6 an artifact set rendered from an earlier ledger state is reported stale",
              (W.artifact_set_status(a), W.artifact_set_status(b)), ("COMPLETE", "STALE: LEDGER_CHANGED_SINCE_RENDER"))
        run(c, fzc, scc)
        rc, _ = pipe("render", "--root", c, "--prereg", fzc, "--writer-fault", "writer:partial:1")
        snap = SC.snapshot(c)
        rc2, res2 = run(c, fzc, scc, "S2", mutant=mutant)
        unchanged = SC.snapshot(c) == snap
        rc3, res3 = pipe("render", "--root", c, "--prereg", fzc)
        ck.eq("AC6 interrupted publication: residue blocks a new session; a re-render completes the set",
              (rc, rc2, res2.get("refused"), unchanged, rc3, res3.get("residue"), W.artifact_set_status(c)),
              (77, 3, ["ARTIFACTS_PUBLISHED ['manifest.json.partial.1']"], True, 0, ["manifest.json.partial.1"],
               "COMPLETE"))
    finally:
        for r in (a, b, c):
            shutil.rmtree(r, ignore_errors=True)


def ac7_reports(ck):
    root, fz, sc = fresh()
    try:
        run(root, fz, sc)
        pipe("render", "--root", root, "--prereg", fz)
        man, rep = manifest(root)
        mk = json.loads(read_out(root)["artifacts.complete.json"])
        it = items(man)
        here = "diagnostics/comparison_metadata_snapshot/"
        ck.eq("AC7 the marker binds run, authorization, freeze, authorization record and reuse manifest",
              (mk["run_id"], mk["authorization"], mk["input_pins"]["execution_freeze_sha256"],
               mk["input_pins"]["authorization_record_sha256"], mk["input_pins"]["reuse_manifest_sha256"],
               mk["status"], mk["source_ledger_sha256"] == hashlib.sha256(
                   open(os.path.join(root, OUT, "ledger.jsonl"), "rb").read()).hexdigest()),
              ("RUN-SYNTHETIC-MAIN", "AUTH-SYNTHETIC-CAMPAIGN", sha_file(fz), sha_file(CAMP.auth_path(fz)),
               sha_file(os.path.join(root, "reuse", "manifest.json")), "SYNTHETIC_PREPARATION_RENDER", True))
        ck.eq("AC7 the actual renderer: every loaded repository module, with the entry point and writers current",
              (man["rendered_by"] == mk["rendered_by"], mk["rendered_by"].get(here + "pipeline.py") ==
               sha_file(os.path.join(HERE, "pipeline.py")), mk["rendered_by"].get(here + "writers.py") ==
               sha_file(os.path.join(HERE, "writers.py")), here + "integration_checks.py" in mk["rendered_by"],
               man["code_pin_check"]), (True, True, True, False, "PINNED_FILES_AND_LOADED_MODULES"))
        ck.eq("AC7 provenance: reused items carry their frozen entry and vintage; fresh items their attempts",
              (it[("SYN02", "sub")]["origin"], it[("SYN02", "sub")]["reuse"]["frozen_entry"]["retrieved_at"],
               it[("SYN01", "sub")]["origin"], [a["outcome"] for a in it[("SYN01", "sub")]["attempts"]],
               it[("SYN01", "sub")]["transport_observations"][0]["dispatched"]),
              ("reused", "2026-10-11T00:00:00+00:00", "fresh", ["ok"], True))
        want = ["GAP: SELECTION_UNRESOLVED (LATE_EVIDENCE_CHANGE); provisional candidate only: 2024-12-31",
                "U_s membership UNRESOLVED 9007-Q1", "U_s membership UNRESOLVED 9007-X: ['CONFLICTING_LISTINGS']",
                "K(E, T): GAP: K_COVERAGE_UNESTABLISHED", "snapshot not validated",
                "Census E: UNRESOLVED in the binding", "LIMIT: PER_CASE_REQUESTS", "run timeline in seconds"]
        ck.eq("AC7 the report keeps unresolved selection and membership, conflicts, gaps and stopped work",
              [w for w in want if w not in rep and w not in man["timing_note"]], [])
        bad = [w for w in ("PASS", "FAIL", "eligible", "ELIGIBLE") if w in rep]
        ck.eq("AC7 no eligibility, classification or PASS/FAIL wording", bad, [])
    finally:
        shutil.rmtree(root, ignore_errors=True)


# ------------------------------------------------------------------------------------------------------------
def ac8_live_with_doubles(ck):
    """The live path in this process, with test doubles injected through pipeline.LIVE_ENVIRONMENT only."""
    import pipeline as PL
    import transport_fakes as TF
    root, sfz, ssc = fresh()
    saved = dict(PL.LIVE_ENVIRONMENT)
    try:
        with open(os.path.join(root, "synthetic_candidate.json"), "rb") as f:
            scand = json.loads(f.read())
        cand = dict(scand, artifact="candidate_preregistration", synthetic=False,
                    status="TEST CANDIDATE FOR THE LIVE-WIRING CHECK. NOT A REAL CANDIDATE.",
                    configuration=PL.APPROVED_CONFIGURATION, T=PL.H3.T.isoformat())
        cb = P.dump(cand)
        fz = write_json(os.path.join(root, "live_test_freeze.json"),
                        P.make_freeze(cb, "RUN-LIVE-WIRING-TEST", "Synthetic Live Wiring Check synthetic-contact@invalid.test"))
        auth = write_json(os.path.join(root, "live_test_authorization.json"),
                          dict(CAMP.authorization_record(P.dump(json.loads(open(fz, "rb").read())), "RUN-LIVE-WIRING-TEST",
                                                         "TEST-LIVE-WIRING-NOT-AN-OWNER-DECISION"), synthetic=False))
        script, _ = PL.decode_script(ssc)
        made = {}

        def io_doubles(authorization):
            clock = TF.FakeClock(0.0)
            opener, handler = TF.scripted_opener(script, clock)
            made.update(handler=handler, authorization=authorization)
            return opener, clock, TF.FakeSleeper(clock), "FakeClock [live-wiring test double]"
        PL.LIVE_ENVIRONMENT.update(io=io_doubles, derive_candidate=lambda: json.loads(cb), approved_root=root)

        def call(*argv):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = PL.main([str(a) for a in argv])
            return rc, json.loads(buf.getvalue().strip().splitlines()[-1])
        rc, res = call("run", "--root", root, "--prereg", fz, "--authorization-record", auth, "--session", "S1", "--live")
        rc2, res2 = call("render", "--root", root, "--prereg", fz)
        man, rep = manifest(root)
        ck.eq("AC8 the live path with test doubles: verified, run with the freeze's User-Agent, rendered as a "
              "research run", (rc, res.get("status"), res.get("dispatched"), rc2,
                               sorted({h.get("User-agent") for _, h in made["handler"].requests}),
                               made["authorization"]["authorization_id"], man["status"] if man else None,
                               rep.startswith("# Metadata and snapshot slice: rendered report (RESEARCH RUN)")),
              (0, "COMPLETED", 124, 0, ["Synthetic Live Wiring Check synthetic-contact@invalid.test"],
               "TEST-LIVE-WIRING-NOT-AN-OWNER-DECISION", "RESEARCH_RUN_RENDER", True))
        ck.eq("AC8 outcomes equal the synthetic rehearsal's", final_selections(rep), IC.FINALS)
        clock, label = PL.live_clock()
        t1, t2 = clock(), clock()
        ck.eq("AC8 the live clock keeps counting during system sleep (not time.monotonic, which is mach_absolute_time "
              "on macOS); each session records its clock",
              (label.split(" ")[0], t2 >= t1, recs_of(root, "session_start")[0].get("clock")),
              ({"darwin": "clock_gettime(CLOCK_MONOTONIC)", "linux": "clock_gettime(CLOCK_BOOTTIME)"}.get(sys.platform),
               True, "FakeClock [live-wiring test double]"))
        # refusals specific to a real (non-synthetic) freeze, still with doubles
        def bad_freeze(label, change, want, root_=None, ua=None):
            c2 = json.loads(cb)
            change(c2)
            cb2 = P.dump(c2)
            PL.LIVE_ENVIRONMENT.update(derive_candidate=lambda: json.loads(cb))
            f2 = write_json(os.path.join(root, f"live_{label}_freeze.json"),
                            P.make_freeze(cb2, "RUN-LIVE-WIRING-TEST", ua or json.loads(open(fz).read())["user_agent"]))
            a2 = write_json(os.path.join(root, f"live_{label}_auth.json"),
                            dict(CAMP.authorization_record(P.dump(json.loads(open(f2, "rb").read())),
                                                           "RUN-LIVE-WIRING-TEST", "TEST"), synthetic=False))
            target = root_ or tmp()
            before = SC.snapshot(target)
            rc_, res_ = call("run", "--root", target, "--prereg", f2, "--authorization-record", a2, "--session", "X",
                             "--live")
            after = SC.snapshot(target)
            if root_ is None:
                shutil.rmtree(target, ignore_errors=True)
            return rc_, [r for r in res_.get("refused", []) if any(r.startswith(w) for w in want)], before == after
        PL.LIVE_ENVIRONMENT.update(approved_root=tmp())
        got = bad_freeze("loc", lambda c: None, ["RUN_LOCATION_NOT_APPROVED"])
        ck.eq("AC8 a real freeze outside the approved run location is refused", got,
              (3, ["RUN_LOCATION_NOT_APPROVED (D8: the repository root)"], True))
        PL.LIVE_ENVIRONMENT.update(approved_root=root)
        got = bad_freeze("cfg", lambda c: c["configuration"].update(per_case_requests=36),
                         ["CONFIGURATION_NOT_APPROVED_D6", "CANDIDATE_NOT_REDERIVED"], root_=root)
        ck.eq("AC8 a real freeze with an unapproved configuration, or not re-derived from its sources, is refused",
              got, (3, ["CONFIGURATION_NOT_APPROVED_D6", "CANDIDATE_NOT_REDERIVED: configuration"], True))
        got = bad_freeze("ua", lambda c: None, ["USER_AGENT_PLACEHOLDER"], root_=root,
                         ua="investment-engine-research contact@example.com")
        ck.eq("AC8 the placeholder User-Agent is refused for a live run", got, (3, ["USER_AGENT_PLACEHOLDER"], True))
        PL.LIVE_ENVIRONMENT.clear()
        PL.LIVE_ENVIRONMENT.update(saved, approved_root=root, derive_candidate=lambda: json.loads(cb))
        live_root = tmp()
        shutil.copytree(os.path.join(root, "reuse"), os.path.join(live_root, "reuse"))     # the pinned inputs only
        PL.LIVE_ENVIRONMENT.update(approved_root=live_root)
        before = SC.snapshot(live_root)

        def stop(*a, **k):              # SR10-1: nothing can be lifted or written here, whatever the flag says
            raise RuntimeError("TEST_SENTINEL: the network block would be lifted, or the run location written")
        saved_lift, saved_open = netblock.lift, PL.ST2.open_run
        netblock.lift = PL.ST2.open_run = stop
        try:
            rc, res = call("run", "--root", live_root, "--prereg", fz, "--authorization-record", auth, "--session",
                           "S1", "--live")
        except RuntimeError as e:
            rc, res = None, {"refused": [str(e)]}
        finally:
            netblock.lift, PL.ST2.open_run = saved_lift, saved_open
        ck.eq("AC8 with the real live I/O restored while the test candidate and location are still injected, the run is "
              "refused before the live I/O (SR10-1); nothing written; the network block untouched",
              (rc, (res.get("refused") or [""])[0].split(":")[0], SC.snapshot(live_root) == before,
               [b for _, b in netblock.proof()]), (3, "TEST_HOOKS_WITH_REAL_LIVE_IO", True, [True] * 4))
        shutil.rmtree(live_root, ignore_errors=True)
    finally:
        PL.LIVE_ENVIRONMENT.clear()
        PL.LIVE_ENVIRONMENT.update(saved)
        shutil.rmtree(root, ignore_errors=True)


def ac9_operator_stop(ck, mutant=None):
    """SR-S1: an operator's Ctrl-C (SIGINT) or SIGTERM inside a request: the attempt completes and is recorded, the
    session stops cleanly before the next dispatch, and a fresh-process session resumes to the uninterrupted result.
    A second signal aborts (fail closed, unknown consumption)."""
    page3 = FX2.purl(FX2.pname(9005, 3))
    body = dict(CAMP.main_cases()[4][1])[page3][0][1]
    for sig in ("SIGINT", "SIGTERM", "SIGHUP"):                    # SIGHUP: SR7-6 (2026-11-03)
        root, fz, sc = fresh(script_over={page3: [("ok_after_signal", sig, body, {}, 0.05)]})
        try:
            rc, res = run(root, fz, sc, "S1", mutant=mutant)
            obs = [o for o in recs_of(root, "transport_observation") if o.get("dispatched")]
            ends = recs_of(root, "attempt_end", url=page3)
            stops = recs_of(root, "operator_stop")
            rc2, res2 = run(root, fz, sc, "S2")
            pipe("render", "--root", root, "--prereg", fz)
            man, rep = manifest(root)
            ck.eq(f"AC9 {sig} inside a request: the attempt ends, the session stops cleanly before the next dispatch, "
                  f"a fresh session resumes to the uninterrupted result",
                  (rc, (res or {}).get("status"), (res or {}).get("operator_stop"), [e["outcome"] for e in ends],
                   obs[-1]["url"] if obs else None, [s_["signal"] for s_ in stops], rc2, (res2 or {}).get("status"),
                   final_selections(rep) == IC.FINALS if man else None,
                   (man or {}).get("accounting", {}).get("permits_requests")),
                  (0, "STOPPED_CLEANLY", sig, ["ok"], page3, [sig], 0, "COMPLETED", True, True))
        finally:
            shutil.rmtree(root, ignore_errors=True)
    root, fz, sc = fresh(script_over={page3: [("ok_after_signal", "SIGINT,SIGINT", body, {}, 0.05)]})
    try:
        rc, res = run(root, fz, sc, "S1", mutant=mutant)
        a = IC.ledger(root)[0]
        import harness_r3 as H3
        acct = H3.accounting(a, "X")
        ck.eq("AC9 a second signal aborts inside the attempt: fail closed, unknown consumption kept",
              (rc != 0, len(acct["unknown_bytes"]), acct["unknown_elapsed"]), (True, 1, ["session S1: no session_stop"]))
    finally:
        shutil.rmtree(root, ignore_errors=True)


# ------------------------------------------------------------------------------------------------------------
AC10_MODULES = r"""
import importlib, json, os, py_compile, sys
SLICE, OUTSIDE, MUTANT = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, SLICE)
import netblock, pipeline, pins as PN
if MUTANT == "py_only_pins":                        # the 1733e07 rule: .py files only, resolved paths only
    def loaded_repo_modules(repo=None):
        root = os.path.realpath(repo or PN.REPO)
        out = {}
        for m in list(sys.modules.values()):
            f = getattr(m, "__file__", None)
            if not f or not f.endswith(".py"):
                continue
            real = os.path.realpath(f)
            if real.startswith(root + os.sep) and os.path.isfile(real):
                out[os.path.relpath(real, root)] = PN.sha_file(real)
        return dict(sorted(out.items()))
    PN.loaded_repo_modules = loaded_repo_modules
pinned = PN.loaded_repo_modules()
src = os.path.join(SLICE, "ac10_sourceless_probe.py")
with open(src, "w") as f:
    f.write("VALUE = 1\n")
py_compile.compile(src, cfile=os.path.join(SLICE, "ac10_sourceless_probe.pyc"), doraise=True)
os.remove(src)
with open(os.path.join(OUTSIDE, "ac10_linked_probe.py"), "w") as f:
    f.write("VALUE = 2\n")
os.symlink(os.path.join(OUTSIDE, "ac10_linked_probe.py"), os.path.join(SLICE, "ac10_linked_probe.py"))
importlib.invalidate_caches()
import ac10_sourceless_probe, ac10_linked_probe
print(json.dumps({"problems": PN.check_code(pinned, PN.REPO)}))
"""


AC10_ISOLATION = r"""
import contextlib, io, json, sys
SLICE, ROOT, MUTANT = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, SLICE)
import pipeline as PL
if MUTANT == "isolation_not_required":              # SR9-1 reverted (applied here: pipeline_mutants.py is not pinned
    PL.process_isolated = lambda: True              # by the real candidate, so running it would add a refusal)
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rc = PL.main(["prepare", "--root", ROOT, "--prereg", PL.P.CANDIDATE])
print(json.dumps([rc, json.loads(buf.getvalue().strip().splitlines()[-1]).get("refusals_at_this_point")]))
"""

AC10_TLS = r"""
import contextlib, io, json, os, sys
SLICE, ROOT, MUTANT = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, SLICE)
import netblock, synthetic_chain as C, prereg as P, pipeline as PL
def stop(*a, **k):                                  # SR10-1: nothing can be lifted or written, whatever the flag says
    raise RuntimeError("TEST_SENTINEL: the network block would be lifted, or the run location written")
netblock.lift = PL.ST2.open_run = stop
if MUTANT == "tls_trust_not_checked":               # SR9-2 reverted
    PL.tls_trust_problems = lambda: []
if MUTANT == "test_hooks_with_real_live_io":        # SR10-1 reverted
    PL.test_hooks_with_real_live_io = lambda: False
C.build(ROOT)
with open(os.path.join(ROOT, "synthetic_candidate.json"), "rb") as f:
    scand = json.loads(f.read())
cb = P.dump(dict(scand, artifact="candidate_preregistration", synthetic=False,
                 status="TEST CANDIDATE FOR THE LIVE-WIRING CHECK. NOT A REAL CANDIDATE.",
                 configuration=PL.APPROVED_CONFIGURATION, T=PL.H3.T.isoformat()))
fzb = P.dump(P.make_freeze(cb, "RUN-LIVE-WIRING-TEST", "Synthetic Live Wiring Check synthetic-contact@invalid.test"))
fz, auth = os.path.join(ROOT, "live_test_freeze.json"), os.path.join(ROOT, "live_test_authorization.json")
with open(fz, "wb") as f:
    f.write(fzb)
with open(auth, "wb") as f:
    f.write(P.dump(dict(C.authorization_record(fzb, "RUN-LIVE-WIRING-TEST", "TEST-LIVE-WIRING-NOT-AN-OWNER-DECISION"),
                        synthetic=False)))
PL.LIVE_ENVIRONMENT.update(derive_candidate=lambda: json.loads(cb), approved_root=ROOT)   # io: the real live_io
def files():
    return sorted(os.path.join(d, n) for d, _, ns in os.walk(ROOT) for n in ns)
before = files()
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rc = PL.main(["run", "--root", ROOT, "--prereg", fz, "--authorization-record", auth, "--session", "S1", "--live"])
res = json.loads(buf.getvalue().strip().splitlines()[-1])
print(json.dumps({"rc": rc, "refused": res.get("refused"), "unchanged": files() == before}))
"""


def ac10_selfreview7(ck, mutant=None):
    """Self-review round 7 (reproduce_selfreview7.py): SR7-1 live --t0, SR7-2 run ID as a path, SR7-3 duplicate
    keys, SR7-4 loaded modules of any file type or through a symbolic link, SR7-5 standard-library names in the
    repository's import directories, SR7-7 identifiers written into the report. (SR7-6, SIGHUP, is in AC9.)"""
    import pipeline as PL
    import transport_fakes as TF
    # SR7-1 (a) refused as a test-only option in live mode, before any check
    root, fz, sc = fresh()
    try:
        snap = SC.snapshot(root)
        rc, res = pipe("run", "--root", root, "--prereg", fz, "--session", "S1", "--live", "--t0", 100, mutant=mutant)
        ck.eq("AC10a --t0 in live mode is refused as a test-only option, nothing written",
              (rc, (res or {}).get("refused"), SC.snapshot(root) == snap),
              (2, ["TEST_OPTION_ONLY_IN_SYNTHETIC_MODE --t0"], True))
    finally:
        shutil.rmtree(root, ignore_errors=True)
    # SR7-1 (b) on the live path with doubles, an immediate restart keeps the approved backoff in actual time
    if mutant is None:
        sub = SYN01_SUB
        root, sfz, ssc = fresh(script_over={sub: [("status", 503, b"", {}, 0.05), ("ok", SYN01_BODY, {}, 0.05)]})
        saved = dict(PL.LIVE_ENVIRONMENT)
        try:
            with open(os.path.join(root, "synthetic_candidate.json"), "rb") as f:
                scand = json.loads(f.read())
            cb = P.dump(dict(scand, artifact="candidate_preregistration", synthetic=False,
                             status="TEST CANDIDATE FOR THE LIVE-WIRING CHECK. NOT A REAL CANDIDATE.",
                             configuration=PL.APPROVED_CONFIGURATION, T=PL.H3.T.isoformat()))
            lfz = write_json(os.path.join(root, "live_test_freeze.json"), P.make_freeze(
                cb, "RUN-LIVE-WIRING-TEST", "Synthetic Live Wiring Check synthetic-contact@invalid.test"))
            with open(lfz, "rb") as f:
                fzb = f.read()
            lauth = write_json(os.path.join(root, "live_test_authorization.json"), dict(CAMP.authorization_record(
                fzb, "RUN-LIVE-WIRING-TEST", "TEST-LIVE-WIRING-NOT-AN-OWNER-DECISION"), synthetic=False))
            script, _ = PL.decode_script(ssc)
            clock = TF.FakeClock(0.0)                  # actual time, continuing across an immediate restart
            opener, handler = TF.scripted_opener(script, clock)
            arrivals, orig = [], handler.https_open

            def https_open(req):
                arrivals.append((req.full_url, clock()))
                return orig(req)
            handler.https_open = https_open
            PL.LIVE_ENVIRONMENT.update(io=lambda a: (opener, clock, TF.FakeSleeper(clock), "FakeClock [AC10]"),
                                       derive_candidate=lambda: json.loads(cb), approved_root=root)

            def call(*argv):
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    rc_ = PL.main([str(a) for a in argv])
                return rc_, json.loads(buf.getvalue().strip().splitlines()[-1])
            base = ["run", "--root", root, "--prereg", lfz, "--authorization-record", lauth, "--live", "--stop-after", 1]
            r1, r2 = call(*base, "--session", "S1"), call(*base, "--session", "S2")
            end1 = recs_of(root, "attempt_end", url=sub, session="S1")
            s2 = recs_of(root, "attempt_start", url=sub, session="S2")
            got = [t for u, t in arrivals if u == sub]
            ck.eq("AC10a an immediate live restart: the retry waits the approved 2 s backoff in actual time, and the "
                  "ledger records the same interval",
                  (r1[1].get("status"), r2[1].get("status"), len(got),
                   round(got[1] - end1[0]["t"], 6) if len(got) > 1 and end1 else None,
                   round(s2[0]["t"] - end1[0]["t"], 6) if s2 and end1 else None),
                  ("STOPPED_CLEANLY", "STOPPED_CLEANLY", 2, 2.0, 2.0))
        finally:
            PL.LIVE_ENVIRONMENT.clear()
            PL.LIVE_ENVIRONMENT.update(saved)
            shutil.rmtree(root, ignore_errors=True)
    # SR7-2 a run ID that is not a plain name
    base = tmp()
    try:
        root = os.path.join(base, "root")
        os.makedirs(root)
        fz, sc = CAMP.build(root)
        with open(fz, "rb") as f:
            frz = json.loads(f.read())
        frz["run_id"] = "../../../../SR7-ESCAPED-RUN"
        write_json(fz, frz)
        with open(fz, "rb") as f:
            write_json(CAMP.auth_path(fz), CAMP.authorization_record(f.read(), frz["run_id"]))
        snap = SC.snapshot(base)
        rc, res = run(root, fz, sc, "S1", "--stop-after", 5, mutant=mutant)
        ck.eq("AC10b a freeze whose run ID is not a plain name is refused; nothing written in or beside the run root",
              (rc, (res or {}).get("refused"), SC.snapshot(base) == snap, sorted(os.listdir(base))),
              (3, ["RUN_ID_NOT_A_PLAIN_NAME"], True, ["root"]))
    finally:
        shutil.rmtree(base, ignore_errors=True)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = P.main(["prereg.py", "freeze", "--run-id", "../escape", "--user-agent-file", os.devnull,
                     "--out", os.path.join(HERE, "tmp_acceptance_never_written.json")])
    ck.eq("AC10b prereg.py freeze refuses a run ID that is not a plain name before anything else",
          (rc, json.loads(buf.getvalue().strip().splitlines()[-1]).get("refused"),
           os.path.exists(os.path.join(HERE, "tmp_acceptance_never_written.json"))),
          (3, ["RUN_ID_NOT_A_PLAIN_NAME"], False))
    # SR7-3 duplicate keys (each case in its own root, so that each is judged on its own)
    def dup_top(fzb, ab):
        return fzb.replace(b"{\n", b'{\n "run_id": "RUN-AS-READ-FIRST",\n', 1), None

    def dup_nested(fzb, ab):
        return fzb.replace(b' "candidate": {\n', b' "candidate": {\n  "synthetic": true,\n', 1), None

    def dup_auth(fzb, ab):
        return None, ab.replace(b"{\n", b'{\n "execution_freeze_sha256": "' + b"0" * 64 + b'",\n', 1)
    for label, change, want in (
            ("a freeze with a duplicated top-level key", dup_top,
             ["PREREGISTRATION_UNREADABLE DUPLICATE_KEY ['run_id']"]),
            ("a freeze with a duplicated key inside its embedded candidate", dup_nested,
             ["PREREGISTRATION_UNREADABLE DUPLICATE_KEY ['synthetic']"]),
            ("an authorization record with a duplicated key", dup_auth,
             ["AUTHORIZATION_RECORD_UNREADABLE DUPLICATE_KEY ['execution_freeze_sha256']"])):
        root, fz, sc = fresh()
        try:
            auth = CAMP.auth_path(fz)
            with open(fz, "rb") as f:
                fzb = f.read()
            with open(auth, "rb") as f:
                ab = f.read()
            new_fz, new_ab = change(fzb, ab)
            if new_fz is not None:                     # the authorization record names the changed freeze
                with open(fz, "wb") as f:
                    f.write(new_fz)
                new_ab = P.dump(CAMP.authorization_record(new_fz, json.loads(fzb)["run_id"]))
            with open(auth, "wb") as f:
                f.write(new_ab)
            snap = SC.snapshot(root)
            rc, res = run(root, fz, sc, "S1", "--stop-after", 5, mutant=mutant)
            ck.eq(f"AC10c {label} is refused; nothing written",
                  (rc, (res or {}).get("refused"), SC.snapshot(root) == snap), (3, want, True))
        finally:
            shutil.rmtree(root, ignore_errors=True)
    # SR7-4 loaded modules of any file type, and through a symbolic link, in a copied tree
    d, _ = copied_tree(None)
    try:
        here = os.path.join(d, "repo", "diagnostics", "comparison_metadata_snapshot")
        outside = os.path.join(d, "outside")
        os.makedirs(outside)
        p = subprocess.run([sys.executable, "-I", "-c", AC10_MODULES, here, outside, mutant or "-"],
                           capture_output=True, text=True, timeout=600)
        res = json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else {"stderr": p.stderr[-300:]}
        rel = "diagnostics/comparison_metadata_snapshot/"
        ck.eq("AC10d a sourceless module and a module reached through a symbolic link, loaded from the repository, "
              "are reported unpinned",
              res.get("problems"), [f"UNPINNED_MODULE_LOADED {rel}ac10_linked_probe.py",
                                    f"UNPINNED_MODULE_LOADED {rel}ac10_sourceless_probe.pyc"])
    finally:
        shutil.rmtree(d, ignore_errors=True)
    # SR7-5 standard-library names in the repository's import directories, in a copied tree
    root, fz, sc = fresh()
    d, copy_pipe = copied_tree(None)
    try:
        here = os.path.dirname(copy_pipe)
        with open(os.path.join(here, "stringprep.py"), "w") as f:
            f.write("raise ImportError('a repository file named like a standard-library module')\n")
        with open(os.path.join(here, "unicodedata.pyc"), "wb") as f:
            f.write(b"")
        import importlib.machinery
        ext = "syslog" + importlib.machinery.EXTENSION_SUFFIXES[0]      # an extension-module name (never imported)
        open(os.path.join(here, ext), "wb").close()
        os.makedirs(os.path.join(here, "zipapp"))                         # a package carrying a standard-library name
        open(os.path.join(here, "zipapp", "__init__.py"), "w").close()
        os.makedirs(os.path.join(here, "test"))                           # not flagged: no __init__, so it cannot
        open(os.path.join(here, "json.txt"), "w").close()                 # shadow; not flagged: not a module file
        entry = os.path.join(here, "pipeline_mutants.py") if mutant else copy_pipe
        snap = SC.snapshot(root)
        out_ = []
        for cmd in (["run", "--root", root, "--prereg", fz, "--authorization-record", CAMP.auth_path(fz),
                     "--session", "S1", "--synthetic", sc, "--stop-after", 5], ["render", "--root", root, "--prereg", fz]):
            p = subprocess.run([sys.executable, "-I", entry] + ([mutant] if mutant else []) + [str(x) for x in cmd],
                               capture_output=True, text=True, timeout=600)
            res = json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else {}
            out_.append((p.returncode, res.get("refused")))
        rel = "diagnostics/comparison_metadata_snapshot/"
        want = [f"STDLIB_NAME_SHADOWED {rel}{n}" for n in ("stringprep.py", ext, "unicodedata.pyc", "zipapp")]
        ck.eq("AC10e files and packages named like standard-library modules in the repository's import directories "
              "(source, sourceless, extension, package; not a plain directory or a non-module file): run and render "
              "refused at the point of use, nothing written",
              (out_, SC.snapshot(root) == snap), ([(3, want), (3, want)], True))
    finally:
        shutil.rmtree(d, ignore_errors=True)
        shutil.rmtree(root, ignore_errors=True)
    # SR7-7 identifiers that would be written into the report with a line break (each case in its own root)
    got = []
    for case in ("session", "authorization"):
        root, fz, sc = fresh()
        try:
            session, extra = "S1", []
            if case == "session":
                session = "S1\n\n## A heading added by the session ID"
            else:
                with open(fz, "rb") as f:
                    fzb = f.read()
                extra = ["--authorization-record", write_json(os.path.join(root, "x_auth_line_break.json"),
                                                              CAMP.authorization_record(
                    fzb, json.loads(fzb)["run_id"], "AUTH-1\n\n## A heading added by the authorization ID"))]
            snap = SC.snapshot(root)
            rc, res = run(root, fz, sc, session, *extra, "--stop-after", 3, mutant=mutant)
            got += [rc, (res or {}).get("refused"), SC.snapshot(root) == snap]
        finally:
            shutil.rmtree(root, ignore_errors=True)
    ck.eq("AC10f a session ID with a line break (usage error) and an authorization ID with a line break are refused; "
          "nothing written", got, [2, ["SESSION_ID_NOT_A_PLAIN_NAME"], True, 3, ["AUTHORIZATION_ID_MALFORMED"], True])
    # SR9-1 (round 9) a real document requires python3 -I: the real candidate, through the operator entry point,
    # then through pipeline.main in a driver (which can apply the negative control), without and with -I
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "SSL_CERT"))}
    root = tmp()
    try:
        p = subprocess.run([sys.executable, IC.PIPE, "prepare", "--root", root, "--prereg", P.CANDIDATE],
                           capture_output=True, text=True, timeout=600, env=env, cwd=root)
        res = json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else {}
        got = [[p.returncode, res.get("refusals_at_this_point")]]
        for isolated in (False, True):
            p = subprocess.run([sys.executable] + (["-I"] if isolated else []) + ["-c", AC10_ISOLATION, HERE, root,
                                                                                  mutant or "-"],
                               capture_output=True, text=True, timeout=600, env=env, cwd=root)
            got.append(json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else p.stderr[-300:])
        ck.eq("AC10g the real candidate in a process started without python3 -I is refused at the point of use (entry "
              "point, then driver); with -I it passes; nothing written", (got, os.listdir(root)),
              ([[3, ["ISOLATED_MODE_REQUIRED (python3 -I)"]], [3, ["ISOLATED_MODE_REQUIRED (python3 -I)"]], [0, []]], []))
    finally:
        shutil.rmtree(root, ignore_errors=True)
    # SR9-2 (round 9) the TLS trust store, on the live path with the real live I/O (nothing can be sent)
    got = []
    for set_by_env in (True, False):
        root = tmp()
        try:
            env2 = dict(env)
            if set_by_env:
                empty_dir = os.path.join(root, "x_empty_certs")
                os.makedirs(empty_dir)
                open(os.path.join(root, "x_empty_cert.pem"), "w").close()
                env2.update(SSL_CERT_FILE=os.path.join(root, "x_empty_cert.pem"), SSL_CERT_DIR=empty_dir)
            p = subprocess.run([sys.executable, "-I", "-c", AC10_TLS, HERE, root, mutant or "-"],
                               capture_output=True, text=True, timeout=600, env=env2)
            res = json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else {"stderr": p.stderr[-300:]}
            got.append((res.get("rc"), [r.split(":")[0] for r in res.get("refused") or []], res.get("unchanged")))
        finally:
            shutil.rmtree(root, ignore_errors=True)
    ck.eq("AC10h a live run whose TLS trust store is set through the environment and empty is refused before anything "
          "is written; with the default store the trust check passes, and the run, which still injects a test "
          "candidate and location, is refused before the live I/O (SR10-1)", got,
          [(3, ["TLS_TRUST_SET_BY_ENVIRONMENT SSL_CERT_FILE", "TLS_TRUST_SET_BY_ENVIRONMENT SSL_CERT_DIR",
                "TLS_TRUST_STORE_EMPTY"], True), (3, ["TEST_HOOKS_WITH_REAL_LIVE_IO"], True)])


# ------------------------------------------------------------------------------------------------------------
def ac11_systemic_stop(ck, mutant=None):
    """Q-CB (decided 2026-11-03 under the owner's delegation): attempts on 3 different items in a row ending in a
    timeout, a connection failure or HTTP 403 stop the session cleanly; the 403 stays final; a later session resumes the
    unfinished item; the report and manifest name the stop. A run of failures broken by another outcome does not stop."""
    sub1, page3, sub4 = SYN01_SUB, FX2.purl(FX2.pname(9003, 2)), FX2.surl(9004)
    body4 = dict(CAMP.main_cases()[3][1])[sub4][0][1]
    root, fz, sc = fresh(script_over={sub1: [("connect_refused",)], page3: [("status", 403, b"", {}, 0.05)],
                                      sub4: [("connect_refused",), ("ok", body4, {}, 0.05)]})
    try:
        rc, res = run(root, fz, sc, "S1", mutant=mutant)
        stops = recs_of(root, "systemic_stop")
        rc2, res2 = run(root, fz, sc, "S2", mutant=mutant)
        pipe("render", "--root", root, "--prereg", fz, mutant=mutant)
        man, rep = manifest(root)
        s2 = (res2 or {}).get("requests_by_url") or {}
        ck.eq("AC11 three different items failing in a row (refused, 403, refused) stop the session cleanly after the "
              "last outcome is recorded; the 403 stays final; S2 resumes the unfinished item only",
              ((res or {}).get("status"), (res or {}).get("systemic_stop"), [x.get("items") for x in stops],
               (res or {}).get("dispatched"), (res2 or {}).get("status"), [s2.get(u, 0) for u in (sub1, page3, sub4)],
               len(recs_of(root, "attempt_start", url=page3)), len(recs_of(root, "attempt_start", url=sub1))),
              ("STOPPED_CLEANLY", [sub1, page3, sub4], [[sub1, page3, sub4]], 5, "COMPLETED", [0, 0, 1], 1, 3))
        line = f"- Session S1 stopped early: SYSTEMIC_FAILURE_STOP (Q-CB); attempts on these items failed in a row: " \
               f"{[sub1, page3, sub4]}"
        ck.eq("AC11 the report and the manifest name the systemic stop",
              (line in rep, [(x["session"], (x.get("early_stop") or {}).get("by")) for x in (man or {}).get("sessions", [])]),
              (True, [("S1", "SYSTEMIC_FAILURE_STOP (Q-CB)"), ("S2", None)]))
    finally:
        shutil.rmtree(root, ignore_errors=True)
    root, fz, sc = fresh(script_over={sub1: [("connect_refused",)], sub4: [("connect_refused",)]})
    try:
        rc, res = run(root, fz, sc, "S1", mutant=mutant)
        ck.eq("AC11 failures broken by another outcome (the item between them succeeds) do not stop the session",
              ((res or {}).get("status"), (res or {}).get("systemic_stop"), recs_of(root, "systemic_stop")),
              ("COMPLETED", None, []))
    finally:
        shutil.rmtree(root, ignore_errors=True)



def ac12_cached_bytecode(ck, mutant=None):
    """Self-review round 11 (reproduce_selfreview11.py, SR11-1): bytecode cached from other source of the same size and
    modification time, in a copied tree. The interpreter would run it (it checks only those two numbers); the point of
    use refuses it before anything is written. Here clocked.py's Q-CB item count, 3, is cached as 9."""
    import importlib.util
    import py_compile
    root, fz, sc = fresh()
    d, copy_pipe = copied_tree(None)
    try:
        here = os.path.dirname(copy_pipe)
        cp = os.path.join(here, "clocked.py")
        with open(cp, "rb") as f:
            src = f.read()
        st = os.stat(cp)
        with open(cp, "wb") as f:
            f.write(src.replace(b"\nSYSTEMIC_ITEMS = 3 ", b"\nSYSTEMIC_ITEMS = 9 ", 1))
        os.utime(cp, ns=(st.st_atime_ns, st.st_mtime_ns))
        py_compile.compile(cp, cfile=importlib.util.cache_from_source(cp), doraise=True,
                           invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
        with open(cp, "wb") as f:
            f.write(src)
        os.utime(cp, ns=(st.st_atime_ns, st.st_mtime_ns))
        entry = os.path.join(here, "pipeline_mutants.py") if mutant else copy_pipe
        snap = SC.snapshot(root)
        got = []
        for cmd in (["run", "--root", root, "--prereg", fz, "--authorization-record", CAMP.auth_path(fz),
                     "--session", "S1", "--synthetic", sc, "--stop-after", 5], ["render", "--root", root, "--prereg", fz]):
            p = subprocess.run([sys.executable, "-I", entry] + ([mutant] if mutant else []) + [str(x) for x in cmd],
                               capture_output=True, text=True, timeout=600)
            res = json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else {}
            got.append((p.returncode, res.get("refused")))
        want = ["CACHED_BYTECODE_MISMATCH diagnostics/comparison_metadata_snapshot/clocked.py"]
        ck.eq("AC12 bytecode cached from other source of the same size and modification time: run and render refused "
              "at the point of use, nothing written",
              (got, SC.snapshot(root) == snap, src.count(b"\nSYSTEMIC_ITEMS = 3 ")), ([(3, want), (3, want)], True, 1))
    finally:
        shutil.rmtree(d, ignore_errors=True)
        shutil.rmtree(root, ignore_errors=True)


# ------------------------------------------------------------------------------------------------------------
CONTROLS = [  # (label, mutant, scenario, intended check prefixes)
    ("NA1 pins, runtime and re-derivation not checked at the point of use", "no_point_of_use_pins", "ac5",
     ["AC5 a pinned runtime", "AC5 a code pin", "AC5 a loaded module", "AC5 prepare passed earlier"]),
    ("NA2 a session may append after publication", "no_publication_refusal", "ac6",
     ["AC6 rendering closes the run", "AC6 interrupted publication"]),
    ("NA3 dec43ae timing (simulated schedule, at most 30 s per attempt)", "dec43ae_timing", "ac2",
     ["AC2a", "AC2b", "AC2c"]),
    ("NA4 authorization record not required to name this freeze and run", "no_authorization_check", "ac5",
     ["AC5 no authorization record", "AC5 an authorization record naming another"]),
    ("NA5 render without binding the preregistration to the run", "render_any_preregistration", "ac5",
     ["AC5 render with a preregistration that is not the run's"]),
    ("NA6 no operator-stop handlers (SR-S1 reverted)", "no_stop_handlers", "ac9",
     ["AC9 SIGINT", "AC9 SIGTERM", "AC9 SIGHUP"]),
    ("NA7 --t0 accepted in live mode (SR7-1 reverted)", "t0_in_live", "ac10", ["AC10a --t0"]),
    ("NA8 any run ID accepted, including a path (SR7-2 reverted)", "any_run_id", "ac10",
     ["AC10b a freeze whose run ID"]),
    ("NA9 duplicate keys accepted, last value wins (SR7-3 reverted)", "duplicate_keys_last_wins", "ac10", ["AC10c"]),
    ("NA10 only .py modules on resolved paths counted (SR7-4 reverted)", "py_only_pins", "ac10", ["AC10d"]),
    ("NA11 standard-library names not checked (SR7-5 reverted)", "no_shadow_check", "ac10", ["AC10e"]),
    ("NA12 SIGHUP not handled (SR7-6 reverted)", "no_sighup_handler", "ac9", ["AC9 SIGHUP"]),
    ("NA13 session and authorization IDs of any text (SR7-7 reverted)", "any_identifier_text", "ac10", ["AC10f"]),
    ("NA14 a real document runs without python3 -I (SR9-1 reverted)", "isolation_not_required", "ac10", ["AC10g"]),
    ("NA15 the TLS trust store not checked before a live run (SR9-2 reverted)", "tls_trust_not_checked", "ac10",
     ["AC10h"]),
    ("NA16 test hooks combined with the real live I/O (SR10-1 reverted)", "test_hooks_with_real_live_io", "ac10",
     ["AC10h"]),
    ("NA17 no stop after systemic failures (Q-CB reverted)", "no_systemic_stop", "ac11",
     ["AC11 three different", "AC11 the report"]),
    ("NA18 cached bytecode not compared with its source (SR11-1 reverted)", "no_bytecode_check", "ac12", ["AC12"]),
]


def main():
    real = [os.path.join(REPO, OUT, n) for n in ("preregistration.json", "manifest.json", "ledger.jsonl", "facts.jsonl",
                                                 "report.md", "artifacts.complete.json")] + \
        [os.path.join(REPO, "data", "comparison_metadata_snapshot")]
    real_before = [p for p in real if os.path.exists(p)]
    ck = Checker()
    ac1_full_scale_bytes(ck)
    ac2_timing(ck)
    ac3_resumes(ck)
    ac4_death_in_request(ck)
    ac5_refusals(ck)
    ac6_publication(ck)
    ac7_reports(ck)
    ac8_live_with_doubles(ck)
    ac9_operator_stop(ck)
    ac10_selfreview7(ck)
    ac11_systemic_stop(ck)
    ac12_cached_bytecode(ck)
    lines, ok = [], True
    for label, mutant, scen, intended in CONTROLS:
        c2, exc = Checker(), None
        try:
            {"ac2": ac2_timing, "ac5": ac5_refusals, "ac6": ac6_publication, "ac9": ac9_operator_stop,
             "ac10": ac10_selfreview7, "ac11": ac11_systemic_stop, "ac12": ac12_cached_bytecode}[scen](c2, mutant=mutant)
        except Exception as e:
            exc = f"{type(e).__name__}: {e}"
        hits = [f for f in c2.failures if any(f.startswith(p) for p in intended)]
        good = exc is None and bool(hits)
        ok = ok and good
        lines.append(f"  {label}: {'caught on its intended check' if good else 'NOT CAUGHT AS INTENDED'} "
                     f"({len(hits)} intended, {len(c2.failures) - len(hits)} other; "
                     f"{'exception ' + exc[:90] if exc else 'no exception'})")
    for d in os.listdir(HERE):
        if d.startswith("tmp_acceptance_"):
            shutil.rmtree(os.path.join(HERE, d), ignore_errors=True)
    ck.eq("nothing created at the real run locations", [p for p in real if os.path.exists(p)], real_before)
    out = ["Integrated acceptance checks (synthetic; fresh pipeline.py processes, AC8 and the AC10a restart in-process",
           "with test doubles; network blocked). No real issuer, CIK or fact. Not collection; not an execution freeze;",
           "authorizes nothing.",
           "", f"Expectations checked: {ck.n}; not holding: {len(ck.failures)}"]
    out += [f"  NOT HOLDING {x}" for x in ck.failures]
    out += ["Negative controls (each must fail on its intended check, without an unrelated exception):"] + lines
    good = ok and not ck.failures
    out += ["", "Limits: mocked I/O and a fake clock; one local filesystem; process deaths only (no power loss, no",
            "concurrent writer); the live path is exercised with test doubles, never with a real opener, clock, server,",
            "TLS or DNS; synthetic data only. Passing these checks establishes neither real-data coverage nor",
            "methodological adequacy nor permission to collect.", "",
            "All expectations hold and every negative control is caught as intended." if good else "CHECKS DO NOT HOLD."]
    sys.stdout.write("\n".join(out) + "\n")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
