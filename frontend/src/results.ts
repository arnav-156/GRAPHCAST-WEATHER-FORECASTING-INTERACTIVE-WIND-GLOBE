// Pure helpers for the evaluation charts: no DOM. Tested in results.test.ts.

export type Model = "graphcast" | "persistence" | "climatology";
export const MODEL_LABEL: Record<Model, string> = { graphcast: "GraphCast", persistence: "No change from start", climatology: "Climatology" };
export const MODELS = Object.keys(MODEL_LABEL) as Model[];

export interface CaseInfo { id: string; init: string; season: string; role: string; ready: boolean; device?: string }
export interface MetricRow { lead_hours: number; [column: string]: number }
export interface Point { x: number; y: number; low?: number | null; high?: number | null }
export interface Series { model: Model; points: Point[] }

interface SummaryRow { region: string; model: Model; lead_hours: number; n: number; mean: number; ci_low: number | null; ci_high: number | null }
interface ComparisonRow { region: string; lead_hours: number; baseline: Model; mean: number; ci_low: number | null; ci_high: number | null; wins: number; n: number }
export interface CaseRow { case: string; lead_hours: number; model: Model; value: number; season: string }
export interface Analysis { metrics: string[]; n: number; planned: number; summary: SummaryRow[]; comparison: ComparisonRow[]; cases: CaseRow[] }

/** Round axis values that cover low..high. */
export function ticks(low: number, high: number, count = 5): number[] {
  const span = high - low || Math.abs(high) || 1;
  const raw = span / count, power = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].find((s) => s * power >= raw * 0.999)! * power;
  const first = Math.floor(low / step + 1e-9), last = Math.ceil(high / step - 1e-9);
  return Array.from({ length: Math.max(last - first, 1) + 1 }, (_, i) => +((first + i) * step).toPrecision(10));
}

/** One curve per model from a single case's rows. Models without data are left out. */
export function caseSeries(rows: MetricRow[], metric: string): Series[] {
  return MODELS.map((model) => ({
    model,
    points: rows.map((r) => ({ x: r.lead_hours, y: r[model === "graphcast" ? metric : `${model}_${metric}`] })).filter((p) => Number.isFinite(p.y)),
  })).filter((s) => s.points.length);
}

export function summarySeries(a: Analysis, region: string): Series[] {
  return MODELS.map((model) => ({
    model,
    points: a.summary.filter((r) => r.region === region && r.model === model)
      .map((r) => ({ x: r.lead_hours, y: r.mean, low: r.ci_low, high: r.ci_high })).sort((p, q) => p.x - q.x),
  })).filter((s) => s.points.length);
}

/** Per cent less error than the baseline; null when either is missing. */
export function improvement(a: Analysis, region: string, lead: number, baseline: Model): number | null {
  const mean = (model: Model) => a.summary.find((r) => r.region === region && r.lead_hours === lead && r.model === model)?.mean;
  const ours = mean("graphcast"), theirs = mean(baseline);
  return ours === undefined || !theirs ? null : 100 * (1 - ours / theirs);
}

/** "better" or "worse" only when the whole confidence interval of the paired difference agrees. */
export function verdict(a: Analysis, region: string, lead: number, baseline: Model): "better" | "worse" | "unclear" {
  const row = a.comparison.find((r) => r.region === region && r.lead_hours === lead && r.baseline === baseline);
  if (row?.ci_low == null || row.ci_high == null) return "unclear";
  return row.ci_high < 0 ? "better" : row.ci_low > 0 ? "worse" : "unclear";
}
