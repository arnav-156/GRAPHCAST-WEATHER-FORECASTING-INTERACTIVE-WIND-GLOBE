# Phase 2 reproducibility report

**Answer.** The same start date gives the same scores up to about day 7 (within 1.1%), and within about 2.2% at
day 10. On the GPU the numbers are never bit-identical. On the CPU they are, in the one test that checks it.

Made with `scripts/compare_runs.py`; full results for every field are in `outputs/phase2/reproducibility/`.

## Runs compared

Each run is a complete 40-step forecast.

| Pair | Start | First run | Second run |
|---|---|---|---|
| A | 2020-01-07 18 UTC | GPU | GPU, same settings |
| B | 2020-01-07 18 UTC | GPU | GPU, before command buffers were switched off |
| C | 2020-01-07 18 UTC | GPU | CPU |
| D | 2019-05-11 06 UTC | GPU | CPU |
| E | 2022-01-01 06 UTC | CPU, the saved Phase 1 forecast | GPU, inputs from the Phase 2 archive |

Same in every pair: checkpoint hash, model configuration, start time, valid times, step count, JAX version.
Pairs A to D also share the input hash. Pair E has no input hash for Phase 1, which did not record one; 17 of its
18 input variables were checked to be bit-identical, and sunlight differs by 0.004% on average.

## Change in the score

Second run relative to the first, global 10 m wind:

| Pair | Speed MAE, day 1 | day 5 | day 7 | day 10 | Vector RMSE, day 1 | day 5 | day 7 | day 10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | +0.05% | -0.44% | -0.24% | -1.42% | -0.06% | -0.74% | -0.56% | -2.19% |
| B | -0.02% | -0.53% | -0.35% | -0.84% | -0.05% | -1.09% | -0.82% | -1.00% |
| C | +0.06% | -0.19% | -0.42% | -1.75% | -0.00% | -0.47% | -0.32% | -2.13% |
| D | -0.02% | -0.75% | -0.64% | -1.70% | -0.19% | -1.03% | -0.82% | -0.40% |
| E | +0.07% | -0.23% | -0.10% | +0.08% | -0.12% | -0.10% | -0.99% | -0.19% |

## Difference between the forecasts themselves

Global RMS difference of the 10 m eastward wind, m/s:

| Pair | Day 1 | Day 3 | Day 5 | Day 7 | Day 10 |
|---|---:|---:|---:|---:|---:|
| A, GPU and GPU | 0.05 | 0.08 | 0.15 | 0.23 | 0.69 |
| B, GPU and GPU | 0.05 | 0.08 | 0.14 | 0.24 | 0.60 |
| C, GPU and CPU | 0.06 | 0.10 | 0.23 | 0.42 | 0.89 |
| D, GPU and CPU | 0.06 | 0.11 | 0.19 | 0.36 | 1.03 |
| E, CPU and GPU | 0.06 | 0.11 | 0.20 | 0.37 | 0.94 |

At single grid points the day 10 difference can exceed 15 m/s, where a storm sits in a slightly different place.

## Why

The model computes in 16-bit numbers and the GPU adds them in a varying order, so the last digits differ. Each
forecast step starts from the previous one, and the atmosphere amplifies small differences. The growth from day 1 to
day 10 above is that amplification. We did not isolate the operation that varies.

Two CPU runs were bit-identical over two steps (`tests/test_model.py`, slow test). A full 40-step CPU repeat was not
made; it takes about an hour.

A setting that forces a fixed order on the GPU (`--xla_gpu_deterministic_ops=true`) crashed at the second step on this
computer and was not used.

## Tolerances

These describe what was measured. They were written after seeing the results and are not a test that was passed.

| Quantity | Expect a repeat within |
|---|---|
| Speed MAE and vector RMSE through day 3 | 0.6% |
| Speed MAE and vector RMSE, days 5 and 7 | 1.1% |
| Speed MAE and vector RMSE, day 10 | 2.2% |

A single date's day 10 score should therefore not be read to more than two digits. In an average over many dates
this noise shrinks, and it is already contained in the spread between dates.

## Repeat it

```powershell
wsl -d graphcast-gpu -u root --cd "$PWD" -- bash scripts/run_gpu.sh --init 2020-01-07T18 --name repeat-2
.venv\Scripts\python.exe scripts\compare_runs.py gcs-20200107T18 repeat-2
```
