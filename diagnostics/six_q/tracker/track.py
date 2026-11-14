"""AT-1 (AT1_PLAN.md): thesis tracker. Signals S1-S6 at every 10-Q/10-K filing in the last 3 years (point in time), default conditions,
append-only run record and an owner page.

    python3 -I -B diagnostics/six_q/tracker/track.py TICKER --out PAGE.html [--tag X]
"""

import argparse
import datetime as dt
import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ / "uwb"), str(SQ / "vm"), str(SQ / "bt1"), str(SQ), str(SQ / "uw1"), str(SQ / "cand")]
import uwb  # noqa: E402
import vm  # noqa: E402
import bt1  # noqa: E402
import sixq as s1  # noqa: E402
import sixq3 as s3  # noqa: E402
import sixq4 as s4  # noqa: E402

RAW = "data/six_q/raw/"
THESIS = {"ADBE": "Adobe is priced to shrink (QR-1: implied owner-cash growth about −2% a year). The question is whether AI erodes its business faster than that, or not at all."}


def d(x):
    return dt.date.fromisoformat(x)


def quarters(g, concepts):
    """{quarter end: value}: 3-month facts, plus fiscal Q4 derived as fiscal year minus the 9-month year-to-date of the same year."""
    q, fy, ytd9 = {}, {}, {}
    for c in concepts:
        for x in g.get(c, {}).get("units", {}).get("USD", []):
            if not x.get("start"):
                continue
            n = (d(x["end"]) - d(x["start"])).days
            key = (x["start"], x["end"])
            if 80 <= n <= 100:
                q.setdefault(x["end"], (x["val"], x["filed"]))
                if x["filed"] > q[x["end"]][1]:
                    q[x["end"]] = (x["val"], x["filed"])
            elif 350 <= n <= 380:
                fy.setdefault(key, x["val"])
            elif 260 <= n <= 285:
                ytd9.setdefault(key, x["val"])
        if q:
            break
    out = {k: v[0] for k, v in q.items()}
    for (s, e), v in fy.items():
        if e not in out:
            nine = next((v9 for (s9, e9), v9 in ytd9.items() if s9 == s), None)
            if nine is not None:
                out[e] = v - nine
    return out


def yoy(series, end):
    ago = next((k for k in series if 355 <= (d(end) - d(k)).days <= 375), None)
    return (series[end] / series[ago] - 1) if ago and series[ago] else None


def latest_instant(g, concept, by):
    xs = [x for x in g.get(concept, {}).get("units", {}).get("USD", []) if not x.get("start") and x["end"] <= by]
    pts = {}
    for x in xs:
        if x["end"] not in pts or x["filed"] > pts[x["end"]][1]:
            pts[x["end"]] = (x["val"], x["filed"])
    return {k: v[0] for k, v in pts.items()}


def diluted(g):
    xs = [x for x in g.get("WeightedAverageNumberOfDilutedSharesOutstanding", {}).get("units", {}).get("shares", []) if x.get("start")]
    q = [x for x in xs if 80 <= (d(x["end"]) - d(x["start"])).days <= 100]
    pool = q or xs
    if not pool:
        return None, None
    x = max(pool, key=lambda x: (x["end"], x["filed"]))
    return x["val"], x["end"]


