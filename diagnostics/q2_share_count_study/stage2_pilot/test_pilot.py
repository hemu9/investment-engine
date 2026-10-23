"""Synthetic checks for the Q2 Stage 2 pilot tooling (no network, no model, no observed filing content).

Run from the repository root:
    .venv/bin/python -m unittest diagnostics/q2_share_count_study/stage2_pilot/test_pilot.py
"""

from __future__ import annotations

import copy
import io
import json
import shutil
import sys
import tempfile
import unittest
import urllib.error
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import budget  # noqa: E402
import checks  # noqa: E402
import collect  # noqa: E402
import packets  # noqa: E402
import study  # noqa: E402

RULES, RULES_SHA = packets.load_rules()

INSTANCE = b"""<?xml version="1.0" encoding="utf-8"?>
<xbrl xmlns="http://www.xbrl.org/2003/instance" xmlns:us-gaap="http://fasb.org/us-gaap/2025"
  xmlns:xbrldi="http://xbrl.org/2006/xbrldi" xmlns:iso4217="http://www.xbrl.org/2003/iso4217">
  <context id="c-1"><entity><identifier scheme="http://www.sec.gov/CIK">0000000001</identifier></entity>
    <period><startDate>2025-01-01</startDate><endDate>2025-12-31</endDate></period></context>
  <context id="c-2"><entity><identifier scheme="http://www.sec.gov/CIK">0000000001</identifier>
    <segment><xbrldi:explicitMember dimension="us-gaap:StatementEquityComponentsAxis">us-gaap:CommonStockMember</xbrldi:explicitMember></segment></entity>
    <period><instant>2025-12-31</instant></period></context>
  <context id="c-3"><entity><identifier scheme="http://www.sec.gov/CIK">0000000001</identifier></entity>
    <period><instant>2024-12-31</instant></period></context>
  <unit id="shares"><measure>shares</measure></unit>
  <unit id="usdPerShare"><divide><unitNumerator><measure>iso4217:USD</measure></unitNumerator>
    <unitDenominator><measure>shares</measure></unitDenominator></divide></unit>
  <us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding contextRef="c-1" decimals="1" unitRef="shares">716.4</us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding>
  <us-gaap:WeightedAverageNumberOfSharesOutstandingBasic contextRef="c-1" decimals="1" unitRef="shares">713.4</us-gaap:WeightedAverageNumberOfSharesOutstandingBasic>
  <us-gaap:IncrementalCommonSharesAttributableToShareBasedPaymentArrangements contextRef="c-1" decimals="-5" unitRef="shares">3000000</us-gaap:IncrementalCommonSharesAttributableToShareBasedPaymentArrangements>
  <us-gaap:EarningsPerShareDiluted contextRef="c-1" decimals="2" unitRef="usdPerShare">11.95</us-gaap:EarningsPerShareDiluted>
  <us-gaap:CommonStockSharesOutstanding contextRef="c-2" decimals="-6" unitRef="shares">7969000000</us-gaap:CommonStockSharesOutstanding>
  <us-gaap:CommonStockSharesOutstanding contextRef="c-3" decimals="-6" unitRef="shares">7000000000</us-gaap:CommonStockSharesOutstanding>
  <us-gaap:Revenues contextRef="c-1" decimals="-6" unitRef="shares">5</us-gaap:Revenues>
</xbrl>
"""

_CTX = """<xbrli:context id="c-1"><xbrli:entity><xbrli:identifier scheme="http://www.sec.gov/CIK">0000000001</xbrli:identifier></xbrli:entity>
<xbrli:period><xbrli:startDate>2025-01-01</xbrli:startDate><xbrli:endDate>2025-12-31</xbrli:endDate></xbrli:period></xbrli:context>
<xbrli:context id="c-2"><xbrli:entity><xbrli:identifier scheme="http://www.sec.gov/CIK">0000000001</xbrli:identifier>
<xbrli:segment><xbrldi:explicitMember dimension="us-gaap:StatementEquityComponentsAxis">us-gaap:CommonStockMember</xbrldi:explicitMember></xbrli:segment></xbrli:entity>
<xbrli:period><xbrli:instant>2025-12-31</xbrli:instant></xbrli:period></xbrli:context>
<xbrli:context id="c-3"><xbrli:entity><xbrli:identifier scheme="http://www.sec.gov/CIK">0000000001</xbrli:identifier></xbrli:entity>
<xbrli:period><xbrli:instant>2024-12-31</xbrli:instant></xbrli:period></xbrli:context>
<xbrli:unit id="shares"><xbrli:measure>shares</xbrli:measure></xbrli:unit>
<xbrli:unit id="usdPerShare"><xbrli:divide><xbrli:unitNumerator><xbrli:measure>iso4217:USD</xbrli:measure></xbrli:unitNumerator>
<xbrli:unitDenominator><xbrli:measure>shares</xbrli:measure></xbrli:unitDenominator></xbrli:divide></xbrli:unit>"""

DIL = ('<ix:nonFraction name="us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding" contextRef="c-1" unitRef="shares" '
       'decimals="1" scale="6" format="ixt:num-dot-decimal">716.4</ix:nonFraction>')

