"""Operator entry point for the metadata/snapshot slice: prepare, run one session, render, verify (research only).

  python3 -I diagnostics/comparison_metadata_snapshot/pipeline.py prepare --root R --prereg P
  python3 -I diagnostics/comparison_metadata_snapshot/pipeline.py run --root R --prereg P --session S --t0 X
          [--stop-after N] (--live | --synthetic SCRIPT.json) [--storage-fault F] [--authorization A]
  python3 -I diagnostics/comparison_metadata_snapshot/pipeline.py render --root R --prereg P [--writer-fault F]
  python3 -I diagnostics/comparison_metadata_snapshot/pipeline.py verify-prereg

LIVE EXECUTION IS UNAVAILABLE (D7, D10): `run --live` refuses before anything is written. `run --synthetic`
accepts only a preregistration marked `"synthetic": true` and a scripted response file, drives the real transport
over mocked I/O with a fake clock, and refuses the repository's real run locations. Every command imports
netblock first, so no command can open a network connection. Starting a new run or session never bypasses a
storage refusal or resets recorded consumption. Exit codes: 0 done, 2 usage, 3 refused, 4 live unavailable.
"""
import argparse
import base64
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import netblock  # noqa: E402,F401
import slice_fixtures_r2  # noqa: E402,F401  (so `fixtures` resolves to this directory before the harness path)
import harness_r3 as H3  # noqa: E402
import storage_r2 as ST2  # noqa: E402
import transport as TR  # noqa: E402
import writers as W  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", ".."))


def out(obj, code):
    print(json.dumps(obj, sort_keys=True, default=str))
    return code


def real_location(root):
    """The repository itself is the real run location (its diagnostics/ and data/ directories hold the actual
    execution paths). Synthetic artifacts must never be written there."""
    r = os.path.realpath(root)
    return r == os.path.realpath(REPO) or r.startswith(os.path.join(os.path.realpath(REPO), "data") + os.sep) or \
        os.path.realpath(W.out_dir(root)) == os.path.realpath(os.path.join(REPO, "diagnostics",
                                                                            "comparison_metadata_snapshot"))


def load_prereg(path):
    with open(path, "rb") as f:
        data = f.read()
    return json.loads(data), hashlib.sha256(data).hexdigest()


def reuse_input(prereg, root):
    src = prereg.get("reuse_source")
    if not src:
        return None
    base = REPO if src.get("base", "REPO") == "REPO" else root
    entries = [e for c in prereg["census"]["cases"] for es in c.get("reuse", {}).values() for e in es]
    return {"manifest_path": os.path.join(base, src["manifest"]), "manifest_sha256": src["manifest_sha256"],
            "entries": entries, "root": base}


def code_pins():
    return dict({"harness_r3.py": W.sha_file("harness_r3.py"), "storage_r2.py": W.sha_file("storage_r2.py"),
                 "transport.py": W.sha_file("transport.py"), "writers.py": W.sha_file("writers.py"),
                 "pipeline.py": W.sha_file("pipeline.py")}, **H3.verify_pins())


def binding_from(prereg, prereg_sha, authorization):
    ri = prereg.get("reuse_source") or {}
    return {"run_id": prereg["run_id"], "authorization": authorization, "config": prereg["configuration"],
            "T": prereg["T"], "cases": [[c["case"], c["cik"]] for c in prereg["census"]["cases"]],
            "code_pins": code_pins(),
            "input_pins": dict({"preregistration_sha256": prereg_sha},
                               **({"reuse_manifest_sha256": ri["manifest_sha256"]} if ri else {})),
            "census_E": prereg.get("census_E")}


def decode_script(path):
    with open(path, "rb") as f:
        raw = json.loads(f.read())

    def dec(x):
        return base64.b64decode(x["b64"]) if isinstance(x, dict) and "b64" in x else x
    return {url: [tuple(dec(v) for v in beh) for beh in seq] for url, seq in raw["script"].items()}, raw.get("latency")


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


def cmd_prepare(a):
    prereg, sha = load_prereg(a.prereg)
    ri = reuse_input(prereg, a.root)
    verified = H3.verify_reuse(ri["manifest_path"], ri["manifest_sha256"], ri["entries"], ri["root"]) if ri else {}
    return out({"status": "PREPARED (nothing written)", "preregistration_sha256": sha,
                "synthetic": bool(prereg.get("synthetic")), "authorizes_run": prereg.get("authorizes_run"),
                "cases": len(prereg["census"]["cases"]),
                "reuse_states": {s: sum(1 for v in verified.values() if v["state"] == s)
                                 for s in sorted({v["state"] for v in verified.values()})}}, 0)


