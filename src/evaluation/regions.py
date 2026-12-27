"""Geographic masks on the 1 degree grid, and area-weighted means over them.

Latitude bands follow WeatherBench 2 (tropics end at 20 degrees, polar caps start
at 60). Continents are land inside Natural Earth's outlines; Russia east of the
Urals (60 E) counts as Asia.
"""
import pathlib

import numpy as np
import xarray

from evaluation.metrics import area_weights

MASKS = pathlib.Path(__file__).resolve().parents[2] / "data/metadata/region_masks.nc"
BANDS = {"global": (-90, 90), "tropics": (-20, 20), "northern_extratropics": (20, 90),
         "southern_extratropics": (-90, -20), "arctic": (60, 90), "antarctic": (-90, -60)}
CONTINENTS = {"north_america": "North America", "south_america": "South America", "europe": "Europe",
              "africa": "Africa", "asia": "Asia", "australia": "Oceania"}


def build_masks(lat, lon) -> xarray.DataArray:
    """Needs cartopy and, once, the network. The result is stored in the repository."""
    import shapely
    from cartopy.io import shapereader

    glat, glon = np.meshgrid(lat, (np.asarray(lon) + 180) % 360 - 180, indexing="ij")
    masks = {name: (glat >= low) & (glat <= high) for name, (low, high) in BANDS.items()}
    path = shapereader.natural_earth("110m", "cultural", "admin_0_countries")
    label = np.full(glat.shape, "", dtype=object)
    for country in shapereader.Reader(path).records():
        inside = shapely.contains_xy(country.geometry, glon, glat)
        label[inside] = country.attributes["CONTINENT"]
    label[(label == "Europe") & ((glon > 60) | (glon < -169))] = "Asia"  # Siberia, across the date line
    label[(label == "Europe") & (glat < 15)] = "South America"  # French Guiana
    masks |= {name: label == continent for name, continent in CONTINENTS.items()}
    return xarray.DataArray(np.stack(list(masks.values())), name="mask", dims=("region", "lat", "lon"),
                            coords={"region": list(masks), "lat": lat, "lon": lon})


def weights() -> xarray.DataArray:
    """(region, lat, lon) cell-area weights that sum to 1 in each region."""
    mask = xarray.load_dataarray(MASKS)
    w = mask * area_weights(mask.lat)
    return w / w.sum(("lat", "lon"))


def mean(field: np.ndarray, w: xarray.DataArray) -> np.ndarray:
    """(time, lat, lon) to (time, region)."""
    return field.reshape(len(field), -1).astype("f8") @ w.values.reshape(len(w), -1).T


if __name__ == "__main__":
    masks = build_masks(np.arange(-90, 91, dtype="f4"), np.arange(360, dtype="f4"))
    masks.astype("i1").to_netcdf(MASKS, encoding={"mask": {"zlib": True}})
    share = (masks * area_weights(masks.lat)).sum(("lat", "lon")) / masks.isel(region=0).size
    print(share.to_series().round(4).to_string())
