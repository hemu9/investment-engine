"""Checks for the research-only manifest, facts and report writers (synthetic only; network blocked).

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/writers_checks.py
Synthetic runs are built in temporary roots (durable ledgers and raw stores via storage_r2 and harness_r3, plus
fresh-process interrupted runs via the unchanged storage_driver_r2.py). The writers then render them. Assertions
are hand-stated from the fixtures and read the generated files independently (JSON and text parsing here, file
hashes, the ledger bytes); they do not rely on the writers' own return values. Every check works on a fresh copy of
a prepared root. All temporary roots are removed; nothing is written at the real run locations.
"""
import copy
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
PRESERVED = {   # storage revision 2, its checks and outputs, saved diffs, the storage reproduction, both notes
    "storage_r2.py": "348630026e445a0664ca42f2fbba63f7e2bce2a123864679e856c7a5c8d3d6bc",
    "storage_driver_r2.py": "e2ee9bbd3d23ad441a4d0459797c40e671c61cff09a8bb28fe46051838bf1b70",
    "storage_checks_r2.py": "cb2df2f861c447deec87d48c406288ce579b347a40be91ae1e0ad5cdfd104f50",
    "output_storage_r2.txt": "cc31e346ce30960865ece71425edcb90bd812c8ea7d60989f60ab966702c86f5",
    "storage_r1_to_r2.diff": "b91ffe545c0312f9fa4b41e22d4b9d823b637bfdb5b96d93f559159b76617877",
    "storage_driver_r1_to_r2.diff": "3f0a1ada96e27be47e6fb8bcfded5c5c3aacc5eb268b40e76a793a73122aa6bf",
    "reproduce_storage_r1.py": "a8f03f198f6debe051cd0bda5f6f5053e9a3797887bcb80dbafa81272ec824f1",
    "output_reproduce_storage_r1.txt": "bfde321cac16f022413f156bbf8d23355b282f7a409ce48f1361f1c277cd0f1f",
    "STORAGE_PREPARATION_NOTE.md": "a628edb25d968d720603b787734b82d87d0d829e2f40ce6a2b519622b74efba8",
    "WRITERS_PREPARATION_NOTE.md": "41f295509d6e8ff0168240978f82c01e0a095669f89498b300a906d8157ba8e5",
}
for _n, _w in PRESERVED.items():
    with open(os.path.join(HERE, _n), "rb") as _f:
        if hashlib.sha256(_f.read()).hexdigest() != _w:
            raise SystemExit(f"preserved artifact {_n} changed")
sys.path.insert(0, HERE)
import storage_checks_r2 as SC2  # noqa: E402  (verifies every earlier storage and harness artifact byte-for-byte)
import slice_fixtures_r2 as FX2  # noqa: E402
import slice_fixtures_r3 as FX3  # noqa: E402
import harness_r3 as H3  # noqa: E402
import storage_r2 as ST2  # noqa: E402
import writers as W  # noqa: E402

for _m in (SC2, FX2, FX3, H3, ST2, W):
    assert os.path.dirname(os.path.abspath(_m.__file__)) == HERE, _m.__file__

ARTS = ("manifest.json", "facts.jsonl", "report.md", "artifacts.complete.json")
OUT_REL = os.path.join("diagnostics", "comparison_metadata_snapshot")
REAL = [os.path.join(REPO, OUT_REL, n) for n in ("preregistration.json", "manifest.json", "ledger.jsonl",
                                                  "facts.jsonl", "report.md")] + \
    [os.path.join(REPO, "data", "comparison_metadata_snapshot")]


class Checker:
    def __init__(self):
        self.n, self.failures = 0, []

    def eq(self, name, actual, expected):
        self.n += 1
        if actual != expected:
            self.failures.append(f"{name}: got {actual!r}, expected {expected!r}")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def tmp():
    return tempfile.mkdtemp(prefix="tmp_writers_", dir=HERE)


# ------------------------------------------------------------------------------------------------------------
# Synthetic inputs. NUM's body is written by hand so that its exact numeric text is known.
NUM_BODY = (b'{"cik":201,"taxonomy":"us-gaap","tag":"Revenues","units":{"USD":['
            b'{"start":"2025-01-01","end":"2025-12-31","val":100.10,"accn":"201-A1","form":"10-K",'
            b'"filed":"2026-02-10","fy":2025,"fp":"FY"},'
            b'{"start":"2025-01-01","end":"2025-12-31","val":100.10,"accn":"201-A1","form":"10-K",'
            b'"filed":"2026-02-10","fy":2025,"fp":"FY"},'
            b'{"start":"2024-01-01","end":"2024-12-31","val":12345678901234567890,"accn":"201-A1","form":"10-K",'
            b'"filed":"2026-02-10","fy":2025,"fp":"FY"},'
            b'{"start":"2025-10-01","end":"2025-12-31","val":1E3,"accn":"201-A1","form":"10-K","filed":"2026-02-10"},'
            b'{"start":"2023-01-01","end":"2023-12-31","val":NaN,"accn":"201-A1","form":"10-K","filed":"2026-02-10"}'
            b']}}')
