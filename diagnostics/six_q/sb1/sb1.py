"""SB-1 (SB1_PLAN.md, frozen 2e2c188): strong companies the market has turned against. Stored files only (no requests).

    python3 -I -B diagnostics/six_q/sb1/sb1.py      -> sb1/sb1_checks.json (written before outcomes are joined), sb1/sb1_report.json

RESEARCH_AS_OF(T): accounting filed on or before T (QV-1's tiers), sentiment from closes on or before T, entry at the first
trading day after T (BT-1's price_day). SHADOW_ONLY.
"""

import datetime as dt
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(HERE), str(SQ / "qv1"), str(SQ), str(SQ / "bt1"), str(SQ.parent / "net_pilot")]
import bt1  # noqa: E402
import qv1  # noqa: E402

PRIMARY = ["2018-11-09", "2019-11-08", "2020-11-10", "2021-11-10"]
ROBUST_2017 = "2017-11-10"
LOOKBACK, TOL, DD = 365, 10, -0.30
MIN_COVERAGE, MIN_H1 = 0.60, 20
D = dt.date.fromisoformat


# ---------------------------------------------------------------- sentiment (closes on or before T only)
def trailing(ch, T, days=LOOKBACK):
    """Total return (adjusted closes) from the close on or before T - days to the close on or before T. None if either end is
    missing or more than TOL days stale."""
    a = bt1.at_or_before(ch, T)
    b = bt1.at_or_before(ch, T - dt.timedelta(days=days))
    if not a or not b or (T - a[0]).days > TOL or (T - dt.timedelta(days=days) - b[0]).days > TOL or a[0] <= b[0]:
        return None
    return a[2] / b[2] - 1


def trailing_from_start(ch, T, start=dt.date(2017, 1, 3)):
    """2017 robustness only: from the first stored close (if it is within TOL days of the stored start) to T."""
    a = bt1.at_or_before(ch, T)
    b = next((x for x in ch["rows"] if x[0] >= start), None)
    if not a or not b or (b[0] - start).days > TOL or (T - a[0]).days > TOL or a[0] <= b[0]:
        return None
    return a[2] / b[2] - 1


def drawdown(ch, T, days=LOOKBACK):
    """Close at T against the highest adjusted close in (T - days, T]; None without a full look-back."""
    a = bt1.at_or_before(ch, T)
    b = bt1.at_or_before(ch, T - dt.timedelta(days=days))
    if not a or not b or (T - a[0]).days > TOL or (T - dt.timedelta(days=days) - b[0]).days > TOL:
        return None
    hi = max(x[2] for x in ch["rows"] if T - dt.timedelta(days=days) < x[0] <= T)
    return a[2] / hi - 1


def thirds(vals):
    """{key: value} -> {key: 'out' | 'mid' | 'in'} by rank (ascending): bottom third out of favour, top third in favour."""
    ks = sorted(vals, key=lambda k: (vals[k], str(k)))
    n = len(ks)
    return {k: ("out" if i < n / 3 else "in" if i >= 2 * n / 3 else "mid") for i, k in enumerate(ks)}


def thirds_by_division(vals, div):
    """Sector-relative variant: thirds within SIC division; divisions with fewer than qv1.MIN_DIV pooled (as QV1-AM-4)."""
    counts = {}
    for k in vals:
        counts[div[k]] = counts.get(div[k], 0) + 1
    grp = {k: (div[k] if counts[div[k]] >= qv1.MIN_DIV else "small") for k in vals}
    out = {}
    for g in set(grp.values()):
        out.update(thirds({k: v for k, v in vals.items() if grp[k] == g}))
    return out


def groups(tier, fav):
    """Primary group rules (plan §2) for one row."""
    if tier == "Strong" and fav == "out":
        return "H1"
    if tier == "Strong" and fav == "in":
        return "H2"
    if tier == "Strong" and fav == "mid":
        return "H2m"
    if tier == "Weak" and fav == "out":
        return "H3"
    return None


def intact(cik, T, oc_m):
    """H1F: latest annual revenue filed by T >= the prior year's, and the owner cash used at T > 0."""
    if oc_m is None or oc_m <= 0:
        return False, "owner cash not positive"
    try:
        _, cf = qv1.load(cik)
    except Exception as e:  # noqa: BLE001 (stored file missing: reported, not hidden)
        return None, f"companyfacts unavailable: {type(e).__name__}"
    ry = qv1.rev_by_year(qv1.pit_rev(cf, T))
    if not ry:
        return None, "no revenue filed by T"
    e0 = max(ry)
    prev = min((e for e in ry if abs((D(e0) - D(e)).days - 365) <= 25), key=lambda e: abs((D(e0) - D(e)).days - 365), default=None)
    if prev is None:
        return None, "no prior year"
    return ry[e0][0] >= ry[prev][0], f"revenue {e0} vs {prev}"


