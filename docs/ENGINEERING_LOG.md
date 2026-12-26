# Engineering log

## 2026-12-26: first build

**Start.** Empty folder, empty GitHub repository. Windows 11, i5-11400H, 24 GB RAM, RTX 3050 4 GB, no
Python 3.11 (installed with uv), WSL only as Docker Desktop's internal distribution.

| Problem | Cause | Fix | How it was checked |
|---|---|---|---|
| No `graphcast` package upstream | repository became WeatherNext | pin tag v0.1.1 | import and inference run |
| ERA5 download stalled at 75 MB; restart crashed on a dropped connection | unreliable network; metadata request had no retry | six parallel 16 MB pieces, resume and retry everywhere | 920 MB file matches Google's md5 |
| `jax.core has no attribute take_current_trace` | dm-haiku 0.0.17 needs newer JAX | dm-haiku 0.0.13, chex 0.1.87, pandas 2.2.3 | import and inference run |
| `Group.create() got an unexpected keyword argument 'exists_ok'` | xarray 2024.11 predates zarr 3.1 | zarr 2.18.3, numcodecs < 0.16 | append and re-read test |
| Appended `valid_time` read back as 7 January instead of 1 January, with only a warning | xarray fixed the unit as days at the first step, then wrote hours into it | explicit units in `TIME_ENCODING`; `check_alignment` rejects wrong times before scoring | round trip, `test_forecast.py` |
| Test expected the wrong checkpoint description | my assumption about its wording | assert on the real text | test passes |
| `cannot insert valid_time, already exists` while scoring | the time was both a column and a coordinate | drop the coordinate before `to_dataframe` | evaluation runs |
| RMSE plot cut off above 2.9 m/s | `ylim` set on the first panel froze the axis both panels share | set it after both are drawn | looked at the plot |
| `test_model.py` failed comparing with the saved forecast | the test dropped the time axis instead of the batch axis; the model was right | select `batch` by name | test passes |
| **Server crashed (0xC0000005) when the page loaded** | the page's requests arrive together; `functools.cache` does not lock, and HDF5 is not thread-safe | everything is loaded once, under one lock | crashed or hung in 4 of 4 trials before, 0 of 3 after; `test_api_survives_a_page_load` |

**Measured**

| | |
|---|---|
| 40 steps, CPU | 6,555 s: first step with compilation 271 s, then 150 s per step |
| Peak process memory | 2.09 GB |
| Scoring and plots | 137 s |
| Wind payload | 10.7 MB per source, 8.1 MB gzipped |
| API | first request 11 s (loads everything), then about 1 s per wind field |
| Globe | 39 fps with 6,000 particles on Intel UHD graphics, measured with a 4-step forecast |

**Observations**
- The checkpoint's description says "37 pressure levels"; its task configuration, file name and the data
  have 13. Treated as an upstream typo.
- About 14 other training processes were using all CPU cores throughout. Runtimes recorded here are
  therefore upper bounds, not clean benchmarks.
- First import of the scientific stack took minutes, waiting on antivirus scans.
