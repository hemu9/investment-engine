"""AN-1 (AN1_PLAN.md): filing anomaly scan over companies on disk. No new data.

AN1-AM-2 (owner-approved 2026-11-12, after review 4 C1/m13): quarter_rev and latest_instant take the most recent figure across
their concepts, and B1-B4 count the revenue quarter in their 'end' (so AN1-AM-1 also tests it). The frozen versions are kept as
quarter_rev_first / latest_instant_first. main() is not used for current output any more: the current scan is written by
rescan.py (an1.scan + AN1-AM-1); an1_output_v1.json and an1_output.json are the pre-AM-2 record."""

import datetime as dt
import glob
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "uw1"), str(SQ / "cand")]
import sixq as s1  # noqa: E402
import sixq3 as s3  # noqa: E402
import recheck_survivors as rc  # noqa: E402

LO, HI = "2026-05-01", "2026-11-11"
EVENTS = {"A1": ("4.01",), "A2": ("4.02",), "A4": ("2.06",), "A5": ("3.01",), "A6": ("1.03", "2.04")}
REV = ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "RevenueFromContractWithCustomerIncludingAssessedTax"]
DEBT = ["LongTermDebt", *s3.DEBT_NONCUR, *s3.DEBT_CUR, "ShortTermBorrowings", "CommercialPaper"]


def d(x):
    return dt.date.fromisoformat(x)


def usd(g, c, unit="USD"):
    return g.get(c, {}).get("units", {}).get(unit, [])


def latest_instant_first(g, cs):
    """As frozen (AN-1 v1, kept to reproduce an1_output.json): the first concept that has a year-ago match, however old. Review 4 C1/m13."""
    for c in cs:
        xs = [x for x in usd(g, c) if not x.get("start")]
        if not xs:
            continue
        last = max(xs, key=lambda x: (x["end"], x["filed"]))
        prev = [x for x in xs if 355 <= (d(last["end"]) - d(x["end"])).days <= 375]
        if prev:
            p = max(prev, key=lambda x: x["filed"])
            return {"concept": c, "end": last["end"], "val": last["val"], "prev_end": p["end"], "prev": p["val"]}
    return None


def quarter_rev_first(g):
    """As frozen (AN-1 v1, kept to reproduce an1_output.json): the first concept with a year-ago match, however old. Review 4 C1."""
    for c in REV:
        xs = [x for x in usd(g, c) if x.get("start") and 80 <= (d(x["end"]) - d(x["start"])).days <= 100]
        if not xs:
            continue
        last = max(xs, key=lambda x: (x["end"], x["filed"]))
        prev = [x for x in xs if 355 <= (d(last["end"]) - d(x["end"])).days <= 375]
        if prev:
            p = max(prev, key=lambda x: x["filed"])
            return {"concept": c, "end": last["end"], "val": last["val"], "prev": p["val"]}
    return None


def latest_instant(g, cs):
    """AN1-AM-2 (owner-approved 2026-11-12, review 4 C1/m13): the most recent instant, with a value 355-375 days earlier,
    across the listed concepts (ties go to the earlier concept in the list)."""
    best = None
    for c in cs:
        xs = [x for x in usd(g, c) if not x.get("start")]
        if not xs:
            continue
        last = max(xs, key=lambda x: (x["end"], x["filed"]))
        prev = [x for x in xs if 355 <= (d(last["end"]) - d(x["end"])).days <= 375]
        if prev and (best is None or last["end"] > best["end"]):
            p = max(prev, key=lambda x: x["filed"])
            best = {"concept": c, "end": last["end"], "val": last["val"], "prev_end": p["end"], "prev": p["val"]}
    return best


def quarter_rev(g):
    """AN1-AM-2 (owner-approved 2026-11-12, review 4 C1): the latest quarter (80-100 days, with a year-ago quarter) across the
    revenue concepts, as AN1_PLAN defines it ("the latest quarter's revenue growth")."""
    best = None
    for c in REV:
        xs = [x for x in usd(g, c) if x.get("start") and 80 <= (d(x["end"]) - d(x["start"])).days <= 100]
        if not xs:
            continue
        last = max(xs, key=lambda x: (x["end"], x["filed"]))
        prev = [x for x in xs if 355 <= (d(last["end"]) - d(x["end"])).days <= 375]
        if prev and (best is None or last["end"] > best["end"]):
            p = max(prev, key=lambda x: x["filed"])
            best = {"concept": c, "end": last["end"], "val": last["val"], "prev": p["val"]}
    return best


def growth(a, b):
    return None if not b or b <= 0 else a / b - 1


