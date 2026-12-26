# Final audit

Date: 2026-12-26. Every number here was produced on this machine by a script or test in this repository,
unless marked otherwise.

## Summary

A pretrained GraphCast small model ran for 40 six-hour steps (10 days) from ERA5 on the CPU. Its 10 m
wind was scored against ERA5, and the saved forecast drives an interactive globe. The GPU was not
used. The forecast is historical (January 2022), not live.

## Deliverables

VERIFIED means it was run and its output checked. PARTIALLY VERIFIED means the gap is stated.

| Deliverable | Status | Evidence |
|---|---|---|
| Official checkpoint and code | VERIFIED | md5 matches Google's; 35.98 M parameters; `graphcast` v0.1.1 |
| ERA5 acquisition | VERIFIED | md5 matches; 42 frames, 181 x 360, 13 levels, no missing values |
| Inference pipeline | VERIFIED | `test_model.py` runs the real network |
| 40-step, 10-day forecast | VERIFIED | `outputs/forecasts/graphcast_small.zarr`; all values finite, valid times checked |
| Reproducible forecast | PARTIALLY VERIFIED | first two steps repeat bit for bit, and a fresh run matches the saved wind to 1e-4 m/s; all 40 steps were run once |
| No future weather in the inputs | VERIFIED | changing every later frame changes nothing the model receives |
| Wind extraction and ERA5 comparison | VERIFIED | metric tests with known answers; official area weights reproduced |
| Error plots and report | VERIFIED | plots inspected by eye; one was cut off and was fixed |
| Backend API | VERIFIED | served values equal the saved forecast within rounding (0.005 m/s) |
| Globe, particles, timeline | VERIFIED | see "Visualization" |
| Frame rate | PARTIALLY VERIFIED | 39 fps with 6,000 particles, measured before the 10-day forecast was loaded; not measurable afterwards because the browser pane was hidden |
| One-command launcher | PARTIALLY VERIFIED | `demo.py` itself scored, built and served; the download and forecast stages were run by calling the same scripts directly |
| Installation instructions | VERIFIED | followed in an empty folder on this machine: exact versions install, 9 tests pass, the 15 that need data or weights skip, frontend builds |
| GPU inference | NOT VERIFIED | not attempted, not claimed |
| Documentation | VERIFIED | this folder; dataset details are in `data/README.md` |

## Tests

| Suite | Result |
|---|---|
| `pytest -m "not slow"` | 24 passed, 0 failed (100 s) |
| `pytest -m slow` (real network, 2 steps, twice) | 1 passed, 0 failed (614 s) |
| `npm test` in `frontend/` | 5 passed, 0 failed |
| `npm run build` (type check and bundle) | passes; one warning about bundle size (799 kB) |

Failures along the way, all fixed and logged in [ENGINEERING_LOG.md](ENGINEERING_LOG.md): the real-model
test failed once because of a mistake in the test, and the server crashed on its first full page
load because of a real threading bug. The second now has a regression test. The slow test was not
repeated after that last fix, which touched only `src/api/main.py`.

## Execution

| | |
|---|---|
| Device | CPU, Intel i5-11400H (`CpuDevice`, recorded in the forecast metadata) |
| First step, including compilation | 271 s |
| Later steps | 150 s each |
| All 40 steps | 6,555 s (109 min) |
| Peak process memory | 2.09 GB |

Other programs kept all CPU cores busy, so an idle machine should be faster.

## Data

ERA5 sample published by Google DeepMind in `gs://dm_graphcast`: 920 MB, 1 January 2022 00:00 UTC to
11 January 06:00 UTC, every six hours. Frames 0 and 1 are inputs; frames 2 to 41 are used only for
verification. The model was trained on 1979-2015, so this period is out of sample. Checksums are in
`data/metadata/manifest.json`; licences are in `data/README.md`.

## Evaluation

Horizon reached: +240 h. Area-weighted global means in m/s:

| Lead | MAE | RMSE | Bias | Vector RMSE | Persistence MAE | Persistence RMSE |
|---|---:|---:|---:|---:|---:|---:|
| 6 h | 0.43 | 0.61 | -0.10 | 0.92 | 1.24 | 1.78 |
| Day 1 | 0.60 | 0.85 | -0.15 | 1.31 | 2.00 | 2.94 |
| Day 5 | 1.30 | 1.90 | -0.24 | 3.38 | 2.58 | 3.62 |
| Day 10 | 2.20 | 3.13 | -0.44 | 6.32 | 2.71 | 3.73 |

- GraphCast has lower MAE than persistence at all 40 leads.
- By day 10 individual storms are misplaced, which the vector RMSE and the day-10 map show clearly.
- The bias is negative at every daily lead: winds are too weak on average.
- 500 hPa height error grows from 4.9 m (day 1) to 85 m (day 10).

This is one forecast. It does not estimate the model's typical skill.

## Visualization

Checked in a Chromium browser with the full 10-day forecast:

- Loads 41 frames; reaches day 10; plays past the end and starts again.
- GraphCast, ERA5 and Error views; MAE and RMSE charts; daily table; drag, zoom, rotation; playback
  speed; 1,000 to 12,000 particles.
- Values under the pointer at day 10 were recomputed from the raw files at two places and agree with the
  screen to about 0.1 m/s; the screen rounds the location.
- Particle motion is tested separately: positive u moves east, positive v moves north, by the right distance.
- Interpolated moments are labelled as interpolated, and "Not live weather" is always shown.
- The narrow phone layout was checked by emulation, before the 10-day forecast was loaded.

## Known limitations

See [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md). The most important: one start date, a 1° grid that
cannot resolve storm cores, no uncertainty estimate, and weights licensed for non-commercial use only.

## Remaining blockers

None for the local demo. GPU inference would need a Linux environment (WSL2) and several
gigabytes of downloads. Next steps are in [TODO.md](../TODO.md).
