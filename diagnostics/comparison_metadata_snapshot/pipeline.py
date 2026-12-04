"""Operator entry point for the metadata/snapshot slice: prepare, run one session, render, verify (research only).

Revision 2 (2026-11-02). One path for synthetic rehearsal and for a later authorized run; only the I/O differs.

  pipeline.py prepare --root R --prereg P [--authorization-record A]      checks only; writes nothing
  pipeline.py run     --root R --prereg FREEZE --authorization-record A --session S [--stop-after N]
                      (--live | --synthetic SCRIPT.json [--t0 X] [--storage-fault F])
  pipeline.py render  --root R --prereg FREEZE [--writer-fault F]
  pipeline.py verify-prereg

Three documents are kept distinct (none is created by this module):
  candidate      prereg.py's candidate preregistration: reviewed configuration, census, reuse entries and pins.
                 It authorizes nothing and is never executable;
  execution freeze  the reviewed candidate embedded byte-for-byte with the run ID and the D7 User-Agent
                 (prereg.py freeze). It authorizes nothing either;
  authorization record  the owner's D10 decision, naming the freeze by sha256 and the run ID.

Before anything is written or dispatched, every session (first or resumed) and every render verifies at the point
of use: the freeze and its embedded candidate; the authorization record names this freeze and run; every code pin,
every module of this repository actually loaded, every input pin and the runtime; the approved configuration and T;
for a real freeze, that the candidate still re-derives from the recorded sources; the User-Agent; the run location;
and that no artifact has been published for the run. A standalone `prereg.py verify` run earlier therefore cannot
mask a later change. These are consistency checks: hashes show bytes are unchanged, not who wrote a document.

Live execution is gated by transport.LIVE_EXECUTION_AVAILABLE (E-1). While it is False, `run --live` with a valid
freeze and authorization record exits 4, because transport.build_live_opener refuses. Either way, a live run needs an
execution freeze carrying the D7 User-Agent and a D10 authorization record naming it. `run --synthetic` accepts only
a synthetic freeze and authorization record and a scripted response file, drives the real transport over mocked I/O
with a fake clock, and refuses the repository's real run locations. Every command imports netblock first. The block is
lifted only in a live session that has passed every check, once the enabled opener exists; no other command can open a
network connection. Also refused at the point of use (2026-11-03): run and session IDs that are not plain names,
documents with duplicated keys, standard-library names in the repository's import directories, a real document
outside `python3 -I`, a live run with an environment-set or empty TLS trust store, test hooks combined with the
real live I/O, and (round 11) cached bytecode of a loaded repository module that was not compiled from its source.
Exit codes: 0 done, 2 usage, 3 refused, 4 live unavailable.
"""
import argparse
import base64
import hashlib
import json
import os
import signal
import ssl
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import netblock  # noqa: E402,F401
import slice_fixtures_r2  # noqa: E402,F401  (so `fixtures` resolves to this directory before the harness path)
import harness_r3 as H3  # noqa: E402
import storage_r2 as ST2  # noqa: E402
import transport as TR  # noqa: E402
import clocked as CL  # noqa: E402
import pins as PN  # noqa: E402
import prereg as P  # noqa: E402
import writers as W  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
APPROVED_CONFIGURATION = {k: (list(v) if isinstance(v, tuple) else v) for k, v in H3.D6_CONFIG.items()}


def live_clock():
    """A monotonic clock that keeps counting while the system sleeps or the process is suspended, so elapsed time is
    never under-counted: CLOCK_BOOTTIME on Linux; CLOCK_MONOTONIC on macOS, which Apple documents as continuing to
    increment while the system is asleep. Not time.monotonic: on macOS it is mach_absolute_time(), which stops during
    sleep (self-review finding LC-1). Elsewhere, live execution is refused rather than measured with a clock that may
    stop. -> (clock, label)."""
    if sys.platform.startswith("linux") and hasattr(time, "CLOCK_BOOTTIME"):
        cid, label = time.CLOCK_BOOTTIME, "clock_gettime(CLOCK_BOOTTIME) [linux; includes suspend]"
    elif sys.platform == "darwin" and hasattr(time, "CLOCK_MONOTONIC"):
        cid, label = time.CLOCK_MONOTONIC, "clock_gettime(CLOCK_MONOTONIC) [darwin; continues during sleep]"
    else:
        raise TR.LiveExecutionUnavailable(f"LIVE_CLOCK_UNAVAILABLE: no sleep-inclusive monotonic clock on {sys.platform}")
    return (lambda: time.clock_gettime(cid)), label


