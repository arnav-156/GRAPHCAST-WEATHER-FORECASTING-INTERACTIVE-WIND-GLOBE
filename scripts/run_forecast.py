"""Run GraphCast small autoregressively from the ERA5 sample and save every field.

    python scripts/run_forecast.py              # 40 steps = 10 days
    python scripts/run_forecast.py --steps 1    # single 6-hour prediction
"""
import argparse
import dataclasses
import json
import platform
import shutil
import time

import jax
import numpy as np
import psutil
from graphcast import rollout

from graphcast_engine import inputs as ginputs
from graphcast_engine import model, paths

# Without fixed units xarray picks "days" from the first step, then appends hours into it.
TIME_ENCODING = {"time": {"units": "hours", "dtype": "int64"},
                 "valid_time": {"units": "hours since 1970-01-01", "dtype": "int64"}}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--steps", type=int, default=40)
    ap.add_argument("--out", type=paths.pathlib.Path, default=paths.FORECAST)
    args = ap.parse_args()
    if args.out.suffix != ".zarr":  # the target is replaced, so never accept an arbitrary folder
        ap.error("--out must end in .zarr")

    ckpt = model.load_checkpoint()
    era5 = ginputs.open_era5(paths.ERA5)
    init = ginputs.init_time(era5)
    device = jax.devices()[0]
    print(f"init {init}  steps {args.steps}  device {device.platform}:{device.device_kind}")

    x, template, forcings = ginputs.prepare(era5, ckpt.task_config, args.steps)
    predictor_fn = model.build_predictor_fn(ckpt, model.load_stats())

    partial = args.out.with_suffix(".partial.zarr")
    shutil.rmtree(partial, ignore_errors=True)
    partial.parent.mkdir(parents=True, exist_ok=True)

    seconds, peak_rss = [], 0
    process = psutil.Process()
    chunks = rollout.chunked_prediction_generator(
        predictor_fn, rng=jax.random.PRNGKey(0), inputs=x,
        targets_template=template, forcings=forcings)
    for i in range(args.steps):
        start = time.perf_counter()
        step = jax.device_get(next(chunks))
        seconds.append(time.perf_counter() - start)
        peak_rss = max(peak_rss, getattr(process.memory_info(), "peak_wset", process.memory_info().rss))
        if bad := [v for v in step if not np.isfinite(step[v].values).all()]:
            raise SystemExit(f"step {i + 1}: non-finite values in {bad}; nothing saved")
        step = step.squeeze("batch", drop=True)
        step = step.assign_coords(valid_time=("time", (init + step.time.to_index()).values))
        step.to_zarr(partial, **({"append_dim": "time"} if i else {"mode": "w", "encoding": TIME_ENCODING}))
        print(f"step {i + 1:2d}/{args.steps}  +{6 * (i + 1):3d}h  {seconds[-1]:6.1f}s", flush=True)

    shutil.rmtree(args.out, ignore_errors=True)
    partial.rename(args.out)
    manifest = json.loads((paths.ROOT / "data/metadata/manifest.json").read_text())
    args.out.with_suffix(".json").write_text(json.dumps({
        "model": "GraphCast small (1 degree, 13 levels, ERA5 1979-2015)",
        "checkpoint_md5_base64": next(r["md5_base64"] for r in manifest if r["file"].endswith("params.npz")),
        "model_config": dataclasses.asdict(ckpt.model_config),
        "initialization_time": init.isoformat(),
        "steps": args.steps,
        "horizon_hours": 6 * args.steps,
        "device": {"platform": device.platform, "kind": device.device_kind, "host_cpu": platform.processor()},
        "jax_version": jax.__version__,
        "seconds_first_step_including_compile": round(seconds[0], 2),
        "seconds_per_step_after_compile": round(float(np.median(seconds[1:])), 2) if seconds[1:] else None,
        "seconds_total_inference": round(sum(seconds), 1),
        "peak_process_memory_gb": round(peak_rss / 1e9, 2),
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }, indent=2))
    print(f"saved {args.out}")


if __name__ == "__main__":
    main()
