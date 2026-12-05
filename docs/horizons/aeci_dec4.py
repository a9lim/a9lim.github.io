"""Anthropic's AECI of 4 December 2026 against the figure.

    python aeci_dec4.py      # about a minute

Jared Kaplan's post on pacing the frontier publishes the data behind its AECI chart: every released Claude model,
three internal ones (the newest from 10 November) and OpenAI's record models, on one fit. This compares the new fit
with METR's chart; tests the figure as it stood (fitted through 25 September) on the November model; maps AECI into
measured horizon for each lab on two rulers; and refits the record series three ways: as built (v11), the same
construction with the new AECI (v11_dec4), and METR's pooled ruler with the new AECI (pooled_dec4).

Data: data/anthropic-2026-12-04/ (series.DEC4), with METR's v1.1 file and pooled suite (series.TH, series.POOLED).

opus, 2026-12-04 (claude-opus-5-5)
"""
import contextlib, io, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from series import (AECI, CARD, DEC4, POOLED, TH, CHART, DEC, FIG, METR, V11, names, row, day, v11, v11_dec4, pooled_dec4, v11_frontier, _dec4, _record)
from fit import compare, drift, fit_horizons, fit_hyp, FITS, aicc, loo, t975, hyp_at, dexp_at

hrs = lambda v: f'{2 ** v:,.0f} h' if 2 ** v >= 100 else f'{2 ** v:.3g} h'
def line(x, y):
    """Least squares y = c0 + c1 x: (c0, c1, se of c1, residual sd)."""
    x, y = np.asarray(x, float), np.asarray(y, float); X = np.c_[np.ones_like(x), x]
    b, *_ = np.linalg.lstsq(X, y, rcond=None); r = y - X @ b; s = float(np.sqrt(r @ r / (len(x) - 2)))
    return float(b[0]), float(b[1]), s / float(np.sqrt(((x - x.mean()) ** 2).sum())), s
def per_doubling(c1, se, n):
    q = t975(n - 2) * se
    return f'{1 / c1:.2f} points per doubling (95% {1 / (c1 + q):.2f} to {1 / (c1 - q):.2f})'
def lab_lines(pairs, label):
    """Each lab's line, then one slope with a lab offset: pairs are (lab, AECI, log2 h)."""
    out = {}
    for lab in ('Claude', 'OpenAI'):
        P = [p for p in pairs if p[0] == lab]
        c0, c1, se, sd = line([p[1] - 150 for p in P], [p[2] for p in P]); out[lab] = (c0, c1, se, sd, len(P))
        print(f'  {label}, {lab} ({len(P)}, AECI {min(p[1] for p in P):.1f} to {max(p[1] for p in P):.1f}): {per_doubling(c1, se, len(P))}, '
              f'{hrs(c0)} at 150, scatter {sd:.2f}')
    x = np.array([p[1] - 150 for p in pairs]); y = np.array([p[2] for p in pairs]); g = np.array([p[0] == 'Claude' for p in pairs], float)
    X = np.c_[np.ones_like(x), x, g, g * x]; b, *_ = np.linalg.lstsq(X, y, rcond=None); r = y - X @ b
    cov = (r @ r / (len(x) - 4)) * np.linalg.inv(X.T @ X)
    ratio = out['OpenAI'][1] / out['Claude'][1]
    print(f"  {label}: Claude's slope minus OpenAI's {b[3]:+.3f} doublings per point (se {np.sqrt(cov[3, 3]):.3f}); Claude takes "
          f"{ratio:.2f}x the AECI points per doubling (delta-method se {ratio * np.hypot(out['OpenAI'][2] / out['OpenAI'][1], out['Claude'][2] / out['Claude'][1]):.2f})")
    return out

A = {a[0]: a for a in AECI}                                          # METR's chart: name, date, AECI, kind, record holder
D4 = {k: v for k, v in DEC4.items()}                                 # 4 December: label -> (series, date, AECI)
NOV, SEP = D4['Internal model Nov 2026'], D4['Internal model Sep 2026']

# ======================================================================================================== 1. the new fit
print("=== 1. The 4 December fit against METR's chart (5 November) and Fable 5.2's card (6 November), same models, same dates")
CH_DEC = names(CHART, DEC)
common = [(c, d) for c, d in CH_DEC.items() if c in A and d in D4]
print(f"  {'METR chart':18s} {'date':10s} {'chart':>7s} {'4 Dec':>6s} {'diff':>6s}   card")
card = {lab: v for _, (v, *_, lab, _) in CARD.items()}
for c, d in sorted(common, key=lambda cd: A[cd[0]][1]):
    print(f"  {c:18s} {day(A[c][1])} {A[c][2]:7.2f} {D4[d][2]:6.1f} {D4[d][2] - A[c][2]:+6.2f}   "
          + (f'{card[c]:.2f} ({D4[d][2] - card[c]:+.2f})' if c in card else ''))
