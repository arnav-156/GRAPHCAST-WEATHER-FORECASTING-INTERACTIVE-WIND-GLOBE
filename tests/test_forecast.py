"""The saved 10-day forecast, its scores, and the API that serves it."""
import json

import numpy as np
import pytest
import xarray

from evaluation import metrics, verification
from evaluation.metrics import U10, V10
from graphcast_engine import inputs as ginputs
from graphcast_engine import paths

pytestmark = [pytest.mark.assets, pytest.mark.skipif(not paths.FORECAST_META.exists(), reason="no saved forecast")]


@pytest.fixture(scope="module")
def forecast():
    return xarray.open_zarr(paths.FORECAST)


@pytest.fixture(scope="module")
def era5():
    return ginputs.open_era5(paths.ERA5)


@pytest.fixture(scope="module")
def client():
    from fastapi.testclient import TestClient

    from api.main import app
    return TestClient(app)


def test_forecast_is_forty_six_hour_steps(forecast, era5):
    np.testing.assert_array_equal(forecast.time.values / np.timedelta64(1, "h"), np.arange(1, 41) * 6)
    verification.check_alignment(forecast, era5)


def test_forecast_values_are_physical(forecast):
    last = forecast.isel(time=-1).load()
    assert 180 < float(last["2m_temperature"].min()) and float(last["2m_temperature"].max()) < 340
    assert 90_000 < float(last["mean_sea_level_pressure"].min()) and float(last["mean_sea_level_pressure"].max()) < 110_000
    speed = metrics.wind_speed(last[U10], last[V10])
    assert 3 < float(metrics.global_mean(speed)) < 12 and float(speed.max()) < 60


def test_forecast_is_a_prediction_not_a_copy_of_era5(forecast, era5):
    ref = verification.reference_for(forecast, era5, [U10])
    error = np.abs(forecast[U10].values - ref[U10].values).mean(axis=(1, 2))
    assert (error > 0.1).all()


def test_reference_is_era5_at_the_valid_time(forecast, era5):
    ref = verification.reference_for(forecast, era5, [U10])
    np.testing.assert_array_equal(ref[U10].values[3], era5[U10].values[0, 5])  # +24 h is file frame 5


def test_error_grows_and_beats_persistence():
    rows = json.loads((paths.METRICS / "wind_metrics.json").read_text())
    daily = [r for r in rows if r["lead_hours"] % 24 == 0]
    assert len(rows) == 40 and len(daily) == 10
    assert daily[0]["speed_mae"] < daily[4]["speed_mae"] < daily[9]["speed_mae"]
    assert all(r["speed_mae"] < r["persistence_speed_mae"] for r in daily)


def test_api_serves_the_saved_model_output(client, forecast, era5):
    meta = client.get("/api/forecast").json()
    assert meta["historical"] is True and len(meta["valid_times"]) == 41
    raw = client.get("/api/wind/forecast").content
    wind = np.frombuffer(raw, "<i2").reshape(41, 2, 181, 360) * meta["wind_scale"]
    np.testing.assert_allclose(wind[1:, 0], forecast[U10].values, atol=0.00501)
    np.testing.assert_allclose(wind[1:, 1], forecast[V10].values, atol=0.00501)
    np.testing.assert_allclose(wind[0, 0], era5[U10].values[0, 1], atol=0.00501)  # frame 0 = analysis
    reference = np.frombuffer(client.get("/api/wind/era5").content, "<i2").reshape(41, 2, 181, 360) * meta["wind_scale"]
    np.testing.assert_allclose(reference[40, 1], era5[V10].values[0, 41], atol=0.00501)


def test_api_rejects_unknown_source(client):
    assert client.get("/api/wind/other").status_code == 422


def test_api_survives_a_page_load(client):
    """The page's first requests arrive together; unlocked HDF5 access used to crash the server."""
    from concurrent.futures import ThreadPoolExecutor

    from api import main
    main._load.cache_clear()
    urls = ["/api/forecast", "/api/wind/forecast", "/api/wind/era5", "/api/metrics"] * 2
    with ThreadPoolExecutor(len(urls)) as pool:
        assert [r.status_code for r in pool.map(client.get, urls)] == [200] * len(urls)
    assert main._load.cache_info().misses == 1