def debt_total(g):
    """Sum of the latest balances (same date) across F6 concepts; and the same a year earlier."""
    pts = {}
    for c in DEBT:
        for x in usd(g, c):
            if not x.get("start"):
                pts.setdefault(x["end"], {})[c] = max(pts.get(x["end"], {}).get(c, (None, ""))[0] or 0, x["val"]) if False else x["val"]
    if not pts:
        return None
    last = max(pts)

    def tot(e):
        v = pts[e]
        if "LongTermDebt" in v:
            base = v["LongTermDebt"]
        else:
            base = next((v[c] for c in s3.DEBT_NONCUR if c in v), 0) + next((v[c] for c in s3.DEBT_CUR if c in v), 0)
        return base + v.get("ShortTermBorrowings", 0) + v.get("CommercialPaper", 0)
    prev = [e for e in pts if 355 <= (d(last) - d(e)).days <= 375]
    if not prev:
        return None
    return {"end": last, "val": tot(last), "prev": tot(max(prev))}


def companies():
    out = {}
    for p in glob.glob("data/six_q/raw/sec/companyfacts/CIK*.json"):
        cik = int(re.search(r"CIK(\d+)", p).group(1))
        if s1.has_file(f"data/six_q/raw/sec/submissions/CIK{cik:010d}.json"):
            out[cik] = p
    return out


