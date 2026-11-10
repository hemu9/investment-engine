"""SQ-1 six-question check: computation. Rules: SQ1_RULES.md (frozen before any data was fetched).

Every input comes from a manifest-verified raw file (sixq_fetch.py). Nothing is ranked;
companies are written alphabetically. SHADOW_ONLY research output.

    python3 -I diagnostics/six_q/sixq.py
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import json
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
MANIFEST = HERE / "manifest_sixq.json"
OUT = HERE / "sixq_output.json"
RESULTS = HERE / "SIXQ_RESULTS.md"
NY = ZoneInfo("America/New_York")

# C-5, C-6 (SQ1_RULES.md)
R_BASE, Y_BASE = 0.10, 0.05
R_GEN, Y_GEN = 0.08, 0.04
YEARS = 10
INFLATION = 0.025
STALE_DAYS = 456  # A-3: 15 months

CONCEPTS = {  # B-3, in order
    "REV": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues",
            "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet"],
    "OCF": ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
    "CAPEX": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets",
              "PaymentsToAcquireOtherPropertyPlantAndEquipment", "PaymentsToAcquireOtherProductiveAssets"],  # last two: AM-3
    "SBC": ["ShareBasedCompensation", "AllocatedShareBasedCompensationExpense"],
    "DIL": ["WeightedAverageNumberOfDilutedSharesOutstanding"],
    "GP": ["GrossProfit"],
    "COGS": ["CostOfRevenue", "CostOfGoodsAndServicesSold"],
    "OPINC": ["OperatingIncomeLoss"],
    "CASH": ["CashAndCashEquivalentsAtCarryingValue"],
    "STSEC": ["MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent", "ShortTermInvestments"],
    "LTD_TOTAL": ["LongTermDebt"],
    "LTD_NONCUR": ["LongTermDebtNoncurrent"],
    "LTD_CUR": ["LongTermDebtCurrent", "DebtCurrent"],
    "CONV_NONCUR": ["ConvertibleDebtNoncurrent"],
    "CONV_CUR": ["ConvertibleDebtCurrent"],
    "STB": ["ShortTermBorrowings"],
    "CP": ["CommercialPaper"],
}
CORE_FLOWS = ("REV", "OCF", "CAPEX", "SBC")
YTD_WINDOWS = ((80, 100), (170, 190), (260, 280))


# ---------------------------------------------------------------- raw files
def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def manifest() -> list[dict]:
    return json.loads(MANIFEST.read_text()) if MANIFEST.exists() else []


def load_verified(local_file: str) -> bytes:
    for e in manifest():
        if e["local_file"] == local_file and e["http_status"] == 200:
            body = (REPO / local_file).read_bytes()
            if len(body) != e["bytes"] or _sha(body) != e["sha256"]:
                raise SystemExit(f"{local_file} does not match its manifest entry")
            return body
    raise SystemExit(f"{local_file} has no HTTP 200 manifest entry")


def has_file(local_file: str) -> bool:
    return any(e["local_file"] == local_file and e["http_status"] == 200 for e in manifest())


def fetched_at(local_file: str) -> dt.datetime:
    e = next(e for e in manifest() if e["local_file"] == local_file and e["http_status"] == 200)
    return dt.datetime.fromisoformat(e["fetched_at_utc"])


# ---------------------------------------------------------------- universe, identity, accounting
def universe() -> dict:
    return json.loads((HERE / "universe.json").read_text())


def excluded() -> dict[str, str]:
    u = universe()
    return {t: k for k, v in u["excluded_before_any_fetch"].items() for t in v["tickers"]}


def eligible_tickers() -> list[str]:
    ex = excluded()
    return sorted(t for g in universe()["groups"] for t in g["tickers"] if t not in ex)


def cik_map(company_tickers: dict) -> dict[str, int]:
    return {v["ticker"].upper(): int(v["cik_str"]) for v in company_tickers.values()}


def recent_filings(sub: dict) -> list[dict]:
    r = sub["filings"]["recent"]
    return [{k: r[k][i] for k in ("accessionNumber", "form", "filingDate", "reportDate")} for i in range(len(r["accessionNumber"]))]


def latest(rows: list[dict], forms: tuple[str, ...]) -> dict | None:
    c = [r for r in rows if r["form"] in forms]
    return max(c, key=lambda r: (r["filingDate"], r["accessionNumber"])) if c else None


def accounting_gate(sub: dict, cf: dict | None, run_date: dt.date) -> tuple[bool, str, dict | None]:
    """A-2 and A-3. Returns (included, reason, latest 10-K row)."""
    rows = recent_filings(sub)
    annual = latest(rows, ("10-K", "20-F", "40-F"))
    if annual is None or annual["form"] != "10-K":
        return False, f"NOT_CHECKED: non-US accounting or no usable US GAAP facts (latest annual report: {annual['form'] if annual else 'none'})", None
    if (run_date - dt.date.fromisoformat(annual["filingDate"])).days > STALE_DAYS:
        return False, "NOT_CHECKED: stale (latest 10-K filed more than 15 months before the run)", annual
    if cf is None:
        return True, "10-K filer (companyfacts not yet checked)", annual
    accn = annual["accessionNumber"]
    for c in CONCEPTS["REV"]:
        if any(f["accn"] == accn for f in unit_facts(cf, c, "USD")):
            return True, "included", annual
    return False, "NOT_CHECKED: non-US accounting or no usable US GAAP facts (no USD us-gaap revenue fact in the latest 10-K)", annual


# ---------------------------------------------------------------- companyfacts access
def unit_facts(cf: dict, concept: str, unit: str) -> list[dict]:
    return cf.get("facts", {}).get("us-gaap", {}).get(concept, {}).get("units", {}).get(unit, [])


def days(f: dict) -> int | None:
    if "start" not in f:
        return None
    return (dt.date.fromisoformat(f["end"]) - dt.date.fromisoformat(f["start"])).days


def annual_series(cf: dict, concepts: list[str], unit: str = "USD") -> dict[str, dict]:
    """B-2/B-3: per fiscal-year end, the value as first reported in a 10-K; per period, the first concept with a value."""
    res: dict[str, dict] = {}
    for c in concepts:
        best: dict[str, dict] = {}
        for f in unit_facts(cf, c, unit):
            d = days(f)
            if f.get("form") != "10-K" or d is None or not 350 <= d <= 380:
                continue
            key = (f["filed"], f["accn"])
            if f["end"] not in best or key < (best[f["end"]]["filed"], best[f["end"]]["accn"]):
                best[f["end"]] = {"val": f["val"], "concept": c, "accn": f["accn"], "filed": f["filed"], "end": f["end"]}
        for end, v in best.items():
            res.setdefault(end, v)
    return res


def ytd_pair(cf: dict, concepts: list[str], accn: str, cur_end: str, unit: str = "USD") -> dict | None:
    """B-2: current and prior-year YTD values from one 10-Q accession, same concept, matching windows."""
    ce = dt.date.fromisoformat(cur_end)
    for c in concepts:
        fs = [f for f in unit_facts(cf, c, unit) if f["accn"] == accn and days(f) is not None]
        for lo, hi in reversed(YTD_WINDOWS):  # AM-4: year-to-date = the longest window present
            cur = [f for f in fs if f["end"] == cur_end and lo <= days(f) <= hi]
            prior = [f for f in fs if lo <= days(f) <= hi and 355 <= (ce - dt.date.fromisoformat(f["end"])).days <= 375]
            if cur and prior:
                return {"cur": cur[0]["val"], "prior": prior[0]["val"], "concept": c, "accn": accn, "days": days(cur[0])}
    return None


def quarter_value(cf: dict, concepts: list[str], accn: str, end: str, unit: str) -> dict | None:
    for c in concepts:
        for f in unit_facts(cf, c, unit):
            if f["accn"] == accn and f["end"] == end and days(f) is not None and 80 <= days(f) <= 100:
                return {"val": f["val"], "concept": c, "accn": accn}
    return None


def instant(cf: dict, concepts: list[str], accn: str, end: str) -> dict | None:
    for c in concepts:
        for f in unit_facts(cf, c, "USD"):
            if f["accn"] == accn and f["end"] == end and "start" not in f:
                return {"val": f["val"], "concept": c, "accn": accn}
    return None


def history_ends(series: dict[str, dict], fy0_end: str, n: int = 5) -> list[str]:
    """FY0, FY-1, ... : the annual end nearest FY0_end - k*365 days, within 20 days."""
    e0 = dt.date.fromisoformat(fy0_end)
    out = [fy0_end] if fy0_end in series else []
    for k in range(1, n + 1):
        target = e0 - dt.timedelta(days=365 * k)
        cand = [e for e in series if abs((dt.date.fromisoformat(e) - target).days) <= 20]
        if cand:
            out.append(min(cand, key=lambda e: abs((dt.date.fromisoformat(e) - target).days)))
        else:
            out.append(None)
    return out


# ---------------------------------------------------------------- valuation arithmetic
def pv(oc: float, g: float, r: float, y: float, n: int = YEARS) -> float:
    q = (1 + g) / (1 + r)
    return oc * (sum(q ** t for t in range(1, n + 1)) + (1 + g) ** (n + 1) / (y * (1 + r) ** n))


def solve_g(oc: float, mv: float, r: float, y: float) -> tuple[float, str]:
    lo, hi = -0.5, 2.0
    if pv(oc, lo, r, y) >= mv:
        return lo, "at_or_below_bound"
    if pv(oc, hi, r, y) <= mv:
        return hi, "at_or_above_bound"
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if pv(oc, mid, r, y) < mv else (lo, mid)
    return (lo + hi) / 2, "solved"


def solve_r(oc: float, mv: float, g: float, y: float) -> tuple[float, str]:
    lo, hi = -0.5, 1.0
    if pv(oc, g, hi, y) >= mv:
        return hi, "at_or_above_bound"
    if pv(oc, g, lo, y) <= mv:
        return lo, "at_or_below_bound"
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if pv(oc, g, mid, y) > mv else (lo, mid)
    return (lo + hi) / 2, "solved"


# ---------------------------------------------------------------- base rates (C-3, C-4)
def base_rates() -> dict:
    return json.loads((HERE / "base_rates_sales_growth.json").read_text())


def size_class(rev_2015_m: float, br: dict) -> dict:
    by = {r["name"]: r for r in br["ranges"]}
    if rev_2015_m > 50_000:
        return by["Sales: >$50,000 Mn"]
    for r in br["ranges"]:
        if r["name"] == "Sales: >$50,000 Mn":
            continue
        lo, hi = r["lower_usd_m_2015"], r["upper_usd_m_2015"]
        if lo <= rev_2015_m and (hi is None or rev_2015_m < hi):
            return r
    raise ValueError(rev_2015_m)


def distribution(rng: dict, br: dict) -> list[tuple[float | None, float | None, float]]:
    tot = rng["totals"]["10y"]
    return [(b["lower"], b["upper"], rng["observations"]["10y"][b["label"]] / tot) for b in br["bins"]]


def tail(dist, g_pct: float) -> tuple[float, bool]:
    """Share with real 10-year CAGR >= g_pct; uniform within bins. Returns (share, is_upper_bound)."""
    s, bound = 0.0, False
    for lo, hi, p in dist:
        if lo is None:  # <(25)
            s += p if g_pct <= -25 else 0.0
        elif hi is None:  # >45
            s += p
            bound = g_pct > 45
        elif g_pct <= lo:
            s += p
        elif g_pct < hi:
            s += p * (hi - g_pct) / (hi - lo)
    return s, bound


def percentile_growth(dist, q: float) -> tuple[float, str]:
    """The real growth g (percent) at which tail(g) = q."""
    lo, hi = -25.0, 45.0
    if tail(dist, hi)[0] >= q:
        return hi, "at_or_above_45"
    if tail(dist, lo)[0] <= q:
        return lo, "at_or_below_-25"
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if tail(dist, mid)[0] > q else (lo, mid)
    return (lo + hi) / 2, "solved"


# ---------------------------------------------------------------- external inputs
def cpi_deflator(csv_bytes: bytes) -> dict:
    rows = list(csv.reader(io.StringIO(csv_bytes.decode("utf-8"))))
    vals = [(r[0], float(r[1])) for r in rows[1:] if len(r) == 2 and r[1] not in ("", ".")]
    y2015 = [v for d, v in vals if d.startswith("2015-")]
    last12 = vals[-12:]
    if len(y2015) != 12 or len(last12) != 12:
        raise SystemExit("CPI series incomplete")
    d = (sum(y2015) / 12) / (sum(v for _, v in last12) / 12)
    return {"deflator_to_2015": d, "latest_12_months": [last12[0][0], last12[-1][0]]}


def bls_deflator(y2015_json: bytes, latest_json: bytes) -> dict:
    """Amendment AM-2: B-5's deflator from BLS CUSR0000SA0 (the series FRED republishes as CPIAUCSL)."""
    def rows(b):
        d = json.loads(b)
        if d.get("status") != "REQUEST_SUCCEEDED":
            raise SystemExit("BLS request did not succeed")
        out = []
        for x in d["Results"]["series"][0]["data"]:
            if not x["period"].startswith("M") or x["period"] == "M13":
                continue
            try:
                out.append((x["year"], x["period"], float(x["value"])))
            except ValueError:  # e.g. "-": "Data unavailable due to the 2025 lapse in appropriations"
                skipped.append(f"{x['year']}-{x['period']}")
        return out
    skipped: list[str] = []
    y2015 = [v for y, _, v in rows(y2015_json) if y == "2015"]
    recent = sorted(rows(latest_json), key=lambda r: (r[0], r[1]))[-12:]
    if len(y2015) != 12 or len(recent) != 12:
        raise SystemExit("CPI series incomplete")
    return {"deflator_to_2015": (sum(y2015) / 12) / (sum(v for _, _, v in recent) / 12),
            "source": "BLS CUSR0000SA0 (amendment AM-2)",
            "latest_12_months": [f"{recent[0][0]}-{recent[0][1]}", f"{recent[-1][0]}-{recent[-1][1]}"],
            "unavailable_months_skipped": sorted(skipped)}