INLINE = f"""<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:ix="http://www.xbrl.org/2013/inlineXBRL"
  xmlns:xbrli="http://www.xbrl.org/2003/instance" xmlns:xbrldi="http://xbrl.org/2006/xbrldi"
  xmlns:us-gaap="http://fasb.org/us-gaap/2025" xmlns:iso4217="http://www.xbrl.org/2003/iso4217">
<head><title>Synthetic</title><style>p {{ color: black; }}</style></head>
<body>
<div style="display:none"><ix:header><ix:hidden>
<ix:nonFraction name="us-gaap:CommonStockSharesOutstanding" contextRef="c-3" unitRef="shares" decimals="-6" scale="6">7,000</ix:nonFraction>
</ix:hidden><ix:resources>{_CTX}</ix:resources></ix:header></div>
<p>SYNTHETIC HEADING (In millions&#160;of shares)</p>
<table><tr><td>Weighted-average shares &#8212; diluted</td><td></td><td>{DIL}</td></tr>
<tr><td>Basic</td><td><ix:nonFraction name="us-gaap:WeightedAverageNumberOfSharesOutstandingBasic" contextRef="c-1" unitRef="shares" decimals="1" scale="6">713.4</ix:nonFraction></td></tr>
<tr><td>Nested</td><td><table><tr><td>inner <ix:nonFraction name="us-gaap:EarningsPerShareDiluted" contextRef="c-1" unitRef="usdPerShare" decimals="2">11.95</ix:nonFraction></td></tr></table></td></tr>
</table>
<p>Text with <ix:nonFraction name="us-gaap:IncrementalCommonSharesAttributableToShareBasedPaymentArrangements" contextRef="c-1" unitRef="shares" decimals="-5" scale="6">3.0</ix:nonFraction> outside tables.</p>
<ix:nonNumeric name="us-gaap:EarningsPerShareTextBlock" contextRef="c-1" continuedAt="k1"><p>EPS note part one.</p></ix:nonNumeric>
<div>Intervening text</div>
<ix:continuation id="k1" continuedAt="k2"><p>part two</p></ix:continuation>
<ix:continuation id="k2"><p>part three</p></ix:continuation>
<ix:nonNumeric name="us-gaap:StockholdersEquityNoteDisclosureTextBlock" contextRef="c-1" continuedAt="gone"><p>equity</p></ix:nonNumeric>
<table><tr><td>Shares outstanding</td><td><ix:nonFraction name="us-gaap:CommonStockSharesOutstanding" contextRef="c-2" unitRef="shares" decimals="-6" scale="6">7,969</ix:nonFraction></td></tr>
<tr><td>Again</td><td>{DIL}</td></tr></table>
</body></html>
""".encode("utf-8")

_LOC = "https://xbrl.fasb.org/us-gaap/2025/elts/us-gaap-2025.xsd#"
LABELS = f"""<?xml version="1.0" encoding="utf-8"?>
<link:linkbase xmlns:link="http://www.xbrl.org/2003/linkbase" xmlns:xlink="http://www.w3.org/1999/xlink">
<link:labelLink xlink:type="extended" xlink:role="http://www.xbrl.org/2003/role/link">
<link:loc xlink:type="locator" xlink:href="{_LOC}us-gaap_WeightedAverageNumberOfDilutedSharesOutstanding" xlink:label="loc_d"/>
<link:label xlink:type="resource" xlink:label="lab_d" xlink:role="http://www.xbrl.org/2003/role/label" xml:lang="en-US">Weighted
  average diluted</link:label>
<link:label xlink:type="resource" xlink:label="lab_d" xlink:role="http://www.xbrl.org/2003/role/terseLabel" xml:lang="en-US">Diluted</link:label>
<link:labelArc xlink:type="arc" xlink:from="loc_d" xlink:to="lab_d"/>
<link:loc xlink:type="locator" xlink:href="{_LOC}us-gaap_CommonStockMember" xlink:label="loc_m"/>
<link:label xlink:type="resource" xlink:label="lab_m" xlink:role="http://www.xbrl.org/2003/role/label" xml:lang="en-US">Common Stock</link:label>
<link:labelArc xlink:type="arc" xlink:from="loc_m" xlink:to="lab_m"/>
<link:loc xlink:type="locator" xlink:href="{_LOC}us-gaap_Revenues" xlink:label="loc_r"/>
<link:label xlink:type="resource" xlink:label="lab_r" xlink:role="http://www.xbrl.org/2003/role/label" xml:lang="en-US">Revenue</link:label>
<link:labelArc xlink:type="arc" xlink:from="loc_r" xlink:to="lab_r"/>
</link:labelLink></link:linkbase>
""".encode("utf-8")

PRESENTATION = f"""<?xml version="1.0" encoding="utf-8"?>
<link:linkbase xmlns:link="http://www.xbrl.org/2003/linkbase" xmlns:xlink="http://www.w3.org/1999/xlink">
<link:presentationLink xlink:type="extended" xlink:role="http://example.invalid/role/EPS">
<link:loc xlink:type="locator" xlink:href="{_LOC}us-gaap_EarningsPerShareAbstract" xlink:label="p1"/>
<link:loc xlink:type="locator" xlink:href="{_LOC}us-gaap_WeightedAverageNumberOfDilutedSharesOutstanding" xlink:label="p2"/>
<link:presentationArc xlink:type="arc" xlink:from="p1" xlink:to="p2" order="1" preferredLabel="http://www.xbrl.org/2003/role/terseLabel"/>
</link:presentationLink></link:linkbase>
""".encode("utf-8")

DIL_EL = "us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding"
CSO = "us-gaap:CommonStockSharesOutstanding"


