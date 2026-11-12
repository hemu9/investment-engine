"""EF-1 (EF1_PLAN.md): fund look-through via N-PORT holdings.

    python3 -I diagnostics/six_q/ef1/ef1.py fetch    SEC fund map, N-PORT filings, Yahoo charts
    python3 -I diagnostics/six_q/ef1/ef1.py run      -> ef1_output.json
"""

import datetime as dt
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "uw1"), str(SQ / "cl1"), str(SQ / "in1")]
import sixq as s1  # noqa: E402
import sixq_fetch as f  # noqa: E402

f.CAPS.update({"sec": 2400, "yahoo": 1300})
FUNDS = {"Broad baselines": ["IVV", "RSP", "QQQM", "IWM", "VTV", "USMV"],
         "Themes from this work": ["SMH", "IGV", "CIBR", "SKYY", "GRID", "PAVE", "SRVR", "XLU", "URA", "COPX"]}
ALL = [t for v in FUNDS.values() for t in v]
NS = {"n": "http://www.sec.gov/edgar/nport"}


def mf_map():
    d = json.loads(s1.load_verified("data/six_q/raw/sec/company_tickers_mf.json"))
    i = {k: n for n, k in enumerate(d["fields"])}
    return {row[i["symbol"]].upper(): {"cik": int(row[i["cik"]]), "series": row[i["seriesId"]]} for row in d["data"]}


