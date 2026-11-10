"""NET pilot: derived values for dossier v003 §14 (evidence by P1 dimension; growth split).

Written on 2026-11-09, after every V1 result was seen. It changes no frozen file
and no V1 result. Every input is a verified quotation (`quotes.json`), a text
metric or an XBRL fact (`extract_output.json`), or a frozen V1 output
(`valuation_v1_output.json`). Arithmetic is exact (Fraction) until display.

Growth split (identity D-SPLIT, under the company's own definitions, Q55–Q57):
    Annualized Revenue (AR) of a quarter = that quarter's customer revenue x 4.
    DBNR = AR now of the customers paying four quarters ago / their AR then.
    So  revenue_t / revenue_{t-4} - 1  =  (DBNR - 1)  +  new_t,
    where new_t is the AR of customers who were not paying four quarters ago
    (free customers who upgraded included, Q56), over all AR four quarters ago.
It is approximate: DBNR excludes professional services (Q56) and is disclosed
rounded to a whole percent, so new_t carries about +/-0.5 points of rounding.

    python3 -I diagnostics/net_pilot/drivers_v003.py
"""

from __future__ import annotations

import json
import re
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract import _r4  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "drivers_v003_output.json"

# (quarter, quotation id of the release's revenue line, DBNR period in the filing text)
QUARTERS = [
    ("Q4 2023", "Q62", "December 31, 2023"),
    ("Q1 2024", "Q63", "March 31, 2024"),
    ("Q2 2024", "Q64", "June 30, 2024"),
    ("Q3 2024", "Q65", "September 30, 2024"),
    ("Q4 2024", "Q66", "December 31, 2024"),
    ("Q1 2025", "Q67", "March 31, 2025"),
    ("Q2 2025", "Q68", "June 30, 2025"),
    ("Q3 2025", "Q69", "September 30, 2025"),
    ("Q4 2025", "Q70", "December 31, 2025"),
    ("Q1 2026", "Q71", "March 31, 2026"),
    ("Q2 2026", "Q72", "June 30, 2026"),
    ("Q3 2026", "Q40", "September 30, 2026"),
]


def revenue_pair(quote: str) -> tuple[int, int]:
    """The release's first two revenue columns: this quarter and the same quarter a year earlier."""
    nums = re.findall(r"\d[\d,]*", quote.split("$", 1)[1])
    return int(nums[0].replace(",", "")), int(nums[1].replace(",", ""))


def split(cur: int, prior: int, dbnr_pct: int) -> dict[str, Fraction]:
    growth = Fraction(cur, prior) - 1
    existing = Fraction(dbnr_pct, 100) - 1
    return {"growth": growth, "existing": existing, "new": growth - existing}


