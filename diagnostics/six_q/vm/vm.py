"""VM-1 (VM_PLAN.md): company types and valuation methods. Pure functions over (point-in-time) companyfacts; no fetching.

    metrics(cf, T, sic, price, shares_override=None) -> dict      inputs of VM_PLAN section 1
    classify(m) -> (type, flags)                                   section 2
    estimates(m, bench, br) -> dict                                section 3 (G0, G1, the type method)
    benchmarks(rows) -> dict                                       phase 3 industry benchmarks (2-digit SIC)

Implementation notes (recorded in VM_RESULTS.md):
- annual series merge concepts year by year in list priority (each year: the first concept in the list that has that year), because
  issuers switch concepts (for example SalesRevenueNet -> RevenueFromContractWithCustomer... in 2018);
- the size-class revenue is deflated to 2015 dollars by dividing by (CPI at T / CPI 2015), the direction bt1.universe() uses.
  bt1.run_one multiplies instead (OPEN_DEFECTS D23); VM-1 does not copy that.
"""

import datetime as dt
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "an1"), str(SQ / "cand"), str(SQ / "uw1")]
import sixq as s1  # noqa: E402
import sixq3 as s3  # noqa: E402
import an1  # noqa: E402
import recheck_survivors as rc  # noqa: E402

NI = ["NetIncomeLoss", "ProfitLoss"]
ACQ = ["PaymentsToAcquireBusinessesNetOfCashAcquired"]
DIV = ["PaymentsOfDividendsCommonStock", "PaymentsOfDividends"]
CAPEX_TTM = [s3.CAPEX_TOTAL, "PaymentsToAcquirePropertyPlantAndEquipment"]  # VM-AM-1: the annual priority (total first)
UTIL_SIC = {4911, 4920, 4921, 4922, 4923, 4924, 4925, 4931, 4932, 4939, 4941}
G_FIN = 0.04
EXIT = 0.05


def d(x):
    return dt.date.fromisoformat(x)


# ------------------------------------------------------------------ section 1: inputs
def series(cf, cands):
    """{fy_end: value}: 10-K annual facts, each year from the first concept in list order that has it."""
    out = {}
    for c in cands:
        for e, v in s3.annual_last(cf, c).items():
            out.setdefault(e, v["val"])
    return out


def capex_series(cf, ends):
    out = {}
    for e in ends:
        _, a = s3.capex_pick(cf, e)
        if e in a:
            out[e] = a[e]["val"]
    return out


def years_back(ends, fy0, n):
    """FY0, FY-1, ... FY-(n-1) as fiscal-year ends about one year apart; None where a year is missing."""
    out, cur = [], d(fy0)
    pool = sorted(ends, reverse=True)
    for k in range(n):
        target = cur - dt.timedelta(days=round(365.25 * k))
        hit = next((e for e in pool if abs((d(e) - target).days) <= 20), None)
        out.append(hit)
    return out


def inst(g, cs):
    best = None
    for c in cs:
        for x in an1.usd(g, c):
            if not x.get("start") and (best is None or (x["end"], x["filed"]) > (best["end"], best["filed"])):
                best = x
    return best["val"] if best else None


def debt_latest(g):
    pts = {}
    for c in an1.DEBT:
        for x in an1.usd(g, c):
            if not x.get("start"):
                pts.setdefault(x["end"], {})[c] = x["val"]
    if not pts:
        return None
    v = pts[max(pts)]
    base = v["LongTermDebt"] if "LongTermDebt" in v else next((v[c] for c in s3.DEBT_NONCUR if c in v), 0) + next((v[c] for c in s3.DEBT_CUR if c in v), 0)
    return base + v.get("ShortTermBorrowings", 0) + v.get("CommercialPaper", 0)


