"""Storage and recovery checks for the durable research adapters (synthetic only; network blocked).

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/storage_checks.py
Every session runs in a fresh child process (storage_driver.py). Failures are injected at the persistence
boundaries stated in STORAGE_PREPARATION_NOTE.md. Assertions come from the fixtures (bodies and the original S14
expectations), from an independent reader of the ledger bytes written here, and from direct file hashes; the
adapter's own report is checked against them, not trusted alone. Temporary roots are created under this directory
and removed; the actual run-artifact paths are never written.
"""
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import urllib.request


def _blocked(*a, **k):
    raise RuntimeError("network access is blocked in these offline checks")


socket.socket = socket.create_connection = socket.getaddrinfo = _blocked
urllib.request.urlopen = _blocked

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
PRESERVED = {   # every earlier harness revision, fixture, output, reproduction and diff artifact, byte-for-byte
    "harness.py": "06f569fbd64aa07ae9b69d02dc2559ad76b85f5cb4af2efa97286f8c7a135841",
    "fixtures.py": "7f96cd59612ab9d8225fbdee759535bfd2fe81aada7402b5b6f65d12945771a0",
    "checks.py": "a3b7a19e92ba49ce0f229b9a700dc37888b84f5781cd9089f06ddde59ee9cf58",
    "output.txt": "052b96177fc6b2c9860323ecf7682aec0cb3d1597ac3365def48e8d74ef8bc72",
    "reproduce_r1.py": "9bd9ae819d124f65a19aa9b34a62a4f7c6dc710493a37f8863b800b0d56a96c9",
    "output_reproduce_r1.txt": "48f80ce95645a8506350318c280cdc404d7da28324281f8e70e3d67649fec7c8",
    "harness_r2.py": "42b07142d30834cd1b9172d5746c3608981f962f7127afb3b8ceb2629769a1ce",
    "harness_r1_to_r2.diff": "e347823d9f47d0802abdd02eb8c3f058e7c370c82eb1da3215836fd4ff77a674",
    "slice_fixtures_r2.py": "353b5069955cee1af168d01e2a88f64901f4cbb18daa569b73217988f44d886e",
    "checks_r2.py": "257118911de5cbcfd36f1a0d4f3cea20fe85a64711b43583f74671642e273d35",
    "output_r2.txt": "3fe94f7bb2d132ed0e73c0fbbfcad78d992f610c38c83f4d55734fe23c3df476",
    "reproduce_r2.py": "f48318ba2d7b5d09a8ff5ae82d9a00d3a432798efa81b5715b342bb480d1a665",
    "output_reproduce_r2.txt": "8d5f831133257f7e19c7d6325038b463cb0b81bd7755f48d77d0c7561f99af46",
    "harness_r3.py": "4fa34aa9db33f5e0a1d6fe337f948afd8b6321b9280ab4c0a150e6e6481f3436",
    "harness_r2_to_r3.diff": "e8630e1895e41728211e10137abdc4183246643c42cb99571b447d33dbc64efc",
    "slice_fixtures_r3.py": "e9a08abdfd9f73c63f5cac4301219857e435b1dbc4b46e9c2ffe736fddc7af2d",
    "checks_r3.py": "36f2ee9c798cdcbdd4420868b127b69574fd5eff0a1ee4e7ee1794c0da9105d6",
    "output_r3.txt": "7f809446b8751a4ddc96eb6fc932084843a2880262d1532cb490104d34015405",
}
for _n, _w in PRESERVED.items():
    with open(os.path.join(HERE, _n), "rb") as _f:
        if hashlib.sha256(_f.read()).hexdigest() != _w:
            raise SystemExit(f"preserved artifact {_n} changed")
sys.path.insert(0, HERE)
import fixtures as FX0  # noqa: E402  (original fixtures: S14's hand-stated expectations)
import slice_fixtures_r2 as FX2  # noqa: E402  (the corrected bodies the driver serves)

DRIVER = os.path.join(HERE, "storage_driver.py")
ACTUAL_PATHS = [os.path.join(REPO, "diagnostics", "comparison_metadata_snapshot", "ledger.jsonl"),
                os.path.join(REPO, "data", "comparison_metadata_snapshot")]
