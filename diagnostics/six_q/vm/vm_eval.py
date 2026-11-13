"""VM-1 section 4: point-in-time accuracy test of the type methods at the BT-1 dates. Writes vm_eval_rows.json and vm_eval.json.

    python3 -I -B diagnostics/six_q/vm/vm_eval.py [--limit N]
"""

import datetime as dt
import json
import random
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(HERE), str(SQ / "bt1"), str(SQ), str(SQ / "uw1")]
import vm  # noqa: E402
import bt1  # noqa: E402
import sixq as s1  # noqa: E402

SEED, DRAWS = 20261113, 2000


def build(limit=None):
    U = json.loads((SQ / "bt1" / "bt1_universe.json").read_text())
    tk, spx, months, br = bt1.tickers(), bt1.chart("SP500TR"), bt1.cpi_months(), s1.base_rates()
    base15 = sum(v for (y, _), v in months.items() if y == 2015) / 12
    screen = json.loads((SQ / "bt1" / "bt1_screen.json").read_text())
    bt_oc = {(t, r["cik"]): r.get("oc_m") for t, rs in screen.items() for r in rs if r.get("status") == "included"}
    by_cik = {}
    for t, members in U["dates"].items():
        for cik, _, name in members:
            by_cik.setdefault(cik, []).append((t, name))
    ciks = sorted(by_cik)[:limit] if limit else sorted(by_cik)
    rows, status = [], {}
    for n, cik in enumerate(ciks):
        lf_sub = f"data/six_q/raw/sec/submissions/CIK{cik:010d}.json"
        lf_cf = f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"
        sic = json.loads(s1.load_verified(lf_sub)).get("sic") if s1.has_file(lf_sub) else None
        t_ = tk.get(cik)
        try:
            ch = bt1.chart(t_) if t_ else None
        except Exception:
            ch = None
        cf = None
        for t, name in by_cik[cik]:
            st = status.setdefault(t, {"universe": 0, "no_price": 0, "no_facts": 0, "no_metrics": 0, "rows": 0})
            st["universe"] += 1
            T = dt.date.fromisoformat(t)
            pa = bt1.price_after(ch, T) if ch else None
            if pa is None or (pa[0] - T).days > 7:
                st["no_price"] += 1
                continue
            if sic is None or not s1.has_file(lf_cf):
                st["no_facts"] += 1
                continue
            cf = cf or json.loads(s1.load_verified(lf_cf))
            defl = base15 / bt1.cpi_avg(months, T)  # dollars of T -> 2015 dollars (VM_PLAN; see D23)
            try:
                m = vm.metrics(bt1.pit_cf(cf, T), T, sic, pa[1], defl, br)
            except Exception as exc:  # reported, not hidden
                m = {"status": f"error {type(exc).__name__}: {exc}"}
            if m.get("status") != "ok" or m.get("mv") is None:
                st["no_metrics"] += 1
                continue
            r5, why5 = bt1.window_return(ch, pa[0], 5)
            b5, _ = bt1.window_return(spx, pa[0], 5)
            m.update({"cik": cik, "ticker": t_, "name": name, "date": t, "xs5": None if r5 is None or b5 is None else r5 - b5,
                      "why5": why5, "bt1_oc_m": bt_oc.get((t, cik))})
            rows.append(m)
            st["rows"] += 1
        if n % 100 == 0:
            print(n, "companies", len(rows), "rows", flush=True)
    # phase 3 benchmarks per date, then types and estimates
    bench = {t: vm.benchmarks([r for r in rows if r["date"] == t]) for t in U["dates"]}
    out = []
    for m in rows:
        typ, flags = vm.classify(m)
        e = vm.estimates(m, typ, flags, bench[m["date"]])
        out.append({"date": m["date"], "cik": m["cik"], "ticker": m["ticker"], "name": m["name"], "sic": m["sic"], "type": typ, "flags": flags,
                     "mv": m["mv"], "shares_source": m["shares_source"], "oc_ttm": m["ttm"]["oc"], "bt1_oc_m": m["bt1_oc_m"],
                     "G0": e["G0"] and e["G0"]["r"], "G1": e["G1"] and e["G1"]["r"], "method": e["method"], "est": e["est"] and e["est"]["r"],
                     "est_status": e["est"] and e["est"]["status"], "xs5": m["xs5"], "why5": m["why5"]})
    return out, status, bench


# ------------------------------------------------------------------ statistics
def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2
        i = j + 1
    return r


