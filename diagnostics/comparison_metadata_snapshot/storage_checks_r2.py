"""Storage revision-2 checks: session identity and authorization (synthetic only; network blocked).

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/storage_checks_r2.py
Every session runs in a fresh child process (storage_driver_r2.py). Assertions come from the durable ledger bytes
(an independent reader that re-verifies every line), whole-root file hashes, actual dispatches recorded in the
ledger, and hand-stated fixture expectations; the driver's own report is checked against them.

Sections:
  R  regression: the unmodified revision-1 storage suite (storage_checks.py) and its 7 negative controls, run
     through the revision-2 driver;
  S  session identity: interrupted-ID reuse, closed-ID reuse, valid new-session recovery and clean restarts,
     elapsed and spacing with unique IDs, recorded duplicates (valid hashes), the durable append guard;
  A  authorization: a non-default authorization end to end, a mismatched resumption, a recorded mismatch;
  X  the reproduction scenarios under revision 2;
  N  targeted negative controls.
"""
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import urllib.request


def _blocked(*a, **k):
    raise RuntimeError("network access is blocked in these offline checks")


socket.socket = socket.create_connection = socket.getaddrinfo = _blocked
urllib.request.urlopen = _blocked

HERE = os.path.dirname(os.path.abspath(__file__))
PRESERVED = {   # the revision-1 storage component, its note and its reproduction, byte-for-byte
    "storage.py": "4d862a9f8be67720fcb68f16b20c68eb60f2da69e50c315dd1135a2914f63545",
    "storage_driver.py": "46068cd054fa41219a14000396537945b21c3dfd61d8a77647845a2a5a8febfd",
    "storage_checks.py": "080d85d140ea4710374d4fc580feb86b560c70291711c18b7588924abb73dc92",
    "output_storage.txt": "e9e80e124a840f0869f44a5bf23f5cd36ec0d1534db2706643208886ced13f56",
    "STORAGE_PREPARATION_NOTE.md": "a628edb25d968d720603b787734b82d87d0d829e2f40ce6a2b519622b74efba8",
    "reproduce_storage_r1.py": "a8f03f198f6debe051cd0bda5f6f5053e9a3797887bcb80dbafa81272ec824f1",
    "output_reproduce_storage_r1.txt": "bfde321cac16f022413f156bbf8d23355b282f7a409ce48f1361f1c277cd0f1f",
}
for _n, _w in PRESERVED.items():
    with open(os.path.join(HERE, _n), "rb") as _f:
        if hashlib.sha256(_f.read()).hexdigest() != _w:
            raise SystemExit(f"preserved artifact {_n} changed")
sys.path.insert(0, HERE)
import storage_checks as C  # noqa: E402  (unmodified revision-1 suite; also verifies every earlier harness artifact)

DRIVER_R1 = C.DRIVER
DRIVER_R2 = os.path.join(HERE, "storage_driver_r2.py")
C.DRIVER = DRIVER_R2                     # every helper below, and the regression suite, now runs revision 2
Checker, child, ledger_of, snapshot, starts = C.Checker, C.child, C.independent_ledger, C.snapshot, C.starts
SUMMARY = []


def fresh():
    return C.fresh_root()


def dispatches(root):
    return [r["t"] for r in starts(ledger_of(root)[0])]


def sessions_in(root):
    recs = ledger_of(root)[0]
    return [(r["session"], r["authorization"]) for r in recs if r["type"] == "session_start"]


