"""NET pilot, NET-4: point-in-time retrospectives at T1 (preregistered, R0/R1) and T2 (post hoc, R1 §3).

Semantics: RESEARCH_AS_OF(T) (`docs/data_model.md` §2.1). A value is admissible only if
it comes from a collected SEC document whose submissions-index acceptanceDateTime is at
or before T (R0 §4), or is the close of session P (or H), which ends at T. The script
stops if any reconstruction value fails that test. Arithmetic is exact (Fraction).

`after_cutoff` holds post-T disclosure for comparison only. It is never part of a
reconstruction, and the retrospective documents keep it below their reconstruction marker.

    python3 -I diagnostics/net_pilot/retro.py
"""

from __future__ import annotations

import datetime as dt
import json
import re
import sys
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import drivers_v003  # noqa: E402
import extract  # noqa: E402
import price_event  # noqa: E402  (frozen R0 code; only its verified loader is used)
import sec_fetch as sf  # noqa: E402
from extract import _days, _r4  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "retro_output.json"
NY = ZoneInfo("America/New_York")
REV = "RevenueFromContractWithCustomerExcludingAssessedTax"
OCF = "NetCashProvidedByUsedInOperatingActivities"
PPE = "PaymentsToAcquirePropertyPlantAndEquipment"
SBC = "ShareBasedCompensation"
LINES = {"Cost of revenue": "CostOfRevenue", "S&M": "SellingAndMarketingExpense",
         "R&D": "ResearchAndDevelopmentExpense", "G&A": "GeneralAndAdministrativeExpense"}

r1 = json.loads((HERE / "r1_event.json").read_text())
m2 = json.loads((HERE / "r1_post_hoc_m2.json").read_text())

CUTS = {
    "T1": {"status": "PREREGISTERED (R0, R1 §2)", "T": r1["cutoff"]["T_utc"],
           "peak": r1["movement"]["peak_P"], "low": r1["movement"]["trough_Q"],
           "ytd_days": range(270, 276), "fcf_fy": "Q95", "fcf_ytd": "Q85", "liquidity": "Q86",
           "guide": "Q87", "class_a": "Q88", "class_b": "Q89", "large": "Q76"},
    "T2": {"status": "POST HOC (R1 §3; defined after prices were seen)", "T": m2["T2_utc"],
           "peak": m2["high_H"], "low": m2["lowest_after_H"],
           "ytd_days": range(180, 185), "fcf_fy": "Q105", "fcf_ytd": "Q98", "liquidity": "Q99",
           "guide": "Q100", "class_a": "Q101", "class_b": "Q102", "large": None},
    # Not a retrospective: the same arithmetic on everything public at L, for dossier v004.
    "L_present": {"status": "PRESENT-DAY (as of L, the 2026-11-06 close); not a retrospective",
                  "T": "2026-11-06T21:00:00+00:00", "peak": {"date": r1["series"]["last_completed_session_L"], "close": r1["disclosure"]["L_close"]},
                  "low": None, "ytd_days": range(270, 276), "fcf_fy": "Q105", "fcf_ytd": "Q39", "liquidity": "Q20",
                  "guide": "Q21", "class_a": "Q28", "class_b": "Q34", "large": None},
}


