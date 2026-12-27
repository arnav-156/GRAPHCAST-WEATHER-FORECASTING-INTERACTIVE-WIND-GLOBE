# Phase 2 results

24 ten-day forecasts, started on fixed dates from 2018 to 2022, scored against ERA5 with the full experiment planned in
[PHASE2_PLAN.md](PHASE2_PLAN.md). Brackets are 95% intervals of the mean over start dates.

## Answer

- **GraphCast small beats "nothing changes" on every start date at every day**, from day 1 to day 10.
- **It beats the long-term average through day 7, and loses to it at day 10 on all 24 dates.** The crossover in global
  10 m wind vector error falls between day 7 and day 10; in the median forecast it is day 8.5.
- **It is consistent.** Errors differ little between dates and seasons: at day 5 every date is between 3.04 and
  4.18 m/s, against 5.65 for the long-term average.
- **Its winds are slightly too weak**, by about 0.27 m/s on average from day 5.

## Main result: global 10 m wind

This comparison was fixed before any forecast was scored.

| | Day 1 | Day 3 | Day 5 | Day 7 | Day 10 |
|---|---:|---:|---:|---:|---:|
| **Speed MAE, m/s** | | | | | |
| GraphCast | 0.60 | 0.93 | 1.33 | 1.72 | 2.10 |
| Persistence (nothing changes) | 2.03 | 2.48 | 2.56 | 2.60 | 2.62 |
| Climatology (long-term average) | 1.88 | 1.89 | 1.88 | 1.88 | **1.87** |
| **Vector RMSE, m/s** | | | | | |
| GraphCast | 1.30 | 2.32 | 3.56 | 4.90 | 6.22 |
| Persistence | 6.23 | 7.56 | 7.75 | 7.96 | 7.94 |
| Climatology | 5.68 | 5.65 | 5.65 | 5.63 | **5.61** |

GraphCast minus baseline, paired by start date. Negative means GraphCast is better.

| | Day 1 | Day 3 | Day 5 | Day 7 | Day 10 |
|---|---|---|---|---|---|
| **Speed MAE** vs persistence | -1.43 [-1.46, -1.40] | -1.55 [-1.58, -1.51] | -1.24 [-1.27, -1.20] | -0.89 [-0.94, -0.84] | -0.52 [-0.55, -0.47] |
| dates won | 24 of 24 | 24 | 24 | 24 | 24 |
| **Speed MAE** vs climatology | -1.28 [-1.30, -1.25] | -0.95 [-0.99, -0.92] | -0.56 [-0.59, -0.52] | -0.16 [-0.19, -0.12] | **+0.23 [+0.19, +0.26]** |
| dates won | 24 of 24 | 24 | 24 | 22 | **0** |
| **Vector RMSE** vs persistence | -4.93 [-5.07, -4.80] | -5.24 [-5.40, -5.07] | -4.20 [-4.35, -4.03] | -3.06 [-3.27, -2.90] | -1.72 [-1.91, -1.53] |
| dates won | 24 of 24 | 24 | 24 | 24 | 24 |
| **Vector RMSE** vs climatology | -4.38 [-4.46, -4.30] | -3.33 [-3.42, -3.23] | -2.09 [-2.20, -1.98] | -0.73 [-0.90, -0.56] | **+0.61 [+0.47, +0.76]** |
| dates won | 24 of 24 | 24 | 24 | 23 | **0** |

![Error by lead time](../outputs/plots/phase2/error_by_lead.png)

![Every start date](../outputs/plots/phase2/every_date.png)

## Other fields

Global RMSE. These are secondary results.

| Field | Model | Day 1 | Day 3 | Day 5 | Day 7 | Day 10 |
|---|---|---:|---:|---:|---:|---:|
| 850 hPa wind vector, m/s | GraphCast | 1.90 | 3.29 | 5.02 | 6.85 | 8.73 |
| | Climatology | 8.09 | 8.04 | 8.04 | 8.01 | 8.00 |
| 2 m temperature, K | GraphCast | 0.69 | 1.01 | 1.43 | 2.02 | 2.70 |
| | Climatology | 2.67 | 2.68 | 2.67 | 2.71 | 2.70 |
| Sea-level pressure, hPa | GraphCast | 0.59 | 1.53 | 3.04 | 4.98 | 7.04 |
| | Climatology | 7.09 | 7.26 | 7.18 | 7.25 | 7.06 |
| 500 hPa height, m | GraphCast | 5.0 | 14.9 | 30.6 | 51.0 | 74.7 |
| | Climatology | 83.6 | 84.6 | 82.3 | 82.4 | 81.0 |
| 850 hPa temperature, K | GraphCast | 0.68 | 1.12 | 1.74 | 2.56 | 3.43 |
| | Climatology | 3.51 | 3.54 | 3.47 | 3.47 | 3.46 |

At day 10 GraphCast still beats climatology for 500 hPa height (18 of 24 dates), cannot be told apart from it for
temperature and pressure, and loses for wind at both levels.

Anomaly correlation (1 is perfect, 0 is no better than the average pattern):

