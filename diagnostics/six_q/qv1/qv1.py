"""QV-1 (QV1_PLAN.md, QV1_AMENDMENTS.md): strength tiers, Part A (does strength predict growth?), Part B (the target test).

    python3 -I -B diagnostics/six_q/qv1/qv1.py partA     -> qv1/qv1_partA.json
    python3 -I -B diagnostics/six_q/qv1/qv1.py partB     -> qv1/qv1_partB.json   (checks first; outcomes joined last)
    python3 -I -B diagnostics/six_q/qv1/qv1.py report    -> qv1/qv1_report.json

Stored files only (no requests). RESEARCH_AS_OF semantics: facts filed on or before the date. SHADOW_ONLY.
"""

import datetime as dt
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(HERE), str(SQ), str(SQ / "bt1"), str(SQ / "qr1"), str(SQ / "vm"), str(SQ / "uw1"), str(SQ / "an1"), str(SQ / "cand"),
                str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402
import sixq3 as s3  # noqa: E402
import sixq4 as s4  # noqa: E402
import bt1  # noqa: E402
import vm  # noqa: E402
import qr1  # noqa: E402
import qv1_fetch as qf  # noqa: E402

RAW = "data/six_q/raw/"
S_DATES = qf.S_DATES
T_DATES = bt1.DATES
TODAY = dt.date(2026, 11, 16)
DIL = "WeightedAverageNumberOfDilutedSharesOutstanding"
HIGHER = {"M1": True, "M2": True, "M3": True, "M4": False, "M5": False}


def d(x):
    return dt.date.fromisoformat(x[:10])


def financial(sub):
    sic = sub.get("sic") or ""
    return sic.isdigit() and 6000 <= int(sic) <= 6999


def cpi_fy(months, end):
    """Average CPI of the 12 months ending with the fiscal year's last month."""
    e = d(end)
    return bt1.cpi_avg(months, (e.replace(day=1) + dt.timedelta(days=32)).replace(day=1))


# ------------------------------------------------------------------ §1 strength measures
def measures(cf_t, T, sic, months, br):
    m = vm.metrics(cf_t, T, sic, None, 1.0, br)
    if m.get("status") != "ok":
        return {"status": m.get("status")}
    yrs = qr1.guarded_years(cf_t, m["years"])[:5]  # FY0..FY-4, newest first; QR1-AM-2 revenue-break guard
    g = cf_t["facts"].get("us-gaap", {})
    assets = vm.series_inst(g, "Assets")
    out = {"status": "ok", "fy0": m["fy0"], "sic": sic}
    r1 = [y["oc"] / assets[y["end"]] for y in yrs if y["end"] and y["oc"] is not None and (assets.get(y["end"]) or 0) > 0]
    out["M1"] = statistics.median(r1) if len(r1) >= 4 else None
    r2 = [y["oc"] / y["rev"] for y in yrs if y["end"] and y["oc"] is not None and (y["rev"] or 0) > 0]
    out["M2"] = min(r2) if len(r2) >= 4 else None
    # QV1-AM-4 variant (b): upkeep owner cash = OCF - min(capex, D&A) - stock pay (the framework's upkeep basis; no D&A -> strict)
    cap = vm.capex_series(cf_t, [y["end"] for y in yrs if y["end"]])
    for y in yrs:
        if y["end"] and y["oc"] is not None and y["end"] in cap:
            cx, dp = cap[y["end"]], y.get("dep")
            y["oc_u"] = y["oc"] + cx - (cx if dp is None else min(cx, dp))
        else:
            y["oc_u"] = None
    r1u = [y["oc_u"] / assets[y["end"]] for y in yrs if y["end"] and y["oc_u"] is not None and (assets.get(y["end"]) or 0) > 0]
    out["M1u"] = statistics.median(r1u) if len(r1u) >= 4 else None
    r2u = [y["oc_u"] / y["rev"] for y in yrs if y["end"] and y["oc_u"] is not None and (y["rev"] or 0) > 0]
    out["M2u"] = min(r2u) if len(r2u) >= 4 else None
    ch = []
    for a, b in zip(yrs, yrs[1:]):  # a newer, b one year older
        if a["end"] and b["end"] and (a["rev"] or 0) > 0 and (b["rev"] or 0) > 0 and 330 <= (d(a["end"]) - d(b["end"])).days <= 400:
            ca, cb = cpi_fy(months, a["end"]), cpi_fy(months, b["end"])
            if ca and cb:
                ch.append((a["rev"] / ca) / (b["rev"] / cb) - 1)
    out["M3"] = min(ch) if len(ch) >= 3 else None
    ocs = [y["oc"] for y in yrs if y["end"] and y["oc"] is not None]
    if len(ocs) >= 4:
        med = statistics.median(ocs)
        cash = (vm.inst(g, ["CashAndCashEquivalentsAtCarryingValue"]) or 0) + (vm.inst(g, ["ShortTermInvestments", "MarketableSecuritiesCurrent"]) or 0)
        nd = (vm.debt_latest(g) or 0) - cash
        out["M4"] = nd / med if med > 0 else float("inf")
    else:
        out["M4"] = None
    dil = s3.annual_last(cf_t, DIL, "shares")
    ev = s3.split_events(cf_t)
    ends = [y["end"] for y in yrs if y["end"] and y["end"] in dil and dil[y["end"]]["val"] >= 100_000]
    if len(ends) >= 2 and (d(ends[0]) - d(ends[-1])).days >= 3 * 365 - 30:
        a, b = ends[0], ends[-1]
        sa, sb = dil[a]["val"] * s3.adj_factor(dil[a]["filed"], ev), dil[b]["val"] * s3.adj_factor(dil[b]["filed"], ev)
        out["M5"] = (sa / sb) ** (365.25 / (d(a) - d(b)).days) - 1 if sa > 0 and sb > 0 else None
    else:
        out["M5"] = None
    out["n_measures"] = sum(out[k] is not None for k in HIGHER)
    return out


