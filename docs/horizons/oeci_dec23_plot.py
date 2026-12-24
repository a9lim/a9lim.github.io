"""Plots for OpenAI's 23 December 2026 OECI v1.3.1 update beside AECI, METR (v1.1, Pooled, TH2v), and Epoch ECI (24 Dec).

    python oeci_dec23_plot.py     # writes oeci-dec23-native.png and oeci-dec23-fits.png

neon, 2026-12-24 (gemini-4-neon)
"""
import datetime as dt, math, os, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import series, oeci_dec23 as O
from series import yr, day
from fit import fit_horizons, fit_hyp, fit_dexp, fit_pw, fit_pw2, hyp, aicc, drift

plt.rcParams.update({
    'font.family': 'sans-serif',
    'font.sans-serif': ['DejaVu Sans', 'Helvetica', 'Arial'],
    'axes.spines.top': False,
    'axes.spines.right': False,
    'axes.edgecolor': '#888',
    'axes.linewidth': 0.8,
    'xtick.color': '#333',
    'ytick.color': '#333',
    'text.color': '#1a1a1a',
})

COL = {
    'oeci': '#2563eb',       # OpenAI OECI blue
    'oeci_lt': '#93c5fd',
    'aeci': '#dc2626',       # Anthropic AECI red
    'aeci_oai': '#f59e0b',   # OpenAI on Dec 4 AECI amber
    'eci': '#4b5563',        # Epoch ECI charcoal
    'eci_ant': '#9333ea',    # Epoch ECI Anthropic purple
    'swe': '#0d9488',        # Epoch SWE-ECI teal
    'metr': '#111827',
}
D = lambda t: dt.datetime.combine(day(t), dt.time())

# ========================================================================================================
# FIGURE 1: oeci-dec23-native.png — Native trajectories, ruler-to-ruler kink, METR Pooled map, 2026 pace
# ========================================================================================================
fig = plt.figure(figsize=(16.5, 11.4), dpi=160)
gs = fig.add_gridspec(2, 2, hspace=0.34, wspace=0.46)
ax1, ax2, ax3, ax4 = (fig.add_subplot(gs[i, j]) for i, j in ((0, 0), (0, 1), (1, 0), (1, 1)))

# --- (a) Native index frontiers (2024–Dec 2026)
S_oeci = O.build_oeci_series('OpenAI', include_internal=True, date_mode='reported')
S_aeci = O.build_aeci15_series(include_internal=True, since=2024.0)
S_eci_all = O.build_eci24_series('all', since=2024.0, no_pro=False)
S_eci_nopro = O.build_eci24_series('OpenAI', since=2024.9, no_pro=True)
S_eci_ant = O.build_eci24_series('Anthropic', since=2024.0)

# Plot Epoch ECI (all w/ Pro, and OpenAI no-Pro)
ax1.plot([D(t) for t, _, _ in S_eci_all], [v for _, v, _ in S_eci_all], '-o', ms=3.5, lw=1.3, color=COL['eci'], alpha=0.85, label='Epoch ECI (Dec 24, all labs w/ Pro)')
ax1.plot([D(t) for t, _, _ in S_eci_nopro], [v for _, v, _ in S_eci_nopro], '--o', ms=3.5, lw=1.2, color='#6b7280', alpha=0.7, label='Epoch ECI OpenAI (no Pro, =OECI models)')

# Plot AECI Dec 15 (distinguishing internal squares)
int_aeci = {k for k, (sr, _, _) in O.DEC15.items() if sr == 'int'}
ax1.plot([D(t) for t, _, _ in S_aeci], [v for _, v, _ in S_aeci], '-', lw=1.7, color=COL['aeci'], alpha=0.85, label='AECI (Dec 15, Claude pub + internal)')
for t, v, fn in S_aeci:
    is_int = O.FIG_D15.get(fn) in int_aeci
    ax1.scatter([D(t)], [v], marker='s', s=34 if is_int else 26,
                facecolor='white' if is_int else COL['aeci'], edgecolor=COL['aeci'], lw=1.2, zorder=4)

# Plot OECI v1.3.1 OpenAI (diamonds for internal)
ax1.plot([D(t) for t, _, _ in S_oeci], [v for _, v, _ in S_oeci], '-', lw=1.9, color=COL['oeci'], label='OECI v1.3.1 (Dec 23, OpenAI pub + 7 internal)')
for t, v, fn in S_oeci:
    is_int = O.O23[O.FIG_O23[fn]]['internal']
    ax1.scatter([D(t)], [v], marker='D' if is_int else 'o', s=38 if is_int else 30,
                facecolor='white' if is_int else COL['oeci'], edgecolor=COL['oeci'], lw=1.3, zorder=5)

# Also plot 1-break fits lightly for OECI and AECI
for rec, col, ls in [(S_oeci, COL['oeci'], ':'), (S_aeci, COL['aeci'], ':')]:
    t = np.array([p[0] for p in rec]); y = np.array([p[1] for p in rec])
    f1 = fit_pw(t, y)
    gg = np.linspace(t.min(), t.max(), 120)
    ax1.plot([D(x) for x in gg], f1['pred'](gg), ls=ls, lw=1.3, color=col, alpha=0.65)
    ax1.axvline(D(f1['c']), color=col, ls='--', lw=0.8, alpha=0.45)

