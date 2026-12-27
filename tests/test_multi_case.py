"""Phase 2 scoring, checked on small cases whose answers are known in advance."""
import numpy as np
import pandas as pd
import pytest
import xarray

from evaluation import climatology, metrics, multi_case, regions, statistics
from evaluation.metrics import U10, V10
from experiments import cases

LAT, LON = np.arange(-90, 91, dtype="f4"), np.arange(360, dtype="f4")
STEPS = 4
INIT = pd.Timestamp("2020-02-27T18")
rng = np.random.default_rng(0)


@pytest.fixture(scope="module")
def w():
    return regions.weights()


def grid(value):
    return np.broadcast_to(np.asarray(value, "f4"), (len(LAT), len(LON)))


def world(noise=0.0, shift=0.0):
    """Forecast, reference, initial state and climatology with simple known relations."""
    leads = pd.to_timedelta(6 * np.arange(1, STEPS + 1), "h")
    fields = [*cases.SURFACE, *(f"{v}_{level}" for v, level in cases.UPPER)]
    pattern = {f: rng.normal(size=(STEPS, len(LAT), len(LON))).astype("f4") for f in fields}
    coords = {"time": leads, "lat": LAT, "lon": LON, "valid_time": ("time", INIT + leads)}
    forecast = xarray.Dataset({f: (("time", "lat", "lon"), p + shift + noise * rng.normal(size=p.shape).astype("f4"))
                               for f, p in pattern.items()}, coords)
    reference = xarray.Dataset({f: (("time", "lat", "lon"), pattern[f]) for f in cases.SURFACE}, coords)
    for f in fields[len(cases.SURFACE):]:
        reference[f] = (("upper_time", "lat", "lon"), pattern[f][1::2])
    reference = reference.assign_coords(upper_time=leads[1::2])
    initial = xarray.Dataset({f: (("lat", "lon"), grid(2.0)) for f in fields})
    nodes = list(range(1, 367, 10))
    clim = {f: xarray.DataArray(np.zeros((4, len(nodes), len(LAT), len(LON)), "f4"), dims=("hour", "dayofyear", "lat", "lon"),
                                coords={"hour": [0, 6, 12, 18], "dayofyear": nodes}) for f in [*fields, "10m_wind_speed"]}
    return forecast, reference, initial, clim


# --- regions ---

def test_weights_sum_to_one_and_global_matches_phase_1(w):
    np.testing.assert_allclose(w.sum(("lat", "lon")), 1, rtol=1e-6)
    field = xarray.DataArray(rng.normal(size=(2, len(LAT), len(LON))), dims=("time", "lat", "lon"), coords={"lat": LAT, "lon": LON})
    ours = regions.mean(field.values, w)[:, list(w.region.values).index("global")]
    np.testing.assert_allclose(ours, metrics.global_mean(field), atol=1e-7)


@pytest.mark.parametrize("region, lat, lon", [
    ("north_america", 40, 260), ("south_america", -10, 305), ("south_america", 4, 307), ("europe", 48, 10),
    ("europe", 56, 38), ("africa", 5, 25), ("asia", 25, 78), ("asia", 62, 100), ("asia", 67, 185),
    ("australia", -25, 135), ("tropics", 0, 0), ("arctic", 80, 0), ("antarctic", -80, 0)])
def test_known_places_are_in_the_right_region(w, region, lat, lon):
    mask = w.sel(region=region, lat=lat, lon=lon % 360)
    assert mask > 0


def test_continents_do_not_overlap_and_bands_have_the_right_area(w):
    mask = xarray.load_dataarray(regions.MASKS)
    assert mask.sel(region=list(regions.CONTINENTS)).sum("region").max() == 1
    share = (mask * metrics.area_weights(mask.lat)).sum(("lat", "lon")) / (len(LAT) * len(LON))
    # Half-width edge cells make the band one cell wider than its nominal limits.
    assert float(share.sel(region="tropics")) == pytest.approx(np.sin(np.radians(20.5)), abs=1e-3)
    assert float(share.sel(region="arctic")) == pytest.approx((1 - np.sin(np.radians(59.5))) / 2, abs=1e-3)