def syn_rules(**caps) -> dict:
    r = copy.deepcopy(RULES)
    case = copy.deepcopy(r["cases"]["WMT"])
    case.update({"E": "2025-12-31", "period": "2025-01-01..2025-12-31",
                 "focus_facts": [[DIL_EL, "c-1"], ["us-gaap:WeightedAverageNumberOfSharesOutstandingBasic", "c-1"],
                                 [CSO, "c-2"], ["us-gaap:CommonStockSharesIssued", "c-1"]],
                 "extra_all_contexts_elements": [CSO],
                 "sub_questions": [{"id": "SYN-1", "text": "free", "permitted_answers": ["FREE_TEXT_OR_UNRESOLVED"]},
                                   {"id": "SYN-2", "text": "cat", "permitted_answers": ["SAME", "DIFFERENT", "UNRESOLVED"]},
                                   {"id": "SYN-3", "text": "absence", "permitted_answers":
                                    ["AFFIRMATIVE_STATEMENT_FOUND", "NOT_FOUND_IN_PACKET", "UNRESOLVED"]}]})
    r["cases"] = {"SYN": case}
    schema = copy.deepcopy(RULES["output_schemas"]["WMT"])
    schema["properties"]["case_id"]["enum"] = ["SYN"]
    schema["properties"]["answers"]["items"]["properties"]["sub_question_id"]["enum"] = ["SYN-1", "SYN-2", "SYN-3"]
    r["output_schemas"] = {"SYN": schema}
    r["selection"]["size_caps_rendered_chars"].update(caps)
    return r


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for name, data in (("syn_instance.xml", INSTANCE), ("syn.htm", INLINE), ("syn_lab.xml", LABELS),
                           ("syn_pre.xml", PRESENTATION)):
            (self.tmp / name).write_bytes(data)
        self.paths = {"instance": self.tmp / "syn_instance.xml", "inline": self.tmp / "syn.htm",
                      "labels": self.tmp / "syn_lab.xml", "presentation": self.tmp / "syn_pre.xml"}
        self.files = {p.name: p for p in self.paths.values()}

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def build(self, rules=None, paths=None, expected=None):
        return packets.build_case("SYN", rules or syn_rules(), paths or self.paths, expected or {})

    @staticmethod
    def by_part(built, part):
        return [x for x in built["excerpts"] if x["part"] == part]

    @staticmethod
    def codes(built):
        return [l["code"] for l in built["limitations"]]


# --- packets -----------------------------------------------------------------------------------------------

class TestRendering(unittest.TestCase):
    def test_table_cells_rows_and_skipped_subtrees(self):
        html = (b'<div><ix:header><p>HIDDEN</p></ix:header><style>x{}</style><p>Head&#160;line</p>'
                b'<table><tr><td>A</td><td></td><td>1&#160;000</td></tr><tr><th>B</th><td>(2)</td></tr></table>'
                b'<p>after</p></div>')
        self.assertEqual(packets.render_html(html), "Head line\nA | 1 000\nB | (2)\nafter")

    def test_nested_table_stays_in_its_cell(self):
        html = b"<table><tr><td>outer</td><td><table><tr><td>x</td><td>y</td></tr></table></td></tr><tr><td>next</td></tr></table>"
        self.assertEqual(packets.render_html(html), "outer | x y\nnext")

    def test_suffix_lines_keeps_whole_lines(self):
        self.assertEqual(packets.suffix_lines("aaaa\nbb\ncc", 5), "bb\ncc")
        self.assertEqual(packets.suffix_lines("aaaaaa", 5), "")

    def test_empty_element_and_quoted_gt_ranges(self):
        data = b'<r><a x="1>2"/><b>t</b><c/></r>'
        els = packets.scan(data)
        self.assertEqual([data[e["start"]:e["end"]] for e in els[1:]], [b'<a x="1>2"/>', b"<b>t</b>", b"<c/>"])


