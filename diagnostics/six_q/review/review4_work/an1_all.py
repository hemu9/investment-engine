"""Run reviewer's AN-1 flags on all 834 companies and compare with an1_output.json (v2)."""
import json, os, sys, collections, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import an1_s1 as a
D = a.D
A = os.path.join(a.R4, "tree/diagnostics/six_q/an1")
C2 = json.load(open(os.path.join(A, "an1_output.json")))["companies"]
REV3 = ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "RevenueFromContractWithCustomerIncludingAssessedTax"]
DEBT_NONCUR = ["LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations", "LongTermNotesPayable", "SeniorLongTermNotes", "UnsecuredLongTermDebt", "SecuredLongTermDebt", "LongTermLineOfCredit", "ConvertibleLongTermNotesPayable", "LongTermNotesAndLoans"]
DEBT_CUR = ["LongTermDebtCurrent", "DebtCurrent", "LongTermDebtAndCapitalLeaseObligationsCurrent", "NotesPayableCurrent"]
def their_qrev(g):
    """replica of an1.py quarter_rev: first concept in list order that has a quarter with a year-ago match"""
    for c in REV3:
        xs = [x for x in a.facts(g, c) if x.get("start") and 80 <= (D(x["end"]) - D(x["start"])).days <= 100]
        if not xs: continue
        last = max(xs, key=lambda x: (x["end"], x["filed"]))
        prev = [x for x in xs if 355 <= (D(last["end"]) - D(x["end"])).days <= 375]
        if prev:
            p = max(prev, key=lambda x: x["filed"]); return {"concept": c, "end": last["end"], "val": last["val"], "prev": p["val"]}
    return None
def their_inst(g, cs):
    for c in cs:
        xs = [x for x in a.facts(g, c) if not x.get("start")]
        if not xs: continue
        last = max(xs, key=lambda x: (x["end"], x["filed"]))
        prev = [x for x in xs if 355 <= (D(last["end"]) - D(x["end"])).days <= 375]
        if prev:
            p = max(prev, key=lambda x: x["filed"]); return {"concept": c, "end": last["end"], "val": last["val"], "prev": p["val"], "prev_end": p["end"]}
    return None
def my_flags(cik):
    sub, cf = a.load(cik); g = cf["facts"].get("us-gaap", {})
    out = {}; info = {}
    sic = int(sub.get("sic") or 0)
    if 6000 <= sic <= 6999: return None, None
    q = a.q_pair(g, REV3); tq = their_qrev(g); info["q_end_mine"] = q and q["end"]; info["q_end_theirs"] = tq and tq["end"]; info["q_concept_theirs"] = tq and tq["concept"]; info["q_concept_mine"] = q and q["concept"]
    ok = q and q["prev"] and q["prev"] > 0 and q["end"] >= "2026-03-31"
    ann = q["val"] * 4 if ok else None; rg = q["val"] / q["prev"] - 1 if ok else None
    assets = a.inst_pair(g, ["Assets"])
    cur = lambda x: x and x["end"] >= "2026-03-31" and x["prev"] is not None
    for k, cs in (("B1", ["InventoryNet", "InventoryGross"]), ("B2", ["AccountsReceivableNetCurrent", "ReceivablesNetCurrent"])):
        x = a.inst_pair(g, cs)
        if cur(x) and x["prev"] > 0 and ann and ann > 0:
            ig = x["val"] / x["prev"] - 1
            if ig - rg >= 0.30 and x["val"] >= 0.05 * ann: out[k] = (round(ig, 3), round(rg, 3), x["end"], q["end"])
    x = a.inst_pair(g, ["ContractWithCustomerLiabilityCurrent", "ContractWithCustomerLiability"])
    if cur(x) and ann and ann > 0 and abs(x["val"] - x["prev"]) >= 0.10 * ann: out["B3"] = (round((x["val"] - x["prev"]) / ann, 3), x["end"], q["end"])
    x = a.inst_pair(g, ["RevenueRemainingPerformanceObligation"])
    if cur(x) and x["prev"] > 0 and ann and x["val"] >= 0.10 * ann:
        ch = x["val"] / x["prev"] - 1
        if ch >= 0.5 or ch <= -0.25: out["B4"] = (round(ch, 3), x["end"], q["end"])
    c = a.inst_pair(g, ["CashAndCashEquivalentsAtCarryingValue"])
    if cur(c) and assets:
        now, was = c["val"], c["prev"]
        for sc in ("ShortTermInvestments", "MarketableSecuritiesCurrent"):
            s = a.inst_series(g, sc)
            if c["end"] in s and c["prev_end"] in s: now += s[c["end"]]["val"]; was += s[c["prev_end"]]["val"]; break
        if was > 0 and now <= 0.5 * was and was - now >= 0.05 * assets["val"]: out["B5"] = (now, was, c["end"])
    gw = a.inst_pair(g, ["Goodwill"])
    imp = [x for x in a.facts(g, "GoodwillImpairmentLoss") if x.get("start") and x["end"] >= "2025-12-01" and x["val"] > 0]
    if gw and imp:
        m = max(imp, key=lambda x: x["val"])
        if gw["val"] + m["val"] > 0 and m["val"] >= 0.05 * (gw["val"] + m["val"]): out["B6"] = (m["val"], m["start"], m["end"], gw["end"])
    ni = a.ttm(g, ["NetIncomeLoss", "ProfitLoss"]); oc = a.ttm(g, ["NetCashProvidedByUsedInOperatingActivities"])
    info["ni_end"], info["ocf_end"] = ni and ni[3], oc and oc[3]
    if ni and oc and assets and assets["val"] > 0 and min(ni[3], oc[3]) >= "2026-03-31" and (ni[0] - oc[0]) / assets["val"] >= 0.10: out["B7"] = (round((ni[0] - oc[0]) / assets["val"], 3), ni[3], oc[3], assets["end"])
    s = a.q_pair(g, ["WeightedAverageNumberOfDilutedSharesOutstanding"], "shares")
    if s and s["prev"] and s["prev"] > 0 and s["end"] >= "2026-03-31" and s["val"] / s["prev"] - 1 >= 0.10:
        sp = [(x["end"], x["val"]) for c2 in ("StockholdersEquityNoteStockSplitConversionRatio1", "StockholdersEquityNoteStockSplitConversionRatio") for x in a.facts(g, c2, "pure") if x.get("val") and x["val"] > 1]
        if not any(s["prev_end"] <= e <= s["end"] for e, _ in sp): out["B8"] = (round(s["val"] / s["prev"] - 1, 3), s["end"])
    # B9: same composition at both dates
    ser = {c: a.inst_series(g, c) for c in ["LongTermDebt", *DEBT_NONCUR, *DEBT_CUR, "ShortTermBorrowings", "CommercialPaper"]}
    dates = sorted({e for s_ in ser.values() for e in s_})
    def tot(e):
        v = {c: s_[e]["val"] for c, s_ in ser.items() if e in s_}
        if "LongTermDebt" in v: base, comp = v["LongTermDebt"], ("LTD",)
        else:
            nc = next((c for c in DEBT_NONCUR if c in v), None); cu = next((c for c in DEBT_CUR if c in v), None)
            if nc is None and cu is None: base, comp = 0, ()
            else: base, comp = (v.get(nc, 0) if nc else 0) + (v.get(cu, 0) if cu else 0), (nc, cu)
        return base + v.get("ShortTermBorrowings", 0) + v.get("CommercialPaper", 0), comp + tuple(c for c in ("ShortTermBorrowings", "CommercialPaper") if c in v)
    if dates and assets:
        last = dates[-1]; pv = [e for e in dates if 355 <= (D(last) - D(e)).days <= 375]
        if pv and last >= "2026-03-31":
            (v1, c1), (v0, c0) = tot(last), tot(max(pv))
            info["b9"] = (last, v1, c1, max(pv), v0, c0)
            if v0 > 0 and v1 / v0 - 1 >= 0.5 and v1 - v0 >= 0.10 * assets["val"]: out["B9"] = (v1, v0, last, "same composition" if c1 == c0 else f"COMPOSITION DIFFERS {c1} vs {c0}")
    return out, info
