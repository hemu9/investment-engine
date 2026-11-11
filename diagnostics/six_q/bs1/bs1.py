"""BS-1 (BS1_PLAN.md): AI-demand blind spots. Existing code, unchanged, on new companies.

    python3 -I diagnostics/six_q/bs1/bs1.py sec        # submissions + companyfacts
    python3 -I diagnostics/six_q/bs1/bs1.py prices     # 370-day daily charts, at or after 16:30 New York
    python3 -I diagnostics/six_q/bs1/bs1.py screen     # SQ-3 compute3 -> bs1_sq3.json
    python3 -I diagnostics/six_q/bs1/bs1.py tenk       # 10-Ks for companies reaching UW-1 (Q1 green on both bases)
    python3 -I diagnostics/six_q/bs1/bs1.py run        # UW-1 underwrite + data-centre count + UW-2 stress + checks -> bs1_output.json
"""

import datetime as dt
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "uw1"))
sys.path.insert(0, str(HERE.parent / "uw2"))
sys.path.insert(0, str(HERE.parents[1] / "net_pilot"))
import sixq as s1  # noqa: E402
import sixq3 as s3  # noqa: E402
import sixq_fetch as f  # noqa: E402
import textify  # noqa: E402
import uw1  # noqa: E402
import uw2  # noqa: E402
import uw2_checks  # noqa: E402

f.CAPS.update({"sec": 500, "yahoo": 350})  # BS1_PLAN.md
U = json.loads((HERE / "bs1_universe.json").read_text())
GROUP = {t: g for g, v in U["groups"].items() for t in v["tickers"]}
GREEN = "Price needs common growth"
DC = re.compile(r"(?<![A-Za-z])data cent(?:er|re)s?(?![A-Za-z])", re.I)


def sec():
    exc = f._excluded_ciks()
    for t in sorted(GROUP):
        cik = uw1.CMAP[t]
        for kind, url in (("submissions", f"https://data.sec.gov/submissions/CIK{cik:010d}.json"),
                          ("companyfacts", f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")):
            local = f"sec/{kind}/CIK{cik:010d}.json"
            if not s1.has_file(f"data/six_q/raw/{local}"):
                f._get("sec", url, local, f"{kind} {t} (BS-1)", f.SEC_UA, exc)


def prices():
    ny = dt.datetime.now(s1.NY)
    if (ny.hour, ny.minute) < (16, 30) and ny.date() == dt.date(2026, 11, 10):
        raise SystemExit("too early: BS-1 prices are fetched at or after 16:30 New York")
    exc = f._excluded_ciks()
    now = dt.datetime.now(dt.timezone.utc)
    p1, p2 = int((now - dt.timedelta(days=370)).timestamp()), int(now.timestamp())
    for t in sorted(GROUP):
        if not s1.has_file(f"data/six_q/raw/prices/bs1/{t}.json"):
            f._get("yahoo", f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1={p1}&period2={p2}&interval=1d",
                   f"prices/bs1/{t}.json", f"price {t} 370d (BS-1)", f.YAHOO_UA, exc)


def reset(chart, close):
    try:
        cl = [c for c in chart["chart"]["result"][0]["indicators"]["quote"][0]["close"] if c is not None]
    except (KeyError, IndexError, TypeError):
        return None
    if not cl or close is None:
        return None
    hi = max(cl)
    return {"high_close_370d": round(hi, 4), "below_high": round(1 - close / hi, 4), "n_days": len(cl)}


def screen():
    br = s1.base_rates()
    cpi = s1.bls_deflator(s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_2015.json"), s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_latest.json"))
    out = {}
    for t in sorted(GROUP):
        cik = uw1.CMAP[t]
        sub = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{cik:010d}.json"))
        cf = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"))
        pf = f"data/six_q/raw/prices/bs1/{t}.json"
        chart = json.loads(s1.load_verified(pf))
        ip = s3.intraday_price(chart)  # BS1-AM-1: the 2026-11-10 closing print when the daily bar has no close yet
        price = ip if ip and ip[0] >= "2026-11-10 16:00 New York" else s3.completed_close(chart, s1.fetched_at(pf))
        try:
            sq = s3.compute3(t, sub, cf, price, cpi["deflator_to_2015"], br, dt.date(2026, 11, 10))
        except Exception as exc:  # reported, not hidden
            sq = {"ticker": t, "status": f"error: {type(exc).__name__}: {exc}"}
        sq["group"] = GROUP[t]
        sq["valuation_reset"] = reset(chart, price[1] if price else None)
        sq["companyfacts_fetched_utc"] = s1.fetched_at(f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json").isoformat()
        out[t] = sq
        q1 = sq.get("Q1") or {}
        print(t, sq["status"], (q1.get("strict") or {}).get("label"), "|", (q1.get("upkeep") or {}).get("label"), sq["valuation_reset"])
    (HERE / "bs1_sq3.json").write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")


def reaches_uw1(sq):
    q1 = sq.get("Q1") or {}
    return sq.get("status") == "included" and all((q1.get(b) or {}).get("label") == GREEN for b in ("strict", "upkeep"))


def tenk():
    sq = json.loads((HERE / "bs1_sq3.json").read_text())
    exc = f._excluded_ciks()
    for t in sorted(t for t, r in sq.items() if reaches_uw1(r)):
        _, k, doc = uw1.tenk(t)
        local = f"sec/filings/uw1/{t}_10k.htm"
        if not s1.has_file(f"data/six_q/raw/{local}"):
            f._get("sec", f"https://www.sec.gov/Archives/edgar/data/{uw1.CMAP[t]}/{k['accessionNumber'].replace('-', '')}/{doc}",
                   local, f"10-K {t} (BS-1)", f.SEC_UA, exc)


def run():
    sq = json.loads((HERE / "bs1_sq3.json").read_text())
    br = s1.base_rates()
    out = {}
    for t in sorted(t for t, r in sq.items() if reaches_uw1(r)):
        if not s1.has_file(f"data/six_q/raw/sec/filings/uw1/{t}_10k.htm"):
            out[t] = {"status": "10-K not fetched (cap or failure)"}
            continue
        r = uw1.underwrite(t, sq[t], "close", br)
        text = re.sub(r"\s+", " ", textify.render(s1.load_verified(f"data/six_q/raw/sec/filings/uw1/{t}_10k.htm")))
        r["data_center_mentions"] = len(DC.findall(text))
        r["valuation_reset"] = sq[t]["valuation_reset"]
        if r["lopsided_on_price"]:
            r["uw2"] = uw2.stress(r)
            r["uw2_checks"] = uw2_checks.check(t, r["uw2"]["owner_cash_used_usd_m"])
        out[t] = r
        s = r["scenarios"]
        print(t, [s[k]["return_10y"] for k in ("bear", "base", "bull")], r["lopsided_on_price"], "AI", r["ai_mentions"], "DC", r["data_center_mentions"],
              (r.get("uw2") or {}).get("S1_breakeven_yearly_change"), (r.get("uw2") or {}).get("S2_bear_return_from_mean3"))
    (HERE / "bs1_output.json").write_text(json.dumps({"plan": "BS1_PLAN.md", "influence": "SHADOW_ONLY", "companies": out},
                                                     indent=1, sort_keys=True, default=str) + "\n")


if __name__ == "__main__":
    {"sec": sec, "prices": prices, "screen": screen, "tenk": tenk, "run": run}[sys.argv[1]]()
