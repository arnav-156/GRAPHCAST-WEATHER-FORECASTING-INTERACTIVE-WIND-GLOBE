import { useEffect, useRef, useState } from "react";
import { get } from "./api.ts";
import { LineChart } from "./LineChart.tsx";
import { type Analysis as Results, improvement, MODEL_LABEL, MODELS, type Model, summarySeries, ticks, verdict } from "./results.ts";

const FIELDS: [string, string, string][] = [
  ["wind10m_speed", "10 m wind speed", "m/s"], ["wind10m_vector", "10 m wind vector", "m/s"], ["wind850_vector", "850 hPa wind vector", "m/s"],
  ["t2m", "2 m temperature", "K"], ["mslp", "Sea-level pressure", "hPa"], ["z500", "500 hPa height", "m"], ["t850", "850 hPa temperature", "K"],
];
const SCORES: [string, string][] = [["mae", "Mean absolute error"], ["rmse", "RMSE"], ["bias", "Bias"], ["acc", "Anomaly correlation"]];
const REGIONS: [string, string][] = [
  ["global", "Global"], ["tropics", "Tropics"], ["northern_extratropics", "Northern Hemisphere >20°"], ["southern_extratropics", "Southern Hemisphere >20°"],
  ["arctic", "Arctic"], ["antarctic", "Antarctic"], ["north_america", "North America"], ["south_america", "South America"],
  ["europe", "Europe"], ["africa", "Africa"], ["asia", "Asia"], ["australia", "Australia and Oceania"],
];
const DAYS = [1, 2, 3, 5, 7, 10];
const SEASONS = ["DJF", "MAM", "JJA", "SON"];

export function Analysis({ coast, onOpen }: { coast: GeoJSON.FeatureCollection; onOpen: (id: string) => void }) {
  const [field, setField] = useState("wind10m_speed");
  const [score, setScore] = useState("mae");
  const [region, setRegion] = useState("global");
  const [baseline, setBaseline] = useState<Model>("persistence");
  const [day, setDay] = useState(5);
  const [data, setData] = useState<Results>();
  const [error, setError] = useState("");

  const usable = field.endsWith("vector") && score === "bias" ? "mae" : score; // a vector error has no sign
  useEffect(() => {
    let current = true;
    get(`/api/analysis/${field}_${usable}`).then((r) => r.json()).then(
      (d) => { if (current) { setData(d); setError(""); } }, (e: Error) => { if (current) setError(e.message); });
    return () => { current = false; };
  }, [field, usable]);

  if (error) return <main className="analysis"><p role="alert">{error}</p></main>;
  if (!data) return <main className="analysis"><p>Loading results…</p></main>;
  const unit = usable === "acc" ? "" : FIELDS.find(([f]) => f === field)![2];
  const isError = usable === "mae" || usable === "rmse";
  const select = (label: string, value: string, set: (v: string) => void, options: string[][]) => (
    <label>{label} <select value={value} onChange={(e) => set(e.target.value)}>{options.map(([v, text]) => <option key={v} value={v}>{text}</option>)}</select></label>
  );

  return (
    <main className="analysis">
      <p className="badge">{data.n} of {data.planned} planned start dates finished, 2018 to 2022. Historical forecasts scored against ERA5.</p>
      <div className="filters">
        {select("Variable", field, setField, FIELDS)}
        {select("Score", usable, setScore, SCORES.filter(([s]) => !(s === "bias" && field.endsWith("vector"))))}
        {select("Region", region, setRegion, REGIONS)}
        {select("Compare with", baseline, (v) => setBaseline(v as Model), MODELS.slice(1).map((m) => [m, MODEL_LABEL[m]]))}
        {select("Day", String(day), (v) => setDay(+v), DAYS.map((d) => [String(d), String(d)]))}
      </div>

      <section className="panel">
        <h2>Average over start dates</h2>
        <LineChart series={summarySeries(data, region)} unit={unit} at={day * 24} width={560} height={260} label="Average score by forecast day for GraphCast and both baselines" />
        <p className="note">{data.n < 8 ? `Mean of ${data.n} start dates, too few for an interval.` : `Bands and brackets: 95% interval of the mean over ${data.n} start dates.`}{usable === "acc" && " Climatology has no anomaly, so no correlation."}</p>
      </section>

      <section className="panel">
        <h2>Each start date, day {day}, global</h2>
        <CaseChart data={data} day={day} unit={unit} onOpen={onOpen} />
      </section>

      {isError && <section className="panel">
        <h2>Less error than {MODEL_LABEL[baseline].toLowerCase()}, by region</h2>
        <table className="regions">
          <thead><tr><th>Region</th>{DAYS.map((d) => <th key={d}>Day {d}</th>)}</tr></thead>
          <tbody>{REGIONS.map(([r, name]) => (
            <tr key={r} className={r === region ? "chosen" : ""}><td>{name}</td>{DAYS.map((d) => {
              const gain = improvement(data, r, d * 24, baseline), v = verdict(data, r, d * 24, baseline);
              return <td key={d} className={v}>{gain === null ? "–" : `${gain > 0 ? "+" : ""}${gain.toFixed(0)}%`}{v === "worse" ? " ▼" : v === "unclear" ? " ?" : ""}</td>;
            })}</tr>
          ))}</tbody>
        </table>
        <p className="note">Positive: GraphCast has the smaller error. ▼ worse than the baseline. ? not certain with this many start dates.</p>
      </section>}

      <section className="panel">
        <h2>Where 10 m wind errors are largest, day {day}</h2>
        <ErrorMap day={day} coast={coast} />
      </section>
    </main>
  );
}

