"""AR-1 (AR1_PLAN.md): Agility Robotics path-B record. Every quote is checked verbatim (whitespace normalised) against the filing text;
the outputs are written only if all are found.

    python3 -I -B diagnostics/six_q/ar1/ar1.py OUT.html
"""

import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ.parent / "net_pilot"), str(SQ / "uwb")]
import sixq as s1  # noqa: E402
import textify  # noqa: E402

R = "data/six_q/raw/sec/filings/ar1/"
DOCS = {"fin": "AGLT_8ka_ea031195901ex99-3.htm", "mda": "AGLT_8ka_ea031195901ex99-4.htm", "pf": "AGLT_8ka_ea031195901ex99-5.htm",
        "close": "AGLT_8k_close.htm", "proxy": "AGLT_424b3.htm", "resale": "AGLT_s1b.htm", "pipe": "AGLT_s1a.htm"}
NAMES = {"fin": "Agility financial statements to 30 Sep 2026 (8-K/A ex. 99.3)", "mda": "Agility MD&A to 30 Sep 2026 (8-K/A ex. 99.4)",
         "pf": "Pro forma combined financials (8-K/A ex. 99.5)", "close": "Closing 8-K, 6 Nov 2026", "proxy": "Merger proxy/prospectus (424B3, 13 Oct 2026)",
         "resale": "Resale S-1, 10 Nov 2026", "pipe": "PIPE resale S-1, 10 Nov 2026"}
Q = {  # key: (doc, verbatim text)
 "revenue": ("mda", "| Total Net Sales | | 361 | | 1,739"),
 "net_loss": ("mda", "During the nine months ended September 30, 2026, we incurred a net loss of $458.7 million."),
 "ocf": ("mda", "Net cash used in operating activities amounted to $131.6 million for the nine months ended September 30, 2026 compared to $70.4 million for the nine months ended September 30, 2025."),
 "capex": ("fin", "Purchase of property and equipment | | (6,752,095"),
 "sbc": ("fin", "Stock compensation expense | | 314,822,706"),
 "sbc_why": ("mda", "approximately $139.2 million of increased stock-based compensation expense tied to increased valuation of the previously liability classified awards"),
 "cash": ("mda", "As of September 30, 2026, we had cash and cash equivalents of $64.9 million"),
 "proceeds": ("mda", "The transaction generated approximately $334.1 million of net cash proceeds, excluding the $100.0 million of SAFE proceeds received during July 2026."),
 "pf_cash": ("pf", "| 332,883 | A | $ | 397,993"),
 "going_concern": ("mda", "management concluded that the substantial doubt previously identified regarding our ability to continue as a going concern has been alleviated"),
 "rpo": ("fin", "the Company had remaining performance obligations of $444,832 and $293,533, respectively"),
 "investor_sales": ("fin", "net sales on the unaudited condensed statements of operations related to this investor were $0 and $1,050,000, respectively"),
 "cust_warrants": ("fin", "the Company will issue 453 Common Stock purchase warrants per robot sourced, should the customer source a minimum of 1,000 robots"),
 "no_deploy": ("fin", "no robots had been deployed under this arrangement"),
 "shares": ("close", "there were 242,089,880 shares of Common Stock issued and outstanding immediately following the Closing"),
 "options": ("close", "the Exchanged Options and the Legacy Agility restricted stock units assumed by the Company cover, in the aggregate, approximately 61,014,692 shares of Common Stock"),
 "warrants": ("close", "4,212,500 Warrants outstanding"),
 "strike": ("close", "Each whole Warrant entitles the holder to purchase one share of Common Stock at an initial exercise price of $11.50 per share"),
 "redeemed": ("close", "approximately $10.287364 per share, or approximately $261.8 million in the aggregate"),
 "pipe": ("close", "an aggregate of 20,102,500 shares (the “PIPE Shares”) of Common Stock at a purchase price of $10.00 per share"),
 "deal_value": ("close", "was based on an equity value of $2,500,000,000"),
 "resale": ("resale", "Up to 160,810,584 Shares of Common Stock"),
 "resale_pipe": ("pipe", "Up to 20,102,500 Shares of Common Stock"),
 "lockup": ("resale", "have agreed not to transfer their respective shares until the earlier of (a) 180 days following the date of Closing"),
 "lockup12": ("resale", "equals or exceeds $12.00 per share during any 15 trading days within the 180-day period following the date of Closing"),
 "customers": ("proxy", "Schaeffler, GXO, Toyota Motor Manufacturing Canada and Mercado Libre, with additional deployments underway."),
 "schaeffler": ("proxy", "Schaeffler has committed to scaling its use of Digit 5, moving from pilot to full-scale integration across its manufacturing footprint."),
 "orders": ("proxy", "relates to 1,000 Digit 5 robots with three-year term RaaS contract"),
 "fee": ("proxy", "A deployed robot will generate a recurring monthly fee of $8,500"),
 "bom": ("proxy", "The cost to build a robot will be approximately $150,000 at commercial launch."),
 "schedule": ("proxy", "up to approximately 25,000 Digit 5 robots shipped in 2035"),
}
PRICE, PRICE_DAY = 7.36, "2026-11-13"  # AGLT close, data/six_q/raw/prices/ar1/AGLT.json (fetched 2026-11-14, a Saturday)
COMPARE = ["CGNX", "TER", "ZBRA", "ROK", "ISRG"]


