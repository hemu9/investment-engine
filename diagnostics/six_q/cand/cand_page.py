"""Owner page: every "lopsided on price" company from UW-1 (AI set, close) and BS-1 (blind spots), with UW-2 stress tests and
BK-1 insider trades. Every number comes from the stored outputs. Alphabetical; no ranking, scores or new labels.

    python3 -I diagnostics/six_q/cand/cand_page.py OUT.html
"""

import datetime as dt
import html
import json
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "uw1"), str(SQ / "bs1")]
import ai_page  # noqa: E402
import bs1_page  # noqa: E402
import uw1_page as up  # noqa: E402

NAMES = {**ai_page.NAMES, **bs1_page.NAMES, "TTAN": "ServiceTitan"}
TODAY = dt.date(2026, 11, 10)


def pc(x, dp=1, sign=True):
    if x is None:
        return "—"
    q = (Decimal(str(abs(x))) * 100).quantize(Decimal(1).scaleb(-dp), rounding=ROUND_HALF_UP)
    return ("−" if x < 0 else "+" if sign else "") + f"{q}%"


def usd(v):
    if v is None:
        return "—"
    v = float(v)
    return f"${v / 1e9:,.1f}B" if v >= 1e9 else f"${v / 1e6:,.1f}M" if v >= 1e6 else f"${v / 1e3:,.0f}K" if v >= 1e3 else f"${v:,.0f}"


def role(p):
    rel = (p.get("relationship") or "").replace("TenPercentOwner", "10% owner").replace(",", ", ")
    title = (p.get("title") or "").strip()
    title = (title.title() if title.isupper() else title).replace(" (Pao)", "").replace("Ceo", "CEO").replace("Cfo", "CFO")
    return title if title and title.lower() != "see remarks" else rel or "insider"


def load():
    uw1 = json.loads((SQ / "uw1" / "uw1_output.json").read_text())["companies"]
    uw2 = json.loads((SQ / "uw2" / "uw2_output.json").read_text())["companies"]
    ck = json.loads((SQ / "uw2" / "uw2_checks.json").read_text())["companies"]
    bs = json.loads((SQ / "bs1" / "bs1_output.json").read_text())["companies"]
    bk = json.loads((SQ / "bk1" / "bk1_output.json").read_text())
    c = {}
    for t, r in uw1.items():
        if r["lopsided_on_price"]:
            c[t] = {"pass": "AI stocks", "group": r["group"], "price": r["price"], "mv_b": r["market_value_usd_b"], "backing": r["backing"],
                    "uw2": uw2[t], "checks": ck[t], "debt": r["debt"]["label"], "dc": None, "history": r["history"]}
    for t, r in bs.items():
        if t != "NTNX" and r.get("lopsided_on_price"):
            c[t] = {"pass": "AI blind spots", "group": r["group"], "price": r["price"], "mv_b": r["market_value_usd_b"], "backing": r["backing"],
                    "uw2": r["uw2"], "checks": r["uw2_checks"], "debt": r["debt"]["label"], "dc": r["data_center_mentions"], "history": r["history"]}
    sq3 = json.loads((SQ / "sixq3_output.json").read_text())["companies"]
    bsq = json.loads((SQ / "bs1" / "bs1_sq3.json").read_text())
    for t in c:
        r = sq3.get(t) if t in sq3 else bsq[t]
        c[t]["basis"], c[t]["fy0"] = r.get("basis"), r.get("fy0_end")
        c[t]["stale"] = any("ttm_basis: FY0 (YTD missing" in f for f in r.get("flags", []))
    return c, bk


def figures_text(c):
    if c["basis"] and c["basis"].startswith("TTM to "):
        return f"Figures used: the last 12 months to {c['basis'][7:14]}."
    if c["stale"]:
        return f"Figures used: its fiscal year to {c['fy0'][:7]}. The screen couldn't read its later quarterly reports."
    return f"Figures used: its fiscal year to {c['fy0'][:7]}, its latest reported period."


def q1_labels():
    out = {}
    for t, r in json.loads((SQ / "sixq3_output.json").read_text())["companies"].items():
        out[t] = r
    for t, r in json.loads((SQ / "bs1" / "bs1_sq3.json").read_text()).items():
        out.setdefault(t, r)
    out["TTAN"] = json.loads((SQ / "ttan" / "ttan_output.json").read_text())["sq3"]
    return out


