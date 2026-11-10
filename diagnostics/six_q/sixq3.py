"""SQ-3 six-question check on the AI set (rules: SQ3_RULES.md, frozen before new data).

Reuses SQ-1 helpers (sixq.py, unchanged). Writes sixq3_output.json and SIXQ3_RESULTS.md.
Price side only; never a VALIDATED_ASYMMETRY classification. SHADOW_ONLY; alphabetical; no score.

    python3 -I diagnostics/six_q/sixq3.py
"""

from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sixq as s1  # noqa: E402

HERE = s1.HERE
OUT = HERE / "sixq3_output.json"
RESULTS = HERE / "SIXQ3_RESULTS.md"
YTD3 = ((80, 100), (160, 190), (245, 280))
REV = ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues",
       "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet"]
OCF = ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"]
SBC = ["ShareBasedCompensation", "AllocatedShareBasedCompensationExpense",
       "AdjustmentsToAdditionalPaidInCapitalSharebasedCompensationRequisiteServicePeriodRecognitionValue"]  # last: SQ3-AM-4
DEP = ["DepreciationDepletionAndAmortization", "DepreciationAndAmortization", "DepreciationAmortizationAndAccretionNet", "Depreciation"]
CAPEX_TOTAL = "PaymentsToAcquireProductiveAssets"
CAPEX_PARTS = ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireOtherPropertyPlantAndEquipment",
               "PaymentsToAcquireOtherProductiveAssets"]
GP, COGS, OPINC = ["GrossProfit"], ["CostOfRevenue", "CostOfGoodsAndServicesSold"], ["OperatingIncomeLoss"]
INT_EXP = ["InterestExpense", "InterestExpenseNonoperating", "InterestExpenseDebt"]
INT_ANY = ["InterestExpense", "InterestExpenseDebt", "InterestExpenseNonoperating", "InterestPaidNet"]
DEBT_NONCUR = ["LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations", "LongTermNotesPayable", "SeniorLongTermNotes",
               "UnsecuredLongTermDebt", "SecuredLongTermDebt", "LongTermLineOfCredit", "ConvertibleLongTermNotesPayable",
               "LongTermNotesAndLoans"]  # last: SQ3-AM-2
DEBT_CUR = ["LongTermDebtCurrent", "DebtCurrent", "LongTermDebtAndCapitalLeaseObligationsCurrent", "NotesPayableCurrent"]
CONV_NONCUR = ["ConvertibleDebtNoncurrent", "ConvertibleNotesPayable", "ConvertibleLongTermNotesPayable"]
CONV_CUR = ["ConvertibleDebtCurrent", "ConvertibleNotesPayableCurrent"]
SEC_CUR = ["MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent", "ShortTermInvestments"]
SPLIT = ["StockholdersEquityNoteStockSplitConversionRatio1", "StockholdersEquityNoteStockSplitConversionRatio"]
r4 = s1.r4


def d(s: str) -> dt.date:
    return dt.date.fromisoformat(s)


# ------------------------------------------------------------- series (one concept per item; as last reported)
def annual_last(cf: dict, concept: str, unit: str = "USD") -> dict[str, dict]:
    res: dict[str, dict] = {}
    for f in s1.unit_facts(cf, concept, unit):
        n = s1.days(f)
        if f.get("form") != "10-K" or n is None or not 350 <= n <= 380:
            continue
        if f["end"] not in res or (f["filed"], f["accn"]) > (res[f["end"]]["filed"], res[f["end"]]["accn"]):
            res[f["end"]] = {"val": f["val"], "filed": f["filed"], "accn": f["accn"], "concept": concept}
    return res


def pick(cf: dict, cands: list[str], fy0_end: str, unit: str = "USD") -> tuple[str | None, dict]:
    for c in cands:
        a = annual_last(cf, c, unit)
        if fy0_end in a:
            return c, a
    return None, {}


