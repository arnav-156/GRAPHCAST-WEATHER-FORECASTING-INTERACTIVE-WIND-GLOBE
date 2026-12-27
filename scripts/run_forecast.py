"""Run GraphCast small autoregressively from the ERA5 sample and save every field.

    python scripts/run_forecast.py              # 40 steps = 10 days
    python scripts/run_forecast.py --steps 1    # single 6-hour prediction
"""
import argparse
import json

from graphcast_engine import forecast, model, paths
from graphcast_engine import inputs as ginputs


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--steps", type=int, default=40)
    ap.add_argument("--out", type=paths.pathlib.Path, default=paths.FORECAST)
    args = ap.parse_args()
    if args.out.suffix != ".zarr":  # the target is replaced, so never accept an arbitrary folder
        ap.error("--out must end in .zarr")

    ckpt = model.load_checkpoint()
    predictor_fn = model.build_predictor_fn(ckpt, model.load_stats())
    record = forecast.run(predictor_fn, ckpt, ginputs.open_era5(paths.ERA5), args.steps, args.out)
    args.out.with_suffix(".json").write_text(json.dumps(record, indent=2))
    print(f"saved {args.out}")


if __name__ == "__main__":
    main()
