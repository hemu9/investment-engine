"""Replicate ef1.py's matcher exactly (copied norm/STOP and insertion order), compare per holding with my CIK-keyed matcher."""
import json, os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ef1_s1 as m
SQ, RAW = m.SQ, m.RAW
STOP = {"INC", "INCORPORATED", "CORP", "CORPORATION", "CO", "COMPANY", "LTD", "LIMITED", "PLC", "LLC", "LP", "LLP", "NV", "SA", "AG", "SE",
        "HOLDINGS", "HOLDING", "GROUP", "THE", "CLASS", "A", "B", "C", "DE", "NEW", "CL", "SHS", "ORD", "COM"}
def norm(n):
    n = re.sub(r"[^A-Z0-9 ]", " ", (n or "").upper().replace("&", " AND "))
    return " ".join(w for w in n.split() if w not in STOP)
def subname(c):
    p = os.path.join(RAW, f"sec/submissions/CIK{int(c):010d}.json")
    return json.load(open(p)).get("name") if os.path.exists(p) else None
def theirs():
    S = {}; coll = collections.defaultdict(list)
    def add(r, src, w=None):
        nm = r.get("name") or (subname(r["cik"]) if r.get("cik") else None)
        if nm:
            k = norm(nm); coll[k].append((src, r.get("ticker"), r.get("cik"), nm, r.get("status"))); S[k] = (r, w, src, nm)
    sq4 = json.load(open(os.path.join(SQ, "sq4_output.json")))["companies"]
    uw4 = {k.split(":")[1]: v for k, v in json.load(open(os.path.join(SQ, "sq4_uw.json")))["companies"].items()}
    for k, r in sq4.items():
        t = k.split(":")[1]; r = dict(r); r.setdefault("cik", m.T2C.get(t)); add(r, "SQ-4", uw4.get(t))
    for r in json.load(open(os.path.join(SQ, "in1/in1_screen.json"))).values(): add(r, "IN-1 A", uw4.get(r.get("ticker")))
    cl = json.load(open(os.path.join(SQ, "cl1/cl1_sq.json"))); clw = json.load(open(os.path.join(SQ, "cl1/cl1_uw.json")))["companies"]
    for t, r in cl.items():
        r = dict(r); r.setdefault("cik", m.T2C.get(t)); add(r, "CL-1", clw.get(t))
    ck = json.load(open(os.path.join(SQ, "ck1/ck1_output.json"))); add({**ck["sq"], "cik": 1015922}, "CK-1", ck["uw"])
    ct = json.load(open(os.path.join(RAW, "sec/company_tickers.json")))
    title = {v["ticker"].upper(): v["title"] for v in ct.values()}
    u = json.load(open(os.path.join(SQ, "universe.json")))["excluded_before_any_fetch"]
    ex = {t: k for k, v in u.items() for t in v["tickers"]}
    EXC = {norm(title[t]): (t, ex[t]) for t in ex if t in title}
    return S, EXC, coll
def run_theirs(t, S, EXC):
    H, date, na = m.holdings(t); eq = [h for h in H if h["cat"] == "EC"]
    b = collections.Counter(); yl = []; det = []; lop = 0.0; uw_w = 0.0
    for h in eq:
        k = norm(h["name"])
        if k in EXC: b["excluded"] += h["w"]; det.append((h, "excluded", EXC[k])); continue
        hit = S.get(k)
        if not hit: b["unmatched"] += h["w"]; det.append((h, "unmatched", None)); continue
        r, w, src, nm = hit; st = r.get("status") or ""
        if st == "included":
            b["covered"] += h["w"]; oc, mv = (r.get("owner_cash_usd_m") or {}).get("strict"), r.get("market_value_usd_b")
            if oc is not None and mv: yl.append((h["w"], oc / (mv * 1000), h["name"], r.get("ticker")))
            if w: uw_w += h["w"]
            if w and w.get("lopsided_on_price"): lop += h["w"]
            det.append((h, "covered", (r.get("cik"), r.get("ticker"), nm, src)))
        elif "REIT or financial" in st: b["fin"] += h["w"]; det.append((h, "fin", (r.get("cik"), r.get("ticker"), nm, src)))
        else: b["noteval"] += h["w"]; det.append((h, "noteval", (r.get("cik"), r.get("ticker"), nm, src)))
    yw = sum(x[0] for x in yl); y = sum(x[0] * x[1] for x in yl) / yw if yw else None
    return {"buckets": dict(b), "yield": y, "det": det, "yl": yl, "lop": lop, "uw_w": uw_w, "date": date}
