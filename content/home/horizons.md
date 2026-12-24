---
heading: In the foothills of the singularity
alt: Record 50% time horizons of AI models since 2019, with a hyperbolic and a piecewise-exponential fit.
keyHyperbolic: hyperbolic
keyPiecewise: piecewise exponential
keyReported: reported
keyConverted: converted
keyOtherIndex: other index
axisDate: date
axisLeft: time before the singularity
axisAeci: AECI
axisOeci: OECI
axisHorizon: 50% time horizon
axisToGo: time left
refitAlt: The hyperbola refit as of each model release in the selected view, and the singularity each refit puts.
today: today
singularity: fitted singularity
caption: fitted singularity {date} (95%: {low} – {high})
captionLeft: {left} before the fitted singularity (95%: {low} – {high})
# The build reads the table below and fits three views: tools/horizon-fit.mjs
# describes the fit, and site/src/horizon.js draws both charts.
#
# Measured horizons and their 95% intervals are METR's v1.1 before GPT-4o and
# METR's pooled TH1.1 + TH2 suite (20 November 2026, Fig. 10) from GPT-4o on.
# AECI is Anthropic's 15 December 2026 fit ("Evidence from scaling agents at
# Anthropic"), Claude models at internal release dates with Anthropic's own
# codenames (Model 2 early through Model 7), no intervals. OECI is OpenAI's
# 23 December 2026 update (OECI v1.3.1, "Research acceleration: The jagged
# frontier"), OpenAI models at internal deployment / first-evaluation dates
# with 90% bootstrap intervals; o1 is left without an OECI value because OECI
# compresses pre-GPT-5.2 models relative to Epoch ECI and METR (o1 sits +4.2
# points above Epoch ECI, distorting the OECI-to-horizon slope).
#
# Each index is calibrated on its own lab's models measured on METR's pooled
# suite (6 Claude pairs for AECI, 5 OpenAI pairs excluding o1 for OECI). Each
# view (AECI, OECI, TH) selects its own running frontier across all models
# (using native values where reported, 1-hop conversion via pooled hours, or
# 2-hop cross-index conversion via pooled hours for the other lab's index).
# Cross-index frontier models are included in the fit and drawn in red; models
# off a view's frontier calibrate only and are not plotted in that view.
---
Measured: [METR pooled TH1.1 + TH2](https://metr.org/blog/2026-11-20-q4-2026-capability-update/) (with [v1.1](https://metr.org/time-horizons/) before GPT-4o). AECI: [Anthropic’s 15 December 2026 scores](https://www.anthropic.com/institute/scaling-agents). OECI: [OpenAI’s 23 December 2026 update](https://openai.com/index/research-acceleration-jagged-frontier/) (v1.3.1, excluding o1). Inspired by [Benjamin Todd’s chart](https://x.com/ben_j_todd/status/2119787039210049930).

| Model | Date | Horizon (min) | Horizon 95% | AECI | OECI | OECI 90% |
| --- | --- | --- | --- | --- | --- | --- |
| GPT-2 | 2019-02-14 | 0.05378 | 0.009994–0.1418 | | | |
| davinci-002 | 2020-05-28 | 0.1441 | 0.09332–0.2212 | | | |
| GPT-3.5 Turbo Instruct | 2022-03-15 | 0.5992 | 0.2551–1.116 | | | |
| GPT-4 | 2023-03-14 | 3.987 | 1.933–7.995 | | | |
| GPT-4 Turbo | 2023-11-06 | 4.045 | 1.867–8.443 | | | |
| GPT-4o | 2024-05-13 | 7.112 | 3.818–13.53 | | | |
| o1 | 2024-12-05 | 35.25 | 15.66–66.07 | | | |
| GPT-5 | 2025-08-07 | 180.6 | 97.88–334.5 | | 152.6 | 151.5–154.0 |
| Claude Opus 4.5 | 2025-11-24 | 275.4 | 144.7–511 | 151.4 | | |
| Altair | 2026-01-19 | | | | 155.7 | 153.7–157.2 |
| Claude Opus 4.6 | 2026-02-05 | 384 | 193.4–729.6 | 157.0 | | |
| Claude Mythos Preview (early) | 2026-02-24 | | | 163.7 | | |
| GPT-5.4 | 2026-03-05 | 356.7 | 199.5–592 | | 157.3 | 156.3–157.8 |
| Claude Mythos Preview | 2026-04-05 | | | 167.2 | | |
| Bellatrix | 2026-04-14 | | | | 160.6 | 158.8–161.9 |
| Claude Opus 4.7 | 2026-04-16 | 503 | 257.9–937.6 | | | |
| GPT-5.5 | 2026-04-23 | 664.3 | 365.9–1116 | | 160.2 | 158.9–161.5 |
| Claude Opus 4.8 | 2026-05-28 | 710.6 | 366.9–1268 | | | |
| Claude Fable 5 | 2026-06-09 | 934.7 | 534.8–1939 | 169.4 | | |
| Capella | 2026-06-15 | | | | 167.6 | 161.8–169.4 |
| GPT-5.6 Sol | 2026-07-09 | 716.6 | 393.4–1239 | | 162.5 | 160.8–163.6 |
| Model 2 early | 2026-07-12 | | | 171.3 | | |
| Claude Opus 5 | 2026-07-24 | 1195 | 566.8–5175 | 170.4 | | |
| Electra | 2026-08-02 | | | | 169.9 | 163.8–174.2 |
| Model 2 | 2026-08-09 | | | 175.2 | | |
| Claude Fable 5.1 | 2026-09-01 | 1813 | 718.7–18460 | 173.9 | | |
| GPT-6 Astra | 2026-09-03 | 2416 | 791.5–158700 | | 170.0 | 166.4–171.5 |
| Claude Fable 5.2 | 2026-09-22 | | | 179.0 | | |
| Claude Opus 5.5 | 2026-09-22 | 2337 | 714.9–75180 | 176.9 | | |
| Model 4 | 2026-09-26 | | | 181.3 | | |
| Fomalhaut | 2026-10-08 | | | | 172.4 | 167.8–174.3 |
| Model 6 | 2026-11-07 | | | 182.9 | | |
| Gacrux | 2026-11-09 | | | | 176.3 | 170.8–179.2 |
| Model 7 | 2026-11-11 | | | 187.1 | | |
| GPT-Ada | 2026-11-22 | | | | 176.9 | 171.1–179.2 |
