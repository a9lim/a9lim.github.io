# horizons

The analysis behind the figure at a9l.im/#fits ("In the foothills of the
singularity", `content/home/horizons.md`, fitted at build time by
`tools/horizon-fit.mjs`). It began on 9 November 2026 as a check of Benjamin
Todd's plot of log AI time horizon against log time left until a fitted
singularity: a straight line, August 2027, exponent 5.6. It lived in another
workspace as `reverse-log` until 2026-11-20; a pointer there leads here. Work
of a9 and Claude, 11 November to 15 December 2026. Nothing here is staged or deployed;
`data/`, the plots and `result.json` are ignored, and all but `data/`
regenerate from the scripts, which print every number.

**Where it stands.** The plot reproduces (2027.65, 95% 2027.40 to 2028.00),
but a straight line on those axes is weak evidence: the singularity date is
fitted to make it straight. What favored the hyperbola (a9's point) is that
the date hasn't slid later as data arrived since December 2024. That and the
hyperbola's AICc edge both rest on internal checkpoints carried into hours by
a map of v1.1 hours on AECI calibrated well below them. METR's 20 November
measurements put that map 0.9 to 1.8 doublings high from AECI 160 up; on
METR's pooled ruler the date is 2028.70, the hyperbola loses its lead, and
the date slides out about as fast as the calendar. Epoch's ECI, its subsets
and OpenAI's OECI agree with METR.

Anthropic's 4 December AECI (`aeci_dec4.py`) publishes the numbers, adds an
internal model of 10 November at 186.3, and scores OpenAI's models on the same
fit. Its top runs 12% wider than METR's chart. Through the v1.1 map, now
calibrated only to 157.6, that alone moves the date to 2027.45 and puts the
November model at 1,025 h (Opus 5.5 at 263 h, against 39 h measured on the
pooled suite). On the pooled suite, whose Claude models now reach 177.4, the
map absorbs the rescaling: 2028.74 (2028.19 to 2029.54), a tie, the date
still sliding. The November model lands nearer the hyperbola on both rulers,
inside both bands. What's left is one slope: a doubling of measured horizon
costs Claude 8.2 AECI points and OpenAI 5.5 on the pooled suite (OpenAI 5.4 on
v1.1 too). At Claude's own slope the curves tie; at OpenAI's the hyperbola
leads by 4.4 and the date holds still (2028.10). From 4 December the figure
ran on `v11_frontier` (a9's calls, over the pooled construction I
recommended): v1.1 hours and the published AECI, the map through every model
with both whatever its lab (15 pairs to 160.2, 5.12 points a doubling,
scatter 0.46 doublings), and frontier models only, so neither view dips. Its
date was 2027.83 (2027.50 to 2028.37), the hyperbola 6.9 AICc ahead, and the
date holds still (drift tau +0.16, −0.16 years since December 2025); the
ruler at the top stays the open question. On the same index OpenAI's own
record doesn't ask for a singularity, and one date for both labs fits worse
than a date each: the hyperbola's support is Claude's trajectory on AECI.

Anthropic's 11 December AI R&D risk update (`risk_dec11.py`) re-scores every
Claude model after a benchmark audit (2.17x slope change, Model 7, the
November model, at 187.15) and doesn't move the date: 2027.86 (2027.54 to
2028.35). The RSI working paper beside it runs on the 4 December scores, and
its estimating equation holds both of the figure's curves: the hyperbola is
its a = 0 edge, all acceleration put down to feedback. On Claude's AECI alone
that edge gives 2027.78 to 2027.89 but can't be told from the paper's other
cases; the long record is what pins it, and on the pooled ruler it loosens
to the paper's λ = 0.1 corner (2029 to 2031).