same_day = sum(day(A[c][1]) == day(D4[d][1]) for c, d in common)
print(f'  {same_day} of {len(common)} models fall on the same day in both charts')
xo = np.array([A[c][2] for c, d in common]); xn = np.array([D4[d][2] for c, d in common]); hi = xo >= 150
k1, k0 = np.polyfit(xo[hi], xn[hi], 1); sd = float(np.std(xn[hi] - (k0 + k1 * xo[hi]), ddof=2))
to_chart = lambda a: (a - k0) / k1
print(f'  above AECI 150 ({hi.sum()} models): 4 Dec = {k1:.3f} x chart {k0:+.1f}, scatter {sd:.2f}; below 150 the mean difference is '
      f'{np.mean(xn[~hi] - xo[~hi]):+.2f}')
print(f"  so the new fit stretches the top by {(k1 - 1) * 100:.0f}% against the chart; on the chart's scale the November model is "
      f"{to_chart(NOV[2]):.1f} (4 Dec {NOV[2]:.1f}), the September one {to_chart(SEP[2]):.1f} (chart's Model 4 {A['Model 4'][2]:.2f})")

# ======================================================================================================== 2. out of sample
print('\n=== 2. The figure as it stood (v11, fitted through 25 September) at the November model, 10 November')
S0, C0 = v11(); F0 = fit_horizons(S0, C0)
b0v, b1v = F0['map']
def predicted(V, t):
    h, d = V['hyp'], V['dexp']; bt = V['band']['t']
    hv = float(np.ravel(hyp_at(t, h['a'], h['alpha'], h['ts']))[0]); dv = float(np.ravel(dexp_at(t, d['d0'], d['d1'], d['c']))[0])
    band = lambda key: tuple(float(np.interp(t, bt, V['band'][key][:, j])) for j in (0, 1))
    return (hv, band('hyp')), (dv, band('dexp'))
nov_chart = to_chart(NOV[2])
for view, obs, fmt in (('aeci', nov_chart, lambda v: f'{v:.1f}'), ('hours', b0v + b1v * (nov_chart - 150), hrs)):
    (hv, hb), (dv, db) = predicted(F0['views'][view], NOV[1])
    print(f"  {view:5s}: observed {fmt(obs)}; hyperbola {fmt(hv)} ({fmt(hb[0])} to {fmt(hb[1])}), double exponential {fmt(dv)} "
          f"({fmt(db[0])} to {fmt(db[1])}); residual {obs - hv:+.2f} and {obs - dv:+.2f} {'points' if view == 'aeci' else 'doublings'}")
print(f"  (the bands are the curves' 95% bands, not prediction intervals: the series' own scatter about either curve is "
      f"{np.sqrt(F0['views']['hours']['hyp']['sse'] / len(S0)):.2f} doublings rms)")

# ======================================================================================================== 3. the map, by lab
print('\n=== 3. Measured horizon on the 4 December AECI, each lab on its own (OpenAI scored at public settings, Claude at its best internal ones)')
v11k = {k: (v,) for t, v, k, *_ in TH}
FIG_DEC, V11_DEC, METR_DEC = names(FIG, DEC), names(V11, DEC), names(METR, DEC)
lab = lambda d: 'OpenAI' if D4[d][0] == 'oai' else 'Claude'
pv = [(lab(d), D4[d][2], float(np.log2(v11k[k][0] / 60)), d) for k, d in V11_DEC.items() if k in v11k and d in D4]
pp = [(lab(METR_DEC[n]), D4[METR_DEC[n]][2], th[0], METR_DEC[n], t) for n, (t, th) in POOLED.items()]
LV = lab_lines(pv, 'v1.1')
LP = lab_lines(pp, 'pooled')
late = [p for p in pp if p[4] >= 2026.0]
for lb in ('Claude', 'OpenAI'):
    P = [p for p in late if p[0] == lb]; c0, c1, se, sdd = line([p[1] - 150 for p in P], [p[2] for p in P])
    print(f'  pooled, {lb}, released in 2026 only ({len(P)}): {1 / c1:.2f} points per doubling')