def pct_ranks(vals, higher):
    """Percentile rank in [0, 1] (ties share the mid rank); higher=True means a larger value ranks higher."""
    xs = sorted(vals.values())
    n = len(xs)
    out = {}
    for k, v in vals.items():
        below = sum(1 for x in xs if x < v)
        eq = sum(1 for x in xs if x == v)
        p = (below + 0.5 * (eq - 1)) / (n - 1) if n > 1 else 0.5
        out[k] = p if higher else 1 - p
    return out


def division(sic):
    """SIC division (A-J) from the SIC code; finance (H) is excluded before scoring."""
    try:
        n = int(str(sic)[:2])
    except (TypeError, ValueError):
        return "?"
    for lo, hi, dv in ((1, 9, "A"), (10, 14, "B"), (15, 17, "C"), (20, 39, "D"), (40, 49, "E"), (50, 51, "F"), (52, 59, "G"),
                       (60, 67, "H"), (70, 89, "I"), (90, 99, "J")):
        if lo <= n <= hi:
            return dv
    return "?"


MIN_DIV = 15  # QV1-AM-4 (a): a division with fewer scored companies is ranked in one pooled "small divisions" group
VARIANTS = ("primary", "sector", "upkeep_score")


def tiers(rows, variant="primary"):
    """rows: {key: measures}. Score = mean of available percentile ranks (at least 4 of 5); thirds by score.
    QV1-AM-4 variants (labelled robustness): 'sector' ranks within SIC divisions; 'upkeep_score' uses upkeep owner cash in M1, M2."""
    keymap = {"M1": "M1u", "M2": "M2u"} if variant == "upkeep_score" else {}

    def val(r, mk):
        return r.get(keymap.get(mk, mk))

    def n_meas(r):
        return sum(val(r, mk) is not None for mk in HIGHER)
    scored = {k: r for k, r in rows.items() if r.get("status") == "ok" and n_meas(r) >= 4}
    if variant == "sector":
        divs = {k: division(r.get("sic")) for k, r in scored.items()}
        size = {}
        for dv in divs.values():
            size[dv] = size.get(dv, 0) + 1
        groups = {k: (dv if size[dv] >= MIN_DIV else "small") for k, dv in divs.items()}
    else:
        groups = {k: "all" for k in scored}
    ranks = {}
    for gname in set(groups.values()):
        members = {k: r for k, r in scored.items() if groups[k] == gname}
        for mk, hi in HIGHER.items():
            vals = {k: val(r, mk) for k, r in members.items() if val(r, mk) is not None}
            for k, p in pct_ranks(vals, hi).items():
                ranks.setdefault(k, {})[mk] = p
    score = {k: sum(v.values()) / len(v) for k, v in ranks.items()}
    order = sorted(score, key=lambda k: (score[k], str(k)))
    n = len(order)
    tier = {}
    for i, k in enumerate(order):
        tier[k] = "Weak" if i < n / 3 else ("Middle" if i < 2 * n / 3 else "Strong")
    return score, tier


