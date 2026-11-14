"""QR-1 (QR1_PLAN.md): quality rebound screen at 2020-03-23, 2022-11-10 and 2026-11-10 (point in time). Writes qr1_output.json.

    python3 -I -B diagnostics/six_q/qr1/qr1.py [--limit N]
"""

import datetime as dt
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ / "vm"), str(SQ / "ta1"), str(SQ / "bt1"), str(SQ), str(SQ / "uw1"), str(SQ / "cand")]
import vm  # noqa: E402
import bt1  # noqa: E402
import sixq as s1  # noqa: E402
import sixq4 as s4  # noqa: E402
import recheck_survivors as rc  # noqa: E402
from ta1 import quarter_series  # noqa: E402

DATES = [dt.date(2020, 3, 23), dt.date(2022, 11, 10), dt.date(2026, 11, 10)]
END = dt.date(2026, 11, 10)


def d(x):
    return dt.date.fromisoformat(x)


def guarded_years(cf, yrs):
    """QR1-AM-2: revenue by year with its concept (list priority, as vm.series); the history stops at the first year where the concept
    changes and the value jumps more than 2x either way (a partial line tagged under a revenue concept, e.g. Conagra 2012-2016)."""
    by = {}
    for c in vm.s3.REV:
        for e, v in vm.s3.annual_last(cf, c).items():
            by.setdefault(e, (v["val"], c))
    out = []
    for i, y in enumerate(yrs):
        if y["end"] is None or y["end"] not in by:
            out.append(y)
            continue
        if i > 0 and out and out[-1].get("end") in by:
            (v0, c0), (v1, c1) = by[out[-1]["end"]], by[y["end"]]
            if c0 != c1 and v0 and v1 and not 0.5 <= v1 / v0 <= 2:
                break
        out.append(y)
    return out + [{"end": None, "rev": None, "oc": None}] * (len(yrs) - len(out))


def latest_quarter_margin_up(g):
    rev, oi = quarter_series(g, vm.s3.REV), quarter_series(g, ["OperatingIncomeLoss"])
    ends = sorted(set(rev) & set(oi), reverse=True)
    if not ends:
        return None
    e = ends[0]
    ago = next((a for a in ends if 355 <= (d(e) - d(a)).days <= 375), None)
    if ago is None or rev[e] <= 0 or rev[ago] <= 0:
        return None
    return {"end": e, "margin": oi[e] / rev[e], "year_ago": oi[ago] / rev[ago], "up": oi[e] / rev[e] > oi[ago] / rev[ago]}


def diluted_latest(g):
    xs = [x for x in g.get("WeightedAverageNumberOfDilutedSharesOutstanding", {}).get("units", {}).get("shares", [])
          if x.get("start") and 80 <= (d(x["end"]) - d(x["start"])).days <= 100]
    if not xs:
        return None, None
    x = max(xs, key=lambda x: (x["end"], x["filed"]))
    return x["val"], x["end"]


def buybacks_ttm(g):
    v, _, fy, cur = rc.ttm(g, ["PaymentsForRepurchaseOfCommonStock"])
    _, _, fy_o, cur_o = rc.ttm(g, vm.s3.OCF)
    return v if v is not None and (fy, cur) == (fy_o, cur_o) else None


def ret(ch, start, end):
    a = next((x for x in ch["rows"] if x[0] >= start), None)
    b = bt1.at_or_before(ch, end)
    if a is None or b is None or (end - b[0]).days > 10:
        return None
    return b[2] / a[2] - 1


