"""ERA5 for any start date from WeatherBench 2, identical to DeepMind's sample.

The Phase 1 sample is every 4th point of the 0.25 degree ERA5 grid, not an area
average: `tests/test_archive.py` checks that this module reproduces it bit for bit.
WeatherBench 2's ready-made 360x181 dataset is area averaged, so it is not used.

Chunks hold one time and all 13 levels. When only one level is needed, just its
compressed blocks are downloaded (HTTP Range on blosc blocks).
"""
import functools
import http.client
import json
import struct
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numcodecs
import numpy as np
import pandas as pd
import xarray

BASE = "https://storage.googleapis.com/weatherbench2/datasets/"
ERA5 = BASE + "era5/1959-2023_01_10-wb13-6h-1440x721.zarr"
CLIMATOLOGY = BASE + "era5-hourly-climatology/1990-2017_6h_1440x721.zarr"
EPOCH = pd.Timestamp("1959-01-01")
LAST = pd.Timestamp("2023-01-10T18")
LEVELS = [50, 100, 150, 200, 250, 300, 400, 500, 600, 700, 850, 925, 1000]
STRIDE = 4  # 0.25 to 1 degree
STEP = pd.Timedelta("6h")

SURFACE = ["2m_temperature", "mean_sea_level_pressure", "10m_v_component_of_wind",
           "10m_u_component_of_wind", "total_precipitation_6hr"]
UPPER = ["temperature", "geopotential", "u_component_of_wind", "v_component_of_wind",
         "vertical_velocity", "specific_humidity"]
STATIC = ["geopotential_at_surface", "land_sea_mask"]
LAT = np.arange(-90, 91, dtype="f4")
LON = np.arange(360, dtype="f4")


def _get(url: str, first: int = 0, last: int | None = None) -> bytes:
    """Bytes first..last. A dropped connection continues where it stopped; ten in a row without data fail."""
    body, fruitless = bytearray(), 0
    while fruitless < 10:
        start = first + len(body)
        request = urllib.request.Request(url, headers={"Range": f"bytes={start}-{'' if last is None else last}"})
        try:
            with urllib.request.urlopen(request, timeout=60) as r:
                if r.status != 206:
                    raise OSError(f"server ignored Range (status {r.status})")
                total = int(r.headers["Content-Range"].split("/")[1])
                while piece := r.read(1 << 18):
                    body += piece
            if first + len(body) >= min(total, total if last is None else last + 1):
                return bytes(body)
            error = "connection closed early"
        except urllib.error.HTTPError as e:
            if e.code in (404, 416):
                raise
            error = e
        except (OSError, http.client.HTTPException) as e:
            error = e
        fruitless = 0 if first + len(body) > start else fruitless + 1
        time.sleep(min(2 ** fruitless - 1, 30))
    raise OSError(f"{url}: {error}")


@functools.cache
def _metadata(store: str) -> dict:
    return json.loads(_get(store + "/.zmetadata"))["metadata"]


