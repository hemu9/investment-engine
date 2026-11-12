"""AN1-AM-1 (see AN1_AMENDMENTS.md): keep numeric flags B1-B5, B7-B9 only if the latest period they use ends on or after 2026-03-31.

This is the post-processing that produced an1_output.json from an1_output_v1.json on 2026-11-11, saved here for reproducibility
(AN-2 Part Q). B7's end is the earlier of the latest NetIncomeLoss/ProfitLoss and the latest operating-cash fact end dates.
B6 keeps its own frozen limit. Dropped flags go under 'dropped_as_stale'.

Usage: python3 -I -B an1_am1.py [input] [output]   (defaults: an1_output_v1.json -> an1_output.json)
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path.insert(0, str(SQ))
import sixq as s1  # noqa: E402

CUR = "2026-03-31"


def latest_end(cik, concepts):
    g = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{int(cik):010d}.json"))["facts"].get("us-gaap", {})
    ends = [x["end"] for c in concepts for x in g.get(c, {}).get("units", {}).get("USD", [])]
    return max(ends) if ends else ""


def apply(o, cur=CUR):
    for cik, r in o["companies"].items():
        fl = r.get("flags") or {}
        for k in [k for k in fl if k.startswith("B") and k != "B6"]:
            end = fl[k].get("end") if isinstance(fl[k], dict) else None
            if k == "B7":
                end = min(latest_end(cik, ["NetIncomeLoss", "ProfitLoss"]), latest_end(cik, ["NetCashProvidedByUsedInOperatingActivities"]))
                fl[k]["end"] = end
            if (end or "") < cur:
                r.setdefault("dropped_as_stale", {})[k] = fl.pop(k)
    o["amendment"] = "AN1-AM-1 (see AN1_AMENDMENTS.md)"
    return o


if __name__ == "__main__":
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "an1_output_v1.json"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "an1_output.json"
    o = apply(json.loads(src.read_text()))
    dst.write_text(json.dumps(o, indent=1, sort_keys=True))
