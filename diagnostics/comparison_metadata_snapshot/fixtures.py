"""Synthetic fixtures for the metadata/snapshot slice harness. Every CIK, accession, value and date is invented.

Expected results are stated by hand, as literals, from the corrected design (proposal Revision 3, §3.3-§3.4,
§5.1-§5.5). Nothing here is computed by the evaluator under test. No real issuer fact is read.
"""
import datetime as dt
import json

KEYS = ("accessionNumber", "filingDate", "reportDate", "form", "primaryDocument")


def L(acc, fd, form="10-K", rd="2025-12-31", doc="doc.htm"):
    return {"accessionNumber": acc, "filingDate": fd, "reportDate": rd, "form": form, "primaryDocument": doc}


def cols(listings):
    return {k: [x[k] for x in listings] for k in KEYS}


def recent_body(listings, files=()):
    return json.dumps({"cik": "synthetic", "filings": {"recent": cols(listings), "files": list(files)}}).encode()


def page_body(listings):
    return json.dumps(cols(listings)).encode()


def F(start, end, val, accn, filed, form="10-K"):
    f = {"end": end, "val": val, "accn": accn, "form": form, "filed": filed}
    if start is not None:
        f["start"] = start
    return {k: v for k, v in f.items() if v is not None or k == "val"}


def concept_body(cik, tag, facts, unit="USD"):
    return json.dumps({"cik": cik, "taxonomy": "us-gaap", "tag": tag, "units": {unit: facts}}).encode()


REV, RFC = "Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax"


def curl(cik, tag):
    return f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik:010d}/us-gaap/{tag}.json"


def surl(cik):
    return f"https://data.sec.gov/submissions/CIK{cik:010d}.json"


def purl(name):
    return f"https://data.sec.gov/submissions/{name}"


def pname(cik, i):
    return f"CIK{cik:010d}-submissions-{i:03d}.json"


def filler(cik, n, extra=None):
    """n archive descriptors and bodies inside the step-1 window. Page i has filingTo = 2026-09-30 - 7(i-1) days
    and a 7-day range, so page order is page 1, 2, ..., n. extra: {i: [listings]} added to page i."""
    descs, specs = [], {}
    for i in range(1, n + 1):
        to = dt.date(2026, 9, 30) - dt.timedelta(days=7 * (i - 1))
        frm = to - dt.timedelta(days=6)
        name = pname(cik, i)
        descs.append({"name": name, "filingCount": 1, "filingFrom": frm.isoformat(), "filingTo": to.isoformat()})
        rows = [L(f"{cik}-F{i:03d}", to.isoformat(), form="8-K")] + (extra or {}).get(i, [])
        specs[purl(name)] = [("ok", page_body(rows))]
    return descs, specs


def case(name, cik, recent, files=(), pages=None, rev=None, rfc=None, census_E="n/a"):
    """rev / rfc: a list of facts (HTTP 200 body), None (HTTP 404), or an explicit per-attempt spec list."""
    specs = {surl(cik): [("ok", recent_body(recent, files))]}
    specs.update(pages or {})
    for tag, val in ((REV, rev), (RFC, rfc)):
        if val is None:
            specs[curl(cik, tag)] = [(404, b"")]
        elif val and isinstance(val[0], (tuple, str)):                 # an explicit per-attempt spec list
            specs[curl(cik, tag)] = val
        else:
            specs[curl(cik, tag)] = [("ok", concept_body(cik, tag, val))]
    return {"name": name, "cik": cik, "census_E": census_E}, specs


FY25 = ("2025-01-01", "2025-12-31")      # 364 elapsed days: ANNUAL
FY24 = ("2024-01-01", "2024-12-31")      # 365: ANNUAL
FY23 = ("2023-01-01", "2023-12-31")      # 364: ANNUAL