S14 = next(s for s in FX2.scenarios() if s["id"].startswith("S14"))
S14_EXPECT = next(s for s in FX0.scenarios() if s["id"].startswith("S14"))["expect"]["S14"]
P = lambda i: FX2.pname(14, i)  # noqa: E731
U = FX2.purl
# Hand-stated from the fixture and the harness's fixed order: recent block, step-1 pages 1-20, both concepts,
# step-2 pages 21-26; one 0.05 s response each, spaced 0.2 s apart.
S14_URLS = ([FX2.surl(14)] + [U(P(i)) for i in range(1, 21)] + [FX2.curl(14, FX2.REV), FX2.curl(14, FX2.RFC)]
            + [U(P(i)) for i in range(21, 27)])
S14_TIMES = [round(0.2 * i, 6) for i in range(29)]
LEDGER_REL = os.path.join("diagnostics", "comparison_metadata_snapshot", "ledger.jsonl")
RAW_REL = os.path.join("data", "comparison_metadata_snapshot", "raw", "RUN-SYNTHETIC-1")


SUMMARY = []      # one line per case, from durable records and the reopening result (safe runs only)


class Checker:
    def __init__(self):
        self.n, self.failures = 0, []

    def eq(self, name, actual, expected):
        self.n += 1
        if actual != expected:
            self.failures.append(f"{name}: got {actual!r}, expected {expected!r}")


def child(root, *args, mutant=None):
    cmd = [sys.executable, "-I", DRIVER, "--root", root] + [str(a) for a in args]
    if mutant:
        cmd += ["--mutant", mutant]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    try:
        out = json.loads(p.stdout) if p.stdout.strip() else None
    except ValueError:
        out = {"unparsed_stdout": p.stdout[-300:], "stderr": p.stderr[-300:]}
    return p.returncode, out


def independent_ledger(root):
    """Reads the ledger bytes with this module's own code: canonical form, own hash, sequence and chain."""
    with open(os.path.join(root, LEDGER_REL), "rb") as f:
        data = f.read()
    lines, prev, recs, problems = data.split(b"\n"), "0" * 64, [], []
    tail = lines.pop()
    for i, ln in enumerate(lines):
        try:
            o = json.loads(ln)
        except ValueError:
            problems.append(("malformed", i))
            prev = hashlib.sha256(ln + b"\n").hexdigest()
            continue
        h = o.pop("_h")
        if hashlib.sha256(json.dumps(o, sort_keys=True, separators=(",", ":")).encode()).hexdigest() != h:
            problems.append(("hash", i))
        if o.pop("_seq") != i or o.pop("_prev") != prev:
            problems.append(("chain", i))
        prev = hashlib.sha256(ln + b"\n").hexdigest()
        recs.append(o)
    if tail:
        problems.append(("tail", len(tail)))
    return recs, problems, data


def snapshot(root):
    out = {}
    for d, _, files in os.walk(root):
        for f in files:
            p = os.path.join(d, f)
            with open(p, "rb") as fh:
                out[os.path.relpath(p, root)] = hashlib.sha256(fh.read()).hexdigest()
    return out


def fresh_root():
    return tempfile.mkdtemp(prefix="tmp_storage_", dir=HERE)


def starts(recs, session=None):
    return [r for r in recs if r["type"] == "attempt_start" and (session is None or r["session"] == session)]


def last_stop(recs):
    return [r["t"] for r in recs if r["type"] == "session_stop"][-1]


def body(url):
    return S14["specs"][url][0][1]


