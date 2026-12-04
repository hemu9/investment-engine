"""Reproduction of the five owner-reported defect groups against the ORIGINAL harness (revision 1, head 18bc155).

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/reproduce_r1.py
Synthetic only; network blocked before any import. The original harness.py, fixtures.py and checks.py are imported
unmodified and their sha256 must equal the pins below. Each item states the defect expected by hand and reports
whether the observed behaviour reproduces it. A reproduced defect is the expected result here.
"""
import hashlib
import json
import os
import shutil
import socket
import sys
import tempfile
import urllib.request


def _blocked(*a, **k):
    raise RuntimeError("network access is blocked in this offline reproduction")


socket.socket = socket.create_connection = socket.getaddrinfo = _blocked
urllib.request.urlopen = _blocked

HERE = os.path.dirname(os.path.abspath(__file__))
ORIGINAL_PINS = {   # byte-for-byte originals at 18bc155
    "harness.py": "06f569fbd64aa07ae9b69d02dc2559ad76b85f5cb4af2efa97286f8c7a135841",
    "fixtures.py": "7f96cd59612ab9d8225fbdee759535bfd2fe81aada7402b5b6f65d12945771a0",
    "checks.py": "a3b7a19e92ba49ce0f229b9a700dc37888b84f5781cd9089f06ddde59ee9cf58",
    "output.txt": "052b96177fc6b2c9860323ecf7682aec0cb3d1597ac3365def48e8d74ef8bc72",
}
for _name, _want in ORIGINAL_PINS.items():
    with open(os.path.join(HERE, _name), "rb") as _f:
        _got = hashlib.sha256(_f.read()).hexdigest()
    if _got != _want:
        raise SystemExit(f"original {_name} changed: {_got}")
sys.path.insert(0, HERE)
import fixtures as FX  # noqa: E402
import harness as H  # noqa: E402

LINES, REPRODUCED = [], []


def item(label, reproduced, observed):
    REPRODUCED.append(reproduced)
    LINES.append(f"{'REPRODUCED' if reproduced else 'NOT REPRODUCED'}  {label}")
    LINES.extend(f"    {x}" for x in observed)


def run(cases, specs, *, ledger=None, store=None, session="S1", t0=0.0, reuse=None, config=None, stop_after=None):
    tr = H.Transport(specs)
    r = H.Run(cases, tr, [] if ledger is None else ledger, store or H.RawStore(), session=session, t0=t0,
              config=config, reuse=reuse, stop_after_requests=stop_after).run()
    return r, tr


def starts(r, session=None):
    return [e for e in r.ledger if e["type"] == "attempt_start" and (session is None or e["session"] == session)]


def scenario(prefix):
    return next(s for s in FX.scenarios() if s["id"].startswith(prefix))


# 1a S03 with its old archive page delivered as verified reuse.
s03 = scenario("S03")
page = FX.purl(FX.pname(3, 1))
fresh, _ = run(s03["cases"], s03["specs"])
d = tempfile.mkdtemp(prefix="tmp_repro_", dir=HERE)
try:
    body = s03["specs"][page][0][1]
    os.makedirs(os.path.join(d, "raw"))
    with open(os.path.join(d, "raw", "p.json"), "wb") as f:
        f.write(body)
    man = {"entries": [{"bytes": len(body), "cik": 3, "concept": None, "http_status": 200,
                        "kind": "submissions_page", "local_path": "raw/p.json", "note": "attempt 1",
                        "retrieved_at": "2026-10-11T01:00:00+00:00", "sha256": H.sha256_bytes(body), "ticker": "SYN",
                        "url": page}]}
    with open(os.path.join(d, "m.json"), "wb") as f:
        f.write(json.dumps(man).encode())
    with open(os.path.join(d, "m.json"), "rb") as f:
        mh = H.sha256_bytes(f.read())
    v = H.verify_reuse(os.path.join(d, "m.json"), mh, man["entries"], d)
finally:
    shutil.rmtree(d)
reused, _ = run(s03["cases"], s03["specs"], reuse=v)
fo, ro = fresh.results["S03"]["final"], reused.results["S03"]["final"]
item("1a S03: verified reuse of the step-2 page gives a different selection from fresh delivery",
     fo["outcome"] == "SELECTION_UNRESOLVED" and (ro["outcome"], ro["E"]) == ("E_SELECTED", "2023-12-31"),
     [f"fresh: {fo['outcome']} {fo['E']}; reuse verified as {v[page]['state']}: {ro['outcome']} {ro['E']}",
      f"reuse run step-2 work list: {reused.meta['S03']['step2']} (the reused page is never consumed)"])

# 1b S03 run normally, then restarted with the same ledger and raw store.
ledger, store = [], H.RawStore()
r1, _ = run(s03["cases"], s03["specs"], ledger=ledger, store=store)
r2, t2 = run(s03["cases"], s03["specs"], ledger=ledger, store=store, session="S2", t0=1000.0)
f1, f2 = r1.results["S03"]["final"], r2.results["S03"]["final"]
item("1b S03: a restart drops the previously parsed step-2 conflict",
     f1["outcome"] == "SELECTION_UNRESOLVED" and f2["outcome"] == "E_SELECTED" and not starts(r2, "S2"),
     [f"session 1: {f1['outcome']}; session 2: {f2['outcome']} {f2['E']}; session-2 requests: {len(starts(r2, 'S2'))}"])

