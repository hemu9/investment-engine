"""BX-1 (BX1_PLAN.md): Boston Scientific underwriting, stress tests, checks and release extraction."""

import datetime as dt
import json
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "uw1"), str(SQ / "uw2"), str(SQ / "cand"), str(SQ / "bt1"), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402
import sixq4 as s4  # noqa: E402
import sixq_fetch as f  # noqa: E402
import textify  # noqa: E402
import textsplit  # noqa: E402
import uw1  # noqa: E402
import uw2  # noqa: E402
import uw2_checks  # noqa: E402
import recheck_survivors as rc  # noqa: E402
import bt1  # noqa: E402

f.CAPS.update({"sec": 2400})
T, RUN = "BSX", dt.date(2026, 11, 10)
CIK = uw1.CMAP[T]
KW = ["organic", "revenue", "net sales", "guidance", "outlook", "expect", "expects", "recall", "safety", "litigation", "repurchase", "WATCHMAN", "FARAPULSE", "growth"]


def fetch():
    exc = f._excluded_ciks()
    if not s1.has_file(f"data/six_q/raw/sec/filings/uw1/{T}_10k.htm"):
        _, k, doc = uw1.tenk(T)
        f._get("sec", f"https://www.sec.gov/Archives/edgar/data/{CIK}/{k['accessionNumber'].replace('-', '')}/{doc}", f"sec/filings/uw1/{T}_10k.htm", f"10-K {T} (BX-1)", f.SEC_UA, exc)
    sub = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{CIK:010d}.json"))
    r = sub["filings"]["recent"]
    i = next(i for i, fm in enumerate(r["form"]) if fm == "8-K" and "2.02" in r["items"][i])
    acc, fd = r["accessionNumber"][i], r["filingDate"][i]
    base = f"https://www.sec.gov/Archives/edgar/data/{CIK}/{acc.replace('-', '')}"
    li = f"sec/filings/bx1/{T}_8k_{fd}_index.json"
    if not s1.has_file(f"data/six_q/raw/{li}"):
        f._get("sec", base + "/index.json", li, f"8-K index {T} {fd} (BX-1)", f.SEC_UA, exc)
    items = [x["name"] for x in json.loads(s1.load_verified(f"data/six_q/raw/{li}"))["directory"]["item"]]
    ex = [n for n in items if re.search(r"ex-?99|ex991|exhibit99|dex991", n, re.I) and n.lower().endswith((".htm", ".html"))]
    print(fd, acc, "exhibits:", ex)
    if len(ex) >= 1:
        ex = [x for x in ex if re.search(r"99.?1|991", x)] or ex
    if len(ex) == 1 and not s1.has_file(f"data/six_q/raw/sec/filings/bx1/{T}_ex991.htm"):
        f._get("sec", f"{base}/{ex[0]}", f"sec/filings/bx1/{T}_ex991.htm", f"8-K ex99.1 {T} {fd} (BX-1)", f.SEC_UA, exc)


