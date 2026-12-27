"""Roll GraphCast forward and stream every step to disk. Used by both phases."""
import dataclasses
import json
import os
import platform
import shutil
import time

import jax
import numpy as np
import psutil
from graphcast import rollout

from graphcast_engine import inputs as ginputs
from graphcast_engine import paths

# Without fixed units xarray picks "days" from the first step, then appends hours into it.
TIME_ENCODING = {"time": {"units": "hours", "dtype": "int64"},
                 "valid_time": {"units": "hours since 1970-01-01", "dtype": "int64"}}


def run(predictor_fn, ckpt, era5, steps, out, keep=lambda step: step) -> dict:
    """Forecasts `steps` 6-hour steps into `out` (.zarr) and returns metadata.

    `keep` picks what is stored of each step; every predicted value is checked first.
    `out` appears only when the forecast is complete.
    """
    init = ginputs.init_time(era5)
    device = jax.devices()[0]
    print(f"init {init}  steps {steps}  device {device.platform}:{device.device_kind}", flush=True)
    x, template, forcings = ginputs.prepare(era5, ckpt.task_config, steps)

    partial = out.with_suffix(".partial.zarr")
    shutil.rmtree(partial, ignore_errors=True)
    partial.parent.mkdir(parents=True, exist_ok=True)

    seconds, writing, peak_rss = [], 0, 0
    process = psutil.Process()
    chunks = rollout.chunked_prediction_generator(
        predictor_fn, rng=jax.random.PRNGKey(0), inputs=x,
        targets_template=template, forcings=forcings)
    for i in range(steps):
        start = time.perf_counter()
        step = jax.device_get(next(chunks))
        seconds.append(time.perf_counter() - start)
        peak_rss = max(peak_rss, getattr(process.memory_info(), "peak_wset", process.memory_info().rss))
        if bad := [v for v in step if not np.isfinite(step[v].values).all()]:
            raise SystemExit(f"step {i + 1}: non-finite values in {bad}; nothing saved")
        start = time.perf_counter()
        step = keep(step.squeeze("batch", drop=True))
        step = step.assign_coords(valid_time=("time", (init + step.time.to_index()).values))
        step.to_zarr(partial, **({"append_dim": "time"} if i else {"mode": "w", "encoding": TIME_ENCODING}))
        writing += time.perf_counter() - start
        print(f"step {i + 1:2d}/{steps}  +{6 * (i + 1):3d}h  {seconds[-1]:6.1f}s", flush=True)

    shutil.rmtree(out, ignore_errors=True)
    partial.rename(out)
    manifest = json.loads((paths.ROOT / "data/metadata/manifest.json").read_text())
    return {
        "model": "GraphCast small (1 degree, 13 levels, ERA5 1979-2015)",
        "checkpoint_md5_base64": next(r["md5_base64"] for r in manifest if r["file"].endswith("params.npz")),
        "model_config": dataclasses.asdict(ckpt.model_config),
        "initialization_time": init.isoformat(),
        "steps": steps,
        "horizon_hours": 6 * steps,
        "device": {"platform": device.platform, "kind": device.device_kind, "host_cpu": platform.processor()},
        "jax_version": jax.__version__,
        "xla_flags": os.environ.get("XLA_FLAGS", ""),
        "seconds_first_step_including_compile": round(seconds[0], 2),
        "seconds_per_step_after_compile": round(float(np.median(seconds[1:])), 2) if seconds[1:] else None,
        "seconds_total_inference": round(sum(seconds), 1),
        "seconds_writing": round(writing, 1),
        "peak_process_memory_gb": round(peak_rss / 1e9, 2),
        "peak_gpu_memory_gb": round(device.memory_stats()["peak_bytes_in_use"] / 1e9, 2) if device.platform == "gpu" else None,
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
