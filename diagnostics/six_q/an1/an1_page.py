"""AN-1 owner page from an1_output.json. Alphabetical; no ranking."""

import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
NAMES = {"A1": ("Auditor changed", "8-K item 4.01, filed May–Nov 2026"), "A2": ("Earlier results withdrawn (restatement)", "8-K item 4.02"),
         "A3": ("Filed late (late-filing notice)", "Form NT 10-Q / NT 10-K"), "A4": ("Material impairment announced", "8-K item 2.06"),
         "A5": ("Delisting notice or listing-rule problem", "8-K item 3.01"), "A6": ("Bankruptcy or debt-acceleration event", "8-K item 1.03 / 2.04"),
         "B1": ("Inventory piling up", "inventory growth at least 30 points above revenue growth"), "B2": ("Unpaid customer bills piling up", "receivables growth at least 30 points above revenue growth"),
         "B3": ("Big swing in customer prepayments", "12-month change of at least 10% of annual revenue"), "B4": ("Big swing in signed future revenue", "+50% or more, or −25% or less"),
         "B5": ("Cash collapsed", "cash and short-term investments down 50% or more"), "B6": ("Large write-off of past acquisitions", "goodwill impairment of 5% or more"),
         "B7": ("Profits not backed by cash", "12-month profit exceeds operating cash by 10% or more of total assets"), "B8": ("Heavy dilution", "share count up 10% or more"),
         "B9": ("Debt jumped", "debt up 50% or more, by at least 10% of total assets")}


def m(v):
    v = float(v)
    return ("−" if v < 0 else "") + (f"${abs(v) / 1000:,.1f}B" if abs(v) >= 1000 else f"${abs(v):,.0f}M")


def pc(v):
    return ("−" if v < 0 else "+") + f"{abs(v) * 100:.0f}%"


def detail(k, v):
    if k.startswith("A"):
        return ", ".join(x["filed"] for x in v)
    if k in ("B1", "B2"):
        return f"{pc(v['growth'])} vs revenue {pc(v['revenue_growth'])} (to {v['end'][:7]})"
    if k == "B3":
        return f"{m(v['change_usd_m'])} ({pc(v['share_of_annual_revenue'])} of annual revenue)"
    if k == "B4":
        return f"{m(v['prev_usd_m'])} → {m(v['rpo_usd_m'])} ({pc(v['change'])})"
    if k == "B5":
        return f"{m(v['cash_year_ago_usd_m'])} → {m(v['cash_now_usd_m'])}"
    if k == "B6":
        return f"{m(v['impairment_usd_m'])} written off ({v['period'][1][:7]})"
    if k == "B7":
        return f"profit {m(v['net_income_usd_m'])} vs operating cash {m(v['ocf_usd_m'])}"
    if k == "B8":
        return f"{v['year_ago_m']:,.0f}M → {v['shares_m']:,.0f}M shares"
    if k == "B9":
        return f"{m(v['year_ago_usd_m'])} → {m(v['debt_usd_m'])}"
    return ""


def clean(n):
    import re
    return re.sub(r"\s*/[A-Za-z]{2,4}/?$", "", n or "")


def main(out):
    C = json.loads((HERE / "an1_output.json").read_text())["companies"]
    rows = [r for r in C.values() if r.get("flags")]
    multi = sorted((r for r in rows if len(r["flags"]) >= 3), key=lambda r: clean(r["name"]).upper())
    secs = []
    for k, (title, how) in NAMES.items():
        hit = sorted((r for r in rows if k in r["flags"]), key=lambda r: clean(r["name"]).upper())
        if not hit:
            continue
        li = "".join(f"<tr><td><strong>{html.escape(clean(r['name']))}</strong> <span class='tk'>{html.escape(', '.join(r.get('tickers') or []))}</span></td><td>{html.escape(detail(k, r['flags'][k]))}</td></tr>" for r in hit)
        secs.append(f"<h3>{html.escape(title)} <span class='muted'>({len(hit)})</span></h3><p class='note'>{html.escape(how)}</p><div class='table-box'><table>{li}</table></div>")
    ml = "".join(f"<li><strong>{html.escape(clean(r['name']))}</strong> <span class='tk'>{html.escape(', '.join(r.get('tickers') or []))}</span>: {html.escape('; '.join(NAMES[k][0] for k in sorted(r['flags'])))}</li>" for r in multi)
    tpl = (SQ / "uw1" / "uw1_template.html").read_text()
    style = tpl[tpl.index("<style>"):tpl.index("</style>") + 8]
    page = f'''<title>Filing Anomalies</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
{style}
<div class="wrap">
  <header>
    <div class="eyebrow">Filing anomaly scan · research leads, not advice</div>
    <h1>Unusual things in companies' latest filings</h1>
    <div class="meta"><span>{len(C)} companies scanned</span><span>Filings to 11 Nov 2026</span><span><a href="https://claude.ai/artifact/9r6NN4m8NuThG3xYXnCUEs">Candidates page</a></span></div>
  </header>
  <section class="answer" aria-label="The answer">
    <h2>The answer in brief</h2>
    <p>We checked the latest SEC filings of {len(C)} companies for unusual events and number patterns. <strong>{len(rows)} raised at least one flag, and {len(multi)} raised three or more.</strong></p>
    <p>A flag means “worth reading the filing”, not “something is wrong” and not “cheap”. Many have innocent explanations: an acquisition, a big new contract, seasonal stocking. Others are early warnings, such as inventory or unpaid bills piling up faster than sales, profits not turning into cash, cash running down or late filings. Either way, these are the details busy investors often skip.</p>
  </section>
  <section class="prose"><h2>Three or more flags</h2><ul>{ml}</ul></section>
  <section class="prose"><h2>By flag</h2>{"".join(secs)}</section>
  <section class="prose">
    <h2>Read with care</h2>
    <ul>
      <li><strong>Mechanical flags</strong> from the companies' own tagged figures and filing index. Tagging varies between companies, and the SEC's data can lag the newest filings by a few weeks.</li>
      <li><strong>Going-concern warnings</strong> sit in filing text this scan doesn't read.</li>
      <li><strong>Financial companies</strong> are checked for events only, not number patterns.</li>
      <li><strong>Not independently reviewed.</strong> The cut-offs were fixed before the scan ran. Old data from long-acquired companies was removed after the first run, and that's recorded.</li>
    </ul>
    <p class="note">Research only. Not a recommendation to buy, hold or sell.</p>
  </section>
  <footer><div><strong>Sources:</strong> SEC XBRL company facts and filing indexes, already on disk (no new requests). <strong>Record:</strong> <code>diagnostics/six_q/an1/</code>, branch <code>research/six-question-pass</code>.</div></footer>
</div>'''
    Path(out).write_text(page)
    print("written", out, len(page))


if __name__ == "__main__":
    main(sys.argv[1])
