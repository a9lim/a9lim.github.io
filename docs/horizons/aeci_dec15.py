"""Anthropic's 15 December AECI, bridged: which curve the record follows, and which forecasts it from a trimmed record.

    python aeci_dec15.py      # about three minutes

a9's questions, 2026-12-15. The 15 December post publishes the 11 December refit as numbers (series.DEC15); it scores
only Claude models, so everything else is bridged from the 4 December fit (series.BRIDGE, series.v11_bridged). On that
series, in each view (hours: log2 h, AECI-only models through the map; AECI: horizon-only models through its inverse):

1. The figure refitted: map, date, interval, the hyperbola's AICc lead.
2. Three forms a9 asked about, beside the plain exponential and one slope change for scale: the hyperbola, the double
   exponential, and an exponential whose doubling time shifts twice (fit.fit_pw2: two joined kinks, knots searched on a
   0.05-yr grid, half a year apart, two dates after each). AICc and Akaike weights, BIC, leave-one-out. Knots count as
   one parameter each, which flatters the break models.
3. Each against histories simulated from another (record holders only, the fit's own noise): how often a history drawn
   from one form fits as much better or worse than the other as the real record does.
4. Trimmed fits: cut the record after each point from o1 (December 2024) on, fit each form to what's left, and score its
   forecasts of every later point. Errors in doublings (AECI points in the AECI view); + means the form ran low. A
   hyperbola whose date falls before a later point has no forecast there; those count as misses, apart.
5. The hyperbola's date from each cut, and the drift test (fit.drift): does the date hold still as the record grows?
6. What each form says next, fitted to the whole record.

The map's pairs all date to March 2026 or before, so a cut never changes how a later point converts; a forecast is
scored against the reading the map gives today.

opus, 2026-12-15 (claude-opus-5-5)
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import series
from series import day
from fit import fit_horizons, fit_lin, fit_pw, fit_pw2, fit_dexp, fit_hyp, hyp, dexp, breaks, aicc, loo, drift, PW2_GRID

FORMS = (fit_hyp, fit_dexp, fit_pw2)                     # a9's three
CONTEXT = (fit_lin, fit_pw)
NAMES = {'hyperbolic': 'hyperbola', 'double exponential': 'double exponential', 'two slope changes': 'two shifts',
         'exponential': 'exponential', 'one slope change': 'one shift'}

def data(B=2000):
    """The bridged series in both views: dict(rows, cal, F (fit_horizons), t, y={view: array})."""
    rec, cal = series.v11_bridged()
    F = fit_horizons(rec, cal, B=B)
    t = np.array([m['t'] for m in rec])
    return dict(rec=rec, cal=cal, F=F, t=t, y={v: F['views'][v]['y'] for v in ('hours', 'aeci')})

def months(per_year): return 12 / per_year

def describe(f, t):
    n = f['name']
    if n == 'hyperbolic': return f"date {f['ts']:.2f}"
    if n == 'double exponential':
        d0, d1 = f['b']; g = lambda s: d1 * f['c'] * np.exp(f['c'] * (s - 2019))
        return f"rate x{np.exp(f['c']):.2f} a year; at the last point {g(t.max()):.1f}/yr"
    if n == 'two slope changes':
        (c1, c2), b = f['c'], f['b']; s1, s2, s3 = b[1], b[1] + b[2], b[1] + b[2] + b[3]
        return f"{s1:.2f}/yr to {day(c1)}, {s2:.2f} to {day(c2)}, then {s3:.2f}"
    if n == 'one slope change': return f"{f['b'][1]:.2f}/yr to {day(f['c'])}, then {f['b'][1] + f['b'][2]:.2f}"
    return f"{f['b'][1]:.2f}/yr"

# ---------- 3. one form against histories from another
def simulate(f, t, n, rng):
    sd = np.sqrt(f['sse'] / (len(t) - f['p']))
    return np.maximum.accumulate(f['pred'](t) + rng.normal(0, sd, (n, len(t))), axis=1)

def sse_rows(name, t, Y):
    if name == 'hyperbolic': return hyp(t, Y)[3]
    if name == 'double exponential': return dexp(t, Y)[3]
    g = np.arange(t.min() + 0.25, t.max() - 0.15 + 1e-9, PW2_GRID['step'])
    return breaks(t, Y, 2, g, PW2_GRID['min_gap'], PW2_GRID['min_pts'])[0]
P = {'hyperbolic': 3, 'double exponential': 3, 'two slope changes': 6}

def versus(t, y, Fd, a, b, n=400, seed=15):
    """dA = AICc(a) - AICc(b) on the record; its distribution under histories from a and from b. Returns (dA, share of
    a-histories with dA at least as large, share of b-histories with dA at most as large): a small first share says the
    record favors b more than a's own histories do; a small second, the reverse."""
    N = len(t); d = lambda Y: aicc(N, sse_rows(a, t, Y), P[a]) - aicc(N, sse_rows(b, t, Y), P[b])
    obs = float(d(y[None])[0]); rng = np.random.default_rng(seed)
    da, db = d(simulate(Fd[a], t, n, rng)), d(simulate(Fd[b], t, n, rng))
    return obs, float(np.mean(da >= obs)), float(np.mean(db <= obs)), float(np.median(da)), float(np.median(db))

