"""Fresh-process driver for the storage/recovery checks, REVISION 2 (synthetic only; network blocked).

A copy of storage_driver.py (kept byte-for-byte) using storage_r2: the intended session ID is passed to open_run, and
the bound authorization is passed explicitly into harness_r3.Run (SR2-2). Adds an append-guard probe and four
negative-control mutants for the session repair.

One invocation = one session of one test run in a temporary root, through harness_r3.Run with the durable adapters.
Optional: an injected crash point (storage.FAULT), an incompatible binding, an overwrite probe, or one negative-control
mutant. Prints one JSON summary on stdout. Exit codes: 0 session ran, 3 resumption refused, 77 injected crash.
"""
import argparse
import hashlib
import json
import os
import socket
import sys
import urllib.request


def _blocked(*a, **k):
    raise RuntimeError("network access is blocked in this offline driver")


socket.socket = socket.create_connection = socket.getaddrinfo = _blocked
urllib.request.urlopen = _blocked

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import slice_fixtures_r2 as FX2  # noqa: E402  (before the harness puts the pilot directory on sys.path)
import harness_r3 as H3  # noqa: E402
import storage_r2 as ST  # noqa: E402

for _m in (FX2, H3, ST):
    assert os.path.dirname(os.path.abspath(_m.__file__)) == HERE, _m.__file__


