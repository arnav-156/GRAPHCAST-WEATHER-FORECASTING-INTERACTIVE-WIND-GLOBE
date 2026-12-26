"""Pure maths: no downloads needed."""
import numpy as np
import pytest
import xarray
from graphcast import losses

from evaluation import metrics
from evaluation.metrics import U10, V10

LAT = xarray.DataArray(np.arange(-90.0, 91), dims="lat", name="lat")
LON = np.arange(360.0)


def wind(u, v, lat=LAT):
    shape = (1, lat.size, LON.size)
    coords = {"time": [np.timedelta64(6, "h")], "lat": lat.values, "lon": LON}
    return xarray.Dataset({k: (("time", "lat", "lon"), np.broadcast_to(x, shape).astype("f4"))
                           for k, x in ((U10, u), (V10, v))}, coords)


@pytest.mark.parametrize("u,v,expected", [(0, -1, 0), (-1, 0, 90), (0, 1, 180), (1, 0, 270), (1, 1, 225)])
def test_wind_direction_is_where_it_blows_from(u, v, expected):
    assert metrics.wind_direction(u, v) == pytest.approx(expected)


def test_area_weights_match_official_graphcast_weights():
    lat = LAT.assign_coords(lat=LAT.values)
    official = losses.normalized_latitude_weights(xarray.DataArray(np.zeros(181), {"lat": lat.values}, ["lat"]))
    np.testing.assert_allclose(metrics.area_weights(lat.lat), official, rtol=1e-6)


def test_perfect_forecast_scores_zero():
    x = wind(3, 4)
    assert all(float(v[0]) == 0 for v in metrics.wind_metrics(x, x).values())


def test_known_errors():
    m = metrics.wind_metrics(wind(3, 4), wind(0, 0)).isel(time=0)
    for name in ("speed_mae", "speed_rmse", "speed_bias", "vector_mae", "vector_rmse"):
        assert float(m[name]) == pytest.approx(5, rel=1e-5), name
    # Opposite winds: speed is right, vector is not.
    m = metrics.wind_metrics(wind(5, 0), wind(-5, 0)).isel(time=0)
    assert float(m.speed_mae) == 0
    assert float(m.vector_rmse) == pytest.approx(10, rel=1e-5)


def test_polar_error_counts_less_than_its_share_of_grid_points():
    polar = np.where(abs(LAT.values) >= 60, 1, 0)[None, :, None]
    m = metrics.wind_metrics(wind(polar, 0), wind(0, 0)).isel(time=0)
    assert float(m.speed_mae) == pytest.approx(1 - np.sin(np.radians(59.5)), abs=1e-4)  # true area fraction
    assert float(m.speed_mae_unweighted) == pytest.approx(62 / 181, abs=1e-4)
