"""Synthetic fixtures for workflow.py (offline preparation only).

Every CIK, accession, filing, page, date, response, E outcome, net-debt outcome, calendar outcome and review reading
here is invented. The submissions shapes (a `filings.recent` column block; `filings.files` descriptors with `name`,
`filingCount`, `filingFrom`, `filingTo`; archive pages as column blocks) follow the structure of the retained SEC
records; no value was taken from them. Review readings are fixture inputs that demonstrate workflow behaviour only;
they are not, and do not stand in for, either human reviewer.
"""
import json

KEYS = ("accessionNumber", "filingDate", "reportDate", "form", "primaryDocument")
GENEROUS = {"per_case": {"SEC": 1000, "CAL": 100, "PRICE": 100}, "source_requests": {}, "source_bytes": {},
            "source_elapsed": {}, "aggregate_requests": None, "aggregate_bytes": None, "aggregate_elapsed": None,
            "aggregate_cost": 0.0001, "reviewer_case_hours": 100.0, "reviewer_total_hours": 1000.0}
ORDER = [f"{p}{i:02d}" for p in ("M", "F", "L", "W", "G", "Q", "V", "X", "Y") for i in range(1, 10)]


def limits(**kw):
    out = json.loads(json.dumps(GENEROUS))
    for k, v in kw.items():
        if isinstance(v, dict):
            out[k].update(v)
        else:
            out[k] = v
    return out


def cols(rows):
    return {k: [r[i] for r in rows] for i, k in enumerate(KEYS)}


def acc(cik, n):
    return f"{cik}-26-{n:06d}"


def page(cik, n):
    return f"CIK{cik}-submissions-{n:03d}.json"


def case(cid, cik, *, recent, files=(), pages=None, responses=None, e="2025-12-31", n2="SOLVED", trading=True,
         calendar=None, filings=None, reviews=None, r2_items=None, security="SET", concepts=("revenue", "debt_cash"),
         sic="2000", financial_sic_flags=(), price_basis=None, raw_recent=None, index_bodies=None):
    """recent and pages: lists of (accession, filingDate, reportDate, form, primaryDocument)."""
    sub = {"cik": cik, "sic": sic, "tickers": [f"SYN{cid}"], "filings": {"recent": cols(recent), "files": list(files)}}
    bodies = {f"sec:submissions/CIK{cik}.json": raw_recent if raw_recent is not None
              else json.dumps(sub, sort_keys=True).encode()}
    for name, rows in (pages or {}).items():
        bodies[f"sec:submissions/{name}"] = json.dumps(cols(rows), sort_keys=True).encode()
    filings = filings or {}
    for a in {r[0] for r in recent} | {r[0] for rows in (pages or {}).values() for r in rows}:
        body = (index_bodies or {}).get(a, {"instance": f"{a}_htm.xml"})
        bodies[f"sec:archives/{a}/index.json"] = json.dumps(body, sort_keys=True).encode()
    return {"id": cid, "cik": cik, "security": None if security is None else f"SYN{cid}-SEC",
            "exchange": "SYNTH-X", "e": {"outcome": "SELECTED", "E": e} if isinstance(e, str) else e, "n2": n2,
            "calendar": dict({"trading": trading}, **(calendar or {})), "filings": filings,
            "reviews": reviews or {}, "r2_items": r2_items if r2_items is not None else
            [{"id": "c5", "row": "C5_CLAIMS"}, {"id": "map", "row": "MAPPING"}],
            "concepts": list(concepts), "financial_sic_flags": list(financial_sic_flags),
            "price_basis": price_basis, "responses": responses or {}, "_bodies": bodies}


def r2_reviews(**extra):
    out = {"c5": {"readings": {"A": "NOT_EXCLUDE", "B": "NOT_EXCLUDE"}, "hours": {"A": 0.0, "B": 0.0}},
           "map": {"readings": {"A": "NOT_EXCLUDE", "B": "NOT_EXCLUDE"}, "hours": {"A": 0.0, "B": 0.0}}}
    out.update(extra)
    return out


CAND = {"facts": {"candidates": ["CSO@E"]}}

