"""Synthetic fixtures for harness revision 3. Every CIK, accession, value and date is invented.

Builds on slice_fixtures_r2.py (imported unmodified, sha256-pinned; its fixture correction applies unchanged).
Expected results are hand-stated literals derived from the fixtures: at T = 2026-10-01T00:00:00Z a filing date D is
visible when U(D) = D 23:59:59 at UTC-05:00 <= T, i.e. D <= 2026-09-29; D = 2026-09-30 has U(D) =
2026-10-01T04:59:59Z > T, so its availability is unresolved (no earliest bound is approved).
"""
import hashlib
import os

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "slice_fixtures_r2.py"), "rb") as _f:
    if hashlib.sha256(_f.read()).hexdigest() != "353b5069955cee1af168d01e2a88f64901f4cbb18daa569b73217988f44d886e":
        raise SystemExit("slice_fixtures_r2.py changed")
import slice_fixtures_r2 as FX2  # noqa: E402

L, F, case, filler, pname, surl, FY25, FY24 = FX2.L, FX2.F, FX2.case, FX2.filler, FX2.pname, FX2.surl, FX2.FY25, \
    FX2.FY24
AV = "AVAILABILITY_UNRESOLVED@2026-09-30"


def membership_cases():
    out = []
    # M1 the reproduction case: E = 2025-12-31 from a visible 10-K; a 10-Q listing dated 2026-09-30.
    c, s = case("M1", 101, [L("101-A1", "2026-02-10"), L("101-Q1", "2026-09-30", form="10-Q", rd="2026-06-30")],
                rev=[F(*FY25, 100, "101-A1", "2026-02-10")], rfc=None)
    out.append({"id": "M1 10-Q dated 2026-09-30: membership unresolved", "cases": [c], "specs": s, "expect": {
        "final": ("E_SELECTED", "2025-12-31", "CONFIRMED"), "notion_a": "COMPLETE",
        "members": ["101-A1"], "non_members": [], "unresolved": [("101-Q1", [AV])], "conflicts": [],
        "determination": ("INCOMPLETE", ["UNRESOLVED_MEMBERSHIP:1"]),
        "report_has": ["U_s membership UNRESOLVED 101-Q1: ['AVAILABILITY_UNRESOLVED@2026-09-30']",
                       "U_s determination: INCOMPLETE ['UNRESOLVED_MEMBERSHIP:1']",
                       "notion (a) metadata enumeration: COMPLETE"]}})
    # M2 every membership path in one case. Page 1 (filler, an 8-K dated 2026-09-30) is retrieved in step 1.
    rec = [L("102-A1", "2026-02-10"),                                   # visible 10-K, filed after E: member
           L("102-Q0", "2026-09-29", form="10-Q"),                      # 2026-09-29 is visible: member
           L("102-Q1", "2026-09-30", form="10-Q"),                      # U(D) > T: unresolved
           L("102-K1", "2026-09-30", form="8-K"),                       # form fails: determined non-member
           L("102-Qm1", "2025-11-05", form="10-Q"),                     # filed before E: determined non-member
           L("102-X1", "2026-09-30"), L("102-X2", "2026-02-10"), L("102-X3", "2026-02-10"),
           L("102-X4", "2026-09-29", form="10-Q")]
    page = [L("102-X1", "2026-09-30", form="10-Q"),                     # agree on form family, U(D) > T both
            L("102-X2", "2026-02-10", form="8-K"),                      # 10-K vs 8-K: decisions disagree
            L("102-X3", "2026-02-10", form="10-K/A"),                   # 10-K vs 10-K/A: both members
            L("102-X4", "2026-09-30", form="10-Q")]                     # 09-29 visible vs 09-30 unresolved
    d, p = filler(102, 1, {1: page})
    c, s = case("M2", 102, rec, d, p, rev=[F(*FY25, 100, "102-A1", "2026-02-10")], rfc=None)
    out.append({"id": "M2 visible, unresolved, conflicting and determined non-membership", "cases": [c], "specs": s,
                "expect": {
                    "final": ("E_SELECTED", "2025-12-31", "CONFIRMED"), "notion_a": "COMPLETE",
                    "members": ["102-A1", "102-Q0", "102-X3"],
                    "non_members": ["102-F001", "102-K1", "102-Qm1"],
                    "unresolved": [("102-Q1", [AV]), ("102-X1", [AV, "CONFLICTING_LISTINGS"]),
                                   ("102-X2", ["CONFLICTING_LISTINGS"]), ("102-X4", [AV, "CONFLICTING_LISTINGS"])],
                    "conflicts": ["102-X1", "102-X2", "102-X3", "102-X4"],
                    "determination": ("INCOMPLETE", ["UNRESOLVED_MEMBERSHIP:4"]),
                    "report_has": [f"U_s membership UNRESOLVED 102-X4: ['{AV}', 'CONFLICTING_LISTINGS']",
                                   "('recent', '10-Q', '2026-09-29')", f"('{pname(102, 1)}', '10-Q', '2026-09-30')",
                                   "determined outside U_s by their own listings: 3"]}})
    return out


def filed_only_cases():
    """Owner disposition 2026-11-01: FILED_ONLY support with an unusable submissions record."""
    out = []
    foreign = FX2.sub_body("0000000099", [L("103-A1", "2026-02-10")])
    c, s = FX2.FX0.case("M3", 103, [], rev=[F(*FY25, 100, "103-A1", "2026-02-10")], rfc=None)
    s[surl(103)] = [("ok", foreign)]
    out.append({"id": "M3 unusable record, concept identity holds: bounded FILED_ONLY selection shown",
                "cases": [c], "specs": s, "expect": {
                    "final": ("E_SELECTED", "2025-12-31", "CONFIRMED"), "recent": "UNUSABLE_IDENTITY",
                    "notion_reasons": ["RECENT_BLOCK:UNUSABLE_IDENTITY"],
                    "determination": ("INCOMPLETE", ["ENUMERATION_INCOMPLETE"]),
                    "report_has": ["selection support at E: bases ['FILED_ONLY']; NO LISTING CROSS-CHECK: "
                                   "submissions record UNUSABLE_IDENTITY (MISMATCHED_CIK); bounded slice selection "
                                   "only: establishes neither metadata completeness nor a validated snapshot"]}})
    c, s = FX2.FX0.case("M4", 104, [], rev=None, rfc=None)
    s[surl(104)] = [("ok", FX2.sub_body("0000000099", []))]
    s[FX2.curl(104, FX2.REV)] = [("ok", FX2.concept_body(99, FX2.REV, [F(*FY25, 100, "104-A1", "2026-02-10")]))]
    out.append({"id": "M4 unusable record and a concept naming another CIK: no E", "cases": [c], "specs": s,
                "expect": {"final": ("SELECTION_UNRESOLVED", None, "REMAINED_UNRESOLVED"),
                           "recent": "UNUSABLE_IDENTITY", "concept": ("Revenues", "UNPARSEABLE")}})
    c, s = case("M5", 105, [L("105-OTHER", "2026-02-10", form="8-K")],
                rev=[F(*FY25, 100, "105-A1", "2026-02-10")], rfc=None)
    out.append({"id": "M5 usable record that does not list the supporting accession", "cases": [c], "specs": s,
                "expect": {"final": ("E_SELECTED", "2025-12-31", "CONFIRMED"), "recent": "PARSED",
                           "report_has": ["selection support at E: bases ['FILED_ONLY']"],
                           "report_lacks": ["NO LISTING CROSS-CHECK"]}})
    return out
