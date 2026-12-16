"""aeci-dec15.png: the trimmed fits of aeci_dec15.py, to look at before reading its numbers.

    python aeci_dec15_plot.py

Top row and the first two of the bottom: the bridged record (hours view) cut at six points; what each of a9's three forms,
fitted to the record up to the cut, says about what came after (hollow points). Then the hyperbola's date from every
cut, and each form's forecast error by how far ahead it reached.

opus, 2026-12-15 (claude-opus-5-5)
"""
import os, sys
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.ticker
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import aeci_dec15 as A
import series

INK = dict(text='#161514', muted='#666463', faint='#B9B6B2', accent='#983432', prussian='#3473A3', ochre='#8B681B')
plt.rcParams.update({'font.family': 'serif', 'font.size': 9, 'axes.edgecolor': INK['muted'], 'axes.labelcolor': INK['text'],
                     'xtick.color': INK['muted'], 'ytick.color': INK['muted'], 'axes.spines.top': False, 'axes.spines.right': False})
COL = {'hyperbolic': INK['accent'], 'double exponential': INK['prussian'], 'two slope changes': INK['ochre']}

D = A.data(B=200); t, y, rec = D['t'], D['y']['hours'], D['rec']
k0 = int(np.searchsorted(t, series.yr('2024-12-05'))) + 1
T = A.trimmed(t, y, k0, forms=A.FORMS)
CUTS = ['o1', 'GPT-5', 'GPT-5.2', 'Mythos Preview', 'Internal model Jul 2026', 'Claude Opus 5.5']
names = [m['name'] for m in rec]

fig, axes = plt.subplots(2, 4, figsize=(19, 9.2))
H_TICKS = [1 / 60, 0.25, 1, 4, 16, 64, 256, 1024, 4096, 16384]
H_LAB = ['1 min', '15 min', '1 h', '4 h', '16 h', '64 h', '256 h', '1,024 h', '4,096 h', '16,384 h']
s_all = np.linspace(2023.0, 2027.6, 2000)
for ax, cut in zip([*axes[0], *axes[1][:2]], CUTS):
    k = names.index(cut) + 1; r = [r for r in T if r['k'] == k][0]
    for nm, f in r['fits'].items():
        v = f['pred'](s_all)
        if nm == 'hyperbolic': v = np.where(s_all < f['ts'], v, np.nan)
        pre = s_all <= t[k - 1]
        lab = f"hyperbola, date {f['ts']:.2f}" if nm == 'hyperbolic' else A.NAMES[nm]
        ax.plot(s_all[pre], v[pre], color=COL[nm], lw=1.3, label=lab)
        ax.plot(s_all[~pre], v[~pre], color=COL[nm], lw=1.3, ls=(0, (4, 2)))
    ax.scatter(t[:k], y[:k], s=16, color=INK['text'], zorder=4)
    ax.scatter(t[k:], y[k:], s=18, facecolor='white', edgecolor=INK['text'], lw=0.9, zorder=4)
    ax.axvline(t[k - 1], color=INK['faint'], lw=0.8)
    ax.set_xlim(2023.0, 2027.6); ax.set_ylim(np.log2(1 / 60), np.log2(20000))
    ax.set_yticks(np.log2(H_TICKS)); ax.set_yticklabels(H_LAB, fontsize=7.5)
    ax.set_xticks([2023, 2024, 2025, 2026, 2027]); ax.set_xticklabels(['2023', '2024', '2025', '2026', '2027'])
    ax.set_title(f"cut after {cut} ({series.day(t[k - 1]):%b %Y})", loc='left', fontsize=10, color=INK['text'])
    ax.legend(frameon=False, fontsize=7.4, loc='upper left')
axes[0][0].set_ylabel('record 50% time horizon (hours view)')
axes[1][0].set_ylabel('record 50% time horizon (hours view)')

# the hyperbola's date from every cut
ax = axes[1][2]
tc = np.array([r['t_cut'] for r in T]); ts = np.array([r['fits']['hyperbolic']['ts'] for r in T])
full = D['F']['views']['hours']['hyp']
ax.axhspan(full['low'], full['high'], color=INK['accent'], alpha=0.08, lw=0)
ax.axhline(full['ts'], color=INK['accent'], lw=0.8)
ax.plot(tc, ts, color=INK['accent'], lw=1.2, marker='o', ms=4)
ax.plot([2024.8, 2027.0], [2024.8, 2027.0], color=INK['faint'], lw=0.8)
ax.text(2026.95, 2026.75, 'date = cut', color=INK['muted'], fontsize=7.5, ha='right')
ax.text(2024.95, full['high'] + 0.03, f"whole record: {full['ts']:.2f} ({full['low']:.2f} to {full['high']:.2f})", color=INK['accent'], fontsize=7.5)
ax.set_xlim(2024.8, 2027.0); ax.set_ylim(2026.4, 2028.6)
ax.set_xticks([2025, 2025.5, 2026, 2026.5, 2027]); ax.set_xticklabels(['Jan 2025', 'Jul 2025', 'Jan 2026', 'Jul 2026', 'Jan 2027'])
ax.set_yticks([2026.5, 2027, 2027.5, 2028, 2028.5]); ax.set_yticklabels(['Jul 2026', 'Jan 2027', 'Jul 2027', 'Jan 2028', 'Jul 2028'])
ax.set_xlabel('cut'); ax.set_ylabel("the hyperbola's date")
ax.set_title("The hyperbola's date from each cut", loc='left', fontsize=10, color=INK['text'])

# forecast error by lead
ax = axes[1][3]
bins = [(0, 0.25, '≤3 mo'), (0.25, 0.5, '3–6'), (0.5, 1.0, '6–12'), (1.0, 9, '>12')]
for nm in A.P:
    for since, until, ls, lab in ((2026.0, np.inf, '-', 'cuts in 2026'), (-np.inf, 2026.0, (0, (4, 2)), 'cuts before 2026')):
        xs, rm = [], []
        for i, (a, b, _) in enumerate(bins):
            e = []
            for r in T:
                if not (since <= r['t_cut'] < until): continue
                lead = t[r['k']:] - r['t_cut']; m = (lead > a) & (lead <= b) & ~r['past'][nm]
                e += list(r['err'][nm][m])
            if e: xs.append(i); rm.append(np.sqrt(np.mean(np.square(e))))
        ax.plot(xs, rm, color=COL[nm], ls=ls, marker='o', ms=3.5, lw=1.2,
                label=f"{A.NAMES[nm]}, {lab}")
ax.set_xticks(range(len(bins))); ax.set_xticklabels([b[2] for b in bins])
ax.set_xlabel('how far ahead (months)'); ax.set_ylabel('forecast error, rms (doublings)')
ax.set_yscale('log'); ax.set_yticks([0.25, 0.5, 1, 2, 4, 8]); ax.set_yticklabels(['0.25', '0.5', '1', '2', '4', '8'])
ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
ax.set_title('Forecast error by how far ahead', loc='left', fontsize=10, color=INK['text'])
ax.legend(frameon=False, fontsize=7, loc='upper left', title="the hyperbola's forecasts past its own date left out\n(five, all from cuts before 2026)",
          title_fontsize=6.8, alignment='left')

fig.suptitle("The bridged record (15 December AECI, OpenAI bridged from 4 December), cut and refitted: filled points fitted, hollow points what came",
             x=0.01, ha='left', fontsize=11, color=INK['text'])
fig.tight_layout(rect=(0, 0, 1, 0.97))
out = os.path.join(HERE, 'aeci-dec15.png'); fig.savefig(out, dpi=130); print(out)
