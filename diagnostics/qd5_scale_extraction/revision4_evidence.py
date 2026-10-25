"""QD-5 scale-extraction RFC, Revision 4 evidence (PROPOSED -- UNAPPROVED). Standard library only.

1. Reproduces the four presentation-visibility cases the owner reported against the committed Revision 3
   diagnostic (scale_check_r3.py, unchanged since 4efb37d; its hash is checked first), and runs them on Revision 4.
2. Compares every Revision 3 synthetic case under Revision 4 and lists each changed result or record.
3. Compares every hash-verified local worked example: Revision 3 against Revision 4 under the strict default, and
   against Revision 4 under the unapproved option A-SCRIPT where its byte evidence holds.

Synthetic results show only that each sketch does what its text says. Part 3 uses real local markup, but no fact
is a P-1 candidate. No eligible real candidate has been tested.
Run from the repository root:  python3 -I diagnostics/qd5_scale_extraction/revision4_evidence.py
"""
import hashlib
import json
import os
import sys

HERE = "diagnostics/qd5_scale_extraction"
R3_SHA256 = "0913304be02ea28dc7c036d28c3eac04a53a552e2c477a08e992149323c7d177"   # scale_check_r3.py at 4efb37d
got = hashlib.sha256(open(os.path.join(HERE, "scale_check_r3.py"), "rb").read()).hexdigest()
assert got == R3_SHA256, f"Revision 3 diagnostic changed: {got}"
sys.path.insert(0, HERE)
import scale_check_r3 as r3       # noqa: E402
import scale_check_r4 as r4       # noqa: E402


def outcome(mod, html, cand, **kw):
    try:
        r = mod.evaluate_candidate(mod.parse(html), cand, **kw)
        return r["result"], [(o["id"], o["status"], tuple(o.get("reasons", []))) for o in r["occurrences"]]
    except Exception as e:
        return f"raises {type(e).__name__}", []


def cases(mod):
    F, D = mod.fact, mod.doc
    return [
        ("V1 heading cell 'In millions' with display:none",
         D("<table><tr><td style='display:none'>In millions</td><td>2025</td></tr><tr><td>Shares</td><td>"
           + F("100", 6) + "</td></tr></table>")),
        ("V2 the same heading in a hidden caption",
         D("<div style='display:none'>(In millions)</div><table><tr><td></td><td>2025</td></tr><tr><td>Shares</td>"
           "<td>" + F("100", 6) + "</td></tr></table>")),
        ("V3 numeral 1<span style='display:none'>00</span>", D(mod.table("In millions",
                                                                         F("1<span style='display:none'>00</span>", 6)))),
        ("V4 stylesheet '#f1{display:none}', no class", D("<style>#f1{display:none}</style>"
                                                         + mod.table("In millions", F("100", 6)))),
    ]


def part1():
    print("Part 1. The reported cases: Revision 3 (pinned) against Revision 4")
    for (name, h3), (_, h4) in zip(cases(r3), cases(r4)):
        a, _ = outcome(r3, h3, r3.cand("100000000"))
        b, occ = outcome(r4, h4, r4.cand("100000000"))
        print(f"  {name:52s} R3 {a:10s} R4 {b:10s} {occ}")


def occ_view(o):
    return (o["id"], o.get("zone"), o.get("status"), o.get("declared"), tuple(o.get("reasons", [])),
            tuple(o.get("declarations", [])), o.get("scale_attr"), o.get("decimals"), o.get("displayed"))


def cand_view(r):
    return (r["result"], tuple(r["reasons"]), tuple(r.get("notes", [])),
            tuple(occ_view(o) for o in r["occurrences"]))


def report(a, b):
    for k, x, y in (("reasons", a["reasons"], b["reasons"]), ("notes", a.get("notes", []), b.get("notes", []))):
        if x != y:
            print(f"      {k}: {x}\n        ->   {y}")
    for oa, ob in zip(a["occurrences"], b["occurrences"]):
        if occ_view(oa) != occ_view(ob):
            print(f"      occurrence {oa['id']}: {occ_view(oa)}\n        ->   {occ_view(ob)}")


