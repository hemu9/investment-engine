"""IN-1 (IN1_PLAN.md).

    python3 -I diagnostics/six_q/in1/in1.py screen     Part A -> in1_screen.json (no new data)
    python3 -I diagnostics/six_q/in1/in1.py recent     Part B -> in1_recent.json (data on disk)
    python3 -I diagnostics/six_q/in1/in1.py fetch      Part C data sets 2016q4-2021q3
    python3 -I diagnostics/six_q/in1/in1.py test       Part C -> in1_test.json
"""

import csv
import datetime as dt
import io
import json
import re
import statistics
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "uw1"), str(SQ / "bt1"), str(SQ / "bk1"), str(SQ / "cl1")]
import sixq as s1  # noqa: E402
import sixq4 as s4  # noqa: E402
import sixq_fetch as f  # noqa: E402
import bt1  # noqa: E402
import bk1  # noqa: E402

f.CAPS.update({"sec": 2400, "yahoo": 1300})
RUN = dt.date(2026, 11, 10)
csv.field_size_limit(10**8)


# ------------------------------------------------------------------ Part A
def screen():
    U = json.loads((SQ / "bt1" / "bt1_universe.json").read_text())
    tk = bt1.tickers()
    br = s1.base_rates()
    cpi = s1.bls_deflator(s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_2015.json"), s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_latest.json"))
    out = {}
    for cik in U["union"]:
        t = tk.get(cik)
        lf = f"data/six_q/raw/prices/bt1/{(t or '').replace('/', '_')}.json"
        if not t or not s1.has_file(lf):
            out[str(cik)] = {"cik": cik, "ticker": t, "status": "no price"}
            continue
        chart = json.loads(s1.load_verified(lf))
        price = s4.price_for_run(chart, s1.fetched_at(lf), RUN)
        if not price or not str(price[0]).startswith("2026-11-10"):
            out[str(cik)] = {"cik": cik, "ticker": t, "status": f"no 2026-11-10 price ({price and price[0]})"}
            continue
        sub = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{cik:010d}.json"))
        cf = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"))
        try:
            r = s4.compute4(t, sub, cf, price, cpi["deflator_to_2015"], br, RUN)
        except Exception as exc:  # reported, not hidden
            r = {"ticker": t, "status": f"error {type(exc).__name__}: {exc}"}
        r["cik"], r["ticker"] = cik, t
        out[str(cik)] = r
    (HERE / "in1_screen.json").write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    from collections import Counter
    c = Counter((r.get("status") or "")[:40] for r in out.values())
    g = sum(1 for r in out.values() if r.get("status") == "included" and all(((r.get("Q1") or {}).get(b) or {}).get("label") == "Price needs common growth" for b in ("strict", "upkeep")))
    print(len(out), c.most_common(6), "green both:", g)


# ------------------------------------------------------------------ insider helpers
def load_trades(zips):
    """Open-market (P/S) non-derivative trades with owner roles, from data-set zips on disk."""
    trades = []
    for q, lf in zips:
        z = zipfile.ZipFile(io.BytesIO(s1.load_verified(lf)))
        subs = {}
        for r in bk1.tsv(z, "SUBMISSION.TSV"):
            try:
                subs[r["ACCESSION_NUMBER"]] = (int(r["ISSUERCIK"]), bk1.iso(r["FILING_DATE"]))
            except ValueError:
                pass
        owners = {}
        for r in bk1.tsv(z, "REPORTINGOWNER.TSV"):
            owners.setdefault(r["ACCESSION_NUMBER"], []).append((r.get("RPTOWNERCIK"), r.get("RPTOWNERNAME"), r.get("RPTOWNER_RELATIONSHIP") or "", r.get("RPTOWNER_TITLE") or ""))
        for r in bk1.tsv(z, "NONDERIV_TRANS.TSV"):
            a = r["ACCESSION_NUMBER"]
            if a in subs and r.get("TRANS_CODE") == "P":
                sh, px = bk1.num(r.get("TRANS_SHARES")), bk1.num(r.get("TRANS_PRICEPERSHARE"))
                trades.append({"cik": subs[a][0], "filed": subs[a][1], "date": bk1.iso(r.get("TRANS_DATE")), "value": sh * px if sh and px else 0.0,
                               "owners": owners.get(a, []), "q": q})
    return trades


