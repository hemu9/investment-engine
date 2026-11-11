"""Build the owner-facing SQ-3 AI page (HTML) from sixq3_output.json. Every table cell comes from that file.
Narrative paragraphs are passed in from narrative.json (written after reading the results, labelled as such).

    python3 -I diagnostics/six_q/ai_page.py OUT.html
"""

import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAMES = {
    "NVDA": "Nvidia", "AVGO": "Broadcom", "MU": "Micron", "AMAT": "Applied Materials", "LRCX": "Lam Research", "KLAC": "KLA",
    "MPWR": "Monolithic Power", "ANET": "Arista Networks", "APH": "Amphenol", "CDNS": "Cadence", "SNPS": "Synopsys",
    "GOOGL": "Alphabet", "AMZN": "Amazon", "META": "Meta", "PLTR": "Palantir", "NOW": "ServiceNow", "SNOW": "Snowflake",
    "DDOG": "Datadog", "MDB": "MongoDB", "NET": "Cloudflare", "ESTC": "Elastic", "IOT": "Samsara", "APP": "AppLovin",
    "CRWD": "CrowdStrike", "PANW": "Palo Alto Networks", "ZS": "Zscaler", "FTNT": "Fortinet", "ADBE": "Adobe", "INTU": "Intuit",
    "ADSK": "Autodesk", "PTC": "PTC", "DT": "Dynatrace", "TEAM": "Atlassian", "WDAY": "Workday", "HUBS": "HubSpot",
    "GDDY": "GoDaddy", "TTD": "The Trade Desk", "DUOL": "Duolingo", "RDDT": "Reddit", "UBER": "Uber", "SHOP": "Shopify",
    "FIX": "Comfort Systems", "HUBB": "Hubbell", "AMD": "AMD", "MRVL": "Marvell", "QCOM": "Qualcomm", "INTC": "Intel",
    "SMCI": "Super Micro", "DELL": "Dell", "HPE": "Hewlett Packard Enterprise", "CRWV": "CoreWeave", "ORCL": "Oracle",
    "IBM": "IBM", "CSCO": "Cisco", "CIEN": "Ciena", "COHR": "Coherent", "LITE": "Lumentum", "JBL": "Jabil", "AMRC": "Ameresco",
    "CEG": "Constellation Energy", "VST": "Vistra", "NRG": "NRG Energy", "TLN": "Talen Energy", "GEV": "GE Vernova",
    "ETN": "Eaton", "VRT": "Vertiv", "PWR": "Quanta Services", "EME": "EMCOR", "MTZ": "MasTec", "STRL": "Sterling Infrastructure",
    "POWL": "Powell Industries", "NVT": "nVent", "MOD": "Modine", "TT": "Trane", "BE": "Bloom Energy", "OKLO": "Oklo",
    "SMR": "NuScale", "NEE": "NextEra Energy",
}
TONE = {
    "Price needs common growth": ("Common", "ok"), "Price needs above-average growth": ("Above average", "warn"),
    "Price needs rare growth": ("Rare", "neg"), "Price needs exceptional growth": ("Exceptional", "neg"),
    "Can't be priced on today's cash": ("No spare cash yet", "na"),
    "Beats 10% if it does well": ("Beats 10%", "ok"), "Index-like if it does well": ("Index-like", "warn"),
    "Below index if it does well": ("Below index", "neg"),
    "Growing": ("Growing", "ok"), "Diluting": ("Diluting", "warn"), "Shrinking": ("Shrinking", "warn"),
    "Negative": ("Negative", "neg"), "Insufficient history": ("Too new to tell", "na"),
    "Net cash": ("Net cash", "ok"), "Manageable debt": ("Manageable", "ok"), "Heavy debt": ("Heavy", "warn"),
    "Cash cushion, no cash generation": ("Cash, no profit", "warn"), "Debt and no cash generation": ("Debt, no profit", "neg"),
    "Unknown": ("Unknown", "na"),
}
AMRC_URL = "https://claude.ai/artifact/6DjGgXWnMhJiJwUrPhP31U"


def pill(label, extra=""):
    t, tone = TONE.get(label, (label, "na"))
    return f'<span class="pill {tone}">{html.escape(t)}{extra}</span>'


def pct(x):
    return "" if x is None else f" {x * 100:.1f}%"


