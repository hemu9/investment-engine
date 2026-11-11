"""GD-1 (GD1_PLAN.md): latest Item 2.02 8-K exhibit 99.1 for ADBE and GDDY; mechanical extraction.

    python3 -I diagnostics/six_q/gd1/gd1.py fetch
    python3 -I diagnostics/six_q/gd1/gd1.py extract   -> gd1_extract.json
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "uw1"), str(SQ / "dd1"), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402
import sixq_fetch as f  # noqa: E402
import uw1  # noqa: E402
import textify  # noqa: E402
import dd1  # noqa: E402

f.CAPS.update({"sec": 540})
SEL = ("ADBE", "GDDY")
KW = ["outlook", "expect", "expects", "targets", "guidance", "fiscal 2026", "fiscal 2027", "full year", "fourth quarter", "Q4", "2027"]


def latest_202(t):
    sub = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{uw1.CMAP[t]:010d}.json"))
    r = sub["filings"]["recent"]
    i = next(i for i, fm in enumerate(r["form"]) if fm == "8-K" and "2.02" in r["items"][i])
    return r["filingDate"][i], r["accessionNumber"][i]


def fetch():
    exc = f._excluded_ciks()
    for t in SEL:
        fd, acc = latest_202(t)
        base = f"https://www.sec.gov/Archives/edgar/data/{uw1.CMAP[t]}/{acc.replace('-', '')}"
        li = f"sec/filings/gd1/{t}_8k_index.json"
        if not s1.has_file(f"data/six_q/raw/{li}"):
            f._get("sec", base + "/index.json", li, f"8-K index {t} {fd} (GD-1)", f.SEC_UA, exc)
        items = json.loads(s1.load_verified(f"data/six_q/raw/{li}"))["directory"]["item"]
        ex = [x["name"] for x in items if re.search(r"(ex|exhibit)[-_]?99[-_.]?1|ex991|exhibit991", x["name"], re.I) and x["name"].lower().endswith((".htm", ".html"))]
        print(t, fd, acc, "exhibit candidates:", ex)
        if len(ex) != 1:
            print("  no single clear exhibit 99.1; nothing guessed")
            continue
        le = f"sec/filings/gd1/{t}_ex991.htm"
        if not s1.has_file(f"data/six_q/raw/{le}"):
            f._get("sec", f"{base}/{ex[0]}", le, f"8-K ex99.1 {t} {fd} (GD-1)", f.SEC_UA, exc)


def text(t):
    return re.sub(r"\s+", " ", textify.render(s1.load_verified(f"data/six_q/raw/sec/filings/gd1/{t}_ex991.htm")))


def extract():
    out = {}
    for t in SEL:
        if not s1.has_file(f"data/six_q/raw/sec/filings/gd1/{t}_ex991.htm"):
            out[t] = "exhibit not fetched"
            continue
        tx = text(t)
        hits = []
        for pos, s in dd1.sentences(tx, KW):
            found = [k for k in KW if re.search(r"(?<![A-Za-z])" + re.escape(k) + r"(?![A-Za-z])", s, re.I)]
            if found and re.search(r"\d", s):
                hits.append({"pos": pos, "keywords": found, "sentence": s})
        out[t] = hits
        print(t, len(tx), "hits", len(hits))
    (HERE / "gd1_extract.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    {"fetch": fetch, "extract": extract}[sys.argv[1]]()