def shares_at(cf, T):
    dei = cf["facts"].get("dei", {}).get("EntityCommonStockSharesOutstanding", {}).get("units", {}).get("shares", [])
    xs = [x for x in dei if (T - d(x["end"])).days <= 400]
    if xs:
        last = max(xs, key=lambda x: (x["filed"], x["end"]))
        same = [x for x in xs if x["accn"] == last["accn"] and x["end"] == last["end"]]
        vals = {}
        for x in same:  # several classes on one cover page: sum distinct facts
            vals[(x.get("frame"), x["val"])] = x["val"]
        return sum(vals.values()), "dei cover"
    g = cf["facts"].get("us-gaap", {})
    sh = [x for x in g.get("WeightedAverageNumberOfDilutedSharesOutstanding", {}).get("units", {}).get("shares", [])
          if x.get("start") and 80 <= (d(x["end"]) - d(x["start"])).days <= 100]
    if sh:
        return max(sh, key=lambda x: (x["end"], x["filed"]))["val"], "weighted diluted (quarter)"
    return None, None


def cagr(a, b, years):
    return None if a is None or b is None or a <= 0 or b <= 0 or years <= 0 else (a / b) ** (1 / years) - 1


def metrics(cf, T, sic, price, deflator_to_2015, br, shares_override=None):
    g = cf["facts"].get("us-gaap", {})
    rev = series(cf, s3.REV)
    if not rev:
        return {"status": "no annual revenue"}
    fy0 = max(rev)
    ends = years_back(rev, fy0, 10)
    ocf, sbc, dep = series(cf, s3.OCF), series(cf, s3.SBC), series(cf, s3.DEP)
    capex = capex_series(cf, [e for e in ends if e])
    ni, acq, divs = series(cf, NI), series(cf, ACQ), series(cf, DIV)

    def oc(e):
        return None if e is None or any(e not in s for s in (ocf, capex, sbc)) else ocf[e] - capex[e] - sbc[e]
    yrs = [{"end": e, "rev": rev.get(e) if e else None, "oc": oc(e), "ocf": ocf.get(e) if e else None, "ni": ni.get(e) if e else None,
            "acq": acq.get(e, 0) if e else None, "dep": dep.get(e) if e else None} for e in ends]
    # FX-3 D25 (QR1-AM-2's rule): stop the history at the first change of revenue concept whose value jumps outside 0.5-2x
    conc = {}
    for c in s3.REV:
        for e in s3.annual_last(cf, c):
            conc.setdefault(e, c)
    revenue_break = None
    for i in range(1, len(yrs)):
        a, b = yrs[i - 1], yrs[i]  # a is the newer year
        if a["end"] and b["end"] and a["rev"] and b["rev"] and conc.get(a["end"]) != conc.get(b["end"]) and not 0.5 <= b["rev"] / a["rev"] <= 2:
            revenue_break = {"newer": a["end"], "older": b["end"], "concepts": [conc.get(a["end"]), conc.get(b["end"])]}
            yrs = yrs[:i] + [{"end": None, "rev": None, "oc": None, "ocf": None, "ni": None, "acq": None, "dep": None} for _ in yrs[i:]]
            break
    # VM-AM-1: 12-month figures use the annual series' concept lists, and owner cash needs one common window
    t_rev = rc.ttm(g, s3.REV)[0]
    o_, c_, s_ = rc.ttm(g, s3.OCF), rc.ttm(g, CAPEX_TTM), rc.ttm(g, s3.SBC)
    same = o_[0] is not None and c_[0] is not None and s_[0] is not None and o_[2:] == c_[2:] == s_[2:]
    t_ocf, t_cx, t_sbc = o_[0], c_[0], s_[0]
    t_div = rc.ttm(g, DIV)[0]
    shares, sh_src = (shares_override, "given") if shares_override else shares_at(cf, T)
    mv = price * shares if price and shares else None
    rv = t_rev if t_rev else rev[fy0]
    size = None
    if rv and rv > 0:
        try:
            size = s1.size_class(rv / 1e6 * deflator_to_2015, br)
        except ValueError:
            size = None
    gb = gbull = None
    if size:
        dist = s1.distribution(size, br)
        gb = (1 + s1.percentile_growth(dist, 0.50)[0] / 100) * 1.025 - 1
        gbull = (1 + s1.percentile_growth(dist, 0.25)[0] / 100) * 1.025 - 1
    # equity history for banks / insurers
    eq_hist = []
    for y in yrs[:5]:
        if y["end"] is None or y["ni"] is None:
            continue
        def at(cs, e=y["end"]):
            xs = [x for c in cs for x in an1.usd(g, c) if not x.get("start") and x["end"] == e]
            return max(xs, key=lambda x: x["filed"])["val"] if xs else None
        eq = at(["StockholdersEquity"])
        if eq is None:
            continue
        gw, ia = at(["Goodwill"]) or 0, at(["IntangibleAssetsNetExcludingGoodwill"]) or 0
        eq_hist.append({"end": y["end"], "ni": y["ni"], "equity": eq, "tangible": eq - gw - ia})
    ppe = series_inst(g, "PropertyPlantAndEquipmentNet")
    return {"status": "ok", "T": T.isoformat(), "sic": sic, "fy0": fy0, "years": yrs, "revenue_break": revenue_break,
            "ttm": {"rev": t_rev, "ocf": t_ocf, "capex": t_cx, "sbc": t_sbc, "div": t_div,
                    "oc": t_ocf - t_cx - t_sbc if same else None, "window": list(o_[2:]) if same else None},
            "price": price, "shares": shares, "shares_source": sh_src, "mv": mv, "size_class": size["name"] if size else None,
            "g_base": gb, "g_bull": gbull,
            "bal": {"equity": inst(g, ["StockholdersEquity"]), "goodwill": inst(g, ["Goodwill"]) or 0,
                    "intangibles": inst(g, ["IntangibleAssetsNetExcludingGoodwill"]) or 0, "assets": inst(g, ["Assets"]),
                    "rpo": inst(g, ["RevenueRemainingPerformanceObligation"]), "leases": inst(g, ["OperatingLeaseLiability"]) or 0,
                    "debt": debt_latest(g) or 0},
            "eq_hist": eq_hist, "ppe": ppe}


