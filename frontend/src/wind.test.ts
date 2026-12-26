import assert from "node:assert/strict";
import { test } from "node:test";
import { advect, directionFrom, EARTH_RADIUS_M, toLatLon, toXYZ, WindField } from "./wind.ts";

const grid = { nlat: 181, nlon: 360, lat0: -90, lon0: 0, dlat: 1, dlon: 1 };
const near = (a: number, b: number, eps = 1e-3) => assert.ok(Math.abs(a - b) < eps, `${a} != ${b}`);

function field(frames: number, u: (t: number, lat: number, lon: number) => number) {
  const d = new Int16Array(frames * 2 * 181 * 360);
  for (let t = 0; t < frames; t++)
    for (let j = 0; j < 181; j++)
      for (let i = 0; i < 360; i++) d[(t * 2 * 181 + j) * 360 + i] = Math.round(u(t, j - 90, i) * 100);
  return new WindField(d, grid, 0.01);
}
const sampleU = (f: WindField, t: number, lat: number, lon: number) => {
  const out = [0, 0];
  f.sample(t, lat, lon, out);
  return out[0];
};
function move(lat: number, lon: number, u: number, v: number, seconds: number) {
  const p = new Float32Array(toXYZ(lat, lon));
  advect(p, 0, u, v, seconds);
  return toLatLon(p[0], p[1], p[2]);
}
const oneDegree = (EARTH_RADIUS_M * Math.PI) / 180; // metres

test("xyz <-> lat/lon round trip", () => {
  for (const [lat, lon] of [[0, 0], [45, 90], [-60, -120], [10, 179]]) {
    const [a, b] = toLatLon(...toXYZ(lat, lon));
    near(a, lat); near(b, lon);
  }
});

test("sampling: exact at nodes, linear in lat, lon and time, wraps at 360", () => {
  near(sampleU(field(1, (_, lat) => lat / 10), 0, 12.5, 7), 1.25);
  near(sampleU(field(1, (_, __, lon) => (lon === 0 ? 10 : lon === 359 ? 20 : 0)), 0, 0, 359.5), 15);
  near(sampleU(field(1, (_, __, lon) => (lon === 0 ? 10 : lon === 359 ? 20 : 0)), 0, 0, -0.5), 15);
  near(sampleU(field(2, (t) => t * 6), 0.25, 0, 0), 1.5);
  near(sampleU(field(2, (t) => t * 6), 5, 90, 0), 6); // clamps past the end, valid at the pole
});

test("positive u moves east, positive v moves north, by the right distance", () => {
  let [lat, lon] = move(0, 10, 10, 0, oneDegree / 10);
  near(lat, 0); near(lon, 11);
  [lat, lon] = move(20, 10, 0, 10, oneDegree / 10);
  near(lat, 21); near(lon, 10);
  // At 60N one degree of arc spans two degrees of longitude.
  near(move(60, 10, 10, 0, oneDegree / 10)[1], 12, 0.02);
});

test("crosses the antimeridian and the pole without jumping", () => {
  near(move(0, 179.5, 10, 0, oneDegree / 10)[1], -179.5);
  const [lat, lon] = move(89.5, 0, 0, 10, oneDegree / 10);
  near(lat, 89.5, 0.01); near(Math.abs(lon), 180, 0.1);
});

test("meteorological direction is where the wind comes from", () => {
  near(directionFrom(10, 0), 270); // westerly
  near(directionFrom(0, -10), 0); // northerly
});
