// TrustPose detector in the browser: a plain TypeScript copy of
// research/features.py (rep_features) and research/detector_runtime.py.
// For each rep it scores every frame-joint at 10 FPS, then gives each joint
// its range of motion (from all frames) and a Trusted or Unclear flag.
import detector from "./detector.json" with { type: "json" };
import type { MovementSpec, PoseFrame } from "./engine.ts";
import { DETECTOR_THRESHOLD, TRUSTED_SHARE } from "./trust-config.ts";

export type Detector = typeof detector;
export const DETECTOR = detector;

// Same order and landmarks as research/mapping.py.
export const JOINTS = {
  left_elbow: [11, 13, 15],
  left_shoulder: [23, 11, 13],
  left_hip: [11, 23, 25],
  left_knee: [23, 25, 27],
  right_elbow: [12, 14, 16],
  right_shoulder: [24, 12, 14],
  right_hip: [12, 24, 26],
  right_knee: [24, 26, 28],
} as const;
export type JointName = keyof typeof JOINTS;
export const JOINT_NAMES = Object.keys(JOINTS) as JointName[];

const TINY = 1e-6;
const SHOULDERS = [11, 12];
const HIPS = [23, 24];

// One landmark: x, y (same units on both axes), visibility.
export type Landmark = [number, number, number];
export type Features = Record<string, number>;

const sorted = (values: number[]) => [...values].sort((a, b) => a - b);

// numpy.median: the mean of the middle two values for an even count.
export function median(values: number[]): number {
  const s = sorted(values);
  const mid = s.length >> 1;
  return s.length % 2 ? s[mid] : (s[mid - 1] + s[mid]) / 2;
}

// numpy.percentile with its default linear interpolation.
export function percentile(values: number[], q: number): number {
  const s = sorted(values);
  const position = ((s.length - 1) * q) / 100;
  const low = Math.floor(position);
  const high = Math.min(low + 1, s.length - 1);
  return s[low] + (s[high] - s[low]) * (position - low);
}

// numpy.gradient on unit spacing: one-sided at the ends, central inside.
export function gradient(values: number[]): number[] {
  const n = values.length;
  return values.map((v, i) =>
    i === 0
      ? values[1] - v
      : i === n - 1
        ? v - values[i - 1]
        : (values[i + 1] - values[i - 1]) / 2,
  );
}

// Angle at b in degrees, 0 to 180 (research/angles.py).
export function angle(a: Landmark, b: Landmark, c: Landmark): number {
  const fx = a[0] - b[0], fy = a[1] - b[1];
  const sx = c[0] - b[0], sy = c[1] - b[1];
  return (Math.abs(Math.atan2(fx * sy - fy * sx, fx * sx + fy * sy)) * 180) / Math.PI;
}

const distance = (a: Landmark, b: Landmark) => Math.hypot(a[0] - b[0], a[1] - b[1]);
const logRatio = (value: number, reference: number) =>
  Math.abs(Math.log((value + TINY) / (reference + TINY)));

function robustOutlier(values: number[]): number[] {
  const middle = median(values);
  const spread = median(values.map((v) => Math.abs(v - middle)));
  return values.map((v) => Math.abs(v - middle) / (spread + TINY));
}

const mirror = (joint: JointName) =>
  (joint.startsWith("left") ? joint.replace("left", "right") : joint.replace("right", "left")) as JointName;

// Per-frame features for one rep. landmarks[frame][33]; width and height are the
// image size in the landmarks' units. Returns, per joint, the features and angle per frame.
export function repFeatures(
  landmarks: Landmark[][],
  width: number,
  height: number,
  fps: number,
): Record<JointName, { features: Features[]; angles: number[] }> {
  const mid = (frame: Landmark[], ids: number[]) =>
    [0, 1].map((k) => (frame[ids[0]][k] + frame[ids[1]][k]) / 2);
  const torso = median(
    landmarks.map((f) => {
      const s = mid(f, SHOULDERS), h = mid(f, HIPS);
      return Math.hypot(s[0] - h[0], s[1] - h[1]);
    }),
  );
  const lengths = {} as Record<JointName, [number[], number[]]>;
  for (const joint of JOINT_NAMES) {
    const [a, b, c] = JOINTS[joint];
    lengths[joint] = [
      landmarks.map((f) => distance(f[a], f[b])),
      landmarks.map((f) => distance(f[c], f[b])),
    ];
  }

  const result = {} as Record<JointName, { features: Features[]; angles: number[] }>;
  for (const joint of JOINT_NAMES) {
    const ids = JOINTS[joint];
    const [first, second] = lengths[joint];
    const [mirrorFirst, mirrorSecond] = lengths[mirror(joint)];
    const bend = landmarks.map((f) => angle(f[ids[0]], f[ids[1]], f[ids[2]]));
    let jitter = [0], speed = [0], acceleration = [0];
    if (bend.length > 1) {
      const moved = landmarks.slice(1).map((f, i) =>
        Math.max(...ids.map((id) => distance(f[id], landmarks[i][id]))),
      );
      jitter = [moved[0], ...moved].map((m) => (m * fps) / (torso + TINY));
      speed = gradient(bend).map((v) => v * fps);
      acceleration = gradient(speed).map((v) => v * fps);
    }
    const firstMedian = median(first), secondMedian = median(second);
    const first95 = percentile(first, 95), second95 = percentile(second, 95);
    const speedOutlier = robustOutlier(speed);
    const accelerationOutlier = robustOutlier(acceleration);
    const features = landmarks.map((f, i) => {
      const triplet = ids.map((id) => f[id]);
      const row: Features = {
        visibility: Math.min(...triplet.map((p) => p[2])),
        bone_change: Math.max(logRatio(first[i], firstMedian), logRatio(second[i], secondMedian)),
        foreshortening: Math.min(first[i] / (first95 + TINY), second[i] / (second95 + TINY)),
        asymmetry: Math.max(logRatio(first[i], mirrorFirst[i]), logRatio(second[i], mirrorSecond[i])),
        jitter: jitter[i],
        angle_speed: Math.abs(speed[i]),
        angle_acceleration: Math.abs(acceleration[i]),
        speed_outlier: speedOutlier[i],
        acceleration_outlier: accelerationOutlier[i],
        border: Math.min(
          ...triplet.map((p) => {
            const x = p[0] / width, y = p[1] / height;
            return Math.min(x, 1 - x, y, 1 - y);
          }),
        ),
      };
      for (const other of JOINT_NAMES) row["is_" + other] = other === joint ? 1 : 0;
      return row;
    });
    result[joint] = { features, angles: bend };
  }
  return result;
}

