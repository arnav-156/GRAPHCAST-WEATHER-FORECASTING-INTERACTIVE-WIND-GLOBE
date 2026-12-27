import assert from "node:assert/strict";
import { test } from "node:test";
import { type Analysis, caseSeries, improvement, summarySeries, ticks, verdict } from "./results.ts";

const row = (model: "graphcast" | "persistence", mean: number, lead_hours = 24) =>
  ({ region: "global", model, lead_hours, n: 4, mean, ci_low: mean - 0.1, ci_high: mean + 0.1 });
const analysis = (low: number | null, high: number | null): Analysis => ({
  metrics: [], n: 4, planned: 24, cases: [],
  summary: [row("graphcast", 3, 48), row("graphcast", 1), row("persistence", 2)],
  comparison: [{ region: "global", lead_hours: 24, baseline: "persistence", mean: -1, ci_low: low, ci_high: high, wins: 4, n: 4 }],
});

test("ticks are round and cover the data", () => {
  assert.deepEqual(ticks(0, 3.4), [0, 1, 2, 3, 4]);
  assert.deepEqual(ticks(0, 0.93), [0, 0.2, 0.4, 0.6, 0.8, 1]);
  assert.deepEqual(ticks(-0.12, 0.05), [-0.15, -0.1, -0.05, 0, 0.05]);
  for (const [a, b] of [[0, 0], [5, 5], [-3, 90]]) {
    const t = ticks(a, b);
    assert.ok(t[0] <= a && t[t.length - 1] >= b && t.every(Number.isFinite), `${a}..${b}: ${t}`);
  }
});

test("a case without climatology shows two curves, with it three", () => {
  const old = [{ lead_hours: 6, speed_mae: 1, persistence_speed_mae: 2 }];
  assert.deepEqual(caseSeries(old, "speed_mae").map((s) => s.model), ["graphcast", "persistence"]);
  const full = [{ ...old[0], climatology_speed_mae: 3 }];
  assert.deepEqual(caseSeries(full, "speed_mae").map((s) => s.points[0].y), [1, 2, 3]);
});

test("summary curves are ordered by lead time and keep their interval", () => {
  const curve = summarySeries(analysis(-2, -1), "global")[0].points;
  assert.deepEqual(curve.map((p) => p.x), [24, 48]);
  assert.equal(curve[0].low, 0.9);
});

test("improvement is relative to the baseline", () => {
  assert.equal(improvement(analysis(-2, -1), "global", 24, "persistence"), 50);
  assert.equal(improvement(analysis(-2, -1), "global", 24, "climatology"), null);
});

test("a verdict needs the whole interval on one side", () => {
  assert.equal(verdict(analysis(-2, -1), "global", 24, "persistence"), "better");
  assert.equal(verdict(analysis(-2, 1), "global", 24, "persistence"), "unclear");
  assert.equal(verdict(analysis(1, 2), "global", 24, "persistence"), "worse");
  assert.equal(verdict(analysis(null, null), "global", 24, "persistence"), "unclear"); // too few cases
});
