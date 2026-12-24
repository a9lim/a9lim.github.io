"""The inputs, each read in one place: Epoch's data, AECI read off METR's chart, METR's v1.1 horizons, METR's pooled
suite of 20 November, Anthropic's AECI of 4 and 15 December, and the figure's own table (content/home/horizons.md, read by the
site's reader). One registry names every model across them.

    python series.py      # checks the figure's table against the sources it was made from, then prints the inputs

The figure's series is the table: models() reads it. Each way of building it from the sources is a function here
(v11, v11_dec4, pooled_dec4, v11_frontier, v11_bridged); from_sources names the one the figure uses, and python series.py checks the table
against it. A check on the table, not a second copy of it.

fable, 2026-11-11 (claude-fable-5-2). The AECI intervals and the chart dating of the early Mythos Preview
checkpoint are Opus 5.5's, from building that figure the same day; the registry, the Epoch loader and reading the
table, Opus 5.5 (claude-opus-5-5), 2026-11-20; the pooled suite, the 4 December AECI and the constructions on them,
Opus 5.5, 2026-12-04; the 15 December AECI and the bridge, Opus 5.5, 2026-12-15.
"""
import csv, datetime as dt, json, os, re
import numpy as np, yaml

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data') + os.sep

def yr(d):
    if isinstance(d, str): d = dt.date.fromisoformat(d)
    y0 = dt.date(d.year, 1, 1); y1 = dt.date(d.year + 1, 1, 1)
    return d.year + (d - y0).days / (y1 - y0).days

# ---- Epoch: the 12 November snapshot of benchmark_data.zip (scores, every benchmark result, fitted difficulties and
# slopes), and Epoch's model pages for three models on 19 November, a later and partial source that the analyses
# layer on where they say so
EPOCH_DIR = D + 'epoch-2026-11-12' + os.sep
EPOCH_SCORES = {r['Model']: r for r in csv.DictReader(open(EPOCH_DIR + 'eci_scores.csv')) if r['eci']}
EPOCH_ROWS = list(csv.DictReader(open(EPOCH_DIR + 'eci_benchmarks.csv')))
EDI = {r['benchmark_name']: (float(r['edi']), float(r['estimated_slope_scaled'])) for r in csv.DictReader(open(EPOCH_DIR + 'edi_scores.csv'))}
_PAGES = json.load(open(D + os.path.join('epoch-2026-11-19', 'model_pages.json')))
SLUG = {'arc_agi_2': 'ARC-AGI-2', 'arc_agi': 'ARC-AGI', 'rli': 'Remote Labor Index', 'simplebench': 'SimpleBench', 'weirdml': 'WeirdML',
        'weirdml_v3': 'WeirdML v3', 'frontierswe': 'FrontierSWE', 'gso': 'GSO-Bench', 'balrog': 'Balrog', 'apex_agents': 'APEX-Agents',
        'posttrainbench': 'PostTrainBench', 'frontiercode': 'FrontierCode', 'proofbench': 'ProofBench', 'dtbench': 'DTBench'}
PAGE_SCORES = {m: {SLUG.get(k, k): p for k, p in v.items()} for m, v in _PAGES['scores'].items()}
PAGE_ECI = {m: tuple(v) for m, v in _PAGES['eci'].items()}       # (ECI, low, high)

ECI = {}
for m, r in EPOCH_SCORES.items():
    lo = float(r['eci_ci_low']) if r['eci_ci_low'] else float(r['eci'])
    hi = float(r['eci_ci_high']) if r['eci_ci_high'] else float(r['eci'])
    ECI[m] = (yr(r['date']), float(r['eci']), lo, hi)

def eci_frontier(since=2023.0):
    rows = sorted((v[0], v[1], k, v[2], v[3]) for k, v in ECI.items() if v[0] >= since)
    out, best = [], -1
    for t, e, k, lo, hi in rows:
        if e > best:
            best = e; out.append((t, e, k, lo, hi))
    return out

# ---- AECI, digitised from metr.org .../aeci-main.png (pixel centroids of the plotted points)
XT = [214, 358, 504, 650, 792, 937, 1083, 1228, 1371, 1515, 1661]
XD = [yr(dt.date(2024, 4, 1)), yr(dt.date(2024, 7, 1)), yr(dt.date(2024, 10, 1)), yr(dt.date(2025, 1, 1)),
      yr(dt.date(2025, 4, 1)), yr(dt.date(2025, 7, 1)), yr(dt.date(2025, 10, 1)), yr(dt.date(2026, 1, 1)),
      yr(dt.date(2026, 4, 1)), yr(dt.date(2026, 7, 1)), yr(dt.date(2026, 10, 1))]
YT = [381, 509, 636, 764, 1019, 1147, 1274]
YV = [190, 180, 170, 160, 140, 130, 120]
_K, _C = np.polyfit(YT, YV, 1)          # the y axis is linear: one line through the seven ticks
def aeci_at(y): return float(_K * y + _C)
def px(x, y):
    t = np.interp(x, XT, XD) if XT[0] <= x <= XT[-1] else XD[0] + (x - XT[0]) * (XD[-1] - XD[0]) / (XT[-1] - XT[0])
    return float(t), aeci_at(y)