function CaseChart({ data, day, unit, onOpen }: { data: Results; day: number; unit: string; onOpen: (id: string) => void }) {
  const rows = data.cases.filter((r) => r.lead_hours === day * 24);
  const ids = [...new Map(rows.map((r) => [r.case, r.season]))].sort((a, b) => SEASONS.indexOf(a[1]) - SEASONS.indexOf(b[1]) || a[0].localeCompare(b[0]));
  if (!ids.length) return <p className="note">No data for this selection.</p>;
  const W = 560, H = 260, L = 34, R = 10, T = 10, B = 40;
  const values = rows.map((r) => r.value), axis = ticks(Math.min(0, ...values), Math.max(...values));
  const y = (v: number) => H - B - ((v - axis[0]) / (axis[axis.length - 1] - axis[0])) * (H - T - B);
  const slot = (W - L - R) / ids.length;
  return (
    <>
      <svg viewBox={`0 0 ${W} ${H}`} role="group" aria-label="Score of each start date, grouped by season">
        {axis.map((v) => <g key={v}><line x1={L} x2={W - R} y1={y(v)} y2={y(v)} className="grid" /><text x={L - 6} y={y(v) + 3} textAnchor="end">{v}</text></g>)}
        {SEASONS.map((s) => {
          const at = ids.flatMap(([, season], i) => (season === s ? [i] : []));
          return at.length > 0 && <text key={s} x={L + (at[0] + at.length / 2) * slot} y={H - 8} textAnchor="middle">{s}</text>;
        })}
        {ids.map(([id], i) => {
          const mine = rows.filter((r) => r.case === id), date = `${id.slice(4, 8)}-${id.slice(8, 10)}-${id.slice(10, 12)}`;
          const text = `${date}: ${mine.map((r) => `${MODEL_LABEL[r.model]} ${r.value.toFixed(2)} ${unit}`).join(", ")}`;
          return (
            <g key={id} className="case" role="button" tabIndex={0} aria-label={`${text}. Open on the globe`} onClick={() => onOpen(id)}
              onKeyDown={(e) => { if (e.key === "Enter") onOpen(id); }}>
              <title>{text}</title>
              <rect x={L + i * slot} y={T} width={slot} height={H - T - B} />
              {mine.map((r) => <circle key={r.model} cx={L + (i + 0.5) * slot} cy={y(r.value)} r={4} className={r.model} />)}
              <text x={L + (i + 0.5) * slot} y={H - 24} textAnchor="middle">{`’${id.slice(6, 8)}`}</text>
            </g>
          );
        })}
      </svg>
      <p className="note">Grouped by season of the start date; label is the year. Select a date to open it on the globe.</p>
    </>
  );
}

const MAP_MAX = 12; // m/s, one scale for every day and both forecasts
const RAMP = [[20, 24, 31], [23, 87, 172], [51, 140, 237], [190, 220, 255]];

function ErrorMap({ day, coast }: { day: number; coast: GeoJSON.FeatureCollection }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const [model, setModel] = useState<0 | 1>(0);
  const [failed, setFailed] = useState("");
  useEffect(() => {
    let current = true;
    get(`/api/error-map/${day}`).then((r) => r.arrayBuffer()).then((b) => {
      if (!current || !canvas.current) return;
      const values = new Float32Array(b).subarray(model * 181 * 360), g = canvas.current.getContext("2d")!;
      const small = new ImageData(360, 181);
      for (let row = 0; row < 181; row++) for (let col = 0; col < 360; col++) {
        const t = Math.min(values[(180 - row) * 360 + ((col + 180) % 360)] / MAP_MAX, 1) * (RAMP.length - 1); // north up, 0° in the middle
        const k = Math.min(Math.floor(t), RAMP.length - 2), at = (row * 360 + col) * 4;
        for (let c = 0; c < 3; c++) small.data[at + c] = RAMP[k][c] + (RAMP[k + 1][c] - RAMP[k][c]) * (t - k);
        small.data[at + 3] = 255;
      }
      const off = new OffscreenCanvas(360, 181);
      off.getContext("2d")!.putImageData(small, 0, 0);
      g.drawImage(off, 0, 0, 1080, 543);
      g.strokeStyle = "rgb(255 255 255 / 0.55)";
      g.beginPath();
      for (const f of coast.features) {
        const lines = f.geometry.type === "LineString" ? [f.geometry.coordinates] : f.geometry.type === "MultiLineString" ? f.geometry.coordinates : [];
        for (const l of lines) l.forEach(([lon, lat], i) => g[i ? "lineTo" : "moveTo"]((lon + 180) * 3, (90.5 - lat) * 3));
      }
      g.stroke();
      setFailed("");
    }, (e: Error) => { if (current) setFailed(e.message); });
    return () => { current = false; };
  }, [day, model, coast]);
  return (
    <>
      <div className="segmented" role="group" aria-label="Forecast shown on the map">
        {(["graphcast", "persistence"] as Model[]).map((m, i) => <button key={m} aria-pressed={model === i} onClick={() => setModel(i as 0 | 1)}>{MODEL_LABEL[m]}</button>)}
      </div>
      {failed ? <p role="alert">{failed}</p> : <canvas ref={canvas} width={1080} height={543} role="img" aria-label="World map of wind vector error" />}
      <figure className="legend">
        <figcaption>Wind vector RMSE over start dates (m/s)</figcaption>
        <div style={{ background: `linear-gradient(90deg, ${RAMP.map((c) => `rgb(${c})`).join(",")})` }} />
        <p>{["0", "4", "8", `≥ ${MAP_MAX}`].map((t) => <span key={t}>{t}</span>)}</p>
      </figure>
    </>
  );
}
