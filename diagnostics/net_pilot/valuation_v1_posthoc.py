"""NET pilot, NET-2: POST-HOC sensitivities to valuation V1.

POST HOC: written on 2026-11-07, AFTER `valuation_v1.py` was first run and
its results seen. It does not change any frozen V1 result. It exists because
the brief requires a separate dilution sensitivity, and V1's frozen grids
combine the pre-SBC margin and the SBC cost into one owner margin.

    python3 -I diagnostics/net_pilot/valuation_v1_posthoc.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import valuation_v1 as v  # noqa: E402  (frozen at 58d7722, unchanged)

OUT = v.HERE / "valuation_v1_posthoc.json"


def main() -> None:
    base = next(s for s in v.SCENARIOS if s.name == "BASE")
    bull = next(s for s in v.SCENARIOS if s.name == "BULL")
    out = {"status": "POST_HOC: computed after V1 results were seen; not part of the frozen method",
           "grid_C_5y_irr_pT_by_sT_base_growth_y4": {}, "exit_yield_for_irr": {}, "sbc_not_charged_variant": {}}
    for p in (0.20, 0.25, 0.30, 0.35, 0.40):
        out["grid_C_5y_irr_pT_by_sT_base_growth_y4"][f"p_T={p:.2f}"] = {
            f"s_T={s:.2f}": v._r(v.project(v.Scenario("C", base.growth, p, s, 0.04), 2031).irr)
            for s in (0.0, 0.05, 0.10, 0.15, 0.20)}

    def solve_y(sc, target):
        lo, hi = 0.001, 0.20
        f = lambda y: v.project(v.Scenario("Y", sc.growth, sc.p_t, sc.s_t, y), 2031).irr - target  # noqa: E731
        if (f(lo) > 0) == (f(hi) > 0):
            return None
        for _ in range(200):
            mid = (lo + hi) / 2
            if (f(mid) > 0) == (f(lo) > 0):
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    for sc in (base, bull):
        out["exit_yield_for_irr"][sc.name] = {f"irr_5y={t:.2f}": v._r(solve_y(sc, t)) for t in (0.0, 0.08, 0.10)}
    # Market-convention comparison only: future grants are not charged (s = 0 in every year),
    # and shares are held at S0. That OMITS the grant cost, so it is not a valid V1 result.
    for sc in v.SCENARIOS:
        r = v.project(v.Scenario(sc.name, sc.growth, sc.p_t, 0.0, sc.y_post), 2031, s26=0.0)
        out["sbc_not_charged_variant"][sc.name] = {"value_per_share_N": v._r(r.v_n, 2), "irr_5y": v._r(r.irr),
                                                   "note": "omits the economic cost of future grants; comparison only"}
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
