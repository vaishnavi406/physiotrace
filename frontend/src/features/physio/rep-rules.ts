// App rules on top of the detector: which ROM decides whether a movement counts
// as a rep, and the two sides shown next to the headline ROM. See
// docs/decisions.md (2026-12-13, minimum ROM). The detector is not involved.
import type { BuiltinExercise } from "./engine.ts";
import { headlineSide, type JointName, type JointTrust } from "./trust.ts";

// Defaults, below every correct REHAB24-6 rep (scripts/rep_rom_floor.py).
// The clinician can lower them per prescription for patients early in recovery.
export const DEFAULT_MIN_ROM: Record<BuiltinExercise, number> = { squat: 25, shoulder_abduction: 40 };

export const SIDES: Record<BuiltinExercise, readonly [JointName, JointName]> = {
  squat: ["left_knee", "right_knee"],
  shoulder_abduction: ["left_shoulder", "right_shoulder"],
};

type Joints = Partial<Record<JointName, Pick<JointTrust, "rom" | "trusted">>>;

export const minRomFor = (exercise: BuiltinExercise, prescribed?: number | null) =>
  typeof prescribed === "number" ? prescribed : DEFAULT_MIN_ROM[exercise];

// Uses the same side choice as the headline (headlineSide), so an untrusted lost
// limb cannot make a rep count while a Trusted side exists.
// Squat: the headline knee (the Trusted knee that moved most; one knee can look
// still in 2D even in a good squat). Shoulder abduction: the mean of the Trusted
// shoulders (both when both are Trusted), or of both when neither is.
export function countingRom(exercise: BuiltinExercise, joints: Joints): number {
  const sides = SIDES[exercise];
  if (exercise === "squat") return joints[headlineSide(joints, sides)]?.rom ?? 0;
  const trusted = sides.filter((name) => joints[name]?.trusted);
  const used: JointName[] = trusted.length ? trusted : [...sides];
  const roms = used.map((name) => joints[name]?.rom ?? 0);
  return roms.reduce((sum, rom) => sum + rom, 0) / roms.length;
}

export const countsAsRep = (exercise: BuiltinExercise, joints: Joints, prescribed?: number | null) =>
  countingRom(exercise, joints) >= minRomFor(exercise, prescribed);

export type Side = { label: "L" | "R"; name: "Left" | "Right"; rom: number; trusted: boolean };

// Both sides of a rep, for the "L 9° · R 35°" line. Null when not stored.
export function sidesOf(exercise: BuiltinExercise, joints: Joints | null | undefined): Side[] | null {
  if (!joints) return null;
  const [left, right] = SIDES[exercise].map((name) => joints[name]);
  if (!left || !right) return null;
  return [
    { label: "L", name: "Left", rom: Math.round(left.rom), trusted: left.trusted === true },
    { label: "R", name: "Right", rom: Math.round(right.rom), trusted: right.trusted === true },
  ];
}
