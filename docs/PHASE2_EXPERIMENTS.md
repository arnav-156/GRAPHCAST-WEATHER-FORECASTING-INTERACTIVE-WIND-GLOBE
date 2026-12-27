# Phase 2 experiments

24 start dates were planned and 24 were completed. None was replaced, dropped or repeated to get another score.

## What is the same in all 24

| | |
|---|---|
| Model | GraphCast small, checkpoint MD5 `P1mpXrkp4g+QadUm53CrRQ==`, `graphcast` tag v0.1.1 |
| Forecast | 40 steps of 6 hours |
| Data | WeatherBench 2 ERA5, every 4th point of the 0.25 degree grid |
| Dates | rule in `src/experiments/cases.py`, manifest hash `2b3ff6ab...` |
| Hardware | NVIDIA RTX 3050 Laptop, JAX 0.4.30 CUDA 12, WSL2 |
| Code | commit `d099af2` with uncommitted Phase 2 files |

## Each start date

In the order they were run. Times are seconds. Scores are global 10 m wind in m/s.

| Case | Start | Season | Computing | Saving | Input hash | Speed MAE day 1 | day 5 | day 10 | Vector RMSE day 10 | Persistence | Climatology |
|---|---|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| `gcs-20200107T18` | 2020-01-07 18 UTC | DJF | 124 | 87 | `f111f25a` | 0.57 | 1.30 | 2.11 | 6.09 | 8.68 | 5.92 |
| `gcs-20190511T06` | 2019-05-11 06 UTC | MAM | 109 | 80 | `7fd585a1` | 0.61 | 1.42 | 2.18 | 6.58 | 7.82 | 5.68 |
| `gcs-20200621T06` | 2020-06-21 06 UTC | JJA | 29 | 78 | `d8cafc14` | 0.61 | 1.38 | 2.04 | 5.86 | 8.16 | 5.63 |
| `gcs-20201107T18` | 2020-11-07 18 UTC | SON | 100 | 59 | `33104b2c` | 0.59 | 1.27 | 2.03 | 6.00 | 8.04 | 5.56 |
| `gcs-20190224T06` | 2019-02-24 06 UTC | DJF | 37 | 58 | `5b4f0f08` | 0.62 | 1.40 | 2.09 | 6.45 | 8.82 | 5.78 |
| `gcs-20200414T18` | 2020-04-14 18 UTC | MAM | 40 | 70 | `681cf1d2` | 0.62 | 1.47 | 2.03 | 6.00 | 7.80 | 5.47 |
| `gcs-20180609T18` | 2018-06-09 18 UTC | JJA | 42 | 94 | `f710e735` | 0.61 | 1.33 | 2.07 | 5.83 | 7.74 | 5.53 |
| `gcs-20181123T06` | 2018-11-23 06 UTC | SON | 33 | 79 | `98c96a9c` | 0.60 | 1.34 | 2.08 | 6.25 | 8.02 | 5.82 |
| `gcs-20180113T06` | 2018-01-13 06 UTC | DJF | 36 | 82 | `1e8ac7c5` | 0.59 | 1.25 | 2.12 | 6.50 | 7.47 | 5.30 |
| `gcs-20210302T06` | 2021-03-02 06 UTC | MAM | 38 | 94 | `0c0d681e` | 0.59 | 1.32 | 2.25 | 6.99 | 8.21 | 5.71 |
| `gcs-20180810T06` | 2018-08-10 06 UTC | JJA | 38 | 88 | `53a4f083` | 0.60 | 1.29 | 2.08 | 5.98 | 8.12 | 5.33 |
| `gcs-20191002T18` | 2019-10-02 18 UTC | SON | 38 | 87 | `d915c6fd` | 0.60 | 1.32 | 2.11 | 6.00 | 7.62 | 5.65 |
| `gcs-20221220T18` | 2022-12-20 18 UTC | DJF | 38 | 82 | `93b00133` | 0.60 | 1.30 | 2.06 | 6.02 | 7.51 | 5.36 |
| `gcs-20180315T18` | 2018-03-15 18 UTC | MAM | 38 | 83 | `5e5f7ef8` | 0.61 | 1.27 | 2.20 | 6.35 | 7.96 | 5.54 |
| `gcs-20220701T06` | 2022-07-01 06 UTC | JJA | 36 | 121 | `c615f9a9` | 0.59 | 1.32 | 2.05 | 6.42 | 7.65 | 5.47 |
| `gcs-20211019T06` | 2021-10-19 06 UTC | SON | 35 | 97 | `2c05db54` | 0.59 | 1.33 | 2.17 | 6.32 | 8.30 | 5.73 |
| `gcs-20220219T18` | 2022-02-19 18 UTC | DJF | 35 | 89 | `56ed3cd8` | 0.59 | 1.19 | 1.96 | 5.74 | 8.05 | 5.70 |
| `gcs-20220426T06` | 2022-04-26 06 UTC | MAM | 35 | 92 | `992c9a4b` | 0.60 | 1.28 | 2.14 | 6.21 | 8.08 | 5.46 |
| `gcs-20210828T18` | 2021-08-28 18 UTC | JJA | 35 | 100 | `f4a6a060` | 0.59 | 1.32 | 2.13 | 6.42 | 7.76 | 5.79 |
| `gcs-20200925T06` | 2020-09-25 06 UTC | SON | 35 | 90 | `28d6424d` | 0.58 | 1.33 | 2.27 | 6.42 | 7.64 | 5.46 |
| `gcs-20191222T06` | 2019-12-22 06 UTC | DJF | 35 | 94 | `4de50d8e` | 0.60 | 1.44 | 2.14 | 6.43 | 8.04 | 5.63 |
| `gcs-20210505T18` | 2021-05-05 18 UTC | MAM | 35 | 93 | `de4aa43b` | 0.61 | 1.29 | 1.99 | 5.68 | 7.85 | 5.67 |
| `gcs-20190726T18` | 2019-07-26 18 UTC | JJA | 35 | 95 | `fdfc77d2` | 0.60 | 1.33 | 2.07 | 5.97 | 7.36 | 5.50 |
| `gcs-20220923T18` | 2022-09-23 18 UTC | SON | 35 | 95 | `20444c1c` | 0.59 | 1.34 | 2.14 | 6.71 | 7.77 | 5.83 |

Seasons are named by month: DJF is December to February, and so on.

## Other forecasts, not in the averages

| Name | Purpose |
|---|---|
| Phase 1 forecast, 2022-01-01 06 UTC | known before the experiment was planned, so it is only shown for reference |
| `repeat-gcs-20200107T18`, `repeat-phase1-20220101T06` | repeatability on the GPU |
| `graphs-gcs-20200107T18` | GPU before command buffers were switched off |
| `cpu-gcs-20200107T18`, `cpu-gcs-20190511T06` | CPU and GPU comparison |

## Files of one experiment

The case name links them. Forecasts and ERA5 files stay on this computer; scores are small enough for Git.

| File | Holds |
|---|---|
| `outputs/phase2/manifest.json` | start date, input times, verification times |
| `data/raw/phase2/inputs/<case>.nc` | the two observed frames given to the model |
| `outputs/forecasts/phase2/<case>.zarr`, `.json` | forecast and run record: hashes, device, times, memory |
| `data/raw/phase2/reference/<case>.nc` | ERA5 at the forecast times, for scoring only |
| `outputs/phase2/scores/<case>.nc` | every metric by model, lead time and region |
