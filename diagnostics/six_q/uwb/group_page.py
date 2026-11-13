"""UW-B group page: one comparison page for several UW-B runs (fixed wording; links from catalog/page_links.json).

    python3 -I -B diagnostics/six_q/uwb/group_page.py "TITLE" OUT.html RUN_FILE [RUN_FILE ...] [--refused TICKER:REASON ...]
"""

import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent


def pc(x):
    return "—" if x is None else ("−" if x < 0 else "+") + f"{abs(x) * 100:.1f}%"


def main():
    args = sys.argv[1:]
    refused = []
    if "--refused" in args:
        i = args.index("--refused")
        refused, args = args[i + 1:], args[:i]
    title, out, runs = args[0], args[1], args[2:]
    links = json.loads((SQ / "catalog" / "page_links.json").read_text())
    rows, n_yes = [], 0
    recs = [(f, json.loads((HERE / "runs" / f).read_text())) for f in runs]
    recs.sort(key=lambda x: -((x[1]["uw"]["scenarios"]["bull"]["return_10y"] or -9)))
    for f, r in recs:
        sq, s, a, v, pr = r["sq"], r["uw"]["scenarios"], r["asymmetric"], r.get("vm") or {}, r["price_requires"]
        n_yes += a["answer"]
        verdict = "Yes" if a["answer"] else ("Lopsided, fails stress" if a["lopsided_on_price"] else "No")
        top = next((x for x in pr["rows"] if x["case"].startswith("Top")), None)
        need = "—" if not top or top["owner_cash_margin_needed"] is None else f"{top['owner_cash_margin_needed'] * 100:.0f}%"
        mult = r["valuation_history"]["today"]
        rows.append(f"<tr><td><a href='{links.get(f, '#')}'><strong>{html.escape(r['name'])}</strong></a> <span class='tk'>{r['ticker']}</span></td>"
                    f"<td class='r'>${sq['price']['close']:,.2f}</td><td class='r'>${sq['market_value_usd_b']:,.1f}B</td>"
                    f"<td class='r'>{'—' if mult is None else f'{mult:.0f}×'}</td><td class='r'>{pc(s['bear']['return_10y'])} / {pc(s['base']['return_10y'])} / {pc(s['bull']['return_10y'])}</td>"
                    f"<td class='r'>{need} <span class='muted'>(now {pr['owner_cash_margin_ttm'] * 100:.0f}%)</span></td>"
                    f"<td>{html.escape(sq['Q1']['strict']['label'])}</td><td>{html.escape((v.get('type') or '—').replace('_', ' ').lower())}: {pc(v['est']['r']) if v.get('est') else '—'}</td><td><strong>{verdict}</strong></td></tr>")
    ref = "".join(f"<li><strong>{html.escape(x.split(':', 1)[0])}</strong>: {html.escape(x.split(':', 1)[1])}</li>" for x in refused)
    tpl = (SQ / "uw1" / "uw1_template.html").read_text()
    style = tpl[tpl.index("<style>"):tpl.index("</style>") + 8]
    page = f'''<title>{html.escape(title)}</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
{style}
<div class="wrap">
  <header><div class="eyebrow">Underwriting comparison · research only, not advice</div><h1>{html.escape(title)}</h1>
  <div class="meta"><span>{len(recs)} companies, same frozen rules (UW-B)</span><span><a href="https://claude.ai/artifact/9r6NN4m8NuThG3xYXnCUEs">Candidates page</a></span></div></header>
  <section class="answer"><h2>The answer in brief</h2>
  <p><strong>{n_yes} of {len(recs)} {"is" if n_yes == 1 else "are"} lopsided in your favour and survive the stress tests at today's prices.</strong> Lopsided means the bad case (owner cash shrinking 3% a year) still makes money and the good case reaches 15% a year. The table is sorted by the good case. Click a name for the full page.</p>
  <p>"Owner cash needed" is the share of revenue a company must keep as owner cash in year 10, at the top-quarter growth for its size, to give a 10% yearly return at today's price. Compare it with what it keeps now. Shares above 100% are impossible.</p></section>
  <section><div class="table-box"><table style="min-width:980px"><tr><th>Company</th><th class="r">Price</th><th class="r">Value</th><th class="r">Price ÷ owner cash</th><th class="r">10-yr return: bad / typical / good</th><th class="r">Owner cash needed (top-quarter growth)</th><th>Growth the price needs</th><th>Type view (untested framing)</th><th>Lopsided and survives?</th></tr>{"".join(rows)}</table></div>
  {"<p class='note'><strong>Not run by the builder:</strong></p><ul>" + ref + "</ul>" if ref else ""}</section>
  <section class="prose"><h2>Read with care</h2><ul>
  <li><strong>Built automatically</strong> from the UW-B run records, with fixed wording. Each full page shows every figure, its source and its caveats.</li>
  <li><strong>Our historical tests</strong> found no reliable edge from these screens, and the type methods were not shown to be more accurate. These are descriptions of what each price assumes, not forecasts.</li>
  <li><strong>Not covered:</strong> competition, technology risk, and whether customers or investors are committing money. Not independently reviewed.</li></ul>
  <p class="note">Research only. Not a recommendation to buy, hold or sell.</p></section>
</div>'''
    Path(out).write_text(page.replace("$-", "−$"))
    print("written", out, len(recs), "companies")


if __name__ == "__main__":
    main()