# 2 S14 completed, then restarted under the same authorization and configuration.
s14 = scenario("S14")
ledger, store = [], H.RawStore()
r1, _ = run(s14["cases"], s14["specs"], ledger=ledger, store=store)
r2, _ = run(s14["cases"], s14["specs"], ledger=ledger, store=store, session="S2", t0=1000.0)
pages = lambda r, s: [e["url"].rsplit("-", 1)[-1] for e in starts(r, s) if "-submissions-" in e["url"]]  # noqa: E731
s1_step2 = [u.rsplit("-", 1)[-1] for u in map(FX.purl, r1.meta["S14"]["step2"])]
item("2 S14: the six-page step-2 cap resets across sessions",
     pages(r2, "S2") == ["027.json", "028.json"],
     [f"session 1 step-2 pages: {s1_step2}", f"session 2 requests pages: {pages(r2, 'S2')}"])

# 3a One-second elapsed threshold with an initial 503: the retry starts after backoff crossed the threshold.
c, sp = FX.case("E1", 61, [FX.L("61-A1", "2026-02-10")], rev=[FX.F(*FX.FY25, 1, "61-A1", "2026-02-10")], rfc=None)
sp[FX.surl(61)] = [(503, b"")] + sp[FX.surl(61)]
r, _ = run([c], sp, config={"elapsed_seconds": 1.0})
ts = [e["t"] for e in starts(r)]
item("3a limits checked before backoff: a request starts after the elapsed threshold was crossed",
     ts[:2] == [0.0, 2.05], [f"request start times: {ts}"])

# 3b A completed current-session attempt with bytes=None is not treated as unknown.
r = H.Run([c], H.Transport({}), [], H.RawStore(), session="S1")
r.raw_names = {}
r.log("session_start", authorization="AUTH-SYNTHETIC")
r.log("attempt_start", case="E1", url="u", attempt=1)
r.log("attempt_end", case="E1", url="u", attempt=1, outcome="ok", bytes=None, sha256=None, raw=None)
a = r.acct()
item("3b current-session unknown bytes ignored; another request permitted",
     a["unknown_bytes"] == [] and r.blocked("E1") is None,
     [f"unknown_bytes: {a['unknown_bytes']}; blocked(): {r.blocked('E1')}"])

# 4a A submissions body naming a different CIK is accepted and changes the selected date.
foreign = json.dumps({"cik": "0000000099", "filings": {"recent": FX.cols([FX.L("62-F1", "2026-02-10")]),
                                                      "files": []}}).encode()
c, sp = FX.case("I1", 62, [], rev=[FX.F(*FX.FY25, 100, "62-F1", None), FX.F(*FX.FY24, 90, "62-F0", "2025-02-12")],
                rfc=None)
base, _ = run([c], sp)
sp[FX.surl(62)] = [("ok", foreign)]
r, _ = run([c], sp)
fb, ff = base.results["I1"]["final"], r.results["I1"]["final"]
item("4a a different-CIK submissions record is PARSED and its listing changes the selection",
     r.meta["I1"]["recent_state"] == "PARSED" and ff["E"] == "2025-12-31" and fb["outcome"] == "SELECTION_UNRESOLVED",
     [f"own record without the listing: {fb['outcome']} (candidate {fb['candidate']})",
      f"foreign record (cik 0000000099): recent {r.meta['I1']['recent_state']}; {ff['outcome']} {ff['E']}"])

# 4b A null accession beside a string accession crashes the U_s listing.
c, sp = FX.case("I2", 63, [FX.L(None, "2026-02-10", form="8-K"), FX.L("63-A1", "2026-02-10")],
                rev=[FX.F(*FX.FY25, 1, "63-A1", "2026-02-10")], rfc=None)
try:
    run([c], sp)
    item("4b null accession crashes us_list", False, ["no exception"])
except TypeError as exc:
    item("4b null accession crashes us_list", True, [f"TypeError: {exc}"])

# 5 Two listings of one accession, a 10-K and an 8-K: the report prints only "U_s: 0" with notion (a) COMPLETE.
d5, p5 = FX.filler(64, 1, {1: [FX.L("64-A1", "2026-02-10", form="8-K")]})
c, sp = FX.case("M1", 64, [FX.L("64-A1", "2026-02-10")], d5, p5, rev=[FX.F(*FX.FY25, 1, "64-A1", "2026-02-10")],
                rfc=None)
r, _ = run([c], sp)
res, text = r.results["M1"], "\n".join(H.report(r))
item("5 unresolved filing membership hidden by the report",
     res["listing_conflicts"] == ["64-A1"] and "U_s: 0;" in text and "64-A1" not in text
     and res["notion_a"]["outcome"] == "COMPLETE",
     [f"internal listing_conflicts: {res['listing_conflicts']}; notion (a): {res['notion_a']['outcome']}",
      "report line: " + next(x.strip() for x in H.report(r) if "U_s:" in x)[:90]])

out = ["Reproduction against the original harness (revision 1, 18bc155). Synthetic only; network blocked.",
       "Original files verified byte-for-byte: " + ", ".join(f"{k} {v[:12]}" for k, v in ORIGINAL_PINS.items()), ""]
out += LINES + ["", f"{sum(REPRODUCED)} of {len(REPRODUCED)} reported defects reproduced."]
sys.stdout.write("\n".join(out) + "\n")
sys.exit(0 if all(REPRODUCED) else 1)