# --------------------------------------------------------------------------------------------------------------
# End-to-end scenarios. Each: cases, transport specs, optional config, and hand-stated expectations.
def scenarios():
    out = []

    # S01 baseline: E from a 10-K listed in the recent block; the second concept is a recorded 404.
    c, s = case("S01", 1, [L("1-A1", "2026-02-10"), L("1-A0", "2025-02-12", rd="2024-12-31")],
                rev=[F(*FY25, 100, "1-A1", "2026-02-10"), F(*FY24, 90, "1-A1", "2026-02-10"),
                     F(*FY24, 90, "1-A0", "2025-02-12")], rfc=None)
    out.append({"id": "S01 baseline", "cases": [c], "specs": s, "expect": {"S01": {
        "final": ("E_SELECTED", "2025-12-31", "CONFIRMED"), "pass1": "E_SELECTED", "W": "2025-12-31",
        "notion_a": "COMPLETE", "U_s": ["1-A1"], "requests": 3, "filed_only": False}}})

    # S02 E older than the step-1 window: pass 1 rests on `filed`; step 2 retrieves the old page; it agrees.
    old = [{"name": pname(2, 1), "filingCount": 1, "filingFrom": "2023-01-01", "filingTo": "2024-06-30"}]
    c, s = case("S02", 2, [L("2-X", "2026-05-01", form="8-K")], old,
                {purl(pname(2, 1)): [("ok", page_body([L("2-B1", "2024-02-15", rd="2023-12-31")]))]},
                rev=[F(*FY23, 50, "2-B1", "2024-02-15")], rfc=None)
    out.append({"id": "S02 E older than the step-1 window, agreement", "cases": [c], "specs": s, "expect": {"S02": {
        "final": ("E_SELECTED", "2023-12-31", "CONFIRMED"), "pass1": "E_SELECTED", "W": "2023-12-31",
        "notion_a": "COMPLETE", "requests": 4, "filed_only": False, "pass1_basis": "FILED_ONLY"}}})

    # S03 same, but the late page disagrees with `filed`: the only support is invalidated.
    c, s = case("S03", 3, [L("3-X", "2026-05-01", form="8-K")],
                [{"name": pname(3, 1), "filingCount": 1, "filingFrom": "2023-01-01", "filingTo": "2024-06-30"}],
                {purl(pname(3, 1)): [("ok", page_body([L("3-B1", "2024-02-16", rd="2023-12-31")]))]},
                rev=[F(*FY23, 50, "3-B1", "2024-02-15")], rfc=None)
    out.append({"id": "S03 E older than the step-1 window, late disagreement", "cases": [c], "specs": s,
                "expect": {"S03": {"final": ("SELECTION_UNRESOLVED", None, "LATE_EVIDENCE_CHANGE"),
                                   "candidate": None, "pass1": "E_SELECTED", "W": "2023-12-31",
                                   "notion_a": "COMPLETE", "notion_label": "PROVISIONAL_WINDOW_ONLY",
                                   "U_s": "NOT_ASSESSED_PREREQUISITE: SELECTION_UNRESOLVED"}}})

    # S04 late conflict across the cutoff (filed before T, step-2 listing after T), one supporting accession.
    # Page 21 is capped in step 1 and retrieved in step 2. Its range does not cover the listing's date; the
    # algorithm does not use ranges to judge listings, so this synthetic inconsistency is deliberate.
    d, p = filler(4, 21, {21: [L("4-C1", "2026-10-05")]})
    c, s = case("S04", 4, [L("4-C0", "2025-02-12", rd="2024-12-31")], d, p,
                rev=[F(*FY25, 100, "4-C1", "2026-02-10"), F(*FY24, 90, "4-C1", "2026-02-10"),
                     F(*FY24, 90, "4-C0", "2025-02-12")], rfc=None)
    out.append({"id": "S04 late conflict at E, no other support", "cases": [c], "specs": s, "expect": {"S04": {
        "final": ("SELECTION_UNRESOLVED", None, "LATE_EVIDENCE_CHANGE"), "candidate": "2024-12-31",
        "pass1": "E_SELECTED", "W": "2025-12-31", "step1_cap": [pname(4, 21)], "step2": [pname(4, 21)],
        "notion_a": "COMPLETE", "notion_label": "PROVISIONAL_WINDOW_ONLY", "requests": 24,
        "blocker_reason": ("Revenues/USD[0]", "AVAILABILITY_CONFLICT")}}})

    # S05 the same late conflict, but a 10-K/A (listed consistently in the recent block) also reports FY2025.
    d, p = filler(5, 21, {21: [L("5-C1", "2026-10-05")]})
    c, s = case("S05", 5, [L("5-C2", "2026-03-01", form="10-K/A"), L("5-C0", "2025-02-12", rd="2024-12-31")], d, p,
                rev=[F(*FY25, 100, "5-C1", "2026-02-10"), F(*FY24, 90, "5-C1", "2026-02-10"),
                     F(*FY25, 100, "5-C2", "2026-03-01", form="10-K/A"), F(*FY24, 90, "5-C0", "2025-02-12")],
                rfc=None)
    out.append({"id": "S05 late conflict at E, another accession supports E", "cases": [c], "specs": s,
                "expect": {"S05": {"final": ("E_SELECTED", "2025-12-31", "CONFIRMED"), "pass1": "E_SELECTED",
                                   "blockers_at_C": ["Revenues/USD[0]"], "support_at_C": ["Revenues/USD[2]"],
                                   "validation": "NOT_ASSESSED: CAPABILITY_ABSENT"}}})

    # S06 reverse direction: `filed` after T on a newer annual row, step-2 listing before T. Still blocked.
    jun = [F("2025-07-01", "2026-06-30", 120, "6-D2", "2026-10-05"),
           F("2024-07-01", "2025-06-30", 110, "6-D1", "2025-08-20")]
    d, p = filler(6, 21, {21: [L("6-D2", "2026-09-15", rd="2026-06-30")]})
    c, s = case("S06", 6, [L("6-D1", "2025-08-20", rd="2025-06-30")], d, p, rev=jun, rfc=None)
    out.append({"id": "S06 newer row filed after T, late listing before T", "cases": [c], "specs": s,
                "expect": {"S06": {"final": ("SELECTION_UNRESOLVED", None, "REMAINED_UNRESOLVED"),
                                   "candidate": "2025-06-30", "pass1": "SELECTION_UNRESOLVED", "W": "2025-06-30",
                                   "pass1_blocker": ("Revenues/USD[0]", "AVAILABILITY_UNRESOLVED"),
                                   "blocker_reason": ("Revenues/USD[0]", "AVAILABILITY_CONFLICT")}}})

    # S07 late resolution: the newer row has no `filed`; a step-2 listing supplies its date, before T.
    d, p = filler(7, 21, {21: [L("7-F1", "2026-02-10")]})
    c, s = case("S07", 7, [L("7-F0", "2025-02-12", rd="2024-12-31")], d, p,
                rev=[F(*FY25, 100, "7-F1", None), F(*FY24, 90, "7-F0", "2025-02-12")], rfc=None)
    out.append({"id": "S07 late resolution moves E later", "cases": [c], "specs": s, "expect": {"S07": {
        "final": ("E_SELECTED", "2025-12-31", "LATE_RESOLUTION"), "pass1": "SELECTION_UNRESOLVED",
        "W": "2024-12-31", "notion_a": "COMPLETE", "pass2_basis": "LISTING_ONLY"}}})

    # S08 absent W: both concepts are recorded 404s. Bounded NO_VISIBLE outcome; no step 2; no window.
    old = [{"name": pname(8, 1), "filingCount": 1, "filingFrom": "2019-01-01", "filingTo": "2020-12-31"}]
    c, s = case("S08", 8, [L("8-X", "2026-05-01", form="8-K")], old,
                {purl(pname(8, 1)): [("ok", page_body([L("8-OLD", "2020-02-01")]))]}, rev=None, rfc=None)
    out.append({"id": "S08 absent W, two recorded 404s", "cases": [c], "specs": s, "expect": {"S08": {
        "final": ("NO_VISIBLE_ANNUAL_REVENUE", None, None), "pass1": "NO_VISIBLE_ANNUAL_REVENUE", "W": None,
        "notion_a": "NOT_ASSESSED_PREREQUISITE", "notion_reasons": ["NO_WINDOW"], "requests": 3,
        "no_calls": [purl(pname(8, 1))], "U_s": "NOT_ASSESSED_PREREQUISITE: NO_VISIBLE_ANNUAL_REVENUE"}}})

    # S09 absent W: the only annual row is newer and unresolved (filed 2026-09-30). No candidate.
    c, s = case("S09", 9, [L("9-X", "2026-05-01", form="8-K")], old,
                {purl(pname(8, 1)): [("ok", page_body([]))]},
                rev=[F("2025-07-01", "2026-06-30", 10, "9-G1", "2026-09-30")], rfc=None)
    out.append({"id": "S09 absent W, unresolved with no candidate", "cases": [c], "specs": s, "expect": {"S09": {
        "final": ("SELECTION_UNRESOLVED", None, "REMAINED_UNRESOLVED"), "candidate": None, "W": None,
        "notion_a": "NOT_ASSESSED_PREREQUISITE", "notion_reasons": ["NO_WINDOW"], "requests": 3}}})

    # S10 failed second concept: three 503s. S11: malformed 200 (not retried). S12: mismatched tag.
    for sid, cik, spec, st, n in (("S10", 10, [(503, b"busy")] * 3, "UNAVAILABLE", 3),
                                  ("S11", 11, [("ok", b"{not json")], "UNPARSEABLE", 1),
                                  ("S12", 12, None, "UNPARSEABLE", 1)):
        if spec is None:
            spec = [("ok", concept_body(12, "Revenues", []))]           # the body names the wrong tag
        c, s = case(sid, cik, [L(f"{cik}-A1", "2026-02-10")], rev=[F(*FY25, 100, f"{cik}-A1", "2026-02-10")],
                    rfc=spec)
        out.append({"id": f"{sid} failed second concept ({st})", "cases": [c], "specs": s, "expect": {sid: {
            "final": ("SELECTION_UNRESOLVED", None, "REMAINED_UNRESOLVED"), "candidate": "2025-12-31",
            "concept_state": (RFC, st), "attempts": (curl(cik, RFC), n)}}})

    # S13 caps: 26 window pages -> 20 in step 1, 6 capped then all 6 retrieved in step 2 (29 requests).
    d, p = filler(13, 26)
    c, s = case("S13", 13, [L("13-A1", "2026-02-10")], d, p, rev=[F(*FY25, 1, "13-A1", "2026-02-10")], rfc=None)
    out.append({"id": "S13 step-1 cap then step 2 completes", "cases": [c], "specs": s, "expect": {"S13": {
        "final": ("E_SELECTED", "2025-12-31", "CONFIRMED"), "step1_cap": [pname(13, i) for i in range(21, 27)],
        "step2": [pname(13, i) for i in range(21, 27)], "notion_a": "COMPLETE", "requests": 29}}})

    # S14 caps: 28 window pages -> 8 capped, 6 retrieved in step 2, 2 left at CAP; notion (a) INCOMPLETE.
    d, p = filler(14, 28)
    c, s = case("S14", 14, [L("14-A1", "2026-02-10")], d, p, rev=[F(*FY25, 1, "14-A1", "2026-02-10")], rfc=None)
    out.append({"id": "S14 step-2 cap leaves pages at CAP", "cases": [c], "specs": s, "expect": {"S14": {
        "final": ("E_SELECTED", "2025-12-31", "CONFIRMED"), "step2": [pname(14, i) for i in range(21, 27)],
        "notion_a": "INCOMPLETE", "notion_reasons": [f"CAP:{pname(14, 27)}", f"CAP:{pname(14, 28)}"],
        "requests": 29}}})

    # S15 retries and responses, on six window pages.
    d, p = filler(15, 6)
    p[purl(pname(15, 1))] = [(503, b"x"), (503, b"x"), p[purl(pname(15, 1))][0]]
    p[purl(pname(15, 2))] = [(429, b"")] * 3
    p[purl(pname(15, 3))] = [(403, b"")]
    p[purl(pname(15, 4))] = ["timeout", p[purl(pname(15, 4))][0]]
    p[purl(pname(15, 5))] = ["connection"] * 3
    p[purl(pname(15, 6))] = [("ok", b"<html>not json</html>")]
    c, s = case("S15", 15, [L("15-A1", "2026-02-10")], d, p, rev=[F(*FY25, 1, "15-A1", "2026-02-10")], rfc=None)
    out.append({"id": "S15 retries, final statuses, backoff and pacing", "cases": [c], "specs": s, "expect": {"S15": {
        "page_states": {pname(15, 1): "PARSED", pname(15, 2): "UNAVAILABLE", pname(15, 3): "UNAVAILABLE",
                        pname(15, 4): "PARSED", pname(15, 5): "UNAVAILABLE", pname(15, 6): "UNPARSEABLE"},
        "attempt_counts": {purl(pname(15, 1)): 3, purl(pname(15, 2)): 3, purl(pname(15, 3)): 1,
                           purl(pname(15, 4)): 2, purl(pname(15, 5)): 3, purl(pname(15, 6)): 1,
                           curl(15, RFC): 1},
        "concept_state": (RFC, "NO_SUCH_CONCEPT"), "backoff": (purl(pname(15, 1)), 2.0, 4.0)}}})

    # S16 an unusable descriptor overlapping the window, and two listings naming different primary documents.
    d, p = filler(16, 1, {1: [L("16-A1", "2026-02-10", doc="other.htm")]})
    d = d + [{"name": "bad/name.json", "filingCount": 1, "filingFrom": "2026-01-01", "filingTo": "2026-03-31"}]
    c, s = case("S16", 16, [L("16-A1", "2026-02-10", doc="main.htm")], d, p,
                rev=[F(*FY25, 1, "16-A1", "2026-02-10")], rfc=None)
    out.append({"id": "S16 unusable descriptor and competing primary-document bindings", "cases": [c], "specs": s,
                "expect": {"S16": {"final": ("E_SELECTED", "2025-12-31", "CONFIRMED"), "notion_a": "INCOMPLETE",
                                   "notion_reasons": ["DESCRIPTOR_UNUSABLE:files[1]"], "U_s": ["16-A1"],
                                   "bindings": {"16-A1": ["main.htm", "other.htm"]}}}})

    # S17 the recent block is unparseable: no Q can be formed; selection rests on `filed` alone.
    c, s = case("S17", 17, [], rev=[F(*FY25, 1, "17-A1", "2026-02-10")], rfc=None)
    s[surl(17)] = [("ok", b'{"filings": {"recent": {}}}')]
    out.append({"id": "S17 unparseable recent block", "cases": [c], "specs": s, "expect": {"S17": {
        "final": ("E_SELECTED", "2025-12-31", "CONFIRMED"), "filed_only": True, "notion_a": "INCOMPLETE",
        "notion_reasons": ["RECENT_BLOCK:UNPARSEABLE"], "requests": 3}}})
    return out


