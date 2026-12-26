"""Pair forecasts with the ERA5 state at the same valid time.

This is the only place future ERA5 values are read. Nothing here is imported by
the forecasting code.
"""
import numpy as np
import xarray

from graphcast_engine.inputs import NUM_INPUT_FRAMES, init_time


def reference_for(forecast: xarray.Dataset, era5: xarray.Dataset, variables) -> xarray.Dataset:
    """ERA5 `variables` at the forecast's valid times, on the forecast's lead-time axis."""
    ref = era5[list(variables)].isel(batch=0).assign_coords(
        time=era5.datetime.values[0]).drop_vars("datetime", errors="ignore")
    ref = ref.sel(time=forecast.valid_time.values)  # KeyError if any valid time is absent
    if not (np.array_equal(ref.lat, forecast.lat) and np.array_equal(ref.lon, forecast.lon)):
        raise ValueError("forecast and ERA5 grids differ")
    return ref.assign_coords(time=forecast.time.values).load()


def persistence_for(forecast: xarray.Dataset, era5: xarray.Dataset, variables) -> xarray.Dataset:
    """Baseline: the state at initialization, held constant for every lead time."""
    last = era5[list(variables)].isel(batch=0, time=NUM_INPUT_FRAMES - 1, drop=True)
    last = last.drop_vars("datetime", errors="ignore").load()
    return last.expand_dims(time=forecast.time.values)


def check_alignment(forecast: xarray.Dataset, era5: xarray.Dataset) -> None:
    """valid time must equal initialization + lead time, for every step."""
    expected = np.datetime64(init_time(era5)) + forecast.time.values
    if not np.array_equal(forecast.valid_time.values, expected):
        raise ValueError("forecast valid times are not initialization + lead time")
