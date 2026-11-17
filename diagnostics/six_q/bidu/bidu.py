"""BIDU-1 computation (BIDU_PLAN.md + BIDU-AM-1). Reads only files listed in bidu_files.json; no requests. Writes bidu_output.json.

    python3 -I -B diagnostics/six_q/bidu/bidu.py [--run-date YYYY-MM-DD]

Manual computation with the framework's own functions and constants (sixq solve_r / solve_g / pv / base rates, UW-1 SCEN,
UW-2 S1 and S2, FX-2 D6, UW-B price_requires arithmetic and verdict wording). SHADOW_ONLY: not a buy or sell call.
"""

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ / "uwb"), str(SQ / "uw1"), str(SQ / "wl1"), str(SQ), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402
import sixq3 as s3  # noqa: E402
import sixq4 as s4  # noqa: E402
import textify  # noqa: E402
from uw1 import SCEN  # noqa: E402
from wl1 import BEAR_G, BEAR_Y, BULL_HURDLE, BULL_Y  # noqa: E402

ANNUAL_ACC = "0001193125-26-109289"
FY0 = "2025-12-31"
ADS_RATIO = 8  # D-D: quoted from the 20-F (QUOTES["ads_ratio"])
QUOTES = {  # every one is checked verbatim against its source file
    "ads_ratio": ("20f", "each ADS representing 8 Class A ordinary shares"),
    "us_gaap": ("20f", "Our audited consolidated financial statements are prepared and presented in accordance with U.S. GAAP."),
    "rate": ("20f", "dollars (US$) for the convenience of the reader have been calculated at the exchange rate of RMB6.9931 per US$1."),
    "cover_shares": ("20f", "2,197,993,760 Class A ordinary shares and 524,020,320 Class B ordinary shares, par value US$0.000000625 per share, as of December 31, 2025."),
    "release_diluted": ("release", "-Diluted | 2,730 | 2,764 | 2,755 | 2,755 | 2,746 | 2,760 | 2,760"),
    "release_columns": ("release", "| 2025 | 2026 | 2026 | 2026 | 2025 | 2026 | 2026 | RMB | RMB | RMB | US$(2) | RMB | RMB | US$(2) Revenue | 32,713 | 32,075 | 31,325 | 4,617"),
    "release_fcf": ("release", "Free cash flow | (4,643 | ) | (34 | ) | (4,677 | ) | (3,355 | ) | 109 | (3,246 | ) | (8,274 | ) | 320 | (7,954 | ) | (1,220 | ) | 47 | (1,173 | )"),
    "release_ocf_capex": ("release", "Less: Capital expenditures | (3,779 | ) | (21 | ) | (3,800 | ) | (5,839 | ) | (77 | ) | (5,916 | ) | (11,370 | ) | (20 | ) | (11,390 | )"),
    "release_cash": ("release", "As of June 30, 2026, total cash and investments were RMB283.1 billion ($41.72 billion)."),
    "date_notice": ("date_notice", "Announcement – Date of Board Meeting"),
    "release_ocf": ("release", "Net cash provided by (used in) operating activities | (864 | ) | (13 | ) | (877 | ) | 2,484 | 186 | 2,670 | 3,096 | 340 | 3,436 | 456 | 50 | 506"),
    "release_redeemable_nci": ("release", "Redeemable noncontrolling interests | 13,166 | 13,685 | 2,017"),
    "release_bs_columns": ("release", "Condensed Consolidated Balance Sheets (In millions, unaudited) | December 31, | June 30, | June 30, | 2025 | 2026 | 2026 | RMB | RMB | US$"),
}
# BIDU-AM-2 (post hoc): balance-sheet lines from the release, (2025-12-31 RMB, 2026-06-30 RMB); each "label | a | b |" checked verbatim
BS = {"cash": ["Cash and cash equivalents", "Restricted cash", "Short-term investments, net"],
      "debt": ["Short-term loans", "Long-term loans, current portion", "Convertible senior notes, current portion", "Notes payable, current portion",
               "Long-term loans", "Notes payable", "Convertible senior notes"],
      "context": ["Long-term time deposits and held-to-maturity investments", "Long-term investments, net"]}