def live_io(authorization):
    """The live opener, clock, sleeper and clock label. The clock is chosen first; build_live_opener then refuses until
    enabled by a reviewed change under D10. Only once the enabled opener exists is the network block lifted, for this
    process's live session (SR-N1: with sockets blocked, the first live attempt would raise and never end)."""
    clock, label = live_clock()
    opener = TR.build_live_opener(authorization)
    netblock.lift()
    return opener, clock, time.sleep, label


# Everything a live run takes from its environment. acceptance_checks.py (AC8, AC10) replaces this mapping, in its own
# process only, with test doubles (scripted opener, fake clock and sleeper, a test candidate deriver, a temporary
# approved root), so that every other step of the live path runs unchanged with external network execution blocked.
LIVE_ENVIRONMENT = {"io": live_io, "derive_candidate": lambda: P.build()[0], "approved_root": REPO}
REAL_LIVE_ENVIRONMENT = dict(LIVE_ENVIRONMENT)


def test_hooks_with_real_live_io():
    """SR10-1: a candidate deriver or run location substituted for a test is never combined with the real live I/O.
    Without this, a check that injects a test candidate and a temporary root would, once live execution is enabled,
    send real requests."""
    env, real = LIVE_ENVIRONMENT, REAL_LIVE_ENVIRONMENT
    return env["io"] is real["io"] and (env["derive_candidate"] is not real["derive_candidate"] or
                                         os.path.realpath(env["approved_root"]) != os.path.realpath(real["approved_root"]))


# Identifier forms (prereg.PLAIN_NAME): a run ID names a directory (SR7-2); a session ID is written into the report
# (SR7-7). Two names, so that a negative control can relax one.
RUN_ID_FORM = SESSION_ID_FORM = P.PLAIN_NAME

# Options accepted in synthetic mode only. SR7-1: a live session's timeline always continues the ledger's; a later --t0
# would put it ahead of actual time, so backoff and spacing carried from an earlier session would hold on the ledger
# but not in fact.
TEST_ONLY_OPTIONS = (("--storage-fault", "storage_fault"), ("--t0", "t0"))


# SR-S1: SIGINT (Ctrl-C) and SIGTERM. SR7-6: SIGHUP too (the terminal closed, or a remote session dropped), whose
# default action would otherwise end the process inside an attempt and leave its consumption unknown.
STOP_SIGNALS = tuple(getattr(signal, n) for n in ("SIGINT", "SIGTERM", "SIGHUP") if hasattr(signal, n))


def install_stop_handlers(run):
    """The first stop signal asks the run to stop cleanly after the attempt in flight is recorded; a second one aborts
    as before (fail closed: an attempt without an end stays unknown). After a stop on SIGHUP the final summary may
    have no terminal to print to; the ledger records the stop either way. -> a function restoring the previous
    handlers."""
    def request_stop(signum, frame):
        run.stop_requested = signal.Signals(signum).name
        for s in STOP_SIGNALS:
            signal.signal(s, signal.default_int_handler if s == signal.SIGINT else signal.SIG_DFL)
    previous = {s: signal.signal(s, request_stop) for s in STOP_SIGNALS}
    return lambda: [signal.signal(s, h) for s, h in previous.items()]


def out(obj, code):
    print(json.dumps(obj, sort_keys=True, default=str))
    return code


def sha(b):
    return hashlib.sha256(b).hexdigest()


