# Architecture

```mermaid
flowchart TD
  GCS[(gs://dm_graphcast)] -->|scripts/download_assets.py, md5 checked| RAW[ERA5 sample, 42 frames]
  GCS --> CK[checkpoint + normalization stats]
  RAW -->|frames 0-1 only; later weather set to NaN| IN[graphcast_engine/inputs.py]
  CK --> MODEL[graphcast_engine/model.py]
  IN --> ROLL[scripts/run_forecast.py: 40 autoregressive steps]
  MODEL --> ROLL
  ROLL --> ZARR[(outputs/forecasts/graphcast_small.zarr)]
  ZARR --> EV[evaluation/ + scripts/evaluate_forecast.py]
  RAW -->|frames 2-41, verification only| EV
  EV --> MET[(metrics, plots, report)]
  ZARR --> API[api/main.py]
  RAW -->|reference wind| API
  MET --> API
  API --> UI[frontend: React + three.js globe]
```

The one rule that matters: future ERA5 weather flows only along the *verification only*
and *reference wind* edges. `graphcast_engine` never imports `evaluation`.

## Many start dates (Phase 2)

```mermaid
flowchart TD
  RULE[experiments/cases.py: fixed rule] --> MAN[(outputs/phase2/manifest.json, hashed)]
  WB[(WeatherBench 2 ERA5, 0.25 degrees)] -->|two frames only| INP[(data/raw/phase2/inputs)]
  WB -->|scripts/fetch_verification.py| REF[(data/raw/phase2/reference)]
  WB -->|1990-2017 averages| CLIM[(data/raw/phase2/climatology)]
  MAN --> RUN[scripts/run_multi_case.py]
  INP --> RUN
  RUN -->|graphcast_engine/forecast.py| FC[(outputs/forecasts/phase2: forecast + run record)]
  FC --> SCORE[scripts/evaluate_all_cases.py]
  REF --> SCORE
  CLIM --> SCORE
  SCORE --> OUT[(scores, summary, comparison, error maps)]
  OUT --> FAIL[scripts/analyse_failures.py]
  OUT --> API2[api/main.py] --> UI2[All dates page and case selector]
```

`run_multi_case.py` runs on the Windows CPU as is, or on the GPU inside WSL2 through `scripts/run_gpu.sh`.
A case is finished when its run record exists; finished cases are skipped, so any step can be interrupted.

## Components

| Path | Job |
|---|---|
| `src/graphcast_engine/inputs.py` | validate the file, hide the future, call the official extraction |
| `src/graphcast_engine/model.py` | checkpoint, stats, the four official wrappers, jit |
| `src/graphcast_engine/paths.py` | where artifacts live |
| `src/evaluation/verification.py` | pair forecast and ERA5 by valid time; persistence baseline |
| `src/evaluation/metrics.py` | wind speed, direction, area weights, errors |
| `src/graphcast_engine/forecast.py` | the 40-step rollout, saving, timing and run record; used by both phases |
| `src/era5_archive/weatherbench.py` | reads single blocks of the WeatherBench 2 archive, resuming dropped downloads |
| `src/experiments/cases.py` | start date rule, manifest, case names, paths |
| `src/evaluation/climatology.py` | average weather for an hour and day of the year |
| `src/evaluation/regions.py` | area weights for the globe, bands and continents |
| `src/evaluation/multi_case.py` | every metric for one case, by region and lead time |
| `src/evaluation/statistics.py` | spread and confidence intervals over start dates |
| `src/api/main.py` | JSON metadata and metrics, binary wind, static frontend |
| `frontend/src/wind.ts` | interpolation and great-circle motion, no rendering |
| `frontend/src/globe.ts` | three.js scene: field shader, trails, coastlines |
| `frontend/src/App.tsx`, `ErrorChart.tsx` | controls, readout, evaluation panel |

## Formats

- **Forecast Zarr**: `(time, [level,] lat, lon)` float32; `time` is lead time, `valid_time` is UTC.
- **`/api/wind/{forecast|era5}`**: little-endian int16, 0.01 m/s per count, shape
  `[41 frames][u, v][181 lat, -90 to 90][360 lon, 0 to 359]`. Frame 0 is the ERA5
  analysis the model started from, in both.
- **`/api/forecast`**, **`/api/metrics`**: JSON. A missing forecast returns 503 with the command to run.

## Globe

- The field shader interpolates u and v (not speed) between grid points and frames, then
  colours by speed.
- Trails are a ring buffer of line segments. Each frame overwrites one block, and the shader fades
  by age, so only `particles x 2` vertices are uploaded per frame.
- An orthographic camera; the opaque sphere hides the far side.
