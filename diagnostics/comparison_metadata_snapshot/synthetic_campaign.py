"""Synthetic inputs for the end-to-end integration checks (unmistakably synthetic; no real issuer, CIK or fact).

build(root, kind) writes into a temporary root:
  synthetic_prereg.json   a preregistration marked "synthetic": true and "authorizes_run": false
  reuse/                  a synthetic s0b3-shaped reuse manifest and raw bodies (base "RUN_ROOT")
  script.json             scripted transport behaviours (bodies base64-encoded)
Kinds: main (13 cases SYN01-SYN13), agg_requests, case_bytes, agg_bytes_reduced, elapsed.
Case names are SYNnn and CIKs are 9001+; every value and date is invented.
"""
import base64
import hashlib
import json
import os

import slice_fixtures_r2 as FX2
import harness_r3 as H3

L, F, FY25, FY24 = FX2.L, FX2.F, FX2.FY25, FX2.FY24
UA = "Synthetic Campaign Check synthetic-contact@invalid.test"
LAT = 0.05


def beh(r, latency):
    if r == "timeout":
        return ["connect_timeout", latency]
    if r == "connection":
        return ["connect_refused"]
    if r[0] == "ok":
        return ["ok", r[1], {}, latency]
    return ["status", r[0], r[1], {}, latency]


def enc(x):
    return {"b64": base64.b64encode(x).decode()} if isinstance(x, (bytes, bytearray)) else x


def main_cases():
    """-> list of (case dict, harness-style specs, reuse plan {url: 'body' | '404' | 'refused'}, script overrides)."""
    out = []

    def add(c, s, reuse=None, over=None):
        out.append((c, s, reuse or {}, over or {}))
    c, s = FX2.case("SYN01", 9001, [L("9001-A1", "2026-02-10"), L("9001-A0", "2025-02-12", rd="2024-12-31")],
                    rev=[F(*FY25, 100, "9001-A1", "2026-02-10"), F(*FY24, 90, "9001-A0", "2025-02-12")], rfc=None)
    add(c, s)
    c, s = FX2.case("SYN02", 9002, [L("9002-A1", "2026-02-10")], rev=[F(*FY25, 200, "9002-A1", "2026-02-10")], rfc=None)
    add(c, s, {FX2.surl(9002): "body", FX2.curl(9002, FX2.REV): "body", FX2.curl(9002, FX2.RFC): "404"})
    d, p = FX2.filler(9003, 2)
    c, s = FX2.case("SYN03", 9003, [L("9003-A1", "2026-02-10")], d, p, rev=[F(*FY25, 300, "9003-A1", "2026-02-10")],
                    rfc=None)
    add(c, s, {FX2.surl(9003): "body", FX2.purl(FX2.pname(9003, 1)): "body", FX2.curl(9003, FX2.REV): "body"})
    c, s = FX2.case("SYN04", 9004, [L("9004-A1", "2026-02-10")], rev=[F(*FY25, 400, "9004-A1", "2026-02-10")], rfc=None)
    add(c, s, {FX2.curl(9004, FX2.REV): "refused"})
    d, p = FX2.filler(9005, 21, {21: [L("9005-C1", "2026-10-05")]})
    c, s = FX2.case("SYN05", 9005, [L("9005-C0", "2025-02-12", rd="2024-12-31")], d, p,
                    rev=[F(*FY25, 500, "9005-C1", "2026-02-10"), F(*FY24, 450, "9005-C1", "2026-02-10"),
                         F(*FY24, 450, "9005-C0", "2025-02-12")], rfc=None)
    add(c, s)
    c, s = FX2.case("SYN06", 9006, [L("9006-A1", "2026-02-10")],
                    rev=[F(*FY25, 600, "9006-A1", "2026-02-10"), F("2025-07-01", "2026-06-30", 650, "9006-G2", "2026-09-30")],
                    rfc=None)
    add(c, s)
    d, p = FX2.filler(9007, 1, {1: [L("9007-X", "2026-02-10", form="8-K")]})
    c, s = FX2.case("SYN07", 9007, [L("9007-A1", "2026-02-10"), L("9007-Q1", "2026-09-30", form="10-Q"),
                                    L("9007-X", "2026-02-10")], d, p, rev=[F(*FY25, 700, "9007-A1", "2026-02-10")], rfc=None)
    add(c, s)
    c, s = FX2.FX0.case("SYN08", 9008, [], rev=[F(*FY25, 800, "9008-A1", "2026-02-10")], rfc=None)
    s[FX2.surl(9008)] = [("ok", FX2.sub_body("0000000099", [L("9008-A1", "2026-02-10")]))]
    add(c, s)
    c, s = FX2.case("SYN09", 9009, [L("9009-A1", "2026-02-10")], rev=None, rfc=None)
    s[FX2.curl(9009, FX2.REV)] = [("ok", FX2.concept_body(9999, FX2.REV, [F(*FY25, 900, "9009-A1", "2026-02-10")]))]
    add(c, s)
    d, p = FX2.filler(9010, 6)
    c, s = FX2.case("SYN10", 9010, [L("9010-A1", "2026-02-10")], d, p, rev=[F(*FY25, 1000, "9010-A1", "2026-02-10")],
                    rfc=None)
    q = lambda i: FX2.purl(FX2.pname(9010, i))  # noqa: E731
    body4 = s[q(4)][0][1]
    over = {q(1): [["status", 503, b"busy", {"Retry-After": "60"}, LAT], ["status", 503, b"busy", {}, LAT],
                   ["ok", s[q(1)][0][1], {}, LAT]],
            q(2): [["status", 301, b"", {"Location": "https://data.sec.gov/submissions/elsewhere.json"}, LAT]],
            q(3): [["connect_timeout", LAT], ["ok", s[q(3)][0][1], {}, LAT]],
            q(4): [["reset", body4, 10, {}, LAT], ["ok", body4, {}, LAT]],
            q(5): [["ok", b"<html>not json</html>", {}, LAT]],
            q(6): [["status", 404, b"", {}, LAT]]}
    add(c, s, over=over)
    d, p = FX2.filler(9011, 22)
    c, s = FX2.case("SYN11", 9011, [L("9011-A1", "2026-02-10")], d, p, rev=[F(*FY25, 1100, "9011-A1", "2026-02-10")],
                    rfc=None)
    add(c, s, over={FX2.purl(FX2.pname(9011, i)): [["status", 503, b"", {}, LAT]] for i in range(1, 23)})
    d, p = FX2.filler(9012, 28)
    c, s = FX2.case("SYN12", 9012, [L("9012-A1", "2026-02-10")], d, p, rev=[F(*FY25, 1200, "9012-A1", "2026-02-10")],
                    rfc=None)
    add(c, s)
    c, s = FX2.case("SYN13", 9013, [L(None, "2026-02-10", form="8-K"), L("9013-A1", "2026-02-30")],
                    rev=[F(*FY25, 1300, "9013-A1", "2026-02-10")], rfc=None)
    add(c, s)
    return out


