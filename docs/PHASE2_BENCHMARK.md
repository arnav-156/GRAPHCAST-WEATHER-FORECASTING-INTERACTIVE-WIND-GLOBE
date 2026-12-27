# Phase 2 CPU and GPU benchmark

**Answer.** On this laptop the GPU computes a ten-day forecast 20 to 25 times faster than the CPU when compilation is
included, and 47 to 71 times faster per step after that. Scores differ no more between CPU and GPU than between two
GPU runs ([PHASE2_REPRODUCIBILITY.md](PHASE2_REPRODUCIBILITY.md)).

All numbers come from the run records next to the forecasts (`outputs/forecasts/phase2/*.json`).

## Setup

| | CPU | GPU |
|---|---|---|
| Hardware | Intel i5-11400H, 6 cores, 23.7 GB RAM | NVIDIA RTX 3050 Laptop, 4 GB |
| System | Windows 11, native | same computer, Ubuntu 22.04 in WSL2 |
| JAX | 0.4.30 | 0.4.30, CUDA 12, driver 610.91 |
| Setting | none | `XLA_FLAGS=--xla_gpu_enable_command_buffer=` |

Same code, checkpoint, inputs and 40 steps. **Other training jobs were using the CPU and usually the GPU as well**, so
these are times on a busy computer. They vary between runs and an idle machine would be faster.

## The same forecast on both

| | 2020-01-07 CPU | 2020-01-07 GPU | 2019-05-11 CPU | 2019-05-11 GPU |
|---|---:|---:|---:|---:|
| First step, with compilation | 169.3 s | 77.4 s | 64.5 s | 77.8 s |
| Each later step (median) | 67.0 s | 1.43 s | 55.0 s | 0.78 s |
| All 40 steps | 3,047 s | 124.3 s | 2,218 s | 108.8 s |
| Checking and saving results | 12.3 s | 87.1 s | 5.9 s | 80.4 s |
| Computing and saving | 3,059 s | 211 s | 2,224 s | 189 s |
| Peak memory | 3.60 GB | 3.59 GB | 3.91 GB | 3.59 GB |
| Peak GPU memory | - | 1.33 GB | - | 1.33 GB |

For computing and saving together the GPU is 12 to 14 times faster. Saving is slower there, probably because Linux
writes to the Windows drive through WSL2; we did not test that. Loading the model and starting Python are not included.

## The batch of 24 dates on the GPU

| | |
|---|---|
| Finished | 24 of 24, in three sessions of 1, 2 and 21 |
| First step when already compiled | 0.86 s (median of 21) |
| Each later step | 0.88 s (median of the 21; range 0.75 to 0.96) |
| Computing, per date after the first | 35 s (median; 29 to 42) |
| Saving, per date | 90 s (median; 58 to 121) |
| From one finished date to the next | 130 s on average, 98 to 162 |
| 20 dates after the first of the session | 43.5 minutes |

A model compiled once is reused for every later date in the same session.

## Stability

Without the setting above, 4 of 7 GPU runs crashed inside the NVIDIA driver. With it, all 26 forecasts finished: the
24 dates and two repeats. The other training job on this card logged CUDA errors of its own, so the card or driver
may be part of the cause. Details: [PHASE2_ENGINEERING_LOG.md](PHASE2_ENGINEERING_LOG.md).
