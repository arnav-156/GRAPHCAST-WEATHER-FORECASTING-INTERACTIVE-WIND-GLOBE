"""Turn the ERA5 sample into GraphCast inputs without exposing the future.

GraphCast needs two consecutive states (t-6h, t). Everything after t is the
verification period: its weather variables are replaced by NaN *before* the
official extraction code runs, so a leak could only ever surface as a NaN
forecast, never as a suspiciously good one.
"""
import dataclasses

import numpy as np
import pandas as pd
import xarray
from graphcast import data_utils, graphcast

STEP = pd.Timedelta("6h")
NUM_INPUT_FRAMES = 2


def open_era5(path) -> xarray.Dataset:
    """Opens the sample lazily, one time step per chunk."""
    return xarray.open_dataset(path, chunks={"time": 1})


def init_time(era5: xarray.Dataset) -> pd.Timestamp:
    """Forecast reference time: the last frame the model is allowed to see."""
    return pd.Timestamp(era5.datetime.values[0, NUM_INPUT_FRAMES - 1])


def validate(era5: xarray.Dataset, task: graphcast.TaskConfig) -> None:
    """Fails loudly if the file is not what GraphCast expects."""
    if missing := set(task.pressure_levels) - set(era5.level.values.tolist()):
        raise ValueError(f"missing pressure levels: {sorted(missing)}")
    # Forcings may be absent: data_utils derives the calendar and solar ones.
    required = set(task.input_variables) | set(task.target_variables)
    if missing := required - set(task.forcing_variables) - set(era5.data_vars):
        raise ValueError(f"missing variables: {sorted(missing)}")
    for coord in (era5.lat, era5.lon):
        if not (np.diff(coord.values) > 0).all():
            raise ValueError(f"{coord.name} must be ascending")
    if not (np.diff(era5.datetime.values[0]) == STEP.to_timedelta64()).all():
        raise ValueError("datetime must be contiguous in 6-hour steps")


def prepare(era5: xarray.Dataset, task: graphcast.TaskConfig, steps: int):
    """Returns (inputs, all-NaN targets template, forcings) for `steps` 6h steps."""
    validate(era5, task)
    available = era5.sizes["time"] - NUM_INPUT_FRAMES
    if not 1 <= steps <= available:
        raise ValueError(f"steps must be in 1..{available}, got {steps}")

    window = era5.isel(time=slice(0, NUM_INPUT_FRAMES + steps))
    observed = xarray.DataArray(np.arange(window.sizes["time"]) < NUM_INPUT_FRAMES, dims="time")
    window = window.assign({v: window[v].where(observed) for v in task.target_variables})

    inputs, targets, forcings = data_utils.extract_inputs_targets_forcings(
        window, target_lead_times=slice("6h", f"{6 * steps}h"), **dataclasses.asdict(task))
    inputs, forcings = inputs.compute(), forcings.compute()

    if nan_vars := [v for v in inputs if bool(inputs[v].isnull().any())]:
        raise ValueError(f"NaN in model inputs: {nan_vars}")
    if nan_vars := [v for v in forcings if bool(forcings[v].isnull().any())]:
        raise ValueError(f"NaN in forcings: {nan_vars}")
    return inputs, targets, forcings