# --------------------------------------------------------------------------------------------------------------
# S1: metadata ordering, overlap, equal keys, unknown and malformed descriptors, repeated accessions.
C1 = "9000000001"
C2 = "9000000002"
C3 = "9000000003"
S1 = {
    "id": "S1", "title": "metadata: sufficiency, overlap, equal keys, unknown ranges, unusable descriptors, repeats",
    "exercises": ["initial retrieval sufficient (M01)", "overlapping pages, equal order keys, step-2 order (M02)",
                  "unknown, malformed and inverted ranges; unusable names; duplicate-name conflict (M03)",
                  "repeated accessions agreeing and conflicting; older reportDate inside the window; a filing whose "
                  "bound falls after T (M01)"],
    "limits": limits(), "latency": {}, "cost": {}, "case_order": ORDER,
    "cases": [
        case("M01", C1,
             recent=[(acc(C1, 1), "2026-02-10", "2025-12-31", "10-K", "a1.htm"),
                     (acc(C1, 2), "2026-05-05", "2026-03-31", "10-Q", "a2.htm"),
                     (acc(C1, 3), "2026-01-20", "", "8-K", "a3.htm"),
                     (acc(C1, 4), "2026-09-30", "2026-06-30", "10-Q", "a4.htm"),
                     (acc(C1, 5), "2026-03-01", "2024-12-31", "10-K/A", "a5.htm")],
             files=[{"name": page(C1, 1), "filingCount": 40, "filingFrom": "2015-01-01", "filingTo": "2025-03-31"},
                    {"name": page(C1, 2), "filingCount": 40, "filingFrom": "2025-06-01", "filingTo": "2026-01-31"}],
             pages={page(C1, 1): [(acc(C1, 9), "2020-02-01", "2019-12-31", "10-K", "a9.htm")],
                    page(C1, 2): [(acc(C1, 1), "2026-02-10", "2025-12-31", "10-K", "a1.htm"),
                                  (acc(C1, 2), "2026-05-05", "2026-02-28", "10-Q", "a2.htm")]},
             filings={acc(C1, 1): CAND}, reviews=r2_reviews()),
        case("M02", C2, e="2023-06-30",
             recent=[(acc(C2, 1), "2023-08-01", "2023-06-30", "10-K", "b1.htm")],
             files=[{"name": page(C2, 1), "filingCount": 9, "filingFrom": "2024-01-01", "filingTo": "2025-06-30"},
                    {"name": page(C2, 3), "filingCount": 9, "filingFrom": "2022-01-01", "filingTo": "2024-03-31"},
                    {"name": page(C2, 2), "filingCount": 9, "filingFrom": "2022-01-01", "filingTo": "2024-03-31"},
                    {"name": page(C2, 4), "filingCount": 9, "filingFrom": "2023-05-01", "filingTo": "2023-12-31"},
                    {"name": page(C2, 5), "filingCount": 9, "filingFrom": "2010-01-01", "filingTo": "2015-12-31"}],
             pages={page(C2, 1): [], page(C2, 2): [(acc(C2, 7), "2023-11-01", "2023-09-30", "10-Q", "b7.htm")],
                    page(C2, 3): [(acc(C2, 7), "2023-11-01", "2023-09-30", "10-Q/A", "b7.htm")],
                    page(C2, 4): [], page(C2, 5): []},
             filings={acc(C2, 1): CAND}, reviews=r2_reviews()),
        case("M03", C3,
             recent=[(acc(C3, 1), "2026-02-12", "2025-12-31", "10-K", "c1.htm")],
             files=[{"name": page(C3, 1), "filingCount": 5, "filingFrom": "2025-06-01", "filingTo": "2026-09-01"},
                    {"name": page(C3, 7), "filingCount": 5, "filingTo": "2026-03-01"},
                    {"name": page(C3, 6), "filingCount": 5, "filingFrom": "2025-13-40", "filingTo": "2026-01-01"},
                    {"name": page(C3, 8), "filingCount": 5, "filingFrom": "2026-01-01", "filingTo": "2025-01-01"},
                    {"filingCount": 5, "filingFrom": "2025-01-01", "filingTo": "2026-01-01"},
                    {"name": "../x.json", "filingCount": 5},
                    {"name": "", "filingCount": 5, "filingFrom": "2001-01-01", "filingTo": "2002-01-01"},
                    {"name": page(C3, 1), "filingCount": 5, "filingFrom": "2024-01-01", "filingTo": "2026-09-01"}],
             pages={page(C3, n): [] for n in (1, 6, 7, 8)},
             filings={acc(C3, 1): CAND}, reviews=r2_reviews()),
    ],
    "expect": {
        "M01": {"rows": {"META_A": "COMPLETE", "US_B": "COMPLETE", "K_C": "GAP: K_COVERAGE_UNESTABLISHED",
                         "IS13CA_CANDIDATES": "CONSISTENT_PENDING_RECORD", "IS13CD_SCALE": "OUT_OF_DIAGNOSTIC_SCOPE",
                         "PRICE_NC1": "CAPABILITY_ABSENT", "IS11_AWARDS": "GAP: NOT_FOUND"},
                "Q": ["recent block", page(C1, 2)], "reasons": {},
                "us_refs": {acc(C1, 1): [f"page:{page(C1, 2)}", "submissions"],
                            acc(C1, 2): [f"page:{page(C1, 2)}", "submissions"],
                            acc(C1, 5): ["submissions"]},
                "notes_contain": [f"ACCESSION_CONFLICT {acc(C1, 2)}"]},
        "M02": {"rows": {"META_A": "COMPLETE"},
                "Q": ["recent block", page(C2, 1), page(C2, 2), page(C2, 3), page(C2, 4)],
                "items_in_order": [f"page:{page(C2, 1)}", f"page:{page(C2, 2)}", f"page:{page(C2, 3)}",
                                   f"page:{page(C2, 4)}"],
                "notes_contain": [f"ACCESSION_CONFLICT {acc(C2, 7)}"]},
        "M03": {"rows": {"META_A": "GAP: ENUMERATION_INCOMPLETE", "US_B": "GAP: ENUMERATION_INCOMPLETE",
                         "IS13CA_CANDIDATES": "CONSISTENT_PENDING_RECORD"},
                "Q": ["recent block", page(C3, 1), page(C3, 6), page(C3, 7), page(C3, 8), "files[4]", "files[5]"],
                "reasons": {"DESCRIPTOR_UNUSABLE": ["files[4]", "files[5]"]},
                "items_in_order": [f"page:{page(C3, 1)}", f"page:{page(C3, 6)}", f"page:{page(C3, 7)}",
                                   f"page:{page(C3, 8)}"],
                "notes_contain": [f"DESCRIPTOR_CONFLICT {page(C3, 1)}"]},
    },
}

