"""Offline checks for harness revision 2 (synthetic repair only).

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/checks_r2.py
Network access is blocked before any import. Inputs are synthetic; no real issuer fact is read (the s0b3 manifest is
only hashed). Temporary reuse fixtures are written under this directory and removed.

Sections:
  A  the ORIGINAL hand-stated expectations (checks.py, unmodified) evaluated against revision 2, with the
     fixture correction of slice_fixtures_r2.py;
  B  revision 1 on the original fixtures versus revision 2 on the corrected fixtures: outcomes and request ledgers;
  C  the unmodified original fixtures under revision 2 (the identity refusal, shown separately);
  D-G the five repaired defect groups, with hand-stated expectations, request-ledger checks and equivalence checks;
  H  determinism;
  N  negative controls, each required to fail on its intended check and without an unrelated exception.
"""
import contextlib
import copy
import hashlib
import json
import os
import shutil
import socket
import sys
import tempfile
import urllib.request


def _blocked(*a, **k):
    raise RuntimeError("network access is blocked in these offline checks")


socket.socket = socket.create_connection = socket.getaddrinfo = _blocked
urllib.request.urlopen = _blocked

HERE = os.path.dirname(os.path.abspath(__file__))
ORIGINAL_PINS = {
    "harness.py": "06f569fbd64aa07ae9b69d02dc2559ad76b85f5cb4af2efa97286f8c7a135841",
    "fixtures.py": "7f96cd59612ab9d8225fbdee759535bfd2fe81aada7402b5b6f65d12945771a0",
    "checks.py": "a3b7a19e92ba49ce0f229b9a700dc37888b84f5781cd9089f06ddde59ee9cf58",
    "output.txt": "052b96177fc6b2c9860323ecf7682aec0cb3d1597ac3365def48e8d74ef8bc72",
}
for _n, _w in ORIGINAL_PINS.items():
    with open(os.path.join(HERE, _n), "rb") as _f:
        if hashlib.sha256(_f.read()).hexdigest() != _w:
            raise SystemExit(f"original {_n} changed")
sys.path.insert(0, HERE)
import checks as C1  # noqa: E402  (original evaluator, unmodified)
import fixtures as FX0  # noqa: E402
import slice_fixtures_r2 as FX2  # noqa: E402  (named to avoid the pilot directory's fixtures_r2)
import harness as H1  # noqa: E402
import harness_r2 as H2  # noqa: E402

for _m in (C1, FX0, FX2, H1, H2):          # every module must come from this directory, not the pilot directory
    assert os.path.dirname(os.path.abspath(_m.__file__)) == HERE, _m.__file__

Checker, starts, EPS = C1.Checker, C1.starts, C1.EPS


def run2(sc, *, ledger=None, store=None, session="S1", t0=0.0, stop_after=None, reuse=None, specs=None, config=None):
    tr = H2.Transport(specs or sc["specs"], latency=sc.get("latency", 0.05))
    r = H2.Run(sc["cases"], tr, [] if ledger is None else ledger, store or H2.RawStore(), session=session, t0=t0,
               config=config if config is not None else sc.get("config"), reuse=reuse,
               stop_after_requests=stop_after).run()
    return r, tr


def sig(run, name):
    res, m = run.results[name], run.meta[name]
    return json.dumps({
        "final": res["final"], "W": res["W"], "p1": [res["pass1"][k] for k in ("outcome", "E", "candidate")],
        "rows2": [(r["id"], r["primary"], r["reasons"], r["basis"]) for r in res["pass2_rows"]],
        "notion": res["notion_a"], "U_s": res["U_s"], "membership": res.get("membership"),
        "determination": res["U_s_determination"], "pages": m["page_state"], "recent": m["recent_state"],
        "plan": [m["step1"], m["step1_cap"], m["step2"], m["step2_cap"]], "concepts": res["concept_states"],
        "bindings": res["binding_conflicts"]}, sort_keys=True, default=str)


