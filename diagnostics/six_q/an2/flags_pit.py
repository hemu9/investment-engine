"""AN-2 Part T (AN2_PLAN.md): point-in-time test of AN-1's numeric flags B1-B9 at the BT-1 dates.

Stages (run from the repository root):
  python3 -I -B diagnostics/six_q/an2/flags_pit.py repro   reproduce an1_output.json's numeric flags on current data -> an2_t_repro.json
  python3 -I -B diagnostics/six_q/an2/flags_pit.py run     flags at each BT-1 date T, outcomes -> an2_t_output.json (refuses without repro)
  python3 -I -B diagnostics/six_q/an2/flags_pit.py run --revfix   sensitivity after review 4 C1 (post-hoc, labelled) -> an2_t_output_revfix.json

Definitions are AN-1's (AN1_PLAN.md table, an1.py), re-typed here with the dates as parameters; the helper functions
(latest_instant, quarter_rev, growth, debt_total, rc.ttm, s3.split_events) are imported from the same modules AN-1 uses.
At each T:
  * facts: bt1.pit_cf(companyfacts, T), i.e. facts filed on or before T;
  * 'current' (AN1-AM-1 mirrored): every numeric flag except B6 needs its period to end on or after T - 225 days;
    B7's end is the earlier of the latest net-income and operating-cash fact ends;
  * B6: impairment period ending on or after T - 345 days (AN-1's 2025-12-01 against 2026-11-11, mirrored);
  * event flags A1-A6 are not tested (submissions files do not reach back for many filers);
  * companies: the BT-1 universe at T, SIC 6000-6999 excluded (current SIC, as AN-1 and BT-1), priced within 7 days after T.
Outcomes: BT-1's 5-year and 3-year excess total return against ^SP500TR (bt1.window_return), and BT-1's robustness cuts.
SHADOW_ONLY: evaluation of a research filter. No significance is claimed.
"""

import datetime as dt
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ / "an1"), str(SQ / "bt1"), str(SQ), str(SQ / "uw1"), str(SQ / "cand")]
import an1  # noqa: E402
import bt1  # noqa: E402
import recheck_survivors as rc  # noqa: E402
import sixq as s1  # noqa: E402
import sixq3 as s3  # noqa: E402

CURRENT_DAYS, B6_DAYS, PRICE_DAYS = 225, 345, 7
WARN = ("B1", "B2", "B5", "B7")
FLAGS = [f"B{i}" for i in range(1, 10)]
d = an1.d
usd = an1.usd


REVFIX = False  # review 4 C1 sensitivity (post-hoc, labelled): latest revenue quarter across AN-1's concepts, and B1-B4 need it current


def quarter_rev_latest(g):
    """Like an1.quarter_rev, but takes the concept whose latest quarter (with a year-ago match) is the most recent."""
    best = None
    for i, c in enumerate(an1.REV):
        xs = [x for x in usd(g, c) if x.get("start") and 80 <= (d(x["end"]) - d(x["start"])).days <= 100]
        if not xs:
            continue
        last = max(xs, key=lambda x: (x["end"], x["filed"]))
        prev = [x for x in xs if 355 <= (d(last["end"]) - d(x["end"])).days <= 375]
        if prev and (best is None or last["end"] > best["end"]):
            p = max(prev, key=lambda x: x["filed"])
            best = {"concept": c, "end": last["end"], "val": last["val"], "prev": p["val"]}
    return best


def latest_end(g, concepts):
    ends = [x["end"] for c in concepts for x in g.get(c, {}).get("units", {}).get("USD", [])]
    return max(ends) if ends else ""