Anthropic's 15 December post on scaling agents publishes that refit as
numbers (`aeci_dec15.py`), and since then the figure runs on it
(`v11_bridged`, a9's call): Claude's scores as published, and every other
model's 4 December score carried onto the new fit by a bridge through the
Claude models both fits score. The date stays 2027.83 (2027.54 to 2028.27),
+8.5. Of the three forms a9 asked about, the hyperbola fits best (Akaike
weight 0.93; an exponential whose doubling time shifts twice 0.05, the
double exponential 0.01) and forecasts best from every cut in 2026. The
double exponential is the form the record rules out (1% of its simulated
histories fit this hyperbolically, 3% hold the date this still); two shifts
survive both tests (14%, 50%) and are what the next few points have to
decide against. From cuts before 2026 the hyperbola's date swings (2026.7
to 2028.0); since November 2025 it has held between 2027.59 and 2027.99.
So since 15 December the figure's second curve is that piecewise
exponential, in place of the double exponential (a9's call): the strongest
alternative without a singularity, not the weakest.

## Run it

    python series.py         # the figure's table checked against its sources; inputs and pairings
    python aeci_whiskers.py  # re-read the AECI intervals off METR's chart
    python replicate.py; python chart.py   # the 11 November check: tables, result.json, horizon-singularity-check.png
    python fit.py            # the score-to-horizon map, and each series on its own
    python three_scales.py; python conversions.py   # ECI as a third view, under each conversion
    python scores_vs_horizon.py; python aeci_eci_conversions.py   # its two plots
    python eci_gap.py        # what Claude's ECI shortfall at equal horizon is made of
    python software_route.py; python software_fit.py; python software_plot.py   # horizon through Epoch's software ECI
    python oeci.py; python oeci_plot.py   # OECI beside the other rulers, oeci.png
    python oeci_routes.py    # what each index weights; GPT-6.2 Astra carried onto AECI by several routes
    python aeci_subset.py    # speculative: Epoch benchmarks picked to imitate AECI (about 30 s)
    python aeci_imitation.py # that imitation against METR, every lab on it: aeci-imitation.png
    python metr_q4.py; python metr_q4_plot.py   # METR's 20 November update against the fit, metr-q4.png
    python metr_rulers.py    # those measurements beside ECI, its subsets and OECI (about a minute)
    python rulers_plot.py    # ruler-*.png: each ruler, the conversions, every ruler in pooled hours
    python regimes.py; python regimes_plot.py   # double exponential against one and two breaks, regimes.png
    python aeci_dec4.py; python aeci_dec4_plot.py   # Anthropic's 4 December AECI against the figure, aeci-dec4.png
    python map_labs_plot.py  # the figure's map with and without OpenAI's pairs, map-labs.png
    python risk_dec11.py; python risk_dec11_plot.py   # the 11 December risk update and the RSI paper, risk-dec11.png
    python aeci_dec15.py; python aeci_dec15_plot.py   # the 15 December AECI bridged; three forms, trimmed fits, aeci-dec15.png
    python oeci_dec23.py; python oeci_dec23_plot.py   # OpenAI's 23 Dec OECI v1.3.1 vs AECI, METR & Epoch ECI, oeci-dec23-*.png

numpy, scipy, pyyaml, matplotlib and Pillow (shared venv), and node for the site's fit.

## One source for each thing

- **The fit** is `tools/horizon-fit.mjs` alone; its header describes it.
  `fit.py` calls it through `bridge.py` and `bridge.mjs` (one node process per
  Python session, JSON lines, unrounded): the hyperbola, the double
  exponential (fitted for the analysis, no longer drawn) and the piecewise
  exponential (`fit.fit_pw2`, `fit.pw`). `fit.breaks` remains for studies
  that search knots under other rules (one break; `regimes.py`'s variants).
  The refit chart under the figure (the singularity as of each release) runs
  in the AECI view since 15 December (a9's call), with today's scores and a
  map held to the pairs released by then; it starts at GPT-4o, since the
  horizon-only models before it need a map from three pairs. From o1 on it
  stays within 0.3 years of the hours-view refits it replaced.
- **The figure's series** is the table in `content/home/horizons.md`, read by
  `series.models()` with the build's own reader. Each way of building it is a
  function in `series.py`: `v11` (v1.1 hours, METR's chart; the table from
  11 November to 4 December, and what the studies of 11 to 20 November run
  on), `v11_dec4` (the same with the 4 December AECI; the table on the
  morning of 4 December), `pooled_dec4` (METR's pooled suite, the 4 December
  AECI, Claude's own map), `v11_frontier` (v1.1 hours, the 4 December AECI,
  the map through every pair, frontier models only; the table from 4 to
  15 December), `v11_bridged` (the same on the 15 December AECI, other
  labs bridged from 4 December through `series.BRIDGE`; the table since
  15 December). `from_sources` names
  the one the table is built by; `python series.py` checks the table against
  it, and `series.table(build)` prints any of them as the content file's
  lines. A check, not a second source.
- **Model names** are `series.REGISTRY` (a column per source, the 4 and
  15 December labels included); `series.PAIRINGS` says what each
  internal checkpoint is, with a status (stated, supported, speculative) and
  its evidence; `series.PUBLIC` holds the 14 released Claude models;
  `series.CARD` Fable 5.2's card values.
- **Epoch's data** is the 12 November snapshot; the 19 November model pages
  are used only where a study says so. Plot labels are computed.

## Inputs

Retrieved 2026-11-11 unless dated; local copies in `data/`.

- `benchmark_results_1_1.yaml`: METR's horizons, v1.1,
  `https://metr.org/assets/benchmark_results_1_1.yaml`.
- `aeci-main.png`: the AECI chart in METR's assessment of AI R&D acceleration
  at Anthropic (5 Nov 2026),
  `https://metr.org/blog/2026-11-05-anthropic-ai-rd-acceleration-assessment/`.
  No numbers were published; `series.py` holds each point's pixel centroid
  (Model 4 reads 178.63 against 178.6 in METR's text). The chart dates models
  by internal availability, 3 to 13 days before release for public models.
- `epoch-2026-11-12/`: `https://epoch.ai/data/benchmark_data.zip`;
  `epoch-2026-11-19/model_pages.json`: the props in Epoch's model pages for
  GPT-6.2 Astra, Fable 5.2 and GPT-6 Astra.
- `openai-2026-11-18/`: the Vega-Lite datasets in
  `https://openai.com/index/research-acceleration-jagged-frontier/` (original
  18 November OECI v1.1). openai.com refuses scripted fetches (403), so these
  were read in the browser pane.
- `openai-2026-12-23/`: the 23 December 2026 interim update to the same post
  (OECI v1.3.1, `series.OECI_DEC23`): 41 plotted model configurations (20
  public OpenAI releases and 7 internal OpenAI models, Altair through Gacrux,
  at internal deployment or first recorded evaluation; Anthropic models at
  internal release from Anthropic's Fig. 2 except Opus 5.6 at public release;
  Gemini at public release) and 179 benchmark versions (`oeci_benchmarks.csv`),
  refitted with one effort setting per model across benchmarks.
- `epoch-2026-12-24/`: fresh `https://epoch.ai/data/benchmark_data.zip`
  snapshot (24 December 2026, through GPT-Ada 177.25 and Claude Opus 5.6
  174.70); used by `oeci_dec23.py` while earlier studies keep
  `epoch-2026-11-12/`.
- `metr-2026-11-20/json/`: each figure's "Data" link in
  `https://metr.org/blog/2026-11-20-q4-2026-capability-update/` (plain curl
  works): `cad6b5d98261f80c` the pooled suite (Fig. 10), `8835b7b420aed38c`
  its task sets apart (Fig. 11), `e401db69f8d499a7` MCI (Fig. 12),
  `d2d1f05c433c83d2` and `85b25e40045da867` alternative task times (Figs. 25,
  23); MCI for GPT-6 Luna and Haiku 5.5 from Fig. 39.
- `anthropic-2026-12-04/`: the chart data embedded in Jared Kaplan's
  "Measuring model capabilities for pacing the frontier",
  `https://www.anthropic.com/research/measuring-capabilities-pacing-frontier`
  (plain curl works): `aeci.csv` (Figure 2, `series.DEC4`), the loss and
  loss-against-AECI charts beside it, and the page. AECI to 0.1, no intervals;
  Claude at best internal settings and dated at internal release, OpenAI at
  public settings. Its x is a decimal year over 365.25 days, which lands all
  17 models it shares with METR's chart on the chart's day. Its GPT-4 is the
  June 2023 snapshot.
- `anthropic-2026-11-fable-5-2-card/`: Fable 5.2's system card (as Claude
  Mythos 5.2),
  `https://assets.claude.com/27d60918d218125e7504bc7354c4b4626ec56b11.pdf`,
  Table 2.3.5.3.A and Figure 2.3.5.3.B.
- `anthropic-2026-12-11/` (retrieved 2026-12-12; plain curl works): the AI
  R&D Risk Update, `https://www.anthropic.com/dec-2026-aird-risk-update`
  (it resolves to a PDF on assets.claude.com), with `figure-2.1.1.A.png`, its
  AECI chart, extracted from page 8. That refit was published only as the
  raster until 15 December; `risk_dec11.py` reads it (to about 0.1 points
  and a day). The
  alignment update, `https://www.anthropic.com/dec-2026-alignment-risk-update`;
  the overview, `https://www.anthropic.com/news/risk-report-updates`; and the
  working paper, Jones, Hermle, Jones, Korinek, Tonetti and McCrory,
  "Recursive Self-Improvement and the Pace of AI Progress",
  `https://www.anthropic.com/research/working-papers/2026-04`, with its
  summary, `https://www.anthropic.com/research/acceleration-in-ai-capabilities`.
  The paper's data are the 4 December scores (its Figure 1 note).
- `anthropic-2026-12-15/`: "Evidence from scaling agents at Anthropic",
  `https://www.anthropic.com/institute/scaling-agents` (plain curl works):
  `aeci.csv` (`series.DEC15`), Figure 1's second panel, cut from chunk `7a`
  of the page's flight data (`flight.txt`; the chart object's data field is
  a reference to it). The 11 December refit to 0.1: 21 Claude models from
  2024, released and internal, at internal release; no other lab, no
  intervals. Its x is a decimal year as on 4 December.
- The tweet, `https://x.com/ben_j_todd/status/2119787039210049930`, and
  Nikola Jurkovic's map, `TH = 3.46 h * exp(0.148 * (AECI - 150))`,
  `https://x.com/nikolaj2030/status/2118777653981507716`.

## How the series is built

- The table in `content/home/horizons.md` is the one place the numbers are
  edited; no fit numbers live anywhere else. `python series.py` reports a
  row from a source outside the construction `series.from_sources` names as
  DIFFERENT; each construction is a function there.
- The content file dates measured models by public release and AECI points
  by the chart's internal dates.
- The series is frontier models only (a9, 4 December): a model enters if no
  earlier model beats it on horizon or on AECI, measured or reported where it
  has the value and through the map where not, so neither view dips; the
  build throws if one does. Restarting the record later lets in models below
  it, and of two on one day only the better by horizon counts.
- Every AECI comes from one fit. METR's chart (21 points), the card (6
  November), Anthropic's 4 December chart and the 11 December risk update
  (published as numbers on 15 December) are four refits, and each widens the
  top, so a new fit replaces a whole column rather than splicing into one. A model
  the newest fit doesn't score keeps its last score, carried across by a
  bridge: the line between
  the two fits through the models both score, over the range of the models
  it carries (a9, 15 December; `series.BRIDGE`, eight Claude models up to
  157.6 for OpenAI's pairs up to 160.2, scatter 0.22). A splice would put
  the date at 2027.86, the bridge 2027.83.
- The map goes through every model with both a v1.1 horizon and an AECI,
  whatever its lab (a9, 4 December); those off the frontier sit in the
  calibration table. Anthropic's GPT-4 is the June 2023 snapshot and its Opus
  4.1 runs without thinking, so neither pairs with a v1.1 run.
- Names live in `series.REGISTRY`, checkpoint identities in
  `series.PAIRINGS`. `series.PUBLIC` leaves out pre-release snapshots
  (Model 3), since with one in it a pairing would compare two snapshots.
- A map extrapolates only as far as its calibration reaches: v1.1's stops at
  163.7 on the bridged 15 December scores (the early Mythos Preview; 160.2
  on the 4 December fit with every lab's pairs, 157.6 with Claude's; 162 on
  METR's chart), the pooled suite's at 177.4. A map calibrated near the top absorbs a rescaling of the top; one
  calibrated below it carries the rescaling into hours.

## What would settle it, and limits

- On the v11 fit the hyperbola's and double exponential's AECI bands
  separate by 2027.25; on pooled_dec4 only from 2028.20. The November model,
  the first frontier point after the v11 fit, fell between the curves on both
  rulers.
  A date passing is a poor test, since a refit moves it; a date receding as
  fast as the calendar is the sign the form is wrong, and on METR's pooled
  ruler it now does.
- On the pooled ruler every curve reaches 200 h, the suite's longest
  threshold, in the first half of 2027, so the suite probably runs out before
  it separates them.
- On the bridged series the forms part fast: fitted to everything, the
  hyperbola is at AECI 198.0 in mid-February 2027 and 206.4 in April, two
  shifts at 192.6 and 196.8, the double exponential at 190.9 and 195.3. A
  point short of the hyperbola won't settle it while pacing holds (the risk
  update's study below).
- The bootstrap treats the 24 residuals as exchangeable; record holders are
  selected and the nine converted points share one lab and one conversion,
  so intervals and AICc gaps are too confident. The points' own uncertainty
  is in the bars, not the fit's intervals (Model 4 240 h, 67 to 2,100).
- The map is one straight line; its interval covers slope and level, not
  shape. The curves have at most four parameters, except the piecewise
  exponential (six counting its knots, which AICc charges for): its knots
  land where outside evidence puts the two changes of pace, METR's spring
  2024 drop and Anthropic's October 2025 slope change, and pinning the
  second at October 2025 costs nothing (−0.18 AICc). A 50% horizon going to
  infinity is a statement about a benchmark statistic (Toby Ord, under the
  tweet); not examined here.

## Studies

**The 11 November check** (`replicate.py`). Does the plot hold up? The map is
the least-squares line through the eight Claude models with both scores (4.68
points per doubling, 95% 4.36 to 5.06), which is Jurkovic's. On the tweet's
series the hyperbola leads by 10 AICc, but the lead shrinks or goes when the seven
converted points are removed, replaced or redated; dating everything by public
release gives 2027.98, public Epoch ECI in place of late AECI 2028.77. Only 13%
of double-exponential histories are at least as straight as the data, but the fitted
date lands about a year out whichever curve made them. The date's path is what
separates them: since December 2024 its drift is Kendall's tau 0.00, which only
1.5% of double-exponential histories drift as little; it leans on the same converted
points.

**ECI as a third scale** (`three_scales.py`, `eci_gap.py`,
`software_route.py`). On ECI the hyperbola's support goes (2028.3 to 2028.8,
2 to 14 AICc behind). Claude sits 0.42 doublings (se 0.15) above other labs'
horizon line on ECI; that is domain mix, not measurement bias: on Epoch's
software and agentic benchmarks alone its offset is −0.22 (se 0.31). Epoch's
software ECI backs the AECI route for public Claude models and puts the
checkpoints 0.2 to 0.4 doublings lower.

**OECI** (`oeci.py`). Does OpenAI's index show less acceleration than AECI? In
horizon units it is as fast (2026 pace 4.6 doublings a year for OpenAI, 4.5
for Claude), and AECI's extra pace comes from its ruler: 1.49 AECI points per
OECI point (se 0.08). Across labs OECI carries no agentic information beyond
math, science and games (agentic weight 0.00).

**GPT-6.2 Astra by several routes** (`oeci_routes.py`). As the AECI of a
Claude model with the same horizon, it is 180 to 183 carried straight onto
AECI and 168 to 177 through METR-calibrated maps (Model 4 is 178.6): which
ruler matters more than which lab. Its estimate rests mostly on games and one
agentic benchmark.

**Picking benchmarks to imitate AECI** (`aeci_subset.py`,
`aeci_imitation.py`; a9's idea, speculative). Picking by fit overfits; picking
by domain works: software and agentic benchmarks fitted through Opus 4.8
predict the next four Claude AECIs to 0.5 points rms, against 1.9 for the full
set, so the AECI–ECI bend is domain mix plus a constant scale factor. Four
models: suggestive, not settled.

**METR's capability update** (`metr_q4.py`). On METR's pooled suite AECI buys
a doubling every 7.32 points (95% 6.37 to 8.59), not 4.68, and against MCI
AECI stretched 1.56x (se 0.18) after October 2025. Rebuilt on that ruler the
fit gives 2028.70 (2028.14 to 2029.48) and the date moved out 0.8 to 1.1 years
since December 2025. TH2 verifiable alone keeps the old slope (4.33). Reading
(synthesis): the fork is the ruler at the top. I lean to the pooled suite,
without much confidence, because MCI needs no human time estimates and agrees
with it; against that, an IRT index lags at the frontier, and METR warns the
switch to TH2 slows the pooled trend while it is under way.

**Beside the public rulers** (`metr_rulers.py`, `ruler-hours.png`). Against
MCI only AECI bends (×1.51, se 0.14; the public rulers ×1.03 to ×1.16).
Calibrated on pooled hours, every ruler gives a 2.5 to 3.9-month doubling in
2026 and the singularity at 2028.7 to 2028.9. None of it checks the
checkpoints, which only AECI scores.

**Regimes or smooth acceleration** (`regimes.py`). One drop in the doubling
time is real (spring 2024, 8.5 to 8.6 months down to 3.3 to 3.6); a second
appears only on the figure's series, where it is the checkpoints through the
v1.1 map. Smooth acceleration and one drop are within 1 to 3 AICc. Knots count
as one parameter each, which flatters the break models in AICc.

**Fable 5.2's system card** (`series.CARD`). Model 3 is Fable 5.2 (card
177.12, chart 176.96) and Model 4 an unreleased internal research model (card
178.78, chart 178.63); the card is a later refit, and swapping it in moves the
date from 2027.645 to 2027.639. Matched agentic benchmarks had predicted 177.1;
ECI and OECI 181.3 to 182.4. The card's own 1.88x slope change rests on its
two newest points.

**Anthropic's 4 December AECI** (`aeci_dec4.py`, `aeci-dec4.png`). The new
fit puts the 17 models it shares with METR's chart on the same days; above
AECI 150 it is 1.122 times the chart minus 18.9 (scatter 0.47), so Model 4
reads 181.8 against 178.6. By date and score Model 2 is an internal model
of 7 August (175.8), not Opus 5.5, and Model 4 the internal model of 25
September. GPT-6.2 Astra scores 176.4, inside the 168 to 177 that
METR-calibrated maps had given it and below the straight carry's 180 to 183.
Out of sample, the v11 fit (through 25 September) put 10 November at 184.4
(181.8 to 187.6) on the hyperbola and 180.6 (178.5 to 182.8) on the double
exponential; the November model, carried onto the chart's scale, is 182.9.
On the pooled ruler, fitted without it: 76.6 h and 65.3 h against 74.8 h. On
AECI itself Claude's record pace rose from 1.24 points a month before
December 2025 to 2.71 since (OpenAI 1.31 to 2.03); the November model sits
2.7 points above the line through the 2026 records before it, and on AECI
alone the curves sit within 2 AICc. Refitted: v11_dec4 2027.45 (2027.27 to
2027.69), hyperbola +14.8; pooled_dec4 2028.74 (2028.19 to 2029.54), −0.5,
drift tau +0.83 and +0.87 years since December 2025; on pooled_dec4 with one
map through both labs (5.98 points a doubling) 2028.25, +3.3, and with
OpenAI's slope through Claude's points 2028.10, +4.4, tau +0.07. Reading
(synthesis): the slope gap matches the ×1.5 stretch of AECI against MCI,
now seen across labs on one index, and OpenAI's slope holds on both rulers while
Claude's moved; so Claude's late AECI runs fast against measured horizon, and
Claude's checkpoints are best carried by Claude's own late map. That map is
the direct calibration; what it can't rule out is that METR's suite
under-measures Claude's newest models.

**OpenAI's record on the same fit** (`aeci_dec4.py` §7, `aeci-dec4.png`
(c); a9's question). The 4 December chart scores OpenAI's models at public
settings. They don't help the figure's map: on v1.1 they reach only 160.2
(Claude 157.6) and sit on another line (a lab offset wins by 5.5 AICc, offset
and slope by 10; Claude has 1.9x OpenAI's v1.1 horizon at AECI 150), so the
November model is 219 h through OpenAI's line against 1,025 h through
Claude's. The offset is a step, not a slope (`map-labs.png`): GPT-4 Turbo,
GPT-4o and o1-preview sit on Claude's line (−0.02 to −0.13 doublings, inside
Claude's own scatter of 0.18), and o1 onward 0.6 to 1.0 below (GPT-5.4, not a
record, 1.7). Put into the figure's map, the table's seven OpenAI pairs make
it 4.86 points a doubling and lower every converted model by 0.65 to 0.92
doublings (the November model 543 h); the date moves to 2027.65 (2027.40 to
2028.03), lead +11.7.

**Every pair, frontier only** (`series.v11_frontier`, `aeci_dec4.py` §5;
a9's calls, 4 December). The map takes all 15 models with a v1.1 horizon and
an AECI (GPT-5.4 too), and the series keeps a model only if no earlier one
beats it on either value. That drops Claude 3.5 Sonnet (October 2024) and
3.7 Sonnet, each behind an o-series model's AECI (o1-preview 134.4, o1
142.5), and Opus 4.5 (151.8) behind Gemini 3 Pro six days earlier, whose AECI
is converted (152.3, 95% 146.2 to 159.0): the one exclusion that rests on
the map. The November model is 374 h; the fit 2027.83 (2027.50 to 2028.37),
+6.9, drift tau +0.16 (double-exponential histories +0.85, p 0.04). Through OpenAI's own line no OpenAI model sets a record (GPT-6.2
Astra 62 h, the figure's record then 1,025 h). What they add is a second
trajectory on one index, and a linear map keeps a hyperbola's date and every
AICc gap, so each lab's AECI record is fitted as it stands, map-free.
Claude's 17 records: 2027.81 (residual bootstrap 2027.54 to 2028.22), +0.8;
its 16 released models alone 2027.66 (2027.43 to 2028.06), +3.8, drift tau
−0.94 (the date coming in). OpenAI's 13: 2031.45 (2028.83 to 2055), −0.1,
every curve within 1 AICc, tau +0.07. One date for both, each lab its own
level and scale: 2028.42 (2027.87 to 2029.44), 7.3 AICc worse than a date
each (9.0 with Claude's released models). Reading (synthesis): measured
horizon runs at about one pace for both labs in 2026 (`oeci.py`, the pooled
suite), while on AECI Claude's record accelerates and OpenAI's doesn't. That
fits the slope gap above, an index or settings effect that favors Claude's
late models, better than a lab pulling away. It can't separate the two, and
the scoring isn't symmetric: Claude at best internal settings and internal
dates, OpenAI at public ones, with no OpenAI checkpoints.

**Anthropic's 11 December risk update and the RSI paper** (`risk_dec11.py`,
`risk-dec11.png`). The AI R&D Risk Update re-scores every Claude model after
an audit of the benchmark data (over 600 corrections; 2.17x slope change, 95%
1.74 to 2.67, 15.0 points a year before October 2025 and 32.6 since), and
publishes the scores only as a picture. Read off it, 3.5 Sonnet is 129.95,
every date it shares with the 4 December chart lands within two days, and one
slope change through its 18 frontier points gives 14.9 to 32.7 (2.19x).
Against 4 December, Sonnet 4.5 through Model 4 sit 0.5 to 0.9 lower, Model 7
0.85 higher (187.15), and two frontier points are new, Model 2 early (10
July, 171.33) and Model 6 (6 November, 182.89); the early Mythos Preview gets
an AECI (163.55), a sixteenth map pair. On all of it: 2027.86 (2027.54 to
2028.35), +7.7, 5.11 points a doubling. The working paper runs on the 4
December scores, so it is a second reading of the figure's own points. Its
estimating equation, d ln ΔAECI/dt = a + b ΔAECI, holds both of the figure's
curves: b = 0 is the double exponential, and a = 0 is the hyperbola with
b = ln 2/α (α 30.4 points per halving of the time left, b 0.0228). The paper
fixes a = λ g_κ from measured input growth (g_κ 1.38, λ 0.1 to 1), so the
figure is its model with every bit of acceleration put down to feedback. Its
Table D1 reproduces here to within months, not exactly, as its 18 points
aren't published (λ = 0.1: b 0.0165 against 0.014, infinity 2028.06 against
May 2028), and the figure's mean acceleration over the paper's window is
0.48 a year, the paper's measured 0.48. On Claude's frontier alone a is
free: 0 to 0.69 sit within 0.6 AICc, a = 0 puts infinity at 2027.78 (2027.89
on the 11 December points), and one slope change fits better than any of them
(RMSE 1.49 against 1.66 to 1.77). On the figure's series, 2019 to 2026, a is
pinned: a = 0 is best, a = 0.14 (λ = 0.1) 1.8 behind with infinity 2028.77,
and b turns negative from a = 0.35, 7.9 behind; the paper's λ = 0.5 and 1 are
17.7 and 28.2 behind. On pooled_dec4 the pin loosens and moves: a = 0.10 to
0.14 is best (infinity 2029.9 to 2030.8), a = 0 is 0.8 behind (2028.71), b
turns negative from 0.27, and λ = 0.5 and 1 are still 9.4 and 17.7 behind. The
paper's rising-elasticity tables reach infinity in 30 of 36 cases, 2027.21 to
2029.04, median 2028.08; its median dates for AECI 300 are January 2028
(rising) and February 2029 (constant), and one slope change carried reaches
it in June 2030; the figure reaches it at 2027.80. Reading (synthesis): the
paper and the figure say one thing from one set of points and differ only
where Claude's AECI can't decide, so what settles a is METR's 2019 to 2024
horizons on the ruler at the top, the question already open. Neither ruler
leaves room for the paper's non-explosive constant-elasticity cases. The
update also prices index choices the record suspected: link function (log-log
4.0x, complementary log-log 1.1x), early models' computer-use scores dropped
(1.78x with them), public release dates (1.9x), Epoch's 128k-token output cap
(about 3 points on recent models, now scored apart), and only four of 500
benchmark versions harder than Model 7, where the benchmarks are a quarter as
sensitive as at 150. It offers the mechanism the OpenAI comparison couldn't
separate from an index effect: AI R&D speedup inside Anthropic, about 2x by
September on researcher interviews. Its pacing (next pretraining delayed to
January, a 14-day wait before capabilities use, not in effect for these
models) breaks both models' premise. In the paper any wait removes the
finite-time singularity while growth still accelerates, and a 1 to 3-month
wait delays AECI 300 by 3 to 9 months; so a next frontier point short of the
hyperbola (about 199 in mid-February, 207 in April) won't tell a step change
from pacing.

**Anthropic's 15 December AECI, bridged; three forms and trimmed fits**
(`aeci_dec15.py`, `aeci-dec15.png`; a9's questions, 15 December). "Evidence
from scaling agents at Anthropic" (Figure 1) carries the 11 December refit
as chart data: 21 Claude models to 0.1, within 0.16 (mean +0.05) and two
days of the raster's reading. It dates the July internal model (Model 2
early, 171.3) apart from Fable 5.1, so `series.PAIRINGS` no longer guesses
that Model 2 Early is Fable 5.1. It scores no other lab. The bridge (a9's
choice over splicing the 4 December values; the date can't tell them apart,
2027.83 bridged against 2027.86 spliced) is 15 Dec = 0.9814 × 4 Dec + 2.38
through the eight Claude models both fits score up to 157.6 (scatter 0.22),
and moves OpenAI's pairs down 0.0 to 0.6. The early Mythos Preview, now a
pair at 163.7, the first above the old ceiling, lands on the map fitted
without it (1,075 min against 1,045 measured). Fit: 2027.83 (2027.54 to
2028.27), +8.5, 5.05 points a doubling through 16 pairs; the November model
426 h. On the whole record (hours view; the AECI view agrees): the
hyperbola leads; two shifts of the doubling time are +5.8 AICc behind (8.6
months to March 2024, 3.5 to December 2025, 2.0 since; in AECI 7.2, 17.2
and 32.4 points a year, the last the update's own 32.6); the double
exponential +8.5. Akaike weights 0.93, 0.05, 0.01; leave-one-out 0.44,
0.56, 0.56 doublings. Histories simulated from the double exponential reach
its gap 1% of the time and hold the hyperbola's date as still as the record
(tau +0.10) 3% (its move since December 2025, −0.17 years, 1%); from two
shifts 14%, 50% and 28%. Cut after each point from o1 on and refitted, the
hyperbola forecasts best from every 2026 cut at every reach (rms 0.36, 0.42
and 0.44 doublings within 3 months, 6 months and to the end, against 0.61
to 1.25; best at 8 of 10 cuts within six months, 10 of 10 in the AECI
view), and without bias (−0.12), while the other two ran low (+0.06 to
+0.83). From cuts before 2026 its date swings (2028.00 at o1, 2026.69 at
o3, 2027.02 at GPT-5), and over every later point it is the worst of the
three (3.07 doublings, five more forecasts past its own date); the double
exponential is steadier there (1.59) and one shift better still (1.17).
Since November 2025 the date has held between 2027.59 and 2027.99. Reading
(synthesis): the double exponential is the form the record can reject. Two
shifts can't be rejected yet, and they promise something different, no
further acceleration after the last knot, so the next two or three frontier
points decide between them and the hyperbola; pacing can make a short point
mean either. The test isn't blind: the hyperbola was chosen on this record,
and every 2026 target is one lab's index read through one map. The figure
followed (a9's call): its second curve is now the piecewise exponential,
fitted by `tools/horizon-fit.mjs` (it matches `fit.breaks` to 7e-12 in SSE,
knots identical, on the series and 400 perturbed rows), with a bootstrap
band that refits the knots on a stream of draws of its own, so the
hyperbola's interval didn't move. Every knot pair within 2 AICc of the best
puts the first between December 2023 and June 2024 and the second between
November 2025 and January 2026, and the last doubling time at 1.9 to 2.0
months; through mid-2027 its band sits where the double exponential's did
(April 2027: 1,047 to 3,450 h against 791 to 3,673 h; the hyperbola 1,750
to 49,393 h), so the swap changes the figure's account of 2024 to 2026 more
than its forecast.

**OpenAI's 23 December OECI v1.3.1** (`oeci_dec23.py`, `oeci-dec23-native.png`,
`oeci-dec23-fits.png`; neon, 24 December). The interim update refits OECI with
179 benchmark versions and one effort setting per model (+0.99 ± 0.55 over
v1.1 on 27 shared models, slope 1.022), adds o1, o3, seven internal OpenAI
checkpoints (Altair through Gacrux), GPT-Ada (176.9, internal 22 Nov / public
21 Dec), GPT-6.3 Astra (174.6), Gemini 4 Carbon/Neon and Claude Opus 5.6
(176.1), and switches OpenAI models to internal dates (median 13 days before
public release; 29 days for GPT-Ada). On OECI alone, OpenAI's frontier rises
+9.4 in 2025 (o1 145.2 to GPT-5.2 154.6) and +22.3 in 2026 to GPT-Ada
(25.0/yr internal, 23.0/yr public); one slope change leads cleanly (weight
0.81, Feb 2026 break: 9.2 to 26.5 pts/yr, 2.87x; hyperbola +5.8 behind at
2027.35, 95% 2027.11 to 2027.84). Unlike Dec 4, OpenAI's OECI and Claude's
Dec 15 AECI (2027.89) now fit one shared singularity date (2027.73, dAICc
+0.10; −0.56 on the same Dec 2024+ window), with OpenAI's break ~4 months
later than Anthropic's (Oct 2025). Against the 24 December Epoch ECI snapshot,
OECI and AECI show mirror-image kinks at ECI 155 (GPT-5.2): AECI tracks ECI
below 155 (1.08) and stretches above it (1.48, 1.37x; 1.80x on MCI), whereas
OECI compresses below 155 (0.68 on OpenAI: o1 is +4.2 above ECI, o3 +2.8,
GPT-5 +2.6) and tracks ECI 1:1 above 155 (1.00: GPT-5.2 154.6 to GPT-Ada
176.9 vs ECI 154.4 to 177.25). On METR, that o1 compression pulls OECI's
apparent slope down (3.74 ppd on v1.1, 4.29 on Pooled); excluding o1 puts
OECI at 4.74 ppd on both v1.1 and Pooled (sd 0.15 doublings), matching Epoch
ECI's 2026 slope (4.82) and leaving both at 3.15–3.18 ppd on TH2 Verifiable
(against AECI's 4.59–4.88). Spliced onto METR v1.1, OECI matches v11_bridged
only when o1 compresses the map (2027.88, +8.7); without o1, GPT-Ada falls
from 319 h to 122 h and the hyperbola loses (2028.54, −2.6, tau +0.66).
Spliced onto METR Pooled (excl. o1), OECI puts GPT-Ada at 112 h (vs 103 h on
Epoch ECI, 84 h for Model 7 on AECI) and gives 2028.34 (+6.0 vs dexp, tau
+0.01); dropping the 7 internal checkpoints moves it to 2028.61 (+3.2, tau
+0.44), and switching to public release dates moves it to 2028.85 (+1.9, tau
+0.58, move +0.98 yr), matching Pooled + Epoch ECI without Pro tiers (2028.88,
+0.8, tau +0.51; with Pro tiers 2028.99, −3.1, tau +0.59). On TH2 Verifiable,
all three rulers converge on ~1.5–1.9-month 2026 doublings and 2028.55–2028.88
hyperbolas (+1.7 to +2.8 over dexp).
