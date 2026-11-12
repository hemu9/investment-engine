import json, os, sys, collections, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ef1_s1 as m, ef1_s2 as e
from zoneinfo import ZoneInfo
NY = ZoneInfo("America/New_York")
S, EXC, coll = e.theirs()
R = m.records(); idx = m.name_index(R)
allf = ["IVV", "RSP", "QQQM", "IWM", "VTV", "USMV", "SMH", "IGV", "CIBR", "SKYY", "GRID", "PAVE", "SRVR", "XLU", "URA", "COPX"]
print("== any holding their matcher assigns to a different CIK than mine, or odd security types among matched")
for t in allf:
    o = e.run_theirs(t, S, EXC); mine = m.look(t, R, idx)
    for (h, s, info), (h2, s2, info2) in zip(o["det"], mine["detail"]):
        if s in ("covered", "noteval", "fin") and info and info2 and isinstance(info2, tuple) and info2[0] is not None and info[0] is not None and int(info[0]) != info2[0]:
            print("  ", t, round(h["w"] * 100, 3), h["name"], "theirs:", info, "mine:", info2[:2])
        if s == "covered":
            ti = (h["title"] or "").upper()
            if h["country"] not in ("US", None) or any(w in ti for w in ("PFD", "PREF", "RIGHT", "WARRANT", "CVR", "NOTE", "DEPOSIT")):
                print("   check:", t, round(h["w"] * 100, 3), h["name"], "|", h["title"], h["country"], "->", info[1:3])
print("== sensitivities")
def y(yl, drop=()):
    yl = [x for x in yl if x[3] not in drop]; w = sum(x[0] for x in yl); return sum(x[0] * x[1] for x in yl) / w
for t in ("IVV", "RSP", "VTV", "QQQM"):
    o = e.run_theirs(t, S, EXC); yl = o["yl"]
    a = y(yl); b = y(yl, ("SREA",)); c = y(yl, ("AMZN", "GOOGL", "META", "ORCL")); 
    med = sorted(x[1] for x in yl)[len(yl) // 2]
    eqw = sum(x[1] for x in {x[3]: x for x in yl}.values()) / len({x[3] for x in yl})
    print(t, "n covered", len(yl), "yield", round(a, 4), f"({1/a:.1f}x)", "| ex-SREA", round(b, 4), f"({1/b:.1f}x)", "| ex AMZN/GOOGL/META/ORCL", round(c, 4), f"({1/c:.1f}x)", "| median holding yield", round(med, 4), "| equal-weight of covered", round(eqw, 4), f"({1/eqw:.1f}x)")
# Part A wrong securities
Sx = json.load(open(os.path.join(m.SQ, "in1/in1_screen.json")))
for tk in ("SREA", "TVE", "CHSCP", "ATH-PA", "ACGLN", "AIZN", "PREJF", "NGL-PC", "CTA-PB", "BRK-B", "FWONA", "LBTYA", "ABBNY"):
    for r in Sx.values():
        if r.get("ticker") == tk: print("  PartA", tk, r.get("name"), r.get("status"), r.get("market_value_usd_b"), (r.get("price") or {}).get("close"), r.get("shares_m"), (r.get("owner_cash_usd_m") or {}).get("strict"), ((r.get("Q1") or {}).get("strict") or {}).get("label"))
# resets
for t in ("IVV", "RSP", "VTV", "USMV", "QQQM", "IWM", "SMH", "URA"):
    ch = json.load(open(os.path.join(m.RAW, f"prices/ef1/{t}.json")))["chart"]["result"][0]
    rows = [(dt.datetime.fromtimestamp(a, NY).date(), c) for a, c in zip(ch["timestamp"], ch["indicators"]["quote"][0]["close"]) if c is not None]
    rows = [r for r in rows if r[0] <= dt.date(2026, 11, 10)]
    hi = max(rows, key=lambda r: r[1]); sp = (ch.get("events") or {}).get("splits")
    print(t, "first", rows[0][0], "last", rows[-1], "high", hi, "below", round(1 - rows[-1][1] / hi[1], 4), "splits", sp, "n", len(rows))