_A = [  # name, x, y, kind, frontier
    ('3 Opus', 163.1, 1214.0, 'public', True), ('3.5 Sonnet', 334.2, 1146.7, 'public', True),
    ('3.5 Sonnet New', 518.1, 1105.8, 'public', True), ('3.7 Sonnet', 727.4, 997.2, 'public', True),
    ('Opus 4', 868.5, 957.9, 'public', True), ('Sonnet 4.5', 1068.2, 919.9, 'public', True),
    ('Opus 4.5', 1160.1, 861.9, 'public', True), ('Opus 4.6', 1264.9, 798.9, 'public', True),
    ('Mythos Preview Early', 1314.0, 734.3, 'internal', True), ('Mythos Preview', 1371.1, 691.8, 'internal', True),
    ('Opus 4.7', 1387.0, 760.5, 'public', False), ('Opus 4.8', 1447.2, 720.4, 'public', False),
    ('Mythos 5', 1467.8, 654.2, 'public', True), ('Model 2 Early', 1529.6, 614.0, 'internal', True),
    ('Opus 5', 1540.6, 644.9, 'public', False), ('Model 2', 1574.0, 584.7, 'internal', True),
    ('Mythos 5.1', 1574.0, 604.6, 'public', False), ('Model 3 Early', 1626.2, 555.2, 'internal', True),
    ('Opus 5.5', 1626.1, 577.1, 'public', False), ('Model 3', 1646.9, 547.5, 'internal', True),
    ('Model 4', 1651.7, 526.2, 'internal', True)]
AECI = [(n,) + px(x, y) + (k, f) for n, x, y, k, f in _A]

# ---- METR measured time horizons (minutes), v1.1
TH = []
for k, v in yaml.safe_load(open(D + 'benchmark_results_1_1.yaml'))['results'].items():
    m = v['metrics']
    TH.append((yr(v['release_date']), m['p50_horizon_length']['estimate'], k, bool(m.get('is_sota')),
               m['p50_horizon_length']['ci_low'], m['p50_horizon_length']['ci_high']))
TH.sort()

# ---- METR's pooled suite (TH1.1 and TH2 together), 20 November 2026: Figure 10's "Data" link in
# https://metr.org/blog/2026-11-20-q4-2026-capability-update/. Public models, dated by public release. The post's other
# datasets are read where a study uses them, through metr_panels.
METR_DIR = D + os.path.join('metr-2026-11-20', 'json') + os.sep
def metr_panels(key):
    """Each panel's tables, by name, from one of the post's datasets: [(title, {table name: rows})]."""
    out = []
    for p in json.load(open(METR_DIR + key + '.json'))['panels']:
        tabs = {}
        for t in p['tables']: tabs.setdefault(t['name'], t['rows'])
        out.append((p.get('title'), tabs))
    return out
L2 = lambda minutes: float(np.log2(minutes / 60))
def metr_horizons(rows, series=None):
    """METR's model rows -> {model: (decimal year, (log2 h, low, high))}."""
    return {r['model']: (yr(r['released']), (L2(r['horizon_minutes']), L2(r['horizon_minutes_low_95']), L2(r['horizon_minutes_high_95'])))
            for r in rows if series is None or r.get('series') == series}
POOLED = metr_horizons(metr_panels('cad6b5d98261f80c')[0][1]['models'])

# ---- Anthropic's AECI, 4 December 2026: the data behind Figure 2 of Jared Kaplan's "Measuring model capabilities for
# pacing the frontier", https://www.anthropic.com/research/measuring-capabilities-pacing-frontier, cut from the chart
# data embedded in the page (data/anthropic-2026-12-04/aeci.csv; the loss charts beside it). One fit, published to 0.1,
# with no intervals. Claude models are scored at their best internal settings and dated at internal release (Claude 2 at
# public release); OpenAI's at public settings. Its x is a decimal year over 365.25 days, which lands each Claude model on
# the internal date METR's chart gives it. Series: ant the record released Claude models, oth other released Claude
# models, int internal Claude models, oai OpenAI's record released models.
def _dec4():
    out = {}
    for r in csv.DictReader(open(D + os.path.join('anthropic-2026-12-04', 'aeci.csv'))):
        x = float(r['x']); d = dt.date(int(x), 1, 1) + dt.timedelta(days=round((x - int(x)) * 365.25))
        out[r['label']] = (r['series'], yr(d), float(r['y']))
    return out
DEC4 = _dec4()                          # label -> (series, decimal year, AECI)

# ---- Anthropic's AECI, 15 December 2026: the data behind Figure 1 of "Evidence from scaling agents at Anthropic",
# https://www.anthropic.com/institute/scaling-agents, cut from the page's chart data (data/anthropic-2026-12-15/aeci.csv,
# chunk 7a of the page's flight data). It is the 11 December risk update's refit after the audit of the benchmark data,
# which risk_dec11.py had read off that update's raster, now published to 0.1 (the raster reading is within 0.16 of
# it): 21 Claude models from 2024, released ('rel') and internal ('int'), at internal release, no intervals, no other lab.
# x as in the 4 December data.
def _dec15():
    out = {}
    for r in csv.DictReader(open(D + os.path.join('anthropic-2026-12-15', 'aeci.csv'))):
        if r['series'] not in ('rel', 'int'): continue
        x = float(r['x']); d = dt.date(int(x), 1, 1) + dt.timedelta(days=round((x - int(x)) * 365.25))
        out[r['label'].split('|')[0]] = (r['series'], yr(d), float(r['y']))
    return out
DEC15 = _dec15()                        # label -> (series, decimal year, AECI)

# ---- OpenAI's OECI, 23 December 2026 (OECI v1.3.1): the interim update to "Research acceleration: The jagged
# frontier", https://openai.com/index/research-acceleration-jagged-frontier/, extracted from the Vega-Lite chart
# (data/openai-2026-12-23/oeci.csv; 179 benchmarks in oeci_benchmarks.csv). 41 plotted model configurations: 20 public
# OpenAI releases and 7 internal OpenAI models (Altair..Gacrux), dated at internal deployment or first recorded
# evaluation, plus successive highs for Anthropic (internal deployment dates from Anthropic's Fig. 2, except Opus 5.6
# at public release) and Google DeepMind (public release). Single effort setting per model across benchmarks.
def _oeci_dec23():
    out = {}
    for r in csv.DictReader(open(D + os.path.join('openai-2026-12-23', 'oeci.csv'))):
        out[r['model']] = dict(provider=r['provider'], series=r['series'], date_basis=r['date_basis'],
                               date=r['date'], t=yr(r['date']), v=float(r['oeci']),
                               lo=float(r['low90']), hi=float(r['high90']),
                               internal=r['series'] == 'OpenAI internal models')
    return out
