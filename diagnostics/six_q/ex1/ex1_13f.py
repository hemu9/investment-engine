"""EX-1 E3: 13F holder changes 2026Q1 -> 2026Q2 for FIX, SANM, IESC from the SEC Form 13F data sets on disk. Writes ex1_13f.json."""

import csv
import io
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ)]
import sixq as s1  # noqa: E402

csv.field_size_limit(10**8)
ZIPS = {"2026-03-31": "data/six_q/raw/sec/13f/01mar2026-31may2026_form13f.zip", "2026-06-30": "data/six_q/raw/sec/13f/dsi_01jun2026-31aug2026_form13f.zip"}
NAMES = {"FIX": re.compile(r"COMFORT SYS", re.I), "SANM": re.compile(r"^SANMINA", re.I), "IESC": re.compile(r"^IES HLDGS|^IES HOLDINGS", re.I)}
PASSIVE = re.compile(r"vanguard|blackrock|state street|geode|northern trust|charles schwab|invesco|dimensional|index", re.I)


def tsv(z, name):
    return csv.DictReader(io.TextIOWrapper(z.open(name), encoding="utf-8", errors="replace"), delimiter="\t")


def load(period, lf):
    z = zipfile.ZipFile(io.BytesIO(s1.load_verified(lf)))
    subs = {r["ACCESSION_NUMBER"]: r for r in tsv(z, "SUBMISSION.tsv") if r.get("PERIODOFREPORT", "").upper() in (period_tag(period),) and r["SUBMISSIONTYPE"].startswith("13F-HR")}
    cover = {r["ACCESSION_NUMBER"]: r for r in tsv(z, "COVERPAGE.tsv") if r["ACCESSION_NUMBER"] in subs}
    # per filer: latest restatement if any, else original + new-holdings amendments
    by_cik = {}
    for a, s in subs.items():
        c = cover.get(a, {})
        by_cik.setdefault(s["CIK"], []).append((s["FILING_DATE"], a, (c.get("ISAMENDMENT") or "").upper() == "Y", (c.get("AMENDMENTTYPE") or "").upper(), c.get("FILINGMANAGER_NAME")))
    use, names = set(), {}
    for cik, xs in by_cik.items():
        xs.sort(key=lambda x: x[0])
        rest = [x for x in xs if x[2] and "RESTATEMENT" in x[3]]
        chosen = [rest[-1]] if rest else [x for x in xs if not x[2]][-1:] + [x for x in xs if x[2] and "NEW HOLDINGS" in x[3]]
        for x in chosen:
            use.add(x[1])
            names[cik] = x[4]
    acc2cik = {a: s["CIK"] for a, s in subs.items()}
    cus = Counter()
    hold = {t: {} for t in NAMES}
    rows = []
    for r in tsv(z, "INFOTABLE.tsv"):
        a = r["ACCESSION_NUMBER"]
        if a not in use:
            continue
        nm = r["NAMEOFISSUER"]
        for t, rx in NAMES.items():
            if rx.search(nm):
                cus[(t, r["CUSIP"].upper(), nm.upper())] += 1
                rows.append((t, a, r))
    cusip = {}
    for t in NAMES:
        best = max(((k, v) for k, v in cus.items() if k[0] == t), key=lambda kv: kv[1], default=None)
        cusip[t] = best[0][1] if best else None
    for t, a, r in rows:
        if r["CUSIP"].upper() != cusip[t] or (r.get("SSHPRNAMTTYPE") or "").upper() != "SH" or (r.get("PUTCALL") or "").strip():
            continue
        cik = acc2cik[a]
        hold[t][cik] = hold[t].get(cik, 0) + float(r["SSHPRNAMT"] or 0)
    return {"hold": hold, "names": names, "cusip": cusip, "cusip_name_counts": {f"{k[0]}|{k[1]}|{k[2]}": v for k, v in cus.most_common(12)},
            "filers": len(use)}


def period_tag(p):
    import datetime as dt
    return dt.date.fromisoformat(p).strftime("%d-%b-%Y").upper()


def main():
    data = {p: load(p, lf) for p, lf in ZIPS.items()}
    q1, q2 = data["2026-03-31"], data["2026-06-30"]
    out = {"periods": list(ZIPS), "cusip": {"q1": q1["cusip"], "q2": q2["cusip"]}, "cusip_name_counts": {"q1": q1["cusip_name_counts"], "q2": q2["cusip_name_counts"]},
           "filings_used": {"q1": q1["filers"], "q2": q2["filers"]}, "companies": {}}
    for t in NAMES:
        a, b = q1["hold"][t], q2["hold"][t]
        names = {**q1["names"], **q2["names"]}
        allc = set(a) | set(b)
        ch = {c: b.get(c, 0) - a.get(c, 0) for c in allc}
        top = sorted(b.items(), key=lambda kv: -kv[1])[:15]
        out["companies"][t] = {
            "holders_q1": sum(1 for v in a.values() if v > 0), "holders_q2": sum(1 for v in b.values() if v > 0),
            "new": sum(1 for c in allc if a.get(c, 0) == 0 and b.get(c, 0) > 0), "exited": sum(1 for c in allc if a.get(c, 0) > 0 and b.get(c, 0) == 0),
            "increased": sum(1 for c in allc if 0 < a.get(c, 0) < b.get(c, 0)), "decreased": sum(1 for c in allc if 0 < b.get(c, 0) < a.get(c, 0)),
            "shares_q1": sum(a.values()), "shares_q2": sum(b.values()),
            "top15_q2": [{"cik": c, "name": names.get(c), "shares_q2": v, "shares_q1": a.get(c, 0), "change": v - a.get(c, 0),
                          "label": "index/passive-heavy" if PASSIVE.search(names.get(c) or "") else "other manager"} for c, v in top],
            "largest_buyers": [{"name": names.get(c), "change": v, "shares_q2": b.get(c, 0)} for c, v in sorted(ch.items(), key=lambda kv: -kv[1])[:8] if v > 0],
            "largest_sellers": [{"name": names.get(c), "change": v, "shares_q2": b.get(c, 0)} for c, v in sorted(ch.items(), key=lambda kv: kv[1])[:8] if v < 0]}
    (HERE / "ex1_13f.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: out[k] for k in ("cusip", "filings_used")}, indent=0))
    for t, c in out["companies"].items():
        print(t, {k: c[k] for k in ("holders_q1", "holders_q2", "new", "exited", "increased", "decreased")}, "shares", round(c["shares_q1"] / 1e6, 2), "->", round(c["shares_q2"] / 1e6, 2), "M")
        for h in c["top15_q2"][:6]:
            print("   ", (h["name"] or "")[:40], round(h["shares_q2"] / 1e6, 3), "M", f"{h['change']/1e3:+,.0f}K", h["label"])


if __name__ == "__main__":
    main()
