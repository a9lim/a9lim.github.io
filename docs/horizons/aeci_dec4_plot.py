"""aeci-dec4.png: the two panels behind aeci_dec4.py's reading.

    python aeci_dec4_plot.py

(a) Measured horizon against Anthropic's 4 December AECI, each lab and ruler with its own line, and where each line
    carries the Claude models nobody measured.
(b) The record series built with the new AECI two ways, each with its hyperbola, band and fitted singularity.
(c) Each lab's AECI record on the same fit, with the hyperbola and double exponential fitted to it directly (no map).

opus, 2026-12-04 (claude-opus-5-5)
"""
import contextlib, io, os, sys
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
with contextlib.redirect_stdout(io.StringIO()):
    import aeci_dec4 as Q
from fit import hyp_at, dexp_at, fit_hyp, fit_dexp

INK = dict(text='#161514', muted='#666463', accent='#983432', prussian='#3473A3', ochre='#8B681B', viridian='#317B55', violet='#7D60A6')
plt.rcParams.update({'font.family': 'serif', 'font.size': 9, 'axes.edgecolor': INK['muted'], 'axes.labelcolor': INK['text'],
                     'xtick.color': INK['muted'], 'ytick.color': INK['muted'], 'axes.spines.top': False, 'axes.spines.right': False})
fig, (axA, axB, axC) = plt.subplots(1, 3, figsize=(19.5, 5.2))
H = lambda v: 2.0 ** np.asarray(v)
UNMEASURED = ['Fable 5.2', 'Internal model Sep 2026', 'Internal model Nov 2026']

# (a)
def lab_line(ax, L, x0, x1, col, ls, label):
    c0, c1, *_ = L; xs = np.linspace(x0, x1, 100)
    ax.plot(xs, H(c0 + c1 * (xs - 150)), color=col, lw=1, ls=ls, label=label)
for lab, col, mk in (('Claude', INK['accent'], 'D'), ('OpenAI', INK['prussian'], 'o')):
    P = [p for p in Q.pp if p[0] == lab]
    axA.scatter([p[1] for p in P], H([p[2] for p in P]), s=22, color=col, marker=mk, zorder=3,
                label=f"{lab}, METR's pooled suite")
    lo = min(p[1] for p in P)
    lab_line(axA, Q.LP[lab], lo, 188, col, '-', f"  {1 / Q.LP[lab][1]:.1f} AECI points per doubling")
V = [p for p in Q.pv if p[0] == 'Claude']
axA.scatter([p[1] for p in V], H([p[2] for p in V]), s=18, facecolor='none', edgecolor=INK['muted'], marker='D', zorder=3,
            label='Claude, METR v1.1 (the figure as built)')
lab_line(axA, Q.LV['Claude'], 124, 188, INK['muted'], (0, (4, 2)), f"  {1 / Q.LV['Claude'][1]:.1f} points per doubling, carried past 157.6")
for d in UNMEASURED:
    a = Q.D4[d][2]
    for L, col in ((Q.LP['Claude'], INK['accent']), (Q.LV['Claude'], INK['muted'])):
        axA.scatter(a, H(L[0] + L[1] * (a - 150)), s=26, facecolor='white', edgecolor=col, marker='D', zorder=4)
    axA.axvline(a, ymax=0.03, color=INK['muted'], lw=1)
nov = Q.D4['Internal model Nov 2026'][2]
for L, col, off in ((Q.LP['Claude'], INK['accent'], (-70, -24)), (Q.LV['Claude'], INK['muted'], (-118, 6))):
    axA.annotate(f"Nov internal model: {Q.hrs(L[0] + L[1] * (nov - 150))}", (nov, H(L[0] + L[1] * (nov - 150))),
                 textcoords='offset points', xytext=off, fontsize=7, color=col)