def norm(t):
    return re.sub(r"\s+", " ", t)


def main(out):
    T = {k: norm(textify.render(s1.load_verified(R + v))) for k, v in DOCS.items()}
    miss = [k for k, (d, q) in Q.items() if norm(q) not in T[d]]
    if miss:
        sys.exit(f"not found verbatim: {miss}")
    ch = json.loads(s1.load_verified("data/six_q/raw/prices/ar1/AGLT.json"))["chart"]["result"][0]
    closes = [c for c in ch["indicators"]["quote"][0]["close"] if c]
    assert abs(closes[-1] - PRICE) < 0.005, closes[-1]
    sh, opt = 242_089_880, 61_014_692
    mv_b, mv_fd = sh * PRICE / 1e6, (sh + opt) * PRICE / 1e6  # warrants at $11.50 are out of the money: 0 by the treasury method
    ocf, capex, sbc = -131.640092, 6.752095, 314.822706
    burn9 = -ocf + capex
    owner9 = ocf - capex - sbc
    cash = 397.993
    runway = cash / (burn9 * 12 / 9) * 12
    need = {k: v * 1.1 ** 10 / 20 for k, v in (("basic", mv_b), ("fd", mv_fd))}
    grid = {m: need["fd"] / m for m in (0.10, 0.15, 0.20)}
    robots = {m: grid[m] / (8500 * 12 / 1e6) for m in grid}
    comp = []
    for t in COMPARE:
        r = json.loads((SQ / "uwb" / "runs" / f"{t}_2026-11-13.json").read_text())["price_requires"]
        comp.append((t, r["ttm_revenue_usd_m"], r["owner_cash_margin_ttm"]))
    resale = (160_810_584 + 20_102_500) / sh
    o = {"plan": "AR1_PLAN.md", "influence": "SHADOW_ONLY", "price": PRICE, "price_day": PRICE_DAY, "shares_basic": sh, "options_rsus": opt,
         "mv_basic_usd_m": mv_b, "mv_fd_usd_m": mv_fd, "revenue_9m_usd_m": 0.361, "owner_cash_9m_usd_m": owner9, "cash_burn_9m_usd_m": burn9,
         "cash_pro_forma_usd_m": cash, "runway_months_at_9m_rate": runway, "owner_cash_needed_y10_usd_m": need,
         "revenue_needed_y10_usd_m_by_margin": grid, "robots_implied_at_mgmt_fee": robots, "comparators": comp, "resale_share_of_outstanding": resale,
         "deal_price": 10.287364, "change_since_deal_price": PRICE / 10.287364 - 1, "high_close": max(closes), "verdict": "Can't be priced on today's cash; not lopsided",
         "quotes": {k: {"doc": NAMES[d], "text": q} for k, (d, q) in Q.items()}, "verbatim": "all found"}
    (HERE / "ar1_output.json").write_text(json.dumps(o, indent=1, ensure_ascii=False) + "\n")
    page(out, o)
    print(json.dumps({k: v for k, v in o.items() if k != "quotes"}, indent=1, default=str))


def qt(k):
    d, q = Q[k]
    return f"<blockquote>“{html.escape(q.strip('| '))}”<cite>{html.escape(NAMES[d])}</cite></blockquote>"


