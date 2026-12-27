"""Compare two saved forecasts of the same start date, e.g. a repeat or another device.

    python scripts/compare_runs.py gcs-20200107T18 repeat-gcs-20200107T18
    python scripts/compare_runs.py phase1 repeat-phase1-20220101T06     # "phase1" is the saved Phase 1 forecast

Writes outputs/phase2/reproducibility/<a>__<b>.json. Differences are set against the
forecast's own error, because a difference far below the error cannot change a result.
"""
import argparse
import json

import numpy as np
import pandas as pd
import xarray

from evaluation import metrics, multi_case
from experiments import cases
from graphcast_engine import paths

SAME = ["checkpoint_md5_base64", "model_config", "initialization_time", "steps", "inputs_sha256", "manifest_sha256", "jax_version"]


def load(name: str) -> tuple[dict, xarray.Dataset, xarray.Dataset | None]:
    """Run record, forecast and, if downloaded, the matching ERA5."""
    if name == "phase1":
        from evaluate_all_cases import phase1_case
        forecast, reference, _ = phase1_case()
        return json.loads(paths.FORECAST_META.read_text()), forecast, reference
    record = json.loads((cases.FORECASTS / f"{name}.json").read_text())
    reference = cases.REFERENCE / f"{cases.case_id(pd.Timestamp(record['initialization_time']))}.nc"
    return (record, xarray.load_dataset(cases.FORECASTS / f"{name}.zarr", engine="zarr"),
            xarray.load_dataset(reference) if reference.exists() else None)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("a")
    ap.add_argument("b")
    args = ap.parse_args()
    (record_a, a, truth), (record_b, b, _) = load(args.a), load(args.b)
    records = [record_a, record_b]
    np.testing.assert_array_equal(a.valid_time.values, b.valid_time.values)

    days = [1, 3, 5, 7, 10]
    fields = {}
    for v in a.data_vars:
        d = b[v] - a[v]
        rms = np.sqrt(metrics.global_mean(d**2))
        fields[v] = {"bit_identical": bool(np.array_equal(a[v].values, b[v].values)),
                     "largest_difference": float(np.abs(d).max()),
                     "rms_difference_by_day": {str(k): float(rms[4 * k - 1]) for k in days}}
    result = {
        "runs": [args.a, args.b],
        "devices": [r["device"]["kind"] for r in records],
        "same": {k: records[0].get(k) == records[1].get(k) for k in SAME},
        "bit_identical": all(f["bit_identical"] for f in fields.values()),
        "fields": fields,
    }
    if truth is not None:
        truth = truth[list(multi_case.WIND10)]
        scores = [metrics.wind_metrics(ds[list(multi_case.WIND10)], truth) for ds in (a, b)]
        result["wind_scores_by_day"] = {
            m: {str(k): [float(s[m][4 * k - 1]) for s in scores] for k in days} for m in ("speed_mae", "vector_rmse")}
    out = cases.PHASE2 / "reproducibility" / f"{args.a}__{args.b}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1))
    print(json.dumps({k: v for k, v in result.items() if k != "fields"}, indent=1))


if __name__ == "__main__":
    main()
