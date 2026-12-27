"""Serves saved forecasts, their ERA5 reference, the multi-case scores and the built frontend.

    python -m uvicorn api.main:app --port 8000

`case` selects a start date; without it every endpoint answers for the Phase 1 forecast.
"""
import functools
import json
import threading
import typing

import numpy as np
import pandas as pd
import xarray
from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles

from evaluation import verification
from evaluation.metrics import U10, V10
from experiments import cases
from graphcast_engine import inputs as ginputs
from graphcast_engine import paths

WIND_SCALE = 0.01  # m/s per int16 count: +-327 m/s range, 0.005 m/s max rounding error
WIND = [U10, V10]
PHASE1 = cases.case_id(pd.Timestamp(cases.REFERENCE_CASE))
SUMMARY_COLUMNS = ["region", "model", "lead_hours", "n", "mean", "median", "std", "q25", "q75", "ci_low", "ci_high"]

app = FastAPI(title="GraphCast wind globe")
app.add_middleware(GZipMiddleware, minimum_size=1024, compresslevel=1)


def catalogue() -> list[dict]:
    """Every start date with its state. Only `ready` ones have a forecast that can be shown."""
    planned = [{"id": PHASE1, "init": f"{cases.REFERENCE_CASE}:00:00", "season": "DJF", "role": "phase1"}]
    if cases.MANIFEST.exists():
        planned += [{k: c[k] for k in ("id", "init", "season", "role")} for c in cases.load()["cases"]]
    for c in planned:
        record = paths.FORECAST_META if c["id"] == PHASE1 else cases.FORECASTS / f"{c['id']}.json"
        scored = c["id"] == PHASE1 or (cases.PHASE2 / f"scores/{c['id']}.nc").exists()
        c["ready"] = record.exists() and scored and (
            c["id"] == PHASE1 or (cases.REFERENCE / f"{c['id']}.nc").exists())
        if c["ready"]:
            c["device"] = json.loads(record.read_text())["device"]["kind"]
    return planned


_load_lock = threading.Lock()


def load(case: str | None) -> tuple[dict, dict[str, bytes]]:
    """Metadata and wind of one case, read once and kept for a few cases.

    A page load sends several requests at once, HDF5 is not thread-safe, and
    functools.lru_cache does not lock: without the lock the server crashes.
    """
    with _load_lock:
        return _load(case or PHASE1)


@functools.lru_cache(maxsize=4)
def _load(case: str) -> tuple[dict, dict[str, bytes]]:
    if case == PHASE1:
        if not paths.FORECAST_META.exists():
            raise HTTPException(503, "No forecast saved yet. Run scripts/run_forecast.py")
        with xarray.open_zarr(paths.FORECAST) as forecast, ginputs.open_era5(paths.ERA5) as era5:
            analysis = verification.persistence_for(forecast, era5, WIND).isel(time=[0])
            reference = verification.reference_for(forecast, era5, WIND)
            record, source = paths.FORECAST_META, "DeepMind ERA5 sample"
            return pack(case, record, source, analysis, forecast[WIND].load().assign_coords(valid_time=forecast.valid_time), reference)
    if case not in {c["id"] for c in catalogue() if c["ready"]}:  # also keeps odd names away from the file system
        raise HTTPException(404, f"No finished forecast for case {case!r}")
    with (xarray.open_zarr(cases.FORECASTS / f"{case}.zarr") as forecast,
          xarray.open_dataset(cases.REFERENCE / f"{case}.nc") as reference,
          xarray.open_dataset(cases.INPUTS / f"{case}.nc") as first):
        analysis = first[WIND].isel(batch=0, time=[-1])
        return pack(case, cases.FORECASTS / f"{case}.json", "WeatherBench 2 ERA5", analysis, forecast, reference)


