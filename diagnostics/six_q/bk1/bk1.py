"""BK-1 (BK1_PLAN.md): insider open-market trades from SEC Form 3/4/5 data sets.

    python3 -I diagnostics/six_q/bk1/bk1.py fetch
    python3 -I diagnostics/six_q/bk1/bk1.py run      -> bk1_output.json
"""

import csv
import datetime as dt
import io
import json
import re
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "uw1"))
import sixq as s1  # noqa: E402
import sixq_fetch as f  # noqa: E402
import uw1  # noqa: E402

f.CAPS.update({"sec": 500})
PAGE = "https://www.sec.gov/data-research/sec-markets-data/insider-transactions-data-sets"
OLD_PAGE = "https://www.sec.gov/dera/data/form-345"
csv.field_size_limit(10**8)


def links():
    for name in ("insider_page.html", "insider_page_old.html"):
        lf = f"data/six_q/raw/sec/insider/{name}"
        if s1.has_file(lf):
            page = s1.load_verified(lf).decode("utf-8", "replace")
            ls = sorted(set(re.findall(r'href="([^"]*?(\d{4}q[1-4])_form345\.zip)"', page)), key=lambda x: x[1])
            if ls:
                return [(("https://www.sec.gov" + u) if u.startswith("/") else u, q) for u, q in ls][-4:]
    return []


def fetch():
    exc = f._excluded_ciks()
    if not s1.has_file("data/six_q/raw/sec/insider/insider_page.html"):
        f._get("sec", PAGE, "sec/insider/insider_page.html", "insider-transactions data-set page (BK-1)", f.SEC_UA, exc)
    if not links() and not s1.has_file("data/six_q/raw/sec/insider/insider_page_old.html"):
        f._get("sec", OLD_PAGE, "sec/insider/insider_page_old.html", "insider data-set page, former address (BK-1)", f.SEC_UA, exc)
    ls = links()
    print("links:", ls)
    for url, q in ls:
        local = f"sec/insider/{q}_form345.zip"
        if not s1.has_file(f"data/six_q/raw/{local}"):
            f._get("sec", url, local, f"Form 3/4/5 data set {q} (BK-1)", f.SEC_UA, exc)


def companies():
    out = {}
    c3 = json.loads((HERE.parent / "sixq3_output.json").read_text())["companies"]
    for t, r in c3.items():
        if r.get("status") == "included":
            out[t] = {"source": "SQ-3 AI set", "group": r.get("group")}
    b1 = json.loads((HERE.parent / "bs1" / "bs1_sq3.json").read_text())
    for t, r in b1.items():
        if r.get("status") == "included" and t != "NTNX":
            out[t] = {"source": "BS-1 blind spots", "group": r.get("group")}
    out["TTAN"] = {"source": "ServiceTitan (owner addition)", "group": "Owner addition: software for trade contractors"}
    for t in out:
        out[t]["cik"] = uw1.CMAP[t]
    return out


def tsv(z, name):
    n = next(x for x in z.namelist() if x.upper().endswith(name))
    return csv.DictReader(io.TextIOWrapper(z.open(n), encoding="utf-8", errors="replace"), delimiter="\t")


