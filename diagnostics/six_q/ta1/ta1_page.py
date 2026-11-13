"""TA-1 page from ta1_output.json (and UW-B runs where they exist). Fixed wording; the LYB 13D note is Claude's reading (marked)."""

import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
NOTES = {"LYB": "Its 13D holder is Access Industries (Len Blavatnik), a long-standing owner of about 20% (20.3% → 19.6% since June 2025). The latest amendment records an internal reorganisation, not a purchase. Under the frozen rule that counts, but it is a weak trust signal (our reading). The page builder refused LYB (its filings don't tag diluted shares), so it needs a hand-built record.",
         "AAP": "Not a candidate: no insider purchases, no 13D, and active managers were net sellers (Fidelity −1.3M shares; Legion Partners −0.8M)."}


def pc(x, dp=1, sign=True):
    return "—" if x is None else (("−" if x < 0 else "+" if sign else "") + f"{abs(x) * 100:.{dp}f}%")


def main(out):
    o = json.loads((HERE / "ta1_output.json").read_text())
    links = json.loads((SQ / "catalog" / "page_links.json").read_text())
    rows, cards = [], []
    for c in sorted(o["companies"], key=lambda c: (not c["candidate"], c["mult_normal"])):
        t = c["ticker"]
        run = SQ / "uwb" / "runs" / f"{t}_2026-11-13.json"
        uw = json.loads(run.read_text()) if run.exists() else None
        link = links.get(f"{t}_2026-11-13.json")
        q = "; ".join(f"{x['end'][:7]}: {pc(x['margin'], 1, False)} (a year earlier {pc(x['year_ago'], 1, False)})" for x in c["quarters"])
        ins = c["insiders"]
        sig = []
        if ins["officer_director_buyers"]:
            sig.append(f"insider purchases by {', '.join(html.escape(b.title()) for b in ins['officer_director_buyers'])} (${ins['purchases_usd'] / 1e6:,.2f}M)")
        if c["d13"]:
            sig.append(f"13D: {html.escape(c['d13'][0]['holder'] or '')}")
        f = c["f13"]
        sig.append(f"active managers {'added' if f['active_net_change'] > 0 else 'sold'} {abs(f['active_net_change']) / 1e6:,.1f}M shares (Mar → Jun 2026)")
        vote = f"pay approved by {c['vote']['for_share'] * 100:.0f}%" if c["vote"].get("parsed") else "pay vote not parsed"
        verdict = "Candidate" if c["candidate"] else "Not a candidate"
        uwline = ""
        if uw:
            s, v = uw["uw"]["scenarios"], uw.get("vm") or {}
            uwline = (f"<li><strong>Full underwriting</strong> (fresh price ${uw['sq']['price']['close']:,.2f}): {uw['valuation_history']['today']}× 12-month owner cash; "
                      f"10-year bad / typical / good {pc(s['bear']['return_10y'])} / {pc(s['base']['return_10y'])} / {pc(s['bull']['return_10y'])}; "
                      f"debt: {html.escape(uw['sq']['Q4'].get('label', '—'))}; type view {html.escape((v.get('type') or '—').lower())} {pc(v['est']['r']) if v.get('est') else '—'}. "
                      f"{'<a href=' + chr(39) + link + chr(39) + '>Open the page</a>.' if link else ''}</li>")
        rows.append(f"<tr><td><strong>{html.escape(c['name'])}</strong> <span class='tk'>{t}</span></td><td class='r'>{pc(c['normal_margin'], 1, False)} → {pc(c['trough_margin'], 1, False)} → {pc(c['ttm_margin'], 1, False)}</td>"
                    f"<td class='r'>{c['mult_ttm'] and f'{c[chr(109) + chr(117) + chr(108) + chr(116) + chr(95) + chr(116) + chr(116) + chr(109)]:.0f}×' or '—'}</td><td class='r'>{c['mult_normal']:.1f}×</td><td class='r'>{pc(c['base_return_on_normal'])}</td><td><strong>{verdict}</strong></td></tr>")
        cards.append(f"<section><h3>{html.escape(c['name'])} ({t}): {verdict}</h3><ul>"
                     f"<li><strong>The trouble and the recovery:</strong> owner-cash margin normally {pc(c['normal_margin'], 1, False)}, fell to {pc(c['trough_margin'], 1, False)}, now {pc(c['ttm_margin'], 1, False)}. Operating margin in the latest two quarters: {q}.</li>"
                     f"<li><strong>Survival:</strong> net debt ${c['net_debt_usd_m'] / 1e3:,.2f}B, against normal-year owner cash of ${c['normal_oc_usd_m'] / 1e3:,.2f}B a year.</li>"
                     f"<li><strong>Trust signals:</strong> {'; '.join(sig)}. Shareholders: {vote}.</li>{uwline}"
                     + (f"<li><strong>Note:</strong> {html.escape(NOTES[t])}</li>" if t in NOTES else "") + "</ul></section>")
    cnt, sk = o["stage1_counts"], o["stage1_skipped"]
    tpl = (SQ / "uw1" / "uw1_template.html").read_text()
    style = tpl[tpl.index("<style>"):tpl.index("</style>") + 8]
    page = f'''<title>Turnaround Screen</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
{style}
<div class="wrap">
  <header><div class="eyebrow">Turnaround screen · research only, not advice</div><h1>Trustworthy turnarounds: who's actually recovering</h1>
  <div class="meta"><span>{o['evaluated']} companies checked</span><span>Rules fixed before any data</span><span><a href="https://claude.ai/artifact/9r6NN4m8NuThG3xYXnCUEs">Candidates page</a></span></div></header>
  <section class="answer"><h2>The answer in brief</h2>
  <p>We looked for companies that fell into trouble, are measurably recovering in their own numbers, can survive a slow fix, are priced as if the recovery won't last, and show at least one sign that insiders or serious investors are backing them.</p>
  <ul>
    <li><strong>{cnt['T1']}</strong> of {o['evaluated']} had a real dip: their recent cash margin fell at least 5 points below their normal level.</li>
    <li><strong>{cnt['T2']}</strong> of those are recovering in the numbers: cash margin back up 3+ points, and the last two quarters' operating margins beat a year earlier.</li>
    <li><strong>{cnt['stage1']}</strong> also pass survival and price (no more than 15× normal-year owner cash).</li>
    <li><strong>{sum(c['candidate'] for c in o['companies'])}</strong> of those have a trust signal and no shareholder revolt.</li>
  </ul>
  <p><strong>NOV is the clearest case:</strong> a director bought $1.0M of stock, and active managers led by First Eagle added about 29M shares. <strong>Capri</strong> has its CEO buying, but active funds selling. <strong>LyondellBasell's</strong> signals are weak.</p>
  <p>The key comparison is price ÷ owner cash on the depressed last 12 months against a normal year. A turnaround looks expensive on the first and cheap on the second. Whether that gap closes is the whole bet.</p></section>
  <section><div class="table-box"><table style="min-width:820px"><tr><th>Company</th><th class="r">Owner-cash margin: normal → trough → now</th><th class="r">Price ÷ 12-month cash</th><th class="r">Price ÷ normal-year cash</th><th class="r">10-yr return on normal cash (typical growth)</th><th>Verdict</th></tr>{"".join(rows)}</table></div>
  <p class="note">Prices for the screen: latest close on disk (10 Nov 2026 for these); full pages use 13 Nov closes.</p></section>
  {"".join(cards)}
  <section class="prose"><h2>Read with care</h2><ul>
  <li><strong>This screen is untested.</strong> In our historical test of valuation methods, valuing companies on normal-year cash was not shown to beat valuing them on the last 12 months, and leaned worse. A cheap price on normal-year cash is a hypothesis that the recovery continues.</li>
  <li><strong>Coverage:</strong> {sk.get('no ticker or no price on disk', 0)} companies had no price on disk and {sk.get('financial or REIT', 0)} financials and REITs were excluded. Turnarounds there were not checked.</li>
  <li><strong>Trust signals are partial.</strong> Insider data runs to September 2026 and institutional data to June 2026. 13F doesn't say which funds are hedge funds.</li>
  <li><strong>A data fix during this run</strong> (recorded): our first institutional count ignored a pension fund's same-day correction filing and showed phantom buying. Corrected before any page; Advance Auto Parts dropped out as a result.</li>
  <li><strong>Our historical tests</strong> found no reliable edge from cheapness or insider buying alone. Not independently reviewed.</li></ul>
  <p class="note">Research only. Not a recommendation to buy, hold or sell.</p></section>
</div>'''
    Path(out).write_text(page.replace("$-", "−$"))
    print("written", out)


if __name__ == "__main__":
    main(sys.argv[1])
