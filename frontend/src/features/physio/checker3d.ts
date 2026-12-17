// The 3D TrustPose checker for recorded videos: a TypeScript copy of the research
// code (research/features.py with presence, world landmarks and 0.5 s windows) and
// of scikit-learn's gradient-boosted tree prediction. The trees and threshold are
// exported by research/export_browser.py into checker3d.json.
// checker3d.test.ts checks features, scores and angles against the Python numbers.
import exported from "./checker3d.json" with { type: "json" };
import type { Correction, Vec3 } from "./correction.ts";
import { JOINTS, JOINT_NAMES, median, repFeatures, type Features, type JointName, type Landmark } from "./trust.ts";

type Tree = {
  feature: number[];
  threshold: number[];
  missing_left: number[];
  left: number[];
  right: number[];
  value: number[];
};
export type CheckerModel = {
  version: string;
  features: string[];
  threshold: number;
  baseline: number;
  correction: Record<"knee" | "shoulder", Correction>;
  trees: Tree[];
};
export const CHECKER = exported as unknown as CheckerModel;

// One frame from MediaPipe: image landmarks in pixels (x, y, z, visibility,
// presence) and world landmarks in metres.
export type ImagePoint = [number, number, number, number, number];
export type Frame3d = { image: ImagePoint[]; world: Vec3[] };

const TINY = 1e-6;
const WINDOW_SECONDS = 0.5;
const logRatio = (value: number, reference: number) => Math.abs(Math.log((value + TINY) / (reference + TINY)));
const dist3 = (a: Vec3, b: Vec3) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);

// pandas Series.rolling(size, center=True, min_periods=1): mean or population std.
export function rolling(values: number[], size: number, kind: "mean" | "std"): number[] {
  return values.map((_, i) => {
    const start = Math.max(0, i - Math.floor(size / 2));
    const window = values.slice(start, i - Math.floor(size / 2) + size);
    const mean = window.reduce((s, v) => s + v, 0) / window.length;
    if (kind === "mean") return mean;
    return Math.sqrt(window.reduce((s, v) => s + (v - mean) ** 2, 0) / window.length);
  });
}

// 3D clues for one joint (research/features.py world_features).
function worldFeatures(world: Vec3[][], ids: readonly number[], fps: number) {
  const [a, b, c] = ids;
  const first = world.map((f) => dist3(f[a], f[b]));
  const second = world.map((f) => dist3(f[c], f[b]));
  const firstMedian = median(first), secondMedian = median(second);
  let jitter = [0];
  if (world.length > 1) {
    const moved = world.slice(1).map((f, i) => Math.max(...ids.map((id) => dist3(f[id], world[i][id]))));
    jitter = [moved[0], ...moved].map((m) => m * fps);
  }
  return world.map((f, i) => ({
    world_bone_change: Math.max(logRatio(first[i], firstMedian), logRatio(second[i], secondMedian)),
    world_depth_share: Math.max(
      Math.abs(f[a][2] - f[b][2]) / (first[i] + TINY),
      Math.abs(f[c][2] - f[b][2]) / (second[i] + TINY),
    ),
    world_jitter: jitter[i],
  }));
}

// Every feature of every joint for one stretch of frames that all have a pose.
export function checkerFeatures(frames: Frame3d[], width: number, height: number, fps: number): Record<JointName, Features[]> {
  const landmarks: Landmark[][] = frames.map((f) => f.image.map((p): Landmark => [p[0], p[1], p[3]]));
  const base = repFeatures(landmarks, width, height, fps);
  const world = frames.map((f) => f.world);
  const size = Math.max(1, Math.round(WINDOW_SECONDS * fps));
  const result = {} as Record<JointName, Features[]>;
  for (const joint of JOINT_NAMES) {
    const ids = JOINTS[joint];
    const extra = worldFeatures(world, ids, fps);
    const rows: Features[] = base[joint].features.map((row, i) => ({
      ...row,
      presence: Math.min(...ids.map((id) => frames[i].image[id][4])),
      ...extra[i],
    }));
    for (const name of ["visibility", "jitter", "angle_speed"]) {
      const column = rows.map((row) => row[name]);
      const means = rolling(column, size, "mean"), spreads = rolling(column, size, "std");
      rows.forEach((row, i) => {
        row[`${name}_mean`] = means[i];
        row[`${name}_std`] = spreads[i];
      });
    }
    result[joint] = rows;
  }
  return result;
}

// Chance that a frame-joint's angle is off by more than 10 degrees (scikit-learn's
// HistGradientBoostingClassifier.predict_proba, class 1).
export function badFrameScore(model: CheckerModel, features: Features): number {
  const row = model.features.map((name) => features[name]);
  let raw = model.baseline;
  for (const tree of model.trees) {
    let node = 0;
    while (tree.feature[node] !== -1) {
      const value = row[tree.feature[node]];
      const left = Number.isNaN(value) || value === undefined ? tree.missing_left[node] === 1 : value <= tree.threshold[node];
      node = left ? tree.left[node] : tree.right[node];
    }
    raw += tree.value[node];
  }
  return 1 / (1 + Math.exp(-raw));
}
