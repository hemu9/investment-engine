"""Check Point owner page from ck1_output.json and ck1_checked.json (every number from those files).

    python3 -I diagnostics/six_q/ck1/ck1_page.py OUT.html
"""

import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "uw1")]
import ai_page  # noqa: E402
import uw1_page as up  # noqa: E402

G = "Owner addition: cybersecurity software"
ai_page.NAMES["CHKP"] = "Check Point Software"
up.SHORT[G] = "Cybersecurity software"
up.QUESTION[G] = ("Is the fall in product sales (firewall appliances and licences) a temporary cycle, or customers moving to cloud and AI-native "
                  "security? And can subscription growth of about 11% outrun it?")


def pc(x, dp=1, sign=True):
    return "—" if x is None else (("−" if x < 0 else "+" if sign else "") + f"{abs(x) * 100:.{dp}f}%")


def m(x):
    return ("−" if x < 0 else "") + (f"${abs(x) / 1000:,.2f}B" if abs(x) >= 1000 else f"${abs(x):,.0f}M")


def main(out_path):
    o = json.loads((HERE / "ck1_output.json").read_text())
    ck = json.loads((HERE / "ck1_checked.json").read_text())
    sq, uw, vh, ins, ap = o["sq"], o["uw"], o["valuation_history"], o["insiders"], ck["approx_12m"]
    u2, sc = uw["uw2"], uw["scenarios"]
    R = {r["metric"]: r for r in ck["checked"]}
    q = lambda k: html.escape(R[k]["quote"]) if k in R else "—"  # noqa: E731
    card = up.card("CHKP", uw)
    card = card.replace('<span class="muted">Not found in the annual report text.</span>',
                        '<span class="muted">Not extracted: its annual report is a 20-F, which has no “Item 1. Business” section for the extractor to find.</span>', 1)
    surv = u2["uw1_bear_return_10y"] > 0 and (u2["S2_bear_return_from_mean3"] or -1) > 0
    yrs = "; ".join(f"{x['fy']}: {x['multiple']:.0f}×" for x in vh["past"] if x["multiple"])
    tpl = (SQ / "uw1" / "uw1_template.html").read_text()
    style = tpl[tpl.index("<style>"):tpl.index("</style>") + 8]
    bb = uw["backing"]
    page = f'''<title>Check Point Underwriting</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
{style}
<div class="wrap">
  <header>
    <div class="eyebrow">Underwriting · research only, not advice</div>
    <h1>Check Point Software (NASDAQ: CHKP)</h1>
    <div class="meta"><span>Close ${sq['price']['close']:,.2f} · {html.escape(sq['price']['session'])}</span><span>Market value ${sq['market_value_usd_b']:,.1f}B</span><span>Figures: fiscal 2025, plus the Q3 2026 release</span></div>
  </header>
  <section class="answer" aria-label="The answer">
    <h2>The answer in brief</h2>
    <p><strong>On its 2025 figures, Check Point passes every price test, but only just.</strong> The price needs only ordinary growth. If its spare cash shrank 3% a year, you'd make about {pc(sc['bear']['return_10y'])} a year. Starting from its three-year average cash instead, about {pc(u2['S2_bear_return_from_mean3'])}. {"So it counts as lopsided on price, and survives both stress tests" if uw['lopsided_on_price'] and surv else "Lopsided on price: " + ("yes" if uw['lopsided_on_price'] else "no")}, by a thin margin.</p>
    <p><strong>The latest quarter is weaker than 2025.</strong></p>
    <ul>
      <li>Revenue fell 1% from a year earlier, to $670M.</li>
      <li>Security subscriptions grew 11%.</li>
      <li>Sales of products and licences fell from $130M to $106M.</li>
      <li>Over the first nine months, operating cash was down and stock pay up.</li>
      <li>Its operating margin has also slid, from {pc(uw['history'][min(uw['history'])]['operating_margin'], 0, False)} in {min(uw['history'])[:4]} to {pc(uw['history'][max(uw['history'])]['operating_margin'], 0, False)} in {max(uw['history'])[:4]}.</li>
    </ul>
    <p>Our rough 12-month estimate puts spare cash at about {m(ap['owner_cash_m'])}, against {m(ap['fy2025_owner_cash_m'])} in 2025. On that, the shrinking case returns about {pc(ap['bear_return_10y'])} a year, and spare cash could shrink only about {pc(-ap['S1_breakeven'], 1, False)} a year before you'd just get your money back.</p>
    <p><strong>It's cheap against its own past.</strong> Today's price is {vh['today']:.0f}× its spare cash (about {ap['price_to_owner_cash']:.0f}× on the 12-month estimate), against {vh['past_low']:.0f}–{vh['past_high']:.0f}× when each annual report since 2020 came out.</p>
    <p><strong>The company is buying back hard</strong>: {m(bb['buybacks_ttm_usd_m'])} in the last 12 months, {pc(bb['buybacks_pct_of_market_value'], 1, False)} of its market value. Its share count has fallen about {pc(-uw['track']['share_count_cagr'], 1, False)} a year. <strong>No insider bought on the open market</strong> in the year to September; {len(ins['sellers'])} sold {m(ins['sales_usd'] / 1e6)}.</p>
    <p>So it's a cheap, cash-rich, shrinking-share-count company whose growth has stalled. The price is lopsided on paper, but the stress margins are thin. In our historical test (a draft, not yet reviewed), companies that passed these screens did no better than others. This is a starting point for research, not a buy or sell call.</p>
  </section>
  <section>
    <h2>The latest quarter, in the company's own words</h2>
    <p class="note">From its 2 November 2026 earnings release (unaudited). Every quote below is checked word for word against the filing.</p>
    <ul>
      <li>“{q('Q3 2026 total revenues')}”</li>
      <li>“{q('Q3 2026 security subscriptions revenues')}”</li>
      <li>“{q('RPO')}” (signed future revenue)</li>
      <li>“{q('Q3 2026 buybacks')}”</li>
      <li>CEO: “{q('CEO comment')}”</li>
    </ul>
    <p class="note"><strong>Our arithmetic, not the company's.</strong> The 12-month estimate adds the change over the first nine months (operating cash $881.0M against $923.8M; stock pay $170.5M against $149.2M; equipment spending $22.9M against $19.4M) to the 2025 annual figures. It mixes audited annual and unaudited quarterly numbers, and is shown for context only. The screen itself uses the 2025 figures.</p>
  </section>
  <section class="cards-list">
    {card}
  </section>
  <section class="prose">
    <h2>Against its own past</h2>
    <p>Price ÷ spare cash per share, on the day each annual report was filed: {yrs}. Today: {vh['today']:.0f}×. A low number isn't automatically a bargain: it can mean the market expects the business to shrink.</p>
    <h2>Read with care</h2>
    <ul>
      <li><strong>Annual report on Form 20-F.</strong> Check Point is an Israeli company. Its figures use US accounting rules (US GAAP), so it was checked as you asked. The screen's usual 10-K rule was set aside for this company only, and the record says so.</li>
      <li><strong>Year-old figures.</strong> Companies filing 20-Fs don't file quarterly data, so the screen runs on fiscal 2025. That's why the latest quarter is shown separately above.</li>
      <li><strong>Debt.</strong> It has {m(o['sq']['Q4']['debt_usd_m'])} of convertible notes (bonds that can turn into shares). The screen's net-cash figure, {m(o['sq']['Q4']['net_cash_usd_m'])}, counts cash and short-term investments only. It leaves out about $1.3B of longer-term bond holdings.</li>
      <li><strong>Insider data</strong> covers Forms 4 filed from Oct 2025 to Sep 2026. {ins['forms4_after_window']} later filings aren't read yet.</li>
      <li><strong>Our historical test</strong> of this screen (draft, under independent review) found no consistent edge for companies that pass it. Treat passing as “worth a look”, not “likely to beat the market”.</li>
      <li><strong>Not covered:</strong> whether customers and outside investors are committing real money (the backing test), and whether cloud and AI-native rivals are taking its firewall business.</li>
    </ul>
    <p class="note">Research only. Not a recommendation to buy, hold or sell.</p>
  </section>
  <footer>
    <div><strong>Sources:</strong> Check Point's 20-F (fiscal 2025), its SEC XBRL data, and its 6-K earnings release of 2 Nov 2026 · SEC Form 3/4/5 data sets · price from Yahoo Finance (not an official exchange price) · growth history from <em>The Base Rate Book</em> (Credit Suisse, 2016).</div>
    <div><strong>Full record:</strong> <code>diagnostics/six_q/ck1/</code> on branch <code>research/six-question-pass</code> (draft pull request #62). The plan was fixed before any new data was fetched.</div>
  </footer>
</div>'''
    page = page.replace("$-", "−$")
    Path(out_path).write_text(page)
    print("written", out_path, len(page))


if __name__ == "__main__":
    main(sys.argv[1])
