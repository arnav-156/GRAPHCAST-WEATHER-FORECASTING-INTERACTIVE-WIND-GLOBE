import { useEffect, useMemo, useRef, useState } from "react";
import { ErrorChart, type MetricRow } from "./ErrorChart.tsx";
import { ERROR_MAX, ERROR_RAMP, Globe, type Mode, PARTICLE_TIME_FACTOR, SPEED_MAX, SPEED_RAMP } from "./globe.ts";
import { directionFrom, type Grid, WindField } from "./wind.ts";

interface Meta {
  model: string;
  initialization_time: string;
  steps: number;
  valid_times: string[];
  grid: Grid;
  wind_scale: number;
  device: { platform: string; kind: string };
  seconds_total_inference: number;
}
interface Data {
  meta: Meta;
  forecast: WindField;
  era5: WindField;
  coast: GeoJSON.FeatureCollection;
  metrics: MetricRow[];
}

async function get(url: string): Promise<Response> {
  const r = await fetch(url);
  if (!r.ok) throw new Error((await r.json().catch(() => null))?.detail ?? `${url} returned ${r.status}`);
  return r;
}

async function load(): Promise<Data> {
  const [meta, forecast, era5, coast, metrics] = await Promise.all([
    get("/api/forecast").then((r) => r.json()),
    get("/api/wind/forecast").then((r) => r.arrayBuffer()),
    get("/api/wind/era5").then((r) => r.arrayBuffer()),
    get("/coastline.json").then((r) => r.json()),
    get("/api/metrics").then((r) => r.json()),
  ]);
  const field = (b: ArrayBuffer) => new WindField(new Int16Array(b), meta.grid, meta.wind_scale);
  return { meta, forecast: field(forecast), era5: field(era5), coast, metrics };
}

export function App() {
  const [data, setData] = useState<Data>();
  const [error, setError] = useState("");
  useEffect(() => {
    load().then(setData, (e: Error) => setError(e.message));
  }, []);
  if (error) return <p className="status" role="alert">Could not load the forecast. {error}</p>;
  if (!data) return <p className="status">Loading forecast…</p>;
  return <Dashboard {...data} />;
}

const utc = (ms: number) =>
  new Date(ms).toLocaleString("en-GB", { timeZone: "UTC", weekday: "short", day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }) + " UTC";
const COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"];
const MODES: [Mode, string][] = [["forecast", "GraphCast"], ["era5", "ERA5"], ["error", "Error"]];

