"""Reviewer's independent EF-1 look-through. Own XML reader, own matcher (CIK-keyed records; names from several sources; ticker identifiers where present)."""
import json, os, re, sys, glob, xml.etree.ElementTree as ET, collections
R4 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TREE = os.path.join(R4, "tree"); SQ = os.path.join(TREE, "diagnostics/six_q"); RAW = os.path.join(TREE, "data/six_q/raw")
NS = {"n": "http://www.sec.gov/edgar/nport"}
ct = json.load(open(os.path.join(RAW, "sec/company_tickers.json")))
T2C = {v["ticker"].upper(): int(v["cik_str"]) for v in ct.values()}
C2TITLES = collections.defaultdict(set)
for v in ct.values(): C2TITLES[int(v["cik_str"])].add(v["title"])
C2TK = collections.defaultdict(set)
for v in ct.values(): C2TK[int(v["cik_str"])].add(v["ticker"].upper())

SUF = {"INC", "INCORPORATED", "CORP", "CORPORATION", "CO", "COMPANY", "COMPANIES", "COS", "LTD", "LIMITED", "PLC", "LLC", "LP", "LLP", "NV", "SA", "AG", "SE", "HOLDINGS", "HOLDING", "GROUP", "THE", "CLASS", "CL", "A", "B", "C", "COM", "SHS", "ORD", "TRUST", "AND"}
def mynorm(n):
    n = (n or "").upper()
    n = re.sub(r"/[A-Z]{2,4}/?", " ", n)          # /DE/, /NEW/, /MN
    n = n.replace("&", " AND ").replace("'", "").replace("’", "").replace(".COM", " COM")
    n = re.sub(r"[^A-Z0-9 ]", " ", n)
    return " ".join(w for w in n.split() if w not in SUF)

def records():
    """cik -> (record, uw, src) with priority CL-1/CK-1 > IN-1 A > SQ-4."""
    R = {}
    sq4 = json.load(open(os.path.join(SQ, "sq4_output.json")))["companies"]
    uw4 = {k.split(":")[1]: v for k, v in json.load(open(os.path.join(SQ, "sq4_uw.json")))["companies"].items()}
    for k, r in sq4.items():
        t = k.split(":")[1]; c = T2C.get(t)
        if c: R[c] = (r, uw4.get(t), "SQ-4")
    for r in json.load(open(os.path.join(SQ, "in1/in1_screen.json"))).values():
        R[int(r["cik"])] = (r, uw4.get(r.get("ticker")), "IN-1 A")
    cl = json.load(open(os.path.join(SQ, "cl1/cl1_sq.json"))); clw = json.load(open(os.path.join(SQ, "cl1/cl1_uw.json")))["companies"]
    for t, r in cl.items():
        c = T2C.get(t)
        if c: R[c] = (r, clw.get(t), "CL-1")
    ck = json.load(open(os.path.join(SQ, "ck1/ck1_output.json")))
    R[1015922] = (ck["sq"], ck["uw"], "CK-1")
    return R

def name_index(R):
    idx = {}
    for c, (r, w, src) in R.items():
        names = set(C2TITLES.get(c, ()))
        if r.get("name"): names.add(r["name"])
        p = os.path.join(RAW, f"sec/submissions/CIK{c:010d}.json")
        if os.path.exists(p):
            s = json.load(open(p))
            if s.get("name"): names.add(s["name"])
            for fn in s.get("formerNames") or []:
                pass  # former names deliberately not used (could map a holding to a renamed, different business)
        for nm in names:
            idx.setdefault(mynorm(nm), set()).add(c)
    return idx

EXC_T = ["MSFT", "V", "AXP", "CRM"]
def holdings(t):
    fs = sorted(glob.glob(os.path.join(RAW, f"sec/nport/{t}_*.xml")))
    root = ET.parse(fs[-1]).getroot()
    out = []
    for x in root.findall(".//n:invstOrSec", NS):
        tk = x.find("n:identifiers/n:ticker", NS)
        out.append({"name": x.findtext("n:name", namespaces=NS), "title": x.findtext("n:title", namespaces=NS), "cat": x.findtext("n:assetCat", namespaces=NS) or "",
                    "w": float(x.findtext("n:pctVal", namespaces=NS) or 0) / 100, "val": float(x.findtext("n:valUSD", namespaces=NS) or 0), "country": x.findtext("n:invCountry", namespaces=NS),
                    "ticker": tk.get("value").upper() if tk is not None else None, "cusip": x.findtext("n:cusip", namespaces=NS)})
    g = root.find(".//n:genInfo", NS)
    return out, g.findtext("n:repPdDate", namespaces=NS), float(root.findtext(".//n:fundInfo/n:netAssets", namespaces=NS))

def look(t, R, idx, verbose=False):
    H, date, na = holdings(t)
    eq = [h for h in H if h["cat"] == "EC"]
    exc_c = {T2C[x] for x in EXC_T}
    b = collections.Counter(); yl = []; detail = []
    for h in eq:
        c = None; how = None
        if h["ticker"] and h["ticker"] in T2C: c, how = T2C[h["ticker"]], "ticker"
        else:
            cs = idx.get(mynorm(h["name"]))
            if cs and len(cs) == 1: c, how = next(iter(cs)), "name"
            elif cs: how = "ambiguous"
        excn = {mynorm(x) for cc in exc_c for x in C2TITLES[cc]}
        if c in exc_c or mynorm(h["name"]) in excn:
            b["excluded"] += h["w"]; detail.append((h, "excluded", None)); continue
        if c is None or c not in R:
            b["unmatched"] += h["w"]; detail.append((h, "unmatched", how)); continue
        r = R[c][0]; st = r.get("status") or ""
        if st == "included":
            b["covered"] += h["w"]
            oc, mv = (r.get("owner_cash_usd_m") or {}).get("strict"), r.get("market_value_usd_b")
            if oc is not None and mv: yl.append((h["w"], oc / (mv * 1000), h["name"], r.get("ticker")))
            detail.append((h, "covered", (c, r.get("ticker"), how)))
        elif "REIT or financial" in st:
            b["fin"] += h["w"]; detail.append((h, "fin", None))
        else:
            b["noteval"] += h["w"]; detail.append((h, "noteval:" + st[:40], (c, r.get("ticker"))))
    yw = sum(x[0] for x in yl); y = sum(x[0] * x[1] for x in yl) / yw if yw else None
    return {"date": date, "n": len(H), "eqw": sum(h["w"] for h in eq), "buckets": dict(b), "yield": y, "p_oc": (1 / y if y and y > 0 else None), "yl": yl, "detail": detail}

if __name__ == "__main__":
    R = records(); idx = name_index(R)
    for t in sys.argv[1:] or ["IVV", "RSP"]:
        o = look(t, R, idx)
        print(t, o["date"], "n", o["n"], "eq w", round(o["eqw"], 4), {k: round(v, 4) for k, v in o["buckets"].items()}, "yield", round(o["yield"], 5), "P/OC", round(o["p_oc"], 1))
        um = sorted(((h["w"], h["name"], h["ticker"], how) for h, s, how in o["detail"] if s == "unmatched"), reverse=True)[:25]
        print("   top unmatched:", [(round(w * 100, 2), n) for w, n, _, _ in um])
        ne = sorted(((h["w"], h["name"], s) for h, s, how in o["detail"] if s.startswith("noteval")), reverse=True)[:12]
        print("   top not-evaluable:", [(round(w * 100, 2), n, s) for w, n, s in ne])
