"""QD-5 scale-extraction RFC, Revision 2 evidence (PROPOSED -- UNAPPROVED). Standard library only.

1. Reproduces the four gaps the owner reported against the pinned Revision 1 diagnostic (scale_check.py,
   unchanged since 57d44be; its hash is checked first), and runs the same inputs on Revision 2.
2. Compares every Revision 1 synthetic case, and every hash-verified local worked example, between
   Revision 1 and Revision 2, and lists each changed outcome or record.

Synthetic results show only that each sketch does what its text says. The worked examples are rule
outputs on markup for facts that are not P-1 candidates. No eligible real candidate has been tested.
Run from the repository root:  python3 -I diagnostics/qd5_scale_extraction/revision2_evidence.py
"""
import hashlib
import os
import sys
from decimal import localcontext

HERE = "diagnostics/qd5_scale_extraction"
R1_SHA256 = "8106d81b8ecf08ff955e3a09a17540d693c13bff6829af01b16704f10e25aad2"   # scale_check.py at 57d44be
got = hashlib.sha256(open(os.path.join(HERE, "scale_check.py"), "rb").read()).hexdigest()
assert got == R1_SHA256, f"Revision 1 diagnostic changed: {got}"
sys.path.insert(0, HERE)
import scale_check as r1          # noqa: E402
import scale_check_r2 as r2       # noqa: E402


def outcome(mod, html, cand, **kw):
    try:
        return mod.evaluate_candidate(mod.parse(html), cand, **kw)["result"]
    except Exception as e:          # Revision 1 can raise; the exception type is the reproduced result.
        return f"raises {type(e).__name__}"   # (the message is not recorded: for G4b it depends on set order)


BIG = "12345678901234567890123456789"
NODEC = ("<ix:nonFraction name='us-gaap:CommonStockSharesOutstanding' contextRef='cE' unitRef='shares' scale='6'"
         " format='ixt:num-dot-decimal' id='f2'>100</ix:nonFraction>")
GAPS = [
    ("G1a 29-digit coefficient, scale 6, exact candidate",
     r1.doc(r1.table("(In millions)", r1.fact(BIG, 6, fmt=None))), BIG + "000000"),
    ("G1b the same, unequal candidate 12345678901234567890123456790000000",
     r1.doc(r1.table("(In millions)", r1.fact(BIG, 6, fmt=None))), "12345678901234567890123456790000000"),
    ("G2a 'dollars in millions except shares in thousands and shares in millions'",
     r1.doc(r1.table("(Dollars in millions except shares in thousands and shares in millions)", r1.fact("100", 6))),
     "100000000"),
    ("G2b the assignments reversed",
     r1.doc(r1.table("(Dollars in millions except shares in millions and shares in thousands)", r1.fact("100", 6))),
     "100000000"),
    ("G3 prose 'Shares outstanding (in millions): 100 shares', scale 0",
     r1.doc("<p>Shares outstanding (in millions): " + r1.fact("100", 0) + " shares</p>"), "100"),
    ("G4a scale='bad'", r1.doc(r1.table("(In millions)", r1.fact("100", "bad"))), "100000000"),
    ("G4b equal occurrences, decimals INF and absent",
     r1.doc(r1.table("(In millions)", r1.fact("100", 6, dec="INF")) + r1.table("(In millions)", NODEC)), "100000000"),
]


def part1():
    print("Part 1. The four reported gaps: Revision 1 (pinned) against Revision 2")
    for name, html, value in GAPS:
        for prec in ((28, 50) if name.startswith("G1") else (28,)):
            with localcontext() as c:
                c.prec = prec
                a = outcome(r1, html, r1.cand(value))
                b = outcome(r2, html, r2.cand(value))
            print(f"  {name:76s} prec {prec:3d}  R1 {a:40s}  R2 {b}")


def occ_view(o):
    return (o["id"], o.get("zone"), o.get("status"), o.get("declared"), tuple(o.get("reasons", [])),
            tuple(o.get("declarations", [])), o.get("scale_attr"), o.get("decimals"))