def spearman(a, b):
    if len(a) < 3:
        return None
    ra, rb = ranks(a), ranks(b)
    ma, mb = statistics.mean(ra), statistics.mean(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** 0.5
    return num / den if den else None


def demean(rows, key):
    """Each value minus its date's median (over the rows given)."""
    med = {}
    for t in {r["date"] for r in rows}:
        med[t] = statistics.median([r[key] for r in rows if r["date"] == t])
    return [r[key] - med[r["date"]] for r in rows]


def rho(rows, key):
    return spearman(demean(rows, key), demean(rows, "xs5")) if len(rows) >= 3 else None


def resample(rows, fn):
    by = {}
    for r in rows:
        by.setdefault(r["cik"], []).append(r)
    ciks = sorted(by)
    rnd = random.Random(SEED)
    vals = []
    for _ in range(DRAWS):
        s = [x for c in (rnd.choice(ciks) for _ in ciks) for x in by[c]]
        try:
            v = fn(s)
        except (statistics.StatisticsError, ZeroDivisionError):
            v = None
        if v is not None:
            vals.append(v)
    vals.sort()
    return [vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals)) - 1]] if len(vals) > 100 else None


def paired(rows, key):
    sel = [r for r in rows if r[key] is not None and r["G0"] is not None and r["xs5"] is not None]
    if len(sel) < 30:
        return {"n": len(sel), "verdict": "too few to judge"}
    diff = lambda s: (rho(s, key) or 0) - (rho(s, "G0") or 0)  # noqa: E731
    d0, rg = diff(sel), resample(sel, diff)
    v = "better" if rg and rg[0] > 0 else "worse" if rg and rg[1] < 0 else "not distinguishable"
    return {"n": len(sel), "rho_method": rho(sel, key), "rho_G0": rho(sel, "G0"), "difference": d0, "range95": rg, "verdict": v}


def alone(rows, key):
    sel = [r for r in rows if r[key] is not None and r["xs5"] is not None]
    if len(sel) < 30:
        return {"n": len(sel), "verdict": "too few to judge"}
    rr, rg = rho(sel, key), resample(sel, lambda s: rho(s, key))
    return {"n": len(sel), "rho": rr, "range95": rg, "verdict": "informative" if rg and rg[0] > 0 else "not shown to be informative"}


def report(rows):
    rep = {"by_type": {}}
    for typ in sorted({r["type"] for r in rows}):
        rs = [r for r in rows if r["type"] == typ]
        rep["by_type"][typ] = {"rows": len(rs), "with_outcome": sum(1 for r in rs if r["xs5"] is not None),
                               "coverage_G0": round(sum(1 for r in rs if r["G0"] is not None) / len(rs), 3),
                               "coverage_method": round(sum(1 for r in rs if r["est"] is not None) / len(rs), 3),
                               "methods": sorted({r["method"] for r in rs if r["method"]}),
                               "paired_vs_G0": paired(rs, "est"), "alone": alone(rs, "est")}
    nf = [r for r in rows if not (6000 <= int(r["sic"] or 0) <= 6999)]
    rep["G1_vs_G0_nonfinancial"] = paired(nf, "G1")
    rep["G0_alone_nonfinancial"] = alone(nf, "G0")
    acq = [r for r in rows if "ACQUIRER" in r["flags"] and r["method"] and "VM-A" in r["method"]]
    rep["ACQUIRER_flagged_paired"] = paired(acq, "est")
    return rep


def main():
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    rows, status, bench = build(limit)
    chk = [r for r in rows if r["bt1_oc_m"] is not None and r["oc_ttm"] is not None]
    agree = sum(1 for r in chk if abs(r["oc_ttm"] / 1e6 - r["bt1_oc_m"]) <= max(1.0, 0.01 * abs(r["bt1_oc_m"])))
    rep = report(rows)
    rep["check_owner_cash_vs_bt1"] = {"compared": len(chk), "agree_within_1pct": agree}
    rep["status_by_date"] = status
    suffix = "_sample" if limit else ""
    (HERE / f"vm_eval_rows{suffix}.json").write_text(json.dumps(rows, indent=0, default=str) + "\n")
    (HERE / f"vm_eval{suffix}.json").write_text(json.dumps({"plan": "VM_PLAN.md", "influence": "SHADOW_ONLY", "report": rep,
                                                             "benchmarks": bench}, indent=1, default=str) + "\n")
    print(json.dumps(rep, indent=1, default=str)[:6000])


if __name__ == "__main__":
    main()
