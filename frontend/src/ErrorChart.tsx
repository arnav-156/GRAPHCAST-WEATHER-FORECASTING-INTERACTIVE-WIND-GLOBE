import { useState } from "react";

export interface MetricRow {
  lead_hours: number;
  speed_mae: number;
  speed_rmse: number;
  persistence_speed_mae: number;
  persistence_speed_rmse: number;
}
type Metric = "speed_mae" | "speed_rmse";

const W = 300, H = 170, L = 26, R = 8, T = 10, B = 26;

export function ErrorChart({ rows, leadHours }: { rows: MetricRow[]; leadHours: number }) {
  const [metric, setMetric] = useState<Metric>("speed_mae");
  const [hover, setHover] = useState<number | null>(null);
  const base = `persistence_${metric}` as const;
  const end = rows[rows.length - 1].lead_hours;
  const top = Math.ceil(Math.max(...rows.map((r) => Math.max(r[metric], r[base]))));
  const x = (h: number) => L + (h / end) * (W - L - R);
  const y = (v: number) => H - B - (v / top) * (H - T - B);
  const path = (key: keyof MetricRow) => rows.map((r, i) => `${i ? "L" : "M"}${x(r.lead_hours).toFixed(1)},${y(r[key]).toFixed(1)}`).join("");
  const shown = rows[hover ?? Math.min(Math.max(Math.round(leadHours / 6) - 1, 0), rows.length - 1)];
  const daily = rows.filter((r) => r.lead_hours % 24 === 0);

  return (
    <>
      <div className="segmented" role="group" aria-label="Error metric">
        <button aria-pressed={metric === "speed_mae"} onClick={() => setMetric("speed_mae")}>MAE</button>
        <button aria-pressed={metric === "speed_rmse"} onClick={() => setMetric("speed_rmse")}>RMSE</button>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Wind speed error by forecast lead time; values are in the table below"
        onPointerMove={(e) => {
          const box = e.currentTarget.getBoundingClientRect();
          const h = (((e.clientX - box.left) / box.width) * W - L) / (W - L - R) * end;
          setHover(Math.min(Math.max(Math.round(h / 6) - 1, 0), rows.length - 1));
        }}
        onPointerLeave={() => setHover(null)}>
        {Array.from({ length: top + 1 }, (_, v) => (
          <g key={v}>
            <line x1={L} x2={W - R} y1={y(v)} y2={y(v)} className="grid" />
            <text x={L - 6} y={y(v) + 3} textAnchor="end">{v}</text>
          </g>
        ))}
        {daily.filter((r) => r.lead_hours % 48 === 0).map((r) => <text key={r.lead_hours} x={x(r.lead_hours)} y={H - 10} textAnchor="middle">{r.lead_hours / 24}</text>)}
        <text x={L} y={H - 10} textAnchor="middle">0</text>
        <line x1={x(shown.lead_hours)} x2={x(shown.lead_hours)} y1={T} y2={H - B} className="cursor" />
        <path d={path(base)} className="persistence" />
        <path d={path(metric)} className="graphcast" />
        <circle cx={x(shown.lead_hours)} cy={y(shown[base])} r={4} className="persistence" />
        <circle cx={x(shown.lead_hours)} cy={y(shown[metric])} r={4} className="graphcast" />
      </svg>
      <p className="axis">Forecast day</p>
      <dl className="key">
        <dt><i className="graphcast" />GraphCast</dt><dd>{shown[metric].toFixed(2)} m/s</dd>
        <dt><i className="persistence" />No change from start</dt><dd>{shown[base].toFixed(2)} m/s</dd>
      </dl>
      <p className="note">Global average wind-speed error at +{shown.lead_hours} h, weighted by area. One forecast, not a skill statistic.</p>
      <details>
        <summary>Daily values</summary>
        <table>
          <thead><tr><th>Day</th><th>MAE</th><th>RMSE</th></tr></thead>
          <tbody>{daily.map((r) => <tr key={r.lead_hours}><td>{r.lead_hours / 24}</td><td>{r.speed_mae.toFixed(2)}</td><td>{r.speed_rmse.toFixed(2)}</td></tr>)}</tbody>
        </table>
      </details>
    </>
  );
}
