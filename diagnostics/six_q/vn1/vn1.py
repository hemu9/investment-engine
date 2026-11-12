"""VN-1 (VN1_PLAN.md): fetch the 2026-11-05 and 2026-11-09 8-Ks for VISN and extract keyword sentences."""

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
CIK = 1517228
KW = ["operating activities", "free cash flow", "separation", "transaction", "taxes", "one-time", "guidance", "outlook", "expect", "expects",
      "net sales", "revenue", "EBITDA", "special dividend", "dividend", "repurchase", "tender", "Chief Executive", "appointed", "resign", "cash"]


def text(lf):
    return re.sub(r"\s+", " ", textify.render(s1.load_verified(f"data/six_q/raw/{lf}")))


def main():
    exc = f._excluded_ciks()
    sub = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{CIK:010d}.json"))
    r = sub["filings"]["recent"]
    out = {}
    for fd in ("2026-11-05", "2026-11-09"):
        i = next(i for i in range(len(r["form"])) if r["form"][i] == "8-K" and r["filingDate"][i] == fd)
        acc, doc = r["accessionNumber"][i], r["primaryDocument"][i]
        base = f"https://www.sec.gov/Archives/edgar/data/{CIK}/{acc.replace('-', '')}"
        li = f"sec/filings/vn1/VISN_8k_{fd}_index.json"
        if not s1.has_file(f"data/six_q/raw/{li}"):
            f._get("sec", base + "/index.json", li, f"8-K index VISN {fd} (VN-1)", f.SEC_UA, exc)
        items = [x["name"] for x in json.loads(s1.load_verified(f"data/six_q/raw/{li}"))["directory"]["item"]]
        ex = [n for n in items if re.search(r"ex-?99|ex991|exhibit99", n, re.I) and n.lower().endswith((".htm", ".html"))]
        pick = ex[0] if (fd == "2026-11-05" and len(ex) >= 1) else doc
        lf = f"sec/filings/vn1/VISN_8k_{fd}.htm"
        if not s1.has_file(f"data/six_q/raw/{lf}"):
            f._get("sec", f"{base}/{pick}", lf, f"8-K {'ex99.1' if pick != doc else 'primary'} VISN {fd} (VN-1)", f.SEC_UA, exc)
        tx = text(lf)
        hits = [s for _, s in textsplit.sentences(tx, KW) if any(re.search(r"(?<![A-Za-z])" + re.escape(k) + r"(?![A-Za-z])", s, re.I) for k in KW)]
        out[fd] = {"document": pick, "exhibit_candidates": ex, "hits": hits}
        print("=====", fd, pick, len(tx), "hits", len(hits))
        for h in hits[:40]:
            print("-", h[:330])
    (HERE / "vn1_extract.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
