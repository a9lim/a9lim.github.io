"""Anthropic's 11 December 2026 AI R&D risk update and the Jones et al. working paper, against the figure.

    python risk_dec11.py

Sources, in data/anthropic-2026-12-11/ (ignored):
- aird-risk-update.pdf: Anthropic's AI R&D Risk Update, https://www.anthropic.com/dec-2026-aird-risk-update (it resolves
  to assets.claude.com/5138206ba4bff1f425c849a6198b806a4d962ad5.pdf). Its Figure 2.1.1.A (figure-2.1.1.A.png, the
  raster on page 8) is a refit after an audit of the benchmark data, published only as that picture: 2.17x slope change
  (95% 1.74 to 2.67), 15.0 points a year before October 2025 and 32.6 since.
- working-paper-2026-04.pdf: C. I. Jones, Hermle, B. F. Jones, Korinek, Tonetti and McCrory, "Recursive Self-Improvement
  and the Pace of AI Progress", https://www.anthropic.com/research/working-papers/2026-04, summarized in
  https://www.anthropic.com/research/acceleration-in-ai-capabilities. It runs on the 4 December AECI (its Figure 1
  note), the scores the figure already carries.
- risk-report-updates.html, acceleration-post.html, alignment-risk-update.pdf: the posts and the companion update.

1. Reads Figure 2.1.1.A: axes from its gridlines and tick marks, each marker by template match near a hand-placed
   guess. 3.5 Sonnet, the scale's anchor, reads 130.00, and every date the figure shares with the 4 December chart reads
   within two days of it.
2. The new scores beside the 4 December ones.
3. The figure refitted on them: the same rows; then the two new frontier models (Model 2 early, Model 6), with Opus 5
   dropping below Model 2 early; then the early Mythos Preview, which now has an AECI, as a sixteenth map pair. OpenAI's
   AECI stays the 4 December fit's, since the figure scores no OpenAI model; its old Claude models moved by at most 0.5.
4. The paper's estimating equation (10), d ln dAECI/dt = a + b dAECI, fitted by least squares to the AECI path of
   Claude's frontier, at the paper's a = lambda g_kappa (Table D1, s_K = 0.75, g_kappa = 1.38) and at a = 0. The
   figure's hyperbola in the AECI view is (10) at a = 0 with b = ln 2 / alpha; its double exponential is b = 0.
5. (10) profiled over a on the figure's own AECI-view series, 2019 to 2026, on the same built on METR's pooled ruler
   (series.pooled_dec4), and on Claude's frontier alone.

opus, 2026-12-12 (claude-opus-5-5)
"""
import copy, datetime as dt, math, os, sys
import numpy as np
from PIL import Image
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import series
from fit import fit_horizons, fit_pw, aicc

DATA = os.path.join(HERE, 'data', 'anthropic-2026-12-11')
FIG = os.path.join(DATA, 'figure-2.1.1.A.png')

# ---------- 1. the figure
GUESS = {   # label in the figure -> (x, y) pixel guess; '*' marks a hollow point (below the internal frontier)
    '3 Opus': (193, 1058), '3.5 Sonnet': (378, 1009), '3.5 Sonnet (new)': (578, 985), '3.7 Sonnet': (804, 920),
    'Opus 4': (957, 892), 'Sonnet 4.5': (1174, 859), 'Opus 4.5': (1273, 824), 'Opus 4.6': (1386, 775),
    'Mythos Preview early': (1439, 719), 'Mythos Preview': (1500, 689), 'Mythos 5': (1606, 669), 'Model 2 early': (1673, 652),
    'Opus 5*': (1685, 660), 'Model 2': (1720, 619), 'Mythos 5.1*': (1737, 631), 'Opus 5.5': (1777, 604),
    'Mythos 5.2': (1799, 586), 'Model 4': (1805, 567), 'Model 5*': (1849, 582), 'Model 6': (1877, 552), 'Model 7': (1884, 516)}

def _runs(idx):
    return [float(g.mean()) for g in np.split(idx, np.where(np.diff(idx) > 1)[0] + 1) if len(g)]

