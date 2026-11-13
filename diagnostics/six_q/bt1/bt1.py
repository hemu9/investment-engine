"""BT-1 (BT1_PLAN.md): point-in-time, survivorship-free test of the screen. Stages:

    python3 -I diagnostics/six_q/bt1/bt1.py frames      20 SEC frames requests
    python3 -I diagnostics/six_q/bt1/bt1.py bls         1 BLS request (CPI 2016-2022)
    python3 -I diagnostics/six_q/bt1/bt1.py universe    -> bt1_universe.json (threshold rule, plan §2)
    python3 -I diagnostics/six_q/bt1/bt1.py sec         submissions + companyfacts for the universe
    python3 -I diagnostics/six_q/bt1/bt1.py prices      Yahoo daily charts with dividend/split events, plus ^SP500TR
    python3 -I diagnostics/six_q/bt1/bt1.py alt_prices  BT1-AM-3: charts for alternative tickers where the first is a preferred or note
    python3 -I diagnostics/six_q/bt1/bt1.py check       plan §6.1 rebuilt-filings check at T = 2026-11-10 -> bt1_check.json
    python3 -I diagnostics/six_q/bt1/bt1.py screen      compute4 at each T -> bt1_screen.json
    python3 -I diagnostics/six_q/bt1/bt1.py outcomes    -> bt1_output.json, BT1_RESULTS_DRAFT.md
"""

from __future__ import annotations

import datetime as dt
import functools
import json
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "uw1")]
import sixq as s1  # noqa: E402
import sixq3 as s3  # noqa: E402
import sixq4 as s4  # noqa: E402
import sixq_fetch as f  # noqa: E402
import uw1  # noqa: E402

f.CAPS.update({"sec": 2400, "yahoo": 1300, "bls": 3})
DATES = [dt.date(2017, 11, 10), dt.date(2018, 11, 9), dt.date(2019, 11, 8), dt.date(2020, 11, 10), dt.date(2021, 11, 10)]
REV_CONCEPTS = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet",
                "RevenueFromContractWithCustomerIncludingAssessedTax"]
LADDER = [1e9, 2e9, 3e9, 5e9, 10e9]
MAX_UNION = 700
END = dt.date(2026, 11, 10)
GREEN = "Price needs common growth"


# ------------------------------------------------------------------ data
def frames():
    for y in range(2016, 2021):
        for c in REV_CONCEPTS:
            lf = f"sec/frames/{c}_CY{y}.json"
            if not s1.has_file(f"data/six_q/raw/{lf}"):
                f._get("sec", f"https://data.sec.gov/api/xbrl/frames/us-gaap/{c}/USD/CY{y}.json", lf, f"frames {c} CY{y} (BT-1)", f.SEC_UA, set())


def bls():
    lf = "bls/CUSR0000SA0_2016_2022.json"
    if not s1.has_file(f"data/six_q/raw/{lf}"):
        body = json.dumps({"seriesid": ["CUSR0000SA0"], "startyear": "2016", "endyear": "2022"}).encode()
        f._get("bls", "https://api.bls.gov/publicAPI/v1/timeseries/data/", lf, "BLS CPI-U SA 2016-2022 (BT-1)", f.SEC_UA, set(), data=body)


def cpi_months():
    out = {}
    for name in ("CUSR0000SA0_2015", "CUSR0000SA0_2016_2022", "CUSR0000SA0_latest"):
        d = json.loads(s1.load_verified(f"data/six_q/raw/bls/{name}.json"))
        for x in d["Results"]["series"][0]["data"]:
            if x["period"].startswith("M") and x["period"] != "M13":
                try:
                    out[(int(x["year"]), int(x["period"][1:]))] = float(x["value"])
                except ValueError:
                    pass
    return out


def cpi_avg(months, end_date):
    """Average of the 12 months before end_date's month."""
    y, m = end_date.year, end_date.month
    vals = []
    for _ in range(12):
        m -= 1
        if m == 0:
            y, m = y - 1, 12
        if (y, m) in months:
            vals.append(months[(y, m)])
    return sum(vals) / len(vals) if len(vals) >= 10 else None