def insider_role(owner):
    rel = owner[2]
    return ("Officer" in rel or "Director" in rel), owner[3]


# ------------------------------------------------------------------ Part B
def recent():
    U = json.loads((SQ / "bt1" / "bt1_universe.json").read_text())
    ciks = set(U["union"])
    import uw1
    for path in (SQ / "sixq3_output.json", SQ / "bs1" / "bs1_sq3.json"):
        o = json.loads(path.read_text()); o = o.get("companies", o)
        ciks |= {uw1.CMAP[t] for t in o if t in uw1.CMAP}
    ciks |= {uw1.CMAP["TTAN"], uw1.CMAP["CHKP"]}
    zips = [(q, f"data/six_q/raw/sec/insider/{q}_form345.zip") for q in ("2026q2", "2026q3")]
    tr = [x for x in load_trades(zips) if x["cik"] in ciks and x["date"] and x["date"] >= "2026-07-01"]
    by = {}
    for x in tr:
        b = by.setdefault(x["cik"], {"value": 0.0, "n": 0, "buyers": {}, "latest": ""})
        b["value"] += x["value"]; b["n"] += 1; b["latest"] = max(b["latest"], x["date"])
        for o in x["owners"]:
            p = b["buyers"].setdefault(o[1], {"relationship": o[2], "title": o[3], "value": 0.0})
            p["value"] += x["value"]
    tk = bt1.tickers()
    inv = {v: k for k, v in uw1.CMAP.items()}
    out = {}
    for cik, b in by.items():
        sub = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{cik:010d}.json"))
        r = sub["filings"]["recent"]
        out[str(cik)] = {"cik": cik, "ticker": tk.get(cik) or inv.get(cik), "name": sub.get("name"), "value_usd": round(b["value"]), "n_trades": b["n"],
                         "n_buyers_officer_director": sum(1 for p in b["buyers"].values() if "Officer" in p["relationship"] or "Director" in p["relationship"]),
                         "buyers": {k: {**v, "value": round(v["value"])} for k, v in b["buyers"].items()}, "latest": b["latest"],
                         "forms4_after_2026_09_30": sum(1 for i, fm in enumerate(r["form"]) if fm == "4" and r["filingDate"][i] > "2026-09-30")}
    (HERE / "in1_recent.json").write_text(json.dumps({"window": "trades dated 2026-07-01 or later, in Forms 4 filed to 2026-09-30", "companies": out}, indent=1, sort_keys=True) + "\n")
    print(len(out), "companies with open-market insider buying since 2026-07-01")


# ------------------------------------------------------------------ Part C
QUARTERS = [(y, q) for y in range(2016, 2022) for q in (1, 2, 3, 4) if (y, q) >= (2016, 4) and (y, q) <= (2021, 3)]


def fetch():
    exc = f._excluded_ciks()
    page = s1.load_verified("data/six_q/raw/sec/insider/insider_page.html").decode("utf-8", "replace")
    links = dict((q, u) for u, q in re.findall(r'href="([^"]*?(\d{4}q[1-4])_form345\.zip)"', page))
    for y, q in QUARTERS:
        key = f"{y}q{q}"
        u = links.get(key) or f"/files/structureddata/data/form-345-data-sets/{key}_form345.zip"
        url = ("https://www.sec.gov" + u) if u.startswith("/") else u
        lf = f"sec/insider/{key}_form345.zip"
        if not s1.has_file(f"data/six_q/raw/{lf}"):
            f._get("sec", url, lf, f"Form 3/4/5 data set {key} (IN-1)", f.SEC_UA, exc)


