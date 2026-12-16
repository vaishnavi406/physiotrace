import test from "node:test";
import assert from "node:assert/strict";
import { buildReport, CSV_COLUMNS, REPORT_NOTE, stats, toCsv } from "./report.ts";

const knees = (left: number, lt: boolean, right: number, rt: boolean) => ({
  left_knee: { rom: left, trusted: lt, trusted_share: lt ? 0.9 : 0.2 },
  right_knee: { rom: right, trusted: rt, trusted_share: rt ? 0.9 : 0.2 },
});
const rep = (over: object) => ({
  session_id: "s1",
  exercise: "squat" as const,
  exercise_day: "2026-12-10",
  created_at: "2026-12-10T09:00:00Z",
  rom: 50,
  trusted: true,
  trusted_share: 0.9,
  joint_trust: null,
  ...over,
});

const REPS = [
  rep({ rom: 60, joint_trust: knees(60, true, 55, true), created_at: "2026-12-10T09:00:02Z" }),
  rep({ rom: 40, joint_trust: knees(40, true, 20, false), created_at: "2026-12-10T09:00:01Z" }),
  rep({ rom: 90, trusted: false, trusted_share: 0.3, joint_trust: knees(90, false, 88, false) }),
  rep({ session_id: "s2", exercise: "shoulder_abduction", exercise_day: "2026-12-11", rom: 100,
        created_at: "2026-12-11T10:00:00Z",
        joint_trust: { left_shoulder: { rom: 98, trusted: true, trusted_share: 1 }, right_shoulder: { rom: 102, trusted: true, trusted_share: 1 } } }),
];

test("report totals match the rep data", () => {
  const report = buildReport(REPS);
  assert.equal(report.sessions, 2);
  assert.equal(report.reps, 4);
  assert.equal(report.trusted, 3);
  assert.equal(report.unclear, 1);
  assert.equal(report.trusted + report.unclear, REPS.length);
  const squat = report.exercises.find((e) => e.exercise === "squat")!;
  assert.equal(squat.reps, 3);
  assert.equal(squat.trusted, 2);
});

test("ROM figures use Trusted reps only, and Trusted sides only", () => {
  const squat = buildReport(REPS).exercises.find((e) => e.exercise === "squat")!;
  // The Unclear 90° rep is left out.
  assert.deepEqual(squat.rom, { count: 2, mean: 50, min: 40, max: 60 });
  assert.deepEqual(squat.left, { count: 2, mean: 50, min: 40, max: 60 });
  // The untrusted 20° right knee is left out.
  assert.deepEqual(squat.right, { count: 1, mean: 55, min: 55, max: 55 });
  assert.equal(stats([]), null);
});

test("an exercise with no Trusted reps has no ROM figures", () => {
  const report = buildReport([rep({ trusted: false })]);
  assert.equal(report.exercises[0].rom, null);
});

test("CSV has one row per rep, oldest first, with the agreed columns", () => {
  const lines = toCsv(REPS).trim().split("\n");
  assert.equal(lines[0], "date,time,exercise,rom_deg,left_deg,right_deg,trusted,trusted_ratio");
  assert.deepEqual(lines[0].split(","), [...CSV_COLUMNS]);
  assert.equal(lines.length, REPS.length + 1);
  assert.equal(lines[1], "2026-12-10,09:00:00,squat,90,90,88,no,0.3");
  assert.equal(lines[2], "2026-12-10,09:00:01,squat,40,40,20,yes,0.9");
  assert.equal(lines[4], "2026-12-11,10:00:00,shoulder_abduction,100,98,102,yes,0.9");
  assert.ok(!/frames|points|video/.test(toCsv(REPS)));
  assert.match(REPORT_NOTE, /Unclear reps are excluded from ROM figures/);
});
