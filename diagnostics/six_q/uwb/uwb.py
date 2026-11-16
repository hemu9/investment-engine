"""UW-B (UWB_RULES.md): one-command underwriting page builder.

    python3 -I -B diagnostics/six_q/uwb/uwb.py TICKER --out PAGE.html [--tag X] [--run-date YYYY-MM-DD]

Fetches what is missing (reusing any file already fetched from the same URL: SEC index files within 7 days, prices from today),
runs the approved SQ-4 / UW-1 / UW-2 machinery unchanged, writes an append-only run record (runs/<T>_<date>.json) and the page.
Stops with a message, and no page, for excluded companies, non-10-K filers and path B (compute4 not "included").
Publishing and committing stay manual. SHADOW_ONLY: not a buy or sell call, not a VALIDATED_ASYMMETRY classification.
"""

import argparse
import datetime as dt
import html
import json
import re
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
REPO = SQ.parent.parent
sys.path[:0] = [str(SQ), str(SQ / "uw1"), str(SQ / "uw2"), str(SQ / "cand"), str(SQ / "ck1"), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402
import sixq4 as s4  # noqa: E402
import sixq_fetch as f  # noqa: E402
import textify  # noqa: E402
import textsplit  # noqa: E402
sys.path.insert(0, str(SQ / "eff1"))
import bulk  # noqa: E402
import sanity  # noqa: E402

f.CAPS.update({"sec": 2400, "yahoo": 1300})
RAW = "data/six_q/raw/"
FRESH_DAYS = 7
KW = ["revenue", "guidance", "outlook", "customers", "free cash flow", "repurchase", "net revenue retention"]
CANDIDATES = "https://claude.ai/artifact/9r6NN4m8NuThG3xYXnCUEs"


class Stop(Exception):
    pass


# ------------------------------------------------------------------ data (reuse by URL, never overwrite)
def now_utc():
    return dt.datetime.now(dt.timezone.utc)


def reuse_or_get(source, url, lf, purpose, max_age_days=None, same_ny_day=False):
    best = None
    for e in s1.manifest():
        if e["http_status"] == 200 and e["url"] == url:
            t = dt.datetime.fromisoformat(e["fetched_at_utc"])
            if best is None or t > best[0]:
                best = (t, e["local_file"])
    if best:
        age_ok = max_age_days is None or (now_utc() - best[0]).days < max_age_days
        day_ok = not same_ny_day or best[0].astimezone(s1.NY).date() == now_utc().astimezone(s1.NY).date()
        if age_ok and day_ok:
            return best[1]
    if source == "sec" and max_age_days is not None:  # EFF-1: a fresh SEC bulk archive serves companyfacts/submissions without a request
        lf_bulk = bulk.try_extract(url, max_age_days)
        if lf_bulk:
            return lf_bulk
    body = f._get(source, url, lf, purpose, f.SEC_UA if source == "sec" else f.YAHOO_UA, f._excluded_ciks())
    if body is None:
        raise Stop(f"fetch failed: {url}")
    return RAW + lf


def price_chart(t):
    """A chart for t fetched today (any earlier pass), else a new one since 2019."""
    best = None
    for e in s1.manifest():
        if e["http_status"] == 200 and e["source"] == "yahoo" and f"/chart/{t}?" in e["url"] and "range=" not in e["url"]:
            tt = dt.datetime.fromisoformat(e["fetched_at_utc"])
            if tt.astimezone(s1.NY).date() == now_utc().astimezone(s1.NY).date() and (best is None or tt > best[0]):
                best = (tt, e["local_file"])
    if best:
        return best[1]
    p1 = int(dt.datetime(2019, 1, 1, tzinfo=dt.timezone.utc).timestamp())
    p2 = int(now_utc().timestamp())
    day = now_utc().astimezone(s1.NY).date().isoformat()
    return reuse_or_get("yahoo", f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1={p1}&period2={p2}&interval=1d&events=div%7Csplit",
                        f"prices/uwb/{day}/{t}.json", f"price {t} since 2019 with events (UW-B)")


def choose_exhibit(names, primary):
    """UWB_RULES 2: the ex-99.1 file; else the only .htm that is not the primary document, an R*.htm or an index file."""
    htm = [n for n in names if n.lower().endswith((".htm", ".html"))]
    ex = [n for n in htm if re.search(r"ex-?99|ex991|exhibit99|dex991", n, re.I)]
    ex = [x for x in ex if re.search(r"99.?1|991", x)] or ex
    if len(ex) == 1:
        return ex[0]
    if ex:
        return None
    rest = [n for n in htm if n != primary and not re.fullmatch(r"R\d+\.htm", n) and "index" not in n.lower()]
    return rest[0] if len(rest) == 1 else None


def release_sentences(tx, n=6):
    out = []
    for _, s in textsplit.sentences(tx, KW):
        if 40 <= len(s) <= 400 and "|" not in s and re.search(r"\$\s?\d|\d%", s) and any(re.search(r"(?<![A-Za-z])" + re.escape(k) + r"(?![A-Za-z])", s, re.I) for k in KW):
            out.append(s)
        if len(out) >= n:
            break
    return out


def gather(t, cik):
    exc = f._excluded_ciks()
    if cik in exc:
        raise Stop("excluded company")
    day = now_utc().astimezone(s1.NY).date().isoformat()
    files = {}
    for kind, url in (("submissions", f"https://data.sec.gov/submissions/CIK{cik:010d}.json"),
                      ("companyfacts", f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")):
        files[kind] = reuse_or_get("sec", url, f"sec/uwb/{day}/{kind}/CIK{cik:010d}.json", f"{kind} CIK{cik} (UW-B {t})", max_age_days=FRESH_DAYS)
    sub = json.loads(s1.load_verified(files["submissions"]))
    sig = sanity.despac_signals(sub, now_utc().astimezone(s1.NY).date())  # FX-3 D26: stop before fetching more
    if sig:
        raise Stop("path B: possible de-SPAC (D26: " + "; ".join(sig) + "). Needs a manual record (as AR-1) until a 10-K follows the merger")
    rows = s1.recent_filings(sub)
    annual = s1.latest(rows, ("10-K", "20-F", "40-F"))
    if annual is None or annual["form"] != "10-K":
        raise Stop(f"latest annual report is {annual and annual['form']}: needs a per-company plan (UWB_RULES 1)")
    r = sub["filings"]["recent"]
    i = r["accessionNumber"].index(annual["accessionNumber"])
    acc, doc = annual["accessionNumber"], r["primaryDocument"][i]
    files["10k"] = reuse_or_get("sec", f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/{doc}",
                                f"sec/filings/uwb/{t}_10k_{acc}.htm", f"10-K {t} {annual['filingDate']} (UW-B)")
    files["release"], files["release_note"] = None, "no Item 2.02 8-K"
    e = [(r["filingDate"][j], r["accessionNumber"][j], r["primaryDocument"][j]) for j in range(len(r["form"]))
         if r["form"][j] == "8-K" and "2.02" in (r["items"][j] or "").split(",")]
    if e:
        fd, acc8, prim = max(e)
        base = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc8.replace('-', '')}"
        li = reuse_or_get("sec", base + "/index.json", f"sec/filings/uwb/{t}_8k_{fd}_index.json", f"8-K index {t} {fd} (UW-B)")
        names = [x["name"] for x in json.loads(s1.load_verified(li))["directory"]["item"]]
        ex = choose_exhibit(names, prim)
        if ex:
            files["release"] = reuse_or_get("sec", f"{base}/{ex}", f"sec/filings/uwb/{t}_release_{fd}.htm", f"8-K release {t} {fd} (UW-B)")
            files["release_note"] = f"8-K of {fd}, {ex}"
        else:
            files["release_note"] = f"8-K of {fd}: no single clear release exhibit ({len(names)} files); not read"
    files["price"] = price_chart(t)
    return files


def redirect(t, cik, files):
    """Reads of the standard paths go to the chosen copies (as rescan.py), for code that loads them by path."""
    m = {f"{RAW}sec/submissions/CIK{cik:010d}.json": files["submissions"], f"{RAW}sec/companyfacts/CIK{cik:010d}.json": files["companyfacts"],
         f"{RAW}sec/filings/uw1/{t}_10k.htm": files["10k"]}
    load0, has0 = s1.load_verified, s1.has_file
    s1.load_verified = lambda lf: load0(m.get(lf, lf))
    s1.has_file = lambda lf: has0(m.get(lf, lf))
    return load0, has0


# ------------------------------------------------------------------ computation (KV-1 steps, unchanged)
def fetched(lf):
    return s1.fetched_at(lf).isoformat()


def compute(t, cik, files, run_date, price_factor=None):
    import cand_page
    import recheck_survivors as rc
    import uw1
    import uw2
    import uw2_checks
    uw1.CMAP[t] = cik
    sub = json.loads(s1.load_verified(files["submissions"]))
    cf = json.loads(s1.load_verified(files["companyfacts"]))
    br = s1.base_rates()
    cpi = s1.bls_deflator(s1.load_verified(RAW + "bls/CUSR0000SA0_2015.json"), s1.load_verified(RAW + "bls/CUSR0000SA0_latest.json"))
    chart = json.loads(s1.load_verified(files["price"]))
    price = s4.price_for_run(chart, s1.fetched_at(files["price"]), run_date)
    if price_factor:  # UWB-AM-3: price per pre-split share, so it matches the filed (pre-split) share counts
        price = (price[0], price[1] * price_factor["factor"])
    sq = s4.compute4(t, sub, cf, price, cpi["deflator_to_2015"], br, run_date)
    group = "Owner addition: " + (sub.get("sicDescription") or "company").lower()
    sq["group"] = group
    if sq.get("status") != "included":
        raise Stop(f"path B: compute4 says '{sq.get('status')}'. Needs a manual record (as CB-1)")
    r = s4.underwrite4(t, sq, "close", br, run_date)
    r["uw2"] = uw2.stress(r)
    r["uw2_checks"] = uw2_checks.check(t, r["uw2"]["owner_cash_used_usd_m"])
    g = cf["facts"]["us-gaap"]
    o, _, fyx, cur = rc.ttm(g, rc.OCF)
    cx, _, _, _ = rc.ttm(g, rc.CAPEX)
    sb, _, _, _ = rc.ttm(g, rc.SBC)
    buybacks = buybacks_window(g, rc, fyx, cur)
    sh = sorted({x["end"]: x["val"] for x in g.get("WeightedAverageNumberOfDilutedSharesOutstanding", {}).get("units", {}).get("shares", [])
                 if x.get("start") and 80 <= (dt.date.fromisoformat(x["end"]) - dt.date.fromisoformat(x["start"])).days <= 100}.items())[-5:]
    res = chart["chart"]["result"][0]
    closes = [(dt.datetime.fromtimestamp(a, s1.NY).date().isoformat(), c) for a, c in zip(res["timestamp"], res["indicators"]["quote"][0]["close"]) if c is not None]
    import ck1
    ck1.CIK, ck1.sub = cik, (lambda: sub)
    ins = ck1.insiders()
    out = {"rules": "UWB_RULES.md", "rules_commit": rules_commit(), "price_factor": price_factor, "influence": "SHADOW_ONLY", "ticker": t, "cik": cik, "name": sub.get("name"),
           "exchange": (sub.get("exchanges") or [""])[0], "sic": sub.get("sicDescription"), "run_date": run_date.isoformat(),
           "files": {k: ({"file": v, "fetched_utc": fetched(v)} if k != "release_note" and v else v) for k, v in files.items()},
           "sq": sq, "uw": r, "d15_note": cand_page.d15_note(t),
           "recheck": {"window": [fyx, cur], "owner_cash_m": round((o - cx - sb) / 1e6, 1), "stored_m": sq["owner_cash_usd_m"]["strict"]},
           "buybacks": buybacks,
           "diluted_shares_m_last5q": [(e, round(v / 1e6, 1)) for e, v in sh],
           "price_history": {"first": closes[0], "high": max(closes, key=lambda x: x[1]), "low": min(closes, key=lambda x: x[1]), "last": closes[-1]},
           "valuation_history": vh(r, closes, g), "insiders": {k: v for k, v in ins.items() if k != "purchase_detail"},
           "price_requires": price_requires(sq, r)}
    u2 = r["uw2"]
    out["asymmetric"] = {"lopsided_on_price": bool(r["lopsided_on_price"]),
                         "survives_stress": (u2["uw1_bear_return_10y"] or -1) > 0 and (u2["S2_bear_return_from_mean3"] or -1) > 0}
    pp = sq.get("prepayments_d6")  # FX-2 D6: the shrinking case must also hold on owner cash excluding the prepayment change
    if pp:
        oc_ex = pp["owner_cash_ex_prepayments_usd_m"] * 1e6
        r_ex = s1.solve_r(oc_ex, sq["market_value_usd_b"] * 1e9, -0.03, 0.07)[0] if oc_ex > 0 else None
        pp["bear_return_10y_ex_prepayments"] = r_ex
        out["asymmetric"]["survives_stress"] = out["asymmetric"]["survives_stress"] and (r_ex or -1) > 0
    out["prepayments_d6"] = pp
    out["asymmetric"]["answer"] = out["asymmetric"]["lopsided_on_price"] and out["asymmetric"]["survives_stress"]
    out["vm"] = vm_view(cf, sub, sq, price, cpi, br, run_date)
    out["sanity_flags"] = sanity.flags(sq, sub, cf, r, run_date)  # EFF-1: warnings only; the verdict is unchanged
    if files.get("release"):
        tx = re.sub(r"\s+", " ", textify.render(s1.load_verified(files["release"])))
        sents = release_sentences(tx)
        assert all(x in tx for x in sents)
        out["release_sentences"] = sents
    return out


def buybacks_window(g, rc, fy_end, cur_end):
    """UWB-AM-1: buybacks only over the owner-cash window. A 12-month figure whose window differs (untagged years) is not used;
    the latest year-to-date figure ending at the same date is shown instead, labelled; otherwise not determinable."""
    v, _, fy, cur = rc.ttm(g, ["PaymentsForRepurchaseOfCommonStock"])
    if v is not None and fy == fy_end and cur == cur_end:
        return {"usd_m": round(v / 1e6, 1), "basis": "12 months", "window_end": cur or fy}
    end = cur_end or fy_end
    ytd = [x for x in g.get("PaymentsForRepurchaseOfCommonStock", {}).get("units", {}).get("USD", []) if x.get("start") and x["end"] == end
           and fy_end and x["start"] == (dt.date.fromisoformat(fy_end) + dt.timedelta(days=1)).isoformat()]
    if ytd:
        x = max(ytd, key=lambda x: x["filed"])
        return {"usd_m": round(x["val"] / 1e6, 1), "basis": f"year to date ({x['start']} to {x['end']})", "window_end": end}
    return {"usd_m": None, "basis": "not determinable from the tags", "window_end": None}


TYPE_WORDS = {"DEFAULT": "a steady business (no special type applies)", "CYCLICAL": "cyclical (revenue fell 10% or more in at least one of the last 10 years)",
              "FAST_GROWER": "a fast grower (revenue up 20%+ a year over three years, thin owner cash)", "UTILITY": "a regulated utility",
              "COMMODITY": "a commodity producer", "CONTRACTED_INFRA": "contract-backed infrastructure (backlog of 3+ years' revenue, heavy debt or leases)",
              "BANK": "a bank", "INSURER": "an insurer", "REIT": "a REIT", "OTHER_FINANCIAL": "a financial company (no method)",
              "PRE_REVENUE": "pre-revenue (out of scope)"}
METHOD_WORDS = {"VM-D": "average owner-cash margin of the last three years, applied to current revenue",
                "VM-Y": "median owner-cash margin over the last 6-10 years (mid-cycle), applied to current revenue",
                "VM-K": "median owner-cash margin over 8-10 years (mid-cycle), applied to current revenue",
                "VM-F": "a 10-year path: growth fades from its recent rate to its industry's, and the owner-cash margin moves to mature companies' level in its industry",
                "VM-T": "the fast-grower path, with revenue at least its backlog spread over five years",
                "VM-U": "dividend yield plus growth of the assets it earns on", "VM-B": "return on tangible equity against price ÷ tangible book",
                "VM-I": "return on equity against price ÷ book", "VM-R": "operating cash yield plus modest growth"}


def vm_view(cf, sub, sq, price, cpi, br, run_date):
    """UWB-AM-2 (VM_PLAN section 5): the company's type and type method beside today's method, with the type's test verdict."""
    sys.path.insert(0, str(SQ / "vm"))
    import vm
    bf = sorted((SQ / "vm").glob("bench_*.json"))
    bench = json.loads(bf[-1].read_text()) if bf else None
    m = vm.metrics(cf, run_date, sub.get("sic"), price[1], cpi["deflator_to_2015"], br, shares_override=sq["shares_m"] * 1e6)
    if m.get("status") != "ok":
        return {"status": m.get("status")}
    typ, flags = vm.classify(m)
    e = vm.estimates(m, typ, flags, bench)
    ev = json.loads((SQ / "vm" / "vm_eval.json").read_text())["report"]["by_type"].get(typ, {})
    return {"status": "ok", "type": typ, "flags": flags, "method": e["method"], "est": e["est"], "G0": e["G0"], "inputs": e["inputs"],
            "bench": bf[-1].name if bf else None, "test_paired": ev.get("paired_vs_G0"), "test_alone": ev.get("alone")}


def vm_section(v):
    if not v or v.get("status") != "ok":
        return "<p class='note'>Not available for this company.</p>"
    est = v["est"]["r"] if v.get("est") else None
    g0 = v["G0"]["r"] if v.get("G0") else None
    code = (v["method"] or "").split(" ")[0]
    meth = METHOD_WORDS.get(code, "no method for this type")
    acq = " It is also flagged as an <strong>acquirer</strong> (acquisitions at least half of operating cash over three years), so average acquisition spending is subtracted." if "ACQUIRER" in v["flags"] and "VM-A" in (v["method"] or "") else ""
    tp, ta = v.get("test_paired") or {}, v.get("test_alone") or {}
    tgt = ""
    if code in ("VM-F", "VM-T"):
        tgt = f" Targets used: growth fading to {pc(v['inputs']['g_ind'], 1, False)} a year and an owner-cash margin of {pc(v['inputs']['m_ind'], 1, False)} by year 10 ({html.escape(v['bench'] or '')})."
    return (f"<p>By our type rules, this is <strong>{html.escape(TYPE_WORDS.get(v['type'], v['type']))}</strong>. "
            f"The method for that type values it on {html.escape(meth)}.{acq}{tgt}</p>"
            f"<div class='table-box'><table style='min-width:480px'><tr><th>Base-case yearly return over 10 years at today's price</th><th class='r'>Estimate</th></tr>"
            f"<tr><td>Type method ({html.escape(v['method'] or '—')})</td><td class='r'><strong>{pc(est)}</strong></td></tr>"
            f"<tr><td>Today's method on the same inputs (12-month owner cash, typical growth for its size)</td><td class='r'>{pc(g0)}</td></tr></table></div>"
            f"<p class='note'><strong>How much to trust it:</strong> in our historical test (VM-1, 2017–2021), this type's method was "
            f"<em>{html.escape(tp.get('verdict', 'not tested'))}</em> against today's method (n {tp.get('n', 0)}), and "
            f"<em>{html.escape(ta.get('verdict', 'not tested'))}</em> on its own. Today's method itself was not shown to predict five-year results. "
            f"Read both numbers as framings of what the price assumes, not forecasts.</p>")


def vh(r, closes, g):
    past = []
    for fy_end, h in sorted(r["history"].items()):
        xs = [x for x in g.get(r["concepts"]["ocf"], {}).get("units", {}).get("USD", []) if x["end"] == fy_end and x.get("form", "").startswith("10-K")
              and x.get("start") and 350 <= (dt.date.fromisoformat(fy_end) - dt.date.fromisoformat(x["start"])).days <= 380]
        fd = min((x["filed"] for x in xs), default=None)
        ocps = h.get("owner_cash_per_share")
        px = next(((d, p) for d, p in closes if fd and d >= fd), None)
        if fd and px and fd >= closes[0][0]:
            past.append({"fy": fy_end[:4], "filed": fd, "price": round(px[1], 2), "ocps": ocps, "multiple": round(px[1] / ocps, 1) if ocps and ocps > 0 else None})
    oc = r["uw2"]["owner_cash_used_usd_m"]
    today = round(r["market_value_usd_b"] * 1e3 / oc, 1) if oc > 0 else None
    m = [x["multiple"] for x in past if x["multiple"]]
    return {"today": today, "past": past, "past_low": min(m) if m else None, "past_median": statistics.median(m) if m else None, "past_high": max(m) if m else None}


def price_requires(sq, uw):
    mv = sq["market_value_usd_b"] * 1000
    need = mv * 1.10 ** 10 / 20
    rev = sq["ttm_usd_m"]["REV"]
    fy = sorted(uw["history"])
    rows = []
    cases = [("Typical growth for its size (UW-1 base)", uw["scenarios"]["base"]["growth"]), ("Top-quarter growth for its size (UW-1 bull)", uw["scenarios"]["bull"]["growth"])]
    if len(fy) >= 2 and uw["history"][fy[-2]].get("revenue_usd_m"):
        cases.append((f"Its fiscal {fy[-1][:4]} growth kept up", uw["history"][fy[-1]]["revenue_usd_m"] / uw["history"][fy[-2]]["revenue_usd_m"] - 1))
    for case, g in cases:
        r10 = rev * (1 + g) ** 10
        rows.append({"case": case, "growth": round(g, 4), "revenue_y10_usd_m": round(r10, 1), "owner_cash_margin_needed": round(need / r10, 4) if r10 > 0 else None})
    return {"owner_cash_needed_year10_usd_m": round(need, 1), "rows": rows, "ttm_revenue_usd_m": rev,
            "owner_cash_margin_ttm": round(sq["owner_cash_usd_m"]["strict"] / rev, 4),
            "cash_before_stock_pay_margin_ttm": round((sq["ttm_usd_m"]["OCF"] - sq["ttm_usd_m"]["CAPEX"]) / rev, 4),
            "sbc_share_of_revenue_ttm": round(sq["ttm_usd_m"]["SBC"] / rev, 4)}


def rules_commit():
    try:
        return subprocess.run(["git", "-C", str(REPO), "log", "-1", "--format=%h", "--", "diagnostics/six_q/uwb/UWB_RULES.md"],
                              capture_output=True, text=True, timeout=20).stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


# ------------------------------------------------------------------ page (fixed wording rules; UWB_RULES 5)
def pc(x, dp=1, sign=True):
    return "—" if x is None else (("−" if x < 0 else "+" if sign else "") + f"{abs(x) * 100:.{dp}f}%")


def m(x):
    return "—" if x is None else ("−" if x < 0 else "") + (f"${abs(x) / 1000:,.2f}B" if abs(x) >= 1000 else f"${abs(x):,.0f}M")


def verdict(a, oc_m=None):
    if oc_m is not None and oc_m <= 0:  # FX-3 D27: a lower price would not make it pass
        return "Can't be priced on today's cash."
    if a["answer"]:
        return "Yes, on these numbers."
    if a["lopsided_on_price"]:
        return "Lopsided on price, but it fails the stress test."
    return "No, not at this price."


def page(o):
    sys.path.insert(0, str(SQ))
    import ai_page
    import uw1_page as up
    t, sq, uw, pr, vhx, ins = o["ticker"], o["sq"], o["uw"], o["price_requires"], o["valuation_history"], o["insiders"]
    u2, sc, a = uw["uw2"], uw["scenarios"], o["asymmetric"]
    G = sq["group"]
    ai_page.NAMES[t] = o["name"]
    up.SHORT[G] = (o["sic"] or "Company").capitalize()
    up.QUESTION[G] = "What would have to go right for owner cash to grow fast enough to justify the price, and what could stop it?"
    card = up.card(t, uw)
    mv = sq["market_value_usd_b"] * 1000
    oc = sq["owner_cash_usd_m"]["strict"]
    # answer
    p1 = [f"<strong>{verdict(a, oc)}</strong>"]
    if oc <= 0:
        p1.append(f"It can't be priced on today's cash: owner cash over the past 12 months was {m(oc)}, against a market value of {m(mv)}.")
    else:
        p1.append(f"Owner cash over the past 12 months was {m(oc)}, against a market value of {m(mv)}: about {vhx['today']:.0f}× (a {pc(oc / mv, 1, False)} yield).")
    if sc["bear"]["return_10y"] is not None:
        p1.append(f"Over ten years, the bad case returns about {pc(sc['bear']['return_10y'])} a year, the typical case {pc(sc['base']['return_10y'])} and the good case {pc(sc['bull']['return_10y'])}.")
    p1.append("To count as lopsided, the bad case has to make money and the good case has to reach 15% a year. To survive the stress test, the bad case must also make money starting from its three-year average owner cash, and from owner cash without the year's change in customer prepayments.")
    pp = o.get("prepayments_d6")
    if pp:
        p1.append(f"Customer prepayments changed by {m(pp['change_usd_m'])} over the year ({pp['from']} to {pp['to']}). Without that, owner cash would be {m(pp['owner_cash_ex_prepayments_usd_m'])}, and the bad case would return {pc(pp.get('bear_return_10y_ex_prepayments')) if pp.get('bear_return_10y_ex_prepayments') is not None else 'nothing computable'} a year.")
    if u2.get("S1_status") == "solved" and oc > 0:
        s1x = u2["S1_breakeven_yearly_change"]
        p1.append(f"Owner cash would have to grow about {pc(s1x, 0, False)} a year just to get your money back." if s1x > 0
                  else f"Owner cash could shrink about {pc(-s1x, 0, False)} a year and you'd still get your money back.")
    if a["lopsided_on_price"] and u2.get("S2_bear_return_from_mean3") is None:
        p1.append("The stress test can't be run, because the three-year average owner cash is not positive.")
    rq = pr["rows"]
    p2 = (f"<strong>What the price needs:</strong> a 10% yearly return needs about {m(pr['owner_cash_needed_year10_usd_m'])} of owner cash a year by year 10. "
          f"At typical growth for its size that's {pc(rq[0]['owner_cash_margin_needed'], 0, False)} of revenue; at top-quarter growth, {pc(rq[1]['owner_cash_margin_needed'], 0, False)}"
          + (f"; if it kept up its latest year's growth ({pc(rq[2]['growth'], 0, False)}), {pc(rq[2]['owner_cash_margin_needed'], 0, False)}" if len(rq) > 2 and rq[2]["owner_cash_margin_needed"] is not None else "")
          + f". Today it keeps {pc(pr['owner_cash_margin_ttm'], 1, False)} of revenue as owner cash ({pc(pr['cash_before_stock_pay_margin_ttm'], 1, False)} before stock pay).")
    q4 = sq["Q4"]
    nc = q4.get("net_cash_usd_m")
    lead = "Net cash or debt: not determinable from the tags." if nc is None else f"{'Net cash' if nc >= 0 else 'Net debt'} of {m(abs(nc))}."
    if q4["label"] not in ("Net cash", "Net debt"):
        lead += f" The screen's debt label: {html.escape(q4['label'])}."
    bal = [lead + (html.escape(o["d15_note"]) if o["d15_note"] else "")]
    bk = o["buybacks"]
    if bk["usd_m"]:
        bal.append(f"Buybacks of {m(bk['usd_m'])} ({html.escape(bk['basis'])}), {pc(bk['usd_m'] / mv, 1, False)} of its value.")
    elif bk["usd_m"] == 0:
        bal.append(f"No buybacks ({html.escape(bk['basis'])}).")
    else:
        bal.append("Buybacks: not determinable from the tagged data.")
    sh = o["diluted_shares_m_last5q"]
    if len(sh) >= 5:
        bal.append(f"Diluted share count: {sh[0][1]:,.1f}M a year earlier ({sh[0][0]}), {sh[-1][1]:,.1f}M now ({sh[-1][0]}), {pc(sh[-1][1] / sh[0][1] - 1)}.")
    bal.append(f"Insiders (Forms 4 filed Oct 2025–Sep 2026): {ins['purchases_n']} open-market purchase{'s' if ins['purchases_n'] != 1 else ''} ({m(ins['purchases_usd'] / 1e6)}) and {ins['sales_n']} sale{'s' if ins['sales_n'] != 1 else ''} ({m(ins['sales_usd'] / 1e6)}).")
    ph = o["price_history"]
    bal.append(f"Price ${sq['price']['close']:,.2f}. In the price data from {ph['first'][0]}: first close ${ph['first'][1]:,.2f}, high ${ph['high'][1]:,.2f} ({ph['high'][0]}), low ${ph['low'][1]:,.2f} ({ph['low'][0]}).")
    req = "".join(f"<tr><td>{html.escape(r['case'])}</td><td class='r'>{pc(r['growth'])}</td><td class='r'>{m(r['revenue_y10_usd_m'])}</td><td class='r'><strong>{pc(r['owner_cash_margin_needed'], 0, False)}</strong></td></tr>" for r in rq)
    past = "; ".join(f"{x['fy']}: {x['multiple']:.0f}×" for x in vhx["past"] if x["multiple"]) or "none with positive owner cash"
    rel = o.get("release_sentences") or []
    rel_html = ("<ul>" + "".join(f"<li>“{html.escape(s)}”</li>" for s in rel) + "</ul>") if rel else "<p class='note'>No results release was read.</p>"
    care = ([f"<strong>Split correction:</strong> prices on this page are per pre-split share (the market price × {o['price_factor']['factor']:g}), because the share counts in the latest filings predate a stock split. {html.escape(o['price_factor']['source'])}. Without this, the market value would be wrong by that factor (UWB-AM-3, defect D24)."] if o.get("price_factor") else []) + [f"<strong>Data:</strong> SEC data fetched {o['files']['companyfacts']['fetched_utc'][:10]}; price {html.escape(str(sq['price']))}; latest results release: {html.escape(o['files']['release_note'])}."]
    if sq.get("Q2") == "Diluting" and len(sh) >= 5 and sh[-1][1] < sh[0][1]:
        care.append("<strong>“Diluting” on the card</strong> describes the fiscal-year history. The diluted share count has fallen over the last year (see above).")
    if not uw["backing"].get("buybacks_ttm_usd_m") and bk["usd_m"]:
        care.append(f"<strong>The card's buybacks line</strong> uses UW-1's tags, which miss these: the filings show {m(bk['usd_m'])} ({html.escape(bk['basis'])}).")
    care += ["<strong>Our historical test</strong> of this screen, since independently reviewed, found no consistent edge for companies that pass it. Passing means “worth a look”, not “likely to beat the market”.",
             "<strong>Built automatically</strong> by the UW-B page builder from fixed rules, with no hand-written judgment. Not independently reviewed.",
             "<strong>Not covered:</strong> customer and investor commitments (validation), competition, and anything outside the filings."]
    tpl = (SQ / "uw1" / "uw1_template.html").read_text()
    style = tpl[tpl.index("<style>"):tpl.index("</style>") + 8]
    title = re.sub(r"[^A-Za-z0-9 ]", "", o["name"]).strip().split()
    doc = f'''<title>{html.escape(" ".join(title[:2]))} Underwriting</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
{style}
<div class="wrap">
  <header>
    <div class="eyebrow">Underwriting · research only, not advice</div>
    <h1>{html.escape(o['name'])} ({html.escape(o['exchange'])}: {t}): is it lopsided?</h1>
    <div class="meta"><span>Close ${sq['price']['close']:,.2f} · {html.escape(str(sq['price'].get('session')))}</span><span>Market value ${sq['market_value_usd_b']:,.1f}B</span><span>Figures: {html.escape(str(sq.get('basis')))}</span><span><a href="{CANDIDATES}">Candidates page</a></span></div>
  </header>
  <section class="answer" aria-label="The answer">
    <h2>The answer in brief</h2>
    <p>{" ".join(p1)}</p>
    <p>{p2}</p>
    <ul>{"".join(f"<li>{x}</li>" for x in bal)}</ul>
    <p class="note">A starting point for research, not a buy or sell call.</p>
  </section>
  <section>
    <h2>What the price requires</h2>
    <p>Owner cash needed in year 10 for a 10% yearly return, if the business is then valued at 20× that cash: <strong>{m(pr['owner_cash_needed_year10_usd_m'])}</strong>. Here it is as a share of year-10 revenue:</p>
    <div class="table-box"><table style="min-width:560px"><tr><th>Revenue grows at</th><th class="r">A year</th><th class="r">Year-10 revenue</th><th class="r">Owner cash needed, as a share of revenue</th></tr>{req}</table></div>
    <p class="note">Shares above 100% are impossible: ordinary growth can't get there.</p>
  </section>
  <section>
    <h2>The latest results release, in the company's words</h2>
    <p class="note">Sentences picked automatically by fixed rules (numbers plus keywords), each checked word for word against the release.</p>
    {rel_html}
  </section>
  <section>
    <h2>Valuation by company type</h2>
    {vm_section(o.get("vm"))}
  </section>
  <section class="cards-list">
    {card}
  </section>
  <section class="prose">
    <h2>Against its own past</h2>
    <p>Price ÷ owner cash per share on the day each annual report was filed: {past}. Today: {"—" if vhx['today'] is None else f"{vhx['today']:.0f}×"}.</p>
    <h2>Read with care</h2>
    <ul>{"".join(f"<li>{x}</li>" for x in care)}</ul>
    <p class="note">Research only. Not a recommendation to buy, hold or sell.</p>
  </section>
  <footer>
    <div><strong>Sources:</strong> SEC filings and XBRL data, SEC Form 3/4/5 data sets, Yahoo Finance prices (not an official exchange price), <em>The Base Rate Book</em> (Credit Suisse, 2016).</div>
    <div><strong>Record:</strong> <code>diagnostics/six_q/uwb/runs/{t}_{o['run_date']}.json</code>, rules <code>UWB_RULES.md</code> at {o['rules_commit']}, branch <code>research/six-question-pass</code>.</div>
  </footer>
</div>'''
    return doc.replace("$-", "−$")


def summary(o):
    sq, uw, a = o["sq"], o["uw"], o["asymmetric"]
    s = uw["scenarios"]
    return (f"{o['ticker']} {o['name']}: {verdict(a, sq['owner_cash_usd_m']['strict'])} price ${sq['price']['close']} ({sq['price'].get('session')}), MV ${sq['market_value_usd_b']:.2f}B, "
            f"owner cash ${sq['owner_cash_usd_m']['strict']}M ({o['valuation_history']['today']}x); bear/base/bull "
            f"{s['bear']['return_10y']}/{s['base']['return_10y']}/{s['bull']['return_10y']}; S1 {uw['uw2']['S1_breakeven_yearly_change']}; "
            f"S2 {uw['uw2']['S2_bear_return_from_mean3']}; net cash ${sq['Q4'].get('net_cash_usd_m')}M; buybacks {o['buybacks']}; "
            f"insiders P {o['insiders']['purchases_n']} / S {o['insiders']['sales_n']} (${o['insiders']['sales_usd']:,})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ticker")
    ap.add_argument("--out", required=True)
    ap.add_argument("--tag", default="")
    ap.add_argument("--run-date", default=None)
    ap.add_argument("--price-factor", default=None, help="UWB-AM-3: FACTOR:source, price per pre-split share when filed share counts predate a split")
    a = ap.parse_args()
    t = a.ticker.upper()
    run_date = dt.date.fromisoformat(a.run_date) if a.run_date else now_utc().astimezone(s1.NY).date()
    rec = HERE / "runs" / f"{t}_{run_date.isoformat()}{'_' + a.tag if a.tag else ''}.json"
    if rec.exists():
        sys.exit(f"{rec.name} exists; run records are append-only (use --tag)")
    try:
        if t in s1.excluded():
            raise Stop("excluded company")
        ct = json.loads(s1.load_verified(RAW + "sec/company_tickers.json"))
        cik = next((int(v["cik_str"]) for v in ct.values() if v["ticker"].upper() == t), None)
        if cik is None:
            raise Stop("ticker not in SEC company_tickers.json")
        files = gather(t, cik)
        load0, has0 = redirect(t, cik, files)
        try:
            pf = None
            if a.price_factor:
                fac, src = a.price_factor.split(":", 1)
                pf = {"factor": float(fac), "source": src}
            o = compute(t, cik, files, run_date, pf)
        finally:
            s1.load_verified, s1.has_file = load0, has0
    except Stop as e:
        sys.exit(f"UW-B stopped for {t}: {e}")
    rec.parent.mkdir(exist_ok=True)
    rec.write_text(json.dumps(o, indent=1, sort_keys=True, default=str) + "\n")
    Path(a.out).write_text(page(o))
    print("record", rec.relative_to(REPO), "| page", a.out)
    sys.path.insert(0, str(SQ / "catalog"))
    import catalog  # UWB-AM-4: keep the results catalog current after every run
    catalog.build()
    print(summary(o))
    for fl in o.get("sanity_flags") or []:
        print(f"  CHECK {fl['flag']}: {fl['detail']}")


if __name__ == "__main__":
    main()