def all_reuse(run):
    """Every item the run settled, offered back as verified reuse (bodies from the run's own raw store)."""
    out = {}
    for url, st in run.acct()["final"].items():
        if st in ("PARSED", "UNPARSEABLE", "UNUSABLE_IDENTITY"):
            out[url] = {"state": "REUSED_BODY", "reason": None, "body": run.store.files[run.raw_names[url]]}
        elif st in ("NO_SUCH_CONCEPT", "UNAVAILABLE"):
            out[url] = {"state": st, "reason": "REUSED_FOR_EQUIVALENCE", "body": None}
    return out


def ledger_sig(run):
    return [(e["type"], e["case"], e["url"], e["attempt"], e.get("outcome"), e.get("bytes")) for e in run.ledger
            if e["type"] in ("attempt_start", "attempt_end")]


@contextlib.contextmanager
def original_checks_on_r2():
    saved = C1.H, C1.FX
    C1.H, C1.FX = H2, FX2
    try:
        yield
    finally:
        C1.H, C1.FX = saved


def scenario(prefix):
    return next(s for s in FX2.scenarios() if s["id"].startswith(prefix))


# ------------------------------------------------------------------------------------------------------------
def section_a(ck, reports):
    with original_checks_on_r2():
        C1.unit_checks(ck)
        C1.scenario_checks(ck, reports)
        C1.restart_checks(ck)
        C1.reuse_checks(ck)
        C1.report_checks(ck, reports)


def section_b(ck, lines):
    """Revision 1 (original fixtures) versus revision 2 (corrected fixtures). Hand-stated: no outcome and no
    request ledger changes for any original scenario (the correction keeps every body length)."""
    pairs = list(zip(FX0.scenarios() + FX0.limit_scenarios(), FX2.scenarios() + FX2.limit_scenarios()))
    changed = []
    for s1, s2 in pairs:
        r1 = H1.Run(s1["cases"], H1.Transport(s1["specs"], latency=s1.get("latency", 0.05)), [], H1.RawStore(),
                    session="S1", config=s1.get("config")).run()
        r2, _ = run2(s2)
        for c in s1["cases"]:
            f1, f2 = r1.results[c["name"]]["final"], r2.results[c["name"]]["final"]
            same = f1 == f2 and ledger_sig(r1) == ledger_sig(r2)
            if not same:
                changed.append(c["name"])
            lines.append(f"  {c['name']:4} r1 {f1['outcome']} {f1['E'] or f1['candidate']} | r2 {f2['outcome']} "
                         f"{f2['E'] or f2['candidate']} | ledger {'identical' if ledger_sig(r1) == ledger_sig(r2) else 'DIFFERS'}")
    ck.eq("B no outcome or request ledger changed between r1 (original fixtures) and r2 (corrected fixtures)",
          changed, [])


def section_c(ck, lines):
    """Hand-stated: under r2 every unmodified original submissions body ("cik": "synthetic") is refused as
    UNUSABLE_IDENTITY (MALFORMED_CIK), except S17's, which has no recent block and stays UNPARSEABLE; and no
    archive page is requested, because no descriptor is read from a refused record."""
    changed = []
    for sc in FX0.scenarios() + FX0.limit_scenarios():
        r, _ = run2(sc)
        r1 = H1.Run(sc["cases"], H1.Transport(sc["specs"], latency=sc.get("latency", 0.05)), [], H1.RawStore(),
                    session="S1", config=sc.get("config")).run()
        for c in sc["cases"]:
            m, f = r.meta[c["name"]], r.results[c["name"]]["final"]
            if f != r1.results[c["name"]]["final"]:
                changed.append(c["name"])
            want = ("UNPARSEABLE", "NOT_A_SUBMISSIONS_RECORD") if c["name"] == "S17" else \
                ("UNUSABLE_IDENTITY", "MALFORMED_CIK")
            ck.eq(f"C {c['name']} original fixture refused by identity binding", (m["recent_state"], m["recent_reason"]),
                  want)
            ck.eq(f"C {c['name']} no archive page requested",
                  [e["url"] for e in starts(r, c["name"]) if "-submissions-" in e["url"]], [])
            lines.append(f"  {c['name']:4} recent {m['recent_state']} ({m['recent_reason']}) -> {f['outcome']} "
                         f"{f['E'] or f['candidate']}; requests {len(starts(r, c['name']))}")
    # Hand-stated: with no usable record there are no listings and no archive pages, so outcomes change exactly
    # where r1's result depended on them: S03/S04 (the late conflicting listing is never seen), S07 (the listing
    # that resolved the newer row is never seen), L1/L4 (no page requests, so the request and elapsed limits are
    # not reached) and L3 (the byte threshold is crossed by a concept instead of a page).
    ck.eq("C outcomes changed from r1 by the identity refusal alone", changed, ["S03", "S04", "S07", "L1", "L3", "L4"])


