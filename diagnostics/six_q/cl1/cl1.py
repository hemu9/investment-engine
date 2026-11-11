"""CL-1 (CL1_PLAN.md): cloud-compute beneficiary map. Reuses existing results; screens the 34 new companies.

    python3 -I diagnostics/six_q/cl1/cl1.py fetch       SEC files for new companies; 370-day charts for map companies lacking one
    python3 -I diagnostics/six_q/cl1/cl1.py screen      compute4 for new companies -> cl1_sq.json
    python3 -I diagnostics/six_q/cl1/cl1.py tenk        10-Ks for new greens
    python3 -I diagnostics/six_q/cl1/cl1.py underwrite  -> cl1_uw.json
"""

import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "uw1"), str(SQ / "uw2"), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402
import sixq4 as s4  # noqa: E402
import sixq_fetch as f  # noqa: E402
import uw1  # noqa: E402
import uw2  # noqa: E402
import uw2_checks  # noqa: E402

f.CAPS.update({"sec": 2400, "yahoo": 1300})
U = json.loads((HERE / "cl1_universe.json").read_text())
RUN = dt.date(2026, 11, 10)
GREEN = "Price needs common growth"


def all_groups():
    for tier in ("direct", "indirect"):
        for g, v in U[tier].items():
            yield tier, g, v


def new():
    return sorted({t for _, _, v in all_groups() for t in v["new"]})


def everyone():
    return sorted({t for _, _, v in all_groups() for t in v["existing"] + v["new"]})


def chart_path(t):
    for p in (f"data/six_q/raw/prices/bs1/{t}.json", f"data/six_q/raw/prices/cl1/{t}.json"):
        if s1.has_file(p):
            return p
    return None


def fetch():
    exc = f._excluded_ciks()
    for t in new():
        cik = uw1.CMAP[t]
        for kind, url in (("submissions", f"https://data.sec.gov/submissions/CIK{cik:010d}.json"),
                          ("companyfacts", f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")):
            lf = f"sec/{kind}/CIK{cik:010d}.json"
            if not s1.has_file(f"data/six_q/raw/{lf}"):
                f._get("sec", url, lf, f"{kind} {t} (CL-1)", f.SEC_UA, exc)
    p1 = int(dt.datetime(2025, 11, 5, tzinfo=dt.timezone.utc).timestamp())
    p2 = int(dt.datetime(2026, 11, 11, 3, tzinfo=dt.timezone.utc).timestamp())  # through the 2026-11-10 close
    for t in everyone():
        if chart_path(t) is None and t in uw1.CMAP:
            f._get("yahoo", f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1={p1}&period2={p2}&interval=1d",
                   f"prices/cl1/{t}.json", f"price {t} 370d (CL-1)", f.YAHOO_UA, exc)


def reset(t):
    p = chart_path(t)
    if not p:
        return None
    try:
        ch = json.loads(s1.load_verified(p))["chart"]["result"][0]
    except (KeyError, IndexError, TypeError):
        return None
    rows = [(dt.datetime.fromtimestamp(a, s1.NY).date(), c) for a, c in zip(ch["timestamp"], ch["indicators"]["quote"][0]["close"]) if c is not None]
    rows = [r for r in rows if r[0] <= RUN]
    if not rows:
        return None
    hi = max(c for _, c in rows)
    meta = ch.get("meta", {})
    last = rows[-1]
    # the 2026-11-10 close: the bar if complete, else the closing print in the metadata (BS1-AM-1 / D7)
    close = last[1] if last[0] == RUN else None
    if close is None and meta.get("regularMarketTime"):
        mt = dt.datetime.fromtimestamp(meta["regularMarketTime"], s1.NY)
        if mt.date() == RUN and mt.hour >= 16:
            close = meta["regularMarketPrice"]
    close = close if close is not None else last[1]
    return {"close": round(close, 2), "high_370d": round(max(hi, close), 2), "below_high": round(1 - close / max(hi, close), 4)}


def screen():
    br = s1.base_rates()
    cpi = s1.bls_deflator(s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_2015.json"), s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_latest.json"))
    out = {}
    for t in new():
        cik = uw1.CMAP[t]
        sub = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{cik:010d}.json"))
        cf = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"))
        rs = reset(t)
        if rs is None:
            out[t] = {"ticker": t, "status": "no price"}
            continue
        try:
            r = s4.compute4(t, sub, cf, ("2026-11-10", rs["close"]), cpi["deflator_to_2015"], br, RUN)
        except Exception as exc:  # reported, not hidden
            r = {"ticker": t, "status": f"error {type(exc).__name__}: {exc}"}
        r["group"] = next(g for _, g, v in all_groups() if t in v["new"])
        out[t] = r
        q1 = [((r.get("Q1") or {}).get(b) or {}).get("label") for b in ("strict", "upkeep")]
        print(t, r.get("status"), r.get("basis"), q1, (r.get("Q4") or {}).get("label"), flush=True)
    (HERE / "cl1_sq.json").write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")


def greens():
    o = json.loads((HERE / "cl1_sq.json").read_text())
    return {t: r for t, r in o.items() if r.get("status") == "included" and all(((r.get("Q1") or {}).get(b) or {}).get("label") == GREEN for b in ("strict", "upkeep"))}


def tenk():
    exc = f._excluded_ciks()
    for t in sorted(greens()):
        if not s1.has_file(f"data/six_q/raw/sec/filings/uw1/{t}_10k.htm"):
            _, k, doc = uw1.tenk(t)
            f._get("sec", f"https://www.sec.gov/Archives/edgar/data/{uw1.CMAP[t]}/{k['accessionNumber'].replace('-', '')}/{doc}",
                   f"sec/filings/uw1/{t}_10k.htm", f"10-K {t} (CL-1)", f.SEC_UA, exc)


def underwrite():
    br = s1.base_rates()
    out = {}
    for t, sq in sorted(greens().items()):
        r = s4.underwrite4(t, sq, "close", br, RUN)
        if r["lopsided_on_price"]:
            r["uw2"] = uw2.stress(r)
            r["uw2_checks"] = uw2_checks.check(t, r["uw2"]["owner_cash_used_usd_m"])
        out[t] = r
        s = r["scenarios"]
        print(t, [s[k]["return_10y"] for k in ("bear", "base", "bull")], "lopsided", r["lopsided_on_price"], (r.get("uw2") or {}).get("S2_bear_return_from_mean3"))
    (HERE / "cl1_uw.json").write_text(json.dumps({"plan": "CL1_PLAN.md", "influence": "SHADOW_ONLY", "companies": out}, indent=1, sort_keys=True, default=str) + "\n")


if __name__ == "__main__":
    {"fetch": fetch, "screen": screen, "tenk": tenk, "underwrite": underwrite}[sys.argv[1]]()
