"""OpenAI's 23 December 2026 OECI v1.3.1 update beside Anthropic's AECI (4 and 15 December),
METR's horizons (v1.1, pooled TH1.1+TH2, TH2 Verifiable, MCI), and Epoch's ECI (24 December snapshot).

    python oeci_dec23.py      # full tables to stdout (about 40 s)

Data:
- data/openai-2026-12-23/{oeci,oeci_benchmarks}.csv: OECI v1.3.1 (23 Dec 2026 interim update to
  https://openai.com/index/research-acceleration-jagged-frontier/, extracted from the Vega-Lite charts).
- data/openai-2026-11-18/{oeci,oeci_benchmarks}.csv: OECI v1.1 (original 18 Nov 2026 publication).
- data/epoch-2026-12-24/{eci_scores,edi_scores,eci_benchmarks}.csv: fresh Epoch benchmark_data.zip (24 Dec 2026).
- data/anthropic-2026-12-15/aeci.csv & data/anthropic-2026-12-04/aeci.csv: Anthropic's AECI fits.
- data/benchmark_results_1_1.yaml & data/metr-2026-11-20/json/: METR v1.1, pooled suite, TH2 Verifiable, MCI.

neon, 2026-12-24 (gemini-4-neon)
"""
import csv, math, os, sys
import numpy as np
from scipy.optimize import minimize

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import series
from series import (
    yr, day, row, names, TH, POOLED, DEC4, DEC15, OECI_DEC23,
    FIG, V11, METR, EPOCH, DEC, D15, OECI23,
    metr_panels, metr_horizons, L2,
)
from fit import (
    fit_horizons, fit_lin, fit_quad, fit_dexp, fit_hyp, fit_pw, fit_pw2,
    hyp, aicc, loo, drift, t975,
)

D = os.path.join(HERE, 'data')

# ---- Load OECI v1.1 (Nov 18) and v1.3.1 (Dec 23) + benchmarks
O18 = {r['model']: dict(provider=r['provider'], date=r['release'], t=yr(r['release']),
                        v=float(r['oeci']), lo=float(r['low90']), hi=float(r['high90']))
       for r in csv.DictReader(open(os.path.join(D, 'openai-2026-11-18', 'oeci.csv')))}
O23 = OECI_DEC23
B18 = list(csv.DictReader(open(os.path.join(D, 'openai-2026-11-18', 'oeci_benchmarks.csv'))))
B23 = list(csv.DictReader(open(os.path.join(D, 'openai-2026-12-23', 'oeci_benchmarks.csv'))))

# ---- Load fresh Epoch ECI (24 Dec 2026)
EP24_DIR = os.path.join(D, 'epoch-2026-12-24')
EP24 = {}
for r in csv.DictReader(open(os.path.join(EP24_DIR, 'eci_scores.csv'))):
    if not r['eci']: continue
    lo = float(r['eci_ci_low']) if r['eci_ci_low'] else float(r['eci'])
    hi = float(r['eci_ci_high']) if r['eci_ci_high'] else float(r['eci'])
    EP24[r['Model']] = dict(org=r['Organization'], date=r['date'], t=yr(r['date']),
                            v=float(r['eci']), lo=lo, hi=hi)

# Software / agentic MLE on fresh Epoch 24 Dec data (same domain definitions as eci_gap.py / aeci_imitation.py)
EDI24 = {r['benchmark_name']: (float(r['edi']), float(r['estimated_slope_scaled']))
         for r in csv.DictReader(open(os.path.join(EP24_DIR, 'edi_scores.csv')))}
_ep_rows = list(csv.DictReader(open(os.path.join(EP24_DIR, 'eci_benchmarks.csv'))))
_ep_mat = {}
for r in _ep_rows:
    if r['benchmark'] in EDI24 and r['performance']:
        _ep_mat.setdefault(r['Model'], {})[r['benchmark']] = float(r['performance'])

SW_BENCH = {'Aider polyglot', 'WeirdML', 'WeirdML v3', 'Terminal Bench', 'Cybench', 'GSO-Bench',
            'MirrorCode', 'FrontierCode', 'FrontierSWE', 'PostTrainBench', 'ExploitBench'}
AG_BENCH = SW_BENCH | {'The Agent Company', 'OSWorld', 'OSWorld 2.0', 'GDPval', 'APEX-Agents',
                       'Remote Labor Index', 'DeepResearch Bench', 'Balrog'}

def _subset_mle(bset, nmin):
    """Logistic IRT ability MLE on a benchmark subset under Epoch's Dec 24 EDI difficulties and slopes."""
    out = {}
    for m, scores in _ep_mat.items():
        items = [(EDI24[b][0], EDI24[b][1], max(1e-4, min(1 - 1e-4, s))) for b, s in scores.items() if b in bset]
        if len(items) < nmin: continue
        d = np.array([x[0] for x in items]); a = np.array([x[1] for x in items]); y = np.array([x[2] for x in items])
        def nll(th):
            z = np.clip(a * (th[0] - d), -30, 30)
            p = 1.0 / (1.0 + np.exp(-z))
            return -float(np.sum(y * np.log(p) + (1 - y) * np.log(1 - p))) + 1e-4 * (th[0] - 150.0) ** 2
        res = minimize(nll, [155.0], method='BFGS')
        out[m] = float(res.x[0])
    return out

SWE24 = _subset_mle(SW_BENCH, 3)
AG24 = _subset_mle(AG_BENCH, 4)

