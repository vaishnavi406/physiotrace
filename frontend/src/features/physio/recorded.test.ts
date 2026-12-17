import { test } from "node:test";
import assert from "node:assert/strict";
import type { Vec3 } from "./correction.ts";
import { demoFrame } from "./engine.ts";
import { analyseRecording, cutReps, jointAngles, RECORDED_FPS, type RecordedFrame } from "./recorded.ts";

// Knee angle over time: stand 1.5 s, then three squats of 3 s (175 -> 90 -> 175) with 1.5 s rests.
function kneeAngle(seconds: number): number {
  const cycle = seconds % 4.5;
  if (seconds < 1.5 || seconds >= 1.5 + 3 * 4.5 || cycle < 1.5) return 175;
  return 175 - 85 * Math.sin((Math.PI * (cycle - 1.5)) / 3);
}

// World landmarks (metres, y up): thigh straight up from the knee, shin turning towards the camera.
function world(knee: number): Vec3[] {
  const points: Vec3[] = Array.from({ length: 33 }, () => [0, 1.7, 0]);
  const flexion = ((180 - knee) * Math.PI) / 180;
  for (const [side, x] of [[0, -0.1], [1, 0.1]] as const) {
    points[11 + side] = [x * 2, 1.5, 0];
    points[13 + side] = [x * 2.5, 1.2, 0];
    points[15 + side] = [x * 3, 0.9, 0];
    points[23 + side] = [x, 1.0, 0];
    points[25 + side] = [x, 0.55, 0];
    points[27 + side] = [x, 0.55 - 0.45 * Math.cos(flexion), 0.45 * Math.sin(flexion)];
  }
  return points;
}

function video(seconds = 16): RecordedFrame[] {
  return Array.from({ length: Math.round(seconds * RECORDED_FPS) }, (_, i) => {
    const t = (i * 1000) / RECORDED_FPS;
    const knee = kneeAngle(t / 1000);
    return {
      t,
      points: demoFrame("squat", knee, t).points.map((p) => ({ ...p, presence: 0.95 })),
      world: world(knee),
    };
  });
}

test("cuts the three squats with the live rule", () => {
  const cuts = cutReps(video(), "squat", 4 / 3);
  assert.equal(cuts.length, 3);
  for (const [start, end] of cuts) assert.ok(end - start > 2 * RECORDED_FPS && end - start < 4 * RECORDED_FPS);
});

test("each rep gets the corrected 3D range, the raw range and the checker's trust", () => {
  const reps = analyseRecording(video(), "squat", 640, 480);
  assert.equal(reps.length, 3);
  for (const rep of reps) {
    // The research's Kalman setting smooths hard and overshoots a few degrees at the
    // turning points of a noise-free movement like this one (85 -> about 92).
    assert.ok(Math.abs(rep.trust.rom - 85) < 10, `corrected range ${rep.trust.rom}`);
    assert.ok(Math.abs(rep.trust.rom_raw - 85) < 1, `raw range ${rep.trust.rom_raw}`);
    assert.equal(rep.trust.source, "video");
    assert.ok(rep.trust.trusted_share >= 0 && rep.trust.trusted_share <= 1);
    assert.equal(Object.keys(rep.trust.joint_trust).length, 8);
    assert.ok(rep.counted);
    assert.ok(rep.frames.length >= 6 && rep.frames.length <= 180);
    assert.equal(rep.frames[0].t, 0);
    assert.ok(rep.joint.endsWith("knee"));
  }
});

test("a prescribed minimum above the range stops a movement counting", () => {
  const reps = analyseRecording(video(), "squat", 640, 480, 120);
  assert.ok(reps.every((rep) => !rep.counted));
});

test("frames without a pose give missing angles, not wrong ones", () => {
  const frames = video(4);
  frames[50] = { t: frames[50].t, points: null, world: null };
  const { raw, corrected } = jointAngles(frames, "left_knee");
  assert.ok(Number.isNaN(raw[50]) && Number.isNaN(corrected[50]));
  assert.ok(Number.isFinite(corrected[60]));
});

test("follows the knee that moves, even when MediaPipe is surer of the still one", () => {
  // Side view: the far (right) knee stays straight and has the higher visibility.
  const frames = video().map((frame) => {
    const points = frame.points!.map((p, id) => ({ ...p, visibility: [24, 26, 28].includes(id) ? 0.99 : 0.8 }));
    const still = demoFrame("squat", 175, frame.t).points;
    for (const id of [24, 26, 28]) points[id] = { ...still[id], visibility: 0.99, presence: 0.95 };
    const world = frame.world!.slice();
    world[28] = [world[26][0], world[26][1] - 0.45, 0]; // right shin straight down
    return { ...frame, points, world };
  });
  assert.equal(cutReps(frames, "squat", 4 / 3).length, 0); // the live rule alone misses them
  const reps = analyseRecording(frames, "squat", 640, 480);
  assert.equal(reps.length, 3);
  assert.ok(reps.every((rep) => rep.joint === "left_knee"));
});
