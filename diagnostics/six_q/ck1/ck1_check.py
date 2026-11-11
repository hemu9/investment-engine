"""CK-1 provenance check and the labelled 12-month approximation (post hoc arithmetic, not a screen input)."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import ck1  # noqa: E402
import sixq as s1  # noqa: E402


def main():
    m = json.loads((HERE / "ck1_metrics.json").read_text())
    tx = ck1.text("sec/filings/ck1/CHKP_6k_2026-11-02_ex.htm")
    ok, bad = [], []
    for r in m["records"]:
        probs = ([] if r["quote"] in tx else ["quote not found verbatim"]) + [f"number {n} not in quote" for n in r["numbers"] if n not in r["quote"]]
        (bad if probs else ok).append({**r, "problems": probs} if probs else r)
    o = json.loads((HERE / "ck1_output.json").read_text())
    fy = o["sq"]["ttm_usd_m"]  # FY2025 basis (FY0)
    g = {r["metric"].split(" (")[0]: r for r in ok}
    approx = None
    if all(k in g for k in ("Operating cash flow", "Capex", "Stock-based compensation")):
        ocf = fy["OCF"] + g["Operating cash flow"]["nine_months"][0] - g["Operating cash flow"]["nine_months"][1]
        cap = fy["CAPEX"] + g["Capex"]["nine_months"][0] - g["Capex"]["nine_months"][1]
        sbc = fy["SBC"] + g["Stock-based compensation"]["nine_months"][0] - g["Stock-based compensation"]["nine_months"][1]
        oc = ocf - cap - sbc
        mv = o["sq"]["market_value_usd_b"] * 1e9
        bear, _ = s1.solve_r(oc * 1e6, mv, -0.03, 0.07)
        s1g, _ = s1.solve_g(oc * 1e6, mv, 0.0, 0.07)
        approx = {"status": "POST HOC approximation: FY2025 XBRL + 9M 2026 - 9M 2025 from the unaudited release; not a screen input",
                  "ocf_m": round(ocf, 1), "capex_m": round(cap, 1), "sbc_m": round(sbc, 1), "owner_cash_m": round(oc, 1),
                  "fy2025_owner_cash_m": o["sq"]["owner_cash_usd_m"]["strict"], "bear_return_10y": round(bear, 4), "S1_breakeven": round(s1g, 4),
                  "price_to_owner_cash": round(mv / 1e6 / oc, 1)}
    (HERE / "ck1_checked.json").write_text(json.dumps({"checked": ok, "dropped": bad, "approx_12m": approx}, indent=1) + "\n")
    print("passed", len(ok), "dropped", len(bad), [(b["metric"], b["problems"]) for b in bad])
    print(json.dumps(approx, indent=1))


if __name__ == "__main__":
    main()
