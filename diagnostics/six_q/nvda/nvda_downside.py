"""NVDA_DOWNSIDE_PLAN.md: fetch the current price (one Yahoo request), compute cases D1-D4. Writes nvda_downside.json."""

import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "bt1"), str(SQ / "uw1")]
import sixq as s1  # noqa: E402
import sixq3 as s3  # noqa: E402
import sixq_fetch as f  # noqa: E402
import bt1  # noqa: E402

f.CAPS.update({"yahoo": 1300})
LF = "prices/nvda/NVDA_2026-11-13.json"


def fetch():
    if not s1.has_file(f"data/six_q/raw/{LF}"):
        f._get("yahoo", "https://query1.finance.yahoo.com/v8/finance/chart/NVDA?range=5d&interval=1d", LF, "price NVDA 5d (NVDA downside)", f.YAHOO_UA, f._excluded_ciks())


def drawdowns(rows, k=3):
    found = []
    pts = [(d, ac) for d, _, ac in rows]
    used = []
    for _ in range(k):
        best = None
        peak = None
        for i, (d, v) in enumerate(pts):
            if any(a <= i <= b for a, b in used):
                peak = None
                continue
            if peak is None or v > pts[peak][1]:
                peak = i
            dd = v / pts[peak][1] - 1
            if best is None or dd < best[0]:
                best = (dd, peak, i)
        if best is None:
            break
        dd, pi, ti = best
        rec = next((j for j in range(ti, len(pts)) if pts[j][1] >= pts[pi][1]), None)
        end = rec if rec is not None else len(pts) - 1
        used.append((pi, end))
        found.append({"fall": round(dd, 4), "peak": pts[pi][0].isoformat(), "trough": pts[ti][0].isoformat(),
                      "recovered": pts[rec][0].isoformat() if rec is not None else None,
                      "months_peak_to_trough": round((pts[ti][0] - pts[pi][0]).days / 30.44, 1),
                      "months_trough_to_recovery": round((pts[rec][0] - pts[ti][0]).days / 30.44, 1) if rec is not None else None})
    return found


def run():
    m = json.loads((HERE / "nvda_manual.json").read_text())
    oc, net, sh = m["owner_cash_ttm_usd_m"]["strict"], m["net_cash_usd_m"], m["diluted_shares_m"]
    chart = json.loads(s1.load_verified(f"data/six_q/raw/{LF}"))
    fetched = s1.fetched_at(f"data/six_q/raw/{LF}")
    ny = fetched.astimezone(s1.NY)
    is_open = ny.weekday() < 5 and (9, 30) <= (ny.hour, ny.minute) < (16, 30)
    price = s3.intraday_price(chart) if is_open else s3.completed_close(chart, fetched)
    px = price[1]
    fy = m["annual_history_split_adjusted"]
    drop23 = fy["2023-01-29"]["owner_cash_strict_usd_b"] / fy["2022-01-30"]["owner_cash_strict_usd_b"] - 1
    cases = []
    for name, ocx, mults in (("D1 business holds, market pays less", oc, (25, 20, 15)),
                             ("D2 growth stalls, margins slip (owner cash -30%)", oc * 0.7, (25, 20)),
                             (f"D3 fiscal 2023 repeat (owner cash {drop23 * 100:.0f}%)", oc * (1 + drop23), (50, 30))):
        for mu in mults:
            v = (ocx * mu + net) / sh
            cases.append({"case": name, "owner_cash_usd_b": round(ocx / 1000, 1), "multiple": mu, "value_per_share": round(v, 2), "change": round(v / px - 1, 4)})
    hist = drawdowns(bt1.chart("NVDA")["rows"])
    out = {"plan": "NVDA_DOWNSIDE_PLAN.md", "influence": "SHADOW_ONLY", "price": {"label": price[0], "value": px, "fetched_utc": fetched.isoformat(), "source": "intraday" if is_open else "completed close"},
           "today_multiple": round((px * sh - net) / oc, 1), "market_value_usd_b": round(px * sh / 1000, 1),
           "since_2026_11_10": {"vs_intraday_167_98": round(px / 167.98 - 1, 4), "vs_close_168_89": round(px / 168.89 - 1, 4)},
           "inputs": {"owner_cash_usd_m": oc, "net_cash_usd_m": net, "diluted_shares_m": sh, "fy2023_owner_cash_change": round(drop23, 4)},
           "cases": cases, "D4_largest_falls": hist}
    (HERE / "nvda_downside.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    {"fetch": fetch, "run": run}[sys.argv[1]]()