# --- climatology ---

def test_climatology_interpolates_between_days_and_across_new_year():
    nodes = list(range(1, 367, 10))  # last node is day 361; the next one is day 1 of the next cycle, "367"
    values = np.arange(len(nodes), dtype="f4")[None, :, None, None] + 100 * np.arange(4, dtype="f4")[:, None, None, None]
    clim = xarray.DataArray(values, dims=("hour", "dayofyear", "lat", "lon"), coords={"hour": [0, 6, 12, 18], "dayofyear": nodes})
    got = climatology.at(clim, ["2021-01-01T00", "2021-01-06T06", "2021-12-27T00", "2021-12-30T12", "2020-12-31T00"]).ravel()
    np.testing.assert_allclose(got, [0, 100.5, 36, 200 + 36 * 0.5, 36 * (1 - 5 / 6)], rtol=1e-5)


def test_climatology_rejects_hours_it_does_not_have():
    clim = xarray.DataArray(np.zeros((4, 1, 1, 1)), dims=("hour", "dayofyear", "lat", "lon"), coords={"hour": [0, 6, 12, 18], "dayofyear": [1]})
    with pytest.raises((ValueError, IndexError)):
        climatology.at(clim, ["2021-01-01T03"])


# --- scores ---

def test_perfect_forecast(w):
    s = multi_case.score(*world(), w).sel(model="graphcast", lead_hours=[12, 24])
    for name, v in s.items():
        np.testing.assert_allclose(v, 1 if name.endswith("acc") else 0, atol=1e-5, err_msg=name)


def test_known_offset_gives_known_bias_rmse_and_acc(w):
    s = multi_case.score(*world(shift=3.0), w).sel(model="graphcast", region="global", lead_hours=12)
    assert float(s.t2m_bias) == pytest.approx(3, abs=1e-4) and float(s.t2m_rmse) == pytest.approx(3, abs=1e-4)
    assert float(s.z500_bias) == pytest.approx(3 / 9.80665, abs=1e-4)
    # Both components are off by 3: the vector error is 3 * sqrt(2).
    assert float(s.wind10m_vector_rmse) == pytest.approx(3 * 2**0.5, abs=1e-3)
    # Anomaly correlation is not ordinary correlation: that would ignore the offset and be 1.
    # With unit-variance anomalies x and x + 3 the expected value is 1 / sqrt(1 + 9).
    assert float(s.t2m_acc) == pytest.approx(1 / 10**0.5, abs=0.01)


def test_acc_uses_departures_from_climatology_not_raw_values(w):
    forecast, reference, initial, clim = world(noise=50.0)
    plain = multi_case.score(forecast, reference, initial, clim, w).t2m_acc.sel(model="graphcast", region="global")
    big = grid(np.linspace(-1000, 1000, len(LAT))[:, None])  # a large shared pattern, as latitude is for temperature
    shifted = [ds.assign({"2m_temperature": ds["2m_temperature"] + big}) for ds in (forecast, reference)]
    clim = {**clim, "2m_temperature": clim["2m_temperature"] + big}
    again = multi_case.score(*shifted, initial, clim, w).t2m_acc.sel(model="graphcast", region="global")
    assert abs(plain).max() < 0.1
    np.testing.assert_allclose(again, plain, atol=1e-3)