print(f"  OpenAI's slope is the same on both rulers ({1 / LV['OpenAI'][1]:.2f}, {1 / LP['OpenAI'][1]:.2f}); Claude's is "
      f"{1 / LV['Claude'][1]:.2f} on v1.1 (to Opus 4.6) and {1 / LP['Claude'][1]:.2f} on the pooled suite (Opus 4.5 to Opus 5.5)")
print('  the newest Claude models through each map (log2 h; the v1.1 map in v1.1 hours, the others in pooled hours):')
for d in ('Opus 5.5', 'Fable 5.2', 'Internal model Sep 2026', 'Internal model Nov 2026'):
    a = D4[d][2] - 150; meas = next((p[2] for p in pp if p[3] == d), None)
    cells = [f"{nm} {hrs(L[0] + L[1] * a)}" for nm, L in (('v1.1 Claude', LV['Claude']), ('pooled Claude', LP['Claude']), ('pooled OpenAI', LP['OpenAI']))]
    print(f"    {d:24s} {D4[d][2]:6.1f}  " + '  '.join(cells) + (f'   measured (pooled) {hrs(meas)}' if meas is not None else ''))
ast = D4['GPT-6.2 Astra'][2]
print(f"  GPT-6.2 Astra scores {ast:.1f}, against Fable 5.2's {D4['Fable 5.2'][2]:.1f}; oeci_routes.py had put it at 168 to 177 through "
      f"METR-calibrated maps and 180 to 183 carried straight onto AECI. Through OpenAI's pooled map: {hrs(LP['OpenAI'][0] + LP['OpenAI'][1] * (ast - 150))}")

# ======================================================================================================== 4. AECI itself
print('\n=== 4. The AECI records themselves, by date')
for lb, keep in (('Claude', lambda s: s != 'oai'), ('OpenAI', lambda s: s == 'oai')):
    rec = _record([row(k, t, aeci=(a,)) for k, (s, t, a) in D4.items() if keep(s)], lambda m: m['aeci'][0])
    t = np.array([m['t'] for m in rec]); y = np.array([m['aeci'][0] for m in rec])
    cells = []
    for lo, hi_ in ((2023, 2025.95), (2025.95, 2027)):
        m = (t >= lo) & (t < hi_); b = np.polyfit(t[m], y[m], 1); cells.append(f'{b[0] / 12:.2f} a month ({m.sum()} records)')
    print(f'  {lb}: before December 2025 {cells[0]}; since, {cells[1]}')
    if lb == 'Claude':
        m = (t >= 2025.95) & (t < NOV[1]); b = np.polyfit(t[m], y[m], 1)
        print(f"    the line through the 2026 records before November ({b[0] / 12:.2f} a month) puts 10 November at {np.polyval(b, NOV[1]):.1f}; "
              f"the November model is {NOV[2]:.1f}")
        for f in FITS:
            g = f(t, y); ex = f" singularity {g['ts']:.2f}" if 'ts' in g else f" break {g['c']:.2f}" if f.__name__ == 'fit_pw' else ''
            print(f"    {g['name']:19s} AICc {aicc(len(t), g['sse'], g['p']):7.2f}  rmse {np.sqrt(g['sse'] / len(t)):.2f}  LOO {loo(t, y, f):.2f}{ex}")

# ======================================================================================================== 5. three constructions
print('\n=== 5. The record series three ways')
runs = {}
runs['v11'] = compare('v11: the figure as built (v1.1 hours, METR\'s chart, through 25 September)', *v11())
SA, CA = v11_dec4()
runs['v11_dec4'] = compare('v11_dec4: the same construction with the 4 December AECI', SA, CA)
SB, CB = pooled_dec4()
runs['pooled_dec4'] = compare("pooled_dec4: METR's pooled suite, the 4 December AECI, Claude's map", SB, CB)
runs['v11_frontier'] = compare("v11_frontier: v1.1 hours, the map through every pair, frontier models only (the figure since 4 December, a9's call)", *v11_frontier())
runs['pooled_dec4, before November'] = compare('pooled_dec4 without the November model', [m for m in SB if m['name'] != 'Internal model Nov 2026'], CB)
for key in ('v11_dec4', 'pooled_dec4'):
    R = runs[key]; V = R['V']
    conv = [(m['name'], p[0]) for m, p in zip(SA if key == 'v11_dec4' else SB, V['points']) if p[3]]
    print(f'  {key}, converted: ' + ', '.join(f'{n} {hrs(v)}' for n, v in conv))
