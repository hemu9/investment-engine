import json, os, sys, statistics, collections, zipfile, csv, io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import in1_s1 as m
SQ = os.path.join(m.TREE, "diagnostics/six_q")
rows = json.load(open(os.path.join(m.R4, "work/in1_rows_mine.json")))
meds = {t: statistics.median([r["xs5"] for r in rows if r["T"] == t]) for t in m.U["dates"]}
for nm, k in (("G1", 1), ("G2", 2)):
    v = sorted((r["xs5"] - meds[r["T"]], r["ticker"], r["T"]) for r in rows if r["n_od"] >= k)
    print(nm, len(v), v[len(v) // 2])
# Part A: no price reasons
S = json.load(open(os.path.join(SQ, "in1/in1_screen.json")))
np_ = [r for r in S.values() if (r.get("status") or "").startswith("no ")]
print("no price:", len(np_), "with ticker today:", [(r["ticker"]) for r in np_ if r.get("ticker")])
man = json.load(open(os.path.join(SQ, "manifest_sixq.json")))
for t in [r["ticker"] for r in np_ if r.get("ticker")][:12]:
    print("  ", t, [(e["http_status"], e["local_file"][-30:]) for e in man if e["local_file"].endswith(f"prices/bt1/{t}.json")])
print("statuses:", collections.Counter((r.get("status") or "")[:30] for r in S.values()).most_common(8))
g = sum(1 for r in S.values() if r.get("status") == "included" and all(((r.get("Q1") or {}).get(b) or {}).get("label") == "Price needs common growth" for b in ("strict", "upkeep")))
print("green both", g, "errors", [r for r in S.values() if (r.get("status") or "").startswith("error")][:3])
# Part B
R = json.load(open(os.path.join(SQ, "in1/in1_recent.json")))
print(R["window"], len(R["companies"]), "2+ OD", sum(1 for r in R["companies"].values() if r["n_buyers_officer_director"] >= 2), "OD==0", sum(1 for r in R["companies"].values() if r["n_buyers_officer_director"] == 0))
# independent Part B
csv.field_size_limit(10**8)
tr = []
for q in ("2026q1", "2026q2", "2026q3"):
    z = zipfile.ZipFile(os.path.join(m.RAW, f"sec/insider/{q}_form345.zip"))
    subs = {r["ACCESSION_NUMBER"]: (int(r["ISSUERCIK"]), m.pdate(r["FILING_DATE"]), r["DOCUMENT_TYPE"], r.get("ISSUERTRADINGSYMBOL")) for r in m.rd(z, "SUBMISSION.TSV") if r["ISSUERCIK"].strip().isdigit()}
    own = collections.defaultdict(list)
    for r in m.rd(z, "REPORTINGOWNER.TSV"): own[r["ACCESSION_NUMBER"]].append((r["RPTOWNERCIK"], r["RPTOWNERNAME"], r.get("RPTOWNER_RELATIONSHIP") or "", r.get("RPTOWNER_TITLE") or ""))
    for r in m.rd(z, "NONDERIV_TRANS.TSV"):
        a = r["ACCESSION_NUMBER"]
        if a in subs and r.get("TRANS_CODE") == "P":
            tr.append({"q": q, "acc": a, "cik": subs[a][0], "filed": subs[a][1], "form": subs[a][2], "sym": subs[a][3], "date": m.pdate(r.get("TRANS_DATE") or ""), "sh": r.get("TRANS_SHARES"), "px": r.get("TRANS_PRICEPERSHARE"), "ad": r.get("TRANS_ACQUIRED_DISP_CD"), "own": own[a], "title": r.get("SECURITY_TITLE")})
def val(x):
    try: return float(x["sh"]) * float(x["px"])
    except Exception: return 0.0
mine = collections.defaultdict(lambda: {"v": 0.0, "n": 0, "dup": 0, "seen": set(), "forms": collections.Counter()})
for x in tr:
    if x["q"] != "2026q1" and str(x["cik"]) in R["companies"] and x["date"] and x["date"] >= "2026-07-01":
        b = mine[x["cik"]]; key = (tuple(sorted(o[0] for o in x["own"])), x["date"], x["sh"], x["px"])
        if key in b["seen"]: b["dup"] += 1
        b["seen"].add(key); b["v"] += val(x); b["n"] += 1; b["forms"][x["form"]] += 1
bad = 0
for c, r in R["companies"].items():
    b = mine[int(c)]
    if abs(b["v"] - r["value_usd"]) > 1 or b["n"] != r["n_trades"]: bad += 1; print("MISMATCH", c, r["ticker"], b["v"], r["value_usd"])
    if b["dup"] or b["forms"].get("4/A"): print("  dup/amend:", r["ticker"], "dups", b["dup"], dict(b["forms"]), "value", r["value_usd"])
print("Part B mismatches", bad)
print("max trade date in 2026q3:", max(x["date"] for x in tr if x["q"] == "2026q3" and x["date"]), "future-dated:", [(x["sym"], x["date"], x["filed"]) for x in tr if x["date"] and x["filed"] and x["date"] > x["filed"]][:5])
# zero-value and odd securities in Part B
for x in tr:
    if x["q"] != "2026q1" and str(x["cik"]) in R["companies"] and x["date"] and x["date"] >= "2026-07-01":
        t = (x["title"] or "").upper()
        if val(x) == 0 or not any(w in t for w in ("COMMON", "ORDINARY", "CLASS A", "SHARES", "UNITS")): print("  odd:", x["sym"], x["date"], x["title"], x["sh"], x["px"], [o[2] for o in x["own"]])
# TTD claim
for x in tr:
    if x["sym"] and x["sym"].upper() == "TTD": print("TTD", x["q"], x["date"], x["filed"], x["sh"], x["px"], round(val(x) / 1e6, 1), [(o[1], o[2], o[3]) for o in x["own"]])
ch = m.chart("TTD")
print("TTD last", ch["rows"][-2:] if ch else None)
for c, r in sorted(R["companies"].items(), key=lambda kv: -kv[1]["value_usd"])[:8]: print(r["ticker"], r["name"], r["value_usd"], r["n_buyers_officer_director"], {k: (v["relationship"], v["value"]) for k, v in list(r["buyers"].items())[:3]}, r["forms4_after_2026_09_30"])
print("ticker None:", [(r["name"]) for r in R["companies"].values() if not r["ticker"]])