# ---- METR datasets (v1.1, pooled, separate TH1.1/TH2/MirrorCode, MCI)
SEP_ROWS = metr_panels('8835b7b420aed38c')[0][1]['models']
SEP = {s: metr_horizons(SEP_ROWS, s) for s in ('TH1.1', 'TH2 (Verifiable)', 'MirrorCode')}
MCI = {r['model']: (yr(r['released']), float(r['mci']), float(r['mci_low_95']), float(r['mci_high_95']))
       for r in metr_panels('e401db69f8d499a7')[0][1]['models']}
for r in metr_panels('1c31ba739b02e62d')[0][1]['models']:
    MCI.setdefault(r['model'], (yr(r['released']), float(r['mci']), float(r['mci_low_95']), float(r['mci_high_95'])))

V11_BY_FIG = {names(V11, FIG)[k]: (t, (L2(v), L2(lo), L2(hi)), sota)
              for t, v, k, sota, lo, hi in TH if k in names(V11, FIG)}
POOLED_BY_FIG = {names(METR, FIG)[m]: v for m, v in POOLED.items() if m in names(METR, FIG)}
TH2V_BY_FIG = {names(METR, FIG)[m]: v for m, v in SEP['TH2 (Verifiable)'].items() if m in names(METR, FIG)}
TH11X_BY_FIG = {names(METR, FIG)[m]: v for m, v in SEP['TH1.1'].items() if m in names(METR, FIG)}
MCI_BY_FIG = {names(METR, FIG)[m]: v for m, v in MCI.items() if m in names(METR, FIG)}

FIG_EP = names(FIG, EPOCH); EP_FIG = names(EPOCH, FIG)
FIG_O23 = names(FIG, OECI23); O23_FIG = names(OECI23, FIG)
FIG_D4 = names(FIG, DEC); D4_FIG = names(DEC, FIG)
FIG_D15 = names(FIG, D15); D15_FIG = names(D15, FIG)

def lab_fig(f):
    if f in FIG_O23:
        p = O23[FIG_O23[f]]['provider']
        return {'OpenAI': 'OpenAI', 'Anthropic': 'Anthropic', 'Google DeepMind': 'Google'}.get(p, 'other')
    if f.startswith('Claude') or f.startswith('Mythos') or f.startswith('Internal model') or f.startswith('Model '):
        return 'Anthropic'
    if f.startswith('GPT') or f.startswith('o1') or f.startswith('o3') or f.startswith('davinci'):
        return 'OpenAI'
    if f.startswith('Gemini'):
        return 'Google'
    if f in FIG_EP and FIG_EP[f] in EP24:
        return {'OpenAI': 'OpenAI', 'Anthropic': 'Anthropic', 'Google DeepMind': 'Google'}.get(EP24[FIG_EP[f]]['org'], 'other')
    return 'other'

def lab_ep(m):
    org = EP24[m]['org']
    return {'OpenAI': 'OpenAI', 'Anthropic': 'Anthropic', 'Google DeepMind': 'Google'}.get(org, 'other')

# ---- Helpers
def records(pts):
    """Running record, one point per date (the best that day)."""
    pts = sorted(pts)
    out, best, i = [], -1e9, 0
    while i < len(pts):
        j = i
        while j < len(pts) and pts[j][0] == pts[i][0]: j += 1
        top = max(pts[i:j], key=lambda p: p[1])
        if top[1] > best:
            best = top[1]; out.append(top)
        i = j
    return out

