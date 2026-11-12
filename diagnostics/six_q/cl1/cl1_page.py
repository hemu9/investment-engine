"""CL-1 owner page: the direct/indirect cloud-compute map, every number from stored outputs (SQ-4, CK-1, CL-1).

    python3 -I diagnostics/six_q/cl1/cl1_page.py OUT.html
"""

import html
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "uw1"), str(SQ / "bs1"), str(HERE)]
import ai_page  # noqa: E402
import bs1_page  # noqa: E402
import cl1  # noqa: E402

NEW_NAMES = {"LSCC": "Lattice Semiconductor", "SITM": "SiTime", "MTSI": "MACOM", "SMTC": "Semtech", "SNX": "TD SYNNEX", "PENG": "Penguin Solutions",
             "TEL": "TE Connectivity", "AAOI": "Applied Optoelectronics", "EQIX": "Equinix", "DLR": "Digital Realty", "IRM": "Iron Mountain",
             "AMT": "American Tower", "GTLB": "GitLab", "FROG": "JFrog", "CVLT": "Commvault", "FSLY": "Fastly", "TWLO": "Twilio", "OKTA": "Okta",
             "S": "SentinelOne", "RBRK": "Rubrik", "CDW": "CDW", "NSIT": "Insight Enterprises", "ARW": "Arrow Electronics", "AVT": "Avnet",
             "KD": "Kyndryl", "ACN": "Accenture", "KLIC": "Kulicke & Soffa", "AEP": "American Electric Power", "SO": "Southern Company",
             "DUK": "Duke Energy", "XEL": "Xcel Energy", "PPL": "PPL", "EXC": "Exelon", "CCOI": "Cogent Communications", "CHKP": "Check Point",
             "IBM": "IBM", "ORCL": "Oracle", "CRWV": "CoreWeave", "AMZN": "Amazon", "GOOGL": "Alphabet"}
NAMES = {**ai_page.NAMES, **bs1_page.NAMES, **NEW_NAMES}
SHORT = bs1_page.short_label
GREEN = "Price needs common growth"


def pc(x, dp=0, sign=False):
    return "—" if x is None else ("−" if x < 0 else "+" if sign else "") + f"{abs(x) * 100:.{dp}f}%"


def load():
    sq4 = json.loads((SQ / "sq4_output.json").read_text())["companies"]
    uw4 = json.loads((SQ / "sq4_uw.json").read_text())["companies"]
    S = {k.split(":")[1]: v for k, v in sq4.items()}
    W = {k.split(":")[1]: v for k, v in uw4.items()}
    S.update(json.loads((HERE / "cl1_sq.json").read_text()))
    W.update(json.loads((HERE / "cl1_uw.json").read_text())["companies"])
    ck = json.loads((SQ / "ck1" / "ck1_output.json").read_text())
    S["CHKP"], W["CHKP"] = ck["sq"], ck["uw"]
    D12 = json.loads((HERE / "construction_check.json").read_text())["flagged"]
    return S, W, D12


def status_text(r):
    st = (r or {}).get("status", "not screened")
    if st.startswith("NOT_CHECKED: REIT"):
        return "Not screened: a REIT. The screen doesn't value property trusts"
    if st.startswith("NOT_CHECKED: REIT or financial"):
        return "Not screened: classed as financial"
    if "share scale" in st:
        return "Withheld: share-count error in its SEC data"
    if st.startswith("NOT_EVALUABLE"):
        return "Couldn't check: a required figure isn't tagged in a form the screen reads"
    if st.startswith("NOT_CHECKED"):
        return "Couldn't check: no usable US-GAAP revenue figure in its latest annual report"
    return st


