"""Synthetic fixtures for harness revision 2 (slice_fixtures_r2; named so as not to collide with
diagnostics/comparison_feasibility_pilot/fixtures_r2.py, which the pinned workflow_r3 import puts on sys.path). Every CIK, accession, value and date is invented.

1. A facade over the ORIGINAL fixtures.py (imported unmodified, sha256-pinned), with one fixture correction.
   The original submissions bodies say "cik": "synthetic", which revision 2 correctly refuses (MALFORMED_CIK), so
   for the regression runs each such body has that one value replaced by the case's CIK as a 9-digit
   zero-padded string, e.g. "000000003". The replacement has the same length as "synthetic" (9 characters),
   so every body size, byte threshold and request ledger is unchanged. Nothing else in any body changes.
   This is a fixture correction, not a change in algorithm results; the unmodified originals are also run under
   revision 2 (checks_r2.py) to show the algorithm's refusal separately.
2. New cases for the repaired defects, with hand-stated expectations (literals; nothing computed by the harness).
"""
import copy
import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "fixtures.py"), "rb") as _f:
    if hashlib.sha256(_f.read()).hexdigest() != "7f96cd59612ab9d8225fbdee759535bfd2fe81aada7402b5b6f65d12945771a0":
        raise SystemExit("original fixtures.py changed")
import fixtures as FX0  # noqa: E402
assert os.path.dirname(os.path.abspath(FX0.__file__)) == HERE, "imported a different fixtures module"

# Re-exported unchanged builders.
KEYS, L, cols, recent_body, page_body, F, concept_body = (FX0.KEYS, FX0.L, FX0.cols, FX0.recent_body, FX0.page_body,
                                                          FX0.F, FX0.concept_body)
REV, RFC, curl, surl, purl, pname, filler = FX0.REV, FX0.RFC, FX0.curl, FX0.surl, FX0.purl, FX0.pname, FX0.filler
FY25, FY24, FY23 = FX0.FY25, FX0.FY24, FX0.FY23
reuse_manifest = FX0.reuse_manifest


def corrected_body(body, cik):
    """The fixture correction: "synthetic" -> 9-digit zero-padded CIK. Same length; other bytes unchanged."""
    try:
        doc = json.loads(body.decode("utf-8"))
    except ValueError:
        return body
    if not isinstance(doc, dict) or doc.get("cik") != "synthetic":
        return body
    doc["cik"] = f"{cik:09d}"
    out = json.dumps(doc).encode()
    assert len(out) == len(body) and out.replace(f'"{cik:09d}"'.encode(), b'"synthetic"') == body
    return out


def correct_specs(cases, specs):
    specs = dict(specs)
    for c in cases:
        u = surl(c["cik"])
        if u in specs:
            specs[u] = [(r[0], corrected_body(r[1], c["cik"])) if isinstance(r, tuple) and r[0] == "ok" else r
                        for r in specs[u]]
    return specs


def corrected(sc):
    sc = copy.copy(sc)
    sc["specs"] = correct_specs(sc["cases"], sc["specs"])
    return sc


def case(*a, **k):
    c, specs = FX0.case(*a, **k)
    return c, correct_specs([c], specs)


def scenarios():
    return [corrected(s) for s in FX0.scenarios()]


def limit_scenarios():
    return [corrected(s) for s in FX0.limit_scenarios()]


def restart_case():
    c, specs = FX0.restart_case()
    return c, correct_specs([c], specs)


def sub_body(cik_value, listings, files=(), drop_cik=False):
    """A submissions body with an explicit `cik` representation (new identity fixtures only)."""
    doc = {"filings": {"recent": cols(listings), "files": list(files)}}
    if not drop_cik:
        doc = {"cik": cik_value, **doc}
    return json.dumps(doc).encode()