def series_inst(g, concept):
    out = {}
    for x in an1.usd(g, concept):
        if not x.get("start") and x.get("form") == "10-K":
            if x["end"] not in out or x["filed"] > out[x["end"]][1]:
                out[x["end"]] = (x["val"], x["filed"])
    return {k: v[0] for k, v in out.items()}


# ------------------------------------------------------------------ section 2: types
def rev_cagr(m, k):
    y = m["years"]
    return cagr(y[0]["rev"], y[k]["rev"], k) if len(y) > k else None


def classify(m):
    sic = int(m["sic"] or 0)
    flags = []
    if 6020 <= sic <= 6099:
        return "BANK", flags
    if 6300 <= sic <= 6411:
        return "INSURER", flags
    if sic == 6798:
        return "REIT", flags
    if 6000 <= sic <= 6999:
        return "OTHER_FINANCIAL", flags
    y = m["years"]
    o3 = [x["ocf"] for x in y[:3]]
    a3 = [x["acq"] for x in y[:3]]
    if None not in o3 and None not in a3 and sum(o3) > 0 and sum(a3) >= 0.5 * sum(o3):
        flags.append("ACQUIRER")
    if sic in UTIL_SIC:
        return "UTILITY", flags
    if 1000 <= sic <= 1099 or 1200 <= sic <= 1299 or sic == 1311 or 1400 <= sic <= 1499 or sic == 2911:
        return "COMMODITY", flags
    t = m["ttm"]
    rev12 = t["rev"] if t["rev"] else y[0]["rev"]
    if rev12 is None or rev12 < 50e6:
        return "PRE_REVENUE", flags
    b = m["bal"]
    if b["rpo"] and b["assets"] and b["rpo"] >= 3 * rev12 and (b["debt"] + b["leases"]) >= 0.4 * b["assets"]:
        return "CONTRACTED_INFRA", flags
    c3 = rev_cagr(m, 3)
    ocm = t["oc"] / rev12 if t["oc"] is not None and rev12 else None
    if c3 is not None and c3 >= 0.20 and ocm is not None and ocm < 0.10:
        return "FAST_GROWER", flags
    revs = [x["rev"] for x in y]
    known = [r for r in revs if r is not None]
    if len(known) >= 6 and any(a is not None and b_ is not None and b_ > 0 and a / b_ - 1 <= -0.10 for a, b_ in zip(revs[:-1], revs[1:])):
        return "CYCLICAL", flags
    return "DEFAULT", flags