def main(out_path):
    S, W, D12 = load()
    rows, lop, surv, resets = [], [], [], {"direct": [], "indirect": []}
    counts = {"direct": 0, "indirect": 0}
    for tier in ("direct", "indirect"):
        rows.append(f"<tr class='grp'><td colspan='6'><h3 style='margin:8px 0 0'>{'Direct' if tier == 'direct' else 'Indirect'} beneficiaries</h3></td></tr>")
        for g, v in cl1.U[tier].items():
            ts = sorted(v["existing"] + v["new"], key=lambda t: NAMES.get(t, t))
            rows.append(f"<tr class='grp'><td colspan='6'><strong>{html.escape(g)}</strong></td></tr>")
            for t in ts:
                counts[tier] += 1
                r, w, rs = S.get(t), W.get(t), cl1.reset(t)
                if rs:
                    resets[tier].append(rs["below_high"])
                name = f"<strong>{html.escape(NAMES.get(t, t))}</strong> <span class='tk'>{t}</span>{' <span class=\"muted\">new</span>' if t in v['new'] else ''}"
                head = f"<td>{name}</td><td class='r'>{'—' if not rs else '$' + format(rs['close'], ',.2f')}</td><td class='r'>{pc(-rs['below_high']) if rs else '—'}</td>"
                if t in D12:
                    rows.append(f"<tr>{head}<td colspan='3' class='muted'>Withheld: the screen counted ${D12[t]['capex_used_usd_m'] / 1000:,.1f}B of capex, but missed ${D12[t]['construction_fy_usd_m'] / 1000:,.1f}B of construction spending tagged separately</td></tr>")
                    continue
                if not r or r.get("status") != "included":
                    rows.append(f"<tr>{head}<td colspan='3' class='muted'>{html.escape(status_text(r))}</td></tr>")
                    continue
                q1s = SHORT(((r.get("Q1") or {}).get("strict") or {}).get("label"))
                stale = any("ttm_basis: FY0 (YTD missing" in x for x in r.get("flags", []))
                needs = bs1_page.pill(q1s) + (" <span class='muted'>(year-old figures)</span>" if stale else "")
                lp, st = "", ""
                if w and "scenarios" in w:
                    lp = "Yes" if w["lopsided_on_price"] else "No"
                    if w["lopsided_on_price"]:
                        lop.append(t)
                        u2 = w.get("uw2") or {}
                        st = f"{pc(u2.get('uw1_bear_return_10y'), 1, True)} / {pc(u2.get('S2_bear_return_from_mean3'), 1, True)}"
                        if (u2.get("uw1_bear_return_10y") or -1) > 0 and (u2.get("S2_bear_return_from_mean3") or -1) > 0:
                            surv.append(t)
                rows.append(f"<tr{' class=\"pass\"' if lp == 'Yes' else ''}>{head}<td>{needs}</td><td>{lp}</td><td class='r'>{st}</td></tr>")
    nm = lambda ts: ", ".join(html.escape(NAMES.get(t, t)) for t in sorted(ts, key=lambda t: NAMES.get(t, t)))  # noqa: E731
    med = {k: statistics.median(v) for k, v in resets.items() if v}
    new_n = len(cl1.new())
    tpl = (SQ / "uw1" / "uw1_template.html").read_text()
    style = tpl[tpl.index("<style>"):tpl.index("</style>")] + "\n  tr.grp td{padding-top:14px;border-bottom:none}\n</style>"
    surv_txt = ("<strong>Only " + nm(surv) + " survives both stress tests</strong>, and only on its 2025 figures, by a thin margin." if len(surv) == 1
                else ("<strong>" + nm(surv) + " survive both stress tests.</strong>" if surv else "<strong>None survives both stress tests.</strong>"))
    page = f'''<title>Cloud Compute Beneficiaries</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
{style}
<div class="wrap">
  <header>
    <div class="eyebrow">Cloud compute demand · research only, not advice</div>
    <h1>Who gains from rising cloud computing, directly and indirectly</h1>
    <div class="meta"><span>Closing prices, 10 Nov 2026</span><span>{counts['direct']} direct · {counts['indirect']} indirect ({new_n} newly checked)</span><span><a href="https://claude.ai/artifact/9r6NN4m8NuThG3xYXnCUEs">Candidates page</a></span></div>
  </header>
  <section class="answer" aria-label="The answer">
    <h2>The answer in brief</h2>
    <p><strong>Direct beneficiaries</strong> sell the computing, or what it runs on: cloud platforms, chips, servers, networking and optics, storage, data-centre buildings, and cloud infrastructure and security software. <strong>Indirect beneficiaries</strong> supply what's behind it: power, fuel, grid and cooling equipment, construction, materials, chip-making equipment and network transport. Software and internet companies that <em>buy</em> computing are left out. They pay for the demand rather than gain from it.</p>
    <p><strong>Most have reset.</strong> The typical direct beneficiary is {pc(med.get('direct'))} below its highest close of the past year; the typical indirect one, {pc(med.get('indirect'))}.</p>
    <p><strong>At today's prices, {len(lop)} look lopsided in your favour on price:</strong> {nm(lop)}. {surv_txt} The rest lose money when the test starts from their three-year average cash.</p>
    <p>None of this has been checked for backing (who is putting real money in). In our historical test of this screen (since independently reviewed), companies that passed showed no consistent edge. <strong>This is a map for research, not a buy list.</strong></p>
  </section>
  <section>
    <h2>The map</h2>
    <div class="table-box"><table style="min-width:700px">
      <tr><th>Company</th><th class="r">Close</th><th class="r">From 1-year high</th><th>What today's price needs</th><th>Lopsided on price</th><th class="r">Stress: shrinking case / from 3-year average</th></tr>
      {"".join(rows)}
    </table></div>
    <p class="note">“What today's price needs” compares the growth implied by today's price with how often companies of its size have grown that fast. Green means growth most companies manage. “Lopsided on price” means you still make money if spare cash shrinks 3% a year, and at least 15% a year in a good case. The stress column gives that shrinking case, then the same case starting from three-year average cash. Green rows are lopsided. “Year-old figures” means the screen couldn't read the company's latest quarterly report. “New” marks companies checked for the first time in this pass. The grouping is our judgment, to be tested.</p>
  </section>
  <section class="prose">
    <h2>Read with care</h2>
    <ul>
      <li><strong>Data-centre landlords</strong> (Equinix, Digital Realty, Iron Mountain, American Tower) are property trusts, which this screen doesn't value. Only their price moves are shown.</li>
      <li><strong>Utilities</strong> usually spend more on building than they bring in, so most can't be priced on today's cash. American Electric Power's result is withheld: the screen missed most of its construction spending. That's a newly found data issue, now recorded.</li>
      <li><strong>Check Point's</strong> result uses its 2025 figures (it files a 20-F). Its latest quarter was weaker. See <a href="https://claude.ai/artifact/Kb1gsfXZJXfabFRMJhaErK">its page</a>.</li>
      <li><strong>Independent review.</strong> The screening code behind this page (SQ-4) was checked by an independent reviewer after the page first went up; it should have been checked first. Its corrections:
        <ul>
          <li>Fortinet's spare cash is overstated by about 4–7%, because two of its spending figures came from different filings. It still needs only ordinary growth, and it still isn't lopsided.</li>
          <li>GE Vernova shows “rare growth” on year-old figures. On its latest 12 months (the reviewer's figures), it would count as lopsided on price. It's not a survivor, though, and its recent cash is mostly customer deposits.</li>
          <li>Cummins is borderline on the same basis.</li>
          <li>Nothing else on this page changes.</li>
        </ul></li>
      <li><strong>Does the screen pick winners?</strong> Our historical test, reviewed, found no consistent edge for companies that pass it. See the <a href="https://claude.ai/artifact/9r6NN4m8NuThG3xYXnCUEs">candidates page</a>.</li>
      <li><strong>Earlier pages</strong> cover many of these companies in more detail: the AI stocks and blind-spot pages, and the candidates page.</li>
      <li><strong>Not covered:</strong> backing evidence, each company's own worst case, and an independent check of this pass.</li>
    </ul>
    <p class="note">Research only. Not a recommendation to buy, hold or sell.</p>
  </section>
  <footer>
    <div><strong>Sources:</strong> SEC filings (XBRL data and 10-Ks) · prices from Yahoo Finance (not an official exchange price) · growth history from <em>The Base Rate Book</em> (Credit Suisse, 2016).</div>
    <div><strong>Full record:</strong> <code>diagnostics/six_q/cl1/</code> on branch <code>research/six-question-pass</code> (draft pull request #62). The map and rules were fixed before any new data was fetched.</div>
  </footer>
</div>'''
    Path(out_path).write_text(page)
    print("written", out_path, len(page), "lopsided", lop, "survivors", surv, "median resets", med, counts)


if __name__ == "__main__":
    main(sys.argv[1])
