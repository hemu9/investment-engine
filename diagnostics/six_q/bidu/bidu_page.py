"""BIDU-1 page (BIDU_PLAN.md step 8) from bidu_output.json, in the UW-B style and wording. No requests.

    python3 -I -B diagnostics/six_q/bidu/bidu_page.py --out PAGE.html
"""

import argparse
import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ / "wl1"), str(SQ), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402
from wl1 import BEAR_G, BEAR_Y, BULL_HURDLE, BULL_Y  # noqa: E402


def pc(x, dp=1, sign=True):
    return "—" if x is None else (("−" if x < 0 else "+" if sign else "") + f"{abs(x) * 100:.{dp}f}%")


def m(x):
    return "—" if x is None else ("−" if x < 0 else "") + (f"${abs(x) / 1000:,.2f}B" if abs(x) >= 1000 else f"${abs(x):,.0f}M")


def build(o):
    mv = o["market_value_usd_b"]["release_diluted_q2_2026"] * 1000
    oc = o["owner_cash_usd_m"]["strict"]
    f0 = o["fy2025_usd_m"]
    sc = o["scenarios"]
    k_bear = s1.pv(1.0, BEAR_G, 0.0, BEAR_Y)
    k_bull = s1.pv(1.0, sc["bull"]["growth"], BULL_HURDLE, BULL_Y)
    need = mv / min(k_bear, k_bull)  # yearly owner cash that makes today's market value lopsided (bear > 0 and bull >= 15%)
    hist = o["history"]
    above = [(e[:4], h["owner_cash_usd_m"]) for e, h in hist.items() if h["owner_cash_usd_m"] >= need]
    below = [(e[:4], h["owner_cash_usd_m"]) for e, h in hist.items() if h["owner_cash_usd_m"] < need]
    def join(xs):
        xs = [f"{y} ({m(v)})" for y, v in xs]
        return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
    above_txt = (("It made at least that in " + join(above) + "; less in " + join(below) + ".")
                 if above else "It has not made that much in any year since 2021.")
    bs = o["balance_sheet_release_BIDU_AM_2"]
    b1, b2 = bs["2025-12-31"], bs["2026-06-30"]
    h1 = o["h1_2026_release_rmb_m"]
    rate = o["rate_cny_per_usd"]
    rel_rate = 31325 / 4617  # release's own convenience translation of Q2 2026 revenue (quote release_columns)
    px = o["price"]["close"]
    ph = o["price_history"]
    # owner cash bars (constant currency)
    span = max(abs(h["owner_cash_usd_m"]) for h in hist.values())
    bars = ""
    for e, h in hist.items():
        v = h["owner_cash_usd_m"]
        w = abs(v) / span * 50
        style = f"left:{50 - w if v < 0 else 50}%;width:{w}%"
        bars += (f"<div class='ocrow'><span class='oclab'>{e[:4]}</span><div class='octrack'><div class='ocmid'></div>"
                 f"<div class='ocbar {'ocneg' if v < 0 else ''}' style='{style}'></div></div><span class='ocval {'negt' if v < 0 else ''}'>{m(v)}</span></div>")
    rows = "".join(f"<tr><td>{e[:4]}</td><td class='r'>{m(h['revenue_usd_m'])}</td><td class='r'>{m(h['ocf_usd_m'])}</td><td class='r'>{m(h['capex_usd_m'])}</td>"
                   f"<td class='r'>{m(h['sbc_usd_m'])}</td><td class='r'><strong>{m(h['owner_cash_usd_m'])}</strong></td><td class='r'>{pc(h['owner_cash_margin'], 1, False) if h['owner_cash_margin'] >= 0 else pc(h['owner_cash_margin'])}</td>"
                   f"<td class='r'>{pc(h['gross_margin'], 0, False)}</td><td class='r'>{pc(h['operating_margin'], 1)}</td></tr>" for e, h in hist.items())
    rel = "".join(f"<li>“{html.escape(s)}”</li>" for s in o["release_sentences"])
    bal_rows = "".join(
        f"<tr><td>{lab}</td><td class='r'>{m(a)}</td><td class='r'>{m(b)}</td></tr>" for lab, a, b in (
            ("Cash and short-term investments", b1["cash_and_short_term_investments_usd_m"], b2["cash_and_short_term_investments_usd_m"]),
            ("Loans, notes and convertible notes", -b1["loans_notes_convertibles_usd_m"], -b2["loans_notes_convertibles_usd_m"]),
            ("<strong>Net cash</strong>", b1["net_cash_usd_m"], b2["net_cash_usd_m"]),
            ("Long-term deposits, held-to-maturity and long-term investments (book)", b1["long_term_deposits_htm_and_investments_usd_m"], b2["long_term_deposits_htm_and_investments_usd_m"]),
            ("<strong>Net cash plus long-term holdings</strong>", b1["net_cash_plus_long_term_usd_m"], b2["net_cash_plus_long_term_usd_m"])))
    doc = f'''<title>Baidu Underwriting</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
{STYLE}
<style>
.ocrow {{ display:grid; grid-template-columns: 3.2rem minmax(0,1fr) 5.5rem; gap:.6rem; align-items:center; font-family:var(--font-data); font-size:.85rem; }}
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
    <h1>Baidu, Inc. (Nasdaq: BIDU): is it lopsided?</h1>
    <div class="meta"><span>Close ${px:,.2f} · {o['price']['date']}</span><span>Market value ${mv / 1000:,.1f}B</span><span>Figures: FY2025, converted at RMB {rate:g} per US$</span></div>
  </header>
  <section class="answer" aria-label="The answer">
    <h2>The answer in brief</h2>
    <p><strong>Can't be priced on today's cash.</strong> Owner cash in FY2025 (operating cash flow − capex − stock pay) was <strong>{m(oc)}</strong>, against a market value of {m(mv)}. Operating cash flow was {m(f0['OCF'])}, capex {m(f0['CAPEX'])} and stock pay {m(f0['SBC'])}. A lower price would not make it pass: there is no cash for the price to be a multiple of.</p>
    <p>It has not turned yet. In the first half of 2026 (company release, not in the numbers above), operating cash flow was RMB {h1['ocf'] / 1000:,.1f}B, capex RMB {h1['capex'] / 1000:,.1f}B, and the company's own free cash flow (before stock pay) <strong>{'−' if h1['free_cash_flow'] < 0 else ''}RMB {abs(h1['free_cash_flow']) / 1000:,.1f}B ({m(h1['free_cash_flow'] / rate)})</strong>.</p>
    <ul>
      <li>For scale: at today's price, the framework's “lopsided” test needs about <strong>{m(need)}</strong> of owner cash a year. {above_txt} So the price doesn't demand much if the cash comes back; the open question is whether it does.</li>
      <li>The stress test (three-year average owner cash, {m(o['S2_mean3_usd_m'])}) gives the bad case {pc(o['S2_bear_return_from_mean3'])} a year.</li>
      <li><strong>What the market is paying for:</strong> at 2026-06-30, net cash plus long-term deposits and investments (at book) came to about {m(b2['net_cash_plus_long_term_usd_m'])}, against the {m(mv)} market value. Read the caveats in that section before leaning on it.</li>
    </ul>
    <p class="note">A starting point for research, not a buy or sell call.</p>
  </section>
  <section>
    <h2>Owner cash by year, constant currency</h2>
    <p class="note">Each year converted at the same rate (RMB {rate:g} per US$), so the changes are the company's, not the currency's.</p>
    <div class="ocs">{bars}</div>
    <div class="table-box"><table style="min-width:640px"><tr><th>Year</th><th class="r">Revenue</th><th class="r">Operating cash</th><th class="r">Capex</th><th class="r">Stock pay</th><th class="r">Owner cash</th><th class="r">% of revenue</th><th class="r">Gross margin</th><th class="r">Operating margin</th></tr>{rows}</table></div>
    <p class="note">Each year's figure as first reported in a 20-F (XBRL). Capex is purchases of fixed assets; no capitalised software is tagged.</p>
  </section>
  <section>
    <h2>What the market is paying for</h2>
    <p>Context only: the framework compares owner cash with market value and gives no credit for cash or investments. Balance-sheet lines from the latest release, converted at the same rate.</p>
    <div class="table-box"><table style="min-width:520px"><tr><th></th><th class="r">2025-12-31</th><th class="r">2026-06-30</th></tr>{bal_rows}</table></div>
    <ul>
      <li><strong>Consolidated:</strong> these figures include iQIYI, which has outside shareholders. Redeemable noncontrolling interests (RMB 13.7B at 2026-06-30) also rank ahead of Baidu's shareholders.</li>
      <li><strong>Book values:</strong> long-term investments are carried at book, which may be above or below what they would fetch.</li>
      <li><strong>Being spent:</strong> the cash funds the AI build-out. Loans rose from RMB 89.5B to RMB 103.9B over the half-year, and free cash flow was negative.</li>
      <li><strong>Reaching ADS holders:</strong> buybacks so far in 2026 are small against the pile ($259M by the release). The cash sits in China, behind the VIE structure.</li>
    </ul>
  </section>
  <section>
    <h2>The latest results release, in the company's words</h2>
    <p class="note">Second quarter 2026 (6-K of 2026-08-18). Sentences picked automatically by UW-B's fixed rule (numbers plus keywords), each checked word for word against the release.</p>
    <ul>{rel}</ul>
    <p class="note">Third-quarter results: a 6-K of 2026-10-27 is titled “Announcement – Date of Board Meeting”. In Hong Kong practice, that announces the board meeting that approves results. The date is in an exhibit that was not read. Likely soon, but not confirmed here.</p>
  </section>
  <section class="prose">
    <h2>Read with care</h2>
    <ul>
      <li><strong>Built by hand for Baidu</strong> (<code>BIDU_PLAN.md</code>), because the one-command builder refuses 20-F filers. It uses the framework's own formulas, with five departures:
        <ul>
          <li>the 20-F gate;</li>
          <li>one currency rate;</li>
          <li>an FY2025 basis (no quarterly XBRL; the release is context only);</li>
          <li>the share count and ADS ratio (8 Class A shares per ADS) quoted from text;</li>
          <li>no insider data (foreign issuers don't file Forms 4).</li>
        </ul>
        The market value uses {o['shares']['release_diluted_q2_2026'] / 1e6:,.0f}M diluted shares (Q2 2026). The 20-F cover count is {o['shares']['cover_2025_12_31'] / 1e6:,.0f}M ({pc(o['share_count_difference'])}).</li>
      <li><strong>Net cash, changed after the first run (BIDU-AM-2, post hoc):</strong> the tagged debt lines overlap and missed most of the notes payable. The company's own balance-sheet lines are used instead. This doesn't affect the verdict.</li>
      <li><strong>Currency:</strong> RMB {rate:g} per US$ (2025-12-31, from the 20-F). The release's own June rate was about {rel_rate:.3f}, a yuan about {pc(rate / rel_rate - 1, 0, False)} stronger. The yuan's moves are not modelled.</li>
      <li><strong>Price:</strong> the verdict uses the last completed close (${px:,.2f}, {o['price']['date']}). The price data on today's run showed ${ph['last'][1]:,.2f} ({ph['last'][0]}, during trading), the lowest in the data since {ph['first'][0][:4]}. The high was ${ph['high'][1]:,.2f} ({ph['high'][0]}).</li>
      <li><strong>Our historical test</strong> of this screen, since independently reviewed, found no consistent edge for companies that pass it.</li>
      <li><strong>Not covered:</strong>
        <ul>
          <li>China-specific risks: the VIE structure, regulation and US listing rules;</li>
          <li>what the investment portfolio is worth;</li>
          <li>iQIYI's outside shareholders;</li>
          <li>competition in AI and search;</li>
          <li>anything outside the filings.</li>
        </ul>
        Not independently reviewed.</li>
    </ul>
    <p class="note">Research only. Not a recommendation to buy, hold or sell.</p>
  </section>
  <footer>
    <div><strong>Sources:</strong> SEC filings and XBRL data (20-F for FY2025; 6-K results release of 2026-08-18), Yahoo Finance prices (not an official exchange price), <em>The Base Rate Book</em> (Credit Suisse, 2016).</div>
    <div><strong>Record:</strong> <code>diagnostics/six_q/bidu/bidu_output.json</code>, plan <code>BIDU_PLAN.md</code> (+ BIDU-AM-1, BIDU-AM-2), branch <code>research/six-question-pass</code>.</div>
  </footer>
</div>'''
    return doc.replace("$-", "−$")


tpl = (SQ / "uw1" / "uw1_template.html").read_text()
STYLE = tpl[tpl.index("<style>"):tpl.index("</style>") + 8]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    o = json.loads((HERE / "bidu_output.json").read_text())
    Path(a.out).write_text(build(o))
    print(a.out)