def main() -> None:
    quotes = {q["id"]: q for q in json.loads((HERE / "quotes.json").read_text())}
    ex = json.loads((HERE / "extract_output.json").read_text())
    v1 = json.loads((HERE / "valuation_v1_output.json").read_text())
    dbnr = {t["groups"][1]: int(t["groups"][0]) for t in ex["text_metrics"] if t["metric"] == "DBNR_QUARTER"}
    checks: list[str] = []

    rows = []
    for label, qid, period in QUARTERS:
        cur, prior = revenue_pair(quotes[qid]["quote"])
        s = split(cur, prior, dbnr[period])
        rows.append({"quarter": label, "revenue_usd_k": cur, "revenue_prior_year_usd_k": prior, "source": qid,
                     "dbnr_pct": dbnr[period], "growth": _r4(s["growth"]),
                     "existing_customers_points": _r4(s["existing"]), "new_customers_points": _r4(s["new"]), "_f": s})
    # Reconciliation R-1: each release's prior-year column equals the release a year earlier.
    for i in range(4, len(rows)):
        if rows[i]["revenue_prior_year_usd_k"] != rows[i - 4]["revenue_usd_k"]:
            raise SystemExit(f"R-1 failed: {rows[i]['quarter']}")
        checks.append(f"R-1 {rows[i]['quarter']} prior-year column = {rows[i - 4]['quarter']} release")
    # Reconciliation R-2: Q4 2025 revenue = FY2025 (10-K XBRL) - 9M2025 (10-Q XBRL), in USD thousands.
    fy25 = ex["annual_as_first_reported"]["RevenueFromContractWithCustomerExcludingAssessedTax"]["2025"]["val"]
    m925 = ex["nine_months_latest_10q"]["RevenueFromContractWithCustomerExcludingAssessedTax"]["2025"]["val"]
    if (fy25 - m925) // 1000 != rows[8]["revenue_usd_k"]:
        raise SystemExit("R-2 failed")
    checks.append("R-2 Q4 2025 release revenue = FY2025 XBRL - 9M2025 XBRL")

    new = [r["_f"]["new"] for r in rows]
    ext = [r["_f"]["existing"] for r in rows]
    gro = [r["_f"]["growth"] for r in rows]

    # Cost lines as a share of revenue (GAAP, each includes its own SBC).
    ann = ex["annual_as_first_reported"]
    nine = ex["nine_months_latest_10q"]
    rev_c = "RevenueFromContractWithCustomerExcludingAssessedTax"
    lines = {"S&M": "SellingAndMarketingExpense", "R&D": "ResearchAndDevelopmentExpense",
             "G&A": "GeneralAndAdministrativeExpense", "Cost of revenue": "CostOfRevenue"}
    cost = {}
    for name, c in lines.items():
        cost[name] = {y: _r4(Fraction(ann[c][y]["val"], ann[rev_c][y]["val"])) for y in sorted(ann[rev_c])}
        for y in ("2025", "2026"):
            cost[name][f"9M{y}"] = _r4(Fraction(nine[c][y]["val"], nine[rev_c][y]["val"]))

    # Large customers (10-K year-end statements and 10-Q quarter-end statements).
    large_k = {}
    for t in ex["text_metrics"]:
        if t["metric"] == "LARGE_CUSTOMERS_10K" and t["accn"] == "0001477333-26-000016":
            g = t["groups"]
            large_k = {g[1]: int(g[0].replace(",", "")), g[3]: int(g[2].replace(",", "")), g[5]: int(g[4].replace(",", ""))}
    large_yoy = {"2024": _r4(Fraction(large_k["2024"], large_k["2023"]) - 1),
                 "2025": _r4(Fraction(large_k["2025"], large_k["2024"]) - 1)}

    # POST HOC illustration: V1's frozen 0%-return growth solve read in D-SPLIT terms.
    g0 = Fraction(str(v1["what_must_be_true"]["irr_5y=0.00"]["constant_growth_at_base_margins_and_yield"]))
    illus = {
        "status": "POST_HOC_ILLUSTRATION: not a forecast, not a method; mixes annual V1 growth with a quarterly identity",
        "v1_constant_growth_for_0pct_5y_irr": _r4(g0),
        "new_points_needed_if_existing_at_12q_max": _r4(g0 - max(ext)),
        "dbnr_needed_if_new_at_12q_max": _r4(1 + g0 - max(new)),
    }

    out = {
        "status": "SHADOW_ONLY; DERIVED from verified sources; written after V1 results were seen",
        "identity": "D-SPLIT: revenue_t/revenue_{t-4} - 1 = (DBNR - 1) + new_t (approximate; see module docstring)",
        "growth_split": [{k: v for k, v in r.items() if k != "_f"} for r in rows],
        "growth_split_range_12q": {"growth": [_r4(min(gro)), _r4(max(gro))],
                                   "existing_customers_points": [_r4(min(ext)), _r4(max(ext))],
                                   "new_customers_points": [_r4(min(new)), _r4(max(new))]},
        "cost_share_of_revenue_gaap": cost,
        "large_customers_10k_fy2025": large_k,
        "large_customers_yoy": large_yoy,
        "v1_growth_solve_in_split_terms": illus,
        "reconciliations": checks,
    }
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
