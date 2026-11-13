"""KV-1 (KV1_PLAN.md): Klaviyo (KVYO) underwriting, path A (SQ-4 / UW-1 / UW-2 unchanged).

    python3 -I diagnostics/six_q/kv1/kv1.py fetch      submissions, companyfacts, 10-K, latest 2.02 8-K exhibit 99.1, Yahoo chart
    python3 -I diagnostics/six_q/kv1/kv1.py run        -> kv1_output.json
    python3 -I diagnostics/six_q/kv1/kv1.py extract    -> kv1_extract.json (release keyword sentences)
"""

import datetime as dt
import json
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "uw1"), str(SQ / "uw2"), str(SQ / "cand"), str(SQ / "ck1"), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402
import sixq4 as s4  # noqa: E402
import sixq_fetch as f  # noqa: E402
import textify  # noqa: E402
import textsplit  # noqa: E402

f.CAPS.update({"sec": 2400, "yahoo": 1300})
T, CIK = "KVYO", 1835830
RUN = dt.date.today()
KW = ["revenue", "Revenue", "grew", "growth", "guidance", "outlook", "expects", "customers", "net revenue retention", "free cash flow",
      "stock-based compensation", "repurchase", "AI"]


def sub():
    return json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{CIK:010d}.json"))


def cf():
    return json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{CIK:010d}.json"))


def text(lf):
    return re.sub(r"\s+", " ", textify.render(s1.load_verified(lf if lf.startswith("data/") else f"data/six_q/raw/{lf}")))


def fetch():
    exc = f._excluded_ciks()
    for kind, url in (("submissions", f"https://data.sec.gov/submissions/CIK{CIK:010d}.json"),
                      ("companyfacts", f"https://data.sec.gov/api/xbrl/companyfacts/CIK{CIK:010d}.json")):
        lf = f"sec/{kind}/CIK{CIK:010d}.json"
        if not s1.has_file(f"data/six_q/raw/{lf}"):
            f._get("sec", url, lf, f"{kind} CIK{CIK} (KV-1)", f.SEC_UA, exc)
    r = sub()["filings"]["recent"]
    rows = [(r["filingDate"][i], r["form"][i], r["accessionNumber"][i], r["primaryDocument"][i], r["items"][i]) for i in range(len(r["form"]))]
    k = max(x for x in rows if x[1] == "10-K")
    lf = f"sec/filings/uw1/{T}_10k.htm"
    if not s1.has_file(f"data/six_q/raw/{lf}"):
        f._get("sec", f"https://www.sec.gov/Archives/edgar/data/{CIK}/{k[2].replace('-', '')}/{k[3]}", lf, f"10-K {T} {k[0]} (KV-1)", f.SEC_UA, exc)
    e = max(x for x in rows if x[1] == "8-K" and "2.02" in (x[4] or "").split(","))
    base = f"https://www.sec.gov/Archives/edgar/data/{CIK}/{e[2].replace('-', '')}"
    li = f"sec/filings/kv1/{T}_8k_{e[0]}_index.json"
    if not s1.has_file(f"data/six_q/raw/{li}"):
        f._get("sec", base + "/index.json", li, f"8-K index {T} {e[0]} (KV-1)", f.SEC_UA, exc)
    items = [x["name"] for x in json.loads(s1.load_verified(f"data/six_q/raw/{li}"))["directory"]["item"]]
    ex = [n for n in items if re.search(r"ex-?99|ex991|exhibit99|dex991", n, re.I) and n.lower().endswith((".htm", ".html"))]
    ex = [x for x in ex if re.search(r"99.?1|991", x)] or ex
    print(e[0], e[2], "exhibits:", ex)
    if len(ex) == 1 and not s1.has_file(f"data/six_q/raw/sec/filings/kv1/{T}_ex991.htm"):
        f._get("sec", f"{base}/{ex[0]}", f"sec/filings/kv1/{T}_ex991.htm", f"8-K ex99.1 {T} {e[0]} (KV-1)", f.SEC_UA, exc)
    p1 = int(dt.datetime(2023, 9, 1, tzinfo=dt.timezone.utc).timestamp())
    p2 = int(dt.datetime.now(dt.timezone.utc).timestamp())
    if not s1.has_file(f"data/six_q/raw/prices/kv1/{T}.json"):
        f._get("yahoo", f"https://query1.finance.yahoo.com/v8/finance/chart/{T}?period1={p1}&period2={p2}&interval=1d&events=div%7Csplit",
               f"prices/kv1/{T}.json", f"price {T} since 2023-09 with events (KV-1)", f.YAHOO_UA, exc)