# Key annotations
ann_a = [
    (S_oeci[0], 'o1 (145.2)', (-6, 12), COL['oeci'], 'left'),
    (S_oeci[3], 'GPT-5.2 (154.6)', (-14, 14), COL['oeci'], 'right'),
    (S_oeci[9], 'Capella', (-10, 8), COL['oeci'], 'right'),
    (S_oeci[-1], 'GPT-Ada\n176.9 (Nov 22)', (-18, 12), COL['oeci'], 'right'),
    (S_aeci[-1], 'Model 7\n187.1', (-10, 4), COL['aeci'], 'right'),
    (S_aeci[6], 'Opus 4.5', (8, -14), COL['aeci'], 'left'),
    (S_eci_all[-1], 'GPT-Ada ECI\n177.2 (Dec 21)', (6, -12), COL['eci'], 'left'),
]
for (t, v, _), txt, xy, col, ha in ann_a:
    ax1.annotate(txt, (D(t), v), xytext=xy, textcoords='offset points', fontsize=7.5, color=col, ha=ha,
                 arrowprops=dict(arrowstyle='-', color=col, lw=0.6, alpha=0.6))

ax1.text(0.98, 0.04, 'Hollow markers = internal checkpoints.\nVertical dashed lines: 1-break knots\n(AECI Oct 2025: 15.0→32.6/yr; OECI Feb 2026: 9.2→26.5/yr).',
         transform=ax1.transAxes, fontsize=7.3, color='#444', va='bottom', ha='right')
ax1.set_xlim(D(2024.1), D(2027.38))
ax1.set_ylim(122, 193)
ax1.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 7)))
ax1.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
ax1.set_ylabel('Index score (native points)')
ax1.set_title('(a) Frontier trajectories on native scales', loc='left', fontsize=11.5, fontweight='bold')
ax1.legend(fontsize=7.6, loc='upper left', frameon=False)
ax1.grid(alpha=0.22, lw=0.6)

# --- (b) Mirror-image ruler kink: OECI v1.3.1 & AECI vs Fresh Epoch ECI (Dec 24)
ax2.plot([122, 184], [122, 184], color='#999', lw=0.9, ls='--', zorder=1)
ax2.text(135.5, 134.0, 'y = x', fontsize=8, color='#666', rotation=42)
ax2.axvline(155, color='#aaa', lw=0.8, ls=':', zorder=1)
ax2.text(154.3, 134, 'ECI = 155\n(GPT-5.2)', fontsize=7.4, color='#666', ha='right')

# OECI OpenAI vs Epoch ECI
oe_oai = sorted([(O.EP24[O.FIG_EP[O.O23_FIG[m]]]['v'], d['v'], O.O23_FIG[m])
                 for m, d in O.O23.items() if not d['internal'] and d['provider'] == 'OpenAI' and O.FIG_EP.get(O.O23_FIG[m]) in O.EP24])
oe_ant = sorted([(O.EP24[O.FIG_EP[O.O23_FIG[m]]]['v'], d['v'], O.O23_FIG[m])
                 for m, d in O.O23.items() if not d['internal'] and d['provider'] == 'Anthropic' and O.FIG_EP.get(O.O23_FIG[m]) in O.EP24])
ae_cl = sorted([(O.EP24[O.FIG_EP[O.D15_FIG[k]]]['v'], a, O.D15_FIG[k])
                for k, (_, _, a) in O.DEC15.items() if O.FIG_EP.get(O.D15_FIG[k]) in O.EP24])
ae_oai = sorted([(O.EP24[O.FIG_EP[O.D4_FIG[k]]]['v'], a, O.D4_FIG[k])
                 for k, (sr, _, a) in O.DEC4.items() if sr == 'oai' and O.FIG_EP.get(O.D4_FIG[k]) in O.EP24])

def plot_kink(ax, pts, col, mk, label, mfc=None, kink=155.0):
    xs = np.array([p[0] for p in pts]); ys = np.array([p[1] for p in pts])
    ax.scatter(xs, ys, marker=mk, s=36, color=col, facecolor=mfc or col, lw=1.1, zorder=4)
    Xk = np.c_[np.ones_like(xs), xs - kink, np.maximum(xs - kink, 0)]
    bk, *_ = np.linalg.lstsq(Xk, ys, rcond=None)
    gx = np.linspace(xs.min(), xs.max(), 200)
    gy = bk[0] + bk[1] * (gx - kink) + bk[2] * np.maximum(gx - kink, 0)
    ax.plot(gx, gy, color=col, lw=1.7, label=f"{label} ({bk[1]:.2f} → {bk[1]+bk[2]:.2f})", zorder=3)

plot_kink(ax2, ae_cl, COL['aeci'], 's', 'AECI Dec 15 (Claude)')
plot_kink(ax2, ae_oai, COL['aeci_oai'], '^', 'AECI Dec 4 (OpenAI)', mfc='white')
plot_kink(ax2, oe_oai, COL['oeci'], 'o', 'OECI v1.3.1 (OpenAI)')
# Anthropic on OECI (linear, highlight Opus 5.6)
xs_a = np.array([p[0] for p in oe_ant]); ys_a = np.array([p[1] for p in oe_ant])
ax2.scatter(xs_a, ys_a, marker='o', s=34, color=COL['oeci'], facecolor='white', lw=1.2, zorder=4, label='OECI v1.3.1 (Anthropic, hollow)')

for pts, nm, xy, col in [
    (oe_oai, 'o1', (-6, 8), COL['oeci']),
    (oe_oai, 'GPT-5.2', (8, -14), COL['oeci']),
    (oe_oai, 'GPT-Ada', (4, -16), COL['oeci']),
    (oe_ant, 'Claude Opus 5.6', (6, 8), COL['oeci']),
    (ae_cl, 'Claude Fable 5.2', (-10, 4), COL['aeci']),
    (ae_cl, 'Claude Opus 5.5', (-10, 4), COL['aeci']),
]:
    p = next((q for q in pts if q[2] == nm), None)
    if p:
        ax2.annotate(nm.replace('Claude ', ''), (p[0], p[1]), xytext=xy, textcoords='offset points',
                     fontsize=7.5, color=col, ha='right' if xy[0] < 0 else 'left',
                     arrowprops=dict(arrowstyle='-', color=col, lw=0.5, alpha=0.5))