# ------------------------------------------------------------------ section 3: estimates
def solve_g0(oc, mv, g):
    if oc is None or mv is None or g is None or oc <= 0:
        return None
    r, st = s1.solve_r(oc, mv, g, EXIT)
    return {"r": r, "status": st}


def margins(m, n):
    out = []
    for y in m["years"][:n]:
        if y["oc"] is not None and y["rev"]:
            out.append(y["oc"] / y["rev"])
    return out


def projection_r(m, g1, g_target, m0, m_target, mv, rev0, rpo_floor=None):
    if mv is None or rev0 is None or rev0 <= 0:
        return None
    cash, r_t = [], rev0
    for t in range(1, 11):
        gt = g1 + (g_target - g1) * (t - 1) / 9
        r_t = r_t * (1 + gt)
        if rpo_floor and t <= 5:
            r_t = max(r_t, rpo_floor)
        mt = m0 + (m_target - m0) * t / 10
        cash.append(r_t * mt)

    def pv(r):
        return sum(c / (1 + r) ** (i + 1) for i, c in enumerate(cash)) + (cash[-1] / EXIT) / (1 + r) ** 10
    lo, hi = -0.5, 1.0
    if pv(hi) >= mv:
        return {"r": hi, "status": "at_or_above_bound"}
    if pv(lo) <= mv:
        return {"r": lo, "status": "at_or_below_bound"}
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if pv(mid) > mv else (lo, mid)
    return {"r": (lo + hi) / 2, "status": "solved"}