def evaluate(cik, sic, ticker, ch, cf, T, br, months, base15, spx):
    if T >= END:  # QR1-AM-1: today's date uses the latest close on or before T (the charts end on T)
        b = bt1.at_or_before(ch, T)
        pa = (b[0], b[1], b[2]) if b and (T - b[0]).days <= 7 else None
    else:
        pa = bt1.price_after(ch, T)
    if pa is None or (abs((pa[0] - T).days) > 7):
        return {"status": "no price within 7 days"}
    cft = bt1.pit_cf(cf, T)
    g = cft["facts"].get("us-gaap", {})
    cpi_t = bt1.cpi_avg(months, T)
    m = vm.metrics(cft, T, sic, None, base15 / cpi_t if cpi_t else 1.0, br)  # QR-2 note: size class is not used by the five tests; CPI gap in 2023
    if m.get("status") != "ok":
        return {"status": m.get("status")}
    yrs = guarded_years(cft, m["years"])
    prior = yrs[1:7]
    margins = [y["oc"] / y["rev"] for y in prior if y["oc"] is not None and y["rev"]]
    normal = statistics.median(margins) if len(margins) >= 5 else None
    revs = [(i, y["rev"]) for i, y in enumerate(prior, start=1) if y["rev"]]
    cagr = None
    if len(revs) >= 2 and revs[-1][0] - revs[0][0] >= 4:
        (i0, r0), (i1, r1) = revs[0], revs[-1]  # i0 = FY-1 (newer), i1 = oldest
        cagr = vm.cagr(r0, r1, i1 - i0)
    rev12 = m["ttm"]["rev"] or yrs[0]["rev"]
    peak = max([y["rev"] for y in yrs[:7] if y["rev"]] or [0])
    sh, sh_end = diluted_latest(g)
    f = 1.0
    if sh_end:
        for d0, num, den in s4.chart_splits(ticker):
            if d(sh_end) < d0 <= pa[0] and s4.clean_ratio(num, den):
                f *= num / den
    mv = pa[1] * f * sh if sh else None
    normal_oc = normal * rev12 if normal is not None and rev12 else None
    implied = s1.solve_g(normal_oc, mv, 0.10, 0.05)[0] if normal_oc and normal_oc > 0 and mv else None
    past = [x for x in ch["rows"] if T - dt.timedelta(days=3 * 365) <= x[0] <= T]
    at_t = bt1.at_or_before(ch, T)
    hi = max((x[2] for x in past), default=None)
    drawdown = at_t[2] / hi - 1 if at_t and hi else None
    bb = buybacks_ttm(g)
    qm = latest_quarter_margin_up(g)
    cash = (vm.inst(g, ["CashAndCashEquivalentsAtCarryingValue"]) or 0) + (vm.inst(g, ["ShortTermInvestments", "MarketableSecuritiesCurrent"]) or 0)
    net_debt = (vm.debt_latest(g) or 0) - cash
    o = {"status": "ok", "price_day": pa[0].isoformat(), "price": pa[1], "split_factor": f, "mv": mv, "normal_margin": normal, "cagr_prior": cagr,
         "rev12": rev12, "rev_peak": peak, "implied_growth_on_normal": implied, "drawdown_3y": drawdown, "buybacks_ttm": bb,
         "buyback_share": bb / mv if bb and mv else None, "quarter": qm, "net_debt": net_debt, "normal_oc": normal_oc}
    o["Q1"] = normal is not None and normal >= 0.15 and cagr is not None and cagr >= 0.05
    o["Q2"] = bool(rev12 and peak and rev12 >= 0.9 * peak)
    o["Q3"] = implied is not None and implied <= 0 and drawdown is not None and drawdown <= -0.30
    o["Q4"] = bool((o["buyback_share"] or 0) >= 0.03 or (qm and qm["up"]))
    o["Q5"] = normal_oc is not None and normal_oc > 0 and net_debt <= 2 * normal_oc
    o["pass"] = all(o[k] for k in ("Q1", "Q2", "Q3", "Q4", "Q5"))
    if T < END:
        r, b = ret(ch, pa[0], END), ret(spx, pa[0], END)
        r3, b3 = ret(ch, pa[0], pa[0] + dt.timedelta(days=3 * 365)), ret(spx, pa[0], pa[0] + dt.timedelta(days=3 * 365))
        o["excess_to_now"] = None if r is None or b is None else r - b
        o["return_to_now"] = r
        o["excess_3y"] = None if r3 is None or b3 is None else r3 - b3
    return o


