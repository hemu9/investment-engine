# Stage 1 independent rough return. No V1 code imported.
P0 = 268.75
FY26 = 2963.5   # guidance midpoint, $M (Q21)
# diluted share base (M): basic 358.24 + options treasury 4.32*(1-31.56/268.75) + outstanding RSU/PSU 8.614
shares = 358.24 + 4.32*(1-31.56/268.75) + 8.614
cash0 = 5128.7; conv = 4500.0
scen = {
 'bear': dict(g=[.24,.19,.16,.14,.12,.10], m_pre=[.16,.17,.18,.19,.20,.21], sbc=[.20,.19,.18,.17,.16,.15], y=0.05),
 'base': dict(g=[.30,.26,.23,.20,.18,.16], m_pre=[.18,.20,.22,.24,.26,.27], sbc=[.20,.18,.16,.14,.12,.11], y=0.0375),
 'bull': dict(g=[.33,.30,.27,.24,.21,.18], m_pre=[.20,.23,.26,.29,.31,.33], sbc=[.19,.16,.13,.10,.08,.07], y=0.0275),
}
for k,s in scen.items():
    rev=[FY26]
    for g in s['g']: rev.append(rev[-1]*(1+g))
    # FY27..FY32 post-SBC FCF (SBC treated as cash cost; share count held flat)
    fcf=[r*(mp-sb) for r,mp,sb in zip(rev[1:],s['m_pre'],s['sbc'])]
    # cash accumulation Q4'26 (ignore) + FY27..FY31 post-SBC FCF, plus after-tax interest ~3% on opening cash
    net = cash0-conv
    for f in fcf[:5]:
        net += f + 0.03*max(net,0)
    ev = fcf[5]/s['y']
    eq = ev+net
    ps = eq/shares
    irr = (ps/P0)**(1/5)-1
    print(f"{k}: FY32 rev {rev[-1]:,.0f}  FY32 post-SBC FCF {fcf[5]:,.0f} ({s['m_pre'][5]-s['sbc'][5]:.0%})  exit value {ev:,.0f}  net cash end-31 {net:,.0f}  shares {shares:.1f}  per share {ps:,.1f}  5y IRR {irr:+.1%}")
# hurdle: what FY32 post-SBC FCF needed for 10%/yr at base yield
need = P0*1.10**5*shares
print('equity needed at exit for 10%/yr:', round(need), 'M; per share', round(P0*1.1**5,1))
for y in (0.025,0.03,0.0375):
    print(f' at exit yield {y:.2%}: FY32 post-SBC FCF needed {need*y:,.0f}M')
# market-convention cross-check: base scenario valued on pre-SBC FCF at 25x
