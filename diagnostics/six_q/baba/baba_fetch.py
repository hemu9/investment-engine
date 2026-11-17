"""BABA-1 data step (BABA_PLAN.md, Data). Writes baba/baba_files.json. At most 11 SEC and 1 Yahoo requests.

    python3 -I -B diagnostics/six_q/baba/baba_fetch.py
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

CIK, T = 1577552, "BABA"
ANNUAL_ACC = "0001193125-26-231755"
DATE_NOTICES = ["2026-11-06", "2026-11-10"]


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
    files["20f"] = uwb.reuse_or_get("sec", f"https://www.sec.gov/Archives/edgar/data/{CIK}/{ANNUAL_ACC.replace('-', '')}/{r['primaryDocument'][i]}",
                                    f"sec/filings/baba/{T}_20f_{ANNUAL_ACC}.htm", f"20-F {T} {r['filingDate'][i]} (BABA-1)")
    cands = sorted(((r["filingDate"][j], r["accessionNumber"][j], r["primaryDocument"][j]) for j in range(len(r["form"]))
                    if r["form"][j] == "6-K" and r["filingDate"][j] >= "2026-08-01" and 300_000 <= r["size"][j] <= 1_000_000), reverse=True)[:4]
    files["release"], files["release_tries"] = None, []
    for fd, acc, prim in cands:
        b = f"https://www.sec.gov/Archives/edgar/data/{CIK}/{acc.replace('-', '')}"
        li = uwb.reuse_or_get("sec", b + "/index.json", f"sec/filings/baba/{T}_6k_{fd}_{acc}_index.json", f"6-K index {T} {fd} (BABA-1)")
        names = [x["name"] for x in json.loads(s1.load_verified(li))["directory"]["item"]]
        ex = uwb.choose_exhibit(names, prim)
        if not ex:
            files["release_tries"].append({"filed": fd, "accession": acc, "result": f"no single clear exhibit ({len(names)} files)"})
            continue
        lf = uwb.reuse_or_get("sec", f"{b}/{ex}", f"sec/filings/baba/{T}_6k_{fd}_{ex}", f"6-K exhibit {T} {fd} (BABA-1)")
        head = re.sub(r"\s+", " ", textify.render(s1.load_verified(lf)))[:400]
        ok = "Quarter" in head and "Results" in head
        files["release_tries"].append({"filed": fd, "accession": acc, "exhibit": ex, "head": head[:220], "accepted": ok})
        if ok:
            files["release"] = {"file": lf, "filed": fd, "accession": acc, "exhibit": ex}
            break
    files["date_notices"] = {}
    for fd in DATE_NOTICES:
        j = next(j for j in range(len(r["form"])) if r["form"][j] == "6-K" and r["filingDate"][j] == fd)
        acc = r["accessionNumber"][j]
        files["date_notices"][fd] = uwb.reuse_or_get("sec", f"https://www.sec.gov/Archives/edgar/data/{CIK}/{acc.replace('-', '')}/{r['primaryDocument'][j]}",
                                                     f"sec/filings/baba/{T}_6k_{fd}_primary.htm", f"6-K primary {T} {fd} (BABA-1, results date)")
    files["price"] = uwb.price_chart(T)
    (HERE / "baba_files.json").write_text(json.dumps(files, indent=1) + "\n")
    print(json.dumps(files, indent=1))


if __name__ == "__main__":
    main()