if __name__ == "__main__" and sys.argv[1] == "fetch":
    fetch()


def vh(r, chart):
    ch = chart["chart"]["result"][0]
    cl = [(dt.datetime.fromtimestamp(a, s1.NY).date().isoformat(), b) for a, b in zip(ch["timestamp"], ch["indicators"]["quote"][0]["close"]) if b is not None]
    g = cf()["facts"]["us-gaap"]
    past = []
    for fy_end, h in sorted(r["history"].items()):
        xs = [x for x in g.get(r["concepts"]["ocf"], {}).get("units", {}).get("USD", []) if x["end"] == fy_end and x.get("form", "").startswith("10-K")
              and x.get("start") and 350 <= (dt.date.fromisoformat(fy_end) - dt.date.fromisoformat(x["start"])).days <= 380]
        fd = min((x["filed"] for x in xs), default=None)
        ocps = h.get("owner_cash_per_share")
        px = next(((d, p) for d, p in cl if fd and d >= fd), None)
        if fd and px and fd >= cl[0][0]:
            past.append({"fy": fy_end[:4], "filed": fd, "price": round(px[1], 2), "ocps": ocps, "multiple": round(px[1] / ocps, 1) if ocps and ocps > 0 else None})
    oc = r["uw2"]["owner_cash_used_usd_m"]
    today = round(r["market_value_usd_b"] * 1e3 / oc, 1) if oc > 0 else None
    m = [x["multiple"] for x in past if x["multiple"]]
    return {"today": today, "past": past, "past_low": min(m) if m else None, "past_median": statistics.median(m) if m else None, "past_high": max(m) if m else None}


def insiders():
    import ck1
    ck1.CIK, ck1.sub = CIK, sub
    return ck1.insiders()


def price_requires(sq, uw):
    mv = sq["market_value_usd_b"] * 1000
    need = mv * 1.10 ** 10 / 20
    rev = sq["ttm_usd_m"]["REV"]
    fy = sorted(uw["history"])
    g_fy = uw["history"][fy[-1]]["revenue_usd_m"] / uw["history"][fy[-2]]["revenue_usd_m"] - 1
    rows = []
    for case, g in (("UW-1 base growth", uw["scenarios"]["base"]["growth"]), ("UW-1 bull growth", uw["scenarios"]["bull"]["growth"]),
                    (f"fiscal {fy[-1][:4]} growth kept up", g_fy)):
        r10 = rev * (1 + g) ** 10
        rows.append({"case": case, "growth": round(g, 4), "revenue_y10_usd_m": round(r10, 1), "owner_cash_margin_needed": round(need / r10, 4)})
    return {"owner_cash_needed_year10_usd_m": round(need, 1), "rows": rows, "ttm_revenue_usd_m": rev,
            "owner_cash_margin_ttm": round(sq["owner_cash_usd_m"]["strict"] / rev, 4),
            "cash_before_stock_pay_margin_ttm": round((sq["ttm_usd_m"]["OCF"] - sq["ttm_usd_m"]["CAPEX"]) / rev, 4),
            "sbc_share_of_revenue_ttm": round(sq["ttm_usd_m"]["SBC"] / rev, 4)}