def excluded_ciks():
    return f._excluded_ciks()


def universe():
    months = cpi_months()
    base = sum(v for (y, _), v in months.items() if y == 2015) / 12
    exc = excluded_ciks()
    per_t = {}
    for T in DATES:
        y = T.year - 1
        defl = (sum(months[(y, m)] for m in range(1, 13)) / 12) / base
        best = {}
        for c in REV_CONCEPTS:
            lf = f"data/six_q/raw/sec/frames/{c}_CY{y}.json"
            if not s1.has_file(lf):
                continue
            try:
                d = json.loads(s1.load_verified(lf))
            except json.JSONDecodeError:
                continue
            for row in d.get("data", []):
                cik = int(row["cik"])
                if cik in exc:
                    continue
                v = row["val"] / defl
                if v > best.get(cik, (0, ""))[0]:
                    best[cik] = (v, row.get("entityName", ""))
        per_t[T.isoformat()] = best
    chosen = None
    for th in LADDER:
        union = set().union(*({c for c, (v, _) in b.items() if v >= th} for b in per_t.values()))
        if len(union) <= MAX_UNION:
            chosen = th
            break
    out = {"threshold_2015usd": chosen, "max_union": MAX_UNION,
           "dates": {t: sorted([c, round(v / 1e6, 1), n] for c, (v, n) in b.items() if v >= chosen) for t, b in per_t.items()}}
    out["union"] = sorted({row[0] for rows in out["dates"].values() for row in rows})
    (HERE / "bt1_universe.json").write_text(json.dumps(out, indent=1) + "\n")
    print("threshold", chosen, "union", len(out["union"]), {t: len(v) for t, v in out["dates"].items()})