def last_close(chart: dict, fetch_utc: dt.datetime) -> tuple[str, float] | None:
    res = chart["chart"]["result"][0]
    fetch_ny = fetch_utc.astimezone(NY).date()
    best = None
    for ts, c in zip(res.get("timestamp") or [], res["indicators"]["quote"][0].get("close") or []):
        day = dt.datetime.fromtimestamp(ts, tz=dt.timezone.utc).astimezone(NY).date()
        if c is not None and day < fetch_ny and (best is None or day > best[0]):
            best = (day, float(c))
    return (best[0].isoformat(), best[1]) if best else None


# ---------------------------------------------------------------- one company
def r4(x):
    return None if x is None else round(x, 4)


def compute(ticker: str, sub: dict, cf: dict, price: tuple[str, float], deflator: float, br: dict, run_date: dt.date) -> dict:
    ok, reason, k10 = accounting_gate(sub, cf, run_date)
    out: dict = {"ticker": ticker, "name": sub.get("name"), "cik": sub.get("cik"), "sic": sub.get("sicDescription"), "status": reason}
    if not ok:
        return out
    flags: list[str] = []
    fy0_end, fy0_accn = k10["reportDate"], k10["accessionNumber"]
    q10 = latest(recent_filings(sub), ("10-Q",))
    use_q = q10 is not None and q10["reportDate"] > fy0_end
    ann = {k: annual_series(cf, CONCEPTS[k]) for k in ("REV", "OCF", "CAPEX", "SBC", "GP", "COGS", "OPINC")}
    ann["DIL"] = annual_series(cf, CONCEPTS["DIL"], "shares")

    fy0 = {k: ann[k].get(fy0_end) for k in CORE_FLOWS}
    if any(v is None for v in fy0.values()):
        out["status"] = "NOT_EVALUABLE: missing FY0 " + ", ".join(k for k, v in fy0.items() if v is None)
        return out
    ttm, prov, basis = {}, {}, "FY0"
    if use_q:
        pairs = {k: ytd_pair(cf, CONCEPTS[k], q10["accessionNumber"], q10["reportDate"]) for k in CORE_FLOWS}
        if all(pairs.values()):
            basis = f"TTM to {q10['reportDate']}"
            for k in CORE_FLOWS:
                ttm[k] = fy0[k]["val"] + pairs[k]["cur"] - pairs[k]["prior"]
                prov[k] = {"fy0": fy0[k], "ytd": pairs[k]}
        else:
            flags.append("ttm_basis: FY0 (10-Q YTD missing for " + ", ".join(k for k, v in pairs.items() if not v) + ")")
    if basis == "FY0":
        for k in CORE_FLOWS:
            ttm[k] = fy0[k]["val"]
            prov[k] = {"fy0": fy0[k]}
    bs_accn, bs_end = (q10["accessionNumber"], q10["reportDate"]) if use_q else (fy0_accn, fy0_end)
    dil = quarter_value(cf, CONCEPTS["DIL"], bs_accn, bs_end, "shares") if use_q else None
    if dil is None:
        dil = ann["DIL"].get(fy0_end)
        if use_q:
            flags.append("DIL: latest quarter missing; FY0 annual used")
    if dil is None or dil["val"] <= 0:
        out["status"] = "NOT_EVALUABLE: diluted shares missing"
        return out
    if dil["val"] < 100_000:  # AM-5
        out["status"] = f"NOT_EVALUABLE: implausible diluted share count {dil['val']} (likely a filer scaling error; not corrected)"
        return out

    oc = ttm["OCF"] - ttm["CAPEX"] - ttm["SBC"]
    mv = price[1] * dil["val"]
    rev = ttm["REV"]
    if rev <= 0:
        out["status"] = "NOT_EVALUABLE: revenue not positive"
        return out
    rev2015 = rev / 1e6 * deflator
    rng = size_class(rev2015, br)
    dist = distribution(rng, br)
    p25, p25_flag = percentile_growth(dist, 0.25)
    p50, p50_flag = percentile_growth(dist, 0.50)

    # Q1, Q6
    q1, q6 = {}, {}
    if oc <= 0:
        q1 = {"verdict": "NOT_SOLVABLE", "why": "owner cash <= 0"}
        q6 = {"verdict": "NOT_SOLVABLE", "why": "owner cash <= 0"}
    else:
        g, gs = solve_g(oc, mv, R_BASE, Y_BASE)
        gg, ggs = solve_g(oc, mv, R_GEN, Y_GEN)
        g_real = (1 + g) / (1 + INFLATION) - 1
        share, ub = tail(dist, g_real * 100)
        v = "PLAUSIBLE" if share >= 0.25 else "DEMANDING" if share >= 0.05 else "RARE" if share >= 0.01 else "VERY_RARE"
        q1 = {"verdict": v, "g_star_nominal": r4(g), "g_star_status": gs, "g_star_real": r4(g_real),
              "share_of_size_class_at_or_above": r4(share), "share_is_upper_bound": ub,
              "g_star_generous_nominal": r4(gg), "g_star_generous_status": ggs}
        g75 = (1 + p25 / 100) * (1 + INFLATION) - 1
        g50 = (1 + p50 / 100) * (1 + INFLATION) - 1
        r75, r75s = solve_r(oc, mv, g75, Y_BASE)
        r50, r50s = solve_r(oc, mv, g50, Y_BASE)
        v6 = "BEATS_HURDLE" if r75 >= 0.10 else "INDEX_LIKE" if r75 >= 0.07 else "BELOW"
        q6 = {"verdict": v6, "return_at_upper_quartile_growth": r4(r75), "status": r75s,
              "upper_quartile_growth_nominal": r4(g75), "return_at_median_growth": r4(r50), "median_status": r50s,
              "median_growth_nominal": r4(g50)}

    # Q2
    ends = history_ends(ann["OCF"], fy0_end)
    def oc_ps(e):
        if e is None:
            return None
        parts = [ann[k].get(e) for k in ("OCF", "CAPEX", "SBC")] + [ann["DIL"].get(e)]
        if any(p is None for p in parts) or parts[3]["val"] <= 0:
            return None
        return (parts[0]["val"] - parts[1]["val"] - parts[2]["val"]) / parts[3]["val"], parts[3]["val"]
    now = oc_ps(ends[0]) if ends else None
    base_k = next((k for k in (5, 4, 3) if len(ends) > k and oc_ps(ends[k]) is not None), None)
    if oc <= 0:
        q2 = {"verdict": "NEGATIVE"}
    elif now is None or base_k is None:
        q2 = {"verdict": "INSUFFICIENT_HISTORY"}
    else:
        then = oc_ps(ends[base_k])
        dil_cagr = (now[1] / then[1]) ** (1 / base_k) - 1
        if dil_cagr > 0.02:
            v2 = "DILUTING"
        elif now[0] < then[0]:
            v2 = "SHRINKING"
        else:
            v2 = "GROWING (turned positive)" if then[0] <= 0 else "GROWING"
        q2 = {"verdict": v2, "years": base_k, "oc_per_share_fy0": r4(now[0]), "oc_per_share_base": r4(then[0]),
              "diluted_share_cagr": r4(dil_cagr)}
    q2.update({"oc_ttm_usd_m": r4(oc / 1e6), "oc_margin": r4(oc / rev), "oc_per_share_ttm": r4(oc / dil["val"])})

    # Q3 (persistence only)
    gm, om = [], []
    for e in history_ends(ann["REV"], fy0_end, 4):
        if e is None or e not in ann["REV"] or ann["REV"][e]["val"] <= 0:
            continue
        r_ = ann["REV"][e]["val"]
        gp = ann["GP"].get(e)
        gpv = gp["val"] if gp else (r_ - ann["COGS"][e]["val"] if e in ann["COGS"] else None)
        if gpv is not None:
            gm.append(gpv / r_)
        if e in ann["OPINC"]:
            om.append(ann["OPINC"][e]["val"] / r_)
    if len(om) < 3:
        q3 = {"verdict": "INSUFFICIENT_HISTORY"}
    else:
        persistent = all(x > 0 for x in om) and (len(gm) < 3 or max(gm) - min(gm) <= 0.05)
        q3 = {"verdict": "PERSISTENT_MARGINS" if persistent else "VARIABLE_MARGINS",
              "gross_margin_range": [r4(min(gm)), r4(max(gm))] if len(gm) >= 3 else None,
              "operating_margin_range": [r4(min(om)), r4(max(om))], "years": len(om),
              "gross_margin_used": len(gm) >= 3}
    q3["mechanism"] = "NOT_ASSESSED"

    # Q4
    cash = instant(cf, CONCEPTS["CASH"], bs_accn, bs_end)
    sec = instant(cf, CONCEPTS["STSEC"], bs_accn, bs_end)
    if sec is None:
        flags.append("no_securities_tag")
    ltd = instant(cf, CONCEPTS["LTD_TOTAL"], bs_accn, bs_end)
    debt_parts = {}
    if ltd:
        debt_parts["long_term"] = ltd
    else:
        nc = instant(cf, CONCEPTS["LTD_NONCUR"], bs_accn, bs_end)
        if nc:
            debt_parts["long_term_noncurrent"] = nc
            cur = instant(cf, CONCEPTS["LTD_CUR"], bs_accn, bs_end)
            if cur:
                debt_parts["long_term_current"] = cur
        else:
            cn = instant(cf, CONCEPTS["CONV_NONCUR"], bs_accn, bs_end)
            if cn:
                debt_parts["convertible_noncurrent"] = cn
                cc = instant(cf, CONCEPTS["CONV_CUR"], bs_accn, bs_end)
                if cc:
                    debt_parts["convertible_current"] = cc
    if debt_parts:
        for k in ("STB", "CP"):
            x = instant(cf, CONCEPTS[k], bs_accn, bs_end)
            if x:
                debt_parts[k] = x
    if cash is None or not debt_parts:
        q4 = {"verdict": "UNKNOWN", "why": "cash not tagged" if cash is None else "no long-term debt concept found"}
    else:
        debt = sum(p["val"] for p in debt_parts.values())
        net = cash["val"] + (sec["val"] if sec else 0) - debt
        if oc > 0:
            v4 = "STRONG" if net >= 0 else "ADEQUATE" if -net <= 3 * oc else "STRETCHED"
        else:
            v4 = "CASH_BUFFER" if net >= 0 else "AT_RISK"
        q4 = {"verdict": v4, "net_cash_usd_m": r4(net / 1e6), "debt_usd_m": r4(debt / 1e6),
              "debt_concepts": sorted(p["concept"] for p in debt_parts.values())}

    out.update({
        "status": "included", "flags": flags, "basis": basis, "fy0_end": fy0_end, "fy0_accn": fy0_accn,
        "balance_sheet": {"accn": bs_accn, "end": bs_end},
        "price": {"session": price[0], "close": price[1]},
        "inputs_usd_m": {k: r4(ttm[k] / 1e6) for k in CORE_FLOWS},
        "inputs_provenance": prov, "diluted_shares": dil,
        "market_value_usd_m": r4(mv / 1e6), "owner_cash_yield": r4(oc / mv),
        "size_class": rng["name"], "revenue_2015_usd_m": r4(rev2015),
        "size_class_upper_quartile_real_growth_pct": r4(p25), "size_class_median_real_growth_pct": r4(p50),
        "percentile_flags": [p25_flag, p50_flag],
        "Q1_price_assumes": q1, "Q2_cash_per_share": q2, "Q3_advantage_evidence": q3, "Q4_survival": q4,
        "Q5_understand": {"verdict": "YOURS", "sec_industry": sub.get("sicDescription")},
        "Q6_vs_index": q6,
    })
    out["passes_automated_checks"] = (q1.get("verdict") == "PLAUSIBLE" and q2.get("verdict") == "GROWING"
                                       and q4.get("verdict") in ("STRONG", "ADEQUATE") and q6.get("verdict") == "BEATS_HURDLE")
    return out


