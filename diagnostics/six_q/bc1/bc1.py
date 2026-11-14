"""BC-1: Adobe bear-case scorecard. Every quote is checked verbatim against the filing; the page is built only if all are found.

    python3 -I -B diagnostics/six_q/bc1/bc1.py OUT.html
"""

import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402
import textify  # noqa: E402

DOCS = {"release": "sec/filings/gd1/ADBE_ex991.htm", "10q": "sec/filings/dd1/ADBE_10q_2026-08-28.htm", "10k": "sec/filings/uw1/ADBE_10k.htm"}
DOCNAME = {"release": "Q3 FY2026 results release (10 Sep 2026)", "10q": "10-Q, quarter to 28 Aug 2026", "10k": "10-K, fiscal 2025"}
SCORES = {"Strong": "The counterargument is backed by current numbers that directly measure the bear's claim, pointing against it.",
          "Moderate": "Backed by numbers, but indirectly, or with something that muddies the reading.",
          "Weak": "Rests on management claims, or the numbers partly support the bear.",
          "Unresolved": "Adobe doesn't disclose what would settle it."}
CASES = [
 {"bear": "AI makes Adobe's acrobat-and-PDF business a commodity: chatbots can read, summarise and edit documents.",
  "rebut": "The customer group that buys Acrobat is Adobe's fastest-growing, and Adobe credits Acrobat for it.",
  "quotes": [("release", "Business Professionals & Consumers subscription revenue was $1.91 billion, which represents 16% year-over-year growth"),
             ("10q", "Increases in subscription revenue for the Business Professionals & Consumers customer group were driven by strength in Acrobat.")],
  "score": "Strong", "why": "Directly measured, growing faster than the company as a whole. The group also includes consumer products, so it isn't Acrobat alone.",
  "falsify": "Business Professionals & Consumers subscription growth falls below 5% a year."},
 {"bear": "Generative AI makes creative tools unnecessary: people generate the image or video instead of editing it.",
  "rebut": "Subscription revenue from creative and marketing professionals is still growing in double digits, and total recurring revenue grew 11%.",
  "quotes": [("release", "Creative & Marketing Professionals subscription revenue was $4.65 billion, which represents 13% year-over-year growth"),
             ("10q", "Total Adobe ARR grew to $27.50 billion at the end of the third quarter of fiscal 2026, representing 11.2% year-over-year growth")],
  "score": "Moderate", "why": "The numbers point against the bear today. But subscriptions lag behaviour, since people cancel slowly, and this group also contains marketing software and the Semrush acquisition, so creative demand alone isn't separated.",
  "falsify": "Creative & Marketing Professionals subscription growth falls below 5%, or Adobe stops reporting it."},
 {"bear": "AI coding lets rivals build cheap clones, forcing Adobe to cut prices.",
  "rebut": "Revenue growth has picked up from about 10.5% a year to 12.9%, and gross margin is still about 89%. There's no sign of price cuts yet.",
  "quotes": [("10q", "Total revenue of $6.76 billion during the three months ended August 28, 2026 increased by $772 million, or 13%, compared to the year-ago period."),
             ("10k", "limited barriers to entry, short product lifecycles, customer price sensitivity")],
  "score": "Moderate", "why": "Growth is up (12.0% in the quarter to February, before Semrush, so not only the acquisition), but Adobe doesn't disclose price per seat, so price increases could be hiding seat losses. Its own annual report admits 'limited barriers to entry'.",
  "falsify": "Revenue growth below 5% for two quarters, or gross margin down 3+ points (tracker S1 and S4)."},
 {"bear": "AI makes each designer far more productive, so customers need fewer paid seats.",
  "rebut": "Adobe reports 1 billion monthly active users across its products.",
  "quotes": [("release", "Achieves major milestone of 1 billion monthly active users (MAU) across creativity and productivity solutions")],
  "score": "Unresolved", "why": "Active users include free users. Adobe doesn't disclose paid seats or revenue per seat, so this bear can't be measured from the filings.",
  "falsify": "No direct measure. Indirectly: subscription growth slowing while active users keep rising."},
 {"bear": "Running AI is expensive, so Adobe's margins will shrink.",
  "rebut": "Adobe still guides to a non-GAAP operating margin of about 44–45%.",
  "quotes": [("10q", "Hosting services and data center costs | 22 | %"),
             ("release", "Targets assume non-GAAP operating margin of ~44.0%")],
  "score": "Weak", "why": "The bear is partly right already. Cost of subscription revenue rose 24% while subscription revenue rose 14%, mostly from hosting and data-centre costs. Gross margin slipped about 0.6 points (88.7% against 89.3%) and has fallen three quarters in a row. Small so far, but moving the bear's way.",
  "falsify": "Gross margin down 3+ points from a year earlier (tracker S4)."},
 {"bear": "Adobe's AI products are a cost, not a source of revenue.",
  "rebut": "Adobe says its AI-first recurring revenue more than doubled.",
  "quotes": [("release", "Adobe AI-first ARR grew more than 150% year over year")],
  "score": "Weak", "why": "A growth rate with no base: Adobe doesn't say how large AI-first recurring revenue is, so 150% could be a small number.",
  "falsify": "Adobe never discloses the size of AI-first recurring revenue, or it stays a small share."},
 {"bear": "Growth is being bought: the Semrush acquisition and buybacks flatter the numbers.",
  "rebut": "Even before per-share effects, owner cash grew about 11% over the year, and recurring revenue grew 11%.",
  "quotes": [("10q", "we completed the acquisition of Semrush Holdings, Inc. (“Semrush”), a publicly held brand visibility platform company, for $1.87 billion, primarily in cash consideration."),
             ("10q", "driven by strength in Creative Cloud flagship apps, Acrobat, and Adobe Experience Manager and agentic web apps, including the contribution from Semrush.")],
  "score": "Moderate", "why": "Semrush is included in the 11.2% recurring-revenue growth, and Adobe doesn't separate it out. Buybacks lift per-share figures (shares −6.7% a year). Total owner cash still grew roughly 11% (owner cash per share +18.6%, adjusted for the lower share count).",
  "falsify": "Adobe discloses growth without Semrush below 8%, or total owner cash stops growing."},
 {"bear": "Contracted future revenue is slowing: a warning that customers are committing less.",
  "rebut": "Recurring revenue is still growing 11%; contracted revenue can move with the timing of big multi-year deals.",
  "quotes": [("10k", "Remaining performance obligations of $22.52 billion as of November 28, 2025 increased by 13% from $19.96 billion as of November 29, 2024.")],
  "score": "Weak", "why": "Our own tracker shows contracted future revenue growth slowing from about 13% to 8.4% in the latest quarter. The timing explanation is possible, but nothing in the filings confirms it.",
  "falsify": "Contracted future revenue growth below 0 (tracker S2; it triggers your sell-rule condition if it lasts two quarters)."},
 {"bear": "It's a value trap: cheap stocks stay cheap.",
  "rebut": "The return doesn't need the price multiple to recover. Owner cash is about 8.9% of today's share price each year ($21.54 a share against $243.08). With owner cash per share merely flat for ten years and a sale at 12×, our calculator gives about +9.3% a year.",
  "quotes": [("release", "Total Adobe Annualized Recurring Revenue (“ARR”) exiting the quarter was $27.50 billion.")],
  "score": "Strong", "why": "This is arithmetic on current cash flow (our calculator), not a forecast. It holds only as long as owner cash doesn't shrink, which is the point of the other eight cases.",
  "falsify": "Owner cash per share falls for two quarters in a row (tracker S3; your sell-rule condition)."},
]


