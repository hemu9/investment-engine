"""POST HOC data checks for UW-2, outside UW2_RULES.md.

These were added after S2 showed TTM owner cash far above the three-year mean for several companies.
The same two checks run on every selected company, from companyfacts already on disk, with no new data:
  C1. The 12-month change in customer prepayments (ContractWithCustomerLiabilityCurrent, else
      ContractWithCustomerLiability) to the latest reported date, set against TTM owner cash.
  C2. Operating cash flow divided by net income, for the last three fiscal years (10-K, full-year values).
Writes uw2_checks.json.
"""

import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "uw1"))
import sixq as s1  # noqa: E402
import uw1  # noqa: E402


def usd(cf, c):
    return cf["facts"].get("us-gaap", {}).get(c, {}).get("units", {}).get("USD", [])


def annual(cf, c):
    out = {}
    for f in usd(cf, c):
        if f.get("form") == "10-K" and f.get("fp") == "FY" and f.get("start"):
            days = (dt.date.fromisoformat(f["end"]) - dt.date.fromisoformat(f["start"])).days
            if 350 <= days <= 380:
                out[f["end"]] = f["val"]
    return out


def check(t, owner_cash_used_usd_m):
    """C1 and C2 for one company (also used by BS-1, where they are frozen in BS1_PLAN.md)."""
    if True:
        cf = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{uw1.CMAP[t]:010d}.json"))
        c1 = None
        for c in ("ContractWithCustomerLiabilityCurrent", "ContractWithCustomerLiability"):
            pts = {f["end"]: f["val"] for f in usd(cf, c) if f.get("form") in ("10-K", "10-Q")}
            if not pts:
                continue
            last = max(pts)
            prev = next((e for e in sorted(pts) if 355 <= (dt.date.fromisoformat(last) - dt.date.fromisoformat(e)).days <= 375), None)
            if prev and (dt.date.today() - dt.date.fromisoformat(last)).days < 400:
                c1 = {"concept": c, "from": prev, "to": last, "from_usd_m": round(pts[prev] / 1e6, 1), "to_usd_m": round(pts[last] / 1e6, 1),
                      "change_usd_m": round((pts[last] - pts[prev]) / 1e6, 1),
                      "change_over_ttm_owner_cash": round((pts[last] - pts[prev]) / 1e6 / owner_cash_used_usd_m, 3)}
                break
        ocf, ni = annual(cf, "NetCashProvidedByUsedInOperatingActivities"), annual(cf, "NetIncomeLoss")
        c2 = {e: round(ocf[e] / ni[e], 2) for e in sorted(set(ocf) & set(ni))[-3:] if ni[e] > 0}
        return {"C1_prepayments": c1 or "no current customer-prepayment concept within the last 400 days", "C2_ocf_over_net_income": c2}


def main():
    u2 = json.loads((HERE / "uw2_output.json").read_text())
    res = {}
    for t in u2["selection"]:
        res[t] = check(t, u2["companies"][t]["owner_cash_used_usd_m"])
        c1, c2 = res[t]["C1_prepayments"], res[t]["C2_ocf_over_net_income"]
        c1 = c1 if isinstance(c1, dict) else None
        print(t, c1 and (c1["from"], c1["from_usd_m"], c1["to"], c1["to_usd_m"], c1["change_over_ttm_owner_cash"]) or "C1 n/a", c2)
    (HERE / "uw2_checks.json").write_text(json.dumps({"status": "POST HOC data checks (not in UW2_RULES.md)", "companies": res},
                                                     indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