def read_figure(path=FIG):
    """{label: (decimal year, AECI, hollow)} off the figure's pixels."""
    im = np.asarray(Image.open(path).convert('RGB')).astype(int)
    g = im[:, 300:1900]; m = g.mean(2)
    grey = (np.abs(g - m[..., None]).max(2) < 6) & (m > 200) & (m < 245)
    gy = [y for y in _runs(np.where(grey.mean(1) > 0.5)[0]) if y < 1150]        # the gridlines, 200 down to 120
    gv = [200 - 10 * i for i in range(len(gy))]
    dark = im.mean(2) < 120
    axis = max(range(1100, im.shape[0]), key=lambda r: dark[r, 200:1900].mean())
    tx = _runs(np.where(dark[axis + 3:axis + 12, 160:1950].mean(0) > 0.6)[0] + 160)   # ticks: Apr 2024 .. Oct 2026
    td = [series.yr(dt.date(2024 + (3 + 3 * i) // 12, (3 + 3 * i) % 12 + 1, 1)) for i in range(len(tx))]
    assert len(gy) == 9 and len(tx) == 11, (gy, tx)
    def year(x):   # linear past either end, on the nearest interval
        if x < tx[0]: return td[0] + (x - tx[0]) * (td[1] - td[0]) / (tx[1] - tx[0])
        if x > tx[-1]: return td[-1] + (x - tx[-1]) * (td[-1] - td[-2]) / (tx[-1] - tx[-2])
        return float(np.interp(x, tx, td))
    yy, xx = np.mgrid[-14:15, -14:15]; r2 = xx ** 2 + yy ** 2
    disk, ring, inner = r2 <= 81, (r2 >= 56) & (r2 <= 110), r2 <= 25
    out = {}
    for label, (gx, gy0) in GUESS.items():
        hollow = label.endswith('*'); c0 = im[gy0 - 1:gy0 + 2, gx - 1:gx + 2].reshape(-1, 3).mean(0)
        def score(cx, cy):
            P = im[cy - 14:cy + 15, cx - 14:cx + 15]
            if hollow: return (P.mean(2) < 170)[ring].mean() + (P.mean(2) > 235)[inner].mean()
            return (np.abs(P - c0).max(2) < 40)[disk].mean()
        S = [(score(gx + dx, gy0 + dy), gx + dx, gy0 + dy) for dy in range(-10, 11) for dx in range(-10, 11)]
        top = max(s for s, _, _ in S)                                   # the score plateaus inside a marker: take its centre
        cx, cy = np.mean([(x, y) for s, x, y in S if s >= top - 1e-9], axis=0)
        out[label.rstrip('*')] = (year(cx), float(np.interp(cy, gy, gv)), hollow)
    return out

NEW = read_figure()

# ---------- 2. beside 4 December
DEC4_NAME = {'3 Opus': 'Claude 3 Opus', '3.5 Sonnet': '3.5 Sonnet', '3.5 Sonnet (new)': '3.6 Sonnet', '3.7 Sonnet': '3.7 Sonnet',
             'Opus 4': 'Opus 4', 'Sonnet 4.5': 'Sonnet 4.5', 'Opus 4.5': 'Opus 4.5', 'Opus 4.6': 'Opus 4.6',
             'Mythos Preview': 'Mythos Preview', 'Mythos 5': 'Fable 5', 'Opus 5': 'Opus 5', 'Model 2': 'Internal model Aug 2026',
             'Mythos 5.1': 'Fable 5.1', 'Opus 5.5': 'Opus 5.5', 'Mythos 5.2': 'Fable 5.2', 'Model 4': 'Internal model Sep 2026',
             'Model 7': 'Internal model Nov 2026'}
# the figure's table names -> the 11 December labels
TABLE_NAME = {'Claude 3 Opus': '3 Opus', 'Claude 3.5 Sonnet': '3.5 Sonnet', 'Claude 3.5 Sonnet (Oct 2024)': '3.5 Sonnet (new)',
              'Claude 3.7 Sonnet': '3.7 Sonnet', 'Claude Opus 4': 'Opus 4', 'Claude Opus 4.5': 'Opus 4.5',
              'Claude Opus 4.6': 'Opus 4.6', 'Mythos Preview': 'Mythos Preview', 'Claude Fable 5': 'Mythos 5',
              'Claude Opus 5': 'Opus 5', 'Internal model Aug 2026': 'Model 2', 'Claude Opus 5.5': 'Opus 5.5',
              'Claude Fable 5.2': 'Mythos 5.2', 'Internal model Sep 2026': 'Model 4', 'Internal model Nov 2026': 'Model 7'}

def frontier(pts):
    """(t, AECI, name) rows -> the running record by date."""
    out, best = [], -np.inf
    for p in sorted(pts):
        if p[1] > best: out.append(p); best = p[1]
    return out

D4 = frontier([(t, y, k) for k, (s, t, y) in series.DEC4.items() if s in ('ant', 'oth', 'int') and t >= 2024 and 'thinking' not in k])
D11 = frontier([(t, y, k) for k, (t, y, h) in NEW.items() if not h])

# ---------- 3. the figure refitted
def views(rec, cal, B=2000):
    r = fit_horizons(rec, cal, B=B); out = dict(map=1 / r['map'][1], n=r['map_n'], r=r)
    for v in ('hours', 'aeci'):
        V = r['views'][v]; h, d = V['hyp'], V['dexp']; k = len(V['y'])
        out[v] = dict(ts=h['ts'], low=h['low'], high=h['high'], alpha=h['alpha'], a=h['a'],
                      lead=aicc(k, d['sse'], 3) - aicc(k, h['sse'], 3))
    return out

def rescored(rows):
    """The table's rows with the 11 December AECI in place of the 4 December one; AECI-only rows take its dates."""
    rows = copy.deepcopy(rows)
    for m in rows:
        k = TABLE_NAME.get(m['name'])
        if k and m['aeci'] is not None:
            m['aeci'] = (NEW[k][1],) + tuple(m['aeci'][1:])
            if m['th'] is None: m['t'] = NEW[k][0]
    return rows

def variants():
    rec, cal = series.v11_frontier()          # the table of 4 to 15 December
    rec1, cal1 = rescored(rec), rescored(cal)
    rec2 = sorted([m for m in rec1 if m['name'] != 'Claude Opus 5']
                  + [series.row(k, NEW[k][0], aeci=(NEW[k][1], None, None)) for k in ('Model 2 early', 'Model 6')], key=lambda m: m['t'])
    rec3 = copy.deepcopy(rec2)
    for m in rec3:
        if m['name'] == 'Mythos Preview (early)': m['aeci'] = (NEW['Mythos Preview early'][1], None, None)
    return [('the table of 4 to 15 December (4 December AECI)', rec, cal), ('the same rows, 11 December AECI', rec1, cal1),
            ('+ Model 2 early and Model 6, Opus 5 off', rec2, cal1), ('+ the early Mythos Preview as a pair', rec3, cal1)]

# ---------- 4, 5. equation (10)
def path10(a, A0, lg0, b, t, t0=2026.0):
    """(10)'s closed form through AECI A0 and slope e^lg0 at t0; infinite past its blowup."""
    g0 = math.exp(lg0); tau = np.asarray(t, float) - t0
    if abs(b) < 1e-12: return A0 + (g0 * tau if abs(a) < 1e-9 else g0 / a * np.expm1(a * tau))
    arg = 1 - b * g0 * (tau if abs(a) < 1e-9 else np.expm1(a * tau) / a)
    return np.where(arg > 0, A0 - np.log(np.maximum(arg, 1e-300)) / b, np.inf)

def blowup10(a, A0, lg0, b, t0=2026.0):
    if b <= 0: return None
    g0 = math.exp(lg0)
    return t0 + (1 / (b * g0) if abs(a) < 1e-9 else math.log1p(a / (b * g0)) / a)

def fit10(t, y, a=None):
    """Least squares of (10) on an AECI path, a fixed or free -> dict(a, b, sse, rmse, ts, q)."""
    t, y = np.asarray(t, float), np.asarray(y, float); best = None
    for b0 in (-0.04, -0.02, -0.01, 0.0, 0.005, 0.01, 0.02, 0.03, 0.05):
        for g in (10, 25, 50):
            for a0 in ((0.0, 0.5, 1.5) if a is None else (a,)):
                q0 = [165, math.log(g), b0] + ([a0] if a is None else [])
                res = lambda q: path10(q[3] if a is None else a, q[0], q[1], q[2], t) - y
                try: r = least_squares(res, q0, method='lm', max_nfev=20000)
                except (ValueError, FloatingPointError): continue
                if np.all(np.isfinite(r.fun)) and (best is None or r.cost < best.cost): best = r
    q = best.x; aa = q[3] if a is None else a; sse = 2 * best.cost
    return dict(a=aa, b=q[2], sse=sse, rmse=math.sqrt(sse / len(t)), ts=blowup10(aa, *q[:3]), q=(aa, *q[:3]))

def reaches(q, level, start=2026.8, end=2040.0):
    s = np.arange(start, end, 0.001); v = path10(*q, s); i = int(np.argmax(v >= level))
    return float(s[i]) if v[i] >= level else None

A_PAPER = (0.14, 0.35, 0.69, 1.38)          # Table D1 panel A: lambda = 0.1, 0.25, 0.5, 1 at g_kappa = 1.38
A_GRID = (0.0, 0.05, 0.1, 0.14, 0.2, 0.27, 0.35, 0.5, 0.69, 1.0, 1.38)

def profile(t, y, grid=A_GRID):
    """(10) at each a: [(a, b, delta AICc against the best a on the grid, blowup)]."""
    F = [fit10(t, y, a) for a in grid]; n = len(t); s0 = min(f['sse'] for f in F)
    return [(f['a'], f['b'], n * math.log(f['sse'] / s0), f['ts']) for f in F]

# ---------- the paper's scenario dates (month -> mid-month): where (10)'s variants, run forward, reach infinity
def _m(s):
    mon, y = s.split(); return int(y) + (['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'].index(mon) + 0.5) / 12
PAPER = {
    'constant elasticity (Table D1)': [_m(s) for s in ('May 2028', 'Jul 2029', 'Apr 2028', 'Jan 2029', 'May 2028', 'Jan 2030')],
    'rising elasticity (Tables D2, D3)': [_m(s) for s in (
        'Nov 2027', 'Jan 2028', 'Feb 2028', 'Oct 2027', 'Feb 2028', 'Jun 2028', 'Aug 2027', 'Apr 2028', 'Dec 2028', 'Jul 2027', 'Jul 2028',
        'Sep 2027', 'Dec 2027', 'Jan 2028', 'Jul 2027', 'Nov 2027', 'Jan 2028', 'May 2027', 'Sep 2027', 'Feb 2028', 'Mar 2027', 'Aug 2027', 'Feb 2028',
        'Feb 2028', 'Apr 2028', 'Apr 2028', 'May 2028', 'Oct 2028', 'Jan 2029', 'Jan 2029')],
    'uneven progress, no slow tasks (Figure 10)': [_m('Apr 2028')]}
PAPER_300 = {'rising elasticity, median': _m('Jan 2028'), 'constant elasticity, median': _m('Feb 2029'),
             'one slope change, carried': _m('Jun 2030')}

def yr_(x): return '—' if x is None else f'{x:.2f}'

if __name__ == '__main__':
    print('1. Figure 2.1.1.A, read off its pixels: date, AECI (4 December)')
    for k, (t, y, h) in sorted(NEW.items(), key=lambda kv: kv[1][0]):
        o = series.DEC4.get(DEC4_NAME.get(k, ''), None)
        print(f"   {k + (' (below the frontier)' if h else ''):34s} {series.day(t)}  {y:6.2f}" +
              (f"   ({series.day(o[1])}  {o[2]:5.1f}, {y - o[2]:+.2f})" if o else '   (new)'))
    for label, P in (('4 December', D4), ('11 December', D11)):
        t = np.array([p[0] for p in P]); y = np.array([p[1] for p in P]); pw = fit_pw(t, y); b = pw['b']
        print(f"   {label}: {len(P)} frontier points; one slope change {series.day(pw['c'])}, {b[1]:.1f} to {b[1] + b[2]:.1f} "
              f"points a year ({(b[1] + b[2]) / b[1]:.2f}x), RMSE {math.sqrt(pw['sse'] / len(t)):.2f}")

    print('\n3. The figure refitted (hours view; AECI view)')
    for label, rec, cal in variants():
        v = views(rec, cal)
        print(f"   {label:42s} map {v['map']:.2f} points a doubling, {v['n']} pairs | "
              + ' | '.join(f"{yr_(v[w]['ts'])} ({yr_(v[w]['low'])} to {yr_(v[w]['high'])}), {v[w]['lead']:+.1f}" for w in ('hours', 'aeci')))

    print("\n4. Equation (10) on Claude's AECI frontier (the paper's Table D1, s_K = 0.75: b 0.014, 0.005, -0.009, -0.036; "
          "RMSE 1.69, 1.67, 1.66, 1.75; infinity May 2028, Jul 2029)")
    for label, P in (('4 December', D4), ('11 December', D11)):
        t = np.array([p[0] for p in P]); y = np.array([p[1] for p in P])
        print(f'   {label}')
        for name, a in [('free', None), ('a = 0', 0.0)] + [(f'a = {a}', a) for a in A_PAPER]:
            f = fit10(t, y, a)
            print(f"     {name:9s} a {f['a']:5.2f}  b {f['b']:+.4f}  RMSE {f['rmse']:.2f}  infinity {yr_(f['ts'])}  "
                  f"AECI 254 {yr_(reaches(f['q'], 254))}  300 {yr_(reaches(f['q'], 300))}")
    rec, cal = series.v11_frontier(); v = views(rec, cal, B=200); h = v['aeci']; al, ts, A = h['alpha'], h['ts'], h['a']
    f = lambda s: A - al * math.log2(ts - s)
    print(f"   the figure's AECI view: alpha {al:.1f} points per halving of the time left, so (10) at a = 0 with "
          f"b = ln 2 / alpha = {math.log(2) / al:.4f}; infinity {ts:.2f}")
    for s in (D11[-1][0], 2027.0, 2027.25, 2027.5):
        print(f"     {series.day(s)}: AECI {f(s):6.1f}, {al / math.log(2) / (ts - s):5.1f} points a year, acceleration {1 / (ts - s):.2f} a year")
    for lv in (254, 300): print(f"     AECI {lv}: {ts - 2 ** ((A - lv) / al):.2f}")
    t0, t1 = D11[0][0], D11[-1][0]
    print(f"     mean acceleration {series.day(t0)} to {series.day(t1)}: {math.log((ts - t0) / (ts - t1)) / (t1 - t0):.2f} a year (the paper: 0.48)")

    print("\n5. (10) profiled over a: delta AICc against the best a, and the blowup")
    rv = v['r']['views']['aeci']; T = np.array([m['t'] for m in rec])
    tc = np.array([p[0] for p in D11]); yc = np.array([p[1] for p in D11])
    prec, pcal = series.pooled_dec4(); pv = views(prec, pcal, B=200)
    for label, P in (("the figure's AECI-view series, 2019 to 2026", profile(T, rv['y'])),
                     (f"pooled_dec4's AECI-view series ({pv['map']:.2f} points a doubling)",
                      profile(np.array([m['t'] for m in prec]), pv['r']['views']['aeci']['y'])),
                     ("Claude's frontier alone (11 December)", profile(tc, yc))):
        print(f'   {label}')
        for a, b, d, tinf in P: print(f"     a {a:4.2f}  b {b:+.4f}  {d:+5.1f}  infinity {yr_(tinf)}")
    R = sorted(PAPER['rising elasticity (Tables D2, D3)'])
    print(f"\n   the paper's rising-elasticity table cases that reach infinity: {len(R)} of 36, {R[0]:.2f} to {R[-1]:.2f}, median {np.median(R):.2f}")