def reuse_one(d, url, body, cik):
    os.makedirs(os.path.join(d, "raw"), exist_ok=True)
    with open(os.path.join(d, "raw", "p.json"), "wb") as f:
        f.write(body)
    man = {"entries": [{"bytes": len(body), "cik": cik, "concept": None, "http_status": 200,
                        "kind": "submissions_page", "local_path": "raw/p.json", "note": "attempt 1",
                        "retrieved_at": "2026-10-11T01:00:00+00:00", "sha256": H2.sha256_bytes(body), "ticker": "SYN",
                        "url": url}]}
    with open(os.path.join(d, "m.json"), "wb") as f:
        f.write(json.dumps(man).encode())
    with open(os.path.join(d, "m.json"), "rb") as f:
        mh = H2.sha256_bytes(f.read())
    return os.path.join(d, "m.json"), mh, man["entries"]


def section_d(ck):
    """Repairs 1 and 2: incorporation regardless of delivery route or session; a frozen plan and cap."""
    s03 = scenario("S03")
    page = FX2.purl(FX2.pname(3, 1))
    want = ("SELECTION_UNRESOLVED", None, "LATE_EVIDENCE_CHANGE")
    fresh, _ = run2(s03)
    d = tempfile.mkdtemp(prefix="tmp_r2_", dir=HERE)
    try:
        path, mh, entries = reuse_one(d, page, s03["specs"][page][0][1], 3)
        v = H2.verify_reuse(path, mh, entries, d)
        reused, tr = run2(s03, reuse=v)
        os.remove(os.path.join(d, "raw", "p.json"))
        refused_v = H2.verify_reuse(path, mh, entries, d)
    finally:
        shutil.rmtree(d)
    f = lambda r: tuple(r.results["S03"]["final"][k] for k in ("outcome", "E", "label"))  # noqa: E731
    ck.eq("D1 S03 fresh", f(fresh), want)
    ck.eq("D1 S03 reuse: the reused step-2 page is consumed", (f(reused), tr.calls.get(page, 0),
                                                               reused.meta["S03"]["page_route"].get(FX2.pname(3, 1))),
          (want, 0, "REUSED"))
    ck.eq("D1 S03 reuse requests: submissions record and two concepts only", len(starts(reused)), 3)
    ledger, store = [], H2.RawStore()
    r1, _ = run2(s03, ledger=ledger, store=store)
    r2, t2 = run2(s03, ledger=ledger, store=store, session="S2", t0=1000.0)
    ck.eq("D1 S03 restart keeps the step-2 conflict with no new request",
          (f(r2), len(starts(r2, session="S2")), sum(t2.calls.values())), (want, 0, 0))
    ck.eq("EQ S03 reuse and restart equal fresh", {sig(reused, "S03"), sig(r2, "S03")}, {sig(fresh, "S03")})
    # A refused reused page is preserved, never fetched, never read as empty.
    rr, tr = run2(s03, reuse=refused_v)
    ck.eq("D2 S03 refused reuse preserved", (rr.meta["S03"]["page_state"].get(FX2.pname(3, 1)), tr.calls.get(page, 0),
                                             rr.results["S03"]["notion_a"]["reasons"]),
          ("REUSE_REFUSED", 0, [f"REUSE_REFUSED:{FX2.pname(3, 1)}"]))
    # Equivalence for every corrected original scenario: fresh, all-reuse and restart after completion.
    for sc in FX2.scenarios():
        fr, _ = run2(sc)
        ru, rt = run2(sc, reuse=all_reuse(fr))
        lg, st = [], H2.RawStore()
        run2(sc, ledger=lg, store=st)
        rs, ts = run2(sc, ledger=lg, store=st, session="S2", t0=1000.0)
        for c in sc["cases"]:
            ck.eq(f"EQ {c['name']} fresh = all-reuse = restart", {sig(ru, c["name"]), sig(rs, c["name"])},
                  {sig(fr, c["name"])})
        ck.eq(f"EQ {sc['id'].split()[0]} all-reuse and restart make no request",
              (len(starts(ru)), sum(rt.calls.values()), len(starts(rs, session="S2")), sum(ts.calls.values())),
              (0, 0, 0, 0))
    # S14: completed, then restarted: no expansion past the six-page cap.
    s14 = scenario("S14")
    p = lambda i: FX2.pname(14, i)  # noqa: E731
    ledger, store = [], H2.RawStore()
    a, _ = run2(s14, ledger=ledger, store=store)
    b, tb = run2(s14, ledger=ledger, store=store, session="S2", t0=1000.0)
    ck.eq("CAP S14 restart after completion: no request, same plan, pages 27-28 still CAP",
          (len(starts(b, session="S2")), b.meta["S14"]["step2"], b.meta["S14"]["step2_cap"],
           b.results["S14"]["notion_a"]["reasons"]),
          (0, [p(i) for i in range(21, 27)], [p(27), p(28)], [f"CAP:{p(27)}", f"CAP:{p(28)}"]))
    distinct = sorted({e["url"] for e in starts(b) if any(e["url"] == FX2.purl(p(i)) for i in range(21, 29))})
    ck.eq("CAP S14 distinct step-2 pages attempted across both sessions", distinct,
          [FX2.purl(p(i)) for i in range(21, 27)])
    # S14 interrupted at the third step-2 page (23), then resumed: fail closed, earlier pages still incorporated.
    sp = dict(s14["specs"], **{FX2.purl(p(23)): ["interrupt"]})
    ledger, store = [], H2.RawStore()
    a, _ = run2(s14, ledger=ledger, store=store, specs=sp)
    b, tb = run2(s14, ledger=ledger, store=store, session="S2", t0=1000.0)
    ps = b.meta["S14"]["page_state"]
    ck.eq("CAP S14 interrupted: session states", (a.status, b.status, len(starts(b, session="S2")),
                                                    sum(tb.calls.values())), ("INTERRUPTED", "COMPLETED", 0, 0))
    ck.eq("CAP S14 interrupted: pages 21-22 incorporated, 23-26 stopped, 27-28 CAP",
          ([ps.get(p(i)) for i in range(21, 29)], [b.meta["S14"]["page_route"].get(p(i)) for i in (21, 22)],
           sorted({r["source"] for r in b.meta["S14"]["listings"]} & {p(21), p(22)})),
          (["PARSED", "PARSED"] + ["STOPPED: ACCOUNTING_UNKNOWN"] * 4 + ["CAP", "CAP"],
           ["PRIOR_SESSION", "PRIOR_SESSION"], [p(21), p(22)]))
    ck.eq("CAP S14 interrupted: frozen plan kept", (b.meta["S14"]["step2"], b.meta["S14"]["plan_notes"]),
          ([p(i) for i in range(21, 27)], []))
    # S14 cleanly stopped after pages 21-22 of step 2 (25 requests), then resumed: pages 23-26 only.
    ledger, store = [], H2.RawStore()
    a, _ = run2(s14, ledger=ledger, store=store, stop_after=25)
    b, _ = run2(s14, ledger=ledger, store=store, session="S2", t0=1000.0)
    pages2 = [e["url"].rsplit("-", 1)[-1] for e in starts(b, session="S2")]
    ck.eq("CAP S14 clean stop: session 2 requests pages 23-26 only, never 27-28",
          (a.status, pages2), ("STOPPED_CLEANLY", ["023.json", "024.json", "025.json", "026.json"]))
    single, _ = run2(s14)
    ck.eq("CAP S14 clean stop: result equals the single uninterrupted run", sig(b, "S14"), sig(single, "S14"))
    # Restart safeguards: a lost raw body, a recorded state that a re-parse contradicts, a differing frozen plan.
    s13 = scenario("S13")
    p13 = FX2.pname(13, 21)
    ledger, store = [], H2.RawStore()
    run2(s13, ledger=ledger, store=store)
    b, tb = run2(s13, ledger=copy.deepcopy(ledger), store=H2.RawStore(), session="S2", t0=1000.0)
    # The whole raw store lost: the record and the Revenues body are missing (the recorded 404 has no body and
    # stays NO_SUCH_CONCEPT), so no page is reached, selection is unresolved and no window exists.
    ck.eq("SAFE raw store lost on restart: RAW_BODY_MISSING preserved, nothing refetched",
          (b.meta["S13"]["recent_state"], b.results["S13"]["concept_states"], b.meta["S13"]["page_state"].get(p13),
           b.results["S13"]["final"]["outcome"], b.results["S13"]["notion_a"]["reasons"], sum(tb.calls.values())),
          ("RAW_BODY_MISSING", {"Revenues": "RAW_BODY_MISSING",
                                "RevenueFromContractWithCustomerExcludingAssessedTax": "NO_SUCH_CONCEPT"},
           None, "SELECTION_UNRESOLVED", ["NO_WINDOW"], 0))
    partial = H2.RawStore()
    partial.files = {k: v for k, v in store.files.items() if not k.endswith(p13)}
    b, tb = run2(s13, ledger=copy.deepcopy(ledger), store=partial, session="S2", t0=1000.0)
    ck.eq("SAFE page body missing on restart: RAW_BODY_MISSING, notion (a) incomplete, never refetched",
          (b.meta["S13"]["page_state"].get(p13), b.results["S13"]["notion_a"]["reasons"], sum(tb.calls.values())),
          ("RAW_BODY_MISSING", [f"RAW_BODY_MISSING:{p13}"], 0))
    lg = copy.deepcopy(ledger)
    for e in lg:
        if e["type"] == "item_state" and e["url"] == FX2.purl(p13):
            e["state"] = "UNPARSEABLE"
    b, tb = run2(s13, ledger=lg, store=store, session="S2", t0=1000.0)
    ck.eq("SAFE recorded state contradicted by re-parse: PARSE_STATE_MISMATCH, not refetched",
          (b.meta["S13"]["page_state"].get(p13), sum(tb.calls.values())), ("PARSE_STATE_MISMATCH", 0))
    lg = copy.deepcopy(ledger)
    for e in lg:
        if e["type"] == "plan" and e["step"] == "step2":
            e["pages"], e["cap"] = e["pages"][:2], e["pages"][2:]
    b, tb = run2(s13, ledger=lg, store=store, session="S2", t0=1000.0)
    ck.eq("SAFE differing frozen plan kept and reported, never widened",
          (b.meta["S13"]["step2"], b.meta["S13"]["plan_notes"], sum(tb.calls.values())),
          ([FX2.pname(13, 21), FX2.pname(13, 22)], ["PLAN_MISMATCH step2: frozen plan kept"], 0))
    # Unavailable and unparseable pages preserved on restart, never refetched (S15).
    s15 = scenario("S15")
    ledger, store = [], H2.RawStore()
    run2(s15, ledger=ledger, store=store)
    b, tb = run2(s15, ledger=ledger, store=store, session="S2", t0=1000.0)
    q = lambda i: FX2.pname(15, i)  # noqa: E731
    ck.eq("PRES S15 restart preserves UNAVAILABLE and UNPARSEABLE without refetch",
          ([b.meta["S15"]["page_state"].get(q(i)) for i in (2, 3, 5, 6)], sum(tb.calls.values())),
          (["UNAVAILABLE", "UNAVAILABLE", "UNAVAILABLE", "UNPARSEABLE"], 0))


