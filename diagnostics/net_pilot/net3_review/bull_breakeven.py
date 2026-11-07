import sys
sys.path.insert(0, '/Users/sam/investment-engine/diagnostics/net_pilot')
import valuation_v1 as v
B = {s.name: s for s in v.SCENARIOS}
def solve(f, lo, hi):
    for _ in range(200):
        m=(lo+hi)/2
        if f(m) < 0: lo=m
        else: hi=m
    return (lo+hi)/2
bull, base = B['BULL'], B['BASE']
# bull: owner margin needed for IRR 0 at y=3% (s_T fixed 12%, p_T varies)
m0 = solve(lambda m: v.project(v.Scenario('x', bull.growth, bull.s_t+m, bull.s_t, bull.y_post), 2031).irr, 0.05, 0.6)
print('BULL owner margin m_T for 0% at y=3%:', round(m0,4))
m10 = solve(lambda m: v.project(v.Scenario('x', bull.growth, bull.s_t+m, bull.s_t, bull.y_post), 2031).irr-0.10, 0.05, 0.9)
print('BULL owner margin m_T for 10% at y=3%:', round(m10,4))
for y in (0.0214, 0.025, 0.0272):
    r = v.project(v.Scenario('x', bull.growth, bull.p_t, bull.s_t, y), 2031); print('BULL at y', y, round(r.v_n,2), round(r.irr,4))
for y in (0.0255, 0.0323):
    r = v.project(v.Scenario('x', base.growth, base.p_t, base.s_t, y), 2031); print('BASE at y', y, round(r.v_n,2), round(r.irr,4))
# s_T needed for bull 0% (p_T fixed 32%)
s0 = solve(lambda s: -v.project(v.Scenario('x', bull.growth, bull.p_t, s, bull.y_post), 2031).irr, 0.0, 0.12)
print('BULL s_T for 0% with p_T 32%, y 3%:', round(s0,4))
# Starting point sensitivity: FY2026 s=0.20 (expense) instead of 0.25 (grant), base and bull
for n in ('BASE','BULL'):
    r = v.project(B[n], 2031, s26=0.20); print(n, 's26=0.20', round(r.v_n,2), round(r.irr,4))
# Horizon timing: tau measured to 2031-12-31 (5.15y). If valued at 5.0y (2031-11-06) the same V_N:
import datetime as dt
for n in ('BEAR','BASE','BULL'):
    r = v.project(B[n], 2031); print(n, 'IRR at tau=5.0', round((r.v_n/v.P0)**(1/5)-1,4))
