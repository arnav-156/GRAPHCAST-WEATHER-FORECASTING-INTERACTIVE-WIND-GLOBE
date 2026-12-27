"""Error of interpolating the climatology between every 10th day, measured on days not used.

Downloads a few held-out days. Writes outputs/phase2/climatology_check.json.
"""
import json

import numpy as np
import pandas as pd
import xarray

from era5_archive import weatherbench
from evaluation import climatology, metrics
from experiments import cases

HELD_OUT = [6, 96, 186, 276]  # half way between stored days, where the error is largest; one per season
VARIABLES = [("10m_wind_speed", None), ("2m_temperature", None), ("geopotential", 500)]


def main():
    true = weatherbench.climatology(VARIABLES, HELD_OUT)
    result = {}
    for v, level in VARIABLES:
        name = f"{v}_{level}" if level else v
        nodes = xarray.load_dataset(cases.CLIMATOLOGY / f"{v}_{level or 'surface'}.nc")[name]
        times = [pd.Timestamp("2021-01-01") + pd.Timedelta(days=d - 1, hours=int(h)) for d in HELD_OUT for h in nodes.hour.values]
        got = climatology.at(nodes, times)
        want = true[name].transpose("dayofyear", "hour", "lat", "lon").values.reshape(got.shape)
        error = xarray.DataArray(got - want, dims=("time", "lat", "lon"), coords={"lat": nodes.lat})
        result[name] = {"rms_error": float(np.sqrt(metrics.global_mean(error**2).mean())), "largest": float(np.abs(error).max())}
    (cases.PHASE2 / "climatology_check.json").write_text(json.dumps({"held_out_days": HELD_OUT, **result}, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