# ---------------------------------------------------------------- build (no outcomes)
def build():
    B = json.loads((SQ / "qv1" / "qv1_partB.json").read_text())
    rows, cov = [], {}
    for T in [ROBUST_2017] + PRIMARY:
        Td = D(T)
        inc = {int(k): r for k, r in B["dates"][T]["rows"].items() if r.get("status") == "included"}
        s12, s17, ddv, div = {}, {}, {}, {}
        for k, r in inc.items():
            ch = bt1.chart(r["ticker"]) if r.get("ticker") else None
            if not ch:
                continue
            if T == ROBUST_2017:
                v = trailing_from_start(ch, Td)
                if v is not None:
                    s17[k] = v
                continue
            v = trailing(ch, Td)
            if v is not None:
                s12[k] = v
                div[k] = qv1.division((r.get("strength") or {}).get("sic"))
            w = drawdown(ch, Td)
            if w is not None:
                ddv[k] = w
        sc = s17 if T == ROBUST_2017 else s12
        cov[T] = {"evaluated": len(inc), "sentiment_scored": len(sc), "share": round(len(sc) / len(inc), 4) if inc else None}
        fav = thirds(sc)
        fav_sec = thirds_by_division(s12, div) if s12 else {}
        for k, r in inc.items():
            tier = r.get("tier")
            x = {"T": T, "cik": k, "ticker": r.get("ticker"), "tier": tier, "oc_m": r.get("oc_m"),
                 "trailing": sc.get(k), "fav": fav.get(k), "group": groups(tier, fav.get(k)) if k in fav else None}
            if T != ROBUST_2017:
                x["drawdown"] = ddv.get(k)
                x["group_dd"] = ("H1" if tier == "Strong" and ddv[k] <= DD else None) if k in ddv else None
                x["group_sector"] = groups(tier, fav_sec.get(k)) if k in fav_sec else None
                if x["group"] == "H1":
                    ok, why = intact(k, Td, r.get("oc_m"))
                    x["intact"], x["intact_basis"] = ok, why
            rows.append(x)
    return rows, cov


def sizes(rows):
    out = {}
    for T in [ROBUST_2017] + PRIMARY:
        rs = [x for x in rows if x["T"] == T]
        out[T] = {g: sum(1 for x in rs if x["group"] == g) for g in ("H1", "H2", "H2m", "H3")}
        out[T]["H5"] = sum(1 for x in rs if x["fav"] is not None)
        if T != ROBUST_2017:
            out[T]["H1F"] = sum(1 for x in rs if x["group"] == "H1" and x.get("intact") is True)
            out[T]["H1F_undetermined"] = sum(1 for x in rs if x["group"] == "H1" and x.get("intact") is None)
            out[T]["H1_drawdown"] = sum(1 for x in rs if x.get("group_dd") == "H1")
            out[T]["H1_sector"] = sum(1 for x in rs if x.get("group_sector") == "H1")
    return out


# ---------------------------------------------------------------- outcomes (joined last)
def once(sel):
    seen, res = set(), []
    for x in sorted(sel, key=lambda x: x["T"]):
        if x["cik"] not in seen:
            seen.add(x["cik"])
            res.append(x)
    return res


def summ(sel, key):
    v = [x[key] for x in sel if x.get(key) is not None]
    return {"rows": len(sel), "with_outcome": len(v), "median": round(statistics.median(v), 4) if v else None,
            "share_above_0": round(sum(1 for a in v if a > 0) / len(v), 4) if v else None}


def join(rows):
    O = json.loads((SQ / "bt1" / "bt1_output.json").read_text())
    outc = {(r["T"], r["cik"]): r for r in O["rows"]}
    dates = [ROBUST_2017] + PRIMARY
    ret1 = {}
    for (T, cik), r in outc.items():
        if T in dates and r.get("ticker"):
            ch = bt1.chart(r["ticker"])
            if ch:
                ret1[(T, cik)] = bt1.window_return(ch, D(r["price_day"]), 1)[0]
    med = {}
    for h, get in (("5", lambda k, r: r.get("ret5")), ("3", lambda k, r: r.get("ret3")), ("1", lambda k, r: ret1.get(k))):
        med[h] = {T: statistics.median([v for v in (get(k, r) for k, r in outc.items() if k[0] == T) if v is not None]) for T in dates}
    for x in rows:
        o = outc.get((x["T"], x["cik"]))
        r5, r3, r1 = (o.get("ret5"), o.get("ret3"), ret1.get((x["T"], x["cik"]))) if o else (None, None, None)
        x["rel5"] = None if r5 is None else r5 - med["5"][x["T"]]
        x["rel3"] = None if r3 is None else r3 - med["3"][x["T"]]
        x["rel1"] = None if r1 is None else r1 - med["1"][x["T"]]
        x["xs5"] = o.get("xs5") if o else None
        x["why5"] = o.get("why5") if o else "no BT-1 outcome row"
    return med


