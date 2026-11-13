"""IN-1 owner page: insider buying since 2026-07-01 (Part B) and the point-in-time test (Part C). Numbers from stored outputs.

    python3 -I diagnostics/six_q/in1/in1_page.py OUT.html
"""

import datetime as dt
import html
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "uw1"), str(SQ / "bt1"), str(SQ / "bs1"), str(SQ / "cl1")]
import sixq as s1  # noqa: E402
import bt1  # noqa: E402
import bs1_page  # noqa: E402

GREEN = "Price needs common growth"


def pc(x, dp=0, sign=True):
    if x is None:
        return "—"
    if round(abs(x) * 100, dp) == 0:
        return f"{0:.{dp}f}%"
    return ("−" if x < 0 else "+" if sign else "") + f"{abs(x) * 100:.{dp}f}%"


def clean(n):
    import re
    n = re.sub(r"\s*/[A-Za-z]{2,4}/?$", "", (n or "").strip())
    n = re.sub(r"\s*/New/?$", "", n, flags=re.I)
    return n.title().replace("Inc.", "Inc.").replace(" Ltd", " Ltd")


def usd(v):
    v = float(v or 0)
    return f"${v / 1e9:,.2f}B" if v >= 1e9 else f"${v / 1e6:,.1f}M" if v >= 1e6 else f"${v / 1e3:,.0f}K"


def screen_index():
    """ticker -> (record, underwriting) from the latest pass: CL-1/CK-1, then IN-1 Part A, then SQ-4."""
    S, W = {}, {}
    sq4 = json.loads((SQ / "sq4_output.json").read_text())["companies"]
    for k, v in sq4.items():
        S[k.split(":")[1]] = v
    for k, v in json.loads((SQ / "sq4_uw.json").read_text())["companies"].items():
        W[k.split(":")[1]] = v
    for v in json.loads((HERE / "in1_screen.json").read_text()).values():
        if v.get("ticker"):
            S[v["ticker"]] = v
    S.update(json.loads((SQ / "cl1" / "cl1_sq.json").read_text()))
    W.update(json.loads((SQ / "cl1" / "cl1_uw.json").read_text())["companies"])
    ck = json.loads((SQ / "ck1" / "ck1_output.json").read_text())
    S["CHKP"], W["CHKP"] = ck["sq"], ck["uw"]
    return S, W


def reset(t):
    try:
        ch = bt1.chart(t)
    except (KeyError, IndexError, TypeError):
        ch = None
    if ch is None:
        import cl1
        r = cl1.reset(t)
        return r and r["below_high"]
    rows = [r for r in ch["rows"] if dt.date(2025, 11, 5) <= r[0] <= dt.date(2026, 11, 10)]
    if not rows:
        return None
    return 1 - rows[-1][1] / max(r[1] for r in rows)