# --------------------------------------------------------------------------------------------------------------
# S2: unavailable and unparseable pages, simultaneous reasons with the cap, recent-block failures, per-item retries.
F = "9000000011"
old_files = [{"name": page(F, 1), "filingCount": 9, "filingFrom": "2024-11-01", "filingTo": "2026-09-01"}] + \
    [{"name": page(F, n), "filingCount": 9, "filingFrom": f"{2024 - n}-01-01", "filingTo": f"{2024 - n}-12-31"}
     for n in range(2, 10)]
S2 = {
    "id": "S2", "title": "unavailable and unparseable pages; reasons coexisting with the cap; recent-block failures; "
                         "per-item retry exhaustion",
    "exercises": ["one page unavailable after 3 attempts, one page unparseable, two left at the 6-page cap (F01)",
                  "unparseable recent block (F02)", "unavailable recent block with E missing (F03)",
                  "per-item retry exhaustion on an instance while other items continue (F04)"],
    "limits": limits(), "latency": {}, "cost": {}, "case_order": ORDER,
    "cases": [
        case("F01", F, e="2014-12-31", recent=[(acc(F, 1), "2026-02-10", "2025-12-31", "10-K", "f1.htm")],
             files=old_files, pages={page(F, n): [] for n in range(1, 10)},
             responses={f"sec:submissions/{page(F, 3)}": ["404", "404", "404"],
                        f"sec:submissions/{page(F, 5)}": ["unparseable"]},
             filings={acc(F, 1): CAND}, reviews=r2_reviews()),
        case("F02", "9000000012", recent=[], raw_recent=b'{"filings": {"recent": {"accessionNumber": [1, 2]}}',
             reviews=r2_reviews()),
        case("F03", "9000000013", recent=[], e={"outcome": "GAP: NOT_COLLECTED"},
             responses={"sec:submissions/CIK9000000013.json": ["503", "503", "503"]}, reviews=r2_reviews()),
        case("F04", "9000000014",
             recent=[(acc("9000000014", 1), "2026-02-10", "2025-12-31", "10-K", "g1.htm"),
                     (acc("9000000014", 2), "2026-05-01", "2026-03-31", "10-Q", "g2.htm")],
             responses={f"sec:archives/{acc('9000000014', 2)}/{acc('9000000014', 2)}_htm.xml": ["503", "503", "503"]},
             filings={acc("9000000014", 1): CAND}, reviews=r2_reviews()),
    ],
    "expect": {
        "F01": {"rows": {"META_A": "GAP: ENUMERATION_INCOMPLETE"},
                "reasons": {"CAP": [page(F, 8), page(F, 9)], "UNAVAILABLE": [page(F, 3)],
                            "UNPARSEABLE": [page(F, 5)]}},
        "F02": {"rows": {"META_A": "GAP: ENUMERATION_INCOMPLETE", "US_B": "GAP: ENUMERATION_INCOMPLETE",
                         "IS13CA_CANDIDATES": "GAP: ENUMERATION_INCOMPLETE"},
                "reasons": {"UNPARSEABLE": ["recent block"]}},
        "F03": {"rows": {"E_SNC": "GAP: NOT_COLLECTED", "META_A": "NOT_ASSESSED_PREREQUISITE",
                         "CAL_NC1": "NOT_ASSESSED_PREREQUISITE", "C5_CLAIMS": "NOT_ASSESSED_PREREQUISITE"}},
        "F04": {"rows": {"US_B": "GAP: DOCUMENT_UNAVAILABLE", "IS13CA_CANDIDATES": "CONSISTENT_PENDING_RECORD",
                         "IS13CD_SCALE": "OUT_OF_DIAGNOSTIC_SCOPE"}},
    },
}