OECI_DEC23 = _oeci_dec23()              # model -> dict(provider, series, date_basis, date, t, v, lo, hi, internal)

# ---- the record series, as a9l.im's figure carries it (a9lim.github.io content/home/horizons.md)
# AECI 95% intervals: the whiskers on METR's chart (bootstrap over benchmarks), as aeci_whiskers.py reads them.
# 3.5 Sonnet is the scale's anchor and has none.
WHISKER = {'3 Opus': (117.8, 127.5), '3.5 Sonnet New': (127.4, 136.9), '3.7 Sonnet': (138.0, 143.6), 'Opus 4': (140.8, 147.1),
           'Sonnet 4.5': (144.6, 151.1), 'Opus 4.5': (148.4, 155.0), 'Opus 4.6': (153.1, 160.5),
           'Mythos Preview Early': (154.3, 169.5), 'Mythos Preview': (159.9, 172.7), 'Mythos 5': (162.5, 177.1),
           'Model 2 Early': (165.0, 181.9), 'Model 2': (166.7, 185.7), 'Model 3 Early': (169.0, 188.9),
           'Model 3': (169.2, 190.6), 'Model 4': (170.6, 192.8)}
# ---- Fable 5.2's system card (published under Claude Mythos 5.2), https://assets.claude.com/27d60918d218125e7504bc7354c4b4626ec56b11.pdf,
# Table 2.3.5.3.A: AECI on Anthropic's 6 November fit, with global and local 95% intervals, and the internal dates its
# Figure 2.3.5.3.B plots (read off the figure's ticks). Its Mythos 5.2 is METR's Model 3 and its unreleased internal
# research model is METR's Model 4, by date and score; METR's own note in the card names its tested snapshot Model 3 Early.
# The card's AECI is the snapshot Anthropic judged most capable on AI R&D, not necessarily the release snapshot.
CARD = {   # name in the card: (AECI, global low, global high, local low, local high, the AECI chart's label, date plotted)
    'Claude Mythos Preview': (165.71, 162.70, 169.65, 164.01, 168.00, 'Mythos Preview', None),
    'Claude Mythos 5': (168.68, 165.24, 172.99, 167.72, 169.72, 'Mythos 5', None),
    'Claude Opus 5': (169.40, 165.83, 173.89, 168.27, 170.73, 'Opus 5', None),
    'Claude Mythos 5.1': (172.62, 168.51, 177.63, 171.41, 174.10, 'Mythos 5.1', '2026-08-07'),
    'Claude Opus 5.5': (174.78, 170.33, 180.29, 173.47, 176.40, 'Opus 5.5', '2026-09-09'),
    'Claude Mythos 5.2': (177.12, 172.42, 182.94, 175.75, 178.48, 'Model 3', '2026-09-21'),
    'Internal model': (178.78, 173.75, 185.18, 177.08, 180.59, 'Model 4', '2026-09-25'),
}