def append_valid_lines(root, recs):
    """Appends records with a correct sequence, chain and own hash, written by this module's own encoder: a
    recorded defect that no line hash can reveal."""
    p = os.path.join(root, C.LEDGER_REL)
    with open(p, "rb") as f:
        data = f.read()
    lines = data.split(b"\n")[:-1]
    prev, seq = hashlib.sha256(lines[-1] + b"\n").hexdigest(), len(lines)
    out = b""
    for r in recs:
        body = dict(r, _seq=seq, _prev=prev)
        core = json.dumps(body, sort_keys=True, separators=(",", ":"))
        line = (json.dumps(dict(body, _h=hashlib.sha256(core.encode()).hexdigest()), sort_keys=True,
                           separators=(",", ":")) + "\n").encode()
        out += line
        prev, seq = hashlib.sha256(line).hexdigest(), seq + 1
    with open(p, "ab") as f:
        f.write(out)


def refused(ck, cid, root, args, want_refused, want_defects=None, mutant=None):
    before, d0 = snapshot(root), dispatches(root)
    rc, out = child(root, *args, mutant=mutant)
    ck.eq(f"{cid} refused", (rc, out.get("status") if out else None, out.get("refused") if out else None),
          (3, "REFUSED", want_refused))
    if want_defects is not None:
        ck.eq(f"{cid} defects reported", out.get("report", {}).get("defects") if out else None, want_defects)
    ck.eq(f"{cid} no byte changed and no dispatch", (snapshot(root) == before, dispatches(root)), (True, d0))
    SUMMARY.append(f"  {cid:6} {' '.join(map(str, args))[:46]:46} -> {out.get('refused') if out else None} "
                   f"{(out or {}).get('report', {}).get('defects') or ''}; bytes unchanged {snapshot(root) == before}")


def run_to_completion(root, first_session, t0, stop_every, extra=()):
    n, statuses = first_session, []
    while True:
        rc, out = child(root, "--session", f"S{n}", "--t0", t0, "--stop-after", stop_every, *extra)
        statuses.append(out["status"] if out else None)
        if not out or out["status"] != "STOPPED_CLEANLY" or n > 12:
            return out, statuses, n
        t0, n = C.last_stop(ledger_of(root)[0]), n + 1


