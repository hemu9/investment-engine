"""D12 check (POST HOC, no new data): for every company in the CL-1 map that the screen evaluated, is a construction-spending
concept (PaymentsForConstructionInProcess) tagged for the same fiscal year at more than 10% of the capex the screen used?
Such results understate capex, so their price labels are withheld on the page. Writes construction_check.json."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "uw1"), str(HERE)]
import sixq as s1  # noqa: E402
import sixq3 as s3  # noqa: E402
import uw1  # noqa: E402
import cl1  # noqa: E402


def records():
    sq4 = json.loads((SQ / "sq4_output.json").read_text())["companies"]
    out = {k.split(":")[1]: v for k, v in sq4.items()}
    out.update(json.loads((HERE / "cl1_sq.json").read_text()))
    out["CHKP"] = json.loads((SQ / "ck1" / "ck1_output.json").read_text())["sq"]
    return out


def main():
    R = records()
    res = {}
    for t in cl1.everyone():
        r = R.get(t)
        if not r or r.get("status") != "included" or t not in uw1.CMAP:
            continue
        cf = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{uw1.CMAP[t]:010d}.json"))
        a = s3.annual_last(cf, "PaymentsForConstructionInProcess")
        v = a.get(r["fy0_end"], {}).get("val")
        cap = r["ttm_usd_m"]["CAPEX"] * 1e6
        if v and v > 0.1 * max(cap, 1):
            res[t] = {"construction_fy_usd_m": round(v / 1e6, 1), "capex_used_usd_m": round(cap / 1e6, 1), "capex_concept": r["concepts"]["CAPEX"]}
    (HERE / "construction_check.json").write_text(json.dumps({"status": "POST HOC D12 check", "flagged": res}, indent=1, sort_keys=True) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