# ---- one registry of names. A row per model the analyses name, in the spelling of each source:
#   the figure's (and this check's) name | METR v1.1 key | METR's 20 November name | Epoch's name | AECI chart label |
#   Anthropic's 4 December label | Anthropic's 15 December label | OpenAI's 23 December OECI v1.3.1 label.
#   The 4 December GPT-4 is the June 2023 snapshot, not v1.1's March one, and its Opus 4.1 runs without
#   thinking; neither is paired with a v1.1 run, so each has a row of its own.
REGISTRY = [
    ('Claude 2', None, None, None, None, 'Claude 2', None, None),
    ('GPT-2', 'gpt2', None, None, None, None, None, None),
    ('davinci-002', 'davinci_002', None, None, None, None, None, None),
    ('GPT-3.5 Turbo Instruct', 'gpt_3_5_turbo_instruct', None, None, None, None, None, None),
    ('GPT-4', 'gpt_4', 'GPT-4 0314', 'GPT-4 (Mar 2023)', None, None, None, None),
    ('GPT-4 (Jun 2023)', None, None, None, None, 'GPT-4', None, None),
    ('GPT-4 Turbo', 'gpt_4_1106_inspect', 'GPT-4 1106', 'GPT-4 Turbo (Nov 2023)', None, 'GPT-4 Turbo', None, None),
    ('Claude 3 Opus', 'claude_3_opus_inspect', 'Claude 3 Opus', 'Claude 3 Opus', '3 Opus', 'Claude 3 Opus', 'Claude 3 Opus', None),
    ('GPT-4 Turbo (Apr 2024)', 'gpt_4_turbo_inspect', 'GPT-4 Turbo', 'GPT-4 Turbo (Apr 2024)', None, None, None, None),
    ('GPT-4o', 'gpt_4o_inspect', 'GPT-4o', 'GPT-4o (May 2024)', None, 'GPT-4o', None, None),
    ('Claude 3.5 Sonnet', 'claude_3_5_sonnet_20240620_inspect', 'Claude 3.5 Sonnet (Old)', 'Claude 3.5 Sonnet', '3.5 Sonnet', '3.5 Sonnet', 'Claude 3.5 Sonnet', None),
    ('o1-preview', 'o1_preview', 'o1-preview', 'o1-preview', None, 'o1-preview', None, None),
    ('Claude 3.5 Sonnet (Oct 2024)', 'claude_3_5_sonnet_20241022_inspect', 'Claude 3.5 Sonnet (New)', 'Claude 3.5 Sonnet (October 2024)', '3.5 Sonnet New', '3.6 Sonnet', 'Claude 3.5 Sonnet (new)', None),
    ('o1', 'o1_inspect', 'o1', 'o1', None, 'o1', None, 'OpenAI o1-2024-12-17'),
    ('Claude 3.7 Sonnet', 'claude_3_7_sonnet_inspect', 'Claude 3.7 Sonnet', 'Claude 3.7 Sonnet', '3.7 Sonnet', '3.7 Sonnet', 'Claude 3.7 Sonnet', None),
    ('o3', 'o3_inspect', 'o3', 'o3', None, 'o3', None, 'OpenAI o3'),
    ('Claude Opus 4', 'claude_4_opus_inspect', 'Claude Opus 4', 'Claude Opus 4', 'Opus 4', 'Opus 4', 'Claude Opus 4', None),
    ('Claude Opus 4.1', 'claude_4_1_opus_inspect', 'Claude Opus 4.1', 'Claude Opus 4.1', None, None, None, None),
    ('Claude Opus 4.1 (no thinking)', None, None, None, None, 'Opus 4.1 (no thinking)', None, None),
    ('GPT-5', 'gpt_5_2025_08_07_inspect', 'GPT-5', 'GPT-5', None, 'GPT-5', None, 'GPT-5'),
    ('GPT-5 Mini', None, None, 'GPT-5 mini', None, None, None, 'GPT-5 Mini'),
    ('Claude Sonnet 4.5', None, None, 'Claude Sonnet 4.5', 'Sonnet 4.5', 'Sonnet 4.5', 'Claude Sonnet 4.5', None),
    ('GPT-5.1', None, None, 'GPT-5.1', None, None, None, 'GPT-5.1'),
    ('Gemini 3 Pro', 'gemini_3_pro', 'Gemini 3 Pro', 'Gemini 3 Pro', None, None, None, None),
    ('GPT-5.1-Codex-Max', 'gpt_5_1_codex_max_inspect', 'GPT-5.1-Codex-Max', None, None, None, None, None),
    ('Claude Opus 4.5', 'claude_opus_4_5_inspect', 'Claude Opus 4.5', 'Claude Opus 4.5', 'Opus 4.5', 'Opus 4.5', 'Claude Opus 4.5', None),
    ('GPT-5.2', 'gpt_5_2', 'GPT-5.2', 'GPT-5.2', None, 'GPT-5.2', None, 'GPT-5.2'),
    ('Gemini 3 Flash', None, None, 'Gemini 3 Flash', None, None, None, 'Gemini 3 Flash'),
    ('Altair (internal)', None, None, None, None, None, None, 'Altair (internal)'),
    ('GPT-5.3-Codex', 'gpt_5_3_codex', 'GPT-5.3-Codex', None, None, None, None, None),
    ('Claude Opus 4.6', 'claude_opus_4_6_inspect', 'Claude Opus 4.6', 'Claude Opus 4.6', 'Opus 4.6', 'Opus 4.6', 'Claude Opus 4.6', 'Claude Opus 4.6'),
    ('Gemini 3.1 Pro', 'gemini_3_1_pro', 'Gemini 3.1 Pro', 'Gemini 3.1 Pro', None, None, None, 'Gemini 3.1 Pro'),
    ('GPT-5.4', 'gpt_5_4', 'GPT-5.4', 'GPT-5.4', None, 'GPT-5.4', None, 'GPT-5.4'),
    ('GPT-5.4 Mini', None, None, 'GPT-5.4 Mini', None, None, None, 'GPT-5.4 Mini'),
    ('Mythos Preview (early)', 'claude_mythos_preview_early_inspect', 'Claude Mythos Preview (early)', None, 'Mythos Preview Early', None, 'Claude Mythos Preview early snapshot', None),
    ('Mythos Preview', None, None, None, 'Mythos Preview', 'Mythos Preview', 'Claude Mythos Preview', None),
    ('Claude Opus 4.7', None, 'Claude Opus 4.7', 'Claude Opus 4.7', 'Opus 4.7', 'Opus 4.7', None, 'Claude Opus 4.7'),
    ('GPT-5.5', None, 'GPT-5.5', 'GPT-5.5', None, 'GPT-5.5', None, 'GPT-5.5'),
    ('Bellatrix (internal)', None, None, None, None, None, None, 'Bellatrix (internal)'),
    ('GPT-5.5 Instant', None, None, None, None, None, None, 'GPT-5.5 Instant'),
    ('Claude Opus 4.8', None, 'Claude Opus 4.8', 'Claude Opus 4.8', 'Opus 4.8', 'Opus 4.8', None, 'Claude Opus 4.8'),
    ('Claude Fable 5', None, 'Claude Fable 5', 'Claude Fable 5', 'Mythos 5', 'Fable 5', 'Claude Mythos 5', 'Claude Fable 5'),
    ('GPT-5.6 Sol', None, 'GPT-5.6 Sol', 'GPT-5.6 Sol', None, 'GPT-5.6 Sol', None, 'GPT-5.6 Sol'),
    ('GPT-5.6 Terra', None, None, 'GPT-5.6 Terra', None, None, None, 'GPT-5.6 Terra'),
    ('Capella (internal)', None, None, None, None, None, None, 'Capella (internal)'),
    ('GPT-5.6 Luna', None, None, 'GPT-5.6 Luna', None, None, None, 'GPT-5.6 Luna'),
    ('Internal model Jul 2026', None, None, None, 'Model 2 Early', None, 'Model 2 early', None),
    ('Claude Opus 5', None, 'Claude Opus 5', 'Claude Opus 5', 'Opus 5', 'Opus 5', 'Claude Opus 5', 'Claude Opus 5'),
    ('Deneb (internal)', None, None, None, None, None, None, 'Deneb (internal)'),
    ('Electra (internal)', None, None, None, None, None, None, 'Electra (internal)'),
    ('Internal model Aug 2026', None, None, None, 'Model 2', 'Internal model Aug 2026', 'Model 2', None),
    ('Claude Fable 5.1', None, 'Claude Fable 5.1', 'Claude Fable 5.1', 'Mythos 5.1', 'Fable 5.1', 'Claude Mythos 5.1', 'Claude Fable 5.1'),
    ('GPT-6 Astra', None, 'GPT-6 Astra', 'GPT-6 Astra', None, 'GPT-6 Astra', None, 'GPT-6 Astra'),
    ('GPT-6 Sol', None, None, 'GPT-6 Sol', None, None, None, 'GPT-6 Sol'),
    ('Model 3 Early', None, None, None, 'Model 3 Early', None, None, None),
    ('Claude Opus 5.5', None, 'Claude Opus 5.5', 'Claude Opus 5.5', 'Opus 5.5', 'Opus 5.5', 'Claude Opus 5.5', 'Claude Opus 5.5'),
    ('GPT-6 Luna', None, 'GPT-6 Luna', 'GPT-6 Luna', None, None, None, None),
    ('Model 3', None, None, None, 'Model 3', None, None, None),
    ('Internal model Sep 2026', None, None, None, 'Model 4', 'Internal model Sep 2026', 'Model 4', None),
    ('Claude Haiku 5.5', None, 'Claude Haiku 5.5', 'Claude Haiku 5.5', None, None, None, None),
    ('Claude Fable 5.2', None, None, 'Claude Fable 5.2', None, 'Fable 5.2', 'Claude Mythos 5.2', 'Claude Fable 5.2'),      # before release: Model 3 Early and Model 3 (PAIRINGS)
    ('GPT-6.1 Sol', None, None, 'GPT-6.1 Sol', None, None, None, 'GPT-6.1 Sol'),
    ('Fomalhaut (internal)', None, None, None, None, None, None, 'Fomalhaut (internal)'),
    ('Gemini 4 Argon', None, None, 'Gemini 4 Argon', None, None, None, 'Gemini 4 Argon'),
    ('Internal model Oct 2026', None, None, None, None, None, 'Model 5', None),
    ('GPT-6.2 Astra', None, None, 'GPT-6.2 Astra', None, 'GPT-6.2 Astra', None, 'GPT-6.2 Astra'),
    ('Internal model Nov 2026 (early)', None, None, None, None, None, 'Model 6', None),
    ('Gacrux (internal)', None, None, None, None, None, None, 'Gacrux (internal)'),
    ('Gemini 4 Carbon', None, None, 'Gemini 4 Carbon', None, None, None, 'Gemini 4 Carbon'),
    ('GPT-6.2 Sol', None, None, 'GPT-6.2 Sol', None, None, None, 'GPT-6.2 Sol'),
    ('Internal model Nov 2026', None, None, None, None, 'Internal model Nov 2026', 'Model 7', None),
    ('Gemini 4 Neon', None, None, 'Gemini 4 Neon', None, None, None, 'Gemini 4 Neon'),
    ('GPT-Ada', None, None, 'GPT-Ada', None, None, None, 'GPT-Ada'),
    ('GPT-6.3 Astra', None, None, 'GPT-6.3 Astra', None, None, None, 'GPT-6.3 Astra'),
    ('Claude Opus 5.6', None, None, 'Claude Opus 5.6', None, None, None, 'Claude Opus 5.6'),
]
FIG, V11, METR, EPOCH, CHART, DEC, D15, OECI23 = range(8)
def names(a, b):
    """{name in source a: name in source b} over the registry rows that have both."""
    return {r[a]: r[b] for r in REGISTRY if r[a] and r[b]}
