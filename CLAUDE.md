# GraphCast wind globe

Local 10-day GraphCast small forecast, scored against ERA5, shown on a three.js globe.
Data flow: `docs/ARCHITECTURE.md`. State and next steps: `docs/PROJECT_CONTEXT.md`, `TODO.md`.

## Commands (PowerShell, from the repo root)

- Everything: `.venv\Scripts\python.exe scripts\demo.py`
- Fast tests: `.venv\Scripts\python.exe -m pytest -m "not slow"`; `npm test` in `frontend/`
- Real-model test: `.venv\Scripts\python.exe -m pytest -m slow` (about 10 min on a busy machine)
- Typecheck and build: `npm run build` in `frontend/`

## Rules

- Future ERA5 weather must never reach `graphcast_engine`. Only `evaluation/verification.py` reads it.
- Never report a score, runtime or device that a script did not write to `outputs/`.
- Never call the display live weather; it is January 2022.
- Interpolated frames must stay labelled as interpolated in the UI.
- Do not commit `data/raw`, `models/*` weights or `outputs/forecasts`.

## Traps

- Do not bump jax, dm-haiku, xarray, zarr or pandas one at a time; `docs/ENGINEERING_LOG.md` shows how each breaks.
- `graphcast` must come from tag v0.1.1. Upstream master is a different package (`weathernext`).
- The folder name contains `&`: npm `.cmd` shims fail, so package.json calls `node node_modules/...`.
- Appending to Zarr needs `TIME_ENCODING` in `run_forecast.py`, or valid times are silently wrong.
- Longitudes run 0..359 and latitudes -90..90 everywhere, including the binary API.
