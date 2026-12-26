# Known limitations

**Science**
- One initialization date (1 January 2022). Results are a case study, not a skill estimate.
- 1° grid (about 110 km): tropical cyclone cores, fronts and coastal winds are not resolved.
- A deterministic forecast: no uncertainty, and fields get smoother with lead time.
- Historical only. Live forecasts would need a current analysis on this grid as input.

**Display**
- Between 6-hour steps the globe shows linear interpolation of u and v, not model output. The UI
  says which one is on screen. Fast-moving storms fade across rather than move.
- Particles run 40,000x faster than real time and trace the displayed field; they are not air
  parcel trajectories.
- u and v are interpolated as components, so direction is approximate within 1° of the poles.
- Colours saturate at 25 m/s (speed) and ±12 m/s (error).

**Platform**
- The page downloads about 16 MB, which is fine locally and slow over the internet.
- The server reads the forecast once. Restart it after making a new forecast.
- Tested only on Windows 11, in one Chromium browser.
- Inference has only been run on the CPU. GPU: not attempted (DECISIONS D2).
- Pinned to 2024-era JAX, xarray and zarr; `graphcast` is no longer maintained under that name.
- Model weights are licensed for non-commercial use only (CC BY-NC-SA 4.0).
