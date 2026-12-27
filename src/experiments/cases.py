"""The start dates, chosen by a fixed rule before any of them was forecast.

Two dates per calendar month, years rotating through 2018-2022, start hour
alternating between 06 and 18 UTC (the hours the GraphCast paper scores), day of
month drawn from a fixed random seed. Nothing about the weather or a score enters.

2018-2022 is after the model's training data (1979-2015) and after the
climatology's reference period (1990-2017).

    python -m experiments.cases     # writes outputs/phase2/manifest.json
"""
import hashlib
import json
import pathlib

import numpy as np
import pandas as pd
import xarray

ROOT = pathlib.Path(__file__).resolve().parents[2]
PHASE2 = ROOT / "outputs/phase2"
MANIFEST = PHASE2 / "manifest.json"
SEED = 20260101
STEPS = 40
YEARS = range(2018, 2023)
SEASONS = {12: "DJF", 1: "DJF", 2: "DJF", 3: "MAM", 4: "MAM", 5: "MAM",
           6: "JJA", 7: "JJA", 8: "JJA", 9: "SON", 10: "SON", 11: "SON"}
REFERENCE_CASE = "2022-01-01T06"  # Phase 1. Its result was known, so it stays out of the averages.


def case_id(init: pd.Timestamp) -> str:
    return f"gcs-{init:%Y%m%dT%H}"


def select() -> list[pd.Timestamp]:
    """24 dates in the order they will run: each group of four has one per season."""
    rng = np.random.default_rng(SEED)
    by_season: dict[str, list] = {s: [] for s in ("DJF", "MAM", "JJA", "SON")}
    for i in range(24):
        month, half = i // 2 + 1, i % 2
        year = YEARS[2 * i % len(YEARS)]
        hour = 6 if (month + half) % 2 else 18
        by_season[SEASONS[month]].append(pd.Timestamp(year, month, int(rng.integers(1, 29)), hour))
    for dates in by_season.values():
        rng.shuffle(dates)
    return [dates[k] for k in range(6) for dates in by_season.values()]


def build() -> dict:
    cases = [{"id": case_id(t), "init": t.isoformat(), "season": SEASONS[t.month], "role": "sample",
              "inputs": [(t - pd.Timedelta("6h")).isoformat(), t.isoformat()],
              "verification": [(t + pd.Timedelta("6h")).isoformat(), (t + STEPS * pd.Timedelta("6h")).isoformat()]}
             for t in select()]
    body = {"rule": __doc__.split("\n\n    python")[0], "seed": SEED, "steps": STEPS, "cases": cases}
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    return {**body, "sha256": digest}


def load() -> dict:
    """The saved manifest, refused if it no longer matches the rule that produced it."""
    saved = json.loads(MANIFEST.read_text())
    if {k: v for k, v in saved.items() if k != "created_utc"} != build():
        raise ValueError(f"{MANIFEST} was edited or the selection rule changed")
    return saved


# What is compared with ERA5. Upper fields are stored as "<variable>_<level>".
SURFACE = ["10m_u_component_of_wind", "10m_v_component_of_wind", "2m_temperature", "mean_sea_level_pressure"]
UPPER = [("geopotential", 500), ("temperature", 850), ("u_component_of_wind", 850), ("v_component_of_wind", 850)]

INPUTS, REFERENCE = ROOT / "data/raw/phase2/inputs", ROOT / "data/raw/phase2/reference"
CLIMATOLOGY = ROOT / "data/raw/phase2/climatology"
FORECASTS = ROOT / "outputs/forecasts/phase2"


def save_atomically(ds: xarray.Dataset, path: pathlib.Path) -> None:
    """An interrupted download must never look like a finished one."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".partial")
    ds.to_netcdf(partial, encoding={v: {"zlib": True, "complevel": 1} for v in ds.data_vars})
    partial.replace(path)


def content_hash(ds: xarray.Dataset) -> str:
    """sha256 of names, coordinates and values; independent of file format and compression."""
    h = hashlib.sha256()
    for name in sorted(ds.variables):
        h.update(f"{name}{ds[name].dims}{ds[name].dtype}".encode())
        h.update(np.ascontiguousarray(ds[name].values).tobytes())
    return h.hexdigest()


if __name__ == "__main__":
    if MANIFEST.exists():
        raise SystemExit(f"{MANIFEST} exists; dates are fixed once and never redrawn")
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    stamp = pd.Timestamp.now("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
    MANIFEST.write_text(json.dumps({**build(), "created_utc": stamp}, indent=1))
    print(MANIFEST.read_text())
