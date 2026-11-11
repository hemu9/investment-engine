"""DD-1 (DD1_PLAN.md): fetch and mechanical extraction for ADBE and GDDY.

    python3 -I diagnostics/six_q/dd1/dd1.py fetch     # 2026 10-Qs + insider data-set page
    python3 -I diagnostics/six_q/dd1/dd1.py insider   # the four latest Form 3/4/5 data sets listed on that page
    python3 -I diagnostics/six_q/dd1/dd1.py extract   # keyword sentences -> dd1_extract.json
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / "net_pilot"))
import sixq as s1  # noqa: E402
import sixq_fetch as f  # noqa: E402
import textify  # noqa: E402

CIK = {"ADBE": 796343, "GDDY": 1609711}
QTRS = {"ADBE": ["2026-02-27", "2026-05-29", "2026-08-28"], "GDDY": ["2026-03-31", "2026-06-30", "2026-09-30"]}
KEYWORDS = {
    "ADBE": ["ARR", "annualized recurring revenue", "subscription revenue", "Creative Cloud", "Document Cloud", "Firefly", "generative AI", "seats", "pricing"],
    "GDDY": ["customers", "ARPU", "average revenue per user", "bookings", "retention", "renewal", "pricing", "Airo"],
}
INSIDER_PAGE = "https://www.sec.gov/data-research/sec-markets-data/insider-transactions-data-sets"


def docs(t):
    sub = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{CIK[t]:010d}.json"))
    r = sub["filings"]["recent"]
    out = []
    for q in QTRS[t]:
        i = next(i for i, fm in enumerate(r["form"]) if fm == "10-Q" and r["reportDate"][i] == q)
        out.append((q, r["accessionNumber"][i], r["primaryDocument"][i], r["filingDate"][i]))
    return out


def fetch():
    exc = f._excluded_ciks()
    for t in CIK:
        for q, acc, doc, _ in docs(t):
            local = f"sec/filings/dd1/{t}_10q_{q}.htm"
            if not s1.has_file(f"data/six_q/raw/{local}"):
                f._get("sec", f"https://www.sec.gov/Archives/edgar/data/{CIK[t]}/{acc.replace('-', '')}/{doc}", local, f"10-Q {t} {q} (DD-1)", f.SEC_UA, exc)
    if not s1.has_file("data/six_q/raw/sec/insider/insider_page.html"):
        f._get("sec", INSIDER_PAGE, "sec/insider/insider_page.html", "insider-transactions data-set page (DD-1)", f.SEC_UA, exc)


def insider_links():
    page = s1.load_verified("data/six_q/raw/sec/insider/insider_page.html").decode("utf-8", "replace")
    links = sorted(set(re.findall(r'href="([^"]*?(\d{4}q[1-4])_form345\.zip)"', page)), key=lambda x: x[1])
    return [(("https://www.sec.gov" + u) if u.startswith("/") else u, q) for u, q in links][-4:]


def insider():
    exc = f._excluded_ciks()
    for url, q in insider_links():
        local = f"sec/insider/{q}_form345.zip"
        if not s1.has_file(f"data/six_q/raw/{local}"):
            f._get("sec", url, local, f"Form 3/4/5 data set {q} (DD-1)", f.SEC_UA, exc)


def doc_texts(t):
    out = {"10-K FY2025": re.sub(r"\s+", " ", textify.render(s1.load_verified(f"data/six_q/raw/sec/filings/uw1/{t}_10k.htm")))}
    for q, *_ in docs(t):
        out[f"10-Q {q}"] = re.sub(r"\s+", " ", textify.render(s1.load_verified(f"data/six_q/raw/sec/filings/dd1/{t}_10q_{q}.htm")))
    return out


def sentences(text):
    for m in re.finditer(r"[^.;•]*?(?:\.(?=\s+[A-Z(“\"•])|;|•|$)", text):
        s = m.group(0).strip()
        if 20 <= len(s) <= 1200:
            yield m.start(), s


def extract():
    res = {}
    for t, kws in KEYWORDS.items():
        res[t] = {}
        for name, text in doc_texts(t).items():
            hits = []
            for pos, s in sentences(text):
                found = [k for k in kws if re.search(r"(?<![A-Za-z])" + re.escape(k) + r"(?![A-Za-z])", s)]
                if found and re.search(r"\d", s):
                    hits.append({"pos": pos, "keywords": found, "sentence": s})
            res[t][name] = hits
            print(t, name, len(text), "sentences with keyword and a number:", len(hits))
    (HERE / "dd1_extract.json").write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    {"fetch": fetch, "insider": insider, "extract": extract}[sys.argv[1]]()
