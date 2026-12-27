# Phase 2 limitations

**What the 24 dates can and cannot show**
- They cover 2018 to 2022, two per calendar month. They say nothing certain about other years, or about rare events.
- Six dates per season is too few to compare seasons, and no interval is given for them.
- Start dates are at least 16 days apart, but slow patterns such as El Niño link them. The intervals may be slightly
  too narrow.
- Neighbouring grid points and lead times are strongly related. They are never counted as separate samples.
- Many regions, days and fields are compared. Some of the secondary results will look clear by chance. Only the global
  10 m wind result was fixed in advance.

**What the scores mean**
- ERA5 is both the starting point and the truth. The scores measure agreement with ERA5, not with weather stations.
- Climatology wins on error at day 10 partly because it never predicts a storm. A smaller error does not make it a more
  useful forecast; the correlation tables show what information is left.
- Climatology covers 1990 to 2017 and is not adjusted for warming. It is about 0.4 K too cold for 2018 to 2022, which
  slightly flatters GraphCast in the temperature comparison.
- Climatology is interpolated from every tenth day. On days left out, this changed wind speed by 0.012 m/s RMS.
- No comparison was made with an operational weather model or with published GraphCast scores.

**Model and data**
- GraphCast small, 1 degree. Results do not carry over to the 0.25 degree model.
- The model is deterministic and gives no probability.
- Rain, humidity and upper levels other than 850 and 500 hPa were forecast but not saved or scored.
- Sunlight comes from GraphCast's own formula, because the archive does not hold it (0.004% mean difference).

**Computing**
- Two GPU runs of one date are not identical; day 10 scores move by up to 2.2%.
- The GPU works only with one XLA feature switched off, and with NVIDIA driver 610.91. The cause of the crash was
  narrowed down to a driver call but not proven.
- All times were measured while other jobs used the computer.
- The run records name commit `d099af2-dirty`: Phase 2 code was not committed when the forecasts were made.
- Tested on one computer and one Chromium browser.
