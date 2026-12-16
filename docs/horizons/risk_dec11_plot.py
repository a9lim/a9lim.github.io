"""risk-dec11.png: the three panels behind risk_dec11.py's reading.

    python risk_dec11_plot.py

(a) Claude's AECI frontier on the 11 December refit, the figure's hyperbola in its AECI view with its band, and the
    paper's equation (10) fitted to Claude's frontier at its a = lambda g_kappa, carried forward; one slope change beside.
(b) (10) profiled over a: on the figure's 2019-2026 series a is pinned near 0; on Claude's frontier alone it is free.
(c) The dates: the figure's singularity, (10) at a = 0 on Claude alone, and the paper's scenario blowups and AECI-300
    medians.

opus, 2026-12-12 (claude-opus-5-5)
"""
import math, os, sys
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import risk_dec11 as Q
import series
from fit import fit_pw

INK = dict(text='#161514', muted='#666463', faint='#B9B6B2', accent='#983432', prussian='#3473A3', ochre='#8B681B',
           viridian='#317B55', violet='#7D60A6')
plt.rcParams.update({'font.family': 'serif', 'font.size': 9, 'axes.edgecolor': INK['muted'], 'axes.labelcolor': INK['text'],
                     'xtick.color': INK['muted'], 'ytick.color': INK['muted'], 'axes.spines.top': False, 'axes.spines.right': False})
fig, (axA, axB, axC) = plt.subplots(1, 3, figsize=(19.5, 5.4), gridspec_kw=dict(width_ratios=(1.25, 0.9, 1.1)))
TODAY = series.yr('2026-12-11')

rec, cal = series.v11_frontier()          # the table of 4 to 15 December
live = Q.views(rec, cal)
*_, (_, rec3, cal3) = Q.variants()
new = Q.views(rec3, cal3)
tc = np.array([p[0] for p in Q.D11]); yc = np.array([p[1] for p in Q.D11])

# (a)
s = np.linspace(2024.0, 2030.5, 1400)
V = live['r']['views']['aeci']; h = live['aeci']
hy = np.where(s < h['ts'], h['a'] - h['alpha'] * np.log2(np.where(s < h['ts'], h['ts'] - s, 1)), np.nan)
B = V['band']; keep = B['t'] >= 2024
axA.fill_between(B['t'][keep], B['hyp'][keep, 0], np.minimum(B['hyp'][keep, 1], 400), color=INK['accent'], alpha=0.10, lw=0)
axA.plot(s, hy, color=INK['accent'], lw=1.6, label=f"the figure's hyperbola, AECI view: infinity {h['ts']:.2f}")
for a, col, lam in ((0.35, INK['ochre'], 0.25), (0.69, INK['prussian'], 0.5), (1.38, INK['viridian'], 1)):
    f = Q.fit10(tc, yc, a); v = Q.path10(*f['q'], s)
    axA.plot(s, np.where(np.isfinite(v), v, np.nan), color=col, lw=1,
             label=f"(10) on Claude's frontier, a = {a} (λ = {lam}): " + (f"infinity {f['ts']:.2f}" if f['ts'] else f"AECI 300 {Q.reaches(f['q'], 300):.2f}"))
pw = fit_pw(tc, yc); b = pw['b']; post = b[1] + b[2]
axA.plot(s, b[0] + b[1] * s + b[2] * np.maximum(s - pw['c'], 0), color=INK['muted'], lw=1, ls=(0, (4, 2)),
         label=f"one slope change, {b[1]:.1f} to {post:.1f} points a year, carried")
P4 = Q.D4
axA.scatter([p[0] for p in P4], [p[1] for p in P4], s=16, facecolor='white', edgecolor=INK['muted'], lw=0.8, zorder=3,
            label='4 December AECI (the figure\'s, and the paper\'s)')
axA.scatter(tc, yc, s=16, color=INK['text'], zorder=4, label='11 December refit, read off Figure 2.1.1.A')
hol = [(t, y) for k, (t, y, hh) in Q.NEW.items() if hh]
axA.scatter([p[0] for p in hol], [p[1] for p in hol], s=14, facecolor='none', edgecolor=INK['text'], lw=0.7, zorder=4)
axA.axhline(300, color=INK['faint'], lw=0.8); axA.text(2030.45, 303, 'AECI 300', color=INK['muted'], fontsize=8, ha='right')
axA.axvline(TODAY, color=INK['faint'], lw=0.8); axA.text(TODAY + 0.03, 122, 'today', color=INK['muted'], fontsize=8)
axA.set_xlim(2024, 2030.5); axA.set_ylim(115, 330)
axA.set_xlabel('date (AECI points at internal release)'); axA.set_ylabel('AECI')
axA.set_title("(a) Claude's AECI and where each reading of it goes", loc='left', fontsize=10, color=INK['text'])
axA.legend(frameon=False, fontsize=7.4, loc='upper left')