# --------------------------------------------------------------------------------------------------------------
# Limits: config overrides used only to exercise the mechanism (the approved D6 values are checked separately).
def limit_scenarios():
    out = []
    d, p = filler(21, 6)
    p[purl(pname(21, 1))] = [(503, b"")] * 3
    c, s = case("L1", 21, [L("21-A1", "2026-02-10")], d, p, rev=[F(*FY25, 1, "21-A1", "2026-02-10")], rfc=None)
    c2, s2 = case("L1b", 22, [L("22-A1", "2026-02-10")], rev=[F(*FY25, 1, "22-A1", "2026-02-10")], rfc=None)
    s.update(s2)
    out.append({"id": "L1 per-case request limit (5): retries consume it; another case is unaffected",
                "cases": [c, c2], "specs": s, "config": {"per_case_requests": 5},
                "expect": {"L1": {"requests_case": 5, "page_states": {pname(21, 2): "PARSED",
                                                                     pname(21, 3): "LIMIT: PER_CASE_REQUESTS"},
                                  "concept_state": (REV, "LIMIT: PER_CASE_REQUESTS"),
                                  "final": ("SELECTION_UNRESOLVED", None, "REMAINED_UNRESOLVED")},
                           "L1b": {"final": ("E_SELECTED", "2025-12-31", "CONFIRMED")}}})
    a, sa = case("L2a", 23, [L("23-A1", "2026-02-10")], rev=[F(*FY25, 1, "23-A1", "2026-02-10")], rfc=None)
    b, sb = case("L2b", 24, [L("24-A1", "2026-02-10")], rev=[F(*FY25, 1, "24-A1", "2026-02-10")], rfc=None)
    sa.update(sb)
    out.append({"id": "L2 aggregate request limit (5) across cases", "cases": [a, b], "specs": sa,
                "config": {"aggregate_requests": 5},
                "expect": {"L2a": {"final": ("E_SELECTED", "2025-12-31", "CONFIRMED")},
                           "L2b": {"concept_state": (RFC, "LIMIT: AGGREGATE_REQUESTS"),
                                   "final": ("SELECTION_UNRESOLVED", None, "REMAINED_UNRESOLVED")},
                           "_aggregate": 5,
                           "_order": [("L2a", surl(23)), ("L2b", surl(24)), ("L2a", curl(23, REV)),
                                      ("L2a", curl(23, RFC)), ("L2b", curl(24, REV))]}})
    a, sa = case("L5a", 27, [L("27-A1", "2026-02-10")], rev=[F(*FY25, 1, "27-A1", "2026-02-10")], rfc=None)
    b, sb = case("L5b", 28, [L("28-A1", "2026-02-10")], rev=[F(*FY25, 1, "28-A1", "2026-02-10")], rfc=None)
    sa.update(sb)
    # Threshold one byte above case L5a's recent block (fixture size): L5b's recent block crosses it in flight.
    out.append({"id": "L5 aggregate byte threshold across cases", "cases": [a, b], "specs": sa,
                "config": {"aggregate_bytes": len(sa[surl(27)][0][1]) + 1},
                "expect": {"L5a": {"concept_state": (REV, "LIMIT: AGGREGATE_BYTES")},
                           "L5b": {"concept_state": (REV, "LIMIT: AGGREGATE_BYTES")}, "_aggregate": 2}})
    d, p = filler(25, 3)
    c, s = case("L3", 25, [L("25-A1", "2026-02-10")], d, p, rev=[F(*FY25, 1, "25-A1", "2026-02-10")], rfc=None)
    # Threshold one byte above the recent block's own size (known from the fixture body, not the harness): the
    # recent block leaves the case under it, page 1 is started under it and crosses it, page 2 is refused.
    recent_len = len(s[surl(25)][0][1])
    out.append({"id": "L3 per-case byte threshold: the in-flight response may overshoot by one response",
                "cases": [c], "specs": s, "config": {"case_bytes": recent_len + 1},
                "expect": {"L3": {"page_states": {pname(25, 1): "PARSED", pname(25, 2): "LIMIT: CASE_BYTES"},
                                  "overshoot_at_most_one_response": True}}})
    d, p = filler(26, 3)
    c, s = case("L4", 26, [L("26-A1", "2026-02-10")], d, p, rev=[F(*FY25, 1, "26-A1", "2026-02-10")], rfc=None)
    out.append({"id": "L4 elapsed threshold (10 s, 4 s per response)", "cases": [c], "specs": s,
                "config": {"elapsed_seconds": 10.0}, "latency": 4.0,
                "expect": {"L4": {"requests_case": 3, "page_states": {pname(26, 2): "PARSED",
                                                                     pname(26, 3): "LIMIT: ELAPSED"}}}})
    return out