# ------------------------------------------------------------------------------------------------------------
def section_s(ck, base, mutant=None):
    m = mutant or {}
    # SID1 interrupted-ID reuse, then a genuinely new session recovering verified work with no request.
    root = fresh()
    try:
        child(root, "--fault", "ledger:before:attempt_start:3")
        refused(ck, "SID1", root, ["--t0", 1000.0], ["SESSION_ID_REUSED S1"], mutant=m.get("SID1"))
        recs1, _, b1 = ledger_of(root)
        rc, out = child(root, "--session", "S2", "--t0", 1000.0)
        recs2, problems, b2 = ledger_of(root)
        out = out or {}
        res, rep = out.get("results", {}).get("S14", {}), out.get("report", {})
        ck.eq("SID1b new session S2 recovers without dispatching",
              (rc, rep.get("permits_requests"), rep.get("unknown_elapsed"), len(starts(recs2, "S2")),
               res.get("recent"), res.get("pages", {}).get(C.P(1)), res.get("routes", {}).get(C.P(1)),
               res.get("pages", {}).get(C.P(2))),
              (0, False, ["session S1: no session_stop"], 0, "PARSED", "PARSED", "PRIOR_SESSION",
               "STOPPED: ACCOUNTING_UNKNOWN"))
        ck.eq("SID1b earlier bytes kept as an unchanged prefix; ledger intact", (b2[:len(b1)] == b1, problems), (True, []))
        refused(ck, "SID1c", root, ["--session", "S2", "--t0", 2000.0], ["SESSION_ID_REUSED S2"])
    finally:
        shutil.rmtree(root)
    # SID2 closed-ID reuse, then clean continuation under new IDs equal to the uninterrupted run.
    root = fresh()
    try:
        child(root, "--stop-after", 2)
        refused(ck, "SID2", root, ["--t0", C.last_stop(ledger_of(root)[0])], ["SESSION_ID_REUSED S1"],
                mutant=m.get("SID2"))
        out, statuses, n = run_to_completion(root, 2, C.last_stop(ledger_of(root)[0]), 10)
        recs = ledger_of(root)[0]
        res = (out or {}).get("results", {}).get("S14", {})
        keys = ("final", "plan", "notion_a", "U_s", "determination", "concepts", "pages")
        # Hand-stated: 2 requests in S1, then 10, 10 and 7 in S2-S4.
        ck.eq("SID2b clean restarts under new IDs: dispatches, URLs, sessions",
              (dispatches(root), [s["url"] for s in starts(recs)], statuses,
               [len(starts(recs, f"S{i}")) for i in range(1, n + 1)]),
              (C.S14_TIMES, C.S14_URLS, ["STOPPED_CLEANLY", "STOPPED_CLEANLY", "COMPLETED"], [2, 10, 10, 7]))
        ck.eq("SID2b substantive results and plans equal the uninterrupted run",
              ({k: res.get(k) for k in keys}, [(p["step"], p["session"]) for p in recs if p["type"] == "plan"]),
              ({k: base["results"][k] for k in keys}, [("step1", "S1"), ("step2", "S4")]))
        SUMMARY.append(f"  SID2b  S1 stop after 2, then S2-S4 stop every 10: sessions {statuses}; dispatches equal "
                       f"uninterrupted {dispatches(root) == C.S14_TIMES}")
    finally:
        shutil.rmtree(root)
    # SID3 elapsed 0.5 s and spacing with unique IDs. Hand-stated: S1 sends at 0.0 and 0.2 and stops at 0.25;
    # S2 starts at 0.25 with 0.25 s used, waits to 0.4 (0.4 s used), sends, then the next wait to 0.6 would reach
    # 0.6 s >= 0.5 s: no further request. A third invocation reusing S1 or S2 is refused.
    root = fresh()
    try:
        cfg = ["--config", json.dumps({"elapsed_seconds": 0.5})]
        child(root, "--stop-after", 2, *cfg)
        rc, out = child(root, "--session", "S2", "--t0", C.last_stop(ledger_of(root)[0]), "--stop-after", 2, *cfg)
        ck.eq("SID3 unique IDs carry elapsed and spacing",
              (dispatches(root), (out or {}).get("status"),
               (out or {}).get("results", {}).get("S14", {}).get("pages", {}).get(C.P(3))),
              ([0.0, 0.2, 0.4], "COMPLETED", "LIMIT: ELAPSED"))
        refused(ck, "SID3b", root, ["--t0", 0.6, "--stop-after", 2] + cfg, ["SESSION_ID_REUSED S1"])
        refused(ck, "SID3c", root, ["--session", "S2", "--t0", 0.6, "--stop-after", 2] + cfg, ["SESSION_ID_REUSED S2"])
        SUMMARY.append(f"  SID3   elapsed 0.5 s, S1 then S2: dispatches {dispatches(root)}")
    finally:
        shutil.rmtree(root)
    # REC1 a recorded duplicate session start with valid line hashes; GUARD the durable append boundary.
    root, _ = C.baseline(Checker(), keep=True)
    try:
        before = snapshot(root)
        rc, out = child(root, "--session", "S7", "--probe", "append-guard")
        ck.eq("GUARD session_start with a reused ID or another authorization refused at the ledger",
              ((out or {}).get("outcomes"), snapshot(root) == before),
              (["REFUSED: SESSION_ID_REUSED", "REFUSED: SESSION_AUTHORIZATION_MISMATCH"], True))
        SUMMARY.append(f"  GUARD  direct appends: {(out or {}).get('outcomes')}; bytes unchanged "
                       f"{snapshot(root) == before}")
        append_valid_lines(root, [dict(type="session_start", session="S1", t=500.0, authorization="AUTH-SYNTHETIC",
                                       carried_dispatch=5.6), dict(type="session_stop", session="S1", t=501.0)])
        ck.eq("REC1 crafted duplicate lines have valid hashes (independent reader)", ledger_of(root)[1], [])
        refused(ck, "REC1", root, ["--session", "S2", "--t0", 1000.0], ["SESSION_DEFECT"], ["DUPLICATE_SESSION S1"],
                mutant=m.get("REC1"))
    finally:
        shutil.rmtree(root)


