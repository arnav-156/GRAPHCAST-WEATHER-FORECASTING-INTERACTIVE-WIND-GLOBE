"""Recompute the main scores from the saved files without using any of the project's scoring code.

    python scripts/audit_results.py

Fails if a case is missing, a time is wrong, an input file holds more than the two allowed
frames, or a score in outputs/phase2/cases.csv differs by more than rounding.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

ROOT = Path(__file__).resolve().parents[1]
U, V = "10m_u_component_of_wind", "10m_v_component_of_wind"
RAW, FORECASTS = ROOT / "data/raw/phase2", ROOT / "outputs/forecasts/phase2"

edges = np.sin(np.radians(np.clip(np.arange(-90.5, 91), -90, 90)))
WEIGHT = (np.diff(edges) / 2)[:, None] / 360
CLIM = {k: xr.load_dataset(RAW / f"climatology/{k}_surface.nc")[k].transpose("hour", "dayofyear", "lat", "lon") for k in (U, V)}


def normal(name, t):
    a, days = CLIM[name].sel(hour=t.hour).values, CLIM[name].dayofyear.values
    i = np.searchsorted(days, t.dayofyear, "right") - 1
    j = (i + 1) % len(days)
    f = (t.dayofyear - days[i]) / ((days[j] - days[i]) % 366)
    return a[i] * (1 - f) + a[j] * f


def main():
    cases = json.loads((ROOT / "outputs/phase2/manifest.json").read_text())["cases"]
    assert len({c["id"] for c in cases}) == len(cases)
    rows, records = [], []
    for c in cases:
        init = pd.Timestamp(c["init"])
        fc = xr.open_dataset(FORECASTS / f"{c['id']}.zarr", engine="zarr")
        obs = xr.open_dataset(RAW / f"reference/{c['id']}.nc")
        start = xr.open_dataset(RAW / f"inputs/{c['id']}.nc")
        records.append(json.loads((FORECASTS / f"{c['id']}.json").read_text()))
        times = pd.date_range(init + pd.Timedelta("6h"), periods=40, freq="6h")
        assert start.sizes["time"] == 2 and pd.Timestamp(records[-1]["initialization_time"]) == init
        assert (fc.valid_time.values == times.values).all() and (obs.valid_time.values == times.values).all()
        for day in (1, 3, 5, 7, 10):
            k = 4 * day - 1
            o = [obs[x][k].values for x in (U, V)]
            for model, p in {"graphcast": [fc[x][k].values for x in (U, V)],
                             "persistence": [start[x].isel(batch=0, time=1).values for x in (U, V)],
                             "climatology": [normal(x, times[k]) for x in (U, V)]}.items():
                rmse = np.sqrt((WEIGHT * ((p[0] - o[0]) ** 2 + (p[1] - o[1]) ** 2)).sum())
                mae = (WEIGHT * abs(np.hypot(*p) - np.hypot(*o))).sum()
                # Climatology of speed has its own average, so only its vector score is comparable here.
                rows.append((c["id"], 24 * day, model, rmse, np.nan if model == "climatology" else mae))
    mine = pd.DataFrame(rows, columns=["case", "lead_hours", "model", "wind10m_vector_rmse", "wind10m_speed_mae"])
    key = ["case", "lead_hours", "model"]
    saved = pd.read_csv(ROOT / "outputs/phase2/cases.csv").set_index(key)
    mine = mine.set_index(key)
    for metric in mine:
        worst = (mine[metric] - saved.loc[mine.index, metric]).abs().max()
        print(f"{metric}: largest difference from cases.csv {worst:.1e} m/s")
        assert worst < 1e-3
    for k in ("checkpoint_md5_base64", "model_config", "manifest_sha256", "jax_version", "steps"):
        assert len({str(r[k]) for r in records}) == 1, k
    assert len({r["inputs_sha256"] for r in records}) == len(cases)
    print(f"{len(cases)} cases: same checkpoint and settings, different inputs, correct times")


if __name__ == "__main__":
    main()
