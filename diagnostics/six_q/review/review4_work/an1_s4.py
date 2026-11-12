import json, os, sys, collections, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import an1_s1 as a, an1_all as al
A = os.path.join(a.R4, "tree/diagnostics/six_q/an1")
V1 = json.load(open(os.path.join(A, "an1_output_v1.json"))); V2 = json.load(open(os.path.join(A, "an1_output.json")))
mine = json.load(open(os.path.join(a.R4, "work/an1_mine_all.json")))
# (a) exact reconstruction
rec = copy.deepcopy(V1); rec["amendment"] = V2.get("amendment")
for k, r in rec["companies"].items():
    drop = {}
    for fk in list((r.get("flags") or {})):
        if fk.startswith("A") or fk == "B6": continue
        f = r["flags"][fk]
        if fk == "B7":
            i = mine[k][1]; f["end"] = min(i["ni_end"], i["ocf_end"])
        if f["end"] < "2026-03-31": drop[fk] = r["flags"].pop(fk)
    if drop: r["dropped_as_stale"] = drop
print("(a) reconstruction equals an1_output.json:", rec == V2)
if rec != V2:
    for k in rec["companies"]:
        if rec["companies"][k] != V2["companies"][k]: print("   differs", k, rec["companies"][k].get("name")); break
# (b) B9 composition detail
C2 = V2["companies"]
for k, (mf, i) in mine.items():
    if mf and "B9" in mf and "DIFFERS" in mf["B9"][3]:
        sub, cf = a.load(int(k)); g = cf["facts"]["us-gaap"]; last, _, c1, pv, _, c0 = i["b9"]
        row = {}
        for c in ["LongTermDebt", *al.DEBT_NONCUR, *al.DEBT_CUR, "ShortTermBorrowings", "CommercialPaper", "DebtInstrumentCarryingAmount", "DebtLongtermAndShorttermCombinedAmount"]:
            s = a.inst_series(g, c)
            if last in s or pv in s: row[c] = (round(s[pv]["val"] / 1e6) if pv in s else None, round(s[last]["val"] / 1e6) if last in s else None)
        print("(b)", C2[k]["name"], pv, "->", last, "flag:", C2[k]["flags"]["B9"]["year_ago_usd_m"], "->", C2[k]["flags"]["B9"]["debt_usd_m"], row)
# (c) ADP
k = [k for k, r in C2.items() if "ADP" in (r.get("tickers") or [])][0]
sub, cf = a.load(int(k)); g = cf["facts"]["us-gaap"]
for c in ("CashAndCashEquivalentsAtCarryingValue", "ShortTermInvestments", "MarketableSecuritiesCurrent"):
    s = a.inst_series(g, c); print("(c) ADP", c, [(e, round(s[e]["val"] / 1e6)) for e in sorted(s)[-6:]])
print("    their cash:", al.their_inst(g, ["CashAndCashEquivalentsAtCarryingValue"]), "sti:", al.their_inst(g, ["ShortTermInvestments", "MarketableSecuritiesCurrent"]), "assets", al.their_inst(g, ["Assets"]))
# (d) flags that survive but with wrong stored revenue numbers
for nm in ("COMFORT SYSTEMS USA INC", "AKAMAI TECHNOLOGIES INC", "CORPAY, INC.", "Alphabet Inc.", "LOCKHEED MARTIN CORP"):
    k = [k for k, r in C2.items() if r["name"] == nm][0]
    print("(d)", nm, {x: C2[k]["flags"][x] for x in ("B3", "B4") if x in C2[k]["flags"]}, "| mine", {x: mine[k][0][x] for x in ("B3", "B4") if x in mine[k][0]}, mine[k][1]["q_end_theirs"])
# (e) quarter vs instant date mismatch among B1-B4 flags
mm = [(C2[k]["name"], x, C2[k]["flags"][x]["end"], i["q_end_theirs"]) for k, (mf, i) in mine.items() if mf is not None for x in ("B1", "B2", "B3", "B4") if x in C2[k]["flags"] and C2[k]["flags"][x]["end"] != i["q_end_theirs"]]
print("(e) B1-B4 flags whose balance date differs from the revenue quarter end used:", len(mm), "of", sum(1 for r in C2.values() for x in ("B1", "B2", "B3", "B4") if x in r["flags"]))
for x in mm: print("     ", x)
# counts for page
rows = [r for r in C2.values() if r.get("flags")]; print("companies with >=1 flag", len(rows), "3+", sum(1 for r in rows if len(r["flags"]) >= 3))