if __name__ == "__main__":
    S, EXC, coll = theirs()
    out = json.load(open(os.path.join(SQ, "ef1/ef1_output.json")))["funds"]
    print("EXC keys:", EXC)
    print("name-key collisions among screened records (different CIKs):")
    for k, v in coll.items():
        if len({x[2] for x in v}) > 1: print("   ", k, v)
    R = m.records(); idx = m.name_index(R)
    allf = ["IVV", "RSP", "QQQM", "IWM", "VTV", "USMV", "SMH", "IGV", "CIBR", "SKYY", "GRID", "PAVE", "SRVR", "XLU", "URA", "COPX"]
    for t in allf:
        o = run_theirs(t, S, EXC); mine = m.look(t, R, idx)
        bo = out[t]["buckets"]
        print(f"\n{t} {o['date']} replica cov {o['buckets'].get('covered',0):.4f} (file {bo['covered']}) excl {o['buckets'].get('excluded',0):.4f} ({bo['excluded (never researched)']}) yield {o['yield'] if o['yield'] is None else round(o['yield'],4)} (file {out[t]['lookthrough_owner_cash_yield']}) lop {o['lop']:.4f} underwritten share of covered {o['uw_w']/max(o['buckets'].get('covered',1e-9),1e-9):.2f} | mine cov {mine['buckets'].get('covered',0):.4f} yield {mine['yield'] if mine['yield'] is None else round(mine['yield'],4)}")
        # excluded breakdown
        ex = collections.Counter()
        for h, s, info in o["det"]:
            if s == "excluded": ex[info[1]] += h["w"]
        print("   excluded bucket by reason:", {k: round(v, 4) for k, v in ex.items()})
        md = {id(h): (s, info) for h, s, info in mine["detail"]}
        # compare classification per holding (holdings lists are re-read; align by index)
        diffs = []
        for (h, s, info), (h2, s2, info2) in zip(o["det"], mine["detail"]):
            assert h["name"] == h2["name"]
            s2s = "noteval" if s2.startswith("noteval") else s2
            if s != s2s: diffs.append((round(h["w"] * 100, 3), h["name"], s, "->mine", s2, info if s != "unmatched" else "", info2 if s2s != "unmatched" else ""))
            elif s == "covered" and info[0] is not None and info2[0] != int(info[0]): diffs.append((round(h["w"] * 100, 3), h["name"], "DIFFERENT COMPANY", info, info2))
        diffs.sort(reverse=True, key=lambda x: x[0])
        print("   holdings classified differently:", len(diffs), "weight", round(sum(d[0] for d in diffs), 2), "%")
        for d in diffs[:14 if t in ("IVV", "RSP") else 8]: print("     ", d)
        if t in ("IVV", "RSP", "VTV"):
            top = sorted(o["yl"], reverse=True)[:8]; print("   top covered:", [(round(w * 100, 2), tk, round(y * 100, 2)) for w, y, n, tk in top])
            neg = sorted(o["yl"], key=lambda x: x[0] * x[1])[:6]; print("   most negative contributions:", [(tk, round(w * 100, 2), round(y * 100, 2)) for w, y, n, tk in neg])
            mx = sorted(o["yl"], key=lambda x: -x[0] * x[1])[:6]; print("   largest positive contributions:", [(tk, round(w * 100, 2), round(y * 100, 2)) for w, y, n, tk in mx])
            ys = sorted(o["yl"], key=lambda x: x[1]); print("   extreme yields:", [(tk, round(y * 100, 1)) for w, y, n, tk in ys[:4] + ys[-4:]])