R0 = runs['pooled_dec4, before November']; (hv, hb), (dv, db) = predicted(R0['V'], NOV[1])
obs = runs['pooled_dec4']['V']['points'][-1][0]
print(f"  on the pooled ruler, fitted before it: the November model {hrs(obs)}; hyperbola {hrs(hv)} ({hrs(hb[0])} to {hrs(hb[1])}), "
      f"double exponential {hrs(dv)} ({hrs(db[0])} to {hrs(db[1])})")

# the pooled construction under other maps: both labs on one line, and OpenAI's slope through Claude's centre
def with_map(c0, c1, label):
    """pooled_dec4 with the unmeasured Claude models carried by another line, as fixed values (so the fit's interval carries
    no map uncertainty), the record reselected."""
    conv = [m for m in SB if not m['th']]; val = lambda m: m['th'][0] if m['th'] else c0 + c1 * (m['aeci'][0] - 150)
    rec = _record([*[m for m in [*SB, *CB] if m['th'] and m['t'] >= POOLED['GPT-4o'][0]], *conv], val)
    early = [m for m in SB if m['t'] < POOLED['GPT-4o'][0]]
    return compare(label, [*early, *[row(m['name'], m['t'], (val(m), None, None)) for m in rec]])
cx = [p for p in pp]; c0, c1, *_ = line([p[1] - 150 for p in cx], [p[2] for p in cx])
runs['pooled, both labs\' map'] = with_map(c0, c1, f"pooled_dec4 with one map through both labs ({1 / c1:.2f} points per doubling)")
cc = [p for p in pp if p[0] == 'Claude']; xm = np.mean([p[1] - 150 for p in cc]); ym = np.mean([p[2] for p in cc]); s1 = LP['OpenAI'][1]
runs["pooled, OpenAI's slope"] = with_map(ym - s1 * xm, s1, f"pooled_dec4 with OpenAI's slope ({1 / s1:.2f}) through Claude's centre")

print('\n=== does the date hold still? (fit.drift; tau +1 is a date that always slides later, move is since December 2025)')
for name, R in runs.items():
    if 'before November' in name: continue
    k = min(10, int((R['t'] <= 2025.95).sum()))
    (tau, move), o = drift(R['t'], R['y'], kmin=k)
    cells = '  '.join(f"{g.split()[0]} [{mt:+.2f}; {pt:.3f} | {mm:+.2f}; {pm:.3f}]" for g, ((mt, pt), (mm, pm)) in o.items())
    print(f'  {name}: tau {tau:+.2f}, move {move:+.2f}    {cells}')

# ======================================================================================================== 6. what each says next
print('\n=== 6. The record horizon each curve implies (95% band), pooled_dec4')
VB = runs['pooled_dec4']['V']
for dd in (2027.0, 2027.25, 2027.5):
    (hv, hb), (dv, db) = predicted(VB, dd)
    print(f"  {dd:.2f}: hyperbola {hrs(hv) if np.isfinite(hv) else 'past it'} ({hrs(hb[0])} to {hrs(hb[1]) if np.isfinite(hb[1]) else '∞'}) | "
          f"double exponential {hrs(dv)} ({hrs(db[0])} to {hrs(db[1])})")
g = np.linspace(NOV[1], 2029, 3000)
sep = [t for t in g if predicted(VB, t)[0][1][0] > predicted(VB, t)[1][1][1]]
print(f"  the hyperbola's band clears the double exponential's from {sep[0]:.2f}" if sep else '  the bands overlap to 2029')

# ======================================================================================================== 7. OpenAI's trajectory
print("\n=== 7. OpenAI's models on the same fit: what they add to the map, the record and the curve")
x = np.array([p[1] - 150 for p in pv]); y = np.array([p[2] for p in pv]); g = np.array([p[0] == 'Claude' for p in pv], float)
for nm, X in (('one line', np.c_[np.ones_like(x), x]), ('a lab offset', np.c_[np.ones_like(x), x, g]), ('a lab offset and slope', np.c_[np.ones_like(x), x, g, g * x])):
    b, *_ = np.linalg.lstsq(X, y, rcond=None); r = y - X @ b
    print(f'  v1.1 hours on AECI, both labs, {nm}: AICc {aicc(len(y), r @ r, X.shape[1]):.2f}')
print(f"  OpenAI's v1.1 pairs reach {max(p[1] for p in pv if p[0] == 'OpenAI'):.1f} (Claude's {max(p[1] for p in pv if p[0] == 'Claude'):.1f}); "
      f"the November model through OpenAI's v1.1 line {hrs(LV['OpenAI'][0] + LV['OpenAI'][1] * (NOV[2] - 150))}, through Claude's "
      f"{hrs(LV['Claude'][0] + LV['Claude'][1] * (NOV[2] - 150))}")
