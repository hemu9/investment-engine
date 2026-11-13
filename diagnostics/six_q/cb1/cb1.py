"""CB-1 (CB1_PLAN.md) path B: Cerebras underwriting from the verified manual record. Writes cb1_output.json."""

import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(HERE), str(SQ), str(SQ / "uw1")]
import sixq as s1  # noqa: E402
import sixq3 as s3  # noqa: E402
import sixq4 as s4  # noqa: E402

M = json.loads((HERE / "cb1_manual.json").read_text())
SCEN = {"bear": ("fixed", -0.03, 0.07), "base": ("median", None, 0.05), "bull": ("upper_quartile", None, 0.04)}  # = uw1.SCEN


def rows(sec):
    return {r["item"]: r for r in M["figures"][sec]["rows"]}


def main():
    fy, q, bal, sh = rows("FY2025_FY2024"), rows("9M2026_9M2025"), rows("balance_2026_09_30"), M["figures"]["shares"]
    # cross-check the 10-Q figures against SEC companyfacts (independent tagging)
    cf = json.loads(s1.load_verified("data/six_q/raw/sec/companyfacts/CIK0002021728.json"))
    g = cf["facts"]["us-gaap"]
    def tag(concept, start, end):
        xs = [x for x in g.get(concept, {}).get("units", {}).get("USD", []) if x.get("start") == start and x["end"] == end]
        return xs[-1]["val"] / 1000 if xs else None
    xcheck = {"revenue_9m2026": (q["revenue"]["m9_2026"], tag("RevenueFromContractWithCustomerExcludingAssessedTax", "2026-01-01", "2026-09-30")),
              "ocf_9m2026": (q["ocf"]["m9_2026"], tag("NetCashProvidedByUsedInOperatingActivities", "2026-01-01", "2026-09-30")),
              "sbc_9m2026": (q["sbc"]["m9_2026"], tag("ShareBasedCompensation", "2026-01-01", "2026-09-30")),
              "revenue_9m2025": (q["revenue"]["m9_2025"], tag("RevenueFromContractWithCustomerExcludingAssessedTax", "2025-01-01", "2025-09-30"))}
    # price (CB1_PLAN: completed close after 16:30 New York, else labelled intraday)
    lf = "data/six_q/raw/prices/cb1/CBRS.json"
    chart = json.loads(s1.load_verified(lf))
    fetched = s1.fetched_at(lf)
    price = s3.completed_close(chart, fetched)
    res = chart["chart"]["result"][0]
    closes = [(dt.datetime.fromtimestamp(t, s1.NY).date().isoformat(), c) for t, c in zip(res["timestamp"], res["indicators"]["quote"][0]["close"]) if c]
    shares = sh["class_a"] + sh["class_b"] + sh["class_n"]
    mv = price[1] * shares / 1e6  # $M
    # trailing 12 months to 2026-09-30 = FY2025 + 9M2026 - 9M2025
    ttm = {k: fy[k]["fy2025"] + q[k]["m9_2026"] - q[k]["m9_2025"] for k in ("revenue", "gross_profit", "operating_income", "net_income", "ocf", "capex", "sbc")}
    ttm = {k: v / 1000 for k, v in ttm.items()}
    owner_cash = ttm["ocf"] - ttm["capex"] - ttm["sbc"]
    cashlike = (bal["cash_restricted_investments"]["cash"] + bal["cash_restricted_investments"]["investments"]) / 1000
    loan = bal["working_capital_loan"]["outstanding"] / 1000
    warrants_asset = (bal["customer_warrants_current"]["value"] + bal["customer_warrants_noncurrent"]["value"]) / 1000
    # UW-1 growth cases for the revenue size class (Base Rate Book), as uw1.underwrite
    br = s1.base_rates()
    cpi = s1.bls_deflator(s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_2015.json"), s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_latest.json"))
    rng = s1.size_class(ttm["revenue"] * cpi["deflator_to_2015"], br)  # as sixq3: TTM revenue in 2015 dollars
    size = rng["name"]
    dist = s1.distribution(rng, br)
    p50, _ = s1.percentile_growth(dist, 0.50)
    p25, _ = s1.percentile_growth(dist, 0.25)
    growth = {"base": (1 + p50 / 100) * 1.025 - 1, "bull": (1 + p25 / 100) * 1.025 - 1}
    scen = {}
    for name, (kind, g0, y) in SCEN.items():
        gg = g0 if kind == "fixed" else growth["base" if kind == "median" else "bull"]
        r, st = s1.solve_r(owner_cash * 1e6, mv * 1e6, gg, y) if owner_cash > 0 else (None, "no owner cash")
        scen[name] = {"growth": round(gg, 4), "exit_yield": y, "return_10y": r, "status": st}
    # what the price requires (pre-specified in CB1_PLAN)
    need = mv * 1.10 ** 10 / 20
    g_fy = fy["revenue"]["fy2025"] / fy["revenue"]["fy2024"] - 1
    req = []
    for case, gg in (("UW-1 base growth (typical for its size)", growth["base"]), ("UW-1 bull growth (top quarter for its size)", growth["bull"]),
                     ("fiscal 2025 growth (+75.7%) kept up for ten years", g_fy)):
        r10 = ttm["revenue"] * (1 + gg) ** 10
        req.append({"case": case, "growth": round(gg, 4), "revenue_y10_usd_m": round(r10, 1), "owner_cash_margin_needed": round(need / r10, 4)})
    # POST HOC (not in CB1_PLAN; added after the backlog was read): revenue implied by the stated recognition schedule of the $26.1B backlog
    rpo = 26100.0
    rpo_y12, rpo_y34 = rpo * 0.33 / 2, rpo * 0.44 / 2
    post_hoc = {"status": "POST HOC illustration, not in CB1_PLAN.md: the year-10 owner cash needed, as a share of the yearly revenue implied by the backlog schedule, if revenue never grew past it",
                "backlog_usd_m": rpo, "per_year_months_1_24_usd_m": round(rpo_y12, 1), "per_year_months_25_48_usd_m": round(rpo_y34, 1),
                "owner_cash_margin_needed_at_months_25_48_rate": round(need / rpo_y34, 4)}
    out = {"plan": "CB1_PLAN.md", "path": "B (compute4: NOT_CHECKED, no annual report)", "influence": "SHADOW_ONLY",
           "price": {"date": price[0], "close": price[1], "fetched_utc": fetched.isoformat(), "note": "Q3 results (8-K item 2.02) were accepted at 16:03:59 New York on 2026-11-12, after this close"},
           "ipo": {"price": 185.0, "first_close": round(closes[0][1], 2), "first_day": closes[0][0], "low_close": min(closes, key=lambda x: x[1]), "trading_days": len(closes)},
           "shares": {"total": shares, "class_a": sh["class_a"], "class_b": sh["class_b"], "class_n": sh["class_n"], "as_of": sh["date"],
                      "warrants_up_to": {"OpenAI": 33445026, "G42": 1857516}},
           "market_value_usd_m": round(mv, 1),
           "cash_and_investments_usd_m": round(cashlike, 1), "restricted_cash_usd_m": bal["cash_restricted_investments"]["restricted"] / 1000,
           "working_capital_loan_usd_m": loan, "net_cash_usd_m": round(cashlike - loan, 1), "enterprise_value_usd_m": round(mv - (cashlike - loan), 1),
           "customer_warrant_assets_usd_m": round(warrants_asset, 1),
           "ttm_to_2026_09_30_usd_m": {k: round(v, 1) for k, v in ttm.items()}, "owner_cash_ttm_usd_m": round(owner_cash, 1),
           "margins_ttm": {"gross": round(ttm["gross_profit"] / ttm["revenue"], 4), "operating": round(ttm["operating_income"] / ttm["revenue"], 4),
                           "owner_cash": round(owner_cash / ttm["revenue"], 4), "cash_before_stock_pay": round((ttm["ocf"] - ttm["capex"]) / ttm["revenue"], 4),
                           "sbc_share": round(ttm["sbc"] / ttm["revenue"], 4)},
           "sbc_q3_2026_annualised_usd_m": q["sbc"]["q3_2026"] * 4 / 1000,
           "history": {"fy2024": {k: fy[k]["fy2024"] / 1000 for k in fy}, "fy2025": {k: fy[k]["fy2025"] / 1000 for k in fy}},
           "price_to_sales_ttm": round(mv / ttm["revenue"], 1), "ev_to_sales_ttm": round((mv - (cashlike - loan)) / ttm["revenue"], 1),
           "size_class": size, "scenarios": scen, "lopsided_on_price": False if owner_cash <= 0 else None,
           "S1": "not computed: owner cash is negative",
           "price_requires": {"owner_cash_needed_year10_usd_m": round(need, 1), "rows": req}, "post_hoc_backlog": post_hoc,
           "crosscheck_companyfacts_usd_k": xcheck}
    (HERE / "cb1_output.json").write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({k: out[k] for k in ("price", "ipo", "market_value_usd_m", "net_cash_usd_m", "enterprise_value_usd_m", "ttm_to_2026_09_30_usd_m", "owner_cash_ttm_usd_m",
                                          "margins_ttm", "size_class", "price_requires", "post_hoc_backlog", "crosscheck_companyfacts_usd_k", "price_to_sales_ttm", "ev_to_sales_ttm")}, indent=1, default=str))


if __name__ == "__main__":
    main()
