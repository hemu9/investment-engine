"""POST HOC illustration for ServiceTitan, added after TTAN_PLAN.md was frozen and after the results were seen.

Arithmetic only, with no new data and no tuning. It finds the owner cash needed in year 10 for a 10% yearly
return from today's market value, with the stake valued at 20x that cash and interim cash ignored. It then
shows that amount as a share of year-10 revenue under three revenue-growth cases:
  - the UW-1 base growth;
  - the UW-1 bull growth;
  - the latest fiscal year's growth, kept up for ten years.
It writes the "illustration" key of ttan_output.json.

    python3 -I diagnostics/six_q/ttan/ttan.py && python3 -I diagnostics/six_q/ttan/ttan_illustration.py
"""

import json
from pathlib import Path

OUT = Path(__file__).resolve().parent / "ttan_output.json"


def main():
    o = json.loads(OUT.read_text())
    sq, uw = o["sq3"], o["uw1"]
    mv = sq["market_value_usd_b"] * 1000
    rev = sq["ttm_usd_m"]["REV"]
    need = mv * 1.10 ** 10 / 20
    fy = uw["history"]
    g_cur = fy["2026-01-31"]["revenue_usd_m"] / fy["2025-01-31"]["revenue_usd_m"] - 1
    rows = []
    for name, g in (("typical for its size", uw["scenarios"]["base"]["growth"]),
                    ("top quarter for its size", uw["scenarios"]["bull"]["growth"]),
                    ("its latest year's growth, kept up for ten years", g_cur)):
        r10 = rev * (1 + g) ** 10
        rows.append({"case": name, "growth": round(g, 4), "revenue_y10_usd_m": round(r10, 1),
                     "owner_cash_margin_needed": round(need / r10, 4)})
    o["illustration"] = {
        "status": "POST HOC illustration (arithmetic only; not in TTAN_PLAN.md): owner cash needed in year 10 for a 10% yearly return at 20x, ignoring interim cash",
        "market_value_usd_m": round(mv, 1), "owner_cash_needed_year10_usd_m": round(need, 1), "rows": rows,
        "owner_cash_margin_ttm": round(sq["owner_cash_usd_m"]["strict"] / rev, 4),
        "cash_before_stock_pay_margin_ttm": round((sq["ttm_usd_m"]["OCF"] - sq["ttm_usd_m"]["CAPEX"]) / rev, 4),
        "sbc_share_of_revenue_ttm": round(sq["ttm_usd_m"]["SBC"] / rev, 4),
        "latest_fy_revenue_growth": round(g_cur, 4)}
    OUT.write_text(json.dumps(o, indent=1, sort_keys=True, default=str))
    print(json.dumps(o["illustration"], indent=1))


if __name__ == "__main__":
    main()