ax2.set_xlim(123, 181); ax2.set_ylim(123, 185)
ax2.set_xlabel('Epoch ECI (24 Dec 2026 snapshot)')
ax2.set_ylabel('Lab index score (OECI v1.3.1 or AECI)')
ax2.set_title('(b) Mirror-image ruler kinks against Epoch ECI', loc='left', fontsize=11.5, fontweight='bold')
ax2.legend(fontsize=7.6, loc='upper left', frameon=False)
ax2.grid(alpha=0.22, lw=0.6)
ax2.text(0.98, 0.04, 'OECI compresses below 155 (0.68×), tracks ECI 1:1 above (1.00×).\nAECI tracks ECI below 155 (1.08×), stretches above (1.48×).',
         transform=ax2.transAxes, ha='right', va='bottom', fontsize=7.3, color='#444')

# --- (c) Rulers against METR Pooled (TH1.1+TH2): showing o1 compression vs AECI stretch
H_pool = {fn: v[1][0] for fn, v in O.POOLED_BY_FIG.items()}
# OECI OpenAI (with and without o1)
o_oai_p = sorted([(O.O23[O.FIG_O23[fn]]['v'], H_pool[fn], fn) for fn in H_pool if fn in O.FIG_O23 and O.lab_fig(fn) == 'OpenAI'])
o_ant_p = sorted([(O.O23[O.FIG_O23[fn]]['v'], H_pool[fn], fn) for fn in H_pool if fn in O.FIG_O23 and O.lab_fig(fn) == 'Anthropic'])
e_all_p = sorted([(O.EP24[O.FIG_EP[fn]]['v'], H_pool[fn], fn) for fn in H_pool if fn in O.FIG_EP and O.FIG_EP[fn] in O.EP24])
a_cl_p = sorted([(series.aeci15(fn), H_pool[fn], fn) for fn in H_pool if O.lab_fig(fn) == 'Anthropic' and series.aeci15(fn) is not None])

# Plot points & regression lines
ax3.scatter([p[0] for p in e_all_p], [p[1] for p in e_all_p], marker='D', s=24, color=COL['eci'], alpha=0.45, label='Epoch ECI (Dec 24, 5.01 ppd)')
b0, b1, _, _ = O.line([p[0] for p in e_all_p], [p[1] for p in e_all_p])
gx = np.linspace(128, 178, 100); ax3.plot(gx, b0 + b1 * gx, color=COL['eci'], lw=1.2, ls=':', alpha=0.75)

ax3.scatter([p[0] for p in o_oai_p], [p[1] for p in o_oai_p], marker='o', s=42, color=COL['oeci'], zorder=5)
ax3.scatter([p[0] for p in o_ant_p], [p[1] for p in o_ant_p], marker='o', s=38, facecolor='white', edgecolor=COL['oeci'], lw=1.3, zorder=5)
# OECI OpenAI incl o1 vs excl o1
b0_in, b1_in, _, _ = O.line([p[0] for p in o_oai_p], [p[1] for p in o_oai_p])
b0_ex, b1_ex, _, _ = O.line([p[0] for p in o_oai_p if p[2] != 'o1'], [p[1] for p in o_oai_p if p[2] != 'o1'])
gx1 = np.linspace(144, 177, 100); gx2 = np.linspace(151, 177, 100)
ax3.plot(gx1, b0_in + b1_in * gx1, color=COL['oeci'], lw=1.2, ls='--', alpha=0.7, label=f'OECI OpenAI incl. o1 ({1/b1_in:.2f} ppd → Ada 148h)')
ax3.plot(gx2, b0_ex + b1_ex * gx2, color=COL['oeci'], lw=2.0, label=f'OECI OpenAI excl. o1 ({1/b1_ex:.2f} ppd → Ada 112h)')
# Anthropic on OECI
b0_oa, b1_oa, _, _ = O.line([p[0] for p in o_ant_p], [p[1] for p in o_ant_p])
gx3 = np.linspace(153, 176.5, 100)
ax3.plot(gx3, b0_oa + b1_oa * gx3, color=COL['oeci'], lw=1.3, ls='-.', alpha=0.8, label=f'OECI Anthropic ({1/b1_oa:.2f} ppd, +0.70 dbl offset)')

# AECI Dec 15 Claude
ax3.scatter([p[0] for p in a_cl_p], [p[1] for p in a_cl_p], marker='s', s=40, color=COL['aeci'], zorder=5)
b0_ac, b1_ac, _, _ = O.line([p[0] for p in a_cl_p], [p[1] for p in a_cl_p])
gx4 = np.linspace(150, 187.5, 100)
ax3.plot(gx4, b0_ac + b1_ac * gx4, color=COL['aeci'], lw=2.0, label=f'AECI Dec 15 Claude ({1/b1_ac:.2f} ppd → M7 84h)')

# Mark extrapolated endpoints for GPT-Ada and Model 7
ax3.scatter([176.9], [b0_ex + b1_ex * 176.9], marker='*', s=130, facecolor='white', edgecolor=COL['oeci'], lw=1.4, zorder=6)
ax3.scatter([176.9], [b0_in + b1_in * 176.9], marker='*', s=95, color=COL['oeci'], alpha=0.55, zorder=5)
ax3.scatter([187.1], [b0_ac + b1_ac * 187.1], marker='*', s=130, facecolor='white', edgecolor=COL['aeci'], lw=1.4, zorder=6)

ax3.annotate('o1 (OECI +4.2\nabove ECI)', (o_oai_p[0][0], o_oai_p[0][1]), xytext=(8, -10), textcoords='offset points', fontsize=7.5, color=COL['oeci'])
ax3.annotate('GPT-6 Astra', (o_oai_p[-1][0], o_oai_p[-1][1]), xytext=(-8, 12), textcoords='offset points', fontsize=7.5, color=COL['oeci'], ha='right',
             arrowprops=dict(arrowstyle='-', color=COL['oeci'], lw=0.5, alpha=0.5))
