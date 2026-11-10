"""NVDA manual computation (NVDA_PLAN.md guards G1-G5). Writes nvda_manual.json. Deterministic given the manifest files."""

import datetime as dt
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import sixq as s1  # noqa: E402

CIK = s1.cik_map(json.loads(s1.load_verified("data/six_q/raw/sec/company_tickers.json")))["NVDA"]
CF = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{CIK:010d}.json"))
SUB = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{CIK:010d}.json"))
K = s1.latest(s1.recent_filings(SUB), ("10-K",))
Q = s1.latest(s1.recent_filings(SUB), ("10-Q",))
ITEMS = {"revenue": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax"],
         "ocf": ["NetCashProvidedByUsedInOperatingActivities"],
         "capex": ["PaymentsToAcquireProductiveAssets", "PaymentsToAcquirePropertyPlantAndEquipment"],
         "sbc": ["ShareBasedCompensation"],
         "dda": ["DepreciationDepletionAndAmortization", "DepreciationAndAmortization"],
         "gross_profit": ["GrossProfit"], "operating_income": ["OperatingIncomeLoss"]}
# G1: split boundaries from the tagged ratios (StockholdersEquityNoteStockSplitConversionRatio1): 4 (2021-07-19), 10 (2024-05-31)
SPLITS = [("2021-07-19", 4), ("2024-05-31", 10)]


def split_factor(filed: str) -> int:
    f = 1
    for d, r in SPLITS:
        if filed < d:
            f *= r
    return f


