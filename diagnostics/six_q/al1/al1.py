"""AL-1: stress test of the alert defaults (AL1_PLAN.md, frozen 544f6ee). Stored data only; no requests.

    python3 -I -B diagnostics/six_q/al1/al1.py      -> al1/al1_output.json (public figures only)

The private watchlist is read in memory; only counts and bucketed distributions leave this process. SHADOW_ONLY.
"""

import bisect
import collections
import datetime as dt
import glob
import json
import os
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
REPO = SQ.parent.parent
sys.path[:0] = [str(SQ / "bt1"), str(SQ / "wl1"), str(SQ), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402

START, END = dt.date(2018, 1, 2), dt.date(2026, 11, 10)
T3_LAST = dt.date(2025, 11, 10)
WIN = 252
N_WATCH = 14
RULES = ["R20", "R30", "R40", "W15", "D10"]
PRIVATE = Path(os.path.expanduser("~/investment-engine-private/watchlist.json"))
NAMED = {"NOW": ("2025-01-28", "fall from its 2025-01-28 high"), "NVDA": ("2026-10-06", "fall from its 2026-10-06 close"),
         "BIDU": (None, "fall from its 52-week high to its lowest close since 2019 (2026-11-17)")}
TODAY = dt.date(2026, 11, 17)


# ------------------------------------------------------------------ rules (pure; unit-tested)
def rolling_max(closes, win=WIN):
    """Highest close of the trailing `win` closes including today (monotonic deque)."""
    out, dq = [], collections.deque()
    for i, c in enumerate(closes):
        while dq and closes[dq[-1]] <= c:
            dq.pop()
        dq.append(i)
        if dq[0] <= i - win:
            dq.popleft()
        out.append(closes[dq[0]])
    return out


def fires(closes, rule, first=WIN):
    """Indices where `rule` fires (fire once, then re-arm per AL1_PLAN). Days before `first` are never eligible."""
    out = []
    if rule.startswith("R"):
        x = int(rule[1:]) / 100
        hi = rolling_max(closes)
        armed = True
        for i in range(first, len(closes)):
            if armed and closes[i] <= (1 - x) * hi[i]:
                out.append(i)
                armed = False
            elif not armed and closes[i] >= (1 - x / 2) * hi[i]:
                armed = True
        return out
    lag, cut = (5, 0.85) if rule == "W15" else (1, 0.90)
    last = -10 ** 9
    for i in range(max(first, lag), len(closes)):
        if i - last >= 20 and closes[i] <= cut * closes[i - lag]:
            out.append(i)
            last = i
    return out


def fwd_min_ratio(closes, win=WIN):
    """For each day with `win` later closes: min(close[i+1..i+win]) / close[i] (sliding-window minimum)."""
    n, out, dq = len(closes), [], collections.deque()
    # min over (i, i+win] computed right to left
    mins = [None] * n
    for j in range(n - 1, -1, -1):
        # window for day j is j+1 .. j+win
        k = j + 1
        if k < n:
            while dq and closes[dq[-1]] >= closes[k]:
                dq.pop()
            dq.append(k)
        while dq and dq[0] > j + win:
            dq.popleft()
        if j + win < n and dq:
            mins[j] = closes[dq[0]]
    for j in range(n):
        out.append(mins[j] / closes[j] if mins[j] is not None else None)
    return out


def bucket(x, edges=(0.25, 0.5, 0.75)):
    labels = ["<25%", "25-50%", "50-75%", ">=75%"]
    return labels[bisect.bisect_right(list(edges), x)]


# ------------------------------------------------------------------ data
def load(path):
    if not s1.has_file(path):  # as bt1.chart: only files with a successful manifest entry
        return None
    try:
        r = json.loads(s1.load_verified(path))["chart"]["result"][0]
        ts = r.get("timestamp") or []
        q = r["indicators"]["quote"][0]["close"]
        adj = (r["indicators"].get("adjclose") or [{}])[0].get("adjclose") or q
    except Exception:  # noqa: BLE001  (an empty or malformed history counts as no history)
        return None
    rows = [(dt.datetime.fromtimestamp(a, s1.NY).date(), c, ac) for a, c, ac in zip(ts, q, adj) if c is not None and ac is not None]
    return rows or None


def rel(p):
    return str(Path(p).resolve().relative_to(REPO))


def histories():
    out = {}
    for f in sorted(glob.glob(str(REPO / "data/six_q/raw/prices/bt1/*.json"))):
        rows = load(rel(f))
        if rows:
            out[Path(f).stem] = rows
    return out


def newest_chart(t, bt):
    """BT-1 history, or the newest UW-B price file for t if it ends later."""
    best = bt.get(t)
    for f in sorted(glob.glob(str(REPO / f"data/six_q/raw/prices/uwb/*/{t}.json"))):
        rows = load(rel(f))
        if rows and (best is None or rows[-1][0] > best[-1][0]):
            best = rows
    return best


# ------------------------------------------------------------------ tests T1-T6
def t1(bt):
    month_alerts = {r: collections.Counter() for r in RULES}
    week_alerts = {r: collections.Counter() for r in RULES}
    month_active = collections.defaultdict(set)
    week_active = collections.defaultdict(set)
    elig_days, total = 0, {r: 0 for r in RULES}
    for t, rows in bt.items():
        closes = [c for _, c, _ in rows]
        first = next((i for i in range(WIN, len(rows)) if rows[i][0] >= START), None)
        if first is None:
            continue
        for i in range(first, len(rows)):
            d = rows[i][0]
            if d > END:
                break
            elig_days += 1
            month_active[(d.year, d.month)].add(t)
            week_active[d.isocalendar()[:2]].add(t)
        for r in RULES:
            for i in fires(closes, r, first):
                d = rows[i][0]
                if d > END:
                    break
                total[r] += 1
                month_alerts[r][(d.year, d.month)] += 1
                week_alerts[r][d.isocalendar()[:2]] += 1
    name_years = elig_days / WIN
    res = {"name_years": round(name_years, 1), "names": len(bt)}
    for r in RULES:
        per_month = sorted(month_alerts[r][m] / len(month_active[m]) * N_WATCH for m in month_active)
        worst_weeks = sorted(((week_alerts[r][w] / len(week_active[w]) * N_WATCH, w) for w in week_active), reverse=True)[:5]
        res[r] = {"per_name_year": round(total[r] / name_years, 3),
                  "scaled_to_14": {"median_month": round(statistics.median(per_month), 2),
                                   "p90_month": round(per_month[int(0.9 * (len(per_month) - 1))], 2),
                                   "worst_month": round(per_month[-1], 2)},
                  "worst_weeks_scaled_to_14": [{"iso_week": f"{w[0]}-W{w[1]:02d}", "alerts": round(v, 2)} for v, w in worst_weeks],
                  "per_month_rate_per_name": {f"{m[0]}-{m[1]:02d}": round(month_alerts[r][m] / len(month_active[m]), 5) for m in sorted(month_active)}}
    return res


def t1_watch(bt, wl):
    """Aggregate only: per-name-year rates for watchlist names that have BT-1 histories."""
    covered = [x["ticker"] for x in wl if x["ticker"] in bt]
    days, tot = 0, {r: 0 for r in RULES}
    for t in covered:
        rows = bt[t]
        closes = [c for _, c, _ in rows]
        first = next((i for i in range(WIN, len(rows)) if rows[i][0] >= START), None)
        if first is None:
            continue
        days += sum(1 for i in range(first, len(rows)) if rows[i][0] <= END)
        for r in RULES:
            tot[r] += sum(1 for i in fires(closes, r, first) if rows[i][0] <= END)
    ny = days / WIN
    return {"watchlist_names_with_history": len(covered), "of": len(wl),
            "per_name_year": {r: (round(tot[r] / ny, 3) if ny else None) for r in RULES},
            "alerts_per_month_if_14_names": {r: (round(tot[r] / ny * N_WATCH / 12, 2) if ny else None) for r in RULES}}


def t2(bt, tickers):
    out = {}
    for t in tickers:
        rows = newest_chart(t, bt)
        if not rows or len(rows) <= WIN:
            out[t] = {"status": "no usable price history"}
            continue
        closes = [c for _, c, _ in rows]
        hi = rolling_max(closes)
        first = next((i for i in range(WIN, len(rows)) if rows[i][0] >= dt.date(2024, 11, 10)), None)
        rec = {"through": rows[-1][0].isoformat()}
        for r in RULES:
            # rule state must be carried from the start of the history, so fire over all eligible days and keep the window
            fs = [i for i in fires(closes, r, WIN) if first is not None and i >= first]
            if r.startswith("R"):
                rec[r] = [{"date": rows[i][0].isoformat(), "below_52w_high": round(closes[i] / hi[i] - 1, 3)} for i in fs]
            else:
                lag = 5 if r == "W15" else 1
                rec[r] = [{"date": rows[i][0].isoformat(), "change": round(closes[i] / closes[i - lag] - 1, 3)} for i in fs]
        out[t] = rec
    return out


def named(bt):
    res = {}
    for t, (start, what) in NAMED.items():
        rows = newest_chart(t, bt)
        closes = [c for _, c, _ in rows]
        hi = rolling_max(closes)
        if start:
            s = next(i for i, x in enumerate(rows) if x[0] >= dt.date.fromisoformat(start))
        else:  # BIDU: from the 52-week high before the newest close
            e = len(rows) - 1
            s = max(range(max(0, e - WIN + 1), e + 1), key=lambda i: closes[i])
        seg = range(s, len(rows))
        deepest = min(closes[i] / closes[s] - 1 for i in seg)
        r_ = {"what": what, "from": rows[s][0].isoformat(), "start_close": round(closes[s], 2), "through": rows[-1][0].isoformat(),
              "deepest_fall_from_start": round(deepest, 3), "rules": {}}
        for r in RULES:
            fs = [i for i in fires(closes, r, WIN) if i >= s]
            if r.startswith("R"):
                x = int(r[1:]) / 100
                reached = any(closes[i] <= (1 - x) * hi[i] for i in seg)
            else:
                lag, cut = (5, 0.85) if r == "W15" else (1, 0.90)
                reached = any(closes[i] <= cut * closes[i - lag] for i in seg if i >= lag)
            r_["rules"][r] = {"reached_threshold": reached, "fired": [rows[i][0].isoformat() for i in fs],
                              "caught": (bool(fs) if reached else "below threshold")}
        res[t] = r_
    return res


def t3(bt):
    out = {}
    base1, base3 = [], []
    per_rule = {r: {"1y": [], "3y": []} for r in RULES if r != "D10"}
    for t, rows in bt.items():
        dates = [x[0] for x in rows]
        adj = [x[2] for x in rows]
        closes = [x[1] for x in rows]

        def fwd(i, years):
            d0 = rows[i][0]
            target = dt.date(d0.year + years, d0.month, min(d0.day, 28))
            if target > END:
                return None
            j = bisect.bisect_right(dates, target) - 1
            if j <= i or (target - dates[j]).days > 10:
                return None
            return adj[j] / adj[i] - 1

        first = next((i for i in range(WIN, len(rows)) if rows[i][0] >= START), None)
        if first is None:
            continue
        for i in range(first, len(rows), 5):  # baseline: every 5th name-day
            if rows[i][0] > T3_LAST:
                break
            a = fwd(i, 1)
            if a is not None:
                base1.append(a)
            b = fwd(i, 3)
            if b is not None:
                base3.append(b)
        for r in per_rule:
            for i in fires(closes, r, first):
                if rows[i][0] > T3_LAST:
                    break
                a, b = fwd(i, 1), fwd(i, 3)
                if a is not None:
                    per_rule[r]["1y"].append(a)
                if b is not None:
                    per_rule[r]["3y"].append(b)

    def summ(v):
        return {"n": len(v), "median": round(statistics.median(v), 4) if v else None, "share_positive": round(sum(x > 0 for x in v) / len(v), 3) if v else None}
    out["baseline_every_5th_name_day"] = {"1y": summ(base1), "3y": summ(base3)}
    for r, v in per_rule.items():
        out[r] = {"1y": summ(v["1y"]), "3y": summ(v["3y"])}
    out["label"] = "Expectation-setting only (AL1_PLAN T3); never used to choose a rule. Survivorship: delisted firms are missing."
    return out


def reach_table(bt):
    ratios = []
    for rows in bt.values():
        closes = [x[1] for x in rows]
        for i, v in enumerate(fwd_min_ratio(closes)):
            if v is not None and START <= rows[i][0]:
                ratios.append(v)
    ratios.sort()
    return ratios


def p_reach(ratios, fall):
    """Share of name-days whose next-year lowest close is at or below (1 - fall) x today's close."""
    return bisect.bisect_right(ratios, 1 - fall) / len(ratios)


def public_levels(tickers, bt):
    sys.path.insert(0, str(SQ / "wl1"))
    from wl1 import BEAR_G, BEAR_Y, BULL_HURDLE, BULL_Y
    out = {}
    for t in tickers:
        runs = sorted(p for p in (SQ / "uwb" / "runs").glob(f"{t}_*.json") if "acceptance" not in p.name and "smoketest" not in p.name)
        if not runs:
            continue
        o = json.loads(runs[-1].read_text())
        sq, uw = o.get("sq", {}), o.get("uw", {})
        try:
            mv, oc = sq["market_value_usd_b"] * 1e9, sq["owner_cash_usd_m"]["strict"] * 1e6
            px = sq["price"]["close"]
        except (KeyError, TypeError):
            continue
        basis = str(sq.get("basis") or "")
        bend = basis[7:17] if basis.startswith("TTM to ") else sq.get("fy0_end")
        rec = {"run": runs[-1].name, "basis_end": bend, "age_days": (TODAY - dt.date.fromisoformat(bend)).days if bend else None}
        if oc <= 0:
            rec["level"] = None
            rec["why"] = "owner cash not positive: no price level"
            out[t] = rec
            continue
        kb = s1.pv(1, BEAR_G, 0, BEAR_Y)
        ku = s1.pv(1, uw["scenarios"]["bull"]["growth"], BULL_HURDLE, BULL_Y)
        gates = [kb * oc, ku * oc]
        m3 = (uw.get("uw2") or {}).get("S2_mean3_usd_m")
        gates.append(kb * m3 * 1e6 if m3 and m3 > 0 else 0)
        pp = o.get("prepayments_d6")
        if pp:
            gates.append(kb * pp["owner_cash_ex_prepayments_usd_m"] * 1e6)
        level = px * min(gates) / mv if min(gates) > 0 else None
        import re
        f = (o.get("price_factor") or {}).get("factor")
        d24 = next((re.search(r"D24 split adjustment ×([\d.]+)", n) for n in (sq.get("sq4") or {}).get("notes", []) if "D24" in n), None)
        f = f or (float(d24.group(1)) if d24 else None)
        if level and f:  # the run's price is per pre-split share; express the level in today's market price
            level, px = level / f, px / f
            rec["split_factor_removed"] = f
        rows = newest_chart(t, bt)
        now = rows[-1] if rows else None
        rec.update({"level": round(level, 2) if level else None, "level_price_basis": px, "newest_close": round(now[1], 2) if now else None,
                    "newest_close_date": now[0].isoformat() if now else None})
        if level and now:
            rec["required_fall"] = round(1 - level / now[1], 3)
        out[t] = rec
    return out


def watch_levels(wl, bt):
    """Aggregate only. Returns bucketed required falls, the expected number of level alerts in a year, and staleness."""
    import re
    falls, ages, already, none = [], [], 0, 0
    for x in wl:
        if not x.get("level"):
            none += 1
            continue
        rows = newest_chart(x["ticker"], bt)
        m = re.search(r"pool price ([\d.]+)", x.get("level_basis", ""))
        now = rows[-1][1] if rows else (float(m.group(1)) if m else None)
        if "stops" in x.get("level_meaning", ""):
            already += 1
        elif now:
            falls.append(1 - x["level"] / now)
        b = re.search(r"(\d{4}-\d{2}-\d{2})\s*$", x.get("level_basis", "")) or re.search(r"TTM to (\d{4}-\d{2}-\d{2})", x.get("level_basis", ""))
        if b:
            ages.append((TODAY - dt.date.fromisoformat(b.group(1))).days)
    return falls, ages, already, none


def paths(o, needle, at="$"):
    """JSON paths where `needle` is a key or a string value (for the privacy stop; the needle itself is never printed)."""
    out = []
    if isinstance(o, dict):
        for k, v in o.items():
            if k == needle:
                out.append(f"{at}.<key>")
            out += paths(v, needle, f"{at}.{k if k != needle else '<key>'}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            out += paths(v, needle, f"{at}[{i}]")
    elif o == needle:
        out.append(at)
    return out


def run():
    bt = histories()
    wl = json.loads(PRIVATE.read_text())["watchlist"] if PRIVATE.exists() else []
    cat = json.loads((SQ / "catalog" / "catalog.json").read_text())
    tickers = sorted(cat["latest_by_company"])  # the catalog's companies (keyed by ticker)
    assert tickers, "no underwritten companies found in catalog.json"
    out = {"plan": "AL1_PLAN.md (frozen 544f6ee)", "influence": "SHADOW_ONLY", "window": [START.isoformat(), END.isoformat()]}
    out["T1"] = t1(bt)
    out["T1_watchlist_aggregate"] = t1_watch(bt, wl)
    out["T2_underwritten"] = t2(bt, tickers)
    out["T2_named"] = named(bt)
    out["T3"] = t3(bt)
    ratios = reach_table(bt)
    pub = public_levels(tickers, bt)
    for t, r in pub.items():
        if r.get("required_fall") is not None:
            r["p_reach_1y"] = round(p_reach(ratios, max(r["required_fall"], 0.0)), 4)
    falls, ages, already, nolevel = watch_levels(wl, bt)
    out["T4"] = {"base_name_days": len(ratios),
                 "p_reach_by_fall": {f"{f:.0%}": round(p_reach(ratios, f), 4) for f in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8)},
                 "public_levels": pub,
                 "watchlist_aggregate": {"with_level": len(falls) + already, "already_passing": already, "no_level": nolevel,
                                         "required_fall_buckets": dict(collections.Counter(bucket(f) for f in falls)),
                                         "expected_level_alerts_per_year": round(sum(p_reach(ratios, max(f, 0)) for f in falls), 2)}}
    overlap = len({x["ticker"] for x in wl} & set(tickers))
    qv = json.loads((SQ / "qv1" / "qv1_partB.json").read_text())["dates"]["2021-11-10"]["rows"]
    ctk = json.loads(s1.load_verified("data/six_q/raw/sec/company_tickers.json"))
    by_cik = collections.defaultdict(list)
    for v in ctk.values():
        by_cik[int(v["cik_str"])].append(v["ticker"])
    strong = {t for k, r in qv.items() if r.get("tier") == "Strong" for t in by_cik.get(int(k), []) if t in bt}
    sizes = {"watchlist": len(wl), "watchlist_plus_underwritten": len(wl) + len(tickers) - overlap, "qv1_strong_2021_with_history": len(strong)}
    out["T5"] = {"sizes": sizes, "overlap_watchlist_underwritten_count": overlap,
                 "alerts_per_month": {u: {r: {"median_month": round(out["T1"][r]["scaled_to_14"]["median_month"] / N_WATCH * n, 2),
                                             "p90_month": round(out["T1"][r]["scaled_to_14"]["p90_month"] / N_WATCH * n, 2),
                                             "worst_month": round(out["T1"][r]["scaled_to_14"]["worst_month"] / N_WATCH * n, 2)} for r in RULES}
                                      for u, n in sizes.items()}}
    out["T6"] = {"watchlist_age_days": {"n": len(ages), "median": statistics.median(ages) if ages else None, "max": max(ages) if ages else None},
                 "public": {t: r.get("age_days") for t, r in pub.items()}}
    # choice rule
    caught = {r: all(v["rules"][r]["caught"] in (True, "below threshold") for v in out["T2_named"].values()) for r in RULES}
    choice = {}
    for u in sizes:
        ok = [r for r in RULES if out["T5"]["alerts_per_month"][u][r]["median_month"] <= 2.0 and caught[r]]
        best = min(ok, key=lambda r: (out["T5"]["alerts_per_month"][u][r]["median_month"], out["T5"]["alerts_per_month"][u][r]["worst_month"])) if ok else None
        choice[u] = {"passing": ok, "recommended_rule": best}
    largest = next((u for u in ("qv1_strong_2021_with_history", "watchlist_plus_underwritten", "watchlist") if choice[u]["recommended_rule"]), None)
    out["choice"] = {"caught_named": caught, "by_universe": choice, "largest_passing_universe": largest,
                     "level_alert": "near-silent" if out["T4"]["watchlist_aggregate"]["expected_level_alerts_per_year"] < 0.5 else "audible"}
    text = json.dumps(out, indent=1, default=str)
    for x in wl:  # privacy: no watchlist ticker may appear except as an underwritten (public) name
        if x["ticker"] not in tickers and f'"{x["ticker"]}"' in text:
            raise SystemExit("privacy stop: a watchlist ticker appears at " + "; ".join(paths(out, x["ticker"])[:5]) + " (ticker not shown)")
    (HERE / "al1_output.json").write_text(text + "\n")
    return out


if __name__ == "__main__":
    o = run()
    print(json.dumps({k: o[k] for k in ("choice", "T5")}, indent=1))
