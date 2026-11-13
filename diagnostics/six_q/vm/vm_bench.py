"""VM-1 section 5: today's industry benchmarks from the companies on disk (the AN-1 universe). Writes bench_<date>.json.

    python3 -I -B diagnostics/six_q/vm/vm_bench.py [YYYY-MM-DD]
"""

import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(HERE), str(SQ)]
import vm  # noqa: E402
import sixq as s1  # noqa: E402


def main():
    T = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else dt.date.today()
    out_f = HERE / f"bench_{T.isoformat()}.json"
    if out_f.exists():
        sys.exit(f"{out_f.name} exists")
    br = s1.base_rates()
    cpi = s1.bls_deflator(s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_2015.json"), s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_latest.json"))
    snap = sorted((SQ / "an1" / "snapshots").glob("flags_*.json"))[-1]
    ms = []
    for k, r in json.loads(snap.read_text())["companies"].items():
        cik = int(k)
        lf = f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"
        if not s1.has_file(lf) or r.get("sic") is None:
            continue
        try:
            ms.append(vm.metrics(json.loads(s1.load_verified(lf)), T, r["sic"], None, cpi["deflator_to_2015"], br))
        except Exception as exc:  # reported, not hidden
            print("skip", cik, type(exc).__name__, exc)
    b = vm.benchmarks(ms)
    b.update({"date": T.isoformat(), "source": f"companies in {snap.name} with companyfacts on disk", "companies": len(ms)})
    out_f.write_text(json.dumps(b, indent=1) + "\n")
    print(out_f.name, "universe", b["universe"], "industries", len(b["by_sic2"]))


if __name__ == "__main__":
    main()
