"""AMRC (AMRC_PLAN.md): SQ-2's compute2, unchanged, on Ameresco's data → amrc_output.json."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import sixq as s1  # noqa: E402
import sixq2 as s2  # noqa: E402

CIK = 1488139


def main() -> None:
    sub = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{CIK:010d}.json"))
    cf = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{CIK:010d}.json"))
    pf = "data/six_q/raw/prices/AMRC.json"
    price = s1.last_close(json.loads(s1.load_verified(pf)), s1.fetched_at(pf))
    run_date = s1.fetched_at(f"data/six_q/raw/sec/companyfacts/CIK{CIK:010d}.json").date()
    cpi = s1.bls_deflator(s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_2015.json"),
                          s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_latest.json"))
    r = s2.compute2("AMRC", sub, cf, price, cpi["deflator_to_2015"], s1.base_rates(), run_date)
    (HERE / "amrc_output.json").write_text(json.dumps({"rules": "SQ-2 (961ff44) via AMRC_PLAN.md", "influence": "SHADOW_ONLY",
                                                       "run_date": run_date.isoformat(), "AMRC": r}, indent=1, sort_keys=True) + "\n")
    print(json.dumps(r, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
