"""QD-5 scale-extraction RFC, Revision 7 evidence (PROPOSED -- UNAPPROVED). Standard library only.

1. Reproduces the two issues the owner reported against the committed Revision 6 diagnostic (scale_check_r6.py,
   unchanged since 5cd06bc; its hash is checked first): duplicate context and unit identifiers decided by document
   order, and the alternative lexical option refusing an omitted integer part. The same inputs run on Revision 7.
2. Compares every Revision 6 synthetic case under Revision 7 (Revision 6's "TR4_FULL" is accepted as an alias).
3. Compares every hash-verified local worked example, strict and under the unapproved A-SCRIPT assumption.
4. Counts duplicate context and unit identifiers in the three local filings, and reruns the extraction survey.

"Eligible" means source-text eligible, never seen or displayed. No result satisfies IS-13Cd while the method's
rules are unapproved, and no eligible real P-1 candidate has been tested.
Run from the repository root:  python3 -I diagnostics/qd5_scale_extraction/revision7_evidence.py
"""
import hashlib
import json
import os
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from decimal import Decimal

HERE = "diagnostics/qd5_scale_extraction"
R6_SHA256 = "7feb9933837d4f02746a85b05c4d2e829b65d35d2b0aa435d138705dd3c0d631"   # scale_check_r6.py at 5cd06bc
got = hashlib.sha256(open(os.path.join(HERE, "scale_check_r6.py"), "rb").read()).hexdigest()
assert got == R6_SHA256, f"Revision 6 diagnostic changed: {got}"
sys.path.insert(0, HERE)
import scale_check_r6 as r6       # noqa: E402
import scale_check_r7 as r7       # noqa: E402


def result(mod, html, cand, **kw):
    r = mod.evaluate_candidate(mod.parse(html), cand, **kw)
    why = [x for x in r["reasons"]] + [x for o in r["occurrences"] for x in o.get("reasons", [])]
    return r["result"], why[:1]


def part1():
    print("Part 1. The reported issues: Revision 6 (pinned) against Revision 7")
    for name, html, c, kw, _ in r7.S:
        if not name.startswith(("S48", "S49")):
            continue
        kw6 = {"lexical_policy": "TR4_FULL"} if kw.get("lexical_policy") else {}     # Revision 6's name
        a, _ = result(r6, html, c, **kw6)
        b, why = result(r7, html, c, **kw)
        print(f"  {name[:84]:84s}\n      R6 {a:12s} R7 {b:12s} {why}")


def view(r):
    return (r["result"], tuple((o["id"], o.get("zone"), o.get("status"), o.get("declared"),
                                tuple(o.get("reasons", []))) for o in r["occurrences"]), tuple(r["reasons"]))


def part2():
    print("\nPart 2. Every Revision 6 synthetic case under Revision 7")
    res = rec = 0
    for name, html, c, kw, _ in r6.S:
        a = r6.evaluate_candidate(r6.parse(html), c, **kw)
        b = r7.evaluate_candidate(r7.parse(html), c, **kw)
        if a["result"] != b["result"]:
            res += 1
            print(f"  RESULT  {name}: {a['result']} -> {b['result']}  {b['reasons'][:2]}")
        elif view(a) != view(b):
            rec += 1
            print(f"  RECORD  {name}: {view(a)}\n          -> {view(b)}")
    print(f"  {len(r6.S)} Revision 6 cases: {res} result changes; {rec} record changes")


