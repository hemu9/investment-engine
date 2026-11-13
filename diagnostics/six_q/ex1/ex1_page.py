"""EX-1 combined page from ex1_output.json. Claude's readings are marked as INFERENCE.

    python3 -I diagnostics/six_q/ex1/ex1_page.py OUT.html
"""

import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
LINKS = {"FIX": "https://claude.ai/artifact/6a1QjZtEREGgN1aRr87xNX", "SANM": "https://claude.ai/artifact/Sm93kTBjdrodx2BSuPYAcj",
         "IESC": "https://claude.ai/artifact/E1rZ8SntfrzeHLSJkHEdkw"}
NAMES = {"FIX": "Comfort Systems USA", "SANM": "Sanmina", "IESC": "IES Holdings"}
# Tontine's stake at the 2026 meeting: 53.2% (13D/A No. 32, 2026-01-09) of 19,927,493 shares (record date 2025-12-26, same filing)
TONTINE_VOTES = round(0.532 * 19_927_493)
READING = {
 "FIX": "A well-run contractor riding the data-centre build-out, and investors broadly back management: 96% support on pay, every director above 89%, and more institutions holding it in June than in March (1,184 → 1,341). But the price leans on cash that customers paid in advance. Without the {prepay} build-up in prepayments, last year's owner cash would be about {excl}, which makes today's {mv} price look very expensive. On smoothed three-year margins the type method gives {vm} a year. Insiders sold {ins} and bought nothing. The bet is that the data-centre boom keeps the prepayments coming.",
 "SANM": "The clearest governance warning of the three. A director got only {sank} support (about 43% voted against), and pay got {pay}, both well below the usual 90%+. Money votes are mixed. Fidelity, an active manager, lifted its stake from 5.8% to 15.0% over 2025–26, but index funds trimmed and total institutional shares fell (53.0M → 50.3M). Owner cash is {mean3:.1f}× its three-year average, which looks like a cyclical peak. The mid-cycle method gives {vm} a year against {g0} on the latest 12 months. It has net debt of about $0.33B.",
 "IESC": "Controlled by an investor: Tontine, Jeffrey Gendell's fund, owns about 52%, and Jeffrey Gendell sits on the board. Tontine has trimmed slowly but kept a majority: about 328,000 pre-split shares sold between August 2025 and January 2026, the first 146,000 at about $355–384. Shareholders approved pay with {pay} overall, but excluding Tontine's likely votes, support among other holders was about {nontontine} (our inference). Corrected for its 2-for-1 split, the stock is about {mult}× owner cash and <strong>not lopsided</strong>. Owner cash also leans on prepayments: without them it would be about {excl}.",
}


def pc(x, dp=1, sign=False):
    return "—" if x is None else (("−" if x < 0 else "+" if sign else "") + f"{abs(x) * 100:.{dp}f}%")


def m(x):
    return "—" if x is None else ("−" if x < 0 else "") + (f"${abs(x) / 1000:,.2f}B" if abs(x) >= 1000 else f"${abs(x):,.0f}M")


