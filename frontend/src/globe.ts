import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { advect, randomPoint, toLatLon, toXYZ, WindField } from "./wind.ts";

export type Mode = "forecast" | "era5" | "error";

export const SPEED_MAX = 25; // m/s, top of the colour scale
export const ERROR_MAX = 12; // m/s, each arm of the error scale
export const SPEED_RAMP = ["#0b1524", "#0f3566", "#1b64be", "#519ced", "#b6d5f8"];
export const ERROR_RAMP = ["#6aabf1", "#1b64be", "#2b2d31", "#b53334", "#ff9a94"];

/**
 * Particles run at this many simulated seconds per real second. It scales every
 * particle equally, so direction and relative speed are exactly the wind field's.
 */
export const PARTICLE_TIME_FACTOR = 40_000;
const TRAIL_SECONDS = 0.9;
const RING = 64; // frames of trail kept per particle
const MAX_AGE_SECONDS = 5;

const FIELD_FRAGMENT = /* glsl */ `
  uniform sampler2D a0, a1, b0, b1;
  uniform float f;
  uniform bool isError;
  uniform vec3 ramp[5];
  uniform vec2 size;
  varying vec3 vPos;

  float speed(sampler2D s0, sampler2D s1, vec2 uv) {
    return length(mix(texture2D(s0, uv).rg, texture2D(s1, uv).rg, f));
  }
  void main() {
    vec3 p = normalize(vPos);
    float lon = degrees(atan(-p.z, p.x)), lat = degrees(asin(clamp(p.y, -1.0, 1.0)));
    // Texel centres sit on grid points; longitude wraps through RepeatWrapping.
    vec2 uv = vec2((lon / 360.0 * size.x + 0.5) / size.x, ((lat + 90.0) / 180.0 * (size.y - 1.0) + 0.5) / size.y);
    float a = speed(a0, a1, uv);
    float x = isError
      ? 0.5 + 0.5 * (a - speed(b0, b1, uv)) / ${ERROR_MAX.toFixed(1)}
      : a / ${SPEED_MAX.toFixed(1)};
    x = clamp(x, 0.0, 1.0) * 4.0;
    vec3 c = ramp[0];
    for (int i = 0; i < 4; i++) c = mix(c, ramp[i + 1], clamp(x - float(i), 0.0, 1.0));
    gl_FragColor = vec4(c, 1.0);
  }`;

const srgb = (hex: string) => new THREE.Vector3(...[1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255));

export class Globe {
  time = 0; // in 6-hour frames since initialization
  playing = false;
  stepsPerSecond = 2;
  mode: Mode = "forecast";
  onTime: (t: number) => void = () => {};
  onHover: (point: { lat: number; lon: number } | null) => void = () => {};
  readonly controls: OrbitControls;

