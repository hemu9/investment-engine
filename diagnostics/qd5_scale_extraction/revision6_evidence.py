"""QD-5 scale-extraction RFC, Revision 6 evidence (PROPOSED -- UNAPPROVED). Standard library only.

1. Reproduces the deviations recorded by the RFC's §14 source review against the committed Revision 5 diagnostic
   (scale_check_r5.py, unchanged since ced47f4; its hash is checked first), and runs the same inputs on Revision 6.
2. Compares every Revision 5 synthetic case under Revision 6. Records are normalized for the SD-11 renames
   (displayed -> eligible text; NOT_DISPLAYED -> EXCLUDED_BY_MARKUP; VISIBILITY_UNDETERMINED ->
   ELIGIBILITY_UNDETERMINED; ...) so that substantive changes are listed separately from renames.
3. Compares every hash-verified local worked example, strict and under the unapproved A-SCRIPT assumption.
4. Surveys Revision 6's extraction layer on every Inline XBRL numeric fact of the three local filings: content
   structure, nested-fact checks, TR4 validity versus the proposed subset, and agreement with the SEC-generated
   instance. Agreement is consistency with one processor on observed forms, not conformance.

"Eligible" means source-text eligible under the extraction policy, never seen or displayed. No result here
satisfies IS-13Cd while the method's rules are unapproved, and no eligible real P-1 candidate has been tested.
Run from the repository root:  python3 -I diagnostics/qd5_scale_extraction/revision6_evidence.py
"""
import hashlib
import json
import os
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from decimal import Decimal

HERE = "diagnostics/qd5_scale_extraction"
R5_SHA256 = "e22fd7f0b11cfaa3bd3ef0ad271b081537801daa05eb9e89004c8c5c8ad32ebc"   # scale_check_r5.py at ced47f4
got = hashlib.sha256(open(os.path.join(HERE, "scale_check_r5.py"), "rb").read()).hexdigest()
assert got == R5_SHA256, f"Revision 5 diagnostic changed: {got}"
sys.path.insert(0, HERE)
import scale_check_r5 as r5       # noqa: E402
import scale_check_r6 as r6       # noqa: E402

XH_DECL = "xmlns='http://www.w3.org/1999/xhtml' "


def to_xhtml(html):
    """A Revision 5 fixture with the XHTML default namespace Revision 6 requires for HTML structure."""
    return html if XH_DECL in html else html.replace("<html ", "<html " + XH_DECL, 1)


def outcome(mod, html, cand, **kw):
    try:
        r = mod.evaluate_candidate(mod.parse(html), cand, **kw)
        return r["result"], r
    except Exception as e:
        return f"raises {type(e).__name__}", None


def part1():
    print("Part 1. The deviations recorded in §14 (Appendix C): Revision 5 (pinned) against Revision 6")
    names = ("S43 ", "S43c", "S43e", "S44 ", "S44c", "S44e", "S44i", "S45 ", "S45b", "S46 ", "S46b", "S46c", "S46d",
             "S46e", "S46f", "S47 ")
    for name, html, c6, kw, expected in r6.S:
        if not name.startswith(names) or kw.get("lexical_policy"):
            continue
        c5 = dict(c6)
        a, _ = outcome(r5, html, c5, **kw)
        b, rb = outcome(r6, html, c6, **kw)
        why = [x for o in (rb or {}).get("occurrences", []) for x in o.get("reasons", [])] or (rb or {}).get("reasons", [])
        print(f"  {name[:86]:86s}\n      R5 {a:13s} R6 {b:9s} {why[:1]}")


RENAMES = {"NOT_DISPLAYED": "EXCLUDED_BY_MARKUP", "VISIBILITY_UNDETERMINED": "ELIGIBILITY_UNDETERMINED",
           "HIDDEN": "EXCLUDED", "FACT_HIDDEN": "FACT_EXCLUDED", "SCALE_MALFORMED": "SCALE_INVALID",
           "EXCLUDED_HIDDEN": "EXCLUDED_BY_MARKUP", "NUMERAL_FRAGMENT_HIDDEN": "NUMERAL_FRAGMENT_EXCLUDED"}


def norm_status(x):
    return RENAMES.get(x, x)


def view(r):
    """Result plus each occurrence's (id, zone, status, declared), after renames."""
    return (r["result"], tuple((o["id"], norm_status(o.get("zone")), norm_status(o.get("status")), o.get("declared"))
                               for o in r["occurrences"]))


def part2():
    print("\nPart 2. Every Revision 5 synthetic case under Revision 6 (fixtures given the XHTML default namespace)")
    res = sub = ren = 0
    for name, html, c, kw, expected in r5.S:
        a = r5.evaluate_candidate(r5.parse(html), c, **kw)
        b = r6.evaluate_candidate(r6.parse(to_xhtml(html)), c, **kw)
        if a["result"] != b["result"]:
            res += 1
            print(f"  RESULT  {name}: {a['result']} -> {b['result']}  {b['reasons'][:2]}")
        elif view(a) != view(b):
            sub += 1
            print(f"  RECORD  {name}: {view(a)[1]}\n          -> {view(b)[1]}  {b['reasons'][:1]}")
        else:
            ren += 1
    print(f"  {len(r5.S)} Revision 5 cases: {res} result changes; {sub} other substantive record changes; "
          f"{ren} unchanged apart from the SD-11 renames and reason wording")