NUM_TEXTS = ["100.10", "100.10", "12345678901234567890", "1E3", None]
NUM_PRIMARY = ["CANDIDATE_SUPPORT", "CANDIDATE_SUPPORT", "CANDIDATE_SUPPORT", "OUTSIDE_DEFINITION",
               "POTENTIAL_BLOCKER"]
ORDER = ["S01", "S03", "LS4", "M1", "M3", "S10", "S11", "S15", "S14", "NUM", "RU", "RR"]
FINALS = {"S01": ("E_SELECTED", "2025-12-31", "CONFIRMED"), "S03": ("SELECTION_UNRESOLVED", None, "LATE_EVIDENCE_CHANGE"),
          "LS4": ("E_SELECTED", "2025-12-31", "CONFIRMED"), "M1": ("E_SELECTED", "2025-12-31", "CONFIRMED"),
          "M3": ("E_SELECTED", "2025-12-31", "CONFIRMED"),
          "S10": ("SELECTION_UNRESOLVED", None, "REMAINED_UNRESOLVED"),
          "S11": ("SELECTION_UNRESOLVED", None, "REMAINED_UNRESOLVED"), "S15": ("E_SELECTED", "2025-12-31", "CONFIRMED"),
          "S14": ("E_SELECTED", "2025-12-31", "CONFIRMED"), "NUM": ("E_SELECTED", "2025-12-31", "CONFIRMED"),
          "RU": ("E_SELECTED", "2025-12-31", "CONFIRMED"), "RR": ("SELECTION_UNRESOLVED", None, "REMAINED_UNRESOLVED")}
# Rows per case (array elements of every parsed revenue response), hand-counted from the fixtures.
ROWS = {"S01": 3, "S03": 1, "LS4": 1, "M1": 1, "M3": 1, "S10": 1, "S11": 1, "S15": 1, "S14": 1, "NUM": 5, "RU": 1,
        "RR": 0}


def pick(seq, cid):
    return next(s for s in seq if s["id"].split()[0] == cid or s["cases"][0]["name"] == cid)


def main_inputs(root):
    """Cases in ORDER, merged transport specs, and the synthetic reuse input (written under root/reuse)."""
    cases, specs = [], {}
    for cid, seq in (("S01", FX2.scenarios()), ("S03", FX2.scenarios()), ("LS4", FX2.listing_cases()),
                     ("M1", FX3.membership_cases()), ("M3", FX3.filed_only_cases()), ("S10", FX2.scenarios()),
                     ("S11", FX2.scenarios()), ("S15", FX2.scenarios()), ("S14", FX2.scenarios())):
        sc = pick(seq, cid)
        cases += sc["cases"]
        specs.update(sc["specs"])
    c, s = FX2.case("NUM", 201, [FX2.L("201-A1", "2026-02-10")], rev=None, rfc=None)
    s[FX2.curl(201, FX2.REV)] = [("ok", NUM_BODY)]
    cases.append(c)
    specs.update(s)
    ru, ru_specs = FX2.case("RU", 202, [FX2.L("202-A1", "2026-02-10")], rev=[FX2.F(*FX2.FY25, 7, "202-A1", "2026-02-10")],
                            rfc=None)
    rr, rr_specs = FX2.case("RR", 203, [FX2.L("203-A1", "2026-02-10")], rev=[FX2.F(*FX2.FY25, 9, "203-A1", "2026-02-10")],
                            rfc=None)
    cases += [ru, rr]
    specs[FX2.surl(203)] = rr_specs[FX2.surl(203)]          # RR's submissions record and 404 concept are fresh
    os.makedirs(os.path.join(root, "reuse", "raw"))
    bodies = {FX2.surl(202): ru_specs[FX2.surl(202)][0][1], FX2.curl(202, FX2.REV): ru_specs[FX2.curl(202, FX2.REV)][0][1],
              FX2.curl(203, FX2.REV): rr_specs[FX2.curl(203, FX2.REV)][0][1]}
    entries = []
    for i, (url, kind, status) in enumerate(((FX2.surl(202), "submissions", 200),
                                             (FX2.curl(202, FX2.REV), "companyconcept", 200),
                                             (FX2.curl(202, FX2.RFC), "companyconcept", 404),
                                             (FX2.curl(203, FX2.REV), "companyconcept", 200))):
        body = bodies.get(url)
        if body is not None:
            with open(os.path.join(root, "reuse", "raw", f"b{i}.json"), "wb") as f:
                f.write(body)
        entries.append({"bytes": len(body) if body else None, "cik": 202 if "202" in url else 203, "concept": None,
                        "http_status": status, "kind": kind, "local_path": f"raw/b{i}.json" if body else None,
                        "note": "attempt 1", "retrieved_at": f"2026-10-11T01:00:0{i}+00:00",
                        "sha256": sha(body) if body else None, "ticker": "SYN", "url": url})
    with open(os.path.join(root, "reuse", "raw", "b3.json"), "ab") as f:
        f.write(b" ")                                        # RR's frozen body no longer matches: REUSE_REFUSED
    man = json.dumps({"entries": entries}, sort_keys=True).encode()
    with open(os.path.join(root, "reuse", "manifest.json"), "wb") as f:
        f.write(man)
    ri = {"manifest_rel": os.path.join("reuse", "manifest.json"), "manifest_sha256": sha(man), "entries": entries,
          "reuse_root_rel": "reuse"}
    with open(os.path.join(root, "reuse", "reuse_input.json"), "w") as f:
        json.dump(ri, f, sort_keys=True)
    return cases, specs, ri