ax3.annotate('GPT-Ada\n112h (148h w/ o1)', (176.9, b0_ex + b1_ex * 176.9), xytext=(-12, 16), textcoords='offset points', fontsize=7.5, color=COL['oeci'], ha='right',
             arrowprops=dict(arrowstyle='-', color=COL['oeci'], lw=0.5, alpha=0.5))
ax3.annotate('Model 7\n84h', (187.1, b0_ac + b1_ac * 187.1), xytext=(-8, -22), textcoords='offset points', fontsize=7.5, color=COL['aeci'], ha='right',
             arrowprops=dict(arrowstyle='-', color=COL['aeci'], lw=0.5, alpha=0.5))

yticks = [-2, -1, 0, 1, 2, 3, 4, 5, 6, 7, 8]
ax3.set_yticks(yticks)
ax3.set_yticklabels(['15m', '30m', '1h', '2h', '4h', '8h', '16h', '32h', '64h', '128h', '256h'])
ax3.set_xlim(140, 190); ax3.set_ylim(-1.6, 8.3)
ax3.set_xlabel('Index score (OECI v1.3.1, AECI Dec 15, or Epoch ECI)')
ax3.set_ylabel('METR Pooled 50% horizon (TH1.1 + TH2)')
ax3.set_title('(c) Score-to-horizon maps on METR Pooled', loc='left', fontsize=11.5, fontweight='bold')
ax3.legend(fontsize=7.3, loc='upper left', frameon=False)
ax3.grid(alpha=0.22, lw=0.6)

# --- (d) 2026 frontier pace in horizon doublings/yr (Pooled vs TH2 Verifiable)
def s26(rec):
    r = [p for p in rec if p[0] >= 2026.0]
    _, b1, se1, _ = O.line([p[0] for p in r], [p[1] for p in r])
    return b1, se1

S_swe = O.build_subset24_series(O.SWE24, 'all', since=2024.0)
S_oeci_pub = O.build_oeci_series('OpenAI', include_internal=False, date_mode='public')
S_eci_oai_pro = O.build_eci24_series('OpenAI', since=2024.0, no_pro=False)
S_eci_oai_np = O.build_eci24_series('OpenAI', since=2024.0, no_pro=True)

bar_items = [
    ('OECI OpenAI all (excl-o1)', s26(S_oeci), 4.74, 3.15, COL['oeci']),
    ('OECI OpenAI pub (pub dates)', s26(S_oeci_pub), 4.74, 3.15, '#60a5fa'),
    ('AECI Dec 15 (Claude map)', s26(S_aeci), 8.21, 4.88, COL['aeci']),
    ('AECI Dec 15 (bridged map)', s26(S_aeci), 5.96, 4.47, '#f87171'),
    ('Epoch ECI OpenAI (no Pro)', s26(S_eci_oai_np), 5.01, 3.18, '#6b7280'),
    ('Epoch ECI OpenAI (w/ Pro)', s26(S_eci_oai_pro), 5.01, 3.18, COL['eci']),
    ('Epoch ECI Anthropic', s26(S_eci_ant), 5.01, 3.18, COL['eci_ant']),
    ('Epoch SWE-ECI (all labs)', s26(S_swe), 5.46, 3.47, COL['swe']),
]

y = np.arange(len(bar_items))[::-1]
h = 0.36
for yi, (lbl, (pts, se), pp_pool, pp_th2, col) in zip(y, bar_items):
    v_p, e_p = pts / pp_pool, se / pp_pool
    v_t, e_t = pts / pp_th2, se / pp_th2
    ax4.barh(yi + h / 2, v_p, xerr=e_p, height=h, color=col, alpha=0.9, error_kw=dict(lw=0.9, capsize=2, ecolor='#333'))
    ax4.barh(yi - h / 2, v_t, xerr=e_t, height=h, facecolor='white', edgecolor=col, hatch='////', lw=1.1,
             error_kw=dict(lw=0.8, capsize=2, ecolor='#555'))
    ax4.text(v_p + e_p + 0.12, yi + h / 2, f'{v_p:.1f} ({12/v_p:.1f}m)', va='center', fontsize=7.0, color='#111')
    ax4.text(v_t + e_t + 0.12, yi - h / 2, f'{v_t:.1f} ({12/v_t:.1f}m)', va='center', fontsize=7.0, color='#555')

# Vertical reference lines for METR direct 2026 measured pace
ax4.axvline(4.42, color='#111', lw=1.1, ls='--')
ax4.text(4.42, len(bar_items) - 0.15, 'METR Pooled\nmeasured 2026\n(4.4 / 2.7m)', ha='center', va='bottom', fontsize=7.2, color='#111')
ax4.axvline(7.25, color='#555', lw=1.0, ls=':')
ax4.text(7.25, len(bar_items) - 0.15, 'METR TH2 (Verif.)\nmeasured 2026\n(7.3 / 1.7m)', ha='center', va='bottom', fontsize=7.2, color='#555')

ax4.set_yticks(y)
ax4.set_yticklabels([b[0] for b in bar_items], fontsize=8.2)
ax4.set_xlim(0, 10.6); ax4.set_ylim(-0.6, len(bar_items) + 0.75)
ax4.set_xlabel('2026 frontier pace: doublings of 50% time horizon per year (±1 se)')
ax4.set_title('(d) 2026 pace in horizon units: solid = Pooled, hatched = TH2 (Verif.)', loc='left', fontsize=11.0, fontweight='bold')
ax4.grid(axis='x', alpha=0.22, lw=0.6)

fig.suptitle("OpenAI's OECI v1.3.1 (23 Dec 2026) vs AECI (15 Dec), Epoch ECI (24 Dec), and METR",
             x=0.04, ha='left', fontsize=14, fontweight='bold', y=0.975)