NAME = names(V11, FIG)                  # v1.1 key -> the figure's name
PAIR = names(V11, EPOCH)                # the 20 v1.1 models Epoch also scores
ON_CHART = names(V11, CHART)            # the 8 v1.1 models on METR's AECI chart
PUBLIC = names(CHART, EPOCH)            # the 14 released Claude models on METR's AECI chart, chart label -> Epoch's name
# METR's internal checkpoints: what each is, or might be, and on what evidence. 'stated': a source says so. 'supported':
# date and score match a source that names the model. 'speculative': a guess by score, which no source makes. Model 3
# and Model 3 Early are Fable 5.2 before release; their AECI is not the released model's, so they stay out of PUBLIC.
# The 4 December chart scores the same dates higher at the top (its scale against the chart's: aeci_dec4.py).
PAIRINGS = {   # chart label: (model, status, evidence)
    'Model 3 Early': ('Claude Fable 5.2', 'stated', "METR's note in Fable 5.2's system card names the snapshot it tested Model 3 Early"),
    'Model 3': ('Claude Fable 5.2', 'supported', "the card's most capable pre-release Fable 5.2 snapshot: 21 Sep, 177.12 on its refit; "
                'the chart: 22 Sep, 176.96; the 4 December chart dates Fable 5.2 22 Sep, 179.4'),
    'Model 4': ('Internal model Sep 2026', 'supported', "the card's unreleased internal research model: 25 Sep, 178.78 on its refit; "
                "the chart: 25 Sep, 178.63; the 4 December chart's internal model of 25 Sep, 181.8. Not a public model"),
    'Model 2': ('Internal model Aug 2026', 'supported', "the 4 December chart's internal model of 7 Aug, the chart's date, beside "
                'Fable 5.1 released that day: 175.8 against the chart\'s 174.04. Not a public model'),
    'Model 2 Early': ('Internal model Jul 2026', 'supported', "the 15 December chart's internal Model 2 early, 12 Jul, 171.3, a "
                      'point apart from Fable 5.1 (17 Aug, 173.9); the chart: 10 Jul. Not a public model (until 15 December '
                      'this was a guess at Fable 5.1, by score)'),
}
def paired(*status):
    """Chart label -> Epoch's name for the pairings with one of these statuses (public models only)."""
    return {k: m for k, (m, s, _) in PAIRINGS.items() if s in status and m.startswith('Claude')}
