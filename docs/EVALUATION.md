# Evaluation protocol

**Forecast.** One 40-step run from 2022-01-01 06:00 UTC. The model was trained on 1979-2015,
so these dates are out of sample.

**Reference.** ERA5 at the same valid time and grid, frames 2 to 41 of the sample. Matching is by
timestamp; a missing time raises an error.

**Baseline.** Persistence: the initial ERA5 state held constant.

**Metrics.** Let *s* be wind speed, *(u, v)* the components, and ⟨·⟩ the global mean weighted by
grid-cell area (`graphcast.losses.normalized_latitude_weights`).

| Name | Definition |
|---|---|
| Wind MAE (`speed_mae`) | ⟨\|s_f − s_r\|⟩ |
| Wind RMSE (`speed_rmse`) | √⟨(s_f − s_r)²⟩ |
| Bias (`speed_bias`) | ⟨s_f − s_r⟩, negative when the forecast is too weak |
| Vector RMSE (`vector_rmse`) | √⟨(u_f − u_r)² + (v_f − v_r)²⟩; also counts wrong direction |
| `speed_mae_unweighted` | equal weight per grid point, for comparison only |

"Day N" is the single forecast at lead 24·N h, not an average over the day. All 40 leads are in
`outputs/metrics/wind_metrics.csv`; results are in `outputs/reports/verification.md`.

**Direction** is reported in the meteorological convention: where the wind blows from.

## What this can and cannot show

- It shows how the error of *this* forecast grows, and that the pipeline works.
- It is not a skill score. The paper averages many initializations; one start date says little about
  typical performance, and small wiggles between leads are weather, not signal.
- ERA5 is itself a model-based analysis, not raw observations.
- No climatology is included, so anomaly correlation is not computed.
- GraphCast smooths fields at long leads. That lowers RMSE while weakening extremes, so read
  the bias column and the maps with the RMSE.
