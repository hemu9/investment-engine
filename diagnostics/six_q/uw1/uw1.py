"""UW-1 deeper underwriting (UW1_RULES.md). fetch: downloads the 20 latest 10-K documents; run: writes uw1_output.json.

    python3 -I diagnostics/six_q/uw1/uw1.py fetch
    python3 -I diagnostics/six_q/uw1/uw1.py run
"""

import datetime as dt
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / "net_pilot"))
import sixq as s1  # noqa: E402
import sixq3 as s3  # noqa: E402
import sixq_fetch as f  # noqa: E402
import textify  # noqa: E402

f.CAPS.update({"sec": 400, "yahoo": 350})
SEL = ["ADBE", "ADSK", "DUOL", "EME", "FIX", "GDDY", "HPE", "HUBB", "HUBS", "IBM", "INTU", "NVT", "POWL", "PTC",
       "QCOM", "RDDT", "STRL", "TTD", "UBER", "VRT"]
OUT = HERE / "uw1_output.json"
SCEN = {"bear": ("fixed", -0.03, 0.07), "base": ("median", None, 0.05), "bull": ("upper_quartile", None, 0.04)}
CMAP = s1.cik_map(json.loads(s1.load_verified("data/six_q/raw/sec/company_tickers.json")))


def tenk(t):
    sub = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{CMAP[t]:010d}.json"))
    r = sub["filings"]["recent"]
    k = s1.latest(s1.recent_filings(sub), ("10-K",))
    i = r["accessionNumber"].index(k["accessionNumber"])
    return sub, k, r["primaryDocument"][i]


def fetch():
    exc = f._excluded_ciks()
    for t in SEL:
        _, k, doc = tenk(t)
        local = f"sec/filings/uw1/{t}_10k.htm"
        if not s1.has_file(f"data/six_q/raw/{local}"):
            url = f"https://www.sec.gov/Archives/edgar/data/{CMAP[t]}/{k['accessionNumber'].replace('-', '')}/{doc}"
            f._get("sec", url, local, f"10-K {t} (UW-1)", f.SEC_UA, exc)


def sentence_at(text, pos):
    a = max(text.rfind(". ", 0, pos), text.rfind("• ", 0, pos), 0)
    b = text.find(". ", pos)
    return text[a + 2 if a else 0: (b + 1) if b != -1 else pos + 300].strip()[:500]


def sections(text):
    def heads(pat):
        return [m.start() for m in re.finditer(pat, text, re.I)]
    # UW1-AM-1: headings also written "ITEM 1 - BUSINESS", "Item 1: Business", "Item 1 | Business"
    i1 = [p for p in heads(r"Item\s*1\s*[.:\-–—|]?\s*\|?\s*Business") if not re.search(r"Item\s*1A", text[p:p + 400], re.I)]
    i1a = [p for p in heads(r"Item\s*1A\s*[.:\-–—|]?\s*\|?\s*Risk\s*Factors") if not re.search(r"Item\s*1B", text[p:p + 400], re.I)]
    i1b = heads(r"Item\s*1B\s*[.:\-–—|]?")
    b0 = i1[0] if i1 else None
    r0 = next((p for p in i1a if b0 is None or p > b0), None)
    r1 = next((p for p in i1b if r0 is not None and p > r0), None)
    return b0, r0, r1


def describe(text, b0, r0):
    if b0 is None:
        return None
    seg = text[b0:(r0 or b0 + 20000)]
    seg = re.sub(r"^Item\s*1\s*[.:\-–—|]?\s*\|?\s*Business\.?\s*", "", seg, flags=re.I)
    seg = re.sub(r"^(OVERVIEW|Overview|GENERAL|General|COMPANY OVERVIEW|Our Business|Our Mission)\s+", "", seg)
    # UW1-AM-2: skip boilerplate sentences (definitions of "we", glossaries, incorporation history, fiscal-year notes)
    boiler = re.compile(r"^(References to|Note:|Unless the context|As used in|In this (Annual )?Report|This Annual Report|We (were )?incorporated|.{0,140}(was|were) (incorporated|established|founded) in|.{0,80}(Delaware|California|New York) corporation|.{0,80}herein referred|We operate and report using|Our (fiscal|52)|.{0,40}fiscal years? consist|Table of Contents)", re.I)
    seg = re.sub(r"^[^A-Z“\"]+", "", seg)  # drop a heading fragment such as "of the Company's Business"
    seg = re.sub(r"^(Overview of the Company’s Business|Overview)\s+", "", seg)
    sents = [x.strip() for x in re.split(r"(?<=[.])\s+(?=[A-Z“\"])", seg) if x.strip()]
    keep, n = [], 0
    for x in sents[:40]:
        if "|" in x or boiler.search(x) or len(x) < 40 or re.search(r"fiscal (year|quarter)", x, re.I):
            if keep:
                break
            continue
        keep.append(x)
        n += len(x)
        if n >= 450:
            break
    return " ".join(keep)[:800] if keep else None