class TestPacketBuild(Fixture):
    def test_part_a_selection_and_fact_lines(self):
        a = self.by_part(self.build(), "A")
        lines = [x["text"] for x in a]
        self.assertEqual(len(a), 6)   # four c-1 facts, CSO at E (c-2) and CSO in another context (extra element)
        self.assertFalse(any("Revenues" in t for t in lines))
        cso = next(x for x in a if "c-2" in x["text"])
        self.assertEqual(cso["metadata"], {"period": "instant 2025-12-31", "unit": "shares",
                                           "dimensions": "us-gaap:StatementEquityComponentsAxis=us-gaap:CommonStockMember"})
        eps = next(x for x in a if "EarningsPerShareDiluted" in x["text"])
        self.assertIn("| unit iso4217:USD/shares | decimals 2 | value 11.95", eps["text"])
        self.assertEqual([s["role"] for s in eps["sources"]], ["fact", "context", "unit"])

    def test_focus_fact_absence_is_a_limitation(self):
        built = self.build()
        self.assertIn(("A", "FOCUS_FACT_NOT_FOUND"), [(l["part"], l["code"]) for l in built["limitations"]])

    def test_inline_facts_hidden_and_origin(self):
        built = self.build()
        b1f = self.by_part(built, "B1F")
        self.assertEqual(len(b1f), 7)
        hidden = [x for x in b1f if "placement inside ix:hidden" in x["text"]]
        self.assertEqual(len(hidden), 1)
        self.assertEqual(hidden[0]["sources"][-1]["role"], "hidden")
        self.assertIn("FACT_HIDDEN", self.codes(built))
        dil = [x for x in b1f if DIL_EL in x["text"]]
        self.assertEqual(len(dil), 2)
        self.assertEqual(dil[0]["family"], dil[1]["family"])            # repeated source material: same family
        self.assertNotEqual(dil[0]["sources"][0]["start"], dil[1]["sources"][0]["start"])
        a_dil = next(x for x in self.by_part(built, "A") if DIL_EL in x["text"])
        self.assertEqual(a_dil["origin_key"], dil[0]["origin_key"])   # same tagged fact across files
        self.assertIn("scale 6 | format ixt:num-dot-decimal", dil[0]["text"])

    def test_tables_innermost_preceding_text_and_blocks(self):
        built = self.build()
        tables = self.by_part(built, "B1T")
        self.assertEqual(len(tables), 3)
        inner = next(t for t in tables if t["text"] == "inner 11.95")
        self.assertEqual(inner["table_depth"], 2)
        outer = next(t for t in tables if t["text"].startswith("Weighted-average"))
        self.assertIn("Basic | 713.4", outer["text"])
        b2 = next(x for x in self.by_part(built, "B2") if x["precedes"] == outer["id"])
        self.assertTrue(b2["text"].endswith("SYNTHETIC HEADING (In millions of shares)"))
        self.assertNotIn("7,000", b2["text"])                       # ix:header content never enters B2
        b4 = self.by_part(built, "B4")
        self.assertEqual([x["text"] for x in b4], ["Text with 3.0 outside tables."])

    def test_text_block_chain_missing_continuation_and_absence(self):
        built = self.build()
        b3 = self.by_part(built, "B3")
        self.assertEqual(len(b3), 1)
        self.assertEqual([s["role"] for s in b3[0]["sources"]], ["block", "continuation", "continuation"])
        self.assertEqual(b3[0]["text"], "EPS note part one.\npart two\npart three")
        codes = self.codes(built)
        self.assertIn("CONTINUATION_MISSING", codes)
        self.assertIn("TEXT_BLOCK_ABSENT", codes)

    def test_labels_and_presentation_bind_all_ranges(self):
        built = self.build()
        cl = self.by_part(built, "CL")
        self.assertEqual(sorted(x["text"] for x in cl), [
            "LABEL us-gaap_CommonStockMember | role http://www.xbrl.org/2003/role/label | lang en-US | Common Stock",
            "LABEL us-gaap_WeightedAverageNumberOfDilutedSharesOutstanding | role http://www.xbrl.org/2003/role/label"
            " | lang en-US | Weighted average diluted",
            "LABEL us-gaap_WeightedAverageNumberOfDilutedSharesOutstanding | role http://www.xbrl.org/2003/role/"
            "terseLabel | lang en-US | Diluted"])
        self.assertTrue(all([s["role"] for s in x["sources"]] == ["loc", "arc", "label"] for x in cl))
        cp = self.by_part(built, "CP")
        self.assertEqual(len(cp), 1)
        self.assertEqual([s["role"] for s in cp[0]["sources"]], ["link", "arc", "from", "to"])
        self.assertIn("ROLE_TITLE_UNAVAILABLE", self.codes(built))
        self.assertIn("LABEL_ABSENT", self.codes(built))
        self.assertIn("PRESENTATION_ABSENT", self.codes(built))

    def test_oversize_excerpt_is_a_limitation_not_a_truncation(self):
        built = self.build(rules=syn_rules(B1T=12))
        self.assertTrue(all(len(t["text"]) <= 12 for t in self.by_part(built, "B1T")))
        self.assertIn("EXCERPT_TOO_LARGE", self.codes(built))

    def test_missing_and_mismatched_documents(self):
        built = self.build(paths=dict(self.paths, labels=None), expected={"syn_pre.xml": "0" * 64})
        codes = self.codes(built)
        self.assertIn("DOCUMENT_MISSING", codes)
        self.assertIn("HASH_MISMATCH", codes)
        self.assertEqual(self.by_part(built, "CL") + self.by_part(built, "CP"), [])

    def test_deterministic(self):
        a, b = self.build(), self.build()
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))
        self.assertEqual(packets.packet_text(a, RULES_SHA), packets.packet_text(b, RULES_SHA))

    def test_every_excerpt_rerenders(self):
        for x in self.build()["excerpts"]:
            self.assertEqual(packets.verify_binding(x, self.files), (True, "OK"), x["id"])


class TestBindingFailures(Fixture):
    def setUp(self):
        super().setUp()
        self.x = next(x for x in self.build()["excerpts"] if x["part"] == "B3")

    def test_rerender_mismatch(self):
        self.assertEqual(packets.verify_binding(dict(self.x, text=self.x["text"] + " "), self.files)[1],
                         "RERENDER_MISMATCH")

    def test_hash_mismatch(self):
        p = self.paths["inline"]
        p.write_bytes(p.read_bytes().replace(b"part two", b"part 2!!"))
        self.assertTrue(packets.verify_binding(self.x, self.files)[1].startswith("HASH_MISMATCH"))

    def test_range_outside_file(self):
        bad = copy.deepcopy(self.x)
        bad["sources"][1]["end"] = 10**9
        self.assertTrue(packets.verify_binding(bad, self.files)[1].startswith("RANGE_OUTSIDE_FILE"))

    def test_source_missing(self):
        self.assertTrue(packets.verify_binding(self.x, {})[1].startswith("SOURCE_MISSING"))


# --- checks ------------------------------------------------------------------------------------------------

