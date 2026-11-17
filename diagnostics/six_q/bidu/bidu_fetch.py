"""BIDU-1 data step (BIDU_PLAN.md, Data + BIDU-AM-1). Writes bidu/bidu_files.json (which local files the run uses).

    python3 -I -B diagnostics/six_q/bidu/bidu_fetch.py

Requests go through sixq_fetch._get via UW-B's reuse_or_get (within the project caps). At most 8 SEC and 1 Yahoo.
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ / "uwb"), str(SQ), str(SQ.parent / "net_pilot")]
import uwb  # noqa: E402
from uwb import bulk, s1, textify  # noqa: E402

CIK, T = 1329099, "BIDU"
ANNUAL_ACC = "0001193125-26-109289"
DATE_NOTICE = ("2026-10-27", "0001193125-26-432580")


def main():
    files = {}
    for kind in ("submissions", "companyfacts"):
        lf = bulk.extract(kind, CIK)
        if not lf:
            raise SystemExit(f"{kind}: no bulk member")
        files[kind] = lf
    sub = json.loads(s1.load_verified(files["submissions"]))
    r = sub["filings"]["recent"]
    i = r["accessionNumber"].index(ANNUAL_ACC)
    assert r["form"][i] == "20-F"
    base = f"https://www.sec.gov/Archives/edgar/data/{CIK}/{ANNUAL_ACC.replace('-', '')}"
    files["20f"] = uwb.reuse_or_get("sec", f"{base}/{r['primaryDocument'][i]}", f"sec/filings/bidu/{T}_20f_{ANNUAL_ACC}.htm", f"20-F {T} {r['filingDate'][i]} (BIDU-1)")
    # BIDU-AM-1: candidates are 2026 6-Ks of 300-500 KB, newest first, at most 3
    cands = sorted(((r["filingDate"][j], r["accessionNumber"][j], r["primaryDocument"][j]) for j in range(len(r["form"]))
                    if r["form"][j] == "6-K" and r["filingDate"][j] >= "2026-01-01" and 300_000 <= r["size"][j] <= 500_000), reverse=True)[:3]
    files["release"], files["release_tries"] = None, []
    for fd, acc, prim in cands:
        b = f"https://www.sec.gov/Archives/edgar/data/{CIK}/{acc.replace('-', '')}"
        li = uwb.reuse_or_get("sec", b + "/index.json", f"sec/filings/bidu/{T}_6k_{fd}_index.json", f"6-K index {T} {fd} (BIDU-1)")
        names = [x["name"] for x in json.loads(s1.load_verified(li))["directory"]["item"]]
        ex = uwb.choose_exhibit(names, prim)
        if not ex:
            files["release_tries"].append({"filed": fd, "accession": acc, "result": f"no single clear exhibit ({len(names)} files)"})
            continue
        lf = uwb.reuse_or_get("sec", f"{b}/{ex}", f"sec/filings/bidu/{T}_6k_{fd}_{ex}", f"6-K exhibit {T} {fd} (BIDU-1)")
        head = re.sub(r"\s+", " ", textify.render(s1.load_verified(lf)))[:400]
        ok = "Quarter" in head and "Results" in head
        files["release_tries"].append({"filed": fd, "accession": acc, "exhibit": ex, "head": head[:200], "accepted": ok})
        if ok:
            files["release"] = {"file": lf, "filed": fd, "accession": acc, "exhibit": ex}
            break
    fd, acc = DATE_NOTICE
    j = r["accessionNumber"].index(acc)
    files["date_notice"] = uwb.reuse_or_get("sec", f"https://www.sec.gov/Archives/edgar/data/{CIK}/{acc.replace('-', '')}/{r['primaryDocument'][j]}",
                                            f"sec/filings/bidu/{T}_6k_{fd}_primary.htm", f"6-K primary {T} {fd} (BIDU-1, results date)")
    files["price"] = uwb.price_chart(T)
    (HERE / "bidu_files.json").write_text(json.dumps(files, indent=1) + "\n")
    print(json.dumps(files, indent=1))


if __name__ == "__main__":
    main()