def main(out_path):
    C, BK = load()
    gf = SQ / "bk1" / "bk1_gap.json"
    GAP = json.loads(gf.read_text())["companies"] if gf.exists() else {}
    B = BK["companies"]
    Q = q1_labels()
    order = sorted(C, key=lambda t: NAMES.get(t, t))
    surv_all = [t for t in order if C[t]["uw2"]["uw1_bear_return_10y"] > 0 and (C[t]["uw2"]["S2_bear_return_from_mean3"] or -1) > 0]
    surv = [t for t in surv_all if not C[t]["stale"]]
    surv_stale = [t for t in surv_all if C[t]["stale"]]
    rcf = HERE / "recheck_survivors.json"
    RC = json.loads(rcf.read_text())["companies"] if rcf.exists() else {}
    w0, w1 = BK["window_filing_dates"]
    def nm(ts):
        n = [html.escape(NAMES.get(t, t)) for t in ts]
        return " and ".join(n) if len(n) <= 2 else ", ".join(n[:-1]) + " and " + n[-1]
    words = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five"}

    def rpo(b):
        d = b.get("rpo_latest_date")
        if not b.get("rpo_latest_usd_m") or not d or (TODAY - dt.date.fromisoformat(d)).days > 400:
            return "—"
        return f"{usd(b['rpo_latest_usd_m'] * 1e6)} ({d[:7]})" + (f", {pc(b['rpo_growth'], 0)} in a year" if b.get("rpo_growth") is not None else "")

    rows = []
    for t in order:
        c, b = C[t], B[t]
        u2, p, s = c["uw2"], b["purchases"], b["sales"]
        buys = f"{usd(p['value_usd'])} by {p['n_people']} ({p['latest']})" if p["n_transactions"] else "none"
        sells = f"{usd(s['value_usd'])} by {s['n_people']}" if s["n_transactions"] else "none"
        bb = pc(c["backing"]["buybacks_pct_of_market_value"], 1, False) if c["backing"].get("buybacks_pct_of_market_value") else "—"
        rows.append(f"<tr{' class=\"pass\"' if t in surv else ''}><td><a href='#{t}'><strong>{html.escape(NAMES.get(t, t))}</strong></a> <span class='tk'>{t}</span>"
                    f"<br><span class='muted'>{html.escape(c['pass'])}{' · year-old figures, see below' if c['stale'] else ''}</span></td><td class='r'>${c['price']['close']:,.2f}</td>"
                    f"<td class='r'>{pc(u2['uw1_bear_return_10y'])}</td><td class='r{' negt' if (u2['S2_bear_return_from_mean3'] or 0) < 0 else ''}'>{pc(u2['S2_bear_return_from_mean3'])}</td>"
                    f"<td class='r'>{vh_cell(t)}</td><td>{buys}</td><td>{sells}</td><td class='r'>{bb}</td><td>{rpo(c['backing'])}</td></tr>")
    cards = []
    for t in order:
        c, b = C[t], B[t]
        u2, ck = c["uw2"], c["checks"]
        c1 = ck["C1_prepayments"]
        facts = [figures_text(c)]
        if c["stale"] and t in RC:
            facts.append(f"<strong>Checked separately on its latest 12 months:</strong> spare cash is about {usd(RC[t]['owner_cash_m_recheck'] * 1e6)}, not {usd(RC[t]['owner_cash_m_stored'] * 1e6)}. "
                         f"In the 3%-shrinking case it would return about {pc(RC[t]['bear_recheck_at_stored_mv'])} a year, not {pc(RC[t]['bear_stored'])}. The figures below use the year-old numbers.")
        ps = [(e[:4], h["owner_cash_per_share"], h.get("shares_m_split_adj")) for e, h in sorted(c["history"].items()) if h.get("owner_cash_per_share") is not None]
        if ps:
            facts.append("Spare cash per share, by fiscal year: " + "; ".join(f"{y}: {'−' if v < 0 else ''}${abs(v):,.2f}" for y, v, _ in ps)
                         + (f". Shares went from {ps[0][2]:,.1f}M to {ps[-1][2]:,.1f}M, adjusted for splits" if ps[0][2] and ps[-1][2] and len(ps) > 1 else "") + "."
                         + (" (Only these years have a reported share count.)" if len(ps) < len(c["history"]) else ""))
        if vh_line(t):
            facts.append(vh_line(t))
        facts += [
            f"If spare cash shrinks 3% a year: {pc(u2['uw1_bear_return_10y'])} a year. It could shrink {pc(-u2['S1_breakeven_yearly_change'], 1, False)} a year before you'd only get your money back.",
            f"Starting from its three-year average spare cash ({usd(u2['S2_mean3_usd_m'] * 1e6)} against {usd(u2['owner_cash_used_usd_m'] * 1e6)} {'in the year-old figures' if c['stale'] else 'in the last 12 months'}): {pc(u2['S2_bear_return_from_mean3'])} a year.",
            (f"Customer prepayments {'rose' if c1['change_usd_m'] >= 0 else 'fell'} by an amount equal to {pc(abs(c1['change_over_ttm_owner_cash']), 0, False)} of its spare cash in the year to {c1['to'][:7]}."
             if isinstance(c1, dict) else "Customer prepayments: not reported."),
            debt_text(t, c),
        ]
        if c["dc"] is not None:
            facts.append("“Data center” " + ("never appears" if c["dc"] == 0 else "appears once" if c["dc"] == 1 else f"appears {c['dc']} times") + " in its annual report.")
        p = b["purchases"]
        if p["n_transactions"]:
            who = "; ".join(f"{html.escape(n.title() if n.isupper() else n)} ({html.escape(role(q))}) {usd(q['value'])} on {q['latest']}" for n, q in p["people"].items())
            facts.append(f"<strong>Insiders bought</strong> {usd(p['value_usd'])} on the open market: {who}.")
        else:
            facts.append("<strong>No insider bought</strong> on the open market in the period covered.")
        s = b["sales"]
        facts.append(f"Insiders sold {usd(s['value_usd'])} ({s['n_people']} people). Sales are often pre-planned or for taxes, so they're context, not a signal." if s["n_transactions"] else "No insider sales in the period.")
        if c["backing"].get("buybacks_ttm_usd_m"):
            facts.append(f"The company bought back {usd(c['backing']['buybacks_ttm_usd_m'] * 1e6)} of its own shares in the last 12 months ({pc(c['backing']['buybacks_pct_of_market_value'], 1, False)} of its market value). That's management's decision too, so it isn't separate backing from insider buying.")
        if rpo(c["backing"]) != "—":
            facts.append(f"Signed future revenue from customers: {rpo(c['backing'])}. This is a customer commitment, a separate source from management.")
        if t in GAP:
            gp = GAP[t]
            gs = sum(r["value"] or 0 for r in gp["sales"])
            facts.append(f"<strong>Since {w1}</strong>, all {gp['forms4_read']} newer insider filing{'s' if gp['forms4_read'] != 1 else ''} read: "
                         + ("no open-market buys" if not gp["purchases"] else f"{len(gp['purchases'])} open-market buys ({usd(sum(r['value'] or 0 for r in gp['purchases']))})")
                         + ("" if not gp["sales"] else f"; {len(gp['sales'])} sales ({usd(gs)}) by {', '.join(sorted({html.escape((r['title'] or 'insider')) for r in gp['sales']}))}") + "."
                         if gp["forms4_read"] else f"<strong>Since {w1}</strong>: no newer Forms 4 (other insider forms, such as Form 3 or Form 144 notices, weren't read).")
        elif b["forms4_after_window"]:
            facts.append(f"{b['forms4_after_window']} insider filings came in after {w1} and aren't covered yet.")
        cards.append(f"<article class='co' id='{t}'><div class='co-head'><h3>{html.escape(NAMES.get(t, t))} <span class='tk'>{t}</span></h3>"
                     f"<span class='meta'>${c['price']['close']:,.2f} · market value ${c['mv_b']:,.1f}B · {html.escape(c['group'])}</span></div>"
                     f"{'<p class=\"lop\">Makes money in both stress tests</p>' if t in surv else ''}"
                     f"{'<p class=\"lop\" style=\"background:var(--warn-bg,#fff4d6)\">Passes both tests only on year-old figures</p>' if t in surv_stale else ''}"
                     f"<ul>{''.join(f'<li>{x}</li>' for x in facts)}</ul></article>")
    # insider buying across everything screened
    ib = sorted((t for t, r in B.items() if r["purchases"]["n_transactions"]), key=lambda t: NAMES.get(t, t))
    lab = lambda t: up_label(Q.get(t))  # noqa: E731
    irows = "".join(
        f"<tr{' class=\"pass\"' if t in C else ''}><td><strong>{html.escape(NAMES.get(t, t))}</strong> <span class='tk'>{t}</span></td><td>{html.escape(lab(t))}</td>"
        f"<td>{'Yes' if t in C else ''}</td><td class='r'>{usd(B[t]['purchases']['value_usd'])}</td><td class='r'>{B[t]['purchases']['n_people']}</td>"
        f"<td>{html.escape(', '.join(sorted({role(q) for q in B[t]['purchases']['people'].values()})))}</td><td>{B[t]['purchases']['latest']}</td></tr>" for t in ib)
    ttd = B["TTD"]["purchases"] if "TTD" in B else None
    tpl = (SQ / "uw1" / "uw1_template.html").read_text()
    style = tpl[tpl.index("<style>"):tpl.index("</style>") + 8]
    surv_buy = [t for t in surv if B[t]["purchases"]["n_transactions"]]
    surv_nobuy = [t for t in surv if not B[t]["purchases"]["n_transactions"]]
    page = f'''<title>Asymmetric Candidates</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
{style}
<div class="wrap">
  <header>
    <div class="eyebrow">Research shortlist · not advice, not a buy list</div>
    <h1>The potential asymmetric opportunities, in one place</h1>
    <div class="meta"><span>Closing prices, 10 Nov 2026</span><span>Insider trades filed {w0} to {w1}</span><span><a href="https://claude.ai/artifact/XVFYv25pCMND28HnxSR3iL">AI stocks</a> · <a href="https://claude.ai/artifact/VJwqupzRdsSTwGjmkMSNKQ">AI blind spots</a> · <a href="https://claude.ai/artifact/1Sc2iuLN9vxC9LCQS4jQD6">stress test</a></span></div>
  </header>
  <section class="answer" aria-label="The answer">
    <h2>The answer in brief</h2>
    <p>Across everything screened so far, <strong>{len(C)} companies look lopsided in your favour on price</strong>. If their spare cash shrinks 3% a year, you still make money, and in a good case at least 15% a year.</p>
    <p><strong>{words.get(len(surv), str(len(surv)))} still make{'s' if len(surv) == 1 else ''} money when pushed harder, on up-to-date figures: {nm(surv)}.</strong> The pushing means starting from their three-year average cash instead of the last 12 months. {"; ".join(html.escape(NAMES.get(t, t)) + "'s spare cash could fall by about " + pc(1 - (1 + C[t]['uw2']['S1_breakeven_yearly_change']) ** 10, 0, False) + " over ten years" for t in surv)}, and a buyer at today's price would still get their money back (about 14 times spare cash at the end).</p>
    {"".join(f"<p><strong>{html.escape(NAMES.get(t, t))} also passed, but only on figures for its fiscal year to {C[t]['fy0'][:7]}.</strong> The screen couldn't read its later quarterly reports. Checked separately on its latest 12 months, its spare cash is about {usd(RC[t]['owner_cash_m_recheck'] * 1e6)}, not {usd(RC[t]['owner_cash_m_stored'] * 1e6)}, and the 3%-shrinking case loses about {pc(-RC[t]['bear_recheck_at_stored_mv'], 0, False)} a year. So it isn't a survivor on current numbers.</p>" for t in surv_stale if t in RC)}
    <p><strong>Possibly missing from this list:</strong> the independent review recomputed the companies still on year-old figures. On its own 12-month figures, GE Vernova would also count as lopsided. It's not a survivor, though, and its cash is mostly customer deposits, like Comfort Systems'. Cummins sits right on the line.</p>
    <p><strong>Insider money is mixed.</strong> {('Insiders bought at ' + nm(surv_buy) + '. ') if surv_buy else ''}{('No insider bought at ' + nm(surv_nobuy) + '. ') if surv_nobuy else ''}Among the rest, the biggest bets came from the bosses of The Trade Desk and Uber. Both companies lose money in the harder test, because their cash has only recently grown.</p>
    <p>Still missing for every one: their own worst case, which may be worse than shrinking 3% a year; evidence from customers and outside investors; and an independent check of this work. <strong>Treat this as a list of what to research next, not what to buy.</strong></p>
  </section>
  <section>
    <h2>The {len(C)}, side by side</h2>
    <div class="table-box"><table style="min-width:900px">
      <tr><th>Company</th><th class="r">Price</th><th class="r">Yearly return if cash shrinks 3% a year</th><th class="r">Same, from 3-year average cash</th><th class="r">Price ÷ spare cash: today (past range)</th><th>Insiders bought</th><th>Insiders sold</th><th class="r">Buybacks, last 12 months</th><th>Signed future revenue</th></tr>
      {"".join(rows)}
    </table></div>
    <p class="note"><strong>Software-spending check:</strong> {sw_note()}</p>
    <p class="note">Green rows make money in both tests. Returns are yearly over ten years from today's price, valued at 14 times spare cash at the end. Insider trades are open-market buys and sales by officers, directors and 10% owners, from SEC Forms 4 filed {w0} to {w1}; filings since then aren't included yet. “Price ÷ spare cash” compares today's price with the company's own past. The past values use the price on the day each annual report was filed, when its numbers became public, so a lower number today means the market now pays less for each dollar of spare cash than it used to. That isn't automatically a bargain: it can mean the market expects the business to shrink. Buybacks and signed future revenue are as tagged in each company's filings; signed future revenue is shown only if reported in the past 400 days. Alphabetical.</p>
  </section>
  <section class="cards-list">
    <h2>Company by company</h2>
    {"".join(cards)}
  </section>
  <section class="prose">
    <h2>Does this screen pick winners?</h2>
    {bt1_section()}
  </section>
  <section class="prose">
    <h2>The survivors in their own numbers</h2>
    <p>Taken from their latest quarterly and annual reports. Every quote was checked word for word against the filing, and the independent review checked the figures against the quotes by hand:</p>
    <ul>{own_numbers(C)}</ul>
  </section>
  <section class="prose">
    <h2>What to watch at their next reports</h2>
    <p>These are the figures that would show whether the market's AI fear is coming true. They show direction only, with no pass or fail line. Report timing is each company's usual pattern, not a confirmed date.</p>
    <ul>{watch(C, surv)}</ul>
  </section>
  <section>
    <h2>Insider buying across all {len(B)} companies screened</h2>
    <div class="table-box"><table style="min-width:760px">
      <tr><th>Company</th><th>What today's price needs</th><th>Lopsided on price</th><th class="r">Bought</th><th class="r">People</th><th>Who</th><th>Latest</th></tr>
      {irows}
    </table></div>
    <p class="note">{len(ib)} of {len(B)} companies had at least one open-market insider purchase reported in Forms 4 filed between {w0} and {w1}. A few of those trades are older (late filings). Alphabetical. “What today's price needs” is the strict-basis growth label from the price screen, at the 10 Nov close.</p>
  </section>
  <section class="prose">
    <h2>How to read insider buying</h2>
    <ul>
      <li><strong>It's real money, but it isn't independent.</strong> Officers and directors buying, and the company buying back its own shares, are both decisions by management. They count as one source of backing, not two.</li>
      <li><strong>Insiders can be early or wrong.</strong> {('The Trade Desk’s CEO bought ' + usd(ttd['value_usd']) + ' of shares in March 2026 at about $23–25. It closed at $' + f"{C['TTD']['price']['close']:,.2f}" + ' on 10 November.') if ttd and 'TTD' in C else ''}</li>
      <li><strong>Sales say little.</strong> Most are pre-planned or for taxes, so they're shown only as context.</li>
      <li><strong>Small buys matter less than large ones.</strong> A director buying $100K is a weaker signal than a CEO buying millions. The amounts are shown so you can judge.</li>
    </ul>
    <h2>Before acting on any of these</h2>
    <ul>
      <li>Each company's own worst case. For example, does AI cut Adobe's and GoDaddy's paying customers or prices faster than about 9–11% a year? Is AECOM's link to AI spending real? Its annual report mentions data centres once.</li>
      <li>Evidence from customers and outside investors, checked company by company.</li>
      <li>An independent check of these passes. The last one found real errors.</li>
    </ul>
    <p class="note">Research only. Not a recommendation to buy, hold or sell.</p>
  </section>
  <footer>
    <div><strong>Sources:</strong> SEC filings (XBRL data, 10-Ks, and the Form 3/4/5 insider data sets for 2025Q4–2026Q3) · prices from Yahoo Finance (not an official exchange price) · growth history from <em>The Base Rate Book</em> (Credit Suisse, 2016).</div>
    <div><strong>Full record:</strong> <code>diagnostics/six_q/</code> (uw1, uw2, bs1, bk1, cand) on branch <code>research/six-question-pass</code> (draft pull request #62). Each pass's rules were fixed before its data was fetched.</div>
  </footer>
</div>'''
    Path(out_path).write_text(page)
    print("written", out_path, len(page), "candidates", order, "survivors", surv, "insider-buy companies", len(ib))


