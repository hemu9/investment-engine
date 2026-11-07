"""NET pilot, NET-2: valuation method V1 (`V1_METHOD.md`), Cloudflare case only.

Implements V1_METHOD.md §3 exactly, with the §4 parameters frozen below.
Not P2, and SHADOW_ONLY. Writes `valuation_v1_output.json`, deterministically.

    python3 -I diagnostics/net_pilot/valuation_v1.py
"""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "valuation_v1_output.json"

VALUATION_DATE = dt.date(2026, 11, 6)
P0 = 268.75
CASH0 = 5128.7                      # USD M at 2026-09-30 (Q20)
S0 = 358.240 + 8.987 + 4.320 * (1 - 31.56 / 268.75) + 0.079   # M shares (V1 §3)
R_Q4_2026 = 845.5                   # guidance midpoint (company forecast)
R_FY2026 = 2963.5                   # guidance midpoint (company forecast)
P_2026, S_2026 = 0.11, 0.25         # FY2026 margins (V1 §3)
INTEREST = 0.03
YEARS = (2027, 2028, 2029, 2030, 2031, 2032)


@dataclass(frozen=True)
class Note:
    name: str
    principal: float
    k: float
    cap: float
    n_c: float
    n_cc: float
    maturity: dt.date


NOTES = (
    Note("2030", 2000.0, 247.67, 469.73, 8.075, 8.075, dt.date(2030, 6, 15)),
    Note("2031", 2500.0, 496.94, 854.12, 5.031, 5.0, dt.date(2031, 8, 15)),
)


@dataclass(frozen=True)
class Scenario:
    name: str
    growth: tuple[float, ...]   # FY2027..FY2032
    p_t: float
    s_t: float
    y_post: float


SCENARIOS = (
    Scenario("BEAR", (0.22, 0.18, 0.14, 0.11, 0.09, 0.08), 0.21, 0.18, 0.06),
    Scenario("BASE", (0.30, 0.26, 0.22, 0.19, 0.16, 0.14), 0.27, 0.15, 0.04),
    Scenario("BULL", (0.35, 0.31, 0.27, 0.23, 0.20, 0.18), 0.32, 0.12, 0.03),
)


def dilution(v: float, notes) -> float:
    """D(V): value delivered in shares above K, net of capped calls (V1 §3)."""
    return sum(n.n_c * max(0.0, v - n.k) - n.n_cc * max(0.0, min(v, n.cap) - n.k) for n in notes)


def per_share(equity: float, shares: float, notes) -> float:
    """Solve V*S + D(V) = E by bisection. D is non-decreasing in V, so the root is unique."""
    if equity <= 0:
        return equity / shares
    lo, hi = 0.0, equity / shares
    while hi * shares + dilution(hi, notes) < equity:
        hi *= 2
    for _ in range(200):
        mid = (lo + hi) / 2
        if mid * shares + dilution(mid, notes) < equity:
            lo = mid
        else:
            hi = mid
        if hi - lo <= 1e-12 * max(1.0, hi):
            break
    return (lo + hi) / 2


@dataclass
class Result:
    scenario: str
    horizon_fy: int
    status: str
    tau_years: float
    revenue: dict = field(default_factory=dict)
    owner_fcf: dict = field(default_factory=dict)
    cash_end: float = 0.0
    tv: float | None = None
    equity: float | None = None
    v_n: float | None = None
    dilution_value: float | None = None
    irr: float | None = None


def project(sc: Scenario, horizon_fy: int, *, cash0=CASH0, s0=S0, notes=NOTES, p0=P0,
            r_q4=R_Q4_2026, r_fy26=R_FY2026, p26=P_2026, s26=S_2026, interest=INTEREST) -> Result:
    end = dt.date(horizon_fy, 12, 31)
    tau = (end - VALUATION_DATE).days / 365.25
    res = Result(sc.name, horizon_fy, "OK", tau)
    margins = {2026: (p26, s26)}
    for i, y in enumerate(YEARS):
        w = min(1.0, (y - 2026) / 5)          # linear to FY2031, flat after
        margins[y] = (p26 + w * (sc.p_t - p26), s26 + w * (sc.s_t - s26))
    rev = {2026: r_q4}
    r_prev = r_fy26
    for g, y in zip(sc.growth, YEARS):
        r_prev = r_prev * (1 + g)
        rev[y] = r_prev
    cash = cash0
    outstanding = list(notes)
    for y in [2026] + [y for y in YEARS if y <= horizon_fy]:
        p, s = margins[y]
        fcf = rev[y] * (p - s)
        f = 0.25 if y == 2026 else 1.0
        repaid = sum(n.principal for n in outstanding if n.maturity.year == y)
        outstanding = [n for n in outstanding if n.maturity.year != y]
        cash = cash * (1 + interest * f) + fcf - repaid
        res.revenue[y], res.owner_fcf[y] = rev[y], fcf
    res.cash_end = cash
    p1, s1 = margins[horizon_fy + 1]
    fcf_next = rev[horizon_fy + 1] * (p1 - s1)
    res.revenue[horizon_fy + 1], res.owner_fcf[horizon_fy + 1] = rev[horizon_fy + 1], fcf_next
    if fcf_next <= 0:
        res.status = "NOT_EVALUABLE: owner FCF in N+1 is not positive"
        return res
    res.tv = fcf_next / sc.y_post
    res.equity = res.tv + cash - sum(n.principal for n in outstanding)
    res.v_n = per_share(res.equity, s0, notes)
    res.dilution_value = dilution(res.v_n, notes)
    if res.v_n <= 0:
        res.status = "NOT_EVALUABLE: per-share equity value not positive"
        return res
    res.irr = (res.v_n / p0) ** (1 / tau) - 1
    return res


