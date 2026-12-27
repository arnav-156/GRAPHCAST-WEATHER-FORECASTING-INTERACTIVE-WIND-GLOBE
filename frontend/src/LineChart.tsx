import { useState } from "react";
import { MODEL_LABEL, type Series, ticks } from "./results.ts";

const L = 34, R = 10, T = 10, B = 26;

/** Curves over forecast days, with an optional confidence band and one shared cursor. */
export function LineChart({ series, unit, at, width: W = 300, height: H = 170, label }: {
  series: Series[]; unit: string; at?: number; width?: number; height?: number; label: string;
}) {
  const [hover, setHover] = useState<number | null>(null);
  const leads = [...new Set(series.flatMap((s) => s.points.map((p) => p.x)))].sort((a, b) => a - b);
  if (!leads.length) return <p className="note">No data for this selection.</p>;
  const values = series.flatMap((s) => s.points.flatMap((p) => [p.y, p.low ?? p.y, p.high ?? p.y]));
  const axis = ticks(Math.min(0, ...values), Math.max(...values));
  const end = leads[leads.length - 1], low = axis[0], high = axis[axis.length - 1];
  const x = (h: number) => L + (h / end) * (W - L - R);
  const y = (v: number) => H - B - ((v - low) / (high - low)) * (H - T - B);
  const nearest = (h: number) => leads.reduce((a, b) => (Math.abs(b - h) < Math.abs(a - h) ? b : a));
  const shown = nearest(hover ?? at ?? end);
  const line = (points: [number, number][]) => points.map(([a, b], i) => `${i ? "L" : "M"}${a.toFixed(1)},${b.toFixed(1)}`).join("");

  return (
    <>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={label}
        onPointerMove={(e) => {
          const box = e.currentTarget.getBoundingClientRect();
          setHover((((e.clientX - box.left) / box.width) * W - L) / (W - L - R) * end);
        }}
        onPointerLeave={() => setHover(null)}>
        {axis.map((v) => (
          <g key={v}>
            <line x1={L} x2={W - R} y1={y(v)} y2={y(v)} className="grid" />
            <text x={L - 6} y={y(v) + 3} textAnchor="end">{v}</text>
          </g>
        ))}
        {Array.from({ length: Math.floor(end / 48) + 1 }, (_, i) => <text key={i} x={x(i * 48)} y={H - 10} textAnchor="middle">{i * 2}</text>)}
        <line x1={x(shown)} x2={x(shown)} y1={T} y2={H - B} className="cursor" />
        {series.map(({ model, points }) => {
          const band = points.filter((p) => p.low != null && p.high != null);
          return band.length > 1 && <path key={model} className={`band ${model}`}
            d={line([...band.map((p) => [x(p.x), y(p.high!)] as [number, number]), ...band.reverse().map((p) => [x(p.x), y(p.low!)] as [number, number])]) + "Z"} />;
        })}
        {series.map(({ model, points }) => <path key={model} className={model} d={line(points.map((p) => [x(p.x), y(p.y)]))} />)}
        {series.map(({ model, points }) => {
          const p = points.find((q) => q.x === shown);
          return p && <circle key={model} cx={x(p.x)} cy={y(p.y)} r={4} className={model} />;
        })}
      </svg>
      <p className="axis">Forecast day</p>
      <dl className="key">
        {series.map(({ model, points }) => {
          const p = points.find((q) => q.x === shown);
          return [
            <dt key={model}><i className={model} />{MODEL_LABEL[model]}</dt>,
            <dd key={`${model} value`}>{p ? `${p.y.toFixed(2)} ${unit}` : "–"}{p?.low != null && p.high != null && ` (${p.low.toFixed(2)} to ${p.high.toFixed(2)})`}</dd>,
          ];
        })}
      </dl>
      <p className="note">At +{shown} h.</p>
    </>
  );
}
