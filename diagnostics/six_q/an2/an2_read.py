"""AN-2 Part R: fetch the latest 10-Q/10-K for the 12 multi-flag companies (plus Gold.com's 8-K item 4.01) and extract keyword sentences."""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402
import sixq_fetch as f  # noqa: E402
import textify  # noqa: E402
import textsplit  # noqa: E402

f.CAPS.update({"sec": 2400})
KW = ["inventory", "inventories", "receivable", "receivables", "contract liabilities", "deferred revenue", "remaining performance obligation", "remaining performance obligations",
      "acquisition", "business combination", "notes", "convertible", "credit agreement", "term loan", "shares issued", "at-the-market",
      "impairment", "going concern", "material weakness", "customer concentration", "purchase obligation", "purchase obligations", "supply",
      "disagreement", "disagreements", "reportable event", "reportable events"]


def targets():
    C = json.loads((SQ / "an1" / "an1_output.json").read_text())["companies"]
    return sorted(((int(k), r) for k, r in C.items() if len(r.get("flags") or {}) >= 3), key=lambda x: x[1]["name"])


def docs(cik):
    sub = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{cik:010d}.json"))
    r = sub["filings"]["recent"]
    rows = [(r["filingDate"][i], r["form"][i], r["accessionNumber"][i], r["primaryDocument"][i], r["items"][i]) for i in range(len(r["form"]))]
    periodic = max((x for x in rows if x[1] in ("10-Q", "10-K")), key=lambda x: x[0])
    out = [("periodic", periodic)]
    if "Gold.com" in (sub.get("name") or ""):
        a1 = [x for x in rows if x[1].startswith("8-K") and "4.01" in (x[4] or "").split(",") and x[0] >= "2026-05-01"]
        if a1:
            out.append(("auditor_8k", max(a1)))
    return out


def fetch():
    exc = f._excluded_ciks()
    for cik, r in targets():
        for kind, (fd, form, acc, doc, _) in docs(cik):
            lf = f"sec/filings/an2/CIK{cik}_{kind}_{fd}.htm"
            if not s1.has_file(f"data/six_q/raw/{lf}"):
                f._get("sec", f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/{doc}", lf, f"{form} {r['name'][:30]} {fd} (AN-2 R)", f.SEC_UA, exc)


def extract():
    out = {}
    for cik, r in targets():
        out[str(cik)] = {"name": r["name"], "flags": sorted(r["flags"]), "docs": {}}
        for kind, (fd, form, acc, doc, _) in docs(cik):
            lf = f"data/six_q/raw/sec/filings/an2/CIK{cik}_{kind}_{fd}.htm"
            if not s1.has_file(lf):
                continue
            tx = re.sub(r"\s+", " ", textify.render(s1.load_verified(lf)))
            hits = [s for _, s in textsplit.sentences(tx, KW) if any(re.search(r"(?<![A-Za-z])" + re.escape(k) + r"(?![A-Za-z])", s, re.I) for k in KW)]
            out[str(cik)]["docs"][kind] = {"form": form, "filed": fd, "accession": acc, "n_chars": len(tx), "hits": hits}
            print(r["name"][:30], kind, form, fd, len(tx), "hits", len(hits))
    (HERE / "an2_extract.json").write_text(json.dumps(out, indent=1) + "\n")


def text(cik, kind):
    import glob
    p = sorted(glob.glob(f"data/six_q/raw/sec/filings/an2/CIK{cik}_{kind}_*.htm"))[-1]
    return re.sub(r"\s+", " ", textify.render(s1.load_verified(p)))


if __name__ == "__main__":
    {"fetch": fetch, "extract": extract}[sys.argv[1]]()
