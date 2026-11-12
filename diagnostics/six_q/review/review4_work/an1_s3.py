import json, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import an1_s1 as a
D = a.D
A = os.path.join(a.R4, "tree/diagnostics/six_q/an1")
C1 = json.load(open(os.path.join(A, "an1_output_v1.json")))["companies"]; C2 = json.load(open(os.path.join(A, "an1_output.json")))["companies"]
mine = json.load(open(os.path.join(a.R4, "work/an1_mine_all.json")))
# B7 end reproduction
print("== B7 ends (v2) vs my min(ni_end, ocf_end)")
for k, r in C2.items():
    for src, f in (("kept", (r.get("flags") or {}).get("B7")), ("dropped", (r.get("dropped_as_stale") or {}).get("B7"))):
        if f:
            i = mine[k][1]; print("  ", src, r["name"], f.get("end"), "| mine ni", i.get("ni_end"), "ocf", i.get("ocf_end"), "ratio", f["accruals_to_assets"], "NI", f["net_income_usd_m"], "OCF", f["ocf_usd_m"])
# event flags independent
ev = {"A1": {"4.01"}, "A2": {"4.02"}, "A4": {"2.06"}, "A5": {"3.01"}, "A6": {"1.03", "2.04"}}
diff = 0; short = []
for k, r in C2.items():
    sub = json.load(open(os.path.join(a.RAW, f"sec/submissions/CIK{int(k):010d}.json"))); rc = sub["filings"]["recent"]
    got = collections.defaultdict(int)
    for i, fm in enumerate(rc["form"]):
        fd = rc["filingDate"][i]
        if "2026-05-01" <= fd <= "2026-11-11":
            its = set((rc["items"][i] or "").split(","))
            if fm.startswith("8-K"):
                for kk, cd in ev.items():
                    if its & cd: got[kk] += 1
            if fm.startswith("NT 10-"): got["A3"] += 1
    th = {x: len(v) for x, v in r["flags"].items() if x.startswith("A")}
    if dict(got) != th: diff += 1; print("  event diff", r["name"], dict(got), th)
    if rc["filingDate"] and min(rc["filingDate"]) > "2026-05-01": short.append((r["name"], min(rc["filingDate"]), len(rc["form"]), bool(sub["filings"].get("files"))))
print("event-flag differences:", diff, "| companies whose 'recent' list does not reach back to 2026-05-01:", len(short), short[:12])
latest = collections.Counter()
for k, r in C2.items():
    sub = json.load(open(os.path.join(a.RAW, f"sec/submissions/CIK{int(k):010d}.json"))); fd = sub["filings"]["recent"]["filingDate"]
    latest["has filing since 2026-05-01" if fd and max(fd) >= "2026-05-01" else "no filing since 2026-05-01"] += 1
print(latest)
for x in ("A1", "A2", "A3", "A4", "A5", "A6"):
    print(x, [(r["name"], [(e["filed"], e.get("items") or e.get("form")) for e in r["flags"][x]][:3]) for r in C2.values() if x in r["flags"]][:20])
# B9 composition
print("== B9 (mine) composition notes")
for k, (mf, i) in mine.items():
    if mf and "B9" in mf: print("  ", C2[k]["name"], [round(v / 1e6) if isinstance(v, (int, float)) else v for v in mf["B9"]])
print("== B8")
for k, r in C2.items():
    f = r["flags"].get("B8")
    if f: print("  ", r["name"], f, "ratio", round(f["shares_m"] / f["year_ago_m"], 3))
print("== B6 sample")
n = 0
for k, r in C2.items():
    f = r["flags"].get("B6")
    if f:
        n += 1
        if n <= 60: print("  ", r["name"], f, "share", round(f["impairment_usd_m"] / (f["impairment_usd_m"] + f["goodwill_after_usd_m"]), 3) if f["impairment_usd_m"] + f["goodwill_after_usd_m"] else None, "gw_end(mine)", mine[k][0]["B6"][3] if mine.get(k) and mine[k][0] and "B6" in mine[k][0] else None)
print("== 3+ flags")
for k, r in C2.items():
    if len(r["flags"]) >= 3: print("  ", r["name"], sorted(r["flags"]))
print("== dropped as stale"); 
for k, r in C2.items():
    if r.get("dropped_as_stale"): print("  ", r["name"], {x: v.get("end") for x, v in r["dropped_as_stale"].items()})
print("numeric skipped:", sum(1 for r in C2.values() if r.get("numeric")), "coverage:", dict(collections.Counter(x for r in C2.values() for x, v in (r.get("coverage") or {}).items() if v)))