def own_numbers(C):
    """DD-1 Part A: the survivors' own operating figures (dd1_checked.json; quotes verified verbatim). Derived figures labelled."""
    dd = json.loads((SQ / "dd1" / "dd1_checked.json").read_text())
    R = dd["checked"]
    g = lambda t, metric: [r for r in R if r["t"] == t and r["metric"].startswith(metric)]  # noqa: E731
    out = []
    a = sorted(g("ADBE", "Total Adobe ARR"), key=lambda r: r["period_end"])
    if a:
        bits = [f"${r['value_usd_b']:.2f}B ({r['period_end'][:7]}, {pc(r['yoy'])})" for r in a]
        q2 = next((r for r in a if r.get("acquired_usd_b")), None)
        q3 = a[-1]
        org = []
        if q2:
            org.append(f"{pc((q2['value_usd_b'] - q2['acquired_usd_b']) / q2['prior_year_usd_b'] - 1)} in {q2['period_end'][:7]}")
            if q3.get("prior_year_usd_b") and q3 is not q2:
                org.append(f"about {pc((q3['value_usd_b'] - q2['acquired_usd_b']) / q3['prior_year_usd_b'] - 1)} in {q3['period_end'][:7]}")
        hc = sorted(g("ADBE", "Hosting and data-centre costs"), key=lambda r: r["period_end"])
        out.append(f"<li><strong>Adobe.</strong> Total ARR (yearly subscription value): {'; '.join(bits)}. "
                   f"The later figures include the Semrush purchase (about ${q2['acquired_usd_b'] * 1000:,.0f}M of ARR). Without it, growth was roughly {' and '.join(org)}: still growing, but slowing. That's our arithmetic, which assumes Semrush's ARR stayed about the same. "
                   f"Hosting and data-centre costs added {', '.join(str(r['value_pts']) + ' points' for r in hc)} to the year-on-year growth of its subscription costs in the last three quarters. Those costs are growing quickly, which suggests AI computing is weighing on margins (our reading). "
                   f"Its spare cash could shrink {pc(-C['ADBE']['uw2']['S1_breakeven_yearly_change'], 1, False)} a year before you'd only get your money back. So far, nothing in its own numbers is shrinking.</li>" if "ADBE" in C else "")
    yr = g("GDDY", "Customers, ARR and ARPU by year")
    qs = sorted(g("GDDY", "ARR, bookings, ARPU, customers"), key=lambda r: r["period_end"])
    ret = g("GDDY", "Customer retention")
    ac = sorted(g("GDDY", "Applications and Commerce"), key=lambda r: r["period_end"])
    if yr and qs:
        y = yr[0]
        cust = "; ".join(f"{v / 1000:.2f}M ({k[:4]})" for k, v in sorted(y["customers_k"].items())) + "; " + "; ".join(f"{r['customers_k'] / 1000:.2f}M ({r['period_end'][:7]})" for r in qs)
        arr = ", ".join(f"{pc(r['arr_usd_m'][0] / r['arr_usd_m'][1] - 1)} ({r['period_end'][:7]})" for r in qs)
        arpu = ", ".join(f"${r['arpu'][0]} against ${r['arpu'][1]} ({r['period_end'][:7]})" for r in qs)
        out.append(f"<li><strong>GoDaddy.</strong> Paying customers: {cust}. That's slightly down since 2023, and flat this year. "
                   f"Revenue per customer is rising: {arpu}. ARR growth: {arr}. "
                   + (f"Its apps and commerce line grew {', '.join(pc(r['yoy']) for r in ac)} in the last two quarters. " if ac else "")
                   + ("It says it keeps about 85% of customers each year. " if ret else "")
                   + f"So AI isn't visibly shrinking GoDaddy, but its growth comes from charging each customer more, not from more customers. Its spare cash could shrink {pc(-C['GDDY']['uw2']['S1_breakeven_yearly_change'], 1, False)} a year before you'd only get your money back.</li>" if "GDDY" in C else "")
    b = g("ACM", "Backlog")
    if b and "ACM" in C:
        out.append(f"<li><strong>AECOM.</strong> Backlog (work won but not yet done) was ${b[0]['value_usd_b']}B in {b[0]['period_end'][:7]}, up {pc(b[0]['yoy'], 1, False)} in a year. "
                   f"Its quarterly reports don't discuss backlog or new wins in their text, so the recent trend isn't covered here. AECOM publishes those in its earnings releases, which this check didn't fetch.</li>")
    return "".join(out)