def part3():
    print("\nPart 3. Hash-verified local worked examples (not P-1 candidates): Revision 5 against Revision 6")
    docs = json.load(open(r5.STAGE2))["documents"]
    s2 = {d["file"]: d["sha256"] for d in docs}
    m2 = {d["file"]: d for d in docs}
    s1 = {os.path.basename(d["raw_path"]).split("_", 1)[1]: (d["raw_path"], d["sha256"])
          for d in json.load(open(r5.STAGE1)) if d.get("raw_path")}
    parsed, n, ch, out = {}, 0, 0, {}
    for case, ihtml, ikey, concept, fid, why in r5.WORKED:
        ip = f"data/q2_share_count_study/stage2_raw/{ihtml}"
        xp, xs = s1.get(ikey, (None, None))
        if not (r5.verified(ip, s2.get(ihtml, ""))[0] and xp and r5.verified(xp, xs)[0]):
            print(f"  {case} {fid}: LIMITATION, local evidence unavailable or unverified; not compared")
            continue
        if ihtml not in parsed:
            raw = open(ip, "rb").read()
            parsed[ihtml] = (r5.parse(raw.decode("utf-8")), r6.parse(raw))
            out[case] = (ip, xp)
        ra, rb = parsed[ihtml]
        src, _ = r6.delivery_script_evidence(ip, m2[ihtml])
        settings = [("strict", frozenset())] + ([("A-SCRIPT assumption", frozenset({src}))] if src else [])
        c5, c6 = r5.instance_fact(xp, concept, fid), r6.instance_fact(xp, concept, fid)
        label = f"{case} {concept.split(':')[1]} {fid}"
        for setting, ds in settings:
            if c5["dimensional"]:
                fa = next(x for x in r5.walk(ra) if r5.is_el(x, r5.IX, "nonFraction") and x.attrs.get("id") == fid)
                fb = next(x for x in r6.walk(rb) if r6.is_el(x, r6.IX, "nonFraction") and x.attrs.get("id") == fid)
                a = norm_status(r5.evaluate_occurrence(ra, fa, delivery_scripts=ds)["status"])
                b = r6.evaluate_occurrence(rb, fb, delivery_scripts=ds)["status"]
                n += 1
                ch += a != b
                print(f"  {label} (occurrence only) [{setting}]: {a} -> {b}{'  CHANGED' if a != b else ''}")
                continue
            for pol in ("P0", "P1"):
                a = r5.evaluate_candidate(ra, c5, policy=pol, delivery_scripts=ds)
                b = r6.evaluate_candidate(rb, c6, policy=pol, delivery_scripts=ds)
                n += 1
                diff = view(a) != view(b)
                ch += diff
                print(f"  {label} [{setting}] {pol}: {a['result']} -> {b['result']}{'  CHANGED' if diff else ''}")
    print(f"  {n} comparisons; {ch} with a change in result or occurrence status (after renames)")
    return parsed, out


def part4(parsed, out):
    print("\nPart 4. Revision 6 extraction layer on every Inline XBRL numeric fact of the local filings (real markup)")
    for case, (ip, xp) in sorted(out.items()):
        root = parsed[os.path.basename(ip)][1]
        inst = {}
        for el in ET.parse(xp).getroot().iter():
            if el.get("id") and el.get("contextRef") is not None and el.text and el.text.strip():
                inst[el.get("id")] = el.text.strip()
        facts = [x for x in r6.walk(root) if r6.is_el(x, r6.IX, "nonFraction")]
        for policy in ("R3_SUBSET", "TR4_FULL"):
            tally, agree = Counter(), Counter()
            for f in facts:
                v, err = r6.transformed_value(f, policy)
                kind = "supported" if err is None else err.split(" ")[0]
                tally[kind] += 1
                if err is None:
                    if f.attrs.get("id") in inst:
                        agree["equal" if Decimal(inst[f.attrs["id"]]) == v else "DIFFERENT"] += 1
                    else:
                        agree["not in instance"] += 1
            print(f"  {case} [{policy}] {len(facts)} facts: {dict(sorted(tally.items()))}")
            print(f"      supported facts against the SEC-generated instance: {dict(sorted(agree.items()))}")
        sub = sorted({r6.norm(r6.text(f)) for f in facts
                      if (r6.transformed_value(f, "R3_SUBSET")[1] or "").startswith("OUTSIDE_SUPPORTED_SUBSET")
                      and r6.transformed_value(f, "TR4_FULL")[1] is None})
        print(f"      TR4-valid forms refused only by the proposed subset: {len(sub)} {sub[:6]}")
    print("  Agreement shows consistency with one unidentified processor on observed forms; it is not conformance.")


if __name__ == "__main__":
    part1()
    part2()
    parsed, out = part3()
    part4(parsed, out)
    print("\nNo eligible real P-1 candidate exists in the local evidence; none has been tested. No result satisfies IS-13Cd.")