# ------------------------------------------------------------------------------------------------------------
def baseline(ck, keep=False):
    root = fresh_root()
    rc, out = child(root)
    recs, problems, _ = independent_ledger(root)
    r = out["results"]["S14"]
    ck.eq("C0 one fresh process completes", (rc, out["status"]), (0, "COMPLETED"))
    ck.eq("C0 durable ledger intact (independent reader)", problems, [])
    ck.eq("C0 request URLs and dispatch times from the ledger", ([s["url"] for s in starts(recs)],
                                                                 [s["t"] for s in starts(recs)]), (S14_URLS, S14_TIMES))
    ck.eq("C0 fixture expectations for S14", (tuple(r["final"][k] for k in ("outcome", "E", "label")), r["plan"][2],
                                              r["notion_a"]["reasons"], len(starts(recs))),
          (S14_EXPECT["final"], S14_EXPECT["step2"], S14_EXPECT["notion_reasons"], S14_EXPECT["requests"]))
    raw = {k: v for k, v in snapshot(root).items() if k.startswith(RAW_REL)}
    ends = [e for e in recs if e["type"] == "attempt_end" and e["raw"]]
    ck.eq("C0 every stored body matches its fixture body and its attempt_end",
          sorted((os.path.join(RAW_REL, e["raw"]), e["sha256"]) for e in ends),
          sorted((os.path.join(RAW_REL, f"{hashlib.sha256(body(u)).hexdigest()[:16]}_{u.rsplit('/', 1)[-1]}"),
                  hashlib.sha256(body(u)).hexdigest()) for u in S14_URLS if u != FX2.curl(14, FX2.RFC)))
    ck.eq("C0 raw directory holds exactly the referenced bodies, no partial residue", sorted(raw),
          sorted(os.path.join(RAW_REL, e["raw"]) for e in ends))
    if keep:
        return root, r
    shutil.rmtree(root)
    return None, r


CRASH_CASES = [   # (id, fault, hand-stated expectations from STORAGE_PREPARATION_NOTE.md)
    ("1a", "ledger:before:attempt_start:3", {"starts": 2, "unknown_bytes": 0, "page2": "STOPPED: ACCOUNTING_UNKNOWN"}),
    ("1b", "ledger:after:attempt_start:3", {"starts": 3, "unknown_bytes": 1, "page2": "STOPPED: ACCOUNTING_UNKNOWN"}),
    ("2", "store:partial:3", {"starts": 3, "unknown_bytes": 1, "page2": "STOPPED: ACCOUNTING_UNKNOWN",
                              "partial": True}),
    ("3", "store:after_promote:3", {"starts": 3, "unknown_bytes": 1, "page2": "STOPPED: ACCOUNTING_UNKNOWN",
                                    "orphan_raw": True}),
    ("4", "ledger:after:attempt_end:3", {"starts": 3, "unknown_bytes": 0, "page2": "PARSED"}),
    ("5", "ledger:before:session_stop:1", {"starts": 29, "unknown_bytes": 0, "equal_to_baseline": True}),
]


