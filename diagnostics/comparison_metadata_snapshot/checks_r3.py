"""Offline checks for harness revision 3 (synthetic repair only).

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/checks_r3.py
Network access is blocked before any import. Inputs are synthetic; no real issuer fact is read.

Sections:
  R  regression: every revision-2 check section (checks_r2.py, unmodified, including the original checks.py
     expectations it runs) and all 13 revision-2 negative controls, evaluated against revision 3;
  M  R3-1 U_s membership: visible, unresolved availability, conflicting listings, determined non-membership,
     and the FILED_ONLY disposition, each verified in the human-facing report as well as internally;
  P  R3-2 pacing across clean restarts, including a resumed wait that crosses the elapsed threshold;
  X  revision 2 versus revision 3 on every scenario set and on the multi-session request sequences;
  N  targeted negative controls, each required to fail on its intended check without an unrelated exception.
"""
import contextlib
import hashlib
import os
import socket
import sys
import urllib.request


def _blocked(*a, **k):
    raise RuntimeError("network access is blocked in these offline checks")


socket.socket = socket.create_connection = socket.getaddrinfo = _blocked
urllib.request.urlopen = _blocked

HERE = os.path.dirname(os.path.abspath(__file__))
PRESERVED = {   # revision-1 and revision-2 artifacts, byte-for-byte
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
}
for _n, _w in PRESERVED.items():
    with open(os.path.join(HERE, _n), "rb") as _f:
        if hashlib.sha256(_f.read()).hexdigest() != _w:
            raise SystemExit(f"preserved artifact {_n} changed")
sys.path.insert(0, HERE)
import checks_r2 as C2  # noqa: E402  (unmodified revision-2 evaluator; imports checks, fixtures, harness, harness_r2)
import harness_r2 as H2  # noqa: E402
import harness_r3 as H3  # noqa: E402
import slice_fixtures_r2 as FX2  # noqa: E402
import slice_fixtures_r3 as FX3  # noqa: E402

for _m in (C2, H2, H3, FX2, FX3):
    assert os.path.dirname(os.path.abspath(_m.__file__)) == HERE, _m.__file__

Checker, starts = C2.Checker, C2.starts


def run3(sc, *, ledger=None, store=None, session="S1", t0=0.0, stop_after=None, config=None, specs=None, H=None):
    H = H or H3
    tr = H.Transport(specs or sc["specs"], latency=sc.get("latency", 0.05))
    r = H.Run(sc["cases"], tr, [] if ledger is None else ledger, store or H.RawStore(), session=session, t0=t0,
              config=config if config is not None else sc.get("config"), stop_after_requests=stop_after).run()
    return r, tr


@contextlib.contextmanager
def r2_suite_on(h):
    saved = C2.H2
    C2.H2 = h
    try:
        yield
    finally:
        C2.H2 = saved


def section_r(ck):
    with r2_suite_on(H3):
        for sec in (C2.section_a, C2.section_b, C2.section_c):
            sec(ck, [])
        for sec in (C2.section_d, C2.section_e, C2.section_f, C2.section_g, C2.section_h):
            sec(ck)
        lines, ok = C2.negative_controls()
    ck.true("R all 13 revision-2 negative controls caught as intended on r3", ok, "\n".join(lines))
    return lines


def check_listing_case(ck, sc, r):
    name, exp = sc["cases"][0]["name"], sc["expect"]
    res, m = r.results[name], r.meta[name]
    fin, mem = res["final"], res.get("membership") or {}
    text = "\n".join(H3.report(r))
    for k, val in exp.items():
        lab = f"{name} {k}"
        if k == "final":
            ck.eq(lab, (fin["outcome"], fin["E"], fin["label"]), val)
        elif k == "notion_a":
            ck.eq(lab, res["notion_a"]["outcome"], val)
        elif k == "notion_reasons":
            ck.eq(lab, res["notion_a"]["reasons"], val)
        elif k in ("members", "non_members"):
            ck.eq(lab, mem.get(k), val)
        elif k == "unresolved":
            ck.eq(lab, [(u["acc"], u["reasons"]) for u in mem.get("unresolved", [])], val)
        elif k == "conflicts":
            ck.eq(lab, mem.get("listing_conflicts"), val)
        elif k == "determination":
            ck.eq(lab, tuple(res["U_s_determination"]), val)
        elif k == "recent":
            ck.eq(lab, m["recent_state"], val)
        elif k == "concept":
            ck.eq(lab, res["concept_states"][val[0]], val[1])
        elif k == "report_has":
            ck.eq(f"REP {lab}", [x for x in val if x not in text], [])
        elif k == "report_lacks":
            ck.eq(f"REP {lab}", [x for x in val if x in text], [])
        else:
            raise KeyError(k)