def reuse_input_abs(root, ri):
    return {"manifest_path": os.path.join(root, ri["manifest_rel"]), "manifest_sha256": ri["manifest_sha256"],
            "entries": ri["entries"], "root": os.path.join(root, ri["reuse_root_rel"])}


def make_run(root, cases, specs, *, config=None, ri=None, stop_every=None, harness_pin=None):
    override = config or {}
    import synthetic_chain as CAMP             # 2026-11-02: REPO-relative pins, verified at render (pins.check_code)
    pins = CAMP.code_pins()
    if harness_pin:
        pins["diagnostics/comparison_metadata_snapshot/harness_r3.py"] = harness_pin
    binding = {"run_id": "RUN-SYNTHETIC-W", "authorization": "AUTH-SYNTHETIC", "config": dict(H3.D6_CONFIG, **override),
               "T": H3.T.isoformat(), "cases": [[c["name"], c["cik"]] for c in cases], "code_pins": pins,
               "input_pins": dict({"fixtures": "synthetic"}, **({"reuse_manifest_sha256": ri["manifest_sha256"]} if ri else {}))}
    t0, n = 0.0, 1
    while True:
        opened = ST2.open_run(root, binding, H3.accounting, f"S{n}")
        assert opened["ok"], opened
        reuse = {}
        if ri:
            a = reuse_input_abs(root, ri)
            reuse = H3.verify_reuse(a["manifest_path"], a["manifest_sha256"], a["entries"], a["root"])
        r = H3.Run(cases, H3.Transport(specs), opened["ledger"], opened["store"], session=f"S{n}",
                   authorization=binding["authorization"], t0=t0, config=override, reuse=reuse,
                   stop_after_requests=stop_every).run()
        if r.status != "STOPPED_CLEANLY":
            return
        t0, n = [e["t"] for e in opened["ledger"] if e["type"] == "session_stop"][-1], n + 1


def prepare(base):
    roots = {}
    for key, stop in (("MAIN1", None), ("MAIN2", 20)):
        root = os.path.join(base, key)
        os.makedirs(root)
        cases, specs, ri = main_inputs(root)
        make_run(root, cases, specs, ri=ri, stop_every=stop)
        roots[key] = root
    lim = pick(FX2.limit_scenarios(), "L1")
    root = os.path.join(base, "LIM")
    os.makedirs(root)
    make_run(root, lim["cases"], lim["specs"], config=lim["config"])
    roots["LIM"] = root
    s01 = pick(FX2.scenarios(), "S01")
    root = os.path.join(base, "PINX")
    os.makedirs(root)
    make_run(root, s01["cases"], s01["specs"], harness_pin="0" * 64)
    roots["PINX"] = root
    for key, fault in (("INTP", "store:partial:3"), ("INTU", "store:after_promote:3")):
        root = os.path.join(base, key)
        os.makedirs(root)
        subprocess.run([sys.executable, "-I", SC2.DRIVER_R2, "--root", root, "--fault", fault], capture_output=True,
                       timeout=120)
        roots[key] = root
    return roots


def copy_root(roots, key):
    d = tmp()
    dst = os.path.join(d, key)
    shutil.copytree(roots[key], dst)
    return d, dst


def ri_of(root):
    p = os.path.join(root, "reuse", "reuse_input.json")
    if not os.path.isfile(p):
        return None
    with open(p) as f:
        return reuse_input_abs(root, json.load(f))


def render_write(root):
    return W.write_artifacts(root, W.render(root, ri_of(root)))


def read_out(root):
    d = os.path.join(root, OUT_REL)
    out = {}
    for n in ARTS:
        p = os.path.join(d, n)
        if os.path.isfile(p):
            with open(p, "rb") as f:
                out[n] = f.read()
    return out


def source_snapshot(root):
    snap = {}
    for dp, _, files in os.walk(root):
        for f in files:
            if f in ARTS or ".partial." in f:
                continue
            with open(os.path.join(dp, f), "rb") as fh:
                snap[os.path.relpath(os.path.join(dp, f), root)] = sha(fh.read())
    return snap


