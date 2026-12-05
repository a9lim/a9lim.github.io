---
heading: In the foothills of the singularity
alt: Record 50% time horizons of AI models since 2019, with a hyperbolic and a double-exponential fit.
keyHyperbolic: hyperbolic
keyDoubleExponential: double exponential
keyReported: reported
keyConverted: converted
axisDate: date
axisLeft: time before the singularity
axisAeci: AECI
axisHorizon: 50% time horizon
axisToGo: time left, as fitted then
refitAlt: The hyperbola refit as of each model release, and the singularity each refit puts.
today: today
singularity: fitted singularity
caption: fitted singularity {date} (95%: {low} – {high})
captionLeft: {left} before the fitted singularity (95%: {low} – {high})
# The build reads the two tables below and fits them: tools/horizon-fit.mjs
# describes the fit, and site/src/horizon.js draws both charts. The
# AECI–horizon map is the least-squares line through the Anthropic models
# with both values, as Nikola Jurkovic's was
# (x.com/nikolaj2030/status/2118777653981507716). The analysis behind the
# figure is in docs/horizons/; `python docs/horizons/series.py` checks this
# table against METR's file and Anthropic's chart data (series.v11_dec4).
#
# Horizons and their 95% intervals are METR's v1.1. AECI is Anthropic's
# 4 December fit, which gives no intervals, so a converted point's interval
# is the map's. OpenAI's models carry their reported AECI (scored at public
# settings) but stay out of the map, which goes through the lab whose
# AECI-only models it carries: the two labs sit on different lines. Its GPT-4
# is the June 2023 snapshot, not this March one, so that row has none. Dates are public
# releases, except AECI-only models, which take the internal-release date
# Anthropic's chart gives them, and the early Mythos Preview checkpoint, which
# has no AECI there and keeps the date METR's AECI chart gave it (METR's
# horizon file gives it the public Mythos Preview release, 7 April 2026).
---
Measured: [METR v1.1](https://metr.org/time-horizons/), to April 2026. AECI: [Anthropic’s 4 December 2026 scores](https://www.anthropic.com/research/measuring-capabilities-pacing-frontier). Inspired by [Benjamin Todd’s chart](https://x.com/ben_j_todd/status/2119787039210049930) of 9 November. Fits by Claude.

| Model | Lab | Date | Horizon (min) | Horizon 95% | AECI | AECI 95% |
| --- | --- | --- | --- | --- | --- | --- |
| GPT-2 | OpenAI | 2019-02-14 | 0.05378 | 0.009994–0.1418 | | |
| davinci-002 | OpenAI | 2020-05-28 | 0.1441 | 0.09332–0.2212 | | |
| GPT-3.5 Turbo Instruct | OpenAI | 2022-03-15 | 0.5992 | 0.2551–1.116 | | |
| GPT-4 | OpenAI | 2023-03-14 | 3.987 | 1.933–7.995 | | |
| GPT-4 Turbo | OpenAI | 2023-11-06 | 4.045 | 1.867–8.443 | 123.3 | |
| GPT-4o | OpenAI | 2024-05-13 | 6.991 | 4.001–12.91 | 127.3 | |
| Claude 3.5 Sonnet | Anthropic | 2024-06-20 | 11.4 | 5.49–22.38 | 130.0 | |
| o1-preview | OpenAI | 2024-09-12 | 20.33 | 11.72–33.38 | 134.4 | |
| Claude 3.5 Sonnet (Oct 2024) | Anthropic | 2024-10-22 | 20.52 | 10.14–40.82 | 132.9 | |
| o1 | OpenAI | 2024-12-05 | 38.83 | 21.16–64.95 | 142.5 | |
| Claude 3.7 Sonnet | Anthropic | 2025-02-24 | 60.39 | 33.01–104.2 | 140.5 | |
| o3 | OpenAI | 2025-04-16 | 119.7 | 74.62–190.9 | 148.8 | |
| GPT-5 | OpenAI | 2025-08-07 | 203 | 112.6–405.6 | 151.6 | |
| Gemini 3 Pro | Google | 2025-11-18 | 224.3 | 139.6–379.2 | | |
| Claude Opus 4.5 | Anthropic | 2025-11-24 | 293 | 161.7–623.7 | 151.8 | |
| GPT-5.2 | OpenAI | 2025-12-11 | 352.2 | 198.1–815.2 | 156.4 | |
| Claude Opus 4.6 | Anthropic | 2026-02-05 | 718.8 | 316.7–3634 | 157.6 | |
| Mythos Preview (early) | Anthropic | 2026-02-24 | 1045 | 508.9–3304 | | |
| Mythos Preview | Anthropic | 2026-04-01 | | | 168.0 | |
| Claude Fable 5 | Anthropic | 2026-06-01 | | | 169.9 | |
| Claude Opus 5 | Anthropic | 2026-07-17 | | | 170.7 | |
| Internal model Aug 2026 | Anthropic | 2026-08-07 | | | 175.8 | |
| Claude Opus 5.5 | Anthropic | 2026-09-09 | | | 177.4 | |
| Claude Fable 5.2 | Anthropic | 2026-09-22 | | | 179.4 | |
| Internal model Sep 2026 | Anthropic | 2026-09-25 | | | 181.8 | |
| Internal model Nov 2026 | Anthropic | 2026-11-10 | | | 186.3 | |

| Calibration only | Lab | Date | Horizon (min) | Horizon 95% | AECI | AECI 95% |
| --- | --- | --- | --- | --- | --- | --- |
| Claude 3 Opus | Anthropic | 2024-03-04 | 3.952 | 1.706–8.765 | 124.2 | |
| Claude Opus 4 | Anthropic | 2025-05-22 | 100.4 | 59.99–163.5 | 143.5 | |
