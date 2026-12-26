"""Runs the real network. Slow on CPU."""
import jax
import numpy as np
import pytest
from graphcast import rollout

from evaluation import metrics
from evaluation.metrics import U10, V10
from graphcast_engine import inputs as ginputs
from graphcast_engine import model, paths

pytestmark = [pytest.mark.assets, pytest.mark.slow,
              pytest.mark.skipif(not (paths.ERA5.exists() and paths.PARAMS.exists()), reason="assets not downloaded")]


def test_two_step_rollout_is_finite_accurate_and_repeatable():
    ckpt = model.load_checkpoint()
    era5 = ginputs.open_era5(paths.ERA5)
    x, template, forcings = ginputs.prepare(era5, ckpt.task_config, 2)
    fn = model.build_predictor_fn(ckpt, model.load_stats())

    def run():
        return rollout.chunked_prediction(fn, jax.random.PRNGKey(0), x, template, forcings)

    out = run()
    assert set(out.data_vars) == set(ckpt.task_config.target_variables)
    assert out.sizes["time"] == 2 and out.level.values.tolist() == list(ckpt.task_config.pressure_levels)
    assert all(np.isfinite(out[v].values).all() for v in out)

    ref = era5[[U10, V10]].isel(time=slice(2, 4)).load().assign_coords(time=out.time)
    errors = metrics.wind_metrics(out, ref).isel(batch=0).speed_mae.values
    persistence = era5[[U10, V10]].isel(time=[1, 1]).load().assign_coords(time=out.time)
    assert (errors < metrics.wind_metrics(persistence, ref).isel(batch=0).speed_mae.values).all()

    again = run()
    for v in out:
        np.testing.assert_array_equal(out[v].values, again[v].values)

    # The saved 10-day run must start with these same numbers.
    if paths.FORECAST_META.exists():
        import xarray
        saved = xarray.open_zarr(paths.FORECAST).isel(time=slice(0, 2))
        for v in (U10, V10):
            fresh = out[v].isel(batch=0).transpose(*saved[v].dims)
            np.testing.assert_allclose(saved[v].values, fresh.values, atol=1e-4)
