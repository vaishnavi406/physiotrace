// The browser checker and correction must give the research code's numbers.
// checker3d.fixture.json is one real REHAB24-6 squat rep, with features, scores
// and angles computed in Python (research/export_browser.py).
import { test } from "node:test";
import assert from "node:assert/strict";
import fixture from "./checker3d.fixture.json" with { type: "json" };
import { badFrameScore, CHECKER, checkerFeatures, rolling, type Frame3d, type ImagePoint } from "./checker3d.ts";
import { angle3, correctPoints, fixSegment, kalman, runningMedianLength, type Vec3 } from "./correction.ts";
import { JOINTS, JOINT_NAMES } from "./trust.ts";

const frames: Frame3d[] = fixture.landmarks.map((image, i) => ({
  image: image as ImagePoint[],
  world: fixture.world[i] as Vec3[],
}));
const close = (actual: number, expected: number, tolerance: number, what: string) =>
  assert.ok(Math.abs(actual - expected) <= tolerance * Math.max(1, Math.abs(expected)), `${what}: ${actual} vs ${expected}`);

test("features match Python for every joint and frame", () => {
  const features = checkerFeatures(frames, fixture.width, fixture.height, fixture.fps);
  const expected = fixture.features as Record<string, number[][]>;
  for (const joint of JOINT_NAMES) {
    features[joint].forEach((row, i) => {
      CHECKER.features.forEach((name, k) => close(row[name], expected[joint][i][k], 1e-9, `${joint} ${name} frame ${i}`));
    });
  }
});

test("tree scores match scikit-learn", () => {
  const features = checkerFeatures(frames, fixture.width, fixture.height, fixture.fps);
  const expected = fixture.scores as Record<string, number[]>;
  for (const joint of JOINT_NAMES) {
    features[joint].forEach((row, i) => close(badFrameScore(CHECKER, row), expected[joint][i], 1e-9, `${joint} frame ${i}`));
  }
});

test("raw and corrected 3D angles match Python", () => {
  const expected = fixture.angles as Record<string, { raw: number[]; corrected: number[] }>;
  for (const joint of ["left_knee", "right_knee", "left_shoulder", "right_shoulder"] as const) {
    const ids = JOINTS[joint];
    const points = frames.map((f) => ids.map((id) => f.world[id]) as [Vec3, Vec3, Vec3]);
    const target = joint.endsWith("knee") ? "knee" : "shoulder";
    const fixed = correctPoints(points, fixture.fps, CHECKER.correction[target]);
    points.forEach((p, i) => close(angle3(...p), expected[joint].raw[i], 1e-9, `${joint} raw ${i}`));
    fixed.forEach((p, i) => close(angle3(...p), expected[joint].corrected[i], 1e-9, `${joint} corrected ${i}`));
  }
});

test("rolling windows follow pandas' centred windows", () => {
  const values = Array.from({ length: 10 }, (_, i) => i * i);
  assert.deepEqual(rolling(values, 4, "mean").slice(0, 3).map((v) => +v.toFixed(4)), [0.5, 1.6667, 3.5]);
  assert.deepEqual(rolling(values, 5, "std").slice(0, 2).map((v) => +v.toFixed(4)), [1.6997, 3.5]);
});

test("correction helpers", () => {
  assert.equal(angle3([1, 0, 0], [0, 0, 0], [0, 1, 0]), 90);
  assert.ok(Number.isNaN(angle3([0, 0, 0], [0, 0, 0], [0, 1, 0])));
  // A segment keeps x and y and gets the z that makes it the reference length.
  assert.deepEqual(fixSegment([0.3, 0, -0.1], 0.5), [0.3, 0, -0.4]);
  assert.deepEqual(fixSegment([0.6, 0.8, 0], 0.5), [0.3, 0.4, 0]);
  // The reference length waits for 15 earlier frames, then uses their median.
  const lengths = Array.from({ length: 31 }, (_, i) => (i < 15 ? 1 : 2));
  const reference = runningMedianLength(lengths);
  assert.equal(reference[14], 1);
  assert.equal(reference[16], 1);
  assert.equal(reference[30], 1.5);
  // A missing frame restarts the Kalman filter.
  const filtered = kalman([[0], [1], [NaN], [5]], 30, 1, 1);
  assert.ok(Number.isNaN(filtered[2][0]));
  assert.equal(filtered[3][0], 5);
});
