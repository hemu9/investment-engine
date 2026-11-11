"""Facts behind the review-2 corrections to the ServiceTitan page (SQ_REVIEW_2_TTAN.md F1-F4). No new data.

Every figure is read from companyfacts or the 10-K already on disk. Every quoted phrase is checked to appear
verbatim in the 10-K text. Writes ttan_review2_facts.json.

    python3 -I diagnostics/six_q/ttan/ttan_review2_facts.py
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import sixq as s1  # noqa: E402

CF = "data/six_q/raw/sec/companyfacts/CIK0001638826.json"
TENK = "data/six_q/raw/sec/filings/uw1/TTAN_10k.htm"
NO_DEBT = "As of January 31, 2026, we did not have any outstanding indebtedness."
ANTI = [("Stock options with service-only conditions", "3,764,038"), ("Unvested RSUs with service-only conditions", "4,766,271"),
        ("Stock options with performance or market conditions", "687,797"), ("Unvested early exercise of options", "29,108"),
        ("Unvested RSAs with service-only conditions", "52,054"), ("Unvested RSUs with performance conditions", "7,143,762")]


def val(g, c, start, end):
    return next(x["val"] for x in g[c]["units"]["USD"] if x.get("start") == start and x["end"] == end)


def main():
    g = json.loads(s1.load_verified(CF))["facts"]["us-gaap"]
    t = s1.load_verified(TENK).decode("utf-8", "replace")
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"&#160;|&nbsp;", " ", t)
    t = re.sub(r"\s+", " ", t)
    assert NO_DEBT in t
    for label, n in ANTI:
        assert re.search(re.escape(label) + r" " + re.escape(n) + r" ", t), label
    o = json.loads((HERE / "ttan_output.json").read_text())
    sq, ill = o["sq3"], o["illustration"]
    debt = {c: next(x["val"] for x in g[c]["units"]["USD"] if x["end"] == "2026-01-31" and x["form"] == "10-K") for c in ("LongTermDebt", "ShortTermBorrowings")}
    sw = (val(g, "PaymentsToDevelopSoftware", "2025-02-01", "2026-01-31") + val(g, "PaymentsToDevelopSoftware", "2026-02-01", "2026-07-31")
          - val(g, "PaymentsToDevelopSoftware", "2025-02-01", "2025-07-31")) / 1e6
    rev = sq["ttm_usd_m"]["REV"]
    anti = sum(int(n.replace(",", "")) for _, n in ANTI) / 1e6
    anti_perf = 7143762 / 1e6
    shares = sq["shares_m"]["val"] if isinstance(sq["shares_m"], dict) else sq["shares_m"]
    rv = "RevenueFromContractWithCustomerExcludingAssessedTax"
    h1 = val(g, rv, "2026-02-01", "2026-07-31") / val(g, rv, "2025-02-01", "2025-07-31") - 1
    hist = o["uw1"]["history"]
    fy = sorted(hist)
    out = {
        "status": "Facts for the review-2 page corrections (SQ_REVIEW_2_TTAN.md F1-F4); arithmetic on data already on disk",
        "F1_debt_at_2026_01_31_usd": debt, "F1_quote": NO_DEBT,
        "F2_shares_m": shares, "F2_antidilutive_at_2026_01_31_m": round(anti, 3),
        "F2_antidilutive_excl_performance_rsus_m": round(anti - anti_perf, 3),
        "F2_need_scale_low": round((shares + anti - anti_perf) / shares, 4), "F2_need_scale_high": round((shares + anti) / shares, 4),
        "F2_need_year10_low_usd_m": round(ill["owner_cash_needed_year10_usd_m"] * (shares + anti - anti_perf) / shares, 1),
        "F2_need_year10_high_usd_m": round(ill["owner_cash_needed_year10_usd_m"] * (shares + anti) / shares, 1),
        "F3_capitalised_software_ttm_usd_m": round(sw, 1),
        "F3_owner_cash_with_software_usd_m": round(sq["owner_cash_usd_m"]["strict"] - sw, 1),
        "F3_cash_before_stock_pay_with_software": round((sq["ttm_usd_m"]["OCF"] - sq["ttm_usd_m"]["CAPEX"] - sw) / rev, 4),
        "F4_revenue_growth_fy": {fy[i]: round(hist[fy[i]]["revenue_usd_m"] / hist[fy[i - 1]]["revenue_usd_m"] - 1, 4) for i in range(1, len(fy))},
        "F4_revenue_growth_h1_to_2026_07_31": round(h1, 4),
    }
    (HERE / "ttan_review2_facts.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
