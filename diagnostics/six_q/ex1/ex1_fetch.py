"""EX-1 (EX1_PLAN.md) part E fetches: 8-K 5.07 documents, 13D (all) and 13G (12 most recent) primary XML, 13F data-set page and zips."""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ)]
import sixq as s1  # noqa: E402
import sixq_fetch as f  # noqa: E402

f.CAPS.update({"sec": 2400})
CO = {"FIX": 1035983, "SANM": 897723, "IESC": 1048268}
SINCE = "2024-11-13"


def rows(cik):
    r = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{cik:010d}.json"))["filings"]["recent"]
    return [(r["filingDate"][i], r["form"][i], r["accessionNumber"][i], r["primaryDocument"][i], r["items"][i]) for i in range(len(r["form"]))]


def get(url, lf, purpose):
    if not s1.has_file(f"data/six_q/raw/{lf}"):
        f._get("sec", url, lf, purpose, f.SEC_UA, f._excluded_ciks())


def filings():
    for t, cik in CO.items():
        rs = rows(cik)
        v = max(x for x in rs if x[1] == "8-K" and "5.07" in (x[4] or "").split(","))
        get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{v[2].replace('-', '')}/{v[3]}", f"sec/filings/ex1/{t}_507_{v[0]}.htm", f"8-K 5.07 {t} {v[0]} (EX-1)")
        d13 = [x for x in rs if x[0] >= SINCE and "13D" in x[1]]
        g13 = sorted([x for x in rs if x[0] >= SINCE and "13G" in x[1]], reverse=True)[:12]
        for x in d13 + g13:
            doc = x[3].split("/")[-1] if x[3].startswith("xsl") else x[3]
            kind = "13D" if "13D" in x[1] else "13G"
            get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{x[2].replace('-', '')}/{doc}", f"sec/filings/ex1/{t}_{kind}_{x[2]}_{doc}", f"{x[1]} {t} {x[0]} (EX-1)")


def f13_page():
    get("https://www.sec.gov/data-research/sec-markets-data/form-13f-data-sets", "sec/13f/data_sets_page.html", "13F data sets page (EX-1)")
    page = s1.load_verified("data/six_q/raw/sec/13f/data_sets_page.html").decode("utf-8", "replace")
    links = sorted(set(re.findall(r'href="([^"]+form13f\.zip)"', page)))
    print(len(links), "zip links; latest:", links[-6:])
    return links


def f13_zips(names):
    for n in names:
        url = n if n.startswith("http") else "https://www.sec.gov" + n
        get(url, f"sec/13f/{url.split('/')[-1]}", f"13F data set {url.split('/')[-1]} (EX-1)")


if __name__ == "__main__":
    {"filings": filings, "page": f13_page, "zips": lambda: f13_zips(sys.argv[2:])}[sys.argv[1]]()