fig.text(0.04, 0.942, "Sources: OpenAI OECI v1.3.1 (23 Dec 2026), Anthropic AECI (4 & 15 Dec 2026), Epoch ECI (24 Dec 2026), METR Q4 Capability Update (20 Nov 2026).",
         fontsize=8.3, color='#444', ha='left')
fig.savefig(os.path.join(HERE, 'oeci-dec23-native.png'), dpi=160, bbox_inches='tight', facecolor='white')
print('wrote oeci-dec23-native.png')


# ========================================================================================================
# FIGURE 2: oeci-dec23-fits.png — 2019–2026 horizon-spliced fits, forest comparison, and singularity drift
# ========================================================================================================
o23_oai_s = {O.O23_FIG[m]: d['v'] for m, d in O.O23.items() if d['provider'] == 'OpenAI'}
o23_oai_d = {O.O23_FIG[m]: d['t'] for m, d in O.O23.items() if d['provider'] == 'OpenAI'}
o23_pub_s = {O.O23_FIG[m]: d['v'] for m, d in O.O23.items() if d['provider'] == 'OpenAI' and not d['internal']}
o23_pub_d = {O.O23_FIG[m]: O.EP24[O.FIG_EP[O.O23_FIG[m]]]['t'] if O.FIG_EP.get(O.O23_FIG[m]) in O.EP24 else d['t']
             for m, d in O.O23.items() if d['provider'] == 'OpenAI' and not d['internal']}
o23_pub_intd = {O.O23_FIG[m]: d['t'] for m, d in O.O23.items() if d['provider'] == 'OpenAI' and not d['internal']}
o23_all_s = {O.O23_FIG[m]: d['v'] for m, d in O.O23.items()}
o23_all_d = {O.O23_FIG[m]: d['t'] for m, d in O.O23.items()}
ep24_s = {O.EP_FIG.get(m, m): d['v'] for m, d in O.EP24.items()}
ep24_d = {O.EP_FIG.get(m, m): d['t'] for m, d in O.EP24.items()}
ep24_np_s = {O.EP_FIG.get(m, m): d['v'] for m, d in O.EP24.items() if 'Pro' not in m and 'pro' not in m}
ep24_np_d = {O.EP_FIG.get(m, m): d['t'] for m, d in O.EP24.items() if 'Pro' not in m and 'pro' not in m}
a15_cl_s = {fn: series.aeci15(fn) for fn in (set(O.FIG_D15) | set(O.FIG_D4))
            if O.lab_fig(fn) == 'Anthropic' and series.aeci15(fn) is not None}
a15_cl_d = {O.D4_FIG[k]: t for k, (sr, t, a) in O.DEC4.items() if sr != 'oai'} | {O.D15_FIG[k]: t for k, (sr, t, a) in O.DEC15.items()}

o23_v11_p = [(fn, o23_all_s[fn], O.V11_BY_FIG[fn][1][0], O.lab_fig(fn) == 'Anthropic') for fn in O.V11_BY_FIG if fn in o23_all_s]
ep_v11_p = [(fn, ep24_s[fn], O.V11_BY_FIG[fn][1][0], O.lab_fig(fn) == 'Anthropic') for fn in O.V11_BY_FIG if fn in ep24_s]
o23_pool_p = [(fn, o23_all_s[fn], O.POOLED_BY_FIG[fn][1][0], O.lab_fig(fn) == 'Anthropic') for fn in O.POOLED_BY_FIG if fn in o23_all_s]
ep_pool_p = [(fn, ep24_s[fn], O.POOLED_BY_FIG[fn][1][0], O.lab_fig(fn) == 'Anthropic') for fn in O.POOLED_BY_FIG if fn in ep24_s]
a15_pool_p = [(fn, a15_cl_s[fn], O.POOLED_BY_FIG[fn][1][0], True) for fn in O.POOLED_BY_FIG if fn in a15_cl_s]
o23_th2_p = [(fn, o23_all_s[fn], O.TH2V_BY_FIG[fn][1][0], O.lab_fig(fn) == 'Anthropic') for fn in O.TH2V_BY_FIG if fn in o23_all_s]
a15_th2_p = [(fn, a15_cl_s[fn], O.TH2V_BY_FIG[fn][1][0], True) for fn in O.TH2V_BY_FIG if fn in a15_cl_s]
ep_th2_p = [(fn, ep24_s[fn], O.TH2V_BY_FIG[fn][1][0], O.lab_fig(fn) == 'Anthropic') for fn in O.TH2V_BY_FIG if fn in ep24_s]

def eval_run(ser, cal):
    F = fit_horizons(ser, cal, B=1200, views=('hours',))
    V = F['views']['hours']; t = np.array([m['t'] for m in ser]); y = V['y']; n = len(t)
    fh, fd, fp2 = fit_hyp(t, y), fit_dexp(t, y), fit_pw2(t, y)
    d_dexp = aicc(n, fd['sse'], 3) - aicc(n, fh['sse'], 3)
    d_pw2 = aicc(n, fp2['sse'], 6) - aicc(n, fh['sse'], 3)
    k0 = int(np.searchsorted(t, yr('2024-12-05'))) + 1
    ks = np.arange(k0, n + 1)
    ts_roll = [float(fit_hyp(t[:k], y[:k])['ts']) for k in ks]
    t_roll = [float(t[k - 1]) for k in ks]
    (tau, move), _ = drift(t, y, kmin=k0, n=300, fitters=(fit_dexp, fit_hyp))
    return dict(ser=ser, t=t, y=y, V=V, fh=fh, fd=fd, fp2=fp2, d_dexp=d_dexp, d_pw2=d_pw2,
                ts=V['hyp']['ts'], lo=V['hyp']['low'], hi=V['hyp']['high'],
                t_roll=t_roll, ts_roll=ts_roll, tau=tau, move=move)

