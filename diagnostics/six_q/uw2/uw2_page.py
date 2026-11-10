"""Owner page for UW-2 from uw2_output.json, uw2_checks.json and uw1_output.json (every number from those files).

    python3 -I diagnostics/six_q/uw2/uw2_page.py OUT.html
"""

import html
import json
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "uw1"))
from ai_page import NAMES  # noqa: E402
import uw1_page as up  # noqa: E402


def pc(x, dp=1, sign=True):
    if x is None:
        return "—"
    q = (Decimal(str(abs(x))) * 100).quantize(Decimal(1).scaleb(-dp), rounding=ROUND_HALF_UP)  # half-up, as in the record
    s = f"{q}%"
    return ("−" if x < 0 else "+" if sign else "") + s


def m(x):
    return ("−" if x < 0 else "") + (f"${abs(x) / 1000:,.1f}B" if abs(x) >= 1000 else f"${abs(x):,.0f}M")


def cell(x):
    return f"<td class='r{' negt' if x is not None and x < 0 else ''}'>{pc(x)}</td>"


def facts(t, u, c, w):
    """The same facts for every company, with no cut-offs; numbers from the stored files."""
    c1, c2 = c["C1_prepayments"], c["C2_ocf_over_net_income"]
    fy = u["S2_owner_cash_fy_usd_m"]
    n = [f"Spare cash in its last three fiscal years: {' → '.join(m(x) for x in fy)}. Last 12 months: {m(u['owner_cash_used_usd_m'])}."]
    if isinstance(c1, dict):
        n.append(f"Customer prepayments (cash received before the work is done): {m(c1['from_usd_m'])} → {m(c1['to_usd_m'])} in the year to {c1['to'][:7]}, "
                 f"a rise equal to {pc(c1['change_over_ttm_owner_cash'], 0, False)} of its last-12-month spare cash.")
    else:
        n.append("Customer prepayments: no current figure in its filings.")
    n.append("Operating cash as a multiple of profit, last three fiscal years: " + ", ".join(f"{v:.2f}×" for v in c2.values()) + ".")
    fl = up.flags(w)
    if fl:
        n.append("Watch: " + html.escape("; ".join(fl)) + ".")
    n.append(f"<em>Main question to research:</em> {html.escape(up.QUESTION.get(w['group'], ''))}")
    return n


