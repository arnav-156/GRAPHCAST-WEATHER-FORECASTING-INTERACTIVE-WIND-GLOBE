# Installation

Needs about 4 GB of disk, 16 GB of RAM or more, Git, Python 3.11 and Node.js 20+.
[`uv`](https://docs.astral.sh/uv/) fetches Python 3.11 for you.

```powershell
uv venv --python 3.11 .venv
```
```powershell
uv pip install --python .venv\Scripts\python.exe -r requirements.txt -e ".[dev]"
```
```powershell
.venv\Scripts\python.exe scripts\check_environment.py
```
```powershell
.venv\Scripts\python.exe scripts\demo.py
```

`requirements.txt` is the exact set of versions the results here were produced with. On Linux or macOS
use `.venv/bin/python`.

`demo.py` downloads 1.06 GB, runs the forecast, evaluates it, builds the frontend and serves
http://127.0.0.1:8000. Finished stages are skipped next time.

## Individual stages

| Command (`python` = the venv's) | Result |
|---|---|
| `python scripts/download_assets.py [--only model\|era5]` | verified weights and data; re-run to resume |
| `python scripts/run_forecast.py [--steps N]` | `outputs/forecasts/graphcast_small.zarr` |
| `python scripts/evaluate_forecast.py` | `outputs/metrics`, `outputs/plots`, `outputs/reports` |
| `python -m uvicorn api.main:app --port 8000` | API and built frontend |
| `npm run dev` in `frontend/` | frontend with reload, proxying `/api` to port 8000 |
| `python -m pytest` / `-m "not slow"` | all tests / without running the network |
| `npm test` in `frontend/` | particle and interpolation maths |

## GPU

JAX publishes no CUDA build for native Windows, so inference runs on the CPU. On Linux or
WSL2, `pip install "jax[cuda12]==0.4.30"` lets the same scripts pick up the GPU
without changes. This has not been tested here.

## If something fails

- **Downloads time out**: run the command again; finished pieces are kept.
- **pip times out**: set `$env:UV_HTTP_TIMEOUT=600`.
- **`No module named 'graphcast'`**: master was installed instead of v0.1.1.