def real_location(root):
    """The repository itself is the real run location (its diagnostics/ and data/ directories hold the actual
    execution paths). Synthetic artifacts must never be written there."""
    r = os.path.realpath(root)
    return r == os.path.realpath(REPO) or r.startswith(os.path.join(os.path.realpath(REPO), "data") + os.sep) or \
        os.path.realpath(W.out_dir(root)) == os.path.realpath(os.path.join(REPO, "diagnostics",
                                                                            "comparison_metadata_snapshot"))


class DuplicateKeys(ValueError):
    pass


def no_duplicate_keys(pairs):
    """SR7-3: a key given twice in one JSON object is refused, at any depth. json.loads would keep the last value, so
    what a reviewer reads first need not be what runs."""
    keys = [k for k, _ in pairs]
    dup = sorted({k for k in keys if keys.count(k) > 1})
    if dup:
        raise DuplicateKeys(f"DUPLICATE_KEY {dup}")
    return dict(pairs)


def read_doc(path):
    try:
        with open(path, "rb") as f:
            data = f.read()
        return json.loads(data, object_pairs_hook=no_duplicate_keys), sha(data), None
    except DuplicateKeys as e:
        return None, None, str(e)
    except (OSError, ValueError) as e:
        return None, None, type(e).__name__


def published(root):
    """Artifacts, a completion marker or partial artifacts already present for this run location."""
    d = W.out_dir(root)
    if not os.path.isdir(d):
        return []
    return sorted(n for n in os.listdir(d) if n in W.ARTIFACTS or n == W.MARKER or ".partial." in n)


# ------------------------------------------------------------------------------------------------------------
def check_freeze(freeze, mode):
    """mode: "live", "synthetic" or "render". -> refusals."""
    if not isinstance(freeze, dict):
        return ["FREEZE_UNREADABLE"]
    if freeze.get("artifact") != "execution_freeze":
        if freeze.get("artifact") in ("candidate_preregistration", "synthetic_candidate"):
            return ["CANDIDATE_IS_NOT_AN_EXECUTION_FREEZE"]
        return ["NOT_AN_EXECUTION_FREEZE"]
    cand = freeze.get("candidate")
    if not isinstance(cand, dict) or freeze.get("candidate_sha256") != sha(P.dump(cand)):
        return ["FREEZE_INCONSISTENT: candidate_sha256"]
    if freeze.get("synthetic") is not (cand.get("artifact") == "synthetic_candidate") or \
            bool(cand.get("synthetic")) is not freeze.get("synthetic"):
        return ["FREEZE_INCONSISTENT: synthetic"]
    if not isinstance(freeze.get("run_id"), str) or not freeze["run_id"]:
        return ["FREEZE_INCONSISTENT: run_id"]
    if not RUN_ID_FORM.fullmatch(freeze["run_id"]):              # SR7-2: it names the raw store's directory
        return ["RUN_ID_NOT_A_PLAIN_NAME"]
    if mode == "live" and freeze["synthetic"]:
        return ["SYNTHETIC_FREEZE_CANNOT_RUN_LIVE"]
    if mode == "synthetic" and not freeze["synthetic"]:
        return ["SYNTHETIC_MODE_REQUIRES_A_SYNTHETIC_FREEZE"]
    return []


def check_authorization(auth, freeze, freeze_sha):
    """Consistency only: the record the operator supplied names this freeze and run. It does not establish authorship."""
    if auth is None:
        return ["AUTHORIZATION_RECORD_MISSING"]
    if not isinstance(auth, dict) or auth.get("artifact") != "collection_authorization" or auth.get("decision") != "D10":
        return ["AUTHORIZATION_RECORD_MALFORMED"]
    out_ = []
    if auth.get("execution_freeze_sha256") != freeze_sha:
        out_.append("AUTHORIZATION_NAMES_ANOTHER_FREEZE")
    if auth.get("run_id") != freeze.get("run_id"):
        out_.append("AUTHORIZATION_NAMES_ANOTHER_RUN")
    if bool(auth.get("synthetic")) is not freeze.get("synthetic"):
        out_.append("AUTHORIZATION_SYNTHETIC_FLAG_DIFFERS")
    if not isinstance(auth.get("authorization_id"), str) or not auth["authorization_id"].strip():
        out_.append("AUTHORIZATION_ID_MISSING")
    elif not authorization_id_form(auth["authorization_id"]):     # SR7-7: it is written into the report
        out_.append("AUTHORIZATION_ID_MALFORMED")
    return out_


