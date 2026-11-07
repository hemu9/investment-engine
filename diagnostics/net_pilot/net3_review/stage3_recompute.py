"""NET-3 recomputations. Imports V1 project(); never calls main(); writes nothing in the repo."""
import sys, datetime as dt
sys.path.insert(0, '/Users/sam/investment-engine/diagnostics/net_pilot')
import valuation_v1 as v

B = {s.name: s for s in v.SCENARIOS}
def irr(sc, **kw):
    r = v.project(sc, 2031, **kw); return r

print('--- 0. reproduce frozen 5y results')
for n in ('BEAR','BASE','BULL'):
    r = irr(B[n]); print(n, round(r.v_n,2), round(r.irr,4), 'cash_N', round(r.cash_end,1))

# ---- 1. SBC as dilution at a market price path (consistent alternative to the buyback-at-fair-value equivalence)
def dilution_variant(sc, price_path, tax_terminal=0.0, s_override=None):
    p26, s26 = v.P_2026, v.S_2026
    margins = {2026: (p26, s26)}
    for y in v.YEARS:
        w = min(1.0, (y-2026)/5)
        st = sc.s_t if s_override is None else s_override
        margins[y] = (p26 + w*(sc.p_t-p26), s26 + w*(st-s26))
    rev = {2026: v.R_Q4_2026}; r = v.R_FY2026
    for g, y in zip(sc.growth, v.YEARS): r *= (1+g); rev[y] = r
    cash = v.CASH0; shares = v.S0; units_total = 0.0
    for y in (2026, 2027, 2028, 2029, 2030, 2031):
        p, s = margins[y]; f = 0.25 if y == 2026 else 1.0
        repaid = sum(n.principal for n in v.NOTES if n.maturity.year == y)
        cash = cash*(1+v.INTEREST*f) + rev[y]*p - repaid      # pre-SBC cash
        u = rev[y]*s/price_path(y); units_total += u; shares += u
    p1, s1 = margins[2032]
    tv = rev[2032]*(p1 - s1 - tax_terminal)/sc.y_post        # terminal still charges post-2031 grants (exit at intrinsic)
    e = tv + cash
    vn = v.per_share(e, shares, v.NOTES)
    tau = (dt.date(2031,12,31)-v.VALUATION_DATE).days/365.25
    return vn, (vn/v.P0)**(1/tau)-1, units_total, shares

print('\n--- 1. future grants as dilution at market price P_t (terminal unchanged)')
for n in ('BEAR','BASE','BULL'):
    sc = B[n]; vn_v1 = irr(sc).v_n
    for label, path in (('P_t = 268.75 flat', lambda y: v.P0),
                        ('P_t geometric 268.75 -> V1 V_N', lambda y, vn=vn_v1: v.P0*(vn/v.P0)**((y-2026+0.5)/5.15)),
                        ('P_t +10%/yr from 268.75', lambda y: v.P0*1.10**(y-2026+0.5))):
        vn, i, u, sh = dilution_variant(sc, path)
        print(f'{n:4s} {label:34s} V_N {vn:7.2f}  IRR {i:+.4f}  new units {u:6.1f}M  ({u/v.S0:.1%} of S0)')

# ---- 2. normalized terminal cash tax (V1 has no explicit tax; p_T anchor has ~0 tax)
print('\n--- 2. terminal tax drag (pp of revenue removed from FY2032 owner FCF), V1 otherwise')
for n in ('BASE','BULL'):
    sc = B[n]
    for t in (0.02, 0.03, 0.04):
        sc2 = v.Scenario(n, sc.growth, sc.p_t - t, sc.s_t, sc.y_post)   # approximation: whole path shifted
        r = irr(sc2); print(n, f'tax {t:.0%}', round(r.v_n,2), round(r.irr,4))

# ---- 3. peer-style SBC end-points and market-style exit yields
print('\n--- 3. alternative end-points (judgment), V1 mechanics')
alts = [
 ('BASE growth, p_T .30, s_T .10, y .035', v.Scenario('x', B['BASE'].growth, .30, .10, .035)),
 ('BASE growth, p_T .30, s_T .10, y .030', v.Scenario('x', B['BASE'].growth, .30, .10, .030)),
 ('BULL growth, p_T .34, s_T .08, y .030', v.Scenario('x', B['BULL'].growth, .34, .08, .030)),
 ('BULL growth, p_T .34, s_T .08, y .025', v.Scenario('x', B['BULL'].growth, .34, .08, .025)),
 ('BULL growth, p_T .36, s_T .06, y .025', v.Scenario('x', B['BULL'].growth, .36, .06, .025)),
 ('g 35% flat x6, p_T .34, s_T .08, y .025', v.Scenario('x', (.35,)*6, .34, .08, .025)),
 ('g 39,35,31,27,23,20, p_T .34, s_T .08, y .025', v.Scenario('x', (.39,.35,.31,.27,.23,.20), .34, .08, .025)),
]
for label, sc in alts:
    r = irr(sc); print(f'{label:48s} V_N {r.v_n:7.2f}  IRR {r.irr:+.4f}')
print('  same, with interim grants as dilution at flat 268.75:')
for label, sc in alts:
    vn, i, u, sh = dilution_variant(sc, lambda y: v.P0); print(f'{label:48s} V_N {vn:7.2f}  IRR {i:+.4f}')

# ---- 4. my Stage 1 assumptions inside V1 mechanics (closest mapping: p_T and s_T at FY2031 endpoints)
print('\n--- 4. Stage-1 assumptions mapped into V1 (approximate: V1 interpolates linearly from 11%/25%)')
mine = {'bear': v.Scenario('b', (.24,.19,.16,.14,.12,.10), .20, .16, .05),
        'base': v.Scenario('m', (.30,.26,.23,.20,.18,.16), .26, .12, .0375),
        'bull': v.Scenario('u', (.33,.30,.27,.24,.21,.18), .31, .08, .0275)}
for k, sc in mine.items():
    r = irr(sc); print(k, round(r.v_n,2), round(r.irr,4))

# ---- 5. 3-year horizon on N = 2029 vs 5-year
print('\n--- 5. horizon sensitivity: exit at end-FY2032 (6.15y) with FY2033 = FY2032 growth repeated? not modelled by V1; skip')