def independent_completeness(root):
    out = read_out(root)
    if "artifacts.complete.json" not in out:
        return "INCOMPLETE"
    mk = json.loads(out["artifacts.complete.json"])
    ok = all(n in out and sha(out[n]) == h for n, h in mk["artifacts"].items())
    return "COMPLETE" if ok else "INCOMPLETE"


def ledger_records(root):
    with open(os.path.join(root, OUT_REL, "ledger.jsonl"), "rb") as f:
        return [json.loads(x) for x in f.read().split(b"\n") if x]


# ------------------------------------------------------------------------------------------------------------
def check_main(ck, roots, label="A"):
    d, root = copy_root(roots, "MAIN1")
    try:
        before = source_snapshot(root)
        res = render_write(root)
        out = read_out(root)
        man, rep = json.loads(out["manifest.json"]), out["report.md"].decode()
        facts = [json.loads(x) for x in out["facts.jsonl"].decode().splitlines()]
        recs = ledger_records(root)
        ck.eq(f"{label} written; set complete (independent); source unchanged",
              (res["written"], independent_completeness(root), source_snapshot(root) == before),
              (list(ARTS), "COMPLETE", True))
        ck.eq(f"{label} MAN case order", [c["case"] for c in man["cases"]], ORDER)
        ck.eq(f"{label} REP case order", [ln[4:].split(" ")[0] for ln in rep.splitlines() if ln.startswith("### ")], ORDER)
        ck.eq(f"{label} MAN known requests equal the ledger's attempt starts",
              man["accounting"]["known"]["aggregate_requests"], sum(1 for r in recs if r["type"] == "attempt_start"))
        ck.eq(f"{label} MAN run completeness and permission", (man["run_completeness"], man["accounting"]["permits_requests"]),
              ({"status": "COMPLETE_RUN", "reasons": []}, True))
        ck.eq(f"{label} MAN timing note", man["timing_note"], W.TIMING_NOTE)
        items = {(c["case"], i.get("name") or i.get("concept") or "sub"): i for c in man["cases"] for i in c["items"]}
        g = lambda case, key: items[(case, key)]  # noqa: E731
        rfc = "us-gaap:" + FX2.RFC
        ck.eq(f"{label} MAN S10 failed concept: UNAVAILABLE after three 503s",
              (g("S10", rfc)["state"], [a["outcome"] for a in g("S10", rfc)["attempts"]]),
              ("UNAVAILABLE", ["503", "503", "503"]))
        ck.eq(f"{label} MAN S11 unparseable concept", (g("S11", rfc)["state"], g("S11", rfc)["reason"],
                                                       len(g("S11", rfc)["attempts"])), ("UNPARSEABLE", "INVALID_JSON", 1))
        p15 = lambda i: FX2.pname(15, i)  # noqa: E731
        ck.eq(f"{label} MAN S15 page states and attempts",
              [(g("S15", p15(i))["state"], len(g("S15", p15(i))["attempts"])) for i in (1, 2, 3, 6)],
              [("PARSED", 3), ("UNAVAILABLE", 3), ("UNAVAILABLE", 1), ("UNPARSEABLE", 1)])
        p14 = lambda i: FX2.pname(14, i)  # noqa: E731
        ck.eq(f"{label} MAN S14 caps and allocation",
              (g("S14", p14(21))["allocation"], g("S14", p14(21))["state"], g("S14", p14(27))["allocation"],
               g("S14", p14(27))["state"], g("S14", p14(27))["attempts"]),
              ({"step1": "CAP", "step2": ["PLANNED", 1]}, "PARSED", {"step1": "CAP", "step2": "CAP"}, "CAP", []))
        ru = g("RU", rfc)
        ck.eq(f"{label} MAN RU recorded bodyless 404 reused, no attempt",
              (ru["origin"], ru["state"], ru["reuse"]["verified_reason"], ru["reuse"]["frozen_entry"]["local_path"],
               ru["attempts"]), ("reused", "NO_SUCH_CONCEPT", "REUSED_404_NO_BODY", None, []))
        ck.eq(f"{label} MAN RU verified reuse of bodies", (g("RU", "sub")["origin"], g("RU", "sub")["reuse"]["verified_state"],
                                                          g("RU", "us-gaap:Revenues")["state"]),
              ("reused", "REUSED_BODY", "PARSED"))
        rr = g("RR", "us-gaap:Revenues")
        ck.eq(f"{label} MAN RR refused reuse, no fresh substitution",
              (rr["state"], rr["reuse"]["verified_reason"], rr["attempts"]), ("REUSE_REFUSED", "HASH_MISMATCH", []))
        # facts
        by_case = {}
        for f in facts:
            by_case.setdefault(f["case"], []).append(f)
        ck.eq(f"{label} FACT rows per case (no invented or dropped rows)",
              {k: len(by_case.get(k, [])) for k in ORDER}, ROWS)
        num = by_case.get("NUM", [])
        ck.eq(f"{label} FACT NUM rows and exact value text", ([f["index"] for f in num], [f["value_text"] for f in num]),
              ([0, 1, 2, 3, 4], NUM_TEXTS))
        ck.eq(f"{label} FACT NUM fields keep exact JSON text",
              [f["fields"].get("val") for f in num] + [num[0]["fields"].get("fy") if num else None],
              [{"json_number": "100.10"}, {"json_number": "100.10"}, {"json_number": "12345678901234567890"},
               {"json_number": "1E3"}, {"json_constant": "NaN"}, {"json_number": "2025"}])
        ck.eq(f"{label} FACT NUM value text appears literally in the fixture body",
              all(f'"val":{t}'.encode() in NUM_BODY for t in NUM_TEXTS if t), True)
        ck.eq(f"{label} FACT NUM classification and reasons", ([f["pass2"]["primary"] for f in num],
                                                               "VALUE_REFUSED:NON_FINITE_VALUE" in (num[4]["pass2"]["reasons"]
                                                                                                    if len(num) > 4 else [])),
              (NUM_PRIMARY, True))
        end = next(r for r in recs if r["type"] == "attempt_end" and r["url"] == FX2.curl(201, FX2.REV))
        ck.eq(f"{label} FACT NUM provenance", [(f["source"].get("response_sha256"), f["source"].get("raw"),
                                                f["source"].get("delivered_by")) for f in num],
              [(sha(NUM_BODY), end["raw"], {"session": end["session"], "attempt": end["attempt"]})] * 5)
        ck.eq(f"{label} FACT RU provenance from the frozen reuse entry",
              [(f["source"].get("origin"), f["source"].get("response_sha256")) for f in by_case.get("RU", [])],
              [("reused", next(e["sha256"] for e in json.loads(open(os.path.join(root, "reuse", "manifest.json")).read())
                               ["entries"] if e["url"] == FX2.curl(202, FX2.REV)))])
        # report
        want = [
            "### S01 (CIK 1)", "- Final selection: ESTABLISHED E = 2025-12-31 (CONFIRMED)",
            "- Pass 1: E_SELECTED; E 2025-12-31", "- Pass 2: E_SELECTED; E 2025-12-31",
            "- Final selection: GAP: SELECTION_UNRESOLVED (LATE_EVIDENCE_CHANGE); provisional candidate only: None",
            "- U_s membership UNRESOLVED 84-A1: ['CONFLICTING_LISTINGS']",
            "- U_s membership UNRESOLVED 101-Q1: ['AVAILABILITY_UNRESOLVED@2026-09-30']",
            "- U_s determination: INCOMPLETE ['UNRESOLVED_MEMBERSHIP:1']",
            "- Metadata enumeration, notion (a): COMPLETE",
            "FILED_ONLY support; NO LISTING CROSS-CHECK: submissions record UNUSABLE_IDENTITY (MISMATCHED_CIK)",
            "- New requests permitted under this authorization: yes", "- Run completeness: COMPLETE_RUN []",
            "- Orphan bodies: none", "MISSING_PERIOD_IDENTITY NOT_ASSESSED: CAPABILITY_ABSENT",
            "- Validation: all NOT_ASSESSED_PREREQUISITE; snapshot not validated"]
        ck.eq(f"{label} REP distinctions present", [w for w in want if w not in rep], [])
        ck.eq(f"{label} REP K(E, T) unestablished on every case", rep.count("- K(E, T): GAP: K_COVERAGE_UNESTABLISHED"), 12)
        ck.eq(f"{label} REP no eligibility, classification, PASS/FAIL or absence wording",
              [w for w in (" PASS", " FAIL", "eligib", "excluded", "no candidate", "absent") if w in rep], [])
        return out
    finally:
        shutil.rmtree(d)