def card(t, c):
    s, v, f13, vt = c["scenarios"], c["vm"], c["f13"], c["votes"]
    verdict = "Not lopsided" if not c["verdict"]["lopsided_on_price"] else ("Lopsided, survives stress" if c["verdict"]["answer"] else "Lopsided on price, fails stress test")
    pp = c["prepayments"]
    pre = f"<tr><td>Owner cash without the prepayment build-up</td><td class='r'>{m(pp['owner_cash_excl_prepayment_build_usd_m'])} (build-up {m(pp['change_usd_m'])}, {pc(pp['share_of_owner_cash'], 0)} of owner cash)</td></tr>" if pp else "<tr><td>Prepayment build-up</td><td class='r'>not tagged</td></tr>"
    dirs = "; ".join(f"{html.escape(d['name'])} {pc(d['for_share'])}" for d in vt["directors"])
    g13 = {}
    for x in sorted(c["holders13"]["13G"], key=lambda x: (x["event"] or "")[-4:] + (x["event"] or "")):
        if x["holder"]:
            g13[x["holder"]] = (x["percent"], x["event"])
    g13s = "; ".join(f"{html.escape(k)} {v_[0]}% ({v_[1]})" for k, v_ in g13.items() if v_[0] not in ("0", None))
    d13 = c["holders13"]["13D"]
    d13s = ("; ".join(f"{html.escape(x['holder'] or '')} group filing, event {x['event']}" for x in d13) + ". Each amendment reports small sales or no trades (Item 5c).") if d13 else "None since Nov 2024 (no activist or control filings)."
    top = "".join(f"<tr><td>{html.escape(h['name'] or '')}</td><td class='r'>{h['shares_q2'] / 1e6:,.2f}M</td><td class='r'>{h['change'] / 1e3:+,.0f}K</td><td>{h['label']}</td></tr>" for h in f13["top15_q2"][:8])
    buy = ", ".join(f"{html.escape(b['name'] or '')} ({b['change'] / 1e3:+,.0f}K)" for b in f13["largest_buyers"][:5])
    sell = ", ".join(f"{html.escape(b['name'] or '')} ({b['change'] / 1e3:+,.0f}K)" for b in f13["largest_sellers"][:5])
    pf = f" Prices are per pre-split share (× {c['price_factor']['factor']:g}); see the note below." if c.get("price_factor") else ""
    excl = m(pp["owner_cash_excl_prepayment_build_usd_m"]) if pp else "—"
    nontontine = None
    if t == "IESC":
        from ex1 import nums, VOTES
        n = nums(VOTES["IESC"]["pay"])
        nontontine = (n[0] - TONTINE_VOTES) / (n[0] - TONTINE_VOTES + n[1])
    read = READING[t].format(prepay=m(pp["change_usd_m"]) if pp else "—", excl=excl, mv=m(c["mv_b"] * 1000), vm=pc(v["est"]["r"] if v.get("est") else None, 1, True),
                             g0=pc(v["G0"]["r"] if v.get("G0") else None, 1, True), ins=m(c["insiders"]["sales_usd"] / 1e6), sank=pc(vt["directors"][0]["for_share"], 0),
                             pay=pc(vt["say_on_pay_for_share"], 0), mean3=c["ttm_over_mean3"], mult=round(c["multiple"]), nontontine=pc(nontontine, 0))
    return f'''<section>
    <h2>{NAMES[t]} ({t})</h2>
    <p><strong>{verdict}.</strong> Price ${c['price']['close']:,.2f} ({c['price']['session']}), market value ${c['mv_b']:,.2f}B, {c['multiple']:.1f}× owner cash ({m(c['owner_cash_m'])} over 12 months).{pf} <a href="{LINKS[t]}">Full underwriting page</a>.</p>
    <div class="table-box"><table style="min-width:560px">
      <tr><td>Ten-year yearly return: bad / typical / good case</td><td class='r'>{pc(s['bear'], 1, True)} / {pc(s['base'], 1, True)} / {pc(s['bull'], 1, True)}</td></tr>
      <tr><td>Stress test: bad case from three-year average owner cash</td><td class='r'>{pc(c['S2'], 1, True) if c['S2'] is not None else 'not computable'} (12-month ÷ 3-year average: {c['ttm_over_mean3']})</td></tr>
      {pre}
      <tr><td>Type view (VM-1): {html.escape(v.get('type') or '—').replace('_', ' ').lower()}, {html.escape(v.get('method') or '—')}</td><td class='r'>{pc(v['est']['r'] if v.get('est') else None, 1, True)} a year, against {pc(v['G0']['r'] if v.get('G0') else None, 1, True)} on 12-month cash</td></tr>
    </table></div>
    <h3>What outside investors are signalling</h3>
    <ul>
      <li><strong>Shareholder votes</strong> ({html.escape(vt['source'].split('_')[-1][:10])}): pay approved by {pc(vt['say_on_pay_for_share'])} of votes cast. Lowest directors: {dirs}.{(" An independent-chair proposal got " + pc(vt['independent_chair_proposal_for_share']) + ".") if vt.get('independent_chair_proposal_for_share') else ""}</li>
      <li><strong>Activist or control holders (13D):</strong> {d13s}</li>
      <li><strong>Large passive holders (13G, latest per holder):</strong> {g13s or '—'}.</li>
      <li><strong>Institutions (13F), March → June 2026:</strong> holders {f13['holders_q1']:,} → {f13['holders_q2']:,}; {f13['new']} new, {f13['exited']} exited, {f13['increased']} added, {f13['decreased']} cut; shares held {f13['shares_q1'] / 1e6:,.1f}M → {f13['shares_q2'] / 1e6:,.1f}M. Biggest buyers: {buy}. Biggest sellers: {sell}.</li>
      <li><strong>Insiders</strong> (Forms 4, Oct 2025–Sep 2026): {c['insiders']['purchases_n']} purchase{'s' if c['insiders']['purchases_n'] != 1 else ''}, {c['insiders']['sales_n']} sales ({m(c['insiders']['sales_usd'] / 1e6)}).</li>
    </ul>
    <div class="table-box"><table style="min-width:560px"><tr><th>Largest 13F holders, June 2026</th><th class="r">Shares</th><th class="r">Change since March</th><th>Kind</th></tr>{top}</table></div>
    <p class="note"><strong>Our reading (INFERENCE, not a computed result):</strong> {read}</p>
  </section>'''