if __name__ == "__main__":
    res = {}
    for k, r in C2.items():
        if r.get("numeric"): continue
        try: res[k] = my_flags(int(k))
        except Exception as ex: res[k] = ({"ERR": repr(ex)}, {})
    json.dump(res, open(os.path.join(a.R4, "work/an1_mine_all.json"), "w"), default=str)
    only_t, only_m = collections.defaultdict(list), collections.defaultdict(list)
    for k, (mf, info) in res.items():
        if mf is None: continue
        tf = {x: v for x, v in C2[k]["flags"].items() if x.startswith("B")}
        for x in tf:
            if x not in mf: only_t[x].append((C2[k]["name"], (C2[k].get("tickers") or [None])[0], tf[x], info))
        for x in mf:
            if x not in tf: only_m[x].append((C2[k]["name"], (C2[k].get("tickers") or [None])[0], mf[x], info))
    print("ERR:", [(k, v[0]) for k, v in res.items() if v[0] and "ERR" in v[0]][:5])
    for x in ("B1", "B2", "B3", "B4", "B5", "B6", "B7", "B8", "B9"):
        nt = sum(1 for r in C2.values() if x in r["flags"]); nm = sum(1 for mf, _ in res.values() if mf and x in mf)
        print(f"\n#### {x}: theirs {nt}, mine {nm}; theirs-only {len(only_t[x])}, mine-only {len(only_m[x])}")
        for n, t, f, info in only_t[x]: print("   THEIRS ONLY", n, t, json.dumps(f), "| q_end theirs", info.get("q_end_theirs"), info.get("q_concept_theirs"), "mine", info.get("q_end_mine"), "| b9", info.get("b9") if x == "B9" else "")
        for n, t, f, info in only_m[x]: print("   MINE ONLY  ", n, t, f, "| q_end theirs", info.get("q_end_theirs"), "mine", info.get("q_end_mine"), "| b9", info.get("b9") if x == "B9" else "")
    stale = [(C2[k]["name"], i["q_end_theirs"], i["q_concept_theirs"], i["q_end_mine"], i["q_concept_mine"], sorted(C2[k]["flags"])) for k, (mf, i) in res.items() if mf is not None and i.get("q_end_theirs") and i.get("q_end_mine") and i["q_end_theirs"] < i["q_end_mine"]]
    print("\ncompanies where an1.py's revenue quarter is older than the newest available:", len(stale))
    for s in sorted(stale, key=lambda s: s[1]): print("   ", s)
    st2 = [(C2[k]["name"], i["q_end_theirs"], sorted(x for x in C2[k]["flags"] if x in ("B1", "B2", "B3", "B4"))) for k, (mf, i) in res.items() if mf is not None and i.get("q_end_theirs") and i["q_end_theirs"] < "2026-03-31" and any(x in C2[k]["flags"] for x in ("B1", "B2", "B3", "B4"))]
    print("\nB1-B4 flags in the final output that rest on a revenue quarter ending before 2026-03-31:", len(st2)); [print("   ", s) for s in st2]
