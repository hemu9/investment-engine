"""QD-5 scale-extraction RFC, Revision 5 evidence (PROPOSED -- UNAPPROVED). Standard library only.

1. Reproduces the precedence bypass the owner reported against the committed Revision 4 diagnostic
   (scale_check_r4.py, unchanged since 2bc4daa; its hash is checked first), with its reversed-order, visible and
   known-hidden controls, under P0 and P1, on Revision 4 and Revision 5.
2. Compares every Revision 4 synthetic case under Revision 5.
3. Compares every hash-verified local worked example, Revision 4 against Revision 5, under the strict default
   and under the unapproved assumption A-SCRIPT where its size precondition is met. A met precondition is
   consistent with delivery insertion; it does not establish insertion or that the remaining bytes equal the
   filed document (R5-2).

Synthetic results show only that each sketch does what its text says. Part 3 uses real local markup, but no fact
is a P-1 candidate. No eligible real candidate has been tested.
Run from the repository root:  python3 -I diagnostics/qd5_scale_extraction/revision5_evidence.py
"""
import hashlib
import json
import os
import sys

HERE = "diagnostics/qd5_scale_extraction"
R4_SHA256 = "58e00cb3203f1412d0e73aa27166cb446e34cec5bf7ac7191d8cb58cd11454be"   # scale_check_r4.py at 2bc4daa
got = hashlib.sha256(open(os.path.join(HERE, "scale_check_r4.py"), "rb").read()).hexdigest()
assert got == R4_SHA256, f"Revision 4 diagnostic changed: {got}"
sys.path.insert(0, HERE)
import scale_check_r4 as r4       # noqa: E402
import scale_check_r5 as r5       # noqa: E402


def occ_view(o):
    return (o["id"], o.get("zone"), o.get("status"), o.get("declared"), tuple(o.get("reasons", [])),
            tuple(o.get("declarations", [])), o.get("scale_attr"), o.get("decimals"), o.get("displayed"))


def cand_view(r):
    return (r["result"], tuple(r["reasons"]), tuple(r.get("notes", [])),
            tuple(occ_view(o) for o in r["occurrences"]))


def part1():
    print("Part 1. Visibility before precedence: Revision 4 (pinned) against Revision 5")
    new = [c for c in r5.S if c[0].startswith(("S41", "S42"))]
    for name, html, c, kw, expected in new:
        a = r4.evaluate_candidate(r4.parse(html), c, **kw)["result"]
        b = r5.evaluate_candidate(r5.parse(html), c, **kw)
        pol = kw.get("policy", "P0")
        print(f"  {name:82s} {pol}  R4 {a:9s} R5 {b['result']:9s} {[o['status'] for o in b['occurrences']]}")


def part2():
    print("\nPart 2. Every Revision 4 synthetic case under Revision 5")
    changed = res = 0
    for name, html, c, kw, expected in r4.S:
        a = r4.evaluate_candidate(r4.parse(html), c, **kw)
        b = r5.evaluate_candidate(r5.parse(html), c, **kw)
        if cand_view(a) == cand_view(b):
            continue
        changed += 1
        res += a["result"] != b["result"]
        print(f"  {name}: {a['result']} -> {b['result']}")
        for oa, ob in zip(a["occurrences"], b["occurrences"]):
            if occ_view(oa) != occ_view(ob):
                print(f"      occurrence {oa['id']}: {occ_view(oa)}\n        ->   {occ_view(ob)}")
    print(f"  {len(r4.S)} Revision 4 cases compared; {res} result changes; {changed} with any change in result or record")


def part3():
    print("\nPart 3. Hash-verified local worked examples (not P-1 candidates): Revision 4 against Revision 5")
    docs = json.load(open(r4.STAGE2))["documents"]
    s2 = {d["file"]: d["sha256"] for d in docs}
    m2 = {d["file"]: d for d in docs}
    s1 = {os.path.basename(d["raw_path"]).split("_", 1)[1]: (d["raw_path"], d["sha256"])
          for d in json.load(open(r4.STAGE1)) if d.get("raw_path")}
    parsed, n, ch = {}, 0, 0
    for case, ihtml, ikey, concept, fid, why in r4.WORKED:
        ip = f"data/q2_share_count_study/stage2_raw/{ihtml}"
        xp, xs = s1.get(ikey, (None, None))
        if not (r4.verified(ip, s2.get(ihtml, ""))[0] and xp and r4.verified(xp, xs)[0]):
            print(f"  {case} {fid}: LIMITATION, local evidence unavailable or unverified; not compared")
            continue
        if ihtml not in parsed:
            html = open(ip, encoding="utf-8").read()
            parsed[ihtml] = (r4.parse(html), r5.parse(html))
        ra, rb = parsed[ihtml]
        src, expl = r5.delivery_script_evidence(ip, m2[ihtml])
        settings = [("strict", frozenset())] + ([("A-SCRIPT assumption", frozenset({src}))] if src else [])
        c4, c5 = r4.instance_fact(xp, concept, fid), r5.instance_fact(xp, concept, fid)
        name = f"{case} {concept.split(':')[1]} {fid}"
        for label, ds in settings:
            if c4["dimensional"]:
                fa = next(x for x in r4.walk(ra) if r4.is_el(x, r4.IX, "nonFraction") and x.attrs.get("id") == fid)
                fb = next(x for x in r5.walk(rb) if r5.is_el(x, r5.IX, "nonFraction") and x.attrs.get("id") == fid)
                a = r4.evaluate_occurrence(ra, fa, delivery_scripts=ds)["status"]
                b = r5.evaluate_occurrence(rb, fb, delivery_scripts=ds)["status"]
                n += 1
                ch += a != b
                print(f"  {name} (occurrence only) [{label}]: {a} -> {b}{'  CHANGED' if a != b else ''}")
                continue
            for pol in ("P0", "P1"):
                a = r4.evaluate_candidate(ra, c4, policy=pol, delivery_scripts=ds)
                b = r5.evaluate_candidate(rb, c5, policy=pol, delivery_scripts=ds)
                n += 1
                diff = cand_view(a) != cand_view(b)
                ch += diff
                print(f"  {name} [{label}] {pol}: {a['result']} -> {b['result']}{'  CHANGED' if diff else ''}")
    print(f"  {n} comparisons; {ch} with any change in result or record")
    print("  A-SCRIPT is an unapproved modelling assumption. Its size precondition is consistent with delivery insertion;"
          "\n  it does not establish insertion, origin, harmlessness, historical availability, or that the remaining"
          "\n  bytes equal the filed document. Under it, the artifact analyzed is the collected document as hashed.")


if __name__ == "__main__":
    part1()
    part2()
    part3()
    print("\nNo eligible real P-1 candidate exists in the local evidence; none has been tested.")