# --------------------------------------------------------------------------------------------------------------
# S3: per-case limits. Six SEC requests per case: completion exactly at the limit, and a stop one request later.
L1, L2, L3 = "9000000021", "9000000022", "9000000023"
S3 = {
    "id": "S3", "title": "per-case limit (6 SEC requests): exactly at the limit; one over; unavailable page plus limit",
    "exercises": ["completion exactly at a per-case limit is success (L01)",
                  "a per-case stop leaves that case's later SEC work unfinished while its calendar work and other "
                  "cases continue (L02)", "an unavailable page and a later limit stop recorded together (L03)"],
    "limits": limits(per_case={"SEC": 6}), "latency": {}, "cost": {}, "case_order": ORDER,
    "cases": [
        case("L01", L1, recent=[(acc(L1, 1), "2026-02-10", "2025-12-31", "10-K", "l1.htm")],
             filings={acc(L1, 1): CAND}, reviews=r2_reviews()),
        case("L02", L2, recent=[(acc(L2, 1), "2026-02-10", "2025-12-31", "10-K", "m1.htm"),
                                (acc(L2, 2), "2026-05-01", "2026-03-31", "10-Q", "m2.htm")],
             filings={acc(L2, 1): CAND}, reviews=r2_reviews()),
        case("L03", L3, e="2019-12-31", recent=[(acc(L3, 1), "2026-02-10", "2025-12-31", "10-K", "n1.htm")],
             files=[{"name": page(L3, 1), "filingCount": 9, "filingFrom": "2021-01-01", "filingTo": "2023-12-31"},
                    {"name": page(L3, 2), "filingCount": 9, "filingFrom": "2019-01-01", "filingTo": "2020-12-31"}],
             pages={page(L3, 1): [], page(L3, 2): []},
             responses={f"sec:submissions/{page(L3, 1)}": ["404", "404", "404"]}, reviews=r2_reviews()),
    ],
    "expect": {
        "L01": {"rows": {"META_A": "COMPLETE", "US_B": "COMPLETE", "IS13CD_SCALE": "OUT_OF_DIAGNOSTIC_SCOPE"},
                "unfinished": {}},
        "L02": {"rows": {"US_B": "GAP: BUDGET_EXHAUSTED", "CAL_NC1": "CONSISTENT_PENDING_RECORD",
                         "IS13CD_SCALE": "NOT_ASSESSED_PREREQUISITE"},
                "unfinished": {"M3a": ["per-case"], "M3b": ["per-case"]}},
        "L03": {"rows": {"META_A": "GAP: ENUMERATION_INCOMPLETE", "CAL_NC1": "CONSISTENT_PENDING_RECORD"},
                "reasons": {"LIMIT": [page(L3, 2)], "UNAVAILABLE": [page(L3, 1)]}},
    },
}