def report(rows, med):
    prim = [x for x in rows if x["T"] in PRIMARY]
    sel = {
        "H1": [x for x in prim if x["group"] == "H1"], "H2": [x for x in prim if x["group"] == "H2"],
        "H2m": [x for x in prim if x["group"] == "H2m"], "H3": [x for x in prim if x["group"] == "H3"],
        "H5": [x for x in prim if x["fav"] is not None],
        "H1F": [x for x in prim if x["group"] == "H1" and x.get("intact") is True],
        "H1_drawdown": [x for x in prim if x.get("group_dd") == "H1"],
        "H1_sector": [x for x in prim if x.get("group_sector") == "H1"], "H2_sector": [x for x in prim if x.get("group_sector") == "H2"],
        "H3_sector": [x for x in prim if x.get("group_sector") == "H3"],
        "H1_2017": [x for x in rows if x["T"] == ROBUST_2017 and x["group"] == "H1"],
        "H2_2017": [x for x in rows if x["T"] == ROBUST_2017 and x["group"] == "H2"],
    }
    res = {"date_medians": med, "groups": {}}
    for g, s in sel.items():
        o = once(s)
        res["groups"][g] = {"distinct": len({x["cik"] for x in s}), "once_5y": summ(o, "rel5"), "all_rows_5y": summ(s, "rel5"),
                            "once_3y": summ(o, "rel3"), "once_1y": summ(o, "rel1"), "once_vs_index_5y": summ(o, "xs5"),
                            "by_date_5y": {T: summ([x for x in s if x["T"] == T], "rel5") for T in sorted({x["T"] for x in s})},
                            "ended_or_missing_5y": sum(1 for x in s if x.get("rel5") is None)}
    h1, h2 = res["groups"]["H1"], res["groups"]["H2"]
    m1, m2 = h1["once_5y"]["median"], h2["once_5y"]["median"]
    above = sum(1 for T in PRIMARY if (h1["by_date_5y"].get(T, {}).get("median") or -9) > 0)
    below = sum(1 for T in PRIMARY if h1["by_date_5y"].get(T, {}).get("median") is not None and h1["by_date_5y"][T]["median"] < 0)
    c = {"1_H1_once_above_0_and_above_H2": m1 is not None and m2 is not None and m1 > 0 and m1 > m2,
         "2_H1_above_date_median_dates": above, "3_H1_share_above_0": h1["once_5y"]["share_above_0"],
         "4_H1_distinct": h1["distinct"]}
    if h1["distinct"] < MIN_H1:
        verdict = "Inconclusive"
    elif c["1_H1_once_above_0_and_above_H2"] and above >= 3 and (c["3_H1_share_above_0"] or 0) > 0.5:
        verdict = "Evidence for"
    elif m1 is not None and m2 is not None and m1 < 0 and m1 < m2 and below >= 3:
        verdict = "Evidence against"
    else:
        verdict = "No evidence"
    c["verdict"] = verdict
    res["criteria"] = c
    res["h1_companies"] = sorted([{k: x.get(k) for k in ("T", "ticker", "trailing", "intact", "rel5", "rel1", "why5")} for x in once(sel["H1"])],
                                 key=lambda x: (x["T"], x["ticker"] or ""))
    return res


def run():
    rows, cov = build()
    sz = sizes(rows)
    stop = [T for T in PRIMARY if (cov[T]["share"] or 0) < MIN_COVERAGE]
    chk = {"plan": "SB1_PLAN.md (2e2c188)", "coverage": cov, "group_sizes": sz, "coverage_ok": not stop,
           "note": "written before any outcome was joined (plan §4)"}
    (HERE / "sb1_checks.json").write_text(json.dumps(chk, indent=1) + "\n")
    print(json.dumps(chk, indent=1))
    if stop:
        raise SystemExit(f"stop (SB1_PLAN §4.2): coverage below {MIN_COVERAGE:.0%} at {stop}")
    med = join(rows)
    res = report(rows, med)
    out = {"plan": "SB1_PLAN.md (2e2c188)", "influence": "SHADOW_ONLY", "checks": chk, **res}
    (HERE / "sb1_report.json").write_text(json.dumps(out, indent=1) + "\n")
    (HERE / "sb1_rows.json").write_text(json.dumps(rows, indent=0) + "\n")  # row-level audit file (added after the first run; logic unchanged)
    print(json.dumps(res["criteria"], indent=1))
    for g, s in res["groups"].items():
        print(f"{g:12} n={s['distinct']:4}  5y once {s['once_5y']['median']}  >0 {s['once_5y']['share_above_0']}  all {s['all_rows_5y']['median']}"
              f"  3y {s['once_3y']['median']}  1y {s['once_1y']['median']}  idx {s['once_vs_index_5y']['median']}  missing {s['ended_or_missing_5y']}"
              f"  by date {[v['median'] for v in s['by_date_5y'].values()]}")


if __name__ == "__main__":
    run()
