"""Wind quantities and area-weighted error metrics.

All `global_*` functions reduce over (lat, lon) and keep every other dimension.
"""
import numpy as np
import xarray

U10, V10 = "10m_u_component_of_wind", "10m_v_component_of_wind"


def wind_speed(u, v):
    return np.hypot(u, v)


def wind_direction(u, v):
    """Meteorological convention: degrees clockwise from north the wind blows FROM."""
    return np.degrees(np.arctan2(-u, -v)) % 360


def area_weights(lat: xarray.DataArray) -> xarray.DataArray:
    """Relative grid-cell area, mean 1. Pole rows cover only a half-width cap."""
    half = float(lat[1] - lat[0]) / 2
    top = np.sin(np.radians(np.minimum(lat + half, 90)))
    bottom = np.sin(np.radians(np.maximum(lat - half, -90)))
    w = top - bottom
    return w / w.mean()


def global_mean(x: xarray.DataArray) -> xarray.DataArray:
    return x.weighted(area_weights(x.lat)).mean(("lat", "lon"))


def wind_metrics(pred: xarray.Dataset, ref: xarray.Dataset) -> xarray.Dataset:
    """Error of 10 m wind per lead time. Units are m/s throughout."""
    du, dv = pred[U10] - ref[U10], pred[V10] - ref[V10]
    ds = wind_speed(pred[U10], pred[V10]) - wind_speed(ref[U10], ref[V10])
    return xarray.Dataset({
        "speed_mae": global_mean(abs(ds)),
        "speed_rmse": global_mean(ds**2) ** 0.5,
        "speed_bias": global_mean(ds),
        "vector_mae": global_mean(np.hypot(du, dv)),
        "vector_rmse": global_mean(du**2 + dv**2) ** 0.5,
        "u_rmse": global_mean(du**2) ** 0.5,
        "v_rmse": global_mean(dv**2) ** 0.5,
        # Every grid point counted equally: over-represents the poles. For comparison only.
        "speed_mae_unweighted": abs(ds).mean(("lat", "lon")),
    })
