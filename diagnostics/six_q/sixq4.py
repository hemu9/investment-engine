"""SQ-4 (SQ4_RULES.md): SQ-3 with the owner-approved defect fixes. sixq3.py is not edited; its helpers are wrapped.

    D1    date-aligned instant / quarter_value / ytd_one lookups (same accession, period end within 14 days; then TF-1 fallback)
    D10b  equivalent concepts for year-to-date pairs, used only when fiscal-year values agree within 2%
    D2    zero debt when the latest tagged debt is 0 and the latest 10-Q year-to-date interest paid is tagged 0
    D3    share-scale gate (cover-page count, else public float; ratio outside 0.1-10 -> NOT_EVALUABLE: share scale)
    D4    stale RPO (> 400 days) removed from UW-1 backing      -> underwrite4()
    D7    closing print from chart metadata when the daily bar has no close  -> price_for_run()
SHADOW_ONLY. Never a validation classification.
"""

from __future__ import annotations

import contextlib
import json
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sixq as s1  # noqa: E402
import sixq3 as s3  # noqa: E402

WINDOW = 14
AGREE = 0.02
EQUIV = {
    "RevenueFromContractWithCustomerExcludingAssessedTax": ["Revenues", "RevenueFromContractWithCustomerIncludingAssessedTax"],
    "Revenues": ["RevenueFromContractWithCustomerExcludingAssessedTax", "RevenueFromContractWithCustomerIncludingAssessedTax"],
    "RevenueFromContractWithCustomerIncludingAssessedTax": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues"],
    "NetCashProvidedByUsedInOperatingActivities": ["NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
    "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations": ["NetCashProvidedByUsedInOperatingActivities"],
    "ShareBasedCompensation": ["AllocatedShareBasedCompensationExpense"],
    "AllocatedShareBasedCompensationExpense": ["ShareBasedCompensation"],
    "PaymentsToAcquireProductiveAssets": ["PaymentsToAcquirePropertyPlantAndEquipment"],
    "PaymentsToAcquirePropertyPlantAndEquipment": ["PaymentsToAcquireProductiveAssets"],
}
for _c in s3.DEP:
    EQUIV[_c] = [x for x in s3.DEP if x != _c]
DEBT_ALL = ["LongTermDebt", *s3.DEBT_NONCUR, *s3.DEBT_CUR, "ShortTermBorrowings"]

_ORIG = {"instant": s1.instant, "quarter_value": s1.quarter_value, "ytd_one": s3.ytd_one}
NOTES: list[str] = []


def d(x: str) -> dt.date:
    return dt.date.fromisoformat(x)


def near(a: str, b: str, n: int = WINDOW) -> bool:
    return abs((d(a) - d(b)).days) <= n


# ------------------------------------------------------------------ D1: date-aligned lookups
def instant4(cf, concepts, accn, end):
    r = _ORIG["instant"](cf, concepts, accn, end)
    if r is not None:
        return r
    for c in concepts:
        cands = [f for f in s1.unit_facts(cf, c, "USD") if f["accn"] == accn and "start" not in f and near(f["end"], end)]
        if cands:
            f = min(cands, key=lambda f: abs((d(f["end"]) - d(end)).days))
            NOTES.append(f"D1 balance {c} {f['end']} for {end}")
            return {"val": f["val"], "concept": c, "accn": accn}
    return None


def quarter_value4(cf, concepts, accn, end, unit):
    r = _ORIG["quarter_value"](cf, concepts, accn, end, unit)
    if r is not None:
        return r
    for c in concepts:
        cands = [f for f in s1.unit_facts(cf, c, unit) if f["accn"] == accn and s1.days(f) is not None and 80 <= s1.days(f) <= 100
                 and near(f["end"], end)]
        if cands:
            f = min(cands, key=lambda f: abs((d(f["end"]) - d(end)).days))
            NOTES.append(f"D1 quarter {c} {f['end']} for {end}")
            return {"val": f["val"], "concept": c, "accn": accn}
    return None


def _ytd_same_accn(cf, concept, accn, cur_end):
    fs = [f for f in s1.unit_facts(cf, concept, "USD") if f["accn"] == accn and s1.days(f) is not None]
    for lo, hi in reversed(s3.YTD3):
        cur = [f for f in fs if near(f["end"], cur_end) and lo <= s1.days(f) <= hi]
        if not cur:
            continue
        c = min(cur, key=lambda f: abs((d(f["end"]) - d(cur_end)).days))
        prior = [f for f in fs if lo <= s1.days(f) <= hi and 355 <= (d(c["end"]) - d(f["end"])).days <= 375]
        if prior:
            return {"cur": c["val"], "prior": prior[0]["val"], "days": s1.days(c), "_start": c["start"]}
    return None


def _ytd_by_date(cf, concept, cur_end):
    """TF-1 fallback: any accession; period starts the day after an annual end; end within 14 days; prior of matching length."""
    fs = [x for x in s1.unit_facts(cf, concept, "USD") if x.get("start") and s1.days(x) is not None]
    ann_ends = {x["end"] for x in fs if 350 <= s1.days(x) <= 380}
    cur = [x for x in fs if near(x["end"], cur_end) and s1.days(x) < 350 and (d(x["start"]) - dt.timedelta(days=1)).isoformat() in ann_ends]
    if not cur:
        return None
    c = max(cur, key=lambda x: (x["end"], x["filed"]))
    prior = [x for x in fs if 350 <= (d(c["end"]) - d(x["end"])).days <= 380 and abs(s1.days(x) - s1.days(c)) <= 10]
    if not prior:
        return None
    p = max(prior, key=lambda x: x["filed"])
    return {"cur": c["val"], "prior": p["val"], "days": s1.days(c), "_start": c["start"]}


def _ytd_any(cf, concept, accn, cur_end):
    return _ytd_same_accn(cf, concept, accn, cur_end) or _ytd_by_date(cf, concept, cur_end)


def ytd_one4(cf, concept, accn, cur_end):
    r = _ORIG["ytd_one"](cf, concept, accn, cur_end)
    if r is not None:
        return r
    r = _ytd_any(cf, concept, accn, cur_end)
    if r is not None:
        NOTES.append(f"D1 ytd {concept} to ~{cur_end}")
        return {k: v for k, v in r.items() if not k.startswith("_")}
    # D10b: equivalent concepts, only when fiscal-year values agree within 2%
    ann_c = s3.annual_last(cf, concept)
    for eq in EQUIV.get(concept, []):
        r = _ytd_any(cf, eq, accn, cur_end)
        if r is None:
            continue
        fy_end = (d(r["_start"]) - dt.timedelta(days=1)).isoformat()
        ann_e = s3.annual_last(cf, eq)
        a = next((v["val"] for e, v in ann_c.items() if near(e, fy_end, 7)), None)
        b = next((v["val"] for e, v in ann_e.items() if near(e, fy_end, 7)), None)
        if a is None or b is None or abs(a - b) > AGREE * max(abs(a), abs(b), 1):
            NOTES.append(f"D10b bridge refused {concept}->{eq} (FY values {a} vs {b})")
            continue
        NOTES.append(f"D10b bridge {concept}->{eq} (FY {a} vs {b})")
        return {k: v for k, v in r.items() if not k.startswith("_")}
    return None


@contextlib.contextmanager
def patched():
    s1.instant, s1.quarter_value, s3.ytd_one = instant4, quarter_value4, ytd_one4
    try:
        yield
    finally:
        s1.instant, s1.quarter_value, s3.ytd_one = _ORIG["instant"], _ORIG["quarter_value"], _ORIG["ytd_one"]


# ------------------------------------------------------------------ D3: share-scale gate
def share_scale(cf, shares, mv, run_date):
    dei = cf.get("facts", {}).get("dei", {})
    pts = dei.get("EntityCommonStockSharesOutstanding", {}).get("units", {}).get("shares", [])
    if pts:
        last = max(x["end"] for x in pts)
        if (run_date - d(last)).days <= 400:
            acc = max(x["accn"] for x in pts if x["end"] == last)
            cover = sum({x["val"] for x in pts if x["end"] == last and x["accn"] == acc})
            if cover > 0:
                return shares / cover, f"cover-page count {last}"
    pf = dei.get("EntityPublicFloat", {}).get("units", {}).get("USD", [])
    if pf:
        x = max(pf, key=lambda x: (x["end"], x["accn"]))
        if x["val"] > 0:
            return mv / x["val"], f"public float {x['end']}"
    return None, "no cover-page count or public float"


# ------------------------------------------------------------------ D2: zero debt
def zero_debt(cf, fy0, q10):
    facts = [(f["end"], f["filed"], f["val"], c) for c in DEBT_ALL for f in s1.unit_facts(cf, c, "USD")
             if "start" not in f and d(f["end"]) >= d(fy0) - dt.timedelta(days=WINDOW)]
    if not facts or any(v > 0 for _, _, v, _ in facts):
        return False, "debt facts missing or positive since the last 10-K"
    if q10 is None or q10["reportDate"] <= fy0:
        return False, "no 10-Q after the last 10-K to confirm interest paid"
    ip = [f for f in s1.unit_facts(cf, "InterestPaidNet", "USD") if f.get("start") and near(f["end"], q10["reportDate"])
          and (d(f["start"]) - dt.timedelta(days=1)) >= d(fy0) - dt.timedelta(days=WINDOW)]
    if not ip:
        return False, "year-to-date interest paid not tagged"
    if any(f["val"] != 0 for f in ip):
        return False, "year-to-date interest paid not zero"
    return True, f"latest debt tagged 0 ({max(facts)[3]} {max(facts)[0]}); year-to-date interest paid 0"


_SPLIT_CACHE = {}


def clean_ratio(num, den):
    """FX-1 D24: whole-number ratios up to 50 on each side, not 1 (spin-off adjustments such as 1907:2000 and small stock dividends excluded)."""
    return float(num).is_integer() and float(den).is_integer() and 0 < num <= 50 and 0 < den <= 50 and num != den


def chart_splits(ticker):
    """Split events from the newest price chart on disk for this ticker: [(date, ratio)]."""
    if ticker in _SPLIT_CACHE:
        return _SPLIT_CACHE[ticker]
    name = f"/{str(ticker).replace('/', '_')}.json"
    best = None
    for e in s1.manifest():
        if e["http_status"] == 200 and e["source"] == "yahoo" and e["local_file"].endswith(name) and (best is None or e["fetched_at_utc"] > best["fetched_at_utc"]):
            best = e
    out = []
    if best:
        try:
            r = json.loads(s1.load_verified(best["local_file"]))["chart"]["result"][0]
            for k, v in ((r.get("events") or {}).get("splits") or {}).items():
                out.append((dt.datetime.fromtimestamp(int(k), s1.NY).date(), v["numerator"], v["denominator"]))
        except (KeyError, IndexError, TypeError, ValueError):
            out = []
    _SPLIT_CACHE[ticker] = out
    return out


def compute4(ticker, sub, cf, price, deflator, br, run_date, _d24=True):
    """SQ-4 screen. FX-1 D24: if a clean split falls after the share-count date and on or before the price date, the price is restated
    per pre-split share (the basis of the filed share counts) and the screen is rerun; a note records the factor."""
    out = _compute4(ticker, sub, cf, price, deflator, br, run_date)
    if not _d24 or out.get("status") != "included":
        return out
    basis = str(out.get("basis") or "")
    share_end = basis[7:17] if basis.startswith("TTM to ") else out.get("fy0_end")
    if not share_end:
        return out
    pdate = dt.date.fromisoformat(str(price[0])[:10])
    f = 1.0
    used = []
    for d0, num, den in chart_splits(ticker):
        if d(share_end) < d0 <= pdate and clean_ratio(num, den):
            f *= num / den
            used.append(f"{d0} {num:g}:{den:g}")
    if f == 1.0:
        return out
    out2 = _compute4(ticker, sub, cf, (price[0], price[1] * f), deflator, br, run_date)
    out2.setdefault("sq4", {}).setdefault("notes", []).append(f"D24 split adjustment ×{f:g} (price per pre-split share; splits after the share-count date {share_end}: {', '.join(used)})")
    out2["d24_split_factor"] = f
    return out2


def _compute4(ticker, sub, cf, price, deflator, br, run_date):
    NOTES.clear()
    with patched():
        out = s3.compute3(ticker, sub, cf, price, deflator, br, run_date)
        notes = list(NOTES)
        if out.get("status") != "included":
            out["sq4"] = {"notes": notes}
            return out
        # D3
        ratio, basis = share_scale(cf, out["shares_m"] * 1e6, out["market_value_usd_b"] * 1e9, run_date)
        out["sq4"] = {"notes": notes, "share_scale_ratio": None if ratio is None else round(ratio, 4), "share_scale_basis": basis}
        if ratio is not None and not 0.1 <= ratio <= 10:
            out["status"] = "NOT_EVALUABLE: share scale"
            return out
        # D2
        q4 = out["Q4"]
        if q4.get("label") == "Unknown" and str(q4.get("why", "")).startswith("debt-like balance or interest present"):
            rows = s1.recent_filings(sub)
            q10 = s1.latest(rows, ("10-Q",))
            fy0 = out["fy0_end"]
            ok, why = zero_debt(cf, fy0, q10)
            out["sq4"]["D2"] = why
            if ok:
                use_q = q10 is not None and q10["reportDate"] > fy0
                k10 = s1.latest(rows, ("10-K",))
                bs_acc, bs_end = (q10["accessionNumber"], q10["reportDate"]) if use_q else (k10["accessionNumber"], fy0)
                cash = s1.instant(cf, ["CashAndCashEquivalentsAtCarryingValue"], bs_acc, bs_end) or \
                    s1.instant(cf, ["CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"], bs_acc, bs_end)
                sec = next((x for x in (s1.instant(cf, [c], bs_acc, bs_end) for c in s3.SEC_CUR) if x), None)
                if cash is not None:
                    net = cash["val"] + (sec["val"] if sec else 0)
                    ou = out["owner_cash_usd_m"]["upkeep"]
                    lab = ("Net cash" if net >= 0 else "Heavy debt") if ou > 0 else ("Cash cushion, no cash generation" if net >= 0 else "Debt and no cash generation")
                    out["Q4"] = {"label": lab, "net_cash_usd_m": s1.r4(net / 1e6), "debt_usd_m": 0.0, "debt_basis": "SQ-4 D2: " + why, "interest_cover": None}
                    out["flags"].append("SQ-4 D2 zero debt")
                    out["not_screened_out"] = (all(out["Q1"][b].get("label") == "Price needs common growth" for b in out["Q1"])
                                               and all(out["Q6"][b].get("label") == "Beats 10% if it does well" for b in out["Q6"])
                                               and out["Q2"] == "Growing" and out["Q4"].get("label") in ("Net cash", "Manageable debt"))
        if notes:
            out["flags"].append("SQ-4: " + "; ".join(sorted(set(n.split(" for ")[0].split(" to ~")[0] for n in notes))))
    return out


# ------------------------------------------------------------------ D4: stale RPO in UW-1 backing
def underwrite4(t, sq, price_src, br, run_date):
    sys.path.insert(0, str(Path(__file__).resolve().parent / "uw1"))
    import uw1
    r = uw1.underwrite(t, sq, price_src, br)
    b = r["backing"]
    if b.get("rpo_latest_date") and (run_date - d(b["rpo_latest_date"])).days > 400:
        b["rpo_removed"] = f"SQ-4 D4: RPO dated {b['rpo_latest_date']} is more than 400 days old"
        b["rpo_latest_usd_m"] = b["rpo_latest_date"] = b["rpo_growth"] = None
    return r


# ------------------------------------------------------------------ D7: closing print
def price_for_run(chart, fetched_utc, run_date):
    ip = s3.intraday_price(chart)
    if ip and ip[0] >= f"{run_date.isoformat()} 16:00 New York" and ip[0][:10] == run_date.isoformat():
        return ip
    return s3.completed_close(chart, fetched_utc)
