# GraphCast wind globe

Local 10-day GraphCast small forecasts from 24 start dates, scored against ERA5, shown on a three.js globe.
Data flow: `docs/ARCHITECTURE.md`. State and next steps: `docs/PROJECT_CONTEXT.md`, `TODO.md`.

## Commands (PowerShell, from the repo root)

- Everything: `.venv\Scripts\python.exe scripts\demo.py`
- Fast tests: `.venv\Scripts\python.exe -m pytest -m "not slow"`; `npm test` in `frontend/`
- Real-model test: `.venv\Scripts\python.exe -m pytest -m slow` (about 10 min on a busy machine)
- Typecheck and build: `npm run build` in `frontend/`
- Many start dates, each step resumable: `scripts\run_multi_case.py` (CPU), `fetch_verification.py`,
  `evaluate_all_cases.py`, `analyse_failures.py`, `plot_results.py`, `audit_results.py`
- The same forecasts on the GPU: `wsl -d graphcast-gpu -u root --cd "$PWD" -- bash scripts/run_gpu.sh`

## Rules

- Future ERA5 weather must never reach `graphcast_engine`. Only `evaluation/verification.py` reads it.
- Never report a score, runtime or device that a script did not write to `outputs/`.
- Never call the display live weather; every start date is between 2018 and 2022.
- Interpolated frames must stay labelled as interpolated in the UI.
- Never edit `outputs/phase2/manifest.json` or drop a case because it scored badly.
- Report the number of cases that were scored, not planned.
- Do not commit `data/raw`, `models/*` weights or `outputs/forecasts`.

## Traps

- Do not bump jax, dm-haiku, xarray, zarr or pandas one at a time; `docs/ENGINEERING_LOG.md` shows how each breaks.
- `graphcast` must come from tag v0.1.1. Upstream master is a different package (`weathernext`).
- The folder name contains `&`: npm `.cmd` shims fail, so package.json calls `node node_modules/...`.
- Appending to Zarr needs `TIME_ENCODING` in `graphcast_engine/forecast.py`, or valid times are silently wrong.
- Longitudes run 0..359 and latitudes -90..90 everywhere, including the binary API.
- GPU forecasts crash the NVIDIA driver without the flag in `scripts/run_gpu.sh`. Do not try `deterministic_ops`.
- Two GPU runs of one date differ by up to 2.2% at day 10; see `docs/PHASE2_REPRODUCIBILITY.md`.
