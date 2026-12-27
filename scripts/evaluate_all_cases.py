"""Score every finished case and summarise over start dates.

    python scripts/evaluate_all_cases.py

Reads forecasts, reference and climatology; writes outputs/phase2/:
  scores/<case>.nc        every metric by model, lead and region (also for the Phase 1 date)
  cases.csv               global daily scores of each case
  summary.csv             mean, median, spread and confidence interval over cases
  comparison.csv          paired difference from each baseline
  error_maps.nc           mean wind error at each grid point
"""
import json

import numpy as np
import pandas as pd
import xarray

from evaluation import multi_case, regions, statistics, verification
from experiments import cases
from graphcast_engine import inputs as ginputs
from graphcast_engine import paths

DAYS = [1, 2, 3, 5, 7, 10]
SCORES = cases.PHASE2 / "scores"


def load_climatology() -> dict[str, xarray.DataArray]:
    names = {"10m_wind_speed": "10m_wind_speed_surface", **{v: f"{v}_surface" for v in cases.SURFACE},
             **{f"{v}_{level}": f"{v}_{level}" for v, level in cases.UPPER}}
    return {name: xarray.load_dataset(cases.CLIMATOLOGY / f"{file}.nc")[name] for name, file in names.items()}


def initial_state(case: str) -> xarray.Dataset:
    last = xarray.open_dataset(cases.INPUTS / f"{case}.nc").isel(batch=0, time=-1, drop=True)
    upper = {f"{v}_{level}": last[v].sel(level=level, drop=True) for v, level in cases.UPPER}
    return last[cases.SURFACE].assign(upper).load()


def phase1_case():
    """The Phase 1 forecast in Phase 2 form: scored the same way, never averaged in."""
    era5 = ginputs.open_era5(paths.ERA5)

    def flat(ds):
        upper = {f"{v}_{level}": ds[v].sel(level=level, drop=True) for v, level in cases.UPPER}
        return ds[cases.SURFACE].drop_vars("level", errors="ignore").assign(upper).load()

    forecast = flat(xarray.open_zarr(paths.FORECAST))
    fields = [*cases.SURFACE, *dict(cases.UPPER)]
    reference = flat(verification.reference_for(forecast, era5, fields)).assign_coords(valid_time=forecast.valid_time)
    initial = flat(era5[fields].isel(batch=0, time=ginputs.NUM_INPUT_FRAMES - 1, drop=True))
    return forecast, reference, initial


def finished(manifest: dict) -> list[dict]:
    """Cases with a complete forecast and its reference, in manifest order."""
    return [c for c in manifest["cases"] if (cases.FORECASTS / f"{c['id']}.json").exists()
            and (cases.REFERENCE / f"{c['id']}.nc").exists()]


def save_scores(case: str, s: xarray.Dataset) -> None:
    s.to_netcdf(SCORES / f"{case}.nc", encoding={v: {"zlib": True} for v in s})


def main():
    manifest = cases.load()
    done = finished(manifest)
    if not done:
        raise SystemExit("no finished case yet: run scripts/run_multi_case.py and scripts/fetch_verification.py")
    clim, w = load_climatology(), regions.weights()
    SCORES.mkdir(parents=True, exist_ok=True)

    if paths.FORECAST_META.exists():
        save_scores(cases.case_id(pd.Timestamp(cases.REFERENCE_CASE)), multi_case.score(*phase1_case(), clim, w))
        print("scored the Phase 1 date", flush=True)

    scores, maps = [], None
    for c in done:
        record = json.loads((cases.FORECASTS / f"{c['id']}.json").read_text())
        if record["manifest_sha256"] != manifest["sha256"] or record["steps"] != manifest["steps"]:
            raise ValueError(f"{c['id']} was made for a different experiment")
        forecast = xarray.load_dataset(cases.FORECASTS / f"{c['id']}.zarr", engine="zarr")
        reference = xarray.load_dataset(cases.REFERENCE / f"{c['id']}.nc")
        initial = initial_state(c["id"])
        s = multi_case.score(forecast, reference, initial, clim, w)
        save_scores(c["id"], s)
        scores.append(s)

        # Squared vector error and speed error at each point, summed over cases for the maps.
        u, v = multi_case.WIND10
        at = [4 * d - 1 for d in DAYS]
        f, o = (np.stack([ds[u].values[at], ds[v].values[at]]) for ds in (forecast, reference))
        start = np.stack([initial[u].values, initial[v].values])[:, None]
        part = np.stack([((f - o) ** 2).sum(0), ((start - o) ** 2).sum(0), np.hypot(*f) - np.hypot(*o)])
        maps = part.astype("f8") if maps is None else maps + part
        print("scored", c["id"], flush=True)

    n = len(done)
    coords = {"day": DAYS, "lat": forecast.lat, "lon": forecast.lon}
    xarray.Dataset({
        "graphcast_vector_rmse": (("day", "lat", "lon"), np.sqrt(maps[0] / n).astype("f4")),
        "persistence_vector_rmse": (("day", "lat", "lon"), np.sqrt(maps[1] / n).astype("f4")),
        "graphcast_speed_bias": (("day", "lat", "lon"), (maps[2] / n).astype("f4")),
    }, coords, {"cases": n}).to_netcdf(cases.PHASE2 / "error_maps.nc")

    everything = xarray.concat(scores, dim=pd.Index([c["id"] for c in done], name="case"))
    table = everything.to_dataframe().stack().rename("value").reset_index()
    table = table.rename(columns={"level_4": "metric"}).dropna()
    is_daily = table.lead_hours.isin([6, *(24 * d for d in range(1, 11))])
    table = table[is_daily | (table.region == "global")]  # six-hourly curves are kept for the globe only
    daily = table[is_daily]
    (daily[daily.region == "global"].drop(columns="region")
     .pivot(index=["case", "lead_hours", "model"], columns="metric", values="value")
     .to_csv(cases.PHASE2 / "cases.csv", float_format="%.5g"))

    keys = ["metric", "region", "model", "lead_hours"]
    rows = [dict(zip(keys, k), **statistics.summary(g.value.to_numpy())) for k, g in table.groupby(keys)]
    pd.DataFrame(rows).to_csv(cases.PHASE2 / "summary.csv", index=False, float_format="%.5g")

    wide = table[table.metric.str.endswith(("mae", "rmse"))].pivot(
        index=["metric", "region", "lead_hours", "case"], columns="model", values="value")
    rows = [dict(zip(["metric", "region", "lead_hours"], k), baseline=b,
                 **statistics.compare(g["graphcast"].to_numpy(), g[b].to_numpy()))
            for k, g in wide.groupby(level=[0, 1, 2]) for b in ("persistence", "climatology")]
    pd.DataFrame(rows).to_csv(cases.PHASE2 / "comparison.csv", index=False, float_format="%.5g")
    print(f"{n} of {len(manifest['cases'])} cases scored")


if __name__ == "__main__":
    main()
