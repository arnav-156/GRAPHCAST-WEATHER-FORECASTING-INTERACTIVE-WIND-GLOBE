"""Where artifacts live. scripts/download_assets.py writes the first three."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
PARAMS = ROOT / "models/graphcast_small/params.npz"
STATS = ROOT / "models/normalization"
ERA5 = ROOT / "data/raw/source-era5_date-2022-01-01_res-1.0_levels-13_steps-40.nc"
FORECAST = ROOT / "outputs/forecasts/graphcast_small.zarr"
FORECAST_META = ROOT / "outputs/forecasts/graphcast_small.json"
METRICS = ROOT / "outputs/metrics"
PLOTS = ROOT / "outputs/plots"
REPORTS = ROOT / "outputs/reports"