def section_m(ck):
    for sc in FX3.membership_cases() + FX3.filed_only_cases():
        r, _ = run3(sc)
        check_listing_case(ck, sc, r)
        text = "\n".join(H3.report(r))
        ck.eq(f"REP {sc['cases'][0]['name']} no exclusion or absence wording",
              [w for w in ("excluded", "EXCLUSION", "absent", "no candidate") if w in text], [])


def s14():
    return next(x for x in FX2.scenarios() if x["id"].startswith("S14"))


def sessions(sc, n, *, H=None, config=None, first_t0=0.0):
    """n sequential sessions, each stopping cleanly after one request and resumed at the preceding stop time."""
    H = H or H3
    ledger, store, t0, runs = [], H.RawStore(), first_t0, []
    for i in range(1, n + 1):
        r, _ = run3(sc, ledger=ledger, store=store, session=f"S{i}", t0=t0, stop_after=1, config=config, H=H)
        runs.append(r)
        stops = [e["t"] for e in ledger if e["type"] == "session_stop" and e["session"] == f"S{i}"]
        t0 = stops[-1]
    return ledger, runs


def section_p(ck):
    ledger, runs = sessions(s14(), 6)
    st = [e for e in ledger if e["type"] == "attempt_start"]
    # Hand-stated from the fixture and the 0.05 s synthetic latency: each session starts 0.05 s after the
    # preceding dispatch and waits until 0.2 s after it.
    ck.eq("P1 six clean sessions: dispatch times", [e["t"] for e in st], [0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ck.eq("P1 six clean sessions: one request each, URLs in plan order",
          [(e["session"], e["url"].rsplit("/", 1)[-1]) for e in st],
          [("S1", "CIK0000000014.json")] + [(f"S{i + 1}", f"CIK0000000014-submissions-{i:03d}.json")
                                            for i in range(1, 6)])
    # Viewed from outside the six sessions, all six are closed: 0.00-0.05, 0.05-0.25, ..., 0.85-1.05 s.
    ck.eq("P1 cumulative elapsed carried, waits included", round(H3.accounting(ledger, "AFTER")["closed_elapsed"], 6),
          1.05)
    # P2 the resumed pacing wait crosses a 0.15 s threshold: session 2 starts at 0.05 s (0.05 s used), must wait
    # until 0.20 s, at which point 0.20 s >= 0.15 s: no request.
    ledger, runs = sessions(s14(), 2, config={"elapsed_seconds": 0.15})
    ck.eq("P2 resumed pacing wait crosses the elapsed threshold: no request",
          ([e["t"] for e in ledger if e["type"] == "attempt_start"],
           runs[1].meta["S14"]["page_state"].get(FX2.pname(14, 1))), ([0.0], "LIMIT: ELAPSED"))
    # P3 a retry across a restart obeys both backoff (2 s after the 503 ended at 0.05 s) and pacing.
    c, s = FX2.case("P3", 111, [FX2.L("111-A1", "2026-02-10")], rev=[FX2.F(*FX2.FY25, 1, "111-A1", "2026-02-10")],
                    rfc=None)
    s[FX2.surl(111)] = [(503, b"")] + s[FX2.surl(111)]
    ledger, _ = sessions({"cases": [c], "specs": s}, 2)
    ck.eq("P3 retry across restart: backoff and pacing both hold",
          [e["t"] for e in ledger if e["type"] == "attempt_start"], [0.0, 2.05])
    # P4 unknown accounting stays fail-closed even when pacing is carried.
    ledger, store = [], H3.RawStore()
    sc = s14()
    run3(sc, ledger=ledger, store=store, specs=dict(sc["specs"], **{FX2.purl(FX2.pname(14, 1)): ["interrupt"]}))
    r, tr = run3(sc, ledger=ledger, store=store, session="S2", t0=0.05)
    ck.eq("P4 interrupted session: resumed session sends nothing",
          (len(starts(r, session="S2")), sum(tr.calls.values()), r.meta["S14"]["page_state"].get(FX2.pname(14, 2))),
          (0, 0, "STOPPED: ACCOUNTING_UNKNOWN"))
    # P5 a resumed session starting long after the last dispatch does not wait.
    ledger, store = [], H3.RawStore()
    run3(sc, ledger=ledger, store=store, stop_after=1)
    run3(sc, ledger=ledger, store=store, session="S2", t0=1000.0, stop_after=1)
    ck.eq("P5 no wait when the spacing has already elapsed",
          [e["t"] for e in ledger if e["type"] == "attempt_start"], [0.0, 1000.0])


def section_x(ck, lines):
    """Revision 2 versus revision 3. Hand-stated: in single-session runs, only S05's U_s result changes (its
    page-21 10-K listing for 5-C1 is dated 2026-10-05, U(D) > T: r2 called it a determined non-member, r3 leaves it
    unresolved); no request ledger changes. In multi-session runs, only sequences whose resumed session starts
    within 0.2 s of the previous dispatch change: the six-session S14 sequence (P1) does; EL3 (backoff 2 s
    dominates) and the restarts at t0 = 1000 s do not."""
    sets = FX2.scenarios() + FX2.limit_scenarios() + FX2.identity_cases() + FX2.listing_cases() + \
        FX2.elapsed_cases()
    changed_sig, changed_ledger = [], []
    for sc in sets:
        a, _ = run3(sc, H=H2)
        b, _ = run3(sc)
        if C2.ledger_sig(a) != C2.ledger_sig(b):
            changed_ledger.append(sc["id"].split()[0])
        for c in sc["cases"]:
            if c["name"] in a.results and "final" in a.results[c["name"]]:
                if C2.sig(a, c["name"]) != C2.sig(b, c["name"]):
                    changed_sig.append(c["name"])
                    ma, mb = a.results[c["name"]]["membership"], b.results[c["name"]]["membership"]
                    moved = sorted(set(ma["non_members"]) - set(mb["non_members"]))
                    lines.append(f"  {c['name']}: r2 determined non-members {moved}; determination "
                                 f"{a.results[c['name']]['U_s_determination']}")
                    lines.append(f"  {' ' * len(c['name'])}  r3 unresolved {[(u['acc'], u['reasons']) for u in mb['unresolved']]}"
                                 f"; determination {b.results[c['name']]['U_s_determination']}; members unchanged: "
                                 f"{ma['members'] == mb['members']}")
    ck.eq("X single-session results changed from r2 to r3", changed_sig, ["S05"])
    ck.eq("X single-session request ledgers changed from r2 to r3", changed_ledger, [])
    la, _ = sessions(s14(), 6, H=H2)
    lb, _ = sessions(s14(), 6)
    t = lambda lg: [e["t"] for e in lg if e["type"] == "attempt_start"]  # noqa: E731
    lines.append(f"  six-session S14 dispatch times: r2 {t(la)} -> r3 {t(lb)}")
    ck.eq("X six-session S14 sequence changed as stated", (t(la), t(lb)),
          ([0.0, 0.05, 0.1, 0.15, 0.2, 0.25], [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]))
    c, s = FX2.case("EL3", 93, [FX2.L("93-A1", "2026-02-10")], rev=[FX2.F(*FX2.FY25, 1, "93-A1", "2026-02-10")],
                    rfc=None)
    s[FX2.surl(93)] = [(503, b"")] + s[FX2.surl(93)]
    seq = []
    for h in (H2, H3):
        lg, st = [], h.RawStore()
        run3({"cases": [c], "specs": s, "config": {"elapsed_seconds": 1.0}}, ledger=lg, store=st, stop_after=1, H=h)
        run3({"cases": [c], "specs": s, "config": {"elapsed_seconds": 1.0}}, ledger=lg, store=st, session="S2",
             t0=0.05, H=h)
        seq.append([(e["session"], e["type"], e["url"], e["t"]) for e in lg if e["type"].startswith("attempt")])
    ck.eq("X EL3 two-session request sequence unchanged", seq[0], seq[1])
    rc, rs = FX2.restart_case()
    seq = []
    for h in (H2, H3):
        lg, st = [], h.RawStore()
        p1 = FX2.purl(FX2.pname(31, 1))
        run3({"cases": [rc], "specs": dict(rs, **{p1: [(503, b"")]})}, ledger=lg, store=st, stop_after=2, H=h)
        run3({"cases": [rc], "specs": dict(rs, **{p1: [(503, b"")]})}, ledger=lg, store=st, session="S2", t0=1000.0,
             H=h)
        seq.append([(e["session"], e["type"], e["url"], e["t"]) for e in lg if e["type"].startswith("attempt")])
    ck.eq("X clean-stop restart at t0 = 1000 s unchanged", seq[0], seq[1])


@contextlib.contextmanager
def patched(pairs):
    saved = [(n, getattr(H3, n)) for n, _ in pairs]
    for n, fn in pairs:
        setattr(H3, n, fn(getattr(H3, n)))
    try:
        yield
    finally:
        for n, o in saved:
            setattr(H3, n, o)


CONTROLS = [
    ("NCS1 U(D) > T read as determined non-membership (revision 2 rule)",
     [("listing_decision", lambda o: lambda r, e: (lambda d: (False if d[0] is None else d[0], []))(o(r, e)))],
     [section_m], ["M1", "M2", "REP M1", "REP M2"]),
    ("NCS2 listing agreement resolves unresolved availability",
     [("us_membership", lambda o: lambda ls, e: (lambda out: dict(
         out, unresolved=[u for u in out["unresolved"] if not all(x.startswith("AVAILABILITY") for x in u["reasons"])],
         members=sorted(out["members"] + [u["acc"] for u in out["unresolved"]
                                          if all(x.startswith("AVAILABILITY") for x in u["reasons"])])))(o(ls, e)))],
     [section_m], ["M1", "M2"]),
    ("NCS3 pacing not carried across sessions (revision 2 behaviour)",
     [("carried_dispatch_time", lambda o: lambda *a: None)], [section_p], ["P1", "P2"]),
    ("NCS4 limits not rechecked after the carried pacing wait",
     [("RECHECK_BEFORE_DISPATCH", lambda o: False)], [section_p], ["P2"]),
    ("NCS5 FILED_ONLY without cross-check not shown in the report",
     [("report_support", lambda o: lambda res, m: [])], [section_m], ["REP M3", "REP M5"]),
]


def negative_controls():
    lines, ok = [], True
    for label, pairs, suites, intended in CONTROLS:
        ck, exc = Checker(), None
        with patched(pairs):
            for suite in suites:
                try:
                    suite(ck)
                except Exception as e:                       # an exception is NOT accepted as detection
                    exc = f"{type(e).__name__}: {e}"
                    break
        hits = [f for f in ck.failures if any(f.startswith(p) for p in intended)]
        good = exc is None and bool(hits)
        ok = ok and good
        lines.append(f"  {label}: {'caught on its intended check' if good else 'NOT CAUGHT AS INTENDED'} "
                     f"({len(hits)} intended, {len(ck.failures) - len(hits)} other; "
                     f"{'exception ' + exc if exc else 'no exception'}); first: {(hits or ck.failures or ['-'])[0][:100]}")
    return lines, ok


def main():
    ck, x_lines = Checker(), []
    r_lines = section_r(ck)
    n_r = ck.n
    section_m(ck)
    section_p(ck)
    section_x(ck, x_lines)
    a = [ln for sc in FX3.membership_cases() + FX3.filed_only_cases() for ln in H3.report(run3(sc)[0])]
    b = [ln for sc in FX3.membership_cases() + FX3.filed_only_cases() for ln in H3.report(run3(sc)[0])]
    ck.eq("DET revision-3 case reports identical across runs", a, b)
    nc, nc_ok = negative_controls()
    out = ["Comparison metadata/snapshot slice: harness revision 3 offline checks (synthetic only; network blocked).",
           "Not collection, not phase P, not analysis of any real issuer fact.",
           "Preserved artifacts verified byte-for-byte: " + ", ".join(f"{k} {v[:12]}" for k, v in PRESERVED.items()),
           "Pinned helpers: " + ", ".join(f"{k} {v[:12]}" for k, v in H3.verify_pins().items()), "",
           f"R. Revision-2 suite (sections A-H, including the original checks.py expectations) on r3: {n_r} checked.",
           "   Revision-2 negative controls on r3:"]
    out += ["  " + x for x in r_lines]
    out += ["X. Revision 2 -> revision 3 changes:"] + x_lines
    out += ["", "Revision-3 case reports:"]
    for sc in FX3.membership_cases() + FX3.filed_only_cases():
        out.append(f"[{sc['id']}]")
        out += H3.report(run3(sc)[0])
    out += ["", f"Expectations checked: {ck.n}; not holding: {len(ck.failures)}"]
    out += [f"  NOT HOLDING {x}" for x in ck.failures]
    out += ["Negative controls (each must fail on its intended check, without an unrelated exception):"] + nc
    ok = not ck.failures and nc_ok
    out += ["", "All expectations hold and every negative control is caught as intended." if ok
            else "CHECKS DO NOT HOLD."]
    sys.stdout.write("\n".join(out) + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
