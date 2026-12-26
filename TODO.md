# TODO

Nothing here blocks the local demo. In order of value:

- [ ] Score more initialization dates. One date is a case study; average skill needs dozens. Every ERA5
      sample in the public bucket starts on 2022-01-01, so this needs data from WeatherBench 2 or CDS.
- [ ] Try the GPU under WSL2. 4 GB of video memory may not be enough; the CPU run peaked at 2.1 GB of RAM.
- [ ] Time the forecast on an idle machine. Current runtimes were measured with all CPU cores busy.
- [ ] Add a climatology baseline and anomaly correlation.
- [ ] Try the page in Firefox and Safari, and on a real phone.
