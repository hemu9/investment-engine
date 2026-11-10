"""SQ-2 six-question check (rules: SQ2_RULES.md, frozen before any SQ-2 value was computed).

Reuses SQ-1's helpers (sixq.py, unchanged) and its downloaded data; makes no requests.
Writes sixq2_output.json and SIXQ2_RESULTS.md. SHADOW_ONLY; alphabetical; no score.

    python3 -I diagnostics/six_q/sixq2.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sixq as s1  # noqa: E402

HERE = s1.HERE
OUT = HERE / "sixq2_output.json"
RESULTS = HERE / "SIXQ2_RESULTS.md"
SQ1_OUT = HERE / "sixq_output.json"

C = dict(s1.CONCEPTS)
C.update({
    "DEP": ["Depreciation", "DepreciationAndAmortization", "DepreciationDepletionAndAmortization",
            "DepreciationAmortizationAndAccretionNet"],
    "LTD_NONCUR": ["LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations", "LongTermNotesPayable",
                   "SeniorLongTermNotes", "UnsecuredLongTermDebt", "SecuredLongTermDebt", "LongTermLineOfCredit"],
    "LTD_CUR": ["LongTermDebtCurrent", "DebtCurrent", "LongTermDebtAndCapitalLeaseObligationsCurrent", "NotesPayableCurrent"],
    "CONV_NONCUR": ["ConvertibleDebtNoncurrent", "ConvertibleNotesPayable"],
    "CONV_CUR": ["ConvertibleDebtCurrent", "ConvertibleNotesPayableCurrent"],
    "INTEREST": ["InterestExpense", "InterestExpenseDebt", "InterestExpenseNonoperating", "InterestPaidNet"],
})
CORE = s1.CORE_FLOWS
r4 = s1.r4


def oc_m(ocf: float, capex: float, dep: float | None, sbc: float) -> float:
    """SQ2-1: owner cash on the upkeep basis."""
    return ocf - (capex if dep is None else min(capex, dep)) - sbc


def is_cyclical(rev_by_year: list[float | None], om_by_year: list[float | None]) -> tuple[bool | None, list[str]]:
    """SQ2-2. rev_by_year: FY0..FY-5 (newest first); om_by_year: FY0..FY-4. None = missing."""
    why = []
    revs = [r for r in rev_by_year if r is not None]
    oms = [m for m in om_by_year if m is not None]
    if len(revs) < 3 and len(oms) < 3:
        return None, ["insufficient history"]
    for i in range(len(rev_by_year) - 1):
        a, b = rev_by_year[i], rev_by_year[i + 1]
        if a is not None and b is not None and b > 0 and a / b - 1 <= -0.10:
            why.append(f"revenue fell {100 * (1 - a / b):.1f}% in FY-{i}")
    if len(oms) >= 3 and max(oms) - min(oms) >= 0.20:
        why.append(f"operating margin range {100 * (max(oms) - min(oms)):.1f} points")
    return bool(why), why


def debt_sq2(cf: dict, accn: str, end: str) -> tuple[dict | None, str]:
    """SQ2-3 groups 1-3 plus short-term borrowings and commercial paper."""
    inst = lambda k: s1.instant(cf, C[k], accn, end)  # noqa: E731
    parts = {}
    t = inst("LTD_TOTAL")
    if t:
        parts["long_term"] = t
    else:
        nc = inst("LTD_NONCUR")
        if nc:
            parts["noncurrent"] = nc
            cu = inst("LTD_CUR")
            if cu:
                parts["current"] = cu
        else:
            cn = inst("CONV_NONCUR")
            if cn:
                parts["convertible_noncurrent"] = cn
                cc = inst("CONV_CUR")
                if cc:
                    parts["convertible_current"] = cc
    if not parts:
        return None, "no debt concept"
    for k in ("STB", "CP"):
        x = inst(k)
        if x:
            parts[k] = x
    return parts, "found"


def interest_positive(ann_int: dict, fy0_end: str) -> bool:
    v = ann_int.get(fy0_end)
    return v is not None and v["val"] > 0


def annual_interest(cf: dict) -> dict:
    """FY0 interest evidence: any of the INTEREST concepts (first with a value per period)."""
    return s1.annual_series(cf, C["INTEREST"])


def cover_shares(cf: dict, accn: str) -> dict | None:
    for f in cf.get("facts", {}).get("dei", {}).get("EntityCommonStockSharesOutstanding", {}).get("units", {}).get("shares", []):
        if f["accn"] == accn and f["val"] >= 100_000:
            return {"val": f["val"], "concept": "dei:EntityCommonStockSharesOutstanding", "accn": accn}
    return None


def compute2(ticker, sub, cf, price, deflator, br, run_date) -> dict:
    ok, reason, k10 = s1.accounting_gate(sub, cf, run_date)
    out = {"ticker": ticker, "name": sub.get("name"), "cik": sub.get("cik"), "sic": sub.get("sicDescription"), "status": reason}
    if not ok:
        return out
    flags = []
    fy0_end, fy0_accn = k10["reportDate"], k10["accessionNumber"]
    q10 = s1.latest(s1.recent_filings(sub), ("10-Q",))
    use_q = q10 is not None and q10["reportDate"] > fy0_end
    ann = {k: s1.annual_series(cf, C[k]) for k in ("REV", "OCF", "CAPEX", "SBC", "GP", "COGS", "OPINC", "DEP")}
    ann["DIL"] = s1.annual_series(cf, C["DIL"], "shares")
    fy0 = {k: ann[k].get(fy0_end) for k in CORE}
    if any(v is None for v in fy0.values()):
        out["status"] = "NOT_EVALUABLE: missing FY0 " + ", ".join(k for k, v in fy0.items() if v is None)
        return out
    ttm, basis = {}, "FY0"
    if use_q:
        pairs = {k: s1.ytd_pair(cf, C[k], q10["accessionNumber"], q10["reportDate"]) for k in CORE}
        if all(pairs.values()):
            basis = f"TTM to {q10['reportDate']}"
            ttm = {k: fy0[k]["val"] + pairs[k]["cur"] - pairs[k]["prior"] for k in CORE}
        else:
            flags.append("ttm_basis: FY0")
    if basis == "FY0":
        ttm = {k: fy0[k]["val"] for k in CORE}
    # DEP (SQ2-1)
    dep = None
    if ann["DEP"].get(fy0_end):
        if basis != "FY0":
            p = s1.ytd_pair(cf, C["DEP"], q10["accessionNumber"], q10["reportDate"])
            if p:
                dep = ann["DEP"][fy0_end]["val"] + p["cur"] - p["prior"]
            else:
                dep = ann["DEP"][fy0_end]["val"]
                flags.append("DEP: FY0 annual")
        else:
            dep = ann["DEP"][fy0_end]["val"]
    else:
        flags.append("no depreciation tag")
    bs_accn, bs_end = (q10["accessionNumber"], q10["reportDate"]) if use_q else (fy0_accn, fy0_end)
    dil = s1.quarter_value(cf, C["DIL"], bs_accn, bs_end, "shares") if use_q else None
    if dil is None:
        dil = ann["DIL"].get(fy0_end)
    if dil is None or dil["val"] <= 0:
        out["status"] = "NOT_EVALUABLE: diluted shares missing"
        return out
    if dil["val"] < 100_000:  # SQ2-4
        cs = cover_shares(cf, bs_accn)
        if cs is None:
            out["status"] = f"NOT_EVALUABLE: implausible diluted share count {dil['val']} and no usable cover-page count"
            return out
        flags.append(f"shares: cover page (basic, not diluted); tagged diluted count was {dil['val']}")
        dil = cs

    oc_total = ttm["OCF"] - ttm["CAPEX"] - ttm["SBC"]
    ocm = oc_m(ttm["OCF"], ttm["CAPEX"], dep, ttm["SBC"])
    rev = ttm["REV"]
    if rev <= 0:
        out["status"] = "NOT_EVALUABLE: revenue not positive"
        return out
    mv = price[1] * dil["val"]

    # Cyclical test and through-cycle owner cash (SQ2-2)
    rev_ends = s1.history_ends(ann["REV"], fy0_end, 5)
    revs = [ann["REV"][e]["val"] if e and e in ann["REV"] else None for e in rev_ends]
    om_ends = s1.history_ends(ann["REV"], fy0_end, 4)
    oms = [(ann["OPINC"][e]["val"] / ann["REV"][e]["val"]) if e and e in ann["OPINC"] and ann["REV"][e]["val"] > 0 else None
           for e in om_ends]
    cyc, cyc_why = is_cyclical(revs, oms)
    if cyc is None:
        flags.append("cyclical test: insufficient history")
    oc_used, oc_used_basis = ocm, "OC_m (TTM, upkeep basis)"
    per_share = []
    for e in s1.history_ends(ann["OCF"], fy0_end, 4):
        if e is None:
            continue
        parts = [ann[k].get(e) for k in ("OCF", "CAPEX", "SBC", "DIL")]
        if any(p is None for p in parts) or parts[3]["val"] < 100_000:
            continue
        d = ann["DEP"].get(e)
        per_share.append(oc_m(parts[0]["val"], parts[1]["val"], d["val"] if d else None, parts[2]["val"]) / parts[3]["val"])
    if cyc:
        if len(per_share) >= 4:
            oc_used = sum(per_share) / len(per_share) * dil["val"]
            oc_used_basis = f"through-cycle mean of {len(per_share)} fiscal years (CYCLICAL)"
        else:
            flags.append("cyclical: insufficient history, TTM used")

    br_rng = s1.size_class(rev / 1e6 * deflator, br)
    dist = s1.distribution(br_rng, br)
    p25, _ = s1.percentile_growth(dist, 0.25)
    p50, _ = s1.percentile_growth(dist, 0.50)

    def q1q6(oc):
        if oc <= 0:
            return {"verdict": "NOT_SOLVABLE", "why": "owner cash <= 0"}, {"verdict": "NOT_SOLVABLE", "why": "owner cash <= 0"}
        g, gs = s1.solve_g(oc, mv, s1.R_BASE, s1.Y_BASE)
        g_real = (1 + g) / (1 + s1.INFLATION) - 1
        share, ub = s1.tail(dist, g_real * 100)
        v = "PLAUSIBLE" if share >= 0.25 else "DEMANDING" if share >= 0.05 else "RARE" if share >= 0.01 else "VERY_RARE"
        g75 = (1 + p25 / 100) * (1 + s1.INFLATION) - 1
        r75, rs = s1.solve_r(oc, mv, g75, s1.Y_BASE)
        v6 = "BEATS_HURDLE" if r75 >= 0.10 else "INDEX_LIKE" if r75 >= 0.07 else "BELOW"
        return ({"verdict": v, "g_star_nominal": r4(g), "g_star_status": gs, "share_of_size_class_at_or_above": r4(share),
                 "share_is_upper_bound": ub},
                {"verdict": v6, "return_at_upper_quartile_growth": r4(r75), "status": rs})

    q1, q6 = q1q6(oc_used)
    q1_strict, q6_strict = q1q6(oc_total)

    # Q2 on the upkeep basis
    ends = s1.history_ends(ann["OCF"], fy0_end)
    def ps(e):
        if e is None:
            return None
        parts = [ann[k].get(e) for k in ("OCF", "CAPEX", "SBC", "DIL")]
        if any(p is None for p in parts) or parts[3]["val"] < 100_000:
            return None
        d = ann["DEP"].get(e)
        return oc_m(parts[0]["val"], parts[1]["val"], d["val"] if d else None, parts[2]["val"]) / parts[3]["val"], parts[3]["val"]
    now = ps(ends[0]) if ends else None
    base_k = next((k for k in (5, 4, 3) if len(ends) > k and ps(ends[k]) is not None), None)
    if oc_used <= 0:
        q2 = {"verdict": "NEGATIVE"}
    elif now is None or base_k is None:
        q2 = {"verdict": "INSUFFICIENT_HISTORY"}
    else:
        then = ps(ends[base_k])
        dc = (now[1] / then[1]) ** (1 / base_k) - 1
        v2 = "DILUTING" if dc > 0.02 else "SHRINKING" if now[0] < then[0] else ("GROWING (turned positive)" if then[0] <= 0 else "GROWING")
        q2 = {"verdict": v2, "years": base_k, "diluted_share_cagr": r4(dc)}

    # Q3 unchanged from SQ-1
    gm, om = [], []
    for e in s1.history_ends(ann["REV"], fy0_end, 4):
        if e is None or e not in ann["REV"] or ann["REV"][e]["val"] <= 0:
            continue
        r_ = ann["REV"][e]["val"]
        gp = ann["GP"].get(e)
        gpv = gp["val"] if gp else (r_ - ann["COGS"][e]["val"] if e in ann["COGS"] else None)
        if gpv is not None:
            gm.append(gpv / r_)
        if e in ann["OPINC"]:
            om.append(ann["OPINC"][e]["val"] / r_)
    if len(om) < 3:
        q3 = {"verdict": "INSUFFICIENT_HISTORY"}
    else:
        persistent = all(x > 0 for x in om) and (len(gm) < 3 or max(gm) - min(gm) <= 0.05)
        q3 = {"verdict": "PERSISTENT_MARGINS" if persistent else "VARIABLE_MARGINS"}

    # Q4 (SQ2-3)
    cash = s1.instant(cf, C["CASH"], bs_accn, bs_end)
    sec = s1.instant(cf, C["STSEC"], bs_accn, bs_end)
    parts, _ = debt_sq2(cf, bs_accn, bs_end)
    debt_basis = "tagged"
    if parts is None:
        if interest_positive(annual_interest(cf), fy0_end):
            debt = None
        else:
            debt, debt_basis = 0.0, "no debt evident (no debt concept, no interest expense)"
            flags.append(debt_basis)
    else:
        debt = sum(p["val"] for p in parts.values())
    if cash is None or debt is None:
        q4 = {"verdict": "UNKNOWN", "why": "cash not tagged" if cash is None else "no debt concept but interest expense reported"}
    else:
        net = cash["val"] + (sec["val"] if sec else 0) - debt
        if oc_used > 0:
            v4 = "STRONG" if net >= 0 else "ADEQUATE" if -net <= 3 * oc_used else "STRETCHED"
        else:
            v4 = "CASH_BUFFER" if net >= 0 else "AT_RISK"
        q4 = {"verdict": v4, "net_cash_usd_m": r4(net / 1e6), "debt_usd_m": r4(debt / 1e6), "debt_basis": debt_basis,
              "debt_concepts": sorted(p["concept"] for p in parts.values()) if parts else []}

    out.update({
        "status": "included", "flags": flags, "basis": basis, "fy0_end": fy0_end, "price": {"session": price[0], "close": price[1]},
        "diluted_shares": dil, "market_value_usd_m": r4(mv / 1e6),
        "owner_cash_usd_m": {"strict_SQ1": r4(oc_total / 1e6), "upkeep_basis": r4(ocm / 1e6), "used": r4(oc_used / 1e6),
                             "used_basis": oc_used_basis},
        "capex_usd_m": {"total": r4(ttm["CAPEX"] / 1e6), "depreciation": r4(dep / 1e6) if dep is not None else None},
        "cyclical": {"verdict": cyc, "why": cyc_why},
        "size_class": br_rng["name"],
        "Q1_price_assumes": q1, "Q1_strict_SQ1_basis": q1_strict,
        "Q2_cash_per_share": q2, "Q3_advantage_evidence": q3, "Q4_survival": q4,
        "Q5_understand": {"verdict": "YOURS", "sec_industry": sub.get("sicDescription")},
        "Q6_vs_index": q6, "Q6_strict_SQ1_basis": q6_strict,
    })
    out["passes_automated_checks"] = (q1["verdict"] == "PLAUSIBLE" and q2["verdict"] == "GROWING"
                                       and q4["verdict"] in ("STRONG", "ADEQUATE") and q6["verdict"] == "BEATS_HURDLE")
    return out


def main() -> None:
    br = s1.base_rates()
    ct = json.loads(s1.load_verified("data/six_q/raw/sec/company_tickers.json"))
    cmap = s1.cik_map(ct)
    run_date = s1.fetched_at("data/six_q/raw/sec/company_tickers.json").date()
    cpi = s1.bls_deflator(s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_2015.json"),
                          s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_latest.json"))
    ex = s1.excluded()
    rows = {}
    for g in s1.universe()["groups"]:
        for t in g["tickers"]:
            if t in ex:
                rows[t] = {"ticker": t, "status": f"EXCLUDED: {ex[t]} (owner, 2026-11-10)"}
                continue
            cik = cmap.get(t.upper())
            if cik is None:
                rows[t] = {"ticker": t, "status": "NOT_CHECKED: no SEC filer"}
                continue
            sf = f"data/six_q/raw/sec/submissions/CIK{cik:010d}.json"
            cff = f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"
            sub = json.loads(s1.load_verified(sf))
            cf = json.loads(s1.load_verified(cff))
            ok, reason, _ = s1.accounting_gate(sub, cf, run_date)
            if not ok:
                rows[t] = {"ticker": t, "cik": cik, "name": sub.get("name"), "status": reason}
                continue
            pf = f"data/six_q/raw/prices/{t}.json"
            price = s1.last_close(json.loads(s1.load_verified(pf)), s1.fetched_at(pf)) if s1.has_file(pf) else None
            if price is None:
                rows[t] = {"ticker": t, "cik": cik, "name": sub.get("name"), "status": "NOT_EVALUABLE: price"}
                continue
            rows[t] = compute2(t, sub, cf, price, cpi["deflator_to_2015"], br, run_date)
    out = {"rules": "diagnostics/six_q/SQ2_RULES.md", "influence": "SHADOW_ONLY", "run_date": run_date.isoformat(),
           "cpi": cpi, "companies": {t: rows[t] for t in sorted(rows)}}
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    write_results(out)
    print(f"{len(rows)} tickers; included {sum(1 for r in rows.values() if r['status'] == 'included')}")


def write_results(out: dict) -> None:
    sq1 = json.loads(SQ1_OUT.read_text())["companies"]
    cs = out["companies"]
    inc = {t: r for t, r in cs.items() if r["status"] == "included"}
    pct = lambda x: "—" if x is None else f"{x * 100:.1f}%"  # noqa: E731
    v1 = lambda t, q: sq1[t].get(q, {}).get("verdict", sq1[t]["status"].split(":")[0]) if t in sq1 else "—"  # noqa: E731
    lines = ["# SQ-2 six-question check: results", "",
             f"Rules: `SQ2_RULES.md` (frozen before SQ-2 was computed; post hoc relative to SQ-1). Run date {out['run_date']}. "
             "`SHADOW_ONLY`. Alphabetical; no score, no ranking; not a buy list. Q3's mechanism and Q5 are open for every company.", "",
             f"Tickers: {len(cs)}. Checked: {len(inc)}.", "",
             "| Ticker | Owner cash used | Q1 price assumes | Q2 | Q4 survival | Q6 return at upper-quartile growth | Passes (SQ-1 → SQ-2) |",
             "|---|---|---|---|---|---|---|"]
    for t, r in inc.items():
        q1, q6 = r["Q1_price_assumes"], r["Q6_vs_index"]
        basis = "cyclical mean" if r["cyclical"]["verdict"] else "upkeep basis"
        q1s = q1["verdict"] + (f" ({pct(q1['share_of_size_class_at_or_above'])})" if "share_of_size_class_at_or_above" in q1 else "")
        q6s = q6["verdict"] + (f" ({pct(q6['return_at_upper_quartile_growth'])})" if "return_at_upper_quartile_growth" in q6 else "")
        was = "yes" if sq1.get(t, {}).get("passes_automated_checks") else "no"
        now = "yes" if r["passes_automated_checks"] else "no"
        lines.append(f"| {t} | {basis} | {q1s} | {r['Q2_cash_per_share']['verdict']} | {r['Q4_survival']['verdict']} | {q6s} | {was} → {now} |")
    lines += ["", "## Changes from SQ-1", ""]
    for t in sorted(set(cs) | set(sq1)):
        a, b = sq1.get(t, {}), cs.get(t, {})
        if a.get("status") != b.get("status"):
            lines.append(f"- {t}: status {a.get('status')} → {b.get('status')}")
            continue
        if b.get("status") != "included":
            continue
        ch = [f"{q} {v1(t, q)} → {b[q]['verdict']}" for q in ("Q1_price_assumes", "Q2_cash_per_share", "Q4_survival", "Q6_vs_index")
              if v1(t, q) != b[q]["verdict"]]
        if a.get("passes_automated_checks") != b.get("passes_automated_checks"):
            ch.append(f"passes {a.get('passes_automated_checks')} → {b.get('passes_automated_checks')}")
        if ch:
            lines.append(f"- {t}: " + "; ".join(ch) + (" (CYCLICAL)" if b["cyclical"]["verdict"] else ""))
    lines += ["", "## Verdict counts (SQ-2)", ""]
    for q in ("Q1_price_assumes", "Q2_cash_per_share", "Q4_survival", "Q6_vs_index"):
        counts = {}
        for r in inc.values():
            counts[r[q]["verdict"]] = counts.get(r[q]["verdict"], 0) + 1
        lines.append(f"- **{q}:** " + "; ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    lines.append(f"- **Cyclical:** {sum(1 for r in inc.values() if r['cyclical']['verdict'])} companies")
    lines.append(f"- **Passes the automated checks:** {', '.join(t for t, r in inc.items() if r['passes_automated_checks'])}")
    RESULTS.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
