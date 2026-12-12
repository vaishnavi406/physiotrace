import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { SPECS, type PoseFrame } from "./engine.ts";
import {
  badFrameProbability,
  DETECTOR,
  gradient,
  headlineSide,
  JOINT_NAMES,
  median,
  percentile,
  repFeatures,
  repTrust,
  sampleFrames,
  PIXEL_HEIGHT,
  toPixels,
} from "./trust.ts";
import { DETECTOR_THRESHOLD, TRUSTED_SHARE } from "./trust-config.ts";

const root = new URL("../../../../", import.meta.url);
// Made by research/tests/fixtures/make_trust_fixture.py with research/features.py
// and research/detector_runtime.py.
const fixture: {
  frames: PoseFrame[];
  joints: Record<string, { scores: number[]; rom: number; trusted_share: number }>;
} = JSON.parse(readFileSync(new URL("ml/fixtures/trust_rep.json", root), "utf8"));

test("the browser detector is the research detector", () => {
  const research = readFileSync(new URL("research/models/detector.json", root), "utf8");
  assert.deepEqual(DETECTOR, JSON.parse(research));
  assert.equal(DETECTOR_THRESHOLD, DETECTOR.threshold);
  assert.equal(TRUSTED_SHARE, 0.5);
});

test("numpy helpers", () => {
  assert.equal(median([3, 1, 2, 10]), 2.5);
  assert.equal(percentile([1, 2, 3, 4, 5], 95), 4.8);
  assert.deepEqual(gradient([1, 2, 4, 7]), [1, 1.5, 2.5, 3]);
  assert.deepEqual(gradient([1, 3]), [2, 2]);
});

test("frame-joint scores match Python on the fixture rep", () => {
  const sampled = sampleFrames(fixture.frames);
  assert.equal(sampled.length, fixture.joints.left_knee.scores.length);
  const aspect = sampled[0].aspect_ratio!;
  const features = repFeatures(toPixels(sampled, aspect), aspect * PIXEL_HEIGHT, PIXEL_HEIGHT, DETECTOR.fps);
  for (const joint of JOINT_NAMES) {
    features[joint].features.forEach((row, i) => {
      const score = badFrameProbability(DETECTOR, row);
      assert.ok(
        Math.abs(score - fixture.joints[joint].scores[i]) < 1e-9,
        `${joint} frame ${i}: ${score} vs ${fixture.joints[joint].scores[i]}`,
      );
    });
  }
});

test("rep ROM and trust flags match Python", () => {
  const trust = repTrust(fixture.frames, SPECS.squat);
  for (const joint of JOINT_NAMES) {
    const expected = fixture.joints[joint];
    assert.ok(Math.abs(trust.joints[joint].rom - expected.rom) < 1e-9, joint);
    assert.equal(trust.joints[joint].trusted_share, expected.trusted_share, joint);
    assert.equal(trust.joints[joint].trusted, expected.trusted_share >= TRUSTED_SHARE, joint);
  }
  // The headline is the Trusted side that moved most. The lost left leg shows a
  // larger false range (no trusted frames), so the Trusted right knee is used.
  assert.ok(trust.joints.left_knee.rom > trust.joints.right_knee.rom);
  assert.equal(trust.joints.left_knee.trusted, false);
  assert.equal(trust.rom, trust.joints.right_knee.rom);
  assert.equal(trust.trusted_share, trust.joints.right_knee.trusted_share);
  assert.equal(trust.trusted, true);
  // Shoulder abduction: both shoulders are Trusted; the right one moved a little more.
  const shoulder = repTrust(fixture.frames, SPECS.shoulder_abduction);
  assert.equal(shoulder.rom, shoulder.joints.right_shoulder.rom);
  assert.equal(shoulder.trusted, true);
});

test("headline side: the Trusted side that moved most, else the side that moved most", () => {
  const sides = ["left_knee", "right_knee"] as const;
  const j = (l: number, lt: boolean, r: number, rt: boolean) => ({
    left_knee: { rom: l, trusted: lt },
    right_knee: { rom: r, trusted: rt },
  });
  assert.equal(headlineSide(j(9, true, 35, true), sides), "right_knee"); // one-sided squat
  assert.equal(headlineSide(j(155, false, 40, true), sides), "right_knee"); // lost limb loses
  assert.equal(headlineSide(j(80, false, 60, false), sides), "left_knee"); // none Trusted: most movement
});

