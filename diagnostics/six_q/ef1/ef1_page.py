"""EF-1 owner page from ef1_output.json (every number from that file).

    python3 -I diagnostics/six_q/ef1/ef1_page.py OUT.html
"""

import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "uw1"), str(HERE)]
import ef1  # noqa: E402

LABEL = {"IVV": "S&P 500", "RSP": "S&P 500, equal-weighted", "QQQM": "Nasdaq-100", "IWM": "Russell 2000 (small companies)", "VTV": "US large value",
         "USMV": "US minimum volatility", "SMH": "Semiconductors", "IGV": "Software", "CIBR": "Cybersecurity", "SKYY": "Cloud computing",
         "GRID": "Smart grid", "PAVE": "US infrastructure", "SRVR": "Data-centre and digital-infrastructure REITs", "XLU": "Utilities",
         "URA": "Uranium", "COPX": "Copper miners"}


def pc(x, dp=0, sign=False):
    if x is None:
        return "—"
    if round(abs(x) * 100, dp) == 0:
        return f"{0:.{dp}f}%"
    return ("−" if x < 0 else "+" if sign else "") + f"{abs(x) * 100:.{dp}f}%"


def main(out_path):
    F = json.loads((HERE / "ef1_output.json").read_text())["funds"]
    rows = []
    for grp, ts in ef1.FUNDS.items():
        rows.append(f"<tr class='grp'><td colspan='8'><strong>{html.escape(grp)}</strong></td></tr>")
        for t in sorted(ts, key=lambda t: LABEL[t]):
            o = F[t]
            b = o["buckets"]
            cov = b["covered"]
            low = cov < 0.4
            y = o["lookthrough_owner_cash_yield"]
            yc = "—" if y is None else (pc(y, 1) + (f" ({o['price_to_owner_cash']:.0f}×)" if o["price_to_owner_cash"] else " (negative)"))
            mix = o["needs_mix_of_covered"].get("Price needs common growth", 0)
            rows.append(f"<tr{' class=\"muted\"' if low else ''}><td><strong>{html.escape(LABEL[t])}</strong> <span class='tk'>{t}</span><br><span class='muted'>holdings as of {o['holdings_date']}</span></td>"
                        f"<td class='r'>{pc(-o['reset']['below_high'])}</td><td class='r'>{pc(cov)}{' <span class=muted>(too low to judge)</span>' if low else ''}</td>"
                        f"<td class='r'>{yc}</td><td class='r'>{pc(mix) if cov else '—'}</td><td class='r'>{pc(o['lopsided_weight'], 1)}</td>"
                        f"<td class='r'>{pc(o['top10_weight'])}</td><td class='r'>{pc(b['excluded (never researched)'])} / {pc(b['financial or REIT (not screened)'])}</td></tr>")
    ivv, rsp, vtv = F["IVV"], F["RSP"], F["VTV"]
    tpl = (SQ / "uw1" / "uw1_template.html").read_text()
    style = tpl[tpl.index("<style>"):tpl.index("</style>")] + "\n  tr.grp td{padding-top:14px;border-bottom:none}\n  tr.muted td{opacity:.75}\n</style>"
    page = f'''<title>Funds Look-Through</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
{style}
<div class="wrap">
  <header>
    <div class="eyebrow">Index funds and ETFs · research only, not advice</div>
    <h1>Is any fund lopsided in your favour? A look through their holdings</h1>
    <div class="meta"><span>Fund prices: 10 Nov 2026 close</span><span>Holdings: latest public SEC filings (Jun–Aug 2026)</span><span><a href="https://claude.ai/artifact/9r6NN4m8NuThG3xYXnCUEs">Candidates page</a></span></div>
  </header>
  <section class="answer" aria-label="The answer">
    <h2>The answer in brief</h2>
    <p><strong>No fund looks lopsided in your favour the way a few single companies do.</strong> A fund holds dozens or hundreds of companies, so its price reflects their average. The S&P 500 fund's holdings, weighted as it holds them, are priced at about {ivv['price_to_owner_cash']:.0f}× their spare cash (based on the {pc(ivv['buckets']['covered'])} of the fund we could check). Compare about 10–11× for Adobe and GoDaddy.</p>
    <p><strong>Broad funds have barely reset.</strong> The S&P 500 fund is {pc(ivv['reset']['below_high'])} below its 1-year high, and the equal-weight and value funds {pc(rsp['reset']['below_high'])}. The falls were concentrated in AI-related companies. Theme funds have reset more: semiconductors {pc(F['SMH']['reset']['below_high'])}, smart grid {pc(F['GRID']['reset']['below_high'])}, uranium {pc(F['URA']['reset']['below_high'])} and copper miners {pc(F['COPX']['reset']['below_high'])}. Even so, the semiconductor fund still costs about {F['SMH']['price_to_owner_cash']:.0f}× the spare cash of its holdings.</p>
    <p><strong>The cheapest broad funds on this measure are the equal-weight S&P 500 and large value funds.</strong> They're about {rsp['price_to_owner_cash']:.0f}× and {vtv['price_to_owner_cash']:.0f}× their holdings' spare cash respectively ({pc(rsp['buckets']['covered'])} and {pc(vtv['buckets']['covered'])} of each fund checked), against {ivv['price_to_owner_cash']:.0f}× for the regular S&P 500 fund ({pc(ivv['buckets']['covered'])} checked). Mainly, our reading is, because they hold less of the largest, most expensive companies. That's a fact about price, not a forecast: in our historical test, cheapness on these measures didn't reliably lead to better returns.</p>
    <p>A broad index fund is the usual core holding for most investors, and the yardstick for anything you pick yourself: in our test, the typical large company trailed the S&P 500 by about 30 points over five years.</p>
  </section>
  <section>
    <h2>The funds</h2>
    <div class="table-box"><table style="min-width:900px">
      <tr><th>Fund</th><th class="r">From 1-year high</th><th class="r">Holdings we could check</th><th class="r">Look-through spare-cash yield (price ÷ spare cash)</th><th class="r">Checked holdings needing only ordinary growth</th><th class="r">In our lopsided list</th><th class="r">Top-10 holdings</th><th class="r">Excluded / financials (weight)</th></tr>
      {"".join(rows)}
    </table></div>
    <p class="note"><strong>How to read this table.</strong>
      <ul>
        <li><strong>Look-through spare-cash yield</strong> adds up the spare cash (operating cash minus investment spending minus stock pay) of the holdings we've checked, weighted as the fund holds them, as a share of their market value. Higher means cheaper.</li>
        <li><strong>Negative values:</strong> big spenders (cloud platforms and utilities) count negative, because they spend more than they bring in.</li>
        <li><strong>Coverage:</strong> only holdings we've screened count, so the figure is shown with coverage. Rows below 40% are greyed out.</li>
        <li><strong>Excluded and financials:</strong> 15 companies are never researched: four set aside for the evaluation draw (Microsoft, Visa, American Express, Salesforce) and eleven financial firms (insurers, brokers and exchanges). Other financial firms and REITs are not screened. The “excluded” column covers all 15, so for most funds it is mainly the eleven financial firms.</li>
        <li><strong>Holdings dates:</strong> holdings come from each fund's latest public quarterly filing, so they're a few months old.</li>
      </ul></p>
  </section>
  <section class="prose">
    <h2>Read with care</h2>
    <ul>
      <li><strong>Matching is by company name,</strong> because most fund filings don't list tickers. Independent review 4 found a few misses (McDonald's, TJX, Lowe's, Williams, Marriott, PulteGroup, Charter; Linde lands in “not evaluable”). Fixing them would lower the S&amp;P 500 and equal-weight figures by roughly 0.3–0.4× (review 4's estimate). The record keeps only a sample of matches, not all of them.</li>
      <li><strong>One wrong price, found by review 4 and fixed on 12 Nov with your approval:</strong> Sempra had been valued using a ticker (SREA) that belongs to one of its notes, not its shares. It is now priced on its shares (SRE), and preferred shares and notes are skipped for every company. That moved the S&amp;P 500 fund from 47.8× to {ivv['price_to_owner_cash']:.1f}×, the equal-weight fund from 28.8× to {rsp['price_to_owner_cash']:.1f}× and the value fund from 28.7× to {vtv['price_to_owner_cash']:.1f}×. The infrastructure fund (PAVE) moved most, from 205× to {F['PAVE']['price_to_owner_cash']:.0f}×. The conclusions don't change.</li>
      <li><strong>Unit-trust ETFs,</strong> such as SPY and QQQ, don't file holdings this way. Their open-ended equivalents (IVV and QQQM) are used instead.</li>
      <li><strong>Uranium, copper, small-company and REIT funds</strong> are mostly outside our data. Their coverage is too low to read their look-through numbers.</li>
      <li><strong>Our historical test</strong> found no consistent edge from these price measures. Treat this as a description of what you'd be paying for, not a prediction.</li>
    </ul>
    <p class="note">Research only. Not a recommendation to buy, hold or sell.</p>
  </section>
  <footer>
    <div><strong>Sources:</strong> SEC Form N-PORT holdings filings · SEC filings (XBRL) for the companies · prices from Yahoo Finance (not an official exchange price).</div>
    <div><strong>Full record:</strong> <code>diagnostics/six_q/ef1/</code> on branch <code>research/six-question-pass</code> (draft pull request #62). The plan was fixed before any data was fetched.</div>
  </footer>
</div>'''
    Path(out_path).write_text(page)
    print("written", out_path, len(page))


if __name__ == "__main__":
    main(sys.argv[1])