def main(out_path):
    R = json.loads((HERE / "in1_recent.json").read_text())["companies"]
    T = json.loads((HERE / "in1_test.json").read_text())["report"]
    S, W = screen_index()
    items = sorted(R.values(), key=lambda r: (r["name"] or r["ticker"] or "").upper())
    rows = []
    for r in items:
        t = r["ticker"]
        sq = S.get(t)
        if sq and sq.get("status") == "included":
            lab = bs1_page.pill(bs1_page.short_label(((sq.get("Q1") or {}).get("strict") or {}).get("label")))
        elif sq:
            lab = "<span class='muted'>not screened (" + html.escape(("financial or REIT" if "REIT or financial" in (sq.get("status") or "") else "data not readable")) + ")</span>"
        else:
            lab = "<span class='muted'>—</span>"
        w = W.get(t)
        lop = ("Yes" if w.get("lopsided_on_price") else "No") if w and "scenarios" in w else ""
        offdir = [f"{html.escape((n or '').title())} ({html.escape((p['title'] or p['relationship']).title().replace('Ceo', 'CEO').replace('Cfo', 'CFO'))}) {usd(p['value'])}"
                  for n, p in sorted(r["buyers"].items(), key=lambda kv: -kv[1]["value"]) if "Officer" in p["relationship"] or "Director" in p["relationship"]]
        others = [p for p in r["buyers"].values() if not ("Officer" in p["relationship"] or "Director" in p["relationship"])]
        oth = f"<br><span class='muted'>plus {len(others)} large outside holder{'s' if len(others) != 1 else ''} ({usd(sum(p['value'] for p in others))})</span>" if others else ""
        rs = reset(t) if t else None
        rows.append(f"<tr><td><strong>{html.escape(clean(r['name'] or t))}</strong> <span class='tk'>{html.escape(t or '')}</span></td>"
                    f"<td class='r'>{pc(-rs) if rs is not None else '—'}</td><td class='r'>{r['n_buyers_officer_director']}</td>"
                    f"<td>{'; '.join(offdir[:4]) or '<span class=muted>none</span>'}{' …' if len(offdir) > 4 else ''}{oth}</td>"
                    f"<td class='r'>{usd(r['value_usd'])}</td><td>{r['latest']}</td><td>{lab}</td><td>{lop}</td></tr>")
    n2 = sum(1 for r in items if r["n_buyers_officer_director"] >= 2)
    g1, g2 = T["G1_any_officer_director_buy"], T["G2_two_plus_buyers"]
    rows_c = json.loads((HERE / "in1_test.json").read_text())["rows"]
    MEANS = [statistics.mean([x["xs5"] for x in rows_c if x["xs5"] is not None and (x["n_buyers"] >= 1) == want]) for want in (True, False)]
    better = lambda g: sum(1 for a, b in g["by_date"].values() if a["median_xs5"] is not None and b["median_xs5"] is not None and a["median_xs5"] > b["median_xs5"])  # noqa: E731
    trows = "".join(f"<tr><td>{lbl}</td><td class='r'>{pc(g['pooled'][0]['median_xs5'], 1)} vs {pc(g['pooled'][1]['median_xs5'], 1)}</td>"
                    f"<td class='r'>{pc(g['once'][0]['median_xs5'], 1)} vs {pc(g['once'][1]['median_xs5'], 1)}</td>"
                    f"<td class='r'>{pc(g['demeaned'][0], 1)} vs {pc(g['demeaned'][1], 1)}</td><td class='r'>{better(g)} of 5</td></tr>"
                    for lbl, g in (("At least one officer or director bought", g1), ("Two or more bought", g2)))
    tpl = (SQ / "uw1" / "uw1_template.html").read_text()
    style = tpl[tpl.index("<style>"):tpl.index("</style>") + 8]
    page = f'''<title>Insider Buying</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
{style}
<div class="wrap">
  <header>
    <div class="eyebrow">Insider buying · research only, not advice</div>
    <h1>Who's buying their own stock after the reset, and does it matter?</h1>
    <div class="meta"><span>Purchases dated 1 Jul to 30 Sep 2026</span><span>Prices: 10 Nov 2026 close</span><span><a href="https://claude.ai/artifact/9r6NN4m8NuThG3xYXnCUEs">Candidates page</a></span></div>
  </header>
  <section class="answer" aria-label="The answer">
    <h2>The answer in brief</h2>
    <p><strong>{len(items)} companies</strong> had insiders buying shares on the open market since 1 July, across the ~800 companies we've looked at. At <strong>{n2}</strong> of them, two or more officers or directors bought. Some of the biggest dollar amounts come from large outside holders, not from the company's own management. The table keeps the two apart.</p>
    <p><strong>But in our historical test, there was no sign that insider buying helped.</strong> We checked large companies at five past dates (2017–2021) using only what was public then. Where officers or directors had bought in the previous year, the middle five-year result was a little lower than where no insider bought ({pc(g1['pooled'][0]['median_xs5'], 1)} against {pc(g1['pooled'][1]['median_xs5'], 1)} relative to the index), but the average was a little higher ({pc(MEANS[0], 1)} against {pc(MEANS[1], 1)}). The share that beat the index was about the same ({pc(g1['pooled'][0]['beat'], 0, False)} against {pc(g1['pooled'][1]['beat'], 0, False)}). A gap that flips sign between the middle and the average is noise, not a finding. Insider-buying companies did better on only {better(g1)} of the 5 dates.</p>
    <p class="note">Corrected after independent review 4 (2026-11-12). This page used to say insider-bought companies did “slightly worse … on every robustness cut”. The middle values are right, but the averages point the other way, and resampling companies put the middle gap anywhere from −16 to +5 points. On 12 Nov a ticker fix you approved (preferred shares and notes skipped, so Sempra is priced on its shares) moved these figures by less than a point.</p>
    <p><strong>So insider buying is worth knowing, but it isn't a signal on its own.</strong> Insiders often buy after their stock has fallen, and sometimes the fall was deserved. The Trade Desk's CEO bought $148M at $23–25 in March; it closed at $15.42 on 10 November. Use it as one piece of backing, alongside the price tests and each company's own numbers.</p>
  </section>
  <section>
    <h2>Did insider buying pay off historically?</h2>
    <div class="table-box"><table style="min-width:600px">
      <tr><th>Five-year return minus the S&P 500, middle value: insiders bought vs no insider bought</th><th class="r">All dates pooled</th><th class="r">Each company once</th><th class="r">Relative to each date's middle</th><th class="r">Dates where buying did better</th></tr>
      {trows}
    </table></div>
    <p class="note">Large US companies (revenue of $5B or more in 2015 dollars) at five dates, Nov 2017 to Nov 2021: 512 different companies were measured, 402 to 466 per date. Companies with no current ticker (mostly ones that no longer trade, plus a few that trade under a new SEC number, such as Exxon Mobil) could not be measured. “Bought” means an open-market purchase by an officer or director reported in the 12 months before each date. Ten-percent owners who aren't officers or directors are left out. Returns include dividends.</p>
    <p class="note"><strong>Limits:</strong>
      <ul>
        <li>Companies that later failed or were taken over mostly can't be measured.</li>
        <li>The five-year windows overlap.</li>
        <li>For the 2021 date, the last six weeks of insider filings aren't in the data.</li>
        <li>Large companies only.</li>
        <li>This test hasn't been independently reviewed yet.</li>
      </ul>
      It's evidence, not proof.</p>
  </section>
  <section>
    <h2>Insider buying since 1 July 2026</h2>
    <div class="table-box"><table style="min-width:900px">
      <tr><th>Company</th><th class="r">From 1-year high</th><th class="r">Officers or directors buying</th><th>Who (largest first)</th><th class="r">Total bought</th><th>Latest</th><th>What today's price needs</th><th>Lopsided on price</th></tr>
      {"".join(rows)}
    </table></div>
    <p class="note">These are open-market purchases (code P) from SEC Forms 4 filed up to 30 September 2026, and later filings aren't included. Total bought includes large outside holders. “What today's price needs” and “lopsided” come from our screens, and lopsided is shown only where we've run the full underwriting. The list is alphabetical.</p>
  </section>
  <footer>
    <div><strong>Sources:</strong> SEC Form 3/4/5 insider-transaction data sets (2016–2026) · SEC filings (XBRL) · prices from Yahoo Finance (not an official exchange price).</div>
    <div><strong>Full record:</strong> <code>diagnostics/six_q/in1/</code> on branch <code>research/six-question-pass</code> (draft pull request #62). The plan was fixed before any data was fetched.</div>
  </footer>
</div>'''
    Path(out_path).write_text(page)
    print("written", out_path, len(page), len(items), n2)


if __name__ == "__main__":
    main(sys.argv[1])
