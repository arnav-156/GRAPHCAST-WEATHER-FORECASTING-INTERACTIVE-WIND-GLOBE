# Project knowledge graph

What depends on what, including assumptions and tests. Update it when any edge changes.
Data flow is in ARCHITECTURE.md.

```mermaid
flowchart LR
  subgraph Pins
    GC[graphcast v0.1.1] --> JAX[jax 0.4.30]
    JAX --> HK[dm-haiku 0.0.13]
    XR[xarray 2024.11.0] --> ZR[zarr 2.18.3]
    XR --> PD[pandas 2.2.3]
  end
  subgraph Assumptions
    A1[init = frame 1 = 2022-01-01 06Z]
    A2[lat ascending, lon 0..359]
    A3[u, v are m/s, east and north positive]
    A4[forcings are astronomical, not weather]
    A5[2022 is outside the 1979-2015 training data]
  end
  subgraph Code
    INP[inputs.prepare] --> RUN[run_forecast]
    MOD[model.build_predictor_fn] --> RUN
    RUN --> VER[verification] --> EVAL[evaluate_forecast]
    RUN --> API[api.main] --> GLOBE[globe.ts]
    WIND[wind.ts] --> GLOBE
  end
  subgraph Tests
    T1[test_inputs]
    T2[test_model, slow]
    T3[test_metrics]
    T4[test_forecast]
    T5[wind.test.ts]
  end
  GC --> MOD
  ZR --> RUN
  A1 --> INP
  A2 --> INP
  A2 --> WIND
  A3 --> WIND
  A4 --> INP
  A5 --> EVAL
  T1 -.checks.-> INP
  T1 -.checks.-> A4
  T2 -.checks.-> MOD
  T3 -.checks.-> VER
  T4 -.checks.-> A1
  T4 -.checks.-> API
  T5 -.checks.-> WIND
```

## Experiment chain (Phase 2)

Every result can be traced back along this chain. The case name (`gcs-YYYYMMDDTHH`) links the files.

```mermaid
flowchart LR
  SRC[Data source: WeatherBench 2 ERA5] --> INIT[Init date: manifest.json]
  INIT --> TS[Input times: init - 6 h, init]
  TS -->|inputs_sha256| FC[Forecast: case.zarr]
  CK[Checkpoint: checkpoint_md5_base64] --> FC
  FC -->|valid_time| VER[Verification: ERA5 at the same times]
  SRC --> VER
  TS --> PER[Baseline: persistence]
  CL[Baseline: climatology 1990-2017] --> MET
  PER --> MET[Metrics: scores/case.nc]
  VER --> MET
  MET --> RES[Result: summary.csv, comparison.csv, failures.json]
  T6[test_archive] -.checks.-> SRC
  T7[test_multi_case_runner] -.checks.-> INIT
  T7 -.checks.-> FC
  T8[test_multi_case] -.checks.-> MET
  T8 -.checks.-> CL
  T9[test_case_api] -.checks.-> RES
```

| If this changes | Redo |
|---|---|
| `experiments/cases.py` date rule | everything; the manifest hash no longer matches and scoring refuses |
| `era5_archive` input reading | inputs, forecasts, scores |
| `graphcast_engine` | forecasts, scores |
| `evaluation/*` | scores only |

| Known issue | Touches | Where |
|---|---|---|
| zarr 3.1 breaks `to_zarr` | xarray, run_forecast | ENGINEERING_LOG |
| haiku 0.0.17 breaks import | jax | ENGINEERING_LOG |
| appended times need fixed units | graphcast_engine/forecast.py | `TIME_ENCODING` |
| CUDA graph updates crash the NVIDIA driver | GPU forecasts | `scripts/run_gpu.sh`, PHASE2_ENGINEERING_LOG |
| two GPU runs differ slightly | day 10 scores | PHASE2_REPRODUCIBILITY |
| `&` in the folder name breaks npm shims | frontend scripts | DECISIONS D10 |