def bs_lines(tx):
    """Each label's first two numbers after ' <label> | ' (labels matched whole, so 'Notes payable' skips 'Notes payable, current portion')."""
    i0 = tx.index("Condensed Consolidated Balance Sheets")
    seg = tx[i0:tx.index("Total liabilities, redeemable", i0)]
    out = {}
    for grp, labs in BS.items():
        for lab in labs:
            m = re.search(r"(?:\d |\| |: |— )" + re.escape(lab) + r" \| ([\d,]+) \| ([\d,]+) \|", seg)
            if not m:
                raise SystemExit(f"Stop (BIDU-AM-2): balance-sheet line not found: {lab}")
            out[lab] = (grp, float(m.group(1).replace(",", "")) * 1e6, float(m.group(2).replace(",", "")) * 1e6)
    return out
COVER_SHARES = 2_197_993_760 + 524_020_320
RELEASE_DILUTED_Q2_2026 = 2_755e6  # third column = three months ended June 30, 2026 (RMB columns order checked in QUOTES["release_columns"])
DDA = ["DepreciationDepletionAndAmortization", "DepreciationAndAmortization", "DepreciationAmortizationAndAccretionNet"]


def text(lf):
    return re.sub(r"\s+", " ", textify.render(s1.load_verified(lf)))


def annual20f(cf, concepts, unit="CNY"):
    """As sixq.annual_series, for 20-F filers: per fiscal-year end, the value as first reported in a 20-F; first concept with a value."""
    res = {}
    for c in concepts:
        best = {}
        for f in s1.unit_facts(cf, c, unit):
            d = s1.days(f)
            if not str(f.get("form", "")).startswith("20-F") or d is None or not 350 <= d <= 380:
                continue
            key = (f["filed"], f["accn"])
            if f["end"] not in best or key < (best[f["end"]]["filed"], best[f["end"]]["accn"]):
                best[f["end"]] = {"val": f["val"], "concept": c, "accn": f["accn"], "filed": f["filed"]}
        for e, v in best.items():
            res.setdefault(e, v)
    return res


def capex(cf):
    """sixq3.capex_pick order (total, else parts), plus capitalised software where tagged (FX-2 D5), in CNY."""
    tot = annual20f(cf, [s3.CAPEX_TOTAL])
    if FY0 in tot:
        a, parts = tot, [s3.CAPEX_TOTAL]
    else:
        parts = [c for c in s3.CAPEX_PARTS if FY0 in annual20f(cf, [c])]
        ser = [annual20f(cf, [c]) for c in parts]
        ends = set.intersection(*[set(x) for x in ser]) if ser else set()
        a = {e: {"val": sum(x[e]["val"] for x in ser), "concept": "+".join(parts), "accn": ser[0][e]["accn"]} for e in ends}
    for c in s4.SOFTWARE:
        sw = annual20f(cf, [c])
        if FY0 in sw:
            a = {e: {**v, "val": v["val"] + sw[e]["val"], "concept": v["concept"] + "+" + c} for e, v in a.items() if e in sw}
            parts.append(c)
            break
    return parts, a


