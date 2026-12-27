"""API for many start dates, on a small made-up experiment in a temporary folder."""
import json

import numpy as np
import pandas as pd
import pytest
import xarray
from fastapi.testclient import TestClient

from api import main
from evaluation import multi_case
from evaluation.metrics import U10, V10
from experiments import cases

LAT, LON = np.arange(-90, 91, dtype="f4"), np.arange(360, dtype="f4")
REGIONS = ["global", "tropics"]


@pytest.fixture
def experiment(tmp_path, monkeypatch):
    """The first manifest case finished, all others not run."""
    for name in ("FORECASTS", "REFERENCE", "INPUTS", "PHASE2"):
        monkeypatch.setattr(cases, name, tmp_path / name.lower())
        (tmp_path / name.lower()).mkdir()
    (cases.PHASE2 / "scores").mkdir()
    main._load.cache_clear()
    case = cases.load()["cases"][0]
    leads = pd.to_timedelta(6 * np.arange(1, 5), "h")
    init = pd.Timestamp(case["init"])

    def wind(value, dims, shape, **coords):
        return xarray.Dataset({v: (dims, np.full(shape, value, "f4")) for v in (U10, V10)}, {"lat": LAT, "lon": LON, **coords})

    for folder, value, save in ((cases.FORECASTS, 3, lambda ds, p: ds.to_zarr(p.with_suffix(".zarr"))),
                                (cases.REFERENCE, 4, lambda ds, p: ds.to_netcdf(p.with_suffix(".nc")))):
        save(wind(value, ("time", "lat", "lon"), (4, 181, 360), time=leads, valid_time=("time", init + leads)), folder / case["id"])
    wind(1, ("batch", "time", "lat", "lon"), (1, 2, 181, 360)).to_netcdf(cases.INPUTS / f"{case['id']}.nc")
    (cases.FORECASTS / f"{case['id']}.json").write_text(json.dumps(
        {"initialization_time": case["init"], "steps": 4, "device": {"platform": "cpu", "kind": "cpu"}}))
    xarray.Dataset({f"wind10m_speed_{m}": (("model", "lead_hours", "region"), np.arange(24, dtype="f4").reshape(3, 4, 2))
                    for m in ("mae", "rmse")},
                   {"model": multi_case.MODELS, "lead_hours": [6, 12, 18, 24], "region": REGIONS}).to_netcdf(cases.PHASE2 / f"scores/{case['id']}.nc")
    yield case["id"]
    main._load.cache_clear()


client = TestClient(main.app)


def test_catalogue_never_offers_a_case_that_was_not_run(experiment):
    listed = client.get("/api/cases").json()
    assert len(listed) == 25 and [c["id"] for c in listed if c["ready"] and c["role"] != "phase1"] == [experiment]


def test_chosen_case_returns_its_own_wind_and_times(experiment):
    meta = client.get(f"/api/forecast?case={experiment}").json()
    assert meta["case"] == experiment and meta["historical"] is True and len(meta["valid_times"]) == 5
    for source, value in (("forecast", 3), ("era5", 4)):
        wind = np.frombuffer(client.get(f"/api/wind/{source}?case={experiment}").content, "<i2").reshape(5, 2, 181, 360) * meta["wind_scale"]
        np.testing.assert_allclose([wind[0].mean(), wind[1:].mean()], [1, value])  # frame 0 is the start, not a forecast


def test_metrics_of_a_case_name_the_right_model(experiment):
    first = client.get(f"/api/metrics?case={experiment}").json()[0]
    assert (first["speed_mae"], first["persistence_speed_mae"], first["climatology_speed_mae"]) == (0, 8, 16)


@pytest.mark.parametrize("name", ["gcs-19990101T00", "../../secrets", "gcs-20190511T06"])
def test_unknown_or_unfinished_cases_are_404(experiment, name):
    for path in ("forecast", "wind/era5", "metrics"):
        assert client.get(f"/api/{path}", params={"case": name}).status_code == 404


def test_analysis_before_and_after_evaluation(experiment):
    assert client.get("/api/analysis/t2m_acc").status_code == 503
    assert client.get("/api/error-map/1").status_code == 503
    row = dict(metric="t2m_acc", region="global", model="graphcast", lead_hours=24, n=1, mean=0.9, median=0.9, std=np.nan,
               q25=0.9, q75=0.9, ci_low=np.nan, ci_high=np.nan)
    pd.DataFrame([row]).to_csv(cases.PHASE2 / "summary.csv", index=False)
    pd.DataFrame([dict(metric="t2m_mae", region="global", lead_hours=24, baseline="persistence", mean=-1)]).to_csv(cases.PHASE2 / "comparison.csv", index=False)
    pd.DataFrame([dict(case=experiment, lead_hours=24, model="graphcast", t2m_acc=0.9)]).to_csv(cases.PHASE2 / "cases.csv", index=False)
    got = client.get("/api/analysis/t2m_acc").json()
    assert (got["n"], got["planned"], got["summary"][0]["ci_low"], got["comparison"]) == (1, 24, None, [])
    assert got["cases"] == [{"case": experiment, "lead_hours": 24, "model": "graphcast", "value": 0.9, "season": "DJF"}]
    assert client.get("/api/analysis/nonsense").status_code == 404
