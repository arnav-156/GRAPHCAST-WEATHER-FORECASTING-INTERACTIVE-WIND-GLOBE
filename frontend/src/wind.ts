// Pure wind-field maths: no rendering, no DOM. Tested in wind.test.ts.

export interface Grid {
  nlat: number; nlon: number;
  lat0: number; lon0: number;
  dlat: number; dlon: number;
}

export const EARTH_RADIUS_M = 6_371_000;
const RAD = Math.PI / 180;

/** 10 m wind on a regular grid: int16 [frame][u,v][lat][lon], `scale` m/s per count. */
export class WindField {
  readonly data: Int16Array;
  readonly grid: Grid;
  readonly scale: number;
  readonly frames: number;

  constructor(data: Int16Array, grid: Grid, scale: number) {
    this.data = data;
    this.grid = grid;
    this.scale = scale;
    this.frames = data.length / (2 * grid.nlat * grid.nlon);
    if (!Number.isInteger(this.frames)) throw new Error("wind payload does not match the grid");
  }

  /** Bilinear in space, linear in time between 6-hourly frames. Writes [u, v] in m/s. */
  sample(time: number, lat: number, lon: number, out: Float64Array | number[]): void {
    const { nlat, nlon, lat0, lon0, dlat, dlon } = this.grid;
    const t = Math.min(Math.max(time, 0), this.frames - 1);
    const t0 = Math.min(Math.floor(t), Math.max(this.frames - 2, 0));
    const t1 = Math.min(t0 + 1, this.frames - 1);
    const y = Math.min(Math.max((lat - lat0) / dlat, 0), nlat - 1);
    const y0 = Math.min(Math.floor(y), nlat - 2);
    const x = ((((lon - lon0) / dlon) % nlon) + nlon) % nlon;
    const x0 = Math.floor(x) % nlon;
    const x1 = (x0 + 1) % nlon; // wraps 359 -> 0
    const fy = y - y0, fx = x - Math.floor(x), ft = t - t0;
    const plane = nlat * nlon;
    for (let c = 0; c < 2; c++) {
      let value = 0;
      for (let k = 0; k < 2; k++) {
        const base = ((k ? t1 : t0) * 2 + c) * plane;
        const r0 = base + y0 * nlon, r1 = r0 + nlon;
        const south = this.data[r0 + x0] * (1 - fx) + this.data[r0 + x1] * fx;
        const north = this.data[r1 + x0] * (1 - fx) + this.data[r1 + x1] * fx;
        value += (south * (1 - fy) + north * fy) * (k ? ft : 1 - ft);
      }
      out[c] = value * this.scale;
    }
  }
}

/** Unit-sphere position. +y is the north pole, lon 0 is +x, east is towards -z. */
export function toXYZ(lat: number, lon: number): [number, number, number] {
  const c = Math.cos(lat * RAD);
  return [c * Math.cos(lon * RAD), Math.sin(lat * RAD), -c * Math.sin(lon * RAD)];
}

export function toLatLon(x: number, y: number, z: number): [number, number] {
  return [Math.asin(Math.min(1, Math.max(-1, y))) / RAD, Math.atan2(-z, x) / RAD];
}

/**
 * Moves the point at p[i..i+2] along the great circle its wind vector points down.
 * Works in Cartesian space, so there is no longitude seam and no 1/cos(lat) blow-up.
 */
export function advect(p: Float32Array, i: number, u: number, v: number, seconds: number): void {
  const speed = Math.hypot(u, v);
  if (speed === 0) return;
  const x = p[i], y = p[i + 1], z = p[i + 2];
  const rho = Math.hypot(x, z) || 1e-9;
  // Unit tangent = (u * east + v * north) / speed
  const tx = (u * (z / rho) + v * ((-y * x) / rho)) / speed;
  const ty = (v * rho) / speed;
  const tz = (u * (-x / rho) + v * ((-y * z) / rho)) / speed;
  const angle = (speed * seconds) / EARTH_RADIUS_M;
  const c = Math.cos(angle), s = Math.sin(angle);
  const nx = x * c + tx * s, ny = y * c + ty * s, nz = z * c + tz * s;
  const n = Math.hypot(nx, ny, nz);
  p[i] = nx / n; p[i + 1] = ny / n; p[i + 2] = nz / n;
}

/** Uniform over the sphere's surface, so density does not bunch at the poles. */
export function randomPoint(p: Float32Array, i: number): void {
  const y = 2 * Math.random() - 1, a = 2 * Math.PI * Math.random(), r = Math.sqrt(1 - y * y);
  p[i] = r * Math.cos(a); p[i + 1] = y; p[i + 2] = r * Math.sin(a);
}

/** Degrees clockwise from north the wind blows FROM. */
export function directionFrom(u: number, v: number): number {
  return ((Math.atan2(-u, -v) / RAD) + 360) % 360;
}