def test():
    U = json.loads((SQ / "bt1" / "bt1_universe.json").read_text())
    tk = bt1.tickers()
    spx = bt1.chart("SP500TR")
    zips = [(f"{y}q{q}", f"data/six_q/raw/sec/insider/{y}q{q}_form345.zip") for y, q in QUARTERS if s1.has_file(f"data/six_q/raw/sec/insider/{y}q{q}_form345.zip")]
    trades = load_trades(zips)
    by_cik = {}
    for x in trades:
        by_cik.setdefault(x["cik"], []).append(x)
    rows = []
    for t, members in U["dates"].items():
        T = dt.date.fromisoformat(t)
        lo = (T - dt.timedelta(days=365)).isoformat()
        for cik, _, _ in members:
            sym = tk.get(cik)
            try:
                ch = bt1.chart(sym) if sym else None
            except (KeyError, IndexError, TypeError):  # a chart with no close series is treated as no price
                ch = None
            if ch is None:
                continue
            row = next((x for x in ch["rows"] if x[0] > T), None)
            if row is None or (row[0] - T).days > 7:
                continue
            buyers = set()
            for x in by_cik.get(cik, []):
                if x["filed"] and x["filed"] <= t and x["date"] and lo <= x["date"] <= t:
                    for o in x["owners"]:
                        od, _ = insider_role(o)
                        if od:
                            buyers.add(o[1])
            o5, w5 = bt1.window_return(ch, row[0], 5)
            b5, _ = bt1.window_return(spx, row[0], 5)
            o3, _ = bt1.window_return(ch, row[0], 3)
            b3, _ = bt1.window_return(spx, row[0], 3)
            rows.append({"T": t, "cik": cik, "ticker": sym, "n_buyers": len(buyers), "xs5": None if o5 is None or b5 is None else o5 - b5,
                         "xs3": None if o3 is None or b3 is None else o3 - b3, "why5": w5})
    meds = {t: statistics.median([x["xs5"] for x in rows if x["T"] == t and x["xs5"] is not None]) for t in U["dates"]}

    def summ(sel):
        xs = sorted(x["xs5"] for x in sel if x["xs5"] is not None)
        return {"n": len(sel), "median_xs5": statistics.median(xs) if xs else None, "beat": (sum(v > 0 for v in xs) / len(xs)) if xs else None,
                "median_xs3": statistics.median([x["xs3"] for x in sel if x["xs3"] is not None]) if sel else None}

    def once(sel):
        seen, out = set(), []
        for x in sorted(sel, key=lambda x: x["T"]):
            if x["cik"] not in seen:
                seen.add(x["cik"]); out.append(x)
        return out

    def dem(sel):
        v = [x["xs5"] - meds[x["T"]] for x in sel if x["xs5"] is not None]
        return statistics.median(v) if v else None
    G = {"G1_any_officer_director_buy": lambda x: x["n_buyers"] >= 1, "G2_two_plus_buyers": lambda x: x["n_buyers"] >= 2}
    g0 = [x for x in rows if x["n_buyers"] == 0]
    rep = {}
    for g, fn in G.items():
        ins = [x for x in rows if fn(x)]
        rep[g] = {"pooled": (summ(ins), summ(g0)), "once": (summ(once(ins)), summ(once(g0))),
                  "without_2018": (summ([x for x in ins if x["T"] != "2018-11-09"]), summ([x for x in g0 if x["T"] != "2018-11-09"])),
                  "demeaned": (dem(ins), dem(g0)),
                  "by_date": {t: (summ([x for x in ins if x["T"] == t]), summ([x for x in g0 if x["T"] == t])) for t in U["dates"]}}
    (HERE / "in1_test.json").write_text(json.dumps({"plan": "IN1_PLAN.md Part C", "data_sets": [q for q, _ in zips], "rows": rows, "report": rep}, indent=1, default=str) + "\n")
    pc = lambda v: "—" if v is None else f"{v:+.1%}"  # noqa: E731
    for g, r in rep.items():
        print(g, "| pooled", pc(r["pooled"][0]["median_xs5"]), f"(n={r['pooled'][0]['n']})", "vs", pc(r["pooled"][1]["median_xs5"]), f"(n={r['pooled'][1]['n']})",
              "| once", pc(r["once"][0]["median_xs5"]), "vs", pc(r["once"][1]["median_xs5"]), "| no2018", pc(r["without_2018"][0]["median_xs5"]), "vs", pc(r["without_2018"][1]["median_xs5"]),
              "| demeaned", pc(r["demeaned"][0]), "vs", pc(r["demeaned"][1]), "| beat", pc(r["pooled"][0]["beat"]), "vs", pc(r["pooled"][1]["beat"]))
        for t, (a, b) in r["by_date"].items():
            print("    ", t, pc(a["median_xs5"]), f"(n={a['n']})", "vs", pc(b["median_xs5"]), f"(n={b['n']})")


if __name__ == "__main__":
    {"screen": screen, "recent": recent, "fetch": fetch, "test": test}[sys.argv[1]]()