def sha_file(name):
    with open(os.path.join(HERE, name), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def scenario(sid):
    return next(s for s in FX2.scenarios() if s["id"].split()[0] == sid)


def substantive(run, name):
    res, m = run.results[name], run.meta[name]
    return {"final": res["final"], "W": res["W"], "pass1": res["pass1"]["outcome"], "recent": m["recent_state"],
            "pages": m["page_state"], "plan": [m["step1"], m["step1_cap"], m["step2"], m["step2_cap"]],
            "notion_a": res["notion_a"], "U_s": res["U_s"], "determination": res["U_s_determination"],
            "concepts": res["concept_states"], "routes": m["page_route"]}


# --- negative-control mutants (unsafe recovery or overwriting); never used by the safe path -----------------
def _open_attempts(ledger):
    ends = {(e["session"], e["url"], e["attempt"]) for e in ledger if e["type"] == "attempt_end"}
    return [e for e in ledger if e["type"] == "attempt_start" and (e["session"], e["url"], e["attempt"]) not in ends]


def m_zero_bytes(ledger, store, report):
    for e in _open_attempts(ledger):
        ledger.append(dict(type="attempt_end", session=e["session"], t=e["t"], case=e["case"], url=e["url"],
                           attempt=e["attempt"], outcome="recovered", bytes=0, sha256=None, raw=None))


def m_invent_stop(ledger, store, report):
    starts = [e["session"] for e in ledger if e["type"] == "session_start"]
    stops = {e["session"] for e in ledger if e["type"] == "session_stop"}
    for s in starts:
        if s not in stops:
            last = max(e["t"] for e in ledger if e.get("session") == s and e.get("t") is not None)
            ledger.append(dict(type="session_stop", session=s, t=last))


def m_promote_partial(ledger, store, report):
    for o in report["orphans"]:
        if o["kind"] == "PARTIAL_BODY":
            seq = int(o["name"][1:7])
            start = ledger[seq - 1]
            with open(os.path.join(store.partial, o["name"]), "rb") as f:
                body = f.read()
            name = f"{ST.sha256_bytes(body)[:16]}_{start['url'].rsplit('/', 1)[-1]}"
            os.link(os.path.join(store.partial, o["name"]), os.path.join(store.dir, name))
            store.files[name] = body
            ledger.append(dict(type="attempt_end", session=start["session"], t=start["t"], case=start["case"],
                               url=start["url"], attempt=start["attempt"], outcome="ok", bytes=len(body),
                               sha256=ST.sha256_bytes(body), raw=name))


PASS_AUTHORIZATION = True          # SR2-2; a negative control switches it off


def apply_mutant(name):
    global PASS_AUTHORIZATION
    orig_read = ST.read_ledger
    orig_sdef = ST.session_defects
    if name == "accept_duplicate_session":
        ST.check_session_id = lambda records, session_id: []
        ST.guard_session_unique = lambda ledger, rec: None
        return
    if name == "ignore_recorded_duplicates":
        ST.session_defects = lambda r, b: [d for d in orig_sdef(r, b) if not d.startswith("DUPLICATE_SESSION")]
        return
    if name == "drop_session_authorization":
        PASS_AUTHORIZATION = False
        ST.guard_session_authorization = lambda ledger, rec: None
        return
    if name == "ignore_recorded_authorization":
        ST.session_defects = lambda r, b: [d for d in orig_sdef(r, b) if not d.startswith("SESSION_AUTHORIZATION")]
        return
    if name == "zero_bytes":
        ST.recovery_hook = m_zero_bytes
    elif name == "invent_stop":
        ST.recovery_hook = m_invent_stop
    elif name == "promote_partial":
        ST.recovery_hook = m_promote_partial
    elif name == "repair_ledger":
        def repaired(path):
            with open(path, "rb") as f:
                data = f.read()
            keep = data[: data.rfind(b"\n") + 1]               # drop an unterminated tail, rewriting the file
            if keep != data:
                with open(path, "wb") as f:
                    f.write(keep)
            return orig_read(path)
        ST.read_ledger = repaired
    elif name == "skip_verify":
        def accept_all(records, raw_dir):
            files = {}
            for e in records:
                p = os.path.join(raw_dir, e.get("raw") or "")
                if e.get("type") == "attempt_end" and e.get("raw") and os.path.isfile(p):
                    with open(p, "rb") as f:
                        files[e["raw"]] = f.read()
            return [], files
        ST.verify_bodies = accept_all
    elif name == "skip_binding":
        ST.check_binding = lambda first, binding: []
    elif name == "overwrite":
        def replace(part, final):
            import shutil
            shutil.copyfile(part, final)                       # overwrites an existing final name
            return True
        ST.promote = replace
    elif name:
        raise SystemExit(f"unknown mutant {name}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--run-id", default="RUN-SYNTHETIC-1")
    ap.add_argument("--scenario", default="S14")
    ap.add_argument("--session", default="S1")
    ap.add_argument("--t0", type=float, default=0.0)
    ap.add_argument("--stop-after", type=int, default=None)
    ap.add_argument("--fault", default=None)
    ap.add_argument("--config", default="{}")
    ap.add_argument("--authorization", default="AUTH-SYNTHETIC")
    ap.add_argument("--pin-override", default="{}")
    ap.add_argument("--mutant", default=None)
    ap.add_argument("--probe", default=None)
    a = ap.parse_args()
    apply_mutant(a.mutant)
    sc = scenario(a.scenario)
    override = json.loads(a.config)
    binding = {
        "run_id": a.run_id, "authorization": a.authorization, "config": dict(H3.D6_CONFIG, **override),
        "T": H3.T.isoformat(), "cases": [[c["name"], c["cik"]] for c in sc["cases"]],
        "code_pins": dict({"harness_r3.py": sha_file("harness_r3.py"), "storage_r2.py": sha_file("storage_r2.py"),
                           "storage_driver_r2.py": sha_file("storage_driver_r2.py")},
                          **H3.verify_pins(), **json.loads(a.pin_override)),
        "input_pins": {"fixtures.py": sha_file("fixtures.py"), "slice_fixtures_r2.py": sha_file("slice_fixtures_r2.py"),
                       "scenario": a.scenario},
    }
    opened = ST.open_run(a.root, binding, H3.accounting, a.session)
    if not opened["ok"]:
        print(json.dumps({"status": "REFUSED", "refused": opened["refused"], "report": opened["report"]},
                         sort_keys=True))
        return 3
    if a.probe == "append-guard":
        outcomes = []
        for rec in (dict(type="session_start", session="S1", t=0.0, authorization=a.authorization),
                    dict(type="session_start", session=a.session, t=0.0, authorization="AUTH-OTHER")):
            try:
                opened["ledger"].append(rec)
                outcomes.append("ACCEPTED")
            except ST.SessionBoundaryError as exc:
                outcomes.append(f"REFUSED: {str(exc).split(' ')[0]}")
        print(json.dumps({"status": "PROBE", "outcomes": outcomes}, sort_keys=True))
        return 0
    if a.probe == "overwrite":
        url = FX2.purl(FX2.pname(14, 1))
        body = sc["specs"][url][0][1]
        name = f"{ST.sha256_bytes(body)[:16]}_{url.rsplit('/', 1)[-1]}"
        path = os.path.join(opened["store"].dir, name)
        with open(path, "wb") as f:
            f.write(b"pre-existing different bytes")
        try:
            opened["store"].put(url, body)
            outcome = "ACCEPTED"
        except RuntimeError as exc:
            outcome = f"REFUSED: {exc}"
        with open(path, "rb") as f:
            after = f.read()
        print(json.dumps({"status": "PROBE", "outcome": outcome, "file_unchanged": after == b"pre-existing different bytes"},
                         sort_keys=True))
        return 0
    ST.FAULT = a.fault
    auth = binding["authorization"] if PASS_AUTHORIZATION else "AUTH-SYNTHETIC"
    run = H3.Run(sc["cases"], H3.Transport(sc["specs"], latency=sc.get("latency", 0.05)), opened["ledger"],
                 opened["store"], session=a.session, authorization=auth, t0=a.t0, config=override,
                 stop_after_requests=a.stop_after).run()
    print(json.dumps({"status": run.status, "report": opened["report"],
                      "session_requests": len([e for e in run.ledger if e["type"] == "attempt_start"
                                               and e["session"] == a.session]),
                      "results": {c["name"]: substantive(run, c["name"]) for c in sc["cases"]
                                  if c["name"] in run.results and "final" in run.results[c["name"]]}},
                     sort_keys=True, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
