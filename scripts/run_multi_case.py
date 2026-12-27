"""Forecast the manifest's cases, one after another. Finished cases are skipped, so re-run to resume.

    python scripts/run_multi_case.py --limit 1      # first case only
    python scripts/run_multi_case.py                # all of them
    python scripts/run_multi_case.py --inputs-only  # download the start states, no forecast
    python scripts/run_multi_case.py --init 2022-01-01T06 --name phase1-date
"""
import argparse
import json
import subprocess

import pandas as pd
import xarray

from era5_archive import weatherbench
from experiments import cases
from graphcast_engine import forecast, model


def keep(step: xarray.Dataset) -> xarray.Dataset:
    upper = {f"{v}_{level}": step[v].sel(level=level, drop=True) for v, level in cases.UPPER}
    return step[cases.SURFACE].drop_vars("level", errors="ignore").assign(upper)


def load_inputs(init: pd.Timestamp) -> xarray.Dataset:
    path = cases.INPUTS / f"{cases.case_id(init)}.nc"
    if not path.exists():
        print(f"downloading inputs for {init}", flush=True)
        cases.save_atomically(weatherbench.inputs(init), path)
    return xarray.load_dataset(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--limit", type=int, help="only the first N cases of the manifest")
    ap.add_argument("--init", type=pd.Timestamp, help="one start date instead of the manifest")
    ap.add_argument("--name", help="output name for --init, e.g. for a repeat")
    ap.add_argument("--inputs-only", action="store_true", help="download the start states and stop")
    args = ap.parse_args()
    manifest = cases.load()
    todo = [(cases.case_id(args.init) if not args.name else args.name, args.init)] if args.init else [
        (c["id"], pd.Timestamp(c["init"])) for c in manifest["cases"][:args.limit]]

    if args.inputs_only:
        for name, init in todo:
            load_inputs(init)
            print("ok", name, flush=True)
        return

    ckpt = model.load_checkpoint()
    predictor_fn = model.build_predictor_fn(ckpt, model.load_stats())
    commit = subprocess.run(["git", "describe", "--always", "--dirty"], cwd=cases.ROOT,
                            capture_output=True, text=True).stdout.strip()
    for n, (name, init) in enumerate(todo, 1):
        out = cases.FORECASTS / f"{name}.zarr"
        record_path = out.with_suffix(".json")
        if record_path.exists():
            print(f"[{n}/{len(todo)}] {name}: done already")
            continue
        print(f"[{n}/{len(todo)}] {name}", flush=True)
        two_frames = load_inputs(init)
        record = forecast.run(predictor_fn, ckpt, weatherbench.pad_future(two_frames, manifest["steps"]),
                              manifest["steps"], out, keep)
        record_path.write_text(json.dumps({
            "case": name, **record, "inputs_source": weatherbench.ERA5,
            "inputs_sha256": cases.content_hash(two_frames), "manifest_sha256": manifest["sha256"],
            "code": commit}, indent=1))


if __name__ == "__main__":
    main()