def instants(cf, accn, end):
    out = {}
    for c, v in cf["facts"]["us-gaap"].items():
        for f in v["units"].get("CNY", []):
            if f["accn"] == accn and f["end"] == end and "start" not in f:
                out[c] = f["val"]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-date", default=None)
    a = ap.parse_args()
    files = json.loads((HERE / "bidu_files.json").read_text())
    run_date = dt.date.fromisoformat(a.run_date) if a.run_date else dt.datetime.now(s1.NY).date()
    src = {"20f": text(files["20f"]), "release": text(files["release"]["file"]), "date_notice": text(files["date_notice"])}
    checked = {k: (q in src[s].replace("¦", "|")) for k, (s, q) in QUOTES.items()}
    if not all(checked.values()):
        raise SystemExit(f"Stop (plan): a quote is not verbatim in its source: {[k for k, v in checked.items() if not v]}")
    cf = json.loads(s1.load_verified(files["companyfacts"]))
    g = cf["facts"]["us-gaap"]
    # D-B: one rate, tagged in the FY2025 20-F, cross-checked against that 20-F's CNY / USD revenue pair
    rate_f = [f for u in g.get("ForeignCurrencyExchangeRateTranslation1", {}).get("units", {}).values() for f in u if f["accn"] == ANNUAL_ACC]
    if not rate_f:
        raise SystemExit("Stop (plan D-B): no tagged convenience rate in the FY2025 20-F")
    rate = rate_f[0]["val"]
    rev_c = [f for c in s3.REV for f in s1.unit_facts(cf, c, "CNY") if f["accn"] == ANNUAL_ACC and f["end"] == FY0 and s1.days(f) and s1.days(f) > 350]
    rev_u = [f for c in s3.REV for f in s1.unit_facts(cf, c, "USD") if f["accn"] == ANNUAL_ACC and f["end"] == FY0 and s1.days(f) and s1.days(f) > 350]
    cross = rev_c[0]["val"] / rev_u[0]["val"]
    if abs(cross / rate - 1) > 0.001:
        raise SystemExit(f"Stop (plan D-B): rate {rate} vs revenue pair {cross:.4f}")
    usd = lambda x: x / rate  # noqa: E731
    # Step 1-2: annual items (CNY, first reported in a 20-F), FY2021-FY2025
    items = {"REV": annual20f(cf, s3.REV), "OCF": annual20f(cf, s3.OCF), "SBC": annual20f(cf, s3.SBC), "DDA": annual20f(cf, DDA),
             "GP": annual20f(cf, ["GrossProfit"]), "COGS": annual20f(cf, ["CostOfRevenue", "CostOfGoodsAndServicesSold"]),
             "OPINC": annual20f(cf, ["OperatingIncomeLoss"])}
    cx_parts, items["CAPEX"] = capex(cf)
    for k in ("REV", "OCF", "CAPEX", "SBC"):
        if FY0 not in items[k] or items[k][FY0]["accn"] != ANNUAL_ACC:
            raise SystemExit(f"Stop (plan): FY2025 {k} missing from the FY2025 20-F")
    hist = {}
    for e in sorted(items["REV"]):
        if not "2021-01-01" <= e <= FY0 or any(e not in items[k] for k in ("OCF", "CAPEX", "SBC")):
            continue
        rv = items["REV"][e]["val"]
        oc = items["OCF"][e]["val"] - items["CAPEX"][e]["val"] - items["SBC"][e]["val"]
        gp = items["GP"][e]["val"] if e in items["GP"] else (rv - items["COGS"][e]["val"] if e in items["COGS"] else None)
        hist[e] = {"revenue_usd_m": round(usd(rv) / 1e6, 1), "ocf_usd_m": round(usd(items["OCF"][e]["val"]) / 1e6, 1),
                   "capex_usd_m": round(usd(items["CAPEX"][e]["val"]) / 1e6, 1), "sbc_usd_m": round(usd(items["SBC"][e]["val"]) / 1e6, 1),
                   "owner_cash_usd_m": round(usd(oc) / 1e6, 1), "owner_cash_margin": round(oc / rv, 4),
                   "gross_margin": round(gp / rv, 4) if gp is not None else None,
                   "operating_margin": round(items["OPINC"][e]["val"] / rv, 4) if e in items["OPINC"] else None,
                   "revenue_concept": items["REV"][e]["concept"], "first_reported_in": items["REV"][e]["accn"]}
    f0 = {k: usd(items[k][FY0]["val"]) for k in ("REV", "OCF", "CAPEX", "SBC")}
    dda0 = usd(items["DDA"][FY0]["val"]) if FY0 in items["DDA"] else None
    oc = f0["OCF"] - f0["CAPEX"] - f0["SBC"]
    oc_up = f0["OCF"] - min(f0["CAPEX"], dda0) - f0["SBC"] if dda0 is not None else None
    # D-D: market value
    chart = json.loads(s1.load_verified(files["price"]))
    price = s4.price_for_run(chart, s1.fetched_at(files["price"]), run_date)
    px = price[1]
    shares = {"release_diluted_q2_2026": RELEASE_DILUTED_Q2_2026, "cover_2025_12_31": COVER_SHARES}
    diff = shares["release_diluted_q2_2026"] / shares["cover_2025_12_31"] - 1
    mvs = {k: px * v / ADS_RATIO for k, v in shares.items()}
    mv = mvs["release_diluted_q2_2026"]
    # Steps 3-5
    br = s1.base_rates()
    cpi = s1.bls_deflator(s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_2015.json"), s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_latest.json"))
    rng = s1.size_class(f0["REV"] / 1e6 * cpi["deflator_to_2015"], br)
    dist = s1.distribution(rng, br)
    p50, _ = s1.percentile_growth(dist, 0.50)
    p25, _ = s1.percentile_growth(dist, 0.25)

    def scenarios(o, m):
        sc = {}
        for name, (kind, gg, y) in SCEN.items():
            if kind == "median":
                gg = (1 + p50 / 100) * 1.025 - 1
            elif kind == "upper_quartile":
                gg = (1 + p25 / 100) * 1.025 - 1
            r, st = s1.solve_r(o, m, gg, y) if o > 0 else (None, "no owner cash")
            sc[name] = {"growth": round(gg, 4), "exit_yield": y, "return_10y": round(r, 4) if r is not None else None, "status": st}
        return sc

    sc = scenarios(oc, mv)
    lop = (sc["bear"]["return_10y"] or -1) > 0 and (sc["bull"]["return_10y"] or 0) >= 0.15
    s1x, s1st = s1.solve_g(oc, mv, 0.0, BEAR_Y) if oc > 0 else (None, "no owner cash")
    fy3 = sorted(hist)[-3:]
    mean3 = sum(usd(items["OCF"][e]["val"] - items["CAPEX"][e]["val"] - items["SBC"][e]["val"]) for e in fy3) / 3 if len(fy3) == 3 else None
    s2r, s2st = s1.solve_r(mean3, mv, BEAR_G, BEAR_Y) if mean3 and mean3 > 0 else (None, "three-year mean not positive or not available")
    bal = instants(cf, ANNUAL_ACC, FY0)
    d6 = None
    for c in ("ContractWithCustomerLiabilityCurrent", "ContractWithCustomerLiability"):
        now = bal.get(c)
        ago = instants(cf, ANNUAL_ACC, "2024-12-31").get(c)
        if now is not None and ago is not None:
            ch = usd(now - ago)
            oc_ex = oc - ch
            d6 = {"concept": c, "change_usd_m": round(ch / 1e6, 1), "owner_cash_ex_prepayments_usd_m": round(oc_ex / 1e6, 1),
                  "bear_return_10y_ex_prepayments": round(s1.solve_r(oc_ex, mv, BEAR_G, BEAR_Y)[0], 4) if oc_ex > 0 else None}
            break
    survives = (sc["bear"]["return_10y"] or -1) > 0 and (s2r if s2r is not None else -1) > 0 and (d6 is None or (d6["bear_return_10y_ex_prepayments"] or -1) > 0)
    asym = {"lopsided_on_price": lop, "survives_stress": survives, "answer": lop and survives}
    k_bear = s1.pv(1.0, BEAR_G, 0.0, BEAR_Y)
    k_bull = s1.pv(1.0, sc["bull"]["growth"], BULL_HURDLE, BULL_Y)
    levels = {}
    for lab, fx in (("at_D-B_rate", 1.0), ("yuan_10pct_weaker", 0.9), ("yuan_10pct_stronger", 1 / 0.9)):
        o2, m2 = oc * fx, (mean3 or 0) * fx
        gates = [k_bear * o2, k_bull * o2, k_bear * m2] + ([k_bear * (d6["owner_cash_ex_prepayments_usd_m"] * 1e6) * fx] if d6 else [])
        levels[lab] = {"lopsided_at_or_below": round(px * min(k_bear, k_bull) * o2 / mv, 2) if o2 > 0 else None,
                       "all_gates_at_or_below": round(px * min(gates) / mv, 2) if o2 > 0 and min(gates) > 0 else None}
    # Step 6: net cash
    pick = lambda pat: {c: v for c, v in bal.items() if re.search(pat, c)}  # noqa: E731
    cash_part = pick(r"^(CashAndCashEquivalentsAtCarryingValue|RestrictedCashCurrent|RestrictedCashAndCashEquivalentsAtCarryingValue|ShortTermInvestments)$")
    debt_part = pick(r"^(ShortTermBorrowings|LongTermDebtCurrent|LongTermDebtNoncurrent|LongTermLoansPayable|LongTermBankLoansNoncurrent|"
                     r"ConvertibleNotesPayable|ConvertibleNotesPayableCurrent|ConvertibleDebtNoncurrent|ConvertibleDebtCurrent|NotesPayableCurrent|"
                     r"NotesPayableNoncurrent|SeniorNotesNoncurrent|SeniorNotesCurrent|LongTermNotesPayable|UnsecuredLongTermDebt|LongTermDebt)$")
    ctx_part = pick(r"^(LongTermInvestments|HeldToMaturitySecuritiesNoncurrent|LongTermTimeDeposits|TimeDepositsNoncurrent|EquityMethodInvestments)$")
    if "LongTermDebt" in debt_part and ("LongTermDebtCurrent" in debt_part or "LongTermDebtNoncurrent" in debt_part):
        debt_part.pop("LongTermDebt")  # a total and its parts: keep the parts
    net = sum(cash_part.values()) - sum(debt_part.values())
    bsl = bs_lines(src["release"])
    bs = {}
    for col, j in (("2025-12-31", 1), ("2026-06-30", 2)):
        cash_c = sum(v[j] for v in bsl.values() if v[0] == "cash")
        debt_c = sum(v[j] for v in bsl.values() if v[0] == "debt")
        ctx_c = sum(v[j] for v in bsl.values() if v[0] == "context")
        bs[col] = {"cash_and_short_term_investments_usd_m": round(usd(cash_c) / 1e6, 1), "loans_notes_convertibles_usd_m": round(usd(debt_c) / 1e6, 1),
                   "net_cash_usd_m": round(usd(cash_c - debt_c) / 1e6, 1), "long_term_deposits_htm_and_investments_usd_m": round(usd(ctx_c) / 1e6, 1),
                   "net_cash_plus_long_term_usd_m": round(usd(cash_c - debt_c + ctx_c) / 1e6, 1)}
    bs["lines_rmb_m"] = {lab: {"group": v[0], "2025-12-31": v[1] / 1e6, "2026-06-30": v[2] / 1e6} for lab, v in bsl.items()}
    need = mv * 1.10 ** 10 / 20
    rq = []
    for case, gg in (("Typical growth for its size (UW-1 base)", sc["base"]["growth"]), ("Top-quarter growth for its size (UW-1 bull)", sc["bull"]["growth"])):
        r10 = f0["REV"] * (1 + gg) ** 10
        rq.append({"case": case, "growth": gg, "revenue_y10_usd_m": round(r10 / 1e6, 1), "owner_cash_margin_needed": round(need / r10, 4)})
    res = chart["chart"]["result"][0]
    closes = [(dt.datetime.fromtimestamp(t, s1.NY).date().isoformat(), c) for t, c in zip(res["timestamp"], res["indicators"]["quote"][0]["close"]) if c is not None]
    import uwb
    rel_sents = uwb.release_sentences(src["release"])
    assert all(x in src["release"] for x in rel_sents)
    out = {"plan": "BIDU_PLAN.md (+ BIDU-AM-1)", "influence": "SHADOW_ONLY", "ticker": "BIDU", "cik": 1329099, "name": "Baidu, Inc.",
           "run_date": run_date.isoformat(), "files": files, "quotes_checked": checked,
           "rate_cny_per_usd": rate, "rate_cross_check_revenue_pair": round(cross, 6), "basis": f"FY2025 (year to {FY0}), 20-F {ANNUAL_ACC}",
           "capex_concepts": cx_parts, "fy2025_usd_m": {k: round(v / 1e6, 1) for k, v in f0.items()} | {"DDA": round(dda0 / 1e6, 1) if dda0 else None},
           "owner_cash_usd_m": {"strict": round(oc / 1e6, 1), "upkeep": round(oc_up / 1e6, 1) if oc_up is not None else None},
           "history": hist, "price": {"date": price[0], "close": px}, "ads_ratio": ADS_RATIO,
           "shares": {k: v for k, v in shares.items()}, "share_count_difference": round(diff, 4),
           "market_value_usd_b": {k: round(v / 1e9, 2) for k, v in mvs.items()},
           "size_class": rng["name"], "scenarios": sc, "verdict_on_cover_count": None,
           "S1_breakeven_yearly_change": round(s1x, 4) if s1x is not None else None, "S1_status": s1st,
           "S2_fiscal_years": fy3, "S2_mean3_usd_m": round(mean3 / 1e6, 1) if mean3 is not None else None,
           "S2_bear_return_from_mean3": round(s2r, 4) if s2r is not None else None, "S2_status": s2st, "prepayments_d6": d6,
           "asymmetric": asym, "price_levels": levels,
           "balance_sheet_release_BIDU_AM_2": bs,
           "h1_2026_release_rmb_m": {"ocf": 2670 + 3436, "capex": 5916 + 11390, "free_cash_flow": -3246 - 7954, "note": "Baidu, Inc. columns, Q1 + Q2 2026; quotes release_ocf, release_ocf_capex, release_fcf"},
           "net_cash_2025_12_31_usd_m_tags_UNRELIABLE": {"cash_parts": {c: round(usd(v) / 1e6, 1) for c, v in cash_part.items()},
                                         "debt_parts": {c: round(usd(v) / 1e6, 1) for c, v in debt_part.items()},
                                         "net": round(usd(net) / 1e6, 1),
                                         "context_long_term": {c: round(usd(v) / 1e6, 1) for c, v in ctx_part.items()}},
           "price_requires": {"owner_cash_needed_year10_usd_m": round(need / 1e6, 1), "rows": rq,
                              "owner_cash_margin_fy2025": round(oc / f0["REV"], 4), "cash_before_stock_pay_margin_fy2025": round((f0["OCF"] - f0["CAPEX"]) / f0["REV"], 4),
                              "sbc_share_of_revenue_fy2025": round(f0["SBC"] / f0["REV"], 4)},
           "price_history": {"first": closes[0], "high": max(closes, key=lambda x: x[1]), "low": min(closes, key=lambda x: x[1]), "last": closes[-1]},
           "release_sentences": rel_sents}
    if abs(diff) > 0.05:  # D-D: verdict on both counts
        sc2 = scenarios(oc, mvs["cover_2025_12_31"])
        out["verdict_on_cover_count"] = {"scenarios": sc2}
    (HERE / "bidu_output.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: out[k] for k in ("rate_cny_per_usd", "fy2025_usd_m", "owner_cash_usd_m", "price", "market_value_usd_b", "share_count_difference",
                                          "size_class", "scenarios", "S1_breakeven_yearly_change", "S2_mean3_usd_m", "S2_bear_return_from_mean3",
                                          "prepayments_d6", "asymmetric", "price_levels", "balance_sheet_release_BIDU_AM_2", "capex_concepts")}, indent=1))
    for e, h in hist.items():
        print(e, h)


if __name__ == "__main__":
    main()
