"""QD-1 quality dossier helper (QD1_METHOD.md). Stored files only; no requests.

    python3 -I -B diagnostics/six_q/qd1/qd1.py pool                 -> qd1/pool_strength_<date>.json (QV-1 measures on today's figures)
    python3 -I -B diagnostics/six_q/qd1/qd1.py metrics TICKER       -> qd1/runs/TICKER_metrics.json
    python3 -I -B diagnostics/six_q/qd1/qd1.py find TICKER WORD...  (prints 10-K sentences containing the words; exploration only)
    python3 -I -B diagnostics/six_q/qd1/qd1.py build TICKER         -> qd1/runs/TICKER_dossier.md (input: qd1/inputs/TICKER.json;
                                                                       every FACT quote verified verbatim, else it stops)
SHADOW_ONLY.
"""

import datetime as dt
import json
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
REPO = SQ.parent.parent
sys.path[:0] = [str(SQ / "qv1"), str(SQ / "wl1"), str(SQ), str(SQ / "vm"), str(SQ / "bt1"), str(SQ / "qr1"), str(SQ / "uw1"), str(SQ / "an1"),
                str(SQ / "cand"), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402
import sixq3 as s3  # noqa: E402
import textify  # noqa: E402
import vm  # noqa: E402
import qv1  # noqa: E402
import qv1_fetch as qf  # noqa: E402

TODAY = dt.date(2026, 11, 16)
RAW = "data/six_q/raw/"
POOL_OUT = HERE / f"pool_strength_{TODAY}.json"


def latest(pred):
    best = None
    for e in s1.manifest():
        if e["http_status"] == 200 and pred(e) and (best is None or e["fetched_at_utc"] > best["fetched_at_utc"]):
            best = e
    return best["local_file"] if best else None


def files(t, cik):
    return {"sub": latest(lambda e: e["url"] == f"https://data.sec.gov/submissions/CIK{cik:010d}.json"),
            "cf": latest(lambda e: e["url"] == f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"),
            "10k": (RAW + f"sec/filings/uw1/{t}_10k.htm") if s1.has_file(RAW + f"sec/filings/uw1/{t}_10k.htm")
            else latest(lambda e: e["local_file"].startswith(f"{RAW}sec/filings/uwb/{t}_10k_"))}


def pool():
    P = json.loads((SQ / "wl1" / "wl1_pool.json").read_text())["companies"]
    br, months = s1.base_rates(), qf.cpi_months()
    rows = {}
    for t, r in sorted(P.items()):
        if r.get("why") == "excluded company":
            continue
        fl = files(t, r["cik"])
        if not (fl["sub"] and fl["cf"]):
            continue
        sub, cf = json.loads(s1.load_verified(fl["sub"])), json.loads(s1.load_verified(fl["cf"]))
        if qv1.financial(sub):
            continue
        try:
            rows[t] = qv1.measures(cf, TODAY, sub.get("sic"), months, br)
        except Exception as exc:  # reported, not hidden
            rows[t] = {"status": f"error {type(exc).__name__}"}
    out = {"date": TODAY.isoformat(), "influence": "SHADOW_ONLY", "note": "QV-1 measures on today's figures for the WL-1 pool (QD1_METHOD rule 4)",
           "rows": rows, "tiers": {}}
    for v in qv1.VARIANTS:
        score, tier = qv1.tiers(rows, v)
        out["tiers"][v] = {t: {"score": round(score[t], 4), "tier": tier[t]} for t in score}
    scored = {k: r for k, r in rows.items() if r.get("status") == "ok" and r["n_measures"] >= 4}
    out["percentiles"] = {}
    for mk, hi in qv1.HIGHER.items():
        vals = {k: r[mk] for k, r in scored.items() if r[mk] is not None}
        for k, p in qv1.pct_ranks(vals, hi).items():
            out["percentiles"].setdefault(k, {})[mk] = round(p, 3)
    POOL_OUT.write_text(json.dumps(out, indent=1, default=str) + "\n")
    print("pool scored", len(out["tiers"]["primary"]), "of", len(rows))


def ser_inst(g, c):
    return vm.series_inst(g, c)


def metrics(t):
    P = json.loads((SQ / "wl1" / "wl1_pool.json").read_text())["companies"]
    cik = P[t]["cik"]
    fl = files(t, cik)
    sub, cf = json.loads(s1.load_verified(fl["sub"])), json.loads(s1.load_verified(fl["cf"]))
    g = cf["facts"]["us-gaap"]
    br, months = s1.base_rates(), qf.cpi_months()
    m = vm.metrics(cf, TODAY, sub.get("sic"), None, 1.0, br)
    yrs = [y for y in m["years"] if y["end"]]
    ends = [y["end"] for y in yrs]
    gp, cogs = vm.series(cf, s3.GP), vm.series(cf, s3.COGS)
    cogs_x = vm.series(cf, ["CostOfGoodsAndServiceExcludingDepreciationDepletionAndAmortization"])  # labelled "excl. D&A"
    sbc, cap = vm.series(cf, s3.SBC), vm.capex_series(cf, ends)
    ni = vm.series(cf, ["NetIncomeLoss"])
    acq, bb = vm.series(cf, ["PaymentsToAcquireBusinessesNetOfCashAcquired"]), vm.series(cf, ["PaymentsForRepurchaseOfCommonStock"])
    opi, intx = vm.series(cf, ["OperatingIncomeLoss"]), vm.series(cf, ["InterestExpense", "InterestExpenseNonoperating", "InterestExpenseDebt"])
    assets, recv = ser_inst(g, "Assets"), ser_inst(g, "AccountsReceivableNetCurrent")
    dil = s3.annual_last(cf, qv1.DIL, "shares")
    ev = s3.split_events(cf)
    rows = []
    for y in sorted(yrs, key=lambda y: y["end"]):
        e, rv = y["end"], y["rev"]
        gpe = gp.get(e) if e in gp else ((rv - cogs[e]) if rv and e in cogs else None)
        gm_basis = "reported" if e in gp or e in cogs else None
        if gpe is None and rv and e in cogs_x:
            gpe, gm_basis = rv - cogs_x[e], "excl. D&A"
        cx, dp = cap.get(e), y.get("dep")
        ocu = (y["oc"] + cx - (cx if dp is None else min(cx, dp))) if y["oc"] is not None and cx is not None else None
        sh = dil[e]["val"] * s3.adj_factor(dil[e]["filed"], ev) if e in dil else None
        rows.append({"fy_end": e, "revenue_m": round(rv / 1e6, 1) if rv else None,
                     "gross_margin": round(gpe / rv, 4) if gpe is not None and rv else None, "gross_margin_basis": gm_basis,
                     "owner_cash_m": round(y["oc"] / 1e6, 1) if y["oc"] is not None else None,
                     "owner_cash_margin": round(y["oc"] / rv, 4) if y["oc"] is not None and rv else None,
                     "upkeep_owner_cash_margin": round(ocu / rv, 4) if ocu is not None and rv else None,
                     "oc_on_assets": round(y["oc"] / assets[e], 4) if y["oc"] is not None and assets.get(e) else None,
                     "capex_on_revenue": round(cx / rv, 4) if cx is not None and rv else None,
                     "sbc_on_revenue": round(sbc[e] / rv, 4) if e in sbc and rv else None,
                     "sbc_on_owner_cash": round(sbc[e] / y["oc"], 3) if e in sbc and y["oc"] and y["oc"] > 0 else None,
                     "ocf_over_net_income": round(y["ocf"] / ni[e], 3) if y.get("ocf") and ni.get(e) and ni[e] > 0 else None,
                     "acquisitions_m": round(acq[e] / 1e6, 1) if e in acq else None, "buybacks_m": round(bb[e] / 1e6, 1) if e in bb else None,
                     "interest_cover": round(opi[e] / intx[e], 2) if e in opi and intx.get(e) else None,
                     "diluted_shares_m": round(sh / 1e6, 2) if sh else None,
                     "receivables_m": round(recv[e] / 1e6, 1) if e in recv else None})
    real = []
    for a, b in zip(rows, rows[1:]):
        if a["revenue_m"] and b["revenue_m"]:
            ca, cb = qv1.cpi_fy(months, a["fy_end"]), qv1.cpi_fy(months, b["fy_end"])
            if ca and cb:
                real.append((b["fy_end"], round((b["revenue_m"] / cb) / (a["revenue_m"] / ca) - 1, 4)))
    cash = (vm.inst(g, ["CashAndCashEquivalentsAtCarryingValue"]) or 0) + (vm.inst(g, ["ShortTermInvestments", "MarketableSecuritiesCurrent"]) or 0)
    nd = (vm.debt_latest(g) or 0) - cash
    ocs = [r["owner_cash_m"] for r in rows[-5:] if r["owner_cash_m"] is not None]
    PS = json.loads(POOL_OUT.read_text())
    out = {"ticker": t, "cik": cik, "name": sub.get("name"), "sic": sub.get("sic"), "sic_description": sub.get("sicDescription"),
           "files": fl, "years": rows, "real_revenue_change": real, "worst_real_revenue_year": min(real, key=lambda x: x[1]) if real else None,
           "net_debt_m": round(nd / 1e6, 1), "net_debt_over_median_owner_cash_5y": round(nd / 1e6 / statistics.median(ocs), 2) if ocs and statistics.median(ocs) > 0 else None,
           "pool_percentiles": PS["percentiles"].get(t), "pool_tiers": {v: PS["tiers"][v].get(t) for v in PS["tiers"]},
           "pool_size_scored": len(PS["tiers"]["primary"]), "hohn_tech_flag": str(sub.get("sic") or "")[:3] in ("737", "357", "367", "481", "489")}
    (HERE / "runs").mkdir(exist_ok=True)
    (HERE / "runs" / f"{t}_metrics.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: out[k] for k in ("name", "sic_description", "pool_percentiles", "pool_tiers", "worst_real_revenue_year", "net_debt_over_median_owner_cash_5y", "hohn_tech_flag")}, default=str))
    for r in rows:
        print(r["fy_end"], {k: r[k] for k in ("revenue_m", "gross_margin", "owner_cash_margin", "upkeep_owner_cash_margin", "oc_on_assets", "capex_on_revenue",
                                              "sbc_on_revenue", "diluted_shares_m", "acquisitions_m", "buybacks_m")})


def text_of(lf):
    return re.sub(r"\s+", " ", textify.render(s1.load_verified(lf)))


def find(t, words):
    P = json.loads((SQ / "wl1" / "wl1_pool.json").read_text())["companies"]
    fl = files(t, P[t]["cik"])
    tx = text_of(fl["10k"])
    sents = re.split(r"(?<=[.;])\s+(?=[A-Z])", tx)
    pat = re.compile("|".join(re.escape(w) for w in words), re.I)
    n = 0
    for s in sents:
        if pat.search(s) and 40 <= len(s) <= 600:
            print("-", s)
            n += 1
            if n >= 25:
                break


def build(t):
    inp = json.loads((HERE / "inputs" / f"{t}.json").read_text())
    M = json.loads((HERE / "runs" / f"{t}_metrics.json").read_text())
    docs = {k: text_of(v) for k, v in inp["documents"].items()}
    norm = lambda x: re.sub(r"\s+", " ", x.replace("’", "'").replace("“", '"').replace("”", '"')).strip()  # noqa: E731
    ndocs = {k: norm(v) for k, v in docs.items()}
    bad = [(c["id"], q["doc"]) for c in inp["criteria"] for q in c.get("facts", []) if norm(q["quote"]) not in ndocs[q["doc"]]]
    if bad:
        raise SystemExit(f"quotes not found verbatim: {bad}")
    statuses = {c["id"]: c["status"] for c in inp["criteria"]}
    contradicted = [k for k, v in statuses.items() if v == "contradicted"]
    a, b = statuses.get("Q-A"), statuses.get("Q-B")
    if a == "established" and b == "established" and not contradicted:
        summary = "Quality established"
    elif "established" in (a, b) and not contradicted:
        summary = "Quality partly established"
    else:
        summary = "Quality not established"
    reasons = [f"{k} {v}" for k, v in statuses.items() if k in ("Q-A", "Q-B") and v != "established"] + [f"{k} contradicted" for k in contradicted if k not in ("Q-A", "Q-B")]
    nq = sum(len(c.get("facts", [])) for c in inp["criteria"])
    lines = [f"# Quality dossier: {M['name']} ({t})", "",
             f"**Method:** `QD1_METHOD.md`. **Metrics:** `runs/{t}_metrics.json` (stored companyfacts; no requests). "
             f"**Quotes:** {nq}, all verified verbatim against the stored filings ({', '.join(inp['documents'])}). `SHADOW_ONLY`: research for the owner's judgment, not a buy or sell call.", "",
             f"## Summary: **{summary}**" + (f" ({'; '.join(reasons)})" if reasons and summary != 'Quality established' else ""), "",
             f"Hohn's technology caution: **{'flagged' if M['hohn_tech_flag'] else 'not flagged'}** (SIC {M['sic']}, {M['sic_description']}); shown separately, not part of the summary.", "",
             f"QV-1 strength in the WL-1 pool (today's figures, {M['pool_size_scored']} scored): " +
             ", ".join(f"{v}: {(M['pool_tiers'].get(v) or {}).get('tier', 'unscored')}" for v in ("primary", "sector", "upkeep_score")) + ".", "",
             "| Criterion | Status |", "|---|---|"] + [f"| {c['id']} {c['name']} | **{c['status']}** |" for c in inp["criteria"]] + [""]
    for c in inp["criteria"]:
        lines += [f"## {c['id']} {c['name']}: {c['status']}", ""]
        if c.get("metrics"):
            lines += ["**METRIC:** " + c["metrics"], ""]
        for q in c.get("facts", []):
            lines += [f"**FACT** ({q['doc']}): “{q['quote']}”", ""]
        if c.get("judgment"):
            lines += ["**JUDGMENT (model inference):** " + c["judgment"], ""]
    lines += ["## Strongest case against these statuses", "", inp["against"], "", "## Years (from `qd1.py metrics`)", "",
              "| FY end | Revenue $M | Gross margin | Owner-cash margin | Upkeep margin | OC / assets | Capex / rev | Stock pay / rev | Diluted shares M |",
              "|---|---|---|---|---|---|---|---|---|"]
    pc = lambda x: "—" if x is None else f"{x * 100:.1f}%"  # noqa: E731
    for r in M["years"]:
        rvs = f"{r['revenue_m']:,.0f}" if r["revenue_m"] else "—"
        lines.append(f"| {r['fy_end']} | {rvs} | {pc(r['gross_margin'])} | {pc(r['owner_cash_margin'])} | {pc(r['upkeep_owner_cash_margin'])} | "
                     f"{pc(r['oc_on_assets'])} | {pc(r['capex_on_revenue'])} | {pc(r['sbc_on_revenue'])} | {r['diluted_shares_m'] or '—'} |")
    out = HERE / "runs" / f"{t}_dossier.md"
    out.write_text("\n".join(lines) + "\n")
    print(out, "|", summary, "|", nq, "quotes verified")


if __name__ == "__main__":
    a = sys.argv[1:]
    {"pool": lambda: pool(), "metrics": lambda: metrics(a[1]), "find": lambda: find(a[1], a[2:]), "build": lambda: build(a[1])}[a[0]]()