EARLY = 'claude_mythos_preview_early_inspect'

def day(t):
    """The date of a decimal year, to the nearest day."""
    y = int(t); y0 = dt.date(y, 1, 1)
    return y0 + dt.timedelta(days=round((t - y) * (dt.date(y + 1, 1, 1) - y0).days))

def row(name, t, th=None, aeci=None):
    """One model: a decimal year, then (value, low, high) for its horizon in log2 hours and for its score, or None."""
    return dict(name=name, t=float(t), th=th, aeci=aeci)

def models():
    """(record series, calibration-only models): the figure's two tables, read by the site's reader (bridge.mjs)."""
    from bridge import js
    r = js('read'); tup = lambda v: None if v is None else (v['v'], v['lo'], v['hi'])
    return tuple([row(m['name'], m['t'], tup(m['th']), tup(m['aeci'])) for m in r[k]] for k in ('series', 'calibration'))

# ---- the figure's constructions. Each returns (record series, calibration-only models), rounded as the table prints
# them: horizons to four figures in minutes, AECI as its source gives it.
_l2r = lambda minutes: float(np.log2(float(f'{minutes:.4g}') / 60))
def _line(rows):
    """log2 h = b0 + b1 (AECI - 150) by least squares through rows with both: (b0, b1)."""
    x = np.array([m['aeci'][0] - 150 for m in rows]); y = np.array([m['th'][0] for m in rows])
    b1, b0 = np.polyfit(x, y, 1); return float(b0), float(b1)
def _record(rows, value, best=-np.inf):
    """The running record by date, by value(row); of two models on one day only the better can count."""
    out = []
    for m in sorted(rows, key=lambda m: (m['t'], -value(m))):
        if value(m) > best and not (out and out[-1]['t'] == m['t']): best = value(m); out.append(m)
    return out
FIG_DEC = names(FIG, DEC); DEC_FIG = names(DEC, FIG); METR_FIG = names(METR, FIG)
def _dec4(fig, openai=False):
    """A model's 4 December AECI as a reading, or None; OpenAI's only if asked for."""
    d = DEC4.get(FIG_DEC.get(fig))
    return (d[2], None, None) if d and (openai or d[0] != 'oai') else None

def v11(early='chart'):
    """The figure from 11 November to 4 December: METR's v1.1 record horizons, AECI read off METR's chart for the eight
    Claude models v1.1 also measures, and the chart's internal record holders after the last measured model, carried into
    v1.1 hours by the map of v1.1 hours on AECI. The studies of 11 to 20 November run on it.

    Measured record holders take their public release date; internal checkpoints the date METR's AECI chart gives them
    (when most Anthropic staff could use them). The early Mythos Preview checkpoint is one; early='file' dates it as
    METR's horizon file and the tweet do, by the public Mythos Preview release."""
    A = {a[0]: a for a in AECI}
    score = lambda n: (round(A[n][2], 2), *WHISKER.get(n, (None, None)))
    series, calibration = [], []
    for t, v, k, sota, lo, hi in TH:
        n = ON_CHART.get(k)
        if not (sota or n): continue
        if k == EARLY and early == 'chart': t = yr(day(A[n][1]))
        (series if sota else calibration).append(row(NAME.get(k, k), t, tuple(_l2r(x) for x in (v, lo, hi)), score(n) if n else None))
    last = A[ON_CHART[EARLY]][1]            # AECI record holders after the last measured one
    series += [row(a[0], yr(day(a[1])), aeci=score(a[0])) for a in AECI if a[4] and a[1] > last]
    return sorted(series, key=lambda r: r['t']), calibration

def v11_dec4():
    """v11 with Anthropic's 4 December AECI in place of METR's chart (the table on the morning of 4 December): the same
    v1.1 record horizons; the seven Claude models v1.1 also measures scored on the new fit (the early Mythos Preview
    checkpoint has no point there, so it counts as measured only); and the Claude record holders on the new chart after
    the last measured model, at its internal dates, carried into v1.1 hours by the map refitted on the seven."""
    S, C = v11()
    swap = lambda m: row(m['name'], m['t'], m['th'], _dec4(m['name']) if m['th'] else None)
    meas, cal = [swap(m) for m in S if m['th']], [swap(m) for m in C]
    b0, b1 = _line([m for m in [*meas, *cal] if m['aeci']])
    val = lambda m: m['th'][0] if m['th'] else b0 + b1 * (m['aeci'][0] - 150)
    last = max(m['t'] for m in meas)
    conv = [row(DEC_FIG[k], t, aeci=(a, None, None)) for k, (s, t, a) in DEC4.items() if s != 'oai' and t > last]
    return meas + _record(conv, val, max(val(m) for m in meas)), cal

def pooled_dec4():
    """v1.1's record horizons before GPT-4o, then METR's pooled suite from GPT-4o (public models, by public release),
    Anthropic's 4 December AECI for the Claude models the suite measures, and the Claude models it doesn't measure whose
    AECI is within or above those (Mythos Preview, Fable 5.2 before release, the internal models; at the chart's internal
    dates), carried into pooled hours by the map of pooled hours on AECI over the measured Claude models. OpenAI's models
    stay without an AECI: on this ruler they buy a doubling with fewer AECI points than Claude's (aeci_dec4.py), and every
    model with both values enters the map, which converts only Claude models."""
    t0 = POOLED['GPT-4o'][0]
    early = [row(NAME.get(k, k), t, tuple(_l2r(x) for x in (v, lo, hi))) for t, v, k, sota, lo, hi in TH if sota and t < t0]
    pub = [row(METR_FIG[n], t, tuple(_l2r(60 * 2 ** x) for x in th), _dec4(METR_FIG[n])) for n, (t, th) in POOLED.items()]
    pairs = [m for m in pub if m['aeci']]
    b0, b1 = _line(pairs)
    val = lambda m: m['th'][0] if m['th'] else b0 + b1 * (m['aeci'][0] - 150)
    floor, measured = min(m['aeci'][0] for m in pairs), {m['name'] for m in pub}
    conv = [row(DEC_FIG[k], t, aeci=(a, None, None)) for k, (s, t, a) in DEC4.items()
            if s != 'oai' and a >= floor and DEC_FIG[k] not in measured]
    rec = _record([*pub, *conv], val)
    return early + rec, [m for m in pairs if m not in rec]