# --------------------------------------------------------------------------------------------------------------
# S4: a source-wide SEC stop; calendar, synthetic price and review work continue.
W = ["9000000031", "9000000032", "9000000033"]
S4 = {
    "id": "S4", "title": "source-wide SEC limit (12 requests); independent calendar, price and review work continue",
    "exercises": ["a source-wide stop halts every later SEC request in every case (W02, W03)",
                  "the calendar check for W03 runs after the SEC stop (independent work under the same "
                  "authorization)", "a synthetic price source (workflow only; no source is selected) continues",
                  "R2 review of complete inputs continues"],
    "limits": limits(source_requests={"SEC": 12}), "latency": {}, "cost": {}, "case_order": ORDER,
    "synthetic_price_source": True,
    "cases": [case(f"W0{i + 1}", c, recent=[(acc(c, 1), "2026-02-10", "2025-12-31", "10-K", "w.htm")],
                   filings={acc(c, 1): CAND}, reviews=r2_reviews(), price_basis="UNADJUSTED_BOUNDED")
              for i, c in enumerate(W)],
    "expect": {
        "W01": {"rows": {"US_B": "GAP: BUDGET_EXHAUSTED", "PRICE_NC1": "CONSISTENT_PENDING_RECORD"}},
        "W02": {"rows": {"US_B": "GAP: BUDGET_EXHAUSTED", "CAL_NC1": "CONSISTENT_PENDING_RECORD"}},
        "W03": {"rows": {"US_B": "GAP: BUDGET_EXHAUSTED", "CAL_NC1": "CONSISTENT_PENDING_RECORD",
                         "PRICE_NC1": "CONSISTENT_PENDING_RECORD", "C5_CLAIMS": "CONSISTENT_PENDING_RECORD",
                         "IS13CD_SCALE": "NOT_ASSESSED_PREREQUISITE"}},
    },
}

# --------------------------------------------------------------------------------------------------------------
# S5: an aggregate stop; reviews of complete inputs continue, and the price row stays a gap, not an exclusion.
G = ["9000000041", "9000000042"]
AWARD = {"facts": {"candidates": ["CSO@E"], "flags": [{"id": "aw1", "row": "IS11_AWARDS"}]}}
S5 = {
    "id": "S5", "title": "aggregate limit (14 requests across sources); review continues; collection stops",
    "exercises": ["an aggregate stop halts every source, including the synthetic price source (G01, G02)",
                  "R1 and R2 reviews of complete inputs proceed; their findings are recorded",
                  "an unusable price would be a gap: the price row is GAP: BUDGET_EXHAUSTED, never an exclusion"],
    "limits": limits(aggregate_requests=14), "latency": {}, "cost": {}, "case_order": ORDER,
    "synthetic_price_source": True,
    "cases": [case(f"G0{i + 1}", c, recent=[(acc(c, 1), "2026-02-10", "2025-12-31", "10-K", "g.htm")],
                   filings={acc(c, 1): AWARD}, price_basis="UNKNOWN",
                   reviews=r2_reviews(aw1={"readings": {"A": "NOT_EXCLUDE", "B": "NOT_EXCLUDE"}}))
              for i, c in enumerate(G)],
    "expect": {
        "G01": {"rows": {"PRICE_NC1": "GAP: BUDGET_EXHAUSTED", "IS11_AWARDS": "CONSISTENT_PENDING_RECORD",
                         "C5_CLAIMS": "CONSISTENT_PENDING_RECORD"}, "unfinished": {"M4": ["aggregate"]}},
        "G02": {"rows": {"PRICE_NC1": "GAP: BUDGET_EXHAUSTED", "MAPPING": "CONSISTENT_PENDING_RECORD"}},
    },
}

