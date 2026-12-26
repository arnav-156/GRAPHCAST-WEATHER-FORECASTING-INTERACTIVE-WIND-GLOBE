# Decisions

**D1. Pin graphcast v0.1.1, not master.** Master was renamed to WeatherNext and dropped the
`graphcast` package. The tutorial's `jax 0.4.30`, `xarray 2024.11.0`, `numpy<2` were
hypotheses; they are kept because the real model runs and the tests pass with them.

**D2. CPU inference.** JAX has no CUDA wheels for native Windows. The machine's only WSL
distribution is Docker Desktop's internal one. GPU would mean installing a Linux
distribution plus several GB of CUDA wheels. Peak process memory on the CPU was about 2 GB, so
4 GB of VRAM might be enough, but it was not attempted and no GPU claim is made anywhere.

**D3. Mask the future before extraction.** `inputs.prepare` turns every weather variable after
the initialization time to NaN *before* the official extraction code sees the dataset. The
official notebook masks only the template, afterwards. Here a leak would produce NaN, and
`run_forecast.py` aborts on NaN. `test_changing_future_weather_changes_nothing...` proves it.

**D4. Step-by-step rollout streamed to Zarr.** Uses the official generator, writing each step as
it finishes, so memory stays flat and an interrupted run never looks complete
(`.partial.zarr` is renamed only at the end).

**D5. Area weights, not equal grid points.** On a 1° grid a third of the points are poleward of
60° but only 13% of the surface is. The weights equal
`graphcast.losses.normalized_latitude_weights` (tested).

**D6. Persistence baseline.** An error in m/s means little alone. Holding the initial state
constant needs no extra data and shows how much the model adds.

**D7. One binary per source instead of one request per step.** 41 frames of int16 u/v are 10.7 MB
before gzip. The browser then interpolates, scrubs and animates with no further requests.
Rounding error is at most 0.005 m/s.

**D8. Particles move in Cartesian space along great circles.** No longitude seam, no
1/cos(latitude) blow-up. They run 40,000x faster than real time; the factor is uniform and
shown in the UI, so direction and relative speed are the forecast's.

**D9. Fewer modules than the brief suggested.** Seven engine files became three
(`model`, `inputs`, `paths`): `rollout`, `normalization` and `checkpoint` already exist in
the official package, and wrapping them would add places for them to go wrong.

**D10. npm scripts call `node node_modules/...` directly.** The project folder contains `&`, which
breaks npm's `.cmd` shims on Windows.