def ytd_one(cf: dict, concept: str, accn: str, cur_end: str) -> dict | None:
    ce = d(cur_end)
    fs = [f for f in s1.unit_facts(cf, concept, "USD") if f["accn"] == accn and s1.days(f) is not None]
    for lo, hi in reversed(YTD3):
        cur = [f for f in fs if f["end"] == cur_end and lo <= s1.days(f) <= hi]
        prior = [f for f in fs if lo <= s1.days(f) <= hi and 355 <= (ce - d(f["end"])).days <= 375]
        if cur and prior:
            return {"cur": cur[0]["val"], "prior": prior[0]["val"], "days": s1.days(cur[0])}
    return None


def capex_pick(cf: dict, fy0_end: str) -> tuple[list[str], dict]:
    a = annual_last(cf, CAPEX_TOTAL)
    if fy0_end in a:
        return [CAPEX_TOTAL], a
    parts = [c for c in CAPEX_PARTS if fy0_end in annual_last(cf, c)]
    if not parts:
        return [], {}
    ser = [annual_last(cf, c) for c in parts]
    ends = set.intersection(*[set(x) for x in ser])
    return parts, {e: {"val": sum(x[e]["val"] for x in ser), "filed": max(x[e]["filed"] for x in ser), "concept": "+".join(parts)} for e in ends}


def ytd_multi(cf: dict, concepts: list[str], accn: str, cur_end: str) -> dict | None:
    ps = [ytd_one(cf, c, accn, cur_end) for c in concepts]
    if not ps or any(p is None for p in ps):
        return None
    return {"cur": sum(p["cur"] for p in ps), "prior": sum(p["prior"] for p in ps), "days": ps[0]["days"]}


# ------------------------------------------------------------- splits (F1/F2)
def split_events(cf: dict) -> list[tuple[str, float]]:
    # SQ3-AM-3: ratios above 100 are treated as tagging errors (KLAC tags 10000 and 10 for one split)
    fs = sorted({(f["end"], f["val"]) for c in SPLIT for f in s1.unit_facts(cf, c, "pure") if f.get("val") and 1 < f["val"] <= 100})
    ev: list[tuple[str, float]] = []
    for end, ratio in fs:
        if ev and ev[-1][1] == ratio and (d(end) - d(ev[-1][0])).days <= 90:
            ev[-1] = (end, ratio)
        else:
            ev.append((end, ratio))
    return ev


def adj_factor(filed: str, events: list[tuple[str, float]]) -> float:
    f = 1.0
    for when, ratio in events:
        if filed < when:
            f *= ratio
    return f


# ------------------------------------------------------------- cyclical test (F3)
def cyclical(revs_newest_first: list[float | None]) -> tuple[bool | None, list[str]]:
    r = list(reversed(revs_newest_first))  # oldest first
    if sum(x is not None for x in r) < 3:
        return None, ["insufficient history"]
    why = []
    for i in range(1, len(r)):
        a, b = r[i - 1], r[i]
        if a and b is not None and a > 0 and b / a - 1 <= -0.10:
            later = [x for x in r[i + 1:] if x is not None]
            if any(x >= a for x in later):
                why.append(f"fell {100 * (1 - b / a):.1f}% then recovered")
    return bool(why), why


# ------------------------------------------------------------- price (rule replacing B-4)
def completed_close(chart: dict, fetch_utc: dt.datetime) -> tuple[str, float] | None:
    res = chart["chart"]["result"][0]
    ny = fetch_utc.astimezone(s1.NY)
    best = None
    for ts, c in zip(res.get("timestamp") or [], res["indicators"]["quote"][0].get("close") or []):
        day = dt.datetime.fromtimestamp(ts, tz=dt.timezone.utc).astimezone(s1.NY).date()
        done = day < ny.date() or (day == ny.date() and (ny.hour, ny.minute) >= (16, 30))
        if c is not None and done and (best is None or day > best[0]):
            best = (day, float(c))
    return (best[0].isoformat(), best[1]) if best else None


