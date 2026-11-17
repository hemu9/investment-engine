"""BABA-1 page (BABA_PLAN.md step 5) from baba_output.json, in the BIDU-1 / UW-B style. No requests.

    python3 -I -B diagnostics/six_q/baba/baba_page.py --out PAGE.html
"""

import argparse
import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ / "bidu"), str(SQ / "wl1"), str(SQ), str(SQ.parent / "net_pilot")]
from bidu_page import STYLE, m, pc  # noqa: E402  (same formatting and template style as BIDU-1)


def join(xs):
    xs = [f"{y} ({m(v)})" for y, v in xs]
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def build(o):
    p = o["by_share_count"]["release_diluted_plus_placing"]
    mv = p["market_value_usd_b"] * 1000
    mv0 = o["by_share_count"]["release_diluted_q_2026_06"]["market_value_usd_b"] * 1000
    oc = o["owner_cash_usd_m"]["strict"]
    f0 = o["fy2026_usd_m"]
    rate = o["rate_cny_per_usd"]
    need = o["lopsided_bar_owner_cash_usd_m"]
    hist = o["history"]
    fy = lambda e: "FY" + e[:4]  # noqa: E731
    above = [(fy(e), h["owner_cash_usd_m"]) for e, h in hist.items() if h["owner_cash_usd_m"] >= need]
    below = [(fy(e), h["owner_cash_usd_m"]) for e, h in hist.items() if h["owner_cash_usd_m"] < need]
    above_txt = ("It made at least that in " + join(above) + "; less in " + join(below) + ".") if above else "It has not made that much in any of the three years."
    b1, b2 = o["balance_sheet_release"]["2026-03-31"], o["balance_sheet_release"]["2026-06-30"]
    q_fcf = -44_670 / rate  # QUOTES["release_ocf_fcf"]
    rel_rate = 268_953 / 39_639  # QUOTES["release_revenue"]
    placing_usd = o["placing"]["proceeds_hkd_m"] / 7.8  # HK$ is pegged near 7.8 per US$ (approximate, context only)
    px = o["price"]["close"]
    ph = o["price_history"]
    span = max(abs(h["owner_cash_usd_m"]) for h in hist.values())
    bars = ""
    for e, h in hist.items():
        v = h["owner_cash_usd_m"]
        w = abs(v) / span * 50
        bars += (f"<div class='ocrow'><span class='oclab'>{fy(e)}</span><div class='octrack'><div class='ocmid'></div>"
                 f"<div class='ocbar {'ocneg' if v < 0 else ''}' style='left:{50 - w if v < 0 else 50}%;width:{w}%'></div></div>"
                 f"<span class='ocval {'negt' if v < 0 else ''}'>{m(v)}</span></div>")
    rows = "".join(f"<tr><td>{fy(e)}</td><td class='r'>{m(h['revenue_usd_m'])}</td><td class='r'>{m(h['ocf_usd_m'])}</td><td class='r'>{m(h['capex_usd_m'])}</td>"
                   f"<td class='r'>{m(h['sbc_usd_m'])}</td><td class='r'><strong>{m(h['owner_cash_usd_m'])}</strong></td><td class='r'>{pc(h['owner_cash_margin'])}</td>"
                   f"<td class='r'>{pc(h['operating_margin'], 1)}</td><td class='r'>{m(h['company_fcf_usd_m'])}</td></tr>" for e, h in hist.items())
    bal_rows = "".join(f"<tr><td>{lab}</td><td class='r'>{m(a)}</td><td class='r'>{m(b)}</td></tr>" for lab, a, b in (
        ("Cash, short-term investments, restricted cash and escrow", b1["cash_and_short_term_usd_m"], b2["cash_and_short_term_usd_m"]),
        ("Bank borrowings, senior notes, convertible notes, exchangeable bonds", -b1["borrowings_notes_bonds_usd_m"], -b2["borrowings_notes_bonds_usd_m"]),
        ("<strong>Net cash</strong>", b1["net_cash_usd_m"], b2["net_cash_usd_m"]),
        ("Non-current equity securities and equity-method stakes (book)", b1["noncurrent_investments_book_usd_m"], b2["noncurrent_investments_book_usd_m"]),
        ("<strong>Net cash plus non-current investments</strong>", b1["net_cash_plus_noncurrent_investments_usd_m"], b2["net_cash_plus_noncurrent_investments_usd_m"]),
        ("<span class='muted'>Current equity securities (shown, not counted)</span>", b1["display_only_current_equity_securities_usd_m"], b2["display_only_current_equity_securities_usd_m"])))
    rel = "".join(f"<li>“{html.escape(s.lstrip('“'))}”</li>" for s in o["release_sentences"])
    ops = mv - b2["net_cash_plus_noncurrent_investments_usd_m"]
    doc = f'''<title>Alibaba Underwriting</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
{STYLE}
<style>
.ocrow {{ display:grid; grid-template-columns: 3.6rem minmax(0,1fr) 5.5rem; gap:.6rem; align-items:center; font-family:var(--font-data); font-size:.85rem; }}
.octrack {{ position:relative; height:1.1rem; background:var(--accent-soft); border-radius:3px; }}
.ocmid {{ position:absolute; left:50%; top:-3px; bottom:-3px; width:1px; background:var(--muted); }}
.ocbar {{ position:absolute; top:2px; bottom:2px; background:var(--bar-strict); border-radius:2px; }}
.ocbar.ocneg {{ background:var(--neg); }}
.ocval {{ text-align:right; }}
.ocs {{ display:grid; gap:.45rem; margin:.8rem 0; }}
</style>
<div class="wrap">
  <header>
    <div class="eyebrow">Underwriting · research only, not advice</div>
    <h1>Alibaba Group (NYSE: BABA): is it lopsided?</h1>
    <div class="meta"><span>Close ${px:,.2f} · {o['price']['date']}</span><span>Market value ${mv / 1000:,.1f}B</span><span>Figures: FY2026 (year to March 2026), converted at RMB {rate:g} per US$</span></div>
  </header>
  <section class="answer" aria-label="The answer">
    <h2>The answer in brief</h2>
    <p><strong>Can't be priced on today's cash.</strong> In FY2026 (the year to March 2026), owner cash (operating cash flow − capex − stock pay) was <strong>{m(oc)}</strong>, against a market value of {m(mv)}. Operating cash flow was {m(f0['OCF'])}, capex {m(f0['CAPEX'])} and stock pay {m(f0['SBC'])}. A lower price would not make it pass: there is no cash for the price to be a multiple of.</p>
    <p>The spending is speeding up. In the June 2026 quarter alone (company release, not in the numbers above), capex was RMB 67.7B, up 75%, and the company's own free cash flow was <strong>−RMB 44.7B ({m(q_fcf)})</strong>. In August, Alibaba sold <strong>710M new shares</strong> (3.7% more) for about HK$80B, to put “100% of the net proceeds” into AI.</p>
    <ul>
      <li>For scale: at today's price, the framework's “lopsided” test needs about <strong>{m(need)}</strong> of owner cash a year. {above_txt}</li>
      <li>The stress test (three-year average owner cash, {m(o['S2_mean3_usd_m'])}) gives the bad case {pc(p['S2_bear_return_from_mean3'])} a year.</li>
      <li><strong>What the market is paying for:</strong> net cash plus non-current investments at book came to about {m(b2['net_cash_plus_noncurrent_investments_usd_m'])} at 2026-06-30. Against {m(mv)}, that leaves roughly <strong>{m(ops)}</strong> for the operating businesses: commerce, cloud and the rest.</li>
    </ul>
    <p class="note">A starting point for research, not a buy or sell call.</p>
  </section>
  <section>
    <h2>Owner cash by year, constant currency</h2>
    <p class="note">All three years from the FY2026 20-F, converted at one rate (RMB {rate:g} per US$). Capex is the cash-flow statement's “Acquisitions of: Land use rights, property and equipment”.</p>
    <div class="ocs">{bars}</div>
    <div class="table-box"><table style="min-width:660px"><tr><th>Year</th><th class="r">Revenue</th><th class="r">Operating cash</th><th class="r">Capex</th><th class="r">Stock pay</th><th class="r">Owner cash</th><th class="r">% of revenue</th><th class="r">Operating margin</th><th class="r">Company's free cash flow</th></tr>{rows}</table></div>
    <p class="note">The company's free cash flow uses a narrower capex (it leaves out office-campus land and building) and adjusts for buyer-protection deposits. It also ignores stock pay. Both measures turned negative in FY2026.</p>
  </section>
  <section>
    <h2>What the market is paying for</h2>
    <p>Context only: the framework compares owner cash with market value and gives no credit for cash or investments. Balance-sheet lines from the latest release, converted at the same rate.</p>
    <div class="table-box"><table style="min-width:540px"><tr><th></th><th class="r">2026-03-31</th><th class="r">2026-06-30</th></tr>{bal_rows}</table></div>
    <ul>
      <li><strong>After June 30:</strong> the August placing added about HK$80B (roughly {m(placing_usd)}) of cash. It is meant for AI spending, not for shareholders.</li>
      <li><strong>Book values:</strong> stakes are carried at book or fair value under accounting rules, which may be above or below what they would fetch.</li>
      <li><strong>Company's wider measure:</strong> Alibaba reports “cash and other liquid investments” of RMB 474.5B at 2026-06-30, a broader set than the cash rows above.</li>
      <li><strong>Different from Baidu:</strong> here the market value is well above the cash and investments, so the price rests on the operating business earning cash again.</li>
    </ul>
  </section>
  <section>
    <h2>The latest results release, in the company's words</h2>
    <p class="note">June quarter 2026 (6-K of 2026-08-20). Sentences picked automatically by UW-B's fixed rule (numbers plus keywords), each checked word for word against the release.</p>
    <ul>{rel}</ul>
    <div class="note">Coming up:
      <ul>
        <li>a 6-K of 2026-11-06 announces a board meeting date, which in Hong Kong practice is usually the results meeting, so the September-quarter results look close (the date was not read);</li>
        <li>a 6-K of 2026-11-10 announces a proposed spin-off and separate Hong Kong listing of T-Head, its chip unit.</li>
      </ul></div>
  </section>
  <section class="prose">
    <h2>Read with care</h2>
    <ul>
      <li><strong>Built by hand for Alibaba</strong> (<code>BABA_PLAN.md</code>), because the one-command builder refuses 20-F filers. It uses the framework's formulas, as for Baidu, with these departures:
        <ul>
          <li>the 20-F gate;</li>
          <li>one currency rate;</li>
          <li>an FY2026 basis (the release is context only);</li>
          <li>capex read from the cash-flow statement text, because it isn't tagged;</li>
          <li>an ADS ratio of 8 (tagged and quoted);</li>
          <li>no insider data or prepayment test.</li>
        </ul></li>
      <li><strong>Changed after the data was read, before any result (BABA-AM-1, post hoc):</strong>
        <ul>
          <li>the capex line's wording differed from what the plan expected;</li>
          <li>the market value includes the 710M placing shares. Without them it would be {m(mv0)}. The verdict is the same either way.</li>
        </ul></li>
      <li><strong>Currency:</strong> RMB {rate:g} per US$ (March 31, 2026, from the 20-F). The release's June rate was about {rel_rate:.3f}, a yuan about {pc(rate / rel_rate - 1, 0, False)} stronger. The yuan's moves are not modelled.</li>
      <li><strong>Price:</strong> the verdict uses the last completed close (${px:,.2f}, {o['price']['date']}). The price data on today's run showed ${ph['last'][1]:,.2f} ({ph['last'][0]}, during trading). The range since {ph['first'][0][:4]} runs from ${ph['low'][1]:,.2f} ({ph['low'][0]}) to ${ph['high'][1]:,.2f} ({ph['high'][0]}).</li>
      <li><strong>Our historical test</strong> of this screen, since independently reviewed, found no consistent edge for companies that pass it.</li>
      <li><strong>Not covered:</strong>
        <ul>
          <li>China-specific risks: the VIE structure, regulation and US listing rules;</li>
          <li>what its stakes are worth;</li>
          <li>competition in commerce and AI cloud;</li>
          <li>anything outside the filings.</li>
        </ul>
        Not independently reviewed.</li>
    </ul>
    <p class="note">Research only. Not a recommendation to buy, hold or sell.</p>
  </section>
  <footer>
    <div><strong>Sources:</strong> SEC filings and XBRL data (20-F for FY2026; 6-Ks including the June-quarter release and Hong Kong share returns), Yahoo Finance prices (not an official exchange price), <em>The Base Rate Book</em> (Credit Suisse, 2016).</div>
    <div><strong>Record:</strong> <code>diagnostics/six_q/baba/baba_output.json</code>, plan <code>BABA_PLAN.md</code> (+ BABA-AM-1), branch <code>research/six-question-pass</code>.</div>
  </footer>
</div>'''
    return doc.replace("$-", "−$")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    o = json.loads((HERE / "baba_output.json").read_text())
    Path(a.out).write_text(build(o))
    print(a.out)
