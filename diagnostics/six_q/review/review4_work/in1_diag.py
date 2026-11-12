import json, os, sys, statistics, collections, datetime as dt, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import in1_s1 as m
rows = json.load(open(os.path.join(m.R4, "work/in1_rows_mine.json")))
med = statistics.median
print("rows", len(rows), "memberships", sum(len(v) for v in m.U["dates"].values()))
# membership attrition
for t, mem in m.U["dates"].items():
    n = len(mem); notk = sum(1 for c, _, _ in mem if c not in m.tk); nr = sum(1 for r in rows if r["T"] == t)
    print(t, "members", n, "no ticker today", notk, "rows", nr)
print("instrument types", collections.Counter(r["itype"] for r in rows))
odd = sorted({(r["ticker"], r["lname"], r["name"]) for r in rows if "-" in r["ticker"] or len(r["ticker"]) > 4})
print("odd tickers", len(odd)); [print("  ", o) for o in odd]
late = sorted({(r["ticker"], r["first"]) for r in rows if r["first"] > "2017-01-10"})
print("charts starting after 2017-01-10:", len(late), late)
# relationship values
tr = m.load_trades()
rel = collections.Counter(o[2] for x in tr for o in x["owners"])
print("relationships", rel.most_common(20))
print("A/D codes", collections.Counter(x["ad"] for x in tr), "forms", collections.Counter(x["form"] for x in tr))
print("zero/blank price trades", sum(1 for x in tr if not x["px"] or float(x["px"] or 0) == 0), "of", len(tr))
print("multi-owner filings share", sum(1 for x in tr if len(x["owners"]) > 1) / len(tr))
# security titles
tt = collections.Counter((x["title"] or "").upper()[:40] for x in tr)
print("titles", tt.most_common(25))
# 2021q4 gap estimate: for T in 2017..2020, G1 firms that qualify only through filings filed on/after Oct 1 of T-year
by = collections.defaultdict(list)
for x in tr: by[x["cik"]].append(x)
for t in m.U["dates"]:
    T = dt.date.fromisoformat(t); lo = (T - dt.timedelta(days=365)).isoformat(); cut = f"{T.year}-10-01"
    g1 = [r for r in rows if r["T"] == t and r["n_od"] >= 1]
    only = 0
    for r in g1:
        ok_early = False
        for x in by[r["cik"]]:
            if x["filed"] and x["filed"] < cut and x["date"] and lo <= x["date"] <= t and any("Officer" in o[2] or "Director" in o[2] for o in x["owners"]):
                ok_early = True; break
        only += not ok_early
    print(t, "G1", len(g1), "of which qualify only via filings filed >= Oct 1:", only, "| G1 share", round(len(g1) / sum(1 for r in rows if r['T'] == t), 3))
# max filed date in data
print("max filed", max(x["filed"] for x in tr if x["filed"]), "min filed", min(x["filed"] for x in tr if x["filed"]))
# value thresholds: G1 where total purchase $ >= 100k
def val(x):
    try: return float(x["shares"]) * float(x["px"])
    except Exception: return 0.0
for thr in (0, 1e4, 1e5, 1e6):
    a, b = [], []
    for r in rows:
        T = dt.date.fromisoformat(r["T"]); lo = (T - dt.timedelta(days=365)).isoformat()
        v = sum(val(x) for x in by[r["cik"]] if x["filed"] and x["filed"] <= r["T"] and x["date"] and lo <= x["date"] <= r["T"] and any("Officer" in o[2] or "Director" in o[2] for o in x["owners"]))
        (a if v > thr else b).append(r["xs5"])
    print("OD $ >", thr, "n", len(a), "med", round(med(a), 4), "| rest n", len(b), round(med(b), 4))
# without 2021
a = [r["xs5"] for r in rows if r["n_od"] >= 1 and r["T"] != "2021-11-10"]; b = [r["xs5"] for r in rows if r["n_od"] == 0 and r["T"] != "2021-11-10"]
print("without 2021:", len(a), med(a), len(b), med(b))
# means
a = [r["xs5"] for r in rows if r["n_od"] >= 1]; b = [r["xs5"] for r in rows if r["n_od"] == 0]
print("means", statistics.mean(a), statistics.mean(b))
# robustness cuts
def once(sel):
    seen, out = set(), []
    for x in sorted(sel, key=lambda x: x["T"]):
        if x["cik"] not in seen: seen.add(x["cik"]); out.append(x)
    return out
g1 = [r for r in rows if r["n_od"] >= 1]; g2 = [r for r in rows if r["n_od"] >= 2]; g0 = [r for r in rows if r["n_od"] == 0]
meds = {t: med([r["xs5"] for r in rows if r["T"] == t]) for t in m.U["dates"]}
for nm, g in (("G1", g1), ("G2", g2), ("G0", g0)):
    o = once(g)
    print(nm, "once n", len(o), med([r["xs5"] for r in o]), "| no2018 n", sum(1 for r in g if r["T"] != "2018-11-09"), med([r["xs5"] for r in g if r["T"] != "2018-11-09"]), "| demeaned", med([r["xs5"] - meds[r["T"]] for r in g]))
# once done properly: one row per company in whole sample (first date), group by its status then
first = {}
for r in sorted(rows, key=lambda r: r["T"]): first.setdefault(r["cik"], r)
a = [r["xs5"] for r in first.values() if r["n_od"] >= 1]; b = [r["xs5"] for r in first.values() if r["n_od"] == 0]
print("each company once (first appearance, either group):", len(a), med(a), len(b), med(b))
print("by-date G2:")
for t in m.U["dates"]:
    a = [r["xs5"] for r in g2 if r["T"] == t]; print(t, len(a), med(a))
# 10% owner-only buyers
print("rows with TPO-only buyers and no OD:", sum(1 for r in rows if r["n_od"] == 0 and r["n_tpo_only"] > 0))
print("name vs cik distinct count differ:", sum(1 for r in rows if r["n_od"] != r["n_od_cik"]), "G2 by cik:", sum(1 for r in rows if r["n_od_cik"] >= 2))