def run():
    import cand_page
    import recheck_survivors as rc
    import uw1
    import uw2
    import uw2_checks
    uw1.CMAP[T] = CIK
    br = s1.base_rates()
    cpi = s1.bls_deflator(s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_2015.json"), s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_latest.json"))
    pf = f"data/six_q/raw/prices/kv1/{T}.json"
    chart = json.loads(s1.load_verified(pf))
    price = s4.price_for_run(chart, s1.fetched_at(pf), RUN)
    sq = s4.compute4(T, sub(), cf(), price, cpi["deflator_to_2015"], br, RUN)
    sq["group"] = "Owner addition: marketing software"
    out = {"sq": sq, "price_tuple": price}
    if sq.get("status") == "included":
        r = s4.underwrite4(T, sq, "close", br, RUN)
        r["uw2"] = uw2.stress(r)
        r["uw2_checks"] = uw2_checks.check(T, r["uw2"]["owner_cash_used_usd_m"])
        out["uw"] = r
        out["valuation_history"] = vh(r, chart)
        out["d15_note"] = cand_page.d15_note(T)
        g = cf()["facts"]["us-gaap"]
        o, _, fyx, cur = rc.ttm(g, rc.OCF)
        cx, _, _, _ = rc.ttm(g, rc.CAPEX)
        sb, _, _, _ = rc.ttm(g, rc.SBC)
        out["recheck"] = {"window": [fyx, cur], "owner_cash_m": round((o - cx - sb) / 1e6, 1), "stored_m": sq["owner_cash_usd_m"]["strict"]}
        out["price_requires"] = price_requires(sq, r)
        out["asymmetric"] = {"lopsided_on_price": r["lopsided_on_price"],
                             "survives_stress": (r["uw2"]["uw1_bear_return_10y"] or -1) > 0 and (r["uw2"]["S2_bear_return_from_mean3"] or -1) > 0}
    out["insiders"] = insiders()
    (HERE / "kv1_output.json").write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    print("status", sq.get("status"), "basis", sq.get("basis"), "price", sq.get("price"), "mv_b", sq.get("market_value_usd_b"), "oc", sq.get("owner_cash_usd_m"),
          "Q1", [((sq.get("Q1") or {}).get(b) or {}).get("label") for b in ("strict", "upkeep")], "Q2", sq.get("Q2"), "Q3", sq.get("Q3"), "Q4", (sq.get("Q4") or {}).get("label"),
          "Q6", sq.get("Q6"))
    if "uw" in out:
        u = out["uw"]
        print("scen", {k: (v["growth"], v["return_10y"]) for k, v in u["scenarios"].items()}, "asym", out["asymmetric"])
        print("S1", u["uw2"]["S1_breakeven_yearly_change"], "S2", u["uw2"]["S2_bear_return_from_mean3"], u["uw2"]["S2_owner_cash_fy_usd_m"], "ttm/mean3", u["uw2"]["S2_ttm_over_mean3"])
        print("checks", json.dumps(u["uw2_checks"])[:500])
        print("history", json.dumps(u["history"])[:1500])
        print("track", u["track"], "backing", u["backing"])
        print("VH", out["valuation_history"], "recheck", out["recheck"], "d15", out["d15_note"])
        print("requires", json.dumps(out["price_requires"]))
    print("insiders", json.dumps({k: v for k, v in out["insiders"].items() if k != "purchase_detail"})[:600])


def extract():
    tx = text("sec/filings/kv1/KVYO_ex991.htm")
    hits = [s for _, s in textsplit.sentences(tx, KW) if re.search(r"\d", s) and any(re.search(r"(?<![A-Za-z])" + re.escape(k) + r"(?![A-Za-z])", s) for k in KW)]
    (HERE / "kv1_extract.json").write_text(json.dumps(hits, indent=1) + "\n")
    print(len(tx), "hits", len(hits))
    for h in hits[:40]:
        print("-", h[:330])


if __name__ == "__main__" and sys.argv[1] != "fetch":
    {"run": run, "extract": extract}[sys.argv[1]]()
