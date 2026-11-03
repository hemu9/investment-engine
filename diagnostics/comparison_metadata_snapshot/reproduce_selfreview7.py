"""Self-review reproduction, round 7 (2026-11-03, against 1733e07). Synthetic only; network blocked.

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/reproduce_selfreview7.py
The code as committed at 1733e07 runs from a temporary git worktree (removed afterwards), so this reproduction is
independent of later edits. Every probe file is created inside that worktree or the temporary directory.

  SR7-1 `run --live --t0 X` is accepted. A t0 above the recorded timeline moves the new session's timeline ahead of
        actual time, so the approved backoff and spacing carried from an earlier session (proposal section 5.5: an
        item with attempts left is retried "after the next backoff interval") are satisfied on the ledger but not in
        actual time. Shown on the live path with test doubles: one fake clock stands for actual time across an
        immediate restart; the server-side arrival of each request is recorded. A control without --t0 waits.
  SR7-2 the freeze's run ID is used as a path component unchecked: a run ID with "../" makes the raw store
        directory, and the stored bodies, land outside the run root's data directory.
  SR7-3 duplicate keys in a freeze or an authorization record are accepted, last value wins: what a reviewer reads
        first need not be what runs.
  SR7-4 the loaded-module rule skips modules that are not .py source files (sourceless bytecode, extension modules)
        and modules reached through a symbolic link whose target is outside the repository: such a module loaded
        from the repository is not reported unpinned.
  SR7-5 standard-library modules first imported after the point-of-use check are looked up in the repository's
        import directories first. The first live request encodes the host name with the idna codec, which imports
        `stringprep` and `unicodedata`; a repository file named stringprep.py is imported then, after the check
        passed.
  SR7-6 SIGHUP (the terminal closed, or a remote session dropped) is not handled: the process ends inside the request,
        the attempt has no end, and every later session is STOPPED: ACCOUNTING_UNKNOWN, exactly the outcome SR-S1
        removed for SIGINT and SIGTERM.
  SR7-7 a session ID or an authorization ID containing a line break is accepted and written into report.md as it
        is, so either can add headings or lines to the rendered report.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
COMMIT = "1733e07"

COMMON = r'''
import contextlib, io, json, os, subprocess, sys
SLICE, TMP = sys.argv[1], sys.argv[2]
sys.path.insert(0, SLICE)
import netblock, synthetic_chain as C, slice_fixtures_r2 as FX2, prereg as P, storage_r2 as ST2
def pipe(*a):
    p = subprocess.run([sys.executable, "-I", os.path.join(SLICE, "pipeline.py")] + [str(x) for x in a],
                       capture_output=True, text=True, timeout=900)
    last = p.stdout.strip().splitlines()[-1] if p.stdout.strip() else "{}"
    return p.returncode, json.loads(last)
def ledger(root):
    return ST2.read_ledger(os.path.join(root, "diagnostics", "comparison_metadata_snapshot", "ledger.jsonl"))[0]
def write(path, data):
    with open(path, "wb") as f:
        f.write(data)
    return path
'''

DRIVER_T0 = COMMON + r'''
import pipeline as PL, transport_fakes as TF
SUB = FX2.surl(9001)
BODY = dict(C.main_cases()[0][1])[SUB][0][1]
def session_pair(label, t0_jump):
    root = os.path.join(TMP, label)
    os.makedirs(root)
    sfz, ssc = C.build(root, script_over={SUB: [("status", 503, b"", {}, 0.05), ("ok", BODY, {}, 0.05)]})
    with open(os.path.join(root, "synthetic_candidate.json"), "rb") as f:
        scand = json.loads(f.read())
    cand = dict(scand, artifact="candidate_preregistration", synthetic=False,
                status="TEST CANDIDATE FOR A REPRODUCTION. NOT A REAL CANDIDATE.",
                configuration=PL.APPROVED_CONFIGURATION, T=PL.H3.T.isoformat())
    cb = P.dump(cand)
    fzb = P.dump(P.make_freeze(cb, "RUN-SR7-T0", "Synthetic Reproduction synthetic-contact@invalid.test"))
    fz = write(os.path.join(root, "live_freeze.json"), fzb)
    auth = write(os.path.join(root, "live_auth.json"), P.dump(dict(
        C.authorization_record(fzb, "RUN-SR7-T0", "TEST-SR7-NOT-AN-OWNER-DECISION"), synthetic=False)))
    script, _ = PL.decode_script(ssc)
    clock = TF.FakeClock(0.0)             # actual time, shared by both sessions: an immediate restart
    opener, handler = TF.scripted_opener(script, clock)
    arrivals, orig = [], handler.https_open
    def https_open(req):
        arrivals.append((req.full_url, clock()))
        return orig(req)
    handler.https_open = https_open
    PL.LIVE_ENVIRONMENT.update(io=lambda authorization: (opener, clock, TF.FakeSleeper(clock), "FakeClock [repro]"),
                               derive_candidate=lambda: json.loads(cb), approved_root=root)
    def call(*argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = PL.main([str(a) for a in argv])
        return rc, json.loads(buf.getvalue().strip().splitlines()[-1])
    base = ["run", "--root", root, "--prereg", fz, "--authorization-record", auth, "--live", "--stop-after", 1]
    r1 = call(*base, "--session", "S1")
    recs = ledger(root)
    last_t = max(r["t"] for r in recs if isinstance(r.get("t"), (int, float)))
    end1 = [r for r in recs if r["type"] == "attempt_end" and r["url"] == SUB][-1]
    r2 = call(*base, "--session", "S2", *(["--t0", last_t + t0_jump] if t0_jump is not None else []))
    recs = ledger(root)
    s2 = [r for r in recs if r["type"] == "attempt_start" and r["session"] == "S2" and r["url"] == SUB]
    return {"rc": [r1[0], r2[0]], "status": [r1[1].get("status"), r2[1].get("status")],
            "arrivals": [t for u, t in arrivals if u == SUB], "end1_t": end1["t"],
            "s2_attempt_t": s2[0]["t"] if s2 else None}
print(json.dumps({"jump": session_pair("t0_jump", 100.0), "control": session_pair("t0_default", None)}))
'''

DRIVER_DOCS = COMMON + r'''
out = {}
# SR7-2 a run ID that is not a plain name
base = os.path.join(TMP, "runid")
root = os.path.join(base, "root")
os.makedirs(root)
fz, sc = C.build(root)
with open(fz, "rb") as f:
    frz = json.loads(f.read())
frz["run_id"] = "../../../../SR7-ESCAPED-RUN"
fzb = P.dump(frz)
write(fz, fzb)
write(C.auth_path(fz), P.dump(C.authorization_record(fzb, frz["run_id"])))
rc, res = pipe("run", "--root", root, "--prereg", fz, "--authorization-record", C.auth_path(fz), "--session", "S1",
               "--synthetic", sc, "--stop-after", 5)
esc = os.path.join(base, "SR7-ESCAPED-RUN")
out["SR7-2"] = [rc, res.get("status"), os.path.isdir(esc),
                sorted(n for n in os.listdir(esc) if n != "partial") if os.path.isdir(esc) else None]
# SR7-3 duplicate keys
root = os.path.join(TMP, "dupkeys")
os.makedirs(root)
fz, sc = C.build(root)
with open(fz, "rb") as f:
    fzb = f.read()
real_run = json.loads(fzb)["run_id"]
dup = fzb.replace(b"{\n", b'{\n "run_id": "RUN-AS-READ-FIRST-BY-A-REVIEWER",\n', 1)
write(fz, dup)
write(C.auth_path(fz), P.dump(C.authorization_record(dup, real_run)))
rc, res = pipe("run", "--root", root, "--prereg", fz, "--authorization-record", C.auth_path(fz), "--session", "S1",
               "--synthetic", sc, "--stop-after", 5)
ab = P.dump(C.authorization_record(dup, real_run))
other = "0" * 64
ab2 = write(os.path.join(root, "auth_dup.json"),
            ab.replace(b"{\n", b'{\n "execution_freeze_sha256": "' + other.encode() + b'",\n', 1))
rcp, resp = pipe("prepare", "--root", root, "--prereg", fz, "--authorization-record", ab2)
out["SR7-3"] = {"run": [rc, res.get("status")], "first_run_id_in_file": "RUN-AS-READ-FIRST-BY-A-REVIEWER",
                "binding_run_id": ledger(root)[0]["run_id"], "prepare_auth_with_duplicate_key":
                [rcp, resp.get("refusals_at_this_point")]}
print(json.dumps(out))
'''

DRIVER_MODULES = COMMON + r'''
import importlib, py_compile, pins as PN, pipeline
pinned = PN.loaded_repo_modules()                    # every module loaded so far, pinned
src = os.path.join(SLICE, "sr7_sourceless_probe.py")
write(src, b"VALUE = 'sourceless bytecode'\n")
py_compile.compile(src, cfile=os.path.join(SLICE, "sr7_sourceless_probe.pyc"), doraise=True)
os.remove(src)
outside = os.path.join(TMP, "outside")
os.makedirs(outside)
write(os.path.join(outside, "sr7_linked_probe.py"), b"VALUE = 'through a symbolic link'\n")
os.symlink(os.path.join(outside, "sr7_linked_probe.py"), os.path.join(SLICE, "sr7_linked_probe.py"))
importlib.invalidate_caches()
import sr7_sourceless_probe, sr7_linked_probe
print(json.dumps({"loaded": [os.path.relpath(sr7_sourceless_probe.__file__, SLICE),
                             os.path.relpath(sr7_linked_probe.__file__, SLICE)],
                  "problems": PN.check_code(pinned, PN.REPO)}))
'''

DRIVER_LAZY = COMMON + r'''
import builtins, importlib, pins as PN, pipeline
write(os.path.join(SLICE, "stringprep.py"),
      b"import builtins\nbuiltins.SR7_PROBE = __file__\nraise ImportError('SR7 probe: not the standard library')\n")
importlib.invalidate_caches()
pinned = PN.loaded_repo_modules()
at_check = PN.check_code(pinned, PN.REPO)            # the point-of-use check, as a run performs it
before = "encodings.idna" in sys.modules
try:
    "data.sec.gov".encode("idna")                    # what the first live request does to resolve the host
    err = None
except Exception as e:
    err = type(e).__name__
print(json.dumps({"problems_at_check": at_check, "idna_loaded_before": before,
                  "loaded_after_check": os.path.relpath(getattr(builtins, "SR7_PROBE", "") or "-", SLICE),
                  "error": err}))
'''

DRIVER_HUP = COMMON + r'''
import harness_r3 as H3
root = os.path.join(TMP, "hup")
os.makedirs(root)
page = FX2.purl(FX2.pname(9005, 3))
body = dict(C.main_cases()[4][1])[page][0][1]
fz, sc = C.build(root, script_over={page: [("ok_after_signal", "SIGHUP", body, {}, 0.05)]})
auth = C.auth_path(fz)
p1 = subprocess.run([sys.executable, "-I", os.path.join(SLICE, "pipeline.py"), "run", "--root", root, "--prereg", fz,
                     "--authorization-record", auth, "--session", "S1", "--synthetic", sc],
                    capture_output=True, text=True, timeout=900)
r2 = pipe("run", "--root", root, "--prereg", fz, "--authorization-record", auth, "--session", "S2", "--synthetic", sc)
a = H3.accounting(ledger(root), "X")
print(json.dumps({"s1_returncode": p1.returncode, "s2": [r2[0], r2[1].get("status"), r2[1].get("session_requests")],
                  "unknown_bytes": a["unknown_bytes"], "unknown_elapsed": a["unknown_elapsed"],
                  "page_requests_s2": (r2[1].get("requests_by_url") or {}).get(page, 0)}))
'''

DRIVER_REPORT = COMMON + r'''
root = os.path.join(TMP, "report")
os.makedirs(root)
fz, sc = C.build(root)
with open(fz, "rb") as f:
    fzb = f.read()
auth = write(C.auth_path(fz), P.dump(C.authorization_record(fzb, json.loads(fzb)["run_id"],
                                                            "AUTH-1\n\n## Heading added by the authorization ID")))
r1 = pipe("run", "--root", root, "--prereg", fz, "--authorization-record", auth, "--session",
          "S1\n\n## Heading added by the session ID", "--synthetic", sc, "--stop-after", 3)
r2 = pipe("render", "--root", root, "--prereg", fz)
with open(os.path.join(root, "diagnostics", "comparison_metadata_snapshot", "report.md")) as f:
    rep = f.read().splitlines()
print(json.dumps({"run": [r1[0], r1[1].get("status")], "render": [r2[0], r2[1].get("status")],
                  "added_lines": [ln for ln in rep if ln.startswith("## Heading added")]}))
'''


def drive(code, slice_dir, tmpd):
    p = subprocess.run([sys.executable, "-I", "-c", code, slice_dir, tmpd], capture_output=True, text=True,
                       timeout=1800)
    if not p.stdout.strip():
        raise RuntimeError("DRIVER FAILED\n" + p.stderr[-3000:])
    return json.loads(p.stdout.strip().splitlines()[-1])


def main():
    tmpd = tempfile.mkdtemp(prefix="repro_sr7_")
    wt = os.path.join(tmpd, "wt")
    try:
        subprocess.run(["git", "-C", REPO, "worktree", "add", "-q", "--detach", wt, COMMIT], check=True)
        slice_dir = os.path.join(wt, "diagnostics", "comparison_metadata_snapshot")
        res = {}
        for key, code in (("t0", DRIVER_T0), ("docs", DRIVER_DOCS), ("modules", DRIVER_MODULES),
                          ("lazy", DRIVER_LAZY), ("hup", DRIVER_HUP),
                          ("report", DRIVER_REPORT)):
            work = os.path.join(tmpd, key)
            os.makedirs(work)
            res[key] = drive(code, slice_dir, work)
        j, c = res["t0"]["jump"], res["t0"]["control"]
        gap_j = round(j["arrivals"][1] - j["end1_t"], 6) if len(j["arrivals"]) > 1 else None
        gap_c = round(c["arrivals"][1] - c["end1_t"], 6) if len(c["arrivals"]) > 1 else None
        sr2, sr3, m, lz, hp = res["docs"]["SR7-2"], res["docs"]["SR7-3"], res["modules"], res["lazy"], res["hup"]
        rp = res["report"]
        items = [
            ("SR7-1 a live session with --t0 above the recorded timeline retries without the approved 2 s backoff in "
             "actual time, while its ledger shows the backoff kept",
             j["rc"] == [0, 0] and gap_j is not None and gap_j < 2.0 and j["s2_attempt_t"] - j["end1_t"] >= 2.0
             and gap_c is not None and gap_c >= 2.0,
             f"with --t0 last+100: statuses {j['status']}; retry arrived {gap_j} s (actual) after the 503 ended; "
             f"ledger gap {round(j['s2_attempt_t'] - j['end1_t'], 6)} s. Control without --t0: {gap_c} s actual"),
            ("SR7-2 a run ID containing ../ puts the raw store and its bodies outside the run root's data directory",
             sr2[0] == 0 and sr2[2] and bool(sr2[3]),
             f"run exit {sr2[0]} {sr2[1]}; directory beside the run root exists: {sr2[2]}; files there: "
             f"{len(sr2[3] or [])}"),
            ("SR7-3 duplicate keys accepted, last value wins (freeze run ID; authorization record freeze sha256)",
             sr3["run"][0] == 0 and sr3["binding_run_id"] != sr3["first_run_id_in_file"]
             and sr3["prepare_auth_with_duplicate_key"] == [0, []],
             f"run {sr3['run']}; first run_id in the file {sr3['first_run_id_in_file']}, binding records "
             f"{sr3['binding_run_id']}; prepare with a duplicated execution_freeze_sha256 (first value names another "
             f"freeze): {sr3['prepare_auth_with_duplicate_key']}"),
            ("SR7-4 a sourceless module and a symlinked module loaded from the repository are not reported unpinned",
             m["problems"] == [], f"loaded {m['loaded']}; check_code problems {m['problems']}"),
            ("SR7-5 a repository file named like a standard-library module passes the point-of-use check and is "
             "imported by the first live request's host-name encoding",
             lz["problems_at_check"] == [] and not lz["idna_loaded_before"] and lz["loaded_after_check"] ==
             "stringprep.py",
             f"check problems {lz['problems_at_check']}; encodings.idna loaded before the request: "
             f"{lz['idna_loaded_before']}; imported afterwards from the repository: {lz['loaded_after_check']} "
             f"({lz['error']})"),
            ("SR7-6 SIGHUP inside a request ends the process; the attempt has no end and the run stays stopped",
             hp["s1_returncode"] == -1 and len(hp["unknown_bytes"]) == 1 and hp["unknown_elapsed"] ==
             ["session S1: no session_stop"] and hp["s2"][2] == 0,
             f"S1 return code {hp['s1_returncode']} (killed by signal 1); S2 [exit, status, requests sent] {hp['s2']}; "
             f"unknown bytes "
             f"{hp['unknown_bytes']}; unknown elapsed {hp['unknown_elapsed']}"),
            ("SR7-7 line breaks in a session ID and an authorization ID are written into report.md as headings",
             rp["run"][0] == 0 and rp["render"][0] == 0 and len(rp["added_lines"]) == 2,
             f"run {rp['run']}; render {rp['render']}; lines in the report: {rp['added_lines']}"),
        ]
        lines = [f"Self-review reproduction, round 7, against {COMMIT} (temporary worktree). Synthetic only; "
                 "network blocked.", ""]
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