# --------------------------------------------------------------------------------------------------------------
# S6: missing prerequisites prevent dependent evaluation.
Q = [f"90000000{50 + i}" for i in range(1, 7)]
S6 = {
    "id": "S6", "title": "missing prerequisites: E, revenue records, security, instance name, debt/cash records, "
                         "flag source",
    "exercises": ["E supplied as missing (Q01)", "revenue record unavailable, so the fixture E is never used (Q02)",
                  "no candidate priced security (Q03)", "an index that does not name its instance: no request is "
                  "invented (Q04)", "debt/cash records unavailable (Q05)",
                  "a flag whose source document is unavailable stays provisional and cannot stop the case (Q06)"],
    "limits": limits(), "latency": {}, "cost": {}, "case_order": ORDER,
    "cases": [
        case("Q01", Q[0], e={"outcome": "GAP: NOT_COLLECTED"},
             recent=[(acc(Q[0], 1), "2026-02-10", "2025-12-31", "10-K", "q.htm")], reviews=r2_reviews()),
        case("Q02", Q[1], recent=[(acc(Q[1], 1), "2026-02-10", "2025-12-31", "10-K", "q.htm")],
             responses={f"sec:concept/{Q[1]}/revenue/0": ["404", "404", "404"]}, reviews=r2_reviews()),
        case("Q03", Q[2], security=None, recent=[(acc(Q[2], 1), "2026-02-10", "2025-12-31", "10-K", "q.htm")],
             filings={acc(Q[2], 1): CAND}, reviews=r2_reviews()),
        case("Q04", Q[3], recent=[(acc(Q[3], 1), "2026-02-10", "2025-12-31", "10-K", "q.htm")],
             index_bodies={acc(Q[3], 1): {"files": []}}, filings={acc(Q[3], 1): CAND}, reviews=r2_reviews()),
        case("Q05", Q[4], recent=[(acc(Q[4], 1), "2026-02-10", "2025-12-31", "10-K", "q.htm")],
             responses={f"sec:concept/{Q[4]}/debt_cash/1": ["503", "503", "503"]},
             filings={acc(Q[4], 1): CAND}, reviews=r2_reviews()),
        case("Q06", Q[5], recent=[(acc(Q[5], 1), "2026-02-10", "2025-12-31", "10-K", "q6.htm")],
             responses={f"sec:archives/{acc(Q[5], 1)}/q6.htm": ["404", "404", "404"]},
             filings={acc(Q[5], 1): AWARD},
             reviews=r2_reviews(aw1={"readings": {"A": "EXCLUDE", "B": "EXCLUDE"}, "rule": "IS-11"})),
    ],
    "expect": {
        "Q01": {"rows": {"META_A": "NOT_ASSESSED_PREREQUISITE", "IS9_N2": "NOT_ASSESSED_PREREQUISITE",
                         "IS13CD_SCALE": "NOT_ASSESSED_PREREQUISITE", "MAPPING": "NOT_ASSESSED_PREREQUISITE",
                         "PRICE_NC1": "CAPABILITY_ABSENT"}},
        "Q02": {"rows": {"E_SNC": "GAP: DOCUMENT_UNAVAILABLE", "META_A": "NOT_ASSESSED_PREREQUISITE"}},
        "Q03": {"rows": {"CAL_NC1": "NOT_ASSESSED_PREREQUISITE", "META_A": "COMPLETE"}},
        "Q04": {"rows": {"US_B": "GAP: NOT_COLLECTED", "IS13CA_CANDIDATES": "GAP: NOT_COLLECTED"}},
        "Q05": {"rows": {"E_SNC": "CONSISTENT_PENDING_RECORD", "IS9_N2": "NOT_ASSESSED_PREREQUISITE"}},
        "Q06": {"history": {"IS11_AWARDS": ["EXCLUSION_PROVISIONAL", "EXCLUSION_PROVISIONAL"]},
                "rows": {"US_B": "GAP: DOCUMENT_UNAVAILABLE", "IS13CD_SCALE": "NOT_ASSESSED_PREREQUISITE"},
                "phases": ["P", "M1a", "M2", "M1b", "M3a", "R1", "M3b", "M4", "R2"]},
    },
}