def big_page(cik, i, size):
    """A synthetic archive page padded to about `size` bytes (the padding key is ignored by the page parser)."""
    to = f"2026-09-{30 - i:02d}"
    cols = FX2.cols([L(f"{cik}-F{i:03d}", to, form="8-K")])
    cols["synthetic_padding"] = "x" * size
    return json.dumps(cols).encode()


def budget_cases(kind):
    out = []
    if kind == "agg_requests":
        for n in range(13):
            cik = 9101 + n
            d, p = FX2.filler(cik, 28)
            c, s = FX2.case(f"AGG{n + 1:02d}", cik, [L(f"{cik}-A1", "2026-02-10")], d, p,
                            rev=[F(*FY25, 1, f"{cik}-A1", "2026-02-10")], rfc=None)
            over = {FX2.purl(FX2.pname(cik, i)): [["status", 503, b"", {}, LAT], ["ok", p[FX2.purl(FX2.pname(cik, i))][0][1],
                                                                                 {}, LAT]] for i in (1, 2)}
            out.append((c, s, {}, over))
    elif kind == "case_bytes":
        cik = 9201
        d = [{"name": FX2.pname(cik, i), "filingCount": 1, "filingFrom": f"2026-09-{30 - i:02d}",
              "filingTo": f"2026-09-{30 - i:02d}"} for i in range(1, 7)]
        p = {FX2.purl(FX2.pname(cik, i)): [("ok", big_page(cik, i, 4_000_000))] for i in range(1, 7)}
        c, s = FX2.case("BYT01", cik, [L(f"{cik}-A1", "2026-02-10")], d, p, rev=[F(*FY25, 1, f"{cik}-A1", "2026-02-10")],
                        rfc=None)
        out.append((c, s, {}, {}))
    elif kind == "agg_bytes_reduced":
        for n in range(3):
            cik = 9211 + n
            d = [{"name": FX2.pname(cik, i), "filingCount": 1, "filingFrom": f"2026-09-{30 - i:02d}",
                  "filingTo": f"2026-09-{30 - i:02d}"} for i in (1, 2)]
            p = {FX2.purl(FX2.pname(cik, i)): [("ok", big_page(cik, i, 1_000_000))] for i in (1, 2)}
            c, s = FX2.case(f"ABY{n + 1:02d}", cik, [L(f"{cik}-A1", "2026-02-10")], d, p,
                            rev=[F(*FY25, 1, f"{cik}-A1", "2026-02-10")], rfc=None)
            out.append((c, s, {}, {}))
    elif kind == "elapsed":
        for n in range(13):
            cik = 9301 + n
            d, p = FX2.filler(cik, 28)
            c, s = FX2.case(f"ELA{n + 1:02d}", cik, [L(f"{cik}-A1", "2026-02-10")], d, p,
                            rev=[F(*FY25, 1, f"{cik}-A1", "2026-02-10")], rfc=None)
            out.append((c, s, {}, {}))
    return out


