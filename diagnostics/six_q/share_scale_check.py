"""Share-count scale check across SQ-3-style outputs (POST HOC data check; the BS1-AM-2 test applied to earlier passes).

For every company a given output file evaluated, the diluted share count used is compared with the latest cover-page count
(dei:EntityCommonStockSharesOutstanding, summed across classes on the latest date in the latest filing) from companyfacts on disk.
A ratio below 0.1 or above 10 marks a scale error. A cover date more than 400 days before 2026-11-10 is reported as stale
(cannot check). No new data.

    python3 -I diagnostics/six_q/share_scale_check.py OUTPUT.json [OUTPUT.json ...]
"""

import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "uw1"))
import sixq as s1  # noqa: E402
import uw1  # noqa: E402


def cover(t):
    cf = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{uw1.CMAP[t]:010d}.json"))
    pts = cf["facts"].get("dei", {}).get("EntityCommonStockSharesOutstanding", {}).get("units", {}).get("shares", [])
    if not pts:
        return None, None
    last = max(x["end"] for x in pts)
    acc = max(x["accn"] for x in pts if x["end"] == last)
    return sum({x["val"] for x in pts if x["end"] == last and x["accn"] == acc}) / 1e6, last


def check(companies):
    res = {}
    for t, r in sorted(companies.items()):
        if not isinstance(r, dict) or r.get("status") != "included" or t not in uw1.CMAP:
            continue
        used = r["shares_m"]["val"] if isinstance(r.get("shares_m"), dict) else r.get("shares_m")
        cv, d = cover(t)
        if cv is None:
            res[t] = {"used_m": used, "verdict": "no cover-page count"}
        elif (dt.date(2026, 11, 10) - dt.date.fromisoformat(d)).days > 400:
            res[t] = {"used_m": used, "cover_m": round(cv, 3), "cover_date": d, "verdict": "stale cover count: cannot check"}
        else:
            ratio = used / cv
            res[t] = {"used_m": used, "cover_m": round(cv, 3), "cover_date": d, "ratio": round(ratio, 4),
                      "verdict": "SCALE ERROR" if not 0.1 <= ratio <= 10 else "ok"}
    return res


def main(paths):
    for p in paths:
        o = json.loads(Path(p).read_text())
        comp = o.get("companies", o)
        res = check(comp)
        bad = {t: v for t, v in res.items() if v["verdict"] != "ok"}
        print(f"{p}: {len(res)} checked; not ok: {json.dumps(bad)}")


if __name__ == "__main__":
    main(sys.argv[1:])
