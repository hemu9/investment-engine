"""Klaviyo owner page from kv1_output.json and kv1_metrics.json (quotes verified by kv1_check.py).

    python3 -I diagnostics/six_q/kv1/kv1_page.py OUT.html
"""

import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "uw1")]
import ai_page  # noqa: E402
import uw1_page as up  # noqa: E402

G = "Owner addition: marketing software"
ai_page.NAMES["KVYO"] = "Klaviyo"
up.SHORT[G] = "Marketing software"
up.QUESTION[G] = ("Can Klaviyo keep growing near 25% a year for many years while turning much more of its revenue into owner cash, "
                  "as stock pay shrinks relative to sales?")


def pc(x, dp=1, sign=True):
    return "—" if x is None else (("−" if x < 0 else "+" if sign else "") + f"{abs(x) * 100:.{dp}f}%")


def m(x):
    return ("−" if x < 0 else "") + (f"${abs(x) / 1000:,.2f}B" if abs(x) >= 1000 else f"${abs(x):,.0f}M")


def main(out_path):
    o = json.loads((HERE / "kv1_output.json").read_text())
    mt = json.loads((HERE / "kv1_metrics.json").read_text())
    Q = {q["key"]: html.escape(q["text"]) for q in mt["quotes"]}
    F = mt["facts_from_companyfacts"]
    sq, uw, vh, ins, pr = o["sq"], o["uw"], o["valuation_history"], o["insiders"], o["price_requires"]
    u2, sc = uw["uw2"], uw["scenarios"]
    card = up.card("KVYO", uw)
    mv = sq["market_value_usd_b"] * 1000
    g25 = pr["owner_cash_needed_year10_usd_m"] / (pr["ttm_revenue_usd_m"] * 1.25 ** 10)
    req = "".join(f"<tr><td>{html.escape(r['case'])}</td><td class='r'>{pc(r['growth'])}</td><td class='r'>{m(r['revenue_y10_usd_m'])}</td><td class='r'><strong>{pc(r['owner_cash_margin_needed'], 0, False)}</strong></td></tr>" for r in pr["rows"])
    yrs = "; ".join(f"{x['fy']}: {x['multiple']:.0f}×" for x in vh["past"] if x["multiple"])
    ws = F["weighted_diluted_shares_m"]
    tpl = (SQ / "uw1" / "uw1_template.html").read_text()
    style = tpl[tpl.index("<style>"):tpl.index("</style>") + 8]
    page = f'''<title>Klaviyo Underwriting</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
{style}
<div class="wrap">
  <header>
    <div class="eyebrow">Underwriting · research only, not advice</div>
    <h1>Klaviyo (NYSE: KVYO): is it lopsided?</h1>
    <div class="meta"><span>Close ${sq['price']['close']:,.2f} · {html.escape(sq['price']['session'])}</span><span>Market value ${sq['market_value_usd_b']:,.1f}B</span><span>Figures: 12 months to 30 Sep 2026</span><span><a href="https://claude.ai/artifact/9r6NN4m8NuThG3xYXnCUEs">Candidates page</a></span></div>
  </header>
  <section class="answer" aria-label="The answer">
    <h2>The answer in brief</h2>
    <p><strong>No, not at this price.</strong> Klaviyo is growing fast and has plenty of cash, but it turns little of its revenue into owner cash so far: {m(sq['owner_cash_usd_m']['strict'])} over the past 12 months, against a market value of {m(mv)}. That's about {vh['today']:.0f}× owner cash. Over ten years, the bad case returns about {pc(sc['bear']['return_10y'])} a year, the typical case {pc(sc['base']['return_10y'])} and the good case only {pc(sc['bull']['return_10y'])}. To be lopsided, the bad case has to make money and the good case has to reach 15% a year. Neither happens here. Owner cash would have to grow about {pc(u2['S1_breakeven_yearly_change'], 0, False)} a year just to get your money back.</p>
    <p><strong>What the price is betting on:</strong> growth staying unusually high for many years. A 10% yearly return needs about {m(pr['owner_cash_needed_year10_usd_m'])} of owner cash a year by year 10. If Klaviyo grows like a typical company its size, that means keeping {pc(pr['rows'][0]['owner_cash_margin_needed'], 0, False)} of revenue as owner cash. Today it keeps {pc(pr['owner_cash_margin_ttm'], 1, False)}. If it keeps up its current ~25% growth for ten years, about {pc(g25, 0, False)} would do. That's close to today, which is why the stock isn't absurd. But very few companies its size grow that fast for that long.</p>
    <p><strong>The good news is real.</strong></p>
    <ul>
      <li>Revenue grew 25% in July–September, and the company raised its full-year forecast.</li>
      <li>Customers spending over $250,000 a year rose 49%.</li>
      <li>It has {m(sq['Q4']['net_cash_usd_m'])} of net cash and no debt.</li>
      <li>It spent {m(F['buybacks_9m2026_usd_m'])} buying back shares this year ({pc(F['buybacks_9m2026_usd_m'] / mv, 1, False)} of its value), and has authorised $300M more. Its diluted share count fell from {ws['2026-03-31']:.1f}M in March to {ws['2026-09-30']:.1f}M in September.</li>
    </ul>
    <p><strong>The warning signs:</strong></p>
    <ul>
      <li>Stock pay is {pc(pr['sbc_share_of_revenue_ttm'], 0, False)} of revenue.</li>
      <li>The company's own free-cash-flow figure for the quarter fell to $24.8M from $47.1M.</li>
      <li>Insiders and early investors sold about {m(ins['sales_usd'] / 1e6)} of stock in the year to September ({ins['sales_n']} sales, including founders and the early investor Summit Partners), against one purchase of $0.3M.</li>
    </ul>
    <p>The shares are at ${sq['price']['close']:,.2f}, against a first close of $32.76 in September 2023, a high of $49.19 in February 2025 and a low of $12.86 in June 2026. This is a starting point for research, not a buy or sell call.</p>
  </section>
  <section>
    <h2>What the price requires</h2>
    <p>Owner cash needed in year 10 for a 10% yearly return, if the business is then valued at 20× that cash: <strong>{m(pr['owner_cash_needed_year10_usd_m'])}</strong>. Here it is as a share of year-10 revenue under three growth paths, fixed in the plan before any data was fetched:</p>
    <div class="table-box"><table style="min-width:560px"><tr><th>Revenue grows at</th><th class="r">A year</th><th class="r">Year-10 revenue</th><th class="r">Owner cash needed, as a share of revenue</th></tr>{req}</table></div>
    <p class="note">For comparison, over the past 12 months: owner cash was {pc(pr['owner_cash_margin_ttm'], 1, False)} of revenue, {pc(pr['cash_before_stock_pay_margin_ttm'], 1, False)} before stock pay, and stock pay was {pc(pr['sbc_share_of_revenue_ttm'], 1, False)}. <em>Added after the results were seen (not in the plan):</em> at the company's guided ~25% growth kept up for ten years, the share needed is about {pc(g25, 1, False)}.</p>
  </section>
  <section>
    <h2>The latest quarter, in the company's words</h2>
    <p class="note">From its 4 November 2026 results release. Every quote is checked word for word against the filing.</p>
    <ul>
      <li>“{Q['q3_revenue']}”</li>
      <li>“{Q['guidance']}”</li>
      <li>“{Q['big_customers']}”</li>
      <li>“{Q['buyback_done']}” “{Q['buyback_new']}”</li>
      <li>Company-defined free cash flow, July–September 2026 against 2025 ($ thousands): “{Q['fcf_q3']}”</li>
    </ul>
  </section>
  <section class="cards-list">
    {card}
  </section>
  <section class="prose">
    <h2>Against its own past</h2>
    <p>Price ÷ owner cash per share on the day each annual report was filed (earlier years had negative owner cash): {yrs}. Today: {vh['today']:.0f}×. That's the lowest yet, because the cash has grown faster than the price, but it's still very high.</p>
    <h2>Read with care</h2>
    <ul>
      <li><strong>“Diluting” on the card</strong> reflects the share count from 2021 to 2025, which includes the 2023 IPO. Buybacks have reversed it since March 2026 (see above). The card's “buybacks: none” comes from a tag gap: the filings show {m(F['buybacks_9m2026_usd_m'])} of buybacks in 2026.</li>
      <li><strong>Price</strong> is the 12 Nov close, under our standard rule. The stock traded around $22.30 on 13 Nov.</li>
      <li><strong>Insider data</strong> covers Forms 4 filed from Oct 2025 to Sep 2026. {ins['forms4_after_window']} later filings aren't read yet. Sales by founders and early investors are common a few years after a listing, and aren't a verdict on their own.</li>
      <li><strong>Our historical test</strong> of this screen, since independently reviewed, found no consistent edge for companies that pass it. Passing would mean “worth a look”, not “likely to beat the market”.</li>
      <li><strong>Not covered:</strong> net revenue retention (not in the release text we checked), competition, and whether AI agents strengthen or weaken its position. Not independently reviewed.</li>
    </ul>
    <p class="note">Research only. Not a recommendation to buy, hold or sell.</p>
  </section>
  <footer>
    <div><strong>Sources:</strong> Klaviyo's 10-K (fiscal 2025), SEC XBRL data, and its 8-K results release of 4 Nov 2026 · SEC Form 3/4/5 data sets · price from Yahoo Finance (not an official exchange price) · growth history from <em>The Base Rate Book</em> (Credit Suisse, 2016).</div>
    <div><strong>Full record:</strong> <code>diagnostics/six_q/kv1/</code> on branch <code>research/six-question-pass</code>. The plan was fixed before any new data was fetched.</div>
  </footer>
</div>'''
    page = page.replace("$-", "−$")
    Path(out_path).write_text(page)
    print("written", out_path, len(page))


if __name__ == "__main__":
    main(sys.argv[1])
