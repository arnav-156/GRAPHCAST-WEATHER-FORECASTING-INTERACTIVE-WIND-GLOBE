# Data and model provenance

Everything comes from DeepMind's public bucket `gs://dm_graphcast` via
`python scripts/download_assets.py`. Each file is checked against the size and md5
that Google Cloud Storage publishes; the results are in `data/metadata/manifest.json`.

| Local path | Source object (under `graphcast/`) | Bytes | md5 (base64) |
|---|---|---:|---|
| `models/graphcast_small/params.npz` | `params/GraphCast_small - ERA5 1979-2015 - resolution 1.0 - pressure levels 13 - mesh 2to5 - precipitation input and output.npz` | 144,041,078 | `P1mpXrkp4g+QadUm53CrRQ==` |
| `models/normalization/mean_by_level.nc` | `stats/mean_by_level.nc` | 5,776 | `7oRQdg7rjxivZKfgooIJ4A==` |
| `models/normalization/stddev_by_level.nc` | `stats/stddev_by_level.nc` | 5,776 | `IufRTNuF8VoLEvuMiPfyuA==` |
| `models/normalization/diffs_stddev_by_level.nc` | `stats/diffs_stddev_by_level.nc` | 4,416 | `THJe+y35LXDTIEguPpmMig==` |
| `data/raw/source-era5_date-2022-01-01_res-1.0_levels-13_steps-40.nc` | `dataset/` same name | 920,064,116 | `3K1KB3KI0Cii70aB7k0U1g==` |

`frontend/public/coastline.json` is Natural Earth 1:110m coastline (public domain).

## Licences

- **Model weights: CC BY-NC-SA 4.0. Non-commercial use only.** Copy in `models/LICENSE`.
- GraphCast code: Apache 2.0.
- ERA5: © ECMWF, CC BY 4.0. Source www.ecmwf.int. Data were subset and regridded to 1° by DeepMind.
  ECMWF does not accept any liability for errors or omissions in the data.

Weights, ERA5 files and forecasts are git-ignored.
