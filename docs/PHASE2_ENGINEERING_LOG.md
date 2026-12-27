# Phase 2 engineering log

## State, 2026-12-27

All 24 cases are forecast and scored. To repeat or extend the experiment:

1. `scripts/run_multi_case.py --inputs-only`, then
   `wsl -d graphcast-gpu -u root --cd "$PWD" -- bash scripts/run_gpu.sh`
2. `scripts/fetch_verification.py --climatology`, then `scripts/fetch_verification.py`
3. `scripts/check_climatology.py`, `scripts/evaluate_all_cases.py`, `scripts/analyse_failures.py`,
   `scripts/plot_results.py`, `scripts/audit_results.py`

The CPU forecasts of the first two dates are kept as `cpu-gcs-*` for the device comparison.

## Problems and fixes

| Problem | Cause | Fix |
|---|---|---|
| 1 degree ERA5 did not match Phase 1 | that archive is area averaged, not thinned | take every 4th point of the 0.25 degree archive; bit-identical |
| Downloads restarted from zero after a dropped connection | whole-file retry at about 1 MB/s with files up to 43 MB | continue from the last byte; tested with a server that hangs up |
| Downloads used about 1 GB of memory | thinned fields were views that kept the full grid alive | copy after thinning |
| Sunlight field missing from the archive | WeatherBench 2 does not store it here | GraphCast's own formula; mean difference 0.004% |
| Global mean test failed at 1e-6 relative | the mean of random noise is near zero; the difference was 9e-9 | absolute tolerance in the test; code unchanged |
| CPU and GPU runs did not fit in memory together | 1.2 GB of RAM free during a CPU forecast | the CPU run was stopped at step 5 of its third case; nothing partial is kept |
| Chained Linux command failed with a syntax error | PowerShell and `wsl` both reinterpret quotes and `&&` | `scripts/run_gpu.sh` |
| A download test failed on a busy computer | ten tries in total were allowed, even when each made progress; the blocks needed were far apart in the file | only tries that bring no data count |
| GPU forecasts crashed (SIGSEGV) at the second step, after three runs had worked | `gdb` shows NVIDIA driver 610.91 failing in `cuGraphExecMemcpyNodeSetParams`, called when XLA updates a recorded CUDA graph | `XLA_FLAGS=--xla_gpu_enable_command_buffer=` in `scripts/run_gpu.sh`; every GPU case was made with it and the flag is stored in the run record. All 26 runs with it finished; without it 3 finished and 4 crashed |
| Windows logs GPU faults (nvlddmkm 13 and 153) | they start at 17:51 on 2026-12-26, before this project first used the GPU; another training job shares the card | none here; forecasts are checked for non-finite values, and a repeat run is compared |
| Two GPU runs of one date differ by about 2% in day 10 wind error | GPU sums run in varying order and the atmosphere amplifies it; the CPU differs from the GPU by as much | reported as run-to-run noise. `--xla_gpu_deterministic_ops=true` was tried and rejected: it crashed at step 2 (`CUDA_ERROR_ILLEGAL_ADDRESS`) |
| The GPU stood reserved for hours while inputs downloaded | the runner downloads each date just before forecasting it | `run_multi_case.py --inputs-only` first, then one GPU batch |
| Confidence bands on the dashboard jumped to impossible values with three cases | bootstrap-t breaks down when resamples have almost no spread | no interval below eight cases; the page says so |
| The first height plot was ten times too small | heights are stored in metres and the plot divided by gravity again | caught by looking at the figure; conversion removed |
