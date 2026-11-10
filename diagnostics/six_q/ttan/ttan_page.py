"""ServiceTitan owner page from ttan_output.json (every number from that file)."""

import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "uw1"))
import ai_page  # noqa: E402
import uw1_page as up  # noqa: E402

ai_page.NAMES["TTAN"] = "ServiceTitan"
up.QUESTION["Owner addition: software for trade contractors"] = (
    "Can it keep growing customers and spend per customer quickly while bringing stock pay down from about a fifth of revenue? "
    "And does AI make its software for tradespeople more valuable, or let cheaper tools copy it?")
up.SHORT["Owner addition: software for trade contractors"] = "Software for trade contractors"


def main(out_path):
    o = json.loads((HERE / "ttan_output.json").read_text())
    uw, ill, sq = o["uw1"], o["illustration"], o["sq3"]
    uw = dict(uw)
    if uw.get("ai_risk_sentence") and uw["ai_risk_sentence"].rstrip()[-1] not in ".!?":
        uw["ai_risk_sentence"] = uw["ai_risk_sentence"].rstrip() + " …"  # display only: the extraction cut it off
    card = up.card("TTAN", uw)
    card = card.replace("(stock splits allowed for).</p>",
                        "(stock splits allowed for). Share counts before the December 2024 listing leave out pre-listing shares, "
                        "so the per-share column and the share-count growth can't be compared across years.</p>")
    card = card.replace("<li>debt can&#x27;t be determined from its filings</li>",
                        "<li>debt can&#x27;t be determined from its filings</li><li>too recently listed to judge cash per share</li>")
    card = re.sub(r"<h4>Ten-year scenarios from today's price</h4>\s*<div class=\"scen\">.*?</div>\s*</div>",
                  "<h4>Ten-year scenarios from today's price</h4><p class='muted'>Not computed: the scenarios grow today's spare cash, "
                  "and ServiceTitan's is below zero. See \"What the price needs\" above.</p>", card, flags=re.S)
    tpl = (HERE.parent / "uw1" / "uw1_template.html").read_text()
    style = tpl[tpl.index("<style>"):tpl.index("</style>") + 8]
    m = lambda x: ("−" if x < 0 else "") + (f"${abs(x) / 1000:,.2f}B" if abs(x) >= 1000 else f"${abs(x):,.0f}M")  # noqa: E731
    p = lambda x: ("−" if x < 0 else "") + f"{abs(x) * 100:.0f}%"  # noqa: E731
    h = uw["history"]
    rows = "".join(f"<tr><td>{html.escape(r['case'])}</td><td class='r'>{p(r['growth'])} a year</td><td class='r'>{m(r['revenue_y10_usd_m'])}</td>"
                   f"<td class='r'><strong>{p(r['owner_cash_margin_needed'])}</strong></td></tr>" for r in ill["rows"])
    page = f'''<title>ServiceTitan Underwriting</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
{style}
<div class="wrap">
  <header>
    <div class="eyebrow">Underwriting · research only, not advice</div>
    <h1>ServiceTitan (NASDAQ: TTAN)</h1>
    <div class="meta"><span>Price ${uw['price']['close']:,.2f} · {html.escape(uw['price']['session'])} (before the close)</span><span>Market value {m(ill['market_value_usd_m'])}</span><span>Figures in US$</span></div>
  </header>
  <section class="answer" aria-label="The answer">
    <h2>The answer in brief</h2>
    <p><strong>ServiceTitan's price can't be tested against today's cash.</strong> After paying staff in stock, it still spends more than it brings in: {m(sq['owner_cash_usd_m']['strict'])} over the last 12 months.</p>
    <p>The trend is improving fast:</p>
    <ul>
      <li>Spare cash went from {m(h['2023-01-31']['owner_cash_usd_m'])} (year to Jan 2023) to {m(h['2026-01-31']['owner_cash_usd_m'])} (year to Jan 2026).</li>
      <li>Gross margin rose from {p(h['2023-01-31']['gross_margin'])} to {p(h['2026-01-31']['gross_margin'])}.</li>
      <li>Revenue grew {p(ill['latest_fy_revenue_growth'])} last year, to {m(sq['ttm_usd_m']['REV'])} over the last 12 months.</li>
    </ul>
    <p>Before stock pay the business produces cash, about {p(ill['cash_before_stock_pay_margin_ttm'])} of revenue. Stock pay costs about {p(ill['sbc_share_of_revenue_ttm'])} of revenue. That's the same pattern as Cloudflare.</p>
    <p><strong>The price is a bet that fast growth lasts for many years and that stock pay shrinks.</strong> It isn't lopsided in your favour on today's numbers. It isn't a sell call either.</p>
  </section>
  <section>
    <h2>What the price needs</h2>
    <p>To earn 10% a year from today's price, a buyer needs ServiceTitan to make about <strong>{m(ill['owner_cash_needed_year10_usd_m'])}</strong> a year of spare cash in ten years, valued then at 20 times that cash. How much of its revenue it would have to keep as spare cash depends on how fast it grows:</p>
    <div class="table-box"><table style="min-width:520px">
      <tr><th>If revenue grows at</th><th class="r">Growth</th><th class="r">Revenue in ten years</th><th class="r">Spare cash it must keep, as a share of revenue</th></tr>
      {rows}
    </table></div>
    <p class="note">Today that share is {p(ill['owner_cash_margin_ttm'])}. Very few companies keep growing about 25% a year for ten years. This table is simple arithmetic added after the plan was frozen, and is labelled that way in the record.</p>
  </section>
  <section class="cards-list">
    {card}
  </section>
  <section class="prose">
    <h2>Read with care</h2>
    <ul>
      <li><strong>Too new to judge share-count history.</strong> ServiceTitan listed in December 2024. Share counts before then don't include all of its pre-listing shares, so its cash-per-share history can't be read.</li>
      <li><strong>Debt is marked unknown</strong> because its filings report interest costs but no debt figure. Interest fell to $0.4M over the last six months with no interest paid, which suggests little or no debt now, against {m(479.5)} of cash. That's an inference.</li>
      <li><strong>Live price.</strong> The price is from mid-afternoon on 10 Nov 2026, not the close.</li>
      <li><strong>Not covered:</strong> whether its customers, partners and serious investors are committing real money (the independent backing test), and whether its advantage lasts.</li>
    </ul>
    <p class="note">Research only. Not a recommendation to buy, hold or sell.</p>
  </section>
  <footer>
    <div><strong>Sources:</strong> ServiceTitan's 10-K (year to 31 Jan 2026) and SEC XBRL data for its 10-K and 10-Q filings · price from Yahoo Finance (not an official exchange price) · growth history from <em>The Base Rate Book</em> (Credit Suisse, 2016).</div>
    <div><strong>Full record:</strong> <code>diagnostics/six_q/ttan/</code> on branch <code>research/six-question-pass</code> (draft pull request #62).</div>
  </footer>
</div>'''
    page = page.replace("$-", "−$")  # negative money from the shared card
    Path(out_path).write_text(page)
    print("written", out_path, len(page))


if __name__ == "__main__":
    main(sys.argv[1])