def main():
    global DATES
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    if "--dates" in sys.argv:  # QR-2: same rules at other dates
        DATES = [dt.date.fromisoformat(x) for x in sys.argv[sys.argv.index("--dates") + 1].split(",")]
    U = json.loads((SQ / "bt1" / "bt1_universe.json").read_text())
    union = U["union"][:limit] if limit else U["union"]
    tk, spx, months, br = bt1.tickers(), bt1.chart("SP500TR"), bt1.cpi_months(), s1.base_rates()
    base15 = sum(v for (y, _), v in months.items() if y == 2015) / 12
    exc = bt1.excluded_ciks()
    res = {T.isoformat(): [] for T in DATES}
    skipped = {}
    for n, cik in enumerate(union):
        if cik in exc:
            continue
        lf_s, lf_c = f"data/six_q/raw/sec/submissions/CIK{cik:010d}.json", f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"
        if not (s1.has_file(lf_s) and s1.has_file(lf_c)):
            skipped["no files"] = skipped.get("no files", 0) + 1
            continue
        sub = json.loads(s1.load_verified(lf_s))
        sic = int(sub.get("sic") or 0)
        if 6000 <= sic <= 6999:
            skipped["financial or REIT"] = skipped.get("financial or REIT", 0) + 1
            continue
        t = tk.get(cik)
        try:
            ch = bt1.chart(t) if t else None
        except Exception:
            ch = None
        if ch is None:
            skipped["no price history"] = skipped.get("no price history", 0) + 1
            continue
        cf = json.loads(s1.load_verified(lf_c))
        for T in DATES:
            try:
                o = evaluate(cik, sic, t, ch, cf, T, br, months, base15, spx)
            except Exception as e:  # reported, not hidden
                o = {"status": f"error {type(e).__name__}: {e}"}
            o.update({"cik": cik, "ticker": t, "name": sub.get("name")})
            res[T.isoformat()].append(o)
        if n % 100 == 0:
            print(n, flush=True)
    rep = {}
    for T, rows in res.items():
        ok = [r for r in rows if r.get("status") == "ok"]
        passed = [r for r in ok if r["pass"]]
        e = {"evaluated": len(ok), "counts": {k: sum(1 for r in ok if r[k]) for k in ("Q1", "Q2", "Q3", "Q4", "Q5", "pass")},
             "passers": [{k: r.get(k) for k in ("ticker", "name", "price_day", "price", "normal_margin", "implied_growth_on_normal", "drawdown_3y", "buyback_share",
                                                 "excess_to_now", "return_to_now", "excess_3y")} for r in sorted(passed, key=lambda r: r["ticker"] or "")]}
        if T < END.isoformat():
            ex_all = [r["excess_to_now"] for r in ok if r.get("excess_to_now") is not None]
            ex_p = [r["excess_to_now"] for r in passed if r.get("excess_to_now") is not None]
            e["median_excess_to_now"] = {"passers": statistics.median(ex_p) if ex_p else None, "all": statistics.median(ex_all) if ex_all else None,
                                         "n_passers": len(ex_p), "n_all": len(ex_all),
                                         "passers_beating_index": sum(1 for x in ex_p if x > 0)}
        for name in ("META", "GOOGL"):
            r = next((r for r in rows if r.get("ticker") == name), None)
            e[name] = r and {k: r.get(k) for k in ("status", "Q1", "Q2", "Q3", "Q4", "Q5", "pass", "normal_margin", "cagr_prior", "implied_growth_on_normal",
                                                   "drawdown_3y", "buyback_share", "quarter", "excess_to_now")}
        rep[T] = e
    out = {"plan": "QR1_PLAN.md", "influence": "SHADOW_ONLY", "skipped": skipped, "report": rep, "rows": res}
    name = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else ("qr1_output_sample.json" if limit else "qr1_output.json")
    (HERE / name).write_text(json.dumps(out, indent=1, default=str) + "\n")
    print(json.dumps(rep, indent=1, default=str)[:7000])


if __name__ == "__main__":
    main()