def part3():
    print("\nPart 3. Hash-verified local worked examples (not P-1 candidates): Revision 6 against Revision 7")
    docs = json.load(open(r6.STAGE2))["documents"]
    s2 = {d["file"]: d["sha256"] for d in docs}
    m2 = {d["file"]: d for d in docs}
    s1 = {os.path.basename(d["raw_path"]).split("_", 1)[1]: (d["raw_path"], d["sha256"])
          for d in json.load(open(r6.STAGE1)) if d.get("raw_path")}
    parsed, paths, n, ch = {}, {}, 0, 0
    for case, ihtml, ikey, concept, fid, why in r6.WORKED:
        ip = f"data/q2_share_count_study/stage2_raw/{ihtml}"
        xp, xs = s1.get(ikey, (None, None))
        if not (r6.verified(ip, s2.get(ihtml, ""))[0] and xp and r6.verified(xp, xs)[0]):
            print(f"  {case} {fid}: LIMITATION, local evidence unavailable or unverified; not compared")
            continue
        if ihtml not in parsed:
            raw = open(ip, "rb").read()
            parsed[ihtml] = (r6.parse(raw), r7.parse(raw))
            paths[case] = (ip, xp, ihtml)
        ra, rb = parsed[ihtml]
        src, _ = r7.delivery_script_evidence(ip, m2[ihtml])
        settings = [("strict", frozenset())] + ([("A-SCRIPT assumption", frozenset({src}))] if src else [])
        c6, c7 = r6.instance_fact(xp, concept, fid), r7.instance_fact(xp, concept, fid)
        label = f"{case} {concept.split(':')[1]} {fid}"
        for setting, ds in settings:
            if c6["dimensional"]:
                fa = next(x for x in r6.walk(ra) if r6.is_el(x, r6.IX, "nonFraction") and x.attrs.get("id") == fid)
                fb = next(x for x in r7.walk(rb) if r7.is_el(x, r7.IX, "nonFraction") and x.attrs.get("id") == fid)
                a = r6.evaluate_occurrence(ra, fa, delivery_scripts=ds)["status"]
                b = r7.evaluate_occurrence(rb, fb, delivery_scripts=ds)["status"]
                n += 1
                ch += a != b
                print(f"  {label} (occurrence only) [{setting}]: {a} -> {b}{'  CHANGED' if a != b else ''}")
                continue
            for pol in ("P0", "P1"):
                a = r6.evaluate_candidate(ra, c6, policy=pol, delivery_scripts=ds)
                b = r7.evaluate_candidate(rb, c7, policy=pol, delivery_scripts=ds)
                n += 1
                diff = view(a) != view(b)
                ch += diff
                print(f"  {label} [{setting}] {pol}: {a['result']} -> {b['result']}{'  CHANGED' if diff else ''}")
    print(f"  {n} comparisons; {ch} with any change in result or record")
    return parsed, paths


def part4(parsed, paths):
    print("\nPart 4. Local filings: duplicate identifiers, and the extraction layer under each policy (real markup)")
    for case, (ip, xp, ihtml) in sorted(paths.items()):
        ctx, units = r7.header(parsed[ihtml][1])
        dc = {k: len(v) for k, v in ctx.items() if len(v) > 1}
        du = {k: len(v) for k, v in units.items() if len(v) > 1}
        print(f"  {case}: {len(ctx)} context ids, duplicated {dc or 'none'}; {len(units)} unit ids, duplicated {du or 'none'}")
        inst = {}
        for el in ET.parse(xp).getroot().iter():
            if el.get("id") and el.get("contextRef") is not None and el.text and el.text.strip():
                inst[el.get("id")] = el.text.strip()
        facts = [x for x in r7.walk(parsed[ihtml][1]) if r7.is_el(x, r7.IX, "nonFraction")]
        for policy in ("R3_SUBSET", ("TR4_NUM_DOT_DECIMAL", "XS_INTEGER")):
            tally, agree = Counter(), Counter()
            for f in facts:
                v, err = r7.transformed_value(f, policy)
                tally["supported" if err is None else err.split(" ")[0]] += 1
                if err is None:
                    agree["equal" if f.attrs.get("id") in inst and Decimal(inst[f.attrs["id"]]) == v
                          else ("not in instance" if f.attrs.get("id") not in inst else "DIFFERENT")] += 1
            facts6 = [x for x in r6.walk(parsed[ihtml][0]) if r6.is_el(x, r6.IX, "nonFraction")]   # Revision 6's own tree
            r6_tally = Counter("supported" if r6.transformed_value(f, "TR4_FULL" if isinstance(policy, tuple) else policy)[1]
                               is None else "other" for f in facts6)
            print(f"      [{policy if isinstance(policy, str) else '+'.join(policy)}] {dict(sorted(tally.items()))}; "
                  f"against the instance {dict(sorted(agree.items()))}; Revision 6 supported {r6_tally['supported']}")
    print("  Agreement is consistency with one unidentified processor on observed forms, not conformance.")


if __name__ == "__main__":
    part1()
    part2()
    parsed, paths = part3()
    part4(parsed, paths)
    print("\nNo eligible real P-1 candidate exists in the local evidence; none has been tested. No result satisfies IS-13Cd.")