def section_e(ck):
    """Repair 3: limits rechecked after pacing and backoff; unknown usage in the current session."""
    for sc in FX2.elapsed_cases():
        r, _ = run2(sc)
        name = sc["cases"][0]["name"]
        ck.eq(f"{name} request start times", [e["t"] for e in starts(r)], sc["expect"]["starts"])
        if "recent" in sc["expect"]:
            ck.eq(f"{name} state", r.meta[name]["recent_state"], sc["expect"]["recent"])
        if "concept" in sc["expect"]:
            ck.eq(f"{name} state", r.results[name]["concept_states"][sc["expect"]["concept"][0]],
                  sc["expect"]["concept"][1])
    # EL3 across restart: session 1 sends one attempt (503) and stops cleanly at 0.05 s; session 2 continues the
    # clock at 0.05 s, so the 2 s backoff ends at 2.05 s, past the 1 s threshold: no request in session 2.
    c, s = FX2.case("EL3", 93, [FX2.L("93-A1", "2026-02-10")], rev=[FX2.F(*FX2.FY25, 1, "93-A1", "2026-02-10")],
                    rfc=None)
    s[FX2.surl(93)] = [(503, b"")] + s[FX2.surl(93)]
    sc = {"cases": [c], "specs": s, "config": {"elapsed_seconds": 1.0}}
    ledger, store = [], H2.RawStore()
    a, _ = run2(sc, ledger=ledger, store=store, stop_after=1)
    b, tb = run2(sc, ledger=ledger, store=store, session="S2", t0=0.05)
    ck.eq("EL3 threshold crossed during backoff across restart",
          (a.status, [e["t"] for e in starts(a)], len(starts(b, session="S2")), b.meta["EL3"]["recent_state"],
           b.acct()["closed_elapsed"]), ("STOPPED_CLEANLY", [0.0], 0, "LIMIT: ELAPSED", 0.05))
    # UNK a completed current-session attempt with bytes=None blocks the next request; known totals kept.
    r = H2.Run([c], H2.Transport({}), [], H2.RawStore(), session="S1")
    r.log("session_start", authorization="AUTH-SYNTHETIC")
    r.log("attempt_start", case="EL3", url="u1", attempt=1)
    r.log("attempt_end", case="EL3", url="u1", attempt=1, outcome="ok", bytes=120, sha256=None, raw=None)
    r.log("attempt_start", case="EL3", url="u2", attempt=1)
    r.log("attempt_end", case="EL3", url="u2", attempt=1, outcome="ok", bytes=None, sha256=None, raw=None)
    acct = r.acct()
    ck.eq("UNK current-session unknown bytes block another request",
          (r.blocked("EL3"), acct["unknown_bytes"], acct["aggregate_requests"], acct["aggregate_bytes"]),
          ("STOPPED: ACCOUNTING_UNKNOWN", ["u2 attempt 1 (session S1)"], 2, 120))


