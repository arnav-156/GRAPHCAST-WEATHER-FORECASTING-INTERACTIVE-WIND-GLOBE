"""Verify the saved forecast against ERA5 and write metrics, plots and a report.

    python scripts/evaluate_forecast.py
"""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import xarray
from matplotlib.colors import LinearSegmentedColormap

from evaluation import metrics, verification
from evaluation.metrics import U10, V10
from graphcast_engine import inputs as ginputs
from graphcast_engine import paths

GRAPHCAST, PERSISTENCE = "#257de0", "#f47230"
SPEED = LinearSegmentedColormap.from_list("speed", ["#f4f9ff", "#84b9f3", "#257de0", "#0e3d7e", "#081f42"])
DIVERGING = LinearSegmentedColormap.from_list("err", ["#0e3d7e", "#338ced", "#efefef", "#ec4647", "#7d1717"])
OTHER_VARS = {  # name: (variable, level, scale, unit)
    "z500_rmse_m": ("geopotential", 500, 1 / 9.80665, "m"),
    "t2m_rmse_k": ("2m_temperature", None, 1, "K"),
    "mslp_rmse_hpa": ("mean_sea_level_pressure", None, 0.01, "hPa"),
}


def rmse(pred, ref):
    return metrics.global_mean((pred - ref) ** 2) ** 0.5


def coastlines(ax):
    for f in json.loads((paths.ROOT / "frontend/public/coastline.json").read_text())["features"]:
        ax.plot(*np.array(f["geometry"]["coordinates"]).T[:2], color="#333333", lw=0.4)


def draw_map(ax, field, title, **kw):
    field = field.assign_coords(lon=(field.lon + 180) % 360 - 180).sortby("lon")
    im = ax.pcolormesh(field.lon, field.lat, field, shading="nearest", rasterized=True, **kw)
    coastlines(ax)
    ax.set(title=title, xlim=(-180, 180), ylim=(-90, 90), xticks=[], yticks=[])
    ax.set_aspect("equal")
    return im


def main():
    forecast = xarray.open_zarr(paths.FORECAST)
    era5 = ginputs.open_era5(paths.ERA5)
    init = ginputs.init_time(era5)
    verification.check_alignment(forecast, era5)

    wind = forecast[[U10, V10]].load()
    ref = verification.reference_for(forecast, era5, [U10, V10])
    persistence = verification.persistence_for(forecast, era5, [U10, V10])
    table = metrics.wind_metrics(wind, ref)
    base = metrics.wind_metrics(persistence, ref)
    table["persistence_speed_mae"] = base.speed_mae
    table["persistence_speed_rmse"] = base.speed_rmse
    table["persistence_vector_rmse"] = base.vector_rmse
    for name, (var, level, scale, _) in OTHER_VARS.items():
        pick = {"level": level} if level else {}
        p = forecast[[var]].sel(pick, drop=True).load()
        table[name] = rmse(p[var], verification.reference_for(forecast, era5.sel(pick, drop=True), [var])[var]) * scale

    df = table.drop_vars("valid_time").to_dataframe()
    df.insert(0, "lead_hours", (forecast.time.values / np.timedelta64(1, "h")).astype(int))
    df.insert(1, "valid_time", forecast.valid_time.values)
    for d in (paths.METRICS, paths.PLOTS, paths.REPORTS):
        d.mkdir(parents=True, exist_ok=True)
    df.to_csv(paths.METRICS / "wind_metrics.csv", index=False, float_format="%.4f")
    records = json.loads(df.to_json(orient="records", date_format="iso", double_precision=4))
    (paths.METRICS / "wind_metrics.json").write_text(json.dumps(records, indent=1))

    # --- plots ---
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.color": "#e6e6e6", "axes.axisbelow": True})
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True, layout="constrained")
    days = df.lead_hours / 24
    for ax, m, title in zip(axes, ("speed_mae", "speed_rmse"), ("Wind speed MAE", "Wind speed RMSE")):
        ax.plot(days, df[m], color=GRAPHCAST, lw=2, label="GraphCast small")
        ax.plot(days, df["persistence_" + m], color=PERSISTENCE, lw=2, label="Persistence baseline")
        ax.set(title=title, xlabel="Forecast lead (days)", xlim=(0, days.max()))
    axes[0].set_ylim(bottom=0)  # after both panels: setting it earlier freezes the shared scale
    axes[0].set_ylabel("m/s, area-weighted global mean")
    axes[0].legend(frameon=False)
    fig.suptitle(f"10 m wind error vs ERA5, single forecast initialized {init:%Y-%m-%d %HZ}")
    fig.savefig(paths.PLOTS / "error_vs_time.png", dpi=150)

    speed, ref_speed = (metrics.wind_speed(d[U10], d[V10]) for d in (wind, ref))
    for day in (d for d in (1, 5, 10) if 24 * d in df.lead_hours.values):
        i = 4 * day - 1
        fig, axes = plt.subplots(3, 1, figsize=(7.5, 11), layout="constrained")
        kw = dict(cmap=SPEED, vmin=0, vmax=25)
        im = draw_map(axes[0], speed[i], f"GraphCast forecast, day {day}", **kw)
        draw_map(axes[1], ref_speed[i], "ERA5 at the same valid time", **kw)
        fig.colorbar(im, ax=axes[:2], label="10 m wind speed (m/s)", shrink=0.7, extend="max")
        im = draw_map(axes[2], speed[i] - ref_speed[i], "Forecast minus ERA5", cmap=DIVERGING, vmin=-12, vmax=12)
        fig.colorbar(im, ax=axes[2], label="Speed error (m/s)", extend="both", shrink=0.85)
        fig.suptitle(f"Valid {np.datetime_as_string(forecast.valid_time.values[i], 'h')}Z")
        fig.savefig(paths.PLOTS / f"wind_day{day:02d}.png", dpi=130)
        plt.close(fig)

    # --- report ---
    daily = df[df.lead_hours % 24 == 0]
    lines = [
        "# Forecast verification: 10 m wind", "",
        f"GraphCast small, initialized {init:%Y-%m-%d %H:%M} UTC, verified against ERA5. Generated by "
        "`scripts/evaluate_forecast.py`; do not edit.", "",
        "Area-weighted global means, m/s. Persistence holds the initial state constant.", "",
        "| Forecast lead | Wind MAE | Wind RMSE | Bias | Vector RMSE | Persistence MAE | Persistence RMSE |",
        "|---|---:|---:|---:|---:|---:|---:|",
        *(f"| Day {r.lead_hours // 24} | {r.speed_mae:.2f} | {r.speed_rmse:.2f} | {r.speed_bias:+.2f} | "
          f"{r.vector_rmse:.2f} | {r.persistence_speed_mae:.2f} | {r.persistence_speed_rmse:.2f} |"
          for r in daily.itertuples()), "",
        "Other fields, area-weighted RMSE:", "",
        "| Forecast lead | 500 hPa height (m) | 2 m temperature (K) | Sea-level pressure (hPa) |", "|---|---:|---:|---:|",
        *(f"| Day {r.lead_hours // 24} | {r.z500_rmse_m:.1f} | {r.t2m_rmse_k:.2f} | {r.mslp_rmse_hpa:.2f} |"
          for r in daily.itertuples()), "",
    ]
    (paths.REPORTS / "verification.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