# ------------------------------------------------------------------ §2 outcomes
def rev_by_year(cf):
    """{fy_end: (value, concept)} from 10-K annual facts, first concept in s3.REV order (as vm.series)."""
    out = {}
    for c in s3.REV:
        for e, v in s3.annual_last(cf, c).items():
            out.setdefault(e, (v["val"], c))
    return out


def pit_rev(cf, T):
    """Revenue facts only, filed on or before T (a cheap pit_cf for outcomes)."""
    t = T.isoformat()
    g = cf.get("facts", {}).get("us-gaap", {})
    keep = {}
    for c in s3.REV:
        if c in g:
            units = {u: [x for x in xs if x.get("filed", "9999") <= t] for u, xs in g[c].get("units", {}).items()}
            units = {u: xs for u, xs in units.items() if xs}
            if units:
                keep[c] = {"units": units}
    return {"facts": {"us-gaap": keep}}


def outcome(cf_cut, fy0, months):
    """5-year real revenue CAGR from fy0 to the annual end about 5 years later, as reported in cf_cut; guarded like QR1-AM-2."""
    ry = rev_by_year(cf_cut)
    if fy0 not in ry:
        return None, "FY0 revenue not found"
    chain = [fy0]
    for k in range(1, 6):
        want = d(fy0) + dt.timedelta(days=round(365.25 * k))
        e = min((x for x in ry if abs((d(x) - want).days) <= 25), key=lambda x: abs((d(x) - want).days), default=None)
        chain.append(e)
    if chain[-1] is None:
        return None, "ended early"
    for a, b in zip(chain, chain[1:]):
        if a and b:
            (v0, c0), (v1, c1) = ry[a], ry[b]
            if c0 != c1 and v0 and v1 and not 0.5 <= v1 / v0 <= 2:
                return None, "revenue concept break"
    v0, v5 = ry[fy0][0], ry[chain[-1]][0]
    c0, c5 = cpi_fy(months, fy0), cpi_fy(months, chain[-1])
    if not (v0 and v5 and v0 > 0 and v5 > 0 and c0 and c5):
        return None, "revenue or CPI missing"
    yrs = (d(chain[-1]) - d(fy0)).days / 365.25
    return ((v5 / c5) / (v0 / c0)) ** (1 / yrs) - 1, "ok"


def oc_improved(cf, fy0):
    ocf, sbc = vm.series(cf, s3.OCF), vm.series(cf, s3.SBC)
    ry = sorted(e for e in rev_by_year(cf))
    ends = [e for e in ry if -3 * 366 <= (d(e) - d(fy0)).days <= 5 * 366 + 25]
    cap = vm.capex_series(cf, ends)
    oc = {e: ocf[e] - cap[e] - sbc[e] for e in ends if e in ocf and e in cap and e in sbc}
    before = [v for e, v in oc.items() if -2 * 366 - 25 <= (d(e) - d(fy0)).days <= 0]
    after = [v for e, v in oc.items() if 3 * 365 - 25 <= (d(e) - d(fy0)).days <= 5 * 366 + 25]
    if len(before) < 3 or len(after) < 3:
        return None
    return sum(after) / len(after) > sum(before) / len(before)


def load(cik):
    sub = json.loads(s1.load_verified(f"{RAW}sec/submissions/CIK{cik:010d}.json"))
    cf = json.loads(s1.load_verified(f"{RAW}sec/companyfacts/CIK{cik:010d}.json"))
    return sub, cf


