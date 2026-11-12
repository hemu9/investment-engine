"""Reviewer's independent AN-1 flags from the plan text (not from an1.py). Usage: an1_s1.py TICKER..."""
import json, os, sys, datetime as dt, collections
R4 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(R4, "tree/data/six_q/raw")
ct = json.load(open(os.path.join(RAW, "sec/company_tickers.json")))
T2C = {v["ticker"].upper(): int(v["cik_str"]) for v in ct.values()}
D = dt.date.fromisoformat
def load(cik):
    return (json.load(open(os.path.join(RAW, f"sec/submissions/CIK{cik:010d}.json"))), json.load(open(os.path.join(RAW, f"sec/companyfacts/CIK{cik:010d}.json"))))
def facts(g, c, unit="USD"): return g.get(c, {}).get("units", {}).get(unit, [])
def inst_series(g, c, unit="USD"):
    """end -> value as most recently filed"""
    out = {}
    for x in sorted(facts(g, c, unit), key=lambda x: x["filed"]):
        if not x.get("start"): out[x["end"]] = x
    return out
def inst_pair(g, cs):
    """latest instant across ALL listed concepts (the most recent date wins), and same concept ~1y earlier."""
    best = None
    for c in cs:
        s = inst_series(g, c)
        if not s: continue
        e = max(s)
        if best is None or e > best[1]: best = (c, e, s)
    if not best: return None
    c, e, s = best
    pv = [k for k in s if 350 <= (D(e) - D(k)).days <= 380]
    if not pv: return {"concept": c, "end": e, "val": s[e]["val"], "prev": None, "prev_end": None}
    k = min(pv, key=lambda k: abs((D(e) - D(k)).days - 365))
    return {"concept": c, "end": e, "val": s[e]["val"], "prev": s[k]["val"], "prev_end": k}
def dur_series(g, c, lo, hi, unit="USD"):
    out = {}
    for x in sorted(facts(g, c, unit), key=lambda x: x["filed"]):
        if x.get("start") and lo <= (D(x["end"]) - D(x["start"])).days <= hi: out[(x["start"], x["end"])] = x
    return out
REV = ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet"]
def q_pair(g, cs, unit="USD"):
    best = None
    for c in cs:
        s = dur_series(g, c, 80, 100, unit)
        if not s: continue
        k = max(s, key=lambda k: k[1])
        if best is None or k[1] > best[1][1]: best = (c, k, s)
    if not best: return None
    c, k, s = best
    pv = [j for j in s if 350 <= (D(k[1]) - D(j[1])).days <= 380]
    p = min(pv, key=lambda j: abs((D(k[1]) - D(j[1])).days - 365)) if pv else None
    return {"concept": c, "start": k[0], "end": k[1], "val": s[k]["val"], "prev": s[p]["val"] if p else None, "prev_end": p[1] if p else None}
def ttm(g, cs):
    """Latest FY + latest YTD − prior-year YTD, taking the concept whose latest data is most recent."""
    best = None
    for c in cs:
        allp = dur_series(g, c, 1, 400)
        if not allp: continue
        fy = {k: v for k, v in allp.items() if 350 <= (D(k[1]) - D(k[0])).days <= 380}
        if not fy: continue
        fk = max(fy, key=lambda k: k[1])
        ytd = [k for k in allp if D(k[0]) == D(fk[1]) + dt.timedelta(days=1) and 80 <= (D(k[1]) - D(k[0])).days < 350]
        if not ytd:
            res = (fy[fk]["val"], c, fk[1], fk[1])
        else:
            cur = max(ytd, key=lambda k: k[1]); n = (D(cur[1]) - D(cur[0])).days
            pr = [k for k in allp if abs((D(cur[1]) - D(k[1])).days - 364) <= 10 and abs((D(k[1]) - D(k[0])).days - n) <= 10]
            res = (fy[fk]["val"] + allp[cur]["val"] - allp[pr[0]]["val"], c, fk[1], cur[1]) if pr else (fy[fk]["val"], c, fk[1], fk[1])
        if best is None or res[3] > best[3]: best = res
    return best