def section_f(ck):
    """Repair 4: identity binding and listing validation."""
    for sc in FX2.identity_cases():
        r, _ = run2(sc)
        name = sc["cases"][0]["name"]
        m, fin = r.meta[name], r.results[name]["final"]
        ck.eq(f"{name} submissions identity", (m["recent_state"], m["recent_reason"]), sc["expect"]["recent"])
        ck.eq(f"{name} final", (fin["outcome"], fin["E"], fin["label"]), sc["expect"]["final"])
        ck.eq(f"{name} candidate", fin["candidate"], sc["expect"]["candidate"])
    for sc in FX2.listing_cases():
        r, _ = run2(sc)
        name, exp = sc["cases"][0]["name"], sc["expect"]
        res = r.results[name]
        mem = res.get("membership", {})
        fin = res["final"]
        for k, val in exp.items():
            lab = f"{name} {k}"
            if k == "final":
                ck.eq(lab, (fin["outcome"], fin["E"], fin["label"]), val)
            elif k == "members":
                ck.eq(lab, mem["members"], val)
            elif k == "unresolved":
                ck.eq(lab, [(u["acc"], u["reasons"]) for u in mem["unresolved"]], val)
            elif k == "unidentified":
                ck.eq(lab, [(u["source"], u["index"], u["reasons"]) for u in mem["unidentified"]], val)
            elif k == "determination":
                ck.eq(lab, (res["U_s_determination"][0], res["U_s_determination"][1]), val)
            elif k == "notion_a":
                ck.eq(lab, res["notion_a"]["outcome"], val)
            elif k == "filed_only":
                ck.eq(lab, res["FILED_ONLY_support"], val)
            elif k == "row_reason":
                row = next(x for x in res["pass2_rows"] if x["id"] == val[0])
                ck.eq(lab, val[1] in row["reasons"], True)
            elif k == "limitations":
                ck.eq(lab, res["listing_limitations"], val)
            elif k == "conflicts":
                ck.eq(lab, mem["listing_conflicts"], val)
            elif k == "report_has":
                text = "\n".join(H2.report(r))
                ck.eq(f"REP {lab}", [x for x in val if x not in text], [])
            else:
                raise KeyError(k)