def line(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    X = np.c_[np.ones_like(x), x]
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    r = y - X @ b; df = max(len(x) - 2, 1); s = float(np.sqrt(r @ r / df))
    se = s / float(np.sqrt(((x - x.mean()) ** 2).sum())) if len(x) > 2 else float('nan')
    return float(b[0]), float(b[1]), se, s

def line_with_lab(x, y, is_ant):
    """y = b0 + b1*(x - 150) + off*is_ant."""
    x = np.asarray(x, float) - 150.0; y = np.asarray(y, float); c = np.asarray(is_ant, float)
    if c.sum() in (0, len(c)) or len(x) < 6:
        b0, b1, b1se, s = line(x, y)
        return dict(n=len(x), b0=b0, b1=b1, b1se=b1se, off=0.0, offse=float('nan'), s=s)
    X = np.c_[np.ones_like(x), x, c]
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    r = y - X @ b; s = float(np.sqrt(r @ r / (len(y) - 3)))
    cov = s * s * np.linalg.inv(X.T @ X)
    return dict(n=len(x), b0=float(b[0]), b1=float(b[1]), b1se=float(np.sqrt(cov[1, 1])),
                off=float(b[2]), offse=float(np.sqrt(cov[2, 2])), s=s)

def hrs(l2h):
    v = 2 ** l2h
    return f'{v:,.0f} h' if v >= 100 else f'{v:.3g} h'

def fit_suite(rec, B=1000, seed=20261224):
    """Fit exponential, double exponential, quadratic, hyperbolic, 1-break, and (if n>=10) 2-break to (t, y, name)."""
    t = np.array([p[0] for p in rec], float)
    y = np.array([p[1] for p in rec], float)
    n = len(t)
    fitters = [fit_lin, fit_dexp, fit_quad, fit_hyp, fit_pw]
    if n >= 10: fitters.append(fit_pw2)
    out = {}
    for F in fitters:
        try:
            f = F(t, y)
            if not np.isfinite(f['sse']): continue
            f['aicc'] = aicc(n, f['sse'], f['p'])
            f['rmse'] = math.sqrt(f['sse'] / n)
            f['loo'] = loo(t, y, F) if n >= f['p'] + 2 else float('nan')
            out[f['name']] = f
        except Exception:
            pass
    h = out['hyperbolic']
    sd = math.sqrt(h['sse'] / max(n - 3, 1))
    rng = np.random.default_rng(seed)
    Y = h['pred'](t)[None, :] + rng.normal(0, sd, (B, n))
    ts_boot = hyp(t, Y)[2]
    h['ts_lo'] = float(np.quantile(ts_boot, 0.025))
    h['ts_hi'] = float(np.quantile(ts_boot, 0.975))
    return t, y, out

def shared_ts_test(rec1, rec2, name1, name2):
    """Fit separate hyperbolas vs one shared ts (each series its own a_i, alpha_i)."""
    t1, y1 = np.array([p[0] for p in rec1]), np.array([p[1] for p in rec1])
    t2, y2 = np.array([p[0] for p in rec2]), np.array([p[1] for p in rec2])
    h1, h2 = fit_hyp(t1, y1), fit_hyp(t2, y2)
    sse_sep = h1['sse'] + h2['sse']
    n = len(t1) + len(t2)
    aicc_sep = aicc(n, sse_sep, 6)
    tmax = max(t1.max(), t2.max())
    grid = tmax + np.geomspace(0.02, 40.0, 2000)
    def sse_at(ts):
        s = 0.0
        for t, y in ((t1, y1), (t2, y2)):
            u = -np.log2(ts - t); X = np.c_[np.ones_like(u), u]
            b, *_ = np.linalg.lstsq(X, y, rcond=None); r = y - X @ b
            s += float(r @ r)
        return s
    vals = np.array([sse_at(ts) for ts in grid])
    i = int(np.argmin(vals))
    fine = np.linspace(grid[max(0, i - 1)], grid[min(len(grid) - 1, i + 1)], 400)
    fvals = np.array([sse_at(ts) for ts in fine])
    j = int(np.argmin(fvals))
    ts_shared = float(fine[j]); sse_shared = float(fvals[j])
    aicc_shared = aicc(n, sse_shared, 5)
    sd1 = math.sqrt(h1['sse'] / max(len(t1) - 3, 1))
    sd2 = math.sqrt(h2['sse'] / max(len(t2) - 3, 1))
    w1, w2 = 1.0 / max(sd1, 1e-6), 1.0 / max(sd2, 1e-6)
    def wsse_at(ts):
        s = 0.0
        for t, y, w in ((t1, y1, w1), (t2, y2, w2)):
            u = -np.log2(ts - t); X = np.c_[np.ones_like(u), u]
            b, *_ = np.linalg.lstsq(X, y, rcond=None); r = (y - X @ b) * w
            s += float(r @ r)
        return s
    ts_wshared = float(grid[int(np.argmin([wsse_at(ts) for ts in grid]))])
    return dict(name1=name1, name2=name2, ts1=h1['ts'], ts2=h2['ts'], ts_shared=ts_shared,
                ts_wshared=ts_wshared, d_aicc=aicc_shared - aicc_sep, n=n)

def build_oeci_series(who='OpenAI', include_internal=True, date_mode='reported', since=2024.0):
    pts = []
    for om, d in O23.items():
        if not include_internal and d['internal']: continue
        fn = O23_FIG[om]
        lb = lab_fig(fn)
        if who != 'all' and lb != who: continue
        t = d['t']
        if date_mode == 'public':
            if d['internal']: continue
            ep = FIG_EP.get(fn)
            if ep and ep in EP24: t = EP24[ep]['t']
            elif om in O18: t = O18[om]['t']
        pts.append((t, d['v'], fn))
    return [p for p in records(pts) if p[0] >= since]

def build_aeci15_series(include_internal=True, since=2024.0):
    pts = [(t, a, D15_FIG[k]) for k, (sr, t, a) in DEC15.items() if include_internal or sr != 'int']
    return [p for p in records(pts) if p[0] >= since]

def build_aeci4_oai(since=2023.0):
    pts = [(t, a, D4_FIG[k]) for k, (sr, t, a) in DEC4.items() if sr == 'oai']
    return [p for p in records(pts) if p[0] >= since]

def build_eci24_series(who='all', since=2024.0, no_pro=False):
    pts = [(d['t'], d['v'], m) for m, d in EP24.items()
           if (who == 'all' or lab_ep(m) == who) and (not no_pro or ('Pro' not in m and 'pro' not in m))]
    return [p for p in records(pts) if p[0] >= since]

def build_subset24_series(table, who='all', since=2024.0):
    pts = [(EP24[m]['t'], v, m) for m, v in table.items() if m in EP24 and (who == 'all' or lab_ep(m) == who)]
    return [p for p in records(pts) if p[0] >= since]

def print_fits(label, rec):
    t, y, F = fit_suite(rec)
    best = min(f['aicc'] for f in F.values())
    w = {k: math.exp(-(f['aicc'] - best) / 2) for k, f in F.items()}
    ws = sum(w.values())
    print(f"\n  [{label}] n={len(rec)} ({day(t[0])} to {day(t[-1])}, {y[0]:.1f} -> {y[-1]:.1f})")
    print(f"    records: " + ', '.join(f"{m} ({day(tt).strftime('%Y-%m-%d')}: {v:.1f})" for tt, v, m in rec))
    for k in ('exponential', 'double exponential', 'quadratic', 'hyperbolic', 'one slope change', 'two slope changes'):
        if k not in F: continue
        f = F[k]
        if k == 'exponential': ex = f"slope {f['b'][1]:.2f}/yr"
        elif k == 'double exponential': ex = f"c={f['c']:.2f}/yr (rate x{math.exp(f['c']):.2f}/yr)"
        elif k == 'quadratic': ex = f"accel {2 * f['b'][2]:+.1f}/yr^2"
        elif k == 'hyperbolic':
            hi = 'never' if f['ts_hi'] > t.max() + 50 else f"{f['ts_hi']:.2f}"
            ex = f"ts={f['ts']:.2f} [95% {f['ts_lo']:.2f}..{hi}] alpha={f['b'][1]:.1f}"
        elif k == 'one slope change':
            s1, s2 = f['b'][1], f['b'][1] + f['b'][2]
            ex = f"break {day(f['c'])} ({f['c']:.2f}): {s1:.1f} -> {s2:.1f}/yr (x{s2 / s1:.2f})"
        elif k == 'two slope changes':
            c1, c2 = f['c']; s1, s2, s3 = f['b'][1], f['b'][1] + f['b'][2], f['b'][1] + f['b'][2] + f['b'][3]
            ex = f"{s1:.1f} -> {s2:.1f} ({day(c1)}) -> {s3:.1f} ({day(c2)})"
        print(f"    {k:19s} p={f['p']} rmse={f['rmse']:5.2f} AICc={f['aicc']:7.2f} ({f['aicc'] - best:+5.1f}) "
              f"w={w[k] / ws:.2f} LOO={f['loo']:5.2f}  {ex}")
    return t, y, F

def build_horizon_spliced(base_mode, ruler_scores, ruler_dates, pairs_for_map,
                          lab_offset=False, frontier_both=True, exclude_from_map=()):
    """Build a 2019–2026 frontier series splicing METR base_mode ('v11', 'pooled', 'th2v') with a score ruler.
    Only converts models whose raw score >= floor (lowest measured model in pairs_for_map), matching series.pooled_dec4().
    """
    use_pairs = [p for p in pairs_for_map if p[0] not in exclude_from_map]
    m = line_with_lab([p[1] for p in use_pairs], [p[2] for p in use_pairs],
                      [p[3] for p in use_pairs] if lab_offset else [0] * len(use_pairs))
    b0, b1, off = m['b0'], m['b1'], (m['off'] if lab_offset else 0.0)
    adj_score = lambda fn: ruler_scores[fn] + (off / b1 if (lab_offset and lab_fig(fn) == 'Anthropic') else 0.0)
    floor = min(p[1] for p in use_pairs)
    map_set = {p[0] for p in use_pairs}

    if base_mode == 'v11':
        meas = [row(fn, t, th, (adj_score(fn), None, None) if (fn in ruler_scores and fn in map_set) else None)
                for fn, (t, th, _sota) in V11_BY_FIG.items()]
        A = {a[0]: a for a in series.AECI}
        for r in meas:
            if r['name'] == 'Mythos Preview (early)':
                r['t'] = yr(day(A['Mythos Preview Early'][1]))
    elif base_mode == 'pooled':
        t0 = POOLED_BY_FIG['GPT-4o'][0]
        early = [row(fn, t, th, None) for fn, (t, th, sota) in V11_BY_FIG.items() if sota and t < t0]
        pub = [row(fn, t, th, (adj_score(fn), None, None) if (fn in ruler_scores and fn in map_set) else None)
               for fn, (t, th) in POOLED_BY_FIG.items()]
        meas = early + pub
    elif base_mode == 'th2v':
        t0 = POOLED_BY_FIG['GPT-4o'][0]
        early = [row(fn, t, th, None) for fn, (t, th, sota) in V11_BY_FIG.items() if sota and t < t0]
        t1 = min(v[0] for v in TH2V_BY_FIG.values())
        mid = [row(fn, t, th, None) for fn, (t, th) in POOLED_BY_FIG.items() if t < t1]
        pub = [row(fn, t, th, (adj_score(fn), None, None) if (fn in ruler_scores and fn in map_set) else None)
               for fn, (t, th) in TH2V_BY_FIG.items()]
        meas = early + mid + pub

    measured_names = {r['name'] for r in meas}
    only = [row(fn, ruler_dates[fn], aeci=(adj_score(fn), None, None))
            for fn in ruler_scores if fn not in measured_names and fn in ruler_dates and ruler_scores[fn] >= floor]
    hv = lambda r: r['th'][0] if r['th'] else b0 + b1 * (r['aeci'][0] - 150.0)
    av = lambda r: r['aeci'][0] if r['aeci'] else 150.0 + (r['th'][0] - b0) / b1
    ser, bh, ba = [], -1e9, -1e9
    for r in sorted(meas + only, key=lambda r: (r['t'], -hv(r))):
        ok = (hv(r) > bh and av(r) > ba) if frontier_both else (hv(r) > bh)
        if ok and not (ser and ser[-1]['t'] == r['t']):
            ser.append(r)
        bh = max(bh, hv(r)); ba = max(ba, av(r))
    cal = [r for r in meas if r['aeci'] and r not in ser]
    return ser, cal, m


if __name__ == '__main__':
    print('=' * 100)
    print('SECTION 0. OECI v1.3.1 (23 Dec 2026) vs OECI v1.1 (18 Nov 2026)')
    print('=' * 100)
    shared_o = sorted(set(O18) & set(O23), key=lambda m: O23[m]['t'])
    diffs = [O23[m]['v'] - O18[m]['v'] for m in shared_o]
    b0, b1, se1, sd = line([O18[m]['v'] - 160 for m in shared_o], [O23[m]['v'] for m in shared_o])
    print(f"Shared models v1.1 -> v1.3.1: n={len(shared_o)}; diff mean {np.mean(diffs):+.2f}, sd {np.std(diffs, ddof=1):.2f}, slope {b1:.3f} (±{se1:.3f})")
    leads = []
    for om, d in O23.items():
        if d['internal']: continue
        fn = O23_FIG[om]; ep = FIG_EP.get(fn)
        if d['provider'] == 'OpenAI' and ep in EP24:
            leads.append((om, d['date'], EP24[ep]['date'], (day(EP24[ep]['t']) - day(d['t'])).days))
    print(f"OpenAI internal deployment lead before public release (n={len(leads)}): "
          f"median {np.median([x[3] for x in leads]):.0f}d, mean {np.mean([x[3] for x in leads]):.1f}d, range {min(x[3] for x in leads)}..{max(x[3] for x in leads)}d")
    ag_cats = {'AI research', 'Computer and tool use', 'Cybersecurity', 'Software and hardware engineering'}
    for tag, B, topv in (('v1.1  (top 170.3)', B18, 170.3), ('v1.3.1 (top 176.9)', B23, 176.9)):
        tot = sum(int(r['fitted_models']) for r in B)
        agp = sum(int(r['fitted_models']) for r in B if r['category'] in ag_cats)
        above = sum(float(r['difficulty']) > topv for r in B)
        print(f"  {tag}: {len(B):3d} versions, {tot:4d} pairs, agentic/SWE/AI-res share {agp/tot:5.1%}, {above:2d} versions > top model")

    print('\n' + '=' * 100)
    print('SECTION 1. NATIVE INDEX ACCELERATION & CURVE FITS (MAP-FREE)')
    print('=' * 100)
    S_oeci_oai_all = build_oeci_series('OpenAI', include_internal=True, date_mode='reported')
    S_oeci_oai_pub_int = build_oeci_series('OpenAI', include_internal=False, date_mode='reported')
    S_oeci_oai_pub_rel = build_oeci_series('OpenAI', include_internal=False, date_mode='public')
    S_oeci_all = build_oeci_series('all', include_internal=True, date_mode='reported')
    S_aeci15_all = build_aeci15_series(include_internal=True, since=2024.0)
    S_aeci15_w = build_aeci15_series(include_internal=True, since=2024.9)
    S_aeci15_pub = build_aeci15_series(include_internal=False, since=2024.0)
    S_aeci4_oai = build_aeci4_oai(since=2023.0)
    S_eci24_all = build_eci24_series('all', since=2024.0)
    S_eci24_all_w = build_eci24_series('all', since=2024.9)
    S_eci24_all_np = build_eci24_series('all', since=2024.0, no_pro=True)
    S_eci24_all_np_w = build_eci24_series('all', since=2024.9, no_pro=True)
    S_eci24_oai = build_eci24_series('OpenAI', since=2024.0)
    S_eci24_oai_np = build_eci24_series('OpenAI', since=2024.0, no_pro=True)
    S_eci24_oai_np_w = build_eci24_series('OpenAI', since=2024.9, no_pro=True)
    S_eci24_ant = build_eci24_series('Anthropic', since=2024.0)
    S_swe24_all = build_subset24_series(SWE24, 'all', since=2024.0)
    S_ag24_all = build_subset24_series(AG24, 'all', since=2024.0)

    print('Calendar-year frontier gains (highest score by Dec 31 of 2024 -> 2025 -> late 2026):')
    for lbl, rec in [
        ('OECI v1.3.1 OpenAI (all, internal dates)', S_oeci_oai_all),
        ('OECI v1.3.1 OpenAI (public, public dates)', S_oeci_oai_pub_rel),
        ('AECI Dec 15 Claude (all, internal dates)', S_aeci15_all),
        ('Epoch ECI Dec 24 OpenAI (w/ Pro)', S_eci24_oai),
        ('Epoch ECI Dec 24 OpenAI (no Pro, =OECI set)', S_eci24_oai_np),
        ('Epoch ECI Dec 24 Anthropic', S_eci24_ant),
        ('Epoch ECI Dec 24 All labs (w/ Pro)', S_eci24_all),
        ('Epoch ECI Dec 24 All labs (no Pro)', S_eci24_all_np),
        ('Epoch SWE-ECI Dec 24 All labs', S_swe24_all),
    ]:
        y24 = max((p for p in rec if p[0] < 2025.0), key=lambda p: p[1], default=None)
        y25 = max((p for p in rec if p[0] < 2026.0), key=lambda p: p[1], default=None)
        y26 = rec[-1]
        g25 = y25[1] - y24[1]; g26 = y26[1] - y25[1]
        rate26 = g26 / (y26[0] - 2026.0)
        print(f"  {lbl:44s} end-24: {y24[1]:5.1f} | end-25: {y25[1]:5.1f} | 2025: {g25:+5.1f} "
              f"| 2026 to {day(y26[0])}: {g26:+5.1f} ({rate26:4.1f}/yr, x{g26/g25:.2f})")

    for lbl, rec in [
        ('OECI v1.3.1 OpenAI (public+internal, internal dates)', S_oeci_oai_all),
        ('OECI v1.3.1 OpenAI (public only, internal dates)', S_oeci_oai_pub_int),
        ('OECI v1.3.1 OpenAI (public only, public dates)', S_oeci_oai_pub_rel),
        ('OECI v1.3.1 All labs (mixed dates)', S_oeci_all),
        ('AECI Dec 15 Claude (all, Mar 2024–Nov 2026)', S_aeci15_all),
        ('AECI Dec 15 Claude (all, Dec 2024–Nov 2026 window)', S_aeci15_w),
        ('AECI Dec 4 OpenAI (public, Nov 2023–Nov 2026)', S_aeci4_oai),
        ('Epoch ECI Dec 24 All labs (2024–Dec 2026, w/ Pro)', S_eci24_all),
        ('Epoch ECI Dec 24 All labs (Dec 2024+, w/ Pro)', S_eci24_all_w),
        ('Epoch ECI Dec 24 All labs (2024–Dec 2026, no Pro)', S_eci24_all_np),
        ('Epoch ECI Dec 24 All labs (Dec 2024+, no Pro)', S_eci24_all_np_w),
        ('Epoch ECI Dec 24 OpenAI (2024–Dec 2026, w/ Pro)', S_eci24_oai),
        ('Epoch ECI Dec 24 OpenAI (Dec 2024+, no Pro)', S_eci24_oai_np_w),
        ('Epoch ECI Dec 24 Anthropic (2024–Dec 2026)', S_eci24_ant),
        ('Epoch SWE-ECI Dec 24 All labs (2024–Dec 2026)', S_swe24_all),
    ]:
        print_fits(lbl, rec)

    print('\nShared-singularity-date tests:')
    for a_lbl, r1, b_lbl, r2 in [
        ('OECI OpenAI (all)', S_oeci_oai_all, 'AECI Dec 15 Claude (all)', S_aeci15_all),
        ('OECI OpenAI (all)', S_oeci_oai_all, 'AECI Dec 15 Claude (Dec 2024+)', S_aeci15_w),
        ('OECI OpenAI (pub, pub dates)', S_oeci_oai_pub_rel, 'AECI Dec 15 Claude (all)', S_aeci15_all),
        ('Epoch ECI OpenAI (no Pro, Dec 24+)', S_eci24_oai_np_w, 'Epoch ECI Anthropic (2024+)', S_eci24_ant),
        ('Epoch ECI OpenAI (w/ Pro, 2024+)', S_eci24_oai, 'Epoch ECI Anthropic (2024+)', S_eci24_ant),
    ]:
        st = shared_ts_test(r1, r2, a_lbl, b_lbl)
        print(f"  {a_lbl} ({st['ts1']:.2f}) + {b_lbl} ({st['ts2']:.2f}) -> shared {st['ts_shared']:.2f} "
              f"(weighted {st['ts_wshared']:.2f}), dAICc={st['d_aicc']:+.2f}")

    print('\n' + '=' * 100)
    print('SECTION 2. RULER-TO-RULER COMPARISONS & o1 COMPRESSION DIAGNOSTIC')
    print('=' * 100)
    pairs_oe = [(O23_FIG[om], EP24[FIG_EP[O23_FIG[om]]]['v'], d['v'], lab_fig(O23_FIG[om]))
                for om, d in O23.items() if not d['internal'] and FIG_EP.get(O23_FIG[om]) in EP24]
    for who in ('all', 'OpenAI'):
        sub = [p for p in pairs_oe if who == 'all' or p[3] == who]
        xs = np.array([p[1] for p in sub]); ys = np.array([p[2] for p in sub])
        Xk = np.c_[np.ones_like(xs), xs - 155, np.maximum(xs - 155, 0)]
        bk, *_ = np.linalg.lstsq(Xk, ys, rcond=None); rk = ys - Xk @ bk
        covk = (rk @ rk / (len(ys) - 3)) * np.linalg.inv(Xk.T @ Xk)
        print(f"  OECI on Epoch ECI kink at 155 ({who:6s}, n={len(sub):2d}): {bk[1]:.3f} -> {bk[1]+bk[2]:.3f} "
              f"(x{(bk[1]+bk[2])/bk[1]:.2f}, Δ={bk[2]:+.3f} ± {math.sqrt(covk[2,2]):.3f})")
    a15_ep = [(D15_FIG[k], EP24[FIG_EP[D15_FIG[k]]]['v'], a)
              for k, (sr, t, a) in DEC15.items() if FIG_EP.get(D15_FIG[k]) in EP24]
    xs = np.array([p[1] for p in a15_ep]); ys = np.array([p[2] for p in a15_ep])
    Xk = np.c_[np.ones_like(xs), xs - 155, np.maximum(xs - 155, 0)]
    bk, *_ = np.linalg.lstsq(Xk, ys, rcond=None); rk = ys - Xk @ bk
    covk = (rk @ rk / (len(ys) - 3)) * np.linalg.inv(Xk.T @ Xk)
    print(f"  AECI Dec 15 on Epoch ECI kink at 155 (Claude, n={len(a15_ep):2d}): {bk[1]:.3f} -> {bk[1]+bk[2]:.3f} "
          f"(x{(bk[1]+bk[2])/bk[1]:.2f}, Δ={bk[2]:+.3f} ± {math.sqrt(covk[2,2]):.3f})")

    # 2026 pace in horizon doublings/yr using CLEAN post-o1 OECI maps too
    print('\n2026 frontier pace in horizon doublings/yr (incl. OECI excl-o1 map = 4.74 ppd on v1.1 & Pooled):')
    def s26(rec):
        r = [p for p in rec if p[0] >= 2026.0]
        _, b1, se1, _ = line([p[0] for p in r], [p[1] for p in r])
        return b1, se1, len(r)
    for lbl, rec, ppd_v11, ppd_pool, ppd_th2v in [
        ('OECI v1.3.1 OpenAI (all) [excl-o1 map]', S_oeci_oai_all, 4.74, 4.74, 3.15),
        ('OECI v1.3.1 OpenAI (all) [incl-o1 map]', S_oeci_oai_all, 3.74, 4.29, 3.15),
        ('OECI v1.3.1 OpenAI (pub, pub) [excl-o1]', S_oeci_oai_pub_rel, 4.74, 4.74, 3.15),
        ('AECI Dec 15 Claude (all) [Claude map]', S_aeci15_all, 4.82, 8.27, 4.59),
        ('AECI Dec 15 Claude (all) [bridged map]', S_aeci15_all, 5.06, 5.96, 4.47),
        ('Epoch ECI Dec 24 OpenAI (w/ Pro)', S_eci24_oai, 4.63, 5.01, 3.18),
        ('Epoch ECI Dec 24 OpenAI (no Pro)', S_eci24_oai_np, 4.63, 5.01, 3.18),
        ('Epoch ECI Dec 24 Anthropic', S_eci24_ant, 4.63, 5.01, 3.18),
        ('Epoch ECI Dec 24 All labs (w/ Pro)', S_eci24_all, 4.63, 5.01, 3.18),
        ('Epoch SWE-ECI Dec 24 All labs', S_swe24_all, 4.44, 5.46, 3.47),
    ]:
        pts, se, n = s26(rec)
        print(f"  {lbl:42s} {pts:5.1f}±{se:3.1f}/yr | v1.1 {pts/ppd_v11:4.2f} ({12*ppd_v11/pts:3.1f}m) | "
              f"Pool {pts/ppd_pool:4.2f} ({12*ppd_pool/pts:3.1f}m) | TH2v {pts/ppd_th2v:4.2f} ({12*ppd_th2v/pts:3.1f}m)")

    print('\n' + '=' * 100)
    print('SECTION 3. FULL 2019–2026 HORIZON-SPLICED FITS (WITH CLEAN FLOOR & EXCL-O1 SENSITIVITY)')
    print('=' * 100)
    o23_oai_scores = {O23_FIG[m]: d['v'] for m, d in O23.items() if d['provider'] == 'OpenAI'}
    o23_oai_dates = {O23_FIG[m]: d['t'] for m, d in O23.items() if d['provider'] == 'OpenAI'}
    o23_all_scores = {O23_FIG[m]: d['v'] for m, d in O23.items()}
    o23_all_dates = {O23_FIG[m]: d['t'] for m, d in O23.items()}
    o23_pub_scores = {O23_FIG[m]: d['v'] for m, d in O23.items() if not d['internal']}
    o23_pub_dates = {O23_FIG[m]: EP24[FIG_EP[O23_FIG[m]]]['t'] if FIG_EP.get(O23_FIG[m]) in EP24 else d['t']
                     for m, d in O23.items() if not d['internal']}
    ep24_all_scores = {EP_FIG.get(m, m): d['v'] for m, d in EP24.items()}
    ep24_all_dates = {EP_FIG.get(m, m): d['t'] for m, d in EP24.items()}
    a15_scores = {D15_FIG[k]: a for k, (sr, t, a) in DEC15.items()}
    a15_dates = {D15_FIG[k]: t for k, (sr, t, a) in DEC15.items()}
    # Bridged Claude AECI (adding Opus 4.7/4.8 from DEC4 via BRIDGE for pooled calibration)
    a15_cl_bridged = {fn: series.aeci15(fn) for fn in (set(FIG_D15) | set(FIG_D4))
                      if lab_fig(fn) == 'Anthropic' and series.aeci15(fn) is not None}
    a15_cl_dates = {D4_FIG[k]: t for k, (sr, t, a) in DEC4.items() if sr != 'oai'} | a15_dates

    def run_spliced(title, ser, cal):
        F = fit_horizons(ser, cal, B=1500, views=('hours',))
        V = F['views']['hours']
        t = np.array([m['t'] for m in ser]); y = V['y']; n = len(t)
        fits = {fn(t, y)['name']: fn(t, y) for fn in (fit_lin, fit_dexp, fit_hyp, fit_pw, fit_pw2)}
        for f in fits.values(): f['aicc'] = aicc(n, f['sse'], f['p'])
        h = V['hyp']
        conv = [(ser[i]['name'], day(t[i]), y[i]) for i, p in enumerate(V['points']) if p[3]]
        hi_s = 'never' if h['high'] > t.max() + 50 else f"{h['high']:.2f}"
        print(f"\n  === {title} (n={n}, {len(conv)} converted) ===")
        if F['map']: print(f"    map: {1/F['map'][1]:.2f} pts/dbl (n={F['map_n']}, sd={F['map_sd']:.2f} dbl)")
        if conv: print(f"    tail: " + ', '.join(f"{nm} ({d}: {hrs(yv)})" for nm, d, yv in conv[-5:]))
        print(f"    hyp: ts={h['ts']:.2f} [95% {h['low']:.2f}..{hi_s}], alpha={h['alpha']:.2f}, rmse={math.sqrt(h['sse']/n):.3f} | "
              f"ΔAICc: dexp {fits['double exponential']['aicc']-fits['hyperbolic']['aicc']:+.1f}, "
              f"2-sh {fits['two slope changes']['aicc']-fits['hyperbolic']['aicc']:+.1f}, "
              f"1-sh {fits['one slope change']['aicc']-fits['hyperbolic']['aicc']:+.1f}")
        p2 = fits['two slope changes']
        s1, s2, s3 = p2['b'][1], p2['b'][1]+p2['b'][2], p2['b'][1]+p2['b'][2]+p2['b'][3]
        print(f"    2-shift: {12/s1:.1f}m -> {12/s2:.1f}m ({day(p2['c'][0])}) -> {12/s3:.1f}m ({day(p2['c'][1])})")
        k0 = int(np.searchsorted(t, yr('2024-12-05'))) + 1
        if n - k0 >= 5:
            (tau, move), sims = drift(t, y, kmin=k0, fitters=(fit_dexp, fit_pw2, fit_hyp))
            print(f"    drift: tau={tau:+.2f}, move={move:+.2f} yr  [dexp p={sims['double exponential'][0][1]:.2f}/{sims['double exponential'][1][1]:.2f} | "
                  f"2-sh p={sims['two slope changes'][0][1]:.2f}/{sims['two slope changes'][1][1]:.2f}]")

    s_ref, c_ref = series.v11_bridged()
    run_spliced('REF: v11_bridged (METR v1.1 + AECI Dec 15)', s_ref, c_ref)

    o23_v11_pairs = [(fn, o23_all_scores[fn], V11_BY_FIG[fn][1][0], lab_fig(fn) == 'Anthropic')
                     for fn in V11_BY_FIG if fn in o23_all_scores]
    ser, cal, _ = build_horizon_spliced('v11', o23_oai_scores, o23_oai_dates, o23_v11_pairs, lab_offset=False)
    run_spliced('v1.1 + OECI v1.3.1 OpenAI all [incl o1 map]', ser, cal)
    ser, cal, _ = build_horizon_spliced('v11', o23_oai_scores, o23_oai_dates, o23_v11_pairs, lab_offset=False, exclude_from_map=('o1',))
    run_spliced('v1.1 + OECI v1.3.1 OpenAI all [excl o1 map]', ser, cal)

    ep_v11_pairs = [(fn, ep24_all_scores[fn], V11_BY_FIG[fn][1][0], lab_fig(fn) == 'Anthropic')
                    for fn in V11_BY_FIG if fn in ep24_all_scores]
    ser, cal, _ = build_horizon_spliced('v11', ep24_all_scores, ep24_all_dates, ep_v11_pairs, lab_offset=True)
    run_spliced('v1.1 + Epoch ECI Dec 24 (All labs, w/ Claude offset)', ser, cal)

    # Pooled + AECI Dec 15 (proper floor!)
    a15_pool_pairs = [(fn, a15_cl_bridged[fn], POOLED_BY_FIG[fn][1][0], True)
                      for fn in POOLED_BY_FIG if fn in a15_cl_bridged]
    ser, cal, _ = build_horizon_spliced('pooled', a15_cl_bridged, a15_cl_dates, a15_pool_pairs, lab_offset=False, frontier_both=False)
    run_spliced('Pooled + AECI Dec 15 (Claude checkpoints, proper floor)', ser, cal)

    # Pooled + OECI v1.3.1 (incl o1 vs excl o1; OpenAI all vs All labs vs Public only)
    o23_pool_pairs = [(fn, o23_all_scores[fn], POOLED_BY_FIG[fn][1][0], lab_fig(fn) == 'Anthropic')
                      for fn in POOLED_BY_FIG if fn in o23_all_scores]
    ser, cal, _ = build_horizon_spliced('pooled', o23_oai_scores, o23_oai_dates, o23_pool_pairs, lab_offset=True, frontier_both=False)
    run_spliced('Pooled + OECI v1.3.1 OpenAI all [incl o1 map]', ser, cal)
    ser, cal, _ = build_horizon_spliced('pooled', o23_oai_scores, o23_oai_dates, o23_pool_pairs, lab_offset=True, frontier_both=False, exclude_from_map=('o1',))
    run_spliced('Pooled + OECI v1.3.1 OpenAI all [excl o1 map]', ser, cal)
    ser, cal, _ = build_horizon_spliced('pooled', o23_all_scores, o23_all_dates, o23_pool_pairs, lab_offset=True, frontier_both=False, exclude_from_map=('o1',))
    run_spliced('Pooled + OECI v1.3.1 All labs [excl o1 map, w/ Claude off]', ser, cal)
    ser, cal, _ = build_horizon_spliced('pooled', o23_all_scores, o23_all_dates, o23_pool_pairs, lab_offset=False, frontier_both=False, exclude_from_map=('o1',))
    run_spliced('Pooled + OECI v1.3.1 All labs [excl o1 map, NO lab off]', ser, cal)
    ser, cal, _ = build_horizon_spliced('pooled', o23_pub_scores, o23_pub_dates, o23_pool_pairs, lab_offset=True, frontier_both=False, exclude_from_map=('o1',))
    run_spliced('Pooled + OECI v1.3.1 Public only, pub dates [excl o1]', ser, cal)

    # Pooled + Epoch ECI Dec 24
    ep_pool_pairs = [(fn, ep24_all_scores[fn], POOLED_BY_FIG[fn][1][0], lab_fig(fn) == 'Anthropic')
                     for fn in POOLED_BY_FIG if fn in ep24_all_scores]
    ser, cal, _ = build_horizon_spliced('pooled', ep24_all_scores, ep24_all_dates, ep_pool_pairs, lab_offset=True, frontier_both=False)
    run_spliced('Pooled + Epoch ECI Dec 24 (All labs, public dates)', ser, cal)

    # TH2 (Verifiable) + OECI vs AECI vs ECI
    o23_th2v_pairs = [(fn, o23_all_scores[fn], TH2V_BY_FIG[fn][1][0], lab_fig(fn) == 'Anthropic')
                      for fn in TH2V_BY_FIG if fn in o23_all_scores]
    ser, cal, _ = build_horizon_spliced('th2v', o23_oai_scores, o23_oai_dates, o23_th2v_pairs, lab_offset=True, frontier_both=False)
    run_spliced('TH2 (Verifiable) + OECI v1.3.1 OpenAI all', ser, cal)
    a15_th2v_pairs = [(fn, a15_cl_bridged[fn], TH2V_BY_FIG[fn][1][0], True)
                      for fn in TH2V_BY_FIG if fn in a15_cl_bridged]
    ser, cal, _ = build_horizon_spliced('th2v', a15_cl_bridged, a15_cl_dates, a15_th2v_pairs, lab_offset=False, frontier_both=False)
    run_spliced('TH2 (Verifiable) + AECI Dec 15 (Claude checkpoints)', ser, cal)
    ep_th2v_pairs = [(fn, ep24_all_scores[fn], TH2V_BY_FIG[fn][1][0], lab_fig(fn) == 'Anthropic')
                     for fn in TH2V_BY_FIG if fn in ep24_all_scores]
    ser, cal, _ = build_horizon_spliced('th2v', ep24_all_scores, ep24_all_dates, ep_th2v_pairs, lab_offset=True, frontier_both=False)
    run_spliced('TH2 (Verifiable) + Epoch ECI Dec 24 (All labs)', ser, cal)