def pack(case, record, source, analysis, forecast, reference) -> tuple[dict, dict[str, bytes]]:
    metadata = json.loads(record.read_text())
    init = pd.Timestamp(metadata["initialization_time"])
    metadata |= {
        "case": case, "data_source": source, "historical": True,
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


@app.get("/api/cases")
def list_cases():
    return catalogue()


@app.get("/api/forecast")
def forecast_metadata(case: str | None = None):
    return load(case)[0]


@app.get("/api/wind/{source}")
def wind(source: typing.Literal["forecast", "era5"], case: str | None = None):
    """int16 little-endian [frame, (u, v), lat -90..90, lon 0..359].

    Frame 0 is the ERA5 analysis GraphCast was initialized from; the rest are
    6-hourly forecast (or reference) frames.
    """
    return Response(load(case)[1][source], media_type="application/octet-stream")


@app.get("/api/metrics")
def wind_metrics(case: str | None = None):
    if case is None or (case == PHASE1 and not (cases.PHASE2 / f"scores/{case}.nc").exists()):
        path = paths.METRICS / "wind_metrics.json"
        if not path.exists():
            raise HTTPException(503, "No metrics yet. Run scripts/evaluate_forecast.py")
        return json.loads(path.read_text())
    if case not in {c["id"] for c in catalogue() if c["ready"]} or not (path := cases.PHASE2 / f"scores/{case}.nc").exists():
        raise HTTPException(404, f"No scores for case {case!r}")
    with _load_lock:
        s = xarray.load_dataset(path).sel(region="global")
    columns = {}
    for model, prefix in (("graphcast", ""), ("persistence", "persistence_"), ("climatology", "climatology_")):
        for metric in ("speed_mae", "speed_rmse"):
            columns[prefix + metric] = np.round(s[f"wind10m_{metric}"].sel(model=model).values.astype("f8"), 4)
    return [{"lead_hours": int(h), **{k: float(v[i]) for k, v in columns.items()}} for i, h in enumerate(s.lead_hours.values)]


@app.get("/api/analysis/{metric}")
def analysis(metric: str):
    """Results over all scored start dates for one metric, e.g. `wind10m_speed_mae`."""
    summary, comparison, per_case = _tables()
    chosen = summary[summary.metric == metric]
    if chosen.empty:
        raise HTTPException(404, f"Unknown metric {metric!r}")
    seasons = {c["id"]: c["season"] for c in cases.load()["cases"]}
    values = per_case[["case", "lead_hours", "model", metric]].dropna().rename(columns={metric: "value"})
    return {
        "metrics": sorted(summary.metric.unique()),
        "n": int(chosen.n.max()), "planned": len(seasons),
        "summary": records(chosen[SUMMARY_COLUMNS]),
        "comparison": records(comparison[comparison.metric == metric].drop(columns="metric")),
        "cases": records(values.assign(season=values.case.map(seasons))),
    }


def _tables():
    files = [cases.PHASE2 / f"{name}.csv" for name in ("summary", "comparison", "cases")]
    if not all(f.exists() for f in files):
        raise HTTPException(503, "No multi-case results yet. Run scripts/evaluate_all_cases.py")
    return _read_tables(*((f, f.stat().st_mtime_ns) for f in files))  # re-read when the evaluation is re-run


@functools.lru_cache(maxsize=1)
def _read_tables(*files):
    return [pd.read_csv(f) for f, _ in files]


def records(table: pd.DataFrame) -> list[dict]:
    return json.loads(table.to_json(orient="records"))  # NaN becomes null


@app.get("/api/error-map/{day}")
def error_map(day: int):
    """Average 10 m wind error over the scored cases: float32 [graphcast, persistence][lat][lon]."""
    path = cases.PHASE2 / "error_maps.nc"
    if not path.exists():
        raise HTTPException(503, "No multi-case results yet. Run scripts/evaluate_all_cases.py")
    with _load_lock:
        maps = xarray.load_dataset(path)
    if day not in maps.day:
        raise HTTPException(404, f"day must be one of {maps.day.values.tolist()}")
    both = np.stack([maps[f"{m}_vector_rmse"].sel(day=day).values for m in ("graphcast", "persistence")])
    return Response(both.astype("<f4").tobytes(), media_type="application/octet-stream")


if (dist := paths.ROOT / "frontend/dist").exists():
    app.mount("/", StaticFiles(directory=dist, html=True))