R = {}
R['v11_aeci'] = eval_run(*series.v11_bridged())
R['v11_oeci_in'] = eval_run(*O.build_horizon_spliced('v11', o23_oai_s, o23_oai_d, o23_v11_p, lab_offset=False)[:2])
R['v11_oeci_ex'] = eval_run(*O.build_horizon_spliced('v11', o23_oai_s, o23_oai_d, o23_v11_p, lab_offset=False, exclude_from_map=('o1',))[:2])
R['v11_eci'] = eval_run(*O.build_horizon_spliced('v11', ep24_s, ep24_d, ep_v11_p, lab_offset=True)[:2])

R['pool_oeci_all'] = eval_run(*O.build_horizon_spliced('pooled', o23_oai_s, o23_oai_d, o23_pool_p, lab_offset=True, frontier_both=False, exclude_from_map=('o1',))[:2])
R['pool_oeci_pub_int'] = eval_run(*O.build_horizon_spliced('pooled', o23_pub_s, o23_pub_intd, o23_pool_p, lab_offset=True, frontier_both=False, exclude_from_map=('o1',))[:2])
R['pool_oeci_pub_rel'] = eval_run(*O.build_horizon_spliced('pooled', o23_pub_s, o23_pub_d, o23_pool_p, lab_offset=True, frontier_both=False, exclude_from_map=('o1',))[:2])
R['pool_aeci'] = eval_run(*O.build_horizon_spliced('pooled', a15_cl_s, a15_cl_d, a15_pool_p, lab_offset=False, frontier_both=False)[:2])
R['pool_eci_np'] = eval_run(*O.build_horizon_spliced('pooled', ep24_np_s, ep24_np_d, ep_pool_p, lab_offset=True, frontier_both=False)[:2])
R['pool_eci'] = eval_run(*O.build_horizon_spliced('pooled', ep24_s, ep24_d, ep_pool_p, lab_offset=True, frontier_both=False)[:2])

R['th2_oeci'] = eval_run(*O.build_horizon_spliced('th2v', o23_oai_s, o23_oai_d, o23_th2_p, lab_offset=True, frontier_both=False)[:2])
R['th2_aeci'] = eval_run(*O.build_horizon_spliced('th2v', a15_cl_s, a15_cl_d, a15_th2_p, lab_offset=False, frontier_both=False)[:2])
R['th2_eci'] = eval_run(*O.build_horizon_spliced('th2v', ep24_s, ep24_d, ep_th2_p, lab_offset=True, frontier_both=False)[:2])

fig2 = plt.figure(figsize=(16.0, 11.4), dpi=160)
gs2 = fig2.add_gridspec(2, 2, hspace=0.34, wspace=0.34)
bx1, bx2, bx3, bx4 = (fig2.add_subplot(gs2[i, j]) for i, j in ((0, 0), (0, 1), (1, 0), (1, 1)))

def plot_spliced_panel(ax, items, title, ymax=12.5):
    for key, lbl, col, ls in items:
        r = R[key]
        pts = r['V']['points']
        meas = [(r['t'][i], r['y'][i]) for i, p in enumerate(pts) if not p[3]]
        conv = [(r['t'][i], r['y'][i]) for i, p in enumerate(pts) if p[3]]
        if key == items[0][0]:
            ax.scatter([D(t) for t, _ in meas], [y for _, y in meas], s=26, color='#222', zorder=5, label='METR measured frontier')
        ax.scatter([D(t) for t, _ in conv], [y for _, y in conv], s=30, facecolor='white', edgecolor=col, lw=1.3, zorder=5)
        g = np.linspace(2023.0, min(2027.45, r['ts'] - 0.04), 200)
        ax.plot([D(x) for x in g], r['fh']['pred'](g), color=col, lw=1.8, ls=ls, label=f"{lbl}: ts={r['ts']:.2f} (dexp {r['d_dexp']:+.1f})")
    yticks = [-4, -2, 0, 2, 4, 6, 8, 10, 12]
    ax.set_yticks(yticks)
    ax.set_yticklabels(['4m', '15m', '1h', '4h', '16h', '64h', '256h', '1kh', '4kh'])
    ax.set_xlim(D(2023.1), D(2027.5))
    ax.set_ylim(-2.5, ymax)
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    ax.set_ylabel('50% time horizon (log scale)')
    ax.set_title(title, loc='left', fontsize=11.3, fontweight='bold')
    ax.legend(fontsize=7.6, loc='upper left', frameon=False)
    ax.grid(alpha=0.22, lw=0.6)

plot_spliced_panel(bx1, [
    ('v11_aeci', 'v1.1 + AECI Dec 15 (site)', COL['aeci'], '-'),
    ('v11_oeci_in', 'v1.1 + OECI OpenAI [incl. o1]', COL['oeci'], '-'),
    ('v11_oeci_ex', 'v1.1 + OECI OpenAI [excl. o1]', '#60a5fa', '--'),
    ('v11_eci', 'v1.1 + Epoch ECI Dec 24', COL['eci'], ':'),
], '(a) METR v1.1-spliced hyperbolas (2019–2026 fits, zoomed 2023+)', ymax=12.8)
bx1.annotate('Model 7\n463h', (D(R['v11_aeci']['t'][-1]), R['v11_aeci']['y'][-1]), xytext=(-44, 14), textcoords='offset points', fontsize=7.5, color=COL['aeci'],
             arrowprops=dict(arrowstyle='-', color=COL['aeci'], lw=0.6, alpha=0.6))
bx1.annotate('GPT-Ada 319h\n(122h excl. o1)', (D(R['v11_oeci_in']['t'][-1]), R['v11_oeci_in']['y'][-1]), xytext=(16, -24), textcoords='offset points', fontsize=7.5, color=COL['oeci'],
             arrowprops=dict(arrowstyle='-', color=COL['oeci'], lw=0.6, alpha=0.6))

