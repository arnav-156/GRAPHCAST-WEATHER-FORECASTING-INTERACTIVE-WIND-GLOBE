# Phase 2 research

What was looked up, and what it decided. Sources are official documentation or the data itself.

## Data

See [PHASE2_DATA_STRATEGY.md](PHASE2_DATA_STRATEGY.md). WeatherBench 2 holds the same ERA5 as Phase 1, needs no
account, and can be read in small pieces over HTTP. Source: the
[WeatherBench 2 data guide](https://weatherbench2.readthedocs.io/en/latest/data-guide.html) and the stores' own metadata.

## Evaluation

| Topic | Practice | Used here |
|---|---|---|
| Anomaly correlation | WeatherBench 2: anomalies from an hour and day-of-year climatology, area weighted, regional mean not removed | same definition; `tests/test_multi_case.py` checks it on data with a known answer |
| Area weights | exact cell areas, half-width cells at the poles | unchanged from Phase 1 |
| Regions | WeatherBench 2 bands: tropics within 20 degrees, polar caps from 60 | same; continents are land inside Natural Earth outlines |
| Vector and speed error | speed error ignores direction, so it is never larger than the vector error | both reported |
| Uncertainty | grid points and neighbouring lead times are correlated | start dates are the sample; 16 days or more apart |

A ten-day forecast from 1 January and one from 17 January still share slow patterns such as El Niño, so the
start dates are nearly but not strictly independent. The intervals may be slightly too narrow.

## GPU

| Fact | Source |
|---|---|
| JAX has no NVIDIA build for native Windows; Linux and WSL2 have one | JAX 0.4.30 installation guide |
| JAX 0.4.30 has a CUDA 12 build with its own libraries; only the Windows driver is needed | same, and the package metadata |
| `GraphCast_small` is offered for "lower memory and compute constraints"; no memory figure is given | GraphCast v0.1.1 README |

So the only way to use this machine's RTX 3050 with the pinned versions is Linux. Whether the model fits in
4 GB had to be tried. Results are in [PHASE2_RESULTS.md](PHASE2_RESULTS.md).
