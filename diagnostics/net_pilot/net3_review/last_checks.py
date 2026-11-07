import sys
sys.path.insert(0, '/Users/sam/investment-engine/diagnostics/net_pilot')
import valuation_v1 as v
B = {s.name: s for s in v.SCENARIOS}
for label, sc in (('bear growth, p_T .20, s_T .10, y .06 (SBC cut in a bear)', v.Scenario('x', B['BEAR'].growth, .20, .10, .06)),
                  ('base growth, p_T .27, s_T .10, y .04 (peer-mid SBC)', v.Scenario('x', B['BASE'].growth, .27, .10, .04)),
                  ('base, FY27 growth 34% not 30%', v.Scenario('x', (.34,)+B['BASE'].growth[1:], .27, .15, .04)),
                  ('base, FY26 revenue +3% guidance beat', None)):
    if sc is None:
        r = v.project(B['BASE'], 2031, r_q4=845.5*1.03, r_fy26=2963.5+845.5*0.03)
    else:
        r = v.project(sc, 2031)
    print(f'{label:60s} V_N {r.v_n:7.2f} IRR {r.irr:+.4f}')
# probability-weighting illustration (JUDGMENT weights), using V1 frozen V_N plus a 'market-thesis' bull
import datetime as dt
tau = (dt.date(2031,12,31)-v.VALUATION_DATE).days/365.25
mkt = v.project(v.Scenario('m', (.39,.35,.31,.27,.23,.20), .34, .08, .025), 2031).v_n
vals = {'bear':9.87,'base':81.52,'bull':220.31,'market':mkt}
for w in ({'bear':.25,'base':.50,'bull':.20,'market':.05}, {'bear':.15,'base':.45,'bull':.25,'market':.15}):
    ev = sum(vals[k]*w[k] for k in w); print(w, 'E[V_N]', round(ev,1), 'IRR on E[V_N]', round((ev/v.P0)**(1/tau)-1,4))
print('market-thesis V_N', round(mkt,1))
