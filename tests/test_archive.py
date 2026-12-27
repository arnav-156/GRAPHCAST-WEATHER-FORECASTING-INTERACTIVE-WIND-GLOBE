"""New start dates must get exactly the data preparation Phase 1 had."""
import http.server
import struct
import threading

import numcodecs
import numpy as np
import pandas as pd
import pytest
import xarray

from era5_archive import weatherbench
from experiments import cases
from graphcast_engine import inputs as ginputs
from graphcast_engine import model, paths

PHASE1_INIT = pd.Timestamp(cases.REFERENCE_CASE)
SAVED = cases.INPUTS / f"{cases.case_id(PHASE1_INIT)}.nc"
needs_saved = pytest.mark.skipif(not (SAVED.exists() and paths.ERA5.exists()), reason="needs both copies of 2022-01-01")


@needs_saved
@pytest.mark.assets
def test_archive_inputs_equal_the_phase_1_inputs():
    task = model.load_checkpoint().task_config
    ours = ginputs.prepare(weatherbench.pad_future(xarray.load_dataset(SAVED), 40), task, 40)
    theirs = ginputs.prepare(ginputs.open_era5(paths.ERA5), task, 40)
    for a, b in zip(ours, theirs):
        assert set(a.data_vars) == set(b.data_vars)
        for v in a:
            x, y = a[v].values, b[v].transpose(*a[v].dims).values
            if v == "toa_incident_solar_radiation":  # official formula instead of ERA5's own field
                assert np.abs(x - y).mean() < 1e-4 * y.mean()
            else:
                np.testing.assert_array_equal(x, y, err_msg=v)


@needs_saved
def test_padding_adds_times_but_no_weather():
    two = xarray.load_dataset(SAVED)
    padded = weatherbench.pad_future(two, 40)
    assert padded.sizes["time"] == 42
    assert pd.Timestamp(padded.datetime.values[0, 1]) == PHASE1_INIT
    assert pd.Timestamp(padded.datetime.values[0, -1]) == PHASE1_INIT + pd.Timedelta("10d")
    for v in weatherbench.SURFACE + weatherbench.UPPER:
        assert np.isfinite(padded[v][:, :2].values).all() and np.isnan(padded[v][:, 2:].values).all()


@pytest.fixture
def unreliable_server():
    """Serves one body and hangs up after 300 kB, like the real connection does."""
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            first, last = self.headers["Range"][len("bytes="):].split("-")
            first, last = int(first), min(int(last or len(server.body) - 1), len(server.body) - 1)
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {first}-{last}/{len(server.body)}")
            self.send_header("Content-Length", str(last - first + 1))
            self.end_headers()
            self.wfile.write(server.body[first:min(last + 1, first + 300_000)])

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    server.url = f"http://127.0.0.1:{server.server_port}/chunk"
    yield server
    server.shutdown()


def test_download_survives_dropped_connections(unreliable_server):
    unreliable_server.body = np.random.default_rng(0).bytes(700_000)
    assert weatherbench._get(unreliable_server.url) == unreliable_server.body
    assert weatherbench._get(unreliable_server.url, 1000, 650_000) == unreliable_server.body[1000:650_001]
    unreliable_server.body = np.random.default_rng(0).bytes(4_000_000)  # more hang-ups than fruitless tries allowed
    assert weatherbench._get(unreliable_server.url) == unreliable_server.body


def test_download_gives_up_when_nothing_arrives(monkeypatch):
    monkeypatch.setattr(weatherbench.time, "sleep", lambda s: None)
    with pytest.raises(OSError):
        weatherbench._get("http://127.0.0.1:9/closed")


def test_reading_one_level_equals_decoding_the_whole_chunk(unreliable_server):
    values = np.random.default_rng(0).normal(size=(13, 400, 300)).astype("<f4")
    unreliable_server.body = numcodecs.Blosc(cname="lz4", clevel=5, shuffle=1).encode(values)
    assert struct.unpack("<I", unreliable_server.body[4:8])[0] == values.nbytes
    for level in (0, 7, 12):
        got = weatherbench.read_slab(unreliable_server.url, level * 120_000, 120_000)
        np.testing.assert_array_equal(got, values[level].ravel())


def test_thinning_keeps_every_fourth_point_and_flips_latitude():
    lat, lon = np.linspace(90, -90, 721), np.arange(1440) / 4
    thin = weatherbench._thin(np.broadcast_to(lat[:, None], (721, 1440)))
    np.testing.assert_array_equal(thin[:, 0], weatherbench.LAT)
    np.testing.assert_array_equal(weatherbench._thin(np.broadcast_to(lon, (721, 1440)))[0], weatherbench.LON)


@pytest.mark.parametrize("when", ["2022-01-01T03", "2023-02-01T00", "1950-01-01T00"])
def test_times_outside_the_archive_are_refused(when, monkeypatch):
    monkeypatch.setattr(weatherbench, "_metadata", lambda store: {"2m_temperature/.zarray": {"shape": [1, 721, 1440]}})
    with pytest.raises(ValueError):
        weatherbench.read("2m_temperature", pd.Timestamp(when))


@pytest.mark.network
@pytest.mark.assets
@pytest.mark.skipif(not paths.ERA5.exists(), reason="needs the Phase 1 sample")
def test_live_archive_is_bit_identical_to_the_phase_1_sample():
    when = pd.Timestamp("2022-01-05T06")
    sample = xarray.open_dataset(paths.ERA5).isel(batch=0, time=17)
    assert pd.Timestamp(sample.datetime.values) == when
    np.testing.assert_array_equal(weatherbench.read("10m_u_component_of_wind", when), sample["10m_u_component_of_wind"])
    np.testing.assert_array_equal(weatherbench.read("geopotential", when, 500), sample.geopotential.sel(level=500))