def authorization_id_form(aid):
    """One printable line of at most 200 characters: no line break or other control character."""
    return aid.isprintable() and len(aid) <= 200


def process_isolated():
    """SR9-1: started with `python3 -I`, so PYTHONPATH, other PYTHON* variables and the user's site directory cannot
    put modules ahead of the standard library (outside the repository, where stdlib_shadows does not look)."""
    return bool(sys.flags.isolated)


def tls_trust_problems():
    """SR9-2: local checks only, nothing sent. The live opener verifies certificates against the default trust store.
    A store set through the environment is not the reviewed one, and an empty store would make every attempt fail
    verification as a counted, retried connection failure."""
    out_ = [f"TLS_TRUST_SET_BY_ENVIRONMENT {v}" for v in ("SSL_CERT_FILE", "SSL_CERT_DIR") if os.environ.get(v)]
    capath = ssl.get_default_verify_paths().capath
    if not ssl.create_default_context().cert_store_stats().get("x509_ca") and not (
            capath and os.path.isdir(capath) and os.listdir(capath)):
        out_.append("TLS_TRUST_STORE_EMPTY")
    return out_


def input_base(cand, root):
    return root if cand.get("input_pin_base") == "RUN_ROOT" else REPO


def check_candidate_at_use(cand, root):
    """Pins, runtime, configuration and (for a real candidate) re-derivation, at the point of use."""
    problems = PN.check_code(cand.get("code_pins"), REPO) + PN.check_inputs(cand.get("input_pins"),
                                                                            input_base(cand, root))
    problems += PN.check_runtime(cand.get("runtime"))
    if cand.get("artifact") == "candidate_preregistration":
        if not process_isolated():
            problems.append("ISOLATED_MODE_REQUIRED (python3 -I)")
        if cand.get("configuration") != APPROVED_CONFIGURATION:
            problems.append("CONFIGURATION_NOT_APPROVED_D6")
        if cand.get("T") != H3.T.isoformat():
            problems.append("T_DIFFERS")
        derived = json.loads(P.dump(LIVE_ENVIRONMENT["derive_candidate"]()))
        problems += [f"CANDIDATE_NOT_REDERIVED: {k}" for k in sorted(set(derived) | set(cand))
                     if derived.get(k) != cand.get(k)]
    return problems


def check_location(freeze, root):
    if freeze["synthetic"]:
        return ["REAL_RUN_LOCATION"] if real_location(root) else []
    approved = os.path.realpath(LIVE_ENVIRONMENT["approved_root"])
    return [] if os.path.realpath(root) == approved else ["RUN_LOCATION_NOT_APPROVED (D8: the repository root)"]


def verify_for_run(prereg_path, auth_path, root, mode):
    """-> (context, refusals). Reads only."""
    freeze, freeze_sha, err = read_doc(prereg_path)
    if err:
        return None, [f"PREREGISTRATION_UNREADABLE {err}"]
    refused = check_freeze(freeze, mode)
    if refused:
        return None, refused
    auth, auth_sha, aerr = read_doc(auth_path) if auth_path else (None, None, None)
    if aerr:
        return None, [f"AUTHORIZATION_RECORD_UNREADABLE {aerr}"]
    refused = check_authorization(auth, freeze, freeze_sha) if mode != "render" else []
    cand = freeze["candidate"]
    refused += check_candidate_at_use(cand, root)
    try:
        TR.validate_user_agent(freeze.get("user_agent"))
    except TR.UserAgentRefused as e:
        refused.append(str(e))
    refused += check_location(freeze, root)
    if mode == "live":
        refused += tls_trust_problems()
    return {"freeze": freeze, "freeze_sha": freeze_sha, "auth": auth, "auth_sha": auth_sha, "candidate": cand}, refused