| Field | Day 1 | Day 3 | Day 5 | Day 7 | Day 10 |
|---|---:|---:|---:|---:|---:|
| 10 m wind | 0.97 | 0.91 | 0.79 | 0.59 | 0.34 |
| 850 hPa wind | 0.97 | 0.91 | 0.79 | 0.60 | 0.35 |
| 2 m temperature | 0.97 | 0.92 | 0.85 | 0.71 | 0.48 |
| Sea-level pressure | 1.00 | 0.98 | 0.91 | 0.75 | 0.49 |
| 500 hPa height | 1.00 | 0.98 | 0.93 | 0.80 | 0.56 |

So the day 10 wind forecast still holds some information about the pattern, even though its error is larger than that
of the average. The usual explanation is that a storm forecast in slightly the wrong place is counted twice, once where
it is missing and once where it should not be, while an average contains no storm at all. We did not test this here.

## Regions

![Regions](../outputs/plots/phase2/regions.png)

- **Best: the tropics.** The only region where GraphCast still beats climatology at day 10 (-0.33 m/s, 21 of 24 dates).
- **Worst: the Arctic and North America**, 25% worse than climatology at day 10 and without one winning date.
- **At day 7 the poles are a tie** with climatology in vector error.
- **Speed error is less favourable than vector error.** By speed MAE, climatology already wins at day 7 in the Arctic,
  the Antarctic, Europe and Asia; North America, South America, Africa, Australia and the Northern Hemisphere are ties.
- **Persistence is beaten on average in every region at every day checked**, but not on every date: at day 10 it wins
  6 of 24 dates in Australia and 4 of 24 in the Arctic and in North America.

![Maps](../outputs/plots/phase2/maps.png)

Averaged over the dates, GraphCast is worse than persistence on 0.1% of the globe at day 5, 0.6% at day 7 and 4.9% at
day 10, mostly in patches of the storm tracks and near the poles. With 24 dates such patches are partly chance.

## Seasons

Six start dates each. This is too few for an interval, so the differences are only described. Vector RMSE, m/s:

| Season | Day 5 | Day 7 | Day 10 | Day 7 against climatology |
|---|---:|---:|---:|---:|
| December to February | 3.53 | 4.91 | 6.21 | -0.55 |
| March to May | 3.60 | 5.07 | 6.30 | -0.60 |
| June to August | 3.53 | 4.76 | 6.08 | -0.92 |
| September to November | 3.57 | 4.85 | 6.29 | -0.86 |

No season stands out. Winter in one hemisphere is summer in the other, so global numbers hide most seasonal contrast.

## How the error grows

Vector RMSE is 1.30 m/s at day 1 and 6.22 at day 10. Between days 2 and 7 it grows by about 0.6 m/s per day.
Ignoring direction makes the forecast look better: at day 10 the RMSE of speed alone is 3.00 m/s, half the vector error.

## Where it fails

Every case, region and baseline was checked for a point after which GraphCast never wins again
(`outputs/phase2/failures.json`): 235 of 576 combinations, 213 against climatology and 22 against persistence.

| | Start date | Vector RMSE | Persistence | Climatology |
|---|---|---:|---:|---:|
| Worst at day 10 | 2021-03-02 | 6.99 | 8.21 | 5.71 |
| Second worst | 2022-09-23 | 6.72 | 7.77 | 5.83 |
| Best at day 10 | 2021-05-05 | 5.68 | 7.85 | 5.67 |
| Worst at day 5 | 2019-12-22 | 4.18 | 7.77 | 5.66 |
| Best at day 5 | 2022-02-19 | 3.04 | 7.88 | 5.34 |

- **Worst case, 2 March 2021.** Large errors in the middle and high latitudes of both hemispheres (8.0 m/s north, 8.8
  south, outside 20 degrees), while the tropics were better than climatology (2.6 against 3.0).
- **Even the best day 10 forecast only ties with climatology.**
- **A bad day 5 does not mean a bad day 10.** 14 April 2020 was second worst at day 5 and below the average error at
  day 10.
- **Earliest loss.** Climatology wins from day 7 onward for the 13 January 2018 start; for the others the change comes
  between day 7.25 and day 10.

## Systematic errors

| Global mean, forecast minus ERA5 | Day 1 | Day 5 | Day 10 | Same sign at day 10 |
|---|---:|---:|---:|---|
| 10 m wind speed, m/s | -0.18 | -0.27 | -0.26 | 22 of 24 |
| 2 m temperature, K | +0.02 | +0.09 | +0.19 | 24 of 24 |
| Sea-level pressure, hPa | -0.08 | -0.28 | -0.51 | 24 of 24 |

The temperature and pressure drifts are small but grow steadily and in the same direction on every date.

## CPU, GPU and repeatability

The same dates give the same scores on CPU and GPU to within run-to-run variation: at most 1.1% through day 7 and 2.2%
at day 10. See [PHASE2_REPRODUCIBILITY.md](PHASE2_REPRODUCIBILITY.md) and [PHASE2_BENCHMARK.md](PHASE2_BENCHMARK.md).
The day 10 loss to climatology (11%) is far larger than this.

## The Phase 1 date

1 January 2022 is not in the averages. It behaves like the rest: vector RMSE 3.38 at day 5 and 6.32 at day 10, against
5.49 and 5.48 for climatology.

Read with [PHASE2_LIMITATIONS.md](PHASE2_LIMITATIONS.md).