def scan(cik):
    sub = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{cik:010d}.json"))
    r = sub["filings"]["recent"]
    flags = {}
    for i, fm in enumerate(r["form"]):
        fd = r["filingDate"][i]
        if not (LO <= fd <= HI):
            continue
        items = (r.get("items") or [""] * len(r["form"]))[i] or ""
        if fm.startswith("8-K"):
            for k, codes in EVENTS.items():
                if any(cd in items.split(",") for cd in codes):
                    flags.setdefault(k, []).append({"filed": fd, "items": items, "accession": r["accessionNumber"][i]})
        if fm in ("NT 10-Q", "NT 10-K"):
            flags.setdefault("A3", []).append({"filed": fd, "form": fm, "accession": r["accessionNumber"][i]})
    rec = {"cik": cik, "name": sub.get("name"), "tickers": sub.get("tickers"), "sic": sub.get("sic"), "flags": flags, "coverage": {}}
    sic = int(sub.get("sic") or 0)
    if 6000 <= sic <= 6999:
        rec["numeric"] = "skipped (financial or REIT)"
        return rec
    g = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"))["facts"].get("us-gaap", {})
    q = quarter_rev(g)
    rec["coverage"]["revenue_quarter"] = bool(q)
    ann_rev = q["val"] * 4 if q else None
    rg = growth(q["val"], q["prev"]) if q else None
    assets = latest_instant(g, ["Assets"])
    # B1 inventory, B2 receivables
    for k, cs in (("B1", ["InventoryNet", "InventoryGross"]), ("B2", ["AccountsReceivableNetCurrent", "ReceivablesNetCurrent"])):
        x = latest_instant(g, cs)
        rec["coverage"][k] = bool(x and q)
        if x and q and rg is not None and ann_rev and ann_rev > 0:
            ig = growth(x["val"], x["prev"])
            if ig is not None and ig - rg >= 0.30 and x["val"] >= 0.05 * ann_rev:
                flags[k] = {"growth": round(ig, 3), "revenue_growth": round(rg, 3), "value_usd_m": round(x["val"] / 1e6, 1), "end": min(x["end"], q["end"]), "concept": x["concept"], "revenue_end": q["end"]}
    # B3 prepayments
    x = latest_instant(g, ["ContractWithCustomerLiabilityCurrent", "ContractWithCustomerLiability"])
    rec["coverage"]["B3"] = bool(x and ann_rev)
    if x and ann_rev and ann_rev > 0 and abs(x["val"] - x["prev"]) >= 0.10 * ann_rev:
        flags["B3"] = {"change_usd_m": round((x["val"] - x["prev"]) / 1e6, 1), "share_of_annual_revenue": round((x["val"] - x["prev"]) / ann_rev, 3), "end": min(x["end"], q["end"]), "concept": x["concept"], "revenue_end": q["end"]}
    # B4 RPO
    x = latest_instant(g, ["RevenueRemainingPerformanceObligation"])
    rec["coverage"]["B4"] = bool(x and ann_rev)
    if x and ann_rev and x["val"] >= 0.10 * ann_rev and x["prev"] > 0:
        ch = x["val"] / x["prev"] - 1
        if ch >= 0.50 or ch <= -0.25:
            flags["B4"] = {"change": round(ch, 3), "rpo_usd_m": round(x["val"] / 1e6, 1), "prev_usd_m": round(x["prev"] / 1e6, 1), "end": min(x["end"], q["end"]), "revenue_end": q["end"]}
    # B5 cash collapse
    c = latest_instant(g, ["CashAndCashEquivalentsAtCarryingValue"])
    sti = latest_instant(g, ["ShortTermInvestments", "MarketableSecuritiesCurrent"])
    rec["coverage"]["B5"] = bool(c and assets)
    if c and assets:
        now = c["val"] + (sti["val"] if sti and sti["end"] == c["end"] else 0)
        was = c["prev"] + (sti["prev"] if sti and sti["end"] == c["end"] else 0)
        if was > 0 and now <= 0.5 * was and (was - now) >= 0.05 * assets["val"]:
            flags["B5"] = {"cash_now_usd_m": round(now / 1e6, 1), "cash_year_ago_usd_m": round(was / 1e6, 1), "end": c["end"]}
    # B6 goodwill impairment
    gw = latest_instant(g, ["Goodwill"])
    imp = [x for x in usd(g, "GoodwillImpairmentLoss") if x.get("start") and x["end"] >= "2025-12-01" and x["val"] > 0]
    rec["coverage"]["B6"] = bool(gw)
    if gw and imp:
        m = max(imp, key=lambda x: x["val"])
        base = gw["val"] + m["val"]
        if base > 0 and m["val"] >= 0.05 * base:
            flags["B6"] = {"impairment_usd_m": round(m["val"] / 1e6, 1), "period": [m["start"], m["end"]], "goodwill_after_usd_m": round(gw["val"] / 1e6, 1)}
    # B7 accruals
    ni, _, _, _ = rc.ttm(g, ["NetIncomeLoss", "ProfitLoss"])
    ocf, _, _, _ = rc.ttm(g, ["NetCashProvidedByUsedInOperatingActivities"])
    rec["coverage"]["B7"] = bool(ni is not None and ocf is not None and assets)
    if ni is not None and ocf is not None and assets and assets["val"] > 0 and (ni - ocf) / assets["val"] >= 0.10:
        flags["B7"] = {"net_income_usd_m": round(ni / 1e6, 1), "ocf_usd_m": round(ocf / 1e6, 1), "accruals_to_assets": round((ni - ocf) / assets["val"], 3)}
    # B8 dilution
    sh = [x for x in usd(g, "WeightedAverageNumberOfDilutedSharesOutstanding", "shares") if x.get("start") and 80 <= (d(x["end"]) - d(x["start"])).days <= 100]
    rec["coverage"]["B8"] = bool(sh)
    if sh:
        last = max(sh, key=lambda x: (x["end"], x["filed"]))
        prev = [x for x in sh if 355 <= (d(last["end"]) - d(x["end"])).days <= 375]
        cf = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"))
        splits = s3.split_events(cf)
        if prev and not any(prev[0]["end"] <= e <= last["end"] for e, _ in splits):
            p = max(prev, key=lambda x: x["filed"])
            if p["val"] > 0 and last["val"] / p["val"] - 1 >= 0.10:
                flags["B8"] = {"shares_m": round(last["val"] / 1e6, 1), "year_ago_m": round(p["val"] / 1e6, 1), "end": last["end"]}
    # B9 debt spike
    dt_ = debt_total(g)
    rec["coverage"]["B9"] = bool(dt_ and assets)
    if dt_ and assets and dt_["prev"] > 0 and dt_["val"] / dt_["prev"] - 1 >= 0.50 and (dt_["val"] - dt_["prev"]) >= 0.10 * assets["val"]:
        flags["B9"] = {"debt_usd_m": round(dt_["val"] / 1e6, 1), "year_ago_usd_m": round(dt_["prev"] / 1e6, 1), "end": dt_["end"]}
    return rec


def main():
    C = companies()
    out = {}
    for cik in sorted(C):
        try:
            out[str(cik)] = scan(cik)
        except Exception as exc:  # reported, not hidden
            out[str(cik)] = {"cik": cik, "error": f"{type(exc).__name__}: {exc}"}
    (HERE / "an1_output_am2_raw.json").write_text(json.dumps({"plan": "AN1_PLAN.md", "influence": "SHADOW_ONLY (research leads)", "companies": out}, indent=1, sort_keys=True, default=str) + "\n")
    from collections import Counter
    cnt = Counter(k for r in out.values() for k in (r.get("flags") or {}))
    cov = Counter(k for r in out.values() for k, v in (r.get("coverage") or {}).items() if v)
    multi = sorted((r.get("name"), sorted(r["flags"])) for r in out.values() if len(r.get("flags") or {}) >= 3)
    print(len(out), "companies; errors", sum(1 for r in out.values() if "error" in r))
    print("flags:", dict(sorted(cnt.items())))
    print("coverage:", dict(sorted(cov.items())))
    print("3+ flags:", multi)


if __name__ == "__main__":
    main()