# (b)
grid = np.round(np.arange(0, 1.4001, 0.05), 2)
T = np.array([m['t'] for m in rec])
full = Q.profile(T, V['y'], grid); alone = Q.profile(tc, yc, grid)
axB.plot([p[0] for p in full], [p[2] for p in full], color=INK['accent'], lw=1.6, label="the figure's series, 2019 to 2026 (23 points)")
axB.plot([p[0] for p in alone], [p[2] for p in alone], color=INK['muted'], lw=1.2, label="Claude's AECI frontier alone (18 points)")
for a, lam in zip(Q.A_PAPER, (0.1, 0.25, 0.5, 1)):
    axB.axvline(a, color=INK['faint'], lw=0.8); axB.text(a + 0.01, 27.5, f'λ = {lam}', color=INK['muted'], fontsize=7.5)
cross = next(p[0] for p in full if p[1] < 0)
axB.axvspan(cross, 1.45, color=INK['faint'], alpha=0.18, lw=0)
axB.text(cross + 0.04, 1.2, 'b < 0 on the figure\'s series:\nno singularity', color=INK['muted'], fontsize=7.5)
for a, bb, d, tinf in full:
    if a in (0.0, 0.1, 0.2) and tinf:
        axB.annotate(f'∞ {tinf:.2f}', (a, d), textcoords='offset points', xytext=(4, 6), fontsize=7.5, color=INK['accent'])
axB.set_xlim(-0.03, 1.45); axB.set_ylim(-1, 30)
axB.set_xlabel('a, the acceleration owed to growing inputs (per year)'); axB.set_ylabel('Δ AICc against the best a')
axB.set_title('(b) (10) profiled over a: the long record pins it', loc='left', fontsize=10, color=INK['text'])
axB.legend(frameon=False, fontsize=7.6, loc='upper left', bbox_to_anchor=(0.0, 0.93))

# (c)
rows = []
def bar(y, v, lo, hi, col, label):
    axC.plot([lo, hi], [y, y], color=col, lw=1.2); axC.scatter([v], [y], s=26, color=col, zorder=3)
    axC.text(2026.98, y + 0.18, label, fontsize=7.8, color=INK['text'])
bar(7, live['hours']['ts'], live['hours']['low'], live['hours']['high'], INK['accent'], 'the figure as live (4 December AECI), 95%')
bar(6, new['hours']['ts'], new['hours']['low'], new['hours']['high'], INK['accent'], 'the figure on the 11 December refit, + Model 2 early, Model 6, a 16th pair')
f0 = Q.fit10(tc, yc, 0.0)
axC.scatter([f0['ts']], [5], s=26, color=INK['muted'], zorder=3)
axC.text(2026.98, 5.18, "(10) at a = 0 on Claude's AECI alone: the figure's form, no METR horizons", fontsize=7.8, color=INK['text'])
for y, (k, col) in zip((4, 3, 2), (('rising elasticity (Tables D2, D3)', INK['prussian']), ('constant elasticity (Table D1)', INK['ochre']),
                                    ('uneven progress, no slow tasks (Figure 10)', INK['viridian']))):
    D = Q.PAPER[k]; jit = (np.arange(len(D)) % 3 - 1) * 0.09
    axC.scatter(D, y + jit, s=12, color=col, alpha=0.8, zorder=3)
    if len(D) > 3: axC.plot([np.median(D)] * 2, [y - 0.25, y + 0.15], color=col, lw=1.5)
    n = {'rising': '30 of 36 cases', 'constant': '6 of 12 cases'}.get(k.split()[0], 'one case')
    axC.text(2026.98, y + 0.36, f"the paper: infinity, {k} — {n}", fontsize=7.8, color=INK['text'])
for (k, v), mk in zip(Q.PAPER_300.items(), ('D', 's', 'o')):
    axC.scatter([v], [1], s=26, marker=mk, facecolor='white', edgecolor=INK['text'], zorder=3)
    axC.annotate(k, (v, 1), textcoords='offset points', xytext=(-6, -13), fontsize=7, color=INK['muted'])
q300 = live['aeci']['ts'] - 2 ** ((live['aeci']['a'] - 300) / live['aeci']['alpha'])
axC.scatter([q300], [1], s=26, color=INK['accent'], zorder=3); axC.annotate('the figure', (q300, 1), textcoords='offset points', xytext=(-14, 7), fontsize=7, color=INK['accent'])
axC.text(2026.98, 1.42, 'AECI 300 reached: the paper\'s medians, and the figure', fontsize=7.8, color=INK['text'])
axC.axvline(TODAY, color=INK['faint'], lw=0.8)
axC.set_xlim(2026.95, 2030.7); axC.set_ylim(0.2, 7.8); axC.set_yticks([])
axC.spines['left'].set_visible(False); axC.set_xlabel('date')
axC.set_title('(c) Where the figure\'s date sits among the paper\'s', loc='left', fontsize=10, color=INK['text'])

fig.tight_layout()
out = os.path.join(HERE, 'risk-dec11.png'); fig.savefig(out, dpi=150); print(out)