def strip_sessions(obj):
    """Removes session-scoped history only: session IDs, and the per-session list of reuse events (each session that
    re-uses an item records one), which is collapsed to its distinct values. Everything else is compared."""
    if isinstance(obj, dict):
        out = {k: strip_sessions(v) for k, v in obj.items() if k != "session"}
        if "verified_state" in out and isinstance(out.get("recorded"), list):
            out["recorded"] = sorted({json.dumps(x, sort_keys=True) for x in out["recorded"]})
        return out
    if isinstance(obj, list):
        return [strip_sessions(v) for v in obj]
    return obj


def check_resumed(ck, roots, a_out):
    d, root = copy_root(roots, "MAIN2")
    try:
        render_write(root)
        b = read_out(root)
        recs = ledger_records(root)
        ck.eq("B resumed run used several closed sessions",
              len([r for r in recs if r["type"] == "session_stop"]) > 1 and
              json.loads(b["manifest.json"])["run_completeness"]["status"] == "COMPLETE_RUN", True)
        ma, mb = json.loads(a_out["manifest.json"]), json.loads(b["manifest.json"])
        ck.eq("B manifest cases equal the completed run's, apart from session IDs",
              strip_sessions(mb["cases"]) == strip_sessions(ma["cases"]), True)
        fa = [strip_sessions(json.loads(x)) for x in a_out["facts.jsonl"].decode().splitlines()]
        fb = [strip_sessions(json.loads(x)) for x in b["facts.jsonl"].decode().splitlines()]
        ck.eq("B facts equal the completed run's, apart from session IDs", fb == fa, True)
        cut = lambda t: t.decode().split("## Cases (binding order)")[1]  # noqa: E731
        ck.eq("B report case sections byte-identical to the completed run's", cut(b["report.md"]) == cut(a_out["report.md"]),
              True)
    finally:
        shutil.rmtree(d)


