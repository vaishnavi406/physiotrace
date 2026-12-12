import test from "node:test";
import assert from "node:assert/strict";
import {
  trackingLoss,
  distanceCheck,
  autoStart,
  demoFrame,
  jointAngle,
  RepSegmenter,
} from "./engine.ts";

const sequence = (
  exercise: "squat" | "shoulder_abduction",
  angles: number[],
  visibility = 0.97,
) => angles.map((a, i) => demoFrame(exercise, a, i * 250, visibility));

test("a full squat counts once and an unfinished squat never counts", () => {
  const point = (x: number, y: number) => ({ x, y, z: 0, visibility: 1 });
  assert.ok(
    Math.abs(jointAngle(point(0.5, 0), point(0, 0), point(0.5, 1), 2) - 45) <
      0.001,
  );
  const segmenter = new RepSegmenter("squat");
  const frames = sequence(
    "squat",
    [175, 175, 160, 140, 110, 90, 100, 140, 165, 175, 175],
  );
  const reps = frames.map((f) => segmenter.push(f)).filter((f) => f !== null);
  assert.equal(reps.length, 1);
  segmenter.reset();
  assert.equal(
    frames
      .slice(0, 6)
      .map((f) => segmenter.push(f))
      .filter(Boolean).length,
    0,
  );
});

test("a poorly tracked start never begins a rep", () => {
  const segmenter = new RepSegmenter("squat");
  const reps = sequence("squat", [175, 160, 110, 90, 110, 165, 175, 175], 0.3)
    .map((f) => segmenter.push(f))
    .filter(Boolean);
  assert.equal(reps.length, 0);
});

test("shoulder abduction completes only after the arms return", () => {
  const segmenter = new RepSegmenter("shoulder_abduction");
  const reps = sequence(
    "shoulder_abduction",
    [5, 10, 25, 50, 75, 90, 80, 50, 20, 5],
  )
    .map((f) => segmenter.push(f))
    .filter(Boolean);
  assert.equal(reps.length, 1);
  assert.ok(reps[0]!.length >= 8);
});

test("tracking starts only after every check holds 2 s and any pause ends", () => {
  let state = autoStart(0, true, 1000, 0);
  assert.deepEqual(state, { readySince: 1000, start: false });
  assert.equal(autoStart(state.readySince, true, 2900, 0).start, false);
  assert.deepEqual(autoStart(0, false, 2400, 0), { readySince: 0, start: false });
  assert.equal(autoStart(state.readySince, true, 3000, 0).start, true);
  state = autoStart(state.readySince, true, 3000, 4500);
  assert.equal(state.start, false);
  assert.equal(autoStart(state.readySince, true, 4500, 4500).start, true);
});

test("only a short resting lead-in is kept before the movement", () => {
  const rest = Array(20).fill(175);
  const rep = [175, 165, 140, 110, 95, 110, 140, 165, 175, 175];
  const segmenter = new RepSegmenter("squat");
  const out = sequence("squat", [...rest, ...rep])
    .map((f) => segmenter.push(f))
    .filter((f) => f !== null);
  assert.equal(out.length, 1);
  // 20 resting frames at 250 ms: at most 0.5 s (3 frames) of lead-in is kept,
  // so standing still does not pad the rep's trusted-frame share.
  assert.ok(out[0]!.length <= rep.length + 3);
  assert.equal(out[0]![0].t, 0);
});

test("the distance check works facing the camera, side-on, and seated", () => {
  const front = demoFrame("squat", 175, 0).points;
  assert.equal(distanceCheck(front).ok, true);
  // Side-on: the far shoulder and hip are hidden, the near side is enough.
  const side = front.map((p, i) => ([11, 23].includes(i) ? { ...p, visibility: 0.1 } : p));
  assert.equal(distanceCheck(side).ok, true);
  // Mid-squat the body is shorter, but the torso is not.
  assert.equal(distanceCheck(demoFrame("squat", 100, 0).points).ok, true);
  const scale = (k: number) =>
    front.map((p) => ({ ...p, x: 0.5 + (p.x - 0.5) * k, y: 0.5 + (p.y - 0.5) * k }));
  assert.equal(distanceCheck(scale(0.4)).hint, "Move a little closer");
  assert.equal(distanceCheck(scale(1.6)).hint, "Step back a little");
  const hidden = front.map((p) => ({ ...p, visibility: 0.2 }));
  assert.equal(distanceCheck(hidden).hint, "Step into view");
});

test("a brief tracking miss keeps the rep, a long one resets it", () => {
  let state = trackingLoss(0, true, 1000);
  assert.deepEqual(state, { lostSince: 0, reset: false });
  state = trackingLoss(state.lostSince, false, 1100);
  assert.deepEqual(state, { lostSince: 1100, reset: false });
  assert.equal(trackingLoss(state.lostSince, false, 1700).reset, false);
  assert.equal(trackingLoss(state.lostSince, false, 1701).reset, true);
  assert.deepEqual(trackingLoss(state.lostSince, true, 1500), { lostSince: 0, reset: false });
});