def main(out):
    o = json.loads((HERE / "ex1_output.json").read_text())["companies"]
    tpl = (SQ / "uw1" / "uw1_template.html").read_text()
    style = tpl[tpl.index("<style>"):tpl.index("</style>") + 8]
    cards = "".join(card(t, o[t]) for t in ("FIX", "SANM", "IESC"))
    page = f'''<title>Contractors Investor Check</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
{style}
<div class="wrap">
  <header>
    <div class="eyebrow">Underwriting and investor signals · research only, not advice</div>
    <h1>Comfort Systems, Sanmina and IES: the price, and what outside investors think</h1>
    <div class="meta"><span>Prices: 12 Nov 2026 close</span><span>Institutional holdings: 30 Jun 2026</span><span><a href="https://claude.ai/artifact/9r6NN4m8NuThG3xYXnCUEs">Candidates page</a></span></div>
  </header>
  <section class="answer" aria-label="The answer">
    <h2>The answer in brief</h2>
    <p><strong>None of the three is lopsided in your favour once the numbers are cleaned up.</strong></p>
    <ul>
      <li><strong>Comfort Systems and Sanmina</strong> look lopsided on their latest 12 months but fail the stress test. Comfort Systems' cash comes mostly from customers paying ahead. Sanmina's is at about {o['SANM']['ttm_over_mean3']}× its three-year average.</li>
      <li><strong>IES Holdings</strong> only looked lopsided because of a share-count error: it split 2-for-1 in August, and our screens paired the new price with the old share count. Corrected, it costs about {round(o['IESC']['multiple'])}× owner cash and is not lopsided.</li>
    </ul>
    <p><strong>What outside investors signal:</strong></p>
    <ul>
      <li><strong>Comfort Systems:</strong> broad support (96% pay approval, growing institutional ownership).</li>
      <li><strong>Sanmina:</strong> real dissent. One director got 57% and pay 81%. Fidelity is also building a 15% stake.</li>
      <li><strong>IES:</strong> controlled by Tontine, a fund that has been slowly selling but still owns a majority.</li>
      <li><strong>No activist campaign or proxy fight</strong> at any of the three.</li>
    </ul>
  </section>
  {cards}
  <section class="prose">
    <h2>Read with care</h2>
    <ul>
      <li><strong>Correction to earlier pages.</strong> IES Holdings appeared as "lopsided on price" in the cloud-compute map and blind-spots screen. That came from the split error (defect D24). Comfort Systems and Sanmina still fail the stress tests, as before.</li>
      <li><strong>Prepayments.</strong> Owner cash includes money customers pay before the work is done. It is real cash, but it reverses as projects finish. That is why we show owner cash without it (defect D6).</li>
      <li><strong>Institutional data is from 30 June 2026.</strong> The September filings are only now arriving. 13F filings don't say which holders are hedge funds, so names are shown as filed. Trading firms often hold shares to hedge other positions, so their changes say little about management.</li>
      <li><strong>Holding a stock is weak evidence about management.</strong> Index funds hold it whatever they think. Votes, activist filings and an active manager's sustained buying are stronger signals, but still not proof.</li>
      <li><strong>Not covered:</strong> short interest, analyst ratings, and anything said privately.</li>
      <li><strong>Our historical tests</strong> found no reliable edge from these screens or from insider buying. This page describes, it does not predict. Not independently reviewed.</li>
    </ul>
    <p class="note">Research only. Not a recommendation to buy, hold or sell.</p>
  </section>
  <footer><div><strong>Sources:</strong> SEC filings (10-K, 10-Q, 8-K item 5.07, Schedules 13D and 13G), SEC Form 13F data sets (Mar–May and Jun–Aug 2026), SEC Form 3/4/5 data sets, Yahoo Finance prices. <strong>Record:</strong> <code>diagnostics/six_q/ex1/</code> and <code>uwb/runs/</code>, branch <code>research/six-question-pass</code>.</div></footer>
</div>'''
    Path(out).write_text(page.replace("$-", "−$"))
    print("written", out, len(page))


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    main(sys.argv[1])
