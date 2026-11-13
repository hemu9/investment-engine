"""AN-1 owner page from an1_output.json. Alphabetical; no ranking."""

import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
NAMES = {"A1": ("Auditor changed", "8-K item 4.01, filed May–Nov 2026"), "A2": ("Earlier results withdrawn (restatement)", "8-K item 4.02"),
         "A3": ("Filed late (late-filing notice)", "Form NT 10-Q / NT 10-K"), "A4": ("Material impairment announced", "8-K item 2.06"),
         "A5": ("Delisting notice or listing-rule problem", "8-K item 3.01. Review 4 found most of these are completed takeovers or moves between exchanges, not problems"), "A6": ("Bankruptcy or debt-acceleration event", "8-K item 1.03 / 2.04"),
         "B1": ("Inventory piling up", "inventory growth at least 30 points above revenue growth"), "B2": ("Unpaid customer bills piling up", "receivables growth at least 30 points above revenue growth"),
         "B3": ("Big swing in customer prepayments", "12-month change of at least 10% of annual revenue"), "B4": ("Big swing in signed future revenue", "+50% or more, or −25% or less"),
         "B5": ("Cash collapsed", "cash and short-term investments down 50% or more"), "B6": ("Large write-off of past acquisitions", "goodwill impairment of 5% or more"),
         "B7": ("Profit well above operating cash", "12-month profit exceeds operating cash by 10% or more of total assets. A loss-maker can trigger it when its cash burn is bigger than its loss, and so can a one-off gain such as a sale of a business"), "B8": ("Heavy dilution", "diluted share count up 10% or more. A company that turns profitable can trigger it without issuing many new shares, because options and convertibles then count (JFrog, Penguin)"),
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


def c1_note(k, r):
    """Review 4 C1: B1-B4 flags that were computed against an old revenue quarter."""
    x = C1.get(str(r.get("cik")), {})
    st = (x.get("flags") or {}).get(k)
    if not st:
        return ""
    if st == "not raised":
        return f" ✗ FALSE: compared with revenue from {x['old_revenue_end'][:7]}; not raised with the current quarter (review 4)"
    return f" ⚠ figure used revenue from {x['old_revenue_end'][:7]}; still raised with the current quarter (review 4)"


def clean(n):
    import re
    return re.sub(r"\s*/[A-Za-z]{2,4}/?$", "", n or "")


def main(out):
    global C1
    C1 = json.loads((SQ / "an2" / "an2_c1_current.json").read_text())  # review 4 C1 (flags removed by AN1-AM-2)
    RM = json.loads((SQ / "an2" / "an2_metrics.json").read_text())["companies"]
    RS = json.loads((SQ / "an2" / "an2_t_v2_resample.json").read_text())
    TO = {v: json.loads((SQ / "an2" / f).read_text())["report"]["pooled"] for v, f in (("as built", "an2_t_v2_asbuilt.json"), ("adopted", "an2_t_v2_adopted.json"))}
    snap = sorted((HERE / "snapshots").glob("flags_*.json"))[-1]
    C = json.loads(snap.read_text())["companies"]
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
    CAT = {"explained": "Explained by a deal", "demand signal": "Demand signal", "financing-heavy growth": "Financing-heavy growth",
           "earnings-quality question": "Earnings-quality question", "distress": "Distress", "governance": "Governance"}
    order = list(CAT)
    rr = []
    for cik, x in sorted(RM.items(), key=lambda kv: (order.index(kv[1]["category"]), kv[1]["label"])):
        q = x["quotes"][0]["text"]
        warn = ""
        if (C1.get(cik) or {}).get("flags"):
            bad = [k for k, v in C1[cik]["flags"].items() if v == "not raised"]
            warn = f"<br><span class='muted'>Its {', '.join(bad)} flags were false (an old revenue quarter) and were removed on 12 Nov, so it no longer has three flags. The filing reading stands as a description.</span>"
        rr.append(f"<tr><td><strong>{html.escape(x['label'])}</strong></td><td>{html.escape(CAT[x['category']])}</td><td>{html.escape(x['summary'])}{warn}<br><span class='muted'>“{html.escape(q)}”</span></td></tr>")
    reading = "".join(rr)
    def pct(v):
        return "—" if v is None else ("−" if v < 0 else "+") + f"{abs(v) * 100:.1f}%"
    trow = []
    for g, lab in (("W", "Any warning flag (inventory, unpaid bills, cash collapse, profit above cash)"), ("B8", "Heavy dilution"), ("B9", "Debt jumped"), ("A", "Any flag"), ("N", "No flag")):
        a, b = TO["as built"][g], TO["adopted"][g]
        sg = lambda v: ("−" if v < 0 else "+") + f"{abs(v) * 100:.0f}"  # noqa: E731
        gap = "" if g == "N" else f"{sg(RS['an2_t_v2_adopted.json'][g]['range95'][0])} to {sg(RS['an2_t_v2_adopted.json'][g]['range95'][1])} pts"
        trow.append(f"<tr><td>{lab}</td><td class='r'>{a['n']}</td><td class='r'>{pct(a['median_xs5'])}</td><td class='r'>{b['n']}</td><td class='r'>{pct(b['median_xs5'])}</td><td class='r'>{gap}</td></tr>")
    ttable = "".join(trow)
    w, n_ = RS["an2_t_v2_adopted.json"]["W"], RS["an2_t_v2_adopted.json"]
    sgn = lambda v: ("−" if v < 0 else "+") + f"{abs(v) * 100:.0f}"  # noqa: E731
    TREAD = (f"With the adopted rules, the warning group's middle result is {abs(w['median_gap']) * 100:.0f} points {'behind' if w['median_gap'] < 0 else 'ahead of'} the no-flag group "
             f"and its average {abs(w['mean_gap']) * 100:.0f} point{'' if round(abs(w['mean_gap']) * 100) == 1 else 's'} {'behind' if w['mean_gap'] < 0 else 'ahead'}; the range runs from {sgn(w['range95'][0])} to {sgn(w['range95'][1])} points.")
    dropped = sorted(((clean(r["name"]), k, (v.get("end") or "")) for r in C.values() for k, v in (r.get("dropped_as_stale") or {}).items()), key=lambda x: (x[2] < "2025-06-30", x[0]))
    recent_d = [x for x in dropped if x[2] >= "2025-06-30"]
    old_d = [x for x in dropped if x[2] < "2025-06-30"]
    dl = lambda xs: "; ".join(f"{html.escape(n)} ({html.escape(NAMES[k][0].lower())}, data to {e[:7]})" for n, k, e in xs)  # noqa: E731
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
    <div class="meta"><span>{len(C)} companies scanned (119 with no filing since May 2026)</span><span>Scan of 11 Nov 2026, corrected 12 Nov</span><span>Filings to 11 Nov 2026</span><span><a href="https://claude.ai/artifact/9r6NN4m8NuThG3xYXnCUEs">Candidates page</a></span></div>
  </header>
  <section class="answer" aria-label="The answer">
    <h2>The answer in brief</h2>
    <p>We checked the latest SEC filings of {len(C)} companies for unusual events and number patterns. <strong>{len(rows)} raised at least one flag, and {len(multi)} raised three or more.</strong></p>
    <p>A flag means “worth reading the filing”, not “something is wrong” and not “cheap”. Many have innocent explanations: an acquisition, a big new contract, seasonal stocking. Others are early warnings, such as inventory or unpaid bills piling up faster than sales, profits not turning into cash, cash running down or late filings. Either way, these are the details busy investors often skip.</p>
  </section>
  <section class="prose"><h2>Three or more flags</h2><p class="note"><strong>Corrected on 12 Nov 2026, with your approval.</strong> Independent review 4 found that some flags compared the latest balance sheet with a revenue quarter from years earlier. The scan now uses the latest figure. That removed 12 false flags (NVIDIA's inventory, unpaid-bill, prepayment and future-revenue flags; Belden, Teradyne, Lumentum, Textron, Ball and Targa) and added two: ADP (cash collapse) and Exxon Mobil (unpaid bills). NVIDIA and Belden are no longer on this list.</p><ul>{ml}</ul></section>
  <section>
    <h2>What their filings say</h2>
    <p>We read the latest filing of each of the 12 companies that had three or more flags in the first scan, and put each into one category, with the company's own words as evidence. Every quote below was checked word for word against the filing.</p>
    <p><strong>Five of the twelve have plain explanations in the filing itself</strong> (three acquisitions, two cases of customers paying ahead). Only Glucotrack is in distress on its own words.</p>
    <div class="table-box"><table style="min-width:760px"><tr><th>Company</th><th>Category</th><th>What the filing says</th></tr>{reading}</table></div>
  </section>
  <section>
    <h2>Did flags like these predict anything?</h2>
    <p>We recomputed the number flags at five past dates (2017–2021) for about 400 large companies per date, using only filings public at each date, and compared five-year returns against the S&amp;P 500. <strong>No flag group showed a reliable difference from companies with no flag.</strong></p>
    <div class="table-box"><table style="min-width:720px"><tr><th>Group</th><th class="r">As built: n</th><th class="r">Middle 5-year result vs index</th><th class="r">Adopted: n</th><th class="r">Middle 5-year result vs index</th><th class="r">Range of the gap to “no flag” (adopted)</th></tr>{ttable}</table></div>
    <ul>
      <li><strong>“Adopted”</strong> is the corrected scan you approved on 12 Nov. “As built” is the scan as first frozen. Both now use the corrected tickers (preferred shares and notes skipped). The fix was made after the first result was seen, because of the review. {TREAD}</li>
      <li><strong>Heavy dilution leaned worse and debt spikes leaned better</strong> on every measure. Neither is established.</li>
      <li><strong>Biggest blind spot:</strong> companies that stopped trading (56–105 per date) can't be priced, and that is where warning flags should matter most.</li>
    </ul>
  </section>
  <section class="prose"><h2>By flag</h2>{"".join(secs)}</section>
  <section class="prose">
    <h2>Read with care</h2>
    <ul>
      <li><strong>Mechanical flags</strong> from the companies' own tagged figures and filing index. Tagging varies between companies, and the SEC's data can lag the newest filings by a few weeks.</li>
      <li><strong>Going-concern warnings</strong> sit in filing text this scan doesn't read.</li>
      <li><strong>Financial companies</strong> are checked for events only, not number patterns.</li>
      <li><strong>Independently reviewed (review 4).</strong> Event flags and the cash, write-off, profit-versus-cash, dilution and debt flags were reproduced. The inventory, unpaid-bill, prepayment and future-revenue flags had a revenue-date fault, corrected on 12 Nov with your approval.</li>
      <li><strong>Flags set aside as older data ({len(dropped)}).</strong> Number flags whose latest figure ends before 31 March 2026 are kept out of the lists above. I added this filter after seeing the first output; you approved keeping it on 12 Nov. The hidden flags are listed here so nothing is lost. <em>Data from mid-2025 to December 2025</em> (the latest figure for that item is from 2025): {dl(recent_d)}. <em>Years-old data</em> (companies taken over, or a figure the company stopped reporting): {dl(old_d)}.</li>
      <li><strong>Re-scan.</strong> A dated re-scan command now exists. The first snapshot is 11 Nov 2026, and nothing runs automatically.</li>
    </ul>
    <p class="note">Research only. Not a recommendation to buy, hold or sell.</p>
  </section>
  <footer><div><strong>Sources:</strong> SEC XBRL company facts and filing indexes; the latest 10-Q or 10-K of the twelve companies (13 SEC requests); Yahoo prices for the historical test. <strong>Record:</strong> <code>diagnostics/six_q/an1/</code> and <code>an2/</code>, branch <code>research/six-question-pass</code>.</div></footer>
</div>'''
    Path(out).write_text(page)
    print("written", out, len(page))


if __name__ == "__main__":
    main(sys.argv[1])