def reuse_input(cand, root):
    src = cand.get("reuse_source")
    if not src:
        return None
    base = REPO if src.get("base", "REPO") == "REPO" else root
    entries = [e for c in cand["census"]["cases"] for es in c.get("reuse", {}).values() for e in es]
    return {"manifest_path": os.path.join(base, src["manifest"]), "manifest_sha256": src["manifest_sha256"],
            "entries": entries, "root": base}


def binding_from(ctx):
    cand, ri = ctx["candidate"], ctx["candidate"].get("reuse_source") or {}
    return {"run_id": ctx["freeze"]["run_id"], "authorization": ctx["auth"]["authorization_id"],
            "config": cand["configuration"], "T": cand["T"],
            "cases": [[c["case"], c["cik"]] for c in cand["census"]["cases"]],
            "code_pins": cand["code_pins"],
            "input_pins": dict({"execution_freeze_sha256": ctx["freeze_sha"],
                                "authorization_record_sha256": ctx["auth_sha"],
                                "candidate_sha256": ctx["freeze"]["candidate_sha256"]},
                               **({"reuse_manifest_sha256": ri["manifest_sha256"]} if ri else {})),
            "census_E": cand.get("census_E"), "synthetic": ctx["freeze"]["synthetic"], "runtime": cand.get("runtime")}


def recorded_ledger(root):
    path = os.path.join(W.out_dir(root), "ledger.jsonl")
    if not os.path.isfile(path):
        return None
    records, defects, _ = ST2.read_ledger(path)           # read only
    return records if not defects else None


def reuse_changes(records, verified):
    """SR-1: an input whose re-verification differs from the state an earlier session recorded for it."""
    last = {}
    for r in records or []:
        if r.get("type") == "reused":
            last[r["url"]] = (r["state"], r["reason"])
    return sorted(u for u, sr in last.items() if (verified.get(u, {}).get("state"), verified.get(u, {}).get("reason")) != sr)


# ------------------------------------------------------------------------------------------------------------
# Synthetic I/O (test tooling only)
def decode_script(path):
    import transport_fakes as TF
    with open(path, "rb") as f:
        raw = json.loads(f.read())

    def dec(x):
        if isinstance(x, dict) and "b64" in x:
            return base64.b64decode(x["b64"])
        if isinstance(x, dict) and "gen" in x:
            return TF.Generated.from_spec(x["gen"])
        return x
    return ({url: [tuple(dec(v) for v in beh) for beh in seq] for url, seq in raw["script"].items()},
            raw.get("timing") or {})


def synthetic_io(script_path, t0, records):
    import transport_fakes as TF
    script, timing = decode_script(script_path)
    clock = TF.FakeClock(t0)
    prior = {}
    for r in records or []:
        if r.get("type") == "attempt_start":
            prior[r["url"]] = prior.get(r["url"], 0) + 1
    opener, handler = TF.scripted_opener(script, clock, prior=prior)
    return opener, clock, TF.FakeSleeper(clock, float(timing.get("sleep_overshoot", 0.0))), handler, timing


def apply_synthetic_delays(timing, clock, ledger, store):
    """Processing and storage delays on the fake clock: after a ledger record of a given type is durably written,
    and after a raw body is stored."""
    delays = timing.get("ledger_delay") or {}
    if delays:
        orig = ledger.append

        def append(rec):
            orig(rec)
            clock.advance(float(delays.get(rec.get("type"), 0.0)))
        ledger.append = append
    if timing.get("store_delay"):
        put = store.put

        def slow_put(url, body):
            name = put(url, body)
            clock.advance(float(timing["store_delay"]))
            return name
        store.put = slow_put


