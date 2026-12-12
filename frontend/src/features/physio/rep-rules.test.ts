import test from "node:test";
import assert from "node:assert/strict";
import { countingRom, countsAsRep, DEFAULT_MIN_ROM, minRomFor, sidesOf } from "./rep-rules.ts";

const knees = (left: number, right: number, lt = true, rt = true) => ({
  left_knee: { rom: left, trusted: lt },
  right_knee: { rom: right, trusted: rt },
});
const shoulders = (left: number, right: number) => ({
  left_shoulder: { rom: left, trusted: true },
  right_shoulder: { rom: right, trusted: true },
});

test("default minimum ROM per exercise, and the clinician's value wins", () => {
  assert.deepEqual(DEFAULT_MIN_ROM, { squat: 25, shoulder_abduction: 40 });
  assert.equal(minRomFor("squat"), 25);
  assert.equal(minRomFor("squat", null), 25);
  assert.equal(minRomFor("squat", 12), 12);
  assert.equal(minRomFor("shoulder_abduction", 0), 0);
});

test("a squat counts on the knee that moved most", () => {
  // REHAB24-6 PM_029 rep 7: mostly the right knee bends.
  assert.equal(countingRom("squat", knees(9.2, 35.3)), 35.3);
  assert.equal(countsAsRep("squat", knees(9.2, 35.3)), true);
  // A small dip on both knees is not a rep at the default...
  assert.equal(countsAsRep("squat", knees(8, 20)), false);
  // ...unless the clinician lowered the minimum for this patient.
  assert.equal(countsAsRep("squat", knees(8, 20), 15), true);
});

test("an untrusted lost limb cannot make a squat count while a Trusted knee exists", () => {
  assert.equal(countingRom("squat", knees(155, 20, false, true)), 20);
  assert.equal(countsAsRep("squat", knees(155, 20, false, true)), false);
  // With no Trusted knee the knee that moved most decides (the rep is then Unclear).
  assert.equal(countingRom("squat", knees(155, 20, false, false)), 155);
});

test("shoulder abduction counts on the mean of both shoulders", () => {
  assert.equal(countingRom("shoulder_abduction", shoulders(5, 70)), 37.5);
  assert.equal(countsAsRep("shoulder_abduction", shoulders(5, 70)), false);
  assert.equal(countsAsRep("shoulder_abduction", shoulders(60, 70)), true);
  assert.equal(countsAsRep("shoulder_abduction", shoulders(5, 70), 30), true);
  // Only Trusted shoulders enter the mean when one of them is lost.
  const lostLeft = { left_shoulder: { rom: 150, trusted: false }, right_shoulder: { rom: 30, trusted: true } };
  assert.equal(countingRom("shoulder_abduction", lostLeft), 30);
  assert.equal(countsAsRep("shoulder_abduction", lostLeft), false);
});

test("both sides are listed with their own trust flag", () => {
  assert.deepEqual(sidesOf("squat", knees(9.2, 35.3, true, false)), [
    { label: "L", name: "Left", rom: 9, trusted: true },
    { label: "R", name: "Right", rom: 35, trusted: false },
  ]);
  assert.equal(sidesOf("squat", null), null);
  assert.equal(sidesOf("shoulder_abduction", knees(1, 2)), null);
});
