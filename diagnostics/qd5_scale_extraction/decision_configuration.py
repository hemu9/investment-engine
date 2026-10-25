"""QD-5 scale-extraction RFC: the owner-selected configuration (2026-10-25), run on the unchanged Revision 7 diagnostic.

Read-only. This is not a parser revision and changes no rule: it imports scale_check_r7.py (hash checked) and calls
it with the configuration recorded in RFC §17, overriding each case's own keyword arguments:
    policy="P0", v_ex=False, v_prose=False, delivery_scripts=frozenset() (no A-SCRIPT),
    lexical_policy=("TR4_NUM_DOT_DECIMAL", "XS_INTEGER"); CONTRADICTED maps to IS-13Cd FAIL.
1. Lists every Revision 7 synthetic case whose result differs from its recorded (prototype) result.
2. Runs every hash-verified local worked example under the configuration.

The approval is of a design only. Nothing here certifies the diagnostic or satisfies IS-13Cd, and no eligible real
P-1 candidate has been tested. Run from the repository root:
    python3 -I diagnostics/qd5_scale_extraction/decision_configuration.py
"""
import hashlib
import json
import os
import sys
from collections import Counter

HERE = "diagnostics/qd5_scale_extraction"
R7_SHA256 = "0332bac787c58accca997dd2767b85ba90f6aab4b49f38f39fbad926545ddc93"   # scale_check_r7.py at c783237
got = hashlib.sha256(open(os.path.join(HERE, "scale_check_r7.py"), "rb").read()).hexdigest()
assert got == R7_SHA256, f"Revision 7 diagnostic changed: {got}"
sys.path.insert(0, HERE)
import scale_check_r7 as r7       # noqa: E402

SELECTED = {"policy": "P0", "v_ex": False, "v_prose": False, "delivery_scripts": frozenset(),
            "lexical_policy": ("TR4_NUM_DOT_DECIMAL", "XS_INTEGER")}


def part1():
    print("Part 1. Revision 7 synthetic cases under the selected configuration (expected outcomes remain proposals)")
    changed = Counter()
    for name, html, c, kw, expected in r7.S:
        r = r7.evaluate_candidate(r7.parse(html), c, **SELECTED)
        if r["result"] != expected:
            changed[(expected, r["result"])] += 1
            why = r["reasons"] + [x for o in r["occurrences"] for x in o.get("reasons", [])]
            overridden = sorted(k for k in kw if kw[k] != SELECTED.get(k))
            print(f"  {name}\n      recorded {expected:12s} selected {r['result']:12s} {why[:1]}"
                  f"  case settings overridden: {overridden or 'none (prototype defaults)'}")
    print(f"  {len(r7.S)} cases; {sum(changed.values())} result changes: "
          f"{dict(sorted((f'{a} -> {b}', n) for (a, b), n in changed.items()))}")


def part2():
    print("\nPart 2. Hash-verified local worked examples under the selected configuration (not P-1 candidates)")
    docs = json.load(open(r7.STAGE2))["documents"]
    s2 = {d["file"]: d["sha256"] for d in docs}
    s1 = {os.path.basename(d["raw_path"]).split("_", 1)[1]: (d["raw_path"], d["sha256"])
          for d in json.load(open(r7.STAGE1)) if d.get("raw_path")}
    parsed = {}
    for case, ihtml, ikey, concept, fid, why in r7.WORKED:
        ip = f"data/q2_share_count_study/stage2_raw/{ihtml}"
        xp, xs = s1.get(ikey, (None, None))
        if not (r7.verified(ip, s2.get(ihtml, ""))[0] and xp and r7.verified(xp, xs)[0]):
            print(f"  {case} {fid}: LIMITATION, local evidence unavailable or unverified; not evaluated")
            continue
        if ihtml not in parsed:
            parsed[ihtml] = r7.parse(open(ip, "rb").read())
        root, c = parsed[ihtml], r7.instance_fact(xp, concept, fid)
        label = f"{case} {concept.split(':')[1]} {fid}"
        if c["dimensional"]:
            f = next(x for x in r7.walk(root) if r7.is_el(x, r7.IX, "nonFraction") and x.attrs.get("id") == fid)
            o = r7.evaluate_occurrence(root, f, policy="P0", v_ex=False, v_prose=False, delivery_scripts=frozenset())
            print(f"  {label} (occurrence only): {o['status']} {o.get('reasons', [])[:1]}")
            continue
        r = r7.evaluate_candidate(root, c, **SELECTED)
        why = r["reasons"] + [x for o in r["occurrences"] for x in o.get("reasons", [])]
        print(f"  {label}: rule output {r['result']} {why[:1]} (not an IS-13Cd status)")


if __name__ == "__main__":
    part1()
    part2()
    print("\nNo eligible real P-1 candidate exists in the local evidence; none has been tested. No result satisfies IS-13Cd.")
