# GraphCast wind globe

Runs DeepMind's pretrained **GraphCast small** on your own computer to forecast ten days of global
weather, scores the forecast against what ERA5 says happened, and animates the
predicted 10 m wind on a globe you can turn, zoom and scrub through time.

![The globe](docs/globe.jpg)

The forecasts are **historical**, from start dates between 2018 and 2022. This is not live weather.

## Run it

```powershell
uv venv --python 3.11 .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt -e ".[dev]"
.venv\Scripts\python.exe scripts\demo.py
```

The last command downloads 1.06 GB, runs the model, scores it, builds the page and opens it.
Later runs skip finished stages. Needs Node.js 20+ to build the page. More in
[docs/INSTALLATION.md](docs/INSTALLATION.md).

## Results of the first forecast

Global average 10 m wind-speed error against ERA5, for this one forecast:

| Lead | GraphCast MAE | GraphCast RMSE | Bias | "Nothing changes" MAE |
|---|---:|---:|---:|---:|
| 6 hours | 0.43 m/s | 0.61 | -0.10 | 1.24 |
| Day 1 | 0.60 | 0.85 | -0.15 | 2.00 |
| Day 3 | 0.94 | 1.37 | -0.27 | 2.48 |
| Day 5 | 1.30 | 1.90 | -0.24 | 2.58 |
| Day 7 | 1.78 | 2.66 | -0.25 | 2.63 |
| Day 10 | 2.20 | 3.13 | -0.44 | 2.71 |

![Error over ten days](outputs/plots/error_vs_time.png)

The forecast beats the baseline at all 40 steps, but by day 10 most of the advantage is gone. Its winds
are slightly too weak on average, more so at longer leads. One start date is a case study, not a
measure of typical skill: see below, and [docs/EVALUATION.md](docs/EVALUATION.md).

The 40 steps took 109 minutes on an i5-11400H **CPU** that was also busy with other work, using
2.1 GB of memory.

## Results over 24 start dates

The same forecast was then made from 24 dates between 2018 and 2022, fixed in advance. Mean 10 m wind-speed error:

| Lead | GraphCast | "Nothing changes" | Long-term average |
|---|---:|---:|---:|
| Day 1 | 0.60 m/s | 2.03 | 1.88 |
| Day 3 | 0.93 | 2.48 | 1.89 |
| Day 5 | 1.33 | 2.56 | 1.88 |
| Day 7 | 1.72 | 2.60 | 1.88 |
| Day 10 | 2.10 | 2.62 | **1.87** |

![Error over ten days, 24 start dates](outputs/plots/phase2/error_by_lead.png)

GraphCast beats "nothing changes" on every date at every day. The long-term average for the time of year overtakes it
between days 7 and 10, and wins at day 10 on all 24 dates. Regions, other fields and failures are in
[docs/PHASE2_RESULTS.md](docs/PHASE2_RESULTS.md).

On an RTX 3050 laptop GPU a forecast takes about 35 seconds to compute after the first, against 37 to 51 minutes on the
CPU ([benchmark](docs/PHASE2_BENCHMARK.md)). To repeat the experiment, follow
[docs/PHASE2_ENGINEERING_LOG.md](docs/PHASE2_ENGINEERING_LOG.md); each step can be interrupted and resumed.

## How it stays honest

- The model receives two ERA5 frames (00:00 and 06:00 on 1 January), plus sunlight and calendar
  values for later times. All later weather is replaced with NaN before input preparation, and a test
  proves that changing it changes nothing.
- Particles move by the forecast's own u and v, along great circles. All are sped up by the same factor,
  which is shown on screen.
- Between six-hour model steps the globe interpolates, and says so.

## Documentation

[Architecture](docs/ARCHITECTURE.md) ·
[GraphCast research](docs/GRAPHCAST_RESEARCH.md) ·
[Evaluation](docs/EVALUATION.md) ·
[Data and licences](data/README.md) ·
[Decisions](docs/DECISIONS.md) ·
[Limitations](docs/KNOWN_LIMITATIONS.md) ·
[Final audit](docs/FINAL_AUDIT.md) ·
[24 dates: results](docs/PHASE2_RESULTS.md) ·
[limitations](docs/PHASE2_LIMITATIONS.md) ·
[audit](docs/PHASE2_FINAL_AUDIT.md)

## Licences

Model weights are CC BY-NC-SA 4.0: **non-commercial use only**. GraphCast code is Apache 2.0.
Contains ERA5 data © ECMWF, CC BY 4.0.
