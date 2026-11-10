"""Ameresco data (AMRC_PLAN.md): 3 SEC requests and 1 Yahoo request through sixq_fetch._get (caps, manifest, exclusions)."""

import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sixq_fetch as f  # noqa: E402

CIK = 1488139
RELEASE = "https://www.sec.gov/Archives/edgar/data/0001488139/000162828026072159/amrc_20260930x8-kxexx991.htm"


def main() -> None:
    exc = f._excluded_ciks()
    for kind, url in (("submissions", f"https://data.sec.gov/submissions/CIK{CIK:010d}.json"),
                      ("companyfacts", f"https://data.sec.gov/api/xbrl/companyfacts/CIK{CIK:010d}.json")):
        f._get("sec", url, f"sec/{kind}/CIK{CIK:010d}.json", f"{kind} AMRC (owner addition)", f.SEC_UA, exc)
    f._get("sec", RELEASE, "sec/filings/amrc_q3_2026_ex99.htm", "AMRC Q3 2026 earnings release (owner addition)", f.SEC_UA, exc)
    now = dt.datetime.now(dt.timezone.utc)
    p1, p2 = int((now - dt.timedelta(days=15)).timestamp()), int(now.timestamp())
    f._get("yahoo", f"https://query1.finance.yahoo.com/v8/finance/chart/AMRC?period1={p1}&period2={p2}&interval=1d",
           "prices/AMRC.json", "price AMRC (owner addition)", f.YAHOO_UA, exc)


if __name__ == "__main__":
    main()