def debt_text(t, c):
    """Screen's debt label; for "Unknown", the tagged facts from debt_check.json (post hoc, no label assigned)."""
    if c["debt"] != "Unknown":
        extra = d15_note(t)
        return f"Debt: {html.escape(c['debt'])} (as the screen labels it).{extra}"
    f = HERE / "debt_check.json"
    d = json.loads(f.read_text())["companies"].get(t) if f.exists() else None
    if not d:
        return "Debt: unknown (the screen couldn't read it)."
    D = d["debt"]
    if "DebtAndCapitalLeaseObligations" in D:
        tot, end = D["DebtAndCapitalLeaseObligations"]["val_m"], D["DebtAndCapitalLeaseObligations"]["end"]
    elif D:
        parts = [D[k] for k in ("LongTermDebt", "LongTermDebtNoncurrent", "ShortTermBorrowings", "LongTermDebtCurrent") if k in D]
        lt = D.get("LongTermDebt") or D.get("LongTermDebtNoncurrent")
        tot = (lt["val_m"] if lt else 0) + (D["ShortTermBorrowings"]["val_m"] if "ShortTermBorrowings" in D else 0)
        end = max(x["end"] for x in parts)
    else:
        tot, end = None, None
    cash = d["cash"].get("CashAndCashEquivalentsAtCarryingValue")
    txt = "Debt: the screen couldn't read it. " + (f"Its filings show {usd(tot * 1e6) if tot else '$0'} of debt ({end[:7]})" if tot is not None else "Its filings show no debt")
    txt += f" and {usd(cash['val_m'] * 1e6)} of cash ({cash['end'][:7]})." if cash else "."
    fl = d["flows"]
    ie = fl.get("InterestExpenseNonoperating") or fl.get("InterestExpense")
    oi = fl.get("OperatingIncomeLoss")
    if ie and oi and ie["start"] == oi["start"] and ie["end"] == oi["end"] and ie["val_m"] > 5 and tot:
        txt += f" Operating profit covered interest about {oi['val_m'] / ie['val_m']:.1f} times from {ie['start'][:7]} to {ie['end'][:7]}."
    return txt + " (Checked after the fact, from its filings.)"