SA_val = lambda m: m['th'][0] if m['th'] else runs['v11_dec4']['V']['points'][[s['name'] for s in SA].index(m['name'])][0]
for d in ('GPT-6 Astra', 'GPT-6.2 Astra'):
    s, t, a = D4[d]; best = max(SA_val(m) for m in SA if m['t'] <= t)
    print(f"  {d} ({day(t)}, {a:.1f}) through OpenAI's v1.1 line: {hrs(LV['OpenAI'][0] + LV['OpenAI'][1] * (a - 150))}; the figure's record then {hrs(best)}")
# A linear map keeps a hyperbola's date and every AICc difference, so each lab's AECI record is fitted as it stands.
print("  each lab's AECI record, fitted on AECI (map-free):")
labrec = {}
for lb, keep in (('Claude', lambda s: s != 'oai'), ('Claude released', lambda s: s == 'ant'), ('OpenAI', lambda s: s == 'oai')):
    rec = _record([row(k, t, aeci=(a,)) for k, (s, t, a) in D4.items() if keep(s)], lambda m: m['aeci'][0])
    t = np.array([m['t'] for m in rec]); y = np.array([m['aeci'][0] for m in rec]); labrec[lb] = (t, y)
    F = {f.__name__: f(t, y) for f in FITS}; A_ = {k: aicc(len(t), f['sse'], f['p']) for k, f in F.items()}
    h = F['fit_hyp']; r = y - h['pred'](t); rng = np.random.default_rng(7)
    D = np.array([fit_hyp(t, h['pred'](t) + rng.choice(r, len(r)))['ts'] for _ in range(400)])
    with contextlib.redirect_stdout(io.StringIO()): (tau, move), _ = drift(t, y, kmin=min(8, int((t <= 2025.95).sum())))
    print(f"    {lb:16s} {len(t):2d} records: hyperbola {h['ts']:.2f} (residual bootstrap {np.quantile(D, .025):.2f} to {np.quantile(D, .975):.2f}), "
          f"AICc lead {min(v for k, v in A_.items() if k != 'fit_hyp') - A_['fit_hyp']:+.1f}, drift tau {tau:+.2f}")
def joint(ts, recs):
    out = 0.0
    for t, y in recs:
        X = np.c_[np.ones_like(t), -np.log2(np.maximum(ts - t, 1e-9))]; b, *_ = np.linalg.lstsq(X, y, rcond=None); out += float(((y - X @ b) ** 2).sum())
    return out
for cl in ('Claude', 'Claude released'):
    R2 = [labrec[cl], labrec['OpenAI']]; n = sum(len(t) for t, _ in R2)
    grid = np.linspace(2026.95, 2040, 2600); S2 = np.array([joint(s, R2) for s in grid]); i = S2.argmin(); ok = grid[n * np.log(S2 / S2[i]) <= 3.84]
    sep2 = sum(fit_hyp(t, y)['sse'] for t, y in R2)
    print(f"  one date for {cl} and OpenAI: {grid[i]:.2f} (profile 95% {ok.min():.2f} to {ok.max():.2f}); AICc against a date each "
          f"{aicc(n, S2[i], 5) - aicc(n, sep2, 6):+.1f}")
print("  OpenAI's v1.1 pairs against Claude's line (measured minus line, doublings; Claude's own scatter "
      f"{LV['Claude'][3]:.2f}): " + ', '.join(f"{p[3]} {p[2] - (LV['Claude'][0] + LV['Claude'][1] * (p[1] - 150)):+.2f}"
                                            for p in sorted(pv, key=lambda p: p[1]) if p[0] == "OpenAI"))
Sf = [row(m['name'], m['t'], m['th'], _dec4(m['name'], openai=True) if m['th'] else m['aeci']) for m in SA]   # v11_dec4, OpenAI scored
with contextlib.redirect_stdout(io.StringIO()): Rb = compare('both', Sf, CA)
h = Rb['V']['hyp']; nov_b = [p[0] for m, p in zip(Sf, Rb['V']['points']) if m['name'] == 'Internal model Nov 2026'][0]
print(f"  v11_dec4 with its seven OpenAI pairs in the map ({Rb['F']['map_n']} pairs, {1 / Rb['F']['map'][1]:.2f} points per doubling): "
      f"{h['ts']:.2f} ({h['low']:.2f} to {h['high']:.2f}), AICc lead {Rb['lead']:+.1f}; the November model {hrs(nov_b)}")