# --------------------------------------------------------------------------------------------------------------
def identity_cases():
    """Repair 4. Each: (id, cik, submissions body, hand-stated recent state, reason, final outcome tuple)."""
    rev = lambda cik: [F(*FY25, 100, f"{cik}-F1", None), F(*FY24, 90, f"{cik}-F0", "2025-02-12")]  # noqa: E731
    lst = lambda cik: [L(f"{cik}-F1", "2026-02-10")]  # noqa: E731
    out = []
    for iid, cik, body, st, why, final in (
            ("ID1 foreign record (cik '0000000099')", 71, sub_body("0000000099", lst(71)), "UNUSABLE_IDENTITY",
             "MISMATCHED_CIK", ("SELECTION_UNRESOLVED", None, "REMAINED_UNRESOLVED")),
            ("ID2 cik missing", 72, sub_body(None, lst(72), drop_cik=True), "UNUSABLE_IDENTITY", "MISSING_CIK",
             ("SELECTION_UNRESOLVED", None, "REMAINED_UNRESOLVED")),
            ("ID3 cik 'synthetic' (the original fixture form)", 73, sub_body("synthetic", lst(73)),
             "UNUSABLE_IDENTITY", "MALFORMED_CIK", ("SELECTION_UNRESOLVED", None, "REMAINED_UNRESOLVED")),
            ("ID4 cik true (boolean)", 74, sub_body(True, lst(74)), "UNUSABLE_IDENTITY", "MALFORMED_CIK",
             ("SELECTION_UNRESOLVED", None, "REMAINED_UNRESOLVED")),
            ("ID5 cik as JSON integer 75", 75, sub_body(75, lst(75)), "PARSED", None,
             ("E_SELECTED", "2025-12-31", "CONFIRMED")),
            ("ID6 cik '0000000076' (10 digits, zero-padded)", 76, sub_body("0000000076", lst(76)), "PARSED", None,
             ("E_SELECTED", "2025-12-31", "CONFIRMED")),
            ("ID7 cik '77 ' (trailing space)", 77, sub_body("77 ", lst(77)), "UNUSABLE_IDENTITY", "MALFORMED_CIK",
             ("SELECTION_UNRESOLVED", None, "REMAINED_UNRESOLVED"))):
        c, specs = FX0.case(iid.split()[0], cik, [], rev=rev(cik), rfc=None)
        specs[surl(cik)] = [("ok", body)]
        out.append({"id": iid, "cases": [c], "specs": specs,
                    "expect": {"recent": (st, why), "final": final,
                               "candidate": None if final[0] == "E_SELECTED" else "2024-12-31"}})
    return out