// Chance a frame-joint is bad (research/detector_runtime.py).
export function badFrameProbability(model: Detector, features: Features): number {
  let total = model.intercept;
  model.features.forEach((name, i) => {
    let value = features[name];
    if (model.log_features.includes(name)) value = Math.log1p(Math.max(value, 0));
    total += (model.coefficients[i] * (value - model.mean[i])) / model.scale[i];
  });
  if (total >= 0) return 1 / (1 + Math.exp(-total));
  const exp = Math.exp(total);
  return exp / (1 + exp);
}

// The rep's frames at the detector's rate: the first frame in each time bin.
export function sampleFrames(frames: PoseFrame[], fps = DETECTOR.fps): PoseFrame[] {
  if (!frames.length) return [];
  const step = 1000 / fps;
  const seen = new Set<number>();
  return frames.filter((f) => {
    const bin = Math.floor((f.t - frames[0].t) / step);
    if (seen.has(bin)) return false;
    seen.add(bin);
    return true;
  });
}

export type JointTrust = { rom: number; trusted_share: number; trusted: boolean };
export type RepTrust = {
  rom: number;
  trusted_share: number;
  trusted: boolean;
  joints: Record<JointName, JointTrust>;
};

const mean = (values: number[]) => values.reduce((s, v) => s + v, 0) / values.length;
const range = (values: number[]) => Math.max(...values) - Math.min(...values);
const sameTriple = (a: readonly number[], b: readonly number[]) => a.every((v, i) => v === b[i]);

// The features are in pixels, as in the research. The browser has normalised
// points, so they are put on a frame PIXEL_HEIGHT tall with the video's aspect ratio.
// Only the tiny constants in the features notice the scale.
export const PIXEL_HEIGHT = 480;
export function toPixels(frames: PoseFrame[], aspect: number): Landmark[][] {
  return frames.map((f) =>
    f.points.map((p): Landmark => [p.x * aspect * PIXEL_HEIGHT, p.y * PIXEL_HEIGHT, p.visibility]),
  );
}

// Which side a rep reports: the side that moved most among the Trusted sides, so
// a one-sided rep is not shown as the still side's few degrees and a lost limb's
// false range cannot take over while a Trusted side exists. With no Trusted side,
// the side that moved most (its flag makes the rep Unclear). The minimum-range
// rule uses the same choice (rep-rules.ts).
export function headlineSide<N extends string>(
  joints: Partial<Record<N, Pick<JointTrust, "rom" | "trusted">>>,
  [left, right]: readonly [N, N],
): N {
  const pool = [left, right].filter((n) => joints[n]?.trusted);
  const choices = pool.length ? pool : [left, right];
  return choices.reduce((a, b) => ((joints[b]?.rom ?? 0) > (joints[a]?.rom ?? 0) ? b : a));
}

// Scores every sampled frame-joint, then sums them up per joint and for the rep.
export function repTrust(frames: PoseFrame[], spec: MovementSpec): RepTrust {
  const sampled = sampleFrames(frames);
  const aspect = sampled[0]?.aspect_ratio ?? 1;
  const landmarks = toPixels(sampled, aspect);
  const perJoint = repFeatures(landmarks, aspect * PIXEL_HEIGHT, PIXEL_HEIGHT, DETECTOR.fps);
  const joints = {} as Record<JointName, JointTrust>;
  for (const joint of JOINT_NAMES) {
    const { features, angles } = perJoint[joint];
    const share = mean(
      features.map((row) => (badFrameProbability(DETECTOR, row) < DETECTOR_THRESHOLD ? 1 : 0)),
    );
    joints[joint] = { rom: range(angles), trusted_share: share, trusted: share >= TRUSTED_SHARE };
  }
  // The rep's own value comes from the joints the exercise measures.
  const used = spec.joints.map((triple) =>
    JOINT_NAMES.find((name) => sameTriple(JOINTS[name], triple)),
  );
  if (used.some((name) => !name)) {
    // A custom movement on other landmarks: its own angle, all joints' trust.
    const all = JOINT_NAMES.map((name) => joints[name].trusted_share);
    const share = mean(all);
    const custom = sampled.map((f) => customAngle(spec, f, aspect));
    return { rom: range(custom), trusted_share: share, trusted: share >= TRUSTED_SHARE, joints };
  }
  // Headline: the Trusted side that moved most (see headlineSide). Both sides stay in `joints`.
  const [left, right] = used as JointName[];
  const picked =
    spec.combine === "left" ? left : spec.combine === "right" ? right : headlineSide(joints, [left, right]);
  return { ...joints[picked], joints };
}

function customAngle(spec: MovementSpec, frame: PoseFrame, aspect: number): number {
  const points = toPixels([frame], aspect)[0];
  return mean(spec.joints.map(([a, b, c]) => angle(points[a], points[b], points[c])));
}
