"""EFF-1 part 2: sanity flags (EFF1_PLAN.md §2). They warn; they never withhold a company or change a verdict.

    flags(sq, sub, cf, uw=None, run_date=None) -> [{"flag": ..., "detail": ...}]
    cpi_gaps(months, first_year, last_year) -> years missing months (the last year may be partial)
"""

import datetime as dt
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "vm"), str(SQ / "an1"), str(SQ / "cand"), str(SQ / "uw1"), str(SQ.parent / "net_pilot")]
import sixq3 as s3  # noqa: E402
import vm  # noqa: E402

SPAC_WORDS = re.compile(r"\b(acquisition|merger|blank check|spac)\b|capital corp", re.I)


def _recent(sub):
    r = (sub.get("filings") or {}).get("recent") or {}
    return [{"form": r["form"][i], "date": r["filingDate"][i], "report": (r.get("reportDate") or [""] * len(r["form"]))[i],
             "items": (r.get("items") or [""] * len(r["form"]))[i] or ""} for i in range(len(r.get("form", [])))]


def despac_signals(sub, today=None):
    today = today or dt.date.today()
    rows = _recent(sub)
    out = []
    k = max((x["date"] for x in rows if x["form"] == "10-K"), default=None)
    short = short_history(sub, today)
    # D26 matters only until the first post-merger 10-K: a SPAC former name counts only if the rename came after the latest 10-K
    for x in (sub.get("formerNames") or []):
        to = (x.get("to") or "")[:10]
        if SPAC_WORDS.search(x.get("name", "")) and to and (k is None or to > k):
            out.append(f"former name {x['name']!r} until {to}" + (f", after the latest 10-K ({k})" if k else ", and no 10-K yet"))
            break
    # an 8-K item 2.01 is an ordinary acquisition for an established filer; with a short history it is a SPAC sign
    e201 = [x["date"] for x in rows if x["form"] in ("8-K", "8-K/A") and "2.01" in x["items"] and (k is None or x["date"] > k)]
    if e201 and short:
        out.append(f"8-K item 2.01 (completed acquisition) on {min(e201)} within a filing history under 3 years")
    if (str(sub.get("sic") or "") == "6770"):
        out.append("SIC 6770 (blank check)")
    merger = sorted({x["form"] for x in rows if x["form"] in ("S-4", "S-4/A", "425", "DEFM14A")})
    if merger and short:  # established acquirers also file S-4s; only with a short history is it a SPAC sign
        out.append(f"merger filings ({', '.join(merger)}) within a filing history under 3 years")
    return out


def short_history(sub, today=None):
    today = today or dt.date.today()
    rows = _recent(sub)
    if (sub.get("filings") or {}).get("files"):  # older filing pages exist: a long history
        return None
    first = min((x["date"] for x in rows), default=None)
    if first and (today - dt.date.fromisoformat(first)).days < 3 * 365:
        return first
    return None


def basis_kind(sq, sub):
    """D28 label for an FY0 basis: is the latest filing the annual report, or did a 10-Q follow it?"""
    if not str(sq.get("basis") or "").startswith("FY0"):
        return None
    rows = _recent(sub)
    k = max((x["report"] for x in rows if x["form"] == "10-K" and x["report"]), default=None)
    q = max((x["report"] for x in rows if x["form"] == "10-Q" and x["report"]), default=None)
    if k and (q is None or q < k):
        return "current annual (no 10-Q since the 10-K)"
    return "fallback (a 10-Q after FY0 exists; fiscal-year figures used)"


def flags(sq, sub, cf, uw=None, run_date=None):
    run_date = run_date or dt.date.today()
    out = []
    mv = (sq.get("market_value_usd_b") or 0) * 1e9
    g = cf.get("facts", {}).get("us-gaap", {})
    cash = (vm.inst(g, ["CashAndCashEquivalentsAtCarryingValue"]) or 0) + (vm.inst(g, ["ShortTermInvestments", "MarketableSecuritiesCurrent"]) or 0)
    if mv and cash > mv:
        out.append({"flag": "cash_above_market_value", "detail": f"tagged cash and short-term investments ${cash / 1e9:,.2f}B vs market value ${mv / 1e9:,.2f}B"})
    nc = ((sq.get("Q4") or {}).get("net_cash_usd_m") or 0) * 1e6
    if mv and nc > mv:
        out.append({"flag": "net_cash_above_market_value", "detail": f"net cash ${nc / 1e9:,.2f}B vs market value ${mv / 1e9:,.2f}B"})
    sig = despac_signals(sub, run_date)
    if sig:
        out.append({"flag": "possible_despac", "detail": "; ".join(sig) + " (D26: figures may span the shell period)"})
    sh = short_history(sub, run_date)
    if sh:
        out.append({"flag": "short_filing_history", "detail": f"first filing on {sh} (under 3 years)"})
    s2 = ((uw or {}).get("uw2") or {}).get("S2_ttm_over_mean3")
    if s2 is not None and (s2 > 2 or s2 < 0.5):
        out.append({"flag": "owner_cash_spike", "detail": f"12-month owner cash is {s2:.2f}x its three-fiscal-year mean"})
    dei = cf.get("facts", {}).get("dei", {})
    cover = [x for x in dei.get("EntityCommonStockSharesOutstanding", {}).get("units", {}).get("shares", [])]
    dil = [x for x in g.get("WeightedAverageNumberOfDilutedSharesOutstanding", {}).get("units", {}).get("shares", []) if x.get("start")]
    if cover and dil:
        c = max(cover, key=lambda x: (x["end"], x["filed"]))
        d = max(dil, key=lambda x: (x["end"], x["filed"]))
        if c["val"] and d["val"] and not 0.75 <= c["val"] / d["val"] <= 1.25:
            out.append({"flag": "shares_mismatch", "detail": f"cover shares {c['val'] / 1e6:,.1f}M ({c['end']}) vs diluted weighted {d['val'] / 1e6:,.1f}M ({d['end']})"})
    bk = basis_kind(sq, sub)
    if bk:
        out.append({"flag": "annual_basis_kind", "detail": bk})
    pr = (sq.get("price") or {}).get("session")
    if pr:
        pd_ = dt.date.fromisoformat(str(pr)[:10])
        if (run_date - pd_).days > 5:
            out.append({"flag": "stale_price", "detail": f"price from {pd_}, {(run_date - pd_).days} days before the run date"})
    return out


def cpi_gaps(months, first, last):
    """Years in [first, last] with fewer than 12 monthly values; the last year may be partial (at least 1 month)."""
    gaps = []
    for y in range(first, last + 1):
        n = sum(1 for (yy, _) in months if yy == y)
        if (y < last and n < 12) or (y == last and n < 1):
            gaps.append(y)
    return gaps
