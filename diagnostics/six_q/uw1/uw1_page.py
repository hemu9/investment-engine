"""Build the owner-facing UW-1 page from uw1_output.json (every number from that file).

    python3 -I diagnostics/six_q/uw1/uw1_page.py OUT.html
"""

import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from ai_page import NAMES  # noqa: E402

QUESTION = {  # one research question per AI-set group (INFERENCE, the author's)
    "Software and apps exposed to AI (priced as possible AI losers)":
        "Is AI shrinking demand for what it sells (fewer paid seats, cheaper AI substitutes, less search traffic), or making it more valuable? Check customer counts, retention and pricing over the last four quarters.",
    "Data-centre construction and electrical":
        "How much of its order book comes from data centres, and what happens to revenue if the build-out pauses?",
    "Power, grid, cooling and construction: AI beneficiaries like Ameresco (added)":
        "How much of its order book comes from data centres, and what happens to revenue if the build-out pauses?",
    "Chips, hardware and cloud (added)":
        "Is AI helping its core business, or are newer AI suppliers taking its customers?",
}
SHORT = {
    "Software and apps exposed to AI (priced as possible AI losers)": "Software priced as a possible AI loser",
    "Data-centre construction and electrical": "Data-centre builder",
    "Power, grid, cooling and construction: AI beneficiaries like Ameresco (added)": "Power and data-centre builder",
    "Chips, hardware and cloud (added)": "Chips and hardware",
}


def pc(x, dp=1, sign=False):
    if x is None:
        return "—"
    return f"{x * 100:+.{dp}f}%" if sign else f"{x * 100:.{dp}f}%"


def money_m(x):
    if x is None:
        return "—"
    return f"${x / 1000:,.1f}B" if abs(x) >= 1000 else f"${x:,.0f}M"


def tone(r):
    return "ok" if r is not None and r >= 0.10 else "warn" if r is not None and r >= 0 else "neg"


def flags(r):
    out = []
    t = r["track"]
    if r["six_q"]["Q2"] == "Diluting":
        out.append(f"share count rising ({pc(t['share_count_cagr'], sign=True)} a year)")
    if r["six_q"]["Q2"] == "Shrinking" or (t["owner_cash_per_share_cagr"] is not None and t["owner_cash_per_share_cagr"] < 0):
        out.append(f"cash per share falling ({pc(t['owner_cash_per_share_cagr'], sign=True)} a year)")
    if r["six_q"]["Q2"] == "Insufficient history":
        out.append("too recently listed, or share history unclear, to judge cash per share")
    if r["debt"]["label"] == "Heavy debt":
        out.append("heavy debt")
    if r["debt"]["label"] == "Unknown":
        out.append("debt can't be determined from its filings")
    if r["cyclical"]["flag"]:
        out.append("boom-and-bust revenue history (five-year average cash used)")
    return out


def quote(s):
    if not s:
        return '<span class="muted">Not found in the annual report text.</span>'
    s = re.sub(r"\s+", " ", s).strip()
    return f"“{html.escape(s)}”"