# ---------- 4. trimmed fits
def trimmed(t, y, k0, forms=FORMS + CONTEXT):
    """For each cut k (fit on the first k points, k >= k0): each form's fit and its forecast error at every later point.
    -> list of dict(k, t_cut, fits={name: f}, err={name: array over later points}, past={name: bool array})."""
    out = []
    for k in range(k0, len(t)):
        fits, err, past = {}, {}, {}
        for fitter in forms:
            f = fitter(t[:k], y[:k]); nm = f['name']; fits[nm] = f
            later = t[k:]
            p = later >= f['ts'] if nm == 'hyperbolic' else np.zeros(len(later), bool)
            e = y[k:] - f['pred'](later); e[p] = np.nan
            err[nm], past[nm] = e, p
        out.append(dict(k=k, t_cut=float(t[k - 1]), fits=fits, err=err, past=past))
    return out

def score(T, t, name, since=-np.inf, until=np.inf, ahead=np.inf):
    """RMSE and bias over (cut, later point) pairs: cuts dated in [since, until), points within `ahead` years of the cut.
    -> (rmse, bias, n, misses past the hyperbola's date)."""
    e, miss = [], 0
    for r in T:
        if not (since <= r['t_cut'] < until): continue
        m = (t[r['k']:] - r['t_cut']) <= ahead
        e += list(r['err'][name][m & ~r['past'][name]]); miss += int((r['past'][name] & m).sum())
    e = np.array(e)
    return (float(np.sqrt(np.mean(e ** 2))) if len(e) else np.nan, float(np.mean(e)) if len(e) else np.nan, len(e), miss)

def wins(T, t, ahead, names, since=-np.inf, until=np.inf):
    """How often each form has the smallest RMSE over a cut's later points within `ahead` years (cuts with a forecast
    from every form at every such point)."""
    c = dict.fromkeys(names, 0)
    for r in T:
        if not (since <= r['t_cut'] < until): continue
        m = (t[r['k']:] - r['t_cut']) <= ahead
        if not m.any() or any(r['past'][nm][m].any() for nm in names): continue
        rm = {nm: np.sqrt(np.mean(r['err'][nm][m] ** 2)) for nm in names}; c[min(rm, key=rm.get)] += 1
    return c


