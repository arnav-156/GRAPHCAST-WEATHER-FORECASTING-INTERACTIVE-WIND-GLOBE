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

| Known issue | Touches | Where |
|---|---|---|
| zarr 3.1 breaks `to_zarr` | xarray, run_forecast | ENGINEERING_LOG |
| haiku 0.0.17 breaks import | jax | ENGINEERING_LOG |
| appended times need fixed units | run_forecast | `TIME_ENCODING` |
| `&` in the folder name breaks npm shims | frontend scripts | DECISIONS D10 |
