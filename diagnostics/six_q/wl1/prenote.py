"""Pre-release note (RUNBOOK weekly step): what the next quarter would have to show to change the framework's verdict.

    python3 -I -B diagnostics/six_q/wl1/prenote.py TICKER [--release YYYY-MM-DD] [--out PATH]

Reads the latest UW-B run record for TICKER and its stored companyfacts; makes no requests. The gates are the fixed framework's
own (WL1_PLAN.md). The required figures follow from them exactly: each gate's threshold market value is linear in owner cash.
Commit the note before the release; compare the post-10-Q UW-B rerun against it. SHADOW_ONLY.
"""

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(HERE), str(SQ), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402
from wl1 import BEAR_G, BEAR_Y, BULL_HURDLE, BULL_Y  # noqa: E402


def latest_run(t):
    rs = [p for p in (SQ / "uwb" / "runs").glob(f"{t}_*.json") if "acceptance" not in p.name and "smoketest" not in p.name]
    if not rs:
        raise SystemExit(f"no UW-B run for {t}: run uwb.py first")
    return max(rs, key=lambda p: (json.loads(p.read_text())["run_date"], p.stat().st_mtime))


def quarters(cf, concept):
    """Discrete fiscal quarters from year-to-date facts: {(start, end): value}. Q1 = first YTD; later = differences."""
    xs = {}
    for x in cf["facts"]["us-gaap"].get(concept, {}).get("units", {}).get("USD", []):
        if x.get("start"):
            k = (x["start"], x["end"])
            if k not in xs or x["filed"] > xs[k][1]:
                xs[k] = (x["val"], x["filed"])
    by_start = {}
    for (a, b), (v, _) in xs.items():
        days = (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days
        if days >= 80:
            by_start.setdefault(a, []).append((b, v, days))
    out = {}
    for a, rows in by_start.items():
        rows = sorted(r for r in rows if r[2] <= 380)
        prev_end, prev_v = a, 0.0
        for b, v, days in rows:
            span = (dt.date.fromisoformat(b) - dt.date.fromisoformat(prev_end)).days
            if 80 <= span <= 100:
                out[(prev_end, b)] = v - prev_v
            prev_end, prev_v = b, v
    return out


def m(x):
    return f"${x / 1e9:,.1f}B" if abs(x) >= 1e9 else f"${x / 1e6:,.0f}M"


OUT_OF_REACH = 2.0  # owner-approved 2026-11-17: a bar above twice the best quarter on record is called out of reach for one quarter


def reach(need_q, best_q, when=""):
    """Plain reading of the quarter needed against the best quarter in the stored series. Wording only: no gate changes.
    Returns (label, sentence); label is 'within', 'above', 'out of reach' or 'met'."""
    if need_q <= 0:
        return "met", f"The 12 months left after the old quarter drops already meet the bar, so any quarter of at least {m(need_q)} does it."
    w = f", {when}" if when else ""
    if best_q <= 0:
        return "above", f"That is above anything it has produced in a quarter: its best quarter on record was {m(best_q)}{w}."
    x = need_q / best_q
    if x > OUT_OF_REACH:
        return "out of reach", (f"**Out of reach this quarter:** that is {x:.1f}× its best quarter on record ({m(best_q)}{w}). "
                                "The realistic routes are a lower price (item 3) or several quarters of growth.")
    if x > 1:
        return "above", f"That is above its best quarter on record ({m(best_q)}{w}): {x:.1f}× it."
    return "within", f"That is within its record: its best quarter was {m(best_q)}{w}."


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ticker")
    ap.add_argument("--release", default=None, help="confirmed results date (from the company)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    t = a.ticker.upper()
    rp = latest_run(t)
    o = json.loads(rp.read_text())
    sq, uw = o["sq"], o["uw"]
    ocb = str(sq.get("owner_cash_basis") or "")
    if ocb.startswith("through-cycle"):  # FX-3: a cyclical company is valued on a multi-year mean; one quarter barely moves it
        raise SystemExit(f"{t}: owner cash used is the {ocb} (cyclical: {', '.join((sq.get('cyclical') or {}).get('why') or [])}); "
                         "a single quarter does not decide the verdict, so no note. Rerun UW-B after the 10-K instead")
    basis = str(sq.get("basis") or "")
    if basis.startswith("TTM to "):
        end = dt.date.fromisoformat(basis[7:17])
    else:  # FX-3: an FY0 basis is the 12 months when the latest filing is the annual report
        sys.path.insert(0, str(SQ / "eff1"))
        import sanity
        sub = json.loads(s1.load_verified(o["files"]["submissions"]["file"]))
        kind = sanity.basis_kind(sq, sub) or ""
        if not kind.startswith("current annual"):
            raise SystemExit(f"{t}: basis {basis!r} ({kind or 'unknown'}); this note needs a current 12-month basis")
        end = dt.date.fromisoformat(sq["fy0_end"])
    cf = json.loads(s1.load_verified(o["files"]["companyfacts"]["file"]))
    c = sq["concepts"]
    def summed(concepts):
        """FX-3: a concept like 'A+B' (FX-2 D5 adds capitalised software to capex) is the sum, quarter by quarter, of its parts."""
        parts = [quarters(cf, x) for x in concepts.split("+")]
        missing = [x for x, p in zip(concepts.split("+"), parts) if not p]
        if missing:  # never split an annual figure into invented quarters
            raise SystemExit(f"{t}: {', '.join(missing)} has no quarterly figures, so quarterly owner cash cannot be rebuilt exactly; no note")
        common = set.intersection(*(set(p) for p in parts)) if parts else set()
        return {k: sum(p[k] for p in parts) for k in common}
    q = {k: summed(c[k]) for k in ("OCF", "CAPEX", "SBC")}
    ends = sorted({e for (s, e) in q["OCF"]} & {e for (s, e) in q["CAPEX"]} & {e for (s, e) in q["SBC"]})

    def oc_q(e):
        k = next(k for k in q["OCF"] if k[1] == e)
        kc = next(k for k in q["CAPEX"] if k[1] == e)
        ks = next(k for k in q["SBC"] if k[1] == e)
        return q["OCF"][k] - q["CAPEX"][kc] - q["SBC"][ks]
    series = [(e, oc_q(e)) for e in ends]
    nxt = end + dt.timedelta(days=91)
    drop = min((e for e, _ in series), key=lambda e: abs((dt.date.fromisoformat(e) - (nxt - dt.timedelta(days=364))).days))
    if abs((dt.date.fromisoformat(drop) - (nxt - dt.timedelta(days=364))).days) > 12:
        raise SystemExit(f"{t}: the year-ago quarter could not be identified")
    drop_v = dict(series)[drop]
    oc = sq["owner_cash_usd_m"]["strict"] * 1e6
    mv = sq["market_value_usd_b"] * 1e9
    last4 = [v for e, v in series if dt.date.fromisoformat(e) <= end][-4:]
    assert abs(sum(last4) - oc) <= 0.005 * abs(oc) + 1e6, (sum(last4), oc)  # the quarters rebuild the stored 12 months
    g_bull = uw["scenarios"]["bull"]["growth"]
    k_bear = s1.pv(1.0, BEAR_G, 0.0, BEAR_Y)
    k_bull = s1.pv(1.0, g_bull, BULL_HURDLE, BULL_Y)
    need_ttm = max(mv / k_bear, mv / k_bull)  # lopsided at today's price: bear > 0 and bull >= 15%
    base = oc - drop_v
    need_q = need_ttm - base
    best = max(series, key=lambda x: x[1])
    mean3 = (uw["uw2"]["S2_mean3_usd_m"] or 0) * 1e6
    price = sq["price"]["close"]
    lop_level = price * min(k_bear, k_bull) * oc / mv if oc > 0 else None
    s2_level = price * k_bear * mean3 / mv if mean3 > 0 else None
    lop_now = bool(uw["lopsided_on_price"])
    reach_lab, reach_txt = reach(need_q, best[1], best[0])
    if lop_now:
        pred = f"The verdict stays **lopsided** unless the new 12-month owner cash falls below {m(need_ttm)}."
    else:
        ratio = f" ({reach_lab}: {need_q / best[1]:.1f}× its best quarter)" if reach_lab != "met" and best[1] > 0 else ""
        pred = f"The verdict stays **not lopsided** after this quarter unless the new quarter owner cash reaches {m(need_q)}{ratio}."
        if not o["asymmetric"]["survives_stress"]:
            pred += " Even then the stress test (S2) would still fail until the next 10-K."
    rows = "\n".join(f"| {e} | {m(v)} |" for e, v in series[-6:])
    rel = a.release or "not confirmed"
    md = f"""# Pre-release note: {o['name']} ({t}), quarter ending about {nxt}

**Written {dt.date.today()}, before the results** (release: {rel}). Generated by `wl1/prenote.py` from `{rp.relative_to(SQ.parent.parent)}` (UW-B, fixed framework) and stored companyfacts; no requests. `SHADOW_ONLY`.

## Where it stands

- Price ${price:,.2f} ({sq['price'].get('session')}), market value {m(mv)}.
- 12-month owner cash {m(oc)} (to {end}). Bear / base / bull 10-year returns: {uw['scenarios']['bear']['return_10y']:+.1%} / {uw['scenarios']['base']['return_10y']:+.1%} / {uw['scenarios']['bull']['return_10y']:+.1%}.
- Verdict: **{'lopsided' if lop_now else 'not lopsided'}**{', survives stress' if o['asymmetric']['survives_stress'] else ', fails stress'}. S2 (bear case from the three-year average) {uw['uw2']['S2_bear_return_from_mean3']:+.1%}.

## Owner cash by quarter (operating cash flow − capex − stock pay)

| Quarter ending | Owner cash |
|---|---|
{rows}

When the next 10-Q is filed, the quarter ending {drop} ({m(drop_v)}) leaves the 12 months, so the new 12-month owner cash = **{m(base)} + the new quarter**.

## What would change the verdict

1. **Lopsided at today's price** needs 12-month owner cash of at least **{m(need_ttm)}**, which means the new quarter must produce **{m(need_q)}** or more. {reach_txt}
   - Over a full year instead, at today's price: about **{m(need_ttm / 4)} a quarter for four quarters**.
2. **The stress test (S2)** uses the last three *fiscal years* of owner cash (average {m(mean3)}). A quarterly result cannot move it; it changes only with the next 10-K.
3. **Price levels**, holding today's figures:
   - lopsided at or below **${lop_level:,.2f}** ({lop_level / price - 1:+.1%});
   - every gate passes at or below **${s2_level:,.2f}** ({s2_level / price - 1:+.1%}).

## Prediction, written down now

{pred}

Checked after the 10-Q lands with "underwrite {t}" (UW-B), not against the press release. The release is labelled preliminary: its cash-flow lines can differ from the tagged 10-Q.

## Also worth recording from the release (context only; the framework does not use these)

- Revenue and its growth against the year-ago quarter.
- Next-quarter outlook.
- Capex: is spending on its own capacity rising faster than revenue?
- Change in customer prepayments (D6): FX-2 tests the bear case without it.
"""
    out = Path(a.out) if a.out else HERE / "notes" / f"{t}_{nxt.isoformat()}_PRE.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text(md)
    print(out)
    print(f"{t}: need 12-month owner cash {m(need_ttm)} -> new quarter {m(need_q)} (best so far {m(best[1])}; {reach_lab}); lopsided at ${lop_level:,.2f}, all gates at ${s2_level:,.2f}")


if __name__ == "__main__":
    main()