def page(out, o):
    f = lambda x: f"${x/1000:,.2f}B" if x >= 1000 else f"${x:,.0f}M"
    g = o["revenue_needed_y10_usd_m_by_margin"]
    rb = o["robots_implied_at_mgmt_fee"]
    comp = "".join(f"<tr><td>{t}</td><td>{f(rv)}</td><td>{m*100:.0f}%</td></tr>" for t, rv, m in o["comparators"])
    grid = "".join(f"<tr><td>{int(m*100)}%</td><td>{f(g[m])}</td><td>{rb[m]:,.0f}</td></tr>" for m in g)
    body = f'''<title>Agility Robotics Underwriting</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,700&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>
:root {{ --bg:#f1f0ec; --panel:#fff; --ink:#1b1d1f; --muted:#5f6368; --line:#dad8d1; --accent:#b4531f; --accent-soft:#f6e3d6; --good:#2d7a4c; --bad:#b2452c;
  --f-d:"Bricolage Grotesque","Segoe UI",system-ui,sans-serif; --f-b:"IBM Plex Sans","Segoe UI",system-ui,sans-serif; --f-m:"IBM Plex Mono",ui-monospace,Menlo,monospace; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#121314; --panel:#1b1d1f; --ink:#e8e6e1; --muted:#a1a29e; --line:#33352f; --accent:#f0915a; --accent-soft:#3a2517; --good:#78c79a; --bad:#f09a83; color-scheme:dark; }} }}
:root[data-theme="dark"] {{ --bg:#121314; --panel:#1b1d1f; --ink:#e8e6e1; --muted:#a1a29e; --line:#33352f; --accent:#f0915a; --accent-soft:#3a2517; --good:#78c79a; --bad:#f09a83; color-scheme:dark; }}
* {{ box-sizing:border-box }} body {{ background:var(--bg); color:var(--ink); font-family:var(--f-b); font-size:16px; line-height:1.55; margin:0 }}
.wrap {{ max-width:1000px; margin:0 auto; padding-block:32px 64px; padding-left:max(16px, env(safe-area-inset-left, 0px)); padding-right:max(16px, env(safe-area-inset-right, 0px)); display:grid; gap:28px }}
h1,h2 {{ font-family:var(--f-d); text-wrap:balance; margin:0; line-height:1.2 }} h1 {{ font-size:clamp(28px,4.4vw,42px) }} h2 {{ font-size:22px }}
p {{ margin:0; max-width:70ch }} section {{ display:grid; gap:12px }} .eyebrow {{ font-family:var(--f-m); font-size:12px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted) }}
.verdict {{ background:var(--accent-soft); border-left:4px solid var(--accent); padding:14px 16px; border-radius:8px; font-weight:500 }}
.tiles {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:12px }}
.tile {{ background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:14px; min-width:0 }} .tile .n {{ font-family:var(--f-d); font-size:28px; font-weight:700 }} .tile p {{ font-size:13px; color:var(--muted) }}
.box {{ overflow-x:auto; background:var(--panel); border:1px solid var(--line); border-radius:12px }}
table {{ border-collapse:collapse; width:100%; min-width:460px }} th,td {{ text-align:left; padding:9px 14px; border-bottom:1px solid var(--line); font-size:14px; vertical-align:top }} th {{ font-size:12px; color:var(--muted); font-weight:500 }}
blockquote {{ margin:0; padding:8px 12px; border-left:3px solid var(--line); font-size:14px }} cite {{ display:block; font-family:var(--f-m); font-size:11px; color:var(--muted); font-style:normal }}
.quotes {{ display:grid; gap:8px }} .note {{ font-size:13px; color:var(--muted) }}
</style>
<div class="wrap">
<header style="display:grid;gap:10px"><div class="eyebrow">Agility Robotics (AGLT) · listed via SPAC merger, 4 Nov 2026 · research only</div>
<h1>Agility Robotics: priced for its own plan to work</h1>
<p>Agility makes Digit, a humanoid warehouse and factory robot. It listed by merging with a blank-cheque company (Churchill Capital Corp XI), so our usual tool would have read the shell company's numbers. We used a separate method set for an early company, frozen before any Agility figures were read.</p></header>
<div class="verdict">Can't be priced on today's cash, and not lopsided. At ${o["price"]:.2f} the fully diluted market value is about {f(o["mv_fd_usd_m"])}. That needs roughly 14,000–28,000 robots in paid service in ten years, at margins like Cognex's or Rockwell's. Management's own illustrative plan goes up to about 25,000 robots shipped in 2035. The price pays for the plan; it doesn't discount the risk that the plan fails.</div>
<section class="tiles">
<div class="tile"><div class="n">$0.36M</div><p>Revenue, nine months to Sept 2026 (down 79% from $1.74M)</p></div>
<div class="tile"><div class="n">−{f(-o["owner_cash_9m_usd_m"])}</div><p>Owner cash, nine months (cash used −$131.6M, capex −$6.8M, stock pay −$314.8M)</p></div>
<div class="tile"><div class="n">{o["runway_months_at_9m_rate"]:.0f} months</div><p>Cash runway: ${o["cash_pro_forma_usd_m"]:.0f}M pro forma cash ÷ this year's burn rate ({f(o["cash_burn_9m_usd_m"]*12/9)}/yr). Burn nearly doubled from last year</p></div>
<div class="tile"><div class="n">{o["resale_share_of_outstanding"]*100:.0f}%</div><p>Of shares outstanding registered for resale; lock-up ends by early May 2027 at the latest</p></div>
</section>
<section><h2>What today's price requires</h2>
<p>For a 10% yearly return over ten years, valuing Agility at 20× owner cash in year 10, it needs about {f(o["owner_cash_needed_y10_usd_m"]["fd"])} of owner cash a year by then. That ignores the extra shares it will probably have to sell before then, which would raise the bar. Revenue needed in year 10:</p>
<div class="box"><table><tr><th>Owner-cash margin in year 10</th><th>Revenue needed</th><th>Robots in paid service, at management's $8,500/month fee</th></tr>{grid}</table></div>
<p>For scale, the robotics and automation companies we've already underwritten, as they are today:</p>
<div class="box"><table><tr><th>Company</th><th>Revenue (last 12 months)</th><th>Owner-cash margin</th></tr>{comp}</table></div>
<p>So Agility has to go from about $0.5M of revenue a year to roughly Cognex's size or bigger, with similar margins, in ten years. That's about 3,000 to 6,000 times today's revenue.</p></section>
<section><h2>What the evidence of demand actually is</h2>
<p>Named customers are not proof of demand on their own; what counts is binding commitments. Here's what's binding versus what's stated:</p>
<div class="quotes">{qt("rpo")}{qt("orders")}{qt("cust_warrants")}{qt("no_deploy")}{qt("investor_sales")}{qt("customers")}{qt("schaeffler")}</div>
<p><strong>Reading:</strong> contracted future revenue is $0.44M. The 1,000-robot order is real but conditional: it depends on milestones and features, the customer gets warrants as it deploys, and no robots had been deployed under it. Agility's 2025 revenue leaned on robot sales to one of its own investors, which fell to $0 this year. "Schaeffler has committed to scaling" is management's description, not a disclosed contract value.</p></section>
<section><h2>Merger terms and the share overhang</h2>
<div class="quotes">{qt("deal_value")}{qt("redeemed")}{qt("pipe")}{qt("shares")}{qt("options")}{qt("strike")}{qt("resale")}{qt("lockup")}{qt("lockup12")}</div>
<p><strong>Reading:</strong> the deal priced shares at about $10.29. The stock closed at ${o["price"]:.2f} on {o["price_day"]} ({o["change_since_deal_price"]*100:+.0f}%), after peaking at ${o["high_close"]:.2f} in July. Most SPAC shareholders took their cash back ($261.8M redeemed). 61M option and RSU shares sit on top of 242M outstanding, and about three-quarters of the outstanding shares are registered for resale once the lock-up ends.</p></section>
<section><h2>Money and burn</h2>
<div class="quotes">{qt("net_loss")}{qt("ocf")}{qt("sbc_why")}{qt("proceeds")}{qt("going_concern")}</div>
<p><strong>Reading:</strong> most of the $458.7M loss is a one-off stock-pay revaluation, so the cash figure is the one to watch: $138M used in nine months, against $71M a year earlier. About $398M of pro forma cash covers about two years at this rate, less if Digit 5 manufacturing pushes spending up. Raising more money (and so diluting existing holders) inside that window is likely.</p></section>
<section><h2>Management's plan (claims, not used as inputs)</h2>
<div class="quotes">{qt("fee")}{qt("bom")}{qt("schedule")}</div>
<p>Build cost is about $150,000 per robot at launch, against a subscription of about $102,000 a year. The plan only works at volume, and Agility targets a $30,000 build cost at 10,000 robots a year. None of these figures has been reviewed by auditors, and the proxy says so.</p></section>
<section class="note"><p><strong>Method:</strong> AR-1 plan, frozen before any Agility figures were read: path B (a manual record with every quote checked word for word), a fully diluted market value (all 61.0M options and RSUs counted, ignoring exercise prices, so an upper bound; $11.50 warrants are out of the money and count as zero), what the price requires, cash runway and resale overhang. Days of trading history only. This project has measured no base rate for SPAC-merger returns, so none is claimed. Earlier work found no screen edge (BT-1, AN-2). Research only, not a recommendation to buy, hold or sell.</p></section>
</div>'''
    Path(out).write_text(body)


if __name__ == "__main__":
    main(sys.argv[1])