def _frontier(score, dated):
    """v11_frontier's rule on one AECI source: score(name) -> AECI or None; dated, {name: decimal year} for every model
    the source scores, at its date."""
    A = {a[0]: a for a in AECI}
    sc = lambda n: (lambda v: None if v is None else (v, None, None))(score(n))
    meas = [row(NAME[k], yr(day(A[ON_CHART[k]][1])) if k == EARLY else t, tuple(_l2r(x) for x in (v, lo, hi)), sc(NAME[k]))
            for t, v, k, sota, lo, hi in TH]
    measured = {m['name'] for m in meas}
    only = [row(n, t, aeci=sc(n)) for n, t in dated.items() if n not in measured]
    pairs = [m for m in meas if m['aeci']]
    b0, b1 = _line(pairs)
    hv = lambda m: m['th'][0] if m['th'] else b0 + b1 * (m['aeci'][0] - 150)
    av = lambda m: m['aeci'][0] if m['aeci'] else 150 + (m['th'][0] - b0) / b1
    series, bh, ba = [], -np.inf, -np.inf
    for m in sorted([*meas, *only], key=lambda m: (m['t'], -hv(m))):
        if hv(m) > bh and av(m) > ba and not (series and series[-1]['t'] == m['t']): series.append(m)
        bh, ba = max(bh, hv(m)), max(ba, av(m))
    return series, [m for m in pairs if m not in series]

def v11_frontier():
    """a9's construction of 4 December: METR's v1.1 horizons and Anthropic's 4 December AECI, the map through every model
    that has both whatever its lab, and only frontier models plotted and fitted, so neither view dips. A model is on the
    frontier if no earlier model beats it on horizon or on AECI, each value measured or reported where there is one and
    carried through the map where not. Candidates: every v1.1 model at its public release (the early Mythos Preview
    checkpoint at the date METR's AECI chart gave it), and every model on the 4 December chart without a v1.1 run, at
    the chart's date. Of two on one day only the better by horizon can count; models with both values off the frontier
    calibrate only."""
    return _frontier(lambda n: (lambda d: d and d[2])(DEC4.get(FIG_DEC.get(n))), {DEC_FIG[k]: t for k, (s, t, a) in DEC4.items()})

# The 15 December fit scores only Claude models. Every model it doesn't score (OpenAI's; Claude 2, Opus 4.1 without
# thinking, Opus 4.7 and 4.8) is carried from the 4 December fit by a bridge, the least-squares line of 15 December AECI on
# 4 December AECI through the Claude models both fits score, taken over the range of the bridged models the map pairs:
# 4 December AECI up to the highest such pair (GPT-5.4, 160.2), eight Claude models from 124.2 to 157.6. Bridged values
# round to 0.1, the precision of both sources. a9's call, 15 December: a bridge over a splice.
FIG_D15, D15_FIG = names(FIG, D15), names(D15, FIG)
def _bridge():
    top = max(DEC4[FIG_DEC[NAME[k]]][2] for _, _, k, *_ in TH if NAME[k] in FIG_DEC and NAME[k] not in FIG_D15)
    x, y = np.array([(DEC4[FIG_DEC[f]][2], DEC15[l][2]) for f, l in FIG_D15.items() if f in FIG_DEC and DEC4[FIG_DEC[f]][2] <= top]).T
    p, q = np.polyfit(x, y, 1); r = y - (p * x + q)
    return dict(p=float(p), q=float(q), n=len(x), top=float(top), lo=float(x.min()), hi=float(x.max()), sd=float(np.sqrt(r @ r / (len(x) - 2))))
BRIDGE = _bridge()
def aeci15(name):
    """A model's AECI on the 15 December fit: its own score where the fit has one, else its 4 December score bridged."""
    if name in FIG_D15: return DEC15[FIG_D15[name]][2]
    if name in FIG_DEC: return round(BRIDGE['p'] * DEC4[FIG_DEC[name]][2] + BRIDGE['q'], 1)
    return None

def v11_bridged():
    """v11_frontier on the 15 December AECI: each model's own 15 December score and date where the new fit has it, the
    bridged 4 December score and the 4 December date where it doesn't."""
    dated = {DEC_FIG[k]: t for k, (s, t, a) in DEC4.items()} | {D15_FIG[k]: t for k, (s, t, a) in DEC15.items()}
    return _frontier(aeci15, dated)

