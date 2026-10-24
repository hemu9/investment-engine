"""QD-5 scale-extraction RFC, Revision 3 evidence (PROPOSED -- UNAPPROVED). Standard library only.

1. Reproduces the two gaps the owner reported against the committed Revision 2 diagnostic (scale_check_r2.py,
   unchanged since 6d6b91d; its hash is checked first), and runs the same inputs on Revision 3.
2. Compares every Revision 2 synthetic case under Revision 3 and lists each changed result or record.
3. Compares every hash-verified local worked example, Revision 2 against Revision 3.
4. Surveys the supported transformation subset on the three local inline filings: every Inline XBRL numeric
   fact, by (namespace, format) and outcome, and, for supported facts present in the SEC-generated instance,
   whether the transformed value equals the instance value. This corroborates the subset on observed forms
   only; it does not establish the transformation registry's semantics, which were not read.

Synthetic results show only that each sketch does what its text says. Parts 3 and 4 use real local markup,
but no fact is a P-1 candidate. No eligible real candidate has been tested.
Run from the repository root:  python3 -I diagnostics/qd5_scale_extraction/revision3_evidence.py
"""
import hashlib
import json
import os
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from decimal import Decimal

HERE = "diagnostics/qd5_scale_extraction"
R2_SHA256 = "6e36193721157f44499c80f45f76230fb6a0283aa781d780a288b5ee7f835984"   # scale_check_r2.py at 6d6b91d
got = hashlib.sha256(open(os.path.join(HERE, "scale_check_r2.py"), "rb").read()).hexdigest()
assert got == R2_SHA256, f"Revision 2 diagnostic changed: {got}"
sys.path.insert(0, HERE)
import scale_check_r2 as r2       # noqa: E402
import scale_check_r3 as r3       # noqa: E402


def outcome(mod, html, cand, **kw):
    try:
        return mod.evaluate_candidate(mod.parse(html), cand, **kw)["result"]
    except Exception as e:
        return f"raises {type(e).__name__}"


def with_ns(html, ns=r3.NSDECL):
    """A Revision 2 fixture with the namespace bindings Revision 3 requires (the three local filings' bindings)."""
    assert html.startswith("<html>")
    return f"<html {ns}>" + html[len("<html>"):]


def to_r3(c2):
    return r3.cand(format(c2["value"], "f"), c2.get("id"))


UNRELATED = r3.NSDECL.replace(r3.TR_2020, "http://example.com/not-a-registry")


def gap_inputs(mod):
    F, T, D = mod.fact, mod.table, mod.doc
    ns = (lambda h, n=r3.NSDECL: with_ns(h, n))
    hid_fact = F("100", 6).replace("<ix:nonFraction ", "<ix:nonFraction style='display:none' ", 1)
    return [
        ("G5a display:none on the fact itself", ns(D(T("In millions", hid_fact)))),
        ("G5b display:none on its enclosing span", ns(D(T("In millions", "<span style='display:none'>"
                                                          + F("100", 6) + "</span>")))),
        ("G6a sign='bogus' on a positive fact",
         ns(D(T("In millions", F("100", 6).replace("<ix:nonFraction ", "<ix:nonFraction sign='bogus' ", 1))))),
        ("G6b 'ixt' bound to an unrelated namespace", ns(D(T("In millions", F("100", 6))), UNRELATED)),
        ("G7 displayed '1,2,3', scale 0", ns(D(T("(Dollars in millions, except share data)", F("1,2,3", 0))))),
    ]


GAP_VALUES = ["100000000", "100000000", "100000000", "100000000", "123"]


def part1():
    print("Part 1. The reported gaps: Revision 2 (pinned) against Revision 3")
    for (name, html), v in zip(gap_inputs(r2), GAP_VALUES):
        a = outcome(r2, html, r2.cand(v))
        b = outcome(r3, html, r3.cand(v))
        print(f"  {name:48s} R2 {a:14s} R3 {b}")


def occ_view(o):
    return (o["id"], o.get("zone"), o.get("status"), o.get("declared"), tuple(o.get("reasons", [])),
            tuple(o.get("declarations", [])), o.get("scale_attr"), o.get("decimals"))


def cand_view(r):
    return (r["result"], tuple(r["reasons"]), tuple(r.get("notes", [])),
            tuple(occ_view(o) for o in r["occurrences"]))


def part2():
    print("\nPart 2. Every Revision 2 synthetic case under Revision 3 (fixtures given the local filings' bindings)")
    changed = 0
    for name, html, c2, kw, expected in r2.S:
        a = r2.evaluate_candidate(r2.parse(html), c2, **kw)
        b = r3.evaluate_candidate(r3.parse(with_ns(html)), to_r3(c2), **kw)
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
    print(f"  {len(r2.S)} Revision 2 cases compared; {changed} with any change in result or record")
    unbound = Counter(r3.evaluate_candidate(r3.parse(html), to_r3(c2), **kw)["result"] for _, html, c2, kw, _ in r2.S)
    print(f"  the same fixtures with no namespace bindings at all, under Revision 3: {dict(sorted(unbound.items()))}"
          " (nothing binds without declarations)")