def row(t, r):
    name = f'<td><strong>{html.escape(NAMES.get(t, t))}</strong> <span class="tk">{t}</span></td>'
    if r["status"] != "included":
        why = r["status"].split(": ", 1)[-1]
        if t == "AMRC":
            why = f'Its 2025 annual report has no machine-readable data. <a href="{AMRC_URL}">See the separate Ameresco page</a>'
        elif "missing FY0" in why:
            why = "Doesn't report a needed figure in a standard way"
        elif "no USD us-gaap revenue" in why:
            why = "No revenue reported yet"
        return f'<tr>{name}<td colspan="7" class="muted">Not checked: {why}</td></tr>'
    q1, q6 = r["Q1"], r["Q6"]
    cells = [f'<td class="r">${r["price"]["close"]:,.2f}</td>']
    for b in ("strict", "upkeep"):
        cells.append(f'<td>{pill(q1[b]["label"], pct(q1[b].get("growth_needed")))}</td>')
    for b in ("strict", "upkeep"):
        cells.append(f'<td>{pill(q6[b]["label"], pct(q6[b].get("return_if_upper_quartile")))}</td>')
    cells.append(f'<td>{pill(r["Q2"])}</td><td>{pill(r["Q4"]["label"])}</td>')
    mark = ' class="pass"' if r["not_screened_out"] else ""
    return f'<tr{mark}>{name}{"".join(cells)}</tr>'


def price_line(sessions):
    live = [x for x in sessions if "New York" in x]
    if live:
        times = sorted(x.split(" ")[1] for x in live)
        return f"Live prices, 10 Nov 2026, {times[0]}–{times[-1]} New York (before the close; to be updated with closing prices)"
    return "Closing prices " + ", ".join(sessions)


def main(out_path: str) -> None:
    data = json.loads((HERE / (sys.argv[2] if len(sys.argv) > 2 else "sixq3_output.json")).read_text())
    cs = data["companies"]
    u = json.loads((HERE / "ai_universe.json").read_text())
    narr = json.loads((HERE / "narrative.json").read_text())
    tpl = (HERE / "ai_page_template.html").read_text()
    sections = []
    for part in ("from_brief_universe", "added"):
        for g, ts in u[part].items():
            rows = "\n".join(row(t, cs[t]) for t in sorted(ts, key=lambda x: NAMES.get(x, x)))
            sections.append(f'<section><h3>{html.escape(g)}</h3><div class="table-box"><table>'
                            '<tr><th>Company</th><th class="r">Close</th><th>Price needs (strict)</th><th>Price needs (generous)</th>'
                            '<th>If it does well (strict)</th><th>If it does well (generous)</th><th>Cash per share</th><th>Debt</th></tr>'
                            f'{rows}</table></div></section>')
    passed = [t for t, r in cs.items() if r.get("not_screened_out")]
    pass_html = ", ".join(f"{html.escape(NAMES.get(t, t))} ({t})" for t in sorted(passed, key=lambda x: NAMES.get(x, x))) or "None"
    closes = sorted({r["price"]["session"] for r in cs.values() if r.get("status") == "included"})
    stale = sorted((t for t, r in cs.items() if r.get("status") == "included" and any("ttm_basis: FY0 (YTD missing" in f for f in r.get("flags", []))),
                   key=lambda x: NAMES.get(x, x))
    if stale:  # figures basis disclosure (see OPEN_DEFECTS.md D10)
        sections.insert(0, '<p class="note"><strong>Figures note:</strong> for ' + ", ".join(html.escape(NAMES.get(t, t)) for t in stale)
                        + ", the screen uses the last full fiscal year, not the last 12 months, because it couldn't read every item in their latest quarterly report."
                        + " Their results may be out of date in either direction.</p>")
    page = (tpl.replace("{{TABLES}}", "\n".join(sections)).replace("{{PASSED}}", pass_html)
            .replace("{{N_PASSED}}", str(len(passed))).replace("{{N_TOTAL}}", str(len(cs)))
            .replace("{{N_CHECKED}}", str(sum(1 for r in cs.values() if r["status"] == "included")))
            .replace("Closing prices {{CLOSE_DATE}}", price_line(closes)))
    for k, v in narr.items():
        page = page.replace("{{" + k + "}}", v)
    Path(out_path).write_text(page)
    print("written", out_path, len(page), "passed:", passed)


if __name__ == "__main__":
    main(sys.argv[1])