def crash_case(ck, cid, fault, exp, base_results, mutant=None):
    root = fresh_root()
    try:
        rc, _ = child(root, "--fault", fault)
        ck.eq(f"{cid} session 1 killed at the injected point", rc, 77)
        recs1, problems1, bytes1 = independent_ledger(root)
        snap1 = snapshot(root)
        ck.eq(f"{cid} durable ledger after the kill is intact and unclosed",
              (problems1, len(starts(recs1)), [r["type"] for r in recs1].count("session_stop")),
              ([], exp["starts"], 0))
        page2 = U(P(2))
        part = [k for k in snap1 if os.sep + "partial" + os.sep in k]
        if exp.get("partial"):
            pb = b""
            if part:
                with open(os.path.join(root, part[0]), "rb") as f:
                    pb = f.read()
            ck.eq(f"{cid} partial body equals the first half of the fixture body", pb, body(page2)[:len(body(page2)) // 2])
        else:
            ck.eq(f"{cid} no partial residue", part, [])
        orphan_name = os.path.join(RAW_REL, f"{hashlib.sha256(body(page2)).hexdigest()[:16]}_{page2.rsplit('/', 1)[-1]}")
        referenced = {os.path.join(RAW_REL, e["raw"]) for e in recs1 if e["type"] == "attempt_end" and e.get("raw")}
        if exp.get("orphan_raw"):
            ck.eq(f"{cid} promoted body present but unreferenced", (orphan_name in snap1, orphan_name in referenced),
                  (True, False))
        rc, out = child(root, "--session", "S2", "--t0", 1000.0, mutant=mutant)
        recs2, problems2, bytes2 = independent_ledger(root)
        rep = out.get("report", {}) if out else {}
        ck.eq(f"{cid} reopening allowed; requests not permitted",
              (rc, out.get("status") if out else None, rep.get("permits_requests")), (0, "COMPLETED", False))
        ck.eq(f"{cid} unknown preserved: session 1 elapsed and interrupted bytes",
              (rep.get("unknown_elapsed"), len(rep.get("unknown_bytes", []))),
              (["session S1: no session_stop"], exp["unknown_bytes"]))
        ck.eq(f"{cid} no request in session 2 (durable ledger)", len(starts(recs2, "S2")), 0)
        ck.eq(f"{cid} no completion or stop invented for session 1 (durable ledger)",
              ([r for r in recs2 if r["type"] in ("attempt_end", "session_stop") and r["session"] == "S1"
                and r not in recs1]), [])
        ck.eq(f"{cid} session-1 bytes preserved as an unchanged prefix", bytes2[:len(bytes1)] == bytes1, True)
        ck.eq(f"{cid} every session-1 file unchanged",
              {k: v for k, v in snapshot(root).items() if k in snap1 and k != LEDGER_REL},
              {k: v for k, v in snap1.items() if k != LEDGER_REL})
        res = out["results"]["S14"] if out and out.get("results") else {}
        if "page2" in exp:
            ck.eq(f"{cid} page 2 state after reopening", res.get("pages", {}).get(P(2)), exp["page2"])
            ck.eq(f"{cid} recent block and page 1 recovered from verified bodies",
                  (res.get("recent"), res.get("pages", {}).get(P(1)), res.get("routes", {}).get(P(1))),
                  ("PARSED", "PARSED", "PRIOR_SESSION"))
        if mutant is None:
            orph = sorted(o["kind"] for o in rep.get("orphans", []))
            SUMMARY.append(f"  {cid:3} {fault:31} S1 starts {len(starts(recs1)):2}; reopen permits requests "
                           f"{rep.get('permits_requests')}; unknown bytes {len(rep.get('unknown_bytes', []))}, "
                           f"unknown sessions {len(rep.get('unknown_elapsed', []))}; S2 requests "
                           f"{len(starts(recs2, 'S2'))}; page 2 {res.get('pages', {}).get(P(2))}; orphans {orph}")
        if exp.get("equal_to_baseline"):
            ck.eq(f"{cid} substantive results equal the uninterrupted run",
                  {k: res.get(k) for k in ("final", "plan", "notion_a", "U_s", "determination", "concepts", "pages")},
                  {k: base_results[k] for k in ("final", "plan", "notion_a", "U_s", "determination", "concepts",
                                                "pages")})
    finally:
        shutil.rmtree(root)


def integrity_case(ck, cid, tamper, args, want, mutant=None):
    root, _ = baseline(Checker(), keep=True)
    try:
        recs, _, _ = independent_ledger(root)
        tamper(root, recs)
        before = snapshot(root)
        rc, out = child(root, "--session", "S2", "--t0", 1000.0, *args, mutant=mutant)
        ck.eq(f"{cid} resumption refused", (rc, out.get("status") if out else None,
                                            out.get("refused") if out else None), (3, "REFUSED", want["refused"]))
        if "defects" in want:
            ck.eq(f"{cid} defects reported", out.get("report", {}).get("defects") if out else None, want["defects"])
        ck.eq(f"{cid} no byte changed anywhere", snapshot(root), before)
        if mutant is None:
            SUMMARY.append(f"  {cid:3} {tamper.__name__ + ' ' + ' '.join(args)[:40]:52} -> {out.get('refused')} "
                           f"{out.get('report', {}).get('defects') or ''}; files unchanged {snapshot(root) == before}")
    finally:
        shutil.rmtree(root)


def page1_raw(recs):
    return next(e["raw"] for e in recs if e["type"] == "attempt_end" and e["url"] == U(P(1)))


def t_delete(root, recs):
    os.remove(os.path.join(root, RAW_REL, page1_raw(recs)))


def t_alter(root, recs):
    with open(os.path.join(root, RAW_REL, page1_raw(recs)), "ab") as f:
        f.write(b"x")


def t_malformed(root, recs):
    with open(os.path.join(root, LEDGER_REL), "ab") as f:
        f.write(b"not json\n")


def t_truncate(root, recs):
    p = os.path.join(root, LEDGER_REL)
    with open(p, "rb") as f:
        data = f.read()
    with open(p, "wb") as f:
        f.write(data[:-10])


def t_edit_line5(root, recs):
    p = os.path.join(root, LEDGER_REL)
    with open(p, "rb") as f:
        lines = f.read().split(b"\n")
    o = json.loads(lines[5])
    o["t"] = 99.0                                            # valid JSON; its own hash and the next link now fail
    lines[5] = json.dumps(o, sort_keys=True, separators=(",", ":")).encode()
    with open(p, "wb") as f:
        f.write(b"\n".join(lines))


def t_remove_ledger(root, recs):
    os.remove(os.path.join(root, LEDGER_REL))


def t_none(root, recs):
    return None


INTEGRITY_CASES = [
    ("6a", t_delete, [], {"refused": ["STORE_DEFECT"], "defects": None}),
    ("6b", t_alter, [], {"refused": ["STORE_DEFECT"], "defects": None}),
    ("6c", t_malformed, [], {"refused": ["LEDGER_DEFECT"], "defects": None}),
    ("6d", t_truncate, [], {"refused": ["LEDGER_DEFECT"], "defects": None}),
    ("6e", t_edit_line5, [], {"refused": ["LEDGER_DEFECT"], "defects": ["ALTERED_RECORD line 5", "CHAIN_BROKEN line 6"]}),
    ("6f", t_none, ["--config", json.dumps({"per_case_requests": 30})], {"refused": ["INCOMPATIBLE_RUN: config"]}),
    ("6g", t_none, ["--authorization", "AUTH-OTHER"], {"refused": ["INCOMPATIBLE_RUN: authorization"]}),
    ("6h", t_none, ["--pin-override", json.dumps({"harness_r3.py": "0" * 64})], {"refused": ["INCOMPATIBLE_RUN: code_pins"]}),
    ("6i", t_remove_ledger, [], {"refused": ["ORPHAN_STORE"]}),
]


def fill_integrity_expectations(n_lines, last_line_len, raw1):
    """Defect texts that depend on the baseline ledger's own shape, derived here from its bytes (independent reader):
    the appended garbage becomes line n_lines; cutting 10 bytes off the last line (index n_lines - 1, newline
    included) leaves an unterminated tail of last_line_len - 9 bytes after line n_lines - 2."""
    for cid, _, _, want in INTEGRITY_CASES:
        if cid == "6a":
            want["defects"] = [f"MISSING_BODY {raw1}"]
        elif cid == "6b":
            want["defects"] = [f"ALTERED_BODY {raw1}"]
        elif cid == "6c":
            want["defects"] = [f"MALFORMED_RECORD line {n_lines}"]
        elif cid == "6d":
            want["defects"] = [f"TRUNCATED_TAIL {last_line_len - 9} bytes after line {n_lines - 2}"]


def clean_restart(ck, cid, stop_every, config, base):
    root = fresh_root()
    try:
        t0, session, statuses = 0.0, 1, []
        while True:
            rc, out = child(root, "--session", f"S{session}", "--t0", t0, "--stop-after", stop_every,
                            "--config", json.dumps(config))
            statuses.append(out["status"])
            recs, problems, _ = independent_ledger(root)
            if out["status"] != "STOPPED_CLEANLY" or session > 10:
                break
            t0, session = last_stop(recs), session + 1
        ck.eq(f"{cid} durable ledger intact across {session} fresh processes", problems, [])
        ck.eq(f"{cid} request URLs and dispatch times equal the uninterrupted run",
              ([s["url"] for s in starts(recs)], [s["t"] for s in starts(recs)]), (base["urls"], base["times"]))
        ck.eq(f"{cid} requests per session", [len(starts(recs, f"S{i}")) for i in range(1, session + 1)],
              base["per_session"])
        res = out["results"]["S14"]
        ck.eq(f"{cid} substantive results, plans and caps equal the uninterrupted run",
              {k: res[k] for k in ("final", "plan", "notion_a", "U_s", "determination", "concepts", "pages")},
              {k: base["results"][k] for k in ("final", "plan", "notion_a", "U_s", "determination", "concepts",
                                               "pages")})
        ck.eq(f"{cid} session statuses", statuses, base["statuses"])
        SUMMARY.append(f"  {cid:3} stop every {stop_every:2}, config {config}: {session} processes {statuses}; requests "
                       f"{len(starts(recs))}; URLs and times equal uninterrupted "
                       f"{([s['url'] for s in starts(recs)], [s['t'] for s in starts(recs)]) == (base['urls'], base['times'])}")
        plans = [r for r in recs if r["type"] == "plan"]
        ck.eq(f"{cid} each plan recorded once and never re-planned", [(p["step"], p["session"]) for p in plans],
              base["plans"])
    finally:
        shutil.rmtree(root)


def uninterrupted(config):
    root = fresh_root()
    try:
        rc, out = child(root, "--config", json.dumps(config))
        recs, _, _ = independent_ledger(root)
        return {"urls": [s["url"] for s in starts(recs)], "times": [s["t"] for s in starts(recs)],
                "results": out["results"]["S14"]}
    finally:
        shutil.rmtree(root)


def overwrite_probe(ck, mutant=None):
    root = fresh_root()
    try:
        rc, out = child(root, "--probe", "overwrite", mutant=mutant)
        ck.eq("OW an existing raw name with different bytes is refused and left unchanged",
              (out.get("outcome", "").split(":")[0] if out else None, out.get("file_unchanged") if out else None),
              ("REFUSED", True))
    finally:
        shutil.rmtree(root)


# ------------------------------------------------------------------------------------------------------------
def suite(ck, mutant_for=None, only=None):
    m = mutant_for or {}
    root, base = baseline(ck, keep=True)
    recs, _, data = independent_ledger(root)
    raw1 = page1_raw(recs)
    last_line_len = len(data.split(b"\n")[-2])
    shutil.rmtree(root)
    fill_integrity_expectations(len(recs), last_line_len, raw1)
    for cid, fault, exp in CRASH_CASES:
        if only is None or cid in only:
            crash_case(ck, cid, fault, exp, base, mutant=m.get(cid))
    for cid, tamper, args, want in INTEGRITY_CASES:
        if only is None or cid in only:
            integrity_case(ck, cid, tamper, args, want, mutant=m.get(cid))
    if only is None or "OW" in only:
        overwrite_probe(ck, mutant=m.get("OW"))
    if only is None or "CR" in only:
        # Hand-stated: stops after every 10 requests give sessions of 10, 10 and 9; the plans are recorded in
        # session 1 (step 1) and session 3 (step 2), because step 2 begins after request 23.
        full = dict(uninterrupted({}), per_session=[10, 10, 9],
                    statuses=["STOPPED_CLEANLY", "STOPPED_CLEANLY", "COMPLETED"],
                    plans=[("step1", "S1"), ("step2", "S3")])
        ck.eq("CR1 uninterrupted durable run matches the hand-stated URLs and times", (full["urls"], full["times"]),
              (S14_URLS, S14_TIMES))
        clean_restart(ck, "CR1", 10, {}, full)
        # Hand-stated: a 20-request per-case limit stops after the recent block and pages 1-19; stops every 7 give
        # 7, 7 and 6 requests; the third session reaches the limit and completes. No step-2 plan is formed (W absent).
        lim = dict(uninterrupted({"per_case_requests": 20}), per_session=[7, 7, 6],
                   statuses=["STOPPED_CLEANLY", "STOPPED_CLEANLY", "COMPLETED"], plans=[("step1", "S1")])
        ck.eq("CR2 limited uninterrupted run: 20 requests, then LIMIT",
              (lim["urls"], lim["times"], lim["results"]["pages"][P(20)]),
              (S14_URLS[:20], S14_TIMES[:20], "LIMIT: PER_CASE_REQUESTS"))
        clean_restart(ck, "CR2", 7, {"per_case_requests": 20}, lim)


CONTROLS = [   # (label, {case: mutant}, cases to run, intended check prefixes)
    ("NCD1 interrupted attempt recovered as zero bytes", {"1b": "zero_bytes"}, ["1b"],
     ["1b unknown preserved", "1b no completion or stop invented"]),
    ("NCD2 stop time invented for an unclosed session", {"1a": "invent_stop"}, ["1a"],
     ["1a reopening allowed; requests not permitted", "1a no request in session 2", "1a unknown preserved"]),
    ("NCD3 partial body promoted into evidence", {"2": "promote_partial"}, ["2"],
     ["2 page 2 state", "2 every session-1 file unchanged", "2 no completion or stop invented"]),
    ("NCD4 truncated ledger tail repaired", {"6d": "repair_ledger"}, ["6d"],
     ["6d no byte changed anywhere", "6d resumption refused"]),
    ("NCD5 body verification skipped", {"6b": "skip_verify"}, ["6b"], ["6b resumption refused"]),
    ("NCD6 binding check skipped", {"6f": "skip_binding"}, ["6f"], ["6f resumption refused"]),
    ("NCD7 promotion replaces an existing raw file", {"OW": "overwrite"}, ["OW"], ["OW an existing raw name"]),
]


def negative_controls():
    lines, ok = [], True
    for label, mut, cases, intended in CONTROLS:
        ck, exc = Checker(), None
        try:
            suite(ck, mutant_for=mut, only=cases)
        except Exception as e:                               # an exception is NOT accepted as detection
            exc = f"{type(e).__name__}: {e}"
        hits = [f for f in ck.failures if any(f.startswith(p) for p in intended)]
        good = exc is None and bool(hits)
        ok = ok and good
        lines.append(f"  {label}: {'caught on its intended check' if good else 'NOT CAUGHT AS INTENDED'} "
                     f"({len(hits)} intended, {len(ck.failures) - len(hits)} other; "
                     f"{'exception ' + exc if exc else 'no exception'}); first: {(hits or ck.failures or ['-'])[0][:110].rstrip()}")
    return lines, ok


def main():
    untouched = [p for p in ACTUAL_PATHS if os.path.exists(p)]
    ck = Checker()
    suite(ck)
    nc, nc_ok = negative_controls()
    left = [d for d in os.listdir(HERE) if d.startswith("tmp_storage_")]
    ck.eq("no temporary root left behind", left, [])
    ck.eq("actual run-artifact paths not created", [p for p in ACTUAL_PATHS if os.path.exists(p)], untouched)
    out = ["Durable research storage and recovery checks (synthetic only; network blocked; fresh child processes).",
           "Not collection, not a real preregistration, not analysis of any real issuer fact.",
           "Preserved artifacts verified byte-for-byte: " + ", ".join(f"{k} {v[:12]}" for k, v in PRESERVED.items()),
           "Cases (stated beforehand in STORAGE_PREPARATION_NOTE.md): C0 baseline; crash 1a, 1b, 2, 3, 4, 5;",
           "integrity 6a-6i; overwrite probe OW; clean restarts CR1 (stops every 10) and CR2 (20-request limit).", ""]
    out += ["Per-case results (durable records and reopening):"] + SUMMARY + [""]
    out += [f"Expectations checked: {ck.n}; not holding: {len(ck.failures)}"]
    out += [f"  NOT HOLDING {x}" for x in ck.failures]
    out += ["Negative controls (each must fail on its intended check, without an unrelated exception):"] + nc
    ok = not ck.failures and nc_ok
    out += ["", "Limits: fault injection kills the process with os._exit after its system calls returned; it does not",
            "simulate OS crashes or power loss, reordered or torn writes, F_FULLFSYNC semantics, network filesystems",
            "or concurrent writers. These checks demonstrate the stated ordering and recovery rules on one local",
            "filesystem only.", "",
            "All expectations hold and every negative control is caught as intended." if ok else "CHECKS DO NOT HOLD."]
    sys.stdout.write("\n".join(out) + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