def section_a(ck, base, mutant=None):
    m = mutant or {}
    # AUTH1 a non-default authorization, end to end through clean restarts.
    root = fresh()
    try:
        auth = ["--authorization", "AUTH-SECOND-SYNTHETIC"]
        child(root, "--stop-after", 1, *auth, mutant=m.get("AUTH1"))
        recs = ledger_of(root)[0]
        ck.eq("AUTH1 session authorization equals the binding",
              (recs[0]["authorization"], sessions_in(root)), ("AUTH-SECOND-SYNTHETIC", [("S1", "AUTH-SECOND-SYNTHETIC")]))
        out, statuses, n = run_to_completion(root, 2, C.last_stop(recs), 15, auth)
        ck.eq("AUTH1 every session carries the bound authorization; run equals the uninterrupted one",
              (sorted({a for _, a in sessions_in(root)}), dispatches(root),
               out["results"]["S14"]["final"] if out and out.get("results") else None),
              (["AUTH-SECOND-SYNTHETIC"], C.S14_TIMES, base["results"]["final"]))
        SUMMARY.append(f"  AUTH1  AUTH-SECOND-SYNTHETIC over sessions {[s for s, _ in sessions_in(root)]}: "
                       f"authorizations {sorted({a for _, a in sessions_in(root)})}")
        # AUTH2 resuming under a different authorization.
        refused(ck, "AUTH2", root, ["--session", f"S{n + 1}", "--t0", 1000.0], ["INCOMPATIBLE_RUN: authorization"])
    finally:
        shutil.rmtree(root)
    # REC2 a recorded session authorization that differs from the binding, with valid line hashes.
    root, _ = C.baseline(Checker(), keep=True)
    try:
        append_valid_lines(root, [dict(type="session_start", session="S2", t=500.0, authorization="AUTH-OTHER",
                                       carried_dispatch=5.6), dict(type="session_stop", session="S2", t=501.0)])
        refused(ck, "REC2", root, ["--session", "S3", "--t0", 1000.0], ["SESSION_DEFECT"],
                ["SESSION_AUTHORIZATION_MISMATCH S2"], mutant=m.get("REC2"))
    finally:
        shutil.rmtree(root)


def section_x(ck):
    """The reproduction scenarios, and their revision-1 ledgers, under revision 2 (hand-stated outcomes)."""
    def r1_child(root, *args):
        subprocess.run([sys.executable, "-I", DRIVER_R1, "--root", root] + [str(a) for a in args],
                       capture_output=True, timeout=120)
    root = fresh()
    try:
        r1_child(root, "--fault", "ledger:before:attempt_start:3")
        r1_child(root, "--t0", 1000.0)                        # revision 1 accepted the reused S1
        refused(ck, "X1a", root, ["--session", "S2", "--t0", 2000.0], ["SESSION_DEFECT"], ["DUPLICATE_SESSION S1"])
    finally:
        shutil.rmtree(root)
    root = fresh()
    try:
        r1_child(root, "--authorization", "AUTH-SECOND-SYNTHETIC", "--stop-after", 1)
        refused(ck, "X2", root, ["--session", "S2", "--t0", 1000.0, "--authorization", "AUTH-SECOND-SYNTHETIC"],
                ["SESSION_DEFECT"], ["SESSION_AUTHORIZATION_MISMATCH S1"])
    finally:
        shutil.rmtree(root)


