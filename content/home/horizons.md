---
heading: In the foothills of the singularity
alt: Record 50% time horizons of AI models since 2019, with a hyperbolic and a piecewise-exponential fit.
keyHyperbolic: hyperbolic
keyPiecewise: piecewise exponential
keyReported: reported
keyConverted: converted
axisDate: date
axisLeft: time before the singularity
axisAeci: AECI
axisHorizon: 50% time horizon
axisToGo: time left
refitAlt: The hyperbola refit to AECI as of each model release, and the singularity each refit puts.
today: today
singularity: fitted singularity
caption: fitted singularity {date} (95%: {low} – {high})
captionLeft: {left} before the fitted singularity (95%: {low} – {high})
# The build reads the two tables below and fits them: tools/horizon-fit.mjs
# describes the fit, and site/src/horizon.js draws both charts. The
# AECI–horizon map is the least-squares line through every model with both
# values, whatever its lab, as Nikola Jurkovic's was through Claude's
# (x.com/nikolaj2030/status/2118777653981507716). The analysis behind the
# figure is in docs/horizons/; `python docs/horizons/series.py` checks this
# table against METR's file and Anthropic's chart data (series.v11_bridged).
#
# Horizons and their 95% intervals are METR's v1.1. AECI is Anthropic's
# 15 December fit (the 11 December risk update's re-scoring, published as
# numbers with "Evidence from scaling agents at Anthropic"), which gives no
# intervals, so a converted point's interval is the map's. It scores only
# Claude models, at best internal settings; every other model's AECI is its
# 4 December score, at public settings, carried onto the new fit by the line
# through the eight Claude models both fits score up to 157.6 (series.BRIDGE).
# The 4 December GPT-4 is the June 2023 snapshot, not this March one, so that
# row has none. The series is frontier models only: each beats every
# earlier model on horizon and on AECI, reported or measured where it has the
# value and through the map where not, so neither view dips (the build
# checks). Models with both values off the frontier calibrate only. Dates are
# public releases, except AECI-only models, which take the internal-release
# date Anthropic's chart gives them, and the early Mythos Preview checkpoint,
# which keeps the date METR's AECI chart gave it, as the 15 December chart
# does (METR's horizon file gives it the public Mythos Preview release,
# 7 April 2026).
---
Measured: [METR v1.1](https://metr.org/time-horizons/), to April 2026. AECI: [Anthropic’s 15 December 2026 scores](https://www.anthropic.com/institute/scaling-agents), with other labs’ [4 December scores](https://www.anthropic.com/research/measuring-capabilities-pacing-frontier) bridged onto them. Inspired by [Benjamin Todd’s chart](https://x.com/ben_j_todd/status/2119787039210049930) of 9 November. Fits by Claude.

| Model | Date | Horizon (min) | Horizon 95% | AECI | AECI 95% |
| --- | --- | --- | --- | --- | --- |
| GPT-2 | 2019-02-14 | 0.05378 | 0.009994–0.1418 | | |
| davinci-002 | 2020-05-28 | 0.1441 | 0.09332–0.2212 | | |
| GPT-3.5 Turbo Instruct | 2022-03-15 | 0.5992 | 0.2551–1.116 | | |
| GPT-4 | 2023-03-14 | 3.987 | 1.933–7.995 | | |
| GPT-4 Turbo | 2023-11-06 | 4.045 | 1.867–8.443 | 123.4 | |
| GPT-4o | 2024-05-13 | 6.991 | 4.001–12.91 | 127.3 | |
| Claude 3.5 Sonnet | 2024-06-20 | 11.4 | 5.49–22.38 | 130.0 | |
| o1-preview | 2024-09-12 | 20.33 | 11.72–33.38 | 134.3 | |
| o1 | 2024-12-05 | 38.83 | 21.16–64.95 | 142.2 | |
| o3 | 2025-04-16 | 119.7 | 74.62–190.9 | 148.4 | |
| GPT-5 | 2025-08-07 | 203 | 112.6–405.6 | 151.2 | |
| Gemini 3 Pro | 2025-11-18 | 224.3 | 139.6–379.2 | | |
| GPT-5.2 | 2025-12-11 | 352.2 | 198.1–815.2 | 155.9 | |
| Claude Opus 4.6 | 2026-02-05 | 718.8 | 316.7–3634 | 157.0 | |
| Mythos Preview (early) | 2026-02-24 | 1045 | 508.9–3304 | 163.7 | |
| Mythos Preview | 2026-04-05 | | | 167.2 | |
| Claude Fable 5 | 2026-06-05 | | | 169.4 | |
| Internal model Jul 2026 | 2026-07-12 | | | 171.3 | |
| Internal model Aug 2026 | 2026-08-09 | | | 175.2 | |
| Claude Opus 5.5 | 2026-09-10 | | | 176.9 | |
| Claude Fable 5.2 | 2026-09-22 | | | 179.0 | |
| Internal model Sep 2026 | 2026-09-26 | | | 181.3 | |
| Internal model Nov 2026 (early) | 2026-11-07 | | | 182.9 | |
| Internal model Nov 2026 | 2026-11-11 | | | 187.1 | |

| Calibration only | Date | Horizon (min) | Horizon 95% | AECI | AECI 95% |
| --- | --- | --- | --- | --- | --- |
| Claude 3 Opus | 2024-03-04 | 3.952 | 1.706–8.765 | 124.2 | |
| Claude 3.5 Sonnet (Oct 2024) | 2024-10-22 | 20.52 | 10.14–40.82 | 132.7 | |
| Claude 3.7 Sonnet | 2025-02-24 | 60.39 | 33.01–104.2 | 140.3 | |
| Claude Opus 4 | 2025-05-22 | 100.4 | 59.99–163.5 | 143.6 | |
| Claude Opus 4.5 | 2025-11-24 | 293 | 161.7–623.7 | 151.4 | |
| GPT-5.4 | 2026-03-05 | 341.7 | 186.6–768.8 | 159.6 | |