def read_slab(url: str, start: int, count: int) -> np.ndarray:
    """float32 values [start, start + count) of a blosc chunk, downloading only their blocks."""
    head = _get(url, 0, 16383)
    _, _, _, typesize, nbytes, blocksize, cbytes = struct.unpack("<BBBBIII", head[:16])
    nblocks = -(-nbytes // blocksize)
    if 16 + 4 * nblocks > len(head) or typesize != 4:
        raise ValueError(f"unexpected blosc header in {url}")
    offsets = np.frombuffer(head, "<u4", nblocks, 16)
    # Blocks are compressed in parallel, so their order in the file is not guaranteed.
    ends = {o: e for o, e in zip(np.sort(offsets), [*np.sort(offsets)[1:], cbytes])}
    wanted = offsets[start * 4 // blocksize: ((start + count) * 4 - 1) // blocksize + 1]
    first, last = int(wanted.min()), int(max(ends[o] for o in wanted)) - 1
    buffer = bytearray(cbytes)
    buffer[:len(head)] = head
    buffer[first:last + 1] = _get(url, first, last)
    return np.frombuffer(numcodecs.blosc.decompress_partial(bytes(buffer), start, count), "<f4")


def _thin(field: np.ndarray) -> np.ndarray:
    """(..., 721 north to south, 1440) to (..., 181 south to north, 360)."""
    return field[..., ::STRIDE, ::STRIDE][..., ::-1, :].copy()  # a view would keep the full grid in memory


def read(var: str, when: pd.Timestamp | None = None, level: int | None = None) -> np.ndarray:
    """One variable at one time: (lat, lon), or (level, lat, lon) if `level` is None and it has levels."""
    z = _metadata(ERA5)[f"{var}/.zarray"]
    if when is None:
        key = "0.0"
    else:
        if not EPOCH <= when <= LAST or (when - EPOCH) % STEP:
            raise ValueError(f"{when} is not a 6-hourly time in the archive")
        key = ".".join([str((when - EPOCH) // STEP), *["0"] * (len(z["shape"]) - 1)])
    url = f"{ERA5}/{var}/{key}"
    if level is not None:
        n = 721 * 1440
        return _thin(read_slab(url, LEVELS.index(level) * n, n).reshape(721, 1440))
    raw = numcodecs.get_codec(z["compressor"]).decode(_get(url))
    return _thin(np.frombuffer(raw, z["dtype"]).reshape([c for c in z["chunks"] if c != 1]))


def _map(function, jobs, workers=6):
    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(lambda job: function(*job), jobs))


def inputs(init: pd.Timestamp) -> xarray.Dataset:
    """The two states GraphCast starts from, in the schema of DeepMind's sample. No later weather."""
    times = [init - STEP, init]
    jobs = [(v, t) for v in SURFACE + UPPER for t in times] + [(v,) for v in STATIC]
    fields = dict(zip(jobs, _map(read, jobs)))
    data = {v: (("batch", "time", *(("level",) if v in UPPER else ()), "lat", "lon"),
                np.stack([fields[v, t] for t in times])[None]) for v in SURFACE + UPPER}
    data |= {v: (("lat", "lon"), fields[v,]) for v in STATIC}
    return xarray.Dataset(data, coords={
        "lat": LAT, "lon": LON, "level": np.array(LEVELS, "i4"),
        "time": pd.to_timedelta([0, 6], "h"), "datetime": (("batch", "time"), [times])})


def pad_future(two_frames: xarray.Dataset, steps: int) -> xarray.Dataset:
    """Adds `steps` empty (NaN) frames, so the forecast code gets times and no weather."""
    lead = STEP * np.arange(two_frames.sizes["time"] + steps)
    start = pd.Timestamp(two_frames.datetime.values[0, 0])
    padded = two_frames.drop_vars("datetime").reindex(time=lead)
    return padded.assign_coords(datetime=(("batch", "time"), [start + lead]))


def reference(init: pd.Timestamp, steps: int, surface: list[str], upper: list[tuple[str, int]],
              upper_every: int = 2) -> xarray.Dataset:
    """What happened: verification only. `upper` fields are read every `upper_every` steps."""
    def when(step):
        return init + step * STEP

    leads = np.arange(1, steps + 1)
    upper_leads = leads[leads % upper_every == 0]
    jobs = [(v, when(k)) for v in surface for k in leads]
    jobs += [(v, when(k), level) for v, level in upper for k in upper_leads]
    fields = dict(zip(jobs, _map(read, jobs)))
    data = {v: (("time", "lat", "lon"), np.stack([fields[v, when(k)] for k in leads])) for v in surface}
    data |= {f"{v}_{level}": (("upper_time", "lat", "lon"), np.stack([fields[v, when(k), level] for k in upper_leads]))
             for v, level in upper}
    return xarray.Dataset(data, coords={
        "lat": LAT, "lon": LON, "time": leads * STEP, "upper_time": upper_leads * STEP,
        "valid_time": ("time", [when(k) for k in leads])})


def climatology(variables: list[tuple[str, int | None]], days: list[int]) -> xarray.Dataset:
    """1990-2017 mean by hour (0, 6, 12, 18) and day of year, on the same thinned grid."""
    n = 721 * 1440
    per_hour, per_day = 3, 3  # chunk shape, checked below

    def one(var, level, hour, day):
        z = _metadata(CLIMATOLOGY)[f"{var}/.zarray"]
        if z["chunks"][:2] != [per_hour, per_day]:
            raise ValueError(f"{var}: unexpected chunks {z['chunks']}")
        key = [hour // per_hour, (day - 1) // per_day, *([LEVELS.index(level)] if level else []), 0, 0]
        slot = (hour % per_hour) * per_day + (day - 1) % per_day
        return _thin(read_slab(f"{CLIMATOLOGY}/{var}/{'.'.join(map(str, key))}", slot * n, n).reshape(721, 1440))

    jobs = [(v, level, h, d) for v, level in variables for h in range(4) for d in days]
    fields = dict(zip(jobs, _map(one, jobs)))
    return xarray.Dataset(
        {f"{v}_{level}" if level else v: (("hour", "dayofyear", "lat", "lon"), np.stack(
            [np.stack([fields[v, level, h, d] for d in days]) for h in range(4)])) for v, level in variables},
        coords={"hour": [0, 6, 12, 18], "dayofyear": days, "lat": LAT, "lon": LON})