def local_paths():
    s2 = {d["file"]: d["sha256"] for d in json.load(open(r2.STAGE2))["documents"]}
    s1 = {os.path.basename(d["raw_path"]).split("_", 1)[1]: (d["raw_path"], d["sha256"])
          for d in json.load(open(r2.STAGE1)) if d.get("raw_path")}
    out = {}
    for case, ihtml, ikey, *_ in r2.WORKED:
        ip = f"data/q2_share_count_study/stage2_raw/{ihtml}"
        xp, xs = s1.get(ikey, (None, None))
        ok = r2.verified(ip, s2.get(ihtml, ""))[0] and (xp is not None and r2.verified(xp, xs)[0])
        out[case] = (ip, xp, ok)
    return out


def part3(paths):
    print("\nPart 3. Hash-verified local worked examples, Revision 2 against Revision 3 (not P-1 candidates)")
    changed = 0
    parsed = {}
    for case, ihtml, ikey, concept, fid, why in r2.WORKED:
        ip, xp, ok = paths[case]
        if not ok:
            print(f"  {case} {fid}: LIMITATION, local evidence unavailable or unverified; not compared")
            continue
        if case not in parsed:
            html = open(ip, encoding="utf-8").read()
            parsed[case] = (r2.parse(html), r3.parse(html))
        ra, rb = parsed[case]
        c2, c3 = r2.instance_fact(xp, concept, fid), r3.instance_fact(xp, concept, fid)
        if c2["dimensional"]:
            fa = next(n for n in r2.walk(ra) if n.tag == "ix:nonfraction" and n.attrs.get("id") == fid)
            fb = next(n for n in r3.walk(rb) if r3.is_el(n, r3.IX, "nonFraction") and n.attrs.get("id") == fid)
            va, vb = occ_view(r2.evaluate_occurrence(ra, fa)), occ_view(r3.evaluate_occurrence(rb, fb))
            changed += va != vb
            print(f"  {case} {concept.split(':')[1]} {fid} (occurrence only): {'CHANGED' if va != vb else 'unchanged'}"
                  f" ({va[2]} -> {vb[2]})")
            continue
        for pol in ("P0", "P1"):
            a = r2.evaluate_candidate(ra, c2, policy=pol)
            b = r3.evaluate_candidate(rb, c3, policy=pol)
            diff = cand_view(a) != cand_view(b)
            changed += diff
            print(f"  {case} {concept.split(':')[1]} {fid} {pol}: {'CHANGED' if diff else 'unchanged'} "
                  f"({a['result']} -> {b['result']})")
    print(f"  worked-example comparisons with any change: {changed}")
    return parsed


def instance_values(xp):
    out = {}
    for el in ET.parse(xp).getroot().iter():
        if el.get("id") and el.get("contextRef") is not None and el.text and el.text.strip():
            out[el.get("id")] = el.text.strip()
    return out


def part4(paths, parsed):
    print("\nPart 4. Supported-transformation survey on the local inline filings (real markup; observed forms only)")
    for case, (ip, xp, ok) in sorted(paths.items()):
        if not ok or case not in parsed:
            print(f"  {case}: LIMITATION, local evidence unavailable or unverified")
            continue
        root = parsed[case][1]
        inst = instance_values(xp)
        tally, refused, cmp = Counter(), {}, Counter()
        for n in r3.walk(root):
            if not r3.is_el(n, r3.IX, "nonFraction"):
                continue
            fmt = n.attrs.get("format")
            uri, local, err = r3.resolve_qname(n, fmt) if fmt else (None, "(absent)", None)
            key = "(absent)" if not fmt else (f"{{{uri}}}{local}" if not err else f"{fmt} [{err}]")
            v, e = r3.transformed_value(n)
            kind = "supported" if e is None else e.split(" ")[0]
            tally[(key, kind)] += 1
            if e and e.startswith("UNSUPPORTED_LEXICAL_FORM"):
                refused.setdefault(key, set()).add(r3.norm(r3.text(n)))
            if e is None and n.attrs.get("id") in inst:
                cmp["equal" if Decimal(inst[n.attrs["id"]]) == v else "DIFFERENT"] += 1
            elif e is None:
                cmp["not in instance (de-duplicated)"] += 1
        print(f"  {case}:")
        for (key, kind), cnt in sorted(tally.items()):
            print(f"      {cnt:5d}  {key}  -> {kind}")
        for key, forms in sorted(refused.items()):
            print(f"      refused lexical forms under {key}: {sorted(forms)[:6]}{' ...' if len(forms) > 6 else ''}")
        print(f"      supported facts against the SEC-generated instance: {dict(sorted(cmp.items()))}")
    print("  The survey describes observed markup. It does not show the subset is complete for any registry, and"
          "\n  the registry's own definition of num-dot-decimal was not read.")


if __name__ == "__main__":
    part1()
    part2()
    paths = local_paths()
    parsed = part3(paths)
    part4(paths, parsed)
    print("\nNo eligible real P-1 candidate exists in the local evidence; none has been tested.")
