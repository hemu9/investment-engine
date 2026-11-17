"""BABA-1 computation (BABA_PLAN.md + BABA-AM-1). Reads only files listed in baba_files.json; no requests. Writes baba_output.json.

    python3 -I -B diagnostics/six_q/baba/baba.py [--run-date YYYY-MM-DD]

The framework's own functions and constants, as BIDU-1. SHADOW_ONLY: not a buy or sell call.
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

ANNUAL_ACC = "0001193125-26-231755"
YEARS = ["2024-03-31", "2025-03-31", "2026-03-31"]
FY0 = YEARS[-1]
RATE = 6.8980
PLACING = 710_000_000
QUOTES = {  # every one is checked verbatim against its source (pipes and spacing as rendered)
    "rate": ("20f", "dollars into Renminbi in this annual report were made at a rate of RMB6.8980 to US$1."),
    "ads_ratio": ("20f", "with each ADS representing eight ordinary shares."),
    "us_gaap": ("20f", "we include the financial results of each of the VIEs in our consolidated financial statements in accordance with U.S. GAAP."),
    "capex_statement": ("20f", "Acquisitions of: Land use rights, property and equipment (32,087 ) (85,972 ) (126,063 ) (18,275 )"),
    "capex_fcf_reconciliation": ("20f", "Purchase of property and equipment (excluding land use rights and construction in progress relating to office campuses) (27,579 ) (84,278 ) (122,021 ) (17,689 )"),
    "fcf_company_fy": ("20f", "Free cash flow 156,210 73,870 (46,609 ) (6,757 )"),
    "intangibles": ("20f", "Intangible assets (842 ) — (874 ) (127 )"),
    "sbc_statement": ("20f", "Equity-settled share-based compensation expense 18,546 13,970 11,180 1,621"),
    "release_diluted": ("release", "Diluted | | 19,142 | | 19,324 |"),
    "release_ads": ("release", "Each ADS represents eight ordinary shares."),
    "release_ocf_fcf": ("release", "Net cash provided by operating activities was RMB22,945 million (US$3,382 million), an increase of 11% compared to RMB20,672 million in the same quarter of 2025. Free cash flow, a non-GAAP measurement of liquidity, was an outflow of RMB44,670 million (US$6,584 million), compared to an outflow of RMB18,815 million in the same quarter of 2025."),
    "release_capex": ("release", "During the quarter ended June 30, 2026, capital expenditures were RMB67,678 million (US$9,975 million), an increase of 75% compared to RMB38,676 million in the same quarter of 2025"),
    "release_liquid": ("release", "As of June 30, 2026, our cash and other liquid investments(2) were RMB474,505 million (US$69,933 million)."),
    "release_revenue": ("release", "Revenue was RMB268,953 million (US$39,639 million), an increase of 9% year-over-year."),
    "release_opinc": ("release", "Income from operations was RMB15,161 million (US$2,234 million), a decrease of 57% year"),
    "release_buyback": ("release", "repurchased a total of 13.4 million ordinary shares (equivalent to approximately 1.7 million ADSs) for a total of US$162 million."),
    "release_bs_columns": ("release", "UNAUDITED CONSOLIDATED BALANCE SHEETS | As of March 31, | As of June 30, | 2026 | 2026 | RMB | RMB | US$ | (in millions)"),
    "placing_return": ("placing_return", "Placing of 710,000,000 New Shares under the General Mandate, details of which were disclosed in the Company's announcement dated 24 August 2026. Date of changes 26 August 2026 710,000,000 3.7 % HKD 112.7"),
    "placing_use": ("placing", "Alibaba intends to use 100% of the net proceeds from the Equity Placement to invest in its full stack AI capabilities, including to expand and enhance its AI infrastructure."),
    "issued_0929": ("issued_return", "Closing balance as at (Notes 5 and 6) 29 September 2026 19,901,959,514"),
    "notice_board": ("notice_1106", "Exhibit 99.1 – Announcement with The Stock Exchange of Hong Kong Limited – Date of Board Meeting"),
    "notice_thead": ("notice_1110", "Exhibit 99.1 – Announcement with The Stock Exchange of Hong Kong Limited – Proposed Spin-off and Separate Listing of T-Head on the Main Board of the Stock Exchange of Hong Kong Limited"),
}
CAPEX_RMB_M = {"2024-03-31": 32_087, "2025-03-31": 85_972, "2026-03-31": 126_063}  # QUOTES["capex_statement"] (BABA-AM-1)
CAPEX_FCF_DEF_RMB_M = {"2024-03-31": 27_579, "2025-03-31": 84_278, "2026-03-31": 122_021}  # context
FCF_COMPANY_RMB_M = {"2024-03-31": 156_210, "2025-03-31": 73_870, "2026-03-31": -46_609}  # context
RELEASE_DILUTED = 19_324e6  # quarter ended June 30, 2026 (second column; QUOTES["release_diluted"])
# A-F: balance-sheet lines (label as printed, occurrence) -> group
BS = [("Cash and cash equivalents", 0, "cash"), ("Short-term investments", 0, "cash"), ("Restricted cash and escrow receivables", 0, "cash"),
      ("Current bank borrowings", 0, "debt"), ("Non-current bank borrowings", 0, "debt"), ("Non-current unsecured senior notes", 0, "debt"),
      ("Non-current convertible unsecured senior notes", 0, "debt"), ("Non-current exchangeable bonds", 0, "debt"),
      ("Equity securities and other investments", 1, "context"), ("Investment in equity method investees", 0, "context"),
      ("Equity securities and other investments", 0, "display_only_current")]


def text(lf):
    return re.sub(r"\s+", " ", textify.render(s1.load_verified(lf)))


def tag(cf, concepts, end, unit="CNY"):
    for c in concepts:
        for f in s1.unit_facts(cf, c, unit):
            if f["accn"] == ANNUAL_ACC and f["end"] == end and s1.days(f) and 350 <= s1.days(f) <= 380:
                return f["val"], c
    return None, None


def bs_lines(tx):
    i0 = tx.index("UNAUDITED CONSOLIDATED BALANCE SHEETS")
    seg = tx[i0:tx.index("Total liabilities", i0)]
    out = []
    for lab, occ, grp in BS:
        ms = list(re.finditer(r"\| " + re.escape(lab) + r" \| \| ([\d,]+) \| \| ([\d,]+) \|", seg))
        if len(ms) <= occ:
            raise SystemExit(f"Stop (A-F): balance-sheet line not found: {lab} #{occ}")
        m = ms[occ]
        out.append({"label": lab, "occurrence": occ, "group": grp, "2026-03-31": float(m.group(1).replace(",", "")), "2026-06-30": float(m.group(2).replace(",", ""))})
    # A-F completeness: no other liability line mentions borrowings, notes or bonds
    liab = seg[seg.index("Liabilities, Mezzanine"):]
    others = {x for x in re.findall(r"\| ([A-Z][^|]*?(?:borrowings|notes|bonds)[^|]*?) \|", liab) if "receivable" not in x} - {b["label"] for b in out}
    if others:
        raise SystemExit(f"Stop (A-F): unhandled debt-like lines {others}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-date", default=None)
    a = ap.parse_args()
    files = json.loads((HERE / "baba_files.json").read_text())
    run_date = dt.date.fromisoformat(a.run_date) if a.run_date else dt.datetime.now(s1.NY).date()
    src = {"20f": text(files["20f"]), "release": text(files["release"]["file"]),
           "placing_return": text("data/six_q/raw/sec/filings/baba/BABA_6k_2026-08-26_tm2624074d1_ex99-1.htm"),
           "placing": text("data/six_q/raw/sec/filings/baba/BABA_6k_2026-08-24_baba-ex99_1.htm"),
           "issued_return": text("data/six_q/raw/sec/filings/baba/BABA_6k_2026-09-29_tm2626567d1_ex99-1.htm"),
           "notice_1106": text(files["date_notices"]["2026-11-06"]), "notice_1110": text(files["date_notices"]["2026-11-10"])}
    checked = {k: q in src[s] for k, (s, q) in QUOTES.items()}
    if not all(checked.values()):
        raise SystemExit(f"Stop: a quote is not verbatim in its source: {[k for k, v in checked.items() if not v]}")
    cf = json.loads(s1.load_verified(files["companyfacts"]))
    # A-B: the stated rate, cross-checked against the 20-F's revenue pair
    rc, _ = tag(cf, s3.REV, FY0)
    ru, _ = tag(cf, s3.REV, FY0, "USD")
    cross = rc / ru
    if abs(cross / RATE - 1) > 0.001:
        raise SystemExit(f"Stop (A-B): rate {RATE} vs revenue pair {cross:.4f}")
    ratio = [f["val"] for f in cf["facts"]["dei"]["EntityListingDepositoryReceiptRatio"]["units"]["pure"] if f["accn"] == ANNUAL_ACC]
    if set(ratio) != {8}:
        raise SystemExit(f"Stop (A-E): ADS ratio {ratio}")
    usd = lambda x: x / RATE  # noqa: E731
    hist, concepts, ocs = {}, {}, {}
    for e in YEARS:
        v = {}
        for k, cs in (("REV", s3.REV), ("OCF", s3.OCF), ("SBC", s3.SBC), ("DDA", s3.DEP), ("COGS", s3.COGS), ("OPINC", s3.OPINC)):
            v[k], concepts[k] = tag(cf, cs, e)
        if any(v[k] is None for k in ("REV", "OCF", "SBC")):
            raise SystemExit(f"Stop: owner-cash input missing for {e}")
        v["CAPEX"] = CAPEX_RMB_M[e] * 1e6
        oc = v["OCF"] - v["CAPEX"] - v["SBC"]
        ocs[e] = usd(oc)
        hist[e] = {"revenue_usd_m": round(usd(v["REV"]) / 1e6, 1), "ocf_usd_m": round(usd(v["OCF"]) / 1e6, 1), "capex_usd_m": round(usd(v["CAPEX"]) / 1e6, 1),
                   "sbc_usd_m": round(usd(v["SBC"]) / 1e6, 1), "dda_usd_m": round(usd(v["DDA"]) / 1e6, 1) if v["DDA"] else None,
                   "owner_cash_usd_m": round(usd(oc) / 1e6, 1), "owner_cash_margin": round(oc / v["REV"], 4),
                   "gross_margin": round(1 - v["COGS"] / v["REV"], 4) if v["COGS"] else None,
                   "operating_margin": round(v["OPINC"] / v["REV"], 4) if v["OPINC"] is not None else None,
                   "company_fcf_usd_m": round(usd(FCF_COMPANY_RMB_M[e] * 1e6) / 1e6, 1), "capex_company_fcf_definition_usd_m": round(usd(CAPEX_FCF_DEF_RMB_M[e] * 1e6) / 1e6, 1)}
        if e == FY0:
            f0 = v
    oc = f0["OCF"] - f0["CAPEX"] - f0["SBC"]
    oc_up = f0["OCF"] - min(f0["CAPEX"], f0["DDA"]) - f0["SBC"]
    chart = json.loads(s1.load_verified(files["price"]))
    price = s4.price_for_run(chart, s1.fetched_at(files["price"]), run_date)
    px = price[1]
    tagged_diluted, _ = tag(cf, ["WeightedAverageNumberOfDilutedSharesOutstanding"], FY0, "shares")
    shares = {"release_diluted_plus_placing": RELEASE_DILUTED + PLACING, "release_diluted_q_2026_06": RELEASE_DILUTED, "tagged_diluted_fy2026": tagged_diluted}
    mvs = {k: px * v / 8 for k, v in shares.items()}
    mv = mvs["release_diluted_plus_placing"]  # BABA-AM-1: primary
    br = s1.base_rates()
    cpi = s1.bls_deflator(s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_2015.json"), s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_latest.json"))
    rng = s1.size_class(usd(f0["REV"]) / 1e6 * cpi["deflator_to_2015"], br)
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

    oc_usd = usd(oc)
    mean3 = sum(ocs[e] for e in YEARS) / 3  # S2: mean of FY2024-26 strict owner cash
    by_count = {}
    for k, m in mvs.items():
        sc = scenarios(oc_usd, m)
        lop = (sc["bear"]["return_10y"] or -1) > 0 and (sc["bull"]["return_10y"] or 0) >= 0.15
        s2r, s2st = s1.solve_r(mean3, m, BEAR_G, BEAR_Y) if mean3 > 0 else (None, "three-year mean not positive")
        surv = (sc["bear"]["return_10y"] or -1) > 0 and (s2r if s2r is not None else -1) > 0
        by_count[k] = {"market_value_usd_b": round(m / 1e9, 2), "scenarios": sc, "lopsided_on_price": lop, "S2_bear_return_from_mean3": round(s2r, 4) if s2r is not None else None,
                       "S2_status": s2st, "survives_stress": surv, "answer": lop and surv}
    k_bear = s1.pv(1.0, BEAR_G, 0.0, BEAR_Y)
    k_bull = s1.pv(1.0, by_count["release_diluted_plus_placing"]["scenarios"]["bull"]["growth"], BULL_HURDLE, BULL_Y)
    need = mv / min(k_bear, k_bull)
    bsl = bs_lines(src["release"])
    bs = {}
    for col in ("2026-03-31", "2026-06-30"):
        tot = {g: sum(x[col] for x in bsl if x["group"] == g) * 1e6 for g in ("cash", "debt", "context", "display_only_current")}
        bs[col] = {"cash_and_short_term_usd_m": round(usd(tot["cash"]) / 1e6, 1), "borrowings_notes_bonds_usd_m": round(usd(tot["debt"]) / 1e6, 1),
                   "net_cash_usd_m": round(usd(tot["cash"] - tot["debt"]) / 1e6, 1), "noncurrent_investments_book_usd_m": round(usd(tot["context"]) / 1e6, 1),
                   "net_cash_plus_noncurrent_investments_usd_m": round(usd(tot["cash"] - tot["debt"] + tot["context"]) / 1e6, 1),
                   "display_only_current_equity_securities_usd_m": round(usd(tot["display_only_current"]) / 1e6, 1)}
    bs["lines_rmb_m"] = bsl
    placing_hkd = PLACING * 112.7
    rq = []
    for case, gg in (("Typical growth for its size (UW-1 base)", by_count["release_diluted_plus_placing"]["scenarios"]["base"]["growth"]),
                     ("Top-quarter growth for its size (UW-1 bull)", by_count["release_diluted_plus_placing"]["scenarios"]["bull"]["growth"])):
        r10 = usd(f0["REV"]) * (1 + gg) ** 10
        rq.append({"case": case, "growth": gg, "revenue_y10_usd_m": round(r10 / 1e6, 1), "owner_cash_margin_needed": round(mv * 1.1 ** 10 / 20 / r10, 4)})
    res = chart["chart"]["result"][0]
    closes = [(dt.datetime.fromtimestamp(t, s1.NY).date().isoformat(), c) for t, c in zip(res["timestamp"], res["indicators"]["quote"][0]["close"]) if c is not None]
    import uwb
    rel_sents = uwb.release_sentences(src["release"])
    assert all(x in src["release"] for x in rel_sents)
    out = {"plan": "BABA_PLAN.md (+ BABA-AM-1)", "influence": "SHADOW_ONLY", "ticker": "BABA", "cik": 1577552, "name": "Alibaba Group Holding Ltd",
           "run_date": run_date.isoformat(), "files": files, "quotes_checked": checked, "rate_cny_per_usd": RATE, "rate_cross_check": round(cross, 6),
           "basis": f"FY2026 (year to {FY0}), 20-F {ANNUAL_ACC}", "concepts": concepts, "capex_source": "20-F cash-flow statement line (BABA-AM-1)",
           "fy2026_usd_m": {k: round(usd(f0[k]) / 1e6, 1) for k in ("REV", "OCF", "CAPEX", "SBC", "DDA")},
           "owner_cash_usd_m": {"strict": round(oc_usd / 1e6, 1), "upkeep": round(usd(oc_up) / 1e6, 1)}, "history": hist,
           "price": {"date": price[0], "close": px}, "ads_ratio": 8, "shares": shares, "placing": {"shares": PLACING, "price_hkd": 112.7, "proceeds_hkd_m": round(placing_hkd / 1e6)},
           "by_share_count": by_count, "asymmetric": {k: by_count["release_diluted_plus_placing"][k] for k in ("lopsided_on_price", "survives_stress", "answer")},
           "size_class": rng["name"], "S2_mean3_usd_m": round(mean3 / 1e6, 1), "lopsided_bar_owner_cash_usd_m": round(need / 1e6, 1),
           "balance_sheet_release": bs, "price_requires": {"owner_cash_needed_year10_usd_m": round(mv * 1.1 ** 10 / 20 / 1e6, 1), "rows": rq},
           "price_history": {"first": closes[0], "high": max(closes, key=lambda x: x[1]), "low": min(closes, key=lambda x: x[1]), "last": closes[-1]},
           "release_sentences": rel_sents, "prepayments_d6": "not tagged; not applied (A-H)", "insiders": "not applicable (A-G)"}
    (HERE / "baba_output.json").write_text(json.dumps(out, indent=1) + "\n")
    show = {k: out[k] for k in ("fy2026_usd_m", "owner_cash_usd_m", "price", "shares", "by_share_count", "S2_mean3_usd_m", "lopsided_bar_owner_cash_usd_m", "size_class")}
    show["bs"] = {k: v for k, v in bs.items() if k != "lines_rmb_m"}
    print(json.dumps(show, indent=1))
    for e, h in hist.items():
        print(e, h)


if __name__ == "__main__":
    main()