DEBT_LT = ["LongTermDebt"]; 
def scan(tkr):
    cik = T2C[tkr]; sub, cf = load(cik); g = cf["facts"].get("us-gaap", {})
    out = collections.OrderedDict(); r = sub["filings"]["recent"]
    ev = {"A1": {"4.01"}, "A2": {"4.02"}, "A4": {"2.06"}, "A5": {"3.01"}, "A6": {"1.03", "2.04"}}
    for i, fm in enumerate(r["form"]):
        fd = r["filingDate"][i]
        if not ("2026-05-01" <= fd <= "2026-11-11"): continue
        items = set((r["items"][i] or "").split(","))
        if fm in ("8-K", "8-K/A"):
            for k, cds in ev.items():
                if items & cds: out.setdefault(k, []).append((fd, sorted(items)))
        if fm.startswith("NT 10-Q") or fm.startswith("NT 10-K"): out.setdefault("A3", []).append((fd, fm))
    info = {"name": sub.get("name"), "sic": sub.get("sic")}
    q = q_pair(g, REV); info["rev"] = q
    ann = q["val"] * 4 if q else None
    rg = (q["val"] / q["prev"] - 1) if q and q["prev"] and q["prev"] > 0 else None
    assets = inst_pair(g, ["Assets"]); info["assets"] = assets
    for k, cs in (("B1", ["InventoryNet", "InventoryGross"]), ("B2", ["AccountsReceivableNetCurrent", "ReceivablesNetCurrent"])):
        x = inst_pair(g, cs); info[k] = x
        if x and x["prev"] and x["prev"] > 0 and rg is not None and ann:
            ig = x["val"] / x["prev"] - 1
            info[k + "_calc"] = (round(ig, 3), round(rg, 3), round(x["val"] / ann, 3))
            if ig - rg >= 0.30 and x["val"] >= 0.05 * ann: out[k] = {"growth": round(ig, 3), "rev_growth": round(rg, 3), "end": x["end"], "q_end": q["end"]}
    x = inst_pair(g, ["ContractWithCustomerLiabilityCurrent", "ContractWithCustomerLiability", "DeferredRevenueCurrent"]); info["B3"] = x
    if x and x["prev"] is not None and ann:
        info["B3_calc"] = round((x["val"] - x["prev"]) / ann, 3)
        if abs(x["val"] - x["prev"]) >= 0.10 * ann: out["B3"] = {"chg_share": round((x["val"] - x["prev"]) / ann, 3), "end": x["end"], "concept": x["concept"]}
    x = inst_pair(g, ["RevenueRemainingPerformanceObligation"]); info["B4"] = x
    if x and x["prev"] and x["prev"] > 0 and ann and x["val"] >= 0.10 * ann:
        ch = x["val"] / x["prev"] - 1
        if ch >= 0.5 or ch <= -0.25: out["B4"] = {"change": round(ch, 3), "end": x["end"], "prev_end": x["prev_end"]}
    c = inst_pair(g, ["CashAndCashEquivalentsAtCarryingValue"]); info["cash"] = c
    if c and c["prev"] is not None and assets:
        now, was = c["val"], c["prev"]
        for sc in ("ShortTermInvestments", "MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent"):
            s = inst_series(g, sc)
            if c["end"] in s:
                now += s[c["end"]]["val"]; was += s[c["prev_end"]]["val"] if c["prev_end"] in s else 0; info["sti"] = sc; break
        info["B5_calc"] = (now, was)
        if was > 0 and now <= 0.5 * was and was - now >= 0.05 * assets["val"]: out["B5"] = {"now": now, "was": was, "end": c["end"]}
    gw = inst_pair(g, ["Goodwill"])
    imp = [x for x in facts(g, "GoodwillImpairmentLoss") if x.get("start") and x["end"] >= "2025-12-01" and x["val"] > 0]
    if gw and imp:
        m = max(imp, key=lambda x: x["val"])
        if m["val"] >= 0.05 * (gw["val"] + m["val"]): out["B6"] = {"imp": m["val"], "period": (m["start"], m["end"])}
    ni = ttm(g, ["NetIncomeLoss", "ProfitLoss"]); oc = ttm(g, ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"]); info["ni"], info["ocf"] = ni, oc
    if ni and oc and assets and assets["val"] > 0:
        a = (ni[0] - oc[0]) / assets["val"]; info["B7_calc"] = round(a, 4)
        if a >= 0.10: out["B7"] = {"ni": ni, "ocf": oc, "ratio": round(a, 3), "assets_end": assets["end"]}
    s = q_pair(g, ["WeightedAverageNumberOfDilutedSharesOutstanding"], "shares"); info["shares"] = s
    if s and s["prev"] and s["prev"] > 0:
        info["B8_calc"] = round(s["val"] / s["prev"] - 1, 4)
        sp = [x for c2 in ("StockholdersEquityNoteStockSplitConversionRatio1",) for x in facts(g, c2, "pure")]
        info["split_facts"] = [(x["end"], x["val"]) for x in sp]
        if s["val"] / s["prev"] - 1 >= 0.10: out["B8"] = {"now": s["val"], "was": s["prev"], "end": s["end"], "split_facts": info["split_facts"]}
    info["debt_concepts"] = {c: (max(inst_series(g, c)), inst_series(g, c)[max(inst_series(g, c))]["val"]) for c in g if ("Debt" in c or "Borrow" in c or "NotesPayable" in c or "CommercialPaper" in c or "SeniorNotes" in c or "ConvertibleNotes" in c) and inst_series(g, c) and max(inst_series(g, c)) >= "2026-01-01"}
    return out, info
if __name__ == "__main__":
    for t in sys.argv[1:]:
        o, info = scan(t)
        print("=====", t, info["name"], "SIC", info["sic"]); print(" FLAGS:", json.dumps(o, default=str))
        for k, v in info.items():
            if k not in ("name", "sic"): print("   ", k, v)