# --------------------------------------------------------------------------------------------------------------
# S7: review outcomes; established exclusions preserve earlier findings.
V = [f"90000000{60 + i}" for i in range(1, 8)]


def vcase(cid, cik, flags, reviews, **kw):
    a = acc(cik, 1)
    return case(cid, cik, recent=[(a, "2026-02-10", "2025-12-31", "10-K", "v.htm")],
                filings={a: {"facts": {"candidates": ["CSO@E"], "flags": flags}}}, reviews=r2_reviews(**reviews), **kw)


S7 = {
    "id": "S7", "title": "review: provisional, disagreement, counterevidence, open criterion, established exclusions",
    "exercises": ["one reading only, the other reviewer at the per-case hour limit: provisional (V01)",
                  "reviewer disagreement: CONFLICT (V02)",
                  "agreement with unresolved counterevidence: CONFLICT, not established (V03)",
                  "a borderline IS-14 flag depending on an open criterion: CRITERION_OPEN (V04)",
                  "a counterevidence-blocked finding, then a different established exclusion stops the case; earlier "
                  "findings are unchanged and only unassessed rows become NOT_ASSESSED_STOPPED (V05)",
                  "an established mechanical exclusion (non-trading E) at the end of M3a (V06)",
                  "a reviewer at the total-hour limit: provisional (V07)"],
    "limits": limits(reviewer_case_hours=4.0, reviewer_total_hours=7.0), "latency": {}, "cost": {},
    "case_order": ORDER,
    "cases": [
        vcase("V01", V[0], [{"id": "aw", "row": "IS11_AWARDS"}],
              {"aw": {"readings": {"A": "EXCLUDE", "B": "EXCLUDE"}, "hours": {"A": 1.0, "B": 5.0}, "rule": "IS-11"}}),
        vcase("V02", V[1], [{"id": "aw", "row": "IS11_AWARDS"}],
              {"aw": {"readings": {"A": "EXCLUDE", "B": "NOT_EXCLUDE"}, "rule": "IS-11"}}),
        vcase("V03", V[2], [{"id": "aw", "row": "IS11_AWARDS"}],
              {"aw": {"readings": {"A": "EXCLUDE", "B": "EXCLUDE"}, "rule": "IS-11",
                      "counterevidence": ["synthetic note in another filing stating no awards at E"]}}),
        vcase("V04", V[3], [], {"sic": {"readings": {"A": "EXCLUDE", "B": "EXCLUDE"}, "criterion_open": True}},
              sic="6324", financial_sic_flags=("6324",)),
        vcase("V05", V[4], [{"id": "f1", "row": "IS12C_CLASS"}, {"id": "f2", "row": "IS11_AWARDS"}],
              {"f1": {"readings": {"A": "EXCLUDE", "B": "EXCLUDE"}, "rule": "IS-12C",
                      "counterevidence": ["synthetic cover page listing one class"]},
               "f2": {"readings": {"A": "EXCLUDE", "B": "EXCLUDE"}, "rule": "IS-11"}}),
        vcase("V06", V[5], [{"id": "aw", "row": "IS11_AWARDS"}],
              {"aw": {"readings": {"A": "EXCLUDE", "B": "EXCLUDE"}, "rule": "IS-11"}},
              trading=False, calendar={"input_confirmed": True}),
        vcase("V07", V[6], [{"id": "aw", "row": "IS11_AWARDS"}],
              {"aw": {"readings": {"A": "EXCLUDE", "B": "EXCLUDE"}, "hours": {"A": 2.0, "B": 2.0}, "rule": "IS-11"}}),
    ],
    "expect": {
        "V01": {"rows": {"IS11_AWARDS": "EXCLUSION_PROVISIONAL"}, "unfinished": {"R1": ["reviewer per-case limit"]}},
        "V02": {"rows": {"IS11_AWARDS": "CONFLICT"}},
        "V03": {"rows": {"IS11_AWARDS": "CONFLICT"}},
        "V04": {"rows": {"IS14_SCOPE": "CRITERION_OPEN"}},
        "V05": {"history": {"IS12C_CLASS": ["EXCLUSION_PROVISIONAL", "CONFLICT"],
                            "IS11_AWARDS": ["EXCLUSION_PROVISIONAL", "EXCLUSION_ESTABLISHED"],
                            "META_A": ["COMPLETE"], "CAL_NC1": ["CONSISTENT_PENDING_RECORD"],
                            "IS13CD_SCALE": ["NOT_ASSESSED_STOPPED"], "PRICE_NC1": ["NOT_ASSESSED_STOPPED"],
                            "C5_CLAIMS": ["NOT_ASSESSED_STOPPED"], "US_B": ["NOT_ASSESSED_STOPPED"]},
                "no_phase": ["M3b", "M4", "R2"]},
        "V06": {"history": {"CAL_NC1": ["EXCLUSION_PROVISIONAL", "EXCLUSION_ESTABLISHED"],
                            "IS11_AWARDS": ["EXCLUSION_PROVISIONAL"], "E_SNC": ["CONSISTENT_PENDING_RECORD"],
                            "MAPPING": ["NOT_ASSESSED_STOPPED"]},
                "no_phase": ["R1", "M3b", "M4", "R2"]},
        "V07": {"rows": {"IS11_AWARDS": "EXCLUSION_PROVISIONAL"}, "unfinished": {"R1": ["reviewer total limit"]}},
    },
}

