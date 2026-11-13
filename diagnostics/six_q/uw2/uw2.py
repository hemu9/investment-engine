"""UW-2 (UW2_RULES.md): stress tests on UW-1's stored values. No new data. Writes uw2_output.json.

    python3 -I diagnostics/six_q/uw2/uw2.py
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import sixq as s1  # noqa: E402

UW1 = HERE.parent / "uw1" / "uw1_output.json"
BEAR_G, BEAR_Y = -0.03, 0.07


def stress(r):
    mv = r["market_value_usd_b"] * 1e9
    oc = r["owner_cash_used_usd_m"]["strict"] * 1e6
    g0, st0 = s1.solve_g(oc, mv, 0.0, BEAR_Y)
    fy = sorted(r["history"])[-3:]
    vals = [r["history"][e].get("owner_cash_usd_m") for e in fy]  # missing year -> unknown (2026-11-13 robustness)
    mean3 = sum(vals) / len(vals) * 1e6 if len(vals) == 3 and all(v is not None for v in vals) else None
    if mean3 and mean3 > 0:
        rb, stb = s1.solve_r(mean3, mv, BEAR_G, BEAR_Y)
    else:
        rb, stb = None, "three-year mean not positive or not available"
    return {"price": r["price"], "price_source": r["price_source"], "market_value_usd_b": r["market_value_usd_b"],
            "owner_cash_used_usd_m": r["owner_cash_used_usd_m"]["strict"],
            "uw1_bear_return_10y": r["scenarios"]["bear"]["return_10y"],
            "S1_breakeven_yearly_change": round(g0, 4), "S1_status": st0,
            "S2_fiscal_years": fy, "S2_owner_cash_fy_usd_m": vals,
            "S2_mean3_usd_m": round(mean3 / 1e6, 1) if mean3 else None,
            "S2_ttm_over_mean3": round(oc / mean3, 3) if mean3 and mean3 > 0 else None,
            "S2_bear_return_from_mean3": round(rb, 4) if rb is not None else None, "S2_status": stb,
            "uw1_flags": {"Q2": r["six_q"]["Q2"], "debt": r["debt"]["label"], "net_cash_usd_m": r["debt"].get("net_cash_usd_m")}}


def main():
    data = json.loads(UW1.read_text())["companies"]
    sel = sorted(t for t, r in data.items() if r["lopsided_on_price"])
    out = {t: stress(data[t]) for t in sel}
    (HERE / "uw2_output.json").write_text(json.dumps({"rules": "UW2_RULES.md", "influence": "SHADOW_ONLY", "selection": sel,
                                                       "companies": out}, indent=1, sort_keys=True) + "\n")
    for t in sel:
        o = out[t]
        print(t, o["price_source"], "bear", o["uw1_bear_return_10y"], "| S1", o["S1_breakeven_yearly_change"], o["S1_status"],
              "| S2 ttm/mean3", o["S2_ttm_over_mean3"], "bear@mean3", o["S2_bear_return_from_mean3"], o["S2_owner_cash_fy_usd_m"], o["owner_cash_used_usd_m"])


if __name__ == "__main__":
    main()
