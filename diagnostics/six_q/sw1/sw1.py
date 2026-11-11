"""SW-1 (SW1_PLAN.md): UW-2 stress tests with capitalised software deducted. No new data. Writes sw1_output.json."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "uw1"), str(SQ / "uw2"), str(SQ / "cand"), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402
import sixq3 as s3  # noqa: E402
import uw1  # noqa: E402
import cand_page  # noqa: E402

CONCEPTS = ["PaymentsToDevelopSoftware", "PaymentsForSoftware", "PaymentsToAcquireSoftware"]


def main():
    C, _ = cand_page.load()
    sq3 = json.loads((SQ / "sixq3_output.json").read_text())["companies"]
    bs = json.loads((SQ / "bs1" / "bs1_sq3.json").read_text())
    out = {}
    for t in sorted(C):
        sq = sq3.get(t) if t in sq3 else bs[t]
        cik = uw1.CMAP[t]
        cf = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"))
        sub = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{cik:010d}.json"))
        fy0 = sq["fy0_end"]
        q10 = s1.latest(s1.recent_filings(sub), ("10-Q",))
        sw, concept = uw1.ttm_flow(cf, CONCEPTS, fy0, q10)
        u2 = C[t]["uw2"]
        mv = C[t]["mv_b"] * 1e9
        rec = {"concept": concept, "ttm_software_usd_m": round(sw / 1e6, 1) if sw else None}
        if not sw:
            rec["status"] = "none tagged"
            out[t] = rec
            continue
        oc = u2["owner_cash_used_usd_m"] * 1e6
        adj = oc - sw
        ann = s3.annual_last(cf, concept)
        yrs = u2["S2_fiscal_years"]
        sw_years = [ann[e]["val"] if e in ann else sw for e in yrs]
        mean3 = u2["S2_mean3_usd_m"] * 1e6 if u2["S2_mean3_usd_m"] else None
        adj_mean3 = mean3 - sum(sw_years) / len(sw_years) if mean3 else None
        bear, _ = s1.solve_r(adj, mv, -0.03, 0.07) if adj > 0 else (None, "no owner cash")
        s1g, _ = s1.solve_g(adj, mv, 0.0, 0.07) if adj > 0 else (None, None)
        s2, _ = s1.solve_r(adj_mean3, mv, -0.03, 0.07) if adj_mean3 and adj_mean3 > 0 else (None, None)
        rec.update({"share_of_owner_cash": round(sw / oc, 4), "owner_cash_usd_m": round(oc / 1e6, 1), "adj_owner_cash_usd_m": round(adj / 1e6, 1),
                    "software_by_year_usd_m": [round(v / 1e6, 1) for v in sw_years], "years": yrs,
                    "bear": {"unadjusted": u2["uw1_bear_return_10y"], "adjusted": round(bear, 4) if bear is not None else None},
                    "S1": {"unadjusted": u2["S1_breakeven_yearly_change"], "adjusted": round(s1g, 4) if s1g is not None else None},
                    "S2": {"unadjusted": u2["S2_bear_return_from_mean3"], "adjusted": round(s2, 4) if s2 is not None else None}})
        out[t] = rec
        print(t, concept, rec["ttm_software_usd_m"], rec["share_of_owner_cash"], rec["bear"], rec["S1"], rec["S2"])
    (HERE / "sw1_output.json").write_text(json.dumps({"plan": "SW1_PLAN.md", "influence": "SHADOW_ONLY", "companies": out}, indent=1, sort_keys=True) + "\n")
    print("none tagged:", [t for t, r in out.items() if r.get("status")])


if __name__ == "__main__":
    main()