def check_limits_and_interrupts(ck, roots):
    d, root = copy_root(roots, "LIM")
    try:
        render_write(root)
        out = read_out(root)
        man, rep = json.loads(out["manifest.json"]), out["report.md"].decode()
        l1 = next(c for c in man["cases"] if c["case"] == "L1")
        st = {i.get("name") or i.get("concept") or "sub": i for i in l1["items"]}
        ck.eq("C limit states and recorded stops", (st[FX2.pname(21, 3)]["state"], st[FX2.pname(21, 3)]["recorded_stops"][0]["reason"],
                                                    st["us-gaap:Revenues"]["state"], man["run_completeness"]["status"]),
              ("LIMIT: PER_CASE_REQUESTS", "LIMIT: PER_CASE_REQUESTS", "LIMIT: PER_CASE_REQUESTS", "STOPPED_BY_LIMITS"))
        ck.eq("C report shows limited items", "'LIMIT: PER_CASE_REQUESTS')" in rep and "STOPPED_BY_LIMITS" in rep, True)
    finally:
        shutil.rmtree(d)
    s14 = pick(FX2.scenarios(), "S14")
    p2 = FX2.purl(FX2.pname(14, 2))
    body = s14["specs"][p2][0][1]
    for key, kind, orphan_sha in (("INTP", "PARTIAL_BODY", sha(body[: len(body) // 2])), ("INTU", "UNREFERENCED_RAW", sha(body))):
        d, root = copy_root(roots, key)
        try:
            before = source_snapshot(root)
            render_write(root)
            out = read_out(root)
            man, rep = json.loads(out["manifest.json"]), out["report.md"].decode()
            items = {i.get("name"): i for i in man["cases"][0]["items"]}
            pg2 = items[FX2.pname(14, 2)]
            ck.eq(f"D {key} unknown accounting kept; no request permitted",
                  (len(man["accounting"]["unknown_bytes"]), man["accounting"]["unknown_elapsed"],
                   man["accounting"]["permits_requests"]), (1, ["session S1: no session_stop"], False))
            ck.eq(f"D {key} run completeness", man["run_completeness"],
                  {"status": "INCOMPLETE_RUN", "reasons": ["UNCLOSED_SESSIONS:1", "UNKNOWN_ATTEMPT_BYTES:1",
                                                           "UNFINISHED_ITEMS:21"]})
            ck.eq(f"D {key} interrupted attempt shown without completion",
                  (pg2["state"], [a["completion"] for a in pg2["attempts"]]), ("INTERRUPTED_ATTEMPT", ["NO_ATTEMPT_END"]))
            ck.eq(f"D {key} orphan retained as an unusable observation",
                  [(o["kind"], o["sha256"], o["use"]) for o in man["orphans"]], [(kind, orphan_sha, "PRESERVED_NOT_EVIDENCE")])
            ck.eq(f"D {key} no fact row invented", out["facts.jsonl"], b"")
            ck.eq(f"REP D {key} unknowns and orphan in the report",
                  [w for w in ("- UNKNOWN attempt bytes: 1", "- New requests permitted under this authorization: NO",
                               f"- Orphan {kind}", "INCOMPLETE_RUN", "INTERRUPTED_ATTEMPT") if w not in rep], [])
            ck.eq(f"D {key} source unchanged by rendering", source_snapshot(root) == before, True)
        finally:
            shutil.rmtree(d)


def check_refusals(ck, roots):
    d, root = copy_root(roots, "MAIN1")
    try:
        before = os.listdir(os.path.join(root, OUT_REL))
        res = W.write_artifacts(root, W.render(root, None))
        ck.eq("F missing reuse input refused, nothing written", (res["refused"], os.listdir(os.path.join(root, OUT_REL))),
              (["REUSE_INPUT_MISSING"], before))
    finally:
        shutil.rmtree(d)
    d, root = copy_root(roots, "PINX")
    try:
        before = os.listdir(os.path.join(root, OUT_REL))
        res = render_write(root)
        ck.eq("F code-pin mismatch refused, nothing written", (res["refused"], os.listdir(os.path.join(root, OUT_REL))),
              (["BINDING_CODE_MISMATCH CODE_PIN_MISMATCH diagnostics/comparison_metadata_snapshot/harness_r3.py"], before))
    finally:
        shutil.rmtree(d)


def wdriver(root, *args):
    p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "writers_driver.py"), "--root", root] + list(args),
                       capture_output=True, text=True, timeout=120)
    return p.returncode, (json.loads(p.stdout) if p.stdout.strip() else None)


def check_output_safety(ck, roots, a_out, mutant=None):
    m = mutant or {}
    # G1/G2 identical outputs verified and reused; G3 determinism across a copied root.
    d, root = copy_root(roots, "MAIN1")
    try:
        render_write(root)
        files = set(os.listdir(os.path.join(root, OUT_REL)))
        res = render_write(root)
        ck.eq("G2 identical outputs verified and reused, nothing new",
              (res["status"], res["reused"], set(os.listdir(os.path.join(root, OUT_REL))) == files),
              ("VERIFIED_IDENTICAL", list(ARTS), True))
        ck.eq("G3 rendering is deterministic", read_out(root), a_out)
    finally:
        shutil.rmtree(d)
    # 2026-11-02: rendered_by names every repository module loaded by the rendering process, so a render through
    # writers_driver.py (a fresh process) is compared with a reference rendered through the same entry point.
    d, root = copy_root(roots, "MAIN1")
    try:
        wdriver(root)
        d_out = read_out(root)
    finally:
        shutil.rmtree(d)
    # G5 killed after two artifacts: no marker, not complete; a rerun completes it.
    d, root = copy_root(roots, "MAIN1")
    try:
        rc, _ = wdriver(root, "--fault", "writer:after_artifact:2", *(["--mutant", m["G5"]] if m.get("G5") else []))
        present = sorted(n for n in ARTS if os.path.isfile(os.path.join(root, OUT_REL, n)))
        ck.eq("G5 no marker before every artifact is in place; set incomplete",
              (rc, present, independent_completeness(root)), (77, ["facts.jsonl", "manifest.json"], "INCOMPLETE"))
        rc, res = wdriver(root)
        ck.eq("G5 rerun reuses finished artifacts and completes the set",
              (rc, res["reused"], res["written"], independent_completeness(root), read_out(root) == d_out),
              (0, ["manifest.json", "facts.jsonl"], ["report.md", "artifacts.complete.json"], "COMPLETE", True))
    finally:
        shutil.rmtree(d)
    # G6 killed during the first partial write: the partial stays as residue; never presented.
    d, root = copy_root(roots, "MAIN1")
    try:
        rc, _ = wdriver(root, "--fault", "writer:partial:1")
        part = os.path.join(root, OUT_REL, "manifest.json.partial.1")
        with open(part, "rb") as f:
            pb = f.read()
        ck.eq("G6 partial holds the first half only; no artifact presented",
              (rc, pb == d_out["manifest.json"][: len(d_out["manifest.json"]) // 2],
               [n for n in ARTS if os.path.isfile(os.path.join(root, OUT_REL, n))]), (77, True, []))
        rc, res = wdriver(root)
        with open(part, "rb") as f:
            unchanged = f.read() == pb
        ck.eq("G6 rerun completes; residue reported and left unchanged",
              (res["residue"], unchanged, independent_completeness(root), read_out(root) == d_out),
              (["manifest.json.partial.1"], True, "COMPLETE", True))
    finally:
        shutil.rmtree(d)
    # G7 an existing differing artifact is refused; nothing written.
    d, root = copy_root(roots, "MAIN1")
    try:
        with open(os.path.join(root, OUT_REL, "manifest.json"), "wb") as f:
            f.write(b"a different earlier manifest\n")
        before = {n: sha(open(os.path.join(root, OUT_REL, n), "rb").read()) for n in os.listdir(os.path.join(root, OUT_REL))}
        res = render_write(root)
        after = {n: sha(open(os.path.join(root, OUT_REL, n), "rb").read()) for n in os.listdir(os.path.join(root, OUT_REL))}
        ck.eq("G7 differing artifact refused; every file unchanged and nothing added",
              (res["refused"], after), (["ARTIFACT_DIFFERS manifest.json"], before))
    finally:
        shutil.rmtree(d)


# ------------------------------------------------------------------------------------------------------------
def patch(name, fn):
    orig = getattr(W, name)
    setattr(W, name, fn(orig))
    return lambda: setattr(W, name, orig)


def durable_render_ledger(o):
    def f(frozen):
        root = frozen["raw_dir"]
        for _ in range(4):                                   # <root>/data/comparison_metadata_snapshot/raw/<run_id>
            root = os.path.dirname(root)
        path = os.path.join(root, OUT_REL, "ledger.jsonl")
        recs, _, last = ST2.read_ledger(path)
        return ST2.DurableLedger(path, recs, last, frozen["binding"]["authorization"])
    return f


def overwrite_promote(o):
    def f(part, final):
        shutil.copyfile(part, final)
        return True
    return f


CONTROLS = [   # (label, [(function, mutant)], subprocess mutants, check groups, intended prefixes)
    ("NCW1 report omits unresolved membership", [("render_membership_lines", lambda o: lambda res: o(res)[:1])], {},
     ["A"], ["A REP distinctions present"]),
    ("NCW2 report omits unknown accounting", [("render_accounting_lines", lambda o: lambda man: o(man)[:1])], {},
     ["D"], ["REP D INTP unknowns", "REP D INTU unknowns"]),
    ("NCW3 numeric text converted through float",
     [("json_value", lambda o: lambda v: float(v) if isinstance(v, W.JsonNumberToken) else o(v))], {}, ["A"],
     ["A FACT NUM fields keep exact JSON text"]),
    ("NCW4 duplicate rows dropped",
     [("facts_rows", lambda o: lambda fr, run: [r for i, r in enumerate(o(fr, run))
                                               if r not in o(fr, run)[:i] and not (r["case"] == "NUM" and r["index"] == 1)])],
     {}, ["A"], ["A FACT NUM rows", "A FACT rows per case"]),
    ("NCW5 row provenance dropped",
     [("row_source", lambda o: lambda fr, run, c, t: {k: v for k, v in o(fr, run, c, t).items()
                                                      if k not in ("response_sha256", "delivered_by", "raw")})], {},
     ["A"], ["A FACT NUM provenance", "A FACT RU provenance"]),
    ("NCW6 differing artifact replaced", [("compare_existing", lambda o: lambda d, c: []),
                                          ("promote_artifact", overwrite_promote)], {}, ["G"],
     ["G7 differing artifact refused"]),
    ("NCW7 completion marker written first", [], {"G5": "marker_first"}, ["G"], ["G5 no marker"]),
    ("NCW8 rendering through the durable source ledger", [("render_ledger", durable_render_ledger)], {}, ["A"],
     ["A written; set complete (independent); source unchanged"]),
]


def run_groups(ck, roots, groups, a_out, mutant=None):
    if "A" in groups:
        check_main(ck, roots)
    if "D" in groups:
        check_limits_and_interrupts(ck, roots)
    if "G" in groups:
        check_output_safety(ck, roots, a_out, mutant)


def negative_controls(roots, a_out):
    lines, ok = [], True
    for label, patches, sub, groups, intended in CONTROLS:
        ck, exc = Checker(), None
        undo = [patch(n, f) for n, f in patches]
        try:
            run_groups(ck, roots, groups, a_out, mutant=sub)
        except Exception as e:                               # an exception is NOT accepted as detection
            exc = f"{type(e).__name__}: {e}"
        finally:
            for u in undo:
                u()
        hits = [f for f in ck.failures if any(f.startswith(p) for p in intended)]
        good = exc is None and bool(hits)
        ok = ok and good
        lines.append(f"  {label}: {'caught on its intended check' if good else 'NOT CAUGHT AS INTENDED'} "
                     f"({len(hits)} intended, {len(ck.failures) - len(hits)} other; "
                     f"{'exception ' + exc[:80] if exc else 'no exception'}); first: "
                     f"{(hits or ck.failures or ['-'])[0][:100].rstrip()}")
    return lines, ok


def main():
    real_before = [p for p in REAL if os.path.exists(p)]
    base = tmp()
    ck = Checker()
    try:
        roots = prepare(base)
        a_out = check_main(ck, roots)
        check_resumed(ck, roots, a_out)
        check_limits_and_interrupts(ck, roots)
        check_refusals(ck, roots)
        check_output_safety(ck, roots, a_out)
        nc, nc_ok = negative_controls(roots, a_out)
        sample = a_out["report.md"].decode().split("### LS4")[1].split("### M1")[0]
    finally:
        shutil.rmtree(base)
    ck.eq("no temporary root left behind", [d for d in os.listdir(HERE) if d.startswith("tmp_writers_")], [])
    ck.eq("nothing created at the real run locations", [p for p in REAL if os.path.exists(p)], real_before)
    out = ["Manifest, facts and report writers: offline checks (synthetic only; network blocked).",
           "Not collection, not a preregistration, no real issuer fact. Earlier artifacts verified byte-for-byte by",
           "storage_checks_r2.py and storage_checks.py on import.", "",
           f"Artifact digests for the completed 12-case run (deterministic): " +
           ", ".join(f"{n} {sha(a_out[n])[:16]}" for n in ARTS), "",
           "Sample rendered case section (LS4):", "### LS4" + sample.rstrip(), "",
           f"Expectations checked: {ck.n}; not holding: {len(ck.failures)}"]
    out += [f"  NOT HOLDING {x}" for x in ck.failures]
    out += ["Negative controls (each must fail on its intended check, without an unrelated exception):"] + nc
    good = not ck.failures and nc_ok
    out += ["", "Limits: renders frozen synthetic runs only; output-write fault injection is a process kill on one",
            "local filesystem, not power-loss proof; real response shapes and real issuer data are untested.", "",
            "All expectations hold and every negative control is caught as intended." if good else "CHECKS DO NOT HOLD."]
    sys.stdout.write("\n".join(out) + "\n")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
