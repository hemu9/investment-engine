"""WL-1 (WL1_PLAN.md): pool-wide price fall needed, on the fixed framework, from stored files only.

    python3 -I -B diagnostics/six_q/wl1/wl1.py      -> wl1/wl1_pool.json (+ acceptance tests A1-A4 printed)

No network: request counts are checked before and after (A4). The 10-K text feeds only description fields; where it is not
on disk a blank text is used, and A2 shows the gate inputs do not depend on it. SHADOW_ONLY: a surfacing aid, not a buy list.
Holdings are never read here; the private watchlist is assembled by a separate script outside the repo's outputs.
"""

import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
REPO = SQ.parent.parent
sys.path[:0] = [str(SQ), str(SQ / "uw1"), str(SQ / "uw2"), str(SQ / "cand"), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402
import sixq3 as s3  # noqa: E402
import sixq4 as s4  # noqa: E402
import sixq_fetch as f  # noqa: E402
import uw1  # noqa: E402
import uw2  # noqa: E402

RUN = dt.date(2026, 11, 15)
RAW = "data/six_q/raw/"
CUTOFF = 0.30
BEAR_G, BEAR_Y, BULL_Y, BULL_HURDLE = -0.03, 0.07, 0.04, 0.15
BLANK = b"<html><body></body></html>"
# Post-hoc withholding (WL1_RESULTS.md, WL1-AM-1): de-SPAC figures span the shell period (D26)
WITHHELD = {}  # FX-3: D26 withholding now follows sanity.possible_despac (SharonAI is caught by it); this stays for hand-kept cases


def latest_local(pred):
    best = None
    for e in s1.manifest():
        if e["http_status"] == 200 and pred(e):
            t = dt.datetime.fromisoformat(e["fetched_at_utc"])
            if best is None or t > best[0]:
                best = (t, e["local_file"])
    return best[1] if best else None


def pool():
    """Ticker -> CIK: the SQ-4 set (sq4_output.json) plus every UW-B run record. Deduplicated by ticker."""
    out = {}
    for r in json.loads((SQ / "sq4_output.json").read_text())["companies"].values():
        t = r.get("ticker")
        if t and t in uw1.CMAP:
            out.setdefault(t, uw1.CMAP[t])
    for p in sorted((SQ / "uwb" / "runs").glob("*.json")):
        if "acceptance" in p.name or "smoketest" in p.name:
            continue
        r = json.loads(p.read_text())
        out.setdefault(r["ticker"], r["cik"])
    return out


def files_for(t, cik):
    sub = latest_local(lambda e: e["url"] == f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
    cf = latest_local(lambda e: e["url"] == f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")
    tenk = RAW + f"sec/filings/uw1/{t}_10k.htm"
    if not s1.has_file(tenk):
        tenk = latest_local(lambda e: e["local_file"].startswith(f"{RAW}sec/filings/uwb/{t}_10k_"))
    price = latest_local(lambda e: e["source"] == "yahoo" and f"/chart/{t}?" in e["url"])
    return {"submissions": sub, "companyfacts": cf, "10k": tenk, "price": price}


def run_one(t, cik, files, blank_text=False):
    std = {f"{RAW}sec/submissions/CIK{cik:010d}.json": files["submissions"], f"{RAW}sec/companyfacts/CIK{cik:010d}.json": files["companyfacts"]}
    tk = f"{RAW}sec/filings/uw1/{t}_10k.htm"
    load0, has0 = s1.load_verified, s1.has_file

    def load(lf):
        if lf == tk:
            return BLANK if (blank_text or not files["10k"]) else load0(files["10k"])
        return load0(std.get(lf, lf))

    def has(lf):
        return True if lf == tk else has0(std.get(lf, lf))
    s1.load_verified, s1.has_file = load, has
    try:
        uw1.CMAP[t] = cik
        sub = json.loads(load(files["submissions"]))
        cf = json.loads(load(files["companyfacts"]))
        br = s1.base_rates()
        cpi = s1.bls_deflator(load0(RAW + "bls/CUSR0000SA0_2015.json"), load0(RAW + "bls/CUSR0000SA0_latest.json"))
        chart = json.loads(load0(files["price"]))
        price = s3.completed_close(chart, s1.fetched_at(files["price"]))
        sq = s4.compute4(t, sub, cf, price, cpi["deflator_to_2015"], br, RUN)
        if sq.get("status") != "included":
            return {"status": sq.get("status")}, None
        sq["group"] = "WL-1 pool"  # a label only; underwrite reads it for naming
        r = s4.underwrite4(t, sq, "close", br, RUN)
        r["uw2"] = uw2.stress(r)
        sys.path.insert(0, str(SQ / "eff1"))
        import sanity  # EFF-1: warnings only
        sq["sanity_flags"] = sanity.flags(sq, sub, cf, r, RUN)
        return sq, r
    finally:
        s1.load_verified, s1.has_file = load0, has0


def gates(sq, r):
    """Thresholds on market value at which each gate passes, and the framework's own flags at today's price."""
    mv = sq["market_value_usd_b"] * 1e9
    oc = sq["owner_cash_usd_m"]["strict"] * 1e6
    u2 = r["uw2"]
    mean3 = (u2["S2_mean3_usd_m"] or 0) * 1e6
    g_bull = r["scenarios"]["bull"]["growth"]
    pp = sq.get("prepayments_d6")
    oc_ex = pp["owner_cash_ex_prepayments_usd_m"] * 1e6 if pp else None
    # the framework's flags at today's price (as uwb.compute)
    lop = bool(r["lopsided_on_price"])
    surv = (u2["uw1_bear_return_10y"] or -1) > 0 and (u2["S2_bear_return_from_mean3"] or -1) > 0
    if pp:
        r_ex = s1.solve_r(oc_ex, mv, BEAR_G, BEAR_Y)[0] if oc_ex > 0 else None
        surv = surv and (r_ex or -1) > 0
    fw = {"lopsided": lop, "survives": surv, "answer": lop and surv}
    if oc <= 0 or mean3 <= 0 or (pp and oc_ex <= 0):
        why = "owner cash not positive" if oc <= 0 else ("three-year mean missing or not positive" if mean3 <= 0 else "owner cash ex-prepayments not positive")
        return {"mv": mv, "framework": fw, "undefined": why}
    thr = {"bear": s1.pv(oc, BEAR_G, 0.0, BEAR_Y), "bull": s1.pv(oc, g_bull, BULL_HURDLE, BULL_Y), "S2": s1.pv(mean3, BEAR_G, 0.0, BEAR_Y)}
    if pp:
        thr["D6"] = s1.pv(oc_ex, BEAR_G, 0.0, BEAR_Y)
    binding = min(thr, key=thr.get)
    cf_flags = {"lopsided": thr["bear"] > mv and thr["bull"] >= mv,
                "survives": thr["bear"] > mv and thr["S2"] > mv and (thr.get("D6", float("inf")) > mv)}
    cf_flags["answer"] = cf_flags["lopsided"] and cf_flags["survives"]
    fall = max(0.0, 1 - thr[binding] / mv)
    return {"mv": mv, "oc": oc, "mean3": mean3, "oc_ex": oc_ex, "g_bull": g_bull, "thresholds": thr, "binding": binding,
            "fall_needed": fall, "framework": fw, "closed_form": cf_flags}


def a3(g):
    """At the threshold, the binding gate's solved return sits at its hurdle, and every gate passes just below it."""
    mv1 = g["thresholds"][g["binding"]]
    args = {"bear": (g["oc"], BEAR_G, BEAR_Y, 0.0), "bull": (g["oc"], g["g_bull"], BULL_Y, BULL_HURDLE),
            "S2": (g["mean3"], BEAR_G, BEAR_Y, 0.0), "D6": (g["oc_ex"], BEAR_G, BEAR_Y, 0.0)}
    oc, gg, y, h = args[g["binding"]]
    ok_at = abs(s1.solve_r(oc, mv1, gg, y)[0] - h) <= 1e-4
    below = mv1 * (1 - 1e-6)
    ok_below = all((s1.solve_r(a[0], below, a[1], a[2])[0] >= a[3] if k == "bull" else s1.solve_r(a[0], below, a[1], a[2])[0] > a[3])
                   for k, a in args.items() if k in g["thresholds"])
    return ok_at and ok_below


def main():
    c0 = {s: f._count(s) for s in ("sec", "yahoo")}
    ex = set(s1.excluded())
    P = pool()
    out, fails, a2n = {}, {"A1": [], "A2": [], "A3": []}, 0
    for t, cik in sorted(P.items()):
        rec = {"cik": cik}
        if t in ex:
            out[t] = {**rec, "eligible": False, "why": "excluded company"}
            continue
        fl = files_for(t, cik)
        rec["files"] = fl
        if not (fl["submissions"] and fl["companyfacts"] and fl["price"]):
            out[t] = {**rec, "eligible": False, "why": "stored submissions, companyfacts or price missing"}
            continue
        try:
            sq, r = run_one(t, cik, fl)
        except (Exception, SystemExit) as exc:  # reported, not hidden
            out[t] = {**rec, "eligible": False, "why": f"error: {type(exc).__name__}: {exc}"}
            continue
        if r is None:
            out[t] = {**rec, "eligible": False, "why": f"screen status: {sq.get('status')}"}
            continue
        rec.update({"name": r["name"], "price": sq["price"], "market_value_usd_b": sq["market_value_usd_b"], "basis": sq.get("basis"),
                    "owner_cash_strict_usd_m": sq["owner_cash_usd_m"]["strict"], "tenk_text": "on disk" if fl["10k"] else "blank (not on disk)",
                    "scenarios": {k: v["return_10y"] for k, v in r["scenarios"].items()},
                    "S2_bear_return_from_mean3": r["uw2"]["S2_bear_return_from_mean3"], "d24": sq.get("d24_split_factor"),
                    "sanity_flags": sq.get("sanity_flags")})
        g = gates(sq, r)
        rec["framework_flags"] = g["framework"]
        why = None
        sf = {x["flag"]: x["detail"] for x in (sq.get("sanity_flags") or [])}
        if t in WITHHELD:
            why = "withheld: " + WITHHELD[t]
        elif "possible_despac" in sf:
            why = "withheld: possible de-SPAC (D26): " + sf["possible_despac"]
        elif str(sq.get("basis") or "").startswith("FY0") and not sf.get("annual_basis_kind", "").startswith("current annual"):
            why = "fiscal-year fallback (stale)"  # FX-3 D28: an FY0 basis whose latest filing is the annual report is current
        elif g.get("undefined"):
            why = g["undefined"]
        if g.get("undefined") is None:
            rec.update({"thresholds_mv_usd_b": {k: round(v / 1e9, 3) for k, v in g["thresholds"].items()}, "binding_gate": g["binding"],
                        "fall_needed": round(g["fall_needed"], 4)})
            if g["closed_form"] != g["framework"]:
                fails["A1"].append((t, g["closed_form"], g["framework"]))
            if not a3(g):
                fails["A3"].append(t)
            if fl["10k"]:  # A2: identical gate inputs with a blank text
                a2n += 1
                sq2, r2 = run_one(t, cik, fl, blank_text=True)
                g2 = gates(sq2, r2)
                if g2.get("thresholds") != g["thresholds"] or g2["framework"] != g["framework"]:
                    fails["A2"].append(t)
        else:  # A1 where undefined: no owner cash -> nothing passes; no mean3 / ex-prepayment cash -> stress cannot pass
            fw = g["framework"]
            bad = (fw["lopsided"] or fw["survives"]) if g["undefined"] == "owner cash not positive" else fw["survives"]
            if bad:
                fails["A1"].append((t, "undefined: " + g["undefined"], fw))
        rec["eligible"] = why is None
        rec["why"] = why
        out[t] = rec
    c1 = {s: f._count(s) for s in ("sec", "yahoo")}
    el = {t: r for t, r in out.items() if r.get("eligible")}
    cands = sorted(t for t, r in el.items() if r["fall_needed"] == 0)
    near = sorted(((r["fall_needed"], t) for t, r in el.items() if 0 < r["fall_needed"] <= CUTOFF))
    tests = {"A1_closed_form_matches_framework": not fails["A1"], "A2_text_independent": not fails["A2"], "A3_threshold_at_hurdle": not fails["A3"],
             "A4_no_requests": c0 == c1, "fails": fails, "requests_before": c0, "requests_after": c1,
             "a2_checked": a2n}
    res = {"plan": "WL1_PLAN.md", "influence": "SHADOW_ONLY", "run_date": RUN.isoformat(), "cutoff": CUTOFF, "pool_size": len(out),
           "eligible": len(el), "candidates": cands, "near_misses": [{"ticker": t, "fall_needed": x, "binding_gate": el[t]["binding_gate"],
                                                                     "price": el[t]["price"], "name": el[t]["name"]} for x, t in near],
           "tests": tests, "companies": out}
    (HERE / "wl1_pool.json").write_text(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n")
    print(f"pool {len(out)}, eligible {len(el)}, candidates {cands}, near misses ≤{CUTOFF:.0%}: {len(near)}")
    for x, t in near:
        print(f"  {t:6} {x:6.1%}  binding {el[t]['binding_gate']:4}  price {el[t]['price']}")
    print("tests", {k: v for k, v in tests.items() if k.startswith("A")}, "| A2 checked", tests["a2_checked"])
    if any(fails.values()):
        print("FAILS", fails)
    reasons = {}
    for r in out.values():
        if not r.get("eligible"):
            k = (r.get("why") or "?").split(":")[0]
            reasons[k] = reasons.get(k, 0) + 1
    print("ineligible by reason", reasons)
    fl = {t: [x["flag"] for x in (r.get("sanity_flags") or []) if x["flag"] != "annual_basis_kind"] for t, r in out.items()}
    fl = {t: v for t, v in fl.items() if v}
    print(f"sanity flags (warnings) on {len(fl)} companies:", "; ".join(f"{t}: {', '.join(v)}" for t, v in sorted(fl.items())))


if __name__ == "__main__":
    main()