class TestChecks(Fixture):
    def setUp(self):
        super().setUp()
        self.rules = syn_rules()
        self.packet = self.build(self.rules)
        ex = self.packet["excerpts"]
        self.a_dil = next(x for x in ex if x["part"] == "A" and DIL_EL in x["text"])
        self.a_cso = next(x for x in ex if x["part"] == "A" and "c-2" in x["text"])
        self.b2 = next(x for x in ex if x["part"] == "B2")

    def stmt(self, sid, x, quote=None, meta=None):
        m = meta or (x["metadata"] or {k: checks.NOT_STATED for k in ("period", "unit", "dimensions")})
        return {"statement_id": sid, "excerpt_id": x["id"], "quote": quote or x["text"][:20],
                "source_metadata_as_read": dict(m), "reviewer_reading": "reading"}

    @staticmethod
    def ans(qid, value, status="SUPPORTED_BY_PACKET", sup=(), counter=(), missing="", interp="i", outside=False):
        return {"sub_question_id": qid, "answer": value, "status": status, "interpretation": interp,
                "supporting_statement_ids": list(sup), "counterevidence_statement_ids": list(counter),
                "missing_evidence_explanation": missing, "uses_outside_knowledge": outside}

    def response(self, statements, answers, role="INITIAL_READER", stop="end_turn", transport="RETURNED", text=None):
        body = {"case_id": "SYN", "role": role, "source_statements": statements, "answers": answers,
                "unresolved_questions": []}
        return {"case_id": "SYN", "role": role, "transport": transport, "stop_reason": stop,
                "text": json.dumps(body) if text is None else text, "usage": None}

    def run_check(self, rec):
        return checks.check_response(rec, self.rules, self.packet, self.files)

    def full(self, two_value="SAME", interp="i", role="INITIAL_READER"):
        s = [self.stmt("s1", self.a_dil), self.stmt("s2", self.b2)]
        a = [self.ans("SYN-1", "free text", sup=["s2"], interp=interp), self.ans("SYN-2", two_value, sup=["s1"], interp=interp),
             self.ans("SYN-3", "NOT_FOUND_IN_PACKET", status="NOT_FOUND_IN_PACKET",
                      missing="No excerpt states shares outstanding without the equity-component dimension.")]
        return self.response(s, a, role=role)

    def test_matching_categories_with_contradictory_free_text_are_not_a_concordant_reading(self):
        r = self.run_check(self.full(interp="Both figures are in millions of shares."))
        v = self.run_check(self.full(interp="Both figures are in single shares, not millions.", role="BLINDED_VERIFIER"))
        c = checks.compare(r, v, self.rules, self.packet)
        row = c["sub_questions"]["SYN-2"]
        self.assertEqual(row["categorical_agreement"], "SAME_SUBSTANTIVE_VALUE")
        self.assertEqual(row["free_text_semantic_agreement"], "UNASSESSED")
        self.assertNotEqual(row["reader"]["interpretation"], row["verifier"]["interpretation"])
        self.assertEqual(c["sub_questions"]["SYN-1"]["categorical_agreement"], "NOT_APPLICABLE_FREE_TEXT")
        self.assertIsNone(c["summary"]["case_level_reading_label"])
        self.assertEqual(c["summary"]["free_text_semantic_agreement"], "UNASSESSED")
        self.assertIn("not independent evidence", c["caveat"])
        self.assertNotIn("CONCORDANT", json.dumps(c))

    def test_missing_evidence_answers_are_well_formed(self):
        chk = self.run_check(self.full())
        self.assertEqual(chk["response_state"], "COMPLETE")
        self.assertEqual(chk["answers"]["SYN-3"]["checked_kind"], "MISSING_EVIDENCE")
        self.assertEqual(chk["answers"]["SYN-3"]["checked_value"], "NOT_FOUND_IN_PACKET")
        rec = self.response([], [self.ans("SYN-1", "UNRESOLVED", status="NOT_FOUND_IN_PACKET", missing="No label text."),
                                 self.ans("SYN-2", "UNRESOLVED", status="NOT_FOUND_IN_PACKET",
                                          missing="No excerpt states a unit for the increment row."),
                                 self.ans("SYN-3", "UNRESOLVED", status="NOT_FOUND_IN_PACKET", missing="x")])
        chk = self.run_check(rec)
        self.assertEqual(chk["response_state"], "COMPLETE")
        self.assertEqual({a["checked_kind"] for a in chk["answers"].values()}, {"MISSING_EVIDENCE"})
        self.assertEqual(chk["statements"], {})

    def test_missing_evidence_form_violations(self):
        s = [self.stmt("s1", self.a_dil)]
        rec = self.response(s, [
            self.ans("SYN-1", "UNRESOLVED", status="AMBIGUOUS"),                                       # no basis
            self.ans("SYN-2", "UNRESOLVED", status="NOT_FOUND_IN_PACKET", missing="   "),              # unexplained
            self.ans("SYN-3", "NOT_FOUND_IN_PACKET", status="NOT_FOUND_IN_PACKET", sup=["s1"], missing="m")])
        a = self.run_check(rec)["answers"]
        self.assertEqual(a["SYN-1"]["reasons"], ["UNRESOLVED_WITHOUT_BASIS"])
        self.assertEqual(a["SYN-2"]["reasons"], ["MISSING_EVIDENCE_UNEXPLAINED"])
        self.assertEqual(a["SYN-3"]["reasons"], ["MISSING_EVIDENCE_WITH_SUPPORT"])
        rec = self.response(s, [self.ans("SYN-1", "x", sup=["s1"]), self.ans("SYN-2", "SAME", sup=["s1"]),
                                self.ans("SYN-3", "NOT_FOUND_IN_PACKET", sup=["s1"])])
        self.assertIn("STATUS_VALUE_INCONSISTENT", self.run_check(rec)["answers"]["SYN-3"]["reasons"])

    def test_duplicate_and_missing_answers(self):
        s = [self.stmt("s1", self.a_dil)]
        rec = self.response(s, [self.ans("SYN-1", "a", sup=["s1"]), self.ans("SYN-1", "b", sup=["s1"]),
                                self.ans("SYN-2", "SAME", sup=["s1"])])
        a = self.run_check(rec)["answers"]
        self.assertEqual(a["SYN-1"]["reasons"], ["DUPLICATE_ANSWER"])
        self.assertEqual(len(a["SYN-1"]["original"]), 2)
        self.assertEqual(a["SYN-3"]["reasons"], ["MISSING_ANSWER"])
        self.assertEqual(a["SYN-2"]["checked_kind"], "SUBSTANTIVE")

    def test_duplicate_statement_ids_and_invalid_references(self):
        s = [self.stmt("s1", self.a_dil), self.stmt("s1", self.a_cso), self.stmt("s2", self.a_dil)]
        rec = self.response(s, [self.ans("SYN-1", "a", sup=["s1"]), self.ans("SYN-2", "SAME", sup=["s9"]),
                                self.ans("SYN-3", "UNRESOLVED", status="AMBIGUOUS", sup=["s2"], counter=["s2"])])
        chk = self.run_check(rec)
        self.assertTrue(all("DUPLICATE_STATEMENT_ID" in v["failures"] for k, v in chk["statements"].items() if "#" in k))
        self.assertEqual(chk["answers"]["SYN-1"]["reasons"], ["INVALID_REFERENCE"])
        self.assertEqual(chk["answers"]["SYN-2"]["reasons"], ["INVALID_REFERENCE"])
        self.assertEqual(chk["answers"]["SYN-3"]["reasons"], ["STATEMENT_CITED_BOTH_WAYS"])

    def test_mixed_context_evidence_is_checked_per_statement(self):
        s = [self.stmt("s1", self.a_dil), self.stmt("s2", self.a_cso), self.stmt("s3", self.b2),
             self.stmt("s4", self.a_cso, meta=self.a_dil["metadata"])]
        rec = self.response(s, [self.ans("SYN-1", "a", sup=["s3"]), self.ans("SYN-2", "DIFFERENT", sup=["s1", "s2"]),
                                self.ans("SYN-3", "AFFIRMATIVE_STATEMENT_FOUND", sup=["s4"])])
        chk = self.run_check(rec)
        st = chk["statements"]
        self.assertEqual([st[i]["d5"] for i in ("s1", "s2", "s3", "s4")], ["MATCH", "MATCH", "NOT_CHECKABLE", "MISMATCH"])
        self.assertEqual(st["s4"]["d5_fields_mismatched"], ["period", "dimensions"])
        self.assertNotEqual(st["s1"]["literal_source_metadata"], st["s2"]["literal_source_metadata"])
        self.assertFalse(st["s1"]["reviewer_reading_assessed"])
        self.assertEqual(chk["answers"]["SYN-2"]["checked_kind"], "SUBSTANTIVE")       # two contexts, both bound
        self.assertEqual(chk["answers"]["SYN-3"]["checked_value"], "UNSUPPORTED")      # its only support failed D5

    def test_invalid_bindings_and_quotes(self):
        s = [{"statement_id": "s1", "excerpt_id": "SYN-B9-999", "quote": "x",
              "source_metadata_as_read": {k: checks.NOT_STATED for k in ("period", "unit", "dimensions")},
              "reviewer_reading": "r"},
             self.stmt("s2", self.b2, quote="SYNTHETIC  HEADING"), self.stmt("s3", self.b2, quote="not in the excerpt")]
        rec = self.response(s, [self.ans("SYN-1", "a", sup=["s1"]), self.ans("SYN-2", "SAME", sup=["s2"]),
                                self.ans("SYN-3", "UNRESOLVED", status="AMBIGUOUS", sup=["s3"])])
        chk = self.run_check(rec)
        st = chk["statements"]
        self.assertIn("D3_UNKNOWN_EXCERPT", st["s1"]["failures"])
        self.assertEqual((st["s2"]["d2_exact"], st["s2"]["d2_whitespace_normalized"]), (False, True))
        self.assertFalse(st["s2"]["survives"])                                          # normalized match never upgrades
        self.assertEqual(chk["answers"]["SYN-2"]["checked_value"], "UNSUPPORTED")
        self.assertEqual(chk["answers"]["SYN-3"]["checked_kind"], "UNRESOLVED")
        tampered = copy.deepcopy(self.packet)
        next(x for x in tampered["excerpts"] if x["id"] == self.b2["id"])["text"] += " SYNTHETIC"
        chk = checks.check_response(self.response([self.stmt("s1", self.b2, quote="SYNTHETIC")],
                                                  [self.ans("SYN-1", "a", sup=["s1"])]), self.rules, tampered, self.files)
        self.assertIn("D3_RERENDER_MISMATCH", chk["statements"]["s1"]["failures"])

    def test_outside_knowledge_and_non_supported_status(self):
        s = [self.stmt("s1", self.a_dil)]
        rec = self.response(s, [self.ans("SYN-1", "a", sup=["s1"], outside=True),
                                self.ans("SYN-2", "SAME", status="AMBIGUOUS", sup=["s1"]),
                                self.ans("SYN-3", "UNRESOLVED", status="CONFLICTING", sup=["s1"], outside=True)])
        a = self.run_check(rec)["answers"]
        self.assertEqual((a["SYN-1"]["checked_value"], a["SYN-1"]["reasons"]), ("UNSUPPORTED", ["USES_OUTSIDE_KNOWLEDGE"]))
        self.assertEqual(a["SYN-2"]["reasons"], ["STATUS_AMBIGUOUS"])
        self.assertEqual(a["SYN-3"]["checked_kind"], "UNRESOLVED")
        self.assertEqual(a["SYN-1"]["original"]["answer"], "a")                        # original wording kept

    def test_interrupted_and_malformed_responses(self):
        good = self.full()
        cases = {
            "TRUNCATED": dict(good, stop_reason="max_tokens", text=good["text"][:40]),
            "REFUSED": dict(good, stop_reason="refusal", text=""),
            "NO_RESPONSE": dict(good, transport="TIMEOUT", stop_reason=None, text=None),
            "UNEXPECTED_STOP": dict(good, stop_reason="pause_turn"),
            "MALFORMED": dict(good, text="{not json"),
        }
        for state, rec in cases.items():
            chk = self.run_check(rec)
            self.assertEqual(chk["response_state"], state)
            self.assertEqual({a["checked_kind"] for a in chk["answers"].values()}, {"NO_CHECKED_ANSWER"})
        body = json.loads(good["text"])
        body["extra"] = 1
        self.assertEqual(self.run_check(dict(good, text=json.dumps(body)))["response_state"], "MALFORMED")
        body = json.loads(good["text"])
        body["role"] = "BLINDED_VERIFIER"
        self.assertEqual(self.run_check(dict(good, text=json.dumps(body)))["response_state"], "MALFORMED")
        r = self.run_check(cases["TRUNCATED"])
        v = self.run_check(self.full(role="BLINDED_VERIFIER"))
        c = checks.compare(r, v, self.rules, self.packet)
        self.assertEqual({row["categorical_agreement"] for row in c["sub_questions"].values()},
                         {"NOT_COMPARED_RESPONSE_STATE"})


