# TODO

Nothing here blocks the local demo or the 24-date evaluation. In order of value:

- [ ] Compare with published GraphCast small or operational forecast scores on the same dates (WeatherBench 2 has some).
- [ ] Add start dates. Seasons need at least eight each before an interval means anything; add them by extending the
      rule in `src/experiments/cases.py`, never by hand.
- [ ] Test why climatology wins at day 10: smooth the forecast and see whether its error drops below the average's.
- [ ] Time CPU and GPU on an idle machine.
- [ ] Try the page in Firefox and Safari, and on a real phone.

Done in Phase 2: more start dates, climatology, anomaly correlation, GPU under WSL2.