plot_spliced_panel(bx2, [
    ('pool_oeci_all', 'Pooled + OECI OpenAI all [excl. o1]', COL['oeci'], '-'),
    ('pool_oeci_pub_rel', 'Pooled + OECI OpenAI pub/pub-dates', '#60a5fa', '--'),
    ('pool_aeci', 'Pooled + AECI Dec 15 (Claude map)', COL['aeci'], '-'),
    ('pool_eci', 'Pooled + Epoch ECI Dec 24 (w/ Pro)', COL['eci'], ':'),
], '(b) METR Pooled (TH1.1+TH2)-spliced hyperbolas', ymax=10.8)
bx2.axhline(np.log2(200), color='#999', ls=':', lw=0.8)
bx2.text(D(2023.2), np.log2(200) - 0.55, '200h (METR TH2 ceiling)', fontsize=7.3, color='#666')
bx2.annotate('GPT-Ada\n112h (Nov 22)', (D(R['pool_oeci_all']['t'][-1]), R['pool_oeci_all']['y'][-1]), xytext=(-56, 16), textcoords='offset points', fontsize=7.5, color=COL['oeci'],
             arrowprops=dict(arrowstyle='-', color=COL['oeci'], lw=0.6, alpha=0.6))
bx2.annotate('Model 7\n84h', (D(R['pool_aeci']['t'][-1]), R['pool_aeci']['y'][-1]), xytext=(-48, -6), textcoords='offset points', fontsize=7.5, color=COL['aeci'],
             arrowprops=dict(arrowstyle='-', color=COL['aeci'], lw=0.6, alpha=0.6))
bx2.annotate('GPT-Ada ECI\n103h (Dec 21)', (D(R['pool_eci']['t'][-1]), R['pool_eci']['y'][-1]), xytext=(14, -18), textcoords='offset points', fontsize=7.5, color=COL['eci'],
             arrowprops=dict(arrowstyle='-', color=COL['eci'], lw=0.6, alpha=0.6))

# --- (c) Forest plot of fitted singularity dates + 95% CIs + ΔAICc(dexp - hyp)
_, _, F_oeci_nat = O.fit_suite(S_oeci)
_, _, F_aeci_nat = O.fit_suite(S_aeci)
_, _, F_eci_ant_nat = O.fit_suite(S_eci_ant)
_, _, F_eci_np_nat = O.fit_suite(O.build_eci24_series('OpenAI', since=2024.9, no_pro=True))

forest = [
    ('Native OECI v1.3.1 OpenAI (all)', F_oeci_nat['hyperbolic']['ts'], F_oeci_nat['hyperbolic']['ts_lo'], F_oeci_nat['hyperbolic']['ts_hi'],
     F_oeci_nat['double exponential']['aicc'] - F_oeci_nat['hyperbolic']['aicc'], COL['oeci']),
    ('Native AECI Dec 15 Claude (all)', F_aeci_nat['hyperbolic']['ts'], F_aeci_nat['hyperbolic']['ts_lo'], F_aeci_nat['hyperbolic']['ts_hi'],
     F_aeci_nat['double exponential']['aicc'] - F_aeci_nat['hyperbolic']['aicc'], COL['aeci']),
    ('Native Epoch ECI OpenAI (no Pro, Dec 24+)', F_eci_np_nat['hyperbolic']['ts'], F_eci_np_nat['hyperbolic']['ts_lo'], F_eci_np_nat['hyperbolic']['ts_hi'],
     F_eci_np_nat['double exponential']['aicc'] - F_eci_np_nat['hyperbolic']['aicc'], '#6b7280'),
    ('Native Epoch ECI Anthropic (2024+)', F_eci_ant_nat['hyperbolic']['ts'], F_eci_ant_nat['hyperbolic']['ts_lo'], F_eci_ant_nat['hyperbolic']['ts_hi'],
     F_eci_ant_nat['double exponential']['aicc'] - F_eci_ant_nat['hyperbolic']['aicc'], COL['eci_ant']),
    None,  # divider
    ('v1.1 + AECI Dec 15 (site figure)', R['v11_aeci']['ts'], R['v11_aeci']['lo'], R['v11_aeci']['hi'], R['v11_aeci']['d_dexp'], COL['aeci']),
    ('v1.1 + OECI OpenAI [incl. o1]', R['v11_oeci_in']['ts'], R['v11_oeci_in']['lo'], R['v11_oeci_in']['hi'], R['v11_oeci_in']['d_dexp'], COL['oeci']),
    ('v1.1 + OECI OpenAI [excl. o1]', R['v11_oeci_ex']['ts'], R['v11_oeci_ex']['lo'], min(R['v11_oeci_ex']['hi'], 2031.2), R['v11_oeci_ex']['d_dexp'], '#60a5fa'),
    ('v1.1 + Epoch ECI Dec 24', R['v11_eci']['ts'], R['v11_eci']['lo'], R['v11_eci']['hi'], R['v11_eci']['d_dexp'], COL['eci']),
    None,
    ('Pooled + OECI OpenAI all [excl. o1]', R['pool_oeci_all']['ts'], R['pool_oeci_all']['lo'], R['pool_oeci_all']['hi'], R['pool_oeci_all']['d_dexp'], COL['oeci']),
    ('Pooled + OECI OpenAI pub (int. dates)', R['pool_oeci_pub_int']['ts'], R['pool_oeci_pub_int']['lo'], R['pool_oeci_pub_int']['hi'], R['pool_oeci_pub_int']['d_dexp'], '#3b82f6'),
    ('Pooled + OECI OpenAI pub (pub. dates)', R['pool_oeci_pub_rel']['ts'], R['pool_oeci_pub_rel']['lo'], R['pool_oeci_pub_rel']['hi'], R['pool_oeci_pub_rel']['d_dexp'], '#93c5fd'),
    ('Pooled + AECI Dec 15 (Claude map)', R['pool_aeci']['ts'], R['pool_aeci']['lo'], R['pool_aeci']['hi'], R['pool_aeci']['d_dexp'], COL['aeci']),
    ('Pooled + Epoch ECI Dec 24 (no Pro)', R['pool_eci_np']['ts'], R['pool_eci_np']['lo'], R['pool_eci_np']['hi'], R['pool_eci_np']['d_dexp'], '#6b7280'),
    ('Pooled + Epoch ECI Dec 24 (w/ Pro)', R['pool_eci']['ts'], R['pool_eci']['lo'], R['pool_eci']['hi'], R['pool_eci']['d_dexp'], COL['eci']),
    None,
    ('TH2 (Verif.) + OECI OpenAI all', R['th2_oeci']['ts'], R['th2_oeci']['lo'], min(R['th2_oeci']['hi'], 2031.2), R['th2_oeci']['d_dexp'], COL['oeci']),
    ('TH2 (Verif.) + AECI Dec 15', R['th2_aeci']['ts'], R['th2_aeci']['lo'], R['th2_aeci']['hi'], R['th2_aeci']['d_dexp'], COL['aeci']),
    ('TH2 (Verif.) + Epoch ECI Dec 24', R['th2_eci']['ts'], R['th2_eci']['lo'], R['th2_eci']['hi'], R['th2_eci']['d_dexp'], COL['eci']),
]