# --- budget ------------------------------------------------------------------------------------------------

class TestBudget(unittest.TestCase):
    def ledger(self, approved="5.21"):
        bp = RULES["budget_proposal"]
        return budget.Ledger(approved_usd=Decimal(approved), max_invocations=bp["calls"],
                             input_gate_tokens=bp["input_gate_tokens"], margin=Decimal(bp["estimate_margin"]),
                             allowance_tokens=bp["injected_prompt_allowance_tokens"], max_tokens=bp["max_tokens"],
                             input_usd_per_mtok=Decimal(bp["input_usd_per_mtok"]),
                             output_usd_per_mtok=Decimal(bp["output_usd_per_mtok"]))

    def test_upper_estimate_and_planning_bound(self):
        self.assertEqual(self.ledger().upper_estimate(120000), Decimal("0.868"))
        pb = budget.planning_bound(calls=6, input_gate_tokens=120000, margin=Decimal("0.10"), allowance_tokens=5000,
                                   max_tokens=16000, input_usd_per_mtok=Decimal(4), output_usd_per_mtok=Decimal(20))
        self.assertEqual(pb["total_usd"], Decimal("5.208"))
        geo = budget.planning_bound(calls=6, input_gate_tokens=120000, margin=Decimal("0.10"), allowance_tokens=5000,
                                    max_tokens=16000, input_usd_per_mtok=Decimal(4), output_usd_per_mtok=Decimal(20),
                                    multiplier=Decimal("1.1"))
        self.assertEqual(geo["total_usd"], Decimal("5.7288"))

    def test_gate_applies_to_the_preflight_count(self):
        led = self.ledger()
        self.assertEqual(led.preflight(120001), (False, "INPUT_GATE_EXCEEDED"))
        self.assertEqual(led.preflight(None), (False, "NO_PREFLIGHT_COUNT"))
        self.assertEqual(led.preflight(120000), (True, "OK"))

    def test_missing_usage_is_never_zero_and_threshold_stops(self):
        led = self.ledger(approved="2.0")
        e = led.record("c1", 120000, None)
        self.assertEqual((e["basis"], e["charge_usd"]), ("MISSING_USAGE_UPPER_ESTIMATE", Decimal("0.868")))
        led.record("c2", 120000, {"input_tokens": 100000, "output_tokens": 3000})
        self.assertEqual(led.preflight(120000), (False, "BUDGET_THRESHOLD"))
        self.assertTrue(led.preflight(10000)[0])

    def test_usage_above_estimate_stops_and_invocations_are_capped(self):
        led = self.ledger(approved="100")
        e = led.record("c1", 1000, {"input_tokens": 50000, "output_tokens": 10})
        self.assertTrue(e["estimate_exceeded"])
        self.assertEqual(led.preflight(1000)[1].split(":")[0], "STOPPED")
        led = self.ledger(approved="100")
        for i in range(6):
            led.record(f"c{i}", 1000, {"input_tokens": 1000, "output_tokens": 10})
        self.assertEqual(led.preflight(1000), (False, "INVOCATION_LIMIT"))


