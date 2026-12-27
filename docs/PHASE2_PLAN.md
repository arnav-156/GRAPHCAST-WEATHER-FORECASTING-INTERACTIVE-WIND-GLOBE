# Phase 2 plan

Written 2026-12-26, before any Phase 2 forecast had finished. Later changes are listed at the end.

**Question.** How consistently does GraphCast small beat persistence and climatology across start
dates, regions, seasons and lead times?

## Fixed in advance

| | |
|---|---|
| Model | unchanged from Phase 1: same checkpoint, normalization, code version and 40 six-hour steps |
| Start dates | 24, chosen by the rule in `src/experiments/cases.py` and saved with a hash in `outputs/phase2/manifest.json` |
| Order | groups of four with one date per season, so a run cut short is still balanced |
| Main result | paired difference in global 10 m wind speed MAE and vector RMSE, GraphCast minus each baseline, at days 1, 3, 5, 7 and 10 |
| Other results | RMSE, bias and ACC for 10 m wind, 850 hPa wind, 2 m temperature, sea-level pressure, 500 hPa height and 850 hPa temperature, by region |
| Unit of analysis | the start date. Grid points are never counted as samples |
| Uncertainty | 95% bootstrap-t interval of the mean over start dates |
| Exclusion | none. Every completed case is reported. The Phase 1 date stays out of the averages because its result was already known |

"Beats" at a lead time means the whole 95% interval of the paired difference is below zero.
Many combinations are examined, so a few will cross that line by chance; only the main result is
used for conclusions.

## Cost estimate

| | |
|---|---|
| Forecasts on the CPU | 24 x about 1.2 to 1.8 hours, 30 to 44 hours |
| Downloads | about 28 GB at 1.2 MB/s, 7 hours, alongside the forecasts |
| Kept on disk | about 3 GB |

Steps: one case, check everything, then three more, then the rest. If the GPU works, the forecasts
move there and CPU results are used to compare devices.

## Changes made later

- All 24 forecasts were made on the GPU. The CPU was used for two of the dates as a comparison.
- Intervals are not shown for fewer than eight cases.