def q(xs, p):
    xs = sorted(xs)
    if not xs:
        return None
    i = (len(xs) - 1) * p
    lo, hi = int(i), min(int(i) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (i - lo)


def partA():
    U = json.loads((HERE / "qv1_universe.json").read_text())
    br, months = s1.base_rates(), qf.cpi_months()
    out = {}
    for S in S_DATES:
        rows, meta = {}, {}
        for cik, rev_m, name in U["dates"][S.isoformat()]:
            if not (s1.has_file(f"{RAW}sec/submissions/CIK{cik:010d}.json") and s1.has_file(f"{RAW}sec/companyfacts/CIK{cik:010d}.json")):
                meta[cik] = {"status": "files not on disk"}
                continue
            sub, cf = load(cik)
            if financial(sub):
                meta[cik] = {"status": "financial or REIT (excluded)"}
                continue
            try:
                ms = measures(bt1.pit_cf(cf, S), S, sub.get("sic"), months, br)
            except Exception as exc:  # reported, not hidden
                ms = {"status": f"error {type(exc).__name__}: {exc}"}
            rows[cik] = ms
            rec = {"name": name, "status": ms.get("status"), "n_measures": ms.get("n_measures")}
            if ms.get("status") == "ok":
                g_today, why_today = outcome(cf, ms["fy0"], months)
                rec.update({"fy0": ms["fy0"], "growth5": g_today, "why": why_today, "oc_improved": oc_improved(cf, ms["fy0"]),
                            "by_cutoff": {}})
                for T in T_DATES:  # QV1-AM-3: for Part B, the outcome as reported by T, only when S + 5 years <= T
                    if S.replace(year=S.year + 5) <= T:
                        gt, wt = outcome(pit_rev(cf, T), ms["fy0"], months)
                        rec["by_cutoff"][T.isoformat()] = [gt, wt]
                rec.update({k: ms.get(k) for k in list(HIGHER) + ["M1u", "M2u"]})
            meta[cik] = rec
        score, tier = tiers(rows)
        for k in meta:
            meta[k]["score"], meta[k]["tier"] = score.get(k), tier.get(k)
            if k in rows:
                meta[k]["sic"] = rows[k].get("sic")
        for vname in VARIANTS[1:]:
            _, tv = tiers(rows, vname)
            for k in meta:
                meta[k]["tier_" + vname] = tv.get(k)
        out[S.isoformat()] = {str(k): v for k, v in meta.items()}
        n_sc = len(score)
        print(S, "universe", len(U["dates"][S.isoformat()]), "non-financial", len(rows), "scored", n_sc, flush=True)
    (HERE / "qv1_partA.json").write_text(json.dumps({"plan": "QV1_PLAN.md", "influence": "SHADOW_ONLY", "dates": out}, indent=1, default=str) + "\n")


def deltas(A, cutoff=None, ended_early_p25=False, tier_key="tier"):
    """Δ(tier, S) = tier median 5-year real revenue CAGR − all scored median. cutoff=None: as reported today (descriptive);
    cutoff=T: as reported by T (Part B, QV1-AM-3)."""
    res = {}
    for S, rows in A["dates"].items():
        if cutoff and dt.date.fromisoformat(S).replace(year=int(S[:4]) + 5) > cutoff:
            continue
        vals = {}
        for k, r in rows.items():
            if not r.get(tier_key):
                continue
            if cutoff:
                g, why = (r.get("by_cutoff") or {}).get(cutoff.isoformat(), [None, "n/a"])
            else:
                g, why = r.get("growth5"), r.get("why")
            vals.setdefault(r[tier_key], []).append((g, why))
        if ended_early_p25:
            for t, xs in vals.items():
                p25 = q([g for g, _ in xs if g is not None], 0.25)
                vals[t] = [(p25 if (g is None and w == "ended early") else g, w) for g, w in xs]
        allg = [g for xs in vals.values() for g, _ in xs if g is not None]
        med = statistics.median(allg) if allg else None
        res[S] = {t: {"n": len(xs), "with_outcome": sum(g is not None for g, _ in xs), "ended_early": sum(w == "ended early" for _, w in xs),
                      "median": statistics.median([g for g, _ in xs if g is not None]) if any(g is not None for g, _ in xs) else None,
                      "p75": q([g for g, _ in xs if g is not None], 0.75)} for t, xs in vals.items()}
        for t in res[S]:
            res[S][t]["delta"] = (res[S][t]["median"] - med) if res[S][t]["median"] is not None and med is not None else None
        res[S]["_all_median"] = med
    return res


def delta_for(A, T, ended_early_p25=False, tier_key="tier"):
    ds = deltas(A, cutoff=T, ended_early_p25=ended_early_p25, tier_key=tier_key)
    out = {}
    for t in ("Strong", "Middle", "Weak"):
        xs = [v[t]["delta"] for S, v in ds.items() if t in v and v[t]["delta"] is not None]
        out[t] = sum(xs) / len(xs) if xs else 0.0
    return out, sorted(ds)


# ------------------------------------------------------------------ §3 Part B
def evaluate_T(cik, T, br, months, tk, base15):
    sub_now, cf = load(cik)
    cf_t = bt1.pit_cf(cf, T)
    rec = {"cik": cik, "ticker": tk.get(cik), "financial": financial(sub_now)}
    rec["strength"] = None if rec["financial"] else measures(cf_t, T, sub_now.get("sic"), months, br)
    t = tk.get(cik)
    ch = bt1.chart(t) if t else None
    pa = bt1.price_after(ch, T) if ch else None
    if pa is None:
        rec["status"] = "no price"
        return rec
    sub_t = bt1.rebuilt_sub(cf_t, sub_now)
    defl = base15 / bt1.cpi_avg(months, T)  # FX-1 D23 orientation, as bt1.run_one now
    sq = s4.compute4(t, sub_t, cf_t, (pa[0].isoformat(), pa[1]), defl, br, T)
    rec["status"] = sq.get("status")
    if sq.get("status") != "included":
        return rec
    mv, oc = sq["market_value_usd_b"] * 1e9, sq["owner_cash_usd_m"]["strict"] * 1e6
    ocu = (sq["owner_cash_usd_m"].get("upkeep") or 0) * 1e6
    rng = next(r for r in br["ranges"] if r["name"] == sq["size_class"])
    dist = s1.distribution(rng, br)
    gb = (1 + s1.percentile_growth(dist, 0.50)[0] / 100) * 1.025 - 1
    gstar = s1.solve_g(oc, mv, 0.10, 0.05)[0] if oc > 0 else None
    gstar_u = s1.solve_g(ocu, mv, 0.10, 0.05)[0] if ocu > 0 else None
    rec.update({"mv_b": sq["market_value_usd_b"], "oc_m": sq["owner_cash_usd_m"]["strict"], "size_class": sq["size_class"], "g_base": gb,
                "g_star": gstar, "g_star_upkeep": gstar_u, "basis": sq.get("basis")})
    q1 = [((sq.get("Q1") or {}).get(b) or {}).get("label") for b in ("strict", "upkeep")]
    if all(x == bt1.GREEN for x in q1):  # G4-fixed (robustness only, QV1-AM-1)
        sc, lop = bt1.scenarios(sq, br)
        r2 = bt1.s2(sq, cf_t)[0] if lop else None
        rec["survivor_fixed"] = bool(lop and (r2 or -1) > 0 and sc["bear"] > 0)
    else:
        rec["survivor_fixed"] = False
    return rec


def partB():
    U = json.loads((HERE.parent / "bt1" / "bt1_universe.json").read_text())
    br, months = s1.base_rates(), qf.cpi_months()
    base15 = sum(v for (y, _), v in months.items() if y == 2015) / 12
    tk = bt1.tickers()
    A = json.loads((HERE / "qv1_partA.json").read_text())
    out = {}
    for T in T_DATES:
        rows = {}
        for cik, _, _ in U["dates"][T.isoformat()]:
            if not s1.has_file(f"{RAW}sec/companyfacts/CIK{cik:010d}.json"):
                rows[cik] = {"cik": cik, "status": "companyfacts not on disk"}
                continue
            try:
                rows[cik] = evaluate_T(cik, T, br, months, tk, base15)
            except Exception as exc:  # reported, not hidden
                rows[cik] = {"cik": cik, "status": f"error {type(exc).__name__}: {exc}"}
        score, tier = tiers({k: (r.get("strength") or {"status": "not scored"}) for k, r in rows.items()})
        dl, used = delta_for(A, T)
        dl25, _ = delta_for(A, T, ended_early_p25=True)
        for k, r in rows.items():
            r["score"], r["tier"] = score.get(k), tier.get(k)
            if r.get("g_base") is not None and r["tier"]:
                r["g_base_adj"] = r["g_base"] + dl[r["tier"]]
                r["g_base_adj_p25"] = r["g_base"] + dl25[r["tier"]]
        dv_all = {}
        for vname in VARIANTS[1:]:
            _, tv = tiers({k: (r.get("strength") or {"status": "not scored"}) for k, r in rows.items()}, vname)
            dv, _ = delta_for(A, T, tier_key="tier_" + vname)
            dv_all[vname] = dv
            for k, r in rows.items():
                r["tier_" + vname] = tv.get(k)
                if r.get("g_base") is not None and tv.get(k):
                    r["g_base_adj_" + vname] = r["g_base"] + dv[tv[k]]
        out[T.isoformat()] = {"delta": dl, "delta_windows": used, "delta_ended_early_p25": dl25, "delta_variants": dv_all,
                              "rows": {str(k): v for k, v in rows.items()}}
        ev = [r for r in rows.values() if r.get("status") == "included"]
        print(T, "universe", len(rows), "evaluated", len(ev), "scored", len(score), "evaluated and scored", sum(1 for r in ev if r.get("tier")),
              "delta", {k: round(v, 4) for k, v in dl.items()}, "windows", used, flush=True)
    (HERE / "qv1_partB.json").write_text(json.dumps({"plan": "QV1_PLAN.md", "influence": "SHADOW_ONLY", "dates": out}, indent=1, default=str) + "\n")


# ------------------------------------------------------------------ §4-§5 checks, then outcomes
def checks():
    B = json.loads((HERE / "qv1_partB.json").read_text())
    S = json.loads((HERE.parent / "bt1" / "bt1_screen.json").read_text())
    O = json.loads((HERE.parent / "bt1" / "bt1_output.json").read_text())
    rep = {"coverage": {}, "g4_reproduction": {}}
    ok = True
    for T, v in B["dates"].items():
        ev = [r for r in v["rows"].values() if r.get("status") == "included"]
        sc = [r for r in ev if r.get("tier")]
        share = len(sc) / len(ev) if ev else 0
        rep["coverage"][T] = {"universe": len(v["rows"]), "evaluated": len(ev), "evaluated_and_scored": len(sc), "share": round(share, 3)}
        ok &= share >= 0.60
        g4 = {r["cik"] for r in S[T] if r.get("survivor")}
        g4_rows = {r["cik"] for r in O["rows"] if r["T"] == T} & g4  # survivors with a BT-1 outcome row
        n_rep = O["report"][T]["C_survivor_vs_lopsided_not_survivor"]["in"]["n"]
        rep["g4_reproduction"][T] = {"bt1_screen_survivors": len(g4), "with_outcome_row": len(g4_rows), "bt1_report_n": n_rep,
                                     "match": len(g4_rows) == n_rep}
        ok &= len(g4_rows) == n_rep
        for w in v["delta_windows"]:  # Δ timing: no window may end after T
            ok &= dt.date.fromisoformat(w).replace(year=int(w[:4]) + 5) <= dt.date.fromisoformat(T)
    rep["coverage_ok"] = ok
    return rep


def report():
    A = json.loads((HERE / "qv1_partA.json").read_text())
    B = json.loads((HERE / "qv1_partB.json").read_text())
    S = json.loads((HERE.parent / "bt1" / "bt1_screen.json").read_text())
    O = json.loads((HERE.parent / "bt1" / "bt1_output.json").read_text())
    chk = checks()
    if not chk["coverage_ok"]:
        raise SystemExit(f"stop (QV1_PLAN §5.2 or Δ timing): {json.dumps(chk['coverage'])}")
    (HERE / "qv1_checks.json").write_text(json.dumps(chk, indent=1) + "\n")  # written before outcomes are joined (§5.4)
    outc = {(r["T"], r["cik"]): r for r in O["rows"]}
    med = {T: statistics.median([r["ret5"] for (t, _), r in outc.items() if t == T and r.get("ret5") is not None]) for T in B["dates"]}
    G = {g: [] for g in ("G1", "G2", "G3", "G4", "G5", "G4_fixed", "G1_upkeep", "G1_p25",
                         "G1_sector", "G2_sector", "G3_sector", "G1_upkeep_score", "G2_upkeep_score", "G3_upkeep_score")}
    strong_no_cash = 0
    for T, v in B["dates"].items():
        surv = {r["cik"] for r in S[T] if r.get("survivor")}
        for k, r in v["rows"].items():
            o = outc.get((T, int(k)))
            ret = o.get("ret5") if o else None
            x = {"T": T, "cik": int(k), "ticker": r.get("ticker"), "rel5": (ret - med[T]) if ret is not None else None,
                 "xs5": o.get("xs5") if o else None}
            if int(k) in surv:
                G["G4"].append(x)
            if r.get("status") != "included":
                continue
            G["G5"].append(x)
            if r.get("survivor_fixed"):
                G["G4_fixed"].append(x)
            t, gs, gu = r.get("tier"), r.get("g_star"), r.get("g_star_upkeep")
            if t == "Strong":
                if gs is None:
                    strong_no_cash += 1
                elif gs <= r["g_base_adj"]:
                    G["G1"].append(x)
                else:
                    G["G2"].append(x)
                if gu is not None and gu <= r["g_base_adj"]:
                    G["G1_upkeep"].append(x)
                if gs is not None and gs <= r["g_base_adj_p25"]:
                    G["G1_p25"].append(x)
            if t == "Weak" and gs is not None and gs <= r["g_base"]:
                G["G3"].append(x)
            for vname in VARIANTS[1:]:  # QV1-AM-4: labelled robustness, never a criterion
                tv, adj = r.get("tier_" + vname), r.get("g_base_adj_" + vname)
                if tv == "Strong" and gs is not None and adj is not None:
                    G[("G1_" if gs <= adj else "G2_") + vname].append(x)
                if tv == "Weak" and gs is not None and gs <= r["g_base"]:
                    G["G3_" + vname].append(x)

    def once(sel):
        seen, res = set(), []
        for x in sorted(sel, key=lambda x: x["T"]):
            if x["cik"] not in seen:
                seen.add(x["cik"])
                res.append(x)
        return res

    def summ(sel, key="rel5"):
        v = [x[key] for x in sel if x[key] is not None]
        return {"rows": len(sel), "with_outcome": len(v), "median": statistics.median(v) if v else None,
                "share_above_0": sum(1 for a in v if a > 0) / len(v) if v else None}
    res = {"checks": chk, "date_median_ret5": med, "strong_owner_cash_not_positive": strong_no_cash, "groups": {}}
    for g, sel in G.items():
        res["groups"][g] = {"once": summ(once(sel)), "all_rows": summ(sel), "without_2018": summ(once([x for x in sel if x["T"] != "2018-11-09"])),
                            "vs_index_once": summ(once(sel), "xs5"), "distinct": len({x["cik"] for x in sel}),
                            "by_date": {T: summ([x for x in sel if x["T"] == T]) for T in B["dates"]}}
    g1 = res["groups"]["G1"]
    c1 = all(g1["once"]["median"] is not None and res["groups"][o]["once"]["median"] is not None and g1["once"]["median"] > res["groups"][o]["once"]["median"]
             for o in ("G2", "G3", "G4"))
    c2 = sum(1 for T, s in g1["by_date"].items() if s["median"] is not None and s["median"] > 0)
    c3 = g1["distinct"]
    verdict = "inconclusive" if c3 < 20 else ("evidence for" if c1 and c2 >= 4 else "no evidence")
    res["criteria"] = {"1_G1_beats_G2_G3_G4_once": c1, "2_dates_G1_above_date_median": c2, "3_G1_distinct": c3, "verdict": verdict}
    res["variant_criteria"] = {}
    for vname in VARIANTS[1:]:
        gv = res["groups"]["G1_" + vname]
        v1 = all(gv["once"]["median"] is not None and res["groups"][o]["once"]["median"] is not None and gv["once"]["median"] > res["groups"][o]["once"]["median"]
                 for o in ("G2_" + vname, "G3_" + vname, "G4"))
        v2 = sum(1 for T, sm in gv["by_date"].items() if sm["median"] is not None and sm["median"] > 0)
        res["variant_criteria"][vname] = {"1": v1, "2": v2, "3": gv["distinct"],
                                          "would_read": "inconclusive" if gv["distinct"] < 20 else ("evidence for" if v1 and v2 >= 4 else "no evidence")}
    res["partA_today"] = deltas(A)
    res["partA_today_variants"] = {v: deltas(A, tier_key="tier_" + v) for v in VARIANTS[1:]}
    res["partA_oc_improved"] = {S: {t: (lambda xs: (sum(xs) / len(xs), len(xs)) if xs else None)(
        [r["oc_improved"] for r in rows.values() if r.get("tier") == t and r.get("oc_improved") is not None]) for t in ("Strong", "Middle", "Weak")}
        for S, rows in A["dates"].items()}
    res["G1_members"] = sorted({(x["ticker"], x["T"][:4]) for x in G["G1"]})
    (HERE / "qv1_report.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(json.dumps(res["criteria"]))
    for g in G:
        s = res["groups"][g]
        print(f"{g:10} once n={s['once']['with_outcome']:4} med={s['once']['median']}  all={s['all_rows']['median']}  vs-index={s['vs_index_once']['median']}")


if __name__ == "__main__":
    {"partA": partA, "partB": partB, "report": report, "checks": lambda: print(json.dumps(checks(), indent=1))}[sys.argv[1]]()