CONFIG = {"main": {}, "agg_requests": {}, "case_bytes": {}, "elapsed": {},
          "agg_bytes_reduced": {"aggregate_bytes": 2_500_000}}           # REDUCED SCALE (Q-AB), labelled as such
LATENCY = {"elapsed": 29.0}


def build(root, kind="main", extra_reuse=None):
    """extra_reuse: {url: "body"} delivered by reuse instead of the transport (used by the delivery-mix invariant)."""
    cases = main_cases() if kind == "main" else budget_cases(kind)
    if extra_reuse:
        cases = [(c, s, dict(r, **{u: v for u, v in extra_reuse.items() if u in s}), o) for c, s, r, o in cases]
    latency = LATENCY.get(kind, LAT)
    reuse_dir = os.path.join(root, "reuse")
    os.makedirs(os.path.join(reuse_dir, "raw"), exist_ok=True)
    entries, script, census = [], {}, []
    for pos, (c, specs, reuse, over) in enumerate(cases, start=1):
        case_reuse = {"submissions": [], "archive_pages": [], "revenue_concepts": []}
        for url, seq in specs.items():
            plan = reuse.get(url)
            if plan is None:
                script[url] = [beh(r, latency) for r in seq]
                continue
            body = seq[0][1] if seq and isinstance(seq[0], tuple) and seq[0][0] == "ok" else b""
            group = "submissions" if url.endswith(f"CIK{c['cik']:010d}.json") else (
                "revenue_concepts" if "/companyconcept/" in url else "archive_pages")
            kind_ = {"submissions": "submissions", "archive_pages": "submissions_page"}.get(group, "companyconcept")
            e = {"bytes": None, "cik": c["cik"], "concept": None, "http_status": 200, "kind": kind_, "local_path": None,
                 "note": "attempt 1", "retrieved_at": "2026-10-11T00:00:00+00:00", "sha256": None, "ticker": c["name"],
                 "url": url}
            if plan == "404":
                e.update(http_status=404, note="attempt 1: HTTP 404")
            else:
                name = f"reuse/raw/{hashlib.sha256(url.encode()).hexdigest()[:16]}.json"   # relative to the run root
                with open(os.path.join(root, name), "wb") as f:
                    f.write(body)
                e.update(bytes=len(body), local_path=name, sha256=hashlib.sha256(body).hexdigest())
                if plan == "refused":
                    with open(os.path.join(root, name), "ab") as f:
                        f.write(b" ")                        # the frozen hash no longer matches: REUSE_REFUSED
            entries.append(e)
            case_reuse[group].append(e)
        for url, seq in over.items():
            script[url] = seq
        census.append({"position": pos, "case": c["name"], "cik": c["cik"], "reuse": case_reuse})
    man = json.dumps({"entries": entries, "synthetic": True}, sort_keys=True).encode()
    with open(os.path.join(reuse_dir, "manifest.json"), "wb") as f:
        f.write(man)
    prereg = {"artifact": "synthetic_test_preregistration", "synthetic": True, "authorizes_run": False,
              "status": "SYNTHETIC TEST INPUT ONLY", "run_id": f"RUN-SYNTHETIC-{kind.upper()}",
              "authorization": "AUTH-SYNTHETIC-CAMPAIGN", "T": H3.T.isoformat(),
              "configuration": dict({k: (list(v) if isinstance(v, tuple) else v) for k, v in H3.D6_CONFIG.items()},
                                    **CONFIG[kind]),
              "census": {"cases": census}, "census_E": {"status": "UNRESOLVED", "question": "Q-CE (synthetic run)"},
              "reuse_source": {"manifest": "reuse/manifest.json", "base": "RUN_ROOT",
                               "manifest_sha256": hashlib.sha256(man).hexdigest()},
              "synthetic_user_agent": UA}
    with open(os.path.join(root, "synthetic_prereg.json"), "wb") as f:
        f.write(json.dumps(prereg, sort_keys=True, indent=1).encode())
    with open(os.path.join(root, "script.json"), "wb") as f:
        f.write(json.dumps({"script": {u: [[enc(x) for x in b] for b in seq] for u, seq in sorted(script.items())},
                            "latency": latency}, sort_keys=True).encode())
    return os.path.join(root, "synthetic_prereg.json"), os.path.join(root, "script.json")
