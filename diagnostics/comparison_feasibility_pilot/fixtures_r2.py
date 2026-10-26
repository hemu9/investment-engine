"""Synthetic regression fixtures for workflow_r2.py (offline preparation only; 2026-10-25 UTC).

Each scenario reproduces one defect found in workflow.py (Revision 1) and fixes its corrected behaviour as an
expectation. Every identifier, date, cost and reading is invented. Review readings demonstrate workflow behaviour
only and stand in for no person. The Revision 1 helpers in fixtures.py are reused unchanged.
"""
from fixtures import CAND, acc, case, limits, page, r2_reviews

ZERO = {"SEC": 0.0, "CAL": 0.0, "PRICE": 0.0}                     # costs declared explicitly; absent means unknown
ORDER = [f"{p}{i:02d}" for p in ("A", "B", "C", "D") for i in range(1, 10)]


def base(sid, title, exercises, cases, expect, **kw):
    s = {"id": sid, "title": title, "exercises": exercises, "limits": kw.pop("lim", limits(aggregate_cost=0.0)),
         "latency": {}, "cost": kw.pop("cost", dict(ZERO)), "case_order": ORDER, "cases": cases, "expect": expect}
    s.update(kw)
    return s


EX2 = {"readings": {"A": "EXCLUDE", "B": "EXCLUDE"}}
OK2 = {"readings": {"A": "NOT_EXCLUDE", "B": "NOT_EXCLUDE"}}

# ---- R2-A: review items need their own source documents ------------------------------------------------------
A1, A2 = "9200000001", "9200000002"
RA = base("RA", "R2-A: review items need their own source documents",
          ["an R2 item with no declared source is never assessed, even with two EXCLUDE readings (A01)",
           "an R2 item whose declared source document was not retrieved is not assessed (A01)",
           "an R2 item with a retrieved source may establish an exclusion; later items become NOT_ASSESSED_STOPPED "
           "(A02)"],
          [case("A01", A1, recent=[(acc(A1, 1), "2026-02-10", "2025-12-31", "10-K", "a.htm")],
                r2_items=[{"id": "c5", "row": "C5_CLAIMS"}, {"id": "map", "row": "MAPPING", "source_acc": acc(A1, 1)}],
                reviews={"c5": dict(EX2, rule="C5"), "map": OK2}),
           case("A02", A2, recent=[(acc(A2, 1), "2026-02-10", "2025-12-31", "10-K", "a.htm")],
                filings={acc(A2, 1): CAND},
                r2_items=[{"id": "c5", "row": "C5_CLAIMS", "source_acc": acc(A2, 1)},
                          {"id": "map", "row": "MAPPING", "source_acc": acc(A2, 1)}],
                reviews={"c5": dict(EX2, rule="C5"), "map": OK2})],
          {"A01": {"rows": {"C5_CLAIMS": "NOT_ASSESSED_PREREQUISITE", "MAPPING": "NOT_ASSESSED_PREREQUISITE"},
                   "phases": ["P", "M1a", "M2", "M1b", "M3a", "R1", "M3b", "M4", "R2"]},
           "A02": {"history": {"C5_CLAIMS": ["EXCLUSION_ESTABLISHED"], "MAPPING": ["NOT_ASSESSED_STOPPED"]}}})

# ---- R2-B: counterevidence across flags and checkpoints of one condition ---------------------------------------
B = [f"92000000{10 + i}" for i in range(1, 5)]


def bcase(cid, cik, flags, reviews, r2_items=None):
    a = acc(cik, 1)
    return case(cid, cik, recent=[(a, "2026-02-10", "2025-12-31", "10-K", "b.htm")],
                filings={a: {"facts": {"candidates": ["CSO@E"], "flags": flags}}},
                r2_items=r2_items if r2_items is not None else [], reviews=reviews)