def part2():
    print("\nPart 2. Every Revision 3 synthetic case under Revision 4")
    changed = res = 0
    for name, html, c, kw, expected in r3.S:
        a = r3.evaluate_candidate(r3.parse(html), c, **kw)
        b = r4.evaluate_candidate(r4.parse(html), c, **kw)
        if cand_view(a) == cand_view(b):
            continue
        changed += 1
        res += a["result"] != b["result"]
        print(f"  {name}: {a['result']} -> {b['result']} "
              f"({'RESULT CHANGED' if a['result'] != b['result'] else 'result unchanged'})")
        report(a, b)
    print(f"  {len(r3.S)} Revision 3 cases compared; {res} result changes; {changed} with any change in result or record")


def part3():
    print("\nPart 3. Hash-verified local worked examples (not P-1 candidates): Revision 3 against Revision 4")
    docs = json.load(open(r3.STAGE2))["documents"]
    s2 = {d["file"]: d["sha256"] for d in docs}
    m2 = {d["file"]: d for d in docs}
    s1 = {os.path.basename(d["raw_path"]).split("_", 1)[1]: (d["raw_path"], d["sha256"])
          for d in json.load(open(r3.STAGE1)) if d.get("raw_path")}
    parsed = {}
    counts = {"strict": [0, 0], "A-SCRIPT": [0, 0]}
    for case, ihtml, ikey, concept, fid, why in r3.WORKED:
        ip = f"data/q2_share_count_study/stage2_raw/{ihtml}"
        xp, xs = s1.get(ikey, (None, None))
        if not (r3.verified(ip, s2.get(ihtml, ""))[0] and xp and r3.verified(xp, xs)[0]):
            print(f"  {case} {fid}: LIMITATION, local evidence unavailable or unverified; not compared")
            continue
        if ihtml not in parsed:
            html = open(ip, encoding="utf-8").read()
            parsed[ihtml] = (r3.parse(html), r4.parse(html))
        ra, rb = parsed[ihtml]
        src, expl = r4.delivery_script_evidence(ip, m2[ihtml])
        settings = [("strict", frozenset())] + ([("A-SCRIPT", frozenset({src}))] if src else [])
        c3, c4 = r3.instance_fact(xp, concept, fid), r4.instance_fact(xp, concept, fid)
        name = f"{case} {concept.split(':')[1]} {fid}"
        if c3["dimensional"]:
            fa = next(n for n in r3.walk(ra) if r3.is_el(n, r3.IX, "nonFraction") and n.attrs.get("id") == fid)
            fb = next(n for n in r4.walk(rb) if r4.is_el(n, r4.IX, "nonFraction") and n.attrs.get("id") == fid)
            va = r3.evaluate_occurrence(ra, fa)
            for label, ds in settings:
                vb = r4.evaluate_occurrence(rb, fb, delivery_scripts=ds)
                same_status = va["status"] == vb["status"]
                counts[label][0] += 1
                counts[label][1] += not same_status
                print(f"  {name} (occurrence only) [{label}]: {va['status']} -> {vb['status']}"
                      f"{'' if same_status else '  STATUS CHANGED'} {vb.get('reasons', [])}")
            continue
        for label, ds in settings:
            for pol in ("P0", "P1"):
                a = r3.evaluate_candidate(ra, c3, policy=pol)
                b = r4.evaluate_candidate(rb, c4, policy=pol, delivery_scripts=ds)
                counts[label][0] += 1
                counts[label][1] += a["result"] != b["result"]
                rec_same = [occ_view(o)[:8] for o in a["occurrences"]] == [occ_view(o)[:8] for o in b["occurrences"]]
                print(f"  {name} [{label}] {pol}: {a['result']} -> {b['result']}"
                      f"{'  RESULT CHANGED' if a['result'] != b['result'] else ''}"
                      f"{'' if rec_same else '  (records differ)'}")
    for label, (n, ch) in counts.items():
        print(f"  {label}: {n} comparisons, {ch} result or status changes")
    print("  A-SCRIPT is an unapproved option; its byte evidence shows a delivery-added script, not how any page renders.")


if __name__ == "__main__":
    part1()
    part2()
    part3()
    print("\nNo eligible real P-1 candidate exists in the local evidence; none has been tested.")
