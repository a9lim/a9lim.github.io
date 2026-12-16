"""map-labs.png: the figure's AECI-horizon map through Claude's pairs and through every pair, and where each pair sits
against Claude's line by release date (aeci_dec4.py section 7 prints the numbers).

    python map_labs_plot.py

opus, 2026-12-04 (claude-opus-5-5)
"""
import os, sys
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from series import v11_frontier, DEC4, FIG_DEC
S, C = v11_frontier(); pairs = [m for m in [*S, *C] if m['th'] and m['aeci']]
for m in pairs: m['lab'] = 'OpenAI' if DEC4[FIG_DEC[m['name']]][0] == 'oai' else 'Anthropic'
def line(P):
    b1, b0 = np.polyfit([m['aeci'][0] - 150 for m in P], [m['th'][0] for m in P], 1); return b0, b1
Lc, Lb, Lo = line([m for m in pairs if m['lab'] == 'Anthropic']), line(pairs), line([m for m in pairs if m['lab'] == 'OpenAI'])
INK = dict(text='#161514', muted='#666463', accent='#983432', prussian='#3473A3')
plt.rcParams.update({'font.family': 'serif', 'font.size': 9, 'axes.edgecolor': INK['muted'], 'axes.labelcolor': INK['text'],
                     'xtick.color': INK['muted'], 'ytick.color': INK['muted'], 'axes.spines.top': False, 'axes.spines.right': False})
fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 5), gridspec_kw=dict(width_ratios=[1.35, 1]))
H2 = lambda v: 2.0 ** np.asarray(v)
xs = np.linspace(120, 188, 200)
a1.plot(xs, H2(Lc[0] + Lc[1] * (xs - 150)), color=INK['accent'], lw=1.2, label=f"Claude's pairs only (the figure until 4 December): {1 / Lc[1]:.2f} points per doubling")
a1.plot(xs, H2(Lb[0] + Lb[1] * (xs - 150)), color=INK['muted'], lw=1, ls=(0, (4, 2)), label=f"every pair (the figure since 4 December): {1 / Lb[1]:.2f} points per doubling")
a1.plot(xs, H2(Lo[0] + Lo[1] * (xs - 150)), color=INK['prussian'], lw=0.8, ls=(0, (1, 2)), label=f"OpenAI's pairs only: {1 / Lo[1]:.2f}")
for lab, col, mk in (('Anthropic', INK['accent'], 'D'), ('OpenAI', INK['prussian'], 'o')):
    P = [m for m in pairs if m['lab'] == lab]
    a1.scatter([m['aeci'][0] for m in P], H2([m['th'][0] for m in P]), s=26, color=col, marker=mk, zorder=3)
    for m in P:
        a1.annotate(m['name'].replace('Claude ', '').replace(' (Oct 2024)', ' Oct'), (m['aeci'][0], 2 ** m['th'][0]), textcoords='offset points',
                    xytext=(5, -9 if lab == 'OpenAI' else 4), fontsize=6.5, color=col)
for m in S:
    if not m['th']:
        a = m['aeci'][0]
        for L, col in ((Lc, INK['accent']), (Lb, INK['muted'])):
            a1.scatter(a, 2 ** (L[0] + L[1] * (a - 150)), s=20, facecolor='white', edgecolor=col, marker='D', zorder=4)
nov = [m for m in S if m['name'] == 'Internal model Nov 2026'][0]['aeci'][0]
for L, col, dy in ((Lc, INK['accent'], 6), (Lb, INK['muted'], -12)):
    v = 2 ** (L[0] + L[1] * (nov - 150)); a1.annotate(f'Nov internal model {v:,.0f} h', (nov, v), textcoords='offset points', xytext=(-112, dy), fontsize=7, color=col)
a1.set_yscale('log'); a1.set_xlim(120, 190); a1.set_ylim(0.04, 3000)
a1.set_xlabel("Anthropic's AECI, 4 December (open: Claude models with no horizon, carried by each line)")
a1.set_ylabel('METR v1.1 50% time horizon (hours)')
a1.set_title('(a) the map, through Claude\'s pairs and through every pair', loc='left', fontsize=10, color=INK['text'])
a1.legend(fontsize=7, frameon=False, loc='upper left')
# (b) residuals from Claude's line, by release date
for lab, col, mk in (('Anthropic', INK['accent'], 'D'), ('OpenAI', INK['prussian'], 'o')):
    P = sorted([m for m in pairs if m['lab'] == lab], key=lambda m: m['t'])
    r = [m['th'][0] - (Lc[0] + Lc[1] * (m['aeci'][0] - 150)) for m in P]
    a2.scatter([m['t'] for m in P], r, s=26, color=col, marker=mk, zorder=3)
    for m, v in zip(P, r):
        a2.annotate(m['name'].replace('Claude ', '').replace(' (Oct 2024)', ' Oct'), (m['t'], v), textcoords='offset points', xytext=(5, -3), fontsize=6.5, color=col)
a2.axhline(0, color=INK['accent'], lw=0.8)
a2.axvspan(2024.75, 2024.95, color=INK['muted'], alpha=0.08, lw=0)
a2.set_xlabel('public release'); a2.set_ylabel("measured horizon minus Claude's line (doublings)")
a2.set_ylim(-1.3, 0.5)
a2.set_title("(b) where each pair sits against Claude's line", loc='left', fontsize=10, color=INK['text'])
fig.tight_layout(); out = os.path.join(H, 'map-labs.png'); fig.savefig(out, dpi=160); print(out)