def main(out_path):
    u2 = json.loads((HERE / "uw2_output.json").read_text())
    ch = json.loads((HERE / "uw2_checks.json").read_text())["companies"]
    w1 = json.loads((HERE.parent / "uw1" / "uw1_output.json").read_text())["companies"]
    sel = sorted(u2["selection"], key=lambda t: NAMES.get(t, t))
    U = u2["companies"]
    both = [t for t in sel if U[t]["uw1_bear_return_10y"] > 0 and (U[t]["S2_bear_return_from_mean3"] or -1) > 0]
    srcs = {U[t]["price_source"] for t in sel}
    times = sorted({U[t]["price"]["session"] for t in sel})
    price_line = ("Closing prices, " + ", ".join(times)) if srcs == {"close"} else \
        f"Live prices, 10 Nov 2026, {times[0].split(' ')[1]}–{times[-1].split(' ')[1]} New York (to be updated with closing prices)"
    rows = "".join(
        f"<tr><td><a href='#{t}'><strong>{html.escape(NAMES.get(t, t))}</strong></a> <span class='tk'>{t}</span></td>"
        f"<td class='r'>${U[t]['price']['close']:,.2f}</td>{cell(U[t]['uw1_bear_return_10y'])}"
        f"<td class='r'>{pc(-U[t]['S1_breakeven_yearly_change'], 1, False)} a year</td>{cell(U[t]['S2_bear_return_from_mean3'])}</tr>"
        for t in sel)
    cards = "".join(
        f"<article class='co' id='{t}'><div class='co-head'><h3>{html.escape(NAMES.get(t, t))} <span class='tk'>{t}</span></h3>"
        f"<span class='meta'>${U[t]['price']['close']:,.2f} · market value ${U[t]['market_value_usd_b']:,.1f}B · spare cash, last 12 months {m(U[t]['owner_cash_used_usd_m'])}</span></div>"
        f"<ul>{''.join(f'<li>{x}</li>' for x in facts(t, U[t], ch[t], w1[t]))}</ul></article>"
        for t in sel)
    fx = ch["FIX"]["C1_prepayments"]
    iv = list(ch["INTU"]["C2_ocf_over_net_income"].values())
    names_both = " and ".join(html.escape(NAMES.get(t, t)) for t in both)
    tpl = (HERE.parent / "uw1" / "uw1_template.html").read_text()
    style = tpl[tpl.index("<style>"):tpl.index("</style>") + 8]
    page = f'''<title>Lopsided Stocks Stress Test</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
{style}
<div class="wrap">
  <header>
    <div class="eyebrow">Stress test · research only, not advice</div>
    <h1>Are the “lopsided” stocks a buy today?</h1>
    <div class="meta"><span>{html.escape(price_line)}</span><span>From the <a href="https://claude.ai/artifact/ShHqCA9z8tzPyDcCo8LbwA">AI shortlist underwriting</a></span></div>
  </header>
  <section class="answer" aria-label="The answer">
    <h2>The answer in brief</h2>
    <p><strong>Not on this evidence.</strong> The decision is yours. But nothing here is enough to support buying yet.</p>
    <p>“Lopsided in your favour” meant one narrow thing. At today's price, if a company's spare cash shrank 3% a year for ten years and the market then valued it at 14 times that cash, you'd still make a little money. That's a reason to look harder, not a reason to buy.</p>
    <p>So the {len(sel)} were pushed harder, with the rules fixed before any number was worked out. <strong>Only {names_both} still make money in both tests.</strong> The other {len(sel) - len(both)} go negative when the test starts from their three-year average cash. Several clear zero only by a hair even before that.</p>
  </section>
  <section>
    <h2>The {len(sel)} under stress</h2>
    <div class="table-box"><table style="min-width:560px">
      <tr><th>Company</th><th class="r">Price</th><th class="r">Yearly return if cash shrinks 3% a year</th><th class="r">How fast cash can shrink before you only get your money back</th><th class="r">Same 3% case, starting from its 3-year average cash</th></tr>
      {rows}
    </table></div>
    <p class="note">Returns are yearly over ten years, from today's price, valued at 14 times spare cash at the end. “Spare cash” is cash from operations minus investment spending minus stock paid to staff. The last column asks how much the result depends on the latest 12 months. It is harsh on fast growers, whose latest year is naturally above their average, so it's a test, not a forecast. Negative returns are in red. There is no other pass or fail line.</p>
  </section>
  <section class="prose">
    <h2>What stands out</h2>
    <ul>
      <li><strong>Comfort Systems' result rests on prepayments.</strong> Customers paid ahead for work not yet done. Prepayments rose {m(fx['change_usd_m'])} in a year, equal to {pc(fx['change_over_ttm_owner_cash'], 0, False)} of the {m(U['FIX']['owner_cash_used_usd_m'])} of spare cash the test starts from. That cash reverses as the projects get built. Starting from its three-year average instead, the 3% case loses {pc(-U['FIX']['S2_bear_return_from_mean3'], 1, False)} a year.</li>
      <li><strong>Intuit's cash jumped relative to its profit</strong>, to {iv[-1]:.2f}× last year from {iv[0]:.2f}× and {iv[1]:.2f}× before, while prepayments barely moved. Why isn't established yet. Check it before relying on last year's cash.</li>
      <li><strong>IBM, Uber and The Trade Desk clear zero by a hair</strong> in the 3% case ({pc(U['IBM']['uw1_bear_return_10y'])}, {pc(U['UBER']['uw1_bear_return_10y'])} and {pc(U['TTD']['uw1_bear_return_10y'])} a year). Each goes negative from its three-year average. For Uber and The Trade Desk that partly reflects fast recent growth.</li>
    </ul>
  </section>
  <section class="cards-list">
    <h2>Company by company</h2>
    {cards}
  </section>
  <section class="prose">
    <h2>What's still missing before anyone should buy</h2>
    <ul>
      <li><strong>Their real risk.</strong> Most of these are priced as possible AI losers. The test assumed cash shrinks 3% a year. Whether AI makes it shrink faster is the real question. Answering it needs their customer counts, retention and pricing over recent quarters.</li>
      <li><strong>Backing.</strong> Are insiders, big customers and serious investors putting real money in? Not researched.</li>
      <li><strong>An independent check.</strong> The last independent review found serious errors in earlier work. This newer work hasn't been checked yet.</li>
    </ul>
    <p><strong>Suggested next step:</strong> look closely at {names_both} on the first two, and have the newer work independently checked before acting.</p>
    <p class="note">Research only. Not a recommendation to buy, hold or sell.</p>
  </section>
  <footer>
    <div><strong>Sources:</strong> each company's SEC XBRL filings (10-K and 10-Q) · prices from Yahoo Finance (not an official exchange price).</div>
    <div><strong>Full record:</strong> <code>diagnostics/six_q/uw2/</code> on branch <code>research/six-question-pass</code> (draft pull request #62). The two tests were fixed before computing. The prepayment and cash-versus-profit checks were added after seeing the results, and are labelled that way.</div>
  </footer>
</div>'''
    Path(out_path).write_text(page)
    print("written", out_path, len(page), "both:", both, price_line)


if __name__ == "__main__":
    main(sys.argv[1])