def fetch():
    exc = f._excluded_ciks()
    if not s1.has_file("data/six_q/raw/sec/company_tickers_mf.json"):
        f._get("sec", "https://www.sec.gov/files/company_tickers_mf.json", "sec/company_tickers_mf.json", "SEC fund ticker map (EF-1)", f.SEC_UA, exc)
    M = mf_map()
    p1 = int(dt.datetime(2025, 11, 5, tzinfo=dt.timezone.utc).timestamp())
    p2 = int(dt.datetime(2026, 11, 11, 3, tzinfo=dt.timezone.utc).timestamp())
    for t in ALL:
        m = M.get(t)
        print(t, m)
        if m:
            la = f"sec/nport/{t}_list.atom"
            if not s1.has_file(f"data/six_q/raw/{la}"):
                f._get("sec", f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={m['series']}&type=NPORT-P&dateb=&owner=include&count=10&output=atom",
                       la, f"N-PORT list {t} {m['series']} (EF-1)", f.SEC_UA, exc)
            atom = s1.load_verified(f"data/six_q/raw/{la}").decode("utf-8", "replace")
            accs = re.findall(r"<accession-num(?:ber)?>([0-9-]+)</accession-num(?:ber)?>", atom) or re.findall(r"accession-number=([0-9-]+)", atom)
            if not accs:
                print("   no N-PORT accession found")
            else:
                acc = accs[0]
                lx = f"sec/nport/{t}_{acc}.xml"
                if not s1.has_file(f"data/six_q/raw/{lx}"):
                    f._get("sec", f"https://www.sec.gov/Archives/edgar/data/{m['cik']}/{acc.replace('-', '')}/primary_doc.xml", lx,
                           f"N-PORT {t} {acc} (EF-1)", f.SEC_UA, exc)
        lp = f"prices/ef1/{t}.json"
        if not s1.has_file(f"data/six_q/raw/{lp}"):
            f._get("yahoo", f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1={p1}&period2={p2}&interval=1d", lp, f"price {t} 370d (EF-1)", f.YAHOO_UA, exc)




STOP = {"INC", "INCORPORATED", "CORP", "CORPORATION", "CO", "COMPANY", "LTD", "LIMITED", "PLC", "LLC", "LP", "LLP", "NV", "SA", "AG", "SE",
        "HOLDINGS", "HOLDING", "GROUP", "THE", "CLASS", "A", "B", "C", "DE", "NEW", "CL", "SHS", "ORD", "COM"}


def norm(n):
    n = re.sub(r"[^A-Z0-9 ]", " ", (n or "").upper().replace("&", " AND "))
    return " ".join(w for w in n.split() if w not in STOP)


def screened():
    """name-key -> (record, underwriting, source); latest pass wins: CL-1/CK-1 > IN-1 Part A > SQ-4."""
    import uw1
    S, W = {}, {}
    def add(r, src, w=None):
        nm = r.get("name")
        if not nm:
            sub_p = f"data/six_q/raw/sec/submissions/CIK{int(r['cik']):010d}.json" if r.get("cik") else None
            if sub_p and s1.has_file(sub_p):
                nm = json.loads(s1.load_verified(sub_p)).get("name")
        if nm:
            S[norm(nm)] = (r, w, src)
    sq4 = json.loads((SQ / "sq4_output.json").read_text())["companies"]
    uw4 = {k.split(":")[1]: v for k, v in json.loads((SQ / "sq4_uw.json").read_text())["companies"].items()}
    for k, r in sq4.items():
        t = k.split(":")[1]
        r = dict(r); r.setdefault("cik", uw1.CMAP.get(t)); add(r, "SQ-4", uw4.get(t))
    for r in json.loads((SQ / "in1" / "in1_screen.json").read_text()).values():
        add(r, "IN-1 A", uw4.get(r.get("ticker")))
    cl = json.loads((SQ / "cl1" / "cl1_sq.json").read_text())
    clw = json.loads((SQ / "cl1" / "cl1_uw.json").read_text())["companies"]
    for t, r in cl.items():
        r = dict(r); r.setdefault("cik", uw1.CMAP.get(t)); add(r, "CL-1", clw.get(t))
    ck = json.loads((SQ / "ck1" / "ck1_output.json").read_text())
    add({**ck["sq"], "cik": 1015922}, "CK-1", ck["uw"])
    ct = json.loads(s1.load_verified("data/six_q/raw/sec/company_tickers.json"))
    title = {v["ticker"].upper(): v["title"] for v in ct.values()}
    excluded = {norm(title[t]) for t in s1.excluded() if t in title}
    return S, excluded


def chart_reset(t):
    ch = json.loads(s1.load_verified(f"data/six_q/raw/prices/ef1/{t}.json"))["chart"]["result"][0]
    rows = [(dt.datetime.fromtimestamp(a, s1.NY).date(), c) for a, c in zip(ch["timestamp"], ch["indicators"]["quote"][0]["close"]) if c is not None]
    rows = [r for r in rows if r[0] <= dt.date(2026, 11, 10)]
    m = ch.get("meta", {})
    close = rows[-1][1] if rows[-1][0] == dt.date(2026, 11, 10) else None
    if close is None and m.get("regularMarketTime"):
        mt = dt.datetime.fromtimestamp(m["regularMarketTime"], s1.NY)
        if mt.date() == dt.date(2026, 11, 10) and mt.hour >= 16:
            close = m["regularMarketPrice"]
    close = close if close is not None else rows[-1][1]
    hi = max(max(c for _, c in rows), close)
    return {"close": round(close, 2), "high": round(hi, 2), "below_high": round(1 - close / hi, 4)}


def run():
    S, EXC = screened()
    out = {}
    import glob
    for t in ALL:
        fs = sorted(glob.glob(f"data/six_q/raw/sec/nport/{t}_*.xml"))
        if not fs:
            out[t] = {"status": "no N-PORT"}
            continue
        root = ET.fromstring(s1.load_verified(fs[-1]))
        g = root.find(".//n:genInfo", NS)
        invs = root.findall(".//n:invstOrSec", NS)
        hold = []
        for x in invs:
            cat = x.findtext("n:assetCat", namespaces=NS) or ""
            pct = float(x.findtext("n:pctVal", namespaces=NS) or 0) / 100
            hold.append({"name": x.findtext("n:name", namespaces=NS), "cat": cat, "w": pct, "country": x.findtext("n:invCountry", namespaces=NS)})
        eq = [h for h in hold if h["cat"] == "EC"]
        buckets = {"covered": 0.0, "excluded (never researched)": 0.0, "financial or REIT (not screened)": 0.0, "not evaluable": 0.0, "not matched (smaller, foreign or not in our data)": 0.0}
        needs, ylds, lop_w, surv_w, matched = {}, [], 0.0, 0.0, []
        for h in eq:
            k = norm(h["name"])
            if k in EXC:
                buckets["excluded (never researched)"] += h["w"]
                continue
            hit = S.get(k)
            if not hit:
                buckets["not matched (smaller, foreign or not in our data)"] += h["w"]
                continue
            r, w, src = hit
            st = r.get("status") or ""
            if st == "included":
                buckets["covered"] += h["w"]
                lab = ((r.get("Q1") or {}).get("strict") or {}).get("label") or "?"
                needs[lab] = needs.get(lab, 0) + h["w"]
                oc, mv = (r.get("owner_cash_usd_m") or {}).get("strict"), r.get("market_value_usd_b")
                if oc is not None and mv:
                    ylds.append((h["w"], oc / (mv * 1000)))
                if w and w.get("lopsided_on_price"):
                    lop_w += h["w"]
                    u2 = w.get("uw2") or {}
                    if (u2.get("uw1_bear_return_10y") or -1) > 0 and (u2.get("S2_bear_return_from_mean3") or -1) > 0:
                        surv_w += h["w"]
                matched.append((h["name"], r.get("ticker"), src, round(h["w"], 5)))
            elif "REIT or financial" in st:
                buckets["financial or REIT (not screened)"] += h["w"]
            else:
                buckets["not evaluable"] += h["w"]
        cov = buckets["covered"]
        yw = sum(w for w, _ in ylds)
        y = sum(w * v for w, v in ylds) / yw if yw else None
        top10 = sum(sorted((h["w"] for h in hold), reverse=True)[:10])
        out[t] = {"series_name": g.findtext("n:seriesName", namespaces=NS), "holdings_date": g.findtext("n:repPdDate", namespaces=NS),
                  "n_holdings": len(hold), "equity_weight": round(sum(h["w"] for h in eq), 4), "top10_weight": round(top10, 4),
                  "buckets": {k: round(v, 4) for k, v in buckets.items()}, "needs_mix_of_covered": {k: round(v / cov, 4) for k, v in needs.items()} if cov else {},
                  "lookthrough_owner_cash_yield": None if y is None else round(y, 4), "price_to_owner_cash": None if not y or y <= 0 else round(1 / y, 1),
                  "lopsided_weight": round(lop_w, 4), "survivor_weight": round(surv_w, 4), "reset": chart_reset(t), "matched_sample": matched[:15]}
        o = out[t]
        print(f"{t:5} cov {cov:5.1%} excl {buckets['excluded (never researched)']:4.1%} fin {buckets['financial or REIT (not screened)']:4.1%} unm {buckets['not matched (smaller, foreign or not in our data)']:5.1%} "
              f"yield {('—' if y is None else f'{y:5.2%}')} P/OC {o['price_to_owner_cash']} common {o['needs_mix_of_covered'].get('Price needs common growth', 0):4.0%} lop {lop_w:4.1%} top10 {top10:4.0%} reset {o['reset']['below_high']:4.0%}")
    (HERE / "ef1_output.json").write_text(json.dumps({"plan": "EF1_PLAN.md", "influence": "SHADOW_ONLY (descriptive)", "funds": out}, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    {"fetch": fetch, "run": run}[sys.argv[1]]()