# ------------------------------------------------------------- labels
def q1_label(share):
    return ("Price needs common growth" if share >= 0.25 else "Price needs above-average growth" if share >= 0.05
            else "Price needs rare growth" if share >= 0.01 else "Price needs exceptional growth")


def q6_label(r):
    return "Beats 10% if it does well" if r >= 0.10 else "Index-like if it does well" if r >= 0.07 else "Below index if it does well"


# ------------------------------------------------------------- one company
def compute3(ticker: str, sub: dict, cf: dict, price, deflator: float, br: dict, run_date: dt.date) -> dict:
    out = {"ticker": ticker, "name": sub.get("name"), "sic": sub.get("sicDescription")}
    sic = int(sub.get("sic") or 0)
    if sic == 6798 or 6000 <= sic <= 6999:
        out["status"] = "NOT_CHECKED: REIT or financial (SIC %d)" % sic
        return out
    r = sub["filings"]["recent"]
    rows = s1.recent_filings(sub)
    k10 = s1.latest(rows, ("10-K",))
    if k10:
        i = r["accessionNumber"].index(k10["accessionNumber"])
        if not r.get("isXBRL", [1] * len(r["accessionNumber"]))[i]:
            out["status"] = "NOT_CHECKED: latest 10-K has no machine-readable data"
            return out
    ok, reason, k10 = s1.accounting_gate(sub, cf, run_date)
    if not ok:
        out["status"] = reason
        return out
    flags: list[str] = []
    fy0 = k10["reportDate"]
    q10 = s1.latest(rows, ("10-Q",))
    use_q = q10 is not None and q10["reportDate"] > fy0
    pk = {}
    for name, cands in (("REV", REV), ("OCF", OCF), ("SBC", SBC), ("DEP", DEP), ("GP", GP), ("COGS", COGS), ("OPINC", OPINC)):
        pk[name] = pick(cf, cands, fy0)
    cap_parts, cap_ann = capex_pick(cf, fy0)
    pk["CAPEX"] = ("+".join(cap_parts) if cap_parts else None, cap_ann)
    missing = [k for k in ("REV", "OCF", "CAPEX", "SBC") if pk[k][0] is None]
    if missing:
        out["status"] = "NOT_EVALUABLE: missing FY0 " + ", ".join(missing)
        return out
    concepts = {k: v[0] for k, v in pk.items()}
    ttm, basis = {}, "FY0"
    if use_q:
        acc, end = q10["accessionNumber"], q10["reportDate"]
        pairs = {k: ytd_one(cf, pk[k][0], acc, end) for k in ("REV", "OCF", "SBC")}
        pairs["CAPEX"] = ytd_multi(cf, cap_parts, acc, end)
        if all(pairs.values()):
            basis = f"TTM to {end}"
            ttm = {k: pk[k][1][fy0]["val"] + p["cur"] - p["prior"] for k, p in pairs.items()}
        else:
            flags.append("ttm_basis: FY0 (YTD missing for " + ", ".join(k for k, p in pairs.items() if not p) + ")")
    if basis == "FY0":
        ttm = {k: pk[k][1][fy0]["val"] for k in ("REV", "OCF", "SBC", "CAPEX")}
    dep = None
    if pk["DEP"][0]:
        dep = pk["DEP"][1][fy0]["val"]
        if basis != "FY0":
            p = ytd_one(cf, pk["DEP"][0], q10["accessionNumber"], q10["reportDate"])
            if p:
                dep = dep + p["cur"] - p["prior"]
            else:
                flags.append("D&A: FY0 annual")
    else:
        flags.append("no D&A tag: upkeep basis = strict")
    bs_acc, bs_end = (q10["accessionNumber"], q10["reportDate"]) if use_q else (k10["accessionNumber"], fy0)
    dil = s1.quarter_value(cf, s1.CONCEPTS["DIL"], bs_acc, bs_end, "shares") if basis != "FY0" else None
    dil_ann = annual_last(cf, "WeightedAverageNumberOfDilutedSharesOutstanding", "shares")
    if dil is None:
        dil = dil_ann.get(fy0)
    if dil is None or dil["val"] <= 0:
        out["status"] = "NOT_EVALUABLE: diluted shares missing"
        return out
    if dil["val"] < 100_000:
        import sixq2
        cs = sixq2.cover_shares(cf, bs_acc)
        if cs is None:
            out["status"] = "NOT_EVALUABLE: implausible share count"
            return out
        flags.append("shares: cover page (basic)")
        dil = cs
    shares = dil["val"]
    rev = ttm["REV"]
    if rev <= 0:
        out["status"] = "NOT_EVALUABLE: revenue not positive"
        return out
    mv = price[1] * shares
    oc = {"strict": ttm["OCF"] - ttm["CAPEX"] - ttm["SBC"],
          "upkeep": ttm["OCF"] - (ttm["CAPEX"] if dep is None else min(ttm["CAPEX"], dep)) - ttm["SBC"]}

    # Split-adjusted history
    ev = split_events(cf)
    hist_ends = s1.history_ends(pk["OCF"][1], fy0, 4)
    per_share = {"strict": [], "upkeep": []}
    adj_sh = {}
    for e in hist_ends:
        if e is None or e not in dil_ann:
            continue
        sh = dil_ann[e]["val"] * adj_factor(dil_ann[e]["filed"], ev)
        if sh < 100_000:
            continue
        adj_sh[e] = sh
        o, c, sb = pk["OCF"][1].get(e), cap_ann.get(e), pk["SBC"][1].get(e)
        if not (o and c and sb):
            continue
        dd = pk["DEP"][1].get(e) if pk["DEP"][0] else None
        per_share["strict"].append((e, (o["val"] - c["val"] - sb["val"]) / sh))
        per_share["upkeep"].append((e, (o["val"] - (c["val"] if dd is None else min(c["val"], dd["val"])) - sb["val"]) / sh))
    se = sorted(adj_sh)
    jumps = [f"{a[:4]}→{b[:4]} {100 * (adj_sh[b] / adj_sh[a] - 1):+.0f}%" for a, b in zip(se, se[1:]) if abs(adj_sh[b] / adj_sh[a] - 1) > 0.5]
    if jumps:
        flags.append("unexplained share change: " + "; ".join(jumps))
    rev_hist = [pk["REV"][1][e]["val"] if e and e in pk["REV"][1] else None for e in s1.history_ends(pk["REV"][1], fy0, 5)]
    cyc, cyc_why = cyclical(rev_hist)
    used = dict(oc)
    used_basis = "TTM"
    if cyc:
        if not jumps and len(per_share["upkeep"]) >= 4:
            used = {b: sum(v for _, v in per_share[b]) / len(per_share[b]) * shares for b in oc}
            used_basis = f"through-cycle mean of {len(per_share['upkeep'])} years"
        else:
            flags.append("cyclical, but history insufficient or unexplained share change: TTM used")

    br_rng = s1.size_class(rev / 1e6 * deflator, br)
    dist = s1.distribution(br_rng, br)
    p25, _ = s1.percentile_growth(dist, 0.25)
    g75 = (1 + p25 / 100) * (1 + s1.INFLATION) - 1
    q1, q6 = {}, {}
    for b, o in used.items():
        if o <= 0:
            q1[b] = {"label": "Can't be priced on today's cash"}
            q6[b] = {"label": "Can't be priced on today's cash"}
            continue
        g, gs = s1.solve_g(o, mv, s1.R_BASE, s1.Y_BASE)
        share, ub = s1.tail(dist, ((1 + g) / (1 + s1.INFLATION) - 1) * 100)
        rr, _ = s1.solve_r(o, mv, g75, s1.Y_BASE)
        q1[b] = {"label": q1_label(share), "growth_needed": r4(g), "status": gs, "share_of_size_class": r4(share), "upper_bound": ub}
        q6[b] = {"label": q6_label(rr), "return_if_upper_quartile": r4(rr)}

    # Q2 (upkeep basis per split-adjusted share; SQ-2 carry-over)
    ps = sorted(per_share["upkeep"])
    if used["upkeep"] <= 0:
        q2 = "Negative"
    elif jumps or len(ps) < 4:
        q2 = "Insufficient history"
    else:
        (e0, v0), (e1, v1) = ps[0], ps[-1]
        yrs = max(1, round((d(e1) - d(e0)).days / 365))
        sc = (adj_sh[e1] / adj_sh[e0]) ** (1 / yrs) - 1
        q2 = "Diluting" if sc > 0.02 else "Shrinking" if v1 < v0 else "Growing"

    # Q3 margins (persistence only)
    gm, om = [], []
    for e in s1.history_ends(pk["REV"][1], fy0, 4):
        if not e or e not in pk["REV"][1] or pk["REV"][1][e]["val"] <= 0:
            continue
        rv = pk["REV"][1][e]["val"]
        if pk["GP"][0] and e in pk["GP"][1]:
            gm.append(pk["GP"][1][e]["val"] / rv)
        elif pk["COGS"][0] and e in pk["COGS"][1]:
            gm.append(1 - pk["COGS"][1][e]["val"] / rv)
        if pk["OPINC"][0] and e in pk["OPINC"][1]:
            om.append(pk["OPINC"][1][e]["val"] / rv)
    q3 = "Insufficient history" if len(om) < 3 else ("Steady margins" if all(x > 0 for x in om) and (len(gm) < 3 or max(gm) - min(gm) <= 0.05) else "Variable margins")

    # Q4 survival
    inst = lambda cs: next((x for x in (s1.instant(cf, [c], bs_acc, bs_end) for c in cs) if x), None)  # noqa: E731
    cash = inst(["CashAndCashEquivalentsAtCarryingValue"])
    if cash is None:
        cash = inst(["CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"])
        if cash:
            flags.append("cash includes restricted cash")
    sec = inst(SEC_CUR)
    if sec is None:
        sec = inst(["AvailableForSaleSecuritiesDebtSecurities"])
        if sec:
            flags.append("securities: total AFS (may include non-current)")
    parts = {}
    t = inst(["LongTermDebt"])
    if t:
        parts["long_term"] = t
    else:
        nc = inst(DEBT_NONCUR)
        if nc:
            parts["noncurrent"] = nc
            cu = inst(DEBT_CUR)
            if cu:
                parts["current"] = cu
        else:
            cn = inst(CONV_NONCUR)
            if cn:
                parts["conv"] = cn
                cc = inst(CONV_CUR)
                if cc:
                    parts["conv_cur"] = cc
    for k, c in (("stb", "ShortTermBorrowings"), ("cp", "CommercialPaper")):
        x = inst([c])
        if x:
            parts[k] = x
    debt_basis = "tagged"
    if parts:
        debt = sum(p["val"] for p in parts.values())
    else:
        debtlike = [c for c, v in cf.get("facts", {}).get("us-gaap", {}).items()
                    if re.search(r"(Debt|Notes|Borrowing|LineOfCredit)", c) and not re.search(r"(FairValue|Fee|Cost|Interest|Proceeds|Repayment|Payment|Rate|Maturit|Covenant|Percentage|Instrument|Securities|AvailableForSale|Capacity|Maximum|Remaining|Unused|Available|Receivable)", c)  # SQ3-AM-1
                    and any(f["accn"] == bs_acc and f["end"] == bs_end and "start" not in f and f["val"] > 0 for f in v.get("units", {}).get("USD", []))]
        int_pos = any((annual_last(cf, c).get(fy0) or {}).get("val", 0) > 0 for c in INT_ANY)
        if not debtlike and not int_pos:
            debt, debt_basis = 0.0, "no debt evident (no debt-like balance, no interest)"
        else:
            debt, debt_basis = None, "debt-like balance or interest present but no usable debt concept: " + ", ".join(debtlike[:3])
    # interest cover (TTM operating income / TTM interest expense)
    cover = None
    oi_c = pk["OPINC"][0]
    ie_c, ie_a = pick(cf, INT_EXP, fy0)
    if oi_c and ie_c:
        oi, ie = pk["OPINC"][1][fy0]["val"], ie_a[fy0]["val"]
        if basis != "FY0":
            p1, p2 = ytd_one(cf, oi_c, q10["accessionNumber"], q10["reportDate"]), ytd_one(cf, ie_c, q10["accessionNumber"], q10["reportDate"])
            if p1 and p2:
                oi, ie = oi + p1["cur"] - p1["prior"], ie + p2["cur"] - p2["prior"]
        cover = oi / ie if ie > 0 else None
    if cash is None or debt is None:
        q4 = {"label": "Unknown", "why": "cash not tagged" if cash is None else debt_basis}
    else:
        net = cash["val"] + (sec["val"] if sec else 0) - debt
        ou = used["upkeep"]
        if ou > 0:
            lab = "Net cash" if net >= 0 else ("Manageable debt" if -net <= 3 * ou and (cover is None or cover >= 3) else "Heavy debt")
        else:
            lab = "Cash cushion, no cash generation" if net >= 0 else "Debt and no cash generation"
        q4 = {"label": lab, "net_cash_usd_m": r4(net / 1e6), "debt_usd_m": r4(debt / 1e6), "debt_basis": debt_basis,
              "interest_cover": r4(cover)}

    out.update({
        "status": "included", "flags": flags, "basis": basis, "fy0_end": fy0, "concepts": concepts,
        "price": {"session": price[0], "close": round(price[1], 2)}, "shares_m": r4(shares / 1e6),
        "market_value_usd_b": r4(mv / 1e9), "ttm_usd_m": {k: r4(v / 1e6) for k, v in ttm.items()},
        "dep_ttm_usd_m": r4(dep / 1e6) if dep is not None else None,
        "owner_cash_usd_m": {b: r4(v / 1e6) for b, v in used.items()}, "owner_cash_basis": used_basis,
        "owner_cash_ttm_usd_m": {b: r4(v / 1e6) for b, v in oc.items()},
        "split_events": ev, "cyclical": {"flag": cyc, "why": cyc_why}, "size_class": br_rng["name"],
        "Q1": q1, "Q2": q2, "Q3": q3, "Q4": q4, "Q5": "Yours", "Q6": q6,
    })
    out["not_screened_out"] = (all(q1[b].get("label") == "Price needs common growth" for b in q1)
                                and all(q6[b].get("label") == "Beats 10% if it does well" for b in q6)
                                and q2 == "Growing" and q4.get("label") in ("Net cash", "Manageable debt"))
    return out


