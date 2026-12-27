# Phase 2 data strategy

## Source

WeatherBench 2, `gs://weatherbench2/datasets/era5/1959-2023_01_10-wb13-6h-1440x721.zarr`: ERA5 every
6 hours from 1959 to 10 January 2023, 0.25 degrees, 13 levels, public without an account.
Contains Copernicus Climate Change Service information (ERA5, CC BY 4.0).

| Considered | Decision |
|---|---|
| WeatherBench 2, 0.25 degrees | **used**: every 4th point is bit-identical to the Phase 1 sample |
| WeatherBench 2, 1 degree (`360x181 ... conservative`) | rejected: area averaged, not what the model was given in Phase 1 |
| Copernicus Climate Data Store | not needed: requires an account and key, and holds the same ERA5 |

## Why the 1 degree version was rejected

It has the right grid, names and levels, so nothing would have failed. But compared with the Phase 1
sample at 2022-01-01 00 and 06 UTC it differs by (area-weighted RMS):

| Field | Difference | Share of the field's spatial spread |
|---|---:|---:|
| 10 m u wind | 0.31 m/s | 6% |
| 2 m temperature | 0.47 K | 3% |
| 6-hour precipitation | 0.6 mm | 25% |
| Vertical velocity | 0.07 Pa/s | 40% |

The Phase 1 sample is every 4th point of the 0.25 degree grid. Taking those points gives zero difference.

## Compatibility, checked

| Check | Result |
|---|---|
| Names, units, 13 levels | identical |
| Latitude | archive runs north to south; flipped to -90..90 |
| Longitude | 0..359 in both |
| Model inputs for 2022-01-01 06 UTC | 17 of 18 variables bit-identical to Phase 1 |
| Sunlight at the top of the atmosphere | not in the archive; computed with GraphCast's own formula, mean difference 0.004% |

## Keeping the future out

Inputs and verification data are separate files made by separate scripts. An input file holds only the two
observed frames. Later frames given to the model contain times and NaN.

## Climatology

`1990-2017_6h_1440x721.zarr` from WeatherBench 2: mean by hour and day of the year, smoothed over neighbouring
days. It ends before the first start date. We take the same grid points for every 10th day and interpolate
linearly; the wrap from December to January and day 366 are handled in `src/evaluation/climatology.py`.
Wind speed has its own climatology, because average speed is not the speed of the average wind.

## Size

One case needs about 475 MB of inputs and 670 MB of verification data, stored as about 30 MB and 80 MB.
Only the needed level is downloaded for verification, by reading single compressed blocks.
