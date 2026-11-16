"""MG-1 (MG1_PLAN.md, frozen 59b804a): what would have to go right for ServiceTitan. No network; bulk archives read in memory.

    python3 -I -B diagnostics/six_q/mg1/mg1.py
"""

import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "bt1"), str(SQ / "eff1"), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402
import sixq_fetch as f  # noqa: E402
import bt1  # noqa: E402
import bulk  # noqa: E402

RUN = json.loads((SQ / "uwb/runs/TTAN_2026-11-15.json").read_text())
TTAN_CIK = 1638826
SIC = range(7370, 7375)
OCF, PPE, SW, SBC = ["NetCashProvidedByUsedInOperatingActivities"], ["PaymentsToAcquirePropertyPlantAndEquipment"], ["PaymentsToDevelopSoftware"], ["ShareBasedCompensation"]
D = dt.date.fromisoformat


# ---------------------------------------------------------------- R1, R2, R3
def target(mv, r=0.10):
    return mv * (1 + r) ** 10 / 20


def paths(N, R0):
    gs = [("UW-1 base: typical growth for its size", RUN["vm"]["inputs"]["g_base"]),
          ("UW-1 bull: top-quarter growth for its size", RUN["price_requires"]["rows"][1]["growth"]),
          ("15% a year", 0.15), ("20% a year", 0.20), ("24.5% a year (its FY2026 growth)", 0.245)]
    br = s1.base_rates()
    dist = s1.distribution(next(r for r in br["ranges"] if r["name"] == RUN["sq"]["size_class"]), br)
    out = []
    for name, g in gs:
        r10 = R0 * (1 + g) ** 10
        real = ((1 + g) / 1.025 - 1) * 100
        share, bound = s1.tail(dist, real)
        out.append({"case": name, "growth": round(g, 4), "real_growth_pct": round(real, 2), "revenue_y10_usd_m": round(r10, 1),
                    "margin_needed": round(N / r10, 4), "base_rate_share_reaching": round(share, 4), "share_is_upper_bound": bound})
    return out


# ---------------------------------------------------------------- annual owner cash from one company's facts
def series(cf):
    return {k: s1.annual_series(cf, c) for k, c in (("rev", bt1.REV_CONCEPTS), ("ocf", OCF), ("ppe", PPE), ("sw", SW), ("sbc", SBC))}


def owner(S, end):
    rev = S["rev"].get(end)
    if not rev or rev["val"] <= 0:
        return None
    o, sb = S["ocf"].get(end), S["sbc"].get(end)
    flags = []
    if o is None or sb is None:
        return {"rev": rev["val"], "computable": False, "missing": [k for k, v in (("OCF", o), ("SBC", sb)) if v is None]}
    cap = 0.0
    for k in ("ppe", "sw"):
        if S[k].get(end):
            cap += S[k][end]["val"]
        else:
            flags.append(f"no {k} tagged (0)")
    r = rev["val"]
    return {"rev": r, "computable": True, "cash_before_sbc": (o["val"] - cap) / r, "sbc": sb["val"] / r,
            "owner_margin": (o["val"] - cap - sb["val"]) / r, "flags": flags}