def ai_info(text, b0, r0, r1):
    n = len(re.findall(r"\bartificial intelligence\b", text, re.I)) + len(re.findall(r"\bAI\b", text))
    def first(lo, hi):
        if lo is None:
            return None
        m = re.search(r"\bartificial intelligence\b|\bAI\b", text[lo:hi or lo + 200000])
        return sentence_at(text, lo + m.start()) if m else None
    return n, first(b0, r0), first(r0, r1)


def ttm_flow(cf, concepts, fy0, q10):
    for c in concepts:
        a = s3.annual_last(cf, c)
        if fy0 in a:
            v = a[fy0]["val"]
            if q10 and q10["reportDate"] > fy0:
                p = s3.ytd_one(cf, c, q10["accessionNumber"], q10["reportDate"])
                if p:
                    return v + p["cur"] - p["prior"], c
            return v, c
    return None, None


def run():
    br = s1.base_rates()
    close = json.loads((HERE.parent / "sixq3_output.json").read_text())["companies"] if (HERE.parent / "sixq3_output.json").exists() else {}
    live = json.loads((HERE.parent / "sixq3_intraday_output.json").read_text())["companies"]
    out = {}
    for t in SEL:
        sq = close.get(t) if close.get(t, {}).get("status") == "included" else live[t]
        price_src = "close" if sq is close.get(t) else "live"
        out[t] = underwrite(t, sq, price_src, br)
    OUT.write_text(json.dumps({"rules": "UW1_RULES.md", "influence": "SHADOW_ONLY", "companies": out}, indent=1, sort_keys=True) + "\n")
    print(json.dumps({t: [v["price_source"], v["scenarios"]["bear"]["return_10y"], v["scenarios"]["base"]["return_10y"],
                          v["scenarios"]["bull"]["return_10y"], v["lopsided_on_price"], v["sections_found"], v["ai_mentions"]] for t, v in out.items()}, indent=0))