def signals_at(cf, F, sic, br, deflator):
    cft = bt1.pit_cf(cf, F)
    g = cft["facts"].get("us-gaap", {})
    rev = quarters(g, s3.REV)
    gp = quarters(g, ["GrossProfit"])
    out = {"as_of": F.isoformat()}
    if rev:
        e = max(rev)
        out["quarter_end"] = e
        out["S1_revenue_growth"] = yoy(rev, e)
        if e in gp and rev[e]:
            m_now = gp[e] / rev[e]
            ago = next((k for k in rev if 355 <= (d(e) - d(k)).days <= 375), None)
            out["gross_margin"] = m_now
            out["S4_gross_margin_change_pts"] = (m_now - gp[ago] / rev[ago]) * 100 if ago and ago in gp and rev[ago] else None
    rpo = latest_instant(g, "RevenueRemainingPerformanceObligation", F.isoformat())
    if rpo:
        e = max(rpo)
        out["rpo"] = rpo[e]
        out["S2_rpo_growth"] = yoy(rpo, e)
    m = vm.metrics(cft, F, sic, None, deflator, br)
    sh, sh_end = diluted(g)
    oc = m["ttm"]["oc"] if m.get("status") == "ok" else None
    out.update({"owner_cash_ttm": oc, "diluted_shares": sh, "shares_end": sh_end, "owner_cash_per_share": oc / sh if oc is not None and sh else None,
                "ttm_window": m["ttm"].get("window") if m.get("status") == "ok" else None})
    return out, m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ticker")
    ap.add_argument("--out", required=True)
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    t = a.ticker.upper()
    today = uwb.now_utc().astimezone(s1.NY).date()
    rec = HERE / "runs" / f"{t}_{today.isoformat()}{'_' + a.tag if a.tag else ''}.json"
    if rec.exists():
        sys.exit(f"{rec.name} exists; tracker records are append-only (use --tag)")
    ct = json.loads(s1.load_verified(RAW + "sec/company_tickers.json"))
    cik = next(int(v["cik_str"]) for v in ct.values() if v["ticker"].upper() == t)
    day = today.isoformat()
    lf_s = uwb.reuse_or_get("sec", f"https://data.sec.gov/submissions/CIK{cik:010d}.json", f"sec/uwb/{day}/submissions/CIK{cik:010d}.json", f"submissions CIK{cik} (AT-1 {t})", max_age_days=1)
    lf_c = uwb.reuse_or_get("sec", f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json", f"sec/uwb/{day}/companyfacts/CIK{cik:010d}.json", f"companyfacts CIK{cik} (AT-1 {t})", max_age_days=1)
    lf_p = uwb.price_chart(t)
    sub, cf = json.loads(s1.load_verified(lf_s)), json.loads(s1.load_verified(lf_c))
    sic = int(sub.get("sic") or 0)
    br = s1.base_rates()
    cpi = s1.bls_deflator(s1.load_verified(RAW + "bls/CUSR0000SA0_2015.json"), s1.load_verified(RAW + "bls/CUSR0000SA0_latest.json"))
    r = sub["filings"]["recent"]
    filings = sorted({r["filingDate"][i] for i in range(len(r["form"])) if r["form"][i] in ("10-Q", "10-K") and r["filingDate"][i] >= (today - dt.timedelta(days=3 * 366)).isoformat()})
    hist = []
    for fdate in filings:
        s, _ = signals_at(cf, d(fdate), sic, br, cpi["deflator_to_2015"])
        s["filed"] = fdate
        hist.append(s)
    for i, h in enumerate(hist):  # S3 and S5: against the filing about a year earlier
        prev = next((p for p in reversed(hist[:i]) if 330 <= (d(h["filed"]) - d(p["filed"])).days <= 400), None)
        h["S3_owner_cash_per_share_change"] = (h["owner_cash_per_share"] / prev["owner_cash_per_share"] - 1) if prev and h.get("owner_cash_per_share") and prev.get("owner_cash_per_share") and prev["owner_cash_per_share"] > 0 else None
        h["S5_share_count_change"] = (h["diluted_shares"] / prev["diluted_shares"] - 1) if prev and h.get("diluted_shares") and prev.get("diluted_shares") else None
    # S6: price cushion today
    chart = json.loads(s1.load_verified(lf_p))
    price = s4.price_for_run(chart, s1.fetched_at(lf_p), today)
    now, m = signals_at(cf, today, sic, br, cpi["deflator_to_2015"])
    sh = now["diluted_shares"]
    oc = now["owner_cash_ttm"]
    mean3 = [y["oc"] for y in m["years"][:3] if y["oc"] is not None]
    lims = []
    if oc and oc > 0:
        lims += [s1.pv(oc, -0.03, 0.0, 0.07), s1.pv(oc, m["g_bull"], 0.15, 0.04)]
    if len(mean3) == 3 and sum(mean3) > 0:
        lims.append(s1.pv(sum(mean3) / 3, -0.03, 0.0, 0.07))
    passing_price = min(lims) / sh if lims and sh else None
    s6 = {"price": price[1], "price_label": price[0], "passing_price": passing_price, "cushion": (passing_price / price[1] - 1) if passing_price else None}
    # conditions on the last two filings
    last2 = hist[-2:]
    two = lambda k, f: len(last2) == 2 and all(x.get(k) is not None and f(x[k]) for x in last2)  # noqa: E731
    L = hist[-1] if hist else {}
    weak = {"S1 below +3% two filings in a row": two("S1_revenue_growth", lambda v: v < 0.03),
            "S2 contracted revenue shrinking": L.get("S2_rpo_growth") is not None and L["S2_rpo_growth"] < 0,
            "S3 owner cash per share down two filings in a row": two("S3_owner_cash_per_share_change", lambda v: v < 0),
            "S4 gross margin down 3+ points": L.get("S4_gross_margin_change_pts") is not None and L["S4_gross_margin_change_pts"] <= -3}
    sell = {"S2 below 0 two filings in a row": two("S2_rpo_growth", lambda v: v < 0), "S3 below 0 two filings in a row": two("S3_owner_cash_per_share_change", lambda v: v < 0)}
    strong = {"S1 ≥ 8%": (L.get("S1_revenue_growth") or -1) >= 0.08, "S2 ≥ 8%": (L.get("S2_rpo_growth") or -1) >= 0.08, "S3 above 0": (L.get("S3_owner_cash_per_share_change") or -1) > 0}
    status = {"weakening": any(weak.values()), "sell_rule_triggered": any(sell.values()), "strengthening": all(strong.values()),
              "no_longer_passes_on_price": bool(passing_price and price[1] > passing_price)}
    out = {"plan": "AT1_PLAN.md", "influence": "SHADOW_ONLY", "ticker": t, "name": sub.get("name"), "run_date": today.isoformat(), "thesis": THESIS.get(t),
           "files": {"submissions": lf_s, "companyfacts": lf_c, "price": lf_p}, "history": hist, "S6": s6,
           "conditions": {"weakening": weak, "sell_rule": sell, "strengthening": strong}, "status": status}
    rec.parent.mkdir(exist_ok=True)
    rec.write_text(json.dumps(out, indent=1, default=str) + "\n")
    Path(a.out).write_text(page(out))
    print("record", rec.name, "| status", status, "| S6", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in s6.items()})


