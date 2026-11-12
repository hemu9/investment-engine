"""Reviewer's independent recomputation of IN-1 Part C. Reads raw data only."""
import csv, io, json, zipfile, datetime as dt, statistics, sys, pickle, os
from zoneinfo import ZoneInfo
R4 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TREE = os.path.join(R4, "tree")
RAW = os.path.join(TREE, "data/six_q/raw")
NY = ZoneInfo("America/New_York")
csv.field_size_limit(10**8)
U = json.load(open(os.path.join(TREE, "diagnostics/six_q/bt1/bt1_universe.json")))
ct = json.load(open(os.path.join(RAW, "sec/company_tickers.json")))
tk = {}
for v in ct.values():
    tk.setdefault(int(v["cik_str"]), v["ticker"].upper())
END = dt.date(2026, 11, 10)

def pdate(x):
    try: return dt.datetime.strptime(x.strip(), "%d-%b-%Y").date().isoformat()
    except Exception: return None

def rd(z, name):
    n = next(x for x in z.namelist() if x.upper().endswith(name))
    return csv.DictReader(io.TextIOWrapper(z.open(n), encoding="utf-8", errors="replace"), delimiter="\t")

def load_trades():
    cache = os.path.join(R4, "work/trades.pkl")
    if os.path.exists(cache):
        return pickle.load(open(cache, "rb"))
    union = set(U["union"])
    out = []
    qs = [f"{y}q{q}" for y in range(2016, 2022) for q in (1, 2, 3, 4) if (2016, 4) <= (y, q) <= (2021, 3)]
    for q in qs:
        z = zipfile.ZipFile(os.path.join(RAW, f"sec/insider/{q}_form345.zip"))
        subs = {}
        for r in rd(z, "SUBMISSION.TSV"):
            try: ic = int(r["ISSUERCIK"])
            except Exception: continue
            if ic in union:
                subs[r["ACCESSION_NUMBER"]] = (ic, pdate(r["FILING_DATE"]), r.get("DOCUMENT_TYPE"), r.get("ISSUERTRADINGSYMBOL"))
        own = {}
        for r in rd(z, "REPORTINGOWNER.TSV"):
            if r["ACCESSION_NUMBER"] in subs:
                own.setdefault(r["ACCESSION_NUMBER"], []).append((r.get("RPTOWNERCIK"), r.get("RPTOWNERNAME"), r.get("RPTOWNER_RELATIONSHIP") or "", r.get("RPTOWNER_TITLE") or ""))
        for r in rd(z, "NONDERIV_TRANS.TSV"):
            a = r["ACCESSION_NUMBER"]
            if a in subs and r.get("TRANS_CODE") == "P":
                out.append({"acc": a, "cik": subs[a][0], "filed": subs[a][1], "form": subs[a][2], "sym": subs[a][3], "date": pdate(r.get("TRANS_DATE") or ""),
                            "shares": r.get("TRANS_SHARES"), "px": r.get("TRANS_PRICEPERSHARE"), "ad": r.get("TRANS_ACQUIRED_DISP_CD"),
                            "title": r.get("SECURITY_TITLE"), "owners": own.get(a, []), "q": q})
    pickle.dump(out, open(cache, "wb"))
    return out

_ch = {}
def chart(sym):
    if sym in _ch: return _ch[sym]
    p = os.path.join(RAW, "prices/bt1", sym.replace("/", "_") + ".json")
    res = None
    if os.path.exists(p):
        try:
            r = json.load(open(p))["chart"]["result"][0]
            ts = r.get("timestamp") or []
            q = r["indicators"]["quote"][0]["close"]
            adj = (r["indicators"].get("adjclose") or [{}])[0].get("adjclose") or q
            res = [(dt.datetime.fromtimestamp(a, NY).date(), c, ac) for a, c, ac in zip(ts, q, adj) if c is not None and ac is not None]
            res = {"rows": res, "meta": r.get("meta", {})}
        except Exception as e:
            res = None
    _ch[sym] = res
    return res

def wret(ch, start, years):
    end = min(dt.date(start.year + years, start.month, min(start.day, 28)), END)
    a = next((x for x in ch["rows"] if x[0] >= start), None)
    b = [x for x in ch["rows"] if x[0] <= end]
    if a is None or not b: return None
    b = b[-1]
    if (end - b[0]).days > 10: return None
    return b[2] / a[2] - 1

def build():
    trades = load_trades()
    by = {}
    for x in trades: by.setdefault(x["cik"], []).append(x)
    spx = chart("SP500TR")
    rows = []
    for t, members in U["dates"].items():
        T = dt.date.fromisoformat(t); lo = (T - dt.timedelta(days=365)).isoformat()
        for cik, _, nm in members:
            sym = tk.get(cik)
            ch = chart(sym) if sym else None
            if not ch or not ch["rows"]:
                continue
            row = next((x for x in ch["rows"] if x[0] > T), None)
            if row is None or (row[0] - T).days > 7: continue
            od, od_strict, tpo_only, od_ciks = set(), set(), set(), set()
            n_tr = 0
            for x in by.get(cik, []):
                if x["filed"] and x["filed"] <= t and x["date"] and lo <= x["date"] <= t:
                    n_tr += 1
                    for o in x["owners"]:
                        rel = o[2]
                        if "Officer" in rel or "Director" in rel:
                            od.add(o[1]); od_ciks.add(o[0])
                        else:
                            tpo_only.add(o[1])
            o5 = wret(ch, row[0], 5); b5 = wret(spx, row[0], 5)
            o3 = wret(ch, row[0], 3); b3 = wret(spx, row[0], 3)
            rows.append({"T": t, "cik": cik, "name": nm, "ticker": sym, "n_od": len(od), "n_od_cik": len(od_ciks), "n_tpo_only": len(tpo_only), "n_tr": n_tr,
                         "xs5": None if o5 is None or b5 is None else o5 - b5, "xs3": None if o3 is None or b3 is None else o3 - b3,
                         "first": ch["rows"][0][0].isoformat(), "itype": ch["meta"].get("instrumentType"), "lname": ch["meta"].get("longName")})
    return rows

if __name__ == "__main__":
    rows = build()
    json.dump(rows, open(os.path.join(R4, "work/in1_rows_mine.json"), "w"))
    med = lambda v: statistics.median(v) if v else None
    g1 = [r for r in rows if r["n_od"] >= 1]; g2 = [r for r in rows if r["n_od"] >= 2]; g0 = [r for r in rows if r["n_od"] == 0]
    for nm, g in (("G1", g1), ("G2", g2), ("G0", g0)):
        xs = [r["xs5"] for r in g if r["xs5"] is not None]
        print(nm, "n", len(g), "n_xs5", len(xs), "median xs5", med(xs), "beat", sum(v > 0 for v in xs) / len(xs), "median xs3", med([r["xs3"] for r in g if r["xs3"] is not None]))
    for t in U["dates"]:
        a = [r["xs5"] for r in g1 if r["T"] == t and r["xs5"] is not None]; b = [r["xs5"] for r in g0 if r["T"] == t and r["xs5"] is not None]
        print(t, len(a), med(a), len(b), med(b))