def restart_case():
    d, p = filler(31, 3)
    return case("R", 31, [L("31-A1", "2026-02-10")], d, p, rev=[F(*FY25, 1, "31-A1", "2026-02-10")], rfc=None)


# Reuse: a synthetic s0b3-shaped manifest. Entries are exact; two recorded 404s have no body file.
def reuse_manifest(cik, recent_bytes, rev_bytes):
    return {"entries": [
        {"bytes": len(recent_bytes), "cik": cik, "concept": None, "http_status": 200, "kind": "submissions",
         "local_path": "raw/sub.json", "note": "attempt 1", "retrieved_at": "2026-10-11T01:00:00+00:00",
         "sha256": None, "ticker": "SYN", "url": surl(cik)},
        {"bytes": len(rev_bytes), "cik": cik, "concept": "us-gaap:Revenues", "http_status": 200,
         "kind": "companyconcept", "local_path": "raw/rev.json", "note": "attempt 1",
         "retrieved_at": "2026-10-11T01:00:01+00:00", "sha256": None, "ticker": "SYN", "url": curl(cik, REV)},
        {"bytes": None, "cik": cik, "concept": f"us-gaap:{RFC}", "http_status": 404, "kind": "companyconcept",
         "local_path": None, "note": "attempt 1: HTTP 404", "retrieved_at": "2026-10-11T01:00:02+00:00",
         "sha256": None, "ticker": "SYN", "url": curl(cik, RFC)},
    ]}
