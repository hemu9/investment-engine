"""CB-1 (CB1_PLAN.md): fetch Cerebras data. Stage 'index': submissions + companyfacts. Stage 'docs': 10-K, 10-Q, 424B4. Stage 'price': Yahoo chart."""

import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ)]
import sixq as s1  # noqa: E402
import sixq_fetch as f  # noqa: E402

f.CAPS.update({"sec": 2400, "yahoo": 1300})
CIK, T = 2021728, "CBRS"


def index():
    exc = f._excluded_ciks()
    for kind, url in (("submissions", f"https://data.sec.gov/submissions/CIK{CIK:010d}.json"),
                      ("companyfacts", f"https://data.sec.gov/api/xbrl/companyfacts/CIK{CIK:010d}.json")):
        lf = f"sec/{kind}/CIK{CIK:010d}.json"
        if not s1.has_file(f"data/six_q/raw/{lf}"):
            f._get("sec", url, lf, f"{kind} CIK{CIK} (CB-1)", f.SEC_UA, exc)


def filings():
    sub = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{CIK:010d}.json"))
    r = sub["filings"]["recent"]
    return sub, [(r["filingDate"][i], r["form"][i], r["accessionNumber"][i], r["primaryDocument"][i], r["reportDate"][i]) for i in range(len(r["form"]))]


def docs():
    exc = f._excluded_ciks()
    _, rows = filings()
    pick = {}
    for form, key in (("10-K", "10k"), ("10-Q", "10q"), ("424B4", "424b4")):
        xs = [x for x in rows if x[1] == form]
        if xs:
            pick[key] = max(xs)
    if "10k" in pick and "10q" in pick and pick["10q"][0] < pick["10k"][0]:
        del pick["10q"]
    for key, (fd, form, acc, doc, _) in pick.items():
        lf = f"sec/filings/uw1/{T}_10k.htm" if key == "10k" else f"sec/filings/cb1/{T}_{key}_{fd}.htm"
        if not s1.has_file(f"data/six_q/raw/{lf}"):
            f._get("sec", f"https://www.sec.gov/Archives/edgar/data/{CIK}/{acc.replace('-', '')}/{doc}", lf, f"{form} {T} {fd} (CB-1)", f.SEC_UA, exc)


def price():
    exc = f._excluded_ciks()
    p1 = int(dt.datetime(2024, 1, 1, tzinfo=dt.timezone.utc).timestamp())
    p2 = int(dt.datetime.now(dt.timezone.utc).timestamp())
    f._get("yahoo", f"https://query1.finance.yahoo.com/v8/finance/chart/{T}?period1={p1}&period2={p2}&interval=1d&events=div%7Csplit",
           f"prices/cb1/{T}.json", f"price {T} since listing with events (CB-1)", f.YAHOO_UA, exc)


if __name__ == "__main__":
    {"index": index, "docs": docs, "price": price}[sys.argv[1]]()