def listing_cases():
    """Repair 4 and 5. Malformed listing fields and membership conflicts; hand-stated expectations."""
    out = []
    # LS1 a null accession and a whitespace-padded accession beside a usable one (revision 1 crashed).
    c, s = case("LS1", 81, [L(None, "2026-02-10", form="8-K"), L(" 81-X ", "2026-02-11", form="10-Q"),
                            L("81-A1", "2026-02-10")], rev=[F(*FY25, 1, "81-A1", "2026-02-10")], rfc=None)
    out.append({"id": "LS1 unidentifiable listings", "cases": [c], "specs": s, "expect": {
        "final": ("E_SELECTED", "2025-12-31", "CONFIRMED"), "members": ["81-A1"], "unresolved": [],
        "unidentified": [("recent", 0, ["ACCESSION_MALFORMED"]), ("recent", 1, ["ACCESSION_MALFORMED"])],
        "determination": ("INCOMPLETE", ["UNIDENTIFIED_LISTINGS:2"]), "notion_a": "COMPLETE"}})
    # LS2 the supporting accession's listing has an impossible filing date: no cross-check, membership unresolved.
    c, s = case("LS2", 82, [L("82-A1", "2026-02-30")], rev=[F(*FY25, 1, "82-A1", "2026-02-10")], rfc=None)
    out.append({"id": "LS2 malformed filing date on the supporting accession", "cases": [c], "specs": s, "expect": {
        "final": ("E_SELECTED", "2025-12-31", "CONFIRMED"), "filed_only": True,
        "row_reason": ("Revenues/USD[0]", "LISTING_DATE_MALFORMED@recent[0]"), "members": [],
        "unresolved": [("82-A1", ["FILING_DATE_MALFORMED"])],
        "determination": ("INCOMPLETE", ["UNRESOLVED_MEMBERSHIP:1"])}})
    # LS3 a null form and an integer primary document: membership unresolved; the binding defect is kept.
    bad = dict(L("83-A1", "2026-02-10"), form=None, primaryDocument=7)
    c, s = case("LS3", 83, [bad], rev=[F(*FY25, 1, "83-A1", "2026-02-10")], rfc=None)
    out.append({"id": "LS3 malformed form and primary document", "cases": [c], "specs": s, "expect": {
        "final": ("E_SELECTED", "2025-12-31", "CONFIRMED"), "unresolved": [("83-A1", ["FORM_MALFORMED"])],
        "limitations": [("recent", 0, ["FORM_MALFORMED", "PRIMARY_DOCUMENT_MALFORMED"])],
        "determination": ("INCOMPLETE", ["UNRESOLVED_MEMBERSHIP:1"])}})
    # LS4 one accession listed as a 10-K (recent block) and an 8-K (page 1): reproduction item 5.
    d, p = filler(84, 1, {1: [L("84-A1", "2026-02-10", form="8-K")]})
    c, s = case("LS4", 84, [L("84-A1", "2026-02-10")], d, p, rev=[F(*FY25, 1, "84-A1", "2026-02-10")], rfc=None)
    out.append({"id": "LS4 10-K and 8-K listings of one accession", "cases": [c], "specs": s, "expect": {
        "final": ("E_SELECTED", "2025-12-31", "CONFIRMED"), "notion_a": "COMPLETE", "members": [],
        "unresolved": [("84-A1", ["CONFLICTING_LISTINGS"])], "conflicts": ["84-A1"],
        "determination": ("INCOMPLETE", ["UNRESOLVED_MEMBERSHIP:1"]),
        "report_has": ["U_s membership UNRESOLVED 84-A1", "('recent', '10-K', '2026-02-10')",
                       f"('{pname(84, 1)}', '8-K', '2026-02-10')"]}})
    # LS5 a 10-K and a 10-K/A listing of one accession, same date: both decide membership alike.
    d, p = filler(85, 1, {1: [L("85-A1", "2026-02-10", form="10-K/A")]})
    c, s = case("LS5", 85, [L("85-A1", "2026-02-10")], d, p, rev=[F(*FY25, 1, "85-A1", "2026-02-10")], rfc=None)
    out.append({"id": "LS5 conflicting listings that agree on membership", "cases": [c], "specs": s, "expect": {
        "final": ("E_SELECTED", "2025-12-31", "CONFIRMED"), "members": ["85-A1"], "unresolved": [],
        "conflicts": ["85-A1"], "determination": ("COMPLETE", [])}})
    return out


def elapsed_cases():
    """Repair 3. Hand-stated request start times under a small elapsed threshold."""
    out = []
    c, s = case("EL1", 91, [L("91-A1", "2026-02-10")], rev=[F(*FY25, 1, "91-A1", "2026-02-10")], rfc=None)
    s[surl(91)] = [(503, b"")] + s[surl(91)]
    out.append({"id": "EL1 threshold crossed during retry backoff (1 s; backoff to 2.05 s)", "cases": [c], "specs": s,
                "config": {"elapsed_seconds": 1.0}, "expect": {"starts": [0.0], "recent": "LIMIT: ELAPSED"}})
    c, s = case("EL2", 92, [L("92-A1", "2026-02-10")], rev=[F(*FY25, 1, "92-A1", "2026-02-10")], rfc=None)
    out.append({"id": "EL2 threshold crossed during pacing (0.1 s; pacing to 0.2 s)", "cases": [c], "specs": s,
                "config": {"elapsed_seconds": 0.1}, "latency": 0.01,
                "expect": {"starts": [0.0], "concept": (REV, "LIMIT: ELAPSED")}})
    return out
