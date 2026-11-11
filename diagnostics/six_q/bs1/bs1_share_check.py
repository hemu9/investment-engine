"""POST HOC data check for BS-1, added after a Nutanix share count about 1,000x too small was found (BS1-AM-2).

For every company the screen evaluated, the diluted share count SQ-3 used is compared with the latest cover-page
count (dei:EntityCommonStockSharesOutstanding, summed across share classes on that date) from companyfacts already on disk.
The ratio is reported for all; no new data. Writes bs1_share_check.json.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "uw1"))
import sixq as s1  # noqa: E402
import uw1  # noqa: E402


def main():
    sq = json.loads((HERE / "bs1_sq3.json").read_text())
    out = {}
    for t, r in sorted(sq.items()):
        if r.get("status") != "included":
            continue
        cf = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{uw1.CMAP[t]:010d}.json"))
        pts = cf["facts"].get("dei", {}).get("EntityCommonStockSharesOutstanding", {}).get("units", {}).get("shares", [])
        if not pts:
            out[t] = {"ratio": None, "why": "no cover-page share count"}
            continue
        last = max(x["end"] for x in pts)
        acc = max(x["accn"] for x in pts if x["end"] == last)
        cover = sum({x["val"] for x in pts if x["end"] == last and x["accn"] == acc}) / 1e6
        used = r["shares_m"]["val"] if isinstance(r["shares_m"], dict) else r["shares_m"]
        out[t] = {"used_m": used, "cover_m": round(cover, 3), "cover_date": last, "ratio": round(used / cover, 4) if cover else None}
    (HERE / "bs1_share_check.json").write_text(json.dumps({"status": "POST HOC data check (BS1-AM-2)", "companies": out}, indent=1, sort_keys=True) + "\n")
    odd = {t: v for t, v in out.items() if v["ratio"] is None or not 0.8 <= v["ratio"] <= 1.25}
    print(len(out), "checked; outside 0.8-1.25:", json.dumps(odd, indent=0))


if __name__ == "__main__":
    main()
