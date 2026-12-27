"""Download what the forecasts are scored against. Kept apart from forecasting on purpose.

    python scripts/fetch_verification.py                 # ERA5 after each start date
    python scripts/fetch_verification.py --climatology   # 1990-2017 mean, every 10th day of the year
"""
import argparse

import pandas as pd

from era5_archive import weatherbench
from experiments import cases

# The climatology is smooth in time; `evaluation/climatology.py` interpolates between these days.
CLIMATOLOGY_DAYS = list(range(1, 367, 10))
CLIMATOLOGY_VARIABLES = [("10m_wind_speed", None), *((v, None) for v in cases.SURFACE), *cases.UPPER]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--climatology", action="store_true")
    ap.add_argument("--limit", type=int)
    args = ap.parse_args()
    if args.climatology:
        for v, level in CLIMATOLOGY_VARIABLES:
            path = cases.CLIMATOLOGY / f"{v}_{level or 'surface'}.nc"
            if not path.exists():
                cases.save_atomically(weatherbench.climatology([(v, level)], CLIMATOLOGY_DAYS), path)
            print("ok", path.name, flush=True)
        return
    for c in cases.load()["cases"][:args.limit]:
        path = cases.REFERENCE / f"{c['id']}.nc"
        if not path.exists():
            cases.save_atomically(weatherbench.reference(
                pd.Timestamp(c["init"]), cases.STEPS, cases.SURFACE, cases.UPPER), path)
        print("ok", path.name, flush=True)


if __name__ == "__main__":
    main()