def card(t, r):
    s = r["scenarios"]
    hist_rows = "".join(
        f"<tr><td>{e[:4]}</td><td class='r'>{money_m(h.get('revenue_usd_m'))}</td><td class='r'>{pc(h.get('gross_margin'))}</td>"
        f"<td class='r'>{pc(h.get('operating_margin'))}</td><td class='r'>{money_m(h.get('owner_cash_usd_m'))}</td>"
        f"<td class='r'>{'—' if h.get('owner_cash_per_share') is None else f'${h['owner_cash_per_share']:,.2f}'}</td></tr>"
        for e, h in sorted(r["history"].items()))
    b = r["backing"]
    backing = []
    if b["rpo_latest_usd_m"]:
        backing.append(f"Signed future revenue (remaining performance obligations): {money_m(b['rpo_latest_usd_m'])}"
                       + (f", {pc(b['rpo_growth'], sign=True)} on a year earlier" if b["rpo_growth"] is not None else ""))
    if b["buybacks_ttm_usd_m"]:
        backing.append(f"Share buybacks in the last 12 months: {money_m(b['buybacks_ttm_usd_m'])} ({pc(b['buybacks_pct_of_market_value'])} of its market value)")
    if b["dividends_ttm_usd_m"]:
        backing.append(f"Dividends in the last 12 months: {money_m(b['dividends_ttm_usd_m'])}")
    if not backing:
        backing.append("No signed-revenue, buyback or dividend figures tagged in its filings.")
    fl = flags(r)
    d = r["debt"]
    debt_txt = d["label"] + (f": net cash {money_m(d.get('net_cash_usd_m'))}" if d.get("net_cash_usd_m") is not None and d["net_cash_usd_m"] >= 0
                             else f": net debt {money_m(-d['net_cash_usd_m'])}" if d.get("net_cash_usd_m") is not None else "")
    if d.get("interest_cover"):
        debt_txt += f"; operating profit covers interest {d['interest_cover']:.1f} times"
    return f'''<article class="co" id="{t}">
  <div class="co-head"><h3>{html.escape(NAMES.get(t, t))} <span class="tk">{t}</span></h3>
    <span class="meta">${r['price']['close']:,.2f} · market value ${r['market_value_usd_b']:,.1f}B · {html.escape(SHORT.get(r['group'], r['group']))}</span></div>
  {'<p class="lop">Lopsided in your favour on price</p>' if r['lopsided_on_price'] else ''}
  <div class="grid2">
    <div><h4>What it does, in its own words</h4><p>{quote(r['description'])}</p></div>
    <div><h4>What it says about AI</h4><p>{quote(r['ai_business_sentence'])}</p>
      <p class="muted">Its risk section: {quote(r['ai_risk_sentence'])}</p>
      <p class="muted">“AI” or “artificial intelligence” appears {r['ai_mentions']} times in its annual report.</p></div>
  </div>
  <h4>Ten-year scenarios from today's price</h4>
  <div class="scen">
    <div class="sc {tone(s['bear']['return_10y'])}"><span>Bear</span><strong>{pc(s['bear']['return_10y'], sign=True)}</strong><small>cash shrinks 3% a year; bought back at 14× cash</small></div>
    <div class="sc {tone(s['base']['return_10y'])}"><span>Base</span><strong>{pc(s['base']['return_10y'], sign=True)}</strong><small>cash grows {pc(s['base']['growth'])} a year (typical for its size); 20×</small></div>
    <div class="sc {tone(s['bull']['return_10y'])}"><span>Bull</span><strong>{pc(s['bull']['return_10y'], sign=True)}</strong><small>cash grows {pc(s['bull']['growth'])} a year (top quarter for its size); 25×</small></div>
  </div>
  <h4>Track record</h4>
  <div class="table-box"><table class="hist"><tr><th>Year</th><th class="r">Revenue</th><th class="r">Gross margin</th><th class="r">Operating margin</th><th class="r">Spare cash</th><th class="r">Spare cash per share</th></tr>{hist_rows}</table></div>
  <p class="muted">Over {r['track']['years']:.0f} years: revenue {pc(r['track']['revenue_cagr'], sign=True)} a year; spare cash per share {pc(r['track']['owner_cash_per_share_cagr'], sign=True)} a year; share count {pc(r['track']['share_count_cagr'], sign=True)} a year (stock splits allowed for).</p>
  <div class="grid2">
    <div><h4>Commitments visible in its filings</h4><ul>{''.join(f'<li>{html.escape(x)}</li>' for x in backing)}</ul></div>
    <div><h4>Debt</h4><p>{html.escape(debt_txt)}</p>{('<h4>Watch</h4><ul>' + ''.join(f'<li>{html.escape(x)}</li>' for x in fl) + '</ul>') if fl else ''}</div>
  </div>
  <p class="q"><strong>Main question to research:</strong> {html.escape(QUESTION.get(r['group'], ''))}</p>
</article>'''


def main(out_path):
    data = json.loads((HERE / "uw1_output.json").read_text())["companies"]
    tpl = (HERE / "uw1_template.html").read_text()
    order = sorted(data, key=lambda t: NAMES.get(t, t))
    rows = []
    for t in order:
        r = data[t]
        s = r["scenarios"]
        rows.append(f"<tr{' class=\"pass\"' if r['lopsided_on_price'] else ''}><td><a href='#{t}'><strong>{html.escape(NAMES.get(t, t))}</strong></a> <span class='tk'>{t}</span></td>"
                    f"<td>{html.escape(SHORT.get(r['group'], ''))}</td><td class='r'>${r['price']['close']:,.2f}</td>"
                    f"<td class='r {tone(s['bear']['return_10y'])}t'>{pc(s['bear']['return_10y'], sign=True)}</td>"
                    f"<td class='r'>{pc(s['base']['return_10y'], sign=True)}</td><td class='r'>{pc(s['bull']['return_10y'], sign=True)}</td>"
                    f"<td>{'Yes' if r['lopsided_on_price'] else ''}</td><td>{html.escape('; '.join(flags(r)) or '—')}</td></tr>")
    lop = [t for t in order if data[t]["lopsided_on_price"]]
    src = {data[t]["price_source"] for t in order}
    times = sorted({data[t]["price"]["session"] for t in order})
    price_line = ("Closing prices, " + ", ".join(times)) if src == {"close"} else f"Live prices, 10 Nov 2026, {times[0].split(' ')[1]}–{times[-1].split(' ')[1]} New York (to be updated with closing prices)"
    page = (tpl.replace("{{ROWS}}", "\n".join(rows)).replace("{{CARDS}}", "\n".join(card(t, data[t]) for t in order))
            .replace("{{N_LOP}}", str(len(lop))).replace("{{PRICE_LINE}}", price_line)
            .replace("{{LOP_LIST}}", ", ".join(html.escape(NAMES.get(t, t)) for t in lop)))
    narr = json.loads((HERE / "uw1_narrative.json").read_text())
    for k, v in narr.items():
        page = page.replace("{{" + k + "}}", v)
    Path(out_path).write_text(page)
    print("written", out_path, len(page), "lopsided:", lop, "price:", price_line)


if __name__ == "__main__":
    main(sys.argv[1])
