"""AMRC manual computation (AMRC_PLAN.md guards G1-G6; amendments AMRC-AM-1/2). Writes amrc_manual.json.

Every value is a us-gaap fact from SEC companyfacts, with its concept and accession, or a quoted
company figure from the Q3 2026 release (labelled SOURCE (company, non-GAAP)). Deterministic.
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / "net_pilot"))
import sixq as s1  # noqa: E402
import textify  # noqa: E402

CF = json.loads(s1.load_verified("data/six_q/raw/sec/companyfacts/CIK0001488139.json"))
Q3 = "0001628280-26-072337"
YTD = (260, 280)


def ytd(concept, end):
    for f in CF["facts"]["us-gaap"].get(concept, {}).get("units", {}).get("USD", []):
        if f["accn"] == Q3 and f["end"] == end and "start" in f and YTD[0] <= s1.days(f) <= YTD[1]:
            return f["val"]
    return None


def inst(concept, end="2026-09-30", unit="USD"):
    for f in CF["facts"]["us-gaap"].get(concept, {}).get("units", {}).get(unit, []):
        if f["accn"] == Q3 and f["end"] == end and "start" not in f:
            return f["val"]
    return None


def annual(concept, unit="USD"):
    return {e: v["val"] for e, v in s1.annual_series(CF, [concept], unit).items()}


def main() -> None:
    out = {"status": "SHADOW_ONLY; manual computation under AMRC_PLAN.md guards", "sources": {"companyfacts_q3_10q": Q3}}
    # Nine months to 2026-09-30 and 2025-09-30, same 10-Q (same accounting basis, after the 2026 recasts)
    nine = {}
    for end in ("2026-09-30", "2025-09-30"):
        r = {k: ytd(c, end) for k, c in {
            "revenue": "RevenueFromContractWithCustomerExcludingAssessedTax", "gross_profit": "GrossProfit",
            "operating_income": "OperatingIncomeLoss", "net_income": "NetIncomeLoss", "ocf": "NetCashProvidedByUsedInOperatingActivities",
            "capex_energy_assets": "PaymentsToAcquireOtherProductiveAssets", "capex_ppe": "PaymentsToAcquirePropertyPlantAndEquipment",
            "sbc": "ShareBasedCompensation", "dda": "DepreciationDepletionAndAmortization", "interest_paid": "InterestPaidNet",
            "interest_expense_net": "InterestIncomeExpenseNonoperatingNet"}.items()}
        capex = r["capex_energy_assets"] + r["capex_ppe"]
        r["capex_total"] = capex
        r["owner_cash_strict"] = r["ocf"] - capex - r["sbc"]
        r["owner_cash_upkeep"] = r["ocf"] - min(capex, r["dda"]) - r["sbc"]
        r["gross_margin"] = r["gross_profit"] / r["revenue"]
        nine[end] = {k: (round(v / 1e6, 1) if isinstance(v, (int, float)) and abs(v) > 10 else round(v, 4)) for k, v in r.items()}
    out["nine_months"] = nine
    # Annual history (10-Ks with XBRL: FY2020-FY2024; FY2025 10-K has no XBRL, AMRC-AM-1)
    a = {k: annual(c) for k, c in {"revenue": "RevenueFromContractWithCustomerExcludingAssessedTax", "gross_profit": "GrossProfit",
                                   "ocf": "NetCashProvidedByUsedInOperatingActivities", "cap_e": "PaymentsToAcquireOtherProductiveAssets",
                                   "cap_p": "PaymentsToAcquirePropertyPlantAndEquipment", "sbc": "ShareBasedCompensation",
                                   "dda": "DepreciationDepletionAndAmortization"}.items()}
    dil = annual("WeightedAverageNumberOfDilutedSharesOutstanding", "shares")
    hist = {}
    for e in sorted(a["revenue"]):
        if e < "2020-01-01" or any(e not in a[k] for k in ("ocf", "cap_e", "sbc", "dda")):
            continue
        cap = a["cap_e"][e] + a["cap_p"].get(e, 0)
        hist[e[:4]] = {"revenue": round(a["revenue"][e] / 1e6, 1), "gross_margin": round(a["gross_profit"][e] / a["revenue"][e], 4) if e in a["gross_profit"] else None,
                       "ocf": round(a["ocf"][e] / 1e6, 1), "capex_total": round(cap / 1e6, 1), "dda": round(a["dda"][e] / 1e6, 1),
                       "owner_cash_strict": round((a["ocf"][e] - cap - a["sbc"][e]) / 1e6, 1),
                       "owner_cash_upkeep": round((a["ocf"][e] - min(cap, a["dda"][e]) - a["sbc"][e]) / 1e6, 1),
                       "diluted_shares_m": round(dil[e] / 1e6, 2) if e in dil else None}
    out["annual_history"] = hist
    # G1 splits: year-on-year diluted share change
    ds = [(y, h["diluted_shares_m"]) for y, h in sorted(hist.items()) if h["diluted_shares_m"]]
    out["G1_share_changes"] = [f"{ds[i][0]}: {100 * (ds[i][1] / ds[i - 1][1] - 1):+.1f}%" for i in range(1, len(ds))]
    # Price, shares, market value
    pf = "data/six_q/raw/prices/AMRC.json"
    price = s1.last_close(json.loads(s1.load_verified(pf)), s1.fetched_at(pf))
    q_dil = s1.quarter_value(CF, ["WeightedAverageNumberOfDilutedSharesOutstanding"], Q3, "2026-09-30", "shares")
    out["price"] = {"session": price[0], "close": round(price[1], 2), "note": "close before the Q3 results (released after that session)"}
    out["diluted_shares_q3_m"] = round(q_dil["val"] / 1e6, 2)
    mv = price[1] * q_dil["val"]
    out["market_value_usd_m"] = round(mv / 1e6, 1)
    # G3: every debt-like balance at 2026-09-30
    debt_like = {}
    for c, v in CF["facts"]["us-gaap"].items():
        if re.search(r"(?i)(debt|notes ?payable|borrowing|loan|financing|leaseliabilit|lineofcredit)", c) and not re.search(r"(?i)(cost|fee|interest|proceeds|repayment|payments|fairvalue|instrument(face|interestrate)|maturit|covenant|percentage|rate)", c):
            x = inst(c)
            if x:
                debt_like[c] = round(x / 1e6, 1)
    out["G3_debt_like_balances_2026_09_30"] = dict(sorted(debt_like.items()))
    cash = inst("CashAndCashEquivalentsAtCarryingValue")
    out["cash_2026_09_30"] = round(cash / 1e6, 1) if cash else None
    # G6: company's own figures from the Q3 release (SOURCE, company, non-GAAP)
    t = re.sub(r"\s+", " ", textify.render(s1.load_verified("data/six_q/raw/sec/filings/amrc_q3_2026_ex99.htm")))
    quotes = {}
    for k, pat in {"corporate_debt": r"Total Corporate Debt \(1\) \| \$[\d,.]+", "corporate_leverage": r"Corporate Debt Leverage Ratio \(2\) \| [\d.]+X",
                   "energy_asset_debt": r"Total Energy Asset Debt \(3\) \| \$[\d,.]+", "energy_asset_book_value": r"Energy Asset Book Value \(4\) \| \$[\d,.]+",
                   "adj_cfo_8q_avg": r"8-quarter rolling average Non-GAAP Adjusted Cash from Operations \| \$[\d,.]+",
                   "cfo_8q_avg": r"8-quarter rolling average Cash Flows from Operating Activities \(6\) \| \$[\d,.()]+",
                   "guidance_2026": r"reflects the inclusion of 100% of the operating results of our consolidated joint ventures[^.]+\.",
                   "total_backlog": r"Total Project Backlog \| \| \$[\d,]+"}.items():
        m = re.search(pat, t)
        quotes[k] = m.group(0) if m else None
    out["G6_company_figures_SOURCE_non_GAAP"] = quotes
    (HERE / "amrc_manual.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
