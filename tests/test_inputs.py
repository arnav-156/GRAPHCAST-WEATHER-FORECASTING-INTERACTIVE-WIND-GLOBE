"""What the model is, and is not, given. Needs the downloaded assets."""
import numpy as np
import pytest

from graphcast_engine import inputs as ginputs
from graphcast_engine import model, paths

pytestmark = [pytest.mark.assets,
              pytest.mark.skipif(not (paths.ERA5.exists() and paths.PARAMS.exists()), reason="assets not downloaded")]
STEPS = 2


@pytest.fixture(scope="module")
def ckpt():
    return model.load_checkpoint()


@pytest.fixture(scope="module")
def era5():
    return ginputs.open_era5(paths.ERA5)


@pytest.fixture(scope="module")
def prepared(era5, ckpt):
    return ginputs.prepare(era5, ckpt.task_config, STEPS)


def test_checkpoint_is_graphcast_small(ckpt):
    assert ckpt.model_config.resolution == 1.0
    assert ckpt.model_config.mesh_size == 5
    assert len(ckpt.task_config.pressure_levels) == 13
    # The description also says "37 pressure levels"; that is an upstream typo, the config has 13.
    assert "Low resolution version of the GraphCast model" in ckpt.description
    assert "1979 to 2015" in ckpt.description


def test_sample_covers_ten_days_of_verification(era5, ckpt):
    ginputs.validate(era5, ckpt.task_config)
    assert era5.sizes["time"] == ginputs.NUM_INPUT_FRAMES + 40
    assert (era5.sizes["lat"], era5.sizes["lon"]) == (181, 360)


def test_inputs_are_exactly_the_two_observed_frames(era5, ckpt, prepared):
    x, _, _ = prepared
    hours = (x.time.values / np.timedelta64(1, "h")).tolist()
    assert hours == [-6, 0]
    for name in ckpt.task_config.target_variables:
        np.testing.assert_array_equal(x[name].values, era5[name].isel(time=slice(0, 2)).values)


def test_template_is_all_nan_with_the_right_lead_times(prepared):
    _, template, forcings = prepared
    expected = [6 * (i + 1) for i in range(STEPS)]
    for ds in (template, forcings):
        assert (ds.time.values / np.timedelta64(1, "h")).tolist() == expected
    assert all(bool(template[v].isnull().all()) for v in template)


def test_forcings_hold_only_sun_and_calendar(prepared):
    assert set(prepared[2].data_vars) == {
        "toa_incident_solar_radiation", "year_progress_sin", "year_progress_cos",
        "day_progress_sin", "day_progress_cos"}


def test_changing_future_weather_changes_nothing_the_model_sees(era5, ckpt, prepared):
    future = era5.time > era5.time[ginputs.NUM_INPUT_FRAMES - 1]
    tampered = era5.assign({v: era5[v].where(~future, 1e6) for v in ckpt.task_config.target_variables})
    for original, again in zip(prepared, ginputs.prepare(tampered, ckpt.task_config, STEPS)):
        assert original.compute().equals(again.compute())


def test_bad_requests_are_rejected(era5, ckpt):
    with pytest.raises(ValueError, match="steps"):
        ginputs.prepare(era5, ckpt.task_config, 41)
    with pytest.raises(ValueError, match="missing variables"):
        ginputs.prepare(era5.drop_vars("2m_temperature"), ckpt.task_config, 1)
    with pytest.raises(ValueError, match="ascending"):
        ginputs.prepare(era5.isel(lat=slice(None, None, -1)), ckpt.task_config, 1)
