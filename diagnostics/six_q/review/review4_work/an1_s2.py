import json, os, sys, collections
R4 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(R4, "tree/diagnostics/six_q/an1")
v1 = json.load(open(os.path.join(A, "an1_output_v1.json"))); v2 = json.load(open(os.path.join(A, "an1_output.json")))
print({k: (v if not isinstance(v, dict) else "dict") for k, v in v2.items()}); print({k: (v if not isinstance(v, dict) else "dict") for k, v in v1.items()})
C1, C2 = v1["companies"], v2["companies"]
print(len(C1), len(C2), set(C1) ^ set(C2), "errors", [(k, r["error"]) for k, r in C2.items() if "error" in r][:5])
for cik, nm in (("1045810", "NVDA"), ("1769628", "CRWV?"), ("1517228", "VISN")):
    pass
def find(t): return [k for k, r in C2.items() if t in (r.get("tickers") or [])]
for t in ("NVDA", "CRWV", "VISN"):
    for k in find(t):
        print("==", t, k, C2[k]["name"]); print("  v1:", json.dumps(C1[k]["flags"])); print("  v2:", json.dumps(C2[k]["flags"])); print("  dropped:", C2[k].get("dropped_as_stale"), "cov", C2[k]["coverage"])
cnt1 = collections.Counter(k for r in C1.values() for k in (r.get("flags") or {})); cnt2 = collections.Counter(k for r in C2.values() for k in (r.get("flags") or {}))
print("v1 flags", dict(sorted(cnt1.items()))); print("v2 flags", dict(sorted(cnt2.items())))
print("dropped", dict(sorted(collections.Counter(k for r in C2.values() for k in (r.get("dropped_as_stale") or {})).items())))
# other key differences between v1 and v2 records
dk = collections.Counter()
for k in C1:
    a, b = C1[k], C2[k]
    for f in set(a) | set(b):
        if f not in ("flags",) and a.get(f) != b.get(f): dk[f] += 1
print("fields differing v1->v2 (besides flags):", dk)
# reproduce AM-1 as described
def end_of(k, f, rec):
    if k == "B6": return None
    return f.get("end")
bad = []; noend = collections.Counter()
for k in C1:
    a = C1[k]; exp, drop = {}, {}
    for fk, fv in (a.get("flags") or {}).items():
        if fk.startswith("A") or fk == "B6": exp[fk] = fv; continue
        e = fv.get("end")
        if e is None: noend[fk] += 1
        if e is not None and e >= "2026-03-31": exp[fk] = fv
        else: drop[fk] = fv
    got = C2[k].get("flags") or {}
    if set(exp) != set(got): bad.append((k, a.get("name"), sorted(exp), sorted(got), {x: (a["flags"][x].get("end")) for x in set(exp) ^ set(got)}))
print("flags with no 'end' field in v1:", noend)
print("records where 'end >= 2026-03-31 on stored end' does not reproduce v2:", len(bad))
for b in bad[:40]: print("  ", b)