def numeric_flags(cf, T):
    """AN-1 B1-B9 on companyfacts cf (already point-in-time filtered if wanted), with AM-1 'current' at T. Returns (flags, coverage)."""
    current = (T - dt.timedelta(days=CURRENT_DAYS)).isoformat()
    b6_from = (T - dt.timedelta(days=B6_DAYS)).isoformat()
    g = cf["facts"].get("us-gaap", {})
    flags, cov = {}, {}
    q = quarter_rev_latest(g) if REVFIX else an1.quarter_rev(g)
    ann_rev = q["val"] * 4 if q else None
    rg = an1.growth(q["val"], q["prev"]) if q else None
    assets = an1.latest_instant(g, ["Assets"])
    for k, cs in (("B1", ["InventoryNet", "InventoryGross"]), ("B2", ["AccountsReceivableNetCurrent", "ReceivablesNetCurrent"])):
        x = an1.latest_instant(g, cs)
        cov[k] = bool(x and q)
        if x and q and rg is not None and ann_rev and ann_rev > 0:
            ig = an1.growth(x["val"], x["prev"])
            if ig is not None and ig - rg >= 0.30 and x["val"] >= 0.05 * ann_rev:
                flags[k] = {"growth": round(ig, 3), "revenue_growth": round(rg, 3), "value_usd_m": round(x["val"] / 1e6, 1), "end": x["end"], "concept": x["concept"]}
    x = an1.latest_instant(g, ["ContractWithCustomerLiabilityCurrent", "ContractWithCustomerLiability"])
    cov["B3"] = bool(x and ann_rev)
    if x and ann_rev and ann_rev > 0 and abs(x["val"] - x["prev"]) >= 0.10 * ann_rev:
        flags["B3"] = {"change_usd_m": round((x["val"] - x["prev"]) / 1e6, 1), "share_of_annual_revenue": round((x["val"] - x["prev"]) / ann_rev, 3), "end": x["end"], "concept": x["concept"]}
    x = an1.latest_instant(g, ["RevenueRemainingPerformanceObligation"])
    cov["B4"] = bool(x and ann_rev)
    if x and ann_rev and x["val"] >= 0.10 * ann_rev and x["prev"] > 0:
        ch = x["val"] / x["prev"] - 1
        if ch >= 0.50 or ch <= -0.25:
            flags["B4"] = {"change": round(ch, 3), "rpo_usd_m": round(x["val"] / 1e6, 1), "prev_usd_m": round(x["prev"] / 1e6, 1), "end": x["end"]}
    c = an1.latest_instant(g, ["CashAndCashEquivalentsAtCarryingValue"])
    sti = an1.latest_instant(g, ["ShortTermInvestments", "MarketableSecuritiesCurrent"])
    cov["B5"] = bool(c and assets)
    if c and assets:
        now = c["val"] + (sti["val"] if sti and sti["end"] == c["end"] else 0)
        was = c["prev"] + (sti["prev"] if sti and sti["end"] == c["end"] else 0)
        if was > 0 and now <= 0.5 * was and (was - now) >= 0.05 * assets["val"]:
            flags["B5"] = {"cash_now_usd_m": round(now / 1e6, 1), "cash_year_ago_usd_m": round(was / 1e6, 1), "end": c["end"]}
    gw = an1.latest_instant(g, ["Goodwill"])
    imp = [x for x in usd(g, "GoodwillImpairmentLoss") if x.get("start") and x["end"] >= b6_from and x["val"] > 0]
    cov["B6"] = bool(gw)
    if gw and imp:
        m = max(imp, key=lambda x: x["val"])
        base = gw["val"] + m["val"]
        if base > 0 and m["val"] >= 0.05 * base:
            flags["B6"] = {"impairment_usd_m": round(m["val"] / 1e6, 1), "period": [m["start"], m["end"]], "goodwill_after_usd_m": round(gw["val"] / 1e6, 1)}
    ni, _, _, _ = rc.ttm(g, ["NetIncomeLoss", "ProfitLoss"])
    ocf, _, _, _ = rc.ttm(g, ["NetCashProvidedByUsedInOperatingActivities"])
    cov["B7"] = bool(ni is not None and ocf is not None and assets)
    if ni is not None and ocf is not None and assets and assets["val"] > 0 and (ni - ocf) / assets["val"] >= 0.10:
        flags["B7"] = {"net_income_usd_m": round(ni / 1e6, 1), "ocf_usd_m": round(ocf / 1e6, 1), "accruals_to_assets": round((ni - ocf) / assets["val"], 3),
                       "end": min(latest_end(g, ["NetIncomeLoss", "ProfitLoss"]), latest_end(g, ["NetCashProvidedByUsedInOperatingActivities"]))}
    sh = [x for x in usd(g, "WeightedAverageNumberOfDilutedSharesOutstanding", "shares") if x.get("start") and 80 <= (d(x["end"]) - d(x["start"])).days <= 100]
    cov["B8"] = bool(sh)
    if sh:
        last = max(sh, key=lambda x: (x["end"], x["filed"]))
        prev = [x for x in sh if 355 <= (d(last["end"]) - d(x["end"])).days <= 375]
        splits = s3.split_events(cf)
        if prev and not any(prev[0]["end"] <= e <= last["end"] for e, _ in splits):
            p = max(prev, key=lambda x: x["filed"])
            if p["val"] > 0 and last["val"] / p["val"] - 1 >= 0.10:
                flags["B8"] = {"shares_m": round(last["val"] / 1e6, 1), "year_ago_m": round(p["val"] / 1e6, 1), "end": last["end"]}
    dt_ = an1.debt_total(g)
    cov["B9"] = bool(dt_ and assets)
    if dt_ and assets and dt_["prev"] > 0 and dt_["val"] / dt_["prev"] - 1 >= 0.50 and (dt_["val"] - dt_["prev"]) >= 0.10 * assets["val"]:
        flags["B9"] = {"debt_usd_m": round(dt_["val"] / 1e6, 1), "year_ago_usd_m": round(dt_["prev"] / 1e6, 1), "end": dt_["end"]}
    if REVFIX and q:
        for k in ("B1", "B2", "B3", "B4"):
            if k in flags:
                flags[k]["end"] = min(flags[k]["end"], q["end"])
    stale = {k: flags.pop(k) for k in [k for k in flags if k != "B6" and (flags[k].get("end") or "") < current]}
    return flags, cov, stale


