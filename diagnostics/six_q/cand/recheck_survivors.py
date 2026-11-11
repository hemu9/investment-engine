"""Independent-code recheck of the three survivors (ADBE, GDDY, ACM): recomputes the inputs and the bear case with code that shares
nothing with sixq/sixq3/uw1 except the hash-verified file loader. It selects facts by period dates, not accession numbers, uses the
cover-page share count instead of weighted diluted shares, and has its own IRR solver. POST HOC check, no new data. Writes recheck_survivors.json.
"""

import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ)]
import sixq as s1  # noqa: E402  (load_verified only)

CIK = {"ADBE": 796343, "GDDY": 1609711, "ACM": 868857}
OCF = ["NetCashProvidedByUsedInOperatingActivities"]
CAPEX = ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"]
SBC = ["ShareBasedCompensation", "AllocatedShareBasedCompensationExpense"]


def days(a, b):
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days


def ttm(g, names):
    for c in names:
        fs = g.get(c, {}).get("units", {}).get("USD", [])
        if not fs:
            continue
        per = {}
        for x in fs:
            if x.get("start"):
                per[(x["start"], x["end"])] = x["val"]  # last write wins (later filings restate)
        fy = {k: v for k, v in per.items() if 350 <= days(*k) <= 380}
        if not fy:
            continue
        fy_k = max(fy, key=lambda k: k[1])
        ytd = {k: v for k, v in per.items() if k[0] > fy_k[0] and days(*k) < 350 and days(*k) >= 80 and k[0] == (dt.date.fromisoformat(fy_k[1]) + dt.timedelta(days=1)).isoformat()}
        if not ytd:
            return fy[fy_k], c, fy_k[1], None
        cur = max(ytd, key=lambda k: k[1])
        prior = [k for k, v in per.items() if abs(days(k[1], cur[1]) - 364) <= 10 and abs(days(*k) - days(*cur)) <= 10]
        if not prior:
            return fy[fy_k], c, fy_k[1], None
        return fy[fy_k] + per[cur] - per[prior[0]], c, fy_k[1], cur[1]
    return None, None, None, None


def irr(oc, mv, g=-0.03, y=0.07, n=10):
    def pv(r):
        return sum(oc * (1 + g) ** t / (1 + r) ** t for t in range(1, n + 1)) + oc * (1 + g) ** (n + 1) / y / (1 + r) ** n
    lo, hi = -0.5, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if pv(mid) > mv else (lo, mid)
    return (lo + hi) / 2


def main():
    sq3 = json.loads((SQ / "sixq3_output.json").read_text())["companies"]
    bs = json.loads((SQ / "bs1" / "bs1_sq3.json").read_text())
    u2 = json.loads((SQ / "uw2" / "uw2_output.json").read_text())["companies"]
    bo = json.loads((SQ / "bs1" / "bs1_output.json").read_text())["companies"]
    out = {}
    for t, cik in CIK.items():
        cf = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"))
        g = cf["facts"]["us-gaap"]
        o, oc_c, fy, cur = ttm(g, OCF)
        cx, cx_c, _, _ = ttm(g, CAPEX)
        sb, sb_c, _, _ = ttm(g, SBC)
        cover = cf["facts"]["dei"]["EntityCommonStockSharesOutstanding"]["units"]["shares"]
        last = max(x["end"] for x in cover)
        sh = sum({x["val"] for x in cover if x["end"] == last and x["accn"] == max(y["accn"] for y in cover if y["end"] == last)})
        stored = sq3.get(t) or bs[t]
        price = stored["price"]["close"]
        mv = price * sh
        own = o - cx - sb
        st_u2 = u2.get(t) or bo[t]["uw2"]
        out[t] = {"price": price, "cover_shares_m": round(sh / 1e6, 2), "cover_date": last, "mv_b_recheck": round(mv / 1e9, 2), "mv_b_stored": stored["market_value_usd_b"],
                  "ttm_window": [fy, cur], "concepts": [oc_c, cx_c, sb_c],
                  "ocf_m": round(o / 1e6, 1), "capex_m": round(cx / 1e6, 1), "sbc_m": round(sb / 1e6, 1),
                  "owner_cash_m_recheck": round(own / 1e6, 1), "owner_cash_m_stored": stored["owner_cash_usd_m"]["strict"],
                  "bear_recheck": round(irr(own, mv), 4), "bear_stored": st_u2["uw1_bear_return_10y"],
                  "bear_recheck_at_stored_mv": round(irr(own, stored["market_value_usd_b"] * 1e9), 4) if own > 0 else None,
                  "stored_basis": stored.get("basis")}
        print(t, json.dumps(out[t]))
    (HERE / "recheck_survivors.json").write_text(json.dumps({"status": "POST HOC independent-code recheck", "companies": out}, indent=1) + "\n")


if __name__ == "__main__":
    main()