def pc(x, dp=1):
    return "—" if x is None else ("−" if x < 0 else "+") + f"{abs(x) * 100:.{dp}f}%"


def pts(v):
    return "—" if v is None else ("−" if v < 0 else "+") + f"{abs(v):.1f} pts"


def page(o):
    st, s6 = o["status"], o["S6"]
    if st["sell_rule_triggered"]:
        head, cls = "Your sell-rule condition is met", "bad"
    elif st["weakening"]:
        head, cls = "Thesis weakening", "warn"
    elif st["strengthening"]:
        head, cls = "Thesis strengthening", "good"
    else:
        head, cls = "No change in the thesis signals", "neutral"
    rows = "".join(f"<tr><td>{h['filed']}</td><td>{h.get('quarter_end', '—')}</td><td class='r'>{pc(h.get('S1_revenue_growth'))}</td><td class='r'>{pc(h.get('S2_rpo_growth'))}</td>"
                   f"<td class='r'>{pc(h.get('S3_owner_cash_per_share_change'))}</td><td class='r'>{pts(h.get('S4_gross_margin_change_pts'))}</td>"
                   f"<td class='r'>{pc(h.get('S5_share_count_change'))}</td></tr>" for h in reversed(o["history"]))
    cond = lambda dct: "".join(f"<li>{'<strong>Met:</strong> ' if v else 'Not met: '}{html.escape(k)}</li>" for k, v in dct.items())  # noqa: E731
    tpl = (SQ / "uw1" / "uw1_template.html").read_text()
    style = tpl[tpl.index("<style>"):tpl.index("</style>")] + "\n  .status{padding:14px 18px;border-radius:10px;font-family:var(--font-display);font-size:22px;font-weight:600}\n  .status.good{background:var(--accent-soft);color:var(--accent)} .status.warn{background:var(--warn-soft);color:var(--warn)} .status.bad{background:var(--neg-soft);color:var(--neg)} .status.neutral{background:var(--na-soft);color:var(--na)}\n</style>"
    cush = s6["cushion"]
    return f'''<title>{html.escape(o["ticker"])} Thesis Tracker</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
{style}
<div class="wrap">
  <header><div class="eyebrow">Thesis tracker · research only, not advice</div><h1>{html.escape(o["name"])} ({o["ticker"]}): is the thesis holding?</h1>
  <div class="meta"><span>Run {o["run_date"]}</span><span>Latest filing {o["history"][-1]["filed"] if o["history"] else "—"}</span><span>Rules: AT1_PLAN.md (defaults; yours to change)</span></div></header>
  <section class="answer"><div class="status {cls}">{head}</div>
    <p><strong>The thesis:</strong> {html.escape(o["thesis"] or "")}</p>
    <p><strong>Price cushion:</strong> price ${s6["price"]:,.2f} ({html.escape(str(s6["price_label"]))}). On current figures it keeps passing every test up to about ${s6["passing_price"]:,.2f}, {pc(cush)} {"above" if (cush or 0) >= 0 else "below"} today's price.{" <strong>It no longer passes on price.</strong>" if st["no_longer_passes_on_price"] else ""}</p></section>
  <section><h2>The signals at each filing</h2>
    <div class="table-box"><table style="min-width:760px"><tr><th>Filed</th><th>Quarter</th><th class="r">S1 revenue growth</th><th class="r">S2 contracted revenue (RPO) growth</th><th class="r">S3 owner cash per share</th><th class="r">S4 gross margin change</th><th class="r">S5 share count</th></tr>{rows}</table></div>
    <p class="note">Each row uses only what was filed by that date. S1, S2, S4: against a year earlier. S3 and S5: against the filing about a year earlier. Adobe's recurring revenue (ARR) isn't in the tagged data, so contracted future revenue (RPO) stands in for it.</p></section>
  <section class="prose"><h2>Conditions</h2>
    <h3>Thesis weakening (any one)</h3><ul>{cond(o["conditions"]["weakening"])}</ul>
    <h3>Your sell-rule condition</h3><ul>{cond(o["conditions"]["sell_rule"])}</ul>
    <h3>Thesis strengthening (all)</h3><ul>{cond(o["conditions"]["strengthening"])}</ul>
    <p class="note">These are defaults set before any data was computed. Tell me what to change and it will be recorded before the next run. The tracker reports evidence; it does not say buy or sell. Not a recommendation.</p></section>
  <footer><div><strong>Sources:</strong> SEC filings and XBRL data; Yahoo Finance prices. <strong>Record:</strong> <code>diagnostics/six_q/tracker/runs/</code>, branch <code>research/six-question-pass</code>.</div></footer>
</div>'''.replace("$-", "−$")


if __name__ == "__main__":
    main()
