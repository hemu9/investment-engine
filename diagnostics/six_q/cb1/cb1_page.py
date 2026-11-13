"""CB-1 owner page from cb1_output.json and cb1_manual.json (quotes verified by cb1_check.py)."""

import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent


def b(v):
    v = float(v)
    return ("−" if v < 0 else "") + (f"${abs(v) / 1000:,.2f}B" if abs(v) >= 1000 else f"${abs(v):,.0f}M")


def p(v, dp=0):
    return ("−" if v < 0 else "") + f"{abs(v) * 100:.{dp}f}%"


def main(out):
    o = json.loads((HERE / "cb1_output.json").read_text())
    m = json.loads((HERE / "cb1_manual.json").read_text())
    ev = {}
    for e in m["evidence"]:
        ev.setdefault(e["topic"], []).append(e["quote"])
    q = lambda topic, i=0: f"<blockquote>“{html.escape(ev[topic][i])}”</blockquote>"  # noqa: E731
    t, h = o["ttm_to_2026_09_30_usd_m"], o["history"]
    oc24 = (h["fy2024"]["ocf"] - h["fy2024"]["capex"] - h["fy2024"]["sbc"])
    oc25 = (h["fy2025"]["ocf"] - h["fy2025"]["capex"] - h["fy2025"]["sbc"])
    hist_rows = "".join(f"<tr><td>{lab}</td><td class='r'>{b(a)}</td><td class='r'>{b(c)}</td><td class='r'>{b(d)}</td></tr>" for lab, a, c, d in (
        ("Revenue", h["fy2024"]["revenue"], h["fy2025"]["revenue"], t["revenue"]),
        ("Gross profit", h["fy2024"]["gross_profit"], h["fy2025"]["gross_profit"], t["gross_profit"]),
        ("Operating profit", h["fy2024"]["operating_income"], h["fy2025"]["operating_income"], t["operating_income"]),
        ("Operating cash flow", h["fy2024"]["ocf"], h["fy2025"]["ocf"], t["ocf"]),
        ("Spending on equipment and data centres", h["fy2024"]["capex"], h["fy2025"]["capex"], t["capex"]),
        ("Stock pay", h["fy2024"]["sbc"], h["fy2025"]["sbc"], t["sbc"]))) + \
        f"<tr><td><strong>Owner cash</strong> (operating cash − spending − stock pay)</td><td class='r'><strong>{b(oc24)}</strong></td><td class='r'><strong>{b(oc25)}</strong></td><td class='r'><strong>{b(o['owner_cash_ttm_usd_m'])}</strong></td></tr>"
    pr = o["price_requires"]
    req_rows = "".join(f"<tr><td>{html.escape(r['case'])}</td><td class='r'>{p(r['growth'], 1)}</td><td class='r'>{b(r['revenue_y10_usd_m'])}</td><td class='r'><strong>{p(r['owner_cash_margin_needed'])}</strong></td></tr>" for r in pr["rows"])
    ph = o["post_hoc_backlog"]
    ipo = o["ipo"]
    sh = o["shares"]
    tpl = (SQ / "uw1" / "uw1_template.html").read_text()
    style = tpl[tpl.index("<style>"):tpl.index("</style>")] + "\n  blockquote{margin:8px 0 12px;padding:8px 14px;border-left:3px solid var(--accent);background:var(--accent-soft);font-size:15px}\n</style>"
    page = f'''<title>Cerebras Underwriting</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
{style}
<div class="wrap">
  <header>
    <div class="eyebrow">Underwriting · research only, not advice</div>
    <h1>Cerebras (CBRS): what today's price is asking for</h1>
    <div class="meta"><span>Price ${o['price']['close']:.2f}, close of 12 Nov 2026</span><span>Market value {b(o['market_value_usd_m'])}</span><span>Q3 results came out after this close</span><span><a href="https://claude.ai/artifact/9r6NN4m8NuThG3xYXnCUEs">Candidates page</a></span></div>
  </header>
  <section class="answer" aria-label="The answer">
    <h2>The answer in brief</h2>
    <p><strong>It can't be valued on the cash it makes today, because it burns a lot of cash.</strong> Over the 12 months to September, Cerebras had {b(t['revenue'])} of revenue but used {b(-o['owner_cash_ttm_usd_m'])} of owner cash: operating cash flow of {b(t['ocf'])}, {b(t['capex'])} spent on equipment and data centres, and {b(t['sbc'])} of stock pay.</p>
    <p><strong>The price needs a much bigger and very profitable business.</strong> At a market value of {b(o['market_value_usd_m'])}, a 10% yearly return over ten years needs about {b(pr['owner_cash_needed_year10_usd_m'])} of owner cash a year by year 10. At the growth typical for a company its size, that is more than all its revenue would be. Even if revenue reached the yearly rate its signed contracts imply (about {b(ph['per_year_months_25_48_usd_m'])}) and stopped growing there, it would have to keep about {p(ph['owner_cash_margin_needed_at_months_25_48_rate'])} of that revenue as owner cash. Today it keeps about {p(o['margins_ttm']['gross'])} as gross profit, before any other costs.</p>
    <p><strong>The bull case is real but rests on very few customers.</strong> Cerebras has ${ph['backlog_usd_m'] / 1000:.1f}B of signed future revenue, mostly from OpenAI. But OpenAI also lent it about $1.0B and holds a warrant for up to 33.4M shares at almost no cost. Three customers made up 79% of revenue this year, and two of them (MBZUAI and G42) are related to each other.</p>
    <p><strong>Not lopsided in your favour at this price.</strong> The shares are {p(1 - o['price']['close'] / ipo['price'])} below the ${ipo['price']:.0f} IPO price and {p(1 - o['price']['close'] / ipo['first_close'])} below the first day's close. A big fall is not the same as a cheap price: even after it, the price assumes years of very fast, profitable growth.</p>
  </section>
  <section>
    <h2>The numbers</h2>
    <div class="table-box"><table style="min-width:640px"><tr><th></th><th class="r">2024</th><th class="r">2025</th><th class="r">12 months to Sep 2026</th></tr>{hist_rows}</table></div>
    <ul class="note">
      <li><strong>2024's positive owner cash came from customer prepayments.</strong> Customer deposits rose by $640M that year, and were later drawn down. It is not a sign of a cash-generating business.</li>
      <li><strong>2025's reported profit of {b(h['fy2025']['net_income'])}</strong> includes a one-time {b(-h['fy2025']['forward_contract_gain_loss'])} accounting gain, so it is not a sign of profitability.</li>
      <li><strong>Stock pay jumped after the IPO</strong> as employee share awards vested. The latest quarter alone was {b(o['sbc_q3_2026_annualised_usd_m'] / 4)}, about {b(o['sbc_q3_2026_annualised_usd_m'])} a year.</li>
      <li><strong>Revenue is reported after a deduction for the warrants given to customers:</strong> {b(82.739)} in the nine months, with {b(o['customer_warrant_assets_usd_m'])} still to be deducted in future periods.</li>
      <li><strong>Balance sheet:</strong> {b(o['cash_and_investments_usd_m'])} of cash and investments after the IPO, less {b(o['working_capital_loan_usd_m'])} still owed to OpenAI, leaves net cash of {b(o['net_cash_usd_m'])}. Market value less net cash is {b(o['enterprise_value_usd_m'])}, which is {o['ev_to_sales_ttm']:.0f}× the past 12 months' revenue.</li>
    </ul>
  </section>
  <section>
    <h2>What the price requires</h2>
    <p>Owner cash needed in year 10 for a 10% yearly return, if the business is then valued at 20× that cash: <strong>{b(pr['owner_cash_needed_year10_usd_m'])}</strong>. Here it is as a share of year-10 revenue under three growth paths (fixed in the plan before any data was fetched):</p>
    <div class="table-box"><table style="min-width:560px"><tr><th>Revenue grows at</th><th class="r">A year</th><th class="r">Year-10 revenue</th><th class="r">Owner cash needed, as a share of revenue</th></tr>{req_rows}</table></div>
    <p class="note">Shares above 100% are impossible. They mean ordinary growth can't get there. The last row shows what it would take instead: 2025's growth of 76% kept up for ten years. <em>Added after reading the backlog (not in the plan):</em> the signed contracts imply about {b(ph['per_year_months_1_24_usd_m'])} a year of revenue over the next two years and {b(ph['per_year_months_25_48_usd_m'])} a year in the two after. Holding revenue at the second rate would need a {p(ph['owner_cash_margin_needed_at_months_25_48_rate'])} owner-cash margin.</p>
  </section>
  <section class="prose">
    <h2>The OpenAI agreement, in the company's words</h2>
    {q('openai', 0)}{q('openai', 1)}{q('backlog', 0)}{q('backlog', 1)}
    <p><strong>What Cerebras gave in return:</strong></p>
    {q('openai', 2)}{q('openai', 3)}{q('openai', 4)}
    <p>So the commitment is real and signed, but it is paid for partly with Cerebras shares and financed partly by the customer. The ${ph['backlog_usd_m'] / 1000:.1f}B figure also includes estimates, as the company notes:</p>
    {q('backlog', 2)}
  </section>
  <section class="prose">
    <h2>Who the customers are</h2>
    <div class="table-box"><table style="min-width:520px"><tr><th>Share of revenue</th><th class="r">Jul–Sep 2026</th><th class="r">Jan–Sep 2026</th><th class="r">2025</th><th class="r">2024</th></tr>
      <tr><td>MBZUAI (Mohamed bin Zayed University of Artificial Intelligence)</td><td class="r">38%</td><td class="r">45%</td><td class="r">62%</td><td class="r">—</td></tr>
      <tr><td>OpenAI</td><td class="r">34%</td><td class="r">25%</td><td class="r">—</td><td class="r">—</td></tr>
      <tr><td>G42 (Group 42 Holding Ltd and affiliates)</td><td class="r">7%</td><td class="r">9%</td><td class="r">24%</td><td class="r">85%</td></tr></table></div>
    <p class="note">— means not stated in the passages we recorded. OpenAI's contract began in December 2025.</p>
    {q('customers', 5)}
    <p class="note">So MBZUAI and G42 are one relationship, not two independent endorsements. Other quoted risks follow.</p>
    {q('supply', 0)}{q('regulation', 0)}{q('controls', 0)}
  </section>
  <section class="prose">
    <h2>Who controls it, and the lock-up</h2>
    {q('voting', 0)}{q('voting', 1)}
    {q('lockup', 0)}{q('lockup', 1)}
    <p class="note">The prospectus is dated 13 May 2026, so the 180-day limit fell on about <strong>9 November 2026</strong>. That is my date arithmetic, not stated in the filing. Shares held since before the IPO can now be sold. The shares outstanding are {sh['total'] / 1e6:,.1f}M across three classes (cover date 5 Nov). The OpenAI and G42 warrants could add up to {(sh['warrants_up_to']['OpenAI'] + sh['warrants_up_to']['G42']) / 1e6:,.1f}M more.</p>
  </section>
  <section class="prose">
    <h2>Read with care</h2>
    <ul>
      <li><strong>The price is from before the results.</strong> Cerebras published its July–September results at 4:03 pm New York on 12 Nov, after the market closed. We don't have a price that reflects them.</li>
      <li><strong>No annual report yet.</strong> Our standard screen can't read Cerebras, so these figures were taken by hand from the IPO prospectus and the latest quarterly report. Every quote was checked word for word, and the quarterly figures match the SEC's tagged data exactly.</li>
      <li><strong>Not recorded:</strong> the count of employee options and share awards outstanding, and data-centre lease commitments that haven't started yet.</li>
      <li><strong>Our historical tests</strong> found no reliable edge from our screens or from warning flags. This page describes what the price assumes; it does not predict returns.</li>
      <li><strong>Not independently reviewed yet.</strong></li>
    </ul>
    <p class="note">Research only. Not a recommendation to buy, hold or sell.</p>
  </section>
  <footer><div><strong>Sources:</strong> SEC: Cerebras 10-Q for the quarter to 30 Sep 2026 (filed 12 Nov 2026), IPO prospectus (424B4, 13 May 2026), company facts and filing index. Yahoo daily prices. <strong>Record:</strong> <code>diagnostics/six_q/cb1/</code>, branch <code>research/six-question-pass</code>.</div></footer>
</div>'''
    Path(out).write_text(page)
    print("written", out, len(page))


if __name__ == "__main__":
    main(sys.argv[1])