# ---------------------------------------------------------------- R4, R5 over the bulk archives (in memory)
def scan():
    exc = f._excluded_ciks()
    ecf, esub = bulk.latest_archive("companyfacts"), bulk.latest_archive("submissions")
    bulk.verify_archive(ecf)
    bulk.verify_archive(esub)
    zc, zs = bulk._zip(ecf), bulk._zip(esub)
    subnames = set(zs.namelist())
    r4, r5, skipped_excluded = [], [], 0
    for name in zc.namelist():
        m = re.fullmatch(r"CIK(\d{10})\.json", name)
        if not m or name not in subnames:
            continue
        cik = int(m.group(1))
        if cik in exc:
            skipped_excluded += 1
            continue
        sub = json.loads(zs.read(name))
        sic = sub.get("sic") or ""
        if not (sic.isdigit() and int(sic) in SIC) or cik == TTAN_CIK:
            continue
        cf = json.loads(zc.read(name))
        S = series(cf)
        ends = sorted(S["rev"])
        if not ends:
            continue
        latest_end = ends[-1]
        annual = s1.latest(s1.recent_filings(sub), ("10-K", "20-F", "40-F"))
        tk = (sub.get("tickers") or [None])[0]
        nm = sub.get("name")
        # R4
        if annual and annual["form"] == "10-K" and latest_end >= "2025-06-01":
            o = owner(S, latest_end)
            if o and 2e9 <= o["rev"] <= 15e9:
                r4.append({"cik": cik, "ticker": tk, "name": nm, "fy_end": latest_end, **o})
        # R5
        for e in ends:
            if not ("2014-01-01" <= e <= "2016-12-31"):
                continue
            prev = [p for p in ends if 350 <= (D(e) - D(p)).days <= 380]
            if not prev:
                continue
            r, rp = S["rev"][e]["val"], S["rev"][prev[-1]]["val"]
            if not (0.5e9 <= r <= 2e9) or rp <= 0 or r / rp - 1 < 0.15:
                continue
            o = owner(S, e)
            if not o or not o["computable"] or o["owner_margin"] >= 0:
                continue
            row = {"cik": cik, "ticker": tk, "name": nm, "base_end": e, "base_rev_usd_m": round(r / 1e6, 1), "base_growth": round(r / rp - 1, 4),
                   "base_owner_margin": round(o["owner_margin"], 4), "base_sbc": round(o["sbc"], 4), "latest_end": latest_end}
            if latest_end >= "2025-01-01":
                lo = owner(S, latest_end)
                yrs = (D(latest_end) - D(e)).days / 365.25
                cagr = (lo["rev"] / r) ** (1 / yrs) - 1
                row.update({"status": "still reporting", "years": round(yrs, 2), "latest_rev_usd_m": round(lo["rev"] / 1e6, 1), "cagr": round(cagr, 4)})
                if lo["computable"]:
                    row.update({"latest_owner_margin": round(lo["owner_margin"], 4), "latest_cash_before_sbc": round(lo["cash_before_sbc"], 4),
                                "latest_sbc": round(lo["sbc"], 4), "S": round(lo["owner_margin"] * (1 + cagr) ** 10, 4)})
                else:
                    row["latest"] = "not computable: missing " + ",".join(lo["missing"])
            else:
                row["status"] = "stopped reporting"
            r5.append(row)
            break
    return r4, r5, skipped_excluded


def q(xs, p):
    xs = sorted(xs)
    k = (len(xs) - 1) * p
    lo = int(k)
    return xs[lo] + (xs[min(lo + 1, len(xs) - 1)] - xs[lo]) * (k - lo)


# ---------------------------------------------------------------- R6
def text(path):
    t = s1.load_verified(path).decode("utf-8", "ignore")
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))


def drivers():
    cf = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{TTAN_CIK:010d}.json"))
    S = series(cf)
    yearly = {e: {k: round(v, 4) if isinstance(v, float) else v for k, v in owner(S, e).items()} for e in sorted(S["rev"])}
    rel = text(RUN["files"]["release"]["file"])
    k10 = text(RUN["files"]["10k"]["file"])

    def grab(pat, t):
        m = re.search(pat, t)
        if not m:
            raise SystemExit(f"pattern not found: {pat}")
        return m.groups()

    gtv = grab(r"\(“GTV”\) \( in billions \) \(2\) \$([\d.]+) \$([\d.]+) YOY GTV growth (\d+)% (\d+)% Total revenue \$([\d.]+) \$([\d.]+) YOY revenue growth (\d+)% (\d+)%", rel)
    split = grab(r"Subscription \$ ([\d,]+) \$ ([\d,]+) \$ ([\d,]+) \$ ([\d,]+) Usage ([\d,]+) ([\d,]+) ([\d,]+) ([\d,]+)", rel)
    guide = grab(r"Total revenue \$([\d,]+) - \$([\d,]+) \$([\d,]+) - \$([\d,]+) Non-GAAP income from operations \(3\) \$(\d+) - \$(\d+) \$(\d+) - \$(\d+)", rel)
    nrr = grab(r"(Our net dollar retention rate 2 was over \d+% for each of the fiscal years ended January 31, 2026, 2025 and 2024)", k10)[0]
    act = grab(r"(As of January 31, 2026, we had approximately [\d,]+ Active Customers representing over \d+% of our annualized billings for fiscal 2026)", k10)[0]
    comp = grab(r"(Examples of these software vendors include [^.]+\.)", k10)[0]
    num = lambda s: float(s.replace(",", ""))  # noqa: E731
    # Q3 FY2026 (three months to 2025-10-31) for the guidance comparison
    q3 = next((x["val"] for c in bt1.REV_CONCEPTS for x in s1.unit_facts(cf, c, "USD")
               if x["end"] == "2025-10-31" and s1.days(x) and 85 <= s1.days(x) <= 95), None)
    fy26 = S["rev"]["2026-01-31"]["val"]
    return {
        "yearly": yearly,
        "ttm": {"rev_usd_m": RUN["sq"]["ttm_usd_m"]["REV"], "cash_before_sbc": RUN["price_requires"]["cash_before_stock_pay_margin_ttm"],
                "sbc": RUN["price_requires"]["sbc_share_of_revenue_ttm"], "owner_margin": RUN["price_requires"]["owner_cash_margin_ttm"]},
        "q2_fy27": {"gtv_bn": num(gtv[0]), "gtv_bn_prior": num(gtv[1]), "gtv_growth": int(gtv[2]) / 100, "gtv_growth_prior_year": int(gtv[3]) / 100,
                    "revenue_usd_m": num(gtv[4]), "revenue_growth": int(gtv[6]) / 100, "revenue_growth_prior_year": int(gtv[7]) / 100,
                    "subscription_usd_m": num(split[0]) / 1e3, "usage_usd_m": num(split[4]) / 1e3,
                    "usage_share_of_platform": round(num(split[4]) / (num(split[0]) + num(split[4])), 4),
                    "subscription_growth": round(num(split[0]) / num(split[1]) - 1, 4), "usage_growth": round(num(split[4]) / num(split[5]) - 1, 4),
                    "revenue_per_gtv_quarter": round(num(gtv[4]) / (num(gtv[0]) * 1e3), 5),
                    "revenue_per_gtv_quarter_prior": round(num(gtv[5]) / (num(gtv[1]) * 1e3), 5)},
        "guidance": {"q3_rev_usd_m": [num(guide[0]), num(guide[1])], "fy27_rev_usd_m": [num(guide[2]), num(guide[3])],
                     "q3_nongaap_opinc_usd_m": [num(guide[4]), num(guide[5])], "fy27_nongaap_opinc_usd_m": [num(guide[6]), num(guide[7])],
                     "q3_fy26_rev_usd_m": round(q3 / 1e6, 1) if q3 else None,
                     "q3_growth_implied": [round(num(guide[0]) / (q3 / 1e6) - 1, 4), round(num(guide[1]) / (q3 / 1e6) - 1, 4)] if q3 else None,
                     "fy27_growth_implied": [round(num(guide[2]) / (fy26 / 1e6) - 1, 4), round(num(guide[3]) / (fy26 / 1e6) - 1, 4)]},
        "quotes": {"nrr": nrr, "active_customers": act, "competitors": comp},
        "insiders": RUN["insiders"] | {"sellers": len(RUN["insiders"]["sellers"])},
        "price_history": RUN["price_history"],
    }


