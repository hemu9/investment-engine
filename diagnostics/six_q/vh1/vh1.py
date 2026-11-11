"""VH-1 (VH1_PLAN.md): price ÷ spare cash per share at each 10-K filing date vs today, for the 13 candidates.

    python3 -I diagnostics/six_q/vh1/vh1.py fetch
    python3 -I diagnostics/six_q/vh1/vh1.py run    -> vh1_output.json
"""

import datetime as dt
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "uw1"), str(SQ / "cand"), str(SQ / "bs1")]
import sixq as s1  # noqa: E402
import sixq_fetch as f  # noqa: E402
import uw1  # noqa: E402
import cand_page  # noqa: E402

f.CAPS.update({"yahoo": 350})


def histories():
    u = json.loads((SQ / "uw1" / "uw1_output.json").read_text())["companies"]
    b = json.loads((SQ / "bs1" / "bs1_output.json").read_text())["companies"]
    C, _ = cand_page.load()
    return {t: (u.get(t) or b[t]) for t in C}, C


def fetch():
    H, _ = histories()
    exc = f._excluded_ciks()
    p1 = int(dt.datetime(2019, 1, 1, tzinfo=dt.timezone.utc).timestamp())
    p2 = int(dt.datetime.now(dt.timezone.utc).timestamp())
    for t in sorted(H):
        if not s1.has_file(f"data/six_q/raw/prices/vh1/{t}.json"):
            f._get("yahoo", f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1={p1}&period2={p2}&interval=1d",
                   f"prices/vh1/{t}.json", f"price {t} since 2019 (VH-1)", f.YAHOO_UA, exc)


def closes(t):
    ch = json.loads(s1.load_verified(f"data/six_q/raw/prices/vh1/{t}.json"))["chart"]["result"][0]
    ts, c = ch["timestamp"], ch["indicators"]["quote"][0]["close"]
    return [(dt.datetime.fromtimestamp(a, s1.NY).date().isoformat(), b) for a, b in zip(ts, c) if b is not None]


def filed_date(t, fy_end, concept):
    g = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{uw1.CMAP[t]:010d}.json"))["facts"]["us-gaap"]
    xs = [x for x in g.get(concept, {}).get("units", {}).get("USD", []) if x["end"] == fy_end and x.get("form", "").startswith("10-K") and x.get("start")
          and 350 <= (dt.date.fromisoformat(fy_end) - dt.date.fromisoformat(x["start"])).days <= 380]
    return min((x["filed"] for x in xs), default=None)


def run():
    H, C = histories()
    rc = json.loads((SQ / "cand" / "recheck_survivors.json").read_text())["companies"]
    out = {}
    for t in sorted(H):
        r = H[t]
        cl = closes(t)
        rows = []
        for fy_end, h in sorted(r["history"].items()):
            fd = filed_date(t, fy_end, r["concepts"]["ocf"])
            ocps = h.get("owner_cash_per_share")
            if not fd or fd < cl[0][0]:
                continue
            px = next(((d, p) for d, p in cl if d >= fd), None)
            if not px:
                continue
            rows.append({"fy_end": fy_end, "filed": fd, "price_date": px[0], "price": round(px[1], 2), "owner_cash_per_share": ocps,
                         "multiple": round(px[1] / ocps, 1) if ocps and ocps > 0 else None})
        today = C[t]["mv_b"] * 1e3 / C[t]["uw2"]["owner_cash_used_usd_m"] if C[t]["uw2"]["owner_cash_used_usd_m"] > 0 else None
        past = [x["multiple"] for x in rows if x["multiple"]]
        rec = {"years": rows, "today_multiple": round(today, 1) if today else None,
               "past_low": min(past) if past else None, "past_median": round(statistics.median(past), 1) if past else None, "past_high": max(past) if past else None,
               "n_past": len(past)}
        if t in rc and C[t].get("stale"):
            rec["today_multiple_12m_recheck"] = round(C[t]["mv_b"] * 1e3 / rc[t]["owner_cash_m_recheck"], 1)
        out[t] = rec
        print(t, "today", rec["today_multiple"], "| past", [(x["fy_end"][:4], x["multiple"]) for x in rows], rec.get("today_multiple_12m_recheck", ""))
    (HERE / "vh1_output.json").write_text(json.dumps({"plan": "VH1_PLAN.md", "influence": "SHADOW_ONLY (descriptive)", "companies": out}, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    {"fetch": fetch, "run": run}[sys.argv[1]]()