CONTROLS = [   # (label, {case: mutant}, section, intended check prefixes)
    ("NCSR1 duplicate session ID accepted (open check and ledger guard off)",
     {"SID1": "accept_duplicate_session", "SID2": "accept_duplicate_session"}, section_s,
     ["SID1 refused", "SID1 no byte changed", "SID2 refused", "SID2 no byte changed"]),
    ("NCSR2 recorded duplicate session starts not detected", {"REC1": "ignore_recorded_duplicates"}, section_s,
     ["REC1 refused", "REC1 no byte changed"]),
    ("NCSR3 bound authorization not passed to the session (and guard off)", {"AUTH1": "drop_session_authorization"},
     section_a, ["AUTH1 session authorization equals the binding"]),
    ("NCSR4 recorded session-authorization mismatch not detected", {"REC2": "ignore_recorded_authorization"},
     section_a, ["REC2 refused", "REC2 no byte changed"]),
]


def negative_controls(base):
    lines, ok = [], True
    for label, mut, section, intended in CONTROLS:
        ck, exc = Checker(), None
        try:
            section(ck, base, mutant=mut)
        except Exception as e:                               # an exception is NOT accepted as detection
            exc = f"{type(e).__name__}: {e}"
        hits = [f for f in ck.failures if any(f.startswith(p) for p in intended)]
        good = exc is None and bool(hits)
        ok = ok and good
        lines.append(f"  {label}: {'caught on its intended check' if good else 'NOT CAUGHT AS INTENDED'} "
                     f"({len(hits)} intended, {len(ck.failures) - len(hits)} other; "
                     f"{'exception ' + exc if exc else 'no exception'}); first: "
                     f"{(hits or ck.failures or ['-'])[0][:110].rstrip()}")
    return lines, ok


def main():
    ck = Checker()
    C.suite(ck)                                              # R: revision-1 storage suite through revision 2
    n_r = ck.n
    r_controls, r_ok = C.negative_controls()
    ck.eq("R revision-1 storage negative controls all caught on revision 2", r_ok, True)
    base = C.uninterrupted({})
    section_s(ck, base)
    section_a(ck, base)
    section_x(ck)
    n_summary = len(SUMMARY)
    nc, nc_ok = negative_controls(base)
    del SUMMARY[n_summary:]                                  # keep only the safe runs' lines
    left = [d for d in os.listdir(HERE) if d.startswith("tmp_storage_")]
    ck.eq("no temporary root left behind", left, [])
    out = ["Storage revision 2: session identity and authorization checks (synthetic only; network blocked;",
           "fresh child processes). Not collection, not a real preregistration, no real issuer fact.",
           "Preserved byte-for-byte: " + ", ".join(f"{k} {v[:12]}" for k, v in PRESERVED.items()),
           "(storage_checks.py also verifies every earlier harness artifact.)", "",
           f"R. Revision-1 storage suite through storage_driver_r2.py: {n_r} expectations; its controls:"]
    out += ["  " + x for x in r_controls]
    out += ["", "S/A/X. Session identity, authorization and reproduction cases:"]
    out += [x for x in SUMMARY if x.lstrip().split(" ")[0] in
            ("SID1", "SID1c", "SID2", "SID2b", "SID3", "SID3b", "SID3c", "GUARD", "REC1", "AUTH1", "AUTH2", "REC2",
             "X1a", "X2")]
    out += ["", f"Expectations checked: {ck.n}; not holding: {len(ck.failures)}"]
    out += [f"  NOT HOLDING {x}" for x in ck.failures]
    out += ["Negative controls (each must fail on its intended check, without an unrelated exception):"] + nc
    ok = not ck.failures and nc_ok
    out += ["", "Limits as in output_storage.txt: process-kill fault injection on one local filesystem; not proof",
            "against OS crashes, power loss, torn or reordered writes, or concurrent writers. Session uniqueness is",
            "enforced per run ledger by a sequential writer; concurrent openers are not considered.", "",
            "All expectations hold and every negative control is caught as intended." if ok else "CHECKS DO NOT HOLD."]
    sys.stdout.write("\n".join(out) + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
