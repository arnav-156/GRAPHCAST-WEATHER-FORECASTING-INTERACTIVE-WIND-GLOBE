"""Draw the multi-date results. Run after scripts/evaluate_all_cases.py.

Writes outputs/plots/phase2/: error by lead time, every start date, regions and maps.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray

from evaluate_forecast import DIVERGING, draw_map
from experiments import cases
from graphcast_engine import paths

COLORS = {"graphcast": "#257de0", "persistence": "#e76624", "climatology": "#009a7c"}
NAMES = {"graphcast": "GraphCast small", "persistence": "Persistence", "climatology": "Climatology"}
DAYS = [1, 3, 5, 7, 10]
OUT = paths.PLOTS / "phase2"


def by_lead(summary: pd.DataFrame):
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.8), layout="constrained")
    panels = [("wind10m_speed_mae", "10 m wind speed MAE", "m/s"), ("wind10m_vector_rmse", "10 m wind vector RMSE", "m/s"),
              ("z500_rmse", "500 hPa height RMSE", "m")]
    for ax, (metric, title, unit) in zip(axes, panels):
        for model, color in COLORS.items():
            d = summary[(summary.metric == metric) & (summary.region == "global") & (summary.model == model)].sort_values("lead_hours")
            ax.plot(d.lead_hours / 24, d["mean"], color=color, lw=2, label=NAMES[model])
            ax.fill_between(d.lead_hours / 24, d.ci_low, d.ci_high, color=color, alpha=0.18, lw=0)
        ax.set(title=title, ylabel=unit, xlabel="Forecast lead (days)", xlim=(0, 10), ylim=(0, None))
    axes[0].legend(frameon=False, loc="lower right")
    fig.suptitle(f"Mean over {summary.n.max()} start dates with 95% interval")
    fig.savefig(OUT / "error_by_lead.png", dpi=150)


def every_date(table: pd.DataFrame):
    wide = table.pivot(index=["case", "lead_hours"], columns="model", values="wind10m_vector_rmse")
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True, layout="constrained")
    rng = np.random.default_rng(0)
    for ax, base in zip(axes, ("persistence", "climatology")):
        for i, day in enumerate(DAYS):
            d = wide.xs(24 * day, level="lead_hours")
            d = d.graphcast - d[base]
            ax.scatter(i + rng.uniform(-0.18, 0.18, len(d)), d, s=26, color=COLORS["graphcast"], alpha=0.75, ec="white", lw=0.6)
            ax.plot([i - 0.3, i + 0.3], [d.mean()] * 2, color="#333333", lw=2)
        ax.axhline(0, color="#333333", lw=1)
        ax.set(title=f"Against {base}", xticks=range(len(DAYS)), xticklabels=DAYS, xlabel="Forecast day")
    axes[0].set_ylabel("Vector RMSE difference, m/s\n(below 0: GraphCast better)")
    fig.suptitle("Each dot is one start date; the bar is the mean")
    fig.savefig(OUT / "every_date.png", dpi=150)


def region_table(summary: pd.DataFrame):
    d = summary[(summary.metric == "wind10m_vector_rmse") & summary.lead_hours.isin([24 * k for k in DAYS])]
    wide = d.pivot(index=["region", "lead_hours"], columns="model", values="mean")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.6), sharey=True, layout="constrained")
    for ax, base in zip(axes, ("persistence", "climatology")):
        change = (100 * (wide.graphcast / wide[base] - 1)).unstack("lead_hours")
        change = change.reindex(["global"] + [r for r in change.index if r != "global"])
        im = ax.imshow(change, cmap=DIVERGING, vmin=-80, vmax=80, aspect="auto")
        for (r, c), v in np.ndenumerate(change.to_numpy()):
            ax.text(c, r, f"{v:+.0f}%".replace("-0%", "0%"), ha="center", va="center", color="white" if abs(v) > 45 else "#222222")
        ax.set(title=f"Against {base}", xticks=range(len(DAYS)), xticklabels=DAYS, xlabel="Forecast day",
               yticks=range(len(change)), yticklabels=[r.replace("_", " ").title() for r in change.index])
        ax.grid(False)
    fig.colorbar(im, ax=axes, label="Vector RMSE change (blue: GraphCast better)")
    fig.savefig(OUT / "regions.png", dpi=150)


def maps():
    m = xarray.load_dataset(cases.PHASE2 / "error_maps.nc")
    fig, axes = plt.subplots(3, 1, figsize=(7.5, 11), layout="constrained")
    for ax, day in zip(axes, (1, 5, 10)):
        d = m.sel(day=day)
        im = draw_map(ax, d.graphcast_vector_rmse - d.persistence_vector_rmse, f"Day {day}", cmap=DIVERGING, vmin=-8, vmax=8)
    fig.colorbar(im, ax=axes, extend="both", shrink=0.6, label="Vector RMSE, GraphCast minus persistence (m/s)")
    fig.suptitle(f"Red: GraphCast worse than no change. Mean of {m.attrs['cases']} start dates")
    fig.savefig(OUT / "maps.png", dpi=130)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.color": "#e6e6e6", "axes.axisbelow": True})
    summary = pd.read_csv(cases.PHASE2 / "summary.csv")
    by_lead(summary)
    every_date(pd.read_csv(cases.PHASE2 / "cases.csv"))
    region_table(summary)
    maps()
    print("wrote", *sorted(p.name for p in OUT.glob("*.png")))


if __name__ == "__main__":
    main()