# --------------------------------------------------------------------------------------------------------------
# S8: a source-wide byte limit and an aggregate cost limit; S9: an aggregate elapsed-time limit.
X = ["9000000071", "9000000072"]
S8 = {
    "id": "S8", "title": "source-wide byte limit (SEC 600 bytes) and aggregate cost limit (synthetic price cost)",
    "exercises": ["a byte limit is checked before each request; the response that crosses it is kept, and later "
                  "SEC requests stop (X01, X02)", "a cost limit stops the second synthetic price request (X02)",
                  "the calendar check continues after the SEC byte stop"],
    "limits": limits(source_bytes={"SEC": 600}), "latency": {}, "cost": {"PRICE": 0.01}, "case_order": ORDER,
    "synthetic_price_source": True,
    "cases": [case(f"X0{i + 1}", c, recent=[(acc(c, 1), "2026-02-10", "2025-12-31", "10-K", "x.htm")],
                   filings={acc(c, 1): CAND}, reviews=r2_reviews(), price_basis="UNADJUSTED_BOUNDED")
              for i, c in enumerate(X)],
    "expect": {
        "X01": {"rows": {"US_B": "GAP: BUDGET_EXHAUSTED", "CAL_NC1": "CONSISTENT_PENDING_RECORD",
                         "PRICE_NC1": "CONSISTENT_PENDING_RECORD"}},
        "X02": {"rows": {"E_SNC": "CONSISTENT_PENDING_RECORD", "IS9_N2": "NOT_ASSESSED_PREREQUISITE",
                         "CAL_NC1": "CONSISTENT_PENDING_RECORD", "PRICE_NC1": "GAP: BUDGET_EXHAUSTED"},
                "unfinished": {"M2": ["source-wide"], "M3a": ["source-wide"], "M4": ["aggregate"]}},
    },
    "expect_stops": ["('aggregate',)", "('source', 'SEC')"],
}
Y = "9000000081"
S9 = {
    "id": "S9", "title": "aggregate elapsed-time limit (12 simulated seconds; SEC latency 5 s)",
    "exercises": ["elapsed time on the controllable clock stops all collection; work on complete inputs continues"],
    "limits": limits(aggregate_elapsed=12), "latency": {"SEC": 5.0}, "cost": {}, "case_order": ORDER,
    "cases": [case("Y01", Y, recent=[(acc(Y, 1), "2026-02-10", "2025-12-31", "10-K", "y.htm")],
                   filings={acc(Y, 1): CAND}, reviews=r2_reviews())],
    "expect": {"Y01": {"rows": {"E_SNC": "CONSISTENT_PENDING_RECORD", "IS9_N2": "CONSISTENT_PENDING_RECORD",
                                "CAL_NC1": "GAP: BUDGET_EXHAUSTED", "US_B": "GAP: BUDGET_EXHAUSTED",
                                "C5_CLAIMS": "CONSISTENT_PENDING_RECORD"}}},
    "expect_stops": ["('aggregate',)"],
}

SCENARIOS = [S1, S2, S3, S4, S5, S6, S7, S8, S9]