VH = json.loads((SQ / "vh1" / "vh1_output.json").read_text())["companies"] if (SQ / "vh1" / "vh1_output.json").exists() else {}


def vh_cell(t):
    v = VH.get(t)
    if not v or not v["today_multiple"]:
        return "—"
    rng = f" ({v['past_low']:.0f}×–{v['past_high']:.0f}×)" if v["n_past"] else ""
    extra = f"<br><span class='muted'>{v['today_multiple_12m_recheck']:.0f}× on its latest 12 months</span>" if v.get("today_multiple_12m_recheck") else ""
    return f"{v['today_multiple']:.0f}×{rng}{extra}"


def vh_line(t):
    v = VH.get(t)
    if not v or not v["years"]:
        return ""
    yrs = "; ".join(f"{y['fy_end'][:4]}: {('%.0f×' % y['multiple']) if y['multiple'] else ('no per-share figure' if y.get('owner_cash_per_share') is None else 'no spare cash')}" for y in v["years"])
    return (f"<strong>Against its own past:</strong> today's price is {v['today_multiple']:.0f}× its spare cash. On the day each annual report came out, it was {yrs}"
            + (f" (middle value {v['past_median']:.0f}×)." if v["n_past"] else ".")
            + (f" On its latest 12 months it's {v['today_multiple_12m_recheck']:.0f}×." if v.get("today_multiple_12m_recheck") else ""))