def _r(x, nd=4):
    return None if x is None else round(x, nd)


def main() -> None:
    base = next(s for s in SCENARIOS if s.name == "BASE")
    out = {"method": "diagnostics/net_pilot/V1_METHOD.md", "not_p2": True, "influence": "SHADOW_ONLY",
           "inputs": {"valuation_date": VALUATION_DATE.isoformat(), "P0": P0, "S0_millions": _r(S0, 6),
                      "cash0_musd": CASH0, "interest": INTEREST},
           "scenarios": [], "grid_A_5y_irr": {}, "grid_B_5y_irr": {}, "what_must_be_true": {}}
    for sc in SCENARIOS:
        for h in (2029, 2031):
            r = project(sc, h)
            out["scenarios"].append({
                "scenario": r.scenario, "horizon": "3y" if h == 2029 else "5y", "N": h, "status": r.status,
                "tau_years": _r(r.tau_years), "revenue_musd": {k: _r(v, 1) for k, v in r.revenue.items()},
                "owner_fcf_musd": {k: _r(v, 1) for k, v in r.owner_fcf.items()}, "cash_N_musd": _r(r.cash_end, 1),
                "tv_musd": _r(r.tv, 1), "equity_N_musd": _r(r.equity, 1), "value_per_share_N": _r(r.v_n, 2),
                "convertible_dilution_value_musd": _r(r.dilution_value, 1), "irr": _r(r.irr)})
    for y in (0.025, 0.03, 0.035, 0.04, 0.05, 0.06, 0.07):
        row = {}
        for m in (0.0, 0.03, 0.06, 0.09, 0.12, 0.15, 0.18, 0.21, 0.24):
            sc = Scenario("A", base.growth, base.s_t + m, base.s_t, y)
            row[f"m_T={m:.2f}"] = _r(project(sc, 2031).irr)
        out["grid_A_5y_irr"][f"y_post={y:.3f}"] = row
    for g in (0.10, 0.15, 0.20, 0.25, 0.30, 0.35):
        row = {}
        for m in (0.0, 0.03, 0.06, 0.09, 0.12, 0.15, 0.18, 0.21, 0.24):
            sc = Scenario("B", (g,) * 6, base.s_t + m, base.s_t, base.y_post)
            row[f"m_T={m:.2f}"] = _r(project(sc, 2031).irr)
        out["grid_B_5y_irr"][f"g={g:.2f}"] = row

    def solve(f, lo, hi):
        flo = f(lo)
        if flo is None or f(hi) is None or (flo > 0) == (f(hi) > 0):
            return None
        for _ in range(200):
            mid = (lo + hi) / 2
            fm = f(mid)
            if fm is None or (fm > 0) == (flo > 0):
                lo, flo = mid, fm if fm is not None else flo
            else:
                hi = mid
        return (lo + hi) / 2

    for target in (0.0, 0.08, 0.10, 0.12):
        def by_margin(m, t=target):
            irr = project(Scenario("W", base.growth, base.s_t + m, base.s_t, base.y_post), 2031).irr
            return None if irr is None else irr - t

        def by_growth(g, t=target):
            irr = project(Scenario("W", (g,) * 6, base.p_t, base.s_t, base.y_post), 2031).irr
            return None if irr is None else irr - t
        out["what_must_be_true"][f"irr_5y={target:.2f}"] = {
            "owner_margin_m_T_at_base_growth_and_yield": _r(solve(by_margin, 0.001, 0.60)),
            "constant_growth_at_base_margins_and_yield": _r(solve(by_growth, -0.05, 0.80)),
        }
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    for s in out["scenarios"]:
        print(s["scenario"], s["horizon"], s["status"], "V_N", s["value_per_share_N"], "IRR", s["irr"])


if __name__ == "__main__":
    main()