# ---------------------------------------------------------------- run
def main() -> None:
    br = base_rates()
    ct = json.loads(load_verified("data/six_q/raw/sec/company_tickers.json"))
    cmap = cik_map(ct)
    run_date = fetched_at("data/six_q/raw/sec/company_tickers.json").date()
    cpi = bls_deflator(load_verified("data/six_q/raw/bls/CUSR0000SA0_2015.json"),
                       load_verified("data/six_q/raw/bls/CUSR0000SA0_latest.json"))  # AM-2
    rows = {}
    ex = excluded()
    for g in universe()["groups"]:
        for t in g["tickers"]:
            if t in ex:
                rows[t] = {"ticker": t, "status": f"EXCLUDED: {ex[t]} (owner, 2026-11-10)"}
                continue
            cik = cmap.get(t.upper())
            if cik is None:
                rows[t] = {"ticker": t, "status": "NOT_CHECKED: no SEC filer"}
                continue
            sf = f"data/six_q/raw/sec/submissions/CIK{cik:010d}.json"
            cff = f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"
            if not (has_file(sf) and has_file(cff)):
                rows[t] = {"ticker": t, "cik": cik, "status": "NOT_EVALUABLE: SEC files not retrieved"}
                continue
            sub = json.loads(load_verified(sf))
            cf = json.loads(load_verified(cff))
            ok, reason, _ = accounting_gate(sub, cf, run_date)
            if not ok:
                rows[t] = {"ticker": t, "cik": cik, "name": sub.get("name"), "status": reason}
                continue
            pf = f"data/six_q/raw/prices/{t}.json"
            price = last_close(json.loads(load_verified(pf)), fetched_at(pf)) if has_file(pf) else None
            if price is None:
                rows[t] = {"ticker": t, "cik": cik, "name": sub.get("name"), "status": "NOT_EVALUABLE: price"}
                continue
            rows[t] = compute(t, sub, cf, price, cpi["deflator_to_2015"], br, run_date)
    out = {"rules": "diagnostics/six_q/SQ1_RULES.md", "influence": "SHADOW_ONLY", "run_date": run_date.isoformat(),
           "cpi": cpi, "companies": {t: rows[t] for t in sorted(rows)}}
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    write_results(out)
    print(f"{len(rows)} tickers; included {sum(1 for r in rows.values() if r['status'] == 'included')}")


