"""Synthetic regression fixtures for workflow_r3.py (offline preparation only; 2026-10-25 UTC).

Every identifier, date and reading is invented; review readings stand in for no person. Instance contents are
declared explicitly ("facts", possibly empty) wherever they are known; an accession with no "facts" entry has
undeclared, unknown contents, which are never treated as empty.
"""
from fixtures import acc, case, limits, page, r2_reviews
from fixtures_r2 import EX2, OK2, ZERO

ORDER = [f"{p}{i:02d}" for p in ("B", "C") for i in range(10, 30)]
CE = ["synthetic note in an identified filing stating no awards outstanding at E"]
NONE = {"facts": {}}                                                # known: no candidate and no flag


def base(sid, title, exercises, cases, expect):
    return {"id": sid, "title": title, "exercises": exercises, "limits": limits(aggregate_cost=0.0), "latency": {},
            "cost": dict(ZERO), "case_order": ORDER, "cases": cases, "expect": expect}


# ---- R3-1: identification timing --------------------------------------------------------------------------------
K = [f"93000000{10 + i}" for i in range(1, 6)]


def flagged(cid, cik, reviews, r2_items, extra_filing=None):
    a = acc(cik, 1)
    recent = [(a, "2026-02-10", "2025-12-31", "10-K", "k.htm")]
    filings = {a: {"facts": {"candidates": ["CSO@E"], "flags": [{"id": "aw1", "row": "IS11_AWARDS"}]}}}
    if extra_filing:
        recent.append((acc(cik, 2), "2026-05-01", "2026-03-31", "10-Q", "q.htm"))
        filings[acc(cik, 2)] = extra_filing
    return case(cid, cik, recent=recent, filings=filings, reviews=reviews, r2_items=r2_items)


R3A = base("R3A", "R3-1: counterevidence identified before R1 counts, whatever its item's checkpoint",
           ["an R2 item's counterevidence, whose source was retrieved in M3a, blocks the R1 exclusion on the same "
            "condition (B11)",
            "control: the same counterevidence on a different condition (IS-12C) does not block it (B12)"],
           [flagged("B11", K[0], {"aw1": dict(EX2, rule="IS-11"), "late": dict(EX2, rule="IS-11", counterevidence=CE)},
                    [{"id": "late", "row": "IS11_AWARDS", "source_acc": acc(K[0], 1)}]),
            flagged("B12", K[1], {"aw1": dict(EX2, rule="IS-11"),
                                  "late": dict(EX2, rule="IS-12C", counterevidence=["synthetic single-class note"])},
                    [{"id": "late", "row": "IS12C_CLASS", "source_acc": acc(K[1], 1)}])],
           {"B11": {"history": {"IS11_AWARDS": ["EXCLUSION_PROVISIONAL", "CONFLICT", "CONFLICT"]}},
            "B12": {"history": {"IS11_AWARDS": ["EXCLUSION_PROVISIONAL", "EXCLUSION_ESTABLISHED"]},
                    "no_phase": ["M3b", "M4", "R2"]}})

R3B = base("R3B", "R3-1: no look-ahead",
           ["counterevidence whose source is retrieved only in M3b does not count at R1: the R1 exclusion stands "
            "(B13)",
            "once that source is retrieved, the same counterevidence blocks a later R2 exclusion (B14)"],
           [flagged("B13", K[2], {"aw1": dict(EX2, rule="IS-11"), "late": dict(EX2, counterevidence=CE)},
                    [{"id": "late", "row": "IS11_AWARDS", "source_acc": acc(K[2], 2)}],
                    extra_filing={"facts": {"candidates": ["CSO@E"]}}),
            flagged("B14", K[3], {"aw1": OK2, "late2": dict(EX2, rule="IS-11"), "late": dict(OK2, counterevidence=CE)},
                    [{"id": "late2", "row": "IS11_AWARDS", "source_acc": acc(K[3], 1)},
                     {"id": "late", "row": "IS11_AWARDS", "source_acc": acc(K[3], 2)}],
                    extra_filing={"facts": {"candidates": ["CSO@E"]}})],
           {"B13": {"history": {"IS11_AWARDS": ["EXCLUSION_PROVISIONAL", "EXCLUSION_ESTABLISHED"]},
                    "no_phase": ["M3b", "M4", "R2"], "items_absent": [f"doc:{acc(K[2], 2)}"]},
            "B14": {"history": {"IS11_AWARDS": ["EXCLUSION_PROVISIONAL", "CONSISTENT_PENDING_RECORD", "CONFLICT",
                                                "CONSISTENT_PENDING_RECORD"]}}})