def run():
    sq = dict(json.load(open(SQ / "in1" / "in1_screen.json"))[str(CIK)])
    sq["group"] = "Owner addition: medical devices"
    br = s1.base_rates()
    r = s4.underwrite4(T, sq, "close", br, RUN)
    r["uw2"] = uw2.stress(r)
    r["uw2_checks"] = uw2_checks.check(T, r["uw2"]["owner_cash_used_usd_m"])
    cf = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{CIK:010d}.json"))
    g = cf["facts"]["us-gaap"]
    o, oc_c, fy, cur = rc.ttm(g, rc.OCF)
    cx, _, _, _ = rc.ttm(g, rc.CAPEX)
    sb, _, _, _ = rc.ttm(g, rc.SBC)
    recheck = {"window": [fy, cur], "owner_cash_m": round((o - cx - sb) / 1e6, 1), "stored_m": sq["owner_cash_usd_m"]["strict"]}
    def last(c):
        xs = [x for x in g.get(c, {}).get("units", {}).get("USD", []) if not x.get("start")]
        return max(xs, key=lambda x: (x["end"], x["filed"])) if xs else None
    debt = {c: (last(c) or {}).get("val") for c in ("LongTermDebt", "LongTermDebtNoncurrent", "DebtCurrent", "LongTermDebtCurrent", "ShortTermBorrowings", "CommercialPaper", "CashAndCashEquivalentsAtCarryingValue")}
    ch = bt1.chart(T)
    past = []
    for fy_end, h in sorted(r["history"].items()):
        xs = [x for x in g.get(r["concepts"]["ocf"], {}).get("units", {}).get("USD", []) if x["end"] == fy_end and x.get("form", "").startswith("10-K") and x.get("start")
              and 350 <= (dt.date.fromisoformat(fy_end) - dt.date.fromisoformat(x["start"])).days <= 380]
        fd = min((x["filed"] for x in xs), default=None)
        ocps = h.get("owner_cash_per_share")
        row = next((x for x in ch["rows"] if fd and x[0].isoformat() >= fd), None)
        if row and fd and ocps:
            past.append({"fy": fy_end[:4], "filed": fd, "price": round(row[1], 2), "ocps": ocps, "multiple": round(row[1] / ocps, 1) if ocps > 0 else None})
    hi = max(x[1] for x in ch["rows"] if x[0] >= dt.date(2025, 11, 5))
    out = {"uw": r, "recheck": recheck, "debt_facts_usd_m": {k: (None if v is None else round(v / 1e6, 1)) for k, v in debt.items()},
           "valuation_history": {"today": round(sq["market_value_usd_b"] * 1e3 / sq["owner_cash_usd_m"]["strict"], 1), "past": past,
                                 "past_median": statistics.median([x["multiple"] for x in past if x["multiple"]]) if past else None},
           "high_370d": round(hi, 2), "below_high": round(1 - sq["price"]["close"] / hi, 4)}
    (HERE / "bx1_output.json").write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    s = r["scenarios"]
    print("scen", {k: v["return_10y"] for k, v in s.items()}, "lopsided", r["lopsided_on_price"], "S1", r["uw2"]["S1_breakeven_yearly_change"], "S2", r["uw2"]["S2_bear_return_from_mean3"],
          "ttm/mean3", r["uw2"]["S2_ttm_over_mean3"], r["uw2"]["S2_owner_cash_fy_usd_m"])
    print("C1", r["uw2_checks"]["C1_prepayments"] if isinstance(r["uw2_checks"]["C1_prepayments"], str) else r["uw2_checks"]["C1_prepayments"]["change_over_ttm_owner_cash"], "C2", r["uw2_checks"]["C2_ocf_over_net_income"])
    print("recheck", recheck, "debt", out["debt_facts_usd_m"])
    print("VH today", out["valuation_history"]["today"], [(x["fy"], x["multiple"]) for x in past], "1y high", hi, "below", out["below_high"])
    print("track", r["track"], "backing", r["backing"])


def extract():
    lf = f"data/six_q/raw/sec/filings/bx1/{T}_ex991.htm"
    if not s1.has_file(lf):
        print("no release on disk"); return
    tx = re.sub(r"\s+", " ", textify.render(s1.load_verified(lf)))
    hits = [s for _, s in textsplit.sentences(tx, KW) if any(re.search(r"(?<![A-Za-z])" + re.escape(k) + r"(?![A-Za-z])", s, re.I) for k in KW) and re.search(r"\d", s)]
    (HERE / "bx1_extract.json").write_text(json.dumps(hits, indent=1) + "\n")
    print(len(tx), "hits", len(hits))
    for h in hits[:30]:
        print("-", h[:340])


if __name__ == "__main__":
    {"fetch": fetch, "run": run, "extract": extract}[sys.argv[1]]()