def section_g(ck):
    """Repair 5: the report shows unresolved membership apart from metadata completeness."""
    sc = next(s for s in FX2.listing_cases() if s["id"].startswith("LS4"))
    r, _ = run2(sc)
    text = "\n".join(H2.report(r))
    ck.eq("REP LS4 metadata complete and U_s determination incomplete, both shown",
          ("notion (a) metadata enumeration: COMPLETE" in text,
           "U_s determination: INCOMPLETE ['UNRESOLVED_MEMBERSHIP:1']" in text), (True, True))
    ck.eq("REP LS4 no exclusion or absence wording", [w for w in ("excluded", "EXCLUSION", "absent", "no candidate")
                                                      if w in text], [])


def section_h(ck):
    a = [ln for sc in FX2.listing_cases() + FX2.identity_cases() for ln in H2.report(run2(sc)[0])]
    b = [ln for sc in FX2.listing_cases() + FX2.identity_cases() for ln in H2.report(run2(sc)[0])]
    ck.eq("DET repaired-case reports identical across runs", a, b)


# ------------------------------------------------------------------------------------------------------------
@contextlib.contextmanager
def patched(pairs):
    saved = [(n, getattr(H2, n)) for n, _ in pairs]
    for n, fn in pairs:
        setattr(H2, n, fn(getattr(H2, n)))
    try:
        yield
    finally:
        for n, o in saved:
            setattr(H2, n, o)


