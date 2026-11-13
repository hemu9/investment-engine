"""Owner page for BS-1 from bs1_sq3.json, bs1_output.json, bs1_universe.json and bs1_sq3_2026-11-09.json.
Every number comes from those files. Groups follow the universe file; companies are alphabetical within each group.

    python3 -I diagnostics/six_q/bs1/bs1_page.py OUT.html
"""

import html
import json
import statistics
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "uw1"))
import ai_page  # noqa: E402
import uw1_page as up  # noqa: E402

NAMES = {
    "AAON": "AAON", "ACM": "AECOM", "AGX": "Argan", "AKAM": "Akamai", "ALAB": "Astera Labs", "AMKR": "Amkor", "APLD": "Applied Digital",
    "BDC": "Belden", "BKR": "Baker Hughes", "BWXT": "BWX Technologies", "CARR": "Carrier", "CAT": "Caterpillar", "CIFR": "Cipher Digital",
    "CLS": "Celestica", "CMI": "Cummins", "CORZ": "Core Scientific", "CRDO": "Credo", "D": "Dominion Energy", "DOCN": "DigitalOcean",
    "ECL": "Ecolab", "ENTG": "Entegris", "EQT": "EQT", "ETR": "Entergy", "EXE": "Expand Energy", "FCX": "Freeport-McMoRan", "FLEX": "Flex",
    "FLNC": "Fluence Energy", "FN": "Fabrinet", "FORM": "FormFactor", "FSLR": "First Solar", "GLW": "Corning", "GNRC": "Generac",
    "HWM": "Howmet Aerospace", "IESC": "IES Holdings", "IREN": "IREN", "J": "Jacobs", "JCI": "Johnson Controls", "KMI": "Kinder Morgan",
    "LEU": "Centrus Energy", "LIN": "Linde", "LUMN": "Lumen", "MKSI": "MKS", "MLM": "Martin Marietta", "MYRG": "MYR Group", "NTAP": "NetApp",
    "NTNX": "Nutanix", "ON": "onsemi", "ONTO": "Onto Innovation", "PRIM": "Primoris", "RMBS": "Rambus", "SANM": "Sanmina",
    "SCCO": "Southern Copper", "SNDK": "SanDisk", "SPXC": "SPX Technologies", "STX": "Seagate", "TER": "Teradyne", "TTMI": "TTM Technologies",
    "URI": "United Rentals", "VICR": "Vicor", "VMC": "Vulcan Materials", "WCC": "WESCO", "WDC": "Western Digital", "WMB": "Williams",
    "WULF": "TeraWulf", "WWD": "Woodward", "XYL": "Xylem",
}
QUESTION = "How much of its sales and orders come from AI data-centre demand, and what happens if the build-out pauses?"
GREEN = "Price needs common growth"


def pc(x, dp=0, sign=False):
    if x is None:
        return "—"
    q = (Decimal(str(abs(x))) * 100).quantize(Decimal(1).scaleb(-dp), rounding=ROUND_HALF_UP)
    return ("−" if x < 0 else "+" if sign else "") + f"{q}%"


def m(x):
    return "—" if x is None else ("−" if x < 0 else "") + (f"${abs(x) / 1000:,.1f}B" if abs(x) >= 1000 else f"${abs(x):,.0f}M")


def short_label(lab):
    return {"Price needs common growth": "ordinary growth", "Price needs above-average growth": "above-average growth",
            "Price needs rare growth": "rare growth", "Price needs exceptional growth": "exceptional growth",
            "Can't be priced on today's cash": "can't be priced on today's cash"}.get(lab, lab or "—")


def pill(lab):
    cls = {"ordinary growth": "ok", "above-average growth": "warn", "rare growth": "neg", "exceptional growth": "neg"}.get(lab, "na")
    return f"<span class='pill {cls}'>{html.escape(lab)}</span>"


