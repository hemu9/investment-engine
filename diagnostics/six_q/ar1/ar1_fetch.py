"""AR-1 (AR1_PLAN.md): fetch Agility filings and prices within the caps. Stages: docs, exhibits, price."""

import datetime as dt
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ)]
import sixq as s1  # noqa: E402
import sixq_fetch as f  # noqa: E402

f.CAPS.update({"sec": 2400, "yahoo": 1300})
CIK = 2074973
BASE = f"https://www.sec.gov/Archives/edgar/data/{CIK}"
DOCS = [("10q", "0001213900-26-119801", "ea0311936-10q_agility.htm"), ("8k_close", "0001213900-26-116898", "ea0311204-8k_churchill11.htm"),
        ("424b3", "0001213900-26-109058", "ea0297114-07.htm"), ("s1a", "0001213900-26-118037", "ea0311221-s1_agility.htm"),
        ("s1b", "0001213900-26-118025", "ea0311220-s1_agility.htm")]


def get(url, lf, why):
    if not s1.has_file(f"data/six_q/raw/{lf}"):
        f._get("sec", url, lf, why, f.SEC_UA, f._excluded_ciks())
    return s1.load_verified(f"data/six_q/raw/{lf}")


def docs():
    get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{CIK:010d}.json", f"sec/companyfacts/CIK{CIK:010d}.json", "companyfacts Agility (AR-1)")
    for key, acc, doc in DOCS:
        get(f"{BASE}/{acc.replace('-', '')}/{doc}", f"sec/filings/ar1/AGLT_{key}.htm", f"{key} Agility (AR-1)")


def exhibits():
    acc = "0001213900-26-119809"
    idx = get(f"{BASE}/{acc.replace('-', '')}/{acc}-index.htm", "sec/filings/ar1/AGLT_8ka_index.htm", "8-K/A index Agility (AR-1)")
    rows = re.findall(r'<tr[^>]*>(.*?)</tr>', idx.decode(errors="replace") if isinstance(idx, bytes) else idx, re.S)
    ex = []
    for r in rows:
        m = re.search(r'href="([^"]+\.htm)"', r)
        t = re.findall(r'<td[^>]*>(.*?)</td>', r, re.S)
        if m and t and "ex99" in m.group(1).lower():
            ex.append((m.group(1), re.sub("<[^>]+>", "", " | ".join(t))[:160]))
    print(json.dumps(ex, indent=1))
    for href, _ in ex[:3]:
        name = href.rsplit("/", 1)[-1]
        get(f"https://www.sec.gov{href}" if href.startswith("/") else f"{BASE}/{acc.replace('-', '')}/{href}", f"sec/filings/ar1/AGLT_8ka_{name}", f"8-K/A exhibit {name} (AR-1)")


def price():
    p1 = int(dt.datetime(2025, 12, 1, tzinfo=dt.timezone.utc).timestamp())
    p2 = int(dt.datetime.now(dt.timezone.utc).timestamp())
    for t in ("AGLT", "AGLTW"):
        lf = f"prices/ar1/{t}.json"
        if not s1.has_file(f"data/six_q/raw/{lf}"):
            f._get("yahoo", f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1={p1}&period2={p2}&interval=1d&events=div%7Csplit",
                   lf, f"price {t} (AR-1)", f.YAHOO_UA, f._excluded_ciks())


if __name__ == "__main__":
    for st in sys.argv[1:]:
        {"docs": docs, "exhibits": exhibits, "price": price}[st]()
