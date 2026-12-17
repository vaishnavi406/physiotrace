// Angle correction for recorded videos: a TypeScript copy of the TrustPose research
// code (research/filters.py `kalman`, research/depth.py `correct_triplet`,
// research/angles.py `angle`). It works on MediaPipe's 3D world landmarks (metres)
// and is causal: each frame uses only itself and earlier frames.
// checker3d.test.ts checks it against numbers from the Python code.

export type Vec3 = [number, number, number];

// Angle at b in degrees, 0 to 180; NaN when a point is missing or a segment has no length.
export function angle3(a: Vec3, b: Vec3, c: Vec3): number {
  const u = [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  const v = [c[0] - b[0], c[1] - b[1], c[2] - b[2]];
  if (Math.hypot(...u) === 0 || Math.hypot(...v) === 0) return NaN;
  const cross = Math.hypot(u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]);
  const dot = u[0] * v[0] + u[1] * v[1] + u[2] * v[2];
  return (Math.atan2(cross, dot) * 180) / Math.PI;
}

// Constant-velocity Kalman filter on every column of rows (frames x values).
// A row with a missing value restarts the filter at the next good row.
export function kalman(rows: number[][], fps: number, processNoise: number, measurementNoise: number): number[][] {
  const dt = 1 / fps;
  const q = processNoise ** 2;
  const [q11, q12, q22] = [(q * dt ** 4) / 4, (q * dt ** 3) / 2, q * dt ** 2];
  const r = measurementNoise ** 2;
  let position: number[] | null = null;
  let velocity: number[] = [];
  let p11: number[] = [], p12: number[] = [], p22: number[] = [];
  return rows.map((z) => {
    if (z.some(Number.isNaN)) {
      position = null;
      return z.map(() => NaN);
    }
    if (position === null) {
      position = [...z];
      velocity = z.map(() => 0);
      p11 = z.map(() => r);
      p12 = z.map(() => 0);
      p22 = z.map(() => r / dt ** 2);
      return [...position];
    }
    const out: number[] = [];
    for (let k = 0; k < z.length; k++) {
      // Predict.
      const predicted = position[k] + dt * velocity[k];
      const a11 = p11[k] + 2 * dt * p12[k] + dt * dt * p22[k] + q11;
      const a12 = p12[k] + dt * p22[k] + q12;
      const a22 = p22[k] + q22;
      // Update with the measured position.
      const s = a11 + r;
      const k1 = a11 / s, k2 = a12 / s;
      const innovation = z[k] - predicted;
      position[k] = predicted + k1 * innovation;
      velocity[k] = velocity[k] + k2 * innovation;
      p11[k] = (1 - k1) * a11;
      p12[k] = (1 - k1) * a12;
      p22[k] = a22 - k2 * a12;
      out.push(position[k]);
    }
    return out;
  });
}

const REFRESH = 15; // frames between updates of the reference length
const MIN_FRAMES = 15; // frames needed before the reference is used

function median(values: number[]): number {
  const s = [...values].sort((a, b) => a - b);
  const mid = s.length >> 1;
  return s.length % 2 ? s[mid] : (s[mid - 1] + s[mid]) / 2;
}

// Reference length per frame: the median of the earlier lengths, refreshed every REFRESH frames.
export function runningMedianLength(lengths: number[]): number[] {
  let reference = NaN;
  return lengths.map((length, i) => {
    if (i % REFRESH === 0) {
      const past = lengths.slice(0, i).filter(Number.isFinite);
      if (past.length >= MIN_FRAMES) reference = median(past);
    }
    return Number.isFinite(reference) ? reference : length;
  });
}

// Give a segment the reference length: keep x and y, set z (keeping its sign).
// If x and y alone are longer, shrink them to the length and set z to 0.
export function fixSegment(vector: Vec3, length: number): Vec3 {
  if (!Number.isFinite(length) || vector.some(Number.isNaN)) return [NaN, NaN, NaN];
  const xy = Math.hypot(vector[0], vector[1]);
  const room = length ** 2 - xy ** 2;
  if (room >= 0) return [vector[0], vector[1], (vector[2] < 0 ? -1 : 1) * Math.sqrt(room)];
  if (xy > 0) return [(vector[0] * length) / xy, (vector[1] * length) / xy, 0];
  return [...vector];
}

// Bone-length depth correction of one joint's points a, b (middle), c over a video.
export function correctTriplet(points: [Vec3, Vec3, Vec3][]): [Vec3, Vec3, Vec3][] {
  const out = points.map((p) => p.map((v) => [...v] as Vec3) as [Vec3, Vec3, Vec3]);
  for (const outer of [0, 2]) {
    const vectors = points.map((p) => [0, 1, 2].map((k) => p[outer][k] - p[1][k]) as Vec3);
    const reference = runningMedianLength(vectors.map((v) => Math.hypot(...v)));
    vectors.forEach((vector, i) => {
      const fixed = fixSegment(vector, reference[i]);
      out[i][outer] = [0, 1, 2].map((k) => points[i][1][k] + fixed[k]) as Vec3;
    });
  }
  return out;
}

export type Correction = { condition: string; setting: Record<string, number> };

// The research pipeline's condition for one joint over a whole video.
export function correctPoints(points: [Vec3, Vec3, Vec3][], fps: number, correction: Correction): [Vec3, Vec3, Vec3][] {
  const { condition, setting } = correction;
  if (condition === "raw") return points;
  if (condition !== "kalman" && condition !== "kalman_depth")
    throw new Error(`Correction ${condition} is not available in the browser.`);
  const flat = kalman(points.map((p) => p.flat()), fps, setting.process_noise, setting.measurement_noise);
  const filtered = flat.map((row) => [row.slice(0, 3), row.slice(3, 6), row.slice(6, 9)] as [Vec3, Vec3, Vec3]);
  return condition === "kalman" ? filtered : correctTriplet(filtered);
}
