"""QV-1 data (QV1_PLAN.md §2, §6; QV1-AM-2). Stages, each idempotent:

    python3 -I -B diagnostics/six_q/qv1/qv1_fetch.py frames     # 20 SEC: revenue frames CY2011-CY2015 (BT-1's four concepts)
    python3 -I -B diagnostics/six_q/qv1/qv1_fetch.py cpi        # 1 BLS: CUSR0000SA0 2006-2015
    python3 -I -B diagnostics/six_q/qv1/qv1_fetch.py universe   # Part A universe at BT-1's $5B (2015 dollars); counts new companies
    python3 -I -B diagnostics/six_q/qv1/qv1_fetch.py sec        # submissions + companyfacts for new companies (stop rule, §6)
"""

import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "bt1"), str(SQ / "uw1"), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402
import sixq_fetch as f  # noqa: E402
import bt1  # noqa: E402

f.CAPS.update({"sec": 2400, "bls": 4})
RAW = "data/six_q/raw/"
PRIV_MAN = Path.home() / "investment-engine-private" / "manifest.json"
S_DATES = [dt.date(2012, 11, 9), dt.date(2013, 11, 8), dt.date(2014, 11, 10), dt.date(2015, 11, 10), dt.date(2016, 11, 10)]
THRESHOLD = 5e9
KEEP_FREE = 50


def sec_used():
    """Tracked plus the weekly check's private log (D30)."""
    priv = json.loads(PRIV_MAN.read_text()) if PRIV_MAN.exists() else []
    return f._count("sec") + sum(1 for e in priv if e["source"] == "sec")


def frames():
    for y in range(2011, 2016):
        for c in bt1.REV_CONCEPTS:
            lf = f"sec/frames/{c}_CY{y}.json"
            if not s1.has_file(RAW + lf):
                f._get("sec", f"https://data.sec.gov/api/xbrl/frames/us-gaap/{c}/USD/CY{y}.json", lf, f"frames {c} CY{y} (QV-1)", f.SEC_UA, set())


def cpi():
    lf = "bls/CUSR0000SA0_2006_2015.json"
    if not s1.has_file(RAW + lf):
        body = json.dumps({"seriesid": ["CUSR0000SA0"], "startyear": "2006", "endyear": "2015"}).encode()
        f._get("bls", "https://api.bls.gov/publicAPI/v1/timeseries/data/", lf, "BLS CPI-U SA 2006-2015 (QV-1)", f.SEC_UA, set(), data=body)


def cpi_months():
    out = bt1.cpi_months()
    for name in ("CUSR0000SA0_2006_2015", "CUSR0000SA0_2023"):  # 2023: QD-1 gap fill (QV-1's dates need data only to 2022)
        lf = RAW + f"bls/{name}.json"
        if not s1.has_file(lf):
            continue
        d = json.loads(s1.load_verified(lf))
        for x in d["Results"]["series"][0]["data"]:
            if x["period"].startswith("M") and x["period"] != "M13":
                try:
                    out.setdefault((int(x["year"]), int(x["period"][1:])), float(x["value"]))
                except ValueError:
                    pass
    return out


def universe():
    months = cpi_months()
    base = sum(v for (y, _), v in months.items() if y == 2015) / 12
    exc = f._excluded_ciks()
    per = {}
    for S in S_DATES:
        y = S.year - 1
        defl = (sum(months[(y, m)] for m in range(1, 13)) / 12) / base
        best = {}
        for c in bt1.REV_CONCEPTS:
            lf = f"{RAW}sec/frames/{c}_CY{y}.json"
            if not s1.has_file(lf):
                continue
            try:
                d = json.loads(s1.load_verified(lf))
            except json.JSONDecodeError:
                continue
            for row in d.get("data", []):
                cik = int(row["cik"])
                if cik in exc:
                    continue
                v = row["val"] / defl
                if v > best.get(cik, (0, ""))[0]:
                    best[cik] = (v, row.get("entityName", ""))
        per[S.isoformat()] = sorted([cik, round(v / 1e6, 1), n] for cik, (v, n) in best.items() if v >= THRESHOLD)
    union = sorted({r[0] for rows in per.values() for r in rows})
    have = [c for c in union if s1.has_file(f"{RAW}sec/companyfacts/CIK{c:010d}.json") and s1.has_file(f"{RAW}sec/submissions/CIK{c:010d}.json")]
    new = [c for c in union if c not in set(have)]
    out = {"threshold_2015usd": THRESHOLD, "dates": per, "union": union, "stored": len(have), "new": new}
    (HERE / "qv1_universe.json").write_text(json.dumps(out, indent=1) + "\n")
    need = sum((not s1.has_file(f"{RAW}sec/companyfacts/CIK{c:010d}.json")) + (not s1.has_file(f"{RAW}sec/submissions/CIK{c:010d}.json")) for c in new)
    left = 2400 - sec_used()
    print("per date", {k: len(v) for k, v in per.items()}, "| union", len(union), "| stored", len(have), "| new", len(new),
          f"| requests needed {need}, SEC left {left}, after {left - need}", "(stop rule: keep >= 50)")


def financial(c):
    """SIC 6000-6999 (financials and REITs), which the screen and QV-1 exclude: their companyfacts are not needed."""
    lf = f"{RAW}sec/submissions/CIK{c:010d}.json"
    if not s1.has_file(lf):
        return False
    sic = json.loads(s1.load_verified(lf)).get("sic") or ""
    return sic.isdigit() and 6000 <= int(sic) <= 6999


def sec():
    U = json.loads((HERE / "qv1_universe.json").read_text())
    exc = f._excluded_ciks()
    # submissions first; companyfacts only for non-financial companies (a saving, no change to the study)
    need = [(c, "submissions") for c in U["new"] if not s1.has_file(f"{RAW}sec/submissions/CIK{c:010d}.json")]
    need += [(c, "companyfacts") for c in U["new"] if not s1.has_file(f"{RAW}sec/companyfacts/CIK{c:010d}.json")]
    left = 2400 - sec_used()
    if left - len(need) < KEEP_FREE:
        raise SystemExit(f"stop rule (QV1_PLAN §6): {len(need)} requests needed, {left} left; would leave fewer than {KEEP_FREE}. Ask the owner.")
    for c, k in need:
        if k == "companyfacts" and financial(c):
            continue
        url = (f"https://data.sec.gov/submissions/CIK{c:010d}.json" if k == "submissions" else f"https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json")
        f._get("sec", url, f"sec/{k}/CIK{c:010d}.json", f"{k} CIK{c} (QV-1)", f.SEC_UA, exc)


if __name__ == "__main__":
    {"frames": frames, "cpi": cpi, "universe": universe, "sec": sec}[sys.argv[1]]()