def main() -> None:
    out = {"status": "SHADOW_ONLY; manual computation under NVDA_PLAN.md", "latest_10k": K, "latest_10q": Q}
    ratios = [(f["end"], f["val"], f["form"], f["filed"]) for f in CF["facts"]["us-gaap"]["StockholdersEquityNoteStockSplitConversionRatio1"]["units"]["pure"]]
    out["G1_tagged_split_ratios"] = sorted({(e, v) for e, v, _, _ in ratios})
    # TTM = FY0 + 6M(cur) - 6M(prior); G2: one concept per item across the three pieces
    ttm, g2 = {}, {}
    for k, cs in ITEMS.items():
        ann = s1.annual_series(CF, cs)
        fy0 = ann.get(K["reportDate"])
        pair = s1.ytd_pair(CF, cs, Q["accessionNumber"], Q["reportDate"])
        ttm[k] = fy0["val"] + pair["cur"] - pair["prior"]
        g2[k] = {"fy0": fy0["concept"], "ytd": pair["concept"], "same": fy0["concept"] == pair["concept"], "ytd_days": pair["days"]}
    out["ttm_usd_m"] = {k: round(v / 1e6, 1) for k, v in ttm.items()}
    out["G2_concepts"] = g2
    dil = s1.quarter_value(CF, ["WeightedAverageNumberOfDilutedSharesOutstanding"], Q["accessionNumber"], Q["reportDate"], "shares")["val"]
    out["diluted_shares_m"] = round(dil / 1e6, 1)
    # Prices
    pf = "data/six_q/raw/prices/NVDA_2026-11-10_intraday.json"
    chart = json.loads(s1.load_verified(pf))["chart"]["result"][0]
    meta = chart["meta"]
    t_utc = dt.datetime.fromtimestamp(meta["regularMarketTime"], dt.timezone.utc)
    nov9 = s1.last_close(json.loads(s1.load_verified(pf)), s1.fetched_at(pf))
    prices = {"today_intraday": (t_utc.isoformat(), float(meta["regularMarketPrice"])), "close_2026_11_09": nov9}
    out["prices"] = {k: {"at": v[0], "price": round(v[1], 2)} for k, v in prices.items()}
    # G3: debt-like balances and cash + securities at the latest balance sheet
    bal = {}
    for c, v in CF["facts"]["us-gaap"].items():
        if re.search(r"(?i)^(LongTermDebt|ShortTermBorrowings|CommercialPaper|DebtCurrent|ConvertibleNotes|CashAndCashEquivalentsAtCarryingValue|MarketableSecurities|ShortTermInvestments|AvailableForSaleSecuritiesDebtSecurities)", c) and "FairValue" not in c:
            for f in v["units"].get("USD", []):
                if f["accn"] == Q["accessionNumber"] and f["end"] == Q["reportDate"] and "start" not in f:
                    bal[c] = round(f["val"] / 1e6, 1)
    out["G3_balances_usd_m"] = dict(sorted(bal.items()))
    debt = bal.get("LongTermDebt", 0) + bal.get("ShortTermBorrowings", 0) + bal.get("CommercialPaper", 0)
    sec_concepts = ("MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent", "ShortTermInvestments", "AvailableForSaleSecuritiesDebtSecurities")
    sec_used = next((c for c in sec_concepts if c in bal), None)  # last: total debt securities, used only if no current-only tag
    out["G3_securities_concept_used"] = sec_used
    liquid = bal.get("CashAndCashEquivalentsAtCarryingValue", 0) + (bal[sec_used] if sec_used else 0)
    out["debt_usd_m"], out["cash_and_securities_usd_m"], out["net_cash_usd_m"] = round(debt, 1), round(liquid, 1), round(liquid - debt, 1)
    # Owner cash, both bases (G4)
    oc = {"strict": ttm["ocf"] - ttm["capex"] - ttm["sbc"], "upkeep": ttm["ocf"] - min(ttm["capex"], ttm["dda"]) - ttm["sbc"]}
    out["owner_cash_ttm_usd_m"] = {k: round(v / 1e6, 1) for k, v in oc.items()}
    # Base rates (SQ-1 C-3/C-4)
    br = s1.base_rates()
    cpi = s1.bls_deflator(s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_2015.json"), s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_latest.json"))
    rng = s1.size_class(ttm["revenue"] / 1e6 * cpi["deflator_to_2015"], br)
    dist = s1.distribution(rng, br)
    p25, _ = s1.percentile_growth(dist, 0.25)
    p50, _ = s1.percentile_growth(dist, 0.50)
    out["size_class"] = rng["name"]
    out["size_class_real_10y_growth_upper_quartile_pct"] = round(p25, 2)
    out["size_class_real_10y_growth_median_pct"] = round(p50, 2)
    g75 = (1 + p25 / 100) * 1.025 - 1
    res = {}
    for pk, (_, px) in prices.items():
        mv = px * dil
        for b, o in oc.items():
            g, gs = s1.solve_g(o, mv, 0.10, 0.05)
            g_real = (1 + g) / 1.025 - 1
            share, ub = s1.tail(dist, g_real * 100)
            r75, _ = s1.solve_r(o, mv, g75, 0.05)
            res[f"{pk}|{b}"] = {"market_value_usd_b": round(mv / 1e9, 1), "owner_cash_yield": round(o / mv, 4),
                                "g_star_nominal": round(g, 4), "g_star_status": gs,
                                "share_of_size_class_growing_that_fast": round(share, 4), "share_is_upper_bound": ub,
                                "return_if_upper_quartile_growth": round(r75, 4)}
    out["Q1_Q6"] = res
    # Annual history, split-adjusted (G1), and margins (Q3)
    ann = {k: s1.annual_series(CF, cs) for k, cs in ITEMS.items()}
    dila = s1.annual_series(CF, ["WeightedAverageNumberOfDilutedSharesOutstanding"], "shares")
    hist = {}
    for e in sorted(ann["revenue"]):
        if e < "2020-06-01" or any(e not in ann[k] for k in ("ocf", "capex", "sbc")) or e not in dila:
            continue
        sh = dila[e]["val"] * split_factor(dila[e]["filed"])
        o_s = ann["ocf"][e]["val"] - ann["capex"][e]["val"] - ann["sbc"][e]["val"]
        hist[e] = {"revenue_usd_b": round(ann["revenue"][e]["val"] / 1e9, 2),
                   "gross_margin": round(ann["gross_profit"][e]["val"] / ann["revenue"][e]["val"], 4) if e in ann["gross_profit"] else None,
                   "operating_margin": round(ann["operating_income"][e]["val"] / ann["revenue"][e]["val"], 4) if e in ann["operating_income"] else None,
                   "owner_cash_strict_usd_b": round(o_s / 1e9, 2),
                   "diluted_shares_m_split_adjusted": round(sh / 1e6, 1), "split_factor_applied": split_factor(dila[e]["filed"]),
                   "owner_cash_per_share_strict": round(o_s / sh, 3)}
    out["annual_history_split_adjusted"] = hist
    ys = sorted(hist)
    out["G1_share_change_after_adjustment"] = [f"{ys[i][:4]}: {100 * (hist[ys[i]]['diluted_shares_m_split_adjusted'] / hist[ys[i - 1]]['diluted_shares_m_split_adjusted'] - 1):+.1f}%" for i in range(1, len(ys))]
    revs = [hist[y]["revenue_usd_b"] for y in ys]
    falls = [f"{ys[i][:4]}: {100 * (revs[i] / revs[i - 1] - 1):.1f}%" for i in range(1, len(revs)) if revs[i] / revs[i - 1] - 1 <= -0.10]
    out["G5_cyclical_revenue_falls_10pct"] = falls or "none in the window"
    # Context (INFERENCE input): the three hyperscalers' TTM capex from SQ-2's committed output
    sq2 = json.loads((HERE.parent / "sixq2_output.json").read_text())["companies"]
    out["context_hyperscaler_ttm_capex_usd_b"] = {t: round(sq2[t]["capex_usd_m"]["total"] / 1000, 1) for t in ("GOOGL", "AMZN", "META")}
    (HERE / "nvda_manual.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
