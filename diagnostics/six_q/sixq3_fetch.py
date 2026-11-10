"""SQ-3 data (SQ3_RULES.md): SEC files for the AI set's added tickers, and closing prices for the whole AI set.
Caps raised by SQ-3: SEC 400 and Yahoo 250 in total. Excluded companies are still refused by sixq_fetch._get.

    python3 -I diagnostics/six_q/sixq3_fetch.py sec
    python3 -I diagnostics/six_q/sixq3_fetch.py prices   # at or after 16:30 New York
"""

import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sixq as s1  # noqa: E402
import sixq3  # noqa: E402
import sixq_fetch as f  # noqa: E402

f.CAPS.update({"sec": 400, "yahoo": 350})  # yahoo 350: SQ3-AM-5 (owner: live prices now, closes later)


def sec() -> None:
    cmap = s1.cik_map(json.loads(s1.load_verified("data/six_q/raw/sec/company_tickers.json")))
    exc = f._excluded_ciks()
    for t in sorted(sixq3.ai_set()):
        cik = cmap[t]
        for kind, url in (("submissions", f"https://data.sec.gov/submissions/CIK{cik:010d}.json"),
                          ("companyfacts", f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")):
            local = f"sec/{kind}/CIK{cik:010d}.json"
            if not s1.has_file(f"data/six_q/raw/{local}"):
                f._get("sec", url, local, f"{kind} {t} (SQ-3 AI set)", f.SEC_UA, exc)


def prices() -> None:
    ny = dt.datetime.now(s1.NY)
    if (ny.hour, ny.minute) < (16, 30):
        raise SystemExit(f"too early: {ny:%H:%M} New York; SQ-3 prices are fetched at or after 16:30")
    exc = f._excluded_ciks()
    now = dt.datetime.now(dt.timezone.utc)
    p1, p2 = int((now - dt.timedelta(days=10)).timestamp()), int(now.timestamp())
    for t in sorted(sixq3.ai_set()):
        if not s1.has_file(f"data/six_q/raw/prices/sq3/{t}.json"):
            f._get("yahoo", f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1={p1}&period2={p2}&interval=1d",
                   f"prices/sq3/{t}.json", f"price {t} (SQ-3 close 2026-11-10)", f.YAHOO_UA, exc)


def intraday() -> None:
    """SQ3-AM-5: the owner asked for the page now, before the close. The latest provider price, labelled with its time."""
    exc = f._excluded_ciks()
    now = dt.datetime.now(dt.timezone.utc)
    p1, p2 = int((now - dt.timedelta(days=10)).timestamp()), int(now.timestamp())
    for t in sorted(sixq3.ai_set()):
        if not s1.has_file(f"data/six_q/raw/prices/sq3_intraday/{t}.json"):
            f._get("yahoo", f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1={p1}&period2={p2}&interval=1d",
                   f"prices/sq3_intraday/{t}.json", f"price {t} intraday (SQ3-AM-5)", f.YAHOO_UA, exc)


if __name__ == "__main__":
    {"sec": sec, "prices": prices, "intraday": intraday}[sys.argv[1]]()