def cmd_run(a):
    prereg, sha = load_prereg(a.prereg)
    if a.live:
        try:
            TR.build_live_opener(prereg.get("authorization_record"))
        except TR.LiveExecutionUnavailable as e:
            return out({"status": "REFUSED", "refused": [str(e)]}, 4)
    if not a.synthetic:
        return out({"status": "REFUSED", "refused": ["NO_TRANSPORT_SELECTED"]}, 2)
    if prereg.get("synthetic") is not True:
        return out({"status": "REFUSED", "refused": ["SYNTHETIC_MODE_REQUIRES_A_SYNTHETIC_PREREGISTRATION"]}, 3)
    if real_location(a.root):
        return out({"status": "REFUSED", "refused": ["REAL_RUN_LOCATION"]}, 3)
    import transport_fakes as TF                              # test tooling, synthetic mode only
    records = recorded_ledger(a.root)
    last_t = max([r["t"] for r in records or [] if isinstance(r.get("t"), (int, float))] or [0.0])
    if a.t0 is None:
        a.t0 = last_t                                        # SR-2: continue the recorded timeline by default
    elif a.t0 < last_t:
        return out({"status": "REFUSED", "refused": [f"TIMELINE_REGRESSION: t0 {a.t0} < last recorded {last_t}"]}, 3)
    ri = reuse_input(prereg, a.root)
    reuse = H3.verify_reuse(ri["manifest_path"], ri["manifest_sha256"], ri["entries"], ri["root"]) if ri else {}
    changed = reuse_changes(records, reuse)
    if changed:                                              # SR-1: refuse before anything is written
        return out({"status": "REFUSED", "refused": [f"REUSE_INPUT_CHANGED {u}" for u in changed]}, 3)
    binding = binding_from(prereg, sha, a.authorization or prereg["authorization"])
    opened = ST2.open_run(a.root, binding, H3.accounting, a.session)
    if not opened["ok"]:
        return out({"status": "REFUSED", "refused": opened["refused"], "report": opened["report"]}, 3)
    script, _ = decode_script(a.synthetic)
    clock = TF.FakeClock(a.t0)
    prior = {}
    for r in records or []:
        if r.get("type") == "attempt_start":
            prior[r["url"]] = prior.get(r["url"], 0) + 1
    opener, handler = TF.scripted_opener(script, clock, prior=prior)
    tr = TR.SecTransport(opener=opener, user_agent=prereg["synthetic_user_agent"], clock=clock,
                         sleeper=TF.FakeSleeper(clock))
    cases = [{"name": c["case"], "cik": c["cik"], "census_E": "see binding"} for c in prereg["census"]["cases"]]
    run = H3.Run(cases, tr, opened["ledger"], opened["store"], session=a.session,
                 authorization=binding["authorization"], t0=a.t0, config=prereg["configuration"], reuse=reuse,
                 stop_after_requests=a.stop_after)
    tr.bind(run, partial_dir=opened["store"].partial)
    ST2.FAULT = a.storage_fault
    run.run()
    stops = [e["t"] for e in opened["ledger"] if e["type"] == "session_stop" and e["session"] == a.session]
    return out({"status": run.status, "session": a.session, "stop_t": stops[-1] if stops else None,
                "session_requests": sum(1 for e in opened["ledger"] if e["type"] == "attempt_start"
                                        and e["session"] == a.session),
                "requests_by_url": {u: n for u, n in sorted(
                    {u: sum(1 for x, _ in handler.requests if x == u) for u, _ in handler.requests}.items())}}, 0)


def cmd_render(a):
    if real_location(a.root):
        return out({"status": "REFUSED", "refused": ["REAL_RUN_LOCATION"]}, 3)
    prereg, _ = load_prereg(a.prereg)
    rendered = W.render(a.root, reuse_input(prereg, a.root))
    W.FAULT = a.writer_fault
    res = W.write_artifacts(a.root, rendered)
    return out(res, 3 if res["status"] == "REFUSED" else 0)


def cmd_verify_prereg(a):
    import prereg as P
    diffs = P.verify()
    return out({"status": "UNCHANGED" if not diffs else "CHANGED", "differences": diffs}, 0 if not diffs else 1)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd")
    for name in ("prepare", "run", "render"):
        p = sub.add_parser(name)
        p.add_argument("--root", required=True)
        p.add_argument("--prereg", required=True)
        if name == "run":
            p.add_argument("--session", required=True)
            p.add_argument("--t0", type=float, default=None)
            p.add_argument("--stop-after", type=int, default=None)
            p.add_argument("--live", action="store_true")
            p.add_argument("--synthetic", default=None)
            p.add_argument("--storage-fault", default=None)
            p.add_argument("--authorization", default=None)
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
