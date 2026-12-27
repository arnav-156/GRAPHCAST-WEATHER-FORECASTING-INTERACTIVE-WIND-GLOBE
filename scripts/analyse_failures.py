"""Where and when GraphCast does badly. Run after scripts/evaluate_all_cases.py.

Writes outputs/phase2/failures.json. The rules are fixed here and look at every
scored case; nothing is dropped.
"""
import json

import numpy as np
import pandas as pd
import xarray

from evaluation.regions import weights
from experiments import cases

MAIN = "wind10m_vector_rmse"
DAYS = [1, 3, 5, 7, 10]


def first_loss(row: xarray.DataArray, baseline: xarray.DataArray) -> int | None:
    """First lead (hours) from which the model is no better than the baseline until the end."""
    losing = ~(row.values < baseline.values)
    if not losing[-1]:
        return None
    start = len(losing) - np.argmin(losing[::-1]) if not losing.all() else 0
    return int(row.lead_hours.values[start])


def main():
    manifest = {c["id"]: c for c in cases.load()["cases"]}
    files = {p.stem: p for p in sorted((cases.PHASE2 / "scores").glob("*.nc")) if p.stem in manifest}
    s = xarray.concat([xarray.load_dataset(p) for p in files.values()], pd.Index(list(files), name="case"))
    wind = s[MAIN].sel(region="global")

    ranking = {}
    for day in DAYS:
        at = wind.sel(lead_hours=24 * day)
        order = at.sel(model="graphcast").to_series().sort_values()
        skill = 1 - at.sel(model="graphcast") / at.sel(model="persistence")
        ranking[day] = [{"case": c, "season": manifest[c]["season"], "graphcast": round(v, 3),
                         "persistence": round(float(at.sel(case=c, model="persistence")), 3),
                         "climatology": round(float(at.sel(case=c, model="climatology")), 3),
                         "share_of_persistence_error_removed": round(float(skill.sel(case=c)), 3)}
                        for c, v in order.items()]

    losses = []
    for c in files:
        for region in s.region.values:
            one = s[MAIN].sel(case=c, region=region)
            for baseline in ("persistence", "climatology"):
                if (lead := first_loss(one.sel(model="graphcast"), one.sel(model=baseline))) is not None:
                    losses.append({"case": c, "region": str(region), "baseline": baseline, "from_lead_hours": lead})

    bias = {}
    for name in ("wind10m_speed", "t2m", "mslp", "z500", "t850"):
        b = s[f"{name}_bias"].sel(model="graphcast")
        daily = b.sel(lead_hours=[24 * d for d in DAYS])
        bias[name] = {str(r): {str(d): {"mean": round(float(v.mean()), 4), "same_sign_cases": int(max((v > 0).sum(), (v < 0).sum()))}
                               for d, v in zip(DAYS, daily.sel(region=r).transpose("lead_hours", ...))} for r in s.region.values}

    maps = xarray.load_dataset(cases.PHASE2 / "error_maps.nc")
    area = weights().sel(region="global", drop=True)
    worse = {str(int(d)): round(float(((maps.graphcast_vector_rmse > maps.persistence_vector_rmse).sel(day=d) * area).sum()), 4)
             for d in maps.day}

    result = {"cases": len(files), "metric": MAIN, "ranking_by_day": ranking,
              "regions_where_a_baseline_wins_to_the_end": losses,
              "case_region_pairs_checked": len(files) * len(s.region) * 2,
              "share_of_globe_worse_than_persistence_by_day": worse, "graphcast_bias": bias}
    (cases.PHASE2 / "failures.json").write_text(json.dumps(result, indent=1))
    print(json.dumps({k: result[k] for k in ("cases", "share_of_globe_worse_than_persistence_by_day")}),
          f"{len(losses)} losing case/region/baseline combinations")


if __name__ == "__main__":
    main()
