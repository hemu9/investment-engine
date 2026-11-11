"""Append-only snapshot of the candidates shortlist as it stood (no new data). Never edited after writing;
a later snapshot gets a new file. Writes snapshots/candidates_<date>.json and refuses to overwrite.

    python3 -I diagnostics/six_q/snapshots/make_snapshot.py 2026-11-10
"""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "cand"), str(SQ / "uw1"), str(SQ / "bs1")]
import cand_page  # noqa: E402


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(date):
    out_path = HERE / f"candidates_{date}.json"
    if out_path.exists():
        raise SystemExit(f"{out_path.name} exists; snapshots are append-only")
    C, BK = cand_page.load()
    vh = json.loads((SQ / "vh1" / "vh1_output.json").read_text())["companies"]
    rc = json.loads((SQ / "cand" / "recheck_survivors.json").read_text())["companies"]
    surv = [t for t in C if C[t]["uw2"]["uw1_bear_return_10y"] > 0 and (C[t]["uw2"]["S2_bear_return_from_mean3"] or -1) > 0 and not C[t]["stale"]]
    rows = {}
    for t, c in sorted(C.items()):
        b = BK["companies"][t]
        rows[t] = {"price": c["price"], "market_value_usd_b": c["mv_b"], "source_pass": c["pass"], "group": c["group"],
                   "figures_basis": c["basis"], "stale_figures": c["stale"],
                   "bear_return_10y": c["uw2"]["uw1_bear_return_10y"], "S1_breakeven_yearly_change": c["uw2"]["S1_breakeven_yearly_change"],
                   "S2_bear_from_mean3": c["uw2"]["S2_bear_return_from_mean3"], "survivor_on_current_figures": t in surv,
                   "insider_purchases_usd": b["purchases"]["value_usd"], "insider_purchase_people": b["purchases"]["n_people"],
                   "insider_sales_usd": b["sales"]["value_usd"], "price_to_owner_cash_today": vh.get(t, {}).get("today_multiple"),
                   "price_to_owner_cash_past_median": vh.get(t, {}).get("past_median"),
                   "recheck_12m_owner_cash_usd_m": rc.get(t, {}).get("owner_cash_m_recheck") if c["stale"] else None}
    inputs = {p: sha(SQ / p) for p in ("uw1/uw1_output.json", "uw2/uw2_output.json", "uw2/uw2_checks.json", "bs1/bs1_output.json", "bk1/bk1_output.json",
                                         "bk1/bk1_gap.json", "vh1/vh1_output.json", "cand/recheck_survivors.json", "dd1/dd1_checked.json", "sixq3_output.json", "bs1/bs1_sq3.json")}
    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=SQ).stdout.strip()
    snap = {"snapshot_date": date, "semantics": "RESEARCH_AS_OF(2026-11-10 close): prices are 2026-11-10 closes; filings as fetched on 2026-11-10 (manifest)",
            "git_head_at_snapshot": head, "influence": "SHADOW_ONLY; not a buy list; no validation state",
            "definition": {"candidates": "UW-1/BS-1 'lopsided on price' (bear > 0 and bull >= 15%)",
                           "survivor": "candidate whose UW-2 S2 (bear restarted from the 3-fiscal-year mean) is also > 0, on current (non-stale) figures"},
            "survivors": sorted(surv), "candidates": rows, "input_sha256": inputs,
            "not_researched": ["company-specific bear cases", "customer and outside-investor validation evidence", "independent review of passes after review 2"],
            "known_defects": "diagnostics/six_q/OPEN_DEFECTS.md (D1-D10)",
            "how_to_evaluate_later": "compare each candidate's total return from the 2026-11-10 close with ^SP500TR over the same window; survivors vs other candidates; report all, including losses"}
    out_path.write_text(json.dumps(snap, indent=1, sort_keys=True) + "\n")
    print("written", out_path.name, "survivors", snap["survivors"], "candidates", len(rows))


if __name__ == "__main__":
    main(sys.argv[1])