def cand_view(r):
    return (r["result"], tuple(r["reasons"]), tuple(r.get("notes", [])),
            tuple(occ_view(o) for o in r["occurrences"]))


def part2():
    print("\nPart 2. Every Revision 1 synthetic case, Revision 1 against Revision 2")
    changed = 0
    for name, html, cand, kw, expected in r1.S:
        a = r1.evaluate_candidate(r1.parse(html), cand, **kw)
        b = r2.evaluate_candidate(r2.parse(html), cand, **kw)
        if cand_view(a) == cand_view(b):
            continue
        changed += 1
        same = "result unchanged" if a["result"] == b["result"] else "RESULT CHANGED"
        print(f"  {name}: {a['result']} -> {b['result']} ({same})")
        for k, x, y in (("reasons", a["reasons"], b["reasons"]), ("notes", a.get("notes", []), b.get("notes", []))):
            if x != y:
                print(f"      {k}: {x}\n        ->   {y}")
        for oa, ob in zip(a["occurrences"], b["occurrences"]):
            if occ_view(oa) != occ_view(ob):
                print(f"      occurrence {oa['id']}: {occ_view(oa)}\n        ->   {occ_view(ob)}")
    print(f"  {len(r1.S)} Revision 1 cases compared; {changed} with any change in result or record")


def part3():
    print("\nPart 3. Hash-verified local worked examples, Revision 1 against Revision 2 (not P-1 candidates)")
    import json
    s2 = {d["file"]: d["sha256"] for d in json.load(open(r1.STAGE2))["documents"]}
    s1 = {os.path.basename(d["raw_path"]).split("_", 1)[1]: (d["raw_path"], d["sha256"])
          for d in json.load(open(r1.STAGE1)) if d.get("raw_path")}
    changed = 0
    for case, ihtml, ikey, concept, fid, why in r1.WORKED:
        ip = f"data/q2_share_count_study/stage2_raw/{ihtml}"
        xp, xs = s1.get(ikey, (None, None))
        oki, _ = r1.verified(ip, s2.get(ihtml, ""))
        okx, _ = r1.verified(xp, xs) if xp else (False, None)
        if not (oki and okx):
            print(f"  {case} {fid}: LIMITATION, local evidence unavailable or unverified; not compared")
            continue
        html = open(ip, encoding="utf-8").read()
        ra, rb = r1.parse(html), r2.parse(html)
        c = r1.instance_fact(xp, concept, fid)
        if c["dimensional"]:
            fa = next(n for n in r1.walk(ra) if n.tag == "ix:nonfraction" and n.attrs.get("id") == fid)
            fb = next(n for n in r2.walk(rb) if n.tag == "ix:nonfraction" and n.attrs.get("id") == fid)
            va, vb = occ_view(r1.evaluate_occurrence(ra, fa)), occ_view(r2.evaluate_occurrence(rb, fb))
            diff = va != vb
            changed += diff
            print(f"  {case} {concept.split(':')[1]} {fid} (occurrence only): {'CHANGED' if diff else 'unchanged'} "
                  f"({va[2]} -> {vb[2]})")
            continue
        for pol in ("P0", "P1"):
            a = r1.evaluate_candidate(ra, c, policy=pol)
            b = r2.evaluate_candidate(rb, c, policy=pol)
            diff = cand_view(a) != cand_view(b)
            changed += diff
            print(f"  {case} {concept.split(':')[1]} {fid} {pol}: {'CHANGED' if diff else 'unchanged'} "
                  f"({a['result']} -> {b['result']})")
            if diff:
                for oa, ob in zip(a["occurrences"], b["occurrences"]):
                    if occ_view(oa) != occ_view(ob):
                        print(f"      occurrence {oa['id']}: {occ_view(oa)}\n        ->   {occ_view(ob)}")
    print(f"  worked-example comparisons with any change: {changed}")
    print("  No eligible real P-1 candidate exists in the local evidence; none has been tested.")


if __name__ == "__main__":
    part1()
    part2()
    part3()