def sec():
    U = json.loads((HERE / "bt1_universe.json").read_text())
    exc = excluded_ciks()
    for cik in U["union"]:
        for kind, url in (("submissions", f"https://data.sec.gov/submissions/CIK{cik:010d}.json"),
                          ("companyfacts", f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")):
            lf = f"sec/{kind}/CIK{cik:010d}.json"
            if not s1.has_file(f"data/six_q/raw/{lf}"):
                f._get("sec", url, lf, f"{kind} CIK{cik} (BT-1)", f.SEC_UA, exc)


def tickers_first():
    """As frozen (BT-1 before BT1-AM-3): the first ticker per CIK in SEC file order."""
    ct = json.loads(s1.load_verified("data/six_q/raw/sec/company_tickers.json"))
    out = {}
    for v in ct.values():  # file order: first ticker per CIK
        out.setdefault(int(v["cik_str"]), v["ticker"].upper())
    return out


# BT1-AM-3 (owner-approved 2026-11-12, review 4 M2 / D20): skip a ticker whose price file names a preferred share or note.
STRONG = re.compile(r"(?i)(preferred|pfd|\bprf\b|\bnotes?\b|subord|junior|debenture|cumulative|parrs|%)")
WEAK = re.compile(r"(?i)(depositary|\bdepos)")  # MLP units are 'depositary units' (IEP), so this counts only if the company has another ticker
TICKER_NOTES = {}


def chart_name(t, files):
    lf = f"data/six_q/raw/prices/bt1/{t.replace('/', '_')}.json"
    if lf not in files:
        return None
    try:
        m = json.loads(s1.load_verified(lf))["chart"]["result"][0]["meta"]
    except (KeyError, IndexError, TypeError, json.JSONDecodeError):
        return None
    return f"{m.get('shortName') or ''} {m.get('longName') or ''}".strip()


def not_common(name, n_tickers):
    return bool(name) and bool(STRONG.search(name) or (n_tickers > 1 and WEAK.search(name)))


@functools.lru_cache(maxsize=1)
def tickers():
    """BT1-AM-3: the first ticker per CIK in SEC file order whose price file is not a preferred share or note.
    If the first ticker's price file names a preferred or note, the next tickers are tried in order; one without a price file
    on disk ends the search (fetch it with `alt_prices`). A company with no common ticker gets none (its price is unknown)."""
    ct = json.loads(s1.load_verified("data/six_q/raw/sec/company_tickers.json"))
    by = {}
    for v in ct.values():
        by.setdefault(int(v["cik_str"]), []).append(v["ticker"].upper())
    files = {e["local_file"] for e in s1.manifest() if e["http_status"] == 200}
    out = {}
    for cik, ts in by.items():
        name0 = chart_name(ts[0], files)
        if not not_common(name0, len(ts)):
            out[cik] = ts[0]
            continue
        chosen, tried = None, [f"{ts[0]} ({name0})"]
        for t in ts[1:]:
            nm = chart_name(t, files)
            if nm is None:
                tried.append(f"{t} (no price file)")
                break
            if not not_common(nm, len(ts)):
                chosen = t
                break
            tried.append(f"{t} ({nm})")
        if chosen and zero_common_shares(cik, files):
            tried.append(f"{chosen} (company reports 0 common shares outstanding: no listed common stock)")
            chosen = None
        TICKER_NOTES[cik] = {"chosen": chosen, "skipped": tried}
        if chosen:
            out[cik] = chosen
    return out


def zero_common_shares(cik, files):
    """BT1-AM-3, applied only where a preferred or note was skipped: the latest dei:EntityCommonStockSharesOutstanding is 0
    (a cooperative or a federal corporation, such as CHS or TVA, whose listed securities are all preferreds or bonds)."""
    lf = f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"
    if lf not in files:
        return False
    xs = json.loads(s1.load_verified(lf))["facts"].get("dei", {}).get("EntityCommonStockSharesOutstanding", {}).get("units", {}).get("shares", [])
    return bool(xs) and max(xs, key=lambda x: (x["end"], x["filed"]))["val"] == 0


def alt_prices():
    """BT1-AM-3: fetch price files for the alternative tickers of universe companies whose first ticker is a preferred or note."""
    U = json.loads((HERE / "bt1_universe.json").read_text())
    ct = json.loads(s1.load_verified("data/six_q/raw/sec/company_tickers.json"))
    by = {}
    for v in ct.values():
        by.setdefault(int(v["cik_str"]), []).append(v["ticker"].upper())
    exc = excluded_ciks()
    p1 = int(dt.datetime(2017, 1, 1, tzinfo=dt.timezone.utc).timestamp())
    p2 = int(dt.datetime(2026, 11, 11, tzinfo=dt.timezone.utc).timestamp())
    for cik in U["union"]:
        ts = by.get(cik) or []
        for i, t in enumerate(ts):
            files = {e["local_file"] for e in s1.manifest() if e["http_status"] == 200}
            nm = chart_name(t, files)
            if nm is None and i == 0:
                break  # first ticker has no price file: unchanged behaviour
            if nm is None:
                q = t.replace("^", "%5E")
                f._get("yahoo", f"https://query1.finance.yahoo.com/v8/finance/chart/{q}?period1={p1}&period2={p2}&interval=1d&events=div%7Csplit",
                       f"prices/bt1/{t.replace('/', '_')}.json", f"price {t} since 2017 with events (BT1-AM-3 alternative ticker)", f.YAHOO_UA, exc)
                nm = chart_name(t, {e["local_file"] for e in s1.manifest() if e["http_status"] == 200})
            if not not_common(nm, len(ts)):
                break


def prices():
    U = json.loads((HERE / "bt1_universe.json").read_text())
    tk = tickers()
    exc = excluded_ciks()
    p1 = int(dt.datetime(2017, 1, 1, tzinfo=dt.timezone.utc).timestamp())
    p2 = int(dt.datetime(2026, 11, 11, tzinfo=dt.timezone.utc).timestamp())
    todo = [("^SP500TR", "SP500TR")] + [(tk[c], tk[c]) for c in U["union"] if c in tk]
    for sym, name in todo:
        lf = f"prices/bt1/{name.replace('/', '_')}.json"
        if not s1.has_file(f"data/six_q/raw/{lf}"):
            q = sym.replace("^", "%5E")
            f._get("yahoo", f"https://query1.finance.yahoo.com/v8/finance/chart/{q}?period1={p1}&period2={p2}&interval=1d&events=div%7Csplit",
                   lf, f"price {sym} since 2017 with events (BT-1)", f.YAHOO_UA, exc)


# ------------------------------------------------------------------ point-in-time inputs
def pit_cf(cf, T):
    t = T.isoformat()
    out = {"cik": cf.get("cik"), "entityName": cf.get("entityName"), "facts": {}}
    for tax, concepts in cf.get("facts", {}).items():
        out["facts"][tax] = {}
        for c, body in concepts.items():
            units = {u: [x for x in xs if x.get("filed", "9999") <= t] for u, xs in body.get("units", {}).items()}
            units = {u: xs for u, xs in units.items() if xs}
            if units:
                out["facts"][tax][c] = {"units": units}
    return out


def rebuilt_sub(cf_t, sub_now):
    acc = {}
    for tax, concepts in cf_t.get("facts", {}).items():
        for c, body in concepts.items():
            for u, xs in body.get("units", {}).items():
                for x in xs:
                    a = acc.setdefault(x["accn"], {"form": x.get("form"), "filed": x.get("filed"), "end": None})
                    if tax == "us-gaap" and x.get("start") and (a["end"] is None or x["end"] > a["end"]):
                        a["end"] = x["end"]
    rows = sorted(((k, v) for k, v in acc.items() if v["end"]), key=lambda kv: kv[1]["filed"], reverse=True)
    recent = {"accessionNumber": [k for k, _ in rows], "form": [v["form"] for _, v in rows], "filingDate": [v["filed"] for _, v in rows],
              "reportDate": [v["end"] for _, v in rows], "isXBRL": [1] * len(rows), "primaryDocument": [""] * len(rows), "items": [""] * len(rows)}
    return {"name": sub_now.get("name"), "cik": sub_now.get("cik"), "sic": sub_now.get("sic"), "sicDescription": sub_now.get("sicDescription"),
            "filings": {"recent": recent}}


def chart(name):
    lf = f"data/six_q/raw/prices/bt1/{name.replace('/', '_')}.json"
    if not s1.has_file(lf):
        return None
    try:
        r = json.loads(s1.load_verified(lf))["chart"]["result"][0]
    except (KeyError, IndexError, TypeError, json.JSONDecodeError):
        return None
    ts = r.get("timestamp") or []
    q = r["indicators"]["quote"][0]["close"]
    adj = (r["indicators"].get("adjclose") or [{}])[0].get("adjclose") or q
    rows = [(dt.datetime.fromtimestamp(a, s1.NY).date(), c, ac) for a, c, ac in zip(ts, q, adj) if c is not None and ac is not None]
    splits = [(dt.datetime.fromtimestamp(int(k), s1.NY).date(), v["numerator"] / v["denominator"])
              for k, v in ((r.get("events") or {}).get("splits") or {}).items()]
    return {"rows": rows, "splits": splits}


def price_after(ch, T):
    """First trading day after T: (date, unadjusted close, adjusted close)."""
    row = next((x for x in ch["rows"] if x[0] > T), None)
    if row is None:
        return None
    factor = 1.0
    for d0, ratio in ch["splits"]:
        if d0 > row[0]:
            factor *= ratio
    return row[0], row[1] * factor, row[2]


def at_or_before(ch, D):
    rows = [x for x in ch["rows"] if x[0] <= D]
    return rows[-1] if rows else None


# ------------------------------------------------------------------ screen
def scenarios(sq, br):
    mv, oc = sq["market_value_usd_b"] * 1e9, sq["owner_cash_usd_m"]["strict"] * 1e6
    rng = next(r for r in br["ranges"] if r["name"] == sq["size_class"])
    dist = s1.distribution(rng, br)
    p50, _ = s1.percentile_growth(dist, 0.50)
    p25, _ = s1.percentile_growth(dist, 0.25)
    out = {}
    for name, (kind, g, y) in uw1.SCEN.items():
        if kind == "median":
            g = (1 + p50 / 100) * 1.025 - 1
        elif kind == "upper_quartile":
            g = (1 + p25 / 100) * 1.025 - 1
        r, _ = s1.solve_r(oc, mv, g, y) if oc > 0 else (None, None)
        out[name] = r
    lop = (out["bear"] or -1) > 0 and (out["bull"] or 0) >= 0.15
    return out, lop


def s2(sq, cf_t):
    c = sq["concepts"]
    fy0 = sq["fy0_end"]
    ocf = s3.annual_last(cf_t, c["OCF"])
    sbc = s3.annual_last(cf_t, c["SBC"])
    caps = [s3.annual_last(cf_t, p) for p in c["CAPEX"].split("+")]
    ends = [e for e in s1.history_ends(ocf, fy0, 2) if e]
    if len(ends) < 3:
        return None, "fewer than three fiscal years"
    vals = []
    for e in ends:
        if e not in ocf or e not in sbc or any(e not in x for x in caps):
            return None, f"missing fiscal-year item at {e}"
        vals.append(ocf[e]["val"] - sum(x[e]["val"] for x in caps) - sbc[e]["val"])
    m = sum(vals) / 3
    if m <= 0:
        return None, "three-year mean not positive"
    r, _ = s1.solve_r(m, sq["market_value_usd_b"] * 1e9, -0.03, 0.07)
    return r, "ok"


def run_one(cik, T, br, months, tk):
    sub_now = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{cik:010d}.json"))
    cf = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"))
    cf_t = pit_cf(cf, T)
    sub_t = rebuilt_sub(cf_t, sub_now)
    t = tk.get(cik)
    ch = chart(t) if t else None
    if ch is None:
        return {"cik": cik, "ticker": t, "status": "no price history (outcome and market value unknown)"}
    pa = price_after(ch, T)
    if pa is None:
        return {"cik": cik, "ticker": t, "status": "no price after T"}
    defl = (sum(v for (y, _), v in months.items() if y == 2015) / 12) / cpi_avg(months, T)  # FX-1 D23: CPI(2015) / CPI(T), as bt1.universe()
    sq = s4.compute4(t or str(cik), sub_t, cf_t, (pa[0].isoformat(), pa[1]), defl, br, T)
    rec = {"cik": cik, "ticker": t, "status": sq.get("status"), "price_day": pa[0].isoformat()}
    if sq.get("status") != "included":
        return rec
    q1 = [((sq.get("Q1") or {}).get(b) or {}).get("label") for b in ("strict", "upkeep")]
    rec.update({"Q1": q1, "Q2": sq["Q2"], "Q4": sq["Q4"].get("label"), "nso": sq.get("not_screened_out"), "basis": sq.get("basis"),
                "mv_b": sq["market_value_usd_b"], "oc_m": sq["owner_cash_usd_m"]["strict"], "green": all(x == GREEN for x in q1)})
    if rec["green"]:
        sc, lop = scenarios(sq, br)
        rec.update({"bear": sc["bear"], "base": sc["base"], "bull": sc["bull"], "lopsided": lop})
        if lop:
            r2, why = s2(sq, cf_t)
            rec.update({"S2": r2, "S2_why": why, "survivor": (r2 or -1) > 0 and sc["bear"] > 0})
    return rec


def screen():
    U = json.loads((HERE / "bt1_universe.json").read_text())
    br, months, tk = s1.base_rates(), cpi_months(), tickers()
    out = {}
    for t, rows in U["dates"].items():
        T = dt.date.fromisoformat(t)
        res = []
        for cik, _, _ in rows:
            if not s1.has_file(f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"):
                res.append({"cik": cik, "status": "companyfacts not on disk"})
                continue
            try:
                res.append(run_one(cik, T, br, months, tk))
            except Exception as exc:  # reported, not hidden
                res.append({"cik": cik, "status": f"error {type(exc).__name__}: {exc}"})
        out[t] = res
        inc = [r for r in res if r.get("status") == "included"]
        print(t, "universe", len(rows), "included", len(inc), "green", sum(r["green"] for r in inc),
              "lopsided", sum(bool(r.get("lopsided")) for r in inc), "survivors", sum(bool(r.get("survivor")) for r in inc), flush=True)
    (HERE / "bt1_screen.json").write_text(json.dumps(out, indent=1, default=str) + "\n")


# ------------------------------------------------------------------ plan §6.1 check
def check():
    br, months, tk = s1.base_rates(), cpi_months(), tickers()
    sq4 = json.loads((SQ / "sq4_output.json").read_text())["companies"]
    rows, diffs = 0, []
    defl = s1.bls_deflator(s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_2015.json"), s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_latest.json"))["deflator_to_2015"]
    for k, ref in sorted(sq4.items()):
        if not k.startswith("SQ-3:") or not ref.get("price"):
            continue
        t = k.split(":")[1]
        cik = uw1.CMAP[t]
        sub_now = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{cik:010d}.json"))
        cf = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"))
        sq = s4.compute4(t, rebuilt_sub(cf, sub_now), cf, (ref["price"]["session"], ref["price"]["close"]), defl, br, END)
        rows += 1
        key = lambda r: (r.get("status"), r.get("basis"),  # noqa: E731
                         tuple((((r.get("Q1") or {}).get(x) or {}).get("label"), ((r.get("Q1") or {}).get(x) or {}).get("growth_needed")) for x in ("strict", "upkeep")),
                         r.get("Q2"), (r.get("Q4") or {}).get("label"), r.get("market_value_usd_b"))
        a, b = key(ref), key(sq)
        if a != b:
            diffs.append({"ticker": t, "sq4": a, "rebuilt": b})
    (HERE / "bt1_check.json").write_text(json.dumps({"check": "plan §6.1 rebuilt filings at 2026-11-10", "rows": rows, "differences": diffs}, indent=1) + "\n")
    print("rows", rows, "differences", len(diffs))
    for x in diffs:
        print(" ", x)


# ------------------------------------------------------------------ outcomes
def window_return(ch, start, years):
    end = dt.date(start.year + years, start.month, min(start.day, 28))
    end = min(end, END)
    a = next((x for x in ch["rows"] if x[0] >= start), None)
    b = at_or_before(ch, end)
    if a is None or b is None:
        return None, "no data"
    if (end - b[0]).days > 10:
        return None, f"ended early (last close {b[0]})"
    return b[2] / a[2] - 1, "ok"


def outcomes():
    S = json.loads((HERE / "bt1_screen.json").read_text())
    spx = chart("SP500TR")
    rows = []
    late = []
    for t, res in S.items():
        for r in res:
            if r.get("status") != "included":
                continue
            ch = chart(r["ticker"])
            start = dt.date.fromisoformat(r["price_day"])
            if (start - dt.date.fromisoformat(t)).days > 7:  # BT1-AM-1: no price at T (chart starts later) -> unknown, not scored
                late.append((t, r["ticker"], r["price_day"]))
                continue
            o = {"T": t, **r}
            for yrs in (5, 3):
                rr, why = window_return(ch, start, yrs)
                bb, _ = window_return(spx, start, yrs)
                o[f"ret{yrs}"], o[f"why{yrs}"] = rr, why
                o[f"xs{yrs}"] = None if rr is None or bb is None else rr - bb
            rows.append(o)

    def summarise(sel):
        xs = sorted(x["xs5"] for x in sel if x["xs5"] is not None)
        q = lambda p: xs[min(len(xs) - 1, int(p * (len(xs) - 1) + 0.5))] if xs else None  # noqa: E731
        return {"n": len(sel), "with_5y": len(xs), "ended_early": sum(1 for x in sel if str(x["why5"]).startswith("ended")),
                "median_xs5": statistics.median(xs) if xs else None, "p25_xs5": q(0.25), "p75_xs5": q(0.75),
                "share_beat_index_5y": (sum(1 for v in xs if v > 0) / len(xs)) if xs else None,
                "median_xs3": statistics.median([x["xs3"] for x in sel if x["xs3"] is not None]) if any(x["xs3"] is not None for x in sel) else None,
                "worst5": sorted(((round(x["xs5"], 3), x["ticker"], x["T"]) for x in sel if x["xs5"] is not None))[:5]}

    groups = {
        "A_green": (lambda x: x["green"], lambda x: not x["green"]),
        "B_lopsided_vs_green_not_lopsided": (lambda x: bool(x.get("lopsided")), lambda x: x["green"] and not x.get("lopsided")),
        "C_survivor_vs_lopsided_not_survivor": (lambda x: bool(x.get("survivor")), lambda x: bool(x.get("lopsided")) and not x.get("survivor")),
        "D_not_screened_out": (lambda x: bool(x.get("nso")), lambda x: not x.get("nso")),
    }
    rep = {}
    for scope in ["pooled"] + sorted(S):
        sel = rows if scope == "pooled" else [x for x in rows if x["T"] == scope]
        rep[scope] = {g: {"in": summarise([x for x in sel if a(x)]), "vs": summarise([x for x in sel if b(x)])} for g, (a, b) in groups.items()}
    unknown = {t: sum(1 for r in res if r.get("status", "").startswith(("no price", "companyfacts"))) + sum(1 for x in late if x[0] == t) for t, res in S.items()}
    # robustness cuts (review 3, BT-1 M2): each company once (first date it is in the group); without 2018; demeaned by date
    def once(sel):
        seen, out = set(), []
        for x in sorted(sel, key=lambda x: x["T"]):
            if x["cik"] not in seen:
                seen.add(x["cik"]); out.append(x)
        return out
    meds = {t: statistics.median([x["xs5"] for x in rows if x["T"] == t and x["xs5"] is not None]) for t in S}
    def demeaned(sel):
        v = [x["xs5"] - meds[x["T"]] for x in sel if x["xs5"] is not None]
        return statistics.median(v) if v else None
    cuts = {}
    for g, (a, b) in groups.items():
        ins, vs = [x for x in rows if a(x)], [x for x in rows if b(x)]
        cuts[g] = {"pooled": (summarise(ins)["median_xs5"], summarise(vs)["median_xs5"]),
                   "each_company_once": (summarise(once(ins))["median_xs5"], summarise(once(vs))["median_xs5"], len(once(ins)), len(once(vs))),
                   "without_2018": (summarise([x for x in ins if x["T"] != "2018-11-09"])["median_xs5"], summarise([x for x in vs if x["T"] != "2018-11-09"])["median_xs5"]),
                   "demeaned_by_date": (demeaned(ins), demeaned(vs))}
    rep["robustness"] = cuts
    rep["late_price_rows_excluded"] = late
    (HERE / "bt1_output.json").write_text(json.dumps({"plan": "BT1_PLAN.md", "influence": "SHADOW_ONLY (evaluation of the filter)", "rows": rows,
                                                      "report": rep, "unknown_by_date": unknown}, indent=1, default=str) + "\n")
    print(json.dumps(rep["pooled"], indent=1, default=str))
    print("unknown (no price or no facts) by date:", unknown)


if __name__ == "__main__":
    {"frames": frames, "bls": bls, "universe": universe, "sec": sec, "prices": prices, "alt_prices": alt_prices, "check": check,
     "screen": screen, "outcomes": outcomes}[sys.argv[1]]()