def status_text(r):
    st = r.get("status", "")
    if st.startswith("NOT_CHECKED"):
        return "Not checked: the SEC classes it as a financial company (code 6199), which this screen leaves out"
    if st.startswith("NOT_EVALUABLE"):
        why = st.split(":", 1)[1].strip()
        return "Couldn't check: " + {"missing FY0 CAPEX": "its investment spending isn't tagged in a form the screen reads",
                                     "missing FY0 SBC": "its stock pay isn't tagged in a form the screen reads",
                                     "diluted shares missing": "its share count isn't tagged in a form the screen reads"}.get(why, why)
    return st


def main(out_path):
    U = json.loads((HERE / "bs1_universe.json").read_text())
    SQ = json.loads((HERE / "bs1_sq3.json").read_text())
    SQ9 = json.loads((HERE / "bs1_sq3_2026-11-09.json").read_text())
    UW = json.loads((HERE / "bs1_output.json").read_text())["companies"]
    SC = json.loads((HERE / "bs1_share_check.json").read_text())["companies"]
    BAD = {t for t, v in SC.items() if v.get("ratio") is not None and not 0.1 <= v["ratio"] <= 10}  # BS1-AM-2: scale errors, withheld
    UW = {t: w for t, w in UW.items() if t not in BAD}
    for t, n in NAMES.items():
        ai_page.NAMES[t] = n
    for g in U["groups"]:
        up.QUESTION[g] = QUESTION
        up.SHORT[g] = g
    lab = lambda r, b: ((r.get("Q1") or {}).get(b) or {}).get("label")  # noqa: E731
    allt = [t for g in U["groups"].values() for t in g["tickers"]]
    ev = [t for t in allt if SQ[t].get("status") == "included" and t not in BAD]
    green = [t for t in ev if lab(SQ[t], "strict") == lab(SQ[t], "upkeep") == GREEN]
    lop = sorted((t for t in UW if UW[t].get("lopsided_on_price")), key=lambda t: NAMES[t])
    both_all = [t for t in lop if UW[t]["uw2"]["uw1_bear_return_10y"] > 0 and (UW[t]["uw2"]["S2_bear_return_from_mean3"] or -1) > 0]
    stale = {t for t in allt if any("ttm_basis: FY0 (YTD missing" in f for f in SQ[t].get("flags", []))}
    both = [t for t in both_all if t not in stale]
    both_stale = [t for t in both_all if t in stale]
    rcf = HERE.parent / "cand" / "recheck_survivors.json"
    RC = json.loads(rcf.read_text())["companies"] if rcf.exists() else {}
    resets = [SQ[t]["valuation_reset"]["below_high"] for t in allt if SQ[t].get("valuation_reset")]
    med = statistics.median(resets)
    nm = lambda ts: ", ".join(html.escape(NAMES[t]) for t in ts) or "none"  # noqa: E731
    rows = []
    for g, v in U["groups"].items():
        rows.append(f"<tr class='grp'><td colspan='6'><strong>{html.escape(g)}</strong><br><span class='muted'>{html.escape(v['mechanism'])} (our guess, to be tested)</span></td></tr>")
        for t in sorted(v["tickers"], key=lambda t: NAMES[t]):
            r = SQ[t]
            vr = r.get("valuation_reset") or {}
            price = (r.get("price") or {}).get("close")
            name = f"<a href='#{t}'><strong>{html.escape(NAMES[t])}</strong></a>" if t in UW else f"<strong>{html.escape(NAMES[t])}</strong>"
            head = f"<td>{name} <span class='tk'>{t}</span></td><td class='r'>{'—' if price is None else f'${price:,.2f}'}</td><td class='r'>{pc(-vr['below_high']) if vr else '—'}</td>"
            if t in BAD:
                rows.append(f"<tr>{head}<td colspan='3' class='muted'>Data error: the share count in its SEC data is about 1,000 times smaller than the count on its own filing cover ({SC[t]['used_m']:.2f}M against {SC[t]['cover_m']:.0f}M), so its results are wrong and aren't shown</td></tr>")
                continue
            if r.get("status") != "included":
                rows.append(f"<tr>{head}<td colspan='3' class='muted'>{html.escape(status_text(r))}</td></tr>")
                continue
            s_lab, u_lab = short_label(lab(r, "strict")), short_label(lab(r, "upkeep"))
            needs = pill(s_lab) + ("" if s_lab == u_lab else f" <span class='muted'>({html.escape(u_lab)} on the generous basis)</span>")
            w = UW.get(t)
            lp = "Yes" if w and w.get("lopsided_on_price") else ("No" if w else "")
            st = ""
            if w and w.get("uw2"):
                st = f"{pc(w['uw2']['uw1_bear_return_10y'], 1, True)} / {pc(w['uw2']['S2_bear_return_from_mean3'], 1, True)}"
            rows.append(f"<tr{' class=\"pass\"' if lp == 'Yes' else ''}>{head}<td>{needs}</td><td>{lp}</td><td class='r'>{st}</td></tr>")
    cards = []
    for t in sorted(UW, key=lambda t: NAMES[t]):
        w = UW[t]
        if "scenarios" not in w:
            continue
        c = up.card(t, w)
        bas = SQ[t].get("basis") or ""
        extra = [("Figures used: the last 12 months to " + bas[7:14] + "." if bas.startswith("TTM to ") else
                  f"Figures used: its fiscal year to {SQ[t]['fy0_end'][:7]}" + (". The screen couldn't read its later quarterly reports." if any("ttm_basis: FY0 (YTD missing" in f for f in SQ[t].get("flags", [])) else ", its latest reported period."))]
        if t in RC and any("ttm_basis: FY0 (YTD missing" in f for f in SQ[t].get("flags", [])):
            extra.append(f"<strong>Checked separately on its latest 12 months:</strong> spare cash is about {m(RC[t]['owner_cash_m_recheck'])}, not {m(RC[t]['owner_cash_m_stored'])}. In the shrinking case it would return about {pc(RC[t]['bear_recheck_at_stored_mv'], 1, True)} a year.")
        extra += [f"“Data center” appears {w['data_center_mentions']} times in its annual report (a measure of emphasis, not of how much of its sales come from AI)."]
        vr = w.get("valuation_reset") or {}
        if vr:
            extra.append(f"The price is {pc(vr['below_high'])} below its highest close of the past year (${vr['high_close_370d']:,.2f}).")
        if w.get("uw2"):
            u2, ck = w["uw2"], w["uw2_checks"]
            c1 = ck["C1_prepayments"]
            extra.append(f"<strong>Stress tests:</strong> spare cash could shrink {pc(-u2['S1_breakeven_yearly_change'], 1)} a year before you'd only get your money back. "
                         f"Starting from its three-year average cash ({m(u2['S2_mean3_usd_m'])} against {m(u2['owner_cash_used_usd_m'])} in the last 12 months), the shrinking case returns {pc(u2['S2_bear_return_from_mean3'], 1, True)} a year.")
            extra.append((f"Customer prepayments {'rose' if c1['change_usd_m'] >= 0 else 'fell'} " + m(abs(c1["change_usd_m"])) + f" in the year to {c1['to'][:7]}, equal to {pc(abs(c1['change_over_ttm_owner_cash']))} of its last-12-month spare cash.")
                         if isinstance(c1, dict) else "Customer prepayments: no current figure in its filings.")
            extra.append("Operating cash as a multiple of profit (profitable years only): " + ", ".join(f"{k[:4]} {x:.2f}×" for k, x in ck["C2_ocf_over_net_income"].items()) + ".")
        c = c.replace("<p class=\"q\">", "<ul>" + "".join(f"<li>{x}</li>" for x in extra) + "</ul>\n  <p class=\"q\">", 1)
        cards.append(c)
    # "What stands out": one line per lopsided company, every number from the stored files
    def standout(t):  # the same facts for every lopsided company, no cut-offs
        w = UW[t]; u2 = w["uw2"]; c1 = w["uw2_checks"]["C1_prepayments"]
        n = w["data_center_mentions"]
        bits = [f"shrinking case {pc(u2['uw1_bear_return_10y'], 1, True)} a year; from its three-year average {pc(u2['S2_bear_return_from_mean3'], 1, True)}",
                f"last-12-month spare cash {u2['S2_ttm_over_mean3']:.1f} times its three-year average",
                (f"customer prepayments {'rose' if c1['change_usd_m'] >= 0 else 'fell'} by an amount equal to {pc(abs(c1['change_over_ttm_owner_cash']))} of its spare cash" if isinstance(c1, dict)
                 else "customer prepayments not reported"),
                ("“data center” " + ("never appears" if n == 0 else "appears once" if n == 1 else f"appears {n} times") + " in its annual report")]
        return f"<li><strong>{html.escape(NAMES[t])}</strong> ({html.escape(w['group'])}): " + "; ".join(bits) + ".</li>"
    stand = "".join(standout(t) for t in lop)
    changed = [t for t in allt if (lab(SQ9[t], "strict"), lab(SQ9[t], "upkeep")) != (lab(SQ[t], "strict"), lab(SQ[t], "upkeep"))]
    tpl = (HERE.parent / "uw1" / "uw1_template.html").read_text()
    style = tpl[tpl.index("<style>"):tpl.index("</style>")] + "\n  tr.grp td{padding-top:18px;border-bottom:none}\n</style>"
    n_bad = len(allt) - len(ev)
    nm_bad = nm(sorted(BAD, key=lambda t: NAMES[t]))
    page = f'''<title>AI Blind Spots</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
{style}
<div class="wrap">
  <header>
    <div class="eyebrow">AI blind spots · research only, not advice</div>
    <h1>Who else AI spending reaches, after the reset</h1>
    <div class="meta"><span>Closing prices, 10 Nov 2026</span><span>{len(allt)} companies in {len(U['groups'])} groups</span><span>Earlier: <a href="https://claude.ai/artifact/XVFYv25pCMND28HnxSR3iL">AI stocks</a> · <a href="https://claude.ai/artifact/1Sc2iuLN9vxC9LCQS4jQD6">stress test</a></span></div>
  </header>
  <section class="answer" aria-label="The answer">
    <h2>The answer in brief</h2>
    <p>These are businesses that AI spending reaches indirectly: the gas, power gear, copper, fibre, storage, cooling, builders and materials behind the data centres. None was in our earlier AI list.</p>
    <p><strong>The reset is real.</strong> The typical company here is {pc(med)} below its highest close of the past year. Many peaked in late June 2026 and roughly halved since.</p>
    <p>At today's prices, <strong>{len(green)} of the {len(ev)}</strong> we could check ask only for ordinary growth. Of those, <strong>{len(lop)} look lopsided in your favour on price</strong>. <strong>{("Only one still makes money in both stress tests on up-to-date figures: " + nm(both)) if len(both) == 1 else ("None still makes money in both stress tests on up-to-date figures" if not both else str(len(both)) + " still make money in both stress tests on up-to-date figures: " + nm(both))}.</strong></p>
    {"".join(f"<p><strong>{html.escape(NAMES[t])} passed both tests, but only on figures for its fiscal year to {SQ[t]['fy0_end'][:7]}.</strong> The screen couldn't read its later quarterly reports. Checked separately on its latest 12 months, its spare cash is about {m(RC[t]['owner_cash_m_recheck'])}, not {m(RC[t]['owner_cash_m_stored'])}, and the 3%-shrinking case loses about {pc(-RC[t]['bear_recheck_at_stored_mv'])} a year. So it isn't a survivor on current numbers.</p>" for t in both_stale if t in RC)}
    <p>The other {len(lop) - len(both_all)} lose money when the test starts from their three-year average cash instead of the last 12 months.</p>
    <p>That's a list to research, not a buy list. We haven't checked who is putting real money behind them, or how much of each business really depends on AI.</p>
    <p class="note"><strong>Correction (13 Nov 2026): IES Holdings is not lopsided on price.</strong> IES split its stock 2-for-1 in August 2026, after its last quarterly report, and this page paired the post-split price with the pre-split share count. That halved its market value (about $3.5B shown against about $7.0B real). Corrected, it is about 33× its spare cash and is not lopsided: the shrinking case loses about 7% a year. The rest of this page is unchanged. Details: <a href="https://claude.ai/artifact/Jj1XFMVLDc2CPeepFz6fea">contractors page</a> (defect D24, now fixed in the screen).</p>
  </section>
  <section>
    <h2>All {len(allt)}, by group</h2>
    <div class="table-box"><table style="min-width:680px">
      <tr><th>Company</th><th class="r">Price</th><th class="r">From 1-year high</th><th>What today's price needs</th><th>Lopsided on price</th><th class="r">Stress: shrinking case / from 3-year average</th></tr>
      {"".join(rows)}
    </table></div>
    <p class="note">“What today's price needs” compares the growth implied by today's price with how often companies of its size have grown that fast. Green means growth most companies manage. “Lopsided on price” means that if spare cash shrinks 3% a year and the business ends up valued at 14× cash, you still make money, and in the best case at least 15% a year. It was only tested where the price needs ordinary growth. The stress column gives the yearly return in that shrinking case, then the same case starting from its three-year average cash. Green rows are lopsided. The groups are our guesses about how AI demand reaches each business; they're to be tested, not facts. {n_bad} companies couldn't be checked, including {nm_bad} (a data error in its share count); the reason is shown in each row.{(" <strong>Figures note:</strong> for " + nm(sorted(stale & set(ev), key=lambda t: NAMES[t])) + ", the screen uses the last full fiscal year, not the last 12 months, because it couldn't read every item in their latest quarterly report. Their results may be out of date in either direction.") if stale & set(ev) else ""}</p>
  </section>
  <section class="prose">
    <h2>The {len(lop)} lopsided on price, under stress</h2>
    <ul>{stand}</ul>
  </section>
  <section class="cards-list">
    <h2>The {len(cards)} whose price needs only ordinary growth</h2>
    {"".join(cards)}
  </section>
  <section class="prose">
    <h2>What this doesn't tell you yet</h2>
    <ul>
      <li><strong>How much of each business is AI.</strong> The groups are our guesses. The “data center” word count shows emphasis in each company's own report, not its share of sales.</li>
      <li><strong>Backing.</strong> Whether insiders, big customers and serious investors are putting real money in. Not researched.</li>
      <li><strong>Their own bear cases.</strong> The same shrinking case is used for every company. Commodity producers (gas, copper) and memory makers swing much harder than 3% a year.</li>
      <li><strong>An independent check.</strong> This pass hasn't been reviewed yet. One error has already turned up: {nm_bad}'s share count, now withheld. Earlier passes may contain the same kind of error and haven't been rechecked for it.</li>
      <li><strong>Price-date fix.</strong> Prices were first read as 9 November's close by mistake, and corrected to 10 November. {('Labels that changed with the correction: ' + nm(changed) + '.') if changed else ''}</li>
    </ul>
    <p class="note">Research only. Not a recommendation to buy, hold or sell.</p>
  </section>
  <footer>
    <div><strong>Sources:</strong> each company's SEC filings (XBRL data and its latest 10-K) · prices from Yahoo Finance (not an official exchange price) · growth history from <em>The Base Rate Book</em> (Credit Suisse, 2016).</div>
    <div><strong>Full record:</strong> <code>diagnostics/six_q/bs1/</code> on branch <code>research/six-question-pass</code> (draft pull request #62). The rules and the company list were fixed before any of this data was fetched.</div>
  </footer>
</div>'''
    Path(out_path).write_text(page)
    print("written", out_path, len(page), "green", len(green), "lop", lop, "both", both, "median reset", med, "changed", changed)


if __name__ == "__main__":
    main(sys.argv[1])