def text(doc):
    return re.sub(r"\s+", " ", textify.render(s1.load_verified("data/six_q/raw/" + DOCS[doc])))


def main(out):
    T = {k: text(k) for k in DOCS}
    missing = [(c["bear"][:30], q[1][:50]) for c in CASES for q in c["quotes"] if q[1] not in T[q[0]]]
    if missing:
        sys.exit(f"quotes not found verbatim: {missing}")
    tally = {k: sum(1 for c in CASES if c["score"] == k) for k in SCORES}
    (HERE / "bc1_output.json").write_text(json.dumps({"cases": CASES, "tally": tally, "verbatim": "all found"}, indent=1, ensure_ascii=False) + "\n")
    cls = {"Strong": "good", "Moderate": "mid", "Weak": "bad", "Unresolved": "na"}
    rows = "".join(f"<tr><td>{html.escape(c['bear'])}</td><td><span class='chip {cls[c['score']]}'>{c['score']}</span></td><td>{html.escape(c['falsify'])}</td></tr>" for c in CASES)
    cards = "".join(
        f"<article class='card'><div class='top'><span class='chip {cls[c['score']]}'>{c['score']}</span></div>"
        f"<h3>Bear: {html.escape(c['bear'])}</h3><p><strong>Counterargument:</strong> {html.escape(c['rebut'])}</p>"
        f"<ul class='quotes'>{''.join(f'<li>“{html.escape(q)}” <span class=src>{DOCNAME[d]}</span></li>' for d, q in c['quotes'])}</ul>"
        f"<p><strong>Why this score:</strong> {html.escape(c['why'])}</p><p class='fals'><strong>What would prove the counterargument wrong:</strong> {html.escape(c['falsify'])}</p></article>"
        for c in CASES)
    page = f'''<title>Adobe Bear Case Scorecard</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,700&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>
/* Layout: a scorecard. Tally first, then the full table, then one card per bear case with its evidence. */
:root {{ --bg:#eef1f4; --panel:#fff; --ink:#15202b; --muted:#5a6776; --line:#d6dce3; --good:#2d7a4c; --good-soft:#e1f1e7; --mid:#8a6100; --mid-soft:#f6ecd2; --bad:#b2452c; --bad-soft:#f7e4de; --na:#4f5a8a; --na-soft:#e6e8f3;
  --f-d:"Bricolage Grotesque","Segoe UI",system-ui,sans-serif; --f-b:"IBM Plex Sans","Segoe UI",system-ui,sans-serif; --f-m:"IBM Plex Mono",ui-monospace,Menlo,monospace; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#0f151c; --panel:#161e27; --ink:#e5ebf1; --muted:#98a6b5; --line:#2a3542; --good:#78c79a; --good-soft:#17301f; --mid:#e2bb5c; --mid-soft:#33290f; --bad:#f09a83; --bad-soft:#3a211b; --na:#a9b2e6; --na-soft:#22253a; color-scheme:dark; }} }}
:root[data-theme="dark"] {{ --bg:#0f151c; --panel:#161e27; --ink:#e5ebf1; --muted:#98a6b5; --line:#2a3542; --good:#78c79a; --good-soft:#17301f; --mid:#e2bb5c; --mid-soft:#33290f; --bad:#f09a83; --bad-soft:#3a211b; --na:#a9b2e6; --na-soft:#22253a; color-scheme:dark; }}
* {{ box-sizing:border-box }} body {{ background:var(--bg); color:var(--ink); font-family:var(--f-b); font-size:16px; line-height:1.55; margin:0 }}
.wrap {{ max-width:1060px; margin:0 auto; padding-block:32px 64px; padding-left:max(16px, env(safe-area-inset-left, 0px)); padding-right:max(16px, env(safe-area-inset-right, 0px)); display:grid; gap:26px }}
h1,h2,h3 {{ font-family:var(--f-d); text-wrap:balance; margin:0; line-height:1.2 }} h1 {{ font-size:clamp(28px,4.4vw,42px) }} h2 {{ font-size:22px }} h3 {{ font-size:17px; font-weight:600 }}
p {{ margin:0; max-width:70ch }} .eyebrow {{ font-family:var(--f-m); font-size:12px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted) }}
.tally {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:12px }}
.tile {{ background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:14px }} .tile .n {{ font-family:var(--f-d); font-size:34px; font-weight:700 }} .tile p {{ font-size:13px; color:var(--muted) }}
.chip {{ font-family:var(--f-m); font-size:12px; padding:3px 9px; border-radius:999px; white-space:nowrap }}
.chip.good {{ background:var(--good-soft); color:var(--good) }} .chip.mid {{ background:var(--mid-soft); color:var(--mid) }} .chip.bad {{ background:var(--bad-soft); color:var(--bad) }} .chip.na {{ background:var(--na-soft); color:var(--na) }}
.table-box {{ overflow-x:auto; background:var(--panel); border:1px solid var(--line); border-radius:12px }}
table {{ border-collapse:collapse; width:100%; min-width:680px }} th,td {{ text-align:left; padding:10px 14px; border-bottom:1px solid var(--line); vertical-align:top; font-size:14px }} th {{ font-size:12px; color:var(--muted); font-weight:500 }}
.cards {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(320px,1fr)); gap:14px }}
.card {{ background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:18px; display:grid; gap:10px; align-content:start; min-width:0 }}
.quotes {{ margin:0; padding-left:18px; display:grid; gap:6px; font-size:14px }} .src {{ display:block; font-family:var(--f-m); font-size:11px; color:var(--muted) }}
.fals {{ border-top:1px dashed var(--line); padding-top:8px; font-size:14px }}
.note {{ font-size:13px; color:var(--muted) }}
</style>
<div class="wrap">
  <header style="display:grid;gap:10px"><div class="eyebrow">Adobe · arguing with the bears, using its own filings · research only</div>
  <h1>Which Adobe bear cases can we actually rebut?</h1>
  <p>Nine common bear cases, each with the strongest counterargument we can make, tested against Adobe's latest filings. Every quote is checked word for word. The score says how well the evidence supports the counterargument, not how persuasive it sounds.</p></header>
  <section class="tally">{"".join(f"<div class='tile'><span class='chip {cls[k]}'>{k}</span><div class='n'>{v}</div><p>{html.escape(SCORES[k])}</p></div>" for k, v in tally.items())}</section>
  <section style="display:grid;gap:10px"><h2>The result</h2>
    <p><strong>Only {tally['Strong']} of {len(CASES)} counterarguments are strong.</strong> Adobe's Acrobat business is growing fastest, which answers the "chatbots will commoditise PDFs" fear. And the return arithmetic doesn't need the price to recover, only for owner cash to hold.</p>
    <p><strong>The weak spots are where the bears are partly right already.</strong> AI computing costs are rising faster than revenue, contracted future revenue growth has slowed from 13% to 8%, and Adobe's "AI revenue up 150%" has no disclosed size.</p>
    <p><strong>The biggest bear, AI replacing the need for creative tools, is countered only moderately:</strong> creative subscriptions are still up 13%, but subscriptions react slowly. One question, fewer paid seats per customer, can't be measured from the filings at all.</p>
    <p><strong>Net:</strong> the evidence today favours "AI hasn't hurt Adobe yet". It cannot yet show "AI won't hurt Adobe". The counterarguments are strongest about the present and weakest about the future, and that gap is exactly what the price is discounting.</p></section>
  <section><div class="table-box"><table><tr><th>Bear case</th><th>Counterargument's score</th><th>What would prove the counterargument wrong</th></tr>{rows}</table></div></section>
  <section class="cards">{cards}</section>
  <section class="note"><p><strong>How the scores are set:</strong> Strong means current reported numbers directly measure the bear's claim and point against it. Moderate means numbers support the counterargument but indirectly or with a confounding factor. Weak means it rests on management claims, or the numbers partly support the bear. Unresolved means Adobe doesn't disclose what would settle it. The scores are our judgment applied to verified quotes. Three of the "what would prove it wrong" tests are already in your <a href="https://claude.ai/artifact/Uzy5c7L7h2UJ9Nv7tX3Yrw">Adobe tracker</a>.</p>
  <p>Research only. Not a recommendation to buy, hold or sell.</p></section>
</div>'''
    Path(out).write_text(page)
    print("written", out, "tally", tally)


if __name__ == "__main__":
    main(sys.argv[1])