axA.set_yscale('log'); axA.set_xlim(120, 190); axA.set_ylim(0.04, 3000)
axA.set_xlabel("Anthropic's AECI, 4 December (open: not measured; ticks: Fable 5.2 and the Sep and Nov internal models)")
axA.set_ylabel('50% time horizon (hours)')
axA.set_title('(a) what an AECI point buys, by lab and ruler', loc='left', fontsize=10, color=INK['text'])
axA.legend(fontsize=7, frameon=False, loc='upper left')

# (b)
for key, col, lab in (('v11_dec4', INK['muted'], 'v1.1 hours, the v1.1 map'), ('pooled_dec4', INK['accent'], "METR's pooled suite, Claude's pooled map")):
    R = Q.runs[key]; V = R['V']; h = V['hyp']; d = V['dexp']
    g = np.linspace(2019, min(h['ts'] - 1e-3, 2030), 800)
    axB.plot(g, H(hyp_at(g, h['a'], h['alpha'], h['ts'])), color=col, lw=1,
             label=f"{lab}: singularity {h['ts']:.2f} ({h['low']:.2f}–{h['high']:.2f}), AICc lead {R['lead']:+.1f}")
    g2 = np.linspace(2019, 2030, 400)
    axB.plot(g2, H(np.ravel(dexp_at(g2, d['d0'], d['d1'], d['c']))), color=col, lw=0.8, ls=(0, (1, 2)))
    bt = V['band']['t']; m = bt < 2030
    with np.errstate(over='ignore'): axB.fill_between(bt[m], H(np.minimum(V['band']['hyp'][m, 0], 30)), H(np.minimum(V['band']['hyp'][m, 1], 30)),
                                                      color=col, alpha=0.08, lw=0)
    for ti, p in zip(R['t'], V['points']):
        axB.scatter(ti, H(p[0]), s=16, color=col if not p[3] else 'white', edgecolor=col, zorder=3)
    axB.axvline(h['ts'], color=col, lw=0.6, ls=(0, (2, 3)))
h0 = Q.runs['v11']['V']['hyp']
axB.axvline(h0['ts'], color=INK['text'], lw=0.6, ls=(0, (2, 3)))
axB.text(h0['ts'] + 0.04, 1e-3, f"the figure as built: {h0['ts']:.2f}", fontsize=7, color=INK['text'], rotation=90, va='bottom')
axB.set_yscale('log'); axB.set_ylim(4e-4, 1e5); axB.set_xlim(2019, 2030)
axB.set_xlabel('date (open: converted from AECI; dotted: the double exponential)')
axB.set_title('(b) the record with the new AECI, and where its hyperbola puts the singularity', loc='left', fontsize=10, color=INK['text'])
axB.legend(fontsize=7, frameon=False, loc='upper left')

# (c)
for lb, col, mk in (('Claude', INK['accent'], 'D'), ('OpenAI', INK['prussian'], 'o')):
    t, y = Q.labrec[lb]; h, d = fit_hyp(t, y), fit_dexp(t, y)
    axC.scatter(t, y, s=18, color=col, marker=mk, zorder=3)
    g = np.linspace(2023.3, min(h['ts'] - 1e-3, 2029), 600)
    axC.plot(g, h['pred'](g), color=col, lw=1, label=f"{lb}: hyperbola {h['ts']:.2f}")
    g2 = np.linspace(2023.3, 2029, 300); axC.plot(g2, d['pred'](g2), color=col, lw=0.8, ls=(0, (1, 2)))
    if h['ts'] < 2029: axC.axvline(h['ts'], color=col, lw=0.6, ls=(0, (2, 3)))
axC.set_xlim(2023.3, 2029); axC.set_ylim(110, 215)
axC.set_xlabel("date (Claude at internal release, OpenAI at public; dotted: the double exponential)")
axC.set_ylabel("Anthropic's AECI, 4 December (each lab's running record)")
axC.set_title("(c) each lab's AECI record, fitted without a map", loc='left', fontsize=10, color=INK['text'])
axC.legend(fontsize=7, frameon=False, loc='upper left')

fig.tight_layout(); fig.savefig(os.path.join(HERE, 'aeci-dec4.png'), dpi=160); print('ok')
