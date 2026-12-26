"""Serves the saved forecast, its ERA5 reference, and the built frontend.

    python -m uvicorn api.main:app --port 8000
"""
import functools
import json
import threading
import typing

import numpy as np
import xarray
from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles

from evaluation import verification
from evaluation.metrics import U10, V10
from graphcast_engine import inputs as ginputs
from graphcast_engine import paths

WIND_SCALE = 0.01  # m/s per int16 count: +-327 m/s range, 0.005 m/s max rounding error

app = FastAPI(title="GraphCast wind globe")
app.add_middleware(GZipMiddleware, minimum_size=1024, compresslevel=1)


_load_lock = threading.Lock()


def load():
    """Everything the page needs, read once.

    A page load sends several requests at once, HDF5 is not thread-safe, and
    functools.cache does not lock: without the lock the server crashes.
    """
    with _load_lock:
        return _load()


@functools.cache
def _load() -> tuple[dict, dict[str, bytes]]:
    if not paths.FORECAST_META.exists():
        raise HTTPException(503, "No forecast saved yet. Run scripts/run_forecast.py")
    with xarray.open_zarr(paths.FORECAST) as forecast, ginputs.open_era5(paths.ERA5) as era5:
        init = ginputs.init_time(era5)
        analysis = verification.persistence_for(forecast, era5, [U10, V10]).isel(time=[0])
        reference = verification.reference_for(forecast, era5, [U10, V10])
        metadata = {
            **json.loads(paths.FORECAST_META.read_text()),
            "historical": True,
            "valid_times": [f"{init.isoformat()}Z"] + [f"{np.datetime_as_string(t, 's')}Z" for t in forecast.valid_time.values],
            "grid": {"nlat": forecast.sizes["lat"], "nlon": forecast.sizes["lon"],
                     "lat0": float(forecast.lat[0]), "lon0": float(forecast.lon[0]),
                     "dlat": float(forecast.lat[1] - forecast.lat[0]), "dlon": float(forecast.lon[1] - forecast.lon[0])},
            "wind_scale": WIND_SCALE,
        }
        return metadata, {"forecast": encode(analysis, forecast), "era5": encode(analysis, reference)}


def encode(*parts: xarray.Dataset) -> bytes:
    frames = [np.stack([ds[U10].values, ds[V10].values], axis=1) for ds in parts]
    return np.rint(np.concatenate(frames) / WIND_SCALE).astype("<i2").tobytes()


@app.get("/api/forecast")
def forecast_metadata():
    return load()[0]


@app.get("/api/wind/{source}")
def wind(source: typing.Literal["forecast", "era5"]):
    """int16 little-endian [frame, (u, v), lat -90..90, lon 0..359].

    Frame 0 is the ERA5 analysis GraphCast was initialized from; the rest are
    6-hourly forecast (or reference) frames.
    """
    return Response(load()[1][source], media_type="application/octet-stream")


@app.get("/api/metrics")
def wind_metrics():
    path = paths.METRICS / "wind_metrics.json"
    if not path.exists():
        raise HTTPException(503, "No metrics yet. Run scripts/evaluate_forecast.py")
    return json.loads(path.read_text())


if (dist := paths.ROOT / "frontend/dist").exists():
    app.mount("/", StaticFiles(directory=dist, html=True))