CE = ["synthetic note in an identified filing stating no awards outstanding at E"]
RB = base("RB", "R2-B: counterevidence across flags and checkpoints of one condition",
          ["counterevidence on the first IS-11 flag blocks an exclusion on the second (B01)",
           "the same with the flag order reversed (B02)",
           "control: counterevidence on a different condition (IS-12C) does not block an IS-11 exclusion (B03)",
           "counterevidence identified at R1 still blocks an R2 exclusion on the same condition (B04)"],
          [bcase("B01", B[0], [{"id": "aw1", "row": "IS11_AWARDS"}, {"id": "aw2", "row": "IS11_AWARDS"}],
                 {"aw1": dict(EX2, rule="IS-11", counterevidence=CE), "aw2": dict(EX2, rule="IS-11")}),
           bcase("B02", B[1], [{"id": "aw1", "row": "IS11_AWARDS"}, {"id": "aw2", "row": "IS11_AWARDS"}],
                 {"aw1": dict(EX2, rule="IS-11"), "aw2": dict(EX2, rule="IS-11", counterevidence=CE)}),
           bcase("B03", B[2], [{"id": "f1", "row": "IS12C_CLASS"}, {"id": "f2", "row": "IS11_AWARDS"}],
                 {"f1": dict(EX2, rule="IS-12C", counterevidence=["synthetic cover page listing one class"]),
                  "f2": dict(EX2, rule="IS-11")}),
           bcase("B04", B[3], [{"id": "aw1", "row": "IS11_AWARDS"}],
                 {"aw1": dict(OK2, counterevidence=CE), "late": dict(EX2, rule="IS-11")},
                 r2_items=[{"id": "late", "row": "IS11_AWARDS", "source_acc": acc(B[3], 1)}])],
          {"B01": {"history": {"IS11_AWARDS": ["EXCLUSION_PROVISIONAL", "CONFLICT", "CONFLICT"]}},
           "B02": {"history": {"IS11_AWARDS": ["EXCLUSION_PROVISIONAL", "CONFLICT", "CONFLICT"]}},
           "B03": {"history": {"IS12C_CLASS": ["EXCLUSION_PROVISIONAL", "CONFLICT"],
                               "IS11_AWARDS": ["EXCLUSION_PROVISIONAL", "EXCLUSION_ESTABLISHED"]},
                   "no_phase": ["M3b", "M4", "R2"]},
           "B04": {"history": {"IS11_AWARDS": ["EXCLUSION_PROVISIONAL", "CONSISTENT_PENDING_RECORD", "CONFLICT"]}}})

# ---- R2-C: competing primary-document bindings -----------------------------------------------------------------
C = [f"92000000{20 + i}" for i in range(1, 6)]


def ccase(cid, cik, doc_recent, doc_page, reading):
    a = acc(cik, 1)
    flags = [{"id": "aw", "row": "IS11_AWARDS"}] if reading else []
    return case(cid, cik, recent=[(a, "2026-02-10", "2025-12-31", "10-K", doc_recent)],
                files=[{"name": page(cik, 1), "filingCount": 1, "filingFrom": "2026-01-01", "filingTo": "2026-09-01"}],
                pages={page(cik, 1): [(a, "2026-02-10", "2025-12-31", "10-K", doc_page)]},
                filings={a: {"facts": {"candidates": ["CSO@E"], "flags": flags}}},
                reviews=r2_reviews(aw=dict(reading or {}, rule="IS-11")), r2_items=[])


