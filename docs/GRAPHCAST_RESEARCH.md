# GraphCast: what was verified

Sources: the code at `google-deepmind/graphcast` tag **v0.1.1** (read directly), its
README and demo notebook, and the paper (arXiv 2212.12794, read through ar5iv because
the PDF exceeded the fetch limit). Facts about this checkpoint come from loading it.

## Upstream has moved

`master` of the repository is now **WeatherNext** (package `weathernext`); `import graphcast`
no longer exists there, so the notebook's `pip install .../master.zip` fails for old
code. v0.1.1 (Oct 2024) is pinned: it ships the `graphcast` package and predates the
extra dependencies (dinosaur, tensorstore, fiddle) of later releases.

## Architecture (`graphcast/graphcast.py`)

1. **Grid to mesh.** One GNN message-passing step from lat/lon grid nodes to nearby nodes of
   an icosahedral mesh (radius query).
2. **Mesh processor.** 16 unshared message-passing layers on the *multi-mesh*: the finest
   mesh's nodes with the edges of every refinement level, so long edges carry
   information across the globe in few steps.
3. **Mesh to grid.** One step from the three vertices of the mesh triangle containing each grid point.

The small model uses mesh refinements up to level 5 (10,242 nodes); the paper's model
uses level 6 (40,962 nodes). Full configuration of the loaded checkpoint is saved in
`outputs/forecasts/graphcast_small.json`.

## Variables

| Role | Variables |
|---|---|
| Surface, in and out | 2 m temperature, mean sea-level pressure, 10 m u and v wind, 6 h precipitation |
| 13 pressure levels (50 to 1000 hPa), in and out | temperature, geopotential, u, v, vertical velocity, specific humidity |
| Forcings, known for any date | top-of-atmosphere solar radiation, sin/cos of day and year progress |
| Static | surface geopotential, land-sea mask |

## Why two input states

One snapshot is only a partial observation of the atmosphere; a second, six hours
earlier, adds tendency information. The authors report two states beat one, and three
did not help enough to justify the memory (supplement 3.1).

## Terms

- **Initialization (reference) time**: the later of the two input frames; lead time 0.
- **Step**: one model call, 6 h. **Horizon**: steps x 6 h.
- **Valid time** = initialization + lead time. **Verification** compares a forecast with
  ERA5 at the same *valid* time.

## Wrappers, innermost first

| Wrapper | What it does |
|---|---|
| `GraphCast` | the network, in normalized units |
| `Bfloat16Cast` | runs activations in bfloat16; parameters stay float32 |
| `InputsAndResiduals` | normalizes inputs by mean/std per level; the network outputs a *change*, scaled by `diffs_stddev_by_level`, added to the last input frame |
| `autoregressive.Predictor` | feeds predictions back; needs every time-varying input to be predicted or forced |

`rollout.chunked_prediction_generator` keeps the loop in Python: one compiled call per
step, shifting the two-frame window each time and relabelling time so nothing recompiles.

## Can the rollout see the future?

From `rollout.py`: `targets_template` reaches the network for structure and dtype, and
`forcings` supplies values. Next inputs are built only from predictions and forcings.
So the exposed surface is the template (official code multiplies it by NaN) and
the forcings (sun and calendar, not weather). This project masks earlier: see DECISIONS.md, D3.

## Official evaluation

Ground truth is ERA5; RMSE is weighted by grid-cell area. Forecasts start only at 06Z and
18Z, because ERA5's 00Z/12Z analyses use observations up to 9 h ahead. **This
project's initialization is 06Z, so it follows that rule.** The paper averages over
hundreds of initializations; this project has one.

The paper notes that training for many steps makes long-lead forecasts smoother
(blurrier), which is a property to expect in the maps here, not a bug.
