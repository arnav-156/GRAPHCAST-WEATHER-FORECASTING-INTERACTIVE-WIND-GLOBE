import { useState } from "react";
import { LineChart } from "./LineChart.tsx";
import { caseSeries, MODEL_LABEL, type MetricRow } from "./results.ts";

const METRICS = [["speed_mae", "MAE"], ["speed_rmse", "RMSE"]] as const;

/** Global wind-speed error of the forecast on screen, against both baselines. */
export function ErrorChart({ rows, leadHours }: { rows: MetricRow[]; leadHours: number }) {
  const [metric, setMetric] = useState<string>("speed_mae");
  const series = caseSeries(rows, metric);
  return (
    <>
      <div className="segmented" role="group" aria-label="Error metric">
        {METRICS.map(([m, label]) => <button key={m} aria-pressed={metric === m} onClick={() => setMetric(m)}>{label}</button>)}
      </div>
      <LineChart series={series} unit="m/s" at={leadHours} label="Wind speed error by forecast lead time; values are in the table below" />
      <p className="note">Global average wind-speed error, weighted by area. One forecast, not a skill statistic.</p>
      <details>
        <summary>Daily values</summary>
        <table>
          <thead><tr><th>Day</th>{series.map((s) => <th key={s.model}>{MODEL_LABEL[s.model].split(" ").slice(0, 2).join(" ")}</th>)}</tr></thead>
          <tbody>{rows.filter((r) => r.lead_hours % 24 === 0).map((r) => (
            <tr key={r.lead_hours}><td>{r.lead_hours / 24}</td>{series.map((s) => <td key={s.model}>{s.points.find((p) => p.x === r.lead_hours)?.y.toFixed(2)}</td>)}</tr>
          ))}</tbody>
        </table>
      </details>
    </>
  );
}