def d15_note(t):
    """Review 3 M1 / D15: the screen's rule takes LongTermDebt alone; show separately tagged current debt (facts on disk)."""
    import sixq as s1
    import uw1
    g = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{uw1.CMAP[t]:010d}.json"))["facts"]["us-gaap"]
    def last(c):
        xs = [x for x in g.get(c, {}).get("units", {}).get("USD", []) if not x.get("start")]
        return max(xs, key=lambda x: (x["end"], x["filed"])) if xs else None
    ltd, cur = last("LongTermDebt"), last("DebtCurrent")
    if not ltd or not cur or ltd["end"] != cur["end"] or cur["val"] <= 0:
        return ""
    cash = last("CashAndCashEquivalentsAtCarryingValue")
    sti = last("ShortTermInvestments")
    if not cash or cash["end"] != ltd["end"]:
        return ""
    net = cash["val"] + (sti["val"] if sti and sti["end"] == ltd["end"] else 0) - ltd["val"] - cur["val"]
    return (f" But its filings also show {usd(cur['val'])} of current debt that the screen's rule doesn't add ({ltd['end'][:7]}). "
            f"Counting it, it has {'net cash' if net >= 0 else 'net debt'} of about {usd(abs(net))}. (Found by the independent review.)")


def bt1_section():
    """Reviewed BT-1 result (bt1_output.json robustness cuts; BT1_RESULTS.md)."""
    f = SQ / "bt1" / "bt1_output.json"
    if not f.exists():
        return "<p>Not tested yet.</p>"
    R = json.loads(f.read_text())["report"]["robustness"]
    lab = {"B_lopsided_vs_green_not_lopsided": "Lopsided on price, against green but not lopsided", "C_survivor_vs_lopsided_not_survivor": "Survived both stress tests, against lopsided but not survivors"}
    rows = "".join(f"<tr><td>{lab[g]}</td><td class='r'>{pc(R[g]['pooled'][0])} vs {pc(R[g]['pooled'][1])}</td><td class='r'>{pc(R[g]['each_company_once'][0])} vs {pc(R[g]['each_company_once'][1])}</td></tr>" for g in lab)
    return ("<p>We ran the screen as it would have run on five past dates (Nov 2017 to Nov 2021), using only information public at each date, on about 680 large companies. "
            "Then we compared each group's next five years with the S&P 500. An independent reviewer checked it, and we corrected what it found.</p>"
            "<p><strong>No group showed a consistent edge.</strong> Depending on how the data is cut, each group sometimes did a little better and sometimes a little worse than its comparison group. "
            "That includes the companies that survived both stress tests.</p>"
            "<div class='table-box'><table style='min-width:520px'><tr><th>Five-year return minus the S&P 500, middle value</th><th class='r'>All dates pooled</th><th class='r'>Each company counted once</th></tr>" + rows + "</table></div>"
            "<p class='note'>The test has real limits. Companies that later failed or were acquired mostly can't be measured. About a third of the inputs were year-old figures. And the five-year windows overlap. "
            "So it's evidence the test found no edge, not proof there is none. <strong>What it means for this page:</strong> passing these screens is a reason to research a company, not evidence it will beat the market.</p>")


