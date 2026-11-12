import json, os, sys, statistics, collections, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import in1_s1 as m
rows = json.load(open(os.path.join(m.R4, "work/in1_rows_mine.json")))
med = statistics.median
vol = {}
for s in {r["ticker"] for r in rows}:
    ch = m.chart(s)["rows"]
    rets = [math.log(b[2] / a[2]) for a, b in zip(ch, ch[1:]) if a[2] > 0 and b[2] > 0]
    vol[s] = statistics.pstdev(rets) * math.sqrt(252)
low = sorted((v, s) for s, v in vol.items() if v < 0.16)
print("low-vol tickers:")
for v, s in low:
    rr = [r for r in rows if r["ticker"] == s]
    print(f"  {s:8} vol {v:.3f} {rr[0]['lname']!s:40} rows {len(rr)} G1 {sum(1 for r in rr if r['n_od']>=1)} xs5 {[round(r['xs5'],2) for r in rr]}")
bad = {"ACGLN", "ATH-PA", "CHSCP", "CTA-PB", "NGL-PC", "PREJF", "AIZN", "SREA"}
print("sys.argv bad set", bad)
g1 = [r["xs5"] for r in rows if r["n_od"] >= 1 and r["ticker"] not in bad]; g0 = [r["xs5"] for r in rows if r["n_od"] == 0 and r["ticker"] not in bad]
print("excl bad:", len(g1), med(g1), len(g0), med(g0))
print("bad rows:", [(r["T"], r["ticker"], r["n_od"], round(r["xs5"], 2)) for r in rows if r["ticker"] in bad])
# duplicate tickers / foreign
print("xs5 extremes:", sorted((round(r["xs5"], 2), r["ticker"], r["T"]) for r in rows)[-12:])
# sector: financial sic can't get easily; skip
# trimmed/quantiles
for nm, sel in (("G1", [r["xs5"] for r in rows if r["n_od"] >= 1]), ("G0", [r["xs5"] for r in rows if r["n_od"] == 0])):
    q = statistics.quantiles(sel, n=4); print(nm, "quartiles", [round(x, 3) for x in q], "mean", round(statistics.mean(sel), 4), "share >+100%", round(sum(v > 1 for v in sel) / len(sel), 3))
# bootstrap by company cluster for median diff
import random
random.seed(1)
byc = collections.defaultdict(list)
for r in rows: byc[r["cik"]].append(r)
ciks = list(byc)
diffs = []
for _ in range(2000):
    samp = [r for c in random.choices(ciks, k=len(ciks)) for r in byc[c]]
    a = [r["xs5"] for r in samp if r["n_od"] >= 1]; b = [r["xs5"] for r in samp if r["n_od"] == 0]
    diffs.append(med(a) - med(b))
diffs.sort()
print("cluster bootstrap median diff G1-G0: 2.5%", round(diffs[50], 4), "50%", round(diffs[1000], 4), "97.5%", round(diffs[1950], 4), "share>0", sum(d > 0 for d in diffs) / 2000)