# ---- R3-2: is the disputed primary document required? -----------------------------------------------------------
Q = [f"93000000{20 + i}" for i in range(1, 5)]


def disputed(cid, cik, spec, fdate="2026-02-10", extra=None):
    a = acc(cik, 1)
    recent = [(a, fdate, "2025-12-31" if fdate >= "2026" else "2025-03-31", "10-K" if fdate >= "2026" else "10-Q",
               "one.htm")]
    filings = {} if spec is None else {a: spec}
    if extra:
        recent.append((acc(cik, 2), "2026-02-10", "2025-12-31", "10-K", "k.htm"))
        filings[acc(cik, 2)] = extra
    return case(cid, cik, recent=recent,
                files=[{"name": page(cik, 1), "filingCount": 1, "filingFrom": "2025-01-01", "filingTo": "2025-09-01"}
                       if fdate < "2026" else
                       {"name": page(cik, 1), "filingCount": 1, "filingFrom": "2026-01-01", "filingTo": "2026-09-01"}],
                pages={page(cik, 1): [(a, recent[0][1], recent[0][2], recent[0][3], "two.htm")]},
                filings=filings, reviews=r2_reviews(), r2_items=[])


R3C = base("R3C", "R3-2: a binding conflict blocks only where the accepted retrieval plan requires the document",
           ["known no candidate and no flag: the document is not required; US_B COMPLETE, conflict recorded (C11)",
            "listings filed before E: outside U_s; US_B COMPLETE for the planned retrieval (C12)",
            "control: a candidate makes the document required; it blocks (C13)",
            "control: undeclared instance contents are unknown, never empty; it blocks (C14)"],
           [disputed("C11", Q[0], NONE),
            disputed("C12", Q[1], {"facts": {"candidates": ["CSO@E"]}}, fdate="2025-06-01", extra=NONE),
            disputed("C13", Q[2], {"facts": {"candidates": ["CSO@E"]}}),
            disputed("C14", Q[3], None)],
           {"C11": {"rows": {"US_B": "COMPLETE", "IS11_AWARDS": "GAP: NOT_FOUND"},
                    "notes_contain": ["PRIMARY_DOCUMENT_BINDING_CONFLICT"], "items_absent": [f"doc:{acc(Q[0], 1)}"]},
            "C12": {"rows": {"US_B": "COMPLETE"}, "notes_contain": ["PRIMARY_DOCUMENT_BINDING_CONFLICT"],
                    "items_absent": [f"doc:{acc(Q[1], 1)}"]},
            "C13": {"rows": {"US_B": "GAP: BINDING_CONFLICT", "IS13CD_SCALE": "NOT_ASSESSED_PREREQUISITE"},
                    "items_absent": [f"doc:{acc(Q[2], 1)}"]},
            "C14": {"rows": {"US_B": "GAP: BINDING_CONFLICT", "IS11_AWARDS": "GAP: BINDING_CONFLICT"},
                    "notes_contain": ["BINDING_REQUIREMENT_UNKNOWN"], "items_absent": [f"doc:{acc(Q[3], 1)}"]}})

SCENARIOS = [R3A, R3B, R3C]