# ------------------------------------------------------------------------------------------------------------
def cmd_prepare(a):
    doc, doc_sha, err = read_doc(a.prereg)
    if err:
        return out({"status": "REFUSED", "refused": [f"PREREGISTRATION_UNREADABLE {err}"]}, 3)
    if doc.get("artifact") in ("candidate_preregistration", "synthetic_candidate"):
        cand, kind, refused = doc, "CANDIDATE (not executable; authorizes nothing)", []
    else:
        mode = "synthetic" if doc.get("synthetic") else "live"
        ctx, refused = verify_for_run(a.prereg, a.authorization_record, a.root, mode)
        cand, kind = (ctx or {}).get("candidate") or doc.get("candidate") or {}, "EXECUTION_FREEZE"
    if kind.startswith("CANDIDATE"):
        refused = check_candidate_at_use(cand, a.root)
    ri = reuse_input(cand, a.root) if cand else None
    verified = H3.verify_reuse(ri["manifest_path"], ri["manifest_sha256"], ri["entries"], ri["root"]) if ri else {}
    return out({"status": "CHECKED (nothing written)", "document": kind, "sha256": doc_sha,
                "refusals_at_this_point": refused, "cases": len((cand.get("census") or {}).get("cases", [])),
                "published_artifacts": published(a.root),
                "reuse_states": {s: sum(1 for v in verified.values() if v["state"] == s)
                                 for s in sorted({v["state"] for v in verified.values()})}}, 0 if not refused else 3)


def cmd_run(a):
    mode = "live" if a.live else ("synthetic" if a.synthetic else None)
    if mode is None or (a.live and a.synthetic):
        return out({"status": "REFUSED", "refused": ["SELECT_EXACTLY_ONE_OF --live --synthetic"]}, 2)
    if mode != "synthetic":
        for opt, attr in TEST_ONLY_OPTIONS:
            if getattr(a, attr) is not None:
                return out({"status": "REFUSED", "refused": [f"TEST_OPTION_ONLY_IN_SYNTHETIC_MODE {opt}"]}, 2)
    if not SESSION_ID_FORM.fullmatch(a.session):
        return out({"status": "REFUSED", "refused": ["SESSION_ID_NOT_A_PLAIN_NAME"]}, 2)
    ctx, refused = verify_for_run(a.prereg, a.authorization_record, a.root, mode)
    if refused:
        return out({"status": "REFUSED", "refused": refused}, 3)
    if mode == "live" and test_hooks_with_real_live_io():
        return out({"status": "REFUSED", "refused": ["TEST_HOOKS_WITH_REAL_LIVE_IO"]}, 3)
    done = published(a.root)
    if done:
        return out({"status": "REFUSED", "refused": [f"ARTIFACTS_PUBLISHED {done}"]}, 3)
    records = recorded_ledger(a.root)
    last_t = max([r["t"] for r in records or [] if isinstance(r.get("t"), (int, float))] or [0.0])
    if a.t0 is None:
        a.t0 = last_t                                        # SR-2: continue the recorded timeline by default
    elif a.t0 < last_t:
        return out({"status": "REFUSED", "refused": [f"TIMELINE_REGRESSION: t0 {a.t0} < last recorded {last_t}"]}, 3)
    cand = ctx["candidate"]
    ri = reuse_input(cand, a.root)
    reuse = H3.verify_reuse(ri["manifest_path"], ri["manifest_sha256"], ri["entries"], ri["root"]) if ri else {}
    changed = reuse_changes(records, reuse)
    if changed:                                              # SR-1: refuse before anything is written
        return out({"status": "REFUSED", "refused": [f"REUSE_INPUT_CHANGED {u}" for u in changed]}, 3)
    binding = binding_from(ctx)
    handler, timing = None, {}
    if mode == "live":
        try:
            opener, clock, sleeper, clock_label = LIVE_ENVIRONMENT["io"](ctx["auth"])
        except TR.LiveExecutionUnavailable as e:
            return out({"status": "REFUSED", "refused": [str(e)]}, 4)
    else:
        opener, clock, sleeper, handler, timing = synthetic_io(a.synthetic, a.t0, records)
        clock_label = "FakeClock [synthetic test double]"
    tr = TR.SecTransport(opener=opener, user_agent=ctx["freeze"]["user_agent"], clock=clock)
    opened = ST2.open_run(a.root, binding, H3.accounting, a.session)        # first write happens only here
    if not opened["ok"]:
        return out({"status": "REFUSED", "refused": opened["refused"], "report": opened["report"]}, 3)
    tr.partial_dir = opened["store"].partial
    if mode == "synthetic":
        apply_synthetic_delays(timing, clock, opened["ledger"], opened["store"])
        ST2.FAULT = a.storage_fault
    cases = [{"name": c["case"], "cik": c["cik"], "census_E": "see binding"} for c in cand["census"]["cases"]]
    run = CL.ClockedRun(cases, tr, opened["ledger"], opened["store"], clock=clock, sleeper=sleeper, clock_label=clock_label,
                        session=a.session, authorization=binding["authorization"], t0=a.t0,
                        config=cand["configuration"], reuse=reuse, stop_after_requests=a.stop_after)
    restore = install_stop_handlers(run)
    try:
        run.run()
    finally:
        restore()
    mine = [e for e in opened["ledger"] if e.get("session") == a.session]
    stops = [e["t"] for e in mine if e["type"] == "session_stop"]
    res = {"status": run.status, "session": a.session, "stop_t": stops[-1] if stops else None,
           "session_requests": sum(1 for e in mine if e["type"] == "attempt_start"),
           "dispatched": sum(1 for e in mine if e["type"] == "transport_observation" and e.get("dispatched")),
           "operator_stop": run.stop_requested, "systemic_stop": run.systemic_stop}
    if handler is not None:
        res["requests_by_url"] = {u: n for u, n in sorted(
            {u: sum(1 for x, _ in handler.requests if x == u) for u, _ in handler.requests}.items())}
    return out(res, 0)