def load_cf(cik):
    return json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"))


def sic_of(cik):
    lf = f"data/six_q/raw/sec/submissions/CIK{cik:010d}.json"
    return int(json.loads(s1.load_verified(lf)).get("sic") or 0) if s1.has_file(lf) else None


def repro():
    A = json.loads((SQ / "an1" / "an1_output.json").read_text())["companies"]
    T = dt.date(2026, 11, 11)
    diffs, n = [], 0
    for k, r in sorted(A.items(), key=lambda kv: int(kv[0])):
        if "numeric" in r or "error" in r:
            continue
        n += 1
        cf = load_cf(int(k))
        want = {f: v for f, v in (r.get("flags") or {}).items() if f.startswith("B")}
        for label, src in (("no filter", cf), ("pit_cf(T)", bt1.pit_cf(cf, T))):
            got, _, _ = numeric_flags(src, T)
            if sorted(got) != sorted(want):
                diffs.append({"cik": int(k), "name": r.get("name"), "mode": label, "an1": sorted(want), "pit": sorted(got)})
    out = {"T": T.isoformat(), "companies_compared": n, "differences": diffs}
    (HERE / "an2_t_repro.json").write_text(json.dumps(out, indent=1) + "\n")
    print(f"{n} companies compared (both modes); {len(diffs)} differences")
    for x in diffs[:20]:
        print(" ", x)