RC = base("RC", "R2-C: competing primary-document bindings are preserved, never resolved by order",
          ["listings disagree only on primaryDocument (one.htm, two.htm): no document is fetched; notion (b) is "
           "incomplete (BINDING_CONFLICT); the flag cannot be reviewed; scale is not assessed (C01)",
           "the same with the listings swapped gives identical states (C02)",
           "control: agreeing listings retrieve the document and complete notion (b) (C03)",
           "without a flag, the conflict still never yields notion (b) COMPLETE or a scale evaluation (C04; C05 "
           "with the listings swapped)"],
          [ccase("C01", C[0], "one.htm", "two.htm", EX2), ccase("C02", C[1], "two.htm", "one.htm", EX2),
           ccase("C03", C[2], "one.htm", "one.htm", OK2), ccase("C04", C[3], "one.htm", "two.htm", None),
           ccase("C05", C[4], "two.htm", "one.htm", None)],
          {"C01": {"rows": {"US_B": "GAP: BINDING_CONFLICT", "IS13CD_SCALE": "NOT_ASSESSED_PREREQUISITE",
                            "IS13CA_CANDIDATES": "CONSISTENT_PENDING_RECORD"},
                   "history": {"IS11_AWARDS": ["EXCLUSION_PROVISIONAL", "EXCLUSION_PROVISIONAL"]},
                   "notes_contain": ["PRIMARY_DOCUMENT_BINDING_CONFLICT"], "items_absent": [f"doc:{acc(C[0], 1)}"]},
           "C02": {"rows": {"US_B": "GAP: BINDING_CONFLICT", "IS13CD_SCALE": "NOT_ASSESSED_PREREQUISITE"},
                   "history": {"IS11_AWARDS": ["EXCLUSION_PROVISIONAL", "EXCLUSION_PROVISIONAL"]},
                   "items_absent": [f"doc:{acc(C[1], 1)}"]},
           "C03": {"rows": {"US_B": "COMPLETE", "IS11_AWARDS": "CONSISTENT_PENDING_RECORD",
                            "IS13CD_SCALE": "OUT_OF_DIAGNOSTIC_SCOPE"}},
           "C04": {"rows": {"US_B": "GAP: BINDING_CONFLICT", "IS13CD_SCALE": "NOT_ASSESSED_PREREQUISITE",
                            "IS11_AWARDS": "GAP: BINDING_CONFLICT"}, "items_absent": [f"doc:{acc(C[3], 1)}"]},
           "C05": {"rows": {"US_B": "GAP: BINDING_CONFLICT", "IS13CD_SCALE": "NOT_ASSESSED_PREREQUISITE",
                            "IS11_AWARDS": "GAP: BINDING_CONFLICT"}, "items_absent": [f"doc:{acc(C[4], 1)}"]}})

# ---- R2-D: cost accounting -------------------------------------------------------------------------------------
D = [f"92000000{30 + i}" for i in range(1, 5)]


def dcase(cid, cik, **kw):
    a = acc(cik, 1)
    return case(cid, cik, recent=[(a, "2026-02-10", "2025-12-31", "10-K", "d.htm")], filings={a: CAND},
                reviews=r2_reviews(), price_basis="UNADJUSTED_BOUNDED", **kw)


RD1 = base("RD1", "R2-D: a $0 budget permits free requests", ["zero-cost requests run under aggregate_cost = 0 (D01)"],
           [dcase("D01", D[0])], {"D01": {"rows": {"META_A": "COMPLETE", "US_B": "COMPLETE",
                                                   "PRICE_NC1": "CONSISTENT_PENDING_RECORD"}, "spent": 0.0}},
           synthetic_price_source=True)
RD2 = base("RD2", "R2-D: a known cost above the remainder is refused before the request starts",
           ["budget $0.05, synthetic price cost $0.08: refused before starting; nothing spent (D02)"],
           [dcase("D02", D[1])], {"D02": {"rows": {"PRICE_NC1": "GAP: BUDGET_EXHAUSTED"}, "spent": 0.0,
                                          "unfinished": {"M4": ["cost"]}}},
           lim=limits(aggregate_cost=0.05), cost=dict(ZERO, PRICE=0.08), synthetic_price_source=True)
RD3 = base("RD3", "R2-D: retries count against the cost budget",
           ["budget $0.05, $0.02 per attempt, two failures: the third attempt would reach $0.06 and is refused (D03)"],
           [dcase("D03", D[2], responses={f"price:SYND03-SEC/2025-12-31": ["503", "503", "ok"]})],
           {"D03": {"rows": {"PRICE_NC1": "GAP: BUDGET_EXHAUSTED"}, "spent": 0.04, "unfinished": {"M4": ["cost"]}}},
           lim=limits(aggregate_cost=0.05), cost=dict(ZERO, PRICE=0.02), synthetic_price_source=True)
RD4 = base("RD4", "R2-D: an unknown cost never permits spending",
           ["the synthetic price source has no declared cost: refused before starting (D04)"],
           [dcase("D04", D[3])], {"D04": {"rows": {"PRICE_NC1": "GAP: BUDGET_EXHAUSTED"}, "spent": 0.0,
                                          "unfinished": {"M4": ["cost-unknown"]}}},
           lim=limits(aggregate_cost=1.0), cost={"SEC": 0.0, "CAL": 0.0}, synthetic_price_source=True)

SCENARIOS = [RA, RB, RC, RD1, RD2, RD3, RD4]
