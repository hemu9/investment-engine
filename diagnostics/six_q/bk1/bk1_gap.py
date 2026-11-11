"""BK1-AM-1: Forms 4 filed after 2026-09-30 for the survivors (ADBE, GDDY, ACM), fetched as raw XML and parsed for codes P and S.

    python3 -I diagnostics/six_q/bk1/bk1_gap.py fetch
    python3 -I diagnostics/six_q/bk1/bk1_gap.py run    -> bk1_gap.json
"""

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent / "uw1")]
import sixq as s1  # noqa: E402
import sixq_fetch as f  # noqa: E402
import uw1  # noqa: E402

f.CAPS.update({"sec": 520})
SURV = ("ADBE", "GDDY", "ACM")
AFTER = "2026-09-30"


def forms(t):
    sub = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{uw1.CMAP[t]:010d}.json"))
    r = sub["filings"]["recent"]
    return [(r["filingDate"][i], r["accessionNumber"][i], r["primaryDocument"][i].split("/")[-1]) for i, fm in enumerate(r["form"]) if fm == "4" and r["filingDate"][i] > AFTER]


def fetch():
    exc = f._excluded_ciks()
    for t in SURV:
        for fd, acc, doc in forms(t):
            local = f"sec/insider/gap/{t}_{acc}.xml"
            if not s1.has_file(f"data/six_q/raw/{local}"):
                f._get("sec", f"https://www.sec.gov/Archives/edgar/data/{uw1.CMAP[t]}/{acc.replace('-', '')}/{doc}", local, f"Form 4 {t} {fd} (BK1-AM-1)", f.SEC_UA, exc)


def txt(e, path):
    x = e.find(path)
    return x.text.strip() if x is not None and x.text else None


def run():
    out = {}
    for t in SURV:
        rows = []
        for fd, acc, doc in forms(t):
            root = ET.fromstring(s1.load_verified(f"data/six_q/raw/sec/insider/gap/{t}_{acc}.xml"))
            owner = txt(root, "reportingOwner/reportingOwnerId/rptOwnerName")
            rel = root.find("reportingOwner/reportingOwnerRelationship")
            roles = [k for k in ("isDirector", "isOfficer", "isTenPercentOwner") if rel is not None and txt(rel, k) in ("1", "true")]
            title = txt(root, "reportingOwner/reportingOwnerRelationship/officerTitle")
            for tr in root.findall("nonDerivativeTable/nonDerivativeTransaction"):
                code = txt(tr, "transactionCoding/transactionCode")
                if code not in ("P", "S"):
                    continue
                sh = float(txt(tr, "transactionAmounts/transactionShares/value") or 0)
                px = txt(tr, "transactionAmounts/transactionPricePerShare/value")
                px = float(px) if px else None
                rows.append({"filing_date": fd, "accession": acc, "owner": owner, "roles": roles, "title": title, "code": code,
                             "date": txt(tr, "transactionDate/value"), "shares": sh, "price": px, "value": round(sh * px, 2) if px else None,
                             "plan_10b5_1": txt(root, "aff10b5One")})
        out[t] = {"forms4_read": len(forms(t)), "purchases": [r for r in rows if r["code"] == "P"], "sales": [r for r in rows if r["code"] == "S"]}
        p, s = out[t]["purchases"], out[t]["sales"]
        print(t, "forms", len(forms(t)), "buys", len(p), round(sum(r["value"] or 0 for r in p)), "sales", len(s), round(sum(r["value"] or 0 for r in s)))
        for r in p + s:
            print("   ", r["code"], r["date"], r["owner"], r["roles"], r["title"], r["shares"], r["price"], r["value"])
    (HERE / "bk1_gap.json").write_text(json.dumps({"amendment": "BK1-AM-1", "after": AFTER, "companies": out}, indent=1) + "\n")


if __name__ == "__main__":
    {"fetch": fetch, "run": run}[sys.argv[1]]()