def r1_style_plan(o):
    return lambda q, s1, cap, handled=(): o([n for n in q if n not in handled], s1, cap)


def mutant_listing(o):
    return lambda s, i, row: {"source": s, "index": i, "acc": row.get("accessionNumber"),
                              "date": H2.r3.parse_date(row.get("filingDate")), "form": row.get("form"),
                              "doc": row.get("primaryDocument"), "raw": dict(row), "reasons": []}


def r1_report(o):
    return lambda res: [f"    U_s: {res['U_s'] if isinstance(res['U_s'], str) else len(res['U_s'])}"]


def a_suite(fn):
    def run(ck):
        with original_checks_on_r2():
            fn(ck)
    return run


CONTROLS = [
    ("NCR1 step-2 work list drops reused or attempted pages (revision 1)", [("plan_step2", r1_style_plan)],
     [section_d], ["D1 S03 reuse", "EQ S03"]),
    ("NCR2 step-2 plan recomputed on restart from not-yet-attempted pages",
     [("plan_step2", r1_style_plan), ("frozen_plan", lambda o: lambda *a: None)], [section_d], ["CAP S14"]),
    ("NCR3 limits checked only before pacing and backoff", [("RECHECK_BEFORE_DISPATCH", lambda o: False)],
     [section_e], ["EL1", "EL2", "EL3"]),
    ("NCR4 current-session unknown bytes ignored",
     [("accounting", lambda o: lambda en, s: (lambda a: dict(a, unknown_bytes=[u for u in a["unknown_bytes"]
                                                                              if f"(session {s})" not in u]))(o(en, s)))],
     [section_e], ["UNK"]),
    ("NCR5 submissions identity not checked", [("submissions_identity", lambda o: lambda doc, cik: None)],
     [section_f], ["ID1", "ID2", "ID3"]),
    ("NCR6 listing fields not validated", [("validate_listing", mutant_listing)], [section_f], ["LS1", "LS2", "LS3"]),
    ("NCR7 report hides unresolved membership (revision 1 form)", [("report_membership", r1_report)],
     [section_f, section_g], ["REP LS4"]),
    ("NC1 selector drops a newer blocker (revision 1 control, on r2)",
     [("select", lambda o: lambda st, rows: o(st, [r for r in rows if r["primary"] != "POTENTIAL_BLOCKER"]))],
     [a_suite(C1.unit_checks)], ["U3"]),
    ("NC2 accounting resets totals on restart (on r2)",
     [("accounting", lambda o: lambda en, s: o([e for e in en if e["session"] == s], s))],
     [a_suite(C1.restart_checks)], ["R1", "R2", "R3"]),
    ("NC3 missing start treated as non-annual (on r2)",
     [("duration_status", lambda o: lambda f: (("KNOWN_NON_ANNUAL",) + o(f)[1:])
       if f.get("start") is None and f.get("end") else o(f))], [a_suite(C1.unit_checks)], ["U2"]),
    ("NC4 recorded 404 required to have a body file (on r2)",
     [("verify_reuse", lambda o: lambda *a: {u: (dict(r, state="REUSE_REFUSED", reason="MISSING_FILE")
                                                 if r["state"] == "NO_SUCH_CONCEPT" else r)
                                             for u, r in o(*a).items()})], [a_suite(C1.reuse_checks)], ["RU1", "RU3"]),
    ("NC5 unknown bytes and elapsed treated as zero (on r2)",
     [("accounting", lambda o: lambda en, s: dict(o(en, s), unknown_bytes=[], unknown_elapsed=[]))],
     [a_suite(C1.restart_checks)], ["R1"]),
    ("NC6 U(D) > T treated as publication after T (on r2)",
     [("classify_row", lambda o: lambda rid, f, ev: (lambda r: dict(r, primary="PUBLISHED_AFTER_T")
                                                    if r["primary"] == "POTENTIAL_BLOCKER" and
                                                    r["availability"]["state"] == "AVAILABILITY_UNRESOLVED"
                                                    else r)(o(rid, f, ev)))], [a_suite(C1.unit_checks)], ["U3"]),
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
    ck, reports, b_lines, c_lines = Checker(), [], [], []
    section_a(ck, reports)
    n_a = ck.n
    section_b(ck, b_lines)
    section_c(ck, c_lines)
    section_d(ck)
    section_e(ck)
    section_f(ck)
    section_g(ck)
    section_h(ck)
    nc, nc_ok = negative_controls()
    out = ["Comparison metadata/snapshot slice: harness revision 2 offline checks (synthetic only; network blocked).",
           "Not collection, not phase P, not analysis of any real issuer fact.",
           "Originals verified byte-for-byte: " + ", ".join(f"{k} {v[:12]}" for k, v in ORIGINAL_PINS.items()),
           "Pinned helpers: " + ", ".join(f"{k} {v[:12]}" for k, v in H2.verify_pins().items()), "",
           f"A. Original expectations (checks.py, unmodified) on r2 with corrected fixtures: {n_a} checked.",
           "B. r1 on original fixtures vs r2 on corrected fixtures (final outcome; request ledger):"]
    out += b_lines
    out += ["C. Unmodified original fixtures under r2 (identity binding refuses \"cik\": \"synthetic\"):"] + c_lines
    out += ["", "Repaired-case reports (r2):"]
    for sc in FX2.identity_cases() + FX2.listing_cases():
        out.append(f"[{sc['id']}]")
        out += H2.report(run2(sc)[0])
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