yy = []; ylabs = []; idx = 0
for row_i in reversed(forest):
    if row_i is None:
        bx3.axhline(idx - 0.5, color='#ddd', lw=0.8)
        idx += 0.35
        continue
    lbl, ts, lo, hi, da, col = row_i
    hi_clip = min(hi, 2031.1)
    bx3.plot([lo, hi_clip], [idx, idx], color=col, lw=2.0, alpha=0.8)
    if hi > 2031.0:
        bx3.plot([2031.1], [idx], marker='>', ms=5, color=col)
    bx3.scatter([ts], [idx], s=42, color=col, zorder=5)
    bx3.text(2031.25, idx, f'{ts:.2f}  ({da:+.1f})', va='center', fontsize=7.2, color='#222', family='monospace')
    yy.append(idx); ylabs.append(lbl); idx += 1

bx3.axvline(2027.83, color=COL['aeci'], ls=':', lw=0.8, alpha=0.5)
bx3.set_yticks(yy); bx3.set_yticklabels(ylabs, fontsize=7.6)
bx3.set_xlim(2026.9, 2032.7); bx3.set_ylim(-0.7, idx - 0.2)
bx3.set_xlabel('Fitted singularity date (95% bootstrap CI); right: ts (ΔAICc dexp − hyp)')
bx3.set_title('(c) Fitted singularity dates & hyperbola lead across constructions', loc='left', fontsize=11.0, fontweight='bold')
bx3.grid(axis='x', alpha=0.22, lw=0.6)

# --- (d) Rolling refit / singularity drift (ts as of each cut from Dec 2024 on)
drift_items = [
    ('v11_aeci', 'v1.1 + AECI Dec 15 (site)', COL['aeci'], '-'),
    ('pool_oeci_all', 'Pooled + OECI OpenAI all [excl. o1]', COL['oeci'], '-'),
    ('pool_oeci_pub_rel', 'Pooled + OECI OpenAI pub/pub-dates', '#60a5fa', '--'),
    ('pool_aeci', 'Pooled + AECI Dec 15 (Claude map)', '#f87171', '--'),
    ('pool_eci', 'Pooled + Epoch ECI Dec 24 (w/ Pro)', COL['eci'], ':'),
]
for key, lbl, col, ls in drift_items:
    r = R[key]
    bx4.plot([D(x) for x in r['t_roll']], r['ts_roll'], marker='o', ms=3.5, lw=1.7, ls=ls, color=col,
             label=f"{lbl} (τ={r['tau']:+.2f}, Δ={r['move']:+.2f}y)")

# 1:1 sliding reference line (a non-hyperbolic date sliding +1 yr per calendar yr from Dec 2025)
g_ref = np.array([2025.95, 2026.98])
bx4.plot([D(x) for x in g_ref], 2027.85 + (g_ref - 2025.95), color='#999', lw=1.0, ls='-.', label='Slides +1 yr per yr (from Dec 2025)')
bx4.axvline(D(2025.95), color='#bbb', lw=0.8, ls=':')
bx4.set_xlim(D(2024.9), D(2027.08))
bx4.set_ylim(2026.4, 2029.6)
bx4.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 7)))
bx4.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
bx4.set_xlabel('Record cutoff date (as-of refit)')
bx4.set_ylabel('Fitted singularity year')
bx4.set_title('(d) Does the singularity date hold still or slide later?', loc='left', fontsize=11.3, fontweight='bold')
bx4.legend(fontsize=7.4, loc='lower right', frameon=False)
bx4.grid(alpha=0.22, lw=0.6)

fig2.suptitle("Horizon-spliced fits, Pooled decomposition, and singularity drift: OECI v1.3.1 vs AECI & Epoch ECI",
              x=0.04, ha='left', fontsize=14, fontweight='bold', y=0.975)
fig2.text(0.04, 0.942, "All fits via tools/horizon-fit.mjs (hyperbola, double exponential, 2-shift piecewise exponential). Δ = singularity move since Dec 2025.",
          fontsize=8.3, color='#444', ha='left')
fig2.savefig(os.path.join(HERE, 'oeci-dec23-fits.png'), dpi=160, bbox_inches='tight', facecolor='white')
print('wrote oeci-dec23-fits.png')