def underwrite(t, sq, price_src, br):
    if True:
        sub, k, _ = tenk(t)
        cf = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{CMAP[t]:010d}.json"))
        text = re.sub(r"\s+", " ", textify.render(s1.load_verified(f"data/six_q/raw/sec/filings/uw1/{t}_10k.htm")))
        b0, r0, r1 = sections(text)
        n_ai, ai_bus, ai_risk = ai_info(text, b0, r0, r1)
        fy0 = sq["fy0_end"]
        q10 = s1.latest(s1.recent_filings(sub), ("10-Q",))
        # track record (as last reported; one concept per item; split-adjusted shares)
        c_rev, a_rev = s3.pick(cf, s3.REV, fy0)
        c_ocf, a_ocf = s3.pick(cf, s3.OCF, fy0)
        c_sbc, a_sbc = s3.pick(cf, s3.SBC, fy0)
        _, a_cap = s3.capex_pick(cf, fy0)
        c_gp, a_gp = s3.pick(cf, s3.GP, fy0)
        c_cg, a_cg = s3.pick(cf, s3.COGS, fy0)
        c_oi, a_oi = s3.pick(cf, s3.OPINC, fy0)
        dil = s3.annual_last(cf, "WeightedAverageNumberOfDilutedSharesOutstanding", "shares")
        ev = s3.split_events(cf)
        ends = [e for e in s1.history_ends(a_rev, fy0, 5) if e]
        hist = {}
        for e in sorted(ends):
            rv = a_rev[e]["val"]
            row = {"revenue_usd_m": round(rv / 1e6, 1)}
            if c_gp and e in a_gp:
                row["gross_margin"] = round(a_gp[e]["val"] / rv, 4)
            elif c_cg and e in a_cg:
                row["gross_margin"] = round(1 - a_cg[e]["val"] / rv, 4)
            if c_oi and e in a_oi:
                row["operating_margin"] = round(a_oi[e]["val"] / rv, 4)
            if e in a_ocf and e in a_cap and e in a_sbc:
                oc = a_ocf[e]["val"] - a_cap[e]["val"] - a_sbc[e]["val"]
                row["owner_cash_usd_m"] = round(oc / 1e6, 1)
                if e in dil:
                    sh = dil[e]["val"] * s3.adj_factor(dil[e]["filed"], ev)
                    if sh >= 100_000:
                        row["shares_m_split_adj"] = round(sh / 1e6, 2)
                        row["owner_cash_per_share"] = round(oc / sh, 4)
            hist[e[:10]] = row
        ks = sorted(hist)
        def cagr(a, b, yrs):
            return round((b / a) ** (1 / yrs) - 1, 4) if a and b and a > 0 and b > 0 and yrs > 0 else None
        yrs = (s3.d(ks[-1]) - s3.d(ks[0])).days / 365.25 if len(ks) > 1 else 0
        first, last = hist[ks[0]], hist[ks[-1]]
        track = {"years": round(yrs, 1), "revenue_cagr": cagr(first["revenue_usd_m"], last["revenue_usd_m"], yrs),
                 "owner_cash_per_share_cagr": cagr(first.get("owner_cash_per_share"), last.get("owner_cash_per_share"), yrs),
                 "share_count_cagr": cagr(first.get("shares_m_split_adj"), last.get("shares_m_split_adj"), yrs)}
        # backing visible in filings
        rpo = {}
        for fct in s1.unit_facts(cf, "RevenueRemainingPerformanceObligation", "USD"):
            if "start" not in fct and (fct["end"] not in rpo or fct["filed"] > rpo[fct["end"]][1]):
                rpo[fct["end"]] = (fct["val"], fct["filed"])
        rpo_latest = max(rpo) if rpo else None
        rpo_prev = next((e for e in sorted(rpo) if rpo_latest and 355 <= (s3.d(rpo_latest) - s3.d(e)).days <= 375), None)
        mv = sq["market_value_usd_b"] * 1e9
        buyback, _ = ttm_flow(cf, ["PaymentsForRepurchaseOfCommonStock"], fy0, q10)
        divs, _ = ttm_flow(cf, ["PaymentsOfDividends", "PaymentsOfDividendsCommonStock"], fy0, q10)
        backing = {"rpo_latest_usd_m": round(rpo[rpo_latest][0] / 1e6, 1) if rpo_latest else None, "rpo_latest_date": rpo_latest,
                   "rpo_growth": round(rpo[rpo_latest][0] / rpo[rpo_prev][0] - 1, 4) if rpo_prev else None,
                   "buybacks_ttm_usd_m": round(buyback / 1e6, 1) if buyback else None,
                   "buybacks_pct_of_market_value": round(buyback / mv, 4) if buyback else None,
                   "dividends_ttm_usd_m": round(divs / 1e6, 1) if divs else None}
        # scenarios (strict owner cash used by SQ-3)
        oc_used = sq["owner_cash_usd_m"]["strict"] * 1e6
        rng = next(r for r in br["ranges"] if r["name"] == sq["size_class"])
        dist = s1.distribution(rng, br)
        p50, _ = s1.percentile_growth(dist, 0.50)
        p25, _ = s1.percentile_growth(dist, 0.25)
        scen = {}
        for name, (kind, g, y) in SCEN.items():
            if kind == "median":
                g = (1 + p50 / 100) * 1.025 - 1
            elif kind == "upper_quartile":
                g = (1 + p25 / 100) * 1.025 - 1
            r, st = s1.solve_r(oc_used, mv, g, y) if oc_used > 0 else (None, "no owner cash")
            scen[name] = {"growth": round(g, 4), "exit_yield": y, "return_10y": round(r, 4) if r is not None else None, "status": st}
        lopsided = (scen["bear"]["return_10y"] or -1) > 0 and (scen["bull"]["return_10y"] or 0) >= 0.15
        return {"name": sub.get("name"), "group": sq["group"], "price": sq["price"], "price_source": price_src,
                  "market_value_usd_b": sq["market_value_usd_b"], "ten_k": k, "sections_found": [b0 is not None, r0 is not None],
                  "description": describe(text, b0, r0), "ai_mentions": n_ai, "ai_business_sentence": ai_bus, "ai_risk_sentence": ai_risk,
                  "history": hist, "track": track, "backing": backing,
                  "debt": sq["Q4"], "owner_cash_used_usd_m": sq["owner_cash_usd_m"], "owner_cash_basis": sq["owner_cash_basis"],
                  "cyclical": sq["cyclical"], "size_class": sq["size_class"], "scenarios": scen, "lopsided_on_price": lopsided,
                  "six_q": {"Q1": sq["Q1"], "Q2": sq["Q2"], "Q3": sq["Q3"], "Q4": sq["Q4"]["label"], "Q6": sq["Q6"]},
                  "concepts": {"revenue": c_rev, "ocf": c_ocf, "sbc": c_sbc, "gross": c_gp or c_cg, "opinc": c_oi}}


if __name__ == "__main__":
    {"fetch": fetch, "run": run}[sys.argv[1]]()
