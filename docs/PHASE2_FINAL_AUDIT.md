# Phase 2 final audit

2026-12-27. Each line was checked against files and program output, not against the plan. The audit was done by the
same author as the work, with a separate program for the scores (`scripts/audit_results.py`); nobody else has reviewed it.

VERIFIED: run and checked. PARTIALLY VERIFIED: works, with the gap named. NOT VERIFIED: not checked. BLOCKED: cannot be
done here.

## The experiment

| | |
|---|---|
| Start dates planned / completed / scored | 24 / 24 / 24 |
| Dates | 13 January 2018 to 20 December 2022, two per calendar month, listed in [PHASE2_EXPERIMENTS.md](PHASE2_EXPERIMENTS.md) |
| Horizon | 40 steps of 6 hours, 10 days |
| Forecast hardware | NVIDIA RTX 3050 Laptop, 4 GB, WSL2 |
| Computing time per date | 29 to 42 s, plus one compilation per session |
| Data | WeatherBench 2 ERA5, public, no account |

## Science

| Claim | Status | Evidence |
|---|---|---|
| 24 real GraphCast forecasts, all finite, 40 steps | VERIFIED | all files opened and checked |
| Same checkpoint, settings and manifest in every case | VERIFIED | `audit_results.py` |
| Input files hold only the two allowed frames | VERIFIED | `audit_results.py`; `test_padding_adds_times_but_no_weather` |
| Forecast and ERA5 times match | VERIFIED | `audit_results.py`; a mismatch is refused, tested |
| Dates chosen without looking at results | VERIFIED | fixed rule and seed; `test_manifest_matches_its_rule_and_is_balanced` |
| Unfavourable results kept | VERIFIED | every manifest case is in `cases.csv`; losses in [PHASE2_RESULTS.md](PHASE2_RESULTS.md) |
| Climatology free of future data | VERIFIED | 1990 to 2017, before the first start date |
| Main wind scores | VERIFIED | recomputed separately at 5 lead times for 24 cases: equal to rounding |
| Climatology's speed MAE | PARTIALLY VERIFIED | unit tests only; it was not part of the separate recomputation |
| ACC, other fields and regions | PARTIALLY VERIFIED | tests with known answers; not recomputed separately on the real data |
| Confidence intervals | VERIFIED | coverage test on simulated samples |
| Seasonal comparison | PARTIALLY VERIFIED | described only; six dates per season |
| Comparison with published GraphCast scores | NOT VERIFIED | not attempted |

## Engineering

| Claim | Status | Evidence |
|---|---|---|
| GraphCast runs on the GPU | VERIFIED | 26 of 26 runs with the final setting |
| GPU 20 to 25 times faster at computing | VERIFIED | two dates run on both; the computer was busy |
| Cause of the earlier GPU crashes | PARTIALLY VERIFIED | debugger points at one driver call; avoiding it works |
| Repeat runs agree | PARTIALLY VERIFIED | within 2.2%, not bit-identical; [PHASE2_REPRODUCIBILITY.md](PHASE2_REPRODUCIBILITY.md) |
| Full ten-day CPU repeat | NOT VERIFIED | only two steps were repeated, bit-identical |
| Bit-identical GPU runs | BLOCKED | the setting for it crashes on this computer |
| Interrupted batches resume | VERIFIED | test, and the 24 dates were made in three sessions |
| Windows CPU environment still works | VERIFIED | slow real-model test: 1 passed in 291 s |
| Fast tests | VERIFIED | 72 passed, including all Phase 1 tests |
| Frontend tests, typecheck and build | VERIFIED | 10 passed; build finished |
| Dashboard with all 24 dates | VERIFIED | opened in the built-in browser: case selector, analysis page, regions, day 10 error map |
| Dashboard in other browsers or on a phone | NOT VERIFIED | |
| GPU setup script on a clean computer | NOT VERIFIED | used once, here |

## Rules kept

- No synthetic weather in any result. No retraining. Model, checkpoint, normalization and Phase 1 results unchanged.
- No weights, ERA5 files or forecasts are tracked by Git. No keys or passwords are needed or stored.
- Historical forecasts are labelled as such, and never as live weather.

## Changes from the plan

- Forecasts moved from the CPU to the GPU after it worked, as the plan allowed.
- No interval is shown below eight cases. This was added after three cases gave impossible bands, and does not affect
  results with 24.
- Nothing about dates, metrics, baselines or the main result was changed after scoring began.