def write_results(out: dict) -> None:
    cs = out["companies"]
    inc = {t: r for t, r in cs.items() if r["status"] == "included"}
    pct = lambda x: "—" if x is None else f"{x * 100:.1f}%"  # noqa: E731
    lines = ["# SQ-1 six-question check: results", "",
             f"Rules: `SQ1_RULES.md` (frozen before any data). Run date {out['run_date']}. `SHADOW_ONLY`. "
             "Alphabetical; no score, no ranking; not a buy list. Q3's mechanism and Q5 are open for every company.", "",
             f"Tickers: {len(cs)}. Checked: {len(inc)}. Not checked or not evaluable: {len(cs) - len(inc)}. "
             "Post-freeze amendments: `SQ1_AMENDMENTS.md`; read `SIXQ_READING.md` before using any row.", "",
             "| Ticker | Q1 price assumes (share of size class) | Q2 cash/share | Q3 margins | Q4 survival | Q6 return at upper-quartile growth | Passes automated checks |",
             "|---|---|---|---|---|---|---|"]
    am3 = {"ADP", "LLY", "ROP"}
    for t, r in inc.items():
        q1, q6 = r["Q1_price_assumes"], r["Q6_vs_index"]
        tl = f"{t} (AM-3)" if t in am3 else t
        q1s = q1["verdict"] + (f" ({pct(q1['share_of_size_class_at_or_above'])}{' max' if q1.get('share_is_upper_bound') else ''})" if "share_of_size_class_at_or_above" in q1 else "")
        q6s = q6["verdict"] + (f" ({pct(q6['return_at_upper_quartile_growth'])})" if "return_at_upper_quartile_growth" in q6 else "")
        lines.append(f"| {tl} | {q1s} | {r['Q2_cash_per_share']['verdict']} | {r['Q3_advantage_evidence']['verdict']} | "
                     f"{r['Q4_survival']['verdict']} | {q6s} | {'yes' if r['passes_automated_checks'] else ''} |")
    lines += ["", "## Verdict counts", ""]
    for q in ("Q1_price_assumes", "Q2_cash_per_share", "Q3_advantage_evidence", "Q4_survival", "Q6_vs_index"):
        counts: dict[str, int] = {}
        for r in inc.values():
            counts[r[q]["verdict"]] = counts.get(r[q]["verdict"], 0) + 1
        lines.append(f"- **{q}:** " + "; ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    lines += ["", "## Not checked, excluded or not evaluable", ""]
    for t, r in cs.items():
        if r["status"] != "included":
            lines.append(f"- {t}: {r['status']}")
    RESULTS.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