def sw_note():
    """SW-1 sensitivity (sw1_output.json): capitalised software deducted from spare cash."""
    f = SQ / "sw1" / "sw1_output.json"
    if not f.exists():
        return "not run."
    S = json.loads(f.read_text())["companies"]
    tagged = [t for t, r in sorted(S.items(), key=lambda x: NAMES.get(x[0], x[0])) if not r.get("status")]
    sgn = lambda x: None if x is None else x > 0  # noqa: E731
    flips = [t for t in tagged if any(sgn(S[t][k]["unadjusted"]) != sgn(S[t][k]["adjusted"]) for k in ("bear", "S2"))]
    parts = [f"{html.escape(NAMES.get(t, t))} ({usd(S[t]['ttm_software_usd_m'] * 1e6)}, {pc(S[t]['share_of_owner_cash'], 1, False)} of spare cash; shrinking case {pc(S[t]['bear']['unadjusted'])} → {pc(S[t]['bear']['adjusted'])})" for t in tagged]
    return ("Our spare-cash figure doesn't count money spent building software. Deducting it where companies report it separately: " + "; ".join(parts)
            + f". The other {len(S) - len(tagged)} don't report it separately. "
            + ("No result changes sign." if not flips else "Results that change sign: " + ", ".join(html.escape(NAMES.get(t, t)) for t in flips) + "."))