def run():
    mv = RUN["sq"]["market_value_usd_b"] * 1e3
    R0 = RUN["sq"]["ttm_usd_m"]["REV"]
    N = target(mv)
    r4, r5, skipped = scan()
    comp = [x for x in r4 if x["computable"]]
    pth = paths(N, R0)
    for p in pth:
        p["r4_companies_at_or_above"] = sum(x["owner_margin"] >= p["margin_needed"] for x in comp)
    dist = {k: {"n": len(comp), "q25": round(q([x[k] for x in comp], .25), 4), "median": round(q([x[k] for x in comp], .5), 4),
                "q75": round(q([x[k] for x in comp], .75), 4), "max": round(max(x[k] for x in comp), 4)} for k in ("owner_margin", "cash_before_sbc", "sbc")}
    bar = N / R0
    still = [x for x in r5 if x["status"] == "still reporting"]
    out = {
        "plan": "MG1_PLAN.md (59b804a)", "influence": "SHADOW_ONLY", "run_date": dt.date.today().isoformat(),
        "archives": {k: bulk.latest_archive(k)["local_file"] for k in ("companyfacts", "submissions")},
        "R1": {"market_value_usd_m": round(mv, 1), "price": RUN["sq"]["price"], "N_usd_m": round(N, 1), "N_at_8pct": round(target(mv, .08), 1),
               "N_at_12pct": round(target(mv, .12), 1), "ttm_revenue_usd_m": R0, "ttm_owner_cash_usd_m": RUN["sq"]["owner_cash_usd_m"]["strict"],
               "bar_N_over_R0": round(bar, 4)},
        "R2_R3": pth,
        "R4": {"distribution": dist, "not_computable": [{"ticker": x["ticker"], "name": x["name"], "missing": x["missing"]} for x in r4 if not x["computable"]],
               "companies": sorted([{k: (round(v, 4) if isinstance(v, float) else v) for k, v in x.items()} for x in comp], key=lambda x: -x["owner_margin"]),
               "excluded_skipped_in_scan": skipped},
        "R5": {"cohort": sorted(r5, key=lambda x: x["base_end"]), "n": len(r5), "still_reporting": len(still),
               "stopped_reporting": sum(x["status"] == "stopped reporting" for x in r5),
               "reached_bar": [x["ticker"] or x["name"] for x in still if x.get("S") is not None and x["S"] >= bar],
               "scored": sum(x.get("S") is not None for x in still)},
        "R6": drivers(),
    }
    (HERE / "mg1_output.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({"R1": out["R1"], "R2_R3": pth, "R4": dist, "R5": {k: v for k, v in out["R5"].items() if k != "cohort"}}, indent=1))


if __name__ == "__main__":
    run()