def cmd_render(a):
    if a.writer_fault:
        doc, _, _ = read_doc(a.prereg)
        if not (isinstance(doc, dict) and doc.get("synthetic") is True):
            return out({"status": "REFUSED", "refused": ["TEST_OPTION_ONLY_IN_SYNTHETIC_MODE --writer-fault"]}, 2)
    ctx, refused = verify_for_run(a.prereg, None, a.root, "render")
    if refused:
        return out({"status": "REFUSED", "refused": refused}, 3)
    rendered = W.render(a.root, reuse_input(ctx["candidate"], a.root), expected_freeze_sha256=ctx["freeze_sha"])
    W.FAULT = a.writer_fault
    res = W.write_artifacts(a.root, rendered)
    return out(res, 3 if res["status"] == "REFUSED" else 0)


def cmd_verify_prereg(a):
    diffs = P.verify()
    return out({"status": "UNCHANGED" if not diffs else "CHANGED", "differences": diffs}, 0 if not diffs else 1)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd")
    for name in ("prepare", "run", "render"):
        p = sub.add_parser(name)
        p.add_argument("--root", required=True)
        p.add_argument("--prereg", required=True)
        if name in ("prepare", "run"):
            p.add_argument("--authorization-record", default=None)
        if name == "run":
            p.add_argument("--session", required=True)
            p.add_argument("--t0", type=float, default=None)
            p.add_argument("--stop-after", type=int, default=None)
            p.add_argument("--live", action="store_true")
            p.add_argument("--synthetic", default=None)
            p.add_argument("--storage-fault", default=None)
        if name == "render":
            p.add_argument("--writer-fault", default=None)
    sub.add_parser("verify-prereg")
    a = ap.parse_args(argv)
    fn = {"prepare": cmd_prepare, "run": cmd_run, "render": cmd_render, "verify-prereg": cmd_verify_prereg}.get(a.cmd)
    if fn is None:
        ap.print_help()
        return 2
    return fn(a)


if __name__ == "__main__":
    sys.exit(main())