  private readonly host: HTMLElement;
  private readonly fields: Record<"forecast" | "era5", WindField>;
  private readonly renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  private readonly scene = new THREE.Scene();
  private readonly camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 10);
  private readonly sphere: THREE.Mesh<THREE.SphereGeometry, THREE.ShaderMaterial>;
  private readonly textures = new Map<string, THREE.DataTexture>();
  private readonly trailMaterial: THREE.ShaderMaterial;
  private readonly observer: ResizeObserver;
  private trails?: THREE.LineSegments<THREE.BufferGeometry, THREE.ShaderMaterial>;
  private positions = new Float32Array(0);
  private expiry = new Float32Array(0);
  private clock = 0;
  private last = 0;
  private slot = 0;

  constructor(host: HTMLElement, forecast: WindField, era5: WindField, coastline: GeoJSON.FeatureCollection) {
    this.host = host;
    this.fields = { forecast, era5 };
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    host.append(this.renderer.domElement);

    this.camera.position.set(...toXYZ(25, -30)).multiplyScalar(3);
    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    Object.assign(this.controls, { enableDamping: true, enablePan: false, minZoom: 0.7, maxZoom: 8, autoRotateSpeed: 0.6 });

    const { nlon, nlat } = forecast.grid;
    this.sphere = new THREE.Mesh(
      new THREE.SphereGeometry(1, 128, 64),
      new THREE.ShaderMaterial({
        vertexShader: "varying vec3 vPos; void main() { vPos = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
        fragmentShader: FIELD_FRAGMENT,
        uniforms: {
          a0: { value: null }, a1: { value: null }, b0: { value: null }, b1: { value: null },
          f: { value: 0 }, isError: { value: false }, ramp: { value: [] }, size: { value: new THREE.Vector2(nlon, nlat) },
        },
      }),
    );
    this.scene.add(this.sphere, graticule(), coastlines(coastline));

    this.trailMaterial = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false,
      uniforms: { now: { value: 0 } },
      vertexShader: `attribute float birth; uniform float now; varying float fade;
        void main() { fade = 1.0 - (now - birth) / ${TRAIL_SECONDS.toFixed(2)};
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: "varying float fade; void main() { if (fade <= 0.0) discard; gl_FragColor = vec4(1.0, 1.0, 1.0, fade * 0.8); }",
    });

    const canvas = this.renderer.domElement;
    canvas.addEventListener("pointermove", this.handlePointer);
    canvas.addEventListener("pointerdown", this.handlePointer);
    canvas.addEventListener("pointerleave", () => this.onHover(null));
    this.observer = new ResizeObserver(() => this.resize());
    this.observer.observe(host);
    this.renderer.setAnimationLoop((ms) => this.tick(ms));
  }

  setParticleCount(count: number) {
    if (this.trails) {
      this.scene.remove(this.trails);
      this.trails.geometry.dispose();
    }
    this.positions = new Float32Array(count * 3);
    this.expiry = new Float32Array(count);
    for (let k = 0; k < count; k++) {
      randomPoint(this.positions, k * 3);
      this.expiry[k] = this.clock + Math.random() * MAX_AGE_SECONDS;
    }
    // Ring buffer: every frame overwrites one block of `count` segments; the shader fades old ones.
    const geometry = new THREE.BufferGeometry();
    const position = new THREE.BufferAttribute(new Float32Array(RING * count * 6), 3);
    const birth = new THREE.BufferAttribute(new Float32Array(RING * count * 2).fill(-1e6), 1);
    geometry.setAttribute("position", position.setUsage(THREE.DynamicDrawUsage));
    geometry.setAttribute("birth", birth.setUsage(THREE.DynamicDrawUsage));
    this.trails = new THREE.LineSegments(geometry, this.trailMaterial);
    this.trails.frustumCulled = false;
    this.scene.add(this.trails);
    this.slot = 0;
  }

  dispose() {
    this.renderer.setAnimationLoop(null);
    this.observer.disconnect();
    this.controls.dispose();
    this.trails?.geometry.dispose();
    this.textures.forEach((t) => t.dispose());
    this.renderer.dispose();
    this.renderer.domElement.remove();
  }

  private tick(ms: number) {
    const dt = Math.min((ms - this.last) / 1000, 0.1); // a backgrounded tab must not fling particles
    this.last = ms;
    this.clock += dt;
    if (this.playing) {
      const end = this.fields.forecast.frames - 1;
      this.time += dt * this.stepsPerSecond;
      if (this.time > end) this.time = 0;
      this.onTime(this.time);
    }
    this.moveParticles(dt);
    this.updateField();
    this.controls.update();
    this.renderer.render(this.scene, this.camera);
  }

  private moveParticles(dt: number) {
    if (!this.trails) return;
    const field = this.mode === "era5" ? this.fields.era5 : this.fields.forecast;
    const position = this.trails.geometry.getAttribute("position") as THREE.BufferAttribute;
    const birth = this.trails.geometry.getAttribute("birth") as THREE.BufferAttribute;
    const p = this.positions, n = p.length / 3, out = position.array, born = birth.array;
    const uv = [0, 0];
    const R = 1.003; // just above the surface
    for (let k = 0, o = this.slot * n * 6; k < n; k++, o += 6) {
      const i = k * 3;
      if (this.expiry[k] < this.clock) {
        randomPoint(p, i);
        this.expiry[k] = this.clock + MAX_AGE_SECONDS * (0.5 + 0.5 * Math.random());
      }
      out[o] = p[i] * R; out[o + 1] = p[i + 1] * R; out[o + 2] = p[i + 2] * R;
      const [lat, lon] = toLatLon(p[i], p[i + 1], p[i + 2]);
      field.sample(this.time, lat, lon, uv);
      advect(p, i, uv[0], uv[1], dt * PARTICLE_TIME_FACTOR);
      out[o + 3] = p[i] * R; out[o + 4] = p[i + 1] * R; out[o + 5] = p[i + 2] * R;
    }
    born.fill(this.clock, this.slot * n * 2, (this.slot + 1) * n * 2);
    for (const [attribute, width] of [[position, 6], [birth, 2]] as const) {
      attribute.clearUpdateRanges();
      attribute.addUpdateRange(this.slot * n * width, n * width);
      attribute.needsUpdate = true;
    }
    this.trailMaterial.uniforms.now.value = this.clock;
    this.slot = (this.slot + 1) % RING;
  }

  private updateField() {
    const frame = Math.min(Math.floor(this.time), this.fields.forecast.frames - 2);
    const main = this.mode === "era5" ? "era5" : "forecast";
    const u = this.sphere.material.uniforms;
    u.a0.value = this.texture(main, frame);
    u.a1.value = this.texture(main, frame + 1);
    u.b0.value = this.texture("era5", frame);
    u.b1.value = this.texture("era5", frame + 1);
    u.f.value = this.time - frame;
    u.isError.value = this.mode === "error";
    u.ramp.value = (this.mode === "error" ? ERROR_RAMP : SPEED_RAMP).map(srgb);
  }

  private texture(source: "forecast" | "era5", frame: number): THREE.DataTexture {
    const key = `${source}${frame}`;
    let texture = this.textures.get(key);
    if (!texture) {
      const { data, scale, grid: { nlat, nlon } } = this.fields[source];
      const n = nlat * nlon, u = frame * 2 * n, rg = new Uint16Array(n * 2);
      for (let i = 0; i < n; i++) {
        rg[2 * i] = THREE.DataUtils.toHalfFloat(data[u + i] * scale);
        rg[2 * i + 1] = THREE.DataUtils.toHalfFloat(data[u + n + i] * scale);
      }
      texture = new THREE.DataTexture(rg, nlon, nlat, THREE.RGFormat, THREE.HalfFloatType);
      texture.magFilter = texture.minFilter = THREE.LinearFilter;
      texture.wrapS = THREE.RepeatWrapping;
      texture.needsUpdate = true;
      this.textures.set(key, texture);
    }
    return texture;
  }

  private handlePointer = (e: PointerEvent) => {
    const box = this.renderer.domElement.getBoundingClientRect();
    const ndc = new THREE.Vector2(((e.clientX - box.left) / box.width) * 2 - 1, 1 - ((e.clientY - box.top) / box.height) * 2);
    const ray = new THREE.Raycaster();
    ray.setFromCamera(ndc, this.camera);
    const hit = ray.ray.intersectSphere(new THREE.Sphere(new THREE.Vector3(), 1), new THREE.Vector3());
    if (!hit) return this.onHover(null);
    const [lat, lon] = toLatLon(hit.x, hit.y, hit.z);
    this.onHover({ lat, lon });
  };

  private resize() {
    const { clientWidth: w, clientHeight: h } = this.host;
    if (!w || !h) return;
    this.renderer.setSize(w, h);
    const half = 1.12, k = Math.min(w, h);
    this.camera.left = (-half * w) / k; this.camera.right = (half * w) / k;
    this.camera.top = (half * h) / k; this.camera.bottom = (-half * h) / k;
    this.camera.updateProjectionMatrix();
  }
}

function lines(paths: number[][][], radius: number, color: string, opacity: number) {
  const v: number[] = [];
  for (const path of paths)
    for (let i = 1; i < path.length; i++)
      for (const [lon, lat] of [path[i - 1], path[i]]) v.push(...toXYZ(lat, lon).map((c) => c * radius));
  const geometry = new THREE.BufferGeometry().setAttribute("position", new THREE.Float32BufferAttribute(v, 3));
  return new THREE.LineSegments(geometry, new THREE.LineBasicMaterial({ color, transparent: true, opacity }));
}

function coastlines(data: GeoJSON.FeatureCollection) {
  return lines(data.features.map((f) => (f.geometry as GeoJSON.LineString).coordinates), 1.002, "#ffffff", 0.75);
}

function graticule() {
  const range = (a: number, b: number, s: number) => Array.from({ length: Math.floor((b - a) / s) + 1 }, (_, i) => a + i * s);
  return lines([
    ...range(-180, 150, 30).map((lon) => range(-90, 90, 2).map((lat) => [lon, lat])),
    ...range(-60, 60, 30).map((lat) => range(-180, 180, 2).map((lon) => [lon, lat])),
  ], 1.001, "#ffffff", 0.12);
}