def utc(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def nums(s: str) -> list[int]:
    return [int(x.replace(",", "")) for x in re.findall(r"\d[\d,]*", s)]


def sessions() -> list[tuple[dt.date, Decimal]]:
    """Completed sessions, parsed exactly as the frozen price_event.event() does."""
    entry, payload = price_event._load_verified()
    res = payload["chart"]["result"][0]
    fetch_ny = dt.datetime.fromisoformat(entry["fetched_at_utc"]).astimezone(NY).date()
    out = {}
    for ts, c in zip(res["timestamp"], res["indicators"]["quote"][0]["close"]):
        day = dt.datetime.fromtimestamp(ts, tz=dt.timezone.utc).astimezone(NY).date()
        if c is not None and day < fetch_ny:
            out[day] = Decimal(c)
    return sorted(out.items())


def close_16(day: dt.date) -> dt.datetime:
    return dt.datetime.combine(day, dt.time(16, 0), tzinfo=NY).astimezone(dt.timezone.utc)


def build(name: str, cut: dict, ctx: dict) -> dict:
    T = utc(cut["T"])
    acc = ctx["acc"]

    def admissible(accn: str) -> None:
        if utc(acc[accn]) > T:
            raise SystemExit(f"{name}: {accn} accepted {acc[accn]} after T")

    def quote(qid: str) -> str:
        q = ctx["quotes"][qid]
        admissible(q["accn"])
        return q["quote"]

    collected = [r for r in ctx["filings"] if r["accessionNumber"] in ctx["local"] and utc(r["acceptanceDateTime"]) <= T]
    tenk = max((r for r in collected if r["form"] == "10-K"), key=lambda r: r["reportDate"])
    tenq = max((r for r in collected if r["form"] == "10-Q"), key=lambda r: r["reportDate"])
    for r in (tenk, tenq):
        admissible(r["accessionNumber"])
    fy = tenk["reportDate"][:4]

    # Annual values, each from its own 10-K, all accepted <= T.
    annual = {}
    for c, by_year in ctx["ex"]["annual_as_first_reported"].items():
        for y, f in by_year.items():
            if utc(f["acceptanceDateTime"]) <= T:
                annual.setdefault(c, {})[y] = Fraction(f["val"])
    # Year-to-date values (current and prior year) from the latest admissible 10-Q itself.
    ytd: dict[str, dict[str, Fraction]] = {}
    inst: dict[str, Fraction] = {}
    for c in extract.FLOW + extract.INSTANT:
        for u in ctx["facts"].get(c, {}).get("units", {}).values():
            for f in u:
                if f["accn"] != tenq["accessionNumber"]:
                    continue
                if "start" in f and (_days(f) or 0) in cut["ytd_days"]:
                    ytd.setdefault(c, {})["cur" if f["end"] == tenq["reportDate"] else "prior"] = Fraction(f["val"])
                elif "start" not in f and f["end"] == tenq["reportDate"]:
                    inst[c] = Fraction(f["val"])

    def ttm(c: str) -> Fraction:
        return annual[c][fy] + ytd[c]["cur"] - ytd[c]["prior"]

    fcf_fy = nums(quote(cut["fcf_fy"]).split("|", 1)[1])[2]
    fcf_ytd = nums(quote(cut["fcf_ytd"]).split("|", 1)[1])
    ttm_company_fcf = Fraction(fcf_fy + fcf_ytd[2] - fcf_ytd[3]) * 1000
    shares_k = sum(nums(re.search(r"; ([\d,]+) and [\d,]+ shares issued", quote(q)).group(1))[0]
                   for q in (cut["class_a"], cut["class_b"]))
    price = Fraction(Decimal(cut["peak"]["close"]))
    mv = price * shares_k * 1000
    g = nums(quote(cut["guide"]).split("Total revenue of", 1)[1].replace(".0", ""))
    guide_mid = Fraction(g[0] + g[1], 2) * 1_000_000
    liquidity = Fraction(Decimal(re.search(r"were \$([\d,.]+) million", quote(cut["liquidity"])).group(1).replace(",", ""))) * 1_000_000

    # D-SPLIT rows whose revenue release and DBNR document are both admissible.
    split = []
    dbnr_docs = {t["groups"][1]: t for t in ctx["ex"]["text_metrics"] if t["metric"] == "DBNR_QUARTER"}
    for label, qid, period in drivers_v003.QUARTERS:
        q, d = ctx["quotes"][qid], dbnr_docs[period]
        if utc(acc[q["accn"]]) > T or utc(d["acceptanceDateTime"]) > T:
            continue
        cur, prior = drivers_v003.revenue_pair(q["quote"])
        s = drivers_v003.split(cur, prior, int(d["groups"][0]))
        split.append({"quarter": label, "source": qid, "dbnr_doc": d["accn"], "dbnr_pct": int(d["groups"][0]),
                      "growth": _r4(s["growth"]), "existing_points": _r4(s["existing"]), "new_points": _r4(s["new"])})
    rpo = [t for t in ctx["ex"]["text_metrics"] if t["metric"] == "RPO" and utc(t["acceptanceDateTime"]) <= T]
    rpo_now = next(t for t in rpo if t["accn"] == tenq["accessionNumber"])
    year_ago = str(int(tenq["reportDate"][:4]) - 1) + tenq["reportDate"][4:]
    rpo_prev = next(t for t in rpo if dt.datetime.strptime(t["groups"][2], "%B %d, %Y").date().isoformat() == year_ago)
    if cut["large"]:
        lg = nums(quote(cut["large"]).split("$100,000", 1)[1])[:2]
        large_src = cut["large"]
    else:
        t = next(t for t in ctx["ex"]["text_metrics"] if t["metric"] == "LARGE_CUSTOMERS_10Q" and t["accn"] == tenq["accessionNumber"])
        admissible(t["accn"])
        lg, large_src = nums(" ".join(t["groups"][:2])), f"text_metrics LARGE_CUSTOMERS_10Q {t['accn']}"

    out = {
        "status": cut["status"], "semantics": "RESEARCH_AS_OF(T)", "T_utc": cut["T"],
        "price_at_T": {"session": cut["peak"]["date"], "close": cut["peak"]["close"]},
        "admissible_collected_documents": len(collected),
        "latest_10k": tenk["accessionNumber"], "latest_10q": tenq["accessionNumber"], "latest_10q_period_end": tenq["reportDate"],
        "annual_years": sorted(annual[REV]),
        "ttm": {"revenue_usd_m": _r4(ttm(REV) / 10**6), "sbc_usd_m": _r4(ttm(SBC) / 10**6),
                "ocf_less_ppe_usd_m": _r4((ttm(OCF) - ttm(PPE)) / 10**6),
                "company_fcf_usd_m": _r4(ttm_company_fcf / 10**6), "sources": [cut["fcf_fy"], cut["fcf_ytd"]]},
        "ytd": {"revenue_growth": _r4(ytd[REV]["cur"] / ytd[REV]["prior"] - 1),
                "gross_margin": {k: _r4(1 - ytd["CostOfRevenue"][k] / ytd[REV][k]) for k in ("cur", "prior")},
                "cost_share": {n: {k: _r4(ytd[c][k] / ytd[REV][k]) for k in ("cur", "prior")} for n, c in LINES.items()},
                "sbc_share": {k: _r4(ytd[SBC][k] / ytd[REV][k]) for k in ("cur", "prior")}},
        "shares_class_a_plus_b_k": shares_k, "share_sources": [cut["class_a"], cut["class_b"]],
        "market_value_usd_m": _r4(mv / 10**6),
        "derived": {
            "market_value_over_ttm_revenue": _r4(mv / ttm(REV)),
            "market_value_over_fy_guidance_mid": _r4(mv / guide_mid),
            "ttm_company_fcf_over_market_value": _r4(ttm_company_fcf / mv),
            "ttm_company_fcf_less_sbc_usd_m": _r4((ttm_company_fcf - ttm(SBC)) / 10**6),
            "ttm_sbc_over_ttm_revenue": _r4(ttm(SBC) / ttm(REV)),
            "fy_guidance_mid_usd_m": _r4(guide_mid / 10**6), "guidance_source": cut["guide"],
        },
        "balance_sheet": {"cash_plus_afs_usd_m": _r4(liquidity / 10**6), "source": cut["liquidity"],
                          "convertible_debt_carrying_usd_m": _r4((inst.get("ConvertibleDebtCurrent", 0) + inst.get("ConvertibleDebtNoncurrent", 0)) / 10**6)},
        "growth_split": split,
        "rpo": {"now_usd_m": rpo_now["groups"][0], "year_ago_usd_m": rpo_prev["groups"][0],
                "growth": _r4(Fraction(Decimal(rpo_now["groups"][0].replace(",", ""))) / Fraction(Decimal(rpo_prev["groups"][0].replace(",", ""))) - 1),
                "due_12m_pct": rpo_now["groups"][3], "sources": [rpo_now["accn"], rpo_prev["accn"]]},
        "large_customers": {"now": lg[0], "year_ago": lg[1], "growth": _r4(Fraction(lg[0], lg[1]) - 1), "source": large_src},
    }
    for t in (rpo_now, rpo_prev):
        admissible(t["accn"])

    if cut["low"] is None:
        return out
    # ---- After the cutoff: disclosure for comparison only, never part of the reconstruction.
    ses = ctx["sessions"]
    low_day = dt.date.fromisoformat(cut["low"]["date"])
    end = close_16(low_day)
    p_close, q_close = Fraction(Decimal(cut["peak"]["close"])), Fraction(Decimal(cut["low"]["close"]))
    in_window = sorted((r for r in ctx["filings"] if T < utc(r["acceptanceDateTime"]) <= end), key=lambda r: r["acceptanceDateTime"])
    first_8k = next((r for r in in_window if r["form"].startswith("8-K")), None)
    realised = None
    if first_8k:
        before = [(d, c) for d, c in ses if close_16(d) <= utc(first_8k["acceptanceDateTime"])][-1]
        realised = {"first_company_8k": first_8k["accessionNumber"], "accepted": first_8k["acceptanceDateTime"],
                    "last_close_before_it": {"session": before[0].isoformat(), "close": str(before[1])},
                    "share_of_decline_already_realised": _r4((p_close - Fraction(before[1])) / (p_close - q_close))}
    after_low = [(d, c) for d, c in ses if d > low_day]
    out["after_cutoff"] = {
        "status": "POST-T DISCLOSURE: comparison only, not part of the reconstruction",
        "low": cut["low"], "decline": _r4(1 - q_close / p_close), "window_end_utc": end.isoformat(),
        "filings_in_window_by_form": {f: sum(1 for r in in_window if r["form"] == f) for f in sorted({r["form"] for r in in_window})},
        "company_reports_in_window": [{"accn": r["accessionNumber"], "form": r["form"], "accepted": r["acceptanceDateTime"]}
                                      for r in in_window if r["form"].split("/")[0] in ("8-K", "10-K", "10-Q")],
        "before_first_company_8k": realised,
        "next_session_after_low": {"session": after_low[0][0].isoformat(), "close": str(after_low[0][1])} if after_low else None,
        "L": {"session": ses[-1][0].isoformat(), "close": str(ses[-1][1]),
              "change_from_T_close": _r4(Fraction(ses[-1][1]) / p_close - 1)},
    }
    return out


def main() -> None:
    filings = sf.filings()
    man = json.loads(sf.MANIFEST.read_text())
    ctx = {
        "filings": filings,
        "acc": {r["accessionNumber"]: r["acceptanceDateTime"] for r in filings},
        "local": {e["local_file"].split("filings/")[1].split("/")[0] for e in man if "filings/" in e["local_file"]},
        "quotes": {q["id"]: q for q in json.loads((HERE / "quotes.json").read_text())},
        "ex": json.loads(extract.OUT.read_text()),
        "facts": json.loads(sf.load_verified(extract.CF))["facts"]["us-gaap"],
        "sessions": sessions(),
    }
    out = {name: build(name, cut, ctx) for name, cut in CUTS.items()}
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