if __name__ == '__main__':
    br = series.BRIDGE
    print(f"0. The bridge: 15 Dec = {br['p']:.4f} x 4 Dec {br['q']:+.2f}, through {br['n']} Claude models from {br['lo']} to "
          f"{br['hi']} (scatter {br['sd']:.2f}), for the models the new fit doesn't score; the map's pairs go up to {br['top']}")
    for nm in ('GPT-4 Turbo', 'GPT-4o', 'o1-preview', 'o1', 'o3', 'GPT-5', 'GPT-5.2', 'GPT-5.4', 'GPT-6.2 Astra'):
        print(f"   {nm:14s} {series.DEC4[series.FIG_DEC[nm]][2]:6.1f} -> {series.aeci15(nm):6.1f}")

    D = data(); F, t, rec = D['F'], D['t'], D['rec']
    print(f"\n1. The figure on the bridged series: {len(rec)} points, map {1 / F['map'][1]:.2f} AECI points a doubling "
          f"(n={F['map_n']}, scatter {F['map_sd']:.2f} doublings)")
    for v in ('hours', 'aeci'):
        h, d = F['views'][v]['hyp'], F['views'][v]['dexp']; n = len(t)
        print(f"   {v:5s} view: date {h['ts']:.2f} (95% {h['low']:.2f} to {h['high']:.2f}), hyperbola's lead over the double "
              f"exponential {aicc(n, d['sse'], 3) - aicc(n, h['sse'], 3):+.1f} AICc")

    for v in ('hours', 'aeci'):
        y = D['y'][v]; n = len(t); unit = 'doublings' if v == 'hours' else 'AECI points'
        print(f"\n2. The forms on the whole record, {v} view (rmse and leave-one-out in {unit})")
        Fd = {}
        for fitter in FORMS + CONTEXT:
            f = fitter(t, y); Fd[f['name']] = f
            f['aicc'] = aicc(n, f['sse'], f['p']); f['bic'] = n * np.log(f['sse'] / n) + (f['p'] + 1) * np.log(n)
        best = min(f['aicc'] for f in Fd.values())
        w = {k: np.exp(-(f['aicc'] - best) / 2) for k, f in Fd.items()}; w3 = {k: w[k] for k in P}
        for k, f in Fd.items():
            print(f"   {NAMES[k]:18s} p={f['p']}  rmse {np.sqrt(f['sse'] / n):.3f}  AICc {f['aicc']:7.2f} (+{f['aicc'] - best:5.2f})  "
                  f"BIC {f['bic']:7.2f}  LOO {loo(t, y, {'hyperbolic': fit_hyp, 'double exponential': fit_dexp, 'two slope changes': fit_pw2, 'exponential': fit_lin, 'one slope change': fit_pw}[k]):.3f}  "
                  f"weight {w[k] / sum(w.values()):.2f} of five, {w3[k] / sum(w3.values()) if k in w3 else float('nan'):.2f} of three   {describe(f, t)}")
        if v == 'hours':
            print('\n3. Each form against histories simulated from another (hours view, 400 each)')
            for a, b in (('double exponential', 'hyperbolic'), ('two slope changes', 'hyperbolic'), ('double exponential', 'two slope changes')):
                obs, pa, pb, ma, mb = versus(t, y, Fd, a, b)
                print(f"   AICc({NAMES[a]}) - AICc({NAMES[b]}) = {obs:+.2f}; {NAMES[a]} histories: median {ma:+.2f}, {pa:.0%} at least "
                      f"this; {NAMES[b]} histories: median {mb:+.2f}, {pb:.0%} at most this")

    k0 = int(np.searchsorted(t, series.yr('2024-12-05'))) + 1           # the first cut: the record through o1
    for v in ('hours', 'aeci'):
        y = D['y'][v]; unit = 'doublings' if v == 'hours' else 'AECI points'
        T = trimmed(t, y, k0)
        print(f"\n4. Trimmed fits, {v} view: cut after each point from {rec[k0 - 1]['name']} ({day(t[k0 - 1])}) on; "
              f"rmse, bias ({unit}; + = ran low), n; misses past the hyperbola's date")
        for era, since, until in (('every cut', -np.inf, np.inf), ('cuts in 2025 and before', -np.inf, 2026.0), ('cuts in 2026', 2026.0, np.inf)):
            for ahead, lab in ((0.25, 'within 3 months'), (0.5, 'within 6 months'), (np.inf, 'every later point')):
                cells = []
                for nm in [f(t[:5], y[:5])['name'] for f in FORMS + CONTEXT]:
                    r_, b_, n_, m_ = score(T, t, nm, since, until, ahead)
                    cells.append(f"{NAMES[nm]} {r_:.2f} ({b_:+.2f}){f' {m_} miss' if m_ else ''}")
                print(f"   {era:24s} {lab:17s} n={score(T, t, 'exponential', since, until, ahead)[2]:3d}  " + ' | '.join(cells))
            print(f"   {'':24s} best of the three by cut, within 6 months: " + ', '.join(f'{NAMES[k]} {c}' for k, c in wins(T, t, 0.5, list(P), since, until).items()))
        print(f"   the last point ({rec[-1]['name']}, {day(t[-1])}, {y[-1]:.2f}) from each cut (+ = ran low):")
        for r in T:
            c = '  '.join(f"{NAMES[nm][:10]:10s} {('past' if r['past'][nm][-1] else format(r['err'][nm][-1], '+6.2f')):>6s}" for nm in P)
            h = r['fits']['hyperbolic']['ts']
            print(f"     cut {day(r['t_cut'])} ({rec[r['k'] - 1]['name'][:24]:24s}) error {c}   hyperbola's date {h:.2f}")

    print('\n5. The drift test, hours view (fit.drift; Kendall tau of the date against the cut, and its move since December 2025)')
    obs, sims = drift(t, D['y']['hours'], kmin=k0, fitters=(fit_dexp, fit_pw2, fit_hyp))
    print(f"   tau {obs[0]:+.2f}, moved {obs[1]:+.2f} yr; " + '; '.join(f"{NAMES[k]} histories: median tau {s[0][0]:+.2f} ({s[0][1]:.0%} at or below), "
          f"move {s[1][0]:+.2f} ({s[1][1]:.0%})" for k, s in sims.items()))

    print('\n6. What each says next, fitted to the whole record: record horizon (hours view) and AECI (AECI view)')
    for v, fmt in (('hours', lambda x: format(2 ** x, ',.0f') + ' h'), ('aeci', lambda x: format(x, '.1f'))):
        y = D['y'][v]
        for fitter in FORMS:
            f = fitter(t, y)
            cells = '  '.join(f"{s:.2f}: {'past its date' if f['name'] == 'hyperbolic' and s >= f['ts'] else fmt(float(f['pred'](s)))}"
                              for s in (2027.0, 2027.12, 2027.25, 2027.5, 2027.75, 2028.0))
            print(f"   {v:5s} {NAMES[f['name']]:18s} {cells}")