# --- collection ----------------------------------------------------------------------------------------------

class FakeResponse(io.BytesIO):
    status = 200


class TestCollect(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.calls: list[str] = []

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_collect(self, behaviour, rules=None):
        def opener(req, timeout):
            self.calls.append(req.full_url)
            out = behaviour(req.full_url, len(self.calls))
            if isinstance(out, int):
                raise urllib.error.HTTPError(req.full_url, out, "x", {}, io.BytesIO(b""))
            return FakeResponse(out)
        t = [0.0]

        def clock():
            t[0] += 0.5
            return t[0]
        return collect.collect(rules or RULES, raw_dir=self.tmp, opener=opener, sleep=lambda s: None, clock=clock)

    def test_exactly_the_nine_listed_documents(self):
        m = self.run_collect(lambda url, n: b"<x/>")
        expected = [d["url"] for d in collect.planned(RULES)]
        self.assertEqual(self.calls, expected)
        self.assertEqual(len(expected), 9)
        self.assertTrue(all(u.startswith("https://www.sec.gov/Archives/edgar/data/") for u in expected))
        self.assertEqual(sum(d["index_bytes"] for d in collect.planned(RULES)), 13_858_710)
        self.assertEqual({d["status"] for d in m["documents"]}, {"COLLECTED"})
        self.assertEqual(m["usage"]["requests"], 9)

    def test_access_denied_stops_everything(self):
        m = self.run_collect(lambda url, n: 403 if n == 2 else b"<x/>")
        self.assertEqual(m["stop"]["reason"], "ACCESS_DENIED")
        self.assertEqual(len(self.calls), 2)
        self.assertEqual([d["status"] for d in m["documents"]][:3], ["COLLECTED", "STOPPED", "NOT_ATTEMPTED"])

    def test_missing_document_is_not_substituted(self):
        m = self.run_collect(lambda url, n: 404 if n == 1 else b"<x/>")
        self.assertEqual(m["documents"][0]["status"], "DOCUMENT_MISSING")
        self.assertEqual(len(self.calls), 9)
        self.assertEqual(self.calls, [d["url"] for d in collect.planned(RULES)])

    def test_retries_count_and_request_limit_stops(self):
        m = self.run_collect(lambda url, n: 503)
        self.assertEqual(len(self.calls), 12)
        self.assertEqual(m["stop"]["reason"], "BUDGET_STOP")
        self.assertEqual(m["documents"][0]["status"], "DOCUMENT_MISSING")
        self.assertEqual(len(m["documents"][0]["attempts"]), 3)

    def test_byte_and_time_limits_stop(self):
        r = copy.deepcopy(RULES)
        r["collection"]["max_bytes"] = 10
        m = self.run_collect(lambda url, n: b"x" * 11, rules=r)
        self.assertEqual((m["stop"]["reason"], m["documents"][0]["status"]), ("BUDGET_STOP", "STOPPED"))
        self.assertFalse(any(self.tmp.iterdir()))
        r = copy.deepcopy(RULES)
        r["collection"]["max_elapsed_seconds"] = 2
        self.calls.clear()
        m = self.run_collect(lambda url, n: b"<x/>", rules=r)
        self.assertEqual(m["stop"]["reason"], "BUDGET_STOP")

    def test_existing_targets_are_never_overwritten(self):
        (self.tmp / collect.planned(RULES)[0]["file"]).write_bytes(b"old")
        with self.assertRaises(SystemExit):
            self.run_collect(lambda url, n: b"<x/>")
        self.assertEqual(self.calls, [])


# --- frozen rules --------------------------------------------------------------------------------------------

class TestRules(unittest.TestCase):
    def test_element_list_is_stage1(self):
        self.assertEqual(RULES["stage1_element_list"], [e for es in study.ELEMENTS.values() for e in es])

    def test_schemas_match_sub_questions_and_structured_output_limits(self):
        for case, cfg in RULES["cases"].items():
            s = RULES["output_schemas"][case]
            ids = s["properties"]["answers"]["items"]["properties"]["sub_question_id"]["enum"]
            self.assertEqual(ids, [q["id"] for q in cfg["sub_questions"]])
            stack = [s]
            while stack:
                n = stack.pop()
                if n.get("type") == "object":
                    self.assertIs(n["additionalProperties"], False)
                    self.assertEqual(sorted(n["required"]), sorted(n["properties"]))
                    stack += n["properties"].values()
                if n.get("type") == "array":
                    stack.append(n["items"])
                self.assertFalse({"minItems", "maxItems", "minLength", "maxLength", "pattern", "minimum"} & set(n))

    def test_wmt2_distinguishes_absence_from_affirmative_statement(self):
        wmt2 = next(q for q in RULES["cases"]["WMT"]["sub_questions"] if q["id"] == "WMT-2")
        self.assertEqual(wmt2["permitted_answers"], ["AFFIRMATIVE_STATEMENT_FOUND", "NOT_FOUND_IN_PACKET", "UNRESOLVED"])

    def test_requests_carry_no_stage1_material_and_include_schema(self):
        for case in RULES["cases"]:
            for role in RULES["model"]["roles"]:
                req = packets.build_request(RULES, case, role, "PACKET")
                text = json.dumps(req)
                for banned in ("Stage 1", "review item", "split", "tagging error", "suitab"):
                    self.assertNotIn(banned.lower(), (req["system"] + req["messages"][0]["content"]).lower()
                                     .replace("not assess whether any value is suitable", ""))
                self.assertIn("json_schema", text)
                self.assertEqual(req["output_config"]["effort"], "high")


if __name__ == "__main__":
    unittest.main()