def watch(C, surv):
    """What to watch at the survivors' next reports: directions only, no thresholds; latest values from dd1_checked.json."""
    R = json.loads((SQ / "dd1" / "dd1_checked.json").read_text())["checked"]
    g = lambda t, m: sorted((r for r in R if r["t"] == t and r["metric"].startswith(m)), key=lambda r: r["period_end"])  # noqa: E731
    out = []
    if "ADBE" in surv:
        a = g("ADBE", "Total Adobe ARR")
        q2 = next(r for r in a if r.get("acquired_usd_b"))
        org = (a[-1]["value_usd_b"] - q2["acquired_usd_b"]) / a[-1]["prior_year_usd_b"] - 1
        hc = g("ADBE", "Hosting and data-centre costs")[-1]
        bb = C["ADBE"]["backing"]
        out.append(f"""<li><strong>Adobe.</strong> It usually reports its fiscal fourth quarter, which ends in late November, in mid-December. Watch:
          <ul><li>Total ARR growth excluding Semrush: about {pc(org, 1, False)} in the latest quarter (our arithmetic). Steady slowing toward zero would be the AI fear showing up. Holding steady would argue against it.</li>
          <li>Hosting and data-centre costs: the latest quarter added {hc['value_pts']} points to the rise in subscription costs. If AI computing keeps getting more expensive faster than revenue grows, margins shrink.</li>
          <li>Buybacks: {pc(bb['buybacks_pct_of_market_value'], 1, False)} of its market value in the last 12 months. A sharp cut would mean less cash to spare, or less confidence.</li>
          <li>Insider buying or selling in new Forms 4.</li></ul></li>""")
    if "GDDY" in surv:
        q = g("GDDY", "ARR, bookings, ARPU, customers")[-1]
        ac = g("GDDY", "Applications and Commerce")[-1]
        out.append(f"""<li><strong>GoDaddy.</strong> It usually reports its fourth quarter in mid-February. Watch:
          <ul><li>Paying customers: {q['customers_k'] / 1000:.2f}M at {q['period_end'][:7]}. A falling count would suggest AI website tools are taking customers.</li>
          <li>Revenue per customer: ${q['arpu'][0]}, up from ${q['arpu'][1]} a year earlier. If that growth fades while customers stay flat, growth stalls.</li>
          <li>ARR growth: {pc(q['arr_usd_m'][0] / q['arr_usd_m'][1] - 1, 1, False)} in the latest quarter, slowing over the past three quarters.</li>
          <li>Applications and commerce revenue: {pc(ac['yoy'], 1, False)} growth in the latest quarter.</li>
          <li>Insider buying. So far there has been none, only small, regular sales.</li></ul></li>""")
    gf = SQ / "gd1" / "gd1_checked.json"
    if gf.exists():
        G = json.loads(gf.read_text())["checked"]
        gg = lambda t, m: next((r for r in G if r["t"] == t and r["metric"].startswith(m)), None)  # noqa: E731
        add = {}
        if "ADBE" in surv:
            arr, q4, fy = gg("ADBE", "FY2026 total Adobe ending ARR"), gg("ADBE", "Q4 FY2026 total revenue"), gg("ADBE", "FY2026 total revenue")
            lead = gg("ADBE", "Leadership")
            bits = []
            if arr:
                bits.append(f"total ARR up {pc(arr['value'], 1, False)} by the end of fiscal 2026, against 11.5% a year earlier. That target presumably includes Semrush (our inference; the release doesn't say)")
            if q4:
                bits.append(f"fourth-quarter revenue of ${q4['low_usd_b']:.2f}B–${q4['high_usd_b']:.2f}B")
            if fy:
                bits.append(f"full-year revenue of ${fy['low_usd_b']:.3f}B–${fy['high_usd_b']:.3f}B (targets raised)")
            add["ADBE"] = (f"<li><em>What Adobe itself expects</em> (its forecast in the {arr['release'] if arr else ''} earnings release; a forecast, not a fact): " + "; ".join(bits) + ". "
                           + ("In the same release, chair and CEO Shantanu Narayen says he is confident that “Anil will build on this momentum to drive Adobe's next chapter”. That suggests a leadership change, though the release text we read doesn't spell it out (our reading). The finance chief quoted is “interim CFO”. Changes at the top are a reason to re-check the picture at the next report." if lead else "") + "</li>")
        if "GDDY" in surv:
            rv, sg, fc, ev = gg("GDDY", "FY2026 revenue outlook"), gg("GDDY", "FY2026 segment growth"), gg("GDDY", "FY2026 free cash flow"), gg("GDDY", "Investor Night")
            add["GDDY"] = (f"<li><em>What GoDaddy itself expects</em> (its forecast in the {rv['release'] if rv else ''} earnings release; a forecast, not a fact): "
                           + (f"2026 revenue near the top of ${rv['low_usd_b']:.3f}B–${rv['high_usd_b']:.3f}B, about 6% growth; " if rv else "")
                           + ("applications and commerce up about 10% and its core business up about 4%; " if sg else "")
                           + (f"free cash flow of about ${fc['value_usd_b']:.1f}B. " if fc else "")
                           + ("<strong>Next checkpoint: its investor night on 1 December 2026</strong>, which it says will “refresh select financial targets”." if ev else "") + "</li>")
        out = [o.replace("<li>Insider buying or selling in new Forms 4.</li></ul></li>", "<li>Insider buying or selling in new Forms 4.</li>" + add.get("ADBE", "") + "</ul></li>")
               .replace("<li>Insider buying. So far there has been none, only small, regular sales.</li></ul></li>", "<li>Insider buying. So far there has been none, only small, regular sales.</li>" + add.get("GDDY", "") + "</ul></li>") for o in out]
    return "".join(out)


def up_label(r):
    if not r or r.get("status") != "included":
        return "—"
    return bs1_page.short_label(((r.get("Q1") or {}).get("strict") or {}).get("label"))


if __name__ == "__main__":
    main(sys.argv[1])