# ------------------------------------------------------------- run
def ai_set() -> dict[str, str]:
    u = json.loads((HERE / "ai_universe.json").read_text())
    return {t: g for part in ("from_brief_universe", "added") for g, ts in u[part].items() for t in ts}


def intraday_price(chart: dict) -> tuple[str, float] | None:
    """SQ3-AM-5: the provider's latest price and its time (meta.regularMarketPrice / regularMarketTime)."""
    m = chart["chart"]["result"][0].get("meta", {})
    if m.get("regularMarketPrice") is None or m.get("regularMarketTime") is None:
        return None
    t = dt.datetime.fromtimestamp(m["regularMarketTime"], dt.timezone.utc).astimezone(s1.NY)
    return (t.strftime("%Y-%m-%d %H:%M New York"), float(m["regularMarketPrice"]))


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else "close"
    global OUT, RESULTS
    if mode == "intraday":
        OUT, RESULTS = HERE / "sixq3_intraday_output.json", HERE / "SIXQ3_INTRADAY_RESULTS.md"
    br = s1.base_rates()
    cmap = s1.cik_map(json.loads(s1.load_verified("data/six_q/raw/sec/company_tickers.json")))
    run_date = dt.date(2026, 11, 10)
    cpi = s1.bls_deflator(s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_2015.json"),
                          s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_latest.json"))
    groups = ai_set()
    rows = {}
    for t in sorted(groups):
        if t in s1.excluded():
            rows[t] = {"ticker": t, "status": "EXCLUDED"}
            continue
        cik = cmap.get(t)
        sf, cff = f"data/six_q/raw/sec/submissions/CIK{cik:010d}.json", f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"
        pf = f"data/six_q/raw/prices/{'sq3_intraday' if mode == 'intraday' else 'sq3'}/{t}.json"
        if not (s1.has_file(sf) and s1.has_file(cff)):
            rows[t] = {"ticker": t, "status": "NOT_EVALUABLE: SEC files not retrieved"}
            continue
        sub, cf = json.loads(s1.load_verified(sf)), json.loads(s1.load_verified(cff))
        if not s1.has_file(pf):
            price = None
        elif mode == "intraday":
            price = intraday_price(json.loads(s1.load_verified(pf)))
        else:
            price = completed_close(json.loads(s1.load_verified(pf)), s1.fetched_at(pf))
        if price is None:
            rows[t] = {"ticker": t, "name": sub.get("name"), "status": "NOT_EVALUABLE: price"}
            continue
        rows[t] = compute3(t, sub, cf, price, cpi["deflator_to_2015"], br, run_date)
        rows[t]["group"] = groups[t]
    for t in rows:
        rows[t].setdefault("group", groups[t])
    out = {"rules": "diagnostics/six_q/SQ3_RULES.md", "influence": "SHADOW_ONLY", "price_side_only": True, "price_mode": mode,
           "cpi": cpi, "companies": rows}
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    write_results(out)
    print(f"{len(rows)} tickers; included {sum(1 for r in rows.values() if r['status'] == 'included')}")


def write_results(out: dict) -> None:
    cs = out["companies"]
    pct = lambda x: "" if x is None else f" ({x * 100:.1f}%)"  # noqa: E731
    lines = ["# SQ-3 on the AI set: results (price side only; not a VALIDATED_ASYMMETRY classification)", "",
             "Rules `SQ3_RULES.md`. `SHADOW_ONLY`. Grouped by the author's AI category, alphabetical within each; no score, no ranking, not a buy list.", ""]
    for g in dict.fromkeys(r["group"] for r in cs.values()):
        lines += [f"## {g}", "", "| Ticker | Q1 strict | Q1 upkeep | Q6 strict | Q6 upkeep | Q2 | Q4 | Not screened out |", "|---|---|---|---|---|---|---|---|"]
        for t in sorted(t for t, r in cs.items() if r["group"] == g):
            r = cs[t]
            if r["status"] != "included":
                lines.append(f"| {t} | {r['status']} | | | | | | |")
                continue
            lines.append(f"| {t} | {r['Q1']['strict']['label']}{pct(r['Q1']['strict'].get('growth_needed'))} | {r['Q1']['upkeep']['label']}{pct(r['Q1']['upkeep'].get('growth_needed'))} | "
                         f"{r['Q6']['strict']['label']}{pct(r['Q6']['strict'].get('return_if_upper_quartile'))} | {r['Q6']['upkeep']['label']}{pct(r['Q6']['upkeep'].get('return_if_upper_quartile'))} | "
                         f"{r['Q2']} | {r['Q4']['label']} | {'yes' if r['not_screened_out'] else ''} |")
        lines.append("")
    RESULTS.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
