"""Load the official GraphCast checkpoint and build its jitted forward function.

Mirrors `graphcast_demo.ipynb` at google-deepmind/graphcast v0.1.1.
"""
import functools

import haiku as hk
import jax
import xarray
from graphcast import autoregressive, casting, checkpoint, graphcast, normalization

from graphcast_engine import paths


def load_checkpoint(path=paths.PARAMS) -> graphcast.CheckPoint:
    with open(path, "rb") as f:
        return checkpoint.load(f, graphcast.CheckPoint)


def load_stats(directory=paths.STATS) -> dict[str, xarray.Dataset]:
    return {name: xarray.load_dataset(directory / f"{name}.nc")
            for name in ("mean_by_level", "stddev_by_level", "diffs_stddev_by_level")}


def build_predictor_fn(ckpt: graphcast.CheckPoint, stats: dict[str, xarray.Dataset]):
    """Returns fn(rng, inputs, targets_template, forcings) -> predictions."""

    @hk.transform_with_state
    def run_forward(inputs, targets_template, forcings):
        predictor = graphcast.GraphCast(ckpt.model_config, ckpt.task_config)
        predictor = casting.Bfloat16Cast(predictor)
        # Outside the bfloat16 cast, so normalization and residual addition stay float32.
        predictor = normalization.InputsAndResiduals(predictor, **stats)
        predictor = autoregressive.Predictor(predictor)
        return predictor(inputs, targets_template=targets_template, forcings=forcings)

    apply = jax.jit(run_forward.apply)
    params = jax.device_put(ckpt.params)

    @functools.wraps(run_forward.apply)
    def predictor_fn(rng, inputs, targets_template, forcings):
        predictions, _ = apply(params, {}, rng, inputs, targets_template, forcings)
        return predictions

    return predictor_fn