def iso(x):
    """SEC data-set dates are DD-MON-YYYY."""
    try:
        return dt.datetime.strptime(x.strip(), "%d-%b-%Y").date().isoformat()
    except (AttributeError, ValueError):
        return None


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def run():
    comp = companies()
    by_cik = {v["cik"]: t for t, v in comp.items()}
    trades, window = [], []
    for url, q in links():
        z = zipfile.ZipFile(io.BytesIO(s1.load_verified(f"data/six_q/raw/sec/insider/{q}_form345.zip")))
        subs = {}
        for r in tsv(z, "SUBMISSION.TSV"):
            if iso(r["FILING_DATE"]):
                window.append(iso(r["FILING_DATE"]))
            try:
                cik = int(r["ISSUERCIK"])
            except ValueError:
                continue
            if cik in by_cik:
                subs[r["ACCESSION_NUMBER"]] = (by_cik[cik], iso(r["FILING_DATE"]), r["DOCUMENT_TYPE"])
        owners = {}
        for r in tsv(z, "REPORTINGOWNER.TSV"):
            if r["ACCESSION_NUMBER"] in subs:
                owners.setdefault(r["ACCESSION_NUMBER"], []).append({"name": r.get("RPTOWNERNAME"), "cik": r.get("RPTOWNERCIK"),
                                                                     "relationship": r.get("RPTOWNER_RELATIONSHIP"), "title": r.get("RPTOWNER_TITLE")})
        for r in tsv(z, "NONDERIV_TRANS.TSV"):
            a = r["ACCESSION_NUMBER"]
            if a in subs and r.get("TRANS_CODE") in ("P", "S"):
                t, fd, doc = subs[a]
                sh, px = num(r.get("TRANS_SHARES")), num(r.get("TRANS_PRICEPERSHARE"))
                trades.append({"ticker": t, "accession": a, "filing_date": fd, "form": doc, "dataset": q, "code": r["TRANS_CODE"],
                               "trans_date": iso(r.get("TRANS_DATE")), "shares": sh, "price": px, "value": sh * px if sh and px else None,
                               "acq_disp": r.get("TRANS_ACQUIRED_DISP_CD"), "owners": owners.get(a, [])})
    win = (min(window), max(window)) if window else (None, None)
    res = {}
    for t, v in sorted(comp.items()):
        tt = [x for x in trades if x["ticker"] == t]
        rec = {"source": v["source"], "group": v["group"]}
        for code, key in (("P", "purchases"), ("S", "sales")):
            xs = [x for x in tt if x["code"] == code]
            people = {}
            for x in xs:
                for o in x["owners"] or [{"name": "(unknown)", "relationship": None, "title": None}]:
                    people.setdefault(o["name"], {"relationship": o["relationship"], "title": o["title"], "value": 0.0, "shares": 0.0, "n": 0, "latest": ""})
                    p = people[o["name"]]
                    p["value"] += x["value"] or 0.0; p["shares"] += x["shares"] or 0.0; p["n"] += 1
                    p["latest"] = max(p["latest"], x["trans_date"] or "")
            rec[key] = {"n_transactions": len(xs), "n_people": len(people), "value_usd": round(sum(x["value"] or 0 for x in xs), 0),
                        "shares": round(sum(x["shares"] or 0 for x in xs), 0), "latest": max((x["trans_date"] or "" for x in xs), default=None),
                        "people": {k: {**p, "value": round(p["value"], 0), "shares": round(p["shares"], 0)} for k, p in sorted(people.items())}}
        res[t] = rec
    # the gap: Forms 4 filed after the window, from submissions on disk (type and date only)
    for t, v in comp.items():
        sub = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{v['cik']:010d}.json"))
        r = sub["filings"]["recent"]
        res[t]["forms4_after_window"] = sum(1 for i, fm in enumerate(r["form"]) if fm == "4" and win[1] and r["filingDate"][i] > win[1])
        res[t]["submissions_fetched_utc"] = s1.fetched_at(f"data/six_q/raw/sec/submissions/CIK{v['cik']:010d}.json").isoformat()
    out = {"plan": "BK1_PLAN.md", "influence": "SHADOW_ONLY", "window_filing_dates": win, "datasets": [q for _, q in links()],
           "companies": res, "purchase_detail": sorted((x for x in trades if x["code"] == "P"), key=lambda x: (x["ticker"], x["trans_date"] or ""))}
    (HERE / "bk1_output.json").write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    print("window", win, "companies", len(res), "with purchases:", sorted(t for t, r in res.items() if r["purchases"]["n_transactions"]))


if __name__ == "__main__":
    {"fetch": fetch, "run": run}[sys.argv[1]]()
