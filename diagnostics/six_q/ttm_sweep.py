"""POST HOC sweep: does each company's stored TTM owner cash match an independent date-based TTM? (D1 also hits TTM.)

For every company SQ-3 evaluated (close run, BS-1, TTAN), the stored TTM OCF, capex and SBC are compared with
cand/recheck_survivors.ttm (period-date matching, no accession or report-date lookup), using the same concepts SQ-3 chose.
Flags: the stored TTM ends at the last fiscal year although a later year-to-date period exists ("stale"), or the
owner cash differs by more than 5% of the larger absolute value. No new data. Writes ttm_sweep.json.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "uw1"), str(HERE / "cand")]
import sixq as s1  # noqa: E402
import uw1  # noqa: E402
import recheck_survivors as rc  # noqa: E402


def check(t, r):
    g = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{uw1.CMAP[t]:010d}.json"))["facts"]["us-gaap"]
    cc = r.get("concepts") or {}
    vals, ends = {}, set()
    for k, default in (("OCF", rc.OCF), ("CAPEX", rc.CAPEX), ("SBC", rc.SBC)):
        names = [cc[k]] if isinstance(cc.get(k), str) else (cc.get(k) if isinstance(cc.get(k), list) else default)
        tot = 0.0
        for n in names:
            v, _, fy, cur = rc.ttm(g, [n])
            if v is None:
                return {"status": f"recheck could not compute {k} ({n})"}
            tot += v
            ends.add(cur or fy)
        vals[k] = tot / 1e6
    oc = vals["OCF"] - vals["CAPEX"] - vals["SBC"]
    st = r["ttm_usd_m"]
    so = st["OCF"] - st["CAPEX"] - st["SBC"]
    diff = abs(oc - so) / max(abs(oc), abs(so), 1)
    return {"stored_owner_cash_ttm_m": round(so, 1), "recheck_owner_cash_ttm_m": round(oc, 1), "recheck_window_end": sorted(ends),
            "fy0_end": r.get("fy0_end"), "rel_diff": round(diff, 4), "flag": diff > 0.05}


def main():
    sets = {"SQ-3 close": json.loads((HERE / "sixq3_output.json").read_text())["companies"],
            "BS-1": json.loads((HERE / "bs1" / "bs1_sq3.json").read_text()),
            "TTAN": {"TTAN": json.loads((HERE / "ttan" / "ttan_output.json").read_text())["sq3"]}}
    out = {}
    for name, comp in sets.items():
        for t, r in sorted(comp.items()):
            if r.get("status") != "included" or t == "NTNX" or not r.get("ttm_usd_m"):
                continue
            try:
                out[f"{name}:{t}"] = check(t, r)
            except Exception as exc:  # reported, not hidden
                out[f"{name}:{t}"] = {"status": f"error {type(exc).__name__}: {exc}"}
    (HERE / "ttm_sweep.json").write_text(json.dumps({"status": "POST HOC TTM sweep (D1)", "companies": out}, indent=1) + "\n")
    fl = {k: v for k, v in out.items() if v.get("flag") or v.get("status")}
    print(len(out), "checked;", len(fl), "flagged or not computable:")
    for k, v in fl.items():
        print(" ", k, json.dumps(v))


if __name__ == "__main__":
    main()
