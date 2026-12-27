"""Score one start date: GraphCast, persistence and climatology against ERA5.

Everything is computed per region and lead time. ACC is the anomaly correlation:
the correlation between forecast and observed departures from climatology, area
weighted and, as in WeatherBench 2, without removing the regional mean anomaly.
"""
import numpy as np
import xarray

from evaluation import climatology, regions

MODELS = ["graphcast", "persistence", "climatology"]
WIND10 = ("10m_u_component_of_wind", "10m_v_component_of_wind")
WIND850 = ("u_component_of_wind_850", "v_component_of_wind_850")
SCALARS = {  # name: (field, factor to the reported unit, unit)
    "t2m": ("2m_temperature", 1, "K"),
    "mslp": ("mean_sea_level_pressure", 0.01, "hPa"),
    "z500": ("geopotential_500", 1 / 9.80665, "m"),
    "t850": ("temperature_850", 1, "K"),
}


def _acc(f, o, w):
    """f, o: lists of anomaly components (one for a scalar, two for a vector)."""
    cross = regions.mean(sum(a * b for a, b in zip(f, o)), w)
    ff, oo = (regions.mean(sum(a * a for a in x), w) for x in (f, o))
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(ff > 0, cross / np.sqrt(ff * oo), np.nan)  # climatology has no anomaly


def _scalar(pred, obs, clim, w):
    d = pred - obs
    return {"mae": regions.mean(np.abs(d), w), "rmse": np.sqrt(regions.mean(d**2, w)),
            "bias": regions.mean(d, w), "acc": _acc([pred - clim], [obs - clim], w)}


def _vector(pred, obs, clim, w):
    squared = sum((p - o) ** 2 for p, o in zip(pred, obs))
    return {"vector_mae": regions.mean(np.sqrt(squared), w), "vector_rmse": np.sqrt(regions.mean(squared, w)),
            "vector_acc": _acc([p - c for p, c in zip(pred, clim)], [o - c for o, c in zip(obs, clim)], w)}


def score(forecast: xarray.Dataset, reference: xarray.Dataset, initial: xarray.Dataset,
          clim: dict[str, xarray.DataArray], w: xarray.DataArray) -> xarray.Dataset:
    """Dataset over (model, lead_hours, region), named like `wind10m_speed_mae` or `z500_acc`.

    `initial` holds the last observed state, used by persistence. Fields that ERA5
    was stored for only every 12 hours are NaN at the leads in between.
    """
    if not np.array_equal(forecast.valid_time.values, reference.valid_time.values):
        raise ValueError("forecast and reference valid times differ")
    lead = (forecast.time.values / np.timedelta64(1, "h")).astype(int)
    scores: dict[str, np.ndarray] = {}

    def on(field):
        """Indices into the 40 leads for which the reference has this field."""
        dim = reference[field].dims[0]
        return np.flatnonzero(np.isin(forecast.time.values, reference[dim].values))

    def predictions(field, index, climatology_field=None):
        """Each model's field at the given leads."""
        c = climatology.at(clim[climatology_field or field], forecast.valid_time.values[index])
        start = np.broadcast_to(initial[field].values, c.shape)
        return {"graphcast": forecast[field].values[index], "persistence": start, "climatology": c}

    def store(prefix, model, index, values):
        for metric, v in values.items():
            full = scores.setdefault(f"{prefix}_{metric}", np.full((len(MODELS), len(lead), len(w)), np.nan, "f4"))
            full[MODELS.index(model), index] = v

    for name, (field, factor, _) in SCALARS.items():
        index = on(field)
        preds, obs = predictions(field, index), reference[field].values
        for model, p in preds.items():
            store(name, model, index, _scalar(p * factor, obs * factor, preds["climatology"] * factor, w))

    for name, pair in (("wind10m", WIND10), ("wind850", WIND850)):
        index = on(pair[0])
        parts, obs = [predictions(f, index) for f in pair], [reference[f].values for f in pair]
        for model in MODELS:
            store(name, model, index, _vector([p[model] for p in parts], obs, [p["climatology"] for p in parts], w))
        if name == "wind10m":
            # The average speed is not the speed of the average wind, so speed has its own climatology.
            speed_clim = climatology.at(clim["10m_wind_speed"], forecast.valid_time.values[index])
            for model in MODELS:
                speed = speed_clim if model == "climatology" else np.hypot(*(p[model] for p in parts))
                store("wind10m_speed", model, index, _scalar(speed, np.hypot(*obs), speed_clim, w))

    return xarray.Dataset({k: (("model", "lead_hours", "region"), v) for k, v in scores.items()},
                          coords={"model": MODELS, "lead_hours": lead, "region": w.region.values})