def run():
    rp = HERE / "an2_t_repro.json"
    if not rp.exists():
        raise SystemExit("run repro first (AN2_PLAN: reproduce before any outcome)")
    U = json.loads((SQ / "bt1" / "bt1_universe.json").read_text())
    tk = bt1.tickers()
    spx = bt1.chart("SP500TR")
    rows, status = [], {}
    for t, members in U["dates"].items():
        status[t] = {"universe": len(members), "financial_or_reit": 0, "no_sic": 0, "no_companyfacts": 0, "no_price_history": 0,
                     "price_chart_unreadable": 0, "price_later_than_7_days": 0, "scored": 0, "error": 0}
    by_cik = {}
    for t, members in U["dates"].items():
        for cik, _, name in members:
            by_cik.setdefault(cik, []).append((t, name))
    for cik in sorted(by_cik):
        sic = sic_of(cik)
        ticker = tk.get(cik)
        cf, ch, chart_err = None, None, None
        if ticker:
            try:
                ch = bt1.chart(ticker)
            except Exception as exc:  # unreadable chart (BT-1 recorded these as errors)
                chart_err = f"{type(exc).__name__}: {exc}"
        for t, name in by_cik[cik]:
            T, st = dt.date.fromisoformat(t), status[t]
            if sic is None:
                st["no_sic"] += 1
                continue
            if 6000 <= sic <= 6999:
                st["financial_or_reit"] += 1
                continue
            if not s1.has_file(f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"):
                st["no_companyfacts"] += 1
                continue
            if chart_err:
                st["price_chart_unreadable"] += 1
                continue
            if ch is None:
                st["no_price_history"] += 1
                continue
            pa = bt1.price_after(ch, T)
            if pa is None or (pa[0] - T).days > PRICE_DAYS:
                st["price_later_than_7_days"] += 1
                continue
            try:
                cf = cf or load_cf(cik)
                fl, cov, stale = numeric_flags(bt1.pit_cf(cf, T), T)
            except Exception as exc:  # reported, not hidden
                st["error"] += 1
                print("error", t, cik, type(exc).__name__, exc)
                continue
            o = {"T": t, "cik": cik, "ticker": ticker, "name": name, "price_day": pa[0].isoformat(), "flags": sorted(fl),
                 "coverage_any": any(cov.values()), "stale_dropped": sorted(stale)}
            for yrs in (5, 3):
                rr, why = bt1.window_return(ch, pa[0], yrs)
                bb, _ = bt1.window_return(spx, pa[0], yrs)
                o[f"ret{yrs}"], o[f"why{yrs}"] = rr, why
                o[f"xs{yrs}"] = None if rr is None or bb is None else rr - bb
            rows.append(o)
            st["scored"] += 1
    rows.sort(key=lambda x: (x["T"], x["cik"]))
    for t, st in status.items():
        print(t, st, flush=True)

    def summarise(sel):
        xs = sorted(x["xs5"] for x in sel if x["xs5"] is not None)
        x3 = [x["xs3"] for x in sel if x["xs3"] is not None]
        q = lambda p: xs[min(len(xs) - 1, int(p * (len(xs) - 1) + 0.5))] if xs else None  # noqa: E731
        return {"n": len(sel), "with_5y": len(xs), "ended_early_5y": sum(1 for x in sel if str(x["why5"]).startswith("ended")),
                "median_xs5": statistics.median(xs) if xs else None, "p25_xs5": q(0.25), "p75_xs5": q(0.75),
                "share_beat_index_5y": (sum(1 for v in xs if v > 0) / len(xs)) if xs else None,
                "with_3y": len(x3), "median_xs3": statistics.median(x3) if x3 else None,
                "worst5": sorted(((round(x["xs5"], 3), x["ticker"], x["T"]) for x in sel if x["xs5"] is not None))[:5]}

    pooled_n = {k: sum(1 for x in rows if k in x["flags"]) for k in FLAGS}
    groups = {"W": lambda x: any(k in x["flags"] for k in WARN), "A": lambda x: bool(x["flags"])}
    for k in FLAGS:
        if pooled_n[k] >= 30:
            groups[k] = (lambda kk: lambda x: kk in x["flags"])(k)
    groups["N"] = lambda x: not x["flags"]
    rep = {}
    for scope in ["pooled"] + list(U["dates"]):
        sel = rows if scope == "pooled" else [x for x in rows if x["T"] == scope]
        rep[scope] = {g: summarise([x for x in sel if f(x)]) for g, f in groups.items()}

    def once(sel):
        seen, out = set(), []
        for x in sorted(sel, key=lambda x: x["T"]):
            if x["cik"] not in seen:
                seen.add(x["cik"])
                out.append(x)
        return out
    meds = {t: statistics.median([x["xs5"] for x in rows if x["T"] == t and x["xs5"] is not None]) for t in U["dates"]}

    def demeaned(sel):
        v = [x["xs5"] - meds[x["T"]] for x in sel if x["xs5"] is not None]
        return statistics.median(v) if v else None
    cuts = {}
    for g, f in groups.items():
        ins = [x for x in rows if f(x)]
        cuts[g] = {"pooled": summarise(ins)["median_xs5"], "each_company_once": (summarise(once(ins))["median_xs5"], len(once(ins))),
                   "without_2018": summarise([x for x in ins if x["T"] != "2018-11-09"])["median_xs5"], "demeaned_by_date": demeaned(ins)}
    rep["robustness"] = cuts
    rep["pooled_n_by_flag"] = pooled_n
    rep["N_without_any_computable_flag"] = sum(1 for x in rows if not x["flags"] and not x["coverage_any"])
    (HERE / ("an2_t_output_revfix.json" if REVFIX else "an2_t_output.json")).write_text(json.dumps({"plan": "AN2_PLAN.md Part T", "influence": "SHADOW_ONLY (evaluation of a research filter)",
                                                       "revenue_rule": "latest quarter across concepts, B1-B4 need it current (review 4 C1 sensitivity, post-hoc)" if REVFIX else "AN-1 as frozen (first concept with a year-ago match)",
                                                       "status_by_date": status, "report": rep, "rows": rows}, indent=1, default=str) + "\n")
    print(json.dumps({g: {k: v for k, v in s.items() if k != "worst5"} for g, s in rep["pooled"].items()}, indent=1, default=str))
    print(json.dumps(cuts, indent=1, default=str))
    print("pooled n by flag:", pooled_n)


if __name__ == "__main__":
    REVFIX = "--revfix" in sys.argv
    {"repro": repro, "run": run}[sys.argv[1]]()