function Dashboard({ meta, forecast, era5, coast, metrics }: Data) {
  const host = useRef<HTMLDivElement>(null);
  const globe = useRef<Globe>(null);
  const [time, setTime] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [rate, setRate] = useState(2);
  const [mode, setMode] = useState<Mode>("forecast");
  const [particles, setParticles] = useState(6000);
  const [spin, setSpin] = useState(false);
  const [hover, setHover] = useState<{ lat: number; lon: number } | null>(null);

  useEffect(() => {
    const g = new Globe(host.current!, forecast, era5, coast);
    g.onTime = setTime;
    g.onHover = setHover;
    globe.current = g;
    return () => g.dispose();
  }, [forecast, era5, coast]);
  useEffect(() => globe.current!.setParticleCount(particles), [particles, forecast]);
  useEffect(() => {
    const g = globe.current!;
    g.playing = playing;
    g.stepsPerSecond = rate;
    g.mode = mode;
    g.controls.autoRotate = spin;
  }, [playing, rate, mode, spin]);

  const seek = (t: number) => {
    const clamped = Math.min(Math.max(t, 0), meta.steps);
    globe.current!.time = clamped;
    setTime(clamped);
  };
  const step = (direction: 1 | -1) => {
    setPlaying(false);
    seek(direction > 0 ? Math.floor(time + 1.001) : Math.ceil(time - 1.001));
  };

  const lead = time * 6;
  const init = Date.parse(meta.valid_times[0]);
  const onFrame = Math.abs(time - Math.round(time)) < 1e-6;
  const provenance = time === 0
    ? "ERA5 analysis the model started from"
    : onFrame ? "Model output at this step" : `Interpolated between +${Math.floor(time) * 6} h and +${Math.floor(time) * 6 + 6} h`;

  return (
    <div className="app">
      <div className="globe" ref={host} role="img" aria-label="Globe showing 10 metre wind. Drag to rotate, scroll to zoom." />

      <section className="panel info">
        <h1>Global wind forecast</h1>
        <p className="badge">Historical forecast, {new Date(init).toLocaleString("en-GB", { timeZone: "UTC", month: "long", year: "numeric" })}. Not live weather.</p>
        <div className="segmented" role="group" aria-label="Wind field shown">
          {MODES.map(([m, label]) => <button key={m} aria-pressed={mode === m} onClick={() => setMode(m)}>{label}</button>)}
        </div>
        <Legend mode={mode} />
        <Readout point={hover} time={time} forecast={forecast} era5={era5} />
        <dl>
          <dt>Model</dt><dd>GraphCast small, 1°</dd>
          <dt>Started from</dt><dd>{utc(init)}</dd>
          <dt>Horizon</dt><dd>{meta.steps * 6 / 24} days, {meta.steps} steps of 6 h</dd>
          <dt>Computed on</dt><dd>{meta.device.platform.toUpperCase()} in {Math.round(meta.seconds_total_inference / 60)} min</dd>
        </dl>
        <label className="row">Particles
          <input type="range" min={1000} max={12000} step={1000} value={particles} onChange={(e) => setParticles(+e.target.value)} />
          <output>{particles.toLocaleString("en")}</output>
        </label>
        <label className="row"><input type="checkbox" checked={spin} onChange={(e) => setSpin(e.target.checked)} /> Rotate globe</label>
        <p className="note">Particles follow the {mode === "era5" ? "ERA5" : "GraphCast"} 10 m wind, sped up {PARTICLE_TIME_FACTOR.toLocaleString("en")}×.</p>
      </section>

      <section className="panel evaluation">
        <h2>Error against ERA5</h2>
        <ErrorChart rows={metrics} leadHours={lead} />
      </section>

      <section className="panel timeline">
        <div className="buttons">
          <button onClick={() => step(-1)} disabled={time <= 0} aria-label="Previous 6-hour step">‹</button>
          <button className="play" onClick={() => setPlaying(!playing)}>{playing ? "Pause" : "Play"}</button>
          <button onClick={() => step(1)} disabled={time >= meta.steps} aria-label="Next 6-hour step">›</button>
          <select aria-label="Playback speed" value={rate} onChange={(e) => setRate(+e.target.value)}>
            {[0.5, 1, 2, 4].map((r) => <option key={r} value={r}>{r * 6} h/s</option>)}
          </select>
        </div>
        <div className="scrub">
          <div className="when">
            <strong>{utc(init + lead * 3.6e6)}</strong>
            <span>+{lead.toFixed(0)} h</span>
            <span className="provenance">{provenance}</span>
          </div>
          <input type="range" aria-label="Forecast lead time" aria-valuetext={`plus ${lead.toFixed(0)} hours`}
            min={0} max={meta.steps} step={playing ? "any" : 1} value={time}
            onChange={(e) => { setPlaying(false); seek(+e.target.value); }} />
          <div className="days" aria-hidden="true">
            {Array.from({ length: meta.steps / 4 + 1 }, (_, d) => <span key={d}>{d ? d : "Start"}</span>)}
          </div>
        </div>
      </section>
    </div>
  );
}

function Legend({ mode }: { mode: Mode }) {
  const error = mode === "error";
  return (
    <figure className="legend">
      <figcaption>{error ? "Forecast wind speed minus ERA5 (m/s)" : "Wind speed at 10 m (m/s)"}</figcaption>
      <div style={{ background: `linear-gradient(90deg, ${(error ? ERROR_RAMP : SPEED_RAMP).join(",")})` }} />
      <p>{(error ? [`≤ −${ERROR_MAX}`, "too weak", "0", "too strong", `≥ ${ERROR_MAX}`] : ["0", "5", "10", "15", "20", `≥ ${SPEED_MAX}`]).map((t) => <span key={t}>{t}</span>)}</p>
    </figure>
  );
}

function Readout({ point, time, forecast, era5 }: { point: { lat: number; lon: number } | null; time: number; forecast: WindField; era5: WindField }) {
  const describe = (field: WindField) => {
    if (!point) return "–";
    const uv = [0, 0];
    field.sample(time, point.lat, point.lon, uv);
    return `${Math.hypot(uv[0], uv[1]).toFixed(1)} m/s from ${COMPASS[Math.round(directionFrom(uv[0], uv[1]) / 45) % 8]}`;
  };
  const place = useMemo(() => point && `${Math.abs(point.lat).toFixed(1)}°${point.lat < 0 ? "S" : "N"} ${Math.abs(point.lon).toFixed(1)}°${point.lon < 0 ? "W" : "E"}`, [point]);
  return (
    <dl className="readout">
      <dt>Location</dt><dd>{place ?? "Point at the globe"}</dd>
      <dt>GraphCast</dt><dd>{describe(forecast)}</dd>
      <dt>ERA5</dt><dd>{describe(era5)}</dd>
    </dl>
  );
}
