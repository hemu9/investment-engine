"""ServiceTitan (TTAN_PLAN.md): SQ-3 compute3 + UW-1 underwrite, unchanged. Writes ttan_output.json."""

import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "uw1"))
import sixq as s1  # noqa: E402
import sixq3 as s3  # noqa: E402
import uw1  # noqa: E402

CIK = 1638826
GROUP = "Owner addition: software for trade contractors"


def main() -> None:
    sub = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{CIK:010d}.json"))
    cf = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{CIK:010d}.json"))
    pf = "data/six_q/raw/prices/ttan/TTAN.json"
    chart = json.loads(s1.load_verified(pf))
    fetched = s1.fetched_at(pf).astimezone(s1.NY)
    live = (fetched.hour, fetched.minute) < (16, 30)
    price = s3.intraday_price(chart) if live else s3.completed_close(chart, s1.fetched_at(pf))
    br = s1.base_rates()
    cpi = s1.bls_deflator(s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_2015.json"), s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_latest.json"))
    sq = s3.compute3("TTAN", sub, cf, price, cpi["deflator_to_2015"], br, dt.date(2026, 11, 10))
    sq["group"] = GROUP
    out = {"sq3": sq}
    if sq["status"] == "included":
        out["uw1"] = uw1.underwrite("TTAN", sq, "live" if live else "close", br)
    (HERE / "ttan_output.json").write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps(out, indent=1, sort_keys=True, default=str)[:6000])


if __name__ == "__main__":
    main()