def pooled_combined():
    """a9's construction of 24 December: METR v1.1 before GPT-4o, METR's pooled suite (TH1.1 + TH2) from GPT-4o on,
    Anthropic's 15 December AECI (with Anthropic's own codenames: Model 2 early through Model 7), and OpenAI's
    23 December OECI v1.3.1 (OpenAI models excluding o1). Returns one unified row list matching content/home/horizons.md."""
    t0 = POOLED['GPT-4o'][0]
    g4 = lambda x: (lambda v: f'{float(v):.0f}' if 'e+' in v else v)(f'{x:.4g}')
    out = []
    for t, v, k, sota, lo, hi in TH:
        if sota and t < t0:
            out.append(dict(name=NAME.get(k, k), t=t, th=tuple(_l2r(x) for x in (v, lo, hi)), aeci=None, oeci=None))
    raw_pool = {METR_FIG[r['model']]: r for r in metr_panels('cad6b5d98261f80c')[0][1]['models']}
    o23_fig = names(OECI23, FIG); fig_o23 = names(FIG, OECI23)
    for fn, r in raw_pool.items():
        th = tuple(_l2r(r[k]) for k in ('horizon_minutes', 'horizon_minutes_low_95', 'horizon_minutes_high_95'))
        aeci = (DEC15[FIG_D15[fn]][2], None, None) if fn in FIG_D15 else None
        od = OECI_DEC23.get(fig_o23.get(fn))
        oeci = (od['v'], od['lo'], od['hi']) if (od and od['provider'] == 'OpenAI' and fn != 'o1') else None
        out.append(dict(name=fn, t=yr(r['released']), th=th, aeci=aeci, oeci=oeci))
    meas = {m['name'] for m in out}
    a_floor = min(m['aeci'][0] for m in out if m['aeci'])
    codenames = {'Claude Mythos Preview early snapshot': 'Claude Mythos Preview (early)', 'Claude Mythos 5.2': 'Claude Fable 5.2'}
    for k, (sr, t, a) in DEC15.items():
        fn = D15_FIG[k]
        if fn in meas or a < a_floor or k == 'Model 5': continue
        out.append(dict(name=codenames.get(k, k), t=t, th=None, aeci=(a, None, None), oeci=None))
    o_best = min(m['oeci'][0] for m in out if m['oeci'])
    for om, d in sorted(OECI_DEC23.items(), key=lambda kv: (kv[1]['date'], -kv[1]['v'])):
        if d['provider'] != 'OpenAI' or om == 'GPT-5.2': continue
        fn = o23_fig[om]
        if d['v'] > o_best:
            o_best = d['v']
            if fn not in meas:
                out.append(dict(name=fn.replace(' (internal)', ''), t=d['t'], th=None, aeci=None, oeci=(d['v'], d['lo'], d['hi'])))
    out.sort(key=lambda m: (day(m['t']).isoformat(), m['name']))
    return out

from_sources = pooled_combined          # the construction the figure's table is built by (a9's calls, 24 December)

def table(build=None):
    """The figure's table as a construction (from_sources by default) makes it, as lines of content/home/horizons.md."""
    build = build or from_sources
    res = build()
    cells = lambda r, fv, fc: ('', '') if r is None else (fv(r[0]), '' if r[1] is None else f'{fc(r[1])}–{fc(r[2])}')
    g4 = lambda x: (lambda v: f'{float(v):.0f}' if 'e+' in v else v)(f'{x:.4g}')
    if isinstance(res, list):
        out = ['| Model | Date | Horizon (min) | Horizon 95% | AECI | OECI | OECI 90% |', '| --- | --- | --- | --- | --- | --- | --- |']
        for r in res:
            th = r['th'] and tuple(60 * 2 ** x for x in r['th'])
            a = '' if r['aeci'] is None else f"{r['aeci'][0]:.1f}"
            c = (r['name'], day(r['t']).isoformat(), *cells(th, g4, g4), a, *cells(r['oeci'], lambda x: f'{x:.1f}', lambda x: f'{x:.1f}'))
            out.append(re.sub(' +', ' ', '| ' + ' | '.join(c) + ' |'))
        return out
    S, C = res
    places = 1 if all(round(m['aeci'][0], 1) == m['aeci'][0] for m in [*S, *C] if m['aeci']) else 2
    out = []
    for head, rows in zip(('Model', 'Calibration only'), (S, C)):
        out += [f'| {head} | Date | Horizon (min) | Horizon 95% | AECI | AECI 95% |', '| --- | --- | --- | --- | --- | --- |']
        for r in rows:
            th = r['th'] and tuple(60 * 2 ** x for x in r['th'])
            c = (r['name'], day(r['t']).isoformat(), *cells(th, g4, g4), *cells(r['aeci'], lambda x: f'{x:.{places}f}', lambda x: f'{x:.1f}'))
            out.append(re.sub(' +', ' ', '| ' + ' | '.join(c) + ' |'))
    return out

if __name__ == '__main__':
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'content', 'home', 'horizons.md')
    theirs = [l.rstrip() for l in open(here) if l.startswith('|')]; mine = table()
    print('the figure\'s table against its sources:', 'identical' if mine == theirs else 'DIFFERENT')
    for a, b in zip(mine, theirs):
        if a != b: print('  sources:', a, '\n  table:  ', b)
    A_ = {a[0]: a for a in AECI}
    print("METR's internal checkpoints:")
    for k, (m, st, ev) in PAIRINGS.items(): print(f'  {k:14s} {m:24s} {st:12s} {ev}')
    print("Fable 5.2's system card against the readings of METR's chart (AECI, then date; the card is a later refit):")
    for n, (v, gl, gh, ll, lh, lab, d) in CARD.items():
        print(f"  {n:22s} card {v:6.2f} (global {gl:.1f}–{gh:.1f})  chart's {lab:15s} {A_[lab][2]:6.2f}  {v - A_[lab][2]:+.2f}"
              + (f"   dated {d}, chart {day(A_[lab][1])}" if d else ''))
    print('AECI (digitised):')
    for a in AECI: print(f'  {a[0]:22s} {a[1]:.3f}  {a[2]:6.1f}  {a[3]:8s} {"frontier" if a[4] else ""}')
    print('check: Model 4 should be 178.6; 3.5 Sonnet 130')
    print("Anthropic's 4 December AECI (series, internal date, AECI):")
    for k, (sr, t, a) in DEC4.items(): print(f'  {k:24s} {sr}  {day(t)}  {a:6.1f}')
    print('ECI frontier:')
    for f in eci_frontier(): print(f'  {f[0]:.3f} {f[1]:6.1f} {f[2]}')
    miss = [v for v in PAIR.values() if v not in ECI]; print('missing pairs', miss)
    print('unpaired METR models:', [k for _, _, k, _, _, _ in TH if k not in PAIR])
