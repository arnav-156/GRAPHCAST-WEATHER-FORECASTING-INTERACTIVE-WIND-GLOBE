"""Climatology baseline: the 1990-2017 average for this hour and day of the year.

The reference period ends before the first start date (2018), so no verification
data enters it. WeatherBench 2 smooths it over neighbouring days; we store every
10th day and interpolate linearly between them, wrapping from December to January.
"""
import numpy as np
import pandas as pd
import xarray

DAYS_IN_CYCLE = 366  # day 366 exists; in ordinary years 31 December is day 365


def at(clim: xarray.DataArray, times) -> np.ndarray:
    """`clim` is (hour, dayofyear, lat, lon); returns (time, lat, lon) at `times`."""
    times = pd.DatetimeIndex(times)
    nodes = clim.dayofyear.values
    hours = np.searchsorted(clim.hour.values, times.hour)
    if not (clim.hour.values[hours] == times.hour).all():
        raise ValueError("climatology exists only for 00, 06, 12 and 18 UTC")
    right = np.searchsorted(nodes, times.dayofyear, side="right")
    left = right - 1
    following = np.where(right < len(nodes), nodes[right % len(nodes)], nodes[0] + DAYS_IN_CYCLE)
    weight = ((times.dayofyear - nodes[left]) / (following - nodes[left])).to_numpy("f4")[:, None, None]
    values = clim.values
    return values[hours, left] * (1 - weight) + values[hours, right % len(nodes)] * weight