def test_baselines(w):
    forecast, reference, initial, clim = world()
    s = multi_case.score(forecast, reference, initial, clim, w).sel(region="global")
    mean_square = float(metrics.global_mean((reference["2m_temperature"] - 2.0)[1] ** 2)) ** 0.5
    assert float(s.t2m_rmse.sel(model="persistence", lead_hours=12)) == pytest.approx(mean_square, rel=1e-4)
    assert float(s.t2m_rmse.sel(model="climatology", lead_hours=12)) == pytest.approx(
        float(metrics.global_mean(reference["2m_temperature"][1] ** 2)) ** 0.5, rel=1e-4)
    assert np.isnan(s.t2m_acc.sel(model="climatology")).all()  # no anomaly to correlate
    assert np.isnan(s.z500_rmse.sel(lead_hours=[6, 18])).all() and np.isfinite(s.z500_rmse.sel(lead_hours=[12, 24])).all()


def test_wind_scores_equal_the_phase_1_definitions(w):
    forecast, reference, initial, clim = world(noise=0.5)
    new = multi_case.score(forecast, reference, initial, clim, w).sel(model="graphcast", region="global")
    old = metrics.wind_metrics(forecast[[U10, V10]], reference[[U10, V10]])
    for a, b in (("wind10m_speed_mae", "speed_mae"), ("wind10m_speed_rmse", "speed_rmse"), ("wind10m_speed_bias", "speed_bias"),
                 ("wind10m_vector_mae", "vector_mae"), ("wind10m_vector_rmse", "vector_rmse")):
        np.testing.assert_allclose(new[a], old[b], rtol=1e-4, atol=1e-6, err_msg=a)


def test_misaligned_times_are_refused(w):
    forecast, reference, initial, clim = world()
    late = reference.assign_coords(valid_time=reference.valid_time + pd.Timedelta("6h"))
    with pytest.raises(ValueError, match="valid times differ"):
        multi_case.score(forecast, late, initial, clim, w)


# --- statistics: the start date is the sample, not the grid point ---

def test_summary_of_known_numbers():
    s = statistics.summary(np.array([1.0, 2, 3, 4, 100]))
    assert (s["n"], s["mean"], s["median"], s["q25"], s["q75"]) == (5, 22, 3, 2, 4)
    assert s["std"] == pytest.approx(np.std([1, 2, 3, 4, 100], ddof=1))
    assert np.isnan([s["ci_low"], s["ci_high"]]).all()  # five cases are too few for an interval
    s = statistics.summary(np.array([1.0, 2, 3, 4, 5, 6, 7, 100]))
    assert s["ci_low"] < s["mean"] < s["ci_high"]


def test_confidence_interval_has_about_the_right_coverage():
    hits = sum(s["ci_low"] < 0 < s["ci_high"] for s in (statistics.summary(rng.normal(size=24)) for _ in range(300)))
    assert 0.88 < hits / 300 < 0.98


def test_paired_comparison_counts_wins_and_uses_pairs():
    base = rng.normal(10, 5, size=24)  # cases differ far more than the models do
    s = statistics.compare(base - 0.5, base)
    assert s["wins"] == 24 and s["ci_high"] < 0 and s["mean"] == pytest.approx(-0.5)


# --- manifest ---

def test_manifest_matches_its_rule_and_is_balanced():
    listed = cases.load()["cases"]
    t = pd.DatetimeIndex([c["init"] for c in listed])
    assert len({c["id"] for c in listed}) == len(listed) == 24 and t.is_unique
    assert set(t.month) == set(range(1, 13)) and set(t.year) == set(cases.YEARS)
    assert t.sort_values().diff()[1:].min() > pd.Timedelta(hours=6 * cases.STEPS)  # windows do not overlap
    assert [c["season"] for c in listed[:4]] == ["DJF", "MAM", "JJA", "SON"]
    assert cases.REFERENCE_CASE not in {c["init"][:13] for c in listed}


def test_edited_manifest_is_refused(tmp_path, monkeypatch):
    edited = cases.MANIFEST.read_text().replace("2020-01-07T18", "2020-01-08T18")
    (tmp_path / "m.json").write_text(edited)
    monkeypatch.setattr(cases, "MANIFEST", tmp_path / "m.json")
    with pytest.raises(ValueError, match="edited"):
        cases.load()
