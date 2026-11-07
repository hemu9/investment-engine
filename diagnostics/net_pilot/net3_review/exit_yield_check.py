# Implied discount rate of V1 exit yields, given V1's own FY2032 growth, under a fade assumption (JUDGMENT):
# FCF grows at g0 in year 1 after exit, fading linearly to g_inf over `fade` years, then g_inf forever.
def value(r, g0, g_inf=0.04, fade=10):
    pv, f, disc = 0.0, 1.0, 1.0
    gs = [g0 + (g_inf-g0)*k/fade for k in range(fade)]
    for k in range(fade):
        disc /= (1+r); pv += f*disc; f *= (1+gs[k])
    # Gordon tail at g_inf, valued at end of fade
    pv += f*disc/(r-g_inf)  # f is FCF of year fade+1 discounted by disc at year fade
    return pv  # value per 1 of FCF in year 1 (FY2032)
def implied_r(y, g0, **kw):
    lo, hi = 0.041, 0.40
    for _ in range(200):
        m=(lo+hi)/2
        if 1/value(m, g0, **kw) < y: lo=m
        else: hi=m
    return (lo+hi)/2
for name, y, g in (('BEAR',0.06,0.08),('BASE',0.04,0.14),('BULL',0.03,0.18)):
    for fade in (5,10):
        for ginf in (0.03,0.04):
            print(name, f'y={y:.1%} g2032={g:.0%} fade={fade}y g_inf={ginf:.0%} -> implied r = {implied_r(y,g,g_inf=ginf,fade=fade):.2%}')
for r in (0.08,0.09,0.10):
    for name,g in (('BASE',0.14),('BULL',0.18)):
        print(f'exit yield consistent with r={r:.0%}, {name} g2032={g:.0%}, fade 10y to 4%: {1/value(r,g):.2%}')