def estimates(m, typ, flags, bench):
    t, mv, gb = m["ttm"], m["mv"], m["g_base"]
    rev12 = t["rev"] if t["rev"] else m["years"][0]["rev"]
    ind = (bench or {}).get("by_sic2", {}).get(str(int(m["sic"] or 0) // 100), {})
    g_ind = ind.get("g_ind", (bench or {}).get("universe", {}).get("g_ind"))
    m_ind = ind.get("m_ind", (bench or {}).get("universe", {}).get("m_ind"))
    out = {"G0": solve_g0(t["oc"], mv, gb), "G1": solve_g0(t["oc"], mv, g_ind), "type": typ, "flags": flags, "method": None, "est": None,
           "inputs": {"g_base": gb, "g_ind": g_ind, "m_ind": m_ind}}
    if mv is None:
        return out
    oc_star, method = None, None
    if typ in ("DEFAULT", "CYCLICAL", "COMMODITY"):
        if typ == "DEFAULT":
            ms = margins(m, 3)
            oc_star, method = ((statistics.mean(ms) * rev12, "VM-D") if len(ms) == 3 and rev12 else (t["oc"], "VM-D (12-month fallback)"))
        else:
            need = 6 if typ == "CYCLICAL" else 8
            ms = margins(m, 10)
            if len(ms) >= need and rev12:
                oc_star, method = statistics.median(ms) * rev12, "VM-Y" if typ == "CYCLICAL" else "VM-K"
            else:
                ms3 = margins(m, 3)
                oc_star, method = ((statistics.mean(ms3) * rev12, "VM-D (too few years)") if len(ms3) == 3 and rev12 else (t["oc"], "VM-D (12-month fallback)"))
        if "ACQUIRER" in flags and oc_star is not None:
            a3 = [y["acq"] for y in m["years"][:3] if y["acq"] is not None]
            if a3:
                oc_star -= statistics.mean(a3)
                method += " + VM-A"
        out.update({"method": method, "oc_star": oc_star, "est": solve_g0(oc_star, mv, gb)})
    elif typ in ("FAST_GROWER", "CONTRACTED_INFRA"):
        c3 = rev_cagr(m, 3)
        g1 = min(c3, 0.5) if c3 is not None else (gb or 0)
        gt = g_ind if g_ind is not None else gb
        m0 = t["oc"] / rev12 if t["oc"] is not None and rev12 else None
        if m0 is not None and gt is not None and m_ind is not None:
            floor = m["bal"]["rpo"] / 5 if typ == "CONTRACTED_INFRA" and m["bal"]["rpo"] else None
            out.update({"method": "VM-T" if floor else "VM-F", "est": projection_r(m, g1, gt, m0, m_ind, mv, rev12, floor)})
    elif typ == "UTILITY":
        p = m["ppe"]
        e0 = max(p) if p else None
        g_rb = None
        for k in (5, 3):
            ek = next((e for e in p if e0 and abs((d(e0) - d(e)).days - 365.25 * k) <= 20), None)
            if ek:
                g_rb = cagr(p[e0], p[ek], k)
                break
        if t["div"] is not None and g_rb is not None:
            out.update({"method": "VM-U", "est": {"r": t["div"] / mv + min(max(g_rb, 0), 0.10), "status": "formula"}})
    elif typ in ("BANK", "INSURER"):
        h = m["eq_hist"]
        key = "tangible" if typ == "BANK" else "equity"
        rs = [x["ni"] / x[key] for x in h if x[key] and x[key] > 0]
        bv = h[0][key] if h else None
        if len(rs) >= 3 and bv and bv > 0:
            roe = statistics.mean(rs)
            out.update({"method": "VM-B" if typ == "BANK" else "VM-I", "est": {"r": G_FIN + (roe - G_FIN) * bv / mv, "status": "formula"}, "roe": roe})
    elif typ == "REIT":
        if t["ocf"] is not None:
            c3 = rev_cagr(m, 3)
            g = min(max(c3 or 0, 0), 0.05)
            out.update({"method": "VM-R", "est": {"r": (t["ocf"] - (t["sbc"] or 0)) / mv + g, "status": "formula"}})
    return out


# ------------------------------------------------------------------ phase 3: industry benchmarks
def benchmarks(ms):
    """ms: metrics dicts (one date). Non-financial, revenue >= $50M. 2-digit SIC with >= 5 companies; else universe medians."""
    rows = []
    for m in ms:
        if m.get("status") != "ok":
            continue
        sic = int(m["sic"] or 0)
        rev12 = m["ttm"]["rev"] or m["years"][0]["rev"]
        if 6000 <= sic <= 6999 or not rev12 or rev12 < 50e6:
            continue
        y = m["years"]
        c5 = cagr(y[0]["rev"], y[5]["rev"], 5) if len(y) > 5 else None
        c3 = rev_cagr(m, 3)
        mature_m = (y[0]["oc"] / y[0]["rev"]) if (c3 is not None and c3 < 0.10 and y[0]["oc"] is not None and y[0]["oc"] > 0 and y[0]["rev"]) else None
        rows.append((str(sic // 100), c5, mature_m))
    def med(xs):
        xs = [x for x in xs if x is not None]
        return statistics.median(xs) if xs else None
    out = {"universe": {"g_ind": med([r[1] for r in rows]), "m_ind": med([r[2] for r in rows]), "n": len(rows)}, "by_sic2": {}}
    for s2 in sorted({r[0] for r in rows}):
        gs = [r[1] for r in rows if r[0] == s2 and r[1] is not None]
        ms_ = [r[2] for r in rows if r[0] == s2 and r[2] is not None]
        e = {}
        if len(gs) >= 5:
            e["g_ind"], e["n_g"] = statistics.median(gs), len(gs)
        if len(ms_) >= 5:
            e["m_ind"], e["n_m"] = statistics.median(ms_), len(ms_)
        if e:
            out["by_sic2"][s2] = e
    return out
